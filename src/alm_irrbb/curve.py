"""Simple risk-free discount curve: bootstrap from par yields, continuous-compounded zero rates.

Money-market part (t <= 1y) is treated as simple yields: DF = 1 / (1 + y * days / basis).
Beyond 1y, par yields (coupon frequency `freq`) are linearly interpolated on a regular grid and
bootstrapped. Zero rates are continuous-compounded and interpolated linearly in t.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Curve:
    currency: str
    grid_years: np.ndarray
    zero_cc_dec: np.ndarray
    freq: int

    def zero(self, t_years):
        """Continuous-compounded zero rate at t (flat extrapolation outside the grid)."""
        t = np.asarray(t_years, dtype=float)
        return np.interp(t, self.grid_years, self.zero_cc_dec)

    def df(self, t_years, shift_dec=0.0):
        t = np.asarray(t_years, dtype=float)
        return np.exp(-(self.zero(t) + shift_dec) * t)

    def par_rate(self, maturity_years: float) -> float:
        """Par coupon (periodic, frequency freq) for a bullet bond of the given maturity."""
        n = max(1, int(round(maturity_years * self.freq)))
        times = np.arange(1, n + 1) / self.freq
        dfs = self.df(times)
        return float((1.0 - dfs[-1]) * self.freq / dfs.sum())


def bootstrap_par_curve(
    tenors_years, par_yields_dec, currency: str, freq: int = 2, mm_basis_days: float = 365.0
) -> Curve:
    tenors = np.asarray(tenors_years, dtype=float)
    pars = np.asarray(par_yields_dec, dtype=float)
    order = np.argsort(tenors)
    tenors, pars = tenors[order], pars[order]
    if tenors.size < 2 or np.any(np.diff(tenors) <= 0):
        raise ValueError("need at least two strictly increasing tenors")
    horizon = tenors[-1]
    n_semi = int(round(horizon * freq))
    # Monthly nodes up to one year (simple-yield DFs), coupon-date nodes beyond.
    mm_grid = np.arange(1, 13) / 12.0
    coupon_dates = np.arange(1, n_semi + 1) / freq
    grid = np.unique(np.round(np.concatenate((mm_grid, coupon_dates)), 10))
    par_grid = np.interp(grid, tenors, pars)
    dfs = np.zeros_like(grid)
    coupon_df = {}
    for i, t in enumerate(grid):
        if t <= 1.0 + 1e-12:
            dfs[i] = 1.0 / (1.0 + par_grid[i] * t * 365.0 / mm_basis_days)
        else:
            c = par_grid[i] / freq
            prior = sum(v for k, v in coupon_df.items() if k < t - 1e-9)
            dfs[i] = (1.0 - c * prior) / (1.0 + c)
        if abs(t * freq - round(t * freq)) < 1e-9:
            coupon_df[round(t, 10)] = dfs[i]
    zero = -np.log(dfs) / grid
    grid_full = np.concatenate(([0.0], grid))
    zero_full = np.concatenate(([zero[0]], zero))
    return Curve(currency, grid_full, zero_full, freq)


def flat_curve(rate_cc_dec: float, currency: str = "XXX", horizon: float = 30.0) -> Curve:
    grid = np.array([0.0, horizon])
    return Curve(currency, grid, np.array([rate_cc_dec, rate_cc_dec]), 2)
