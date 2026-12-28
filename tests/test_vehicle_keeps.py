"""Task 0931: Shuffle and its neighbours keep what is the user's – things on a vehicle, small changes by hand."""
import json
import math
import random
import zlib

import bpy
import pytest
from mathutils import Matrix
from test_vehicle_sets import curtain, queue, scene, shapes  # noqa: F401 - the set-up

from fresing_render.blender import build, lamps, ops_vehicles as O, transporter as TR, vehicle_combos, vehicle_loads as L, vehicle_sets as T, vehicles as B
from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import many as M, page as PG, spec as S

SPLIT_FROM = "test_vehicle_sets"
ops = bpy.ops.fresing


def update():
    bpy.context.view_layer.update()


def cube(scene, name, on=None, at=(-4.0, 0.0, 1.8), turn=.3):
    ob = bpy.data.objects.new(name, bpy.data.meshes.new(name))
    ob.data.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1)], [], [(0, 1, 2), (0, 1, 3)])
    scene.collection.objects.link(ob)
    if on is not None:
        update()
        ob.parent = on
        ob.matrix_parent_inverse = Matrix.Rotation(.1, 4, "Z")           # (as Ctrl+P leaves one: not nothing)
    ob.matrix_basis = Matrix.Translation(at) @ Matrix.Rotation(turn, 4, "Z")
    update()
    return ob


def place(ob):
    update()
    return ob.matrix_world.copy()


def same(a, b, off=1e-3):
    return max(abs(x - y) for u, v in zip(a, b) for x, y in zip(u, v)) < off


def alive(name):
    return bpy.data.objects.get(name) is not None


# ---- 1. a thing on a vehicle
def test_shuffle_keeps_the_cargo_and_its_trailer(scene):                # noqa: F811
    sid, _n, _w = queue(scene, 3)
    third = T.members(scene, sid)[2]
    cargo = cube(scene, "Cargo", third)
    was, name = place(cargo), third.name
    _s, _k, words = T.shuffle(scene, sid)
    assert alive("Cargo") and same(place(cargo), was) and cargo.parent == third and third.name == name
    assert "1 you changed yourself" in " ".join(words)
    assert len(T.members(scene, sid)) == 3


def test_fewer_in_the_set_and_other_wishes_keep_it(scene):              # noqa: F811
    sid, _n, _w = queue(scene, 4)
    last = next(r for r in T.members(scene, sid) if T.by(r)[1] == 3)
    cargo = cube(scene, "Cargo", last)
    was = place(cargo)
    T.make(scene, {**T.wishes(scene, sid), "number": 1}, sid)
    assert alive("Cargo") and same(place(cargo), was) and last in T.members(scene, sid) and len(T.members(scene, sid)) == 2


@pytest.mark.parametrize("what", ["empty", "camera", "lamp", "vehicle", "machine", "app lamp", "held", "keyed", "hidden"])
def test_what_stood_on_a_vehicle_that_goes_stays_where_it_was(scene, what):      # noqa: F811
    sid, _n, _w = queue(scene, 2)
    on = T.members(scene, sid)[1]
    if what == "vehicle":
        thing = T.put(scene, curtain(state="HAZARD"), 0, 0)
        thing.parent = on
        thing.matrix_basis = Matrix.Translation((-3, 0, 1.4))
    elif what in ("empty", "camera", "lamp"):
        data = {"empty": lambda: None, "camera": lambda: bpy.data.cameras.new("c"), "lamp": lambda: bpy.data.lights.new("l", "SPOT")}[what]()
        thing = bpy.data.objects.new("Thing", data)
        scene.collection.objects.link(thing)
        thing.parent, thing.location = on, (-2, .5, 3)
    else:
        thing = cube(scene, "Thing", on)
    if what == "machine":
        thing[build.PROP_KIND] = "assembly"
        build.set_mat(thing, build.PROP_REST_BASIS, thing.matrix_basis)
        cube(scene, "Its joint", thing)[build.PROP_KIND] = "joint"
    if what == "app lamp":
        thing[lamps.STATE] = "PARKED"
    if what == "held":
        at = place(thing)
        thing.parent = None
        c = thing.constraints.new("CHILD_OF")
        c.name, c.target, c.inverse_matrix = build.HOLD, on, on.matrix_world.inverted()
        c.set_inverse_pending = False
        thing.matrix_basis = at
    if what == "keyed":
        thing.keyframe_insert("location", frame=1)
        thing.location.x += 2
        thing.keyframe_insert("location", frame=20)
        scene.frame_set(20)
    if what == "hidden":
        update()
        thing.hide_viewport = thing.hide_render = True
    was, name, below = place(thing), thing.name, {o.name for o in thing.children_recursive}
    later = None
    if what == "keyed":
        scene.frame_set(1)
        later = place(thing)
    assert T.by_hand(on)
    before = len(B.vehicles(scene))
    T.remove_set(scene, sid)
    assert alive(name) and below == {o.name for o in thing.children_recursive}
    from fresing_render.blender import logic
    if later is not None:
        assert same(place(thing), later)
        scene.frame_set(20)
    update()
    assert same(logic.world(thing), was)
    assert len(B.vehicles(scene)) == before - 2 and name in L.SAID[0]
    if what == "machine":
        assert same(build.get_mat(thing, build.PROP_REST_BASIS), was)
    assert not [o for o in bpy.data.objects if lamps.LIGHT in o and B.of(o) is None]


