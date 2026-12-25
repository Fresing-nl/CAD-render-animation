"""The camera path as an editable curve (task 0528, user tests M2): drag a point and the built camera follows at once;
Slow start / Slow stop ticks; a built camera step made into a curve; the 3D page's film follows the camera."""

import math
import os

import numpy as np
import pytest

from fresing_render.core import camera_path as P

HERE = os.path.dirname(__file__)
CRANE_A = os.path.join(HERE, "data", "test_crane_a.step")


# ---------------------------------------------------------------------------
# the fit (no Blender)
# ---------------------------------------------------------------------------

def _arc(n=101):
    t = np.linspace(0.0, math.pi, n)
    return np.c_[5 * np.cos(t), 5 * np.sin(t), 0.3 * t]


def test_fit_takes_few_points_and_keeps_close():
    s = _arc()
    pts, worst = P.fit(s)
    travel = np.linalg.norm(np.diff(s, axis=0), axis=1).sum()
    assert 3 <= len(pts) <= 12
    assert worst <= 0.005 * travel + 1e-9
    assert P.deviation(pts, s).max() == pytest.approx(worst, abs=1e-9)
    assert np.allclose(pts[0], s[0]) and np.allclose(pts[-1], s[-1])      # it starts and ends where the camera does


def test_fit_of_a_straight_line_is_its_two_ends():
    s = np.c_[np.linspace(0, 3, 50), np.zeros(50), np.zeros(50)]
    pts, worst = P.fit(s)
    assert len(pts) == 2 and worst < 1e-9


def test_fit_keeps_to_its_limit_and_tolerance():
    s = _arc()
    pts, _w = P.fit(s, tolerance=1e-6, most=5)
    assert len(pts) == 5
    tight, w = P.fit(s, tolerance=0.02)
    assert w <= 0.02 and len(tight) > len(P.fit(s)[0])


def test_fit_of_a_camera_that_stands_still_says_so():
    with pytest.raises(ValueError):
        P.fit(np.ones((30, 3)))


def test_fit_of_a_loop_back_to_its_start():
    t = np.linspace(0.0, 2 * math.pi, 120)
    s = np.c_[3 * np.cos(t), 3 * np.sin(t), np.zeros_like(t)]
    pts, worst = P.fit(s)
    assert len(pts) >= 4 and worst <= 0.005 * 2 * math.pi * 3 + 1e-6


# ---- task 0854d: an arc stays round ----

def _round_arc(deg, n=101, radius=130.0, tilt=0.0, smooth=True):
    """Keyed places on an arc, as Blender keeps them (32 bits), slow at both ends as a Smooth step."""
    p = np.linspace(0.0, 1.0, n)
    t = (p * p * (3 - 2 * p) if smooth else p) * math.radians(deg)
    s = np.c_[radius * np.cos(t), radius * np.sin(t) * math.cos(tilt), radius * np.sin(t) * math.sin(tilt) + 7.0]
    return s.astype(np.float32).astype(float)


def _out_of_round(line, middle, radius):
    return float(np.abs(np.linalg.norm(np.asarray(line) - middle, axis=1) / radius - 1.0).max())


@pytest.mark.parametrize("deg, points", [(90, 4), (180, 7), (270, 10), (360, 13), (-360, 13), (100, 5), (20, 3), (720, 25)])
@pytest.mark.parametrize("n", [21, 251])
def test_an_arc_stays_round_as_a_curve(deg, points, n):
    for radius, tilt in ((0.4, 0.0), (130.0, 0.0), (8.0, 0.7)):
        s = _round_arc(deg, n, radius, tilt)
        pts, at = P.arc_places(s)
        assert len(pts) == len(at) == points
        assert np.array_equal(pts[0], s[0]) and np.array_equal(pts[-1], s[-1]) and at[0] == 0 and at[-1] == n - 1
        for closed in {False, abs(deg) % 360 == 0}:                # (a loop: also when Closed loop is unticked)
            line = P.Path(pts, closed=closed, round_ends=True).dense
            assert _out_of_round(line, (0.0, 0.0, 7.0), radius) < 0.002          # asked: 0.5 %
    assert P.arc_places(s[::-1]) is not None


def test_the_ends_of_an_arc_go_on_round():
    s = _round_arc(90, radius=5.0)
    pts, _at = P.arc_places(s)
    plain, arc = P.Path(pts), P.Path(pts, round_ends=True)
    assert _out_of_round(plain.dense, (0, 0, 7), 5.0) > 0.01                     # (heading straight at the next point)
    first, last = arc.dense[1] - arc.dense[0], arc.dense[-1] - arc.dense[-2]
    assert first[1] / np.linalg.norm(first) > 0.999 and -last[0] / np.linalg.norm(last) > 0.999


