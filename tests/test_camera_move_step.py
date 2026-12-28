"""The step "Ready-made move" (task 0854b): every move with every option on the built keys – the machine in the picture,
the camera out of the ground –, an option changed without a Build, a part it follows, a Loop's seam, the film's shapes."""

import math
import os
import time

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import (animation, build, camera_moves, camera_path, cameras, joints,  # noqa: E402
                                    key_states, logic, rebake, steps, video, web3d_film)
from fresing_render.core import camera_moves as cm  # noqa: E402

HERE = os.path.dirname(__file__)
CRANE = os.path.join(HERE, "data", "test_crane_a.step")
SHIP = os.path.join(HERE, "data", "test_thrusters.step")
PIVOT = Vector((0.1, 0.3, 0.4))


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def new_scene(step, tmp):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp)
    assert bpy.ops.fresing.import_step(filepath=step, quality="draft") == {"FINISHED"}
    return sc


@pytest.fixture()
def scene(tmp_path):
    return new_scene(CRANE, tmp_path)


def ob(sc, name):
    return next(o for o in sc.objects if o.get(build.PROP_NAME) == name)


def film(sc, name="Moves", tail=0.0):
    a = sc.fresing.animations.add()
    a.name, a.tail = name, tail
    sc.fresing.animations_index = len(sc.fresing.animations) - 1
    return a


def ready(sc, a, move, part=None, start=0.0, seconds=None, **options):
    """A ready-made step as the panel makes one; short, so a test looks at few frames."""
    b = a.blocks.add()
    b.kind, b.camera_mode, b.start = "CAMERA", "CUT", start
    camera_moves.choose(sc, a, b, move, part=part)
    for k, v in options.items():
        setattr(b, "mv_" + k, v)
    if seconds:
        b.duration = seconds
    return b


def turn_boom(sc, a, deg=70.0, seconds=2.0, start=0.0):
    j = sc.fresing.joints.get("Boom") or joints.create(sc, "ROTATE", [ob(sc, "BOOM.ASM")], PIVOT, Vector((0, 0, 1)),
                                                       ref=ob(sc, "BOOM.PIN"), name="Boom")
    b = a.blocks.add()
    b.kind, b.joint, b.start, b.duration, b.to_angle = "JOINT", j.name, start, seconds, math.radians(deg)
    return b


def views(sc, frames=None):
    """Per frame: (the camera's matrix, its projection for the film's shape), read as the video has it."""
    a = sc.fresing.animations[sc.fresing.anim_baked]
    asp = camera_moves.aspect_of(a)
    for f in frames if frames is not None else range(1, sc.frame_end + 1):
        sc.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        cam = sc.camera.evaluated_get(dg)
        yield f, np.array(cam.matrix_world), np.array(cam.calc_matrix_camera(dg, x=int(round(900 * asp)), y=900))


def in_picture(m, proj, pts):
    """How far the points reach in the picture: 1.0 = just at its edge."""
    v = np.c_[pts, np.ones(len(pts))] @ np.linalg.inv(m).T @ proj.T
    assert (v[:, 3] > 0).all()
    return float(np.abs(v[:, :2] / v[:, 3:]).max())


def built(sc, a):
    info = animation.bake(sc, a)
    assert not info["warnings"], info["warnings"]
    return info


def combos(kind):
    """The kind's own settings, then each option at each of its values."""
    out = [{}]
    for o in kind.options:
        if o == "turn":
            out += [{"turn": math.radians(t)} for t in kind.turns]
        else:
            out += [{o: i[0]} for i in cm.OPTIONS[o].items]
    return out


KINDS = tuple(cm.KINDS)
NEW = ("FLY_OVER", "FOLLOW", "FOCUS_PULL")          # task 0854e: their own rules stand in test_camera_move_step_b.py


