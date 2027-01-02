"""A machine on track sets in Blender (task 0868a): found, set up, driven by hand, along a path and on a joint of its own; a
model update, a copy, a Remove, a save. Blender as a module (no window); the Set-up window with clicks:
tools/ui_test_tracksets.py. The model: tests/data/test_tracksets.step (tools/make_test_tracksets.py)."""

import math
import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import (animation, build, copy, drive as DR, joints, logic, ops_track_ride as OPS,  # noqa: E402
                                    reimport, remove, track_ride as TR, tracks, workspaces)
from fresing_render.core import track_sets as S  # noqa: E402

MODEL = os.path.join(os.path.dirname(__file__), "data", "test_tracksets.step")
U = "TEST.TRACKSETS#1"


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    assert bpy.ops.fresing.import_step(filepath=MODEL, quality="draft") == {"FINISHED"}
    scene = bpy.context.scene
    workspaces.switch(scene, "All functions")
    return scene


@pytest.fixture(scope="module")
def saved(tmp_path_factory):
    """The test machine set up, saved once: every test opens it (which is a save and an open of its own)."""
    scene = fresh()
    OPS.example(scene, uid(scene, U))
    path = str(tmp_path_factory.mktemp("m") / "machine.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    return path


def opened(path):
    bpy.ops.wm.open_mainfile(filepath=path)
    scene = bpy.context.scene
    return scene, TR.active(scene)


def uid(scene, u):
    return next(o for o in scene.objects if o.get(build.PROP_UID) == u)


def beam(scene, k=1):
    return uid(scene, f"{U}/TRACK SET.ASM#{k}/SET BEAM#1")


def at(ob):
    bpy.context.view_layer.update()
    return np.array(ob.matrix_world, float)


def ground(f, x0=-12.0, x1=30.0, y=9.0, step=0.25):
    xs, ys = np.arange(x0, x1 + 1e-6, step), np.arange(-y, y + 1e-6, step)
    X, Y = np.meshgrid(xs, ys)
    V = np.stack([X, Y, f(X, Y) + 0 * X], -1).reshape(-1, 3)
    nx, ny = len(xs), len(ys)
    i = np.arange((ny - 1) * nx).reshape(ny - 1, nx)[:, :-1].ravel()
    me = bpy.data.meshes.new("Ground")
    me.from_pydata(V.tolist(), [], np.stack([i, i + 1, i + nx + 1, i + nx], -1).tolist())
    ob = bpy.data.objects.new("Ground", me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def hills(x, y):
    f = np.clip((x - 6) / 5, 0, 1)
    return f * (0.10 * np.sin(x * 0.8 + 0.3 * y) + 0.05 * np.sin(y * 0.7 - x * 0.4)) + np.clip(x - 14, 0, 6) * 0.08


def links(scene, frame):
    """{track: (n, 3) every point of its links, world} at a frame."""
    scene.frame_set(frame)
    dg = bpy.context.evaluated_depsgraph_get()
    out = {}
    for it in tracks.items(scene):
        P = []
        for o in tracks.parts_of(scene, it):
            e = o.evaluated_get(dg)
            c = np.empty(len(e.data.vertices) * 3, np.float32)
            e.data.vertices.foreach_get("co", c)
            M = np.array(e.matrix_world, float)
            P.append(c.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3])
        out[it.name] = np.concatenate(P)
    return out


def on_ground(scene, f, frames, most=0.03):
    """Every track's links touch the ground and none cuts into it by more than ``most``; the links that carry stand still
    between two frames. Returns the most a carrying link slid (m per frame)."""
    slid = 0.0
    for k in frames:
        a, b = links(scene, k), links(scene, k + 1)
        for name, P in a.items():
            gap = P[:, 2] - f(P[:, 0], P[:, 1])
            assert -most < gap.min() < most, (k, name, gap.min())
            low = np.argsort(gap)[:12]
            slid = max(slid, float(np.abs(b[name][low] - P[low])[:, :2].max()))
    return slid


# ------------------------------------------------------------------------------------------------------------- the set-up

def test_the_sets_and_their_pins_are_found_and_the_joints_made(saved):
    scene, rig = opened(saved)
    sp = TR.spec(rig)
    import make_test_tracksets as M
    n = M.NUMBERS
    assert [s["name"] for s in sp["sets"]] == ["Front left", "Front right", "Rear left", "Rear right"]
    for s, (x, y) in zip(sp["sets"], n["sets"]):
        assert s["pivot"] == pytest.approx([x, y, n["pivot_z"]], abs=1e-4) and s["from"] == "pin"
        assert sorted(t["y"] for t in s["tracks"]) == pytest.approx([y - n["track_y"], y + n["track_y"]], abs=1e-4)
        assert all(t["half"] == pytest.approx(n["half_width"], abs=1e-4) for t in s["tracks"])
        a, b, _c, _d = S.box_of(s)
        assert b - a == pytest.approx(n["flat"], abs=0.25)
    assert not TR.notes(scene, rig) and not TR.is_stale(rig) and TR.why_not(scene, rig) == ""
    js = TR.joints_of(scene, rig)
    assert len(js) == 4 * 5
    for i in range(4):                                                      # + tilt: the front goes up; + side: the left
        nose, left = at(beam(scene, i + 1)) @ [0.9, 0, 0.5, 1], at(beam(scene, i + 1)) @ [0, 0.3, 0.5, 1]
        joints.set_value(js[f"s{i}.tilt"], 0.1)
        assert (at(beam(scene, i + 1)) @ [0.9, 0, 0.5, 1])[2] > nose[2] + 0.08
        joints.set_value(js[f"s{i}.tilt"], 0.0)
        joints.set_value(js[f"s{i}.side"], 0.05)
        assert (at(beam(scene, i + 1)) @ [0, 0.3, 0.5, 1])[2] > left[2] + 0.01
        joints.set_value(js[f"s{i}.side"], 0.0)


def test_forward_runs_the_tracks_and_back_to_start(saved):
    scene, rig = opened(saved)
    before = at(rig.top), links(scene, 1)
    rig.forward = 0.35
    bpy.context.view_layer.update()
    assert at(rig.top)[0, 3] == pytest.approx(before[0][0, 3] + 0.35, abs=1e-5)
    now = links(scene, 1)
    for name, P in before[1].items():                                       # the links on the ground stay where they are
        low = np.flatnonzero((P[:, 2] < 0.002) & (np.abs(P[:, 0]) % 4.2 < 0.4))
        assert len(low) > 4 and np.abs(now[name][low] - P[low]).max() < 1e-3, name
    TR.back_to_start(scene, rig)
    assert np.abs(at(rig.top) - before[0]).max() < 1e-6 and rig.forward == 0.0


def test_a_drive_over_hills_lies_on_the_ground_and_stop_puts_it_back(saved):
    scene, rig = opened(saved)
    ground(hills)
    rest = at(beam(scene))
    item = DR.add(scene, rig.top, [(0, 0), (12, 0), (18, 2)])
    assert DR.read(item).kind == "tracked"                                  # it says itself how it drives
    item.speed = 0.8
    a, _b = DR.add_step(scene, item)
    got = animation.bake(scene, a)
    assert not [w for w in got["warnings"] if "bends" not in w], got["warnings"]
    uid_, ride = TR.RIDES[item.name]
    assert uid_ == rig.uid and np.degrees(np.abs(ride.tilt)).max() > 2.0
    end = scene.frame_end
    slid = on_ground(scene, hills, range(30, end - 1, max((end - 31) // 7, 1)))
    assert slid < 0.012                                                     # (in the bend a track always slides a little)
    assert rig.last.startswith("The sets move at their pivots")
    animation.clear_keys(scene)
    assert np.abs(at(beam(scene)) - rest).max() < 1e-6
    assert all(abs(joints.get_value(j)) < 1e-9 for j in TR.joints_of(scene, rig).values())


def test_track_against_ground_on_a_straight_line(saved):
    """The brief: within 1 mm in 100 m."""
    scene, rig = opened(saved)
    item = DR.add(scene, rig.top, [(0, 0), (100, 0)])
    item.speed = 4.0
    a, _b = DR.add_step(scene, item)
    animation.bake(scene, a)
    scene.frame_set(scene.frame_end)
    bpy.context.view_layer.update()
    went = at(rig.top)[0, 3]
    assert went == pytest.approx(100.0, abs=1e-3)
    for k, j in TR.joints_of(scene, rig).items():
        if k.endswith(".run"):
            assert joints.get_value(j) == pytest.approx(went, abs=1e-3), k
    assert on_ground(scene, lambda x, y: 0 * x, [40, scene.frame_end // 2]) < 1e-3


def test_a_machine_on_a_joint_of_its_own_gets_the_same(saved):
    scene, rig = opened(saved)
    TR.take_off(scene, rig)
    top = uid(scene, U)
    kids = [o for o in top.children if o.get(build.PROP_KIND) in build.MODEL_KINDS]
    joints.create(scene, "SLIDE", kids, Vector((0, 0, 1)), Vector((1, 0, 0)), name="Travel", base=top)
    bpy.context.view_layer.update()
    rig = TR.pick_frame(scene, [uid(scene, f"{U}/FRAME.ASM#1/DECK#1")])
    assert TR.draft(rig)["on"] == "Travel"
    TR.set_up(scene, rig)
    ground(hills)
    rest = at(beam(scene))
    a = scene.fresing.animations.add()
    a.name, a.fps = "Slide", "25"
    b = a.blocks.add()
    b.kind, b.joint, b.start, b.duration, b.to_dist, b.easing = "JOINT", "Travel", 0.0, 15.0, 14.0, "LINEAR"
    got = animation.bake(scene, a)
    assert not got["warnings"] and "Travel" in TR.RIDES
    assert on_ground(scene, hills, range(20, scene.frame_end - 1, 60)) < 0.008
    animation.clear_keys(scene)
    assert np.abs(at(beam(scene)) - rest).max() < 1e-6
    joints.find(scene, "Travel").name = "Way"
    assert TR.spec(TR.active(scene))["on"] == "Way"


def test_a_model_update_a_copy_and_a_remove(saved):
    scene, rig = opened(saved)
    rest = at(beam(scene))
    root = rig.top
    got = reimport.update_model(bpy.context, root, root["fr_cache"])
    rig = TR.active(scene)
    assert not got["notes"] and len(TR.joints_of(scene, rig)) == 20 and not TR.is_stale(rig)
    assert np.abs(at(beam(scene)) - rest).max() < 1e-5
    assert all(t.drive.endswith(" run") for t in tracks.items(scene))
    p = copy.paste(scene, [rig.top])
    assert p["machines"] == 1 and len(TR.rigs(scene)) == 2 and any("machine on track sets" in t for t in copy.summary(p))
    two = TR.rigs(scene)[1]
    assert TR.why_not(scene, two) == "" and len(TR.joints_of(scene, two)) == 20
    joints.set_value(TR.joints_of(scene, two)["s0.tilt"], 0.1)
    assert np.abs(at(beam(scene)) - rest).max() < 1e-5                      # the first one does not move with it
    remove.remove(scene, [two.top])
    assert len(TR.rigs(scene)) == 1
    remove.remove(scene, [uid(scene, f"{U}/TRACK SET.ASM#4")])              # one set goes: the machine keeps three
    rig = TR.active(scene)
    assert [s["name"] for s in TR.spec(rig)["sets"]] == ["Front left", "Front right", "Rear left"]
    assert TR.why_not(scene, rig) == ""


def test_taken_off_the_tracks_run_as_before(saved):
    scene, rig = opened(saved)
    TR.take_off(scene, rig)
    assert not len(TR.rigs(scene)) and all(t.drive == "" for t in tracks.items(scene))
    assert not [j.name for j in scene.fresing.joints if j.motion is not None and (TR.TAG in j.motion or TR.SEAT in j.motion)]
    for it in tracks.items(scene):
        assert joints.is_valid(joints.find(scene, it.joint))


# ------------------------------------------------------------------------------------------------------- clicks and refusals

def test_sets_from_plain_parts_and_what_is_refused():
    scene = fresh()
    deck = uid(scene, f"{U}/FRAME.ASM#1/DECK#1")
    with pytest.raises(RuntimeError, match="Click a part"):
        TR.pick_frame(scene, [])
    rig = TR.pick_frame(scene, [deck])
    assert TR.draft(rig)["sets"] == []
    with pytest.raises(RuntimeError, match="no sets"):
        TR.set_up(scene, rig)
    for k in (1, 2, 3, 4):
        TR.add_set(scene, rig, [uid(scene, f"{U}/TRACK SET.ASM#{k}/TRACK.ASM#{q}") for q in (1, 2)] + [beam(scene, k)])
        if k == 1:
            with pytest.raises(RuntimeError, match="two sets or more"):
                TR.set_up(scene, rig)
    with pytest.raises(RuntimeError, match="belong to"):
        TR.add_set(scene, rig, [beam(scene, 2)])
    sp = TR.draft(rig)
    assert [s["name"] for s in sp["sets"]] == ["Front left", "Front right", "Rear left", "Rear right"]
    assert all(len(s["tracks"]) == 2 and s["from"] == "pin" for s in sp["sets"])
    assert any("no links run" in n.text for n in TR.notes(scene, rig))
    rig.sets[0].name, rig.sets[0].tilt, rig.sets[0].side = "Nose", math.radians(8), 0.0
    rig.level = "LEVEL"
    assert rig.stroke == pytest.approx(S.STROKE[S.LEVEL])
    TR.set_pivot(scene, rig, 1, [uid(scene, f"{U}/TRACK SET.ASM#2/TRACK.ASM#1/TRACK DRIVE WHEEL#1")])
    assert TR.draft(rig)["sets"][1]["from"] == "clicked"
    assert any("behind the middle" in n.text for n in TR.notes(scene, rig))
    TR.clear_pivot(scene, rig, 1)
    TR.set_up(scene, rig)
    rig = TR.active(scene)
    js = TR.joints_of(scene, rig)
    assert "s0.side" not in js and "s1.side" in js and len(js) == 11
    rig.sets[2].tilt = math.radians(9)
    assert TR.is_stale(rig) and "Set it up again" in TR.why_not(scene, rig)
    TR.set_up(scene, rig)
    assert not TR.is_stale(rig) and len(TR.joints_of(scene, TR.active(scene))) == 11


def test_a_model_drawn_another_way_round_is_the_same_machine(saved):
    """Turned about the upright line, laid on its side by its maker and mirrored: forward stays forward, + tilt lifts the
    front."""
    for M in (Matrix.Rotation(0.7, 4, "Z") @ Matrix.Translation((3, 1, 0)), Matrix.Rotation(math.radians(90), 4, "Z"),
              Matrix.Scale(-1.0, 4, (0, 1, 0))):
        scene, rig = opened(saved)
        TR.take_off(scene, rig)
        top = uid(scene, U)
        top.matrix_world = M @ top.matrix_world
        bpy.context.view_layer.update()
        rig = TR.pick_frame(scene, [uid(scene, f"{U}/FRAME.ASM#1/DECK#1")])
        assert len(TR.draft(rig)["sets"]) == 4 and not TR.notes(scene, rig)
        TR.set_up(scene, rig)
        rig = TR.active(scene)
        P = TR.place_now(scene, rig)
        assert np.linalg.det(P[:3, :3]) == pytest.approx(1.0, abs=1e-5) and P[2, 2] == pytest.approx(1.0, abs=1e-6)
        before = links(scene, 1)
        rig.forward = 0.3
        now = links(scene, 1)
        for name, Q in before.items():
            c = Q.mean(0)
            low = np.flatnonzero((Q[:, 2] < 0.002) & (np.linalg.norm(Q[:, :2] - c[:2], axis=1) < 0.4))
            assert len(low) and np.abs(now[name][low] - Q[low]).max() < 2e-3, name
        TR.back_to_start(scene, rig)
        for i, s in enumerate(TR.spec(rig)["sets"]):
            j = TR.joints_of(scene, rig)[f"s{i}.tilt"]
            obs = [o for o in TR.parts_below(rig.top, scene) if TR._uid(o) in s["parts"] and o.get(build.PROP_NAME) == "SET BEAM"]
            nose = P @ np.append(np.array(s["pivot"]) + [0.9, 0, -0.4], 1.0)
            rel = np.linalg.inv(at(obs[0])) @ nose
            joints.set_value(j, 0.1)
            assert (at(obs[0]) @ rel)[2] > nose[2] + 0.05
            joints.set_value(j, 0.0)


def test_the_buttons_and_the_five_steps():
    from fresing_render.blender import ui_setup
    scene = fresh()
    OPS.add_test_tracks(scene, uid(scene, U))
    assert bpy.ops.fresing.trackset_setup("EXEC_DEFAULT", new=True) == {"FINISHED"} and scene.fresing.setup_kind == "TRACKED"
    assert bpy.ops.fresing.trackset_frame(names=uid(scene, f"{U}/FRAME.ASM#1/CABIN#1").name) == {"FINISHED"}
    rig = TR.active(scene)
    assert bpy.ops.fresing.trackset_drop(index=3) == {"FINISHED"} and len(rig.sets) == 3
    assert bpy.ops.fresing.trackset_find() == {"FINISHED"} and len(rig.sets) == 4
    assert bpy.ops.fresing.trackset_turn() == {"FINISHED"}
    assert TR.draft(rig)["sets"][0]["pivot"][:2] == pytest.approx([4.2, 3.0], abs=1e-4)
    assert bpy.ops.fresing.trackset_turn() == {"FINISHED"}
    rig.sets[0].tilt = math.radians(7)
    assert bpy.ops.fresing.trackset_same() == {"FINISHED"}
    assert [round(math.degrees(s.tilt)) for s in rig.sets] == [7] * 4
    assert bpy.ops.fresing.trackset_make() == {"FINISHED"}
    assert all(done(bpy.context) for done in ui_setup.CHECKS["TRACKED"])
    assert len(ui_setup.SETUPS["TRACKED"][1]) == len(ui_setup.CHECKS["TRACKED"])
    assert bpy.ops.fresing.trackset_start() == {"FINISHED"}
    assert bpy.ops.fresing.trackset_remove() == {"FINISHED"} and not len(TR.rigs(scene))
    assert logic.world(beam(scene)).translation.z == pytest.approx(0.0, abs=1e-6)


def test_the_3d_page_takes_it_along(saved, tmp_path):
    from fresing_render.blender import web3d
    scene, rig = opened(saved)
    ground(hills, step=1.0)
    item = DR.add(scene, rig.top, [(0, 0), (6, 0)])
    item.speed = 2.0
    a, _b = DR.add_step(scene, item)
    animation.bake(scene, a)
    out = str(tmp_path / "a.glb")
    got = web3d.export(scene, out, size=512, animation=True, page=False, light="LIVE")
    assert got["parts"] == 252 and got["still_tracks"] == 0 and got["animated"]


def test_joints_taken_away_by_hand_can_be_mended():
    """A run joint: Set it up again brings it back and the links stand still on the ground. A wheel's own joint: it says which
    track to add again, and that is enough."""
    sc = fresh()
    rig = OPS.example(sc, uid(sc, U))
    ground(hills)

    def drive_it():
        it = DR.add(sc, TR.active(sc).top, [(0, 0), (6, 0)])
        it.speed = 0.8
        a, _b = DR.add_step(sc, it)
        words = animation.bake(sc, a)["warnings"]
        slid = 0.0
        for k in (60, 120):
            for n, Q in links(sc, k).items():
                low = Q[Q[:, 2] - hills(Q[:, 0], Q[:, 1]) < 0.02]
                assert len(low), n
        try:
            slid = on_ground(sc, hills, (60, 120), most=9)
        except AssertionError:
            slid = 1.0
        animation.clear_keys(sc)
        sc.fresing.drives.clear()
        sc.fresing.animations.clear()
        return words, slid

    joints.remove(sc, TR.joints_of(sc, rig)["s0.t0.run"])
    assert "gone" in TR.why_not(sc, TR.active(sc))
    words, _slid = drive_it()
    assert any("Set it up again" in w for w in words), words
    TR.set_up(sc, TR.active(sc))
    words, slid = drive_it()
    assert not words and slid < 0.002, (words, slid)

    rig = TR.active(sc)
    item = tracks.items(sc)[0]
    name = item.name
    joints.remove(sc, joints.find(sc, item.wheels[0].joint))
    assert any(n.bad and name in n.text for n in TR.notes(sc, TR.active(sc)))
    tracks.remove(sc, 0)
    asm = sorted((o for o in logic.descendants(uid(sc, U)) if o.get(build.PROP_NAME) == "TRACK.ASM"),
                 key=lambda o: str(o.get(build.PROP_UID)))[0]
    p = {}
    for c in TR.parts_below(asm, sc):
        p.setdefault(str(c.get(build.PROP_NAME)), c)
    tracks.add(sc, [p["TRACK DRIVE WHEEL"], p["TRACK IDLER WHEEL"]], p["TRACK LINK"], name=name)
    TR.find(sc, TR.active(sc))
    TR.set_up(sc, TR.active(sc))
    words, slid = drive_it()
    assert not words and slid < 0.002, (words, slid)


def test_add_clicked_includes_a_selected_subtree_once():
    scene = fresh()
    op = bpy.ops.fresing
    assert op.trackset_frame(names=uid(scene, f"{U}/FRAME.ASM#1/CABIN#1").name) == {"FINISHED"}
    roots = [uid(scene, f"{U}/TRACK SET.ASM#1/TRACK.ASM#{q}") for q in (1, 2)]
    selected = [o for root in roots for o in logic.subtree(root)]
    assert op.trackset_add(names=";".join(o.name for o in selected)) == {"FINISHED"}
    tracks_ = TR.draft(TR.active(scene))["sets"][0]["tracks"]
    assert len(tracks_) == 2


def test_more_wheel_pairs_preview_first():
    from fresing_render.blender import chain_make
    scene = fresh()
    wheels = [uid(scene, f"{U}/TRACK SET.ASM#1/TRACK.ASM#1/TRACK {what} WHEEL#1") for what in ("DRIVE", "IDLER")]
    assert bpy.ops.fresing.track_make(wheels=";".join(o.name for o in wheels)) == {"FINISHED"}
    pairs = chain_make.more_pairs(scene, tracks.active(scene))
    assert len(pairs) == 7 and len(scene.fresing.tracks) == 1
    assert all(build.logical_parent(a) == build.logical_parent(b) for a, b in pairs)
    assert bpy.ops.fresing.track_more_pairs() == {"FINISHED"}
    assert len(scene.fresing.tracks) == 8
    assert not chain_make.more_pairs(scene, tracks.active(scene))
    assert len({w.part.name for t in scene.fresing.tracks for w in t.wheels}) == 16
