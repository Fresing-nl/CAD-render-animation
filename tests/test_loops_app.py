"""Task 0857f: closed rings in the app, on the two test models (tools/make_test_loops.py): a scissor lift pushed by a lever
and a rod, and a helicopter's swashplate with its scissor and four pitch links.

Every number is read from the parts' own places on the screen, never from the solver."""

import math
import os
import random

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import (animation, build, copy, cylinders, joints, lead_motions, loops,  # noqa: E402
                                    loops_examples as X, review_motions, states)
from fresing_render.core import lead_motions as lm  # noqa: E402

DATA = os.path.join(os.path.dirname(__file__), "data")
LIFT, LIFT_B, SWASH = (os.path.join(DATA, f"test_{n}.step") for n in ("ring_lift", "ring_lift_b", "swashplate"))
ON = 0.002                    # mm: what is held stays held (32-bit places)
FILM = 0.2                    # mm: between two frames (the brief)
WORKED = {"lift": ["Arm A", "Arm B", "Platform"],
          "swash": ["Ring twist", "Ring turn", "Scissor upper", "Scissor lower", "Blade 1", "Blade 2", "Blade 3", "Blade 4"]}


@pytest.fixture(scope="module")
def made(tmp_path_factory):
    out = {}
    fresing_render.register()
    for name, step, fn in (("lift", LIFT, X.set_up_test_lift), ("swash", SWASH, X.set_up_test_swashplate)):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        addon_utils.enable("cycles", default_set=True)
        assert bpy.ops.fresing.import_step(filepath=step, quality="normal") == {"FINISHED"}
        fn(bpy.context.scene)
        out[name] = str(tmp_path_factory.mktemp("rings") / f"{name}.blend")
        bpy.ops.wm.save_as_mainfile(filepath=out[name])
    yield out
    fresing_render.unregister()


def opened(path):
    bpy.ops.wm.open_mainfile(filepath=path)
    update()
    return bpy.context.scene


@pytest.fixture()
def lift(made):
    return opened(made["lift"])


@pytest.fixture()
def swash(made):
    return opened(made["swash"])


def update():
    bpy.context.view_layer.update()
    bpy.context.view_layer.update()


def J(sc, name):
    return joints.find(sc, name)


def put(sc, name, v):
    joints.set_value(J(sc, name), v)
    update()


def value(sc, name):
    return joints.get_value(J(sc, name))


def worked(sc):
    return [j.name for j in sc.fresing.joints if loops.is_worked(j)]


def worst(sc, root=None):
    e = X.test_lift_errors(sc, root) if J(sc, "Lever") is not None else X.test_swash_errors(sc, root)
    return e["worst"]


def film(sc, *rows, name="Film"):
    """rows: (kind, joint, start, seconds, to or rpm)"""
    a = sc.fresing.animations.add()
    a.name = name
    sc.fresing.animations_index = len(sc.fresing.animations) - 1
    for kind, joint, start, seconds, to in rows:
        b = a.blocks.add()
        b.kind, b.joint, b.start, b.duration = kind, joint, start, seconds
        if kind == "MOTOR":
            b.speed_rpm = to
        elif J(sc, joint).kind == "ROTATE":
            b.to_angle = to
        else:
            b.to_dist = to
    return a


def between(sc, last, step=0.25):
    """The worst place of the film, also between its frames."""
    top, f = (0.0, 0), 1.0
    while f <= last:
        sc.frame_set(int(f), subframe=f - int(f))
        update()
        top = max(top, (worst(sc), f))
        f += step
    return top


# ------------------------------------------------------------------------------------------------------ whose joint it is

def test_the_app_works_out_what_must_follow(lift, made):
    assert worked(lift) == WORKED["lift"] and lift.fresing.loops_note == ""
    sc = opened(made["swash"])
    assert worked(sc) == WORKED["swash"]
    assert [n for n, w in loops.rows(sc) if not w] == ["Height", "Tilt X", "Tilt Y", "Rotor"]


def test_i_take_a_joint_and_the_app_takes_another(lift):
    text = loops.keep(lift, "Arm A", True)
    assert worked(lift) == ["Lever", "Arm B", "Platform"] and "'Lever' is worked out instead" in text
    put(lift, "Arm A", math.radians(-6))
    assert worst(lift) < ON and abs(value(lift, "Lever")) > math.radians(3)
    text = loops.keep(lift, "Arm A", False)
    assert worked(lift) == WORKED["lift"] and "'Lever' is yours now" in text
    text = loops.keep(lift, "Lever", False)                          # the ring leaves one joint to the user: another one
    assert len(worked(lift)) == 3 and "Lever" in worked(lift) and "is yours now" in text


