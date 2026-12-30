"""Every ready machine at every level: within its limits, and as large close up as from far away. Share 4 of 4 of what was one test in ``test_machine_frame`` (task 0891d)."""
import pytest
from test_machine_frame import STARTS, every_level

SPLIT_FROM = "test_machine_frame"


@pytest.mark.parametrize("i", list(STARTS)[3::4])
def test_triangles_and_one_size_at_every_level(i):
    every_level(i)
