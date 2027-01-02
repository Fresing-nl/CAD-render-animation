"""Ground stops and drive checks (0884j)."""

SECS = 109      # until a run has recorded it (task 1022)
import pytest

SPLIT_FROM = "test_vehicle_moves"

pytest.importorskip("bpy")
from test_vehicle_moves import addon, scene, np, bpy, animation, VC, VM, T, S  # noqa: E402,F401
from fresing_render.blender import drive as DR, joints, lead_motions as LM  # noqa: E402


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
