"""Driving yourself without a window (task 0846d): ``drive_live.Live`` with made keys – what is kept, what is put back, takes, a
stretch driven again, lead motions on the way, the stand-in of a big machine. The keys in a window: tools/ui_test_drive_live.py;
the sums: tests/test_drive_take.py."""

import math
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, build, drive as DR, drive_live as L, joints, lead_motions, surroundings, workspaces  # noqa: E402
from fresing_render.core import drive_models  # noqa: E402

DATA = os.path.join(os.path.dirname(__file__), "data")
DT = 1.0 / 60.0


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def fresh(step=""):
    L.stop()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    scene = bpy.context.scene
    if step:
        assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, step + ".step"), quality="draft") == {"FINISHED"}
        scene = bpy.context.scene
        workspaces.switch(scene, "All functions")
        return scene, build.model_roots(scene)[0]
    return scene, None


def trolley(scene, x=0.0, y=0.0):
    ob = surroundings.add_prop(scene, "TOOL_TROLLEY")
    ob.location.x, ob.location.y = x, y
    bpy.context.view_layer.update()
    return ob


def go(live, seconds, *held):
    for i in range(int(round(seconds / DT))):
        live.tick(held, held if i == 0 else (), DT)


def W(ob):
    bpy.context.view_layer.update()
    return np.array(ob.matrix_world, float)


def foot(scene, item, frame):
    scene.frame_set(frame)
    ob = item.thing.evaluated_get(bpy.context.evaluated_depsgraph_get())
    return np.array(ob.matrix_world) @ np.linalg.inv(DR.standing(item, np.array(ob.matrix_world)))


@pytest.mark.parametrize("real", [True, False])
def test_a_drive_with_the_keys_plays_exactly_as_it_was_driven(real):
    scene, _ = fresh()
    ob = trolley(scene)
    was = W(ob)
    live = L.Live(scene, ob, kind="glide", real=real)
    assert not live.tick((), (), DT) and live.seconds == 0.0            # nothing is recorded before the first key
    go(live, 3.0, "UP")
    go(live, 2.0, "UP", "LEFT")
    go(live, 2.0, "SPACE")
    go(live, 4.0)
    if real:
        assert np.hypot(*(W(ob)[:2, 3] - was[:2, 3])) > 2.0
    else:
        assert W(ob)[2, 3] < -1000 and np.hypot(*live.move.world[:2, 3]) > 2.0
    way = np.array([r[:3] for r in live.trail])
    item, words = live.keep()
    assert np.allclose(W(ob), was, atol=1e-6)                           # it stands where it stood
    d = DR.read(item)
    assert d.as_driven and d.made == "driven" and item.takes[0].name == "Take 1" and "Take 1" in words
    a, b = DR.add_step(scene, item)
    assert animation.bake(scene, a)["warnings"] == []
    tr = DR.track_of(scene, item, animation.fps_of(a))
    assert 6.5 < tr.seconds < 7.0                                       # the standing at the end is left out
    f0 = animation.frame_of(a, b.start)
    for i in range(0, len(tr), 9):
        G = foot(scene, item, f0 + i)
        x, y = (np.interp(tr.t[i], way[:, 0], way[:, k]) for k in (1, 2))
        assert math.hypot(G[0, 3] - x, G[1, 3] - y) < 0.004


def test_esc_changes_nothing():
    scene, _ = fresh()
    ob = trolley(scene)
    was = ob.matrix_basis.copy()
    live = L.Live(scene, ob, kind="car", preset="Van")
    go(live, 2.0, "UP")
    live.close()
    assert ob.matrix_basis == was and not len(DR.items(scene)) and L.RUN["live"] is None
    live = L.Live(scene, ob, kind="car")
    go(live, 1.0, "SPACE")
    with pytest.raises(ValueError, match="did not move"):
        live.keep()
    assert not live.ended
    live.close()


def ramp(slope=0.1, up=4.0):
    me = bpy.data.meshes.new("ramp")
    v = [(x, y, slope * max(x - up, 0.0)) for x in (-60, up, 90) for y in (-60, 60)]
    me.from_pydata(v, [], [(0, 2, 3, 1), (2, 4, 5, 3)])
    ob = bpy.data.objects.new("ramp", me)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.update()


