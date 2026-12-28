"""Task 0835f (review 0829c, findings 8, 9 and "Hold down lever"): the motion check walks the film as Build does.

30 right films on the tour's crane and scissor lift: no red – and the walk (``blender/film_walk.py``) gives each joint the
values Build keys. The faults the check called fine are named: a pose and a step on one joint at once, a pose past the
limit, a pose that has the other joints elsewhere. A joint's name gives a yellow "look" at most, a step's name a red one.
Blender as a module."""
import math

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, film_walk, joints, states, tour  # noqa: E402
from fresing_render.blender import review_motions as M  # noqa: E402
from fresing_render.core import review_checks as C  # noqa: E402

rad = math.radians


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture(scope="module")
def saved(addon, tmp_path_factory):
    """{set: a project with its machine only: no films}."""
    out = {}
    for sid in ("crane", "linkage"):
        folder = tmp_path_factory.mktemp(sid)
        ts = tour.SETS[sid]
        scene = tour._fresh(ts.models, str(folder), ts.quality)
        ts.build(tour.Build(scene, str(folder), "0835f"))
        scene = bpy.context.scene
        animation.clear_keys(scene)
        s = scene.fresing
        s.animations.clear()
        s.lead_motions.clear()
        s.poses.clear()
        joints.reset_all(scene)
        bpy.context.view_layer.update()
        out[sid] = str(folder / "machine.blend")
        bpy.ops.wm.save_as_mainfile(filepath=out[sid])
    return out


@pytest.fixture
def machine(saved):
    def open_(sid="crane"):
        bpy.ops.wm.open_mainfile(filepath=saved[sid])
        M.forget()
        scene = bpy.context.scene
        if sid == "crane":
            pose(scene, "Low", Boom=0.0, Trolley=0.0)
            pose(scene, "High", Boom=rad(35), Trolley=0.0)
            pose(scene, "Out", Boom=rad(35), Trolley=1.0)
            lead(scene, "Lift", ("Boom", 0.0, rad(35)))
            lead(scene, "Both", ("Boom", 0.0, rad(30)), ("Trolley", 0.0, 1.0))
        return scene
    return open_


def put(scene, **values):
    for n, v in values.items():
        joints.set_value(scene.fresing.joints[n], v, use_limits=False)
    M.settle(scene)


def pose(scene, name, **values):
    was = {n: joints.get_value(scene.fresing.joints[n]) for n in values}
    put(scene, **values)
    states.save_pose(scene, name)
    put(scene, **was)


def lead(scene, name, *rows):
    lm = scene.fresing.lead_motions.add()
    lm.name = name
    for jn, v0, v1 in rows:
        r = lm.rows.add()
        r.joint, r.v0, r.v1 = jn, v0, v1


def film(scene, *blocks, name="Film"):
    """blocks = [(kind, start, seconds, {field: value})]"""
    a = scene.fresing.animations.add()
    a.name = name
    for kind, start, seconds, more in blocks:
        b = a.blocks.add()
        b.kind, b.start_rule, b.length_rule = kind, "AT", "OWN"
        b.start, b.duration = start, seconds
        for k, v in more.items():
            setattr(b, k, v)
    return a


def boom(t, to, label="", sec=2.0, frm=None):
    more = {"joint": "Boom", "to_angle": rad(to), "name": label, "use_from": frm is None}
    if frm is not None:
        more["from_angle"] = rad(frm)
    return "JOINT", t, sec, more


def trolley(t, to, label="", sec=2.0):
    return "JOINT", t, sec, {"joint": "Trolley", "to_dist": to, "name": label, "use_from": True}


def go(t, name, label="", sec=2.0):
    return "POSE", t, sec, {"pose": name, "name": label}


def run(t, name, a, b, sec=2.0, here=False):
    return "LEAD", t, sec, {"lead": name, "lead_from": a, "lead_to": b, "lead_use_from": here}


def rod(t, share, label="", sec=2.0):
    return "CYLINDER", t, sec, {"cylinder": "Luffing cylinder", "to_stroke": share, "name": label, "use_from": True}


def cad(t, sec=2.0):
    return "CAD", t, sec, {"cad_whole": True}


def lift(t, h, label="", sec=2.0):
    return "MECHANISM", t, sec, {"mechanism": "Scissor lift", "to_height": h, "use_from": True, "name": label}