def test_what_is_no_arc_is_fitted_as_before():
    t = np.linspace(0.0, 1.0, 80)
    a = _round_arc(120)
    for s in (np.c_[t, 2 * t, 0 * t], np.ones((30, 3)), np.c_[3 * np.cos(t * 5), 2 * np.sin(t * 5), 0 * t],
              np.c_[np.cos(t * 5), np.sin(t * 5), t], np.vstack([a, a[::-1]]), a[:3], _round_arc(5)):
        assert P.arc_places(s) is None


def test_round_ends_never_go_wild():
    """The points of such a curve are the user's to drag: on one line, back on themselves, a hairpin."""
    rng = np.random.default_rng(854)
    line = [(0, 0, 0), (1, 0, 0), (3, 0, 0)]
    assert np.allclose(P.Path(line, round_ends=True).dense, P.Path(line).dense)
    two = line[:2]
    assert np.array_equal(P.Path(two, round_ends=True).dense, P.Path(two).dense)
    odd = [[(0, 0, 0), (1, 0, 0), (0, 0, 0)], [(0, 0, 0), (5, 0, 0), (0.01, 0.001, 0)], [(0, 0, 0), (1, 0, 0), (0.5, 0, 0)]]
    for pts in odd + [rng.uniform(-10, 10, (k, 3)) for k in (3, 4, 6) for _ in range(100)]:
        pts = np.asarray(pts, dtype=float)
        path = P.Path(pts, round_ends=True)
        assert np.isfinite(path.dense).all() and path.length < 1.5 * P.Path(pts).length
        assert np.allclose(path.dense[0], pts[0]) and np.allclose(path.dense[-1], pts[-1])


def test_piece_of_a_line_segment():
    from fresing_render.blender import ops_camera_path as O
    assert [O.piece_of(i) for i in (0, 23, 24, 47, 48)] == [0, 0, 1, 1, 2]


# ---------------------------------------------------------------------------
# in Blender
# ---------------------------------------------------------------------------

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, build, camera_path, cameras, joints  # noqa: E402

PIVOT = Vector((0.1, 0.3, 0.4))


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture()
def scene(tmp_path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path)
    assert bpy.ops.fresing.import_step(filepath=CRANE_A, quality="draft") == {"FINISHED"}
    c = cameras.add_camera(sc, "ISO", name="Start")
    sc.camera = c
    bpy.context.view_layer.update()
    return sc


def ob(sc, name):
    return next(o for o in sc.objects if o.get(build.PROP_NAME) == name)


def _anim(sc):
    j = joints.create(sc, "ROTATE", [ob(sc, "BOOM.ASM")], PIVOT, Vector((0, 0, 1)), ref=ob(sc, "BOOM.PIN"))
    a = sc.fresing.animations.add()
    a.name = "Curve"
    sc.fresing.animations_index = len(sc.fresing.animations) - 1
    b = a.blocks.add()
    b.kind, b.joint, b.start, b.duration, b.easing = "JOINT", j.name, 0.0, 4.0, "SMOOTH"
    b.use_from, b.to_angle = True, math.radians(60)
    return a


def _path_step(sc, a):
    b = a.blocks.add()
    b.kind, b.camera_mode, b.start, b.duration = "CAMERA", "PATH", 0.0, 4.0
    b.path_from_here, b.cam_blend, b.path_look = False, 0.0, "MODEL"
    s = sc.fresing
    mn, mx = Vector(s.bounds_min), Vector(s.bounds_max)
    c, size = (mn + mx) / 2, max((mx - mn).length, 0.5)
    for d in ((1.0, -1.2, 0.6), (-0.3, -1.4, 0.9), (-1.3, -0.5, 1.0)):
        b.path_points.add().co = c + Vector(d) * size
    a.blocks_index = len(a.blocks) - 1
    camera_path.show_path(sc, b)
    return b


def _cam_at(sc, f):
    sc.frame_set(f)
    return sc.camera.matrix_world.translation.copy()


def _nearest_frame(sc, a, p):
    """How close the camera's flight (its places frame by frame, joined by straight lines) comes to ``p`` (m)."""
    track = [tuple(_cam_at(sc, f)) for f in range(1, animation.frame_of(a, 4.0) + 1)]
    return _to_line(track, p)


