"""Six standardised shock scenarios (SEOJK 12/SEOJK.03/2018 Lampiran II D.3)."""

from __future__ import annotations

import numpy as np

from .params import (
    FLATTENER_LONG_COEF,
    FLATTENER_SHORT_COEF,
    POST_SHOCK_FLOOR_DEC,
    SCENARIOS,
    SHOCK_DECAY_X_YEARS,
    STEEPENER_LONG_COEF,
    STEEPENER_SHORT_COEF,
    ShockSizes,
)


def s_short(t_years):
    """S_short(t) = exp(-t / x), x = 4."""
    return np.exp(-np.asarray(t_years, dtype=float) / SHOCK_DECAY_X_YEARS)


def s_long(t_years):
    """S_long(t) = 1 - exp(-t / x). Reproduces the SEOJK worked example (+25.4 bp, -1.6 bp)."""
    return 1.0 - s_short(t_years)


def shock_vector(scenario: str, t_years, sizes: ShockSizes) -> np.ndarray:
    """Rate change (decimal) at each t for the named scenario."""
    t = np.asarray(t_years, dtype=float)
    d_short = sizes.short_dec * s_short(t)
    d_long = sizes.long_dec * s_long(t)
    if scenario == "parallel_up":
        return np.full_like(t, sizes.parallel_dec)
    if scenario == "parallel_down":
        return np.full_like(t, -sizes.parallel_dec)
    if scenario == "short_up":
        return d_short
    if scenario == "short_down":
        return -d_short
    if scenario == "steepener":
        return STEEPENER_SHORT_COEF * np.abs(d_short) + STEEPENER_LONG_COEF * np.abs(d_long)
    if scenario == "flattener":
        return FLATTENER_SHORT_COEF * np.abs(d_short) + FLATTENER_LONG_COEF * np.abs(d_long)
    raise ValueError(f"unknown scenario {scenario!r}; expected one of {SCENARIOS}")


def shocked_rate(base_rate_dec, delta_dec, floor_dec: float = POST_SHOCK_FLOOR_DEC):
    """Post-shock rate with the regulatory floor (0%)."""
    return np.maximum(np.asarray(base_rate_dec, dtype=float) + delta_dec, floor_dec)
