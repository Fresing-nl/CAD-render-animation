"""Task 0887b2: the small city van – the real sizes and glass, the levels' limits, its outline from far, recesses, lamps, all sizes (no Blender scene)."""
import numpy as np
import pytest

import test_vans_new as T
from fresing_render.core.vehicles import kit, looks, van_kit as K

SPLIT_FROM = "test_vans_new"
MADE: dict = {}


def van(size="", level="light", **more):
    k = (size, level, *sorted(more.items()))
    if k not in MADE:
        MADE[k] = T.SHEET.made("city", size, level, **more)
    return MADE[k]


@pytest.fixture(scope="module")
def measured():
    m, rows, _lines = T.MEASURE.measure("city")
    MADE["", "close"] = m
    return rows, T.MEASURE.own("city").steps(m)


def test_the_glass_and_the_outlines_are_the_real_ones(measured):
    """Within 30 mm, and 2° for a slope (his brief)."""
    rows, _steps = measured
    assert sum(r[0].startswith(("Windscreen", "Upper", "Door", "Belt")) for r in rows) >= 18
    off = [r for r in rows if abs(r[3]) > (2 if r[4] == "°" else 30)]
    assert not off, off


def test_the_pieces_stand_before_and_behind_each_other(measured):
    for what, want, got in measured[1]:
        low, _, high = want.replace("≥", "").partition("–")
        assert got >= float(low) and (not high or got <= float(high)), (what, want, got)


@pytest.mark.parametrize("level,most,whole", (("close", 145000, 200000), ("near", 50500, 60000), ("light", 9000, 12000), ("distant", 1000, 1500)))
def test_a_level_keeps_its_limit_and_the_size(measured, level, most, whole):
    m = van(level=level)
    assert .7 * most < T.itself(m) <= most and K.triangles(m.parts) <= whole
    a, b = T.body(m), T.body(van(level="near"))
    if level == "close":                                                                   # measured in the drawing's heights
        a = a + [0, 0, .062]
    assert np.abs(a.max(0) - b.max(0)).max() < .03 and np.abs(a.min(0)[:2] - b.min(0)[:2]).max() < .03


@pytest.mark.parametrize("level,most", (("light", 15), ("distant", 60)))
def test_the_outline_stays_from_far(level, most):
    got = T.MEASURE.outline_off(van(level="near"), van(level=level))
    assert max(got[s][1] for s in ("front", "front corner", "rear corner")) <= most, got
    assert max(q[2] for q in got.values()) < 60, got


def test_the_wipers_lie_on_the_glass():
    """The bonnet's rear edge stands higher than the windscreen's foot: looked at from the front they were laid on the bonnet."""
    m = van(level="near")
    back = min(p.V[:, 0].min() for p in m.parts if p.name == "BONNET")
    blades = [p for p in m.parts if p.name in ("WIPER BLADE", "WIPER ARM")]
    assert len(blades) >= 4 and back < -.10
    assert max(p.V[:, 0].max() for p in blades) < -.03


def test_a_thinned_handle_stays_a_handle():
    """At Normal the door handles came down to a few slanted triangles."""
    n = lambda level: sum(len(p.T) for p in van(level=level).parts if p.name == "DOOR HANDLE")                 # noqa: E731
    assert n("near") >= 250


@pytest.mark.parametrize("size,more", (("", {}), ("l2 side_door=both", {}), ("", {"rear_doors": "gate"}), ("l2", {"form": "crew"}), ("", {"form": "glazed"})))
def test_every_build(size, more):
    """No lining through a recess, all lamps, known materials, within the limit."""
    from mathutils.bvhtree import BVHTree
    m = van(size, "near", **more)
    assert T.itself(m) <= 50500 and K.triangles(m.parts) <= 60000
    lining = kit.join([p for p in m.parts if p.name in ("JOINT BACK", "INNER SHELL")])
    tree, seen = BVHTree.FromPolygons(lining.V.tolist(), lining.T.tolist()), set()
    for p in m.parts:
        if p.name in ("HANDLE BOWL", "PLATE BOWL", "TAIL LAMP BOWL", "DOOR RAIL"):
            for q in K.halves(p) if p.V[:, 1].min() < 0 < p.V[:, 1].max() else [p]:
                P = q.V[q.T]
                n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
                a = np.linalg.norm(n, axis=1)
                out = n.sum(0) / np.linalg.norm(n.sum(0))
                floor = (n @ out > .8 * a) & (a > 2e-5)
                if floor.sum() < 2:
                    continue
                seen.add(p.name)
                for c in P.mean(1)[floor]:
                    hit = tree.ray_cast((c + out * .001).tolist(), out.tolist(), .06)
                    assert hit[0] is None, (p.name, c.round(3), hit[3])
    assert {"HANDLE BOWL", "TAIL LAMP BOWL"} <= seen
    kinds = {a.kind for a in m.lamps}
    assert {"dipped", "main", "daytime", "front_position", "indicator", "front_fog", "tail", "stop", "reversing", "rear_fog", "plate"} <= kinds                      # (shorter than 6 m: no side marker lamps)
    ids = [a.name for a in m.lamps]
    assert len(ids) == len(set(ids))
    assert {p.mat for p in m.parts} <= set(looks.PLAIN) | set(looks.GLASS) | set(looks.SPECIAL)
