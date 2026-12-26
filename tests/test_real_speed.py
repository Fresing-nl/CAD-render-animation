"""Real speed, Motion "Machine" and Starts "From the state before" (task 0856e).

The sums (``core/real_speed.py``) against numbers worked out by hand; the rules (``core/step_times.py``) with random lists;
the app's side on the test crane with real Builds: no joint is ever faster than its real speed, every step ends exactly.
"""

from __future__ import annotations

import math
import os
import random
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)

from fresing_render.core import real_speed as R  # noqa: E402
from fresing_render.core import step_times as T  # noqa: E402

BOOM = math.radians(20.0)            # 20 °/s


# ---- the sums ----------------------------------------------------------------------------------------------------------

def test_the_crane_by_hand():
    """Boom 0.5 rad at 20 °/s: 1.43 s at a steady speed; with ramps of 15 % 1.43 / 0.85 = 1.69 s."""
    way = [0.2, 0.7]
    assert R.seconds(way, BOOM, "LINEAR") == pytest.approx(0.5 / BOOM, abs=1e-9) == pytest.approx(1.4324, abs=1e-4)
    assert R.seconds(way, BOOM, "MACHINE") == pytest.approx(1.4324 / 0.85, abs=1e-3)
    assert R.seconds(way, BOOM, "MACHINE", 0.3) == pytest.approx(1.4324 + 0.3, abs=1e-3)          # way / speed + one ramp
    assert R.seconds(way, BOOM, "MACHINE", 3.0) == pytest.approx(2 * math.sqrt(3.0 * 0.5 / BOOM), abs=1e-3)   # never at speed
    assert R.needed([("Boom", way, BOOM), ("Trolley", [0.0, 1.0], 0.5)], "LINEAR") == (2.0, "Trolley")
    assert R.needed([("Boom", way, 0.0)], "LINEAR") == (0.0, "")
    assert R.seconds([0.3, 0.3], BOOM, "SMOOTH") == 0.0


@pytest.mark.parametrize("easing", ["LINEAR", "SMOOTH", "EASE_IN", "EASE_OUT", "MACHINE"])
def test_the_fastest_moment_is_the_real_speed(easing):
    """Measured in small steps along the motion as the app plays it, straight and curved ways."""
    from fresing_render.core import lead_motions as L
    n = 4000
    for way in ([0.0, 0.5], [math.sin(1.2 * i / 64) for i in range(65)]):
        secs = R.seconds(way, BOOM, easing)

        def at(p):
            x = p * (len(way) - 1)
            i = min(int(x), len(way) - 2)
            return way[i] + (way[i + 1] - way[i]) * (x - i)
        u = [at(L.ease(easing, i / n)) for i in range(n + 1)]
        top = max(abs(b - a) for a, b in zip(u, u[1:])) * n / secs
        assert top == pytest.approx(BOOM, rel=0.03), (easing, top)


def test_machine_is_exact_at_both_ends_and_even_between():
    for ramp in (0.01, 0.15, 0.3, 0.5):
        assert R.machine(0.0, ramp) == 0.0 and R.machine(1.0, ramp) == 1.0
        u = [R.machine(i / 1000, ramp) for i in range(1001)]
        assert all(b >= a for a, b in zip(u, u[1:]))
        assert all(abs(u[i] + u[1000 - i] - 1.0) < 1e-12 for i in range(1001))
        assert max(b - a for a, b in zip(u, u[1:])) * 1000 == pytest.approx(1 / (1 - ramp), rel=3e-3)
    assert R.ramp_share(0.0, 4.0) == R.RAMP and R.ramp_share(1.0, 4.0) == 0.25 and R.ramp_share(9.0, 4.0) == 0.5


def test_the_usual_values_are_marked_and_fit_their_joint():
    ids = [u[0] for u in R.USUAL]
    assert len(set(ids)) == len(ids) and {"boom", "slew", "hoist"} <= set(ids)
    for _id, words, kind, speed, what in R.USUAL:
        assert kind in ("ROTATE", "SLIDE") and speed > 0 and words and what


# ---- the rules ---------------------------------------------------------------------------------------------------------

def _step(start, dur, track=("camera",), rule="AT", length="OWN", **k):
    return T.Step(start=start, duration=dur, start_rule=rule, length_rule=length, span=(track, k.pop("covers", ())), **k)


