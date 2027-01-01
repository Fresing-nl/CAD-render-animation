"""Clearance at the ends of the arms for the second size of each type."""

SECS = 116      # until a run has recorded it (task 1022)

import pytest
import test_earth_skids as T

SPLIT_FROM = "test_earth_skids"


@pytest.mark.parametrize('kind,size', sorted(T.REAL)[1::2])
def test_clear_of_itself_at_every_end(kind, size):
    T.clear_of_itself_at_every_end(kind, size)
