"""End-to-end pipeline: processed data -> summary dict (consumed by scripts/run_pipeline.py)."""

from __future__ import annotations

from datetime import datetime, timezone

import pandas as pd

from . import analysis
from .book import build_specs
from .case_study import run_case
from .cashflows import CONTRACTUAL_BANDS, contractual_asset_bands
from .data_io import Inputs
from .fit import REGULATORY_MAX, UNCALIBRATED_BOND_UPPER_YEARS, fitted_params
from .params import CUTOFF, NMD_CATEGORIES, OUTLIER_THRESHOLD_TIER1, SCENARIOS, SHOCK_SIZES
from .portfolio import generate_book

BANK_NAME = "PT Bank Central Asia Tbk (consolidated)"

DATA_GAPS = [
    "BCA's latest IRRBB disclosure is as of 2026-06-30 (consolidated IRRBB is semiannual); the "
    "balance sheet and Tier 1 are 2026-09-30. The calibration and comparison mix the two dates.",
    "IDR short-end nodes (3M, 6M) are SRBI yields used as money-market proxies; the 6M node is "
    "the 2026-11-20 auction (not 2026-11-30). 1Y-30Y par yields are a secondary reprint of the "
    "PHEI IGSYC curve at the 2026-11-30 close.",
    "Currency split of placements, current accounts and the USD funding gap is not disclosed; "
    "the USD liquid pool is a derived plug.",
    "No securities maturity ladder, retail/wholesale deposit split or hedge book was retrievable; "
    "three behavioural parameters per currency are fitted to BCA's disclosed IRRBB "
    "(docs/DECISIONS.md).",
    "IndONIA at 2026-11-30 was not published on the BI page retrieved; not needed by the engine.",
]


def evaluate(inputs: Inputs, behaviour=None, bond_upper=None, curves=None):
    """Build the book and compute ladders, dEVE and dNII. Defaults to the fitted parameters."""
    fb, fu = fitted_params(inputs)
    behaviour = fb if behaviour is None else behaviour
    bond_upper = fu if bond_upper is None else bond_upper
    curves = curves or inputs.curves
    jis = inputs.macro.jisdor_idr_per_usd
    specs = build_specs(inputs.balance_lines, inputs.calibration, jis, bond_upper_years=bond_upper)
    book = generate_book(specs)
    ladders = analysis.ladders_by_ccy(book, curves, behaviour)
    eve_res = analysis.eve_by_ccy(ladders, curves, jis, inputs.macro.tier1_idr_bn)
    nii_res = analysis.nii_by_ccy(ladders, curves, jis)
    return book, ladders, eve_res, nii_res


def _band_check(inputs: Inputs, book: pd.DataFrame) -> dict:
    """Model vs disclosed repricing bands (shares of interest-bearing assets, 2026-09-30)."""
    rp = pd.read_csv(_raw_path("bca_repricing_and_maturity_2026-09-30.csv"))
    rp = rp[(rp["table"] == "repricing_gap") & (rp["side"] == "asset")]
    rp = rp[rp["band"] != "non_interest_bearing"]
    disc = {r.band: r.amount_idr_mn / 1000.0 for r in rp.itertuples()}
    d_tot = sum(disc.values())
    jis = inputs.macro.jisdor_idr_per_usd
    model = {k: 0.0 for k in CONTRACTUAL_BANDS}
    for c in analysis.CCYS:
        mult = 1.0 if c == "IDR" else jis / 1000.0
        for k, v in contractual_asset_bands(book[book["ccy"] == c]).items():
            model[k] += v * mult
    m_tot = sum(model.values())
    rows = []
    for k in CONTRACTUAL_BANDS:
        rows.append(
            {
                "band": k,
                "disclosed_idr_bn": disc[k],
                "disclosed_share": disc[k] / d_tot,
                "model_idr_bn": model[k],
                "model_share": model[k] / m_tot,
                "share_difference_pp": (model[k] / m_tot - disc[k] / d_tot) * 100.0,
            }
        )
    return {
        "note": "Disclosed table includes items outside the modelled scope (trading assets, "
        "funds); "
        "shares are compared, not amounts. Currencies combined at JISDOR.",
        "rows": rows,
    }


def _raw_path(name: str):
    from pathlib import Path

    return Path(__file__).resolve().parents[2] / "data" / "raw" / name


def _rows(inputs, eve_res, nii_res):
    return analysis.compare_with_disclosure(eve_res, nii_res, inputs.disclosed)


