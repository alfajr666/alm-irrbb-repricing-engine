import numpy as np
import pandas as pd
import pytest

from alm_irrbb import analysis, cashflows
from alm_irrbb.book import build_specs, security_band_amounts
from alm_irrbb.hedges import convert_fixed_loans_to_floating, irs_pay_fixed
from alm_irrbb.pipeline import evaluate
from alm_irrbb.portfolio import generate_book
from alm_irrbb.schemas import BalanceLine, Calibration


@pytest.fixture(scope="module")
def book(inputs):
    return evaluate(inputs)[0]


def test_book_sums_to_sourced_aggregates(inputs, book):
    jis = inputs.macro.jisdor_idr_per_usd
    lines = inputs.balance_lines
    for ccy in ("IDR", "USD"):
        for side in ("A", "L"):
            target = lines[(lines.ccy == ccy) & (lines.side == side)]["amount_idr_bn"].sum()
            if ccy == "USD":
                target = target * 1000.0 / jis
            got = book[(book.ccy == ccy) & (book.side == side)]["notional"].sum()
            assert got == pytest.approx(target, rel=1e-4)  # spec: within 0.01%


def test_loans_and_deposits_match_disclosure_exactly(inputs, book):
    jis = inputs.macro.jisdor_idr_per_usd
    loans_idr = book[(book.ccy == "IDR") & book["product"].str.startswith("loan")]["notional"].sum()
    assert loans_idr == pytest.approx(984142.252, rel=1e-9)
    giro_usd = book[(book.ccy == "USD") & (book["product"] == "giro")]["notional"].sum()
    assert giro_usd == pytest.approx(64479.507 * 1000 / jis, rel=1e-9)


def test_seeded_generation_is_reproducible(inputs):
    s = build_specs(inputs.balance_lines, inputs.calibration, 18392.0, n_scale=0.1)
    pd.testing.assert_frame_equal(generate_book(s), generate_book(s))


def test_fixed_loan_share_calibration_value(inputs):
    assert 0.2 < inputs.calibration.fixed_loan_share < 0.3


def test_ladder_conserves_principal(inputs, book):
    for ccy in ("IDR", "USD"):
        lad = analysis.ladders_by_ccy(book, inputs.curves)[ccy]
        for side, key in (("A", "assets_rep"), ("L", "liabilities_rep")):
            total = book[(book.ccy == ccy) & (book.side == side)]["notional"].sum()
            assert lad[key].sum() == pytest.approx(total, rel=1e-9)


def test_fixed_flows_golden():
    t, p, i = cashflows.fixed_flows(120.0, 1.0, 0.12, "linear")
    assert p.sum() == pytest.approx(120.0)
    # month 1 interest 120 * 0.12 / 12 = 1.2; month 12 interest on 10 outstanding = 0.1
    assert i[0] == pytest.approx(1.2) and i[-1] == pytest.approx(0.1)
    t2, p2, i2 = cashflows.fixed_flows(100.0, 2.0, 0.06, "bullet")
    assert p2[-1] == 100.0 and i2.sum() == pytest.approx(12.0)


def test_floating_slotted_at_next_reset():
    t, p, i = cashflows.floating_flows(100.0, 0.1)
    assert t[0] == 0.1 and p[0] == 100.0 and i[0] == 0.0


def test_gap_table_cumulative():
    a = np.zeros(19)
    li = np.zeros(19)
    a[0], li[1], a[2] = 10.0, 4.0, 1.0
    g = cashflows.repricing_gap_table(a, li)
    assert g["cumulative_gap"].tolist()[:3] == [10.0, 6.0, 7.0]
    assert g["gap"].sum() == pytest.approx(7.0)


def test_irs_has_two_legs_and_zero_inception_value(inputs):
    sw = irs_pay_fixed("IDR", 100.0, 5.0)
    assert set(sw["side"]) == {"A", "L"}
    lad = cashflows.build_ladder(sw, inputs.curves["IDR"])
    from alm_irrbb import eve

    base = eve.eve(lad["assets_cf"], lad["liabilities_cf"], inputs.curves["IDR"])
    assert abs(base) < 6.0  # midpoint-discounting error of the bucket method, see METHODOLOGY


def test_conversion_conserves_notional(book):
    out = convert_fixed_loans_to_floating(book, "IDR", 0.4)
    loans_before = book[book["product"].str.startswith("loan") & (book.ccy == "IDR")]["notional"]
    loans_after = out[out["product"].str.startswith("loan") & (out.ccy == "IDR")]["notional"]
    assert loans_after.sum() == pytest.approx(loans_before.sum(), rel=1e-12)
    with pytest.raises(ValueError):
        convert_fixed_loans_to_floating(book, "IDR", 1.5)


def test_schema_rejects_bad_inputs():
    with pytest.raises(Exception):
        BalanceLine(key="x", ccy="EUR", side="A", amount_idr_bn=1.0, source_items="")
    with pytest.raises(Exception):
        Calibration(
            fixed_loan_share=0.2,
            loan_bullet_share=0.5,
            floating_reset_3m_weight=0.9,
            loan_maturity_bands=[{"lo_years": 0, "hi_years": 1, "weight": 0.5}],
            td_maturity_bands=[{"lo_years": 0, "hi_years": 1, "weight": 1.0}],
        )


def test_processed_data_validates(inputs):
    assert inputs.macro.jisdor_idr_per_usd == 18392.0
    assert inputs.macro.tier1_idr_bn == pytest.approx(275068.739)
    assert len(inputs.curve_nodes) == 14 + 15
    assert len(inputs.disclosed) == 32


def test_security_bands_conserve_and_follow_disclosed_shares(inputs):
    amounts = security_band_amounts(inputs.calibration, 100.0, 5.0, 300.0)
    assert sum(amounts.values()) == pytest.approx(300.0)
    assert all(v >= 0 for v in amounts.values())
    # more than half of securities sit beyond one year, as in the disclosed fixed-asset table
    assert amounts["gt_1y"] > 150.0


def test_contractual_bands_conserve_asset_principal(book):
    for ccy in ("IDR", "USD"):
        sub = book[book.ccy == ccy]
        bands = cashflows.contractual_asset_bands(sub)
        assert sum(bands.values()) == pytest.approx(
            sub[sub.side == "A"]["notional"].sum(), rel=1e-9
        )


def test_model_repricing_bands_track_disclosed_table(inputs):
    from alm_irrbb.pipeline import _band_check

    chk = _band_check(inputs, evaluate(inputs)[0])
    for r in chk["rows"]:
        assert abs(r["share_difference_pp"]) < 4.0, r
