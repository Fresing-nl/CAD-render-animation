"""Ready sequences and their followers (0884j)."""

SECS = 153      # until a run has recorded it (task 1022)
import math
import pytest

SPLIT_FROM = "test_vehicle_moves"

pytest.importorskip("bpy")
from test_vehicle_moves import addon, scene, np, bpy, animation, VC, VM, VR, VS, T, S, places, apart  # noqa: E402,F401
from fresing_render.blender import drive as DR, joints  # noqa: E402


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
