"""Economic value of equity: bucketed discounting and the SEOJK aggregation rule."""

from __future__ import annotations

import numpy as np

from . import buckets
from .curve import Curve
from .params import POST_SHOCK_FLOOR_DEC, SCENARIOS, ShockSizes
from .shocks import shock_vector, shocked_rate


def pv_buckets(bucket_cf, curve: Curve, delta_dec=None, floor_dec: float = POST_SHOCK_FLOOR_DEC):
    """PV of a 19-bucket cash-flow vector, discounted at bucket midpoints.

    Continuous compounding: DF = exp(-z * t). With a shock, z' = max(z + delta(t), floor).
    """
    mid = buckets.MIDPOINTS
    z = curve.zero(mid)
    if delta_dec is not None:
        z = shocked_rate(z, delta_dec, floor_dec)
    return float((np.asarray(bucket_cf, dtype=float) * np.exp(-z * mid)).sum())


def eve(assets_cf, liabilities_cf, curve: Curve, delta_dec=None) -> float:
    return pv_buckets(assets_cf, curve, delta_dec) - pv_buckets(liabilities_cf, curve, delta_dec)


def delta_eve(
    assets_cf, liabilities_cf, curve: Curve, scenario: str, sizes: ShockSizes, delta_dec=None
) -> float:
    """EVE(shocked) - EVE(base). Negative = loss (economic sign)."""
    shock = shock_vector(scenario, buckets.MIDPOINTS, sizes) if delta_dec is None else delta_dec
    return eve(assets_cf, liabilities_cf, curve, shock) - eve(assets_cf, liabilities_cf, curve)


def delta_eve_all(assets_cf, liabilities_cf, curve: Curve, sizes: ShockSizes) -> dict:
    return {s: delta_eve(assets_cf, liabilities_cf, curve, s, sizes) for s in SCENARIOS}


def usd_mn_to_idr_bn(usd_mn: float, jisdor_idr_per_usd: float) -> float:
    """USD millions to IDR billions."""
    return usd_mn * jisdor_idr_per_usd / 1000.0


def aggregate_losses(delta_by_ccy_idr_bn: dict) -> dict:
    """SEOJK C.1.e Tahap 5. Input {ccy: {scenario: dEVE in IDR bn, negative = loss}}.

    Per scenario: sum of losses over currencies where dEVE < 0 (gains do not offset).
    Returns {"per_scenario": {scenario: loss >= 0}, "worst_scenario": name, "worst_loss": value}.
    """
    per = {}
    for s in SCENARIOS:
        per[s] = sum(max(0.0, -d[s]) for d in delta_by_ccy_idr_bn.values())
    worst = max(per, key=per.get)
    return {"per_scenario": per, "worst_scenario": worst, "worst_loss": per[worst]}
