import json
from pathlib import Path

import pytest

from alm_irrbb.pipeline import build_summary

REQUIRED = [
    "project",
    "as_of",
    "generated_at",
    "units",
    "data_gaps",
    "repricing_gap",
    "delta_eve",
    "delta_eve_worst",
    "delta_nii_12m",
    "delta_nii_worst",
    "nmd",
    "bank",
]


@pytest.fixture(scope="module")
def summary(inputs):
    return build_summary(inputs)


def test_summary_contract(summary):
    for k in REQUIRED:
        assert k in summary
    assert summary["project"] == "alm-irrbb-repricing-engine" and summary["as_of"] == "2026-11-30"
    assert len(summary["repricing_gap"]["IDR"]) == 19
    assert set(summary["delta_eve"]["IDR"]) == set(summary["delta_eve"]["USD"])
    assert len(summary["delta_eve"]["IDR"]) == 6


def test_worst_is_max_of_combined_loss(summary):
    losses = [v["loss_idr_bn"] for v in summary["delta_eve"]["combined_loss"].values()]
    assert summary["delta_eve_worst"]["loss_idr_bn"] == pytest.approx(max(losses))


def test_case_mitigants_reduce_risk(summary):
    c = summary["case_study"]
    assert c["before"]["nim_change_bps"] < c["after_irs"]["nim_change_bps"] < 0
    assert c["after_both"]["worst_loss_pct_tier1"] < c["before"]["worst_loss_pct_tier1"]
    assert -38 < c["before"]["nim_change_bps"] < -30
    assert c["before"]["worst_loss_pct_tier1"] < 0.15  # close to, but inside, the outlier line
    assert {15.0, 20.0} <= {g["tenor_years"] for g in c["irs_tenor_grid"]}
    assert c["irs_choice"]["tenor_years"] < 20.0  # optimum is interior to the grid


def test_committed_summary_matches_engine(summary):
    path = Path(__file__).resolve().parents[1] / "outputs" / "summary.json"
    if not path.exists():
        pytest.skip("run scripts/run_pipeline.py first")
    saved = json.loads(path.read_text())
    assert saved["delta_eve_worst"]["loss_idr_bn"] == pytest.approx(
        summary["delta_eve_worst"]["loss_idr_bn"]
    )


def test_usd_signs_agree_with_disclosure(summary):
    rows = [r for r in summary["reported_vs_model"]["rows"] if r["currency"] == "USD"]
    assert all(r["same_sign"] for r in rows)


def test_hedge_total_is_in_summary(summary):
    c = summary["case_study"]
    want = (
        c["irs_choice"]["carry_cost_idr_bn_per_year"]
        + c["conversion"]["concession_cost_idr_bn_per_year"]
    )
    assert c["hedge_cost_total_idr_bn_per_year"] == pytest.approx(want)


def test_calibrated_signs_agree_and_residuals_small(summary):
    r = summary["reported_vs_model"]
    assert r["all_signs_agree"]
    assert (
        r["max_abs_residual_idr_bn"]["IDR"] < 0.1 * r["reported_worst_eve_loss_idr_bn"] * 1.0 + 1000
    )


def test_uncalibrated_run_reported(summary):
    unc = summary["reported_vs_model"]["uncalibrated_regulatory_max_nmd"]
    idr = [r for r in unc["rows"] if r["currency"] == "IDR"]
    assert any(not r["same_sign"] for r in idr)


def test_fitted_parameters_within_bounds(inputs):
    for c in ("IDR", "USD"):
        f = inputs.fitted[c]
        assert 0.05 <= f["core_fraction"] <= 1.0
        assert 0.30 <= f["avg_mat_fraction"] <= 1.0
        assert 1.5 <= f["bond_upper_years"] <= 30.0


def test_fitted_file_reproduces_recorded_losses(inputs):
    import numpy as np

    from alm_irrbb.fit import model_losses

    f = inputs.fitted["IDR"]
    x = (f["core_fraction"], f["avg_mat_fraction"], f["bond_upper_years"])
    got = model_losses(inputs, "IDR", x)
    want = np.array([r["fitted_loss_positive_idr_bn"] for r in f["rows"]])
    assert got == pytest.approx(want, rel=1e-6, abs=1e-3)


def test_case_parameters_are_sourced():
    from alm_irrbb.case_study import CASE, sourced_parameters

    p = sourced_parameters()
    assert p["fixed_loan_share"] == pytest.approx(810_381_102 / 1_583_765_970)
    assert p["hike_dec"] == pytest.approx(0.0225)
    assert CASE["fixed_loan_share"] == p["fixed_loan_share"] and CASE["hike_dec"] == p["hike_dec"]
