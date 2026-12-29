"""Task 0891b: the 4 t, 17 m telehandler drawn after a real one – limits, sizes, what moves, and that nothing runs through the boom (no Blender scene)."""
import functools
import math

import bpy  # noqa: F401 – brings mathutils
import numpy as np
import pytest

from fresing_render.core.vehicles import looks, machine_kit as K
from fresing_render.core.vehicles.machine_looks import telehandler_site as T

LIMITS = {"close": 200000, "near": 60000, "light": 6000}


@functools.lru_cache(maxsize=12)
def made(level, only=None, **pose):
    return K.machine("telehandler_site", level, **pose, **({"only": only} if only else {}))


def points(m, *names, node=None):
    return np.concatenate([p.V for p in m.parts if p.name in names and (node is None or p.node == node)])


@pytest.mark.parametrize("level", LIMITS)
def test_limits_and_sizes(level):
    m = made(level)
    assert K.triangles(m.parts) <= LIMITS[level]
    assert {p.mat for p in m.parts} <= set(looks.KEYS)
    for p in m.parts:
        assert np.isfinite(p.V).all() and len(p.N) == len(p.V) and p.T.max() < len(p.V), p.name
        assert np.allclose(np.linalg.norm(p.N, axis=1), 1, atol=2e-3), p.name
    V = np.concatenate([p.V for p in m.parts])
    assert abs(V[:, 2].min()) < .03 and abs(points(m, "CAB")[:, 2].max() - 2.69) < .02
    assert abs(np.ptp(points(m, "TYRE", "TYRE BLOCK")[:, 1]) - 2.44) < .03


def test_what_moves_is_a_part_of_its_own():
    m = made("light")
    assert {"body", "boom", "boom_2", "boom_3", "boom_4", "carriage", "leg_l", "leg_r", "lift_ram", "lift_rod", "wheel_fl", "wheel_fr", "wheel_rl", "wheel_rr"} <= {p.node for p in m.parts}
    assert all(a.steered and a.driven for a in m.axles)


@pytest.mark.parametrize("lift", (0.0, 0.3, 1.0))
def test_the_forks_stay_level(lift):
    f = [p for p in made("near", "head", lift=lift, reach=lift).parts if p.name == "FORK"]
    low = [p for p in made("near", "head").parts if p.name == "FORK"]
    assert len(f) == 2 and np.allclose(np.ptp(f[0].V, axis=0), np.ptp(low[0].V, axis=0), atol=1e-6)


def test_height_and_reach_are_the_sheets():
    up = [p for p in made("near", "head", lift=1.0, reach=1.0).parts if p.name == "FORK"]
    assert abs(min(p.V[:, 2].min() for p in up) - 16.7) < .05
    out = max(points(made("near", "head", lift=k, reach=1.0), "FORK")[:, 0].min() for k in (.06, .07, .08))
    assert abs(out + .6 - T.R - 12.5) < .1


@pytest.mark.parametrize("reach", (0.0, 1.0))
def test_the_sections_still_hold_each_other(reach):
    m = made("near", "boom", reach=reach)
    along = lambda n: (points(m, "BOOM", node=n) - [T.PIVOT[0], 0, T.PIVOT[1]]) @ [math.cos(math.radians(T.DOWN)), 0, math.sin(math.radians(T.DOWN))]          # noqa: E731
    for a, b in (("boom", "boom_2"), ("boom_2", "boom_3"), ("boom_3", "boom_4")):
        assert along(a).max() - along(b).min() > .60, (a, b)
        assert np.ptp(points(m, "BOOM", node=a)[:, 1]) > np.ptp(points(m, "BOOM", node=b)[:, 1]) + .03


def test_one_cylinder_can_lift_it_and_clears_the_boom():
    """The lifting cylinder once ran through the boom's floor at full height: only the low pose had been looked at."""
    long = []
    for k in range(21):
        a = T.DOWN + (T.UP - T.DOWN) * k / 20
        turn = math.radians(a - T.DOWN)
        b, p = np.array(T.LIFT_B), np.array(T.PIVOT)
        c, s = math.cos(turn), math.sin(turn)
        b = p + np.array([[c, -s], [s, c]]) @ (b - p)
        a0 = np.array(T.LIFT_A)
        long.append(float(np.linalg.norm(b - a0)))
        d = math.radians(a)
        for t in np.linspace(0, .85, 40):                                       # on the cylinder's middle line: how far under the boom's floor
            q = a0 + (b - a0) * t - p
            if q @ [math.cos(d), math.sin(d)] > -.10:
                under = q @ [math.sin(d), -math.cos(d)] + (T.AXIS - T.SECTION[0][1])
                assert under > .080, (round(a), round(float(t), 2), under)
    assert max(long) < 2 * min(long) - .20                                      # the rod fits in its cylinder


def test_the_stabilisers_stand_on_the_ground_and_fold_beside_the_boom():
    down, up = made("near", "legs", legs=1.0), made("near", "legs")
    assert abs(points(down, "LEG FOOT")[:, 2].min()) < .015
    assert abs(np.ptp(points(down, "LEG FOOT")[:, 1]) - 3.55) < .06
    assert points(up, "LEG FOOT")[:, 2].min() > 1.2 and np.abs(points(up, "LEG FOOT", "LEG PLATE")[:, 1]).max() < T.TR + T.W / 2 + .02
    for m in (down, up):                                                        # the ram's rod still reaches its pin
        assert points(m, "LEG RAM ROD")[:, 2].min() < points(m, "LEG RAM")[:, 2].max()


def test_the_look_lies_near_the_real_one():
    """The numbers of tools/machine_measure.py that the owner's page shows: outlines within 20 mm, glass within 30, sizes within 30."""
    import os
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
    import machine_measure as M
    d = M.telehandler()
    for what, _r, _o, off, _unit in d["glass"]:
        assert abs(off) <= (15 if "average" in what else 25 if "distance" in what else 30), (what, off)
    for what, _r, _o, off, _u in d["sizes"]:
        assert abs(off) <= 30, (what, off)
    deep = {w: v for w, _want, v in d["steps"]}
    assert 5 <= deep["Door pane behind the door's frame"] <= 15 and deep["Black grille behind the engine cover"] >= 15
    assert deep["Pocket for the tow pin, deep"] >= 80 and 0 <= deep["Mudguard beyond the tyre, outwards"] <= 30


def test_its_surfaces_stay_smooth():
    """The check of tasks/0885/SMOOTH.md: what is left is small, on seals, edges and where nobody looks (143 places when it was drawn)."""
    import os
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
    import smooth_check as C
    found = C.check(C.parts_of("telehandler_site", "close"))[0]
    assert len(found) <= 160, [q.text() for q in found[:10]]
    assert sum(q.piece == "ENGINE COVER" for q in found) <= 6


def test_the_hoses_to_the_boom_bend_like_hoses(monkeypatch):
    """Loops of 25 mm hose: no kink where they give, whatever the boom does."""
    loops, one = [], T._loop
    monkeypatch.setattr(T, "_loop", lambda *a: loops.append(one(*a)) or loops[-1])
    for lift in (0.0, .3, 1.0):
        K.machine("telehandler_site", "near", lift=lift, only="boom")
    assert len(loops) == 9
    for r in loops:
        d = np.diff(np.array(r), axis=0)
        n = np.linalg.norm(d, axis=1)
        turn = np.arccos(np.clip(np.einsum("ij,ij->i", d[1:], d[:-1]) / (n[1:] * n[:-1]), -1, 1))
        assert ((n[1:] + n[:-1]) / 2 / np.maximum(turn, 1e-4)).min() > .10