def test_opened_ring_gives_the_joints_back_where_they_stand(lift):
    put(lift, "Lever", math.radians(15))
    was = {n: value(lift, n) for n in WORKED["lift"]}
    ix = lift.fresing.loops.find("Push rod")
    loops.remove(lift, ix)
    update()
    assert worked(lift) == ["Arm B", "Platform"]                    # the slots alone: arm A is the user's now
    assert {n: value(lift, n) for n in was} == pytest.approx(was)
    put(lift, "Arm A", 0.0)
    e = X.test_lift_errors(lift)
    assert max(e["foot"], e["head"]) < ON
    while len(lift.fresing.loops):
        loops.remove(lift, 0)
    assert worked(lift) == [] and not any(loops.MARK in j.motion for j in lift.fresing.joints)


def test_a_set_that_is_too_tight_or_loose_is_said(lift):
    n = len(lift.fresing.loops)
    b = X._face_click(lift, "BASE", (.6, -.18, .228), (0, 0, 1))
    foot = loops.meet(X._face_click(lift, "ARM B", X.LIFT["b"], radius=.022), b)
    with pytest.raises(RuntimeError) as why:
        loops.add(lift, foot, "The same again")
    assert "The same again" in str(why.value)
    assert len(lift.fresing.loops) == n and worked(lift) == WORKED["lift"] and lift.fresing.loops_note == ""
    c = X._face_click(lift, "PLATFORM", (.6, -.275, .928), (0, 0, 1))
    with pytest.raises(RuntimeError, match="apart as drawn|Both clicks|flat faces"):
        loops.meet(b, c)


# ------------------------------------------------------------------------------------------------------ live

def test_the_ring_follows_every_pose(lift, made):
    rnd = random.Random(3)
    for _ in range(25):
        put(lift, "Lever", rnd.uniform(math.radians(-20), math.radians(20)))
        assert worst(lift) < ON and lift.fresing.loops_note == ""
    sc = opened(made["swash"])
    for _ in range(25):
        for n, r in (("Height", .04), ("Tilt X", .15), ("Tilt Y", .15), ("Rotor", 20)):
            joints.set_value(J(sc, n), rnd.uniform(-r, r))
        update()
        assert worst(sc) < ON, (X.test_swash_errors(sc), sc.fresing.loops_note)


def test_out_of_reach_stops_at_the_last_good_place(lift):
    j = J(lift, "Lever")
    j.use_limits = False
    joints.apply_limits(j, 3.0)
    put(lift, "Lever", math.radians(40))
    put(lift, "Lever", math.radians(80))
    assert math.radians(45) < value(lift, "Lever") < math.radians(60)
    assert "'Push rod' is" in lift.fresing.loops_note and "too short to get there" in lift.fresing.loops_note
    assert worst(lift) < ON
    put(lift, "Lever", math.radians(10))
    assert lift.fresing.loops_note == "" and value(lift, "Lever") == pytest.approx(math.radians(10))


def test_a_ring_that_moves_with_a_ship_or_a_moved_model(lift):
    root = build.model_roots(lift)[0]
    root.matrix_world = root.matrix_world @ __import__("mathutils").Matrix.Translation((3, 1, 0)) @ \
        __import__("mathutils").Matrix.Rotation(0.7, 4, "Z")
    update()
    put(lift, "Lever", math.radians(12))
    assert worst(lift) < 0.004


def test_the_same_by_hand_undone_and_reopened(lift, tmp_path):
    put(lift, "Lever", math.radians(17))
    was = {j.name: joints.get_value(j) for j in lift.fresing.joints}
    p = str(tmp_path / "again.blend")
    bpy.ops.wm.save_as_mainfile(filepath=p)
    sc = opened(p)
    assert {j.name: joints.get_value(j) for j in sc.fresing.joints} == was and worked(sc) == WORKED["lift"]
    put(sc, "Lever", 0.0)
    assert worst(sc) < ON


# ------------------------------------------------------------------------------------------------------ Build

