import numpy as np
import pytest

from alm_irrbb import buckets
from alm_irrbb.params import (
    BUCKET_MIDPOINT_YEARS,
    SHOCK_SIZES,
    ShockSizes,
)
from alm_irrbb.shocks import shock_vector, shocked_rate


def test_19_buckets_and_midpoints_between_bounds():
    assert len(buckets.UPPER) == 19 and len(BUCKET_MIDPOINT_YEARS) == 19
    for lo, up, mid in zip(buckets.LOWER[1:-1], buckets.UPPER[1:-1], buckets.MIDPOINTS[1:-1]):
        assert lo < mid < up


def test_bucket_index_boundaries():
    assert buckets.bucket_index(0.0)[0] == 0
    assert buckets.bucket_index(1.0)[0] == 5  # (0.75, 1.0] is bucket 6
    assert buckets.bucket_index(1.0001)[0] == 6
    assert buckets.bucket_index(100.0)[0] == 18


def test_allocate_conserves_amount():
    rng = np.random.default_rng(1)
    t = rng.uniform(0, 40, 500)
    a = rng.uniform(1, 100, 500)
    assert buckets.allocate(t, a).sum() == pytest.approx(a.sum(), rel=1e-12)


def test_allocate_golden():
    v = buckets.allocate([0.5, 2.5, 30.0], [10.0, 20.0, 5.0])
    assert v[3] == 10.0 and v[8] == 20.0 and v[18] == 5.0


def test_uniform_weights_sum_to_one():
    assert buckets.uniform_interval_weights(1.0, 7.0).sum() == pytest.approx(1.0)


def test_shock_worked_example_from_seojk():
    # SEOJK D.3.d example: 100bp short and long, t = 3.5y: steepener +25.4bp, flattener -1.6bp.
    s = ShockSizes(0.01, 0.01, 0.01)
    assert shock_vector("steepener", 3.5, s)[()] * 1e4 == pytest.approx(25.4, abs=0.1)
    assert shock_vector("flattener", 3.5, s)[()] * 1e4 == pytest.approx(-1.6, abs=0.1)
    assert shock_vector("short_up", 3.5, s)[()] * 1e4 == pytest.approx(41.7, abs=0.1)


def test_parallel_and_short_signs_and_sizes():
    z = SHOCK_SIZES["IDR"]
    assert shock_vector("parallel_up", [1, 5], z).tolist() == [0.04, 0.04]
    assert shock_vector("parallel_down", [1], z)[0] == -0.04
    assert shock_vector("short_down", [0.0], z)[0] == pytest.approx(-0.05)
    assert abs(shock_vector("short_up", [40.0], z)[0]) < 1e-4


def test_tabel5_values():
    assert (SHOCK_SIZES["IDR"].parallel_dec, SHOCK_SIZES["IDR"].short_dec) == (0.04, 0.05)
    assert SHOCK_SIZES["IDR"].long_dec == 0.035
    assert (SHOCK_SIZES["USD"].parallel_dec, SHOCK_SIZES["USD"].short_dec) == (0.02, 0.03)
    assert SHOCK_SIZES["USD"].long_dec == 0.015


def test_floor_binds_at_zero():
    assert shocked_rate(0.01, -0.04) == 0.0
    assert shocked_rate(0.05, -0.04) == pytest.approx(0.01)


def test_unknown_scenario_rejected():
    with pytest.raises(ValueError):
        shock_vector("twist", [1.0], SHOCK_SIZES["IDR"])
