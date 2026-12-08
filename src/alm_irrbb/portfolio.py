"""Synthetic contract-level book, scaled to sourced aggregates.

Synthetic data is used only for contract-level behaviour (notional split, residual maturity,
reset dates). Each product line is scaled so that its contracts sum exactly to the target.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .params import SEED

COLUMNS = [
    "contract_id",
    "ccy",
    "product",
    "side",
    "rate_type",
    "notional",
    "residual_years",
    "reset_years",
    "next_reset_years",
    "amort",
    "nmd_category",
]


@dataclass(frozen=True)
class ProductSpec:
    """One product line. Amounts are native units: IDR bn for IDR, USD mn for USD."""

    ccy: str
    product: str
    side: str  # "A" or "L"
    rate_type: str  # "fixed", "floating", "nmd"
    target_total: float
    n_contracts: int
    maturity_bands: tuple = ((1.0, 5.0, 1.0),)  # (lo_years, hi_years, weight)
    reset_choices: tuple = ((0.25, 1.0),)  # (reset_years, weight); floating only
    amort: str = "bullet"  # "bullet" | "linear"
    nmd_category: str | None = None


def _normalise(weights):
    w = np.asarray(weights, dtype=float)
    if np.any(w < 0) or w.sum() <= 0:
        raise ValueError("weights must be non-negative with a positive sum")
    return w / w.sum()


def generate_contracts(spec: ProductSpec, rng: np.random.Generator, id_start: int = 0):
    """Generate contracts for one ProductSpec. Sum of notionals equals target_total."""
    if spec.side not in ("A", "L"):
        raise ValueError("side must be 'A' or 'L'")
    band_w = _normalise([b[2] for b in spec.maturity_bands])
    reset_w = _normalise([r[1] for r in spec.reset_choices])
    rows = []
    cid = id_start
    cells = [
        (bi, ri)
        for bi in range(len(spec.maturity_bands))
        for ri in (range(len(spec.reset_choices)) if spec.rate_type == "floating" else [0])
    ]
    for bi, ri in cells:
        share = band_w[bi] * (reset_w[ri] if spec.rate_type == "floating" else 1.0)
        target = spec.target_total * share
        if target <= 0:
            continue
        n = max(3, int(round(spec.n_contracts * share)))
        raw = rng.lognormal(mean=0.0, sigma=1.0, size=n)
        notional = raw / raw.sum() * target
        lo, hi, _ = spec.maturity_bands[bi]
        resid = rng.uniform(lo, hi, size=n)
        if spec.rate_type == "floating":
            reset = spec.reset_choices[ri][0]
            nxt = np.maximum(rng.uniform(0.0, reset, size=n), 1.0 / 365.0)
        else:
            reset = np.nan
            nxt = np.full(n, np.nan)
        df = pd.DataFrame(
            {
                "contract_id": np.arange(cid, cid + n),
                "ccy": spec.ccy,
                "product": spec.product,
                "side": spec.side,
                "rate_type": spec.rate_type,
                "notional": notional,
                "residual_years": resid,
                "reset_years": reset,
                "next_reset_years": nxt,
                "amort": spec.amort,
                "nmd_category": spec.nmd_category,
            }
        )
        rows.append(df)
        cid += n
    if not rows:
        return pd.DataFrame(columns=COLUMNS)
    return pd.concat(rows, ignore_index=True)[COLUMNS]


def generate_book(specs, seed: int = SEED) -> pd.DataFrame:
    """Generate the full synthetic book from product specs with a seeded RNG."""
    rng = np.random.default_rng(seed)
    frames, next_id = [], 0
    for spec in specs:
        df = generate_contracts(spec, rng, next_id)
        next_id += len(df)
        frames.append(df)
    return pd.concat(frames, ignore_index=True)


def aggregate_by_product(book: pd.DataFrame) -> pd.DataFrame:
    return book.groupby(["ccy", "side", "product"], as_index=False)["notional"].sum()