def _step(start, dur, track=("camera",), rule="AT", length="OWN", covers=(), instant=False, **k):
    from fresing_render.core import key_states as K
    return T.Step(start=start, duration=dur, start_rule=rule, length_rule=length, instant=instant,
                  span=K.Span(0, K.STATE, track, 0, 0, covers, instant), **k)


def test_from_the_state_before():
    boom, view = ("motion", "Boom"), ("xview", "A")
    rows = [_step(0.0, 2.0), _step(1.0, 3.0, boom), _step(5.0, 1.0, rule="STATE"), _step(9.0, 1.0, boom, "STATE")]
    assert [(t.start, t.duration) for t in T.work_out(rows)] == [(0, 2), (1, 3), (2, 1), (4, 1)]      # each on its own track
    rows[0].duration = 4.0                                          # the state before gets longer: it moves along
    assert T.work_out(rows)[2].start == 4.0
    rows[0].enabled = False                                         # nothing before it any more: from 0
    assert T.work_out(rows)[2].start == 0.0
    late = [_step(5.0, 1.0, view, "STATE"), _step(1.0, 2.0, view)]  # wherever it stands in the list
    assert T.work_out(late)[0].start == 3.0
    none = [T.Step(start=2.0, duration=1.0, start_rule="STATE")]
    assert T.work_out(none)[0].start == 2.0 and T.work_out(none)[0].problem == T.NO_TRACK


def test_at_real_speed_and_the_steps_that_follow_it():
    rows = [_step(0.0, 9.0, length="REAL", real=1.5), _step(0.0, 1.0, rule="AFTER"), _step(0.0, 1.0, length="SAME"),
            _step(0.0, 1.0, length="WHOLE")]
    got = T.work_out(rows)
    assert [(t.start, t.duration) for t in got] == [(0, 1.5), (1.5, 1), (0, 1), (0, 2.5)]
    rows[0].real = None
    assert T.work_out(rows)[0].duration == 9.0 and T.work_out(rows)[0].problem == T.NO_SPEED


def test_random_lists_settle_and_older_lists_stay_as_they_were():
    tracks = [("camera",), ("motion",), ("motion", "A"), ("motion", "B"), ("xview", "A")]
    for seed in range(4000):
        rng = random.Random(seed)
        rows = [_step(rng.randint(0, 200) / 25, rng.randint(0, 100) / 25, rng.choice(tracks),
                      rng.choice(("AFTER", "WITH", "AT", "STATE", "STATE")), rng.choice(("OWN", "OWN", "WHOLE", "SAME", "REAL")),
                      enabled=rng.random() > 0.15, instant=rng.random() < 0.1,
                      real=rng.choice((None, 1.2, 3.0))) for _ in range(rng.randint(1, 7))]
        once = T.work_out(rows)
        again = [T.Step(**{**r.__dict__, "start": t.start, "duration": t.duration}) for r, t in zip(rows, once)]
        twice = T.work_out(again)
        assert [(t.start, t.duration) for t in once] == [(t.start, t.duration) for t in twice], seed
        assert all(t.start >= 0 and t.duration >= 0 for t in once)


# ---- on the test crane, with real Builds -------------------------------------------------------------------------------

bpy = pytest.importorskip("bpy")

from test_key_states import addon, build, cam, crane, make_crane, near, played, put, rows  # noqa: E402, F401

from fresing_render.blender import animation, joints, lead_motions, real_speed, states, steps, tour  # noqa: E402
from fresing_render.blender import key_states as ks  # noqa: E402


def add(a, kind, **values):
    b = a.blocks.add()
    b.kind = kind
    for k, v in values.items():
        setattr(b, k, v)
    return b


def speeds(sc, boom=20.0, trolley=0.0):
    """Boom in °/s, trolley in m/min."""
    joints.find(sc, "Boom").real_turn = boom
    joints.find(sc, "Trolley").real_slide = trolley


def fastest(sc, name, a, z, fps=25, part=8):
    """The joint's fastest moment in the built film between two seconds, read from its keys between the frames too."""
    j = joints.find(sc, name)
    fc = next(f for f in animation._bag(j.motion).fcurves if "fr_value" in f.data_path)
    n = int(round((z - a) * fps)) * part
    v = [fc.evaluate(1 + a * fps + i / part) for i in range(n + 1)]
    return max(abs(q - p) for p, q in zip(v, v[1:])) * fps * part


