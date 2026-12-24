"""Task 0857b in Blender: a joint that follows by a curve, two joints, or stops at its limits. Where the arrow really
stands (the evaluated scene) is compared with plain sums worked out here; nothing of ``core/follow_curve`` is used for
the expected values except ``exact`` (itself checked against its formulas in test_follow_curve.py).
"""

import math

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, build, joints, states  # noqa: E402
from fresing_render.core import follow_curve as FC  # noqa: E402

TURN = 2.0 * math.pi
MM = 1e-3


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture()
def scene(tmp_path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path)
    root = bpy.data.objects.new("MACHINE", None)
    root[build.PROP_KIND], root[build.PROP_NAME], root[build.PROP_UID] = "assembly", "MACHINE", "root"
    root[build.PROP_ROOT] = True
    sc.collection.objects.link(root)
    return sc


def J(sc, name):
    return joints.find(sc, name)


def make(sc, name, kind, at=0.0, base=None):
    """A box of its own on a joint about / along Z."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([(x, y, z) for x in (0, .1) for y in (0, .1) for z in (0, .1)], [],
                   [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    o = bpy.data.objects.new(name + " part", me)
    o[build.PROP_KIND], o[build.PROP_NAME], o[build.PROP_UID] = "part", name + " part", name
    sc.collection.objects.link(o)
    o.location.x = at
    o.parent = sc.objects["MACHINE"]
    build.set_mat(o, build.PROP_REST_BASIS, o.matrix_basis)
    bpy.context.view_layer.update()
    joints.create(sc, kind, [o], Vector((at, 0, 0)), Vector((0, 0, 1)), name=name, base=base)
    return J(sc, name)


def stands(sc, name) -> float:
    """What the arrow really does, from the evaluated scene (rad, wrapped / m)."""
    bpy.context.view_layer.update()
    j = J(sc, name)
    dg = bpy.context.evaluated_depsgraph_get()
    f, m = (np.array(x.evaluated_get(dg).matrix_world) for x in (j.frame, j.motion))
    loc = np.linalg.inv(f) @ m
    return math.atan2(loc[1, 0], loc[0, 0]) if j.kind == "ROTATE" else float(loc[2, 3])


def check(sc, name, want, tol=3e-6):
    got, said = stands(sc, name), joints.get_value(J(sc, name))
    turned = J(sc, name).kind == "ROTATE"
    off = math.remainder(got - want, TURN) if turned else got - want
    assert abs(off) < tol, (name, got, want)
    assert abs(said - want) < tol, (name, "the panel says", said, want)


CAM = [(0, 0), (90, 20), (180, 20), (270, 0), (360, 0)]


def test_a_cam_repeats_over_ten_turns_both_ways(scene):
    make(scene, "Shaft", "ROTATE")
    make(scene, "Valve", "SLIDE", 1.0)
    joints.set_motor(scene, J(scene, "Shaft"), True)
    joints.set_follows(scene, J(scene, "Valve"), "Shaft")
    joints.set_curve(scene, J(scene, "Valve"), CAM, True)
    assert joints.couplings_simple(scene)
    for deg in list(np.random.default_rng(1).uniform(-3600, 3600, 60)) + [0, 45, 90, 720, -720, 765]:
        joints.set_value(J(scene, "Shaft"), math.radians(deg))
        check(scene, "Valve", float(FC.exact(CAM, deg, True)) * MM)
    joints.set_value(J(scene, "Shaft"), 2 * TURN)          # study 0808: two turns read -1.4 mm instead of 0
    assert abs(stands(scene, "Valve")) < 1e-6
    joints.set_curve(scene, J(scene, "Valve"), CAM, False)      # once: it stays at its last place
    joints.set_value(J(scene, "Shaft"), math.radians(500))
    check(scene, "Valve", 0.0)


def test_geneva_goes_on_and_on(scene):
    make(scene, "Pin", "ROTATE")
    make(scene, "Slots", "ROTATE", 1.0)
    joints.set_motor(scene, J(scene, "Pin"), True)
    joints.set_follows(scene, J(scene, "Slots"), "Pin")
    joints.set_curve(scene, J(scene, "Slots"), FC.shape("GENEVA", slots=6), True)
    for n in (-3, -1, 0, 1, 7):
        joints.set_value(J(scene, "Pin"), math.radians(360 * n + 200))
        check(scene, "Slots", math.radians(60 * (n + 1)))
        joints.set_value(J(scene, "Pin"), math.radians(360 * n + 60))      # the middle of the step
        check(scene, "Slots", math.radians(60 * n + 30), 1e-4)


def test_two_leaders_and_everything_behind_them(scene):
    """A planetary gear: planet carrier = sun x a + ring x b; a slide behind it by a curve that also has a leader."""
    for i, n in enumerate(("Sun", "Ring", "Carrier")):
        make(scene, n, "ROTATE", i)
    make(scene, "Slide", "SLIDE", 4.0)
    make(scene, "Lift", "SLIDE", 5.0)
    joints.set_motor(scene, J(scene, "Sun"), True)
    joints.set_follows(scene, J(scene, "Carrier"), "Sun", ratio=0.25)
    joints.set_second(scene, J(scene, "Carrier"), "Ring", 0.75)
    joints.set_follows(scene, J(scene, "Slide"), "Carrier")
    joints.set_curve(scene, J(scene, "Slide"), CAM, True)
    joints.set_second(scene, J(scene, "Slide"), "Lift", -0.5)
    assert {t.name for t in joints.tops(scene, J(scene, "Slide"))} == {"Sun", "Ring", "Lift"}
    rng = np.random.default_rng(2)
    for _ in range(40):
        a, b, c = rng.uniform(-3000, 3000), rng.uniform(-170, 170), rng.uniform(-0.5, 0.5)
        joints.set_value(J(scene, "Sun"), math.radians(a))
        joints.set_value(J(scene, "Ring"), math.radians(b))
        joints.set_value(J(scene, "Lift"), c)
        x = 0.25 * a + 0.75 * b
        check(scene, "Carrier", math.radians(x), 1e-5)
        check(scene, "Slide", float(FC.exact(CAM, x, True)) * MM - 0.5 * c)
    assert joints.couplings_simple(scene)
    # muted for the CAD pose, both channels, and back
    with joints.cad_pose(scene):
        assert abs(stands(scene, "Slide")) < 1e-9
    check(scene, "Slide", float(FC.exact(CAM, x, True)) * MM - 0.5 * c)


def test_stops_at_its_limit(scene):
    make(scene, "Lead", "ROTATE")
    j = make(scene, "Latch", "ROTATE", 1.0)
    joints.set_follows(scene, j, "Lead", ratio=1.0)
    make(scene, "Next", "ROTATE", 2.0)
    joints.set_follows(scene, J(scene, "Next"), "Latch", ratio=2.0)
    j = J(scene, "Latch")
    j.rot_min, j.rot_max, j.use_limits = math.radians(-10), math.radians(30), True
    joints.set_value(J(scene, "Lead"), math.radians(80))
    check(scene, "Latch", math.radians(80))                      # as before: it goes on, the panel warns
    j.hold_at_limits = True
    check(scene, "Latch", math.radians(30))
    check(scene, "Next", math.radians(60))
    assert not joints.outside_limits(j, joints.get_value(j))
    j.rot_max = math.radians(45)                                 # other limits: at once
    check(scene, "Latch", math.radians(45))
    joints.set_value(J(scene, "Lead"), math.radians(-50))
    check(scene, "Latch", math.radians(-10))
    joints.set_value(J(scene, "Lead"), math.radians(12.5))
    check(scene, "Latch", math.radians(12.5))
    j.use_limits = False
    joints.set_value(J(scene, "Lead"), math.radians(80))
    check(scene, "Latch", math.radians(80))
    j.use_limits = True
    j.hold_at_limits = False
    check(scene, "Latch", math.radians(80))


def test_circles_are_refused_in_words(scene):
    for i, n in enumerate("ABCD"):
        make(scene, n, "ROTATE", i)
    joints.set_follows(scene, J(scene, "B"), "A")
    joints.set_follows(scene, J(scene, "C"), "D")
    joints.set_second(scene, J(scene, "C"), "B")
    with pytest.raises(RuntimeError, match=r"'C' already follows 'A' \(through 'B'\)"):
        joints.set_follows(scene, J(scene, "A"), "C")
    with pytest.raises(RuntimeError, match="already follows 'D'"):
        joints.set_follows(scene, J(scene, "D"), "C")
    joints.set_follows(scene, J(scene, "A"), "D")
    with pytest.raises(RuntimeError, match="cannot follow each other"):
        joints.set_second(scene, J(scene, "A"), "C")
    with pytest.raises(RuntimeError, match="follows 'D' already"):
        joints.set_second(scene, J(scene, "A"), "D")
    with pytest.raises(RuntimeError, match="cannot follow itself"):
        joints.set_second(scene, J(scene, "A"), "A")
    with pytest.raises(RuntimeError, match="moves by itself"):
        joints.set_curve(scene, J(scene, "D"), CAM)


def test_what_is_too_much_is_said_and_nothing_changes(scene):
    for i, n in enumerate("ABC"):
        make(scene, n, "ROTATE", i)
    j = make(scene, "S", "SLIDE", 4.0)
    joints.set_follows(scene, j, "A")
    joints.set_curve(scene, J(scene, "S"), CAM, True)
    joints.set_second(scene, J(scene, "S"), "B", 10.0)
    j = J(scene, "S")
    j.slide_min, j.slide_max, j.use_limits = 0.0, 0.01, True
    with pytest.raises(RuntimeError, match="too much at once"):
        joints.set_hold(scene, j, True)
    assert not j.hold_at_limits
    j.hold_at_limits = True                                      # the tick in the panel: refused, said, off again
    assert not j.hold_at_limits and "too much" in j["_follow_error"]
    joints.set_value(J(scene, "A"), math.radians(90))
    joints.set_value(J(scene, "B"), math.radians(180))
    check(scene, "S", 0.025)


def test_leader_renamed_removed_and_type_changed(scene):
    for i, n in enumerate("AB"):
        make(scene, n, "ROTATE", i)
    make(scene, "S", "SLIDE", 4.0)
    joints.set_follows(scene, J(scene, "S"), "A")
    joints.set_curve(scene, J(scene, "S"), CAM, True)
    joints.set_second(scene, J(scene, "S"), "B", 10.0)
    joints.set_value(J(scene, "A"), math.radians(45))
    joints.set_value(J(scene, "B"), math.radians(90))
    J(scene, "B").name = "Bee"
    assert J(scene, "S").follows2 == "Bee"
    check(scene, "S", 0.0125)
    assert joints.remove(scene, J(scene, "Bee")) == []           # only the second goes: S stays put and follows A
    assert J(scene, "S").follows2 == "" and J(scene, "S").follows == "A"
    check(scene, "S", 0.0125)
    joints.set_value(J(scene, "A"), math.radians(90))
    check(scene, "S", 0.0225)
    joints.set_kind(scene, J(scene, "A"), "SLIDE")               # degrees became mm: the points mean nothing now
    assert not len(J(scene, "S").curve)
    assert joints.remove(scene, J(scene, "A")) == ["S"]
    assert not J(scene, "S").follows


def test_specs_carry_it(scene):
    """What a model update, a copy and Use this set-up on… hand over."""
    for i, n in enumerate("AB"):
        make(scene, n, "ROTATE", i)
    make(scene, "S", "SLIDE", 4.0)
    joints.set_follows(scene, J(scene, "S"), "A")
    joints.set_curve(scene, J(scene, "S"), CAM, True)
    joints.set_second(scene, J(scene, "S"), "B", 10.0)
    joints.set_follows(scene, J(scene, "B"), "A", ratio=3.0)
    J(scene, "B").use_limits = True
    joints.set_hold(scene, J(scene, "B"), True)
    before = {n: joints.more_of(J(scene, n)) for n in "ABS"}
    joints.set_value(J(scene, "A"), math.radians(100))
    v = joints.get_value(J(scene, "S"))
    by = {o[build.PROP_UID]: o for o in scene.objects if o.get(build.PROP_UID)}
    specs = joints.dissolve_all(scene)
    assert "more" not in next(sp for sp in specs if sp["name"] == "A")
    assert joints.rebuild_from_specs(scene, specs, by) == []
    assert {n: joints.more_of(J(scene, n)) for n in "ABS"} == before
    check(scene, "S", v)


def test_poses_and_a_built_motor(scene):
    make(scene, "Shaft", "ROTATE")
    make(scene, "Arm", "ROTATE", 1.0)
    make(scene, "Valve", "SLIDE", 2.0)
    joints.set_motor(scene, J(scene, "Shaft"), True)
    joints.set_follows(scene, J(scene, "Valve"), "Shaft")
    joints.set_curve(scene, J(scene, "Valve"), CAM, True)
    joints.set_second(scene, J(scene, "Valve"), "Arm", 36.0)
    joints.set_value(J(scene, "Shaft"), math.radians(45))
    joints.set_value(J(scene, "Arm"), math.radians(20))
    want = 0.010 + 0.002
    check(scene, "Valve", want)
    states.save_pose(scene, "P")
    joints.set_value(J(scene, "Shaft"), 0.0)
    check(scene, "Valve", 0.002)
    assert states.apply_pose(scene, "P")
    check(scene, "Valve", want)
    joints.set_value(J(scene, "Shaft"), 0.0)
    a = scene.fresing.animations.add()
    a.name = "Run"
    b = a.blocks.add()
    b.kind, b.joint, b.start, b.duration = "MOTOR", "Shaft", 0.0, 4.0
    b.speed_rpm = 60.0
    c = a.blocks.add()
    c.kind, c.joint, c.start, c.duration = "JOINT", "Arm", 1.0, 2.0
    c.to_angle = math.radians(60)
    animation.bake(scene, a)
    worst = 0.0
    for f in range(1, scene.frame_end + 1, 3):
        scene.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        s, m = (float(J(scene, n).motion.evaluated_get(dg)["fr_value"]) for n in ("Shaft", "Arm"))
        got = J(scene, "Valve").motion.evaluated_get(dg)
        z = (got.parent.matrix_world.inverted() @ got.matrix_world).translation.z
        worst = max(worst, abs(z - (float(FC.exact(CAM, math.degrees(s), True)) + 36.0 * m / TURN) * MM))
    assert worst < 3e-6, worst
    assert scene.frame_end > 90
    animation.clear_keys(scene)
    check(scene, "Valve", 0.002)


def test_a_refused_number_goes_back_also_after_a_rename(scene):
    """A ratio typed on the gear that the valve behind it cannot take: the last one that worked comes back, with words."""
    for i, (n, k) in enumerate((("Shaft", "ROTATE"), ("Wheel", "ROTATE"), ("Gear", "ROTATE"), ("Valve", "SLIDE"))):
        make(scene, n, k, i)
    joints.set_motor(scene, J(scene, "Shaft"), True)
    joints.set_follows(scene, J(scene, "Wheel"), "Shaft")
    joints.set_curve(scene, J(scene, "Wheel"), FC.shape("GENEVA", 1.0), True)
    joints.set_follows(scene, J(scene, "Gear"), "Wheel", ratio=1.0)
    joints.set_follows(scene, J(scene, "Valve"), "Gear")
    joints.set_curve(scene, J(scene, "Valve"), FC.shape("VALVE", 8.0), True)
    J(scene, "Wheel").name = "Star"
    J(scene, "Gear").couple_ratio = 0.7311
    j = J(scene, "Gear")
    assert j.couple_ratio == 1.0 and "'Valve' follows 'Gear'" in j["_follow_error"]
    j.couple_ratio = 2.0
    assert J(scene, "Gear").couple_ratio == 2.0 and not J(scene, "Gear")["_follow_error"]
