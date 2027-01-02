"""Ready moves and ready sequences of vehicles (task 0884j), in Blender without a window: measured on the parts Blender moves."""

SECS = 459      # until a run has recorded it (task 1022)
import math

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import tour  # noqa: E402,F401  (before a file of tour_sets)
from fresing_render.blender import (animation, drive as DR, joints, lead_motions as LM, ops_vehicle_moves as OM, vehicle_combos as VC,  # noqa: E402
                                    vehicle_moves as VM, vehicle_rig as VR, vehicle_scenes as VS, vehicles as V, workspaces)
from fresing_render.blender.tour_sets import trailers as T, vehicle_moves as S  # noqa: E402
from fresing_render.core import vehicle_moves as M  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture
def scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    workspaces.switch(sc, "All functions")
    T.yard(sc)
    return sc


def places(scene):
    bpy.context.view_layer.update()
    return {o.name: np.array(o.matrix_world) for o in scene.objects}


def apart(a, b):
    return max(float(np.abs(a[n] - b[n]).max()) for n in a if n in b)


# ------------------------------------------------------------------------------------------------------------ the list itself

def test_every_row_of_the_table_is_plain_data():
    ids = [k.id for k in M.TABLE]
    assert len(ids) == len(set(ids))
    assert set(M.OPENS) <= set(ids)
    for q in M.SEQUENCES:
        assert q.asks in ("", "trailer", "wall", "machine") and q.id in VS._MAKE
        for n in q.needs:
            assert set(n.split("|")) <= set(ids), q.id


@pytest.mark.parametrize("node, ident", [("door_rl", "rear_doors"), ("door_fr", "cab_doors"), ("door_slide", "sliding_door"), ("ramp_l", "ramps"), ("side_rear", "tailgate"),
                                         ("curtain_l", "curtain"), ("outrigger_fl", "outriggers"), ("neck", "neck")])
def test_a_part_is_known_by_its_name(node, ident):
    assert M.known(node).id == ident


def test_an_unknown_part_still_gets_a_name():
    assert M.known("whatsit_3") is None and M.plain("whatsit_3") == "Whatsit 3"


# ---------------------------------------------------------------------------------------------------------------- one vehicle

@pytest.mark.parametrize("kind, choices, wants", [
    ("semi_tipper", {}, {"tip", "tailgate", "legs"}), ("semi_low", {}, {"ramps", "legs"}), ("semi_low", {"design": "semi_low_deep", "front": "goose_off"}, {"neck"}),
    ("semi_reefer", {"design": "semi_reefer_town"}, {"rear_doors", "tail_lift", "legs"}), ("truck", {"body": "box", "rear": ("tail_lift",)}, {"tail_lift", "rear_doors", "cab_doors"}), ("truck", {"body": "tractor"}, set())])
def test_moves_go_there_and_back(scene, kind, choices, wants):
    top = T._vehicle(scene, kind, (0, 0), **choices)
    before = places(scene)
    rig = VM.make(scene, top)
    assert apart(before, places(scene)) < 4e-4, "making them moved something"
    got = dict(VM.moves_of(scene, rig))
    assert wants <= set(got), got.keys()
    rest = {n: m.position for n, m in got.items()}
    for n, lm in got.items():
        lm.position = 100.0 if rest[n] < 50 else 0.0
        assert apart(before, places(scene)) > 0.004, f"{n} moves nothing"
        lm.position = rest[n]
        assert apart(before, places(scene)) < 4e-4, f"{n} does not come back"
    assert len({m.name for m in got.values()}) == len(got) and all(len(n) < 48 for n in (m.name for m in got.values()))


