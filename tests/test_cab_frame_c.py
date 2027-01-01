"""More sizes for 1017q, with the same measurements."""
import pytest

from test_cab_frame import ALL, check_frame

SECS = 185  # First estimate until the run records this file.
SPLIT_FROM = "test_cab_frame"


@pytest.mark.parametrize("kind,size", ALL[10:15])
def test_frame(kind, size):
    check_frame(kind, size)
