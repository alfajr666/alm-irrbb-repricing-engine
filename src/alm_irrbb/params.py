"""Regulatory parameters, each with a citation.

Primary source: SEOJK 12/SEOJK.03/2018 (OJK), Lampiran II. Cross-check: BCBS Basel Framework SRP31.
Raw transcription: data/raw/SEOJK_12_2018_and_BCBS_extract.md.
"""

from __future__ import annotations

from dataclasses import dataclass

CUTOFF = "2026-11-30"
SEED = 20261130

# SEOJK 12/2018 Lampiran II C.3.b Tabel 1: 19 time buckets. Upper bound of each bucket in years.
# The overnight upper bound is one day (1/365).
BUCKET_LABELS = (
    "Overnight",
    ">O/N-1M",
    ">1M-3M",
    ">3M-6M",
    ">6M-9M",
    ">9M-1Y",
    ">1Y-1.5Y",
    ">1.5Y-2Y",
    ">2Y-3Y",
    ">3Y-4Y",
    ">4Y-5Y",
    ">5Y-6Y",
    ">6Y-7Y",
    ">7Y-8Y",
    ">8Y-9Y",
    ">9Y-10Y",
    ">10Y-15Y",
    ">15Y-20Y",
    ">20Y",
)
BUCKET_UPPER_YEARS = (
    1.0 / 365.0,
    1.0 / 12.0,
    3.0 / 12.0,
    6.0 / 12.0,
    9.0 / 12.0,
    1.0,
    1.5,
    2.0,
    3.0,
    4.0,
    5.0,
    6.0,
    7.0,
    8.0,
    9.0,
    10.0,
    15.0,
    20.0,
    float("inf"),
)
# Midpoints in years, as printed in SEOJK Tabel 1.
BUCKET_MIDPOINT_YEARS = (
    0.0028,
    0.0417,
    0.1667,
    0.375,
    0.625,
    0.875,
    1.25,
    1.75,
    2.5,
    3.5,
    4.5,
    5.5,
    6.5,
    7.5,
    8.5,
    9.5,
    12.5,
    17.5,
    25.0,
)
N_BUCKETS = 19

# SEOJK Lampiran II D.3.d: x = 4 in S_short(t) = exp(-t/x).
SHOCK_DECAY_X_YEARS = 4.0
# SEOJK Lampiran II D.3.d steepener / flattener coefficients.
STEEPENER_SHORT_COEF = -0.65
STEEPENER_LONG_COEF = 0.9
FLATTENER_SHORT_COEF = 0.8
FLATTENER_LONG_COEF = -0.6
# SEOJK Lampiran II D.3.e: post-shock rate floor of 0%.
POST_SHOCK_FLOOR_DEC = 0.0
# SEOJK Bagian IV.2: outlier test threshold, max dEVE / Tier 1.
OUTLIER_THRESHOLD_TIER1 = 0.15

SCENARIOS = (
    "parallel_up",
    "parallel_down",
    "steepener",
    "flattener",
    "short_up",
    "short_down",
)


@dataclass(frozen=True)
class ShockSizes:
    """Standard shock sizes as decimals (400 bp = 0.04)."""

    parallel_dec: float
    short_dec: float
    long_dec: float


# SEOJK Lampiran II D.3.f Tabel 5 (bp -> decimal).
SHOCK_SIZES = {
    "IDR": ShockSizes(0.0400, 0.0500, 0.0350),
    "USD": ShockSizes(0.0200, 0.0300, 0.0150),
}
# BCBS SRP31.90 Table 2 (cross-check only, not used in the engine).
BCBS_SHOCK_SIZES = {
    "IDR": ShockSizes(0.0400, 0.0500, 0.0300),
    "USD": ShockSizes(0.0200, 0.0300, 0.0225),
}


@dataclass(frozen=True)
class NMDCategory:
    """SEOJK Lampiran II C.5 Tabel 2 caps."""

    name: str
    core_cap: float
    avg_maturity_cap_years: float


NMD_CATEGORIES = {
    "retail_transactional": NMDCategory("retail_transactional", 0.90, 5.0),
    "retail_non_transactional": NMDCategory("retail_non_transactional", 0.70, 4.5),
    "wholesale": NMDCategory("wholesale", 0.50, 4.0),
}
# Core deposits are slotted uniformly from this tenor (BCA: uniform slotting above 1 year).
CORE_SLOT_START_YEARS = 1.0

# Day counts (ARCHITECTURE.md section 2).
MM_BASIS_DAYS = {"IDR": 365.0, "USD": 360.0}