@pytest.mark.parametrize("easing, seconds", [("LINEAR", 1.4324), ("MACHINE", 1.6852), ("SMOOTH", 2.25)])
def test_the_crane_at_real_speed(crane, easing, seconds):
    """The boom 0.5 rad at 20 °/s, the trolley arriving with it; another speed, another pose and the step after it follow."""
    sc, a = crane
    speeds(sc)
    b = add(a, "POSE", pose="Reached", easing=easing, length_rule="REAL")
    c = add(a, "POSE", pose="Home", easing=easing, start_rule="AFTER", duration=2.0)
    assert not build(sc, a)
    assert b.duration == pytest.approx(seconds, abs=1e-3) and c.start == pytest.approx(b.duration, abs=1e-4)
    end = animation.frame_of(a, b.duration)
    sc.frame_set(end)
    near([joints.get_value(joints.find(sc, n)) for n in ("Boom", "Trolley")], (0.5, 0.25))
    assert fastest(sc, "Boom", 0, (end - 1) / 25) == pytest.approx(BOOM, rel=0.03)
    speeds(sc, boom=10.0)                                           # at once, without a Build
    assert b.duration == pytest.approx(2 * seconds, abs=2e-3) and c.start == pytest.approx(b.duration, abs=1e-4)
    assert animation.is_stale(sc)
    speeds(sc, boom=20.0, trolley=3.0)                              # 0.25 m at 0.05 m/s: now the trolley sets the time
    ratio = seconds / (0.5 / BOOM)
    assert b.duration == pytest.approx(5.0 * ratio, abs=5e-3)
    b.pose = "Lifted"
    assert not build(sc, a)
    assert b.duration == pytest.approx(seconds, abs=1e-3)


def test_faster_than_real_is_said_not_refused(crane):
    sc, a = crane
    b = add(a, "POSE", pose="Reached", easing="MACHINE", duration=1.0)
    assert real_speed.note(sc, a, b) == ("", False) and not real_speed.too_fast(sc, a)      # no speed is known
    speeds(sc)
    assert real_speed.note(sc, a, b) == ("Faster than real: Boom needs 1.69 s", True)
    assert list(real_speed.too_fast(sc, a)) == [0]
    assert not build(sc, a) and b.duration == 1.0
    b.duration = 1.69
    text, fast = real_speed.note(sc, a, b)
    assert not fast and text == "At real speed: 1.69 s (Boom; no speed known for 1 joint)"
    b.enabled = False
    assert real_speed.note(sc, a, b) == ("", False)


def test_no_speed_known_keeps_the_typed_time_and_says_why(crane):
    sc, a = crane
    b = add(a, "POSE", pose="Reached", duration=3.0)
    b.length_rule = "REAL"
    assert b.duration == 3.0 and animation.time_problem(a, b) == T.NO_SPEED


def _motions(sc, a, easing):
    """Every kind of step that moves things, one after another; [(row, its end is exact?)]."""
    from fresing_render.blender import cameras  # noqa: F401
    k = dict(easing=easing, start_rule="AFTER", duration=2.0)
    add(a, "JOINT", joint="Boom", to_angle=0.4, **k)
    add(a, "POSE", pose="Low reach", **k)
    add(a, "CAD", **k)
    add(a, "CAMERA", camera=cam(sc, "Front"), camera_mode="CUT", start_rule="AT", start=0.0)
    add(a, "CAMERA", camera=cam(sc, "Side"), camera_mode="MOVE", easing=easing, start_rule="AT", start=1.0, duration=3.0)


@pytest.mark.parametrize("ramp", [0.0, 0.4, 5.0])
def test_machine_is_exact_at_the_ends_of_every_step(crane, ramp):
    sc, a = crane
    _motions(sc, a, "MACHINE")
    for b in a.blocks:
        b.machine_ramp = ramp
    assert not build(sc, a)
    near(played(sc, 0), (0.0, 0.0))
    near(played(sc, 2), (0.4, 0.0))
    near(played(sc, 4), POSES_LOW)
    near(played(sc, 6), (0.0, 0.0))
    for t in (0.2, 0.8, 1.0, 1.6):                                  # … and between them the ramp, the steady speed, the ramp
        near(played(sc, t)[:1], (0.4 * R.machine(t / 2.0, R.ramp_share(ramp, 2.0)),))
    dg = bpy.context.evaluated_depsgraph_get
    for t, name in ((1.0, "Front"), (4.0, "Side")):
        sc.frame_set(1 + int(t * 25))
        got = sc.camera.evaluated_get(dg()).matrix_world.translation
        assert (got - cam(sc, name).matrix_world.translation).length < 1e-4