def every_option(sc, move, ground, part=None):
    kind = cm.KINDS[move]
    a = film(sc, move)
    b = ready(sc, a, move, part=part, seconds=1.0)
    pts = cameras._points(sc)
    first = True
    for options in combos(kind):
        b.kind = "CAMERA"
        b.camera_mode = "CUT"
        b.mv_way, b.mv_pace = "RIGHT", "NORMAL"
        for o in cm.OPTIONS:
            setattr(b, "mv_" + o, cm.OPTIONS[o].default)
        camera_moves.choose(sc, a, b, move)
        for k, v in options.items():
            setattr(b, "mv_" + k, v)
        b.duration = 1.0
        if first:
            built(sc, a)
        else:
            camera_moves.rekey(sc, b)             # (the same keys as a Build: test_an_option_…)
        first = False
        passes = options.get("look") == "AHEAD"
        frames = (1, 4, 8, 13, 17, 22, sc.frame_end)
        for f, m, proj in views(sc, frames):
            assert m[2, 3] > ground, (move, options, f)
            if passes:
                mid = (pts.min(axis=0) + pts.max(axis=0)) / 2
                assert in_picture(m, proj, mid[None]) <= 1.0
            elif move not in NEW and (part is None or move in ("ORBIT", "LOOP")):
                see = pts if part is None else camera_path.corners_of(part)
                assert in_picture(m, proj, see) <= 1.0 + 1e-3, (move, options, f)
        if part is not None and move in ("PUSH_IN", "PULL_OUT"):
            mid = camera_path.corners_of(part).mean(axis=0)
            f = sc.frame_end if move == "PUSH_IN" else 1
            for _f, m, proj in views(sc, (f,)):
                assert in_picture(m, proj, mid[None]) <= 1.0, (move, options)


@pytest.mark.parametrize("move", KINDS)
def test_every_move_and_option_on_the_crane(scene, move):
    cameras.add_camera(scene, "ISO", name="Start")
    every_option(scene, move, ground=0.0)


@pytest.mark.parametrize("move", [k for k in KINDS if cm.KINDS[k].part])
def test_every_move_round_or_to_a_part(scene, move):
    cameras.add_camera(scene, "ISO", name="Start")
    every_option(scene, move, ground=0.0, part=ob(scene, "TROLLEY"))


@pytest.fixture(scope="module")
def ship(tmp_path_factory, addon):
    """An invented vessel of 130 m lying in the water, its keel under it."""
    sc = new_scene(SHIP, tmp_path_factory.mktemp("ship"))
    root = build.model_roots(sc)[0]
    root.matrix_world = Matrix.Translation((400.0, -300.0, 0.0)) @ Matrix.Scale(130.0 / 40.0, 4) @ root.matrix_world
    bpy.context.view_layer.update()
    sc.fresing.bounds_valid = False
    logic.cached_bounds(sc)
    sc.fresing.background = "SEA"
    from fresing_render.blender import world
    world.apply(sc, sc.fresing)
    bpy.context.view_layer.update()
    cameras.add_camera(sc, "ISO", name="Start")
    return sc


@pytest.mark.parametrize("move", KINDS)
def test_every_move_and_option_on_a_ship_of_130_m(ship, move):
    from fresing_render.blender import surroundings
    lo, hi = logic.cached_bounds(ship)
    assert 125.0 < (hi - lo).max() < 135.0
    water = surroundings.waterline(ship)
    assert lo[2] + 1.0 < water < hi[2]
    every_option(ship, move, ground=water)


# ---------------------------------------------------------------------------
# an option changes
# ---------------------------------------------------------------------------

def keys(sc):
    """{curve: [(frame, value)]} of every key of the built film."""
    out = {}
    for k, (_i, fc) in animation._built_curves(sc).items():
        n = len(fc.keyframe_points)
        co = np.zeros(2 * n)
        fc.keyframe_points.foreach_get("co", co)
        out[k] = co.reshape(-1, 2)
    return out


def same(a, b, tol=2e-5):
    return a.keys() == b.keys() and all(a[k].shape == b[k].shape and np.abs(a[k] - b[k]).max() <= tol for k in a)


