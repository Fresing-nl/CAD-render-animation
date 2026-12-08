"""Task 0564: moving the 3D view where the pointer is – the maths (core/view_nav.py) and the key list's rows."""

import math
import random

import numpy as np
import pytest

from fresing_render.core import keys as core_keys
from fresing_render.core import view_nav as V

bpy = pytest.importorskip("bpy")
import mathutils  # noqa: E402 (comes with bpy)
Quaternion, Vector = mathutils.Quaternion, mathutils.Vector


def _rand_rot(rnd):
    q = Quaternion((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1)))
    q.normalize()
    return tuple(q)


def _matrix(q):
    """The turn's matrix in float64 by Rodrigues' formula (mathutils works in float32)."""
    w, x, y, z = q
    n = math.sqrt(w * w + x * x + y * y + z * z)
    w, x, y, z = w / n, x / n, y / n, z / n
    s = math.sqrt(max(1 - w * w, 0.0))
    if s < 1e-12:
        return np.eye(3)
    k = np.array([x, y, z]) / s
    a = 2 * math.atan2(s, w)
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K


def _view_coords(loc, rot, dist, p):
    """Where a world point is in the view (Blender: eye at loc + rot (0, 0, dist), looking along -z)."""
    m = _matrix(rot)
    e = np.array(loc, float) + m @ np.array([0, 0, dist])
    return Vector(tuple(m.T @ (np.array(p, float) - e)))


def _screen(loc, rot, dist, p, ortho=False):
    c = _view_coords(loc, rot, dist, p)
    if ortho:
        return (c.x / dist, c.y / dist)
    return (c.x / -c.z, c.y / -c.z)


def test_quaternion_helpers_match_mathutils():
    rnd = random.Random(1)
    for _ in range(50):
        a, b = _rand_rot(rnd), _rand_rot(rnd)
        v = (rnd.uniform(-5, 5), rnd.uniform(-5, 5), rnd.uniform(-5, 5))
        ab = np.array(V.q_mul(a, b))
        ref = np.array(tuple(Quaternion(a) @ Quaternion(b)))
        assert min(abs(ab - ref).max(), abs(ab + ref).max()) < 1e-5            # mathutils is float32
        assert abs(np.array(V.q_rotate(a, v)) - _matrix(a) @ np.array(v)).max() < 1e-9
        assert abs(np.array(V.q_matrix(a)) - _matrix(a)).max() < 1e-12


@pytest.mark.parametrize("ortho", [False, True])
def test_pivot_at_keeps_the_picture(ortho):
    """The pivot moves to the point's depth; the eye (perspective), the direction and the picture stay (< 1e-6 m)."""
    rnd = random.Random(2)
    for _ in range(200):
        rot = _rand_rot(rnd)
        loc = (rnd.uniform(-50, 50), rnd.uniform(-50, 50), rnd.uniform(-50, 50))
        dist = rnd.uniform(0.01, 300)
        e = V.eye(loc, rot, dist)
        f = V.forward(rot)
        side = V.q_rotate(rot, (rnd.uniform(-0.3, 0.3), rnd.uniform(-0.3, 0.3), 0.0))
        point = tuple(e[i] + f[i] * rnd.uniform(0.001, 500) + side[i] for i in range(3))
        got = V.pivot_at(loc, rot, dist, point, ortho)
        assert got is not None
        nloc, ndist = got
        others = [tuple(rnd.uniform(-60, 60) for _ in range(3)) for _ in range(5)] + [point]
        if ortho:
            assert ndist == dist
        else:
            assert (Vector(V.eye(nloc, rot, ndist)) - Vector(e)).length < 1e-6
            assert abs(ndist - V.depth_of(loc, rot, dist, point)) < 1e-6
            others = [p for p in others if _view_coords(loc, rot, dist, p).z < -1e-3]
        for p in others:
            a = _screen(loc, rot, dist, p, ortho)
            b = _screen(nloc, rot, ndist, p, ortho)
            assert abs(a[0] - b[0]) < 1e-6 and abs(a[1] - b[1]) < 1e-6
        # the new pivot lies on the view's middle line at the point's depth
        c = _view_coords(nloc, rot, ndist, nloc)
        assert abs(c.x) < 1e-6 and abs(c.y) < 1e-6


