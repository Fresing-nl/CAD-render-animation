"""Fly-over, Follow, Focus pull and Shake on the built keys (task 0854e): on the test crane, a machine of 3 m, a ship of
130 m and a vehicle that drives; the camera's own numbers (place, sharp distance, f-stop), an option changed without a
Build, a part copied, removed or put in anew."""

import math
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
from mathutils import Matrix, Vector  # noqa: E402
from test_camera_move_step import (CRANE, HERE, SHIP, addon, built, film, in_picture, keys, new_scene, ob,  # noqa: E402, F401
                                   places, ready, same, scene, turn_boom, views)

from fresing_render.blender import animation, build, camera_moves, camera_path, cameras, joints, logic, rebake  # noqa: E402
from fresing_render.core import camera_moves as cm  # noqa: E402

SPLIT_FROM = "test_camera_move_step"
SIZES = {"crane": (CRANE, None), "small": (CRANE, 3.0), "ship": (SHIP, 130.0)}


def scaled(step, size, tmp):
    """A test model at ``size`` m (its longest side), standing on the ground; None: as drawn."""
    sc = new_scene(step, tmp)
    if size:
        lo, hi = logic.cached_bounds(sc)
        root = build.model_roots(sc)[0]
        root.matrix_world = Matrix.Scale(size / float((hi - lo).max()), 4) @ root.matrix_world
        bpy.context.view_layer.update()
        sc.fresing.bounds_valid = False
        logic.cached_bounds(sc)
    cameras.add_camera(sc, "ISO", name="Start")
    return sc


@pytest.fixture(params=SIZES, scope="function")
def machine(request, tmp_path):
    return scaled(*SIZES[request.param], tmp_path)


def parts_apart(sc):
    """(near, far): two small parts that stand far from each other along the model."""
    lo, hi = logic.cached_bounds(sc)
    size = float((hi - lo).max())
    got = []
    for o in sc.objects:
        if o.type == "MESH" and o.get(build.PROP_KIND) in build.MODEL_KINDS and o.get(build.PROP_UID):
            c = camera_path.corners_of(o)
            if 0.02 * size < float(np.ptp(c, axis=0).max()) < 0.3 * size:
                got.append((c.mean(axis=0), o))
    pairs = [(float(np.linalg.norm(a - b)), i, k) for i, (a, _o) in enumerate(got) for k, (b, _p) in enumerate(got)]
    _d, i, k = max(pairs)
    return got[i][1], got[k][1]


def pull(sc, a, near, far, **options):
    b = ready(sc, a, "FOCUS_PULL", part=near, **options)
    camera_moves.far_at(sc, b, far)
    return b


def boom_end(sc):
    """The part of the turning boom that goes the longest way."""
    from fresing_render.blender import logic as L
    return max((o for o in L.descendants(ob(sc, "BOOM.ASM")) if o.type == "MESH" and o.get(build.PROP_UID)),
               key=lambda o: math.hypot(*(camera_path.corners_of(o).mean(axis=0)[:2] - np.array((0.1, 0.3)))))


def way(p):
    return float(np.linalg.norm(np.diff(p, axis=0), axis=1).sum())


# ---------------------------------------------------------------------------
# Fly-over, Follow
# ---------------------------------------------------------------------------

def test_a_fly_over_never_goes_through_the_model(machine):
    a = film(machine)
    ready(machine, a, "FLY_OVER", seconds=2.0)
    built(machine, a)
    lo, hi = (np.array(v) for v in logic.cached_bounds(machine))
    pts = cameras._points(machine)
    got = list(views(machine))
    assert in_picture(got[0][1], got[0][2], pts) <= 1.001
    assert all(m[2, 3] > hi[2] for _f, m, _p in got)
    k = int(np.argmax((hi - lo)[:2]))
    assert abs(got[-1][1][k, 3] - got[0][1][k, 3]) > 0.9 * (hi - lo)[k]


