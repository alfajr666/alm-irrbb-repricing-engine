"""Contract cash flows and the 19-bucket repricing ladder."""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import buckets, nmd
from .curve import Curve
from .params import N_BUCKETS

_PAR_GRID = np.arange(0.25, 30.01, 0.25)


def par_rate_lookup(curve: Curve):
    """Return a function maturity_years -> par coupon, interpolated from a quarterly grid."""
    pars = np.array([curve.par_rate(t) for t in _PAR_GRID])
    return lambda t: float(np.interp(t, _PAR_GRID, pars))


def fixed_flows(notional: float, residual_years: float, coupon_dec: float, amort: str):
    """Monthly-ish schedule for a fixed-rate contract.

    Returns (times, principal, interest). Interest accrues on the balance outstanding at the
    start of each period (commercial margin excluded: coupon is the par risk-free rate).
    """
    n = max(1, int(round(residual_years * 12)))
    times = np.linspace(residual_years / n, residual_years, n)
    dt = residual_years / n
    if amort == "linear":
        principal = np.full(n, notional / n)
        outstanding = notional - np.concatenate(([0.0], np.cumsum(principal)[:-1]))
    elif amort == "bullet":
        principal = np.zeros(n)
        principal[-1] = notional
        outstanding = np.full(n, notional)
    else:
        raise ValueError(f"unknown amortisation {amort!r}")
    interest = outstanding * coupon_dec * dt
    return times, principal, interest


def floating_flows(notional: float, next_reset_years: float):
    """Floating contract: the notional is slotted at the next reset date (no margin flows)."""
    return np.array([next_reset_years]), np.array([notional]), np.array([0.0])


def build_ladder(book: pd.DataFrame, curve: Curve, behaviour: dict | None = None) -> dict:
    """Bucket vectors for one currency's book.

    Returns {"assets_cf", "liabilities_cf", "assets_rep", "liabilities_rep", "nmd"}.
    cf = cash flows for EVE (principal + interest on fixed contracts).
    rep = principal/repricing amounts only (for the repricing gap and NII).
    nmd = {category: {"balance", "core", "non_core", "mean_maturity_years"}}.
    """
    par_of = par_rate_lookup(curve)
    cf = {"A": np.zeros(N_BUCKETS), "L": np.zeros(N_BUCKETS)}
    rep = {"A": np.zeros(N_BUCKETS), "L": np.zeros(N_BUCKETS)}
    nmd_info = {}
    nmd_book = book[book["rate_type"] == "nmd"]
    other = book[book["rate_type"] != "nmd"]
    for row in other.itertuples(index=False):
        if row.rate_type == "floating":
            t, p, i = floating_flows(row.notional, row.next_reset_years)
        else:
            avg_life = row.residual_years * (0.5 if row.amort == "linear" else 1.0)
            coupon = par_of(max(avg_life, 0.25))
            t, p, i = fixed_flows(row.notional, row.residual_years, coupon, row.amort)
        cf[row.side] += buckets.allocate(t, p + i)
        rep[row.side] += buckets.allocate(t, p)
    beh = {"core_fraction": 1.0, "avg_mat_fraction": 1.0, **(behaviour or {})}
    for (side, cat), grp in nmd_book.groupby(["side", "nmd_category"]):
        balance = float(grp["notional"].sum())
        capc = nmd.get_category(cat)
        share = capc.core_cap * beh["core_fraction"]
        avg = capc.avg_maturity_cap_years * beh["avg_mat_fraction"]
        vec = nmd.nmd_bucket_vector(balance, cat, share, avg)
        cf[side] += vec
        rep[side] += vec
        core, non_core = nmd.split_core_noncore(balance, cat, share)
        nmd_info[cat] = {
            "balance": balance,
            "core": core,
            "non_core": non_core,
            "core_share": core / balance if balance else 0.0,
            "mean_maturity_years": buckets.mean_maturity_years(vec),
            "core_avg_maturity_years": avg,
        }
    return {
        "assets_cf": cf["A"],
        "liabilities_cf": cf["L"],
        "assets_rep": rep["A"],
        "liabilities_rep": rep["L"],
        "nmd": nmd_info,
    }


def repricing_gap_table(assets_rep, liabilities_rep) -> pd.DataFrame:
    a = np.asarray(assets_rep, dtype=float)
    li = np.asarray(liabilities_rep, dtype=float)
    return pd.DataFrame(
        {
            "bucket": buckets.LABELS,
            "midpoint_years": buckets.MIDPOINTS,
            "assets": a,
            "liabilities": li,
            "gap": a - li,
            "cumulative_gap": np.cumsum(a - li),
        }
    )


CONTRACTUAL_BANDS = (
    "floating_le_3m",
    "floating_3m_1y",
    "fixed_le_3m",
    "fixed_3m_1y",
    "fixed_gt_1y",
)


def contractual_asset_bands(book: pd.DataFrame) -> dict:
    """Asset principal by the earlier of contractual repricing or maturity (BCA table layout).

    Non-maturity items do not appear on the asset side. Amounts are in book notional units.
    """
    out = {k: 0.0 for k in CONTRACTUAL_BANDS}
    for row in book[book["side"] == "A"].itertuples(index=False):
        if row.rate_type == "floating":
            t, p, _ = floating_flows(row.notional, row.next_reset_years)
            kind = "floating"
        else:
            t, p, _ = fixed_flows(row.notional, row.residual_years, 0.0, row.amort)
            kind = "fixed"
        for tt, pp in zip(t, p):
            if pp == 0.0:
                continue
            band = "le_3m" if tt <= 0.25 else ("3m_1y" if tt <= 1.0 else "gt_1y")
            if kind == "floating" and band == "gt_1y":
                band = "3m_1y"
            out[f"{kind}_{band}"] += pp
    return out