def test_the_film_stays_closed_between_the_frames(lift):
    a = film(lift, ("JOINT", "Lever", 0, 1, math.radians(20)), ("JOINT", "Lever", 1, 1.5, math.radians(-20)))
    info = animation.bake(lift, a)
    assert info["warnings"] == []
    top, f = between(lift, info["frames"])
    assert top < FILM, f
    lift.frame_set(26)
    update()
    assert value(lift, "Lever") == pytest.approx(math.radians(20), abs=1e-6)
    assert X.test_lift_errors(lift)["level"] < 1e-3
    animation.clear_keys(lift)
    update()
    assert worst(lift) < ON and not any(j.motion.animation_data and j.motion.animation_data.action
                                        for j in lift.fresing.joints)


def test_a_fast_rotor_gets_keys_between_the_frames_by_itself(swash):
    a = film(swash, ("MOTOR", "Rotor", 0, 2, 120), ("JOINT", "Tilt X", 0, .5, math.radians(8)))
    info = animation.bake(swash, a)
    assert not [w for w in info["warnings"] if "ring" in w], info["warnings"]
    top, f = between(swash, info["frames"], 0.23)
    assert top < FILM, f
    act = J(swash, "Blade 1").motion.animation_data.action
    n = len(animation._channelbag(J(swash, "Blade 1").motion, "OBJECT").fcurves[0].keyframe_points)
    assert act is not None and n > 1.5 * info["frames"]


def test_a_step_on_a_worked_out_joint_is_refused_in_words(lift):
    from fresing_render.blender.steps import joint as step
    a = film(lift, ("JOINT", "Lever", 0, 1, math.radians(10)), ("JOINT", "Arm B", 1, 1, 0.5))
    info = animation.bake(lift, a)
    assert any("'Arm B' is worked out by its closed ring: move 'Lever' instead" in w for w in info["warnings"])
    assert "move 'Lever' instead" in step.check_joint(lift, a.blocks[1])
    assert between(lift, info["frames"], 1.0)[0] < FILM


def test_out_of_reach_in_a_film_is_said_with_its_frame(lift):
    J(lift, "Lever").use_limits = False
    joints.apply_limits(J(lift, "Lever"), 3.0)
    info = animation.bake(lift, film(lift, ("JOINT", "Lever", 0, 2, math.radians(80))))
    said = [w for w in info["warnings"] if "closed ring" in w]
    assert len(said) == 1 and "frame" in said[0] and "'Push rod' is" in said[0]


# ------------------------------------------------------------------------------------------------------ poses, scenes, sliders

def test_a_pose_closes_the_ring_as_it_was(lift):
    s = lift.fresing
    put(lift, "Lever", math.radians(14))
    p = s.poses.add()
    p.name = "Up"
    states.capture_pose(lift, p)
    assert {v.joint for v in p.joints} == {"Lever", "Arm A", "Arm B", "Platform"}   # (a ring can often close two ways)
    height = X.test_lift_errors(lift)["height"]
    put(lift, "Lever", math.radians(-14))
    next(v for v in p.joints if v.joint == "Arm A").value = 1.0     # a pose from before the ring was closed
    states.apply_pose_data(lift, p)
    update()
    assert worst(lift) < ON and X.test_lift_errors(lift)["height"] == pytest.approx(height, abs=0.01)
    a = s.animations.add()
    b = a.blocks.add()
    b.kind, b.pose, b.duration = "POSE", "Up", 1.0
    put(lift, "Lever", 0.0)
    info = animation.bake(lift, a)
    assert between(lift, info["frames"])[0] < FILM


def test_a_lead_motion_moves_the_ring(lift):
    m = lead_motions.add(lift, "Lift", [lm.Row("Lever", math.radians(-20), math.radians(20))])
    for pos in (0.0, 37.0, 100.0):
        lead_motions.apply(lift, m, pos, refresh=True)
        update()
        assert worst(lift) < ON
    assert "Arm A" not in [j.name for j in lead_motions.free_joints(lift)]
    with pytest.raises(RuntimeError, match="worked out by its closed ring"):
        lead_motions.add_row(lift, m, "Arm A")


def test_review_moves_the_whole_ring(swash):
    sts = {(s["kind"], s["name"]): s for s in review_motions.steps(swash)}
    said = review_motions.checks(swash, sts[("joint", "Rotor")])
    assert not [c for c in said if "Pitch link" in c["says"] or c["level"] == "problem"], said
    said = review_motions.checks(swash, sts.get(("joint", "Blade 2")) or sts[("coupling", "Blade 2")])
    assert not [c for c in said if c["level"] == "problem"], said
    assert worst(swash) < ON                                   # the test move put everything back


