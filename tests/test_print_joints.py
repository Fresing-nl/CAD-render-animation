"""Model for 3D printing (task 0871): joints that work in the print (core/print_joints.py). The room between the two
sides is measured here again, with this file's own moves."""

from __future__ import annotations

import math

import manifold3d as mf
import numpy as np
import pytest

from print_jobs import closed

from fresing_render.core import print_joints as pj
from fresing_render.core import print_solid as ps

M = mf.Manifold
D = math.radians


def box(a, b):
    return M.cube(tuple(np.subtract(b, a))).translate(a)


def turned(m, at, axis, angle):
    """Rodrigues, written out."""
    k = np.asarray(axis, float) / np.linalg.norm(axis)
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    R = np.eye(3) + math.sin(angle) * K + (1 - math.cos(angle)) * K @ K
    return m.transform(np.c_[R, np.asarray(at) - R @ np.asarray(at)])


def room(P, C, places) -> float:
    least = 9.0
    for c in places:
        assert (P ^ c).is_empty() or (P ^ c).volume() < 1e-4
        least = min(least, P.min_gap(c, 9.0))
    return least


def sound(*ms):
    for m in ms:
        assert closed(*ps.as_mesh(m)) and len([b for b in m.decompose() if b.volume() > 0.2]) == 1


BASE = box((-20, -8, 0), (20, 8, 6)) + box((-3, -6, 5.9), (3, -3.3, 13)) + box((-3, 3.3, 5.9), (3, 6, 13))
BOOM = box((-2, -3, 8), (60, 3, 13))
FRAME = box((-50, -10, 12), (50, 10, 18))


def boom(lo=0.0, hi=80.0, style="AUTO"):
    return pj.Link("Boom", "TURN", (0, 0, 10), (0, -1, 0), 0, 1, D(lo), D(hi), style)


@pytest.mark.parametrize("pin", ("SCREW", "FILAMENT", "ROD", "PLACE"))
def test_a_boom_lifts_with_every_pin(pin):
    gap = 0.3 if pin == "PLACE" else 0.2
    made, P, C = pj.make(boom(), BASE, BOOM, pj.Sizes(gap=gap, pin=pin))
    sound(P, C)
    assert made.style == "HINGE" and made.eye >= 4.5
    r = room(P, C, [turned(C, (0, 0, 10), (0, -1, 0), D(a)) for a in range(0, 81, 4)])
    assert r >= 0.5 * gap, r
    if pin != "PLACE":                                                  # the pin goes through both cheeks and the tongue
        # (a plain pin's hole ends blind on one side: it cannot fall through)
        rod = M.cylinder(60 if pin == "SCREW" else 9.5, 0.85, 0.85, 24, True).rotate((90, 0, 0)).translate((0, 0, 10))
        assert (rod ^ (P + C)).is_empty() or (rod ^ (P + C)).volume() < 0.6


def test_the_limits_are_stops():
    _m, P, C = pj.make(boom(0, 60), BASE, BOOM, pj.Sizes())
    beyond = turned(C, (0, 0, 10), (0, -1, 0), D(-9))
    assert not (P ^ beyond).is_empty() and (P ^ beyond).volume() > 0.05


def test_a_track_set_tilts_loosely_and_a_little_sideways():
    child = box((-16, -6, 0), (16, 6, 8)) + box((-3, -2, 7.9), (3, 2, 11.5))
    made, P, C = pj.make(pj.Link("Set", "TURN", (0, 0, 10), (0, 1, 0), 0, 1, D(-10), D(10), "LOOSE", D(4)), FRAME, child, pj.Sizes())
    sound(P, C)
    assert made.style == "LOOSE"
    places = [turned(turned(C, (0, 0, 10), (1, 0, 0), D(s)), (0, 0, 10), (0, 1, 0), D(a)) for a in (-10, -5, 0, 5, 10) for s in (-2, 0, 2)]
    assert room(P, C, places) > 0.05


@pytest.mark.parametrize("deg", (120, 180))
def test_a_crane_slews(deg):
    child = box((-10, -8, 18), (14, 8, 28))
    made, P, C = pj.make(pj.Link("Slew", "TURN", (0, 0, 18), (0, 0, 1), 0, 1, D(-deg), D(deg)), FRAME, child, pj.Sizes())
    sound(P, C)
    assert made.style == "TURNTABLE"
    assert room(P, C, [turned(C, (0, 0, 18), (0, 0, 1), D(a)) for a in range(-deg, deg + 1, 15)]) >= 0.1


def test_a_slide_has_its_travel():
    made, P, C = pj.make(pj.Link("Slide", "SLIDE", (20, 0, 10), (1, 0, 0), 0, 1, -5, 20), box((0, -5, 0), (60, 5, 10)),
                         box((10, -4, 10), (30, 4, 18)), pj.Sizes())
    sound(P, C)
    assert room(P, C, [C.translate((x, 0, 0)) for x in range(-5, 21, 5)]) >= 0.1


def test_too_small_says_the_scale_that_works():
    with pytest.raises(pj.TooSmall) as e:
        pj.make(pj.Link("Boom", "TURN", (0, 0, 3), (0, -1, 0), 0, 1, 0, D(80)), BASE.scale((0.3,) * 3), BOOM.scale((0.3,) * 3), pj.Sizes())
    assert 1.2 < e.value.factor < 4