HIGH, OUT = {"Boom": rad(35)}, {"Boom": rad(35), "Trolley": 1.0}
#        words: (machine, where it stands, blocks)
RIGHT = {
    "up": ("crane", {}, [boom(0, 35, "Boom goes up")]),
    "down after a pose": ("crane", {}, [go(0, "High"), boom(2, 10, "Boom goes down")]),
    "down from where it stands": ("crane", HIGH, [boom(0, 10, "Boom goes down")]),
    "down after a lead motion": ("crane", {}, [run(0, "Lift", 0, 100), boom(2, 10, "Boom goes down")]),
    "down after a cylinder": ("crane", {}, [rod(0, 0.5), boom(2, 0, "Boom goes down")]),
    "up after back to CAD": ("crane", HIGH, [cad(0), boom(2, 20, "Boom goes up")]),
    "down after two poses": ("crane", {}, [go(0, "Out"), go(2, "High"), boom(4, 5, "Boom down")]),
    "up, down": ("crane", {}, [boom(0, 35, "Boom up"), boom(2, 0, "Boom down")]),
    "typed out of order": ("crane", {}, [boom(2, 0, "Boom down"), boom(0, 35, "Boom up")]),
    "down from a typed value": ("crane", {}, [boom(0, 5, "Boom down", frm=30)]),
    "Dutch": ("crane", {}, [go(0, "High"), boom(2, 10, "Giek omlaag"), boom(4, 30, "Giek omhoog")]),
    "German": ("crane", {}, [go(0, "High"), boom(2, 10, "Ausleger runter"), boom(4, 30, "Ausleger hoch")]),
    "naar beneden, nach oben": ("crane", HIGH, [boom(0, 10, "Giek naar beneden"), boom(2, 30, "Ausleger nach oben")]),
    "a lever that is held": ("crane", {}, [boom(0, 35, "Hold down lever")]),
    "pick up, going down": ("crane", HIGH, [boom(0, 10, "Pick up arm to the load")]),
    "set up, going down": ("crane", HIGH, [boom(0, 0, "Set up slide")]),
    "shut down, going up": ("crane", {}, [boom(0, 30, "Shut down lever")]),
    "says when, not which way": ("crane", HIGH, [boom(0, 5, "Rest while the hook is up")]),
    "a pose, then the trolley": ("crane", {}, [go(0, "High"), trolley(2, 1.0, "Trolley out")]),
    "a pose beside another joint": ("crane", {}, [go(0, "High"), trolley(0, 1.0)]),
    "a pose where the boom stands, beside the boom": ("crane", HIGH, [go(0, "Out"), boom(0, 10, "Boom down")]),
    "pose after pose": ("crane", {}, [go(0, "High"), go(2, "Out"), go(4, "Low")]),
    "both by a lead motion, and home": ("crane", {}, [run(0, "Both", 0, 100), go(2, "Low")]),
    "lead motion there and back": ("crane", {}, [run(0, "Lift", 0, 100), run(2, "Lift", 0, 0, here=True)]),
    "a pose just at the limit": ("crane", {}, [go(0, "High")]),
    "cylinder out, then a pose": ("crane", {}, [rod(0, 0.4, "Rod out"), go(2, "Low")]),
    "all at once, one joint each": ("crane", {}, [boom(0, 30, "Boom up"), trolley(0, 0.8)]),
    "the lift up and down": ("linkage", {}, [lift(0, 1.5, "Platform up"), lift(2, 0.9, "Platform down")]),
    "the lift's drive after a lift": ("linkage", {}, [lift(0, 1.5), ("JOINT", 2, 2, {
        "joint": "Scissor lift drive", "to_angle": 0.1, "name": "Lift down", "use_from": True})]),
    "a crank beside the lift": ("linkage", {}, [lift(0, 1.4), ("JOINT", 0, 2, {
        "joint": "Four-bar drive", "to_angle": 1.0, "use_from": True})]),
}


def test_there_are_30_right_films():
    assert len(RIGHT) == 30


@pytest.mark.parametrize("words", list(RIGHT))
def test_a_right_film_has_no_red_and_is_walked_as_build_builds_it(machine, words):
    sid, stands, blocks = RIGHT[words]
    scene = machine(sid)
    if words == "a pose just at the limit":
        scene.fresing.joints["Boom"].rot_max = rad(35)
    put(scene, **stands)
    a = film(scene, *blocks)
    red = [(r["step"]["words"], c["says"]) for r in M.check_all(scene) for c in r["checks"] if c["level"] == C.PROBLEM]
    assert not red, red
    moves = film_walk.walk(scene, a)
    assert moves
    animation.bake(scene, a)
    fps = animation.fps_of(a)
    for m in moves:
        over = [o for o in moves if o is not m and o.joint == m.joint and o.t0 < m.t1 and o.t1 > m.t0]
        assert not over
        for t, want in ((m.t1, m.to),) if a.blocks[m.index].use_from is False else ((m.t0, m.start), (m.t1, m.to)):
            scene.frame_set(1 + round(t * fps))
            got = joints.get_value(scene.fresing.joints[m.joint])
            assert got == pytest.approx(want, abs=1e-5), (m, t, got)
    # the check of a built film, at its last frame, walks from the pose Build started from
    again = film_walk.walk(scene, a)
    assert [(m.joint, round(m.start, 5), round(m.to, 5)) for m in again] == \
           [(m.joint, round(m.start, 5), round(m.to, 5)) for m in moves]