def test_an_option_keys_the_camera_as_a_build_would_and_nothing_else(scene, monkeypatch):
    cameras.add_camera(scene, "ISO", name="Start")
    a = film(scene)
    turn_boom(scene, a)
    b = ready(scene, a, "ORBIT", seconds=2.0)
    built(scene, a)
    before = keys(scene)
    with monkeypatch.context() as m:
        m.setattr(animation, "bake", lambda *_a, **_k: pytest.fail("a Build"))
        for field, value in (("mv_height", "HIGH"), ("mv_distance", "ROOMY"), ("mv_way", "LEFT"),
                             ("mv_turn", math.radians(90.0)), ("mv_side_shown", 0.4), ("mv_kind", "HERO"),
                             ("mv_motion", "LINEAR")):
            setattr(b, field, value)
    after = keys(scene)
    cam = [k for k in before if not np.array_equal(before[k], after.get(k))]
    others = [k for k in before if k not in cam]
    assert cam and others and all(k.startswith(("OB:Animation camera", "CA:")) for k in cam), cam
    assert not animation.is_stale(scene)
    animation.bake(scene, a)
    assert same(after, keys(scene))
    assert not animation.edited_keys(scene)           # (the camera's new keys are the app's own, not the user's)


def test_after_an_undo_or_an_open_an_option_gives_the_same_keys(scene):
    cameras.add_camera(scene, "ISO", name="Start")
    a = film(scene)
    turn_boom(scene, a)
    b = ready(scene, a, "ORBIT", part=ob(scene, "TROLLEY"), seconds=2.0)
    built(scene, a)
    b.mv_height = "HIGH"
    want = keys(scene)
    b.mv_height = "MIDDLE"
    camera_moves.forget()                             # (what an undo or an opened project does)
    scene.frame_set(20)
    b.mv_height = "HIGH"
    assert same(want, keys(scene)) and scene.frame_current == 20


def test_an_option_never_reads_the_frames_again(scene, monkeypatch):
    cameras.add_camera(scene, "ISO", name="Start")
    a = film(scene)
    turn_boom(scene, a)
    b = ready(scene, a, "ORBIT", part=ob(scene, "TROLLEY"), seconds=2.0)
    built(scene, a)
    monkeypatch.setattr(camera_path, "reading", lambda *_a: pytest.fail("the frames were set again"))
    b.mv_height = "HIGH"
    b.mv_distance = "CLOSE"
    assert not animation.is_stale(scene)
    camera_moves.give_length(scene, a, b)              # (its length follows the pace: Turn as a slider)
    assert animation.is_stale(scene)
    b.mv_turn = 2 * math.pi
    assert animation.is_stale(scene)


def test_the_machine_is_measured_once_when_nothing_moves(scene, monkeypatch):
    cameras.add_camera(scene, "ISO", name="Start")
    a = film(scene)
    b = ready(scene, a, "ORBIT")
    ready(scene, a, "HERO", start=b.duration)
    n = []
    real = camera_moves._look_at
    monkeypatch.setattr(camera_moves, "_look_at", lambda *x: (n.append(1), real(*x))[1])
    built(scene, a)
    b = a.blocks[0]
    b.mv_turn = 1.0                                     # (another length: another part of the film)
    b.mv_height = "HIGH"
    assert len(n) == 1


def test_the_length_follows_the_pace_until_you_type_one(scene):
    cameras.add_camera(scene, "ISO", name="Start")
    a = film(scene)
    b = ready(scene, a, "ORBIT")
    lo, hi = logic.cached_bounds(scene)
    assert b.duration == pytest.approx(cm.seconds_for(float((hi - lo).max()), 6.0), abs=1e-6)
    normal = b.duration
    b.mv_pace = "CALM"
    assert b.duration == pytest.approx(1.5 * normal, abs=0.11)
    b.mv_turn = 2 * math.pi
    assert b.duration == pytest.approx(3.0 * normal, abs=0.11)
    b.mv_height = "HIGH"                              # (no option of the length)
    assert b.duration == pytest.approx(3.0 * normal, abs=0.11)
    b.duration_typed = 4.0
    b.mv_turn = 1.0
    camera_moves.choose(scene, a, b, "LOOP")
    assert b.duration == 4.0
    built(scene, a)
    assert b.duration == 4.0
    b.mv_pace = "QUICK"                               # (picking a Pace is asking for its length)
    assert camera_moves.follows_pace(b)


