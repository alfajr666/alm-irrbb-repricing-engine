"""19 SEOJK / BCBS time buckets and allocation of cash flows to buckets."""

from __future__ import annotations

import numpy as np

from .params import BUCKET_LABELS, BUCKET_MIDPOINT_YEARS, BUCKET_UPPER_YEARS, N_BUCKETS

UPPER = np.array(BUCKET_UPPER_YEARS, dtype=float)
LOWER = np.concatenate(([0.0], UPPER[:-1]))
MIDPOINTS = np.array(BUCKET_MIDPOINT_YEARS, dtype=float)
LABELS = BUCKET_LABELS


def bucket_index(t_years) -> np.ndarray:
    """Index (0..18) of the bucket whose interval (lower, upper] contains t. t <= 0 maps to 0."""
    t = np.atleast_1d(np.asarray(t_years, dtype=float))
    idx = np.searchsorted(UPPER, t, side="left")
    return np.minimum(idx, N_BUCKETS - 1)


def allocate(t_years, amounts) -> np.ndarray:
    """Sum amounts into the 19 buckets by time. Conserves the total exactly (up to float sum)."""
    t = np.atleast_1d(np.asarray(t_years, dtype=float))
    a = np.atleast_1d(np.asarray(amounts, dtype=float))
    if t.shape != a.shape:
        raise ValueError("times and amounts must have the same shape")
    out = np.zeros(N_BUCKETS)
    np.add.at(out, bucket_index(t), a)
    return out


def uniform_interval_weights(lo_years: float, hi_years: float) -> np.ndarray:
    """Weights of a uniform distribution on [lo, hi] over the 19 buckets (sum to 1)."""
    if hi_years <= lo_years:
        raise ValueError("hi must exceed lo")
    upper = np.where(np.isinf(UPPER), max(hi_years, lo_years) + 1.0, UPPER)
    overlap = np.clip(np.minimum(upper, hi_years) - np.maximum(LOWER, lo_years), 0.0, None)
    return overlap / (hi_years - lo_years)


def mean_maturity_years(bucket_vector) -> float:
    """Balance-weighted mean of bucket midpoints."""
    v = np.asarray(bucket_vector, dtype=float)
    total = v.sum()
    if total == 0:
        return 0.0
    return float((v * MIDPOINTS).sum() / total)
