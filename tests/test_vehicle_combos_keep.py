"""Task 0938: coupling, driving and changing vehicles loses nothing of the user's, and a coupling that is refused changes nothing.
100 trailers by chance with a real Ctrl+Z: ``vehicle_combos_undo_child.py`` in the real Blender."""
import os
import re
import subprocess
from types import SimpleNamespace

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

from mathutils import Matrix  # noqa: E402
from test_vehicle_combos import DR, L, V, VC, VR, addon, animation, eye, pair, place, put, scene, tractor  # noqa: E402,F401
from test_vehicle_combos_break import gap, one_mesh, update  # noqa: E402

from fresing_render.blender import build, joints, ops_test_drive as OT, transporter as TR, vehicle_sets as VS  # noqa: E402

SPLIT_FROM = "test_vehicle_combos"
HERE = os.path.dirname(os.path.abspath(__file__))
BLENDER = os.environ.get("FRESING_BLENDER") or os.path.expanduser("~/blender-5.2.3/blender-5.2.3-linux-x64/blender")


def empty(sc, name, on=None, at=(-4.0, 0.3, 1.5)):
    ob = bpy.data.objects.new(name, None)
    sc.collection.objects.link(ob)
    if on is not None:
        ob.parent = on
    ob.matrix_basis = Matrix.Translation(at) @ Matrix.Rotation(0.4, 4, "Z")
    update()
    return ob


def rel(top, ob):
    update()
    return np.linalg.inv(np.array(top.matrix_world)) @ np.array(ob.matrix_world)


def all_of(sc):
    """Everything that can be lost, moved or made."""
    update()
    return ({o.name: (np.round(np.array(o.matrix_world), 5).tolist(), o.parent and o.parent.name, sorted(c.name for c in o.users_collection)) for o in sc.objects},
            sorted(j.name for j in sc.fresing.joints), [r.name for r in sc.fresing.vehicle_rigs], [(c.name, c.puller.name, c.trailer.name, c.on, c.data) for c in sc.fresing.combos])


# ---------------------------------------------------------------------------------------------------- what hangs on it goes along

def test_a_van_on_a_trailer_goes_along_with_all_that_is_on_it(scene):
    a, b = one_mesh(scene, "truck", (0, 0), body="tractor"), one_mesh(scene, "semi_flat", (-25, 0))
    van = one_mesh(scene, "van", design="van_city")
    van.parent, van.matrix_basis = b, Matrix.Translation((-4, 0, 1.4))
    on_it, under = empty(scene, "On the van", van), len(van.children_recursive)
    was, name, text = rel(b, van), van.name, van[V.TEXT]
    c = VC.couple(scene, a, b)
    assert bpy.data.objects.get(name) == van and van.parent == c.trailer and on_it.parent == van and len(van.children_recursive) == under
    assert np.allclose(rel(c.trailer, van), was, atol=1e-4) and van[V.TEXT] == text
    assert gap(scene, c.puller, c.trailer) < 2e-3
    assert all(o.parent is not None or o in (c.puller, c.trailer) or o.name == "floor" for o in scene.objects if V.PART in o or V.TEXT in o)


def test_its_keys_and_what_points_at_it_go_over(scene):
    a, b = one_mesh(scene, "truck", (0, 0), body="tractor"), one_mesh(scene, "semi_flat", (-25, 0))
    b.keyframe_insert("location", frame=1)
    b["mine"] = 1.0
    b.keyframe_insert('["mine"]', frame=1)
    b["mine"] = 5.0
    b.keyframe_insert('["mine"]', frame=11)
    action = b.animation_data.action
    track = b.animation_data.nla_tracks.new()
    track.name, track.mute = "Mine", True
    track.strips.new("Strip", 20, action)
    b.driver_add("delta_location", 1).driver.expression = "0.0"
    looks = empty(scene, "Looks", at=(5, 9, 2))
    looks.constraints.new("TRACK_TO").target = b
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    scene.collection.objects.link(cam)
    cam.data.dof.focus_object = b
    v = looks.driver_add("location", 2).driver.variables.new()
    v.type, v.targets[0].id = "TRANSFORMS", b
    scene["the trailer"] = b
    yard = bpy.data.collections.new("Yard")
    scene.collection.children.link(yard)
    yard.objects.link(b)
    cols = {q.name for q in b.users_collection}
    b.select_set(True)
    item = DR.add(scene, b, [(-25, 0), (-20, 0)], 0.0)
    c = VC.couple(scene, a, b)
    new = c.trailer
    assert new.type == "EMPTY" and new.animation_data.action == action and new.animation_data.action_slot is not None
    assert [(t.name, t.mute, t.strips[0].action, t.strips[0].frame_start) for t in new.animation_data.nla_tracks] == [("Mine", True, action, 20.0)]
    assert [d.data_path for d in new.animation_data.drivers] == ["delta_location"]
    assert looks.constraints[0].target == new and cam.data.dof.focus_object == new and scene["the trailer"] == new and item.thing == new
    assert looks.animation_data.drivers[0].driver.variables[0].targets[0].id == new
    assert {q.name for q in new.users_collection} == cols and all(list(q.objects).count(new) == 1 for q in new.users_collection)
    assert new.select_get()
    scene.frame_set(6)
    assert 1.5 < new["mine"] < 4.5