def test_made_again_keeps_the_sliders_and_adds_nothing(scene):
    rig = VM.make(scene, T._vehicle(scene, "semi_low", (0, 0)))
    VM.move(scene, rig, "ramps").position = 60.0
    n, there = (len(scene.fresing.joints), len(scene.fresing.lead_motions)), places(scene)
    rig = VM.make(scene, rig.top)
    assert (len(scene.fresing.joints), len(scene.fresing.lead_motions)) == n
    assert VM.move(scene, rig, "ramps").position == pytest.approx(60.0, abs=1e-3)
    now = places(scene)
    parts = [o.name for o in V._own_objects(rig.top)]
    assert apart({p: there[p] for p in parts}, now) < 1e-4


def test_removed_it_stands_as_it_was_made(scene):
    top = T._vehicle(scene, "semi_reefer", (0, 0), design="semi_reefer_town")
    before = places(scene)
    rig = VM.make(scene, top)
    VM.move(scene, rig, "tail_lift").position = 100.0
    VM.remove(scene, rig)
    assert not VM.moves_of(scene, VR.of_top(scene, top)) and not VM.listed(scene)
    assert apart(before, places(scene)) < 1e-4


def test_the_ram_stays_on_its_pin_while_the_body_tips(scene):
    rig = VM.make(scene, T._vehicle(scene, "semi_tipper", (0, 0)))
    far, body = S._doors(rig), S._own(rig, "tip")
    last, foot = S._own(rig, f"ram_{far['of']}"), S._own(rig, "ram")
    lengths = []
    for p in range(0, 101, 10):
        VM.move(scene, rig, "tip").position = p
        bpy.context.view_layer.update()
        a = np.array(body.matrix_world) @ [*far["on_body"], 1.0]
        b = np.array(last.matrix_world) @ [*far["head"], 1.0]
        assert np.linalg.norm(a - b) < 0.02, p
        lengths.append(np.linalg.norm(a[:3] - np.array(foot.matrix_world)[:3, 3]))
    assert all(b > a for a, b in zip(lengths, lengths[1:])) and lengths[-1] > 2.0 * lengths[0]


# ------------------------------------------------------------------------------------------------------------- in the way

def test_a_wall_behind_the_doors_is_named(scene):
    top = T._vehicle(scene, "semi_box", (0, 0))
    rig = VM.make(scene, top)
    lm = VM.move(scene, rig, "rear_doors")
    assert VM.in_the_way(scene, rig, lm) is None
    _f, r, _w = VC._ends(scene, rig)
    x = float((np.array(rig.top.matrix_world @ VR.frame(rig)) @ [r, 0, 0, 1])[0])
    T.boxes(scene, "Test wall", [(x - 1.1, 0.0, 0.0, 0.4, 12.0, 5.0)], (.5, .5, .5))
    bpy.context.view_layer.update()
    before = places(scene)
    got = VM.in_the_way(scene, rig, lm)
    assert got is not None and "Test wall" in got.words and "rear door" in got.words.lower() and 5 < got.at < 100
    assert apart(before, places(scene)) < 1e-6 and lm.position == 0.0


def test_ground_that_rises_under_the_ramps_is_named(scene):
    rig = VM.make(scene, T._vehicle(scene, "semi_low", (0, 0)))
    lm = VM.move(scene, rig, "ramps")
    assert VM.in_the_way(scene, rig, lm) is None
    _f, r, _w = VC._ends(scene, rig)
    x = float((np.array(rig.top.matrix_world @ VR.frame(rig)) @ [r, 0, 0, 1])[0])
    T.boxes(scene, "Test kerb", [(x - 2.0, 0.0, 0.0, 2.0, 6.0, 0.35)], (.5, .5, .5))
    bpy.context.view_layer.update()
    got = VM.in_the_way(scene, rig, lm)
    assert got is not None and "Test kerb" in got.words


def test_the_doors_wait_for_the_tail_lift(scene):
    rig = VM.make(scene, T._vehicle(scene, "semi_reefer", (0, 0), design="semi_reefer_town"))
    doors, lift = VM.move(scene, rig, "rear_doors"), VM.move(scene, rig, "tail_lift")
    assert "tail lift" in VM.in_the_way(scene, rig, doors).words
    lift.position = 52.0
    assert VM.in_the_way(scene, rig, doors) is None


