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
    assert P.deviation(pts, before).max() <= 0.005 * travel + 1e-6      # the curve runs where the camera went
    after = camera_path.keyed_places(scene, a, b)                    # and the camera now flies that curve
    assert P.deviation(pts, after).max() < 1e-3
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