def test_from_the_start_scenes_pose(machine):
    scene = machine()
    shot = scene.fresing.shots.add()
    shot.name, shot.pose = "Begin", "High"
    a = film(scene, boom(0, 10, "Boom goes down"))
    assert reds(scene, "Boom", "way_round")                     # from 0°: it goes up
    a.start_shot = "Begin"
    assert not reds(scene, "Boom", "way_round")


def reds(scene, name, id, level=C.PROBLEM, kind="joint", **more) -> list:
    st = M.find_step(scene, kind, name, **more)
    return [c["says"] for c in M.checks(scene, st) if c["id"] == id and c["level"] == level]


# --------------------------------------------------------------------------------------- finding 9: what was called fine

def test_a_pose_and_a_step_on_one_joint_at_the_same_time(machine):
    scene = machine()
    a = film(scene, go(0, "High"), boom(0, 10))
    said = reds(scene, "Boom", "against")
    assert said and "both move 'Boom' between 0 s and 2 s" in said[0], said
    assert reds(scene, "", "against", kind="step", anim="Film", index=0)
    assert reds(scene, "", "against", kind="step", anim="Film", index=1)
    assert any("Two steps move 'Boom'" in w for w in animation.bake(scene, a)["warnings"])       # as Build says


def test_a_pose_past_the_limit(machine):
    scene = machine()
    scene.fresing.joints["Boom"].rot_max = rad(20)
    film(scene, go(0, "High"))
    for said in (reds(scene, "Boom", "limits"), reds(scene, "", "limits", kind="step", anim="Film", index=0)):
        assert said and "Limit too small" in said[0] and "to 35°, its limit stops it at 20°" in said[0], said
    assert not reds(scene, "Trolley", "limits")


def test_a_pose_that_is_gone(machine):
    scene = machine()
    film(scene, go(0, "Nowhere"))
    assert reds(scene, "", "nothing_moves", kind="step", anim="Film", index=0)


def test_where_the_film_has_the_other_joints(machine):
    """A pose or a lead motion before the step puts the trolley out: the boom's own test move, with the trolley home, is
    no pose of the film."""
    scene = machine()
    j = scene.fresing.joints["Boom"]
    a = film(scene, boom(0, 20))
    assert M.elsewhere_in_the_film(scene, j) == ""
    scene.fresing.animations.clear()
    film(scene, go(0, "Out"), boom(2, 10))
    assert M.elsewhere_in_the_film(scene, j, rad(35)) == "'Trolley' moving too"          # the pose moves both
    assert M.elsewhere_in_the_film(scene, j, rad(20)) in ("'Trolley' moving too", "'Trolley' at 1000 mm")
    scene.fresing.animations.clear()
    film(scene, run(0, "Both", 0, 100), boom(2, 35))
    assert M.elsewhere_in_the_film(scene, j, rad(35)) == "'Trolley' at 1000 mm"
    scene.fresing.animations.clear()
    a = film(scene, go(0, "High"), go(2, "Out"))
    assert M.elsewhere_in_the_film(scene, j, rad(35)) == ""                              # the first pose: the boom alone
    assert a is not None


def test_a_wrong_step_after_a_pose_is_still_red(machine):
    scene = machine()
    film(scene, go(0, "High"), boom(2, 10, "Boom goes up"))
    said = reds(scene, "Boom", "way_round")
    assert said and "should go up, but 'Boom' goes down" in said[0]
    scene.fresing.animations.clear()
    film(scene, go(0, "High"), boom(2, 10, "Giek omhoog"))
    assert reds(scene, "Boom", "way_round")


# --------------------------------------------------------------------------------------------------- the owner's answer

@pytest.mark.parametrize("name", ["Boom down", "Giek omlaag", "Ausleger runter", "Zakt"])
def test_a_joints_name_is_only_something_to_look_at(machine, name):
    scene = machine()
    scene.fresing.joints["Boom"].name = name
    assert not reds(scene, name, "way_round")
    said = reds(scene, name, "way_round", C.LOOK)
    assert said and "in its name, but + goes up" in said[0], said


@pytest.mark.parametrize("name", ["Hold down lever", "Pick up arm", "Set up slide", "Shut down lever"])
def test_these_names_say_nothing(machine, name):
    scene = machine()
    joints.flip(scene, scene.fresing.joints["Boom"])
    scene.fresing.joints["Boom"].name = name
    assert not reds(scene, name, "way_round") and not reds(scene, name, "way_round", C.LOOK)


def test_checking_writes_nothing(machine):
    scene = machine()
    a = film(scene, go(0, "High"), run(2, "Lift", 100, 0), rod(4, 0.3), cad(6), boom(8, 30))
    pose_now = {j.name: joints.get_value(j) for j in scene.fresing.joints}
    M.check_all(scene)
    assert {j.name: joints.get_value(j) for j in scene.fresing.joints} == pose_now
    assert all(animation._step_id(b) == "" for b in a.blocks) and not animation.has_keys(scene)
