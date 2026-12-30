"""Task 0999b: what lies on a transporter is counted as the panel shows it and as it stands there; Shuffle keeps a vehicle whose shape the user moves;
Remove leaves a thing where it was, also one that has a parent of its own. The first test of each block is the second AI's own way to show the fault."""
import random

import pytest
from test_transporter_pair import addon, built, pair  # noqa: F401 - fixtures
from test_vehicle_keeps import cube, place, same
from test_vehicle_sets import queue

bpy = pytest.importorskip("bpy")
from mathutils import Matrix  # noqa: E402

from fresing_render.blender import animation, parts, transporter as T, transporter_example as X, transporter_load as L, transporter_ways as W, vehicle_loads, vehicle_sets, vehicles as B  # noqa: E402

SPLIT_FROM = "test_transporter_pair"


@pytest.fixture
def scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def update():
    bpy.context.view_layer.update()


def back(scene, it, metres):
    W.go(scene, it, [W.line((0, 0), (-metres, 0), reverse=True)])


# ---------------------------------------------------------------------------------------------- 1. a weight nobody sees

def shown(monkeypatch, scene, index):
    """What the panel shows: (the item whose weight can be typed there, all its text)."""
    from types import SimpleNamespace

    from test_blender import FakeLayout
    from fresing_render.blender import ui_transporter as UI
    text, typed = [], []
    monkeypatch.setattr(FakeLayout, "label", lambda self, **kw: text.append(kw.get("text", "")))
    monkeypatch.setattr(FakeLayout, "prop", lambda self, data, name, **kw: typed.append(data) if name == "load_t" else None)
    scene.fresing.transporters_index = index
    panel = SimpleNamespace(layout=FakeLayout([]))
    UI._reset()
    UI.FRESING_PT_transporters.draw(panel, bpy.context)
    if bpy.app.timers.is_registered(UI._refresh):
        bpy.app.timers.unregister(UI._refresh)
    UI._refresh()
    text.clear()
    typed.clear()
    UI.FRESING_PT_transporters.draw(panel, bpy.context)
    return typed[0], " ".join(text)


def test_a_weight_typed_before_it_went_along_is_not_used_in_silence(scene, monkeypatch):
    front, rear, box, *_ = pair(scene)
    rear.with_ = ""
    rear.load_t = 10
    rear.with_ = front.name
    box.scale.z = 2
    update()
    back(scene, front, 10)
    got = L.on_lines(scene, front)
    assert got["line"] == pytest.approx(69.0, abs=.1) and not got["typed"], got
    said = built(scene)
    assert sum("69.0" in w and "48.8" in w for w in said) == 2, said
    assert any("'Rear'" in w and "10.0 t" in w and "Not counted" in w for w in said), said
    for i in (0, 1):
        item, text = shown(monkeypatch, scene, i)
        assert item == front and "69.0" in text and "Not counted" in text, text
    front.load_t = 300                                              # typed where the panel shows it: that counts, and nothing is left to say
    _item, text = shown(monkeypatch, scene, 1)
    assert L.on_lines(scene, rear)["load"] == 300 and "Not counted" not in text


def test_the_weight_shown_is_the_weight_counted_in_every_chain(scene, monkeypatch):
    """Three in a row, each naming another one – or one that is gone, itself, or each other."""
    rng = random.Random(999)
    its = [T.add(scene, at=(-12 * i, 0, 0), name=n, lines=4, height=1.5) for i, n in enumerate(("One", "Two", "Three"))]
    gone = T.add(scene, at=(0, 40, 0), name="Gone", lines=4, height=1.5)
    bpy.data.objects.remove(gone.top, do_unlink=True)
    its, gone = list(scene.fresing.transporters)[:3], scene.fresing.transporters[3]
    gone.load_t = 999
    beam = X.mesh_object(scene, "Beam", [((-28, -1, 0), (4, 1, 1))], X._look("red", X.RED))
    beam.location.z = 1.5
    update()
    W.add_loads(scene, its[0], [beam])
    W.add_loads(scene, its[1], [beam])
    W.add_loads(scene, its[2], [beam])
    for _ in range(40):
        for it in its:
            it.load_t = rng.choice((0, 20, 150, 800))
            it.with_ = rng.choice(("", "One", "Two", "Three", "Gone"))
        for i, it in enumerate(its):
            item, _text = shown(monkeypatch, scene, i)
            got = L.on_lines(scene, it)
            names = [(q.name, q.with_, q.load_t) for q in its]
            assert item != gone, names
            assert got["typed"] == (item.load_t > 0) and (not item.load_t or got["load"] == item.load_t), (it.name, item.name, got, names)


