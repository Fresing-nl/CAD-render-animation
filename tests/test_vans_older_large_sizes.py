"""Task 0887d: the large van ten years older – every size and build, the parts to choose."""

SECS = 515      # until a run has recorded it (task 1022)
import pytest

import older_vans as O


@pytest.mark.parametrize("size,wheelbase,long,high", [q[1:] for q in O.SIZES if q[0] == "large_old"])
def test_every_size_is_made_from_numbers(size, wheelbase, long, high):
    O.size_is_made_from_numbers("large_old", size, wheelbase, long, high)


@pytest.mark.parametrize("more", [q[1] for q in O.BUILDS if q[0] == "large_old"])
def test_every_build_is_made(more):
    O.build_is_made("large_old", more)


def test_the_parts_to_choose():
    O.parts_to_choose("large_old")