def test_remove_a_vehicle_with_the_vehicle_on_it(scene):                # noqa: F811
    a, b = T.put(scene, curtain(), 0, 0), T.put(scene, curtain(), 0, 9)
    b.parent = a
    cargo = cube(scene, "Cargo", b)
    was = place(cargo)
    B.remove(scene, a, b)
    assert not B.vehicles(scene) and same(place(cargo), was) and cargo.parent is None
    assert not [o for o in bpy.data.objects if lamps.LIGHT in o or lamps.GLOW in o]


def test_nothing_is_said_when_nothing_was_on_it(scene):                 # noqa: F811
    L.SAID[0] = "x"
    B.remove(scene, T.put(scene, curtain(), 0, 0))
    assert L.SAID[0] == ""


def test_change_keeps_the_load_on_it_and_the_loads_own_lamps(scene):    # noqa: F811
    a = T.put(scene, curtain(state="OFF"), 0, 0)
    van = T.put(scene, curtain(state="HAZARD"), 0, 30)
    van.parent, van.matrix_basis = a, Matrix.Translation((-3, 0, 1.4))
    cargo = cube(scene, "Cargo", a)
    was, lit = (place(van), place(cargo)), {o.name for o in van.children if lamps.LIGHT in o}
    n, _w = T.change_all(scene, [(a, PG.sample(V.design("semi_tank_silo")))])
    assert n == 1 and van.parent == a == cargo.parent and same(place(van), was[0]) and same(place(cargo), was[1])
    assert lamps.state_of(van) == "HAZARD" and B.spec(van)["state"] == "HAZARD" and {o.name for o in van.children if lamps.LIGHT in o} == lit
    a.location.x += 5
    update()
    assert place(cargo).translation.x == pytest.approx(was[1].translation.x + 5, abs=1e-3)       # it rides along still


def test_a_vehicle_on_a_vehicle_both_changed(scene):                    # noqa: F811
    a, b = T.put(scene, curtain(), 0, 0), T.put(scene, curtain(), 0, 30)
    b.parent, b.matrix_basis = a, Matrix.Translation((-3, 0, 1.4))
    update()
    b.keyframe_insert("rotation_euler", frame=1)
    z = place(b).translation.z
    silo = PG.sample(V.design("semi_tank_silo"))
    assert T.change_all(scene, [(a, silo), (b, silo)])[0] == 2
    assert b.parent == a and place(b).translation.z == pytest.approx(z, abs=1e-3) and {B.spec(r)["design"] for r in (a, b)} == {"semi_tank_silo"}


def test_change_of_a_vehicle_in_parts_keeps_the_load_on_its_body(scene):         # noqa: F811
    a = B.add(scene, S.new("semi_curtain"), (0, 0, 0), .4, "Trailer", parts=True)
    body = next(o for o in a.children if o.get(B.PART) == "body")
    cargo = cube(scene, "Cargo", body)
    held = cube(scene, "Held")
    c = held.constraints.new("CHILD_OF")
    c.name, c.target = build.HOLD, body
    c.set_inverse_pending = False
    was = place(cargo), place(held)
    n, words = T.change_all(scene, [(a, PG.another(B.spec(a), 6, {"kind"}))])
    assert n == 1, words
    assert alive("Cargo") and same(place(cargo), was[0]) and cargo.parent.get(B.PART) == "body" and B.of(cargo) == a
    assert same(place(held), was[1]) and held.constraints[build.HOLD].target.get(B.PART) == "body"