def test_one_that_goes_along_with_one_that_goes_along(scene):
    """Build takes all three as one: so does the panel."""
    its = [T.add(scene, at=(-10 * i, 0, 0), name=n, lines=4, height=1.5) for i, n in enumerate(("One", "Two", "Three"))]
    dx = T.machine(its[0].top)[1].middle[0]
    for it in its:
        it.top.location.x -= dx
    its[1].with_, its[2].with_ = "One", "Two"
    beam = X.mesh_object(scene, "Beam", [((-23, -1, 0), (3, 1, 1))], X._look("red", X.RED))
    beam.location.z = 1.5
    update()
    W.add_loads(scene, its[2], [beam])
    its[1].load_t, its[0].load_t = 5, 600
    got = [L.on_lines(scene, it) for it in its]
    assert all(g["load"] == 600 and g["line"] == got[0]["line"] for g in got), got
    back(scene, its[0], 10)
    said = built(scene)
    assert any(f"{got[0]['line']:.1f} t per line" in w for w in said), (got[0], said)
    assert L.on_lines(scene, its[2])["line"] == pytest.approx(got[0]["line"], abs=.1)


# --------------------------------------------------------------------------------------------- 2. what stands there

def one(scene, name="Box", parts_=(((-1, -1, 0), (1, 1, 1)),)):
    it = T.add(scene, at=(0, 0, 0), name="Four", lines=4, height=1.5)
    mx, my = T.machine(it.top)[1].middle
    box = X.mesh_object(scene, name, list(parts_), X._look("red", X.RED))
    box.location = (mx, my, 1.5)
    update()
    W.add_loads(scene, it, [box])
    return it, box


def six_high(box):
    a = box.modifiers.new("Array", "ARRAY")
    a.count, a.use_relative_offset, a.relative_offset_displace = 6, True, (0, 0, 1.001)
    update()


def test_six_boxes_weigh_six_times_one(scene):
    it, box = one(scene)
    mx, my = T.machine(it.top)[1].middle
    assert L.on_lines(scene, it)["load"] == pytest.approx(31.4, abs=.1)
    six_high(box)
    W.go(scene, it, [W.line((mx, my), (mx - 20, my), reverse=True)])
    panel = L.on_lines(scene, it)
    said = built(scene)
    assert panel["load"] == pytest.approx(188.4, abs=.1) and panel["line"] == pytest.approx(53.3, abs=.05), panel
    assert any("53.3" in w and "48.8" in w for w in said), said
    frames = scene.frame_end
    animation.clear_keys(scene)
    with bpy.context.temp_override(object=box, active_object=box):
        bpy.ops.object.modifier_apply(modifier="Array")
    update()
    assert L.on_lines(scene, it)["line"] == pytest.approx(panel["line"], abs=.01)
    built(scene)
    assert scene.frame_end == frames                                # as slow as the same stack without a modifier


