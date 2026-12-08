"""Book-level metrics: ladders, dEVE, dNII, aggregation, and comparison with disclosure."""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import eve, nii
from .cashflows import build_ladder, repricing_gap_table
from .params import SCENARIOS, SHOCK_SIZES

CCYS = ("IDR", "USD")
NII_SCENARIOS = ("parallel_up", "parallel_down")


def ladders_by_ccy(book: pd.DataFrame, curves: dict, behaviour: dict | None = None) -> dict:
    """behaviour: {ccy: {"core_fraction": x, "avg_mat_fraction": y}} (fractions of SEOJK caps)."""
    behaviour = behaviour or {}
    return {
        c: build_ladder(book[book["ccy"] == c].reset_index(drop=True), curves[c], behaviour.get(c))
        for c in CCYS
    }


def eve_by_ccy(ladders: dict, curves: dict, jisdor: float, tier1_idr_bn: float) -> dict:
    """dEVE per currency and scenario (shocked - base; negative = loss), plus aggregation."""
    out = {"by_ccy": {}, "idr_bn": {}}
    for c in CCYS:
        lad = ladders[c]
        native = eve.delta_eve_all(
            lad["assets_cf"], lad["liabilities_cf"], curves[c], SHOCK_SIZES[c]
        )
        out["by_ccy"][c] = native
        out["idr_bn"][c] = {
            s: (v if c == "IDR" else eve.usd_mn_to_idr_bn(v, jisdor)) for s, v in native.items()
        }
    agg = eve.aggregate_losses(out["idr_bn"])
    out["aggregate"] = agg
    out["worst_pct_tier1"] = agg["worst_loss"] / tier1_idr_bn
    out["tier1_idr_bn"] = tier1_idr_bn
    return out


def nii_by_ccy(ladders: dict, curves: dict, jisdor: float) -> dict:
    out = {"by_ccy": {}, "idr_bn": {}}
    for c in CCYS:
        lad = ladders[c]
        sizes = SHOCK_SIZES[c]
        native = {
            "parallel_up": nii.delta_nii_12m(
                lad["assets_rep"], lad["liabilities_rep"], curves[c], sizes.parallel_dec
            ),
            "parallel_down": nii.delta_nii_12m(
                lad["assets_rep"], lad["liabilities_rep"], curves[c], -sizes.parallel_dec
            ),
        }
        out["by_ccy"][c] = native
        out["idr_bn"][c] = {
            s: (v if c == "IDR" else eve.usd_mn_to_idr_bn(v, jisdor)) for s, v in native.items()
        }
    per = {s: sum(max(0.0, -d[s]) for d in out["idr_bn"].values()) for s in NII_SCENARIOS}
    worst = max(per, key=per.get)
    out["aggregate"] = {"per_scenario": per, "worst_scenario": worst, "worst_loss": per[worst]}
    return out


def gap_tables(ladders: dict) -> dict:
    return {
        c: repricing_gap_table(ladders[c]["assets_rep"], ladders[c]["liabilities_rep"])
        for c in CCYS
    }


def compare_with_disclosure(model_eve: dict, model_nii: dict, disclosed: pd.DataFrame) -> list:
    """Rows comparing model and BCA consolidated disclosure, in the loss-positive convention.

    BCA reports positive = loss. Model values are (shocked - base), so loss = -value.
    """
    rows = []
    d = disclosed[disclosed["entity"] == "Consolidated"]
    for c in CCYS:
        for s in SCENARIOS:
            rep = d[(d["currency_block"] == c) & (d["measure"] == "EVE") & (d["scenario"] == s)][
                "value_loss_positive_idr_bn"
            ]
            model = -model_eve["idr_bn"][c][s]
            rows.append(_row("EVE", c, s, model, float(rep.iloc[0])))
        for s in NII_SCENARIOS:
            rep = d[(d["currency_block"] == c) & (d["measure"] == "NII") & (d["scenario"] == s)][
                "value_loss_positive_idr_bn"
            ]
            model = -model_nii["idr_bn"][c][s]
            rows.append(_row("NII", c, s, model, float(rep.iloc[0])))
    return rows


def _row(measure, ccy, scenario, model_loss, reported_loss):
    return {
        "measure": measure,
        "currency": ccy,
        "scenario": scenario,
        "model_loss_positive_idr_bn": model_loss,
        "reported_loss_positive_idr_bn": reported_loss,
        "difference_idr_bn": model_loss - reported_loss,
        "same_sign": bool(np.sign(model_loss) == np.sign(reported_loss)),
    }
