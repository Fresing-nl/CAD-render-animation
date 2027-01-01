"""Task 0887d: the large van ten years older – as large as the real one, its glass, the levels' limits."""

SECS = 434      # until a run has recorded it (task 1022)
import pytest

import older_vans as O


def test_it_is_as_large_as_the_real_one():
    O.as_large_as_the_real_one("large_old")


@pytest.mark.parametrize("level,most,whole", O.LEVELS)
def test_a_level_keeps_its_limit(level, most, whole):
    O.level_keeps_its_limit("large_old", level, most, whole)


@pytest.mark.parametrize("level,most", O.FAR)
def test_the_outline_stays_from_far(level, most):
    O.outline_stays_from_far("large_old", level, most)