def _nodes(kind):
    ng = bpy.data.node_groups.new(kind, "GeometryNodeTree")
    for way in ("INPUT", "OUTPUT"):
        ng.interface.new_socket("Geometry", in_out=way, socket_type="NodeSocketGeometry")
    line, on, join, i, o = (ng.nodes.new(n) for n in ("GeometryNodeMeshLine", "GeometryNodeInstanceOnPoints", "GeometryNodeJoinGeometry", "NodeGroupInput", "NodeGroupOutput"))
    line.inputs["Count"].default_value = 5
    line.inputs["Start Location"].default_value = line.inputs["Offset"].default_value = (0, 0, 1)
    ng.links.new(line.outputs[0], on.inputs["Points"])
    ng.links.new(i.outputs[0], on.inputs["Instance"])
    ng.links.new(i.outputs[0], join.inputs[0])
    ng.links.new(on.outputs[0], join.inputs[0])
    ng.links.new(join.outputs[0], o.inputs[0])
    return ng


@pytest.mark.parametrize("how, tonnes", [("mirror", 62.8), ("mirror twice", 125.6), ("joined", 94.2), ("solidify", 15.7), ("nodes", 188.4), ("in a group", 188.4), ("shape key", 62.8), ("off", 31.4)])
def test_other_ways_to_make_it_larger(scene, how, tonnes):
    it, box = one(scene)
    if how.startswith("mirror"):                                    # (the two halves touch, each with its own wall there)
        for v in box.data.vertices:
            v.co.x += 1
            v.co.y += how != "mirror"
        box.modifiers.new("M", "MIRROR").use_axis[1] = how != "mirror"
    elif how == "joined":
        a = box.modifiers.new("A", "ARRAY")
        a.count, a.relative_offset_displace, a.use_merge_vertices = 3, (0, 0, 1), True
    elif how == "solidify":                                         # a sheet of 2 x 2 m made half a metre thick
        me = bpy.data.meshes.new("Sheet")
        me.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)])
        box.data = me
        m = box.modifiers.new("S", "SOLIDIFY")
        m.thickness, m.offset = .5, 1
    elif how == "nodes":                                            # copies that are never made real
        box.modifiers.new("N", "NODES").node_group = _nodes("Copies")
    elif how == "in a group":
        six_high(box)
        col = bpy.data.collections.new("Stack")
        at = box.location.copy()
        for c in list(box.users_collection):
            c.objects.unlink(box)
        col.objects.link(box)
        box.location = (0, 0, 0)
        ob = bpy.data.objects.new("Stack", None)
        ob.instance_type, ob.instance_collection, ob.location = "COLLECTION", col, at
        scene.collection.objects.link(ob)
        it.loads.clear()
        update()
        W.add_loads(scene, it, [ob])
    elif how == "shape key":
        box.shape_key_add(name="Basis")
        k = box.shape_key_add(name="High")
        for v in k.data:
            v.co.z *= 2
        k.value = 1
    elif how == "off":
        six_high(box)
        box.modifiers[0].show_viewport = False
    update()
    assert L.on_lines(scene, it)["load"] == pytest.approx(tonnes, rel=.003)
    assert L.on_lines(scene, it)["load"] == pytest.approx(tonnes, rel=.003)      # (and from what it kept)


def test_a_modifier_changed_later_is_weighed_again(scene):
    it, box = one(scene)
    six_high(box)
    for n in (6, 3, 1, 6):
        box.modifiers[0].count = n
        update()
        assert L.on_lines(scene, it)["load"] == pytest.approx(31.4 * n, rel=.002)


# --------------------------------------------------------------------------------------- 3. a shape the user moves

def _keys(trailer, name="Raise"):
    trailer.data = trailer.data.copy()
    trailer.shape_key_add(name="Basis")
    k = trailer.shape_key_add(name=name)
    k.data[0].co.z += 1
    return k