def test_the_plus_and_the_ready_made_menu(scene):
    cameras.add_camera(scene, "ISO", name="Start")
    a = film(scene)
    assert bpy.ops.fresing.block_add(kind="CAMERA_MOVE") == {"FINISHED"}
    b = a.blocks[0]
    assert (b.kind, b.mv_kind, b.cam_blend) == ("CAMERA_MOVE", "ORBIT", 0.0) and b.duration > 5.0
    assert animation.block_label(b) == "Orbit" and steps.camera_mode(b) == "READY"
    bpy.ops.fresing.block_add(kind="CAMERA")
    b = a.blocks[1]
    for move in KINDS:
        assert bpy.ops.fresing.camera_ready_made(move=move) == {"FINISHED"}
        assert (b.kind, b.mv_kind) == ("CAMERA_MOVE", move) and b.duration > 2.5
    assert b.start == pytest.approx(a.blocks[0].duration)
    assert bpy.ops.fresing.camera_plain() == {"FINISHED"}
    assert b.kind == "CAMERA"


# ---------------------------------------------------------------------------
# a loop, a cut, a blend
# ---------------------------------------------------------------------------

def places(sc):
    return np.array([m[:3, 3] for _f, m, _p in views(sc)])


@pytest.mark.parametrize("tail", [0.0, 1.0])
def test_a_loop_has_no_picture_twice_at_its_seam(scene, tail):
    cameras.add_camera(scene, "ISO", name="Start")
    a = film(scene, tail=tail)
    ready(scene, a, "LOOP", seconds=3.0)
    built(scene, a)
    p = places(scene)
    assert len(p) == scene.frame_end == 1 + round((3.0 + tail) * animation.fps_of(a))
    way = np.linalg.norm(np.roll(p, -1, axis=0) - p, axis=1)         # (the last to the first is one step too)
    assert way.max() - way.min() < 1e-3 * way.mean() + 2e-5
    for k, v in keys(scene).items():
        assert v[-1, 0] == scene.frame_end, k                          # the last frame has its key


def test_a_loop_among_other_steps_ends_where_it_began(scene):
    cameras.add_camera(scene, "ISO", name="Start")
    a = film(scene)
    turn_boom(scene, a, seconds=3.0)
    ready(scene, a, "LOOP", seconds=2.0)
    built(scene, a)
    p = places(scene)
    f = animation.frame_of(a, 2.0)
    assert np.allclose(p[f - 1], p[0], atol=1e-4) and np.allclose(p[-1], p[0], atol=1e-4)


def test_it_cuts_in_or_glides_in(scene):
    start = cameras.add_camera(scene, "TOP", name="Start")
    bpy.context.view_layer.update()
    a = film(scene)
    b = ready(scene, a, "SLIDE", start=1.0, seconds=2.0)
    built(scene, a)
    f = animation.frame_of(a, 1.0)
    p = places(scene)
    home = np.array(start.matrix_world)[:3, 3]
    assert np.allclose(p[f - 2], home, atol=1e-5) and np.linalg.norm(p[f - 1] - home) > 1.0
    assert web3d_film.cut_frames(scene) == [f]
    b.mv_blend = 1.0
    p = places(scene)
    assert np.allclose(p[f - 1], home, atol=1e-5)
    assert np.linalg.norm(np.diff(p[f - 1:], axis=0), axis=1).max() < 1.0
    assert web3d_film.cut_frames(scene) == []


# ---------------------------------------------------------------------------
# a part
# ---------------------------------------------------------------------------

def test_an_orbit_goes_along_with_its_part(scene):
    cameras.add_camera(scene, "ISO", name="Start")
    a = film(scene)
    turn_boom(scene, a, deg=80.0, seconds=2.0)
    hook = ob(scene, "BOOM.LUFF.PIN")
    ready(scene, a, "ORBIT", part=hook, seconds=2.0)
    built(scene, a)
    middles, away = [], []
    for f, m, proj in views(scene):
        pts = camera_path.corners_of(hook)
        assert in_picture(m, proj, pts) <= 1.15, f            # (its box turns while it goes along)
        mid = (pts.min(axis=0) + pts.max(axis=0)) / 2
        middles.append(mid)
        d = np.linalg.inv(m) @ np.append(mid, 1.0)
        assert math.hypot(d[0], d[1]) < 0.12 * -d[2], f
        away.append(-d[2])
    assert np.linalg.norm(middles[0] - middles[-1]) > 0.3
    assert max(away) / min(away) < 1.1