POSES_LOW = (0.15, 0.25)


def test_the_ramp_shown_is_15_percent_until_it_is_typed(crane):
    sc, a = crane
    b = add(a, "POSE", pose="Reached", easing="MACHINE", duration=4.0)
    assert b.ramp_typed == pytest.approx(0.6) and b.machine_ramp == 0.0
    b.duration = 2.0
    assert b.ramp_typed == pytest.approx(0.3)
    b.ramp_typed = 0.5
    b.duration = 4.0
    assert b.ramp_typed == pytest.approx(0.5) and b.machine_ramp == pytest.approx(0.5)
    b.ramp_typed = 0.0
    assert b.ramp_typed == pytest.approx(0.6)
    a.blocks_index = 0
    b.ramp_typed = 0.5
    assert bpy.ops.fresing.block_duplicate() == {"FINISHED"}
    assert a.blocks[1].machine_ramp == pytest.approx(0.5)


def test_a_lead_motion_at_real_speed(crane):
    """The boom in the first half of the slider, the trolley over all of it: each joint's own part of the time counts."""
    sc, a = crane
    lm = lead_motions.add(sc, "Reach")
    for name, v1, z in (("Boom", 0.5, 50.0), ("Trolley", 0.25, 100.0)):
        r = lead_motions.add_row(sc, lm, name)
        r.v0, r.v1, r.start, r.end, r.easing = 0.0, v1, 0.0, z, "LINEAR"
    speeds(sc)
    b = add(a, "LEAD", lead=lm.name, lead_from=0.0, lead_to=100.0, easing="LINEAR", length_rule="REAL")
    b.lead_use_from = False
    assert not build(sc, a)
    assert b.duration == pytest.approx(2 * 0.5 / BOOM, rel=0.01)
    assert fastest(sc, "Boom", 0, b.duration) <= BOOM * 1.03
    b.easing = "MACHINE"
    assert not build(sc, a)
    assert fastest(sc, "Boom", 0, b.duration) <= BOOM * 1.04
    near(played(sc, b.duration), (0.5, 0.25))


def test_a_motor_says_when_it_turns_faster_than_the_machine(crane):
    sc, a = crane
    speeds(sc, boom=60.0)
    b = add(a, "MOTOR", joint="Boom", speed_rpm=20.0, duration=2.0)      # 120 °/s
    text, fast = real_speed.note(sc, a, b)
    assert fast and text == "Faster than real: Boom needs 4.00 s", text
    b.speed_rpm = 5.0
    assert not real_speed.note(sc, a, b)[1]


def test_back_to_cad_and_a_follower_count_too(crane):
    sc, a = crane
    t = joints.find(sc, "Trolley")
    joints.set_follows(sc, t, "Boom", ratio=5.0)
    speeds(sc, boom=0.0, trolley=3.0)
    b = add(a, "JOINT", joint="Boom", to_angle=0.5, easing="LINEAR", length_rule="REAL")
    c = add(a, "CAD", easing="LINEAR", start_rule="AFTER", length_rule="REAL")
    top, m = joints.chain_map(sc, t)
    way = abs(m(0.5) - m(0.0))
    animation.resolve_times(a)
    assert b.duration == pytest.approx(way / 0.05, abs=1e-3) and c.duration == pytest.approx(b.duration, abs=1e-3)
    assert real_speed.note(sc, a, b)[0].startswith("At real speed") and "(Trolley" in real_speed.note(sc, a, b)[0]


def test_the_same_times_whatever_was_kept(crane):
    """What is kept between two looks never outlives what it was made from."""
    sc, a = crane
    speeds(sc)
    b = add(a, "POSE", pose="Reached", easing="LINEAR")
    first = real_speed.needs(sc, a)[0].seconds
    pose = sc.fresing.poses["Reached"]
    for v in pose.joints:
        if v.joint == "Boom":
            v.value = 0.25
    assert real_speed.needs(sc, a)[0].seconds == pytest.approx(first / 2, rel=1e-4)
    b.use_from = False
    b.easing = "SMOOTH"
    assert real_speed.needs(sc, a)[0].seconds == pytest.approx(first / 2 * math.pi / 2, rel=1e-3)