def test_the_film_names_the_wall_and_the_second(scene):
    top = T._vehicle(scene, "semi_box", (0, 0))
    rig = VM.make(scene, top)
    a, b = VM.step(scene, VM.move(scene, rig, "rear_doors"), 100.0)
    animation.bake(scene, a)
    assert VM.in_the_film(scene, a) == []
    animation.clear_keys(scene)
    _f, r, _w = VC._ends(scene, rig)
    x = float((np.array(rig.top.matrix_world @ VR.frame(rig)) @ [r, 0, 0, 1])[0])
    T.boxes(scene, "Test wall", [(x - 1.1, 0.0, 0.0, 0.4, 12.0, 5.0)], (.5, .5, .5))
    animation.bake(scene, a)
    (name, at, got), = VM.in_the_film(scene, a)
    assert "Test wall" in got.words and b.start < at < b.start + b.duration


# ------------------------------------------------------------------------------------------------------------- the panel

def test_the_buttons(scene):
    top = T._vehicle(scene, "semi_low", (0, 0))
    assert [q.id for q in VS.offered(scene, top)] == ["load_low", "open"]
    op = bpy.ops.fresing
    assert op.moves_find("EXEC_DEFAULT", vehicle=top.name) == {"FINISHED"}
    rig = VM.rig_of(scene, top)
    lm = VM.move(scene, rig, "ramps")
    assert op.moves_step("EXEC_DEFAULT", vehicle=rig.top.name, move="ramps") == {"FINISHED"}
    assert op.moves_step("EXEC_DEFAULT", vehicle=rig.top.name, move="ramps") == {"FINISHED"}
    a = animation.active(scene)
    assert [(b.lead, round(b.lead_to)) for b in a.blocks] == [(lm.name, 100), (lm.name, 0)]
    assert op.moves_check("EXEC_DEFAULT", vehicle=rig.top.name) == {"FINISHED"} and OM.SAID[rig.uid][0] is False
    assert op.moves_remove("EXEC_DEFAULT", vehicle=rig.top.name) == {"FINISHED"} and not VM.listed(scene)


def test_a_street_only_the_chosen_one_works(scene):
    others = [T._vehicle(scene, "semi_box", (0, y)) for y in (20, 40)]
    pair = S._pair(scene, (0.0, 0.0), "semi_tipper")
    at = [np.array(o.matrix_world) for o in others]
    a, _said = VS.build(scene, "tip", pair[1])
    animation.bake(scene, a)
    scene.frame_set(scene.frame_end)
    assert all(np.abs(np.array(o.matrix_world) - m).max() < 1e-6 for o, m in zip(others, at))
    assert pair[0].matrix_world.translation.x > 30.0


# ------------------------------------------------------------------------------------------------------------- the sequences

@pytest.mark.parametrize("make, check", [(S.tips, S.check_tip), (S.loads, S.check_load), (S.delivers, S.check_deliver)])
def test_a_sequence_does_what_it_says_and_stop_puts_it_back(scene, make, check):
    a = make(scene)
    before = places(scene)
    w = animation.bake(scene, a)
    assert not w["warnings"]
    check(scene)
    assert VM.in_the_film(scene, a) == []
    animation.clear_keys(scene)
    assert apart(before, places(scene)) < 1e-5