def test_live_it_leans_on_a_ramp_as_build_has_it():
    scene, _ = fresh()
    ob = trolley(scene)
    ramp()
    live = L.Live(scene, ob, kind="glide")
    go(live, 6.0, "UP")
    seen = {round(r[0], 2): r[3] for r in live.trail}
    lean = math.degrees(math.asin(live.G[2, 0]))
    assert lean == pytest.approx(math.degrees(math.atan(0.1)), abs=0.2)
    item, _w = live.keep()
    a, b = DR.add_step(scene, item)
    animation.bake(scene, a)
    f0, fps = animation.frame_of(a, b.start), animation.fps_of(a)
    for t in (2.0, 4.0, 5.5):
        i = int(round(t * fps))
        z = np.interp(i / fps, list(seen), list(seen.values()))
        assert foot(scene, item, f0 + i)[2, 3] == pytest.approx(z, abs=0.03)


def test_every_kind_drives_and_is_kept_as_what_it_is():
    scene, _ = fresh()
    ob = trolley(scene)
    for kind in (k for k in drive_models.kinds() if k != "vessel"):       # (a ship: test_drive_sea.py)
        live = L.Live(scene, ob, kind=kind)
        for held in (("UP",), ("UP", "LEFT"), ("SPACE",), ("DOWN",)):
            go(live, 2.5, *held)
        assert live.metres > 0.3, kind
        assert live.head()[0] and live.lead_words() == []
        n = len(DR.items(scene))
        item, _w = live.keep()
        d = DR.read(item)
        assert len(DR.items(scene)) == n + 1 and d.kind == kind and d.as_driven, kind
        assert DR.track_of(scene, item).seconds > 5.0


def test_backspace_takes_five_seconds_back_and_the_drive_goes_on():
    scene, _ = fresh()
    ob = trolley(scene)
    live = L.Live(scene, ob, kind="car")
    go(live, 4.0, "UP")
    at = live.rec.state.x
    go(live, 5.0, "UP", "LEFT")
    live.back()
    assert live.seconds == pytest.approx(4.0, abs=0.04) and live.rec.state.x == pytest.approx(at, abs=0.2)
    assert live.trail[-1][0] <= 4.05
    go(live, 1.0, "UP")
    live.back(), live.back()
    assert live.seconds == pytest.approx(0.0, abs=0.04)
    live.close()


def test_takes_are_kept_side_by_side_and_one_is_picked():
    scene, _ = fresh()
    ob = trolley(scene)
    item = DR.add(scene, ob, [(0, 0), (4, 0), (8, 3)])
    drawn = item.data
    a, b = DR.add_step(scene, item)
    seconds = b.duration
    live = L.Live(scene, item=item)
    go(live, 2.0, "UP")
    item, _w = live.keep()
    assert [t.name for t in item.takes] == ["Drawn path", "Take 1"] and item.take == 1 and DR.read(item).as_driven
    assert b.duration == pytest.approx(DR.track_of(scene, item).seconds, abs=1e-3) and b.duration != seconds
    live = L.Live(scene, item=item)
    go(live, 3.0, "UP", "RIGHT")
    item, _w = live.keep()
    three = item.data
    assert [t.name for t in item.takes][-1] == "Take 2" and item.take == 2 and len(DR.items(scene)) == 1
    item.take = 0
    assert item.data == drawn and b.duration == pytest.approx(seconds, abs=1e-3)
    item.take = 2
    assert item.data == three
    DR.remove_take(scene, item, 0)
    assert [t.name for t in item.takes] == ["Take 1", "Take 2"] and item.take == 1 and item.data == three
    DR.remove_take(scene, item, 1)
    assert [t.name for t in item.takes] == ["Take 1"] and item.data and item.data != three
    DR.remove_take(scene, item, 0)
    assert len(item.takes) == 1