# ---- keys put on the time line (0856a) with the new rules --------------------------------------------------------------

def test_keys_on_the_time_line_with_the_new_rules(crane):
    sc, a = crane
    speeds(sc)
    ks.drop(sc, a, ks.pose("Lifted"), 3.0)
    ks.drop(sc, a, ks.pose("Home"), 9.0)
    row = next(k.index for k in ks.keys(sc, a) if k.label == "To pose Home")
    b = a.blocks[row]
    b.length_rule = "REAL"
    animation.resolve_times(a)
    assert b.duration < 3.0
    kept = b.duration
    got = ks.move(sc, a, row, 12.0)                                  # its length stays the machine's, it arrives at 12
    assert got.ok and b.length_rule == "REAL" and b.duration == pytest.approx(kept, abs=0.05)
    assert b.start + b.duration == pytest.approx(12.0, abs=0.05)
    b.start_rule = "STATE"
    animation.resolve_times(a)
    assert b.start == pytest.approx(3.0)
    assert not build(sc, a)
    near(played(sc, 3.0 + 2.6), (0.0, 0.0))


# ---- what a project keeps ----------------------------------------------------------------------------------------------

def test_the_speeds_live_through_a_model_update(crane):
    sc, _a = crane
    speeds(sc, 20.0, 12.0)
    root = next(o for o in sc.objects if o.get("fr_kind") == "ROOT" or (o.parent is None and o.type == "EMPTY" and o.children))
    assert bpy.ops.fresing.import_step(filepath=os.path.join(HERE, "data", "test_crane_b.step"), quality="draft",
                                       update_root=root.name) == {"FINISHED"}
    assert joints.find(sc, "Boom").real_turn == pytest.approx(20.0)
    assert joints.find(sc, "Trolley").real_slide == pytest.approx(12.0)


def test_the_usual_values_button(crane):
    sc, _a = crane
    for i, (name, key, attr, want) in enumerate((("Boom", "boom", "real_turn", 2.0), ("Trolley", "hoist", "real_slide", 18.0))):
        sc.fresing.joints_index = [j.name for j in sc.fresing.joints].index(name)
        assert bpy.ops.fresing.usual_speed(usual=key) == {"FINISHED"}
        assert getattr(joints.find(sc, name), attr) == pytest.approx(want)
        assert bpy.ops.fresing.usual_speed(usual="none") == {"FINISHED"}
        assert getattr(joints.find(sc, name), attr) == 0.0
    assert bpy.ops.fresing.usual_speed(usual="boom") == {"CANCELLED"}         # (the trolley slides)


def test_two_steps_at_the_same_start_go_in_the_lists_order(crane):
    """As Build takes them: the lower one is after the upper one, also when it is shorter."""
    sc, a = crane
    add(a, "JOINT", joint="Boom", to_angle=0.5, duration=2.0)
    b = add(a, "JOINT", joint="Boom", to_angle=0.0, duration=1.0)
    b.start_rule = "STATE"
    assert (a.blocks[0].start, b.start) == (0.0, 2.0)
    assert not build(sc, a)
    near(played(sc, 2)[:1], (0.5,))
    near(played(sc, 3)[:1], (0.0,))


# ---- curved ways: a cylinder, a lift ------------------------------------------------------------------------------------

def _top(j, a, seconds):
    fc = next(f for f in animation._bag(j.motion).fcurves if joints.VALUE in f.data_path)
    n = int(round(seconds * 25)) * 8
    v = [fc.evaluate(1 + i / 8) for i in range(n + 1)]
    return max(abs(q - p) for p, q in zip(v, v[1:])) * 200