def test_the_neck_goes_away_and_comes_back(scene):
    truck, low = S._pair(scene, (0.0, 0.0), "semi_low", design="semi_low_deep", front="goose_off")
    d = S.digger(scene, (24.0, 6.0), math.pi)
    a, _said = VS.build(scene, "neck_off", low, other=d)
    animation.bake(scene, a)
    neck = VM.joints_of(scene, VM.rig_of(scene, low))["neck"]
    paths = [b for b in a.blocks if b.kind == "DRIVE"]
    fr = [int(1 + b.start * 25) for b in paths]
    scene.frame_set(1)
    stood, hold = np.array(low.matrix_world), np.linalg.inv(np.array(truck.matrix_world))
    off = hold @ [*neck.motion.matrix_world.translation, 1.0]
    for f in range(1, fr[3], 20):                                          # the bed waits, the neck stays on the truck
        scene.frame_set(f)
        assert np.abs(np.array(low.matrix_world) - stood).max() < 1e-4
        now = np.linalg.inv(np.array(truck.matrix_world)) @ [*neck.motion.matrix_world.translation, 1.0]
        assert np.linalg.norm((now - off)[:2]) < 0.01 and abs(now[2] - off[2]) < 0.05, f       # (it slides along the bed, which leans 0.2°)
    scene.frame_set(fr[2])
    assert joints.get_value(neck) > 8.0
    assert d.matrix_world.translation.z > 0.25, "the digger is not on the bed"
    scene.frame_set(fr[3])
    assert joints.get_value(neck) < 2e-3
    rel = np.linalg.inv(np.array(low.matrix_world)) @ np.array(d.matrix_world)
    scene.frame_set(scene.frame_end)
    assert low.matrix_world.translation.x > stood[0, 3] + 25.0
    assert np.abs(np.linalg.inv(np.array(low.matrix_world)) @ np.array(d.matrix_world) - rel).max() < 2e-3


def test_what_cannot_be_is_said_and_leaves_nothing_behind(scene):
    truck, low = S._pair(scene, (0.0, 0.0), "semi_low")
    with pytest.raises(RuntimeError, match="Click the machine"):
        VS.build(scene, "load_low", low)
    long = S.digger(scene, (-40.0, 3.0))
    long.scale = (5.0, 1.0, 1.0)
    bpy.context.view_layer.update()
    with pytest.raises(RuntimeError, match="the bed only"):
        VS.build(scene, "load_low", low, other=long)
    a = animation.active(scene)
    assert (a is None or not len(a.blocks)) and not len(DR.items(scene))
    long.scale = (1.0, 1.0, 1.0)
    VS.build(scene, "tip" if VM.move(scene, VM.rig_of(scene, low), "tip") else "open", low)
    item = DR.add(scene, truck, [(0, 0), (30, 0)])
    DR.add_step(scene, item)
    with pytest.raises(RuntimeError, match="drives in this film already"):
        VS.build(scene, "load_low", low, other=long)


def test_a_trailer_put_down_stays_when_the_truck_goes_on_at_once(scene):
    """The next path begins where this one ends, without a step in between: its keys are not the trailer's."""
    truck, box = S._pair(scene, (0.0, 0.0), "semi_box")
    for pts, put in (([(0, 0), (20, 0)], True), ([(16.5, 0), (50, 0)], False)):
        item = DR.add(scene, truck, pts)
        DR.add_step(scene, item)
        if put:
            VC.at_end(scene, item, "PUT")
    a = animation.active(scene)
    animation.bake(scene, a)
    f = int(1 + (a.blocks[0].start + a.blocks[0].duration) * 25)
    scene.frame_set(f + 2)
    there = np.array(box.matrix_world)
    scene.frame_set(scene.frame_end)
    assert np.abs(np.array(box.matrix_world) - there).max() < 1e-4 and truck.matrix_world.translation.x > 40.0


def test_the_tail_lifts_arms_hold_the_plate(scene):
    rig = VM.make(scene, T._vehicle(scene, "semi_reefer", (0, 0), design="semi_reefer_town"))
    v, lm = VM.look(rig.top), VM.move(scene, rig, "tail_lift")
    arm, plate = S._own(rig, "tail_arm"), S._own(rig, "tail_lift")
    pin, tube = np.array(v.doors["tail_arm"]["pivot"]), np.array(v.doors["tail_arm"]["far"]["tube"])
    F = np.array(rig.top.matrix_world @ VR.frame(rig))
    begin = np.linalg.inv(np.array(plate.matrix_world)) @ np.array(arm.matrix_world) @ [0, 0, 0, 1.0]
    where = F @ [*(pin + tube), 1.0]
    for p in (0, 30, 52, 70, 85, 100):
        lm.position = p
        bpy.context.view_layer.update()
        M_ = np.array(arm.matrix_world)
        at, way = M_[:3, 3], M_[:3, :3] @ tube
        assert abs(np.linalg.norm(np.array(plate.matrix_world)[:3, 3] - at) - np.linalg.norm(begin[:3])) < 1e-3, p
        off = np.linalg.norm(np.cross(way / np.linalg.norm(way), where[:3] - at))
        assert off < 0.005, f"{p}: the arms point {off * 1000:.0f} mm beside their tube"
    assert at[2] < 0.10