def _to_line(track, p):
    q = np.asarray(track, dtype=float)
    a, b = q[:-1], q[1:]
    ab = b - a
    t = np.clip(np.einsum("ij,ij->i", np.asarray(p) - a, ab) / np.maximum(np.einsum("ij,ij->i", ab, ab), 1e-12), 0, 1)
    return float(np.linalg.norm(a + ab * t[:, None] - np.asarray(p), axis=1).min())


def test_a_new_path_step_flies_at_an_even_speed_and_the_ticks_are_its_motion(scene):
    a = _anim(scene)
    b = a.blocks.add()
    b.kind = "CAMERA"
    assert b.easing == "SMOOTH"
    b.camera_mode = "PATH"
    assert b.easing == "LINEAR" and not b.path_slow_start and not b.path_slow_stop
    b.path_slow_start = True
    assert b.easing == "EASE_IN"
    b.path_slow_stop = True
    assert b.easing == "SMOOTH" and b.path_slow_start and b.path_slow_stop
    b.path_slow_start = False
    assert b.easing == "EASE_OUT"
    b.path_points.add().co = (1, 2, 3)
    b.easing = "SMOOTH"
    b.camera_mode = "MOVE"
    b.camera_mode = "PATH"                        # (a step that has points keeps its motion)
    assert b.easing == "SMOOTH"


def test_dragging_a_point_moves_the_built_camera_at_once(scene):
    a = _anim(scene)
    b = _path_step(scene, a)
    info = animation.bake(scene, a)
    assert not info["warnings"], info
    assert _nearest_frame(scene, a, Vector(b.path_points[1].co)) < 0.02
    new = Vector(b.path_points[1].co) + Vector((0.0, 0.0, 1.0))
    camera_path.move_point(scene, b, 1, tuple(new))                 # (what a drag does at every mouse move)
    assert scene.fresing.anim_baked == a.name                       # still built: no Build needed
    assert not scene.get(animation.STALE)
    assert not animation.edited_keys(scene)                          # (the new keys are Build's, not the user's)
    assert _nearest_frame(scene, a, new) < 0.02                      # the camera flies through the moved point
    end = _cam_at(scene, animation.frame_of(a, 4.0))
    assert (end - Vector(b.path_points[2].co)).length < 1e-3
    pts = [Vector(tuple(p.co)[:3]) for p in b.path_obj.data.splines[0].points]   # the line in the view follows too
    assert min((p - new).length for p in pts) < 1e-4


def test_the_path_buttons_keep_the_build_and_esc_puts_it_back(scene):
    a = _anim(scene)
    b = _path_step(scene, a)
    animation.bake(scene, a)
    snap = camera_path.snapshot(b)
    assert bpy.ops.fresing.path_remove_point() == {"FINISHED"}
    assert scene.fresing.anim_baked == a.name
    end = _cam_at(scene, animation.frame_of(a, 4.0))
    assert (end - Vector(b.path_points[1].co)).length < 1e-3         # the flight now ends at the new last point
    k = camera_path.insert_point(scene, b, 1, (0.0, -3.0, 2.0))
    assert k == 1 and len(b.path_points) == 3 and tuple(b.path_points[1].co) == pytest.approx((0.0, -3.0, 2.0))
    camera_path.remove_point(scene, b, 1)
    camera_path.restore(scene, b, snap)
    assert camera_path.snapshot(b) == snap
    end = _cam_at(scene, animation.frame_of(a, 4.0))
    assert (end - Vector(snap[-1])).length < 1e-3


def test_slow_start_tick_re_keys_the_built_camera(scene):
    a = _anim(scene)
    b = _path_step(scene, a)
    b.easing, b.ramp = "LINEAR", 1.0
    animation.bake(scene, a)
    early = (_cam_at(scene, 6) - _cam_at(scene, 1)).length
    b.path_slow_start = True
    assert scene.fresing.anim_baked == a.name and not scene.get(animation.STALE)
    assert (_cam_at(scene, 6) - _cam_at(scene, 1)).length < early * 0.6      # it now starts slowly