@pytest.mark.parametrize("how", ["driver", "keys", "strip", "still"])
def test_shuffle_keeps_a_trailer_whose_shape_moves(scene, how):
    sid, _n, _w = queue(scene)
    first, second, third = sorted(vehicle_sets.members(scene, sid), key=lambda o: vehicle_sets.by(o)[1])
    assert not vehicle_sets.hands_on(scene, [first, second, third])
    k = _keys(second)
    if how == "driver":
        k.driver_add("value").driver.expression = "(frame - 1) / 20"
    elif how in ("keys", "strip"):
        for f, v in ((1, 0), (21, 1)):
            k.value = v
            k.keyframe_insert("value", frame=f)
        if how == "strip":
            ad = second.data.shape_keys.animation_data
            s = ad.nla_tracks.new().strips.new("Raise", 1, ad.action)
            s.action_slot = s.action_slot or ad.action.slots[0]
            ad.action = None
    scene.frame_set(21)
    was = k.value
    scene.frame_set(1)
    assert vehicle_sets.hands_on(scene, [first, second, third]) == {second}
    name = second.name
    _s, _k, words = vehicle_sets.shuffle(scene, sid)
    scene.frame_set(21)
    second = bpy.data.objects[name]
    assert second in vehicle_sets.members(scene, sid) and second.data.shape_keys.key_blocks["Raise"].value == pytest.approx(was)
    assert "1 you changed yourself" in " ".join(words)


# ------------------------------------------------------------------------------------- 4. a load with a parent of its own

def mixer(scene):
    return B.add(scene, M_truck(), parts=True)


def M_truck():
    from test_vehicle_ready import truck
    return truck("mixer", "8x4")


def poses(scene, *obs, frames=(1, 7, 13, 20)):
    out = []
    for f in frames:
        scene.frame_set(f)
        out += [place(o) for o in obs]
    return out


def stays(scene, on, *obs, frame=1):
    """Remove the vehicle at this picture: everything stands where it stood when the vehicle stood still there."""
    was = poses(scene, *obs)
    scene.frame_set(frame)
    B.remove(scene, on)
    now = poses(scene, *obs)
    assert all(same(a, b) for a, b in zip(was, now)), [(tuple(a.translation), tuple(b.translation)) for a, b in zip(was, now)]


def move(ob, axis=0, by=2.0):
    ob.keyframe_insert("location", frame=1)
    ob.location[axis] += by
    ob.keyframe_insert("location", frame=20)


@pytest.mark.parametrize("keyed", [True, False])
@pytest.mark.parametrize("parent", ["stands", "moves", "driven", "grandparent moves"])
def test_a_held_load_with_its_own_parent_stays(scene, keyed, parent):
    on = mixer(scene)
    empty = bpy.data.objects.new("Own", None)
    scene.collection.objects.link(empty)
    empty.location.x = 12
    cargo = cube(scene, "Cargo")
    cargo.parent = empty
    parts.hold_by(cargo, on, place(on).inverted())
    if keyed:
        move(cargo)
    if parent == "moves":
        move(empty, 1, 5)
        empty.keyframe_insert("rotation_euler", frame=1)
        empty.rotation_euler.z = 1
        empty.keyframe_insert("rotation_euler", frame=20)
    elif parent == "driven":
        empty.driver_add("location", 2).driver.expression = "frame / 10"
    elif parent == "grandparent moves":
        top = bpy.data.objects.new("Top", None)
        scene.collection.objects.link(top)
        empty.parent = top
        move(top, 1, -4)
    on.location.x += 7
    on.rotation_euler.z = .7
    stays(scene, on, cargo, empty)
    assert cargo.parent == empty
    assert "'Cargo'" in vehicle_loads.SAID[0]


def test_the_vehicle_that_drove_is_left_at_the_picture_shown(scene):
    on = mixer(scene)
    empty = bpy.data.objects.new("Own", None)
    scene.collection.objects.link(empty)
    move(empty, 1, 5)
    cargo = cube(scene, "Cargo")
    cargo.parent = empty
    parts.hold_by(cargo, on, place(on).inverted())
    move(on, 0, 30)
    scene.frame_set(20)
    was = place(cargo)
    B.remove(scene, on)
    assert same(place(cargo), was)
    scene.frame_set(1)
    assert place(cargo).translation.y == pytest.approx(was.translation.y - 5, abs=1e-3) and place(cargo).translation.x == pytest.approx(was.translation.x, abs=1e-3)