def test_a_part_that_stands_still_reads_no_frames(scene, monkeypatch):
    cameras.add_camera(scene, "ISO", name="Start")
    a = film(scene)
    ready(scene, a, "ORBIT", part=ob(scene, "TROLLEY"), seconds=1.0)
    n = []
    real = camera_path.reading
    monkeypatch.setattr(camera_path, "reading", lambda *x: (n.append(1), real(*x))[1])
    built(scene, a)
    ctx = camera_moves.KEPT[scene.name]
    assert all(set(m) <= {1} for m in ctx.mats.values()) and len(n) <= 1


def test_a_part_that_is_gone_is_said_and_the_whole_model_is_shown(scene):
    cameras.add_camera(scene, "ISO", name="Start")
    a = film(scene)
    b = ready(scene, a, "ORBIT", seconds=1.0)
    side = camera_moves.side_shown(b)
    built(scene, a)
    whole = keys(scene)
    b.aim_uid, b.aim_name = "no such part", "HOOK 7"
    assert dict(camera_moves.words(scene, a, b))["GONE"].startswith("“HOOK 7” is not in the model")
    info = animation.bake(scene, a)
    assert any("HOOK 7" in w and "whole model" in w for w in info["warnings"]), info["warnings"]
    assert same(whole, keys(scene))
    short, text, bad = camera_moves.row(camera_moves.words(scene, a, b))
    assert short.startswith("Its part is gone") and bad and "Pick a part again" in text
    camera_moves.aim_at(scene, b, None)
    assert not b.aim_uid and camera_moves.side_shown(b) == side
    assert camera_moves.row(camera_moves.words(scene, a, b))[0] == camera_moves.FINE


def test_a_side_of_your_own_and_back(scene):
    cameras.add_camera(scene, "ISO", name="Start")
    a = film(scene)
    b = ready(scene, a, "ORBIT", seconds=1.0)
    assert math.degrees(camera_moves.side_shown(b)) == pytest.approx(-60.0, abs=0.01)
    lo, hi = logic.cached_bounds(scene)
    mid = (lo + hi) / 2
    camera_moves.side_from(scene, b, mid + (0.0, 9.0, 3.0))
    assert math.degrees(b.mv_side_shown) == pytest.approx(90.0, abs=0.01)
    built(scene, a)
    p = places(scene)[0] - mid
    assert abs(p[0]) < 1e-3 and p[1] > 1.0
    bpy.ops.fresing.camera_move_side(own=True)
    assert math.degrees(b.mv_side_shown) == pytest.approx(-60.0, abs=0.01)
    camera_moves.choose(scene, a, b, "TOP_DOWN")
    assert not camera_moves.has_side(b) and camera_moves.choices(b).side is None


# ---------------------------------------------------------------------------
# the machine moves, the ground
# ---------------------------------------------------------------------------

def test_the_machine_stays_in_the_picture_while_it_moves(scene):
    cameras.add_camera(scene, "ISO", name="Start")
    a = film(scene)
    turn_boom(scene, a, deg=150.0, seconds=2.0)
    ready(scene, a, "CRANE_UP", seconds=2.0)
    built(scene, a)
    worst = max(in_picture(m, proj, cameras._points(scene)) for _f, m, proj in views(scene))
    assert worst < 1.05


def test_over_a_terrain_the_camera_stays_above_the_hills(scene):
    from fresing_render.blender import maker_terrain
    cameras.add_camera(scene, "ISO", name="Start")
    t = maker_terrain.set_up_test(scene)
    x, y = np.meshgrid(np.linspace(-40, 40, 9), np.linspace(-40, 40, 9))
    assert float(t.height(x, y).max()) > 1.0
    a = film(scene)
    b = ready(scene, a, "ORBIT", seconds=1.0)
    first = True
    for move, options in (("ORBIT", {"height": "EYE", "distance": "ROOMY"}), ("HERO", {}), ("SLIDE", {"travel": "WHOLE"}),
                          ("CRANE_UP", {})):
        camera_moves.choose(scene, a, b, move)
        for k, v in options.items():
            setattr(b, "mv_" + k, v)
        b.duration = 1.0
        if first:
            built(scene, a)
        first = False
        for f, m, _proj in views(scene, range(1, scene.frame_end + 1, 4)):
            assert m[2, 3] > float(t.height(m[0, 3], m[1, 3])) + 0.1, (move, f)