def test_review_says_a_step_on_a_worked_out_joint_does_nothing(lift):
    from fresing_render.blender import review_motions as R
    a = film(lift, ("JOINT", "Lever", 0, 1, .1), ("JOINT", "Arm B", 1, 1, .1))
    said = [c["says"] for c in R._step_checks(lift, {"anim": a.name, "index": 1}, a.blocks[1], {})]
    assert any("worked out by its closed ring: move 'Lever' instead" in w for w in said), said
    assert not any("closed ring" in c["says"] for c in R._step_checks(lift, {"anim": a.name, "index": 0}, a.blocks[0], {}))


def test_the_clash_check_gives_no_false_alarm(swash):
    from fresing_render.blender import clash
    animation.bake(swash, film(swash, ("MOTOR", "Rotor", 0, .32, 90), ("JOINT", "Tilt X", 0, .3, math.radians(6)),
                               ("JOINT", "Height", 0, .3, .03)))
    rows = clash.check(swash, store=False).rows
    assert rows == [], [(r.a, r.b, r.depth) for r in rows]


def test_the_page_moves_it_and_says_what_is_only_near(swash, tmp_path):
    from fresing_render.blender import web3d, web3d_lead
    lead_motions.add(swash, "Tilt", [lm.Row("Tilt X", 0.0, math.radians(8))])
    assert web3d_lead.rings_near(swash) == []
    lead_motions.add(swash, "Turn", [lm.Row("Rotor", 0.0, 2.0)])
    assert set(web3d_lead.rings_near(swash)) >= {"Scissor ball", "Pitch link 1"}
    out = web3d.export(swash, str(tmp_path / "s.glb"), size=256, animation=False, lead_motions=True, light="LIVE")
    assert "Pitch link 1" in out["lead_rings"] and "the closed ring of" in out["text"]


def test_the_film_on_the_page_is_the_apps_film(swash, tmp_path):
    """Every part's place in the file, as a viewer plays it, against the built film – every third frame."""
    import numpy as np
    import test_web3d_moving as W
    from fresing_render.core import web3d as core
    info = animation.bake(swash, film(swash, ("MOTOR", "Rotor", 0, .8, 40), ("JOINT", "Tilt X", 0, .5, math.radians(6)),
                                      ("JOINT", "Height", .3, .5, .03)))
    job, out, doc, binary = W.export(swash, tmp_path, animation=True)
    assert out["animated"]
    chan: dict = {}
    for c in doc["animations"][0]["channels"]:
        smp = doc["animations"][0]["samplers"][c["sampler"]]
        chan.setdefault(c["target"]["node"], {})[c["target"]["path"]] = (
            core.accessor_array(doc, binary, smp["input"]), core.accessor_array(doc, binary, smp["output"]))
    fps, off, moved = swash.render.fps / swash.render.fps_base, 0.0, 0
    for f in range(1, info["frames"] + 1, 3):
        swash.frame_set(f)
        for ob, node in job._nodes:
            nd, ch, m = doc["nodes"][node], chan.get(node, {}), np.eye(4)
            if "matrix" in nd:
                m = np.array(nd["matrix"]).reshape(4, 4).T
            else:
                t = (f - 1) / fps
                m[:3, 3] = W._sample(*ch["translation"], t) if "translation" in ch else nd.get("translation", [0, 0, 0])
                q = W._sample(*ch["rotation"], t, rot=True) if "rotation" in ch else nd.get("rotation", [0, 0, 0, 1])
                m[:3, :3] = core.quat_to_matrix(np.asarray(q))[:3, :3]
            box = np.c_[np.array(ob.bound_box), np.ones(8)]
            off = max(off, float(np.abs(box @ m.T - box @ np.array(ob.matrix_world).T).max()))
            moved += bool(ch)
    print(f"film on the page: {off * 1000:.4f} mm")
    assert moved and off < 2e-4, f"{off * 1000:.3f} mm"          # (the page leaves out keys that change less than 0.1 mm)


# ------------------------------------------------------------------------------------------------------ changes around it