@pytest.mark.parametrize("where", ["SIDE", "BEHIND"])
def test_a_follow_of_the_cranes_boom_is_steady_where_a_ride_swung(scene, where):
    """Study 0854: the boom turns 35 degrees; the ride along swung 7.9 m for the part's 2.7 m and ended at -0.87 m."""
    cameras.add_camera(scene, "ISO", name="Start")
    a = film(scene)
    turn_boom(scene, a, deg=35.0, seconds=3.0)
    part = boom_end(scene)
    b = ready(scene, a, "FOLLOW", part=part, seconds=4.0, where=where)
    built(scene, a)
    mids, low = [], []
    for _f, m, proj in views(scene):
        c = camera_path.corners_of(part)
        assert in_picture(m, proj, c) <= 0.9
        mids.append((c.min(axis=0) + c.max(axis=0)) / 2)
        low.append(m[2, 3])
    assert way(np.array(mids)) > 1.0
    assert way(places(scene)) < 1.15 * way(np.array(mids)) and min(low) > 0.3
    assert "STILL" not in dict(camera_moves.words(scene, a, b))


def test_follow_an_option_changes_the_keys_as_a_build_does(scene):
    cameras.add_camera(scene, "ISO", name="Start")
    a = film(scene)
    turn_boom(scene, a, deg=35.0, seconds=2.0)
    b = ready(scene, a, "FOLLOW", part=boom_end(scene), seconds=2.0)
    built(scene, a)
    was = keys(scene)
    b.mv_lag = "LOOSE"
    b.mv_where = "BEHIND"
    now = keys(scene)
    assert not same(was, now) and not animation.is_stale(scene)
    animation.bake(scene, a)
    assert same(now, keys(scene))


def test_a_follow_of_a_part_that_stands_still_says_so(scene):
    cameras.add_camera(scene, "ISO", name="Start")
    a = film(scene)
    b = ready(scene, a, "FOLLOW", part=ob(scene, "TROLLEY"), seconds=1.0)
    animation.bake(scene, a)
    assert "STILL" in dict(camera_moves.words(scene, a, b))
    b.aim_uid = b.aim_name = ""
    assert camera_moves.row(camera_moves.words(scene, a, b))[::2] == ("Pick its part", True)


def test_a_follow_of_a_vehicle_on_its_way(tmp_path):
    """The test car drives its eight: the camera stays behind it, above the ground, and the car in the picture."""
    from fresing_render.blender.tour_sets import vehicle_drive as VD
    sc = new_scene(os.path.join(HERE, "data", "test_car.step"), tmp_path)
    cameras.add_camera(sc, "ISO", name="Start")
    car = build.model_roots(sc)[0]
    a = VD.set_up(sc, car, None)["car"]
    sc.fresing.animations_index = sc.fresing.animations.find(a.name)
    for i in reversed([i for i, x in enumerate(a.blocks) if x.kind == "CAMERA"]):
        a.blocks.remove(i)
    drive = next(x for x in a.blocks if x.kind == "DRIVE")
    b = ready(sc, a, "FOLLOW", part=ob(sc, "Body"), start=drive.start, seconds=min(8.0, drive.duration))
    assert b.mv_where == "BEHIND"                             # (a vehicle: from behind, by itself)
    animation.bake(sc, a)
    f1 = animation.frame_of(a, b.start + b.duration)
    f0 = animation.frame_of(a, b.start)
    body = ob(sc, "Body")
    prev, turned, ahead = None, [], []
    for f, m, proj in views(sc, range(f0, f1 + 1, 5)):
        c = camera_path.corners_of(body)
        mid = (c.min(axis=0) + c.max(axis=0)) / 2
        assert in_picture(m, proj, c) <= 1.0, f
        assert m[2, 3] > 0.3, f
        if prev is not None and np.linalg.norm((mid - prev)[:2]) > 0.05:
            go = (mid - prev)[:2] / np.linalg.norm((mid - prev)[:2])
            look = -m[:2, 2] / np.linalg.norm(m[:2, 2])
            ahead.append(float(go @ look))
            turned.append(math.atan2(go[1], go[0]))
        prev = mid
    assert np.ptp(np.unwrap(turned)) > math.radians(60.0)       # it really went round bends
    assert min(ahead) > 0.0 and np.mean(ahead) > 0.7, ahead    # (an eight of 5 m: the camera cuts its corners)


