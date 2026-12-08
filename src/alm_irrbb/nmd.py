"""Non-maturity deposits: core / non-core split and core slotting (SEOJK Lampiran II C.5)."""

from __future__ import annotations

import numpy as np

from . import buckets
from .params import CORE_SLOT_START_YEARS, N_BUCKETS, NMD_CATEGORIES, NMDCategory


def get_category(name: str) -> NMDCategory:
    try:
        return NMD_CATEGORIES[name]
    except KeyError as exc:
        raise ValueError(f"unknown NMD category {name!r}") from exc


def split_core_noncore(balance: float, category: str, core_share: float | None = None):
    """Return (core, non_core). core_share defaults to the regulatory cap and may not exceed it."""
    cat = get_category(category)
    share = cat.core_cap if core_share is None else core_share
    if not 0.0 <= share <= cat.core_cap + 1e-12:
        raise ValueError(f"core share {share} outside [0, {cat.core_cap}] for {category}")
    core = balance * share
    return core, balance - core


def core_slotting_weights(avg_maturity_cap_years: float, lo_years: float = CORE_SLOT_START_YEARS):
    """Uniform slotting on [lo, hi] over the 19 buckets.

    hi is solved by bisection so the midpoint-weighted mean maturity equals the cap exactly.
    """
    if avg_maturity_cap_years <= lo_years:
        raise ValueError("average maturity cap must exceed the slotting start")
    lo_hi, hi_hi = lo_years + 1e-6, 2.0 * avg_maturity_cap_years
    for _ in range(80):
        mid = 0.5 * (lo_hi + hi_hi)
        mean = buckets.mean_maturity_years(buckets.uniform_interval_weights(lo_years, mid))
        if mean > avg_maturity_cap_years:
            hi_hi = mid
        else:
            lo_hi = mid
    return buckets.uniform_interval_weights(lo_years, lo_hi)


def nmd_bucket_vector(
    balance: float,
    category: str,
    core_share: float | None = None,
    avg_maturity_years: float | None = None,
):
    """19-bucket slotting: non-core in the overnight bucket, core on the decay profile.

    avg_maturity_years defaults to the regulatory cap and may not exceed it.
    """
    cat = get_category(category)
    avg = cat.avg_maturity_cap_years if avg_maturity_years is None else avg_maturity_years
    if avg > cat.avg_maturity_cap_years + 1e-12:
        raise ValueError(f"average maturity {avg} exceeds cap for {category}")
    core, non_core = split_core_noncore(balance, category, core_share)
    vec = core * core_slotting_weights(avg)
    vec = np.asarray(vec, dtype=float).copy()
    vec[0] += non_core
    assert vec.shape == (N_BUCKETS,)
    return vec