# ---------------------------------------------------------------------------
# the film's shape
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("fit", ["EXTEND", "CROP"])
@pytest.mark.parametrize("shape", ["square", "upright", "social"])
def test_every_shape_and_framing_shows_the_machine_and_the_view_shows_the_video(scene, shape, fit):
    cameras.add_camera(scene, "ISO", name="Start")
    a = film(scene)
    a.out_format, a.shape_fit = shape, fit
    ready(scene, a, "ORBIT", seconds=1.0)
    built(scene, a)
    pts = cameras._points(scene)
    before = [p for _f, _m, p in views(scene, (1, 13, 26))]
    video.apply_shape_fit(scene, a.shape_fit, a.out_format)              # what the render queue does after its Build
    reach = []
    for (f, m, proj), was in zip(views(scene, (1, 13, 26)), before):
        assert np.allclose(proj, was, atol=1e-5)
        reach.append(in_picture(m, proj, pts))
    assert 0.6 < max(reach) <= 1.0 + 1e-3, reach


def test_a_new_shape_keys_the_built_film_again(scene):
    cameras.add_camera(scene, "ISO", name="Start")
    a = film(scene)
    ready(scene, a, "ORBIT", seconds=1.0)
    built(scene, a)
    wide = keys(scene)
    a.out_format = "social"
    pts = cameras._points(scene)
    assert all(in_picture(m, p, pts) <= 1.0 + 1e-3 for _f, m, p in views(scene))
    a.shape_fit = "CROP"
    assert all(in_picture(m, p, pts) <= 1.0 + 1e-3 for _f, m, p in views(scene))
    a.out_format = "presentation"
    assert same(wide, keys(scene)) and scene.camera.data.sensor_fit == "AUTO"
    a.out_format = "social"
    a.blocks[0].enabled = False                        # a film without such a step: as it was before this task
    turn_boom(scene, a, seconds=1.0)
    c = a.blocks.add()
    c.kind, c.camera_mode, c.duration = "CAMERA", "ORBIT", 1.0
    built(scene, a)
    assert scene.camera.data.sensor_fit == "AUTO" and not scene.camera.data.get(camera_moves.SHAPED)


def test_a_camera_without_perspective_shows_all_of_it(scene):
    cam = cameras.add_camera(scene, "ISO", name="Start")
    cam.data.type = "ORTHO"
    a = film(scene)
    ready(scene, a, "ORBIT", seconds=1.0)
    for shape, fit in (("presentation", "EXTEND"), ("social", "EXTEND"), ("social", "CROP")):
        a.out_format, a.shape_fit = shape, fit
        built(scene, a)
        assert scene.camera.data.type == "ORTHO"
        video.apply_shape_fit(scene, a.shape_fit, a.out_format)
        pts = cameras._points(scene)
        reach = [in_picture(m, proj, pts) for _f, m, proj in views(scene, (1, 13, 26))]
        assert 0.6 < max(reach) <= 1.0 + 1e-3, (shape, fit, reach)


# ---------------------------------------------------------------------------
# what else a film has
# ---------------------------------------------------------------------------

def test_a_project_without_a_camera(scene):
    for c in [o for o in scene.objects if o.type == "CAMERA"]:
        bpy.data.objects.remove(c)
    scene.camera = None
    a = film(scene)
    b = ready(scene, a, "ORBIT", seconds=1.0)
    for _ in range(2):
        built(scene, a)
        pts = cameras._points(scene)
        assert all(in_picture(m, p, pts) <= 1.0 + 1e-3 for _f, m, p in views(scene, (1, 26)))
        b.mv_height = "HIGH"
    assert sum(bool(o.get("fr_anim_camera")) for o in bpy.data.objects) == 1


