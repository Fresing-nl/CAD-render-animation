"""The side loader, the four-way, the one a lorry carries and the one that bends (task 0891c): what every truck must keep, ``truck_checks.py``."""
import sys
from pathlib import Path

import pytest

sys.path[:0] = [str(Path(__file__).parent)]
import truck_checks as C                                                                       # noqa: E402

SPLIT_FROM = "test_machine_trucks"


@pytest.mark.parametrize("kind", C.SPECIAL)
def test_from_afar_it_keeps_its_mast_and_forks_when_they_are_turned(kind):
    C.from_afar(kind)


@pytest.mark.parametrize("kind", C.SPECIAL)
def test_signs_and_names_lie_on_a_sheet(kind):
    C.signs(kind)


@pytest.mark.parametrize("kind", C.SPECIAL)
def test_with_its_dearest_load_it_stays_within_the_limits(kind):
    C.dearest(kind)


@pytest.mark.parametrize("name", C.starts(C.SPECIAL))
def test_a_ready_one_is_whole_at_every_level(name):
    C.whole(name)


@pytest.mark.parametrize("seed", C.POSES)
@pytest.mark.parametrize("kind", C.SPECIAL)
def test_nothing_stands_in_something_else(kind, seed):
    C.stands(kind, seed)