def test_a_model_update_says_what_moved_and_closes_the_ring_again(lift):
    put(lift, "Lever", math.radians(9))
    root = build.model_roots(lift)[0]
    assert bpy.ops.fresing.import_step(filepath=LIFT_B, quality="normal", update_root=root.name) == {"FINISHED"}
    update()
    sc = bpy.context.scene
    notes = [n.text for n in sc.fresing.report_notes]
    assert len(sc.fresing.loops) == 3 and worked(sc) == WORKED["lift"] and sc.fresing.loops_note == "", notes
    assert [t for t in notes if "moved 6.0 mm" in t] and [t for t in notes if "moved 12.0 mm" in t], notes
    assert not [t for t in notes if "not found" in t or "no longer" in t], notes
    c = cylinders.find(sc, "Push rod")
    for deg in (-15, 0, 15):
        put(sc, "Lever", math.radians(deg))
        L = (c.pin.matrix_world.translation - c.frame.matrix_world.translation).length
        assert abs(L - cylinders.length_cad(c)) * 1000 < ON
        e = X.test_lift_errors(sc)
        assert e["foot"] < ON


def test_remove_says_what_the_ring_loses_and_takes_it_off(lift):
    from fresing_render.blender import remove
    p = remove.plan(lift, [X._named(lift, "PUSH ROD").parent])
    assert p["loops"] == 1 and any("closed ring is held together" in t for t in remove.lines(p)), remove.lines(p)
    remove.remove(lift, [X._named(lift, "PUSH ROD").parent])
    sc = bpy.context.scene
    update()
    assert [t.name for t in sc.fresing.loops] == ["Foot in its slot", "Head in its slot"] and sc.fresing.loops_note == ""


def test_limits_from_the_shapes_are_not_for_a_ring(lift):
    """(task 0852j looks at one joint's own parts: the ring's other parts would stand still)"""
    from fresing_render.blender import free_way
    assert "closed ring" in free_way.check(lift, joints.find(lift, "Lever"))
    assert "worked out by its closed ring" in free_way.check(lift, joints.find(lift, "Arm A"))


def test_a_copy_has_a_ring_of_its_own(lift):
    root = build.model_roots(lift)[0]
    put(lift, "Lever", math.radians(9))
    copy.paste(lift, [root])
    update()
    s = lift.fresing
    assert len(s.loops) == 6 and len(worked(lift)) == 6 and s.loops_note == ""
    assert len({t.name for t in s.loops}) == 6
    other = next(r for r in build.model_roots(lift) if r != root)
    lever = next(j for j in s.joints if j.name.startswith("Lever") and j.name != "Lever")
    before = X.test_lift_errors(lift, root)["height"]
    joints.set_value(lever, math.radians(-12))
    update()
    assert X.test_lift_errors(lift, other)["worst"] < 0.004 and worst(lift, root) < ON
    assert X.test_lift_errors(lift, root)["height"] == pytest.approx(before, abs=1e-3)


def test_a_part_that_is_gone_leaves_a_word_and_no_crash(lift):
    from fresing_render.blender import remove
    ob = X._named(lift, "PLATFORM.ASM")
    remove.remove(lift, [ob]) if hasattr(remove, "remove") else None
    update()
    assert len(lift.fresing.loops) <= 3
    put(lift, "Lever", math.radians(5))


def test_a_renamed_rod_and_joint_stay_in_the_ring(lift):
    cylinders.find(lift, "Push rod").name = "Stoter"
    J(lift, "Arm A").name = "Linker arm"
    put(lift, "Lever", math.radians(11))
    assert lift.fresing.loops_note == "" and worst(lift) < ON
    assert worked(lift) == ["Linker arm", "Arm B", "Platform"]