def test_the_sharp_distance(scene):
    cam = cameras.add_camera(scene, "ISO", name="Start")
    cameras.set_blur(cam, scene, "LITTLE")
    a = film(scene)
    turn_boom(scene, a, seconds=1.0)
    part = ob(scene, "TROLLEY")
    ready(scene, a, "ORBIT", part=part, seconds=1.0)
    built(scene, a)
    data = scene.camera.data
    assert data.dof.use_dof and data.dof.focus_object is None
    for f, m, _p in views(scene, (1, 13, 26)):
        want = float((camera_path._middle(part) - Vector(m[:3, 3])).length)
        assert data.dof.focus_distance == pytest.approx(want, rel=0.02), f


def test_on_the_time_line(scene):
    cameras.add_camera(scene, "ISO", name="Start")
    a = film(scene)
    turn_boom(scene, a, seconds=8.0)
    r = key_states.drop(scene, a, key_states.camera_move(scene, a, "PUSH_IN", part=ob(scene, "TROLLEY"), closeness="CLOSE"), 2.0)
    assert r.ok and r.role == "PLAY" and r.track == ("camera",), r
    b = a.blocks[r.index]
    assert (b.kind, b.mv_kind, b.mv_closeness, b.cam_blend) == ("CAMERA_MOVE", "PUSH_IN", "CLOSE", 0.0)
    assert b.start == pytest.approx(2.0) and camera_moves.follows_pace(b) and b.duration > 3.0
    assert key_states.move(scene, a, r.index, 1.0).ok
    built(scene, a)


def test_a_copy_and_a_removed_part(scene):
    cameras.add_camera(scene, "ISO", name="Start")
    a = film(scene)
    ready(scene, a, "PUSH_IN", part=ob(scene, "TROLLEY"), seconds=1.0, closeness="CLOSE")
    a.blocks_index = 0
    assert bpy.ops.fresing.block_duplicate() == {"FINISHED"}
    x, y = a.blocks[0], a.blocks[1]
    assert camera_moves.choices(x) == camera_moves.choices(y) and x.aim_uid == y.aim_uid
    y.mv_closeness = "LITTLE"
    assert x.mv_closeness == "CLOSE"


@pytest.mark.parametrize("fit", ["EXTEND", "CROP"])
def test_the_3d_pages_film_has_the_videos_shape(scene, tmp_path, fit):
    from fresing_render.blender import web3d
    from fresing_render.core import web3d_env as env
    cameras.add_camera(scene, "ISO", name="Start")
    a = film(scene)
    a.out_format, a.shape_fit = "social", fit
    ready(scene, a, "ORBIT", seconds=0.4)
    built(scene, a)
    r = web3d.export(scene, str(tmp_path / "p.glb"), size=256, animation=True, light="LIVE")
    with open(r["html"], encoding="utf-8") as fh:
        got = env.page_settings(fh.read())["films"][0]
    assert got["aspect"] == pytest.approx(9 / 16, abs=1e-3)
    _f, _m, proj = next(views(scene, (1,)))
    assert got["v"][0] / 1000.0 == pytest.approx(math.degrees(2 * math.atan(1.0 / proj[1, 1])), abs=0.1)


# ---------------------------------------------------------------------------
# Move to as an arc
# ---------------------------------------------------------------------------

def test_move_to_as_an_arc_is_off_and_keeps_the_size(scene):
    top = cameras.add_camera(scene, "FRONT", name="Front")
    side = cameras.add_camera(scene, "RIGHT", name="Side")
    scene.camera = top
    bpy.context.view_layer.update()
    a = film(scene)
    b = a.blocks.add()
    b.kind, b.camera_mode, b.camera, b.duration = "CAMERA", "MOVE", side, 2.0
    assert b.cam_arc is False
    built(scene, a)
    straight = keys(scene)
    pts = cameras._points(scene)

    def sizes():
        return [in_picture(m, p, pts) for _f, m, p in views(scene)]
    line = sizes()
    b.cam_arc = True                                   # the built film follows at once
    arc = sizes()
    assert max(line) > 1.15 * max(line[0], line[-1])
    assert max(arc) < 1.1 * max(arc[0], arc[-1])
    ends = [m for _f, m, _p in views(scene, (1, scene.frame_end))]
    assert np.allclose(ends[0], np.array(top.matrix_world), atol=1e-4)
    assert np.allclose(ends[1], np.array(side.matrix_world), atol=1e-4)
    now = keys(scene)
    built(scene, a)
    assert same(now, keys(scene))
    b.cam_arc = False
    assert same(straight, keys(scene), tol=1e-4)