def test_what_follows_is_there_and_moves_with_no_slider(scene):
    for kind, choices, parts in (("semi_tipper", {}, "ram"), ("semi_reefer", {"design": "semi_reefer_town"}, "tail_arm")):
        rig = VM.make(scene, T._vehicle(scene, kind, (0, 0), **choices))
        js = VM.joints_of(scene, rig)
        assert parts in js and js[parts].follows
        assert not any(n.startswith(parts) for n, _lm in VM.moves_of(scene, rig))


# -------------------------------------------------------------------------------- on the ground (the lead's review of the clip, 28 Dec)

def lowest(rig, node="tail_lift"):
    out = []
    for o, P, _T in VM._shapes([S._own(rig, node)]):
        W = np.array(o.matrix_world, float)
        out.append(float((P @ W[2, :3] + W[2, 3]).min()))
    return min(out)


LIFTS = [("semi_reefer", {"design": "semi_reefer_town"}), ("truck", {"body": "box", "rear": ("tail_lift",)})]


@pytest.mark.parametrize("kind, choices", LIFTS)
def test_the_plate_stops_on_the_ground_however_the_springs_stand(scene, kind, choices):
    rig = VM.make(scene, T._vehicle(scene, kind, (0, 0), **choices))
    lift, air = VM.move(scene, rig, "tail_lift"), VM.move(scene, rig, "air")
    for order in ((lift, air), (air, lift)):
        lift.position, air.position = 0, 50
        for m, p in zip(order, [100 if m is lift else 0 for m in order]):
            m.position = p
        bpy.context.view_layer.update()
        assert 0.0 < lowest(rig) < 0.03
        assert "ground" in LM.status(scene, lift)
    down = joints.get_value(next(joints.find(scene, r.joint) for r in lift.rows[-1:]))
    air.position = 60
    assert joints.get_value(joints.find(scene, lift.rows[-1].joint)) > down + 0.02          # it goes along when they come up


def test_the_plate_stops_on_the_ground_in_the_film(scene):
    rig = VM.make(scene, T._vehicle(scene, "semi_reefer", (0, 0), design="semi_reefer_town"))
    VM.step(scene, VM.move(scene, rig, "tail_lift"), 100.0)
    a, _b = VM.step(scene, VM.move(scene, rig, "air"), 0.0)
    VM.step(scene, VM.move(scene, rig, "tail_lift"), 0.0)
    animation.bake(scene, a)
    low = []
    for f in range(1, scene.frame_end + 1, 5):
        scene.frame_set(f)
        low.append(lowest(rig))
    assert min(low) > 0.0 and scene.frame_end > 300
    assert abs(joints.get_value(joints.find(scene, VM.move(scene, rig, "tail_lift").rows[-1].joint))) < 1e-4


def test_a_lift_drawn_lying_is_no_move():
    me = bpy.data.meshes.new("lying")
    me.from_pydata([(0, -1, 0), (-1.7, -1, 0), (-1.7, 1, 0), (0, 1, .07)], [], [(0, 1, 2, 3)])
    assert VM._plate(bpy.data.objects.new("lying", me), {"far": -88.5}) is None


