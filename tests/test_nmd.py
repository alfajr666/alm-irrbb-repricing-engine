import numpy as np
import pytest

from alm_irrbb import buckets, nmd
from alm_irrbb.params import NMD_CATEGORIES


def test_caps_match_seojk_table():
    c = NMD_CATEGORIES
    assert (
        c["retail_transactional"].core_cap,
        c["retail_transactional"].avg_maturity_cap_years,
    ) == (0.9, 5.0)
    assert (
        c["retail_non_transactional"].core_cap,
        c["retail_non_transactional"].avg_maturity_cap_years,
    ) == (0.7, 4.5)
    assert (c["wholesale"].core_cap, c["wholesale"].avg_maturity_cap_years) == (0.5, 4.0)


@pytest.mark.parametrize("cat", list(NMD_CATEGORIES))
def test_core_share_cannot_exceed_cap(cat):
    cap = NMD_CATEGORIES[cat].core_cap
    nmd.split_core_noncore(100.0, cat, cap)
    with pytest.raises(ValueError):
        nmd.split_core_noncore(100.0, cat, cap + 0.01)


@pytest.mark.parametrize("cat", list(NMD_CATEGORIES))
def test_slotting_conserves_and_respects_maturity_cap(cat):
    vec = nmd.nmd_bucket_vector(1000.0, cat)
    cap = NMD_CATEGORIES[cat]
    assert vec.sum() == pytest.approx(1000.0)
    core_only = vec.copy()
    core_only[0] -= 1000.0 * (1 - cap.core_cap)
    assert buckets.mean_maturity_years(core_only) <= cap.avg_maturity_cap_years + 1e-6
    assert buckets.mean_maturity_years(core_only) == pytest.approx(
        cap.avg_maturity_cap_years, abs=1e-4
    )


def test_noncore_in_overnight_and_core_after_one_year():
    vec = nmd.nmd_bucket_vector(1000.0, "wholesale")
    assert vec[0] == pytest.approx(500.0)
    assert vec[1:6].sum() == 0.0
    assert vec[6:].sum() == pytest.approx(500.0)
    assert np.all(vec >= 0)


def test_unknown_category():
    with pytest.raises(ValueError):
        nmd.get_category("corporate")


def test_avg_maturity_override_respected_and_capped():
    vec = nmd.nmd_bucket_vector(1000.0, "retail_transactional", 0.5, 3.0)
    core = vec.copy()
    core[0] -= 500.0
    assert buckets.mean_maturity_years(core) == pytest.approx(3.0, abs=1e-4)
    with pytest.raises(ValueError):
        nmd.nmd_bucket_vector(1000.0, "retail_transactional", 0.5, 5.5)