# ---------------------------------------------------------------------------
# the three doors (task 0854c): the + menu, the picture tiles, the right-click
# ---------------------------------------------------------------------------

def test_every_tile_is_there_and_small():
    from fresing_render.blender import ops_camera_moves as O
    sizes = {k: os.path.getsize(os.path.join(O.TILES, k + ".png")) for k in cm.KINDS}
    assert sum(sizes.values()) < 300_000, sizes
    for k in cm.KINDS:
        O.tile(k)                               # (a Blender without a window gives every picture the icon number 0)
        assert tuple(O._ICONS[0][k].image_size) == (180, 180)


class Rec:
    """A layout that writes down what a menu or a popover shows."""

    def __init__(self, log):
        self.log = log

    def _child(self, *a, **k):
        return self

    row = column = box = grid_flow = _child

    def operator(self, idname, **k):
        op = type("Op", (), {})()
        self.log.append((idname, k.get("text"), k.get("depress", False), op))
        return op

    def menu(self, idname, **k):
        self.log.append(("menu", idname, False, None))

    def template_icon(self, icon_value=0, **k):
        self.log.append(("tile", icon_value, False, None))

    def separator(self, *a, **k):
        pass

    def label(self, *a, **k):
        pass


def test_the_box_shows_ten_tiles_with_the_picked_one_marked(scene):
    from fresing_render.blender import ops_camera_moves as O
    a = film(scene)
    b = ready(scene, a, "SLIDE")
    a.blocks_index = 0
    log = []
    O.FRESING_PT_camera_tiles.draw(type("P", (), {"layout": Rec(log)})(), bpy.context)
    tiles = [x for x in log if x[0] == "tile"]
    rows = [x for x in log if x[0] == "fresing.camera_ready_made"]
    assert len(tiles) == len(rows) == len(KINDS)
    assert [x[1] for x in rows] == [cm.KINDS[k].label for k in KINDS]
    assert [x[3].move for x in rows if x[2]] == [b.mv_kind]


def test_the_plus_menu_has_camera_moves_in_place_of_the_one_row(scene):
    from fresing_render.blender.steps import camera_move
    log = []
    camera_move.add_menu(Rec(log))
    assert ("menu", "FRESING_MT_camera_moves_add", False, None) in log
    assert not any(x[1] == "Ready-made move" for x in log)
    assert [x[3].kind for x in log if x[0] == "fresing.block_add"] == [k.id for k in steps.all() if k.id != "CAMERA_MOVE"]


def test_a_move_from_the_plus_menu_goes_in_at_the_playhead_and_makes_a_film(scene):
    assert not len(scene.fresing.animations)
    scene.frame_set(1 + 25 * 3)
    assert bpy.ops.fresing.camera_move_add(move="PUSH_IN") == {"FINISHED"}
    a = scene.fresing.animations[0]
    b = a.blocks[a.blocks_index]
    assert (b.kind, b.mv_kind) == ("CAMERA_MOVE", "PUSH_IN")
    assert animation.block_end(b) > b.start == pytest.approx(3.0, abs=0.05)
    assert b.duration == pytest.approx(b.mv_pace_s, abs=0.01) and camera_moves.follows_pace(b)


def test_a_part_from_the_right_click_and_a_built_film(scene):
    cameras.add_camera(scene, "ISO", name="Start")
    a = film(scene)
    ready(scene, a, "ORBIT", seconds=2.0)
    built(scene, a)
    trolley = ob(scene, "TROLLEY")
    scene.frame_set(1 + 25 * 4)
    assert bpy.ops.fresing.camera_move_add(move="ORBIT", part=trolley.name) == {"FINISHED"}
    b = a.blocks[a.blocks_index]
    assert b.aim_name == "TROLLEY" and b.mv_side_on and b.start == pytest.approx(4.0, abs=0.05)
    assert animation.is_stale(scene)
    assert bpy.ops.fresing.camera_move_add(move="PUSH_IN", part="nothing by this name") == {"CANCELLED"}
