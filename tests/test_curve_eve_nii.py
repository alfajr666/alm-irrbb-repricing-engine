import numpy as np
import pytest

from alm_irrbb import buckets, eve, nii
from alm_irrbb.curve import bootstrap_par_curve, flat_curve
from alm_irrbb.params import SHOCK_SIZES, ShockSizes


def test_bootstrap_reprices_par_bond(inputs):
    for ccy, cv in inputs.curves.items():
        nodes = inputs.curve_nodes[inputs.curve_nodes["ccy"] == ccy]
        row = nodes[nodes["tenor_years"] == 10.0].iloc[0]
        assert cv.par_rate(10.0) == pytest.approx(row["par_yield_dec"], abs=1e-9)


def test_discount_factors_decreasing_in_unit_interval(inputs):
    t = np.linspace(0.01, 30, 300)
    for cv in inputs.curves.values():
        d = cv.df(t)
        assert np.all(d > 0) and np.all(d <= 1) and np.all(np.diff(d) < 0)


def test_flat_par_curve_gives_flat_zero():
    cv = bootstrap_par_curve([1, 2, 5, 10], [0.05] * 4, "XXX", freq=2)
    # semiannual 5% par -> cc rate 2*ln(1.025)
    assert cv.zero(5.0) == pytest.approx(2 * np.log(1.025), abs=2e-4)


def test_golden_delta_eve_single_flow():
    cv = flat_curve(0.05)
    cf = np.zeros(19)
    cf[10] = 100.0  # bucket 11, midpoint 4.5y
    sizes = ShockSizes(0.02, 0.03, 0.015)
    got = eve.delta_eve(cf, np.zeros(19), cv, "parallel_up", sizes)
    want = 100 * (np.exp(-0.07 * 4.5) - np.exp(-0.05 * 4.5))
    assert got == pytest.approx(want, rel=1e-12)


def test_delta_eve_sign_asset_loses_when_rates_rise():
    cv = flat_curve(0.05)
    cf = np.zeros(19)
    cf[12] = 50.0
    assert eve.delta_eve(cf, np.zeros(19), cv, "parallel_up", SHOCK_SIZES["IDR"]) < 0
    assert eve.delta_eve(np.zeros(19), cf, cv, "parallel_up", SHOCK_SIZES["IDR"]) > 0


def test_eve_floor_limits_down_shock():
    cv = flat_curve(0.01)
    cf = np.zeros(19)
    cf[10] = 100.0
    dn = eve.delta_eve(cf, np.zeros(19), cv, "parallel_down", SHOCK_SIZES["IDR"])
    want = 100 * (1.0 - np.exp(-0.01 * 4.5))  # shocked rate floored at 0
    assert dn == pytest.approx(want, rel=1e-12)


def test_aggregation_sums_losses_only():
    d = {
        "IDR": {
            s: -10.0
            for s in (
                "parallel_up",
                "parallel_down",
                "steepener",
                "flattener",
                "short_up",
                "short_down",
            )
        },
        "USD": {
            s: 4.0
            for s in (
                "parallel_up",
                "parallel_down",
                "steepener",
                "flattener",
                "short_up",
                "short_down",
            )
        },
    }
    d["USD"]["steepener"] = -3.0
    agg = eve.aggregate_losses(d)
    assert agg["per_scenario"]["parallel_up"] == 10.0  # USD gain does not offset
    assert agg["per_scenario"]["steepener"] == 13.0
    assert agg["worst_scenario"] == "steepener" and agg["worst_loss"] == 13.0


def test_usd_conversion():
    assert eve.usd_mn_to_idr_bn(100.0, 18392.0) == pytest.approx(1839.2)


def test_golden_delta_nii():
    cv = flat_curve(0.05)
    a = np.zeros(19)
    a[2] = 1000.0  # bucket 3, midpoint 0.1667
    got = nii.delta_nii_12m(a, np.zeros(19), cv, 0.01)
    assert got == pytest.approx(1000 * 0.01 * (1 - 0.1667), rel=1e-12)


def test_nii_ignores_beyond_horizon_and_signs():
    cv = flat_curve(0.05)
    a = np.zeros(19)
    a[8] = 500.0
    assert nii.delta_nii_12m(a, np.zeros(19), cv, 0.04) == 0.0
    b = np.zeros(19)
    b[1] = 100.0
    assert nii.delta_nii_12m(np.zeros(19), b, cv, 0.04) < 0


def test_nii_floor():
    cv = flat_curve(0.01)
    a = np.zeros(19)
    a[0] = 100.0
    got = nii.delta_nii_12m(a, np.zeros(19), cv, -0.04)
    assert got == pytest.approx(100 * (-0.01) * (1 - 0.0028), rel=1e-12)


def test_midpoints_discount_helper():
    assert buckets.MIDPOINTS[10] == 4.5


def test_bucketed_delta_eve_close_to_exact_time_delta_eve(inputs):
    """Midpoint slotting biases base values; the dEVE error stays under 2% of dEVE."""
    from alm_irrbb import cashflows
    from alm_irrbb.shocks import shocked_rate

    cv = inputs.curves["IDR"]
    par = cashflows.par_rate_lookup(cv)
    rng = np.random.default_rng(7)
    times, flows, notional = [], [], 0.0
    for t in rng.uniform(1, 15, 40):
        a, p, i = cashflows.fixed_flows(100.0, t, par(t), "bullet")
        times.append(a)
        flows.append(p + i)
        notional += 100.0
    tt, cf = np.concatenate(times), np.concatenate(flows)
    bk = buckets.allocate(tt, cf)
    sizes = SHOCK_SIZES["IDR"]
    from alm_irrbb.shocks import shock_vector

    for scen in ("parallel_up", "parallel_down", "steepener", "short_up"):
        d = shock_vector(scen, tt, sizes)
        z = cv.zero(tt)
        exact = float((cf * (np.exp(-shocked_rate(z, d) * tt) - np.exp(-z * tt))).sum())
        approx = eve.delta_eve(bk, np.zeros(19), cv, scen, sizes)
        assert abs(approx - exact) < 0.02 * abs(exact)
        assert abs(approx - exact) < 0.002 * notional  # under 0.2% of notional


def test_bullet_base_value_error_from_midpoint_slotting(inputs):
    from alm_irrbb import cashflows

    cv = inputs.curves["IDR"]
    par = cashflows.par_rate_lookup(cv)
    a, p, i = cashflows.fixed_flows(100.0, 5.0, par(5.0), "bullet")
    bucketed = eve.pv_buckets(buckets.allocate(a, p + i), cv)
    exact = float(((p + i) * cv.df(a)).sum())
    assert 1.0 < bucketed - exact < 5.0  # principal at 5.0y is discounted at 4.5y
