"""Both arms and the budget of each module."""

SECS = 138      # until a run has recorded it (task 1022)
import pytest
import test_earth_skids as T

SPLIT_FROM = "test_earth_skids"


@pytest.mark.parametrize('level', ['close', 'near', 'light'])
@pytest.mark.parametrize('kind,size', sorted(T.REAL))
def test_an_arm_on_each_side(kind, size, level):
    T.an_arm_on_each_side(kind, size, level)


@pytest.mark.parametrize('kind,size', sorted(T.REAL))
def test_no_piece_is_thinned(kind, size):
    T.no_piece_is_thinned(kind, size)