def test_a_child_of_by_the_users_own_hand(scene):
    """Blender's own Child Of, half of it on, with a parent or with keys."""
    on = mixer(scene)
    empty = bpy.data.objects.new("Own", None)
    scene.collection.objects.link(empty)
    a, b = cube(scene, "A"), cube(scene, "B")
    a.parent = empty
    empty.location.x = 3
    move(empty, 1, 5)
    move(b)
    for o in (a, b):
        c = o.constraints.new("CHILD_OF")
        c.target, c.set_inverse_pending, c.influence = on, False, .5
    on.location = (7, 2, 0)
    stays(scene, on, a, b)


def test_two_vehicles_one_carries_it_one_holds_it(scene):
    """Both go: its parent and its hold together."""
    x, y = mixer(scene), mixer(scene)
    y.location = (3, 20, 0)
    cargo = cube(scene, "Cargo", x)
    parts.hold_by(cargo, y, Matrix.Identity(4))
    move(cargo)
    plain = cube(scene, "Plain", x)
    parts.hold_by(plain, y, Matrix.Identity(4))
    x.rotation_euler.z = .5
    was = poses(scene, cargo, plain)
    B.remove(scene, x, y)
    assert all(same(a, b) for a, b in zip(was, poses(scene, cargo, plain)))


@pytest.mark.parametrize("seed", range(4))
def test_loads_by_chance_stay(scene, seed):
    rng = random.Random(seed)
    on = mixer(scene)
    body = [on, *(o for o in on.children if o.get(B.PART))]
    obs = []
    for i in range(25):
        top = None
        for d in range(rng.randrange(3)):                           # parents of its own, still or moving
            e = bpy.data.objects.new(f"Own {i} {d}", None)
            scene.collection.objects.link(e)
            e.parent, e.location, e.rotation_euler.z = top, [rng.uniform(-9, 9) for _ in range(3)], rng.uniform(-3, 3)
            if rng.random() < .6:
                move(e, rng.randrange(3), rng.uniform(-5, 5))
            top = e
        ob = cube(scene, f"Load {i}", top, [rng.uniform(-3, 3) for _ in range(3)], rng.uniform(-3, 3))
        target = rng.choice(body)
        parts.hold_by(ob, target, Matrix.Translation((rng.uniform(-3, 3), 0, 1)) @ place(target).inverted())
        if rng.random() < .5:
            move(ob, rng.randrange(3), rng.uniform(-2, 2))
        obs.append(ob)
    on.location, on.rotation_euler.z = (7, -4, 0), rng.uniform(-3, 3)
    stays(scene, on, *obs, frame=rng.choice((1, 9, 20)))


def test_on_a_moving_ship_it_rides_on_as_before(scene):
    """A machine with a parent of its own, held by a truck on deck: with the truck gone the ship itself takes it along."""
    from pathlib import Path

    from fresing_render.blender import build, vessel_motion as VM
    assert bpy.ops.fresing.import_step(filepath=str(Path(__file__).parent / "data" / "test_crane_a.step"), quality="draft") == {"FINISHED"}
    scene = bpy.context.scene
    scene.fresing.background, scene.fresing.vessel.enabled = "DECK", True
    update()
    crane = build.model_roots(scene)[0]
    on = mixer(scene)
    on.parent = crane                                               # (a truck by itself does not follow the ship; on a model it does)
    empty = bpy.data.objects.new("Own", None)
    scene.collection.objects.link(empty)
    empty.location.x = 3
    load = cube(scene, "Machine", empty)
    load[build.PROP_KIND], load[build.PROP_ROOT] = "assembly", True
    with VM.at_rest(scene):
        update()
        parts.hold_by(load, on, place(on).inverted())
        on.location.x += 7
    VM.sync(scene)
    assert VM.CON in crane.constraints and VM.CON not in load.constraints
    was = poses(scene, load)
    assert not same(was[0], was[2])
    scene.frame_set(7)
    B.remove(scene, on)
    assert VM.CON in load.constraints and load.parent == empty
    assert all(same(a, b) for a, b in zip(was, poses(scene, load))), (was, poses(scene, load))
