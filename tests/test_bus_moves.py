"""What moves on a bus (task 0888f): its joints and moves worked out, on every kind of bus, and what they do in Blender."""
from __future__ import annotations

import math

import bpy
import numpy as np
import pytest

import fresing_render
from fresing_render.blender import animation, drive, joints, ops_vehicle_moves as OPS, surroundings, vehicle_moves as VM, vehicle_rig as VR, vehicles as B
from fresing_render.blender import tour  # noqa: F401  (before a file of tour_sets)
from fresing_render.blender.tour_sets import bus_moves as T
from fresing_render.core import vehicle_moves as M
from fresing_render.core.vehicles import bus_frame, bus_moves, spec as SP



@pytest.fixture(scope="module", autouse=True)
def _registered():
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture()
def scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def spec(design, **more):
    return SP.change(SP.new("bus", design="bus_" + design), **more)


def meta_of(sp):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return VM.meta(B.add(bpy.context.scene, sp, (0, 0, 0), parts=True))


def world(ob):
    return np.array(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world, float)


def put(scene, root, move, pos):
    from fresing_render.blender import lead_motions as LM
    LM.set_position(VM.leads_of(scene, root)[move], pos)
    bpy.context.view_layer.update()


# ------------------------------------------------------------------------------------------------------ worked out

@pytest.mark.parametrize("design", ("city", "articulated", "coach", "regional"))
def test_every_hinge_of_the_shapes_has_a_joint_and_a_move(design):
    sp = spec(design, **OPS.MORE.get(design, {}))
    meta = meta_of(sp)
    js, mv = {j.node: j for j in M.joints(sp, meta)}, M.moves(sp, meta)
    doors = [n for n in meta["doors"] if not n.startswith("body")]
    assert doors and not set(doors) - set(js)
    moved = {w.node for m in mv for w in m.ways}
    assert all(n in moved or js[n].follows for n in doors), "a hinge nothing moves"
    assert not [w for m in mv for w in m.warnings if not m.id == "lift"]
    assert {"stop", "kneel", "doors", "wipers"} <= {m.id for m in mv}
    seen = {b.node for b in bus_frame.FRAME.layout(sp).bodies}
    for j in M.joints(sp, meta):                                        # one that hangs on another comes after it
        assert (not j.on or j.on in seen) and (not j.follows or j.follows in seen), j.node
        seen.add(j.node)


def test_the_lifts_end_flap_folds_only_on_the_road():
    """It stood up at the end of the plate for good: a wheelchair would have to cross it (the owner's clip, 28 Dec)."""
    sp = spec("coach", **OPS.MORE["coach"])
    lift = next(m for m in M.moves(sp, meta_of(sp)) if m.id == "lift")
    flap = next(w for w in lift.ways if w.node.startswith("lift_flap"))
    arm = [w for w in lift.ways if w.node.startswith("lift_arm")]
    assert flap.a >= max(w.b for w in arm) and flap.b == 100.0 and abs(flap.v1) > np.pi / 2
    from fresing_render.core import vehicle_moves as CM
    up = CM.back(lift.ways)
    assert next(w for w in up if w.node == flap.node).b <= min(w.a for w in up if w.node.startswith("lift_arm"))


def test_a_steep_ramp_and_a_mast_out_of_reach_are_said():
    sp = spec("city", on_roof=("arm",))
    meta = meta_of(sp)
    ok = {m.id: m for m in M.moves(sp, meta, M.Place())}
    assert not ok["ramp"].warnings and not ok["arm"].warnings
    low = {m.id: m for m in M.moves(sp, meta, M.Place(kerb=0.0))}["ramp"].warnings
    high = {m.id: m for m in M.moves(sp, meta, M.Place(contact=6.4))}["arm"].warnings
    assert low and "%" in low[0] and high and "reaches from" in high[0]


