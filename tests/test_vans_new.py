"""Task 0887b: the vans drawn from measured outlines – the real sizes and glass, the levels' limits, pieces, lamps, all sizes (no Blender scene)."""
import importlib.util
import os

import bpy  # noqa: F401 – brings mathutils
import numpy as np
import pytest

from fresing_render.core.vehicles import looks, van_kit as K

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MADE: dict = {}


def van(size="medium_high", level="light"):
    if (size, level) not in MADE:
        MADE[size, level] = K.van("large", size, level)
    return MADE[size, level]


def body(m):
    return np.concatenate([p.V for p in m.parts if not p.name.startswith(("MIRROR", "AERIAL"))])


@pytest.fixture(scope="module")
def measured():
    spec = importlib.util.spec_from_file_location("van_measure", os.path.join(ROOT, "tools", "van_measure.py"))
    M = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(M)
    m, rows, _lines = M.measure("large")
    MADE["medium_high", "close"] = m
    return rows, M.steps(m)


def test_the_glass_and_the_outlines_are_the_real_ones(measured):
    """Within 30 mm, and 2° for a slope (his brief): windscreen, door window, belt line, lamp, grille, sides."""
    rows, _steps = measured
    assert sum(r[0].startswith(("Windscreen", "Upper", "Lower", "Bend", "Door", "Belt")) for r in rows) >= 18
    off = [r for r in rows if abs(r[3]) > (2 if r[4] == "°" else 30)]
    assert not off, off


def test_the_pieces_stand_before_and_behind_each_other(measured):
    """The depth rule (0885): what the table on the page says is so."""
    for what, want, got in measured[1]:
        low, _, high = want.replace("≥", "").partition("–")
        assert got >= float(low) and (not high or got <= float(high)), (what, want, got)


@pytest.mark.parametrize("level,most", (("close", 200000), ("near", 60000), ("light", 6000)))
def test_a_level_keeps_its_limit_and_the_outline(measured, level, most):
    m = van(level=level)
    assert .8 * most < K.triangles(m.parts) <= most
    a, b = body(m), body(van(level="light"))
    if level == "close":                                                                   # the measuring lets the van down on its springs, not its wheels
        a = a + [0, 0, .05]
    assert np.abs(a.max(0) - b.max(0)).max() < .03 and np.abs(a.min(0)[:2] - b.min(0)[:2]).max() < .03


@pytest.mark.parametrize("size,wheelbase,long,high", (("medium_high", 3.640, 5.986, 2.53), ("medium", 3.640, 5.986, 2.305), ("long_high", 4.490, 6.836, 2.53), ("long", 4.490, 6.836, 2.305),
                                                     ("longest_high", 4.490, 7.391, 2.53), ("longest", 4.490, 7.391, 2.305)))
def test_every_size_is_made_from_numbers(size, wheelbase, long, high):
    """Longer and higher in steps as sold; doors, screen and lamps stay the same pieces."""
    m, one = van(size), van("medium_high")
    V = body(m)
    assert abs(np.ptp(V[:, 0]) - long) < .03 and abs(m.axles[0].x - m.axles[1].x - wheelbase) < 1e-6
    assert abs(max(p.V[:, 2].max() for p in m.parts if p.name in ("BODY", "ROOF")) - high) < .02
    box = lambda v, n: np.concatenate([[p.V.min(0), p.V.max(0)] for p in v.parts if p.name == n]).round(2)       # noqa: E731
    for n in ("WINDSCREEN", "DOOR GLASS", "HEAD LAMP COVER"):
        assert np.abs(box(m, n) - box(one, n)).max() < .02, n


def test_it_is_built_of_its_own_pieces_and_has_every_lamp():
    m = van(level="near")
    names = {p.name for p in m.parts}
    for n in ("BONNET", "WING", "BUMPER", "BUMPER LOWER", "GRILLE", "GRILLE BLADE", "GRILLE FIN", "HEAD LAMP COVER", "HEAD LAMP REFLECTOR", "HEAD LAMP TRIM", "FRONT DOOR", "DOOR WINDOW FRAME", "DOOR HANDLE", "HANDLE BOWL",
              "SLIDING DOOR", "DOOR RAIL", "REAR DOOR", "REAR DOOR HINGE", "WINDSCREEN", "WINDSCREEN EDGE", "COWL", "WIPER BLADE", "SENSOR BOX", "WHEEL ARCH LINER", "SEAT", "MIRROR", "REAR STEP"):
        assert n in names, n
    kinds = {a.kind for a in m.lamps}
    assert {"dipped", "main", "daytime", "front_position", "indicator", "front_fog", "tail", "stop", "reversing", "rear_fog", "plate", "side_marker"} <= kinds
    ids = [a.name for a in m.lamps]
    assert len(ids) == len(set(ids))
    known = set(looks.PLAIN) | set(looks.GLASS) | set(looks.SPECIAL)
    assert {p.mat for p in m.parts} <= known


def test_a_wrong_size_or_level_is_said():
    with pytest.raises(ValueError, match="no size 'huge'"):
        K.van("large", "huge")
    with pytest.raises(ValueError, match="no level"):
        K.van("large", level="far")
