"""Mesh budgets at the three drawing levels."""

SECS = 233      # until a run has recorded it (task 1022)
import pytest
import test_earth_machines as T

SPLIT_FROM = "test_earth_machines"


@pytest.mark.parametrize('kind,size', sorted(T.REAL))
def test_no_piece_is_thinned(kind, size):
    T.no_piece_is_thinned(kind, size)