def test_make_it_a_curve_from_a_built_orbit(scene):
    a = _anim(scene)
    b = a.blocks.add()
    b.kind, b.camera_mode, b.start, b.duration, b.orbit_angle = "CAMERA", "ORBIT", 0.0, 4.0, math.radians(120)
    a.blocks_index = len(a.blocks) - 1
    assert not bpy.ops.fresing.path_make_curve.poll()               # not built yet
    animation.bake(scene, a)
    before = camera_path.keyed_places(scene, a, b)
    assert len(before) == animation.frame_of(a, 4.0)
    assert bpy.ops.fresing.path_make_curve() == {"FINISHED"}
    assert b.camera_mode == "PATH" and b.path_look == "MODEL" and 2 < len(b.path_points) <= P.FIT_MOST
    assert b.path_obj is not None and scene.fresing.anim_baked == a.name
    pts = [tuple(p.co) for p in b.path_points]
    travel = np.linalg.norm(np.diff(before, axis=0), axis=1).sum()
    assert P.deviation(pts, before, round_ends=b.path_round).max() <= 0.005 * travel + 1e-6      # the curve runs where the camera went
    after = camera_path.keyed_places(scene, a, b)                    # and the camera now flies that curve
    assert P.deviation(pts, after, round_ends=b.path_round).max() < 1e-3
    assert np.linalg.norm(after[0] - before[0]) < 1e-3 and np.linalg.norm(after[-1] - before[-1]) < 1e-3


def test_make_it_a_curve_refuses_a_camera_that_stands_still(scene):
    a = _anim(scene)
    b = a.blocks.add()
    b.kind, b.camera_mode, b.start, b.duration = "CAMERA", "RIDE", 0.0, 4.0
    b.target_uid, b.target_name = ob(scene, "BASE")[build.PROP_UID], "BASE"       # (the base does not move)
    a.blocks_index = len(a.blocks) - 1
    animation.bake(scene, a)
    with pytest.raises(ValueError, match="does not travel"):
        camera_path.make_curve(scene, a, b)
    assert b.camera_mode == "RIDE"


def test_the_3d_page_film_follows_the_moved_path(scene):
    from fresing_render.blender import web3d_film
    a = _anim(scene)
    b = _path_step(scene, a)
    animation.bake(scene, a)
    new = Vector(b.path_points[1].co) + Vector((0.0, 0.0, 1.0))
    camera_path.move_point(scene, b, 1, tuple(new))
    film = web3d_film.Film(scene, [], lambda o: o.matrix_world)
    for f in range(1, animation.frame_of(a, 4.0) + 1):
        scene.frame_set(f)
        film.read(f)
    assert _to_line([m[:3, 3] for m in film.mats], tuple(new)) < 0.02


# ---------------------------------------------------------------------------
# task 0551d: zoom and roll kept, a closed loop, too few points, the Build record stays sure
# ---------------------------------------------------------------------------

def test_a_closed_path_has_no_corner_where_it_closes():
    t = np.linspace(0.0, 2 * math.pi, 121)
    s = np.c_[3 * np.cos(t), 3 * np.sin(t), np.zeros_like(t)]
    assert P.is_loop(s) and not P.is_loop(s[:80])
    pts, worst = P.fit(s, closed=True)
    path = P.Path(pts, closed=True)
    assert path.closed and np.allclose(path.point(path.length), path.point(0.0))
    assert float(np.dot(path.direction(0.0), path.direction(path.length))) > 0.999      # no turn at the seam
    open_path = P.Path(P.fit(s)[0])
    assert float(np.dot(open_path.direction(0.0), open_path.direction(open_path.length))) < 0.99   # (open: a corner)
    assert len(pts) <= len(P.fit(s)[0]) and worst <= 0.005 * 2 * math.pi * 3 + 1e-6


def _roll(m):
    return camera_path.roll_of(m)


