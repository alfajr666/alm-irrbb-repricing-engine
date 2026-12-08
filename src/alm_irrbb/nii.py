"""12-month net interest income sensitivity, constant balance sheet (SEOJK Lampiran IV item 2)."""

from __future__ import annotations

import numpy as np

from . import buckets
from .curve import Curve
from .shocks import shocked_rate

HORIZON_YEARS = 1.0


def delta_nii_12m(assets_rep, liabilities_rep, curve: Curve, shock_dec: float) -> float:
    """NII(shocked) - NII(base) over 12 months. Negative = loss (economic sign).

    Amounts repricing in bucket b (midpoint m_b < 1y) earn the rate change for the remaining
    (1 - m_b) years. The shocked rate is floored at 0% on the post-shock level.
    """
    mid = buckets.MIDPOINTS
    base = curve.zero(mid)
    eff = shocked_rate(base, shock_dec) - base
    frac = np.clip(HORIZON_YEARS - mid, 0.0, None)
    net = np.asarray(assets_rep, dtype=float) - np.asarray(liabilities_rep, dtype=float)
    return float((net * eff * frac).sum())
