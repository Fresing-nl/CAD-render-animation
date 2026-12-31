"""Task 0887c: the medium van (fresing_render/core/vehicles/vans_new/medium.py) – real glass and sizes, levels, lamps, every build, the choices of its nose."""
import pytest

import vans_short as S

KIND = "medium"
SPLIT_FROM = "test_vans_new"


def test_the_glass_is_the_real_one():
    S.the_glass_is_the_real_one(KIND)


@pytest.mark.parametrize("level,most,whole", S.MOST)
def test_a_level_keeps_its_limit(level, most, whole):
    S.a_level_keeps_its_limit(KIND, level, most, whole)


def test_the_outline_stays_from_far():
    S.the_outline_stays(KIND)


def test_a_pane_keeps_its_corners():
    S.a_pane_keeps_its_corners(KIND, ("WINDSCREEN", "DOOR GLASS", "REAR GLASS"))


def test_nothing_runs_through_a_recess():
    S.nothing_runs_through_a_recess(KIND, ("HANDLE BOWL", "PLATE BOWL", "TAIL LAMP BOWL", "DOOR RAIL"))


def test_it_is_built_of_pieces_and_has_every_lamp():
    S.built_of_pieces_with_every_lamp(KIND, ("BONNET", "WING", "BUMPER", "BUMPER LIP", "GRILLE", "GRILLE FRAME", "HEAD LAMP COVER", "FRONT DOOR", "DOOR WINDOW FRAME", "SLIDING DOOR", "DOOR RAIL",
                                             "TAILGATE", "WINDSCREEN", "WINDSCREEN EDGE", "COWL", "WIPER BLADE", "WHEEL ARCH LINER", "SEAT", "MIRROR"))


@pytest.mark.parametrize("size,wheelbase,long,high", (("l1 medium", 3.0, 4.904, 2.176), ("l2 low", 3.4, 5.304, 1.990), ("l2 medium", 3.4, 5.304, 2.176)))
def test_every_size_is_made_from_numbers(size, wheelbase, long, high):
    S.a_size(KIND, size, wheelbase, long, high)


@pytest.mark.parametrize("more", ("l2 crew", "l2 medium half", "l2 glazed side_door=both", "l2 chassis", "l2 chassis_crew", "l2 platform", "l1 side_door=none rear_doors=doors wall=window",
                                  "l2 medium rear_doors=glass"))
def test_every_build_is_made(more):
    S.a_build(KIND, more)


def test_the_nose_can_be_changed():
    S.the_nose_can_be_changed(KIND)