def test_pivot_behind_the_eye_is_refused():
    rot = (1.0, 0.0, 0.0, 0.0)                     # looks down -z
    assert V.pivot_at((0, 0, 0), rot, 5.0, (0.0, 0.0, 6.0)) is None
    assert V.pivot_at((0, 0, 0), rot, 5.0, (0.0, 0.0, 5.0)) is None


def test_min_step():
    assert V.min_step(0.0) == V.MIN_STEP_FLOOR
    assert V.min_step(9.0) == pytest.approx(0.09)                    # 1 % of a 9 m crane
    assert V.min_step(9.0, 0.2) == pytest.approx(0.02)              # a tenth of a 0.2 m part
    assert V.min_step(9.0, 0.004) == V.MIN_STEP_FLOOR               # never below 1 mm
    assert V.min_step(130.0, 50.0) == pytest.approx(1.3)            # never above 1 % of the model
    assert V.min_step(0.0, 5.0) == pytest.approx(0.5)               # the model's size not known yet: the part decides


def test_zoom_floor_keeps_the_eye_and_never_stalls():
    rnd = random.Random(3)
    for _ in range(50):
        rot = _rand_rot(rnd)
        loc = tuple(rnd.uniform(-5, 5) for _ in range(3))
        dist = rnd.uniform(1e-4, 0.05)
        nloc, ndist = V.zoom_floor(loc, rot, dist, 0.05)
        assert ndist == pytest.approx(0.05)
        assert (Vector(V.eye(nloc, rot, ndist)) - Vector(V.eye(loc, rot, dist))).length < 1e-9
    assert V.zoom_floor((1, 2, 3), (1, 0, 0, 0), 0.2, 0.05) == ((1, 2, 3), 0.2)       # far enough: unchanged
    assert V.zoom_floor((1, 2, 3), (1, 0, 0, 0), 0.01, 0.05, ortho=True) == ((1, 2, 3), 0.01)
    # a zoom that takes a sixth of the distance a tick (Blender's wheel) keeps moving the eye by >= step / 6
    loc, rot, dist, step = (0.0, 0.0, 0.0), (1.0, 0.0, 0.0, 0.0), 2.0, 0.01
    z = []
    for _ in range(200):
        loc, dist = V.zoom_floor(loc, rot, dist, step)
        e0 = V.eye(loc, rot, dist)
        dist /= 1.2
        z.append(e0[2] - V.eye(loc, rot, dist)[2])
    assert min(z) >= step / 6 - 1e-12


def test_empty_space_leaves_the_view():
    """No hit, far enough: the view's numbers are exactly the same (the view never jumps)."""
    loc, rot, dist = (1.0, 2.0, 3.0), _rand_rot(random.Random(4)), 7.0
    assert V.plan_zoom(loc, rot, dist, None, 9.0, 0.0, zoom_in=True) == (loc, dist)
    assert V.plan_zoom(loc, rot, dist, None, 9.0, 0.0, zoom_in=False) == (loc, dist)


def test_turn_about_keeps_the_point_on_the_screen():
    rnd = random.Random(5)
    for _ in range(100):
        rot0 = _rand_rot(rnd)
        loc0 = tuple(rnd.uniform(-5, 5) for _ in range(3))
        dist = rnd.uniform(0.5, 20)
        e = V.eye(loc0, rot0, dist)
        f = V.forward(rot0)
        side = V.q_rotate(rot0, (rnd.uniform(-1, 1), rnd.uniform(-1, 1), 0.0))
        pivot = tuple(e[i] + f[i] * rnd.uniform(0.2, 10) + side[i] for i in range(3))
        rot = V.turntable(rot0, rnd.uniform(-200, 200), rnd.uniform(-200, 200), math.radians(0.4))
        loc = V.turn_about(loc0, rot0, rot, pivot)
        a = _view_coords(loc0, rot0, dist, pivot)
        b = _view_coords(loc, rot, dist, pivot)
        assert (a - b).length < 1e-6