def test_a_stretch_driven_again_starts_at_its_place_and_speed_and_goes_back_on_the_path():
    scene, _ = fresh()
    ob = trolley(scene)
    item = DR.add(scene, ob, [(0, 0), (10, 0), (20, 0), (30, 0)])
    was = W(ob)
    old = item.data
    live = L.Live(scene, item=item, again=(0, 1.0))
    s = live.rec.state
    assert (s.x, s.y) == pytest.approx((10.0, 0.0), abs=0.02) and s.u == pytest.approx(1.5, abs=0.05)
    assert live.seconds == 0.0 and not live.tick((), (), DT)
    go(live, 1.2, "UP", "LEFT")
    go(live, 1.4, "UP", "RIGHT")
    go(live, 0.3, "UP")
    end = live.rec.state
    item, words = live.keep()
    d = DR.read(item)
    assert "old path" in words and [t.name for t in item.takes] == ["Drawn path", "Take 1"]
    assert any(p.samples is not None for p in d.pieces) and np.allclose(W(ob), was, atol=1e-6)
    tr = DR.track_of(scene, item)
    k = int(np.argmin(np.hypot(tr.x - end.x, tr.y - end.y)))
    assert math.hypot(tr.x[k] - end.x, tr.y[k] - end.y) < 0.06
    assert (tr.x[-1], tr.y[-1]) == pytest.approx((30.0, 0.0), abs=0.05) or "ends there" in words
    item.take = 0
    assert item.data == old


@pytest.mark.parametrize("real", [True, False])
def test_a_machine_on_track_sets_is_driven_and_played_the_same(real):
    """Task 0868a's machine: it says itself how it drives, and in the film its sets and tracks go along."""
    from fresing_render.blender import ops_track_ride as TO, track_ride as TR
    scene, root = fresh("test_tracksets")
    rig = TO.example(scene, root)
    ob, was = rig.top, W(rig.top)
    live = L.Live(scene, ob, real=real)
    assert live.kind == "tracked" and live.model.spec.title == rig.name
    go(live, 3.0, "UP")
    go(live, 1.0, "UP", "LEFT")
    end = live.rec.state
    x, y, h = end.x, end.y, end.heading
    item, _w = live.keep()
    assert np.allclose(W(ob), was, atol=1e-6) and DR.read(item).kind == "tracked"
    a, _b = DR.add_step(scene, item)
    animation.bake(scene, a)
    N = foot(scene, item, scene.frame_end)
    assert N[:2, 3] == pytest.approx((x, y), abs=0.01) and math.atan2(N[1, 0], N[0, 0]) == pytest.approx(h, abs=0.01)
    runs = [joints.get_value(j) for k, j in TR.joints_of(scene, rig).items() if k.endswith(".run")]
    assert len(runs) > 1 and min(runs) > 0.5 and max(runs) - min(runs) > 0.05        # they ran, the outer ones further
    animation.clear_keys(scene)
    assert np.allclose(W(ob), was, atol=1e-5)
    live = L.Live(scene, item=item, again=(0, 0.5), real=real)
    go(live, 1.0, "UP", "RIGHT")
    item, _w = live.keep()
    assert len(item.takes) == 2 and np.allclose(W(ob), was, atol=1e-5)


def crane_with_boom():
    scene, root = fresh("test_crane_a")
    from fresing_render.blender import tour
    j = tour._boom_joint(scene)
    lm = scene.fresing.lead_motions.add()
    lm.name, lm.seconds = "Boom", 5.0
    r = lm.rows.add()
    with lead_motions.quiet():
        r.joint, r.v0, r.v1, r.easing = j.name, 0.0, math.radians(40.0), "LINEAR"
    return scene, root, j.name


@pytest.mark.parametrize("real", [True, False])
def test_the_boom_moves_while_it_drives_and_build_moves_it_too(real):
    scene, root, jn = crane_with_boom()
    value = lambda: joints.get_value(joints.find(scene, jn))  # noqa: E731
    live = L.Live(scene, root, kind="car", real=real)
    assert live.leads == ["Boom"]
    go(live, 1.0, "UP")
    go(live, 2.0, "UP", "R")
    assert live.lead_at("Boom") == pytest.approx(40.0, abs=1.0) and value() == pytest.approx(math.radians(16.0), abs=0.02)
    if not real:
        assert any(w and np.abs(m - np.eye(4)).max() > 0.05 for w, m in live.move.turned.items())
    go(live, 1.0, "UP")
    live.back(2.0)
    assert live.lead_at("Boom") == pytest.approx(20.0, abs=1.5)
    go(live, 1.0, "UP", "R")
    end = live.lead_at("Boom")
    go(live, 2.0, "SPACE")
    item, _w = live.keep()
    assert value() == pytest.approx(0.0, abs=1e-6) and scene.fresing.lead_motions[0].position == 0.0
    a, b = DR.add_step(scene, item)
    assert animation.bake(scene, a)["warnings"] == []
    f0, fps = animation.frame_of(a, b.start), animation.fps_of(a)
    scene.frame_set(f0 + int(0.9 * fps))
    assert value() == pytest.approx(0.0, abs=1e-3)
    scene.frame_set(f0 + int(3.2 * fps))
    assert value() == pytest.approx(math.radians(0.4 * end), abs=0.01)
    scene.fresing.lead_motions[0].name = "Main boom"
    assert "Main boom" in DR.read(item).extra["leads"]


