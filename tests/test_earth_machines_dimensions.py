"""Overall dimensions of each loader and dumper."""

SECS = 25      # until a run has recorded it (task 1022)
import pytest
import test_earth_machines as T

SPLIT_FROM = "test_earth_machines"


@pytest.mark.parametrize('kind,size', sorted(T.REAL))
def test_as_large_as_the_real_one(kind, size):
    T.as_large_as_the_real_one(kind, size)
