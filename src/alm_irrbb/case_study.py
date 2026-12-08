"""Post 2 case: a fictional fixed-loan-heavy bank under a rate hike, with two mitigants.

Sourced (data/raw/case_calibration_sources.json, SOURCES.md rows C1-C2):
- fixed-rate share of loans: BRI, 30 Sep 2026 (the highest of the large Indonesian banks that
  publish the floating/fixed split; same definition as the BCA share);
- hike size: Bank Indonesia's 2022-23 tightening cycle, +225 bp.
The scale and book structure come from the BCA disclosure. The case-bank scale, the swap target,
the conversion fraction and the concession are labelled design assumptions (DESIGN_ASSUMPTIONS).
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from . import eve
from .analysis import ladders_by_ccy
from .fit import fitted_params
from .book import build_specs
from .hedges import convert_fixed_loans_to_floating, irs_carry_cost, irs_pay_fixed
from .nii import delta_nii_12m
from .params import SCENARIOS, SHOCK_SIZES
from .portfolio import generate_book

RAW_SOURCES = Path(__file__).resolve().parents[2] / "data" / "raw" / "case_calibration_sources.json"

DESIGN_ASSUMPTIONS = {
    "scale_vs_disclosure": 0.30,
    "casa_to_td_shift": 0.0,
    "irs_target_nii_reduction": 0.50,
    "irs_tenor_grid_years": (2.0, 3.0, 5.0, 7.0, 10.0, 15.0, 20.0),
    "conversion_fraction": 0.35,
    "conversion_concession_dec": 0.0015,
}


def sourced_parameters(path: Path = RAW_SOURCES) -> dict:
    """Fixed-loan share (BRI, 30 Sep 2026) and hike size (BI 2022-23 cycle) from raw sources."""
    src = json.loads(path.read_text())
    rows = src["bri_loans_by_repricing_2026_09_30"]["rows"].values()
    fixed = sum(r[3] for r in rows)
    total = sum(sum(r) for r in rows)
    return {
        "fixed_loan_share": fixed / total,
        "hike_dec": src["bi_tightening_cycle_2022_23"]["cumulative_bps"] / 1e4,
    }


CASE = {
    "name": "Bank Nusantara Sejahtera (fictional)",
    **DESIGN_ASSUMPTIONS,
    **sourced_parameters(),
}


def _metrics(
    book: pd.DataFrame,
    curves: dict,
    tier1_idr_bn: float,
    hike_dec: float,
    earning=None,
    behaviour=None,
) -> dict:
    lad = ladders_by_ccy(book, curves, behaviour)["IDR"]
    sizes = SHOCK_SIZES["IDR"]
    d_eve = eve.delta_eve_all(lad["assets_cf"], lad["liabilities_cf"], curves["IDR"], sizes)
    if earning is None:
        earning = float(book[(book["ccy"] == "IDR") & (book["side"] == "A")]["notional"].sum())
    nii_hike = delta_nii_12m(lad["assets_rep"], lad["liabilities_rep"], curves["IDR"], hike_dec)
    worst = min(d_eve, key=d_eve.get)
    return {
        "nii_hike_idr_bn": nii_hike,
        "nim_change_bps": nii_hike / earning * 1e4,
        "nii_parallel_up_idr_bn": delta_nii_12m(
            lad["assets_rep"], lad["liabilities_rep"], curves["IDR"], sizes.parallel_dec
        ),
        "nii_parallel_down_idr_bn": delta_nii_12m(
            lad["assets_rep"], lad["liabilities_rep"], curves["IDR"], -sizes.parallel_dec
        ),
        "delta_eve_idr_bn": d_eve,
        "worst_scenario": worst,
        "worst_loss_idr_bn": max(0.0, -d_eve[worst]),
        "worst_loss_pct_tier1": max(0.0, -d_eve[worst]) / tier1_idr_bn,
        "earning_assets_idr_bn": earning,
    }


def size_irs(
    book: pd.DataFrame,
    curves: dict,
    tenor_years: float,
    hike_dec: float,
    target: float,
    behaviour=None,
):
    """IRS notional that cuts the hike-scenario NII loss by `target` (linear in notional)."""
    base = ladders_by_ccy(book, curves, behaviour)["IDR"]
    base_nii = delta_nii_12m(base["assets_rep"], base["liabilities_rep"], curves["IDR"], hike_dec)
    unit = ladders_by_ccy(irs_pay_fixed("IDR", 1.0, tenor_years), curves, behaviour)["IDR"]
    per_unit = delta_nii_12m(unit["assets_rep"], unit["liabilities_rep"], curves["IDR"], hike_dec)
    return float(max(0.0, -base_nii) * target / per_unit)


def run_case(inputs, case: dict | None = None) -> dict:
    case = case or CASE
    beh, upper = fitted_params(inputs)
    jis = inputs.macro.jisdor_idr_per_usd
    specs = build_specs(
        inputs.balance_lines,
        inputs.calibration,
        jis,
        scale=case["scale_vs_disclosure"],
        fixed_loan_share=case["fixed_loan_share"],
        casa_to_td_shift=case["casa_to_td_shift"],
        bond_upper_years=upper,
    )
    book = generate_book(specs)
    tier1 = inputs.macro.tier1_idr_bn * case["scale_vs_disclosure"]
    curves = inputs.curves
    hike = case["hike_dec"]
    before = _metrics(book, curves, tier1, hike, None, beh)

    grid = []
    for tenor in case["irs_tenor_grid_years"]:
        n = size_irs(book, curves, tenor, hike, case["irs_target_nii_reduction"], beh)
        hedged = pd.concat([book, irs_pay_fixed("IDR", n, tenor)], ignore_index=True)
        m = _metrics(hedged, curves, tier1, hike, before["earning_assets_idr_bn"], beh)
        grid.append(
            {
                "tenor_years": tenor,
                "notional_idr_bn": n,
                "worst_loss_idr_bn": m["worst_loss_idr_bn"],
                "nim_change_bps": m["nim_change_bps"],
                "carry_cost_idr_bn_per_year": irs_carry_cost(curves["IDR"], n, tenor),
            }
        )
    best = min(grid, key=lambda g: g["worst_loss_idr_bn"])
    irs_book = pd.concat(
        [book, irs_pay_fixed("IDR", best["notional_idr_bn"], best["tenor_years"])],
        ignore_index=True,
    )
    after_irs = _metrics(irs_book, curves, tier1, hike, before["earning_assets_idr_bn"], beh)
    conv_book = convert_fixed_loans_to_floating(book, "IDR", case["conversion_fraction"])
    after_conv = _metrics(conv_book, curves, tier1, hike, before["earning_assets_idr_bn"], beh)
    converted = float(
        conv_book[conv_book["product"] == "loan_converted_floating"]["notional"].sum()
    )
    both_book = pd.concat(
        [conv_book, irs_pay_fixed("IDR", best["notional_idr_bn"], best["tenor_years"])],
        ignore_index=True,
    )
    after_both = _metrics(both_book, curves, tier1, hike, before["earning_assets_idr_bn"], beh)
    return {
        "bank": case["name"],
        "parameters": {k: (list(v) if isinstance(v, tuple) else v) for k, v in case.items()},
        "tier1_idr_bn": tier1,
        "hike_bp": hike * 1e4,
        "before": before,
        "irs_tenor_grid": grid,
        "irs_choice": best,
        "after_irs": after_irs,
        "after_conversion": after_conv,
        "after_both": after_both,
        "conversion": {
            "converted_notional_idr_bn": converted,
            "concession_cost_idr_bn_per_year": converted * case["conversion_concession_dec"],
        },
        "hedge_cost_total_idr_bn_per_year": best["carry_cost_idr_bn_per_year"]
        + converted * case["conversion_concession_dec"],
        "nmd_behaviour_used": beh["IDR"],
        "scenarios": list(SCENARIOS),
        "book_total_notional_idr": float(book[book["ccy"] == "IDR"]["notional"].sum()),
    }