def test_what_is_fixed_to_a_corner_stays_where_it_is(scene):
    """Ctrl+P > Vertex: the corner is gone, the thing hangs on the trailer in the same place."""
    b = one_mesh(scene, "semi_flat")
    ob = empty(scene, "Corner", b)
    ob.parent_type, ob.parent_vertices = "VERTEX", (3, 0, 0)
    was = rel(b, ob)
    top = VC.ready(scene, b).top
    assert ob.parent == top and np.allclose(rel(top, ob), was, atol=1e-4)


# ---------------------------------------------------------------------------------------------------- refused: as it was

def test_refused_for_its_scale_all_is_as_it_was(scene):
    a, b = one_mesh(scene, "truck", (0, 0), body="tractor"), one_mesh(scene, "semi_flat", (-25, 0))
    b.scale = (2, 2, 2)
    van = one_mesh(scene, "van", design="van_city")
    van.parent = b
    empty(scene, "On the van", van)
    was = all_of(scene)
    for go in (VC.couple, VC.fetch):
        with pytest.raises(RuntimeError, match="scaled"):
            go(scene, a, b)
        assert all_of(scene) == was
    assert bpy.ops.fresing.combo_couple(puller=a.name, trailer=b.name) == {"CANCELLED"} and all_of(scene) == was


@pytest.mark.parametrize("why", ["pulls already", "too short", "a copy", "set-up stops"])
def test_refused_for_another_reason_too(scene, why, monkeypatch):
    a, b = pair(scene, "semi_curtain")
    if why == "pulls already":
        a, b = VC.couple(scene, a, b).puller, one_mesh(scene, "semi_flat", (0, 30))
    elif why == "a copy":
        a, new = one_mesh(scene, "truck", (0, 20), body="tractor"), b.copy()       # its parts stayed with the first one
        scene.collection.objects.link(new)
        b = new
    elif why == "too short":
        from fresing_render.core import drive_trailer as T
        a, b = one_mesh(scene, "truck", (0, 20), body="tractor"), one_mesh(scene, "semi_flat", (0, 30))

        def no(*_a):
            raise ValueError("axles led by the king pin cannot follow that")
        monkeypatch.setattr(T, "_train", no)
    else:                                                           # (nothing the look before it can know: the second one's joints)
        real = VR.set_up
        monkeypatch.setattr(VR, "set_up", lambda sc, top, *q, **k: real(sc, top, *q, **k) if top == a else (_ for _ in ()).throw(RuntimeError("it stops")))
    was = all_of(scene)
    with pytest.raises(RuntimeError):
        VC.couple(scene, a, b)
    now = all_of(scene)
    assert now[1:] == was[1:] and now[0].keys() == was[0].keys()
    assert max(np.abs(np.subtract(now[0][n][0], was[0][n][0])).max() for n in was[0]) < 1e-4
    assert {n: q[1:] for n, q in now[0].items()} == {n: q[1:] for n, q in was[0].items()}


