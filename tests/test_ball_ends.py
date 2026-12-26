"""Task 0857a: cylinders with ball ends and rods of one part on the test model (tools/make_test_ball_ends.py): a platform
that tilts two ways on three cylinders (one telescopic), and a steering linkage with a drag link and a tie rod.

Every distance is measured between the balls of the parts themselves (fitted from their own points), never between the
app's markers."""

import math
import os
import random

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import (animation, ball_pick, build, copy, cylinders, joints, ops_cylinders,  # noqa: E402
                                    review_motions, same_setup)
from fresing_render.core import ball_ends as B  # noqa: E402

DATA = os.path.join(os.path.dirname(__file__), "data")
MODEL_A, MODEL_B = (os.path.join(DATA, f"test_ball_ends_{r}.step") for r in "ab")
ON = 0.002                    # mm: the balls stay in each other (32-bit places: ~0.0013 at worst, 0 as imported)
RODS = ("Drag link", "Tie rod")


@pytest.fixture(scope="module")
def made(tmp_path_factory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    sc = bpy.context.scene
    assert bpy.ops.fresing.import_step(filepath=MODEL_A, quality="normal") == {"FINISHED"}
    ball_pick.set_up_test_model(sc)
    path = str(tmp_path_factory.mktemp("balls") / "balls.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    yield path
    fresing_render.unregister()


@pytest.fixture()
def scene(made):
    bpy.ops.wm.open_mainfile(filepath=made)
    update()
    return bpy.context.scene


def update():
    bpy.context.view_layer.update()
    bpy.context.view_layer.update()


def N(sc, name):
    return ball_pick._named(sc, name)


def pose(sc, **deg):
    for name, a in deg.items():
        joints.set_value(joints.find(sc, name.replace("_", " ")), math.radians(a), use_limits=False)
    update()


def errors(sc):
    return ball_pick.test_errors(sc)


# ------------------------------------------------------------------------------------------------------ the motion

def test_both_balls_stay_on_every_pose(scene):
    rnd = random.Random(7)
    worst = {}
    for _ in range(40):
        pose(scene, Tilt_sideways=rnd.uniform(-14, 14), Tilt_forward=rnd.uniform(-14, 14), Steer=rnd.uniform(-25, 25))
        for k, v in errors(scene).items():
            worst[k] = max(worst.get(k, 0.0), v)
    assert len(worst) == 5 and max(worst.values()) < ON, worst


def test_on_pins_the_same_cylinder_misses(scene):
    """What the task is for: the same platform on today's pins points beside its other end (study 0808: up to 2.9
    degrees on its gangway)."""
    c = cylinders.find(scene, "Cylinder 1")
    a, b = (Vector(e.matrix_world.translation) for e in (c.frame, c.pin))
    parts = cylinders.barrel_objs(c), cylinders.rod_objs(c)
    cylinders.remove(scene, c)
    up = Vector((1, 0, 0))
    c, _n = cylinders.create(scene, *parts, (a, up, N(scene, "BASE")), (b, up, N(scene, "PLATFORM")), name="On pins")
    assert c.ends == "PINS" and not c.one_part
    pose(scene, Tilt_sideways=12, Tilt_forward=12)
    d = c.pin.matrix_world.translation - c.barrel_empty.matrix_world.translation
    off = c.barrel_empty.matrix_world.to_3x3().col[0].angle(d)
    assert math.degrees(off) > 0.3


def test_it_does_not_spin_about_its_own_line(scene):
    """The turn from how it was drawn is the shortest one: its axis is square to the cylinder's drawn line, so nothing of
    it is a spin; and going round and back it stands as before (no drift)."""
    c = cylinders.find(scene, "Cylinder 1")
    rest = (c.frame.matrix_world.inverted() @ c.barrel_empty.matrix_world).to_3x3()
    for k in range(24):
        t = 2 * math.pi * k / 24
        pose(scene, Tilt_sideways=12 * math.cos(t), Tilt_forward=12 * math.sin(t))
        q = (c.frame.matrix_world.inverted() @ c.barrel_empty.matrix_world).to_quaternion()
        assert abs(q.x) < 2e-6                                     # x = the cylinder's own line in its frame
    pose(scene, Tilt_sideways=0, Tilt_forward=0)
    now = (c.frame.matrix_world.inverted() @ c.barrel_empty.matrix_world).to_3x3()
    assert max(abs(rest[i][k] - now[i][k]) for i in range(3) for k in range(3)) < 1e-6


def test_the_telescopic_stage_goes_half_way(scene):
    c = cylinders.find(scene, "Cylinder 3")
    L0 = cylinders.length_cad(c)
    pose(scene, Tilt_sideways=10)
    gone = cylinders.length_now(c) - L0
    assert abs(gone) > 0.05
    stage = (c.barrel_empty.matrix_world.inverted() @ c.stage_empties[0].obj.matrix_world).translation
    assert stage.x == pytest.approx(gone / 2, abs=2e-6) and abs(stage.y) + abs(stage.z) < 1e-6


def test_a_rod_keeps_its_own_length_and_carries_its_nut(scene):
    c = cylinders.find(scene, "Drag link")
    assert c.one_part and not cylinders.rod_objs(c)
    assert [o.get(build.PROP_NAME) for o in cylinders.barrel_objs(c)] == ["DRAG LINK.ASM"]      # with the lock nut
    nut, rod = N(scene, "LOCK NUT"), N(scene, "DRAG LINK")
    was = rod.matrix_world.inverted() @ nut.matrix_world
    pose(scene, Steer=20)
    now = rod.matrix_world.inverted() @ nut.matrix_world
    assert (was.translation - now.translation).length < 1e-6
    assert cylinders.reach_problem(c, cylinders.stroke_now(scene, c)) == ""


def test_the_platform_may_ride_on_a_ship(scene):
    """The whole machine moved and turned, also upside down: the balls stay (32-bit places at 40 m: 0.004 mm)."""
    root = build.model_roots(scene)[0]
    pose(scene, Tilt_sideways=9, Tilt_forward=-7, Steer=12)
    for M in (Matrix.Rotation(math.radians(180), 4, "X"), Matrix.Translation((40, 12, 6)) @ Matrix.Rotation(0.4, 4, "Y"),
              Matrix.Rotation(math.radians(90), 4, "Y")):
        root.matrix_world = M
        update()
        assert max(errors(scene).values()) < 0.01, M


def test_nothing_runs_while_playing(scene):
    """Native constraints and simple drivers only: a file with scripts off plays the same."""
    for c in scene.fresing.cylinders:
        assert [k.type for k in c.barrel_empty.constraints] == ["DAMPED_TRACK"] * 2
        assert [k.type for k in c.rod_empty.constraints] == ["COPY_LOCATION"]
        for r in c.stage_empties:
            assert all(fc.driver.is_simple_expression for fc in r.obj.animation_data.drivers)


# ------------------------------------------------------------------------------------------------- too long, too short

def test_too_long_and_too_short_are_said(made):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    assert bpy.ops.fresing.import_step(filepath=MODEL_A, quality="draft") == {"FINISHED"}
    ball_pick.set_up_test_model(sc, exact=False)                  # the knuckles one to one: no rod keeps its length
    pose(sc, Steer=20)
    c = cylinders.find(sc, "Tie rod")
    true = (c.pin.matrix_world.translation - c.frame.matrix_world.translation).length - 0.9
    assert abs(true) > 0.001
    text = cylinders.reach_problem(c, cylinders.stroke_now(sc, c))
    assert "'Tie rod'" in text and f"{abs(true) * 1000:.1f} mm too {'short' if true > 0 else 'long'}" in text
    assert cylinders.outside_stroke(c, cylinders.stroke_now(sc, c))
    # a cylinder past its stroke
    c = cylinders.find(sc, "Cylinder 1")
    c.full_stroke = 0.2
    pose(sc, Tilt_sideways=-14)
    over = cylinders.length_now(c) - c.closed_length - 0.2
    got = cylinders.reach_problem(c, cylinders.stroke_now(sc, c))
    if over < 0:
        pose(sc, Tilt_sideways=14)
        over = cylinders.length_now(c) - c.closed_length - 0.2
        got = cylinders.reach_problem(c, cylinders.stroke_now(sc, c))
    assert over > 0 and "'Cylinder 1'" in got and B.mm(over) in got


def _film(sc, joint, to, seconds=2.0):
    a = sc.fresing.animations.add()
    a.name = "Film"
    sc.fresing.animations_index = len(sc.fresing.animations) - 1
    b = a.blocks.add()
    b.kind, b.joint, b.start, b.duration, b.use_from, b.to_angle = "JOINT", joint, 0.0, seconds, True, math.radians(to)
    return a


def test_build_says_where_in_the_film_a_rod_does_not_fit(scene):
    a = _film(scene, "Steer", 24)
    info = animation.bake(scene, a)
    assert not [w for w in info["warnings"] if "too short" in w or "too long" in w], info["warnings"]
    here = scene.frame_current
    for f in range(1, info["frames"] + 1, 4):
        scene.frame_set(f)
        assert max(errors(scene).values()) < ON
    scene.frame_set(here)
    animation.clear_keys(scene)
    joints.set_follows(scene, joints.find(scene, "Knuckle right"), "Knuckle left")      # one to one
    info = animation.bake(scene, a)
    said = [w for w in info["warnings"] if "'Tie rod'" in w]
    assert len(said) == 1 and "mm too" in said[0] and "at frame" in said[0]


def test_review_looks_at_the_rod(scene):
    j = joints.find(scene, "Steer")
    c = cylinders.find(scene, "Tie rod")
    got = review_motions._cylinder_checks(scene, c, True, review_motions.Geo(scene))
    assert [x["level"] for x in got] == ["fine"], got
    joints.set_follows(scene, joints.find(scene, "Knuckle right"), "Knuckle left")
    review_motions._SWEEPS.clear()
    got = review_motions._cylinder_checks(scene, cylinders.find(scene, "Tie rod"), True, review_motions.Geo(scene))
    assert got[0]["level"] != "fine" and "'Tie rod'" in got[0]["says"] and "'Steer'" in got[0]["says"]
    assert j is not None


# ------------------------------------------------------------------------------------------------- what a click means

def _polygon(ob, want):
    """A triangle of ``ob`` whose middle ``want`` accepts, and that middle (world)."""
    for p in ob.data.polygons:
        q = ob.matrix_world @ p.center
        if want(q):
            return p.index, q
    raise AssertionError("no such face")


def click(sc, name, want):
    ob = N(sc, name)
    k, q = _polygon(ob, want)
    return ops_cylinders.click_end((ob, k, q, ob.matrix_world.to_3x3() @ ob.data.polygons[k].normal))


def test_a_click_on_a_ball_a_socket_and_a_pin(scene):
    c = np.array((2.64, 0.65, 0.32))
    ball = click(scene, "TIE ROD", lambda q: abs((q - Vector(c)).length - 0.022) < 2e-4)
    seat = click(scene, "KNUCKLE.R", lambda q: abs((q - Vector(c)).length - 0.022) < 2e-4)
    pin = click(scene, "KINGPIN.R", lambda q: abs(math.hypot(q.x - 2.4, q.y - 0.7) - 0.03) < 3e-4 and q.z > 0.2)
    flat = click(scene, "BASE", lambda q: abs(q.z) < 1e-6)
    assert [x["kind"] for x in (ball, seat, pin, flat)] == ["BALL", "BALL", "PIN", "PIN"]
    for x, name in ((ball, "TIE ROD"), (seat, "KNUCKLE.R")):
        p = joints._world_axis(N(scene, name), x["BALLS"]).translation
        assert (p - Vector(c)).length < 2e-6 and "Ø44.0 mm" in x["words"]
    assert ops_cylinders.ends_of(ball, seat) == "BALLS" and ops_cylinders.ends_of(pin, flat) == "PINS"
    assert ops_cylinders.ends_of(ball, pin) == ""                                              # it asks


def test_a_pins_middle_is_half_way_along_it(scene):
    pin = click(scene, "KINGPIN.R", lambda q: abs(math.hypot(q.x - 2.4, q.y - 0.7) - 0.03) < 3e-4 and q.z > 0.2)
    p = joints._world_axis(N(scene, "KINGPIN.R"), pin["BALLS"]).translation
    assert abs(p.x - 2.4) < 1e-6 and abs(p.y - 0.7) < 1e-6 and 0.3 < p.z < 0.4      # Ø60 from z 150 to 540


class _Op:
    def report(self, level, text):
        self.said = (level, text)


def test_the_question_makes_nothing_until_it_is_answered(scene):
    s = scene.fresing
    c = cylinders.find(scene, "Cylinder 1")
    parts = cylinders.barrel_objs(c), cylinders.rod_objs(c)
    cylinders.remove(scene, c)
    for coll, objs in zip((s.cyl_pick_barrel, s.cyl_pick_rod), parts):
        coll.clear()
        for o in objs:
            coll.add().obj = o
    n = len(s.cylinders)
    low = Vector((0.8 * math.cos(math.radians(30)), 0.4, 0.15))
    seat = click(scene, "BASE", lambda q: abs((q - low).length - 0.045) < 3e-4)
    rod = click(scene, "CYL.1.ROD", lambda q: q.z > 0.9 and abs((q - low).normalized().dot((Vector((0.56 * math.cos(
        math.radians(30)), 0.28, 1.23)) - low).normalized()) - 1) < 1e-2)
    ops_cylinders._ASKED.clear()
    assert not bpy.ops.fresing.cylinder_ends.poll()
    ops_cylinders._ASKED.update({"first": seat, "second": seat})
    with pytest.raises(RuntimeError):                                  # both ends at one place: said, nothing made
        bpy.ops.fresing.cylinder_ends(ends="BALLS")
    assert len(s.cylinders) == n and "same place" in s.last_message
    top = click(scene, "CYL.1.ROD", lambda q: abs((q - Vector((0.56 * math.cos(math.radians(30)), 0.28, 1.23))).length
                                                  - 0.045) < 3e-4)
    ops_cylinders._ASKED.update({"first": seat, "second": top})
    assert bpy.ops.fresing.cylinder_ends(ends="BALLS") == {"FINISHED"}
    c = s.cylinders[-1]
    assert len(s.cylinders) == n + 1 and c.ends == "BALLS"
    assert c.pin.parent.get(build.PROP_NAME) == "PLATFORM"             # clicked on the rod's own ball: found by its socket
    pose(scene, Tilt_forward=11, Tilt_sideways=6)
    assert errors(scene)[c.name] < ON and rod["kind"] in ("PIN", "BALL")


def test_the_rods_ends_are_found_by_themselves(scene):
    for name, on in (("DRAG LINK", {"PITMAN", "KNUCKLE.L"}), ("TIE ROD", {"KNUCKLE.L", "KNUCKLE.R"})):
        cylinders.remove(scene, cylinders.find(scene, name.capitalize()))
        objs, ends = ball_pick.rod_ends(scene, N(scene, name))
        assert objs is not None, ends
        assert [o.get(build.PROP_NAME) for o in objs] == [f"{name}.ASM"]                    # with its nut, all of it
        assert {o.get(build.PROP_NAME) for _c, _r, o in ends} == on
    got, why = ball_pick.rod_ends(scene, N(scene, "KINGPIN.L"))
    assert got is None and "KINGPIN.L" in why


def test_ends_again_keeps_a_rod_a_rod(scene):
    c = cylinders.find(scene, "Tie rod")
    scene.fresing.cylinders_index = scene.fresing.cylinders.find("Tie rod")
    idx = scene.fresing.cylinders_index
    pose(scene, Steer=15)
    pts = [Vector(e.matrix_world.translation) for e in (c.frame, c.pin)]
    job = {"cylinder": "Tie rod"}
    for key, name, p in zip(("first", "second"), ("KNUCKLE.L", "TIE ROD"), pts):
        job[key] = click(scene, name, lambda q, p=p: abs((q - p).length - 0.022) < 3e-4)
    assert ops_cylinders.make_ends(bpy.context, _Op(), job, "BALLS") == {"FINISHED"}, scene.fresing.last_message
    c = cylinders.find(scene, "Tie rod")
    assert c.one_part and c.ends == "BALLS" and scene.fresing.cylinders_index == idx
    assert cylinders.length_cad(c) == pytest.approx(0.9, abs=2e-6)
    pose(scene, Steer=-20)
    assert errors(scene)["Tie rod"] < ON


# ------------------------------------------------------------------------------------------------------- refusals

def test_refusals_leave_everything_as_it_was(scene):
    c = cylinders.find(scene, "Cylinder 2")
    n = len(scene.fresing.cylinders)
    with pytest.raises(RuntimeError, match="already part of cylinder"):
        cylinders.create_rod(scene, cylinders.barrel_objs(c), (Vector((0, 0, 0)), None), (Vector((1, 0, 0)), None))
    cylinders.remove(scene, cylinders.find(scene, "Tie rod"))
    rod = [N(scene, "TIE ROD.ASM")]
    p = Vector((2.64, 0.65, 0.32))
    with pytest.raises(RuntimeError, match="same place"):
        cylinders.create_rod(scene, rod, (p, N(scene, "KNUCKLE.R")), (p, N(scene, "KNUCKLE.R")))
    with pytest.raises(RuntimeError, match="Could not tell which part"):
        cylinders.create_rod(scene, rod, (p, N(scene, "KNUCKLE.R")), (Vector((9, 9, 9)), None))
    assert len(scene.fresing.cylinders) == n - 1
    got = cylinders.find(scene, "Drag link")
    with pytest.raises(RuntimeError, match="only follows"):
        cylinders.set_mode(scene, got, "DRIVE")


def test_a_circle_is_refused(scene):
    """The tie rod on the drag link, whose own end is moved onto the tie rod: neither could come first."""
    drag, tie = cylinders.find(scene, "Drag link"), cylinders.find(scene, "Tie rod")
    cylinders.rebuild(scene, tie, barrel_carrier=N(scene, "DRAG LINK"))
    drag = cylinders.find(scene, "Drag link")
    with pytest.raises(RuntimeError, match="A circle"):
        cylinders.rebuild(scene, drag, rod_carrier=N(scene, "TIE ROD"))
    assert all(cylinders.is_valid(c) for c in scene.fresing.cylinders) and len(scene.fresing.cylinders) == 5


# -------------------------------------------------------------------------------- drive mode, save, copy, new revision

def _one_tilt(sc):
    """The platform tilts one way only: then one cylinder can drive it (its balls lie beside the hinge's plane)."""
    for name in ("Tilt forward",):
        joints.remove(sc, joints.find(sc, name))
    j = joints.find(sc, "Tilt sideways")
    joints.remove(sc, j)
    joints.create(sc, "ROTATE", [N(sc, "PLATFORM.ASM")], Vector((0, 0, 1.2)), Vector((1, 0, 0)), name="Tilt")
    return joints.find(sc, "Tilt")


def test_a_ball_cylinder_drives_a_tilt(scene):
    c = cylinders.find(scene, "Cylinder 1")
    j, why = cylinders.arm_joint(scene, c)
    assert j is None and why                                        # two tilts: one cylinder cannot decide both
    _one_tilt(scene)
    c = cylinders.find(scene, "Cylinder 1")
    cylinders.set_mode(scene, c, "DRIVE")
    for stroke in (0.12, 0.2, 0.27):
        assert cylinders.set_stroke(scene, c, stroke) == pytest.approx(stroke, abs=1e-6)
        update()
        assert cylinders.length_now(c) - c.closed_length == pytest.approx(stroke, abs=5e-6)
        assert errors(scene)["Cylinder 1"] < ON


def test_saved_and_opened_again(scene, tmp_path):
    path = str(tmp_path / "again.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    assert [(c.ends, c.one_part) for c in sc.fresing.cylinders] == [("BALLS", False)] * 3 + [("BALLS", True)] * 2
    pose(sc, Tilt_sideways=8, Steer=-15)
    assert max(errors(sc).values()) < ON


def test_model_update_moves_the_ends_to_the_new_balls(scene):
    root = build.model_roots(scene)[0]
    assert bpy.ops.fresing.import_step(filepath=MODEL_B, quality="normal", update_root=root.name) == {"FINISHED"}
    update()
    sc = bpy.context.scene
    assert len(sc.fresing.cylinders) == 5
    notes = [n.text for n in sc.fresing.report_notes]
    moved = [t for t in notes if "its ball in 'PLATFORM' moved 30.0 mm" in t]
    assert len(moved) == 3 and not [t for t in notes if "Tie rod" in t or "Drag link" in t], notes
    pose(sc, Tilt_sideways=10, Tilt_forward=-8, Steer=18)
    assert max(errors(sc).values()) < ON, errors(sc)


def test_a_copy_brings_its_balls_and_rods(scene):
    tops = [build.model_roots(scene)[0]]
    p = copy.plan(scene, tops)
    names = p["copies"][0]["_cylinders"]
    assert len(names) == 5
    copy.paste(scene, tops)
    update()
    cs = list(scene.fresing.cylinders)
    assert len(cs) == 10 and sum(c.one_part for c in cs) == 4 and all(c.ends == "BALLS" for c in cs)
    assert max(errors(scene).values()) < 0.01


def test_removing_one_puts_its_parts_back(scene):
    rod = N(scene, "TIE ROD")
    cad = rod.matrix_world.copy()
    pose(scene, Steer=20)
    cylinders.remove(scene, cylinders.find(scene, "Tie rod"))
    pose(scene, Steer=0)
    assert (rod.matrix_world.translation - cad.translation).length < 1e-6
    assert N(scene, "TIE ROD.ASM").parent.get(build.PROP_NAME) == "TEST.BALL ENDS"


# ------------------------------------------------------------------------------------- the same set-up on other copies

def test_use_this_set_up_on_other_units(made, tmp_path):
    from fresing_render.demo_model import geom as G
    unit = G.Asm("UNIT.ASM")
    a, b = np.array((0.0, 0, 60)), np.array((300.0, 80, 200))
    for name, p in (("FOOT", a), ("LEVER", b)):
        body = G.cut(G.box(p[0] - 40, p[1] - 40, p[2] - 40, 80, 80, 45), G.sphere(20, p))
        unit.add(G.Part(name, body, (0.4, 0.4, 0.4)))
    d = b - a
    unit.add(G.Part("ROD", G.fuse(G.xform(G.sphere(20), G.on_axis(a, d)), G.xform(G.sphere(20), G.on_axis(b, -d)),
                                  G.rod(a, b, 9)), (0.8, 0.8, 0.8)))
    root = G.Asm("UNITS")
    for k, deg in enumerate((0, 90, 37)):
        root.add(unit, G.T(1000 * k) @ G.Rot((0, 0, 1), deg), instance=f"UNIT {k + 1}")
    path = str(tmp_path / "units.step")
    G.write_step(root, path)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    assert bpy.ops.fresing.import_step(filepath=path, quality="normal") == {"FINISHED"}
    top = next(o for o in sc.objects if o.get(build.PROP_INSTANCE) == "UNIT 1")
    kids = {o.get(build.PROP_NAME): o for o in top.children_recursive}
    joints.create(sc, "SLIDE", [kids["LEVER"]], Vector((0.3, 0.08, 0.2)), Vector((0, 1, 0)), name="Lever")
    objs, ends = ball_pick.rod_ends(sc, kids["ROD"])
    cylinders.create_rod(sc, objs, *[(c, on) for c, _r, on in ends])
    found = same_setup.find(sc, top)
    r = same_setup.apply(sc, top, [d["name"] for d in found["same"]])
    assert r["cylinders"] == 2 and len(sc.fresing.cylinders) == 3 and all(c.one_part for c in sc.fresing.cylinders)
    for j in sc.fresing.joints:
        joints.set_value(j, 0.05, use_limits=False)
    update()
    for c in sc.fresing.cylinders:
        d = c.pin.matrix_world.translation - c.frame.matrix_world.translation
        assert c.barrel_empty.matrix_world.to_3x3().col[0].angle(d) < 2e-6


# ------------------------------------------------------------------------------------- lead motions, the web 3D page

def test_a_slider_moves_them_and_the_page_says_what_is_only_near(scene, tmp_path):
    from fresing_render.blender import lead_motions, web3d
    from fresing_render.core import lead_motions as lm
    lead_motions.add(scene, "Tilt", [lm.Row("Tilt sideways", 0.0, math.radians(12)),
                                     lm.Row("Tilt forward", 0.0, math.radians(12))])
    lead_motions.add(scene, "Steering", [lm.Row("Steer", 0.0, math.radians(22))])
    for name in ("Tilt", "Steering"):
        lead_motions.apply(scene, scene.fresing.lead_motions[name], 100.0, refresh=True)
    update()
    assert max(errors(scene).values()) < ON
    for name in ("Tilt", "Steering"):
        lead_motions.apply(scene, scene.fresing.lead_motions[name], 0.0, refresh=True)
    assert cylinders.tops_above(scene, cylinders.find(scene, "Tie rod")) == ["Steer"]
    assert cylinders.tops_above(scene, cylinders.find(scene, "Cylinder 1")) == ["Tilt sideways", "Tilt forward"] or \
        sorted(cylinders.tops_above(scene, cylinders.find(scene, "Cylinder 1"))) == ["Tilt forward", "Tilt sideways"]
    out = web3d.export(scene, str(tmp_path / "balls.glb"), size=256, animation=False, lead_motions=True, light="LIVE")
    assert sorted(out["lead_near"]) == ["Cylinder 1", "Cylinder 2", "Cylinder 3"]
    assert "'Cylinder 1'" in out["text"] and "Tie rod" not in out["text"]


def test_the_move_cylinder_step_asks_for_one_joint(scene):
    """Under a platform with two tilts no single joint can follow the stroke: Build says so, nothing breaks."""
    a = scene.fresing.animations.add()
    a.name = "Film"
    scene.fresing.animations_index = len(scene.fresing.animations) - 1
    b = a.blocks.add()
    b.kind, b.cylinder, b.duration, b.to_stroke = "CYLINDER", "Cylinder 1", 1.0, 0.3
    info = animation.bake(scene, a)
    assert any("Cylinder 1" in w for w in info["warnings"]), info["warnings"]
    assert max(errors(scene).values()) < ON


def test_a_crane_sheet_keeps_balls_and_rods(scene):
    from fresing_render.blender import lifting_rig_out
    out = lifting_rig_out.cylinders_out(scene, build.model_roots(scene)[0], [])
    kinds = {c["name"]: (c.get("ends"), c.get("one_part")) for c in out}
    assert kinds["Cylinder 1"] == ("BALLS", None) and kinds["Tie rod"] == ("BALLS", True)