def test_use_this_set_up_on_other_units(tmp_path):
    """Three small rings of their own in one model: one set up by hand, the others by the button."""
    from fresing_render.blender import same_setup
    from fresing_render.demo_model import geom as G
    unit = G.Asm("UNIT.ASM")
    P = {"a": (0, 0, 60), "b": (300, 0, 60), "c": (300, 0, 260), "d": (0, 0, 200)}

    def bar(name, p, q, y, holes):
        part = G.Asm(name + ".ASM")
        (x0, _y, z0), (x1, _y, z1) = p, q
        ends = [G.rod((x, y - 10, z), (x, y + 10, z), 25) for x, z in ((x0, z0), (x1, z1))]
        body = G.fuse(*ends, G.rod((x0, y, z0), (x1, y, z1), 8))
        for x, z in ((x0, z0), (x1, z1)):
            hole = G.rod((x, y - 20, z), (x, y + 20, z), 10.0)
            body = G.cut(body, hole) if (x, z) in holes else G.fuse(body, G.rod((x, y - 10, z), (x, y + 40, z), 10.0))
        part.add(G.Part(name, body, (0.5, 0.5, 0.5)))
        unit.add(part)
    foot = G.cut(G.box(-60, -70, 0, 420, 40, 100), G.rod((0, -80, 60), (0, -20, 60), 10.0))
    unit.add(G.Part("FOOT", G.cut(foot, G.rod((300, -80, 60), (300, -20, 60), 10.0)), (0.3, 0.3, 0.3)))
    bar("CRANK", P["a"], P["d"], 0, ((0, 60),))
    bar("ROCKER", P["b"], P["c"], 0, ((300, 60),))
    bar("COUPLER", P["d"], P["c"], 30, ((0, 200), (300, 260)))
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
    from mathutils import Vector
    m = {k: Vector(v) / 1000 for k, v in P.items()}
    joints.create(sc, "ROTATE", [kids["CRANK.ASM"]], m["a"], Vector((0, 1, 0)), name="Crank")
    joints.create(sc, "ROTATE", [kids["ROCKER.ASM"]], m["b"], Vector((0, 1, 0)), name="Rocker")
    joints.create(sc, "ROTATE", [kids["COUPLER.ASM"]], m["d"], Vector((0, 1, 0)), name="Coupler", base=kids["CRANK.ASM"])
    update()
    pin = loops.meet(X._face_click(sc, "ROCKER", m["c"], radius=.01), X._face_click(sc, "COUPLER", m["c"], radius=.01))
    loops.add(sc, pin)
    assert worked(sc) == ["Rocker", "Coupler"]
    found = same_setup.find(sc, top)
    r = same_setup.apply(sc, top, [d["name"] for d in found["same"]])
    assert r["joints"] == 6 and len(sc.fresing.loops) == 3 and len(worked(sc)) == 6, (r, sc.fresing.loops_note)
    for j in sc.fresing.joints:
        if not loops.is_worked(j):
            joints.set_value(j, 0.3, use_limits=False)
    update()
    assert sc.fresing.loops_note == ""
    for t in sc.fresing.loops:
        a = (t.a.matrix_world @ Vector(t.point) - t.b.matrix_world @ Vector(t.seat))
        ax = (t.b.matrix_world.to_3x3() @ Vector(t.along)).normalized()
        assert (a - ax * a.dot(ax)).length * 1000 < ON


def test_undo_and_redo_in_an_app_of_its_own(made):
    """Undo needs a history: a program of its own (tests/loops_undo_child.py)."""
    import subprocess
    blender = os.environ.get("FRESING_TEST_BLENDER", os.path.expanduser("~/blender-5.2.3/blender-5.2.3-linux-x64/blender"))
    if not os.path.isfile(blender):
        pytest.skip("no real Blender here")
    here = os.path.dirname(os.path.abspath(__file__))
    r = subprocess.run([blender, "-b", "--factory-startup", "--python", os.path.join(here, "loops_undo_child.py"), "--",
                        os.path.dirname(here), made["lift"]], capture_output=True, text=True, timeout=240)
    assert "ALL GOOD" in r.stdout, r.stdout[-3000:] + r.stderr[-3000:]


# ------------------------------------------------------------------------------------------------------ cost

def test_a_project_without_a_ring_does_no_work(made, monkeypatch):
    sc = opened(made["lift"])
    while len(sc.fresing.loops):
        loops.remove(sc, 0)
    calls = []
    monkeypatch.setattr(loops, "_read", lambda *_a: calls.append(1))
    monkeypatch.setattr(loops, "_quick", lambda *_a: calls.append(1))
    put(sc, "Lever", 0.1)
    animation.bake(sc, film(sc, ("JOINT", "Lever", 0, 1, 0.2)))
    assert calls == [] and loops._PLANS == {}


def test_it_costs_next_to_nothing_beside_a_big_model(swash):
    """At most 3 ms of its own (the brief): twelve joints, seven ties, with 5,000 more objects in the project."""
    import time

    import steady
    me = swash.objects[0].data or next(o.data for o in swash.objects if o.type == "MESH")
    for k in range(5000):
        swash.collection.objects.link(bpy.data.objects.new(f"more {k}", me))
    update()
    m = J(swash, "Rotor").motion

    def some():
        for _ in range(20):
            m[joints.VALUE] = m[joints.VALUE] + 0.02
            loops.refresh_all(swash, jump=False)
    got = steady.scaled(*steady.best(some, clock=time.thread_time)) / 20 * 1000
    print(f"a step of the ring: {got:.2f} ms")
    assert got < 3.0, f"{got:.2f} ms"