def test_a_refused_one_leaves_the_built_film(scene):
    a, b = pair(scene)
    a = VC.couple(scene, a, b).puller
    item = DR.add(scene, a, [(0, 0), (20, 0)], 0.0)
    animation.bake(scene, DR.add_step(scene, item)[0])
    other = one_mesh(scene, "semi_flat", (0, 30))
    assert animation.has_keys(scene)
    for go in (VC.couple, VC.fetch):
        with pytest.raises(RuntimeError, match="already"):
            go(scene, a, other)
    assert animation.has_keys(scene) and other.type == "MESH"


# ---------------------------------------------------------------------------------------------------- a transporter's bed

def test_what_hangs_on_a_bed_hangs_on_the_new_one(scene):
    it = TR.add(scene, lines=4)
    bed = TR.part_of(it.top, "body")
    thing, van = empty(scene, "On the bed", bed), one_mesh(scene, "van", design="van_city")
    van.parent = bed
    kids = len(van.children_recursive)
    was = [np.array(o.matrix_world) for o in (thing, van)]
    for how in (lambda: V.change(scene, it.top, lines=6), lambda: VS.change_all(scene, [(it.top, V.SP.change(V.spec(it.top), lines=5))])):
        how()
        bed = TR.part_of(it.top, "body")
        assert thing.parent == bed and van.parent == bed and len(van.children_recursive) == kids
        assert all(np.allclose(place(o), w, atol=1e-4) for o, w in zip((thing, van), was))      # (nor do its wheels stand on the van)
        assert it.height == pytest.approx(1.5, abs=1e-5)
    low = TR.machine(it.top)[1].t.low
    over = place(thing)[2, 3] - it.height
    V.change(scene, it.top, lines=4, height=low + 0.05)
    assert it.height == pytest.approx(low + 0.05, abs=1e-5) and place(thing)[2, 3] - it.height == pytest.approx(over, abs=1e-4)      # it went down with it


def test_a_joint_on_a_bed_is_not_taken_away(scene):
    it = TR.add(scene, lines=4)
    bed = TR.part_of(it.top, "body")
    frame = empty(scene, "His joint", bed)
    frame[build.PROP_KIND] = "joint_frame"
    with pytest.raises(ValueError, match="joint"):
        V.change(scene, it.top, lines=6)
    assert frame.parent == bed == TR.part_of(it.top, "body") and V.spec(it.top)["lines"] == 4
    V.change(scene, it.top, state="OFF")                            # (what does not make the bed anew is free)


# ---------------------------------------------------------------------------------------------------- driven with the keys

def before_the_pin(sc, metres=4.0, **choices):
    """A truck on its wheels ``metres`` in front of a trailer that is one mesh."""
    a = VC.ready(sc, tractor(sc)).top
    b = one_mesh(sc, "semi_curtain", (18.0, 0.0), **choices)
    F, h = next((F, h) for ob, F, h in VC.hitches(sc) if ob == b)
    a.location.x += float((F @ np.r_[h["at"], 1.0])[0]) - eye(sc, a, "coupling")[0] + metres
    place(a)
    return a, b


@pytest.mark.parametrize("real", (True, False), ids=("itself", "drawn"))
def test_backspace_over_the_coupling_and_it_couples_again(scene, real):
    a, b = before_the_pin(scene)
    cargo = empty(scene, "Cargo", b)
    name, home, was = b.name, place(b), rel(b, cargo)
    joints_, pairs = len(scene.fresing.joints), len(scene.fresing.combos)
    live = L.Live(scene, a, kind="truck", real=real)
    for _k in range(2):
        L.drive_with(live, ((7, {"DOWN"}), (2, {"SPACE"})), 1 / 30)
        assert len(live.towed.names) == 1 and live.towed.events
        t = live.towed.events[0][0]
        live.back(live.seconds - t + 1.0)
        assert not live.towed.names and not live.towed.events
        if real:
            assert np.allclose(place(scene.objects[name]), home, atol=1e-4)
        else:
            assert np.allclose(next(iter(live.towed.shown.values())).move.world, np.eye(4))
    L.drive_with(live, ((7, {"DOWN"}), (2, {"SPACE"})), 1 / 30)
    pin = (live.towed._puller() @ np.r_[VC.coupling(VC.rig_of(scene, a))["at"], 1.0])[:3]
    sh = next(iter(live.towed.shown.values()))
    assert np.linalg.norm((sh.world @ np.array(VR.frame(sh.rig)) @ np.r_[VC.hitch(sh.rig)["at"], 1.0])[:3] - pin) < 1e-2
    live.back(live.seconds - live.towed.events[0][0] + 1.0)
    live.close()
    new = scene.objects[name]
    assert len(scene.fresing.combos) == pairs and len(scene.fresing.joints) == joints_ and VC.rig_of(scene, new) is None
    assert np.allclose(place(new), home, atol=1e-4) and np.allclose(rel(new, cargo), was, atol=1e-4)
    c = VC.couple(scene, a, new)                                    # and it can be coupled as before
    assert gap(scene, c.puller, c.trailer) < 2e-3 and np.allclose(rel(c.trailer, cargo), was, atol=1e-4)