def _sensitivities(inputs: Inputs) -> dict:
    fb, fu = fitted_params(inputs)
    out = {"bond_upper_years": [], "core_fraction": [], "regulatory_max_nmd": {}}
    for hi in (1.5, 3.0, 5.0, 10.0, 20.0):
        up = dict(fu)
        up["IDR"] = hi
        _, _, e, _ = evaluate(inputs, bond_upper=up)
        out["bond_upper_years"].append(
            {
                "upper_years": hi,
                "idr_parallel_up_idr_bn": e["idr_bn"]["IDR"]["parallel_up"],
                "worst_scenario": e["aggregate"]["worst_scenario"],
                "worst_loss_idr_bn": e["aggregate"]["worst_loss"],
            }
        )
    for frac in (0.25, 0.5, 0.75, 1.0):
        beh = {c: dict(v) for c, v in fb.items()}
        beh["IDR"]["core_fraction"] = frac
        _, _, e, _ = evaluate(inputs, behaviour=beh)
        out["core_fraction"].append(
            {
                "idr_core_fraction_of_cap": frac,
                "idr_parallel_up_idr_bn": e["idr_bn"]["IDR"]["parallel_up"],
                "worst_scenario": e["aggregate"]["worst_scenario"],
                "worst_loss_idr_bn": e["aggregate"]["worst_loss"],
            }
        )
    reg = {c: dict(REGULATORY_MAX) for c in analysis.CCYS}
    ub = {"IDR": UNCALIBRATED_BOND_UPPER_YEARS, "USD": UNCALIBRATED_BOND_UPPER_YEARS}
    _, _, e, n = evaluate(inputs, behaviour=reg, bond_upper=ub)
    out["regulatory_max_nmd"] = {
        "definition": "core share and average maturity at the SEOJK caps; securities beyond 1y "
        "uniform on 1-10 years (uncalibrated)",
        "worst_scenario": e["aggregate"]["worst_scenario"],
        "worst_loss_idr_bn": e["aggregate"]["worst_loss"],
        "worst_loss_pct_tier1": e["aggregate"]["worst_loss"] / inputs.macro.tier1_idr_bn,
        "rows": _rows(inputs, e, n),
    }
    return out


