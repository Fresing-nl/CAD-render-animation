"""Task 0985. Compare the motion with the pin geometry, including between frames."""
import math
import random

import pytest

bpy = pytest.importorskip("bpy")
from mathutils import Vector

import test_cylinders as arm
import test_linkages as links
import test_stacked_joints as trolley
from test_cylinders import addon, scene as cylinder_scene  # noqa: F401
from test_linkages import scene as linkage_scene  # noqa: F401
from test_stacked_joints import scene as crane_scene  # noqa: F401

from fresing_render.blender import animation, build, clamps, cylinders, joints, linkages
from fresing_render.blender.steps import cylinder
from fresing_render.core import linkages as K


def narrow_loop():
    a = math.radians(-30.5)
    return K.Linkage(["base", "crank", "coupler", "rocker"],
                     [K.Pin(0, 1, (0, 0)), K.Pin(1, 2, (math.cos(a), math.sin(a))),
                      K.Pin(2, 3, (0.0108174, 0.0404246)), K.Pin(3, 0, (1.01, 0))])


def test_limits_do_not_jump_over_a_gap():
    lk = narrow_loop()
    r = math.dist(lk.pins[1].p, lk.pins[2].p) - math.dist(lk.pins[2].p, lk.pins[3].p)
    half = math.acos((1 + 1.01 ** 2 - r ** 2) / 2.02)
    lo, hi = K.Solver(lk).limits()
    assert hi == pytest.approx(math.radians(30.5) - half, abs=1e-6)
    assert lo == pytest.approx(math.radians(30.5) + half - math.tau, abs=1e-6)


@pytest.mark.parametrize("duration", [2.4, 4.8])
def test_build_sees_the_gap_at_either_speed(linkage_scene, duration):
    sc = linkage_scene
    m = links.four_bar(sc)
    m.setup = linkages._to_json(narrow_loop(), None, 1, "FOURBAR")
    j = linkages.input_joint(sc, m)
    j.use_limits = False
    a, b = links._anim(sc)
    a.fps = "25"
    b.duration, b.joint, b.use_from = duration, j.name, False
    b.from_angle, b.to_angle = 0.0, math.radians(60)
    warnings = animation.bake(sc, a)["warnings"]
    assert any("cannot follow" in w and "cannot meet" in w for w in warnings), warnings
    if duration == 2.4:
        assert any("between frames 31 and 32" in w for w in warnings), warnings


@pytest.mark.parametrize("scale", [2, 0.5, -2])
def test_drive_and_follow_read_the_same_stroke(cylinder_scene, scale):
    sc = cylinder_scene
    j = arm.arm(sc)
    c, _ = arm.make(sc)
    cylinders.set_mode(sc, c, "DRIVE")
    build.model_roots(sc)[0].scale = (scale, abs(scale), abs(scale))
    arm.update()
    cylinders.set_stroke(sc, c, arm.FULL)
    before = joints.get_value(j)
    assert cylinders.stroke_now(sc, c) == pytest.approx(arm.FULL, abs=1e-6)
    cylinders.set_mode(sc, c, "FOLLOW")
    arm.update()
    assert joints.get_value(j) == before
    assert cylinders.stroke_now(sc, c) == pytest.approx(arm.FULL, abs=1e-6)
    assert not cylinders.outside_stroke(c, cylinders.stroke_now(sc, c))


@pytest.mark.parametrize("limit", ["joint", "geometry", "rating"])
def test_step_and_build_say_the_stroke_reached(cylinder_scene, limit):
    sc = cylinder_scene
    j = arm.arm(sc)
    c, _ = arm.make(sc)
    cylinders.set_mode(sc, c, "DRIVE")
    a, b = links._anim(sc, "CYLINDER")
    a.fps = "25"
    b.cylinder, b.use_from, b.from_stroke = c.name, False, 0
    b.to_stroke = 4
    if limit == "joint":
        joints.set_limits(j, -math.radians(3), math.radians(3))
        b.to_stroke = arm.FULL
        expected = ["85.49", "274.25"]
    elif limit == "geometry":
        c.full_stroke = 4
        cylinders.sync_limits(sc, c)
        maximum = math.hypot(1.2, 1.35) + math.hypot(2.1, 0.45) - arm.CLOSED
        expected = [f"{maximum * 1000:.2f}"]
    else:
        expected = ["570"]
    check = cylinder.TIME_LINE.check(sc, b)
    built = " ".join(animation.bake(sc, a)["warnings"])
    for f, want in ((1, expected[0]), (51, expected[-1])):
        sc.frame_set(f)
        reached = (c.frame.matrix_world.translation - c.pin.matrix_world.translation).length - c.closed_length
        if limit == "joint" or f == 51:
            assert reached * 1000 == pytest.approx(float(want), abs=0.01)
    for result in (built, check, " ".join(clamps.for_step(sc, b)), clamps.for_joint(sc, j.name)):
        assert "stroke" in result and all(v in result for v in expected), result
    animation.clear_keys(sc, forget=True)
    assert not clamps.for_step(sc, b)
    b.use_from = True
    b.to_stroke = 0.18
    assert not cylinder.TIME_LINE.check(sc, b)
    assert not animation.bake(sc, a)["warnings"]