def test_the_rear_half_keeps_its_wheels_on_a_hill():
    sp = spec("articulated")
    k, jx, _jz, ax, az = bus_moves.rear_halves(sp)[0]
    n = 40
    P = np.zeros((n, 4, 4))
    P[:] = np.eye(4)
    pitch, lean = np.linspace(-.05, .05, n), np.linspace(.03, -.03, n)
    for i in range(n):
        a, b = pitch[i], lean[i]
        P[i, :3, :3] = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]]) @ np.array([[1, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]])
    P[:, 0, 3] = np.linspace(0, 20, n)
    bend = np.linspace(-.5, .5, n)
    road = lambda xy: .03 * xy[:, 0]
    tip, axle = bus_moves.tips(sp, P, {k: bend}, road)[k]
    assert 0 < np.abs(tip).max() < .25 and np.abs(axle).max() < .2
    for i in (0, 17, n - 1):                                            # by hand: turn the wheel about the joints one after the other
        def about(p, at, axis, ang):
            c, s, q = math.cos(ang), math.sin(ang), np.subtract(p, at)
            R = {"x": [[1, 0, 0], [0, c, -s], [0, s, c]], "y": [[c, 0, s], [0, 1, 0], [-s, 0, c]], "z": [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[axis]
            return np.add(np.array(R) @ q, at)
        z = []
        for y in (.9, -.9):
            p = about((ax, y, az), (ax, 0, az), "x", axle[i])
            p = about(about(p, (jx, 0, _jz), "y", tip[i]), (jx, 0, 0), "z", bend[i])
            z.append((P[i] @ np.append(p, 1.0))[2])
        mid = (P[i] @ np.append(about(about((ax, 0, az), (jx, 0, _jz), "y", tip[i]), (jx, 0, 0), "z", bend[i]), 1.0))
        assert abs(np.mean(z) - road(mid[None, :2])[0] - az) < 1e-3 and abs(z[0] - z[1]) < 3e-3


# ------------------------------------------------------------------------------------------------------ in Blender

@pytest.mark.parametrize("first", ("moves", "wheels"))
def test_it_kneels_and_its_wheels_stay_on_the_road(scene, first):
    sp = spec("articulated")
    root = B.add(scene, sp, (3, 2, 0), .4, parts=True)
    bpy.context.view_layer.update()
    for step in ((0, 1) if first == "moves" else (1, 0)):
        VM.set_up(scene, root) if step == 0 else VR.set_up(scene, root, B.rig(root))
    bpy.context.view_layer.update()
    parts = VM._parts(root)
    was = {n: world(o) for n, o in parts.items()}
    put(scene, root, "kneel", 100.0)
    now = {n: world(o) for n, o in parts.items()}
    assert max(np.abs(now[n] - was[n]).max() for n in parts if n.startswith("wheel")) < 1e-4
    leaves = [n for n in parts if n.startswith("leaf")]
    assert leaves and all(.05 < was[n][2, 3] - now[n][2, 3] < .09 for n in leaves), {n: was[n][2, 3] - now[n][2, 3] for n in leaves}
    put(scene, root, "kneel", 0.0)
    assert max(np.abs(world(o) - was[n]).max() for n, o in parts.items()) < 1e-4


@pytest.mark.parametrize("design", ("coach", "articulated"))
def test_a_second_bus_stands_as_drawn(scene, design):
    """The first bus's joints were made: the second one's parts were put at zero when it got its own."""
    OPS.add_bus(scene, "city", (0, 20, 0))
    for wheels in (False, True):
        root = B.add(scene, spec(design), (0, -20 * (1 + wheels), 0), .3, parts=True)
        bpy.context.view_layer.update()
        was = {n: world(o) for n, o in VM._parts(root).items()}
        VR.set_up(scene, root, B.rig(root)) if wheels else VM.set_up(scene, root)
        VM.set_up(scene, root)
        bpy.context.view_layer.update()
        assert max(np.abs(world(o) - was[n]).max() for n, o in VM._parts(root).items()) < 1e-4


def test_its_moves_go_away_again(scene):
    root = B.add(scene, spec("articulated"), (0, 0, 0), parts=True)
    bpy.context.view_layer.update()
    parts = VM._parts(root)
    was, up = {n: world(o) for n, o in parts.items()}, {n: o.parent for n, o in parts.items()}
    VM.set_up(scene, root)
    n = len(scene.fresing.joints)
    assert n and VM.is_made(root)
    VM.set_up(scene, root)                                              # made anew: not twice
    assert len(scene.fresing.joints) == n
    put(scene, root, "stop", 100.0)
    VM.take_off(scene, root)
    bpy.context.view_layer.update()
    assert not len(scene.fresing.joints) and not len(scene.fresing.lead_motions) and not VM.is_made(root)
    parts = VM._parts(root)
    assert {k: o.parent for k, o in parts.items()} == up
    assert max(np.abs(world(o) - was[k]).max() for k, o in parts.items()) < 1e-4
    assert not parts["bellows_2"].modifiers.get(VM.GROUP)


def test_the_panel_buttons(scene):
    s = scene.fresing
    assert bpy.ops.fresing.bus_add(kind="city") == {"FINISHED"}
    root = OPS.current(bpy.context)
    assert root is not None and VM.is_made(root) and VM.listed(scene) == [root]
    assert bpy.ops.fresing.vehicle_move_step(move="door_1") == {"FINISHED"} == bpy.ops.fresing.vehicle_move_step(move="door_1")
    a = animation.active(scene)
    assert [(b.lead_from, b.lead_to) for b in a.blocks] == [(0.0, 100.0), (100.0, 0.0)] and a.blocks[1].start >= a.blocks[0].start + a.blocks[0].duration
    s.vehicle_stand, s.vehicle_ramp = 4.0, False
    assert bpy.ops.fresing.vehicle_stop_here() == {"FINISHED"}
    assert not [b for b in a.blocks if b.lead.endswith("Ramp")]
    assert bpy.ops.fresing.vehicle_look_round() == {"FINISHED"}
    with pytest.raises(RuntimeError, match="point of its path"):
        bpy.ops.fresing.vehicle_stop_at()
    assert bpy.ops.fresing.vehicle_moves_remove() == {"FINISHED"} and not VM.is_made(root)
    assert bpy.ops.fresing.vehicle_moves_make() == {"FINISHED"} and VM.is_made(root)


def test_reversing_too_far_is_said(scene):
    root = OPS.add_bus(scene, "articulated", (0, 0, 0))
    way = [(0, 0), (-10, 0), (-18, 2.5), (-23, 9), (-24, 18), (-24, 30)]
    item = drive.add(scene, root, way, 0.0)
    d = drive.read(item)
    d.pieces[0].reverse = True
    drive.write(scene, item, d)
    a = T._anim(scene, "Back")
    drive.add_step(scene, item)
    info = animation.bake(scene, a)
    said = " ".join(info["warnings"])
    print(said)
    assert "folds" in said and "rear half folds" in said, said
    top = max(abs(v) for v in _values(scene, VM.joints_of(scene, root)["bend_2"]))
    assert top <= math.radians(bus_frame.BEND) + 1e-6


def _values(scene, j):
    out = []
    for f in range(1, scene.frame_end + 1, 10):
        scene.frame_set(f)
        out.append(joints.get_value(j))
    return out


# ------------------------------------------------------------------------------------------------- the stop, the bend, the coach

def test_a_whole_stop_with_its_lamps(scene, tmp_path):
    root, a = T.at_the_stop(scene)
    body = VM._parts(root)["body"]
    info = animation.bake(scene, a)
    assert not info["warnings"]
    print(T.check_stop(scene))
    kneel = next(b for b in a.blocks if b.kind == "LEAD")
    at = {}
    for name, t in (("before", kneel.start - 2.0), ("open", kneel.start + 6.0), ("rolling", 6.0)):
        scene.frame_set(animation.frame_of(a, t))
        at[name] = {f: float(body.evaluated_get(bpy.context.evaluated_depsgraph_get()).get("fr_lamp_" + f, 0.0)) for f in ("right", "left", "stop", "cab")}
    assert at["before"]["right"] == 1 and at["open"]["cab"] == 1 and at["open"]["stop"] == 1 and at["rolling"] == {"right": 0, "left": 0, "stop": 0, "cab": 0}, at
    path = str(tmp_path / "stop.blend")                                 # saved and opened: the same film
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    print(T.check_stop(bpy.context.scene))
    animation.clear_keys(bpy.context.scene)
    body = VM._parts(next(iter(B.vehicles(bpy.context.scene))))["body"]
    assert body.animation_data is None or not body.animation_data.action


def test_an_articulated_bus_through_a_bend_and_round(scene):
    _root, a = T.round_about(scene)
    animation.bake(scene, a)
    print(T.check_bend(scene))


def test_what_a_coach_opens(scene):
    _root, a = T.coach_opens(scene)
    assert not animation.bake(scene, a)["warnings"]
    print(T.check_coach(scene))


def test_the_stop_and_the_mast_have_real_sizes(scene):
    for kind, high, long_ in (("BUS_STOP", 2.2, 10.0), ("CHARGING_MAST", 4.4, .5)):
        ob = surroundings.add_prop(scene, kind)
        bpy.context.view_layer.update()
        assert ob.dimensions.z > high and max(ob.dimensions[:2]) > long_, (kind, tuple(ob.dimensions))