def test_make_it_a_curve_keeps_a_move_to_steps_zoom_and_roll(scene):
    """Review 0551, 0528 #2: a Move to step that zooms (and rolls) lost it as a curve – 120 mm became 50 mm at the end
    while the message said "within 0 mm"."""
    from mathutils import Matrix
    sc = scene
    a = _anim(sc)
    start = sc.camera
    far = cameras.add_camera(sc, "FRONT", name="Close up")
    sc.camera = start
    far.data.lens = 120.0
    bpy.context.view_layer.update()                                  # (a new camera's place: after an update)
    far.matrix_world = far.matrix_world @ Matrix.Rotation(math.radians(20), 4, "Z")      # rolled 20° about its view
    bpy.context.view_layer.update()
    b = a.blocks.add()
    b.kind, b.camera_mode, b.start, b.duration = "CAMERA", "MOVE", 0.0, 4.0
    b.camera = far
    a.blocks_index = len(a.blocks) - 1
    animation.bake(sc, a)
    end = animation.frame_of(a, 4.0)
    _p, lens0, roll0 = camera_path.keyed_views(sc, a, b)
    assert lens0[-1] == pytest.approx(120.0, abs=0.01) and math.degrees(roll0[-1]) == pytest.approx(20.0, abs=0.5)
    assert bpy.ops.fresing.path_make_curve() == {"FINISHED"}
    assert "its zoom within" in sc.fresing.last_message and "its roll within" in sc.fresing.last_message
    _p, lens1, roll1 = camera_path.keyed_views(sc, a, b)
    assert lens1[-1] == pytest.approx(120.0, abs=0.5)                # (was 50 mm: the start lens)
    zoom = float(sc.fresing.last_message.split("its zoom within ")[1].split(" mm")[0])
    assert zoom < 1.0                                                # the zoom runs along the curve as it did
    assert math.degrees(roll1[-1]) == pytest.approx(20.0, abs=1.0)   # (was 0: upright)
    sc.frame_set(end)
    assert sc.camera.data.lens == pytest.approx(120.0, abs=0.5)
    assert animation.bake(sc, a) and camera_path.keyed_views(sc, a, b)[1][-1] == pytest.approx(120.0, abs=0.5)


def test_an_orbit_of_a_whole_turn_makes_a_closed_loop(scene):
    """The owner's pick P3 (a): Orbit 360 > Make it a curve gave an open path with a gap; now a Closed loop, ticked by
    itself, and the camera runs round without a jump."""
    sc = scene
    a = _anim(sc)
    b = a.blocks.add()
    b.kind, b.camera_mode, b.start, b.duration, b.orbit_angle = "CAMERA", "ORBIT", 0.0, 4.0, math.radians(360)
    b.easing = "LINEAR"
    a.blocks_index = len(a.blocks) - 1
    animation.bake(sc, a)
    before = camera_path.keyed_places(sc, a, b)
    assert bpy.ops.fresing.path_make_curve() == {"FINISHED"}
    assert b.path_closed and "closed loop" in sc.fresing.last_message
    assert b.path_obj.data.splines[0].use_cyclic_u                    # Blender's own cyclic spline in the view
    after = camera_path.keyed_places(sc, a, b)
    assert np.linalg.norm(after[-1] - after[0]) < 1e-3               # back where it started: no gap
    d0, d1 = after[1] - after[0], after[-1] - after[-2]
    assert float(np.dot(d0, d1) / (np.linalg.norm(d0) * np.linalg.norm(d1))) > 0.97       # no corner at the seam
    steps = np.linalg.norm(np.diff(after, axis=0), axis=1)
    assert steps.max() < 1.5 * np.median(steps)                       # no jump anywhere: an even run round
    travel = np.linalg.norm(np.diff(before, axis=0), axis=1).sum()
    assert P.deviation([tuple(p.co) for p in b.path_points], before, closed=True).max() <= 0.005 * travel + 1e-6
    b.path_closed = False                                            # unticked: the path ends at its last point
    assert not b.path_obj.data.splines[0].use_cyclic_u
    assert sc.fresing.anim_baked == a.name


def test_removing_points_down_to_one_takes_the_build_off_with_the_reason(scene):
    """Review 0551, 0528 #3: points removed down to 1 or 0 re-keyed the camera silently."""
    sc = scene
    a = _anim(sc)
    b = _path_step(sc, a)
    animation.bake(sc, a)
    assert bpy.ops.fresing.path_remove_point() == {"FINISHED"}       # 2 points: still flies, still built
    assert sc.fresing.anim_baked == a.name
    assert bpy.ops.fresing.path_remove_point() == {"FINISHED"}       # 1 point: no path to fly
    assert sc.fresing.anim_baked == ""
    assert "needs at least two points" in sc.fresing.last_message and "taken off" in sc.fresing.last_message


def test_path_edits_keep_the_build_record_sure(scene):
    """Review 0551, 0528 #1: every drag step, Add / Remove point and Make it a curve wrote the camera's keys outside a
    Build and made the record unsure – the next Stop looked at every object."""
    import json
    sc = scene
    a = _anim(sc)
    b = _path_step(sc, a)
    assert bpy.ops.fresing.anim_build() == {"FINISHED"}
    assert json.loads(sc[animation.BUILT])["sure"]
    camera_path.move_point(sc, b, 1, tuple(Vector(b.path_points[1].co) + Vector((0.5, 0.0, 0.0))))
    rec = json.loads(sc[animation.BUILT])
    assert rec["sure"]
    animation.clear_keys(sc)
    st = dict(animation.CLEAR_STATS)
    assert st["record"] and st["looked"] == len(rec["obs"]) < len(sc.objects), st