@pytest.mark.parametrize("mirror", [1, -1])
def test_unequal_scale_never_moves_the_cad_pose(crane_scene, mirror):
    sc = crane_scene
    root = build.model_roots(sc)[0]
    root.rotation_euler.z = math.radians(30)
    root.scale = (2 * mirror, 1, 0.5)
    trolley.update()
    tr = trolley.ob(sc, "TROLLEY.ASM")
    start = trolley.wheel_point(sc)
    pivot = tr.matrix_world.translation.copy()
    for kind, axis in (("ROTATE", trolley.Z), ("SLIDE", trolley.X), ("SLIDE", trolley.Y)):
        count, parent = len(sc.fresing.joints), tr.parent
        try:
            joints.create(sc, kind, [tr], pivot, axis)
        except RuntimeError as exc:
            assert "scale" in str(exc).lower()
            assert len(sc.fresing.joints) == count and tr.parent == parent
            trolley.update()
            assert trolley.close(trolley.wheel_point(sc), start)
            return
        trolley.update()
        assert trolley.close(trolley.wheel_point(sc), start), (trolley.wheel_point(sc) - start).length


def test_random_loops_crossing_inner_and_outer_tangencies():
    """Both samples fit. At alignment the pin distance is exactly ground +/- crank."""
    rng = random.Random(985)
    for i in range(300):
        crank = rng.uniform(0.35, 1)
        ground = crank + rng.uniform(0.02, 0.3)
        direction = rng.choice((-1, 1))
        outer = i % 2
        a = math.pi * outer - direction * math.radians(rng.uniform(0.25, 0.75))
        b = crank * math.cos(a), crank * math.sin(a)
        d = (ground, 0)
        separation = math.dist(b, d)
        # Set the limiting distance just inside or outside the extreme. Construct
        # the initial common pin by projecting onto the line between centres.
        gap = rng.uniform(0.3e-6, 0.9e-6) * rng.choice((-1, 1))
        if outer:
            r = s = (ground + crank - gap) / 2
        else:
            s = crank
            r = ground + gap
        x = (separation ** 2 + r ** 2 - s ** 2) / (2 * separation)
        h = math.sqrt(r ** 2 - x ** 2)
        u, v = (ground - b[0]) / separation, -b[1] / separation
        c = b[0] + x * u - h * v, b[1] + x * v + h * u
        lk = K.Linkage(["base", "crank", "coupler", "rocker"],
                       [K.Pin(0, 1, (0, 0)), K.Pin(1, 2, b), K.Pin(2, 3, c), K.Pin(3, 0, d)])
        sol = K.Solver(lk)
        if gap > 0:
            with pytest.raises(K.Unreachable):
                sol.solve(direction * K.ROT_STEP)
            assert sol.value == 0
        else:
            poses = sol.solve(direction * K.ROT_STEP)
            assert math.dist(K.place(poses[2], c), d) == pytest.approx(s, abs=1e-8)


def test_random_stacks(crane_scene):
    """Add the two slides in the turned frame, independently of Blender's parenting."""
    rng = random.Random(985)
    sc = crane_scene
    root = build.model_roots(sc)[0]
    tr = trolley.ob(sc, "TROLLEY.ASM")
    for _ in range(300):
        root.rotation_euler.z = rng.uniform(-math.pi, math.pi)
        k = rng.uniform(0.5, 2)
        root.scale = (k * rng.choice((-1, 1)), k, k)
        trolley.update()
        start = trolley.wheel_point(sc)
        pivot = tr.matrix_world.translation.copy()
        for name, kind, axis in (("Turn", "ROTATE", trolley.Z), ("X", "SLIDE", trolley.X), ("Y", "SLIDE", trolley.Y)):
            joints.create(sc, kind, [tr], pivot, axis, name=name)
            trolley.update()
            assert trolley.close(trolley.wheel_point(sc), start)
        angle, dx, dy = [rng.uniform(-1, 1) for _ in range(3)]
        for name, value in zip(("Turn", "X", "Y"), (angle, dx, dy)):
            joints.set_value(trolley.J(sc, name), value)
        trolley.update()
        x, y, z = start - pivot
        x, y = x + dx, y + dy
        co, si = math.cos(angle), math.sin(angle)
        expected = pivot + Vector((co * x - si * y, si * x + co * y, z))
        assert trolley.close(trolley.wheel_point(sc), expected), (trolley.wheel_point(sc) - expected).length
        for name in ("Y", "X", "Turn"):
            joints.remove(sc, trolley.J(sc, name))


def test_track_missed_only_between_samples():
    # The rod reaches the X track at 89.5 and 90.5 degrees but falls 0.01 mm short at 90.
    a = math.radians(89.5)
    b = math.cos(a), math.sin(a)
    c = b[0] + math.sqrt(0.99999 ** 2 - b[1] ** 2), 0
    lk = K.Linkage(["base", "crank", "rod", "slider"],
                   [K.Pin(0, 1, (0, 0)), K.Pin(1, 2, b), K.Pin(2, 3, c)],
                   slides=[K.Slide(3, 0, c, (1, 0))])
    with pytest.raises(K.BetweenSamples):
        K.Solver(lk).solve(math.radians(1))


def test_sliding_input_crosses_a_gap():
    # The moving centre passes 1 mm from the fixed one. These links need more.
    b, d = (-0.004, 0.001), (0, 0)
    c = math.cos(2.3), math.sin(2.3)
    r = math.dist(c, b)
    assert 0.001 < abs(r - 1) < math.dist(b, d)
    lk = K.Linkage(["base", "slider", "rod", "rocker"],
                   [K.Pin(1, 2, b), K.Pin(2, 3, c), K.Pin(3, 0, d)],
                   slides=[K.Slide(1, 0, b, (1, 0))], input=("slide", 0))
    with pytest.raises(K.BetweenSamples):
        K.Solver(lk).solve(0.008)