def test_a_transporter_and_a_truck_made_ready_to_drive_keep_their_load(scene):   # noqa: F811
    a = B.add(scene, V.new("spmt", lines=4))
    cargo = cube(scene, "Cargo", a, (-2, 0, 1.6))
    was = place(cargo)
    it = TR.let_drive(scene, a)
    assert alive("Cargo") and same(place(cargo), was) and B.of(cargo) == it.top
    T.change_all(scene, [(it.top, S.change(B.spec(it.top), lines=6))])
    assert alive("Cargo") and same(place(cargo), was) and B.of(cargo) == it.top
    b = T.put(scene, curtain(), 0, 40)
    van = T.put(scene, curtain(), 0, 60)
    van.parent, van.matrix_basis = b, Matrix.Translation((-3, 0, 1.4))
    was, name = place(van), van.name
    new = vehicle_combos._to_parts(scene, b)
    assert alive(name) and van.parent == new and same(place(van), was)


# ---- 2. small changes count
def light_off(r):
    T.set_state(bpy.context.scene, [r], "OFF")


HANDS = {
    "lamps": light_off,
    "one lamp": lambda r: lamps.set_lamp(r, lamps.lamps_of(r)[0].name, True),
    "aside": lambda r: setattr(r.location, "y", r.location.y + .04),
    "2 mm": lambda r: setattr(r.location, "x", r.location.x + .002),
    "1 mm up": lambda r: setattr(r.location, "z", r.location.z + .001),
    "2 degrees": lambda r: setattr(r.rotation_euler, "z", r.rotation_euler.z + math.radians(2)),
    "a hair": lambda r: setattr(r.rotation_euler, "z", r.rotation_euler.z + math.radians(.01)),
    "leaning": lambda r: setattr(r.rotation_euler, "x", r.rotation_euler.x + math.radians(.5)),
    "bigger": lambda r: setattr(r, "scale", (1.01, 1.01, 1.01)),
    "keyed": lambda r: r.keyframe_insert("location", frame=1),
    "hung": lambda r: setattr(r, "parent", cube(bpy.context.scene, "Ship", at=(0, 0, 0), turn=0)),
}


def test_small_changes_are_his(scene):                                  # noqa: F811
    sid, n, _w = queue(scene, len(HANDS) + 1)
    got = sorted(T.members(scene, sid), key=lambda r: T.by(r)[1])
    assert not T.hands_on(scene, got)
    alone = got.pop()
    for r, how in zip(got, HANDS.values(), strict=True):
        how(r)
    update()
    hands = T.hands_on(scene, [*got, alone])
    assert [k for k, r in zip(HANDS, got, strict=True) if r not in hands] == [] and alone not in hands
    text = {r: (r[B.TEXT], place(r), lamps.state_of(r)) for r in got}
    gone = alone.name, alone[B.TEXT]
    T.shuffle(scene, sid)
    assert all(r in T.members(scene, sid) and (r[B.TEXT], lamps.state_of(r)) == (t, s) and same(place(r), m) for r, (t, m, s) in text.items())
    assert gone[1] not in [r[B.TEXT] for r in T.members(scene, sid) if r not in text]


def test_a_vehicle_on_a_path_is_his(scene):                             # noqa: F811
    sid, _n, _w = queue(scene, 2)
    a, b = T.members(scene, sid)
    scene.fresing.drives.add().thing = a
    assert T.hands_on(scene, [a, b]) == {a}