# ---------------------------------------------------------------------------
# Focus pull
# ---------------------------------------------------------------------------

def test_a_focus_pull_shows_its_side_and_takes_yours(scene):
    near, far = parts_apart(scene)
    a = film(scene)
    b = pull(scene, a, near, far, seconds=1.0)
    built(scene, a)
    c = camera_path.corners_of(near)
    mid = (c.min(axis=0) + c.max(axis=0)) / 2

    def side():
        return cm.side_of(places(scene)[0], mid)
    assert math.degrees(b.mv_side_shown) == pytest.approx(side(), abs=0.1)
    b.mv_side_shown = math.radians(-90.0)
    assert side() == pytest.approx(-90.0, abs=0.1) and not animation.is_stale(scene)


def dof(sc):
    d = sc.camera.data.dof
    return d.use_dof, d.focus_distance, d.aperture_fstop


def test_a_focus_pull_goes_from_the_near_part_to_the_far_one(machine):
    near, far = parts_apart(machine)
    a = film(machine)
    b = pull(machine, a, near, far, seconds=3.0)
    built(machine, a)
    assert "NO_PULL" not in dict(camera_moves.words(machine, a, b))
    dist, stops, reach = [], [], []
    for f, m, proj in views(machine):
        inv = np.linalg.inv(m)
        z = [-(inv @ np.append((lambda c: (c.min(axis=0) + c.max(axis=0)) / 2)(camera_path.corners_of(o)), 1.0))[2]
             for o in (near, far)]
        on, sharp, stop = dof(machine)
        assert on and machine.camera.data.dof.focus_object is None
        dist.append((*z, sharp))
        stops.append(stop)
        reach.append(in_picture(m, proj, camera_path.corners_of(near)))
    assert dist[0][2] == pytest.approx(dist[0][0], rel=1e-3) and dist[-1][2] == pytest.approx(dist[-1][1], rel=1e-3)
    assert np.ptp(stops) < 1e-6 and max(reach) <= 1.0
    f, (n, w) = machine.camera.data.lens / 1000, dist[0][:2]
    blur = f * f * (w - n) / (stops[0] * w * (n - f)) / (machine.camera.data.sensor_width / 1000) * 1920
    assert 8.0 < blur < 60.0                                         # points across, in a picture 1920 wide
    mid = dist[len(dist) // 2]
    assert mid[0] < mid[2] < mid[1]


def test_the_film_round_a_focus_pull_keeps_its_own_blur(scene):
    """A film without blur has none before and after it; one that has blur gets its own back; and the pull taken out."""
    cam = cameras.add_camera(scene, "ISO", name="Start")
    near, far = parts_apart(scene)
    for on in (False, True):
        cameras.set_blur(cam, scene, "STRONG" if on else "NONE")
        stop = cam.data.dof.aperture_fstop
        a = film(scene, f"Pull {on}")
        turn_boom(scene, a, seconds=4.0)
        b = pull(scene, a, near, far, start=1.0, seconds=2.0)
        built(scene, a)
        stop = cam.data.dof.aperture_fstop                  # (Build set the camera to its sharp spot anew)
        own = stop if on else animation.SHARP
        scene.frame_set(5)
        assert dof(scene)[2] == pytest.approx(own, rel=1e-3)
        scene.frame_set(animation.frame_of(a, 2.0))
        assert dof(scene)[2] < animation.SHARP and dof(scene)[2] <= own * 1.001    # (never less blur than the film has)
        want = keys(scene)
        b.mv_when = "LATE"
        b.mv_when = "MIDDLE"
        assert same(want, keys(scene))
        b.mv_kind = "ORBIT"                                            # no pull any more: as it was
        assert not any("aperture" in k for k in keys(scene))
        assert scene.camera.data.dof.use_dof is on and scene.camera.data.dof.aperture_fstop == pytest.approx(stop)
        b.mv_kind = "FOCUS_PULL"
        assert same(want, keys(scene))


def test_a_focus_pull_through_a_camera_without_perspective_says_so(scene):
    cam = cameras.add_camera(scene, "ISO", name="Start")
    cam.data.type = "ORTHO"
    near, far = parts_apart(scene)
    a = film(scene)
    b = pull(scene, a, near, far, seconds=1.0)
    info = animation.bake(scene, a)
    assert any("no perspective" in w for w in info["warnings"]), info["warnings"]
    assert camera_moves.row(camera_moves.words(scene, a, b))[2]


def test_the_far_part_goes_with_its_step(scene):
    """Picked with the button, copied with the step, named when it is gone, read again by a re-bake."""
    from fresing_render.blender import part_rows, remove
    cameras.add_camera(scene, "ISO", name="Start")
    near, far = parts_apart(scene)
    a = film(scene)
    b = ready(scene, a, "FOCUS_PULL", seconds=1.0)
    a.blocks_index = 0
    for o, side in ((near, False), (far, True)):
        bpy.ops.object.select_all(action="DESELECT")
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        assert bpy.ops.fresing.camera_move_part(far=side) == {"FINISHED"}
    assert b.aim_uid and b.far_uid and b.aim_uid != b.far_uid
    assert animation.block_label(b) == f"Focus pull: {b.aim_name} to {b.far_name}"
    assert bpy.ops.fresing.block_duplicate() == {"FINISHED"}
    assert a.blocks[1].far_uid == b.far_uid
    b = a.blocks[0]
    assert far in rebake.camera_objects(scene) or not rebake.camera_objects(scene)
    b.far_uid = "gone"
    assert "GONE" in dict(camera_moves.words(scene, a, b)) and b.far_name in dict(camera_moves.words(scene, a, b))["GONE"]
    a.blocks_index = 0
    assert bpy.ops.fresing.camera_move_part(far=True, clear=True) == {"FINISHED"} and not b.far_uid


# ---------------------------------------------------------------------------
# Shake
# ---------------------------------------------------------------------------

def plain(sc, a, mode, start, seconds, **kw):
    b = a.blocks.add()
    b.kind, b.camera_mode, b.start, b.duration = "CAMERA", mode, start, seconds
    for k, v in kw.items():
        setattr(b, k, v)
    return b


def raw(sc):
    return {k: v.tobytes() for k, v in keys(sc).items()}


def test_no_shake_is_the_film_as_it_was_to_the_last_bit(scene, monkeypatch):
    start = cameras.add_camera(scene, "ISO", name="Start")
    side = cameras.add_camera(scene, "FRONT", name="Side")
    a = film(scene)
    plain(scene, a, "CUT", 0.0, 0.0, camera=start)
    plain(scene, a, "MOVE", 1.0, 1.0, camera=side)
    plain(scene, a, "ORBIT", 2.0, 1.0, orbit_angle=1.0)
    ready(scene, a, "PUSH_IN", start=3.0, seconds=1.0)
    with monkeypatch.context() as m:
        m.setattr(camera_moves, "shake_track", lambda *_a, **_k: None)       # (as before the task)
        animation.bake(scene, a)
        was = raw(scene)
    animation.bake(scene, a)
    assert raw(scene) == was
    for b in a.blocks:                                     # put on and taken off again: the same film
        b.cam_shake = "WALK"
        assert raw(scene) != was
        b.cam_shake_strength = 0.0
        assert raw(scene) == was
        b.cam_shake_strength = 1.0
        b.cam_shake = "NONE"
        assert raw(scene) == was
    assert not animation.is_stale(scene)


@pytest.mark.parametrize("kind", list(cm.SHAKES))
def test_shake_on_every_kind_of_camera_step(scene, kind):
    """A cut shakes until the next camera step, a move for its length; soft at both ends; twice as strong is twice as far."""
    start = cameras.add_camera(scene, "ISO", name="Start")
    side = cameras.add_camera(scene, "FRONT", name="Side")
    a = film(scene, tail=0.0)
    plain(scene, a, "CUT", 0.0, 0.0, camera=start)
    plain(scene, a, "MOVE", 2.0, 2.0, camera=side)
    ready(scene, a, "ORBIT", start=4.0, seconds=2.0)
    built(scene, a)
    still = [m for _f, m, _p in views(scene)]
    turns = {}
    for strength in (1.0, 2.0):
        for b in a.blocks:
            b.cam_shake, b.cam_shake_strength = kind, strength
        got = [m for _f, m, _p in views(scene)]
        turns[strength] = np.array([math.degrees(math.acos(min(1.0, max(-1.0, float(-x[:3, 2] @ -y[:3, 2])))))
                                    for x, y in zip(still, got)])
    fps = animation.fps_of(a)
    cuts = [1, 1 + round(2 * fps), 1 + round(4 * fps)]
    for f0, f1 in zip(cuts, cuts[1:]):                              # (the ready-made step stands further off: not compared)
        one = turns[1.0][f0 - 1:f1 - 1]
        assert one[0] < 0.03 and one[-1] < 0.12 and 0.05 < one.max() < 2.5, (kind, one.max())
        assert turns[2.0][f0 - 1:f1 - 1].max() == pytest.approx(2 * one.max(), rel=0.15)
    was = raw(scene)
    animation.bake(scene, a)
    assert same({k: np.frombuffer(v).reshape(-1, 2) for k, v in was.items()}, keys(scene))


def test_a_shaken_loop_closes(scene):
    cameras.add_camera(scene, "ISO", name="Start")
    a = film(scene)
    b = ready(scene, a, "LOOP", seconds=3.0)
    b.cam_shake = "HANDHELD"
    built(scene, a)
    look = np.array([m[:3, 2] for _f, m, _p in views(scene)])
    step = np.linalg.norm(np.diff(np.vstack([look, look[:3]]), axis=0), axis=1)
    bend = np.abs(np.diff(step))
    assert bend[-3:].max() <= bend[:-3].max() * 1.05               # over the seam as everywhere else
    b.cam_shake = "NONE"
    calm = np.array([m[:3, 2] for _f, m, _p in views(scene)])
    assert np.linalg.norm(look - calm, axis=1)[0] > 0 or np.linalg.norm(look - calm, axis=1).max() > 1e-3


def test_make_it_a_curve_leaves_the_shake_out(scene):
    start = cameras.add_camera(scene, "ISO", name="Start")
    a = film(scene)
    plain(scene, a, "CUT", 0.0, 0.0, camera=start)
    b = plain(scene, a, "ORBIT", 0.0, 2.0, orbit_angle=1.0)
    built(scene, a)
    calm = camera_path.keyed_views(scene, a, b)
    b.cam_shake, b.cam_shake_strength = "WALK", 3.0
    shaken = camera_path.keyed_views(scene, a, b)
    for x, y in zip(calm, shaken):
        assert np.allclose(np.array(x, dtype=float), np.array(y, dtype=float), atol=2e-3)


# ---------------------------------------------------------------------------
# "Move to" as an arc: between all the standard views
# ---------------------------------------------------------------------------

def test_an_arc_keeps_the_machine_in_the_picture_between_all_standard_views(machine):
    names = ("ISO", "FRONT", "BACK", "LEFT", "RIGHT", "TOP")
    cams = {n: cameras.add_camera(machine, n, name=f"View {n}") for n in names}
    a = film(machine, tail=0.0)
    t, order = 0.0, []
    for i, x in enumerate(names):                            # every pair once, as cut + move
        for y in names[i + 1:]:
            plain(machine, a, "CUT", t, 0.0, camera=cams[x])
            plain(machine, a, "MOVE", t, 0.5, camera=cams[y], cam_arc=True)
            order.append((x, y, t))
            t += 0.6
    built(machine, a)
    pts = cameras._points(machine)
    for x, y, t in order:
        f0, f1 = (animation.frame_of(a, v) for v in (t, t + 0.5))
        got = [in_picture(m, p, pts) for _f, m, p in views(machine, range(f0, f1 + 1))]
        assert max(got) <= max(1.0, got[0], got[-1]) + 1e-3, (x, y, max(got))


# ---------------------------------------------------------------------------
# the sliders beside the words
# ---------------------------------------------------------------------------

def test_a_slider_moves_the_camera_at_once(scene):
    cameras.add_camera(scene, "ISO", name="Start")
    a = film(scene)
    b = ready(scene, a, "ORBIT", seconds=2.0)
    animation.bake(scene, a)
    word = raw(scene)
    for key, value in (("height", math.radians(60.0)), ("distance", 200.0)):
        was = raw(scene)
        setattr(b, f"mv_{key}_by", value)
        assert raw(scene) != was, key                       # no Build in between
        assert getattr(b, f"mv_{key}_by") == pytest.approx(value, rel=1e-5)
        assert not animation.is_stale(scene)
    b.mv_height, b.mv_distance = b.mv_height, b.mv_distance  # the words picked again, also the same ones
    assert b.mv_height_own == b.mv_distance_own == camera_moves.NO_OWN
    assert raw(scene) == word


def test_the_speed_slider_sets_the_length(scene):
    cameras.add_camera(scene, "ISO", name="Start")
    a = film(scene)
    b = ready(scene, a, "ORBIT")
    normal = b.duration
    assert b.mv_pace_by == pytest.approx(100.0)
    b.mv_pace_by = 200.0
    assert b.duration == pytest.approx(normal / 2.0, abs=0.11) and camera_moves.follows_pace(b)
    b.duration_typed = 4.0
    b.mv_pace_by = 50.0
    assert b.duration == pytest.approx(normal * 2.0, abs=0.11)
    b.mv_pace = "NORMAL"
    assert b.duration == pytest.approx(normal) and b.mv_pace_by == pytest.approx(100.0)


def test_a_copied_step_keeps_its_sliders(scene):
    cameras.add_camera(scene, "ISO", name="Start")
    a = film(scene)
    b = ready(scene, a, "FOLLOW", part=ob(scene, "BOOM"), seconds=2.0)
    for words in (True, False):
        b = a.blocks[0]
        b.mv_lag, b.mv_height, b.mv_pace = "LOOSE", "HIGH", "QUICK"
        if not words:
            b.mv_lag_by, b.mv_height_by, b.cam_shake_speed = 0.9, math.radians(50.0), 1.6
        a.blocks_index = 0
        bpy.ops.fresing.block_duplicate()
        b, c = a.blocks[0], a.blocks[len(a.blocks) - 1]
        assert camera_moves.choices(b, 2.0) == camera_moves.choices(c, 2.0)
        for key in camera_moves.SLIDERS:
            assert getattr(b, f"mv_{key}_own") == getattr(c, f"mv_{key}_own"), (words, key)


def test_shake_speed_on_a_plain_step(scene):
    start = cameras.add_camera(scene, "ISO", name="Start")
    a = film(scene)
    plain(scene, a, "CUT", 0.0, 0.0, camera=start)
    b = plain(scene, a, "ORBIT", 0.5, 2.0, orbit_angle=1.0)
    b.cam_shake = "WALK"
    animation.bake(scene, a)
    was = raw(scene)
    b.cam_shake_speed = 2.0
    assert raw(scene) != was
    b.cam_shake_speed = 1.0
    assert raw(scene) == was


def test_follow_warnings_belong_to_their_own_step(scene):
    cameras.add_camera(scene, "ISO", name="Start")
    a = film(scene)
    turn_boom(scene, a, deg=35.0, seconds=3.0)
    part = boom_end(scene)
    ready(scene, a, "FOLLOW", part, start=0, seconds=3)
    ready(scene, a, "FOLLOW", part, start=4, seconds=3)

    def check():
        built(scene, a)
        assert "STILL" in dict(camera_moves.words(scene, a, a.blocks[2]))
        assert "STILL" not in dict(camera_moves.words(scene, a, a.blocks[1]))

    check()
    root = build.model_roots(scene)[0]
    path = os.path.join(HERE, "data", "test_crane_b.step")
    assert bpy.ops.fresing.import_step(filepath=path, quality="draft", update_root=root.name) == {"FINISHED"}
    check()
