import pytest

from alm_irrbb.data_io import load_inputs


@pytest.fixture(scope="session")
def inputs():
    return load_inputs()
