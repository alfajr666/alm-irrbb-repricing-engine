"""Transparent calibration of unobservable behavioural parameters to BCA's disclosure.

Per currency, three parameters are fitted by bounded least squares to BCA's consolidated
2026-06-30 dEVE (six scenarios) and dNII (parallel up and down), all in the loss-positive
convention:

- core_fraction: core NMD share as a fraction of the SEOJK cap (cap = 1.0);
- avg_mat_fraction: core NMD average maturity as a fraction of the SEOJK cap (cap = 1.0);
- bond_upper_years: upper residual maturity of securities beyond one year (uniform from 1y).

Everything else (repricing bands, loan maturities, currency splits) is anchored to disclosure.
"""

from __future__ import annotations

import numpy as np
from scipy.optimize import least_squares

from . import analysis
from .book import build_specs
from .params import SCENARIOS
from .portfolio import generate_book

BOUNDS_LO = np.array([0.05, 0.30, 1.5])
BOUNDS_HI = np.array([1.00, 1.00, 30.0])
RESIDUAL_SCALE_IDR_BN = {"IDR": 2000.0, "USD": 200.0}
TARGET_ORDER = [("EVE", s) for s in SCENARIOS] + [("NII", "parallel_up"), ("NII", "parallel_down")]


def reported_targets(disclosed, ccy: str) -> np.ndarray:
    d = disclosed[(disclosed["entity"] == "Consolidated") & (disclosed["currency_block"] == ccy)]
    out = []
    for measure, scen in TARGET_ORDER:
        sel = d[(d["measure"] == measure) & (d["scenario"] == scen)]
        out.append(float(sel["value_loss_positive_idr_bn"].iloc[0]))
    return np.array(out)


def model_losses(inputs, ccy: str, x) -> np.ndarray:
    """Model loss-positive vector (IDR bn) in TARGET_ORDER for parameters x."""
    core, avg, upper = (float(v) for v in x)
    jis = inputs.macro.jisdor_idr_per_usd
    specs = build_specs(
        inputs.balance_lines,
        inputs.calibration,
        jis,
        bond_upper_years={"IDR": 10.0, "USD": 10.0, ccy: upper},
    )
    book = generate_book(specs)
    behaviour = {ccy: {"core_fraction": core, "avg_mat_fraction": avg}}
    lad = analysis.ladders_by_ccy(book, inputs.curves, behaviour)
    eve_res = analysis.eve_by_ccy(lad, inputs.curves, jis, inputs.macro.tier1_idr_bn)
    nii_res = analysis.nii_by_ccy(lad, inputs.curves, jis)
    vals = [-eve_res["idr_bn"][ccy][s] for s in SCENARIOS]
    vals += [-nii_res["idr_bn"][ccy]["parallel_up"], -nii_res["idr_bn"][ccy]["parallel_down"]]
    return np.array(vals)


def fit_currency(inputs, ccy: str, starts=((1.0, 1.0, 10.0), (0.3, 0.6, 5.0), (0.15, 0.5, 20.0))):
    target = reported_targets(inputs.disclosed, ccy)
    scale = RESIDUAL_SCALE_IDR_BN[ccy]

    def resid(x):
        return (model_losses(inputs, ccy, x) - target) / scale

    best = None
    for x0 in starts:
        sol = least_squares(
            resid, np.array(x0), bounds=(BOUNDS_LO, BOUNDS_HI), diff_step=1e-2, max_nfev=60
        )
        if best is None or sol.cost < best.cost:
            best = sol
    x = best.x
    model = model_losses(inputs, ccy, x)
    return {
        "core_fraction": float(x[0]),
        "avg_mat_fraction": float(x[1]),
        "bond_upper_years": float(x[2]),
        "cost": float(best.cost),
        "scale_idr_bn": scale,
        "bounds_hit": [bool(v) for v in (np.isclose(x, BOUNDS_LO) | np.isclose(x, BOUNDS_HI))],
        "rows": [
            {
                "measure": m,
                "scenario": s,
                "reported_loss_positive_idr_bn": float(t),
                "fitted_loss_positive_idr_bn": float(v),
                "residual_idr_bn": float(v - t),
            }
            for (m, s), t, v in zip(TARGET_ORDER, target, model)
        ],
    }


REGULATORY_MAX = {"core_fraction": 1.0, "avg_mat_fraction": 1.0}
UNCALIBRATED_BOND_UPPER_YEARS = 10.0


def fitted_params(inputs):
    """(behaviour dict, bond_upper dict) from the fitted file, or regulatory-max defaults."""
    f = inputs.fitted
    ccys = ("IDR", "USD")
    if not f:
        d = UNCALIBRATED_BOND_UPPER_YEARS
        return {c: dict(REGULATORY_MAX) for c in ccys}, {"IDR": d, "USD": d}
    beh = {
        c: {"core_fraction": f[c]["core_fraction"], "avg_mat_fraction": f[c]["avg_mat_fraction"]}
        for c in ccys
    }
    return beh, {c: f[c]["bond_upper_years"] for c in ccys}