def build_summary(inputs: Inputs) -> dict:
    book, ladders, eve_res, nii_res = evaluate(inputs)
    jis = inputs.macro.jisdor_idr_per_usd
    tier1 = inputs.macro.tier1_idr_bn
    gaps = analysis.gap_tables(ladders)
    fb, fu = fitted_params(inputs)

    repricing_gap = {
        c: [
            {
                "bucket": r.bucket,
                "assets": float(r.assets),
                "liabilities": float(r.liabilities),
                "gap": float(r.gap),
                "cumulative_gap": float(r.cumulative_gap),
            }
            for r in g.itertuples()
        ]
        for c, g in gaps.items()
    }
    delta_eve = {}
    for c in analysis.CCYS:
        delta_eve[c] = {
            s: {
                "value_native": eve_res["by_ccy"][c][s],
                "value_idr_bn": eve_res["idr_bn"][c][s],
                "pct_of_tier1": eve_res["idr_bn"][c][s] / tier1,
            }
            for s in SCENARIOS
        }
    agg = eve_res["aggregate"]
    delta_eve["combined_loss"] = {
        s: {"loss_idr_bn": v, "pct_of_tier1": v / tier1} for s, v in agg["per_scenario"].items()
    }
    worst_pct = agg["worst_loss"] / tier1
    delta_eve_worst = {
        "scenario": agg["worst_scenario"],
        "loss_idr_bn": agg["worst_loss"],
        "pct_of_tier1": worst_pct,
        "outlier_threshold_pct_of_tier1": OUTLIER_THRESHOLD_TIER1,
        "breaches_outlier_threshold": bool(worst_pct > OUTLIER_THRESHOLD_TIER1),
        "sign_convention": "delta_eve = EVE(shocked) - EVE(base); negative = loss. "
        "combined_loss and delta_eve_worst are loss-positive (SEOJK C.1.e).",
    }
    delta_nii = {
        c: {
            s: {"value_native": nii_res["by_ccy"][c][s], "value_idr_bn": nii_res["idr_bn"][c][s]}
            for s in analysis.NII_SCENARIOS
        }
        for c in analysis.CCYS
    }
    delta_nii["combined_loss"] = {
        s: {"loss_idr_bn": v} for s, v in nii_res["aggregate"]["per_scenario"].items()
    }
    delta_nii_worst = {
        "scenario": nii_res["aggregate"]["worst_scenario"],
        "loss_idr_bn": nii_res["aggregate"]["worst_loss"],
        "sign_convention": "delta_nii = NII(shocked) - NII(base) over 12 months; negative = loss.",
    }
    nmd = {
        c: {
            cat: {
                **info,
                "core_cap": NMD_CATEGORIES[cat].core_cap,
                "avg_maturity_cap_years": NMD_CATEGORIES[cat].avg_maturity_cap_years,
            }
            for cat, info in ladders[c]["nmd"].items()
        }
        for c in analysis.CCYS
    }
    rows = _rows(inputs, eve_res, nii_res)
    sens = _sensitivities(inputs)
    fitted = inputs.fitted or {}
    calibration = {
        "method": "bounded least squares, per currency, on BCA consolidated 2026-06-30 dEVE "
        "(6 scenarios) and dNII (2), loss-positive IDR bn, residuals scaled by "
        "2,000 (IDR) or 200 (USD) IDR bn",
        "date_mismatch": "targets 2026-06-30; book 2026-09-30",
        "parameters": {
            c: {
                "core_fraction_of_cap": fb[c]["core_fraction"],
                "core_avg_maturity_fraction_of_cap": fb[c]["avg_mat_fraction"],
                "securities_upper_years_beyond_1y": fu[c],
                "bounds_hit": fitted.get(c, {}).get("bounds_hit"),
                "cost": fitted.get(c, {}).get("cost"),
            }
            for c in analysis.CCYS
        },
        "bounds": {
            "core_fraction": [0.05, 1.0],
            "avg_mat_fraction": [0.30, 1.0],
            "securities_upper_years": [1.5, 30.0],
        },
        "rows": rows,
        "repricing_band_check": _band_check(inputs, book),
    }
    reported_vs_model = {
        "bank_disclosure_as_of": "2026-06-30",
        "model_book_as_of": "2026-09-30",
        "sign_convention": "loss-positive for both model and reported (BCA footnote: positive "
        "values in every scenario denote potential loss; EVE ratio and NII ratio both use it).",
        "model": "calibrated (fitted behavioural parameters)",
        "rows": rows,
        "max_abs_residual_idr_bn": {
            c: max(abs(r["difference_idr_bn"]) for r in rows if r["currency"] == c)
            for c in analysis.CCYS
        },
        "all_signs_agree": all(r["same_sign"] for r in rows),
        "model_worst_eve_loss_idr_bn": agg["worst_loss"],
        "model_worst_eve_scenario": agg["worst_scenario"],
        "reported_worst_eve_loss_idr_bn": 13761.956,
        "reported_worst_eve_pct_tier1_jun2026": 5.24,
        "reported_worst_nii_loss_idr_bn": 2216.85,
        "model_worst_nii_loss_idr_bn": nii_res["aggregate"]["worst_loss"],
        "uncalibrated_regulatory_max_nmd": sens["regulatory_max_nmd"],
        "explanation": [
            "Three behavioural parameters per currency are fitted to the same disclosure the "
            "model is compared with, so agreement is in-sample, not a validation.",
            "Uncalibrated, with core NMD at the SEOJK caps, the IDR book shows the opposite sign "
            "in four of six EVE scenarios and a 7x larger dNII: core deposits slotted at up to "
            "the cap lengthen liabilities and do not reprice within 12 months.",
            "The fit prefers a core share well below the cap and securities that mature "
            "soon after one year; both act as effective parameters that also absorb hedges, "
            "deposit pass-through and trading positions that are not modelled.",
            "Disclosure date (2026-06-30) and balance-sheet date (2026-09-30) differ.",
        ],
    }
    return {
        "project": "alm-irrbb-repricing-engine",
        "as_of": CUTOFF,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "units": {"idr": "IDR bn", "usd": "USD mn", "rates": "decimal"},
        "data_gaps": DATA_GAPS,
        "bank": {
            "name": BANK_NAME,
            "calibration": "balance sheet 2026-09-30 (Notes 12, 14, 19, 42, repricing table); "
            "IRRBB disclosure 2026-06-30; Tier 1 2026-09-30",
            "tier1_idr_bn": tier1,
            "jisdor_idr_per_usd": jis,
            "balance_sheet_modelled_idr_bn": {
                c: {
                    "assets": float(book[(book.ccy == c) & (book.side == "A")].notional.sum()),
                    "liabilities": float(book[(book.ccy == c) & (book.side == "L")].notional.sum()),
                }
                for c in analysis.CCYS
            },
            "n_contracts": int(len(book)),
        },
        "shock_sizes_bp": {
            c: {
                "parallel": SHOCK_SIZES[c].parallel_dec * 1e4,
                "short": SHOCK_SIZES[c].short_dec * 1e4,
                "long": SHOCK_SIZES[c].long_dec * 1e4,
            }
            for c in analysis.CCYS
        },
        "curve_inputs": {
            "IDR": {
                "as_of": "2026-11-30",
                "note": "PHEI IGSYC par yields 1Y-30Y (2026-11-30); SRBI 3M/6M proxies",
                "zero_cc_pct": {
                    str(t): float(inputs.curves["IDR"].zero(t) * 100) for t in (1, 5, 10, 20)
                },
            },
            "USD": {
                "as_of": "2026-11-30",
                "zero_cc_pct": {
                    str(t): float(inputs.curves["USD"].zero(t) * 100) for t in (1, 5, 10, 20)
                },
            },
            "bi_rate": {"value": inputs.macro.bi_rate_dec, "date": "2026-11-18"},
        },
        "repricing_gap": repricing_gap,
        "delta_eve": delta_eve,
        "delta_eve_worst": delta_eve_worst,
        "delta_nii_12m": delta_nii,
        "delta_nii_worst": delta_nii_worst,
        "nmd": nmd,
        "calibration": calibration,
        "reported_vs_model": reported_vs_model,
        "sensitivities": sens,
        "case_study": run_case(inputs),
    }
