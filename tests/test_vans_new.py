"""Task 0887b: the vans drawn from measured outlines – the real sizes and glass, the levels' limits, pieces, lamps, all sizes (no Blender scene)."""
import importlib.util
import os

import bpy  # noqa: F401 – brings mathutils
import numpy as np
import pytest

from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import bake, kit, looks, van_kit as K

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MADE: dict = {}


def tool(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "tools", name + ".py"))
    M = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(M)
    return M


SHEET, MEASURE = tool("van_sheet"), tool("van_measure")


def van(size="l3 high", level="light"):
    if (size, level) not in MADE:
        MADE[size, level] = SHEET.made("large", size, level)
    return MADE[size, level]


def body(m):
    return np.concatenate([p.V for p in m.parts if not p.name.startswith(("MIRROR", "AERIAL")) and not p.node.startswith("wheel")])


def itself(m):
    """Triangles of the van without its wheels."""
    return sum(len(p.T) for p in m.parts if not p.node.startswith("wheel"))


@pytest.fixture(scope="module")
def measured():
    m, rows, _lines = MEASURE.measure("large", "l3 high")
    MADE["l3 high", "close"] = m
    return rows, MEASURE.steps(m)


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


@pytest.mark.parametrize("level,most,whole", (("close", 145000, 200000), ("near", 50500, 60000), ("light", 9000, 12000), ("distant", 1000, 1500)))
def test_a_level_keeps_its_limit_and_the_size(measured, level, most, whole):
    m = van(level=level)
    assert .7 * most < itself(m) <= most and K.triangles(m.parts) <= whole
    a, b = body(m), body(van(level="near"))
    if level == "close":                                                                   # the measuring lets the van down on its springs, not its wheels
        a = a + [0, 0, .05]
    assert np.abs(a.max(0) - b.max(0)).max() < .03 and np.abs(a.min(0)[:2] - b.min(0)[:2]).max() < .03


@pytest.mark.parametrize("level,most", (("light", 15), ("distant", 60)))
def test_the_outline_stays_from_far(level, most):
    """99 % of the outline's points (tasks/0885: one pixel at 25 and at 70 m is 10 and 27 mm); no hole one can look through. From the side the grille's and the
    intake's slats are left out of Traffic, which the front and the corners do not show."""
    got = MEASURE.outline_off(van(level="near"), van(level=level))
    assert max(got[s][1] for s in ("front", "front corner", "rear corner")) <= most, got
    assert max(q[2] for q in got.values()) < 60, got


@pytest.mark.parametrize("size,wheelbase,long,high", (("l3 low", 3.640, 5.986, 2.305), ("l3 high", 3.640, 5.986, 2.525), ("l4 high", 4.490, 6.836, 2.525), ("l4 extra_high", 4.490, 6.836, 2.733),
                                                     ("l5 high", 4.490, 7.391, 2.525), ("l5 extra_high", 4.490, 7.391, 2.733)))
def test_every_size_is_made_from_numbers(size, wheelbase, long, high):
    """Longer and higher in steps as sold (the roofs as drawn, half loaded); doors, screen and lamps stay the same pieces."""
    m, one = van(size), van()
    P = body(m)
    assert abs(np.ptp(P[:, 0]) - long) < .03 and abs(m.axles[0].x - m.axles[1].x - wheelbase) < 1e-6
    assert abs(max(p.V[:, 2].max() for p in m.parts if p.name in ("BODY", "ROOF")) - high) < .025
    box = lambda v, n: np.concatenate([[p.V.min(0), p.V.max(0)] for p in v.parts if p.name == n]).round(2)       # noqa: E731
    for n in ("WINDSCREEN", "DOOR GLASS", "HEAD LAMP COVER"):
        assert np.abs(box(m, n) - box(one, n)).max() < .02, n


@pytest.mark.parametrize("more", ("l3 crew", "l4 high half", "l4 high glazed side_door=both", "l3 chassis", "l4 chassis_crew twin", "l4 platform", "l3 side_door=none rear_doors=wide wall=none",
                                  "l3 rear_doors=doors wall=window battery"))
def test_every_build_is_made(more):
    """Every form, doors and walls: in Traffic, within the limit, nothing in the air behind a cab."""
    sp = SHEET.spec_of("large", more)
    m = bake.model(sp, "light")
    assert 3000 < K.triangles(m.parts) <= 12000
    if "chassis" in more:
        assert body(van(more)).min() > -9


@pytest.mark.parametrize("level", ("near", "light"))
def test_a_pane_keeps_its_corners(measured, level):
    """Thinning cut a corner of the rear windows: a black triangle."""
    def area(m, name):
        return sum(np.linalg.norm(np.cross(p.V[p.T[:, 1]] - p.V[p.T[:, 0]], p.V[p.T[:, 2]] - p.V[p.T[:, 0]]), axis=1).sum() / 2 for p in m.parts if p.name == name)
    for name in ("WINDSCREEN", "DOOR GLASS", "QUARTER GLASS", "REAR GLASS"):
        full = area(van(level="close"), name)
        assert abs(area(van(level=level), name) / full - 1) < (.02 if level == "near" else .06), (name, full)


def test_nothing_runs_through_a_recess():
    """Handles, plate, rail and lamps: between the bottom of a recess and the outside there is no lining (what drew a black shape through the plate's)."""
    from mathutils.bvhtree import BVHTree
    m = van(level="near")
    lining = kit.join([p for p in m.parts if p.name in ("JOINT BACK", "INNER SHELL")])
    tree = BVHTree.FromPolygons(lining.V.tolist(), lining.T.tolist())
    seen = set()
    for p in m.parts:
        if p.name in ("HANDLE BOWL", "PLATE BOWL", "TAIL LAMP BOWL", "DOOR RAIL"):
            for q in K.halves(p) if p.V[:, 1].min() < 0 < p.V[:, 1].max() else [p]:
                P = q.V[q.T]
                n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
                a = np.linalg.norm(n, axis=1)
                out = n.sum(0) / np.linalg.norm(n.sum(0))                                    # out of the recess
                floor = (n @ out > .8 * a) & (a > 2e-5)
                if floor.sum() < 2:                                                          # its walls are a part of their own
                    continue
                seen.add(p.name)
                for c in P.mean(1)[floor]:
                    hit = tree.ray_cast((c + out * .001).tolist(), out.tolist(), .06)
                    assert hit[0] is None, (p.name, c.round(3), hit[3])
    assert seen == {"HANDLE BOWL", "PLATE BOWL", "TAIL LAMP BOWL", "DOOR RAIL"}


def test_cutting_leaves_no_slit():
    """A point of one half in the middle of the other half's edge, a gap a hair wide and a crumb: sewn, the sheet has one border and no triangle over another."""
    P = np.array([(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0), (.5, .5, 0), (.50005, .50005, 0), (3, 3, 0), (3.001, 3, 0), (3, 3.001, 0)], float)
    T = np.array([(0, 1, 2), (0, 4, 3), (5, 2, 3), (6, 7, 8)])
    assert len(kit.loops(T)) > 1
    got = K.sewn(P, T)
    assert len(kit.loops(got)) == 1 and 4 <= len(got) <= 6
    Q = P[got]
    assert abs(np.linalg.norm(np.cross(Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0]), axis=1).sum() / 2 - 1) < 1e-3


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


def test_a_build_that_is_not_sold_is_said():
    with pytest.raises(ValueError, match="is not made with a low roof"):
        V.change(V.new("van", design="van_large"), length="l4", roof="low")
