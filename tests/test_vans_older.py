"""Task 0887d: the old working van – as large as the real one, its glass, the levels' limits, every size and build, the parts to choose."""

SECS = 464      # until a run has recorded it (task 1022)
import pytest

import older_vans as O


def test_it_is_as_large_as_the_real_one():
    O.as_large_as_the_real_one("old")


@pytest.mark.parametrize("level,most,whole", O.LEVELS)
def test_a_level_keeps_its_limit(level, most, whole):
    O.level_keeps_its_limit("old", level, most, whole)


@pytest.mark.parametrize("level,most", O.FAR)
def test_the_outline_stays_from_far(level, most):
    O.outline_stays_from_far("old", level, most)


@pytest.mark.parametrize("size,wheelbase,long,high", [q[1:] for q in O.SIZES if q[0] == "old"])
def test_every_size_is_made_from_numbers(size, wheelbase, long, high):
    O.size_is_made_from_numbers("old", size, wheelbase, long, high)


@pytest.mark.parametrize("more", [q[1] for q in O.BUILDS if q[0] == "old"])
def test_every_build_is_made(more):
    O.build_is_made("old", more)


def test_the_parts_to_choose():
    O.parts_to_choose("old")


def test_an_older_van_has_older_paint():
    """Dull and faded a little: the number goes with the vehicle, a new van has 0."""
    from fresing_render.core import vehicles as V
    from fresing_render.core.vehicles import paint
    much = {k: paint.numbers(V.new("van", design="van_" + k))["e1"][2] for k in ("large", "large_old", "old")}
    assert much["large"] == 0 < much["large_old"] < much["old"] <= 1