def test_coupled_and_kept_after_a_backspace(scene):
    a, _b = before_the_pin(scene)
    live = L.Live(scene, a, kind="truck", real=True)
    L.drive_with(live, ((7, {"DOWN"}), (2, {"SPACE"})), 1 / 30)
    live.back(live.seconds - live.towed.events[0][0] + 1.0)
    L.drive_with(live, ((7, {"DOWN"}), (2, {"SPACE"})), 1 / 30)
    live.towed.let_go()
    live.back(1.0)                                                  # the letting go never happened: it hangs behind it again
    assert len(live.towed.names) == 1
    item, _words = live.keep()
    assert len(VC.events(item)) == 1 and len(scene.fresing.combos) == 1
    animation.bake(scene, DR.add_step(scene, item)[0])
    scene.frame_set(scene.frame_end)
    c = scene.fresing.combos[0]
    assert gap(scene, c.puller, c.trailer) < 5e-3


def test_one_that_cannot_be_coupled_does_not_stop_the_drive(scene):
    a, b = before_the_pin(scene)
    b.scale = (1.01, 1.01, 1.01)
    update()
    n = len(scene.objects)
    live = L.Live(scene, a, kind="truck", real=True)
    L.drive_with(live, ((7, {"DOWN"}), (2, {"SPACE"})), 1 / 30)
    assert not live.towed.names and live.seconds > 5.0 and "scaled" in live.towed.told()[0]
    live.close()
    assert len(scene.objects) == n and b.type == "MESH"


# ---------------------------------------------------------------------------------------------------- the test drive, and by chance

@pytest.mark.parametrize("drives", (0, 1))
def test_another_vehicle_asks_with_and_without_a_kept_drive(scene, monkeypatch, drives):
    from fresing_render.blender import test_drive as TD
    top = TD.furnish(scene, "trolley", "yard")
    if drives:
        DR.add(scene, top, [(0, 0), (5, 0)], 0.0)
    asked = []
    monkeypatch.setattr(OT, "_ask_or_start", lambda what, ask: asked.append((what, ask)))
    monkeypatch.setattr(OT, "bpy", SimpleNamespace(data=SimpleNamespace(is_dirty=True)))      # (Blender as a module never says so)
    assert bpy.ops.fresing.test_drive_change("EXEC_DEFAULT", vehicle="car") == {"FINISHED"}
    assert asked == [("car|yard", True)]


def test_a_hundred_trailers_by_chance_with_a_real_ctrl_z(tmp_path):
    """Of the 126 every fifth is a transporter. Things on them and things that look at them: changed, coupled, uncoupled, undone and redone – nothing gone, nothing moved."""
    if not os.path.isfile(BLENDER):
        pytest.skip("no real Blender here")
    import manifold3d
    for f in os.listdir(os.path.dirname(manifold3d.__file__)):        # (the app brings it along; this Blender has no app)
        if f.startswith("manifold3d"):
            os.symlink(os.path.join(os.path.dirname(manifold3d.__file__), f), tmp_path / f)
    runs = [subprocess.Popen([BLENDER, "-b", "--factory-startup", "--python", os.path.join(HERE, "vehicle_combos_undo_child.py"), "--", os.path.dirname(HERE),
                              str(tmp_path), str(seed), "63"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for seed in (1, 2)]
    for r in runs:
        out = r.communicate(timeout=600)[0]
        assert re.search(r"^DONE 63$", out, re.M) and "FAIL" not in out, out[-3000:]