def _pair(scene, kind="semi_reefer"):
    truck, trailer = S._pair(scene, (0.0, 0.0), kind, **({"design": "semi_reefer_town"} if kind == "semi_reefer" else {}))
    rig = VM.make(scene, trailer)
    return next(iter(VC.living(scene))).puller, rig


def _drive(scene, truck):
    x, y = truck.matrix_world.translation[:2]
    item = DR.add(scene, truck, [(x, y), (x + 12, y)])
    return item, DR.add_step(scene, item)[0]


def _moved(scene, ob):
    scene.frame_set(1)
    p = np.array(ob.matrix_world.translation)
    scene.frame_set(scene.frame_end)
    return float(np.linalg.norm(np.array(ob.matrix_world.translation) - p))


def test_a_drive_that_would_drag_the_lift_is_refused(scene):
    truck, rig = _pair(scene)
    VM.step(scene, VM.move(scene, rig, "tail_lift"), 100.0)
    _item, a = _drive(scene, truck)
    said = animation.bake(scene, a)["warnings"]
    assert len([w for w in said if "tail lift is on the ground" in w and "folds its tail lift up" in w]) == 1, said
    assert _moved(scene, truck) < 1e-4 and _moved(scene, rig.top) < 1e-4


def test_a_lift_that_is_put_away_first_goes(scene):
    truck, rig = _pair(scene)
    VM.step(scene, VM.move(scene, rig, "tail_lift"), 100.0)
    VM.step(scene, VM.move(scene, rig, "tail_lift"), 0.0)
    _item, a = _drive(scene, truck)
    assert not [w for w in animation.bake(scene, a)["warnings"] if "stays where it is" in w]
    assert _moved(scene, rig.top) > 11


def test_a_lift_that_goes_down_on_the_way_is_refused(scene):
    truck, rig = _pair(scene)
    _item, a = _drive(scene, truck)
    VM.step(scene, VM.move(scene, rig, "tail_lift"), 100.0, start=1.0)
    assert any("tail lift is on the ground" in w for w in animation.bake(scene, a)["warnings"])
    assert _moved(scene, truck) < 1e-4


def test_ramps_and_legs_are_not_dragged_either(scene):
    truck, rig = _pair(scene, "semi_low")
    VM.step(scene, VM.move(scene, rig, "ramps"), 100.0)
    _item, a = _drive(scene, truck)
    assert any("ramps are on the ground" in w for w in animation.bake(scene, a)["warnings"])
    animation.clear_keys(scene)
    a.blocks.clear()
    VM.step(scene, VM.move(scene, rig, "legs"), 0.0)
    DR.add_step(scene, DR.items(scene)[0])
    assert any("landing legs are down" in w for w in animation.bake(scene, a)["warnings"])


def test_by_hand_it_does_not_drive_off_with_the_lift_down(scene):
    truck, rig = _pair(scene)
    assert DR.refused(scene, truck) == ""
    VM.move(scene, rig, "tail_lift").position = 100
    assert "tail lift" in DR.refused(scene, truck) and "Refrigerated" in DR.refused(scene, truck)
    VM.move(scene, rig, "tail_lift").position = 52                          # out at the bed: nothing touches the road
    assert DR.refused(scene, truck) == ""


def test_another_truck_that_only_passes_is_not_held_up(scene):
    _truck, rig = _pair(scene)
    VM.move(scene, rig, "tail_lift").position = 100
    other = T._vehicle(scene, "truck", (0, 20), body="tractor")
    assert DR.refused(scene, other) == ""


def test_the_trailer_stands_still_while_it_is_unloaded_and_left(scene):
    a = S.delivers(scene)
    said = animation.bake(scene, a)["warnings"]
    assert not [w for w in said if "stays where it is" in w or "jumps" in w], said
    assert "stops" in S.check_deliver(scene)
    kinds = [(b.kind, round(b.lead_to if b.kind == "LEAD" else 0)) for b in a.blocks]
    assert kinds[-1][0] == "DRIVE" and [k for k, _p in kinds].count("DRIVE") == 2          # one there, one away: nothing in between