def test_turntable_is_blenders():
    """Sideways = about the world's z, up / down = about the view's horizon; no roll; back and forth comes home."""
    rot0 = tuple(mathutils.Euler((math.radians(60), 0, math.radians(30))).to_quaternion())
    sens = math.radians(0.4)
    r = V.turntable(rot0, 100, 0, sens)
    diff = Quaternion(r) @ Quaternion(rot0).inverted()
    axis, angle = diff.to_axis_angle()
    assert abs(abs(axis.z) - 1) < 1e-5 and angle == pytest.approx(100 * sens, abs=1e-5)
    r2 = V.turntable(r, -100, 0, sens)
    assert Quaternion(r2).rotation_difference(Quaternion(rot0)).angle < 1e-5
    r3 = V.turntable(rot0, 0, 50, sens)
    x_world = Quaternion(r3) @ Vector((1, 0, 0))
    assert abs(x_world.z) < 1e-5                                     # the horizon stays level
    assert Quaternion(r3).rotation_difference(Quaternion(rot0)).angle == pytest.approx(50 * sens, abs=1e-5)
    assert V.reverse_of(rot0) == 1.0
    upside_down = tuple(Quaternion(rot0) @ Quaternion((0, 0, 1), math.pi))
    assert V.reverse_of(upside_down) == -1.0


def test_trackball_from_the_middle():
    rect = (0, 0, 800, 600)
    rot0 = (1.0, 0.0, 0.0, 0.0)
    assert Quaternion(V.trackball(rot0, rect, (400, 300), (400, 300), 1.0)).angle < 1e-9
    r = V.trackball(rot0, rect, (400, 300), (500, 300), 1.0)
    assert Quaternion(r).angle > 0.1
    axis = Quaternion(r).axis
    assert abs(axis.y) > 0.99                                        # a sideways drag turns about the screen's up


def test_clip_near_keeps_a_fitting_value():
    assert V.clip_near(0.01, 5.0) == 0.01                           # 1/500 of the depth: fine
    assert V.clip_near(0.01, 200.0) == pytest.approx(2.0)           # far away: 1/20000 is too little precision
    assert V.clip_near(1.0, 0.5) == pytest.approx(0.005)            # close: a 1 m near clip would cut the part
    assert V.clip_near(0.01, 0.0) == 0.01
    assert V.clip_near(1e-9, 1e-4) == V.CLIP_NEAR_MIN


def test_clip_range_fits_the_model():
    near, far = V.clip_range(0.01, 1000.0, 9.0, 14.0)                # the crane: Blender's own values fit
    assert (near, far) == (0.01, 1000.0)
    near, far = V.clip_range(0.01, 1000.0, 130.0, 200.0)             # a 130 m ship from 200 m
    assert 0.135 <= near <= 6.75 and far >= 2 * (200 + 130)
    near, far = V.clip_range(0.01, 1000.0, 2000.0, 3000.0)           # a wind park
    assert far >= 10000 and near > 0.01


def test_frame_shows_the_box():
    mid, dist = V.frame((0, 0, 0), (2, 4, 6), 50.0)
    assert mid == (1, 2, 3)
    radius = math.sqrt(4 + 16 + 36) / 2
    assert dist * math.sin(math.atan(36 / 100)) == pytest.approx(radius * V.FRAME_MARGIN)


def test_the_double_click_and_home_cannot_be_given_to_a_function():
    own = {k: core_keys.own_key(k, {}) for k in core_keys.OWN}
    got = core_keys.check_new("measure", "MIDDLEMOUSE", {}, own, [])
    assert not got.ok and "middle mouse" in got.refusal.lower()
    got = core_keys.check_new("measure", "HOME", {}, own, [])
    assert not got.ok and "whole model" in got.refusal
    assert core_keys.check_new("measure", "HOME", {"ctrl": True}, own, []).ok
    assert all(v[0] != "fresing.view_whole" for v in core_keys.OWN.values())


def test_the_key_list_rows():
    bpy = pytest.importorskip("bpy")
    from fresing_render.blender import keys
    rows = keys._view_rows(bpy.context)
    text = [(r.what, r.key) for r in rows]
    assert ("Show the whole model", "Double-click middle mouse") in text
    assert ("Show the whole model", "Home (Blender's Frame All in Full access)") in text
    assert any("where the pointer is" in w and "Middle mouse drag" == k for w, k in text)
    assert any("where the pointer is" in w and "Mouse wheel" == k for w, k in text)
    assert not any(w == "Zoom to everything" for w, _k in text)