@pytest.mark.parametrize("easing", ["LINEAR", "SMOOTH", "MACHINE"])
def test_a_cylinder_and_a_lift_at_real_speed(tmp_path, easing):
    """The stroke / the height is what the step moves; the arm's joint is what has the speed: the fastest moment of the
    joint in the built film is its real speed, wherever on the way that is."""
    import test_cylinders as C
    import test_linkages as L
    for path, make in ((C.LUFFER_A, "cylinder"), (L.MODEL_A, "lift")):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        import addon_utils
        addon_utils.enable("cycles", default_set=True)
        sc = bpy.context.scene
        assert bpy.ops.fresing.import_step(filepath=path, quality="draft") == {"FINISHED"}
        if make == "cylinder":
            j = C.arm(sc)
            c, _notes = C.make(sc)
            from fresing_render.blender import cylinders
            cylinders.set_mode(sc, c, "DRIVE")
            how = dict(cylinder=c.name, from_stroke=0.0, to_stroke=C.FULL)
        else:
            from fresing_render.blender import linkages
            m = L.scissor(sc)
            j = linkages.input_joint(sc, m)
            how = dict(mechanism=m.name, from_height=0.2, to_height=2.0)
        a = sc.fresing.animations.add()
        a.name, a.fps, a.tail = "Real", "25", 0.0
        sc.fresing.animations_index = 0
        b = add(a, "CYLINDER" if make == "cylinder" else "MECHANISM", easing=easing, use_from=False, **how)
        j = joints.find(sc, j.name)
        j.real_turn = 6.0
        b.length_rule = "REAL"
        res = animation.bake(sc, a)
        assert not res["warnings"], res
        assert b.duration > 1.0
        assert _top(joints.find(sc, j.name), a, b.duration) == pytest.approx(math.radians(6.0), rel=0.05), (make, b.duration)
        assert real_speed.note(sc, a, b)[0].startswith("At real speed")


def test_the_3d_pages_machine_is_the_apps():
    """fr_page.js holds the same formula (a lead motion's windows on the exported page)."""
    import re
    src = open(os.path.join(ROOT, "fresing_render", "web", "fr_page.js"), encoding="utf-8").read()
    body = src[src.index("if (kind === 'MACHINE')"):]
    nums = [float(x) for x in re.findall(r"(?<![\w.])0\.\d+", body[:body.index("return 0.5 - 0.5")].split("\n", 1)[1])]
    assert nums == [0.15, 0.255, 0.85, 0.255, 0.075, 0.85]

    def page(p):
        if p < 0.15:
            return p * p / 0.255
        return 1 - (1 - p) * (1 - p) / 0.255 if p > 0.85 else (p - 0.075) / 0.85
    assert all(abs(page(i / 500) - R.machine(i / 500)) < 1e-12 for i in range(501))


def test_a_motor_at_real_speed_keeps_its_time_whatever_changes(crane):
    """Its length says how far it turns: no length follows from the machine's speed (it would grow at every change)."""
    sc, a = crane
    speeds(sc, boom=60.0)
    b = add(a, "MOTOR", joint="Boom", speed_rpm=20.0, duration=2.0)
    b.length_rule = "REAL"
    for boom in (30.0, 60.0, 90.0):
        speeds(sc, boom=boom)
        assert b.duration == 2.0 and not animation.resolve_times(a)
    assert animation.time_problem(a, b) == T.OWN_SPEED
    assert real_speed.note(sc, a, b)[1]


def test_real_lengths_settle_at_once(crane):
    """Steps of every rule in one list: worked out once, nothing moves any more, and no Build changes them."""
    sc, a = crane
    speeds(sc, 20.0, 3.0)
    for i, (rule, last) in enumerate((("AFTER", "REAL"), ("STATE", "REAL"), ("AFTER", "SAME"), ("STATE", "REAL"),
                                      ("WITH", "WHOLE"), ("STATE", "OWN"))):
        b = add(a, "POSE", pose=("Lifted", "Low reach", "Home", "Reached")[i % 4], easing=("MACHINE", "SMOOTH")[i % 2])
        b.start_rule, b.length_rule = rule, last
    animation.resolve_times(a)
    was = rows(a)
    assert not animation.resolve_times(a) and rows(a) == was
    build(sc, a)
    assert rows(a) == was


