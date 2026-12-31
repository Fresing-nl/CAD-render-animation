"""1017a. Compare the Normal and Traffic cabs with the drawings on main."""

SECS = 196      # until a run has recorded it (task 1022)
import functools

import pytest

from test_cab_full import K, KINDS, cab_prints, prints

SPLIT_FROM = "test_cab_full"


@functools.lru_cache(None)
def below(kind, size):
    return cab_prints.now(kind, (size,), ("near", "light"))


@pytest.mark.parametrize("kind", KINDS)
@pytest.mark.parametrize("level", ("near", "light"))
def test_nothing_changed_below(kind, level):
    """Against what stood there before this task (all sizes and levels: ``cab_prints.py``)."""
    was = prints()
    size = K.cabs()[kind].sizes[-1].id
    assert cab_prints.differs(was[f"{kind}/{size}/{level}"], below(kind, size)[f"{kind}/{size}/{level}"]) == []
