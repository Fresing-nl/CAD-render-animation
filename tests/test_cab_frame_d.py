"""More sizes for 1017q, with the same measurements."""
import pytest

from test_cab_frame import ALL, check_frame

SECS = 150  # First estimate until the run records this file.
SPLIT_FROM = "test_cab_frame"


@pytest.mark.parametrize("kind,size", ALL[15:19])
def test_frame(kind, size):
    check_frame(kind, size)