def test_a_follower_by_a_curve_and_with_two_leaders(crane):
    """Task 0857b's followers: the trolley goes out and back while the boom goes up (its ends are the same place), or adds
    up two leaders; its fastest moment sets the time."""
    sc, a = crane
    t = joints.find(sc, "Trolley")
    joints.set_follows(sc, t, "Boom", ratio=1800.0)
    speeds(sc, boom=0.0, trolley=3.0)
    b = add(a, "JOINT", joint="Boom", to_angle=math.radians(30), easing="LINEAR", length_rule="REAL")
    animation.resolve_times(a)
    plain = b.duration
    assert plain == pytest.approx(0.15 / 0.05, rel=1e-3)                      # 30° at 1800 mm a turn = 150 mm at 50 mm/s
    joints.put_more(t, {"curve": [[0.0, 0.0], [15.0, 150.0], [30.0, 0.0]]})
    joints.write_coupling(sc, t)
    animation.resolve_times(a)
    assert b.duration > 1.9 * plain, (b.duration, plain)                      # twice the way in one step
    v = joints.worked_out(sc, t, {"Boom": np.linspace(0.0, math.radians(30), 2001)})
    assert np.max(np.abs(np.diff(v))) * 2000 / b.duration == pytest.approx(0.05, rel=0.03)      # its fastest moment
    build(sc, a)


def test_two_leaders_a_stop_and_a_geneva_wheel(addon):
    """Task 0857b's test model: a carrier between two leaders, a bolt that stops at 60 mm, a Geneva wheel that stands
    most of the turn and is quick for a quarter of it."""
    from fresing_render.blender import follow_example
    bpy.ops.wm.read_factory_settings(use_empty=True)
    model = os.path.join(os.path.dirname(HERE), "fresing_render", "data", "test_cams.step")
    assert bpy.ops.fresing.import_step(filepath=model, quality="draft") == {"FINISHED"}
    sc = bpy.context.scene
    follow_example.set_up_test_model(sc)
    a = sc.fresing.animations.add()

    def lasts(leader, to, follower, speed):
        for j in sc.fresing.joints:
            j.real_turn = j.real_slide = 0.0
        f = joints.find(sc, follower)
        setattr(f, "real_turn" if f.kind == "ROTATE" else "real_slide", speed)
        b = add(a, "JOINT", joint=leader, to_angle=to, to_dist=to, easing="LINEAR", length_rule="REAL")
        animation.resolve_times(a)
        assert follower in real_speed.note(sc, a, b)[0], real_speed.note(sc, a, b)
        got, n = b.duration, len(a.blocks)
        a.blocks.remove(n - 1)
        return got

    ring = follow_example.wanted(0.0, 0.0, 90.0, 0.0)["Carrier"]
    assert lasts("Ring", math.radians(90.0), "Carrier", 10.0) == pytest.approx(ring / 10.0, abs=2e-3)
    assert lasts("Pusher", 0.1, "Bolt", 3.0) == pytest.approx(0.1 / 0.05, rel=0.02)      # 50 mm/s until it stops
    j = joints.find(sc, "Shaft")
    joints.set_motor(sc, j, False)
    f = [follow_example.wanted(d / 4.0, 0.0, 0.0, 0.0)["Geneva wheel"] for d in range(4 * 360 + 1)]
    top = max(abs(q - p) for p, q in zip(f, f[1:])) * 4 * 360                            # its fastest, per turn of the shaft
    assert lasts("Shaft", 2 * math.pi, "Geneva wheel", 30.0) == pytest.approx(top / 30.0, rel=0.05)