def test_far_away_saved_and_opened_again_nothing_is_changed(scene, tmp_path):    # noqa: F811
    x, y = 41234.567, -8765.4321
    a = M.ask(way="QUEUE", seed=4, number=4, only=("trailer",), line=((x - 300, y - 170), (x, y)))
    sid, n, _w = T.make(scene, a)
    b = M.ask(way="BAYS", seed=4, filled=1.0, only=("trailer",), line=((0.0, 0.0), (18.0, 7.0)))
    T.make(scene, b)
    assert not T.hands_on(scene, [r for r in B.vehicles(scene)])
    old = T.members(scene, sid)[0]                                      # one as 0.2.706 marked it
    sp = {k: v for k, v in B.spec(old).items() if k != "state"}
    p = place(old)
    was = zlib.crc32(f"{S.write(sp)} {[round(p[i][3], 1) for i in range(3)]} {round(T.heading_of(old), 1)}".encode())
    old[T.BY] = json.dumps([sid, 0, was])
    name = old.name
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "a.blend"))
    bpy.ops.wm.open_mainfile(filepath=str(tmp_path / "a.blend"))
    sc = bpy.context.scene
    assert len(B.vehicles(sc)) > 6 and not T.hands_on(sc, B.vehicles(sc))
    old = bpy.data.objects[name]
    light_off(old)
    assert T.by_hand(old)


def test_changed_ground_is_no_change_by_hand(scene):                    # noqa: F811
    sid, _n, _w = queue(scene, 2)
    a, b = T.members(scene, sid)
    b.location.y += .04
    bpy.ops.mesh.primitive_plane_add(size=900, location=(0, 0, .3), rotation=(0, .003, 0))
    update()
    assert T.hands_on(scene, [a, b]) == {b}
    for r in (a, b):
        for o in list(bpy.context.selected_objects):
            o.select_set(False)
        r.select_set(True)
        bpy.context.view_layer.objects.active = r
        z = r.location.z
        assert ops.ground_stand() == {"FINISHED"}
        update()
        assert abs(r.location.z - z) > .1
    assert T.hands_on(scene, [a, b]) == {b}


# ---- 3. undo, and by chance
@pytest.mark.parametrize("part", range(4))
def test_a_hundred_sets_and_five_shuffles_keep_everything(scene, part):  # noqa: F811
    """100 sets of two or three in fives beside each other: things put on, moved, turned, switched – after five shuffles each is where it was."""
    rnd = random.Random(931 + part)
    how = [HANDS[k] for k in ("lamps", "one lamp", "aside", "2 degrees")]
    for _block in range(5):
        sids = [T.make(scene, M.ask(way="QUEUE", seed=rnd.randrange(1, 9999), number=rnd.choice((2, 3)), only=("trailer",),
                                    line=((-100.0, 20.0 * k), (0.0, 20.0 * k))))[0] for k in range(5)]
        mine, things = {}, {}
        for sid in sids:
            got = T.members(scene, sid)
            r = rnd.choice(got)
            if rnd.random() < .5:
                things[cube(scene, f"Load {sid}", r, (rnd.uniform(-8, 0), rnd.uniform(-1, 1), rnd.uniform(1, 3)), rnd.uniform(-3, 3)).name] = r.name
            else:
                rnd.choice(how)(r)
            mine[r.name] = r[B.TEXT]
        update()
        where = {n: bpy.data.objects[n].matrix_world.copy() for n in (*mine, *things)}
        for _k in range(5):
            for sid in sids:
                T.shuffle(scene, sid)
        update()
        for n, m in where.items():
            assert alive(n) and same(bpy.data.objects[n].matrix_world, m), n
        assert all(bpy.data.objects[n][B.TEXT] == t for n, t in mine.items())
        assert all(bpy.data.objects[n].parent.name == r for n, r in things.items())
        for sid in sids:
            T.remove_set(scene, sid)
        assert all(alive(n) and same(place(bpy.data.objects[n]), where[n]) for n in things) and not B.vehicles(scene)
        bpy.data.batch_remove([bpy.data.objects[n] for n in things])


def test_the_buttons_and_one_undo(scene):                               # noqa: F811
    O.set_up_test(scene)
    sid = next(iter(T.sets(scene)))
    cargo = cube(scene, "Cargo", T.members(scene, sid)[2])
    was = place(cargo)
    assert ops.veh_shuffle(sid=sid) == {"FINISHED"} and same(place(cargo), was)
    assert ops.veh_set_remove(sid=sid) == {"FINISHED"} and same(place(cargo), was)
    assert L.SAID[0] == "'Cargo' was on a vehicle that is gone: it stays where it was"