def test_a_save_an_undo_and_another_project_find_the_thing_in_its_place(tmp_path):
    scene, _ = fresh()
    ob = trolley(scene, 3.0, 1.0)
    was = W(ob)
    live = L.RUN["live"] = L.Live(scene, ob, kind="glide", real=False)
    go(live, 2.0, "UP")
    p = str(tmp_path / "live.blend")
    bpy.ops.wm.save_as_mainfile(filepath=p, copy=True)
    assert W(ob)[2, 3] < -1000 and not live.ended                       # it goes on after the save
    L._before()
    assert live.ended and np.allclose(W(ob), was, atol=1e-6)
    live = L.RUN["live"] = L.Live(scene, ob, kind="glide")
    go(live, 2.0, "UP")
    bpy.ops.wm.open_mainfile(filepath=p)
    assert L.RUN["live"] is None
    ob = next(o for o in bpy.context.scene.objects if o.name == ob_name(was))
    assert np.allclose(W(ob), was, atol=1e-6)


def ob_name(_was):
    return next(o.name for o in bpy.context.scene.objects if o.type == "MESH")


def test_the_stand_in_shows_the_thing_where_it_is():
    scene, root = fresh("test_crane_a")
    live = L.Live(scene, root, kind="car", real=False)
    pts = np.concatenate([p for p, _c in live.move.groups.values()]) + live.move.origin
    size = np.ptp(pts, axis=0)
    assert np.abs(np.sort(size[:2]) - np.sort(live.numbers["size"][:2])).max() < 0.02 and 0 < live.move.faces <= L.FACES
    live.close()
    co = np.random.default_rng(1).random((4000, 3))
    tri = np.random.default_rng(2).integers(0, 4000, (9000, 3))
    c2, t2 = L.coarser(co, tri, 8)
    assert len(c2) <= 9 ** 3 and len(t2) < 9000 and t2.max() < len(c2)


def test_a_big_machines_own_collection_is_shut_and_opened_again_with_the_selection():
    scene, root = fresh("test_crane_a")
    parts = [o for o in root.children_recursive if o.type == "MESH"][:3]
    for o in scene.objects:
        o.select_set(o in parts)
    bpy.context.view_layer.objects.active = parts[1]
    bpy.context.view_layer.update()
    was = {o for o in scene.objects if o.select_get()}                  # (the app may add the parts' own sub-assembly)
    assert set(parts) <= was
    live = L.Live(scene, root, kind="car", real=False)
    assert live.move.eyes and not parts[0].visible_get()
    go(live, 1.0, "UP")
    live.put_back()
    assert parts[0].visible_get() and all(o.select_get() for o in parts)
    live.again_now()
    assert not parts[0].visible_get()
    live.close()
    assert {o for o in scene.objects if o.select_get()} == was and bpy.context.view_layer.objects.active == parts[1]
    assert all(not c.hide_viewport for c in bpy.context.view_layer.layer_collection.children)


def test_the_tours_check_drives_and_changes_nothing():
    scene, _root = fresh("test_crane_a")
    item, _a, _b = DR.set_up_test(scene)
    data = item.data
    got = L.test_check(scene, item)
    assert got["as_driven"] and got["off"] < 0.01 and got["back"] == 0.0 and got["metres"] > 3.0 and got["turn"] > 20.0, got
    assert item.data == data and len(item.takes) == 0