def test_joints_a_closed_ring_works_out_have_no_speed_of_their_own(addon):
    """Task 0857f's ring lift: only the lever is the user's. Speeds typed on the joints the ring works out (or left from
    before the ring closed) make no step longer – not in a pose or Back to CAD either, which name every joint."""
    from fresing_render.blender import loops, loops_examples
    bpy.ops.wm.read_factory_settings(use_empty=True)
    model = os.path.join(os.path.dirname(HERE), "fresing_render", "data", "test_ring_lift.step")
    assert bpy.ops.fresing.import_step(filepath=model, quality="draft") == {"FINISHED"}
    sc = bpy.context.scene
    loops_examples.set_up_test_lift(sc)
    lever = joints.find(sc, "Lever")
    worked = [j for j in sc.fresing.joints if loops.is_worked(j)]
    assert worked and not loops.is_worked(lever)
    lever.real_turn = 10.0
    for j in worked:
        j.real_turn = j.real_slide = 0.01
    up = math.radians(10.0)
    joints.set_value(lever, up)
    bpy.context.view_layer.update()
    loops.refresh_all(sc)
    from fresing_render.blender import states
    states.save_pose(sc, "Up")
    joints.set_value(lever, 0.0)
    bpy.context.view_layer.update()
    loops.refresh_all(sc)
    a = sc.fresing.animations.add()
    for kind, more in (("JOINT", {"joint": "Lever", "to_angle": up}), ("CAD", {"cad_whole": True}),
                       ("POSE", {"pose": "Up"})):
        add(a, kind, easing="LINEAR", length_rule="REAL", start_rule="AFTER", **more)
    animation.resolve_times(a)
    got = [(a.blocks[i].duration, n.who, n.unknown) for i, n in sorted(real_speed.needs(sc, a).items())]
    assert [(w, u) for _d, w, u in got] == [("Lever", ())] * 3, got
    assert got[0][0] == pytest.approx(1.0, abs=1e-3) and got[2][0] == pytest.approx(1.0, abs=1e-3), got
    res = animation.bake(sc, a)
    assert not [w for w in res["warnings"] if "ring" in w.lower()], res["warnings"]
    fps = animation.fps_of(a)
    for f, want in ((1, 0.0), (1 + fps // 2, 5.0), (1 + fps, 10.0)):
        sc.frame_set(f)
        assert math.degrees(joints.get_value(joints.find(sc, "Lever"))) == pytest.approx(want, abs=0.3), f


def test_a_camera_that_goes_in_an_arc_takes_the_steps_own_ramp(crane):
    """Move to as an arc (task 0854b) with Motion "Machine": the ramp the step shows, as on the straight way."""
    from fresing_render.blender import cameras
    sc, a = crane
    one, two = cameras.add_camera(sc, "FRONT", name="Front"), cameras.add_camera(sc, "RIGHT", name="Side")
    sc.camera = one
    bpy.context.view_layer.update()
    b = add(a, "CAMERA", camera_mode="MOVE", camera=two, start_rule="AT", start=0.0, duration=4.0, easing="MACHINE")
    n = round(4.0 * animation.fps_of(a))
    tops = {}
    for typed, ramp in ((0.0, 0.15), (0.4, 0.1), (2.0, 0.5)):
        for arc in (False, True):
            b.machine_ramp, b.cam_arc = typed, arc
            animation.bake(sc, a)
            cam, way = bpy.data.objects[animation.ANIM_CAMERA], []
            for f in range(1, n + 2):
                sc.frame_set(f)
                way.append(cam.matrix_world.translation.copy())
            steps_ = [(q - p).length for p, q in zip(way, way[1:])]
            tops[typed, arc] = steps_[0] / max(steps_)
            # the first frame is as slow as the ramp says: half a frame up a ramp of so many frames
            assert steps_[0] / max(steps_) == pytest.approx(0.5 / (ramp * n), rel=0.35), (typed, arc)
    assert tops[2.0, True] < tops[0.0, True] < tops[0.4, True], tops


def test_the_motion_check_walks_these_steps_as_build_does(crane):
    """Task 0835f's walk of the film (``film_walk``) with the new choices: the same times and ends as Build's keys."""
    from fresing_render.blender import film_walk
    sc, a = crane
    speeds(sc)
    add(a, "JOINT", joint="Boom", duration=9.0, easing="MACHINE", to_angle=0.5, length_rule="REAL")
    add(a, "JOINT", joint="Boom", duration=1.0, easing="MACHINE", to_angle=0.1, start_rule="STATE")
    first, back = film_walk.walk(sc, a)
    assert first.t0 == 0.0 and first.t1 == pytest.approx(1.6852, abs=1e-3) and back.t0 == pytest.approx(first.t1, abs=1e-3)
    near([first.to, back.start, back.to], (0.5, 0.5, 0.1))
    assert not build(sc, a)
    for m in (first, back):
        sc.frame_set(animation.frame_of(a, m.t1))
        near([joints.get_value(joints.find(sc, "Boom"))], (m.to,))


def test_a_vessel_at_work_with_every_motion(crane):
    """A Vessel at work step lying still, with "Machine" and with "Smooth": Build goes through (merged with 0838b's wake)."""
    sc, a = crane
    for easing in ("MACHINE", "SMOOTH"):
        add(a, "VESSEL", start=0.0, duration=2.0, easing=easing)
        animation.bake(sc, a)
        a.blocks.clear()
