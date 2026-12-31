"""Task 0887c: the electric van (fresing_render/core/vehicles/vans_new/electric.py) – real glass and sizes, levels, lamps, every build, the choices of its nose, two colours."""
import pytest

import vans_short as S
from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import paint

KIND = "electric"
SPLIT_FROM = "test_vans_new"


def test_the_glass_is_the_real_one():
    S.the_glass_is_the_real_one(KIND)


@pytest.mark.parametrize("level,most,whole", S.MOST)
def test_a_level_keeps_its_limit(level, most, whole):
    S.a_level_keeps_its_limit(KIND, level, most, whole)


def test_the_outline_stays_from_far():
    S.the_outline_stays(KIND)


def test_a_pane_keeps_its_corners():
    S.a_pane_keeps_its_corners(KIND, ("WINDSCREEN", "DOOR GLASS", "QUARTER GLASS", "REAR GLASS"))


def test_nothing_runs_through_a_recess():
    S.nothing_runs_through_a_recess(KIND, ("HANDLE BOWL", "PLATE BOWL", "TAIL LAMP BOWL", "DOOR RAIL"))


def test_it_is_built_of_pieces_and_has_every_lamp():
    S.built_of_pieces_with_every_lamp(KIND, ("BONNET", "WING", "BUMPER", "FACE PANEL", "AIR SLOT", "HEAD LAMP COVER", "FRONT DOOR", "DOOR WINDOW FRAME", "PILLAR COVER", "SLIDING DOOR", "DOOR RAIL",
                                             "TAILGATE", "WINDSCREEN", "WINDSCREEN EDGE", "COWL", "WIPER BLADE", "WHEEL ARCH LINER", "SEAT", "MIRROR"))
    assert not {p.name for p in S.van(KIND, level="near").parts} & {"GRILLE", "INTAKE", "EXHAUST", "FUEL TANK"}                      # a closed face, no engine


def test_the_long_one_is_made_from_numbers():
    S.a_size(KIND, "l2", 3.238, 4.962, 1.940)


@pytest.mark.parametrize("more", ("l1 crew", "l2 glazed", "l2 rear_doors=doors", "l1 rear_doors=glass side_door=both"))
def test_every_build_is_made(more):
    S.a_build(KIND, more)


def test_the_nose_can_be_changed():
    S.the_nose_can_be_changed(KIND)


def test_two_colours_part_under_the_glass():
    """The line between the two paints runs along the edge below the windows, not through the lamps or the door's window."""
    sp = V.change(V.new("van", design="van_electric"), paint={"scheme": "line", "c1": "RAL 9016", "c2": "RAL 6027", "c3": "RAL 9016"})
    got = paint.numbers(sp)
    assert 1.12 < got["p"][0] < 1.25 and got["a"] != got["c"], got