# ---------------------------------------------------------------------------
# task 0854d: an arc stays round as a curve
# ---------------------------------------------------------------------------

def _orbit(sc, deg, easing="SMOOTH", seconds=4.0):
    a = _anim(sc)
    b = a.blocks.add()
    b.kind, b.camera_mode, b.start, b.duration, b.orbit_angle = "CAMERA", "ORBIT", 0.0, seconds, math.radians(deg)
    b.easing = easing
    a.blocks_index = len(a.blocks) - 1
    info = animation.bake(sc, a)
    assert not info["warnings"], info
    return a, b


def _middle_of(sc):
    return np.array(animation._model_centre(sc), dtype=float)


@pytest.mark.parametrize("deg", [90, -180, 270, 360, 359])
def test_a_built_orbit_flies_round_as_a_curve(scene, deg):
    a, b = _orbit(scene, deg)
    before = camera_path.keyed_places(scene, a, b)
    mid = _middle_of(scene) * (1, 1, 0) + (0, 0, before[0][2])
    radius = np.linalg.norm(before[0] - mid)
    assert _out_of_round(before, mid, radius) < 1e-5
    n, worst, _look, info = camera_path.make_curve(scene, a, b)
    assert b.path_round and n == math.ceil(abs(deg) / 30) + 1 and b.path_closed == info["closed"] == (deg == 360)
    after = camera_path.keyed_places(scene, a, b)
    assert _out_of_round(after, mid, radius) < 0.002 and worst < 0.002 * radius
    assert np.linalg.norm(after[0] - before[0]) < 1e-4 and np.linalg.norm(after[-1] - before[-1]) < 1e-3
    line = [tuple(p.co)[:3] for p in b.path_obj.data.splines[0].points]            # the line in the view, the editor's
    assert _out_of_round(line, mid, radius) < 0.002 and _out_of_round(camera_path.line_points(b), mid, radius) < 0.002
    animation.bake(scene, a)                                                       # and at every Build again
    assert np.allclose(camera_path.keyed_places(scene, a, b), after, atol=1e-4)


def test_a_curve_made_before_never_changes_by_itself(scene):
    a = _anim(scene)
    b = _path_step(scene, a)
    assert not b.path_round
    pts = [tuple(p.co) for p in b.path_points]
    assert np.array_equal(camera_path.line_points(b), P.Path(pts, samples=24).dense)
    animation.bake(scene, a)
    flown = camera_path.keyed_places(scene, a, b)
    assert P.deviation(pts, flown).max() < 5e-3 and P.deviation(pts, flown, round_ends=True).max() > 0.1


def test_a_round_curve_copied_stays_round_and_a_new_path_does_not(scene):
    a, b = _orbit(scene, 90)
    camera_path.make_curve(scene, a, b)
    line = camera_path.line_points(b)
    b.path_points[1].lens, b.path_points[1].roll = 85.0, 0.25
    assert bpy.ops.fresing.block_duplicate() == {"FINISHED"}
    nb = a.blocks[a.blocks_index]
    assert (nb.path_points[1].lens, nb.path_points[1].roll) == (85.0, 0.25)       # (was lost in the copy)
    assert nb.path_round and np.allclose(camera_path.line_points(nb), line)
    assert bpy.ops.fresing.path_clear() == {"FINISHED"} and not nb.path_round
    cameras.add_camera(scene, "FRONT", name="Two")
    nb.path_round = True
    assert bpy.ops.fresing.path_from_cameras() == {"FINISHED"} and not nb.path_round


def test_a_ride_on_a_swinging_boom_stays_round(scene):
    a = _anim(scene)                                                               # the boom turns 60 degrees
    b = a.blocks.add()
    b.kind, b.camera_mode, b.start, b.duration, b.cam_blend = "CAMERA", "RIDE", 0.0, 4.0, 0.0
    b.target_uid, b.target_name = ob(scene, "BOOM.ASM")[build.PROP_UID], "BOOM.ASM"
    a.blocks_index = len(a.blocks) - 1
    animation.bake(scene, a)
    before = camera_path.keyed_places(scene, a, b)
    n, worst, _look, _info = camera_path.make_curve(scene, a, b)
    radius = np.linalg.norm((before[0] - np.array(PIVOT))[:2])
    assert n == 3 and b.path_round and worst < 0.002 * radius
