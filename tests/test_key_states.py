"""Key states (task 0856a): putting poses, cameras and views on the time line, moving and removing them.

The rules (``core/key_states.py``, no Blender) are tried with thousands of random edits; the app's side
(``blender/key_states.py``) on the test crane with real Builds – the numbers of study 0601's prototype.
"""

from __future__ import annotations

import os
import random
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)

from fresing_render.core import key_states as K  # noqa: E402
from fresing_render.core import step_times as T  # noqa: E402

FPS = 25

# (role, track, covers, instant, own frames of a play)
SORTS = {
    "pose": (K.STATE, ("motion",), (("xview",), ("parts",)), False, 0),
    "joints pose": (K.STATE, ("motion",), (), False, 0),
    "boom": (K.STATE, ("motion", "Boom"), (), False, 0),
    "trolley": (K.STATE, ("motion", "Trolley"), (), False, 0),
    "program": (K.PLAY, ("motion",), (), False, 40),
    "camera": (K.STATE, ("camera",), (), False, 0),
    "cut": (K.STATE, ("camera",), (), True, 0),
    "orbit": (K.PLAY, ("camera",), (), False, 60),
    "view A": (K.STATE, ("xview", "A"), (), False, 0),
    "view B": (K.STATE, ("xview", "B"), (), False, 0),
    "sequence": (K.PLAY, ("parts", "A"), (), False, 50),
    "show": (K.MARK, (), (), False, 0),
}


def _new(sort: str) -> K.Span:
    role, track, covers, instant, _len = SORTS[sort]
    return K.Span(K.NEW, role, track, 0, 0, covers, instant)


def _written(spans: dict, plan: K.Plan, me: K.Span) -> dict:
    """The list after the plan, as the app writes it."""
    from dataclasses import replace

    out = {i: replace(s, f0=plan.spans[i][0], f1=plan.spans[i][1]) if i in plan.spans else s for i, s in spans.items()}
    out[me.index] = replace(me, f0=plan.f0, f1=plan.f1)
    return out


def _sound(spans: dict, what: str) -> None:
    rows = list(spans.values())
    for i, a in enumerate(rows):
        assert a.f0 >= K.FIRST, (what, a)
        if a.role == K.STATE and not a.instant:
            assert a.f1 > a.f0, (what, "a state without a move", a)
        for b in rows[i + 1:]:
            assert not K.meet(a, b), (what, a, b)


def test_thousands_of_random_edits_leave_no_overlap_and_no_lost_state():
    from dataclasses import replace

    done = {"drop": 0, "move": 0, "remove": 0, "onto": 0, "refused": 0}
    for seed in range(1500):
        rng = random.Random(seed)
        film = (25, 120, 400)[seed % 3]
        spans: dict = {}
        nxt = 0
        log = []
        for _ in range(25):
            act = rng.choice(("drop", "drop", "drop", "move", "move", "remove"))
            if act == "drop":
                sort = rng.choice(list(SORTS))
                new, frame = _new(sort), rng.randint(1, film)
                own = rng.random() < 0.3
                length = SORTS[sort][4] or (rng.randint(1, 80) if own else 0)
                plan = K.drop(spans.values(), new, frame, length, K.OWN if own else K.FILL)
                me = replace(new, index=nxt if plan.onto is None else plan.onto)
                log.append((act, sort, frame, length, own))
            elif not spans:
                continue
            else:
                me = spans[rng.choice(list(spans))]
                frame = rng.randint(1, film + 20)
                plan = K.move(spans.values(), me.index, frame) if act == "move" else K.remove(spans.values(), me.index)
                log.append((act, me, frame))
            if plan.refused:
                assert not plan.spans, log
                done["refused"] += 1
                continue
            if act == "remove":
                rest = {i: s for i, s in spans.items() if i != me.index}
                after = _written(rest, plan, me)
                del after[me.index]
            else:
                after = _written(spans, plan, me)
                nxt += 1
            what = (seed, log[-1], plan)
            for i in plan.spans:                                # only the start of another state's move ever changes
                assert spans[i].role == K.STATE, what
                near = [me] + [spans[k] for k in plan.spans if k != i]     # (a pose's start takes the view along with it)
                assert any(K.related(spans[i], o) for o in near), what
                assert plan.spans[i][1] == spans[i].f1, what
            _sound(after, what)
            spans = after
            done[act] += 1
            done["onto"] += act == "drop" and plan.onto is not None
    assert min(done.values()) > 100, done



def test_the_three_write_rules_in_numbers():
    pose = _new("pose")
    a = K.drop([], pose, 76)                                    # 3 s: the move takes the whole gap
    assert (a.f0, a.f1, a.spans) == (1, 76, {})
    one = _written({}, a, _at(pose, 0))
    b = K.drop(one.values(), pose, 251)
    two = _written(one, b, _at(pose, 1))
    assert (b.f0, b.f1) == (76, 251)
    c = K.drop(two.values(), pose, 201)                         # in between: the later one starts there from now on
    assert (c.f0, c.f1, c.spans) == (76, 201, {1: (201, 251)})
    three = _written(two, c, _at(pose, 2))
    m = K.move(three.values(), 2, 400)                          # it stops one frame before its neighbour
    assert (m.f0, m.f1, m.spans) == (76, 250, {1: (250, 251)})
    d = K.remove(three.values(), 2)
    assert d.spans == {1: (76, 251)}
    own = K.drop(two.values(), pose, 201, 25, K.OWN)            # its own second: held before it
    assert (own.f0, own.f1) == (176, 201)


def _at(span, index):
    from dataclasses import replace
    return replace(span, index=index)


def test_what_plays_is_not_cut_and_not_squeezed():
    pose, program = _new("pose"), _new("program")
    list_ = _written({}, K.drop([], program, 51, 100), _at(program, 0))
    inside = K.drop(list_.values(), pose, 100)
    assert (inside.refused, inside.by) == (K.PLAYS, 0)
    after = K.drop(list_.values(), pose, 201)
    assert (after.f0, after.f1) == (151, 201)
    with_pose = _written(list_, after, _at(pose, 1))
    long = K.drop(with_pose.values(), program, 151, 100)        # the pose needs one frame to move
    assert (long.refused, long.by, long.free) == (K.TOO_LONG, 1, 49)
    fits = K.drop(with_pose.values(), program, 151, 30)
    assert (fits.f0, fits.f1, fits.spans) == (151, 181, {1: (181, 201)})


def test_a_rule_that_still_gives_the_right_time_stays():
    S = T.Step
    rows = [S(0, 2), S(0, 2, T.AFTER), S(0, 2, T.WITH, T.SAME), S(0, 1, T.AFTER, T.WHOLE)]
    want = {0: (0, 3), 1: (3, 1), 2: (2, 2), 3: (4, 1)}         # the first now ends at 3 s
    out, gave = K.settle(rows, want, FPS, touched=(0, 1))
    assert [(t.start, t.duration) for t in T.work_out(out)] == [want[i] for i in range(4)]
    assert out[1].start_rule == T.AFTER and (1, "start") not in gave
    assert (2, "start") in gave and out[2].start_rule == T.AT
    assert out[3].start_rule == T.AFTER                         # (2 still ends at 4 s)


# ---------------------------------------------------------------------------
# on the test crane, with real Builds
# ---------------------------------------------------------------------------

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, cameras, joints, states, steps, tour  # noqa: E402
from fresing_render.blender import key_states as ks  # noqa: E402

CRANE_A = os.path.join(HERE, "data", "test_crane_a.step")
POSES = {"Home": (0.0, 0.0), "Lifted": (0.5, 0.0), "Reached": (0.5, 0.25), "Low reach": (0.15, 0.25)}


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture
def crane(tmp_path):
    """(scene, animation) – the test crane with the study's four poses and two cameras; the animation is empty."""
    return make_crane(str(tmp_path))


def make_crane(folder: str):
    from mathutils import Vector
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    sc.fresing.out_folder = folder
    assert bpy.ops.fresing.import_step(filepath=CRANE_A, quality="draft") == {"FINISHED"}
    tour._boom_joint(sc)
    trolley = tour._ob(sc, "TROLLEY.ASM")
    joints.create(sc, "SLIDE", [trolley], trolley.matrix_world.translation.copy(), Vector((1, 0, 0)),
                  base=tour._ob(sc, "BOOM.ASM"), name="Trolley")
    for name, values in POSES.items():
        put(sc, *values)
        states.save_pose(sc, name)
    put(sc, 0.0, 0.0)
    for name, way in (("Front", "ISO"), ("Side", "ISO_BACK")):
        cameras.add_camera(sc, way, name=name)
    a = sc.fresing.animations.add()
    a.name, a.fps, a.tail = "Key states", "25", 0.0
    sc.fresing.animations_index = 0
    return sc, a


def put(sc, boom, trolley):
    joints.set_value(joints.find(sc, "Boom"), boom)
    joints.set_value(joints.find(sc, "Trolley"), trolley)
    bpy.context.view_layer.update()


def cam(sc, name):
    return next(o for o in sc.objects if o.type == "CAMERA" and o.name.startswith(name))


def played(sc, seconds, fps=25):
    """(boom, trolley) as the built film has them."""
    sc.frame_set(1 + int(round(seconds * fps)))
    return tuple(joints.get_value(joints.find(sc, n)) for n in ("Boom", "Trolley"))


def near(got, want):
    assert got == pytest.approx(want, abs=1e-5), (got, want)


def build(sc, a):
    return animation.bake(sc, a)["warnings"]


def bars(sc, a, track):
    return sorted((k.label, k.start, k.end) for k in ks.keys(sc, a) if k.track[:1] == (track,))


def test_the_studys_example(crane):
    """Study 0601's prototype: poses at 3, 6 and 10 s, one dropped between them at 8 s, two cameras – then a key
    moved, one removed, one replaced, each Build exact."""
    sc, a = crane
    for name, t in (("Lifted", 3.0), ("Reached", 6.0), ("Home", 10.0)):
        assert ks.drop(sc, a, ks.pose(name), t).ok
    got = ks.drop(sc, a, ks.pose("Low reach"), 8.0)
    assert got.ok and (got.start, got.end) == (6.0, 8.0) and got.changed == {2: (8.0, 10.0)}
    first = ks.drop(sc, a, ks.camera(cam(sc, "Front")), 0.0)
    then = ks.drop(sc, a, ks.camera(cam(sc, "Side")), 6.0)
    assert first.start == first.end == 0.0 and (then.start, then.end) == (0.0, 6.0)
    assert a.blocks[first.index].camera_mode == "CUT" and a.blocks[then.index].camera_mode == "MOVE"
    assert not build(sc, a)
    for t, name in ((3, "Lifted"), (6, "Reached"), (8, "Low reach"), (10, "Home")):
        near(played(sc, t), POSES[name])
    sc.frame_set(151)
    side = cam(sc, "Side").matrix_world.translation
    assert (sc.camera.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world.translation - side).length < 1e-4

    row = next(k.index for k in ks.keys(sc, a) if k.label == "To pose Low reach")
    assert ks.move(sc, a, row, 9.0).changed == {2: (9.0, 10.0)}
    assert not build(sc, a)
    near(played(sc, 9), POSES["Low reach"])
    near(played(sc, 10), POSES["Home"])
    row = next(k.index for k in ks.keys(sc, a) if k.label == "To pose Reached")
    assert ks.remove(sc, a, row).ok
    assert not build(sc, a)
    near(played(sc, 3), POSES["Lifted"])
    near(played(sc, 9), POSES["Low reach"])
    got = ks.drop(sc, a, ks.pose("Reached"), 3.0)
    assert got.replaced and len([k for k in ks.keys(sc, a) if k.track == ("motion",)]) == 3
    assert not build(sc, a)
    near(played(sc, 3), POSES["Reached"])


def test_the_same_pose_twice_is_a_hold(crane):
    sc, a = crane
    for t in (3.0, 6.0):
        ks.drop(sc, a, ks.pose("Lifted"), t)
    ks.drop(sc, a, ks.home(), 8.0)
    assert not build(sc, a)
    for t in (3.0, 4.5, 6.0):
        near(played(sc, t), POSES["Lifted"])
    near(played(sc, 8), POSES["Home"])


def test_every_kind_says_what_it_is_and_a_silent_one_is_refused(crane):
    from fresing_render.blender.steps import Kind
    sc, a = crane
    assert [k.id for k in steps.all() if k.time_line is None] == []
    assert [k.id for k in steps.all() if k.time_line is not None and k.length != steps.LASTS
            and k.time_line.read is None] == []
    steps.register(Kind("SILENT", 999, "Dance", "", "DOT"))
    try:
        got = ks.drop(sc, a, ks.Thing("SILENT"), 2.0)
    finally:
        steps.unregister("SILENT")
    assert not got.ok and got.refused.startswith("'Dance' does not say how it sits on the time line")
    assert not len(a.blocks)


def test_refusals_are_words_and_write_nothing(crane):
    sc, a = crane
    ks.drop(sc, a, ks.pose("Lifted"), 3.0)
    ks.drop(sc, a, ks.pose("Home"), 6.0)
    was = rows(a)
    for thing, t, words in ((ks.pose("Nowhere"), 4.0, "Go to pose: there is no pose 'Nowhere'"),
                            (ks.pose(""), 4.0, "Go to pose: pick a saved pose first"),
                            (ks.joint(sc, "Boom", 0.2), 3.0, "'To pose Lifted' arrives at that very moment"),
                            (ks.Thing("LEAD", {"lead": "Gone"}), 4.0, "Lead motion: there is no lead motion 'Gone'"),
                            (ks.camera(None), 4.0, "Camera: pick a camera first"),
                            (ks.program(""), 4.0, "Run G-code program: choose its G-code file first")):
        got = ks.drop(sc, a, thing, t)
        assert not got.ok and got.refused.startswith(words), got.refused
    assert rows(a) == was
    a.blocks[0].enabled = False
    assert not ks.move(sc, a, 0, 5.0).ok and not ks.remove(sc, a, 0).ok and not ks.move(sc, a, 9, 5.0).ok


def rows(a):
    return [(b.kind, b.start_rule, b.length_rule, round(b.start, 4), round(b.duration, 4), b.pose, b.name)
            for b in a.blocks]


def test_a_preview_writes_nothing_and_says_what_the_drop_does(crane):
    sc, a = crane
    ks.drop(sc, a, ks.pose("Lifted"), 3.0)
    ks.drop(sc, a, ks.pose("Home"), 10.0)
    was = rows(a)
    for thing, t in ((ks.pose("Reached"), 6.0), (ks.camera(cam(sc, "Side")), 0.0), (ks.pose("Reached"), 3.0)):
        saw = ks.preview(sc, a, thing, t)
        assert rows(a) == was
        assert saw == ks.drop(sc, a, thing, t)
        while len(a.blocks):
            a.blocks.remove(0)
        ks.drop(sc, a, ks.pose("Lifted"), 3.0)
        ks.drop(sc, a, ks.pose("Home"), 10.0)
    assert ks.preview_move(sc, a, 0, 5.0).changed == {1: (5.0, 10.0)} and rows(a) == was


def test_beside_steps_that_start_after_or_with_another(crane):
    """An untouched step keeps its time; a rule that would move it becomes At a time, and that is said."""
    sc, a = crane
    tour._joint_step(a, "Boom", 0.0, 2.0, 0.5)
    turn = a.blocks.add()                                       # with the boom, as long
    turn.kind, turn.camera_mode, turn.start_rule, turn.length_rule = "CAMERA", "ORBIT", "WITH", "SAME"
    tour._joint_step(a, "Boom", 0.0, 2.0, 0.1).start_rule = "AFTER"
    ride = a.blocks.add()                                       # to the end of the film
    ride.kind, ride.length_rule = "WEATHER", "WHOLE"
    animation.resolve_times(a)
    assert [(b.start, b.duration) for b in a.blocks] == [(0, 2), (0, 2), (2, 2), (0, 4)]

    got = ks.drop(sc, a, ks.joint(sc, "Trolley", 0.2), 3.0)     # another joint: nobody is in its way
    assert got.ok and (got.start, got.end) == (0.0, 3.0) and not got.changed and not got.said
    assert [b.start_rule for b in a.blocks] == ["AT", "WITH", "AFTER", "AT", "AT"]
    assert [b.length_rule for b in a.blocks] == ["OWN", "SAME", "OWN", "WHOLE", "OWN"]

    got = ks.move(sc, a, 0, 1.0)                                # the first lift ends earlier
    assert got.changed == {2: (1.0, 4.0)}
    assert a.blocks[2].start_rule == "AT"                       # (the one above it is the orbit, which ends at 2 s)
    assert (a.blocks[1].start, a.blocks[1].duration, a.blocks[1].start_rule, a.blocks[1].length_rule) == \
        (0.0, 2.0, "WITH", "OWN")
    assert got.said == ["'Orbit 90°' stays where it was: its “Lasts” is now Own time"], got.said

    got = ks.drop(sc, a, ks.pose("Lifted"), 8.0)                # the film gets longer: the weather lasts to its end
    assert got.changed == {3: (0.0, 8.0)} and "it now ends at 8 s" in got.said[0]


def test_a_cut_stands_above_the_move_that_starts_there(crane):
    sc, a = crane
    ks.drop(sc, a, ks.camera(cam(sc, "Side")), 6.0)
    got = ks.drop(sc, a, ks.camera(cam(sc, "Front")), 0.0)
    assert (got.index, got.changed, a.blocks_index) == (0, {}, 0)
    assert [b.camera_mode for b in a.blocks] == ["CUT", "MOVE"]
    got = ks.drop(sc, a, ks.camera(cam(sc, "Front"), cut=True), 3.0)
    assert [(b.camera_mode, b.start) for b in a.blocks] == [("CUT", 0), ("CUT", 3), ("MOVE", 3)] and got.index == 1
    assert not build(sc, a)
    sc.frame_set(151)
    side = cam(sc, "Side").matrix_world.translation
    assert (sc.camera.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world.translation - side).length < 1e-4


def test_a_whole_lead_motion_plays_and_a_stop_is_a_state(crane):
    from fresing_render.blender import lead_motions
    from fresing_render.core import lead_motions as lead_core
    sc, a = crane
    lead_motions.add(sc, "Boom up", [lead_core.Row("Boom", 0.0, 0.6)], seconds=3.0)
    ks.drop(sc, a, ks.pose("Home"), 1.0)
    got = ks.drop(sc, a, ks.lead_whole(sc, "Boom up"), 2.0)
    assert (got.role, got.start, got.end) == ("PLAY", 2.0, 5.0)
    got = ks.drop(sc, a, ks.pose("Reached"), 4.0)
    assert not got.ok and got.refused == "'Boom up: 0 % → 100 %' plays from 2 s to 5 s: put it before or after that", \
        got.refused
    got = ks.drop(sc, a, ks.pose("Reached"), 8.0)
    assert (got.start, got.end) == (5.0, 8.0)
    got = ks.drop(sc, a, ks.lead_whole(sc, "Boom up", back=True), 6.0)
    assert not got.ok and got.free == pytest.approx(1.96) and "there are 1.96 s" in got.refused
    got = ks.drop(sc, a, ks.lead_to("Boom up", 50.0), 6.52)
    assert (got.role, got.start, got.end, got.changed) == ("STATE", 5.0, 6.52, {2: (6.52, 8.0)})
    assert not build(sc, a)
    assert played(sc, 5)[0] == pytest.approx(0.6, abs=1e-5) and played(sc, 6.52)[0] == pytest.approx(0.3, abs=1e-3)
    near(played(sc, 8), POSES["Reached"])


def test_a_motor_runs_on_while_the_machine_goes_to_a_pose(crane):
    sc, a = crane
    run = ks.Thing("MOTOR", {"joint": "Trolley"}, 4.0)
    ks.drop(sc, a, run, 1.0)
    got = ks.drop(sc, a, ks.pose("Lifted"), 3.0)
    assert got.ok and got.said == ["'Run Trolley' runs meanwhile: if both move 'Trolley', the later one takes over"]
    assert not ks.drop(sc, a, ks.joint(sc, "Trolley", 0.1), 3.0).ok and ks.drop(sc, a, ks.joint(sc, "Boom", 0.1), 6.0).ok


def test_a_program_plays_as_long_as_it_is(crane, tmp_path):
    sc, a = crane
    thing = ks.program(str(tmp_path / "none.nc"))
    got = ks.drop(sc, a, thing, 2.0)
    assert not got.ok and "its length cannot be read" in got.refused and not len(a.blocks)
    path = tmp_path / "run.nc"
    path.write_text("G21 G90 G94\nG1 X100 F1200\nG1 X0\nM30\n")
    thing = ks.sized(sc, a, ks.program(str(path)))              # 200 mm at 1200 mm/min = 10 s, plus the ramps
    assert not len(a.blocks) and 10.0 <= thing.seconds < 10.1
    got = ks.drop(sc, a, ks.program(str(path)), 2.0)
    assert (got.role, got.start) == ("PLAY", 2.0) and got.end == pytest.approx(2.0 + thing.seconds, abs=1e-3)
    assert ks.preview_move(sc, a, 0, 5.0).end == pytest.approx(5.0 + thing.seconds, abs=1e-3)
    assert not ks.drop(sc, a, ks.pose("Lifted"), 6.0).ok and ks.drop(sc, a, ks.pose("Lifted"), 14.0).ok


def test_an_assembly_sequence_plays_as_long_as_its_parts_take(tmp_path):
    import test_anim_xview as X
    sc = X.load()
    a = X.new_anim(sc)
    a.fps = "25"
    states.save_pose(sc, "Together")
    unit = X.ob(sc, X.UNIT)
    thing = ks.Thing("SEQUENCE", {"target_uid": unit["fr_uid"], "target_name": X.UNIT, "seq_mode": "APART"})
    sized = ks.sized(sc, a, thing)
    assert sized.seconds > 1.0 and not len(a.blocks)
    saw = ks.preview(sc, a, sized, 1.0)
    got = ks.drop(sc, a, thing, 1.0)
    assert got == saw and got.role == "PLAY" and got.end == pytest.approx(1.0 + sized.seconds, abs=1e-3)
    assert a.blocks[0].seq_id and a.blocks[0].seq_count > 2
    assert not ks.drop(sc, a, ks.pose("Together"), 1.5).ok      # it would put the parts back half-way
    back = ks.drop(sc, a, ks.pose("Together"), got.end + 1.0)
    assert back.ok and back.start == pytest.approx(got.end, abs=0.021)
    assert not build(sc, a)


def test_a_drop_takes_the_built_film_out_of_date(crane):
    sc, a = crane
    ks.drop(sc, a, ks.pose("Lifted"), 3.0)
    build(sc, a)
    assert not animation.is_stale(sc)
    ks.preview(sc, a, ks.pose("Home"), 6.0)
    ks.move(sc, a, 0, 3.0)                                      # (nothing moved)
    assert not animation.is_stale(sc)
    ks.drop(sc, a, ks.pose("Home"), 6.0)
    assert animation.is_stale(sc)
    build(sc, a)
    ks.remove(sc, a, 1)
    assert animation.is_stale(sc)


def test_a_thousand_random_edits_on_steps_with_rules(crane):
    """Real steps, some starting after / with another or lasting to the end: after every edit no two steps of a track
    overlap, every state is there at its moment, and what was not touched stands where it stood. Some Builds between."""
    from fresing_render.blender import lead_motions
    from fresing_render.core import lead_motions as lead_core
    from dataclasses import replace
    sc, a = crane
    lead_motions.add(sc, "Boom up", [lead_core.Row("Boom", 0.0, 0.6)], seconds=1.5)
    front, side = cam(sc, "Front"), cam(sc, "Side")
    rng = random.Random(int(os.environ.get("FRESING_KEYS_SEED", 856)))
    counts = {"drop": 0, "move": 0, "remove": 0, "refused": 0, "rule": 0, "built": 0}

    def state():
        got = ks.keys(sc, a)
        r = ks._Read(sc, a)
        spans = list(r.spans.values())
        for i, x in enumerate(spans):
            assert x.role != K.STATE or x.instant or x.f1 > x.f0, x
            for y in spans[i + 1:]:
                assert not K.meet(x, y), (x, y)
        return {k.index: k for k in got}

    for n in range(1000):
        if len(a.blocks) > 24:
            for b in a.blocks:                                  # (the list's own − lets linked steps move: unlink first)
                b.start_rule, b.length_rule = "AT", "OWN"
            a.blocks.remove(rng.randrange(len(a.blocks)))
        if rng.random() < 0.3 and len(a.blocks):               # a step of the list gets a rule that gives its own time
            i = rng.randrange(len(a.blocks))
            b, recs = a.blocks[i], [animation._step_of(x) for x in a.blocks]
            fits = []
            for start in ("AFTER", "WITH", "AT"):
                for length in ("OWN", "WHOLE", "SAME"):
                    tried = T.work_out(recs[:i] + [replace(recs[i], start_rule=start, length_rule=length)] + recs[i + 1:])
                    if (start, length) != ("AT", "OWN") and tried == T.work_out(recs):
                        fits.append((start, length))
            if fits:
                b.start_rule, b.length_rule = rng.choice(fits)
                counts["rule"] += 1
        old = state()
        labels = {i: (k.label, k.track) for i, k in old.items()}
        what = rng.choice(("drop", "drop", "drop", "move", "move", "remove"))
        t = rng.randint(0, 40 * 25) / 25
        if what == "drop":
            thing = rng.choice((lambda: ks.pose(rng.choice(list(POSES))), ks.home, lambda: ks.camera(front),
                                lambda: ks.camera(side, cut=True), lambda: ks.orbit(1.0, 1.0),
                                lambda: ks.joint(sc, "Boom", 0.3), lambda: ks.joint(sc, "Trolley", 0.1),
                                lambda: ks.lead_whole(sc, "Boom up"), lambda: ks.lead_to("Boom up", 40.0),
                                lambda: ks.Thing("WEATHER"), lambda: ks.Thing("MOTOR", {"joint": "Boom"}, 1.0)))()
            got = ks.drop(sc, a, thing, t, rng.choice((None, None, "OWN")))
        elif not old:
            continue
        else:
            i = rng.choice(list(old))
            got = ks.move(sc, a, i, t) if what == "move" else ks.remove(sc, a, i)
        if not got.ok:
            assert got.refused
            counts["refused"] += 1
            assert {i: (k.start, k.end) for i, k in state().items()} == {i: (k.start, k.end) for i, k in old.items()}
            continue
        counts[what] += 1
        new = state()
        # the other steps, in their order: all there, and only those it says stand elsewhere
        rest_new = [new[i] for i in sorted(new) if what == "remove" or i != got.index]
        gone = {got.index} if what == "drop" and got.replaced else {i} if what in ("move", "remove") else set()
        rest_old = [old[k] for k in sorted(old) if k not in gone]
        assert [(k.label, k.track) for k in rest_new if k.kind != "XVIEW"] == \
            [(k.label, k.track) for k in rest_old if k.kind != "XVIEW"], (n, what, labels)
        for x, y in zip(rest_old, rest_new):
            if y.index in got.changed:
                assert (y.start, y.end) == pytest.approx(got.changed[y.index], abs=1e-3), (n, what, y)
                assert x.role != K.STATE or x.end == pytest.approx(y.end, abs=2e-3) or \
                    a.blocks[y.index].length_rule == "WHOLE", (n, what, x, y)
            else:
                assert (x.start, x.end) == pytest.approx((y.start, y.end), abs=2e-3), (n, what, x, y)
        if n % 100 == 99:
            motor = any(k.track[:1] == ("motor",) for k in new.values())      # (a pose stores the motor's joint too)
            assert motor or not [w for w in build(sc, a) if "at the same time" in w], n
            counts["built"] += 1
    assert counts["drop"] > 200 and counts["move"] > 100 and counts["remove"] > 80 and counts["rule"] > 20, counts
    print(counts)


def test_a_pose_and_an_exploded_view(tmp_path):
    """A full pose puts the exploded parts back: the two never overlap, the view's From follows, and both may arrive
    at the same moment."""
    import test_anim_xview as X
    sc = X.load()
    cad = X.places(sc)
    v, exploded = X.make_view(sc)
    states.save_pose(sc, "Together")
    a = X.new_anim(sc)
    a.fps = "25"
    ks.drop(sc, a, ks.view(v.name), 2.0)
    ks.drop(sc, a, ks.view(v.name, 50.0), 6.0)
    assert [(b.xview_from, b.xview_to) for b in a.blocks] == [(0, 100), (100, 50)]
    got = ks.drop(sc, a, ks.pose("Together"), 4.0)              # between them: the later one now comes from 0 %
    assert (got.start, got.end, got.changed) == (2.0, 4.0, {1: (4.0, 6.0)})
    assert [(b.xview_from, b.xview_to) for b in a.blocks[:2]] == [(0, 100), (0, 50)]
    assert not build(sc, a)
    assert X.worst(X.at(sc, 51), exploded) < 1e-5 and X.worst(X.at(sc, 101), cad) < 1e-5
    half = X.view_places(sc, v, 0.5)
    assert X.worst(X.at(sc, 151), half) < 1e-5
    got = ks.drop(sc, a, ks.pose("Together"), 6.0)              # with the view, at the same moment
    assert got.ok and got.start == 4.0 and got.changed == {1: (4.04, 6.0)}, got
    assert not build(sc, a)
    assert X.worst(X.at(sc, 151), half) < 1e-5
    assert ks.move(sc, a, 1, 8.0).ok                            # dragged off the pose it arrived with: from 0 %
    assert (a.blocks[1].xview_from, a.blocks[1].start) == (0, 6.0)
    assert ks.move(sc, a, 1, 6.04).ok and ks.drop(sc, a, ks.view(v.name, 50.0), 6.0).ok
    ks.remove(sc, a, next(k.index for k in ks.keys(sc, a) if k.end == pytest.approx(6.04)))
    assert [(k.kind, round(k.end, 2)) for k in ks.keys(sc, a)] == [("XVIEW", 2.0), ("POSE", 4.0), ("POSE", 6.0),
                                                                  ("XVIEW", 6.0)]
    a.blocks.move(3, 1)
    ks.remove(sc, a, 2)                                         # only the pose that arrives with it is left
    assert a.blocks[1].xview_from == 100
    assert not build(sc, a)
    assert X.worst(X.at(sc, 51), exploded) < 1e-5 and X.worst(X.at(sc, 52), exploded) < 1e-3     # no jump
    assert X.worst(X.at(sc, 151), half) < 1e-5


# ---- what the independent tester found (each failed before)

def camera_at(sc, seconds, name):
    sc.frame_set(1 + int(round(seconds * 25)))
    at = sc.camera.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world.translation
    return (at - cam(sc, name).matrix_world.translation).length < 1e-4


def camera_step(a, mode, camera, start, duration):
    b = a.blocks.add()
    b.kind, b.camera_mode, b.camera, b.start, b.duration = "CAMERA", mode, camera, start, duration
    return b


def test_a_cut_between_two_frames_stays_before_the_move_after_it(crane):
    sc, a = crane
    camera_step(a, "CUT", cam(sc, "Front"), 2.005, 0.0)
    camera_step(a, "MOVE", cam(sc, "Front"), 2.005, 1.995)
    camera_step(a, "MOVE", cam(sc, "Side"), 4.0, 2.0)
    assert ks.remove(sc, a, 1).ok
    assert not build(sc, a)
    assert camera_at(sc, 2.0, "Front") and camera_at(sc, 6, "Side")
    a.blocks.clear()                                            # the cut lower in the list than the move
    camera_step(a, "MOVE", cam(sc, "Side"), 4.0, 2.0)
    camera_step(a, "CUT", cam(sc, "Front"), 2.0, 0.0)
    camera_step(a, "MOVE", cam(sc, "Front"), 2.0, 2.0)
    assert ks.remove(sc, a, 2).ok
    assert not build(sc, a)
    assert camera_at(sc, 6, "Side")


def test_to_the_end_never_runs_over_what_comes_after(crane):
    sc, a = crane
    ks.drop(sc, a, ks.pose("Lifted"), 6.0)
    turn = a.blocks.add()
    turn.kind, turn.camera_mode, turn.length_rule = "CAMERA", "ORBIT", "WHOLE"
    camera_step(a, "CUT", cam(sc, "Side"), 6.0, 0.0)
    animation.resolve_times(a)
    assert turn.duration == 6.0
    got = ks.drop(sc, a, ks.pose("Home"), 10.0)
    assert (a.blocks[1].duration, a.blocks[1].length_rule) == (6.0, "OWN") and "stays where it was" in got.said[0]
    assert ks.drop(sc, a, ks.camera(cam(sc, "Front")), 8.0).ok


def test_a_replaced_key_keeps_nothing_of_the_old_state(crane):
    sc, a = crane
    b = tour._joint_step(a, "Boom", 0.0, 2.0, 0.5)
    b.use_from, b.from_angle, b.name, b.start_rule = False, 0.2, "My lift", "AFTER"
    saw = ks.preview(sc, a, ks.joint(sc, "Boom", 0.3), 2.0)
    got = ks.drop(sc, a, ks.joint(sc, "Boom", 0.3), 2.0)
    assert saw == got and got.replaced and got.said == ["The label “My lift” is gone with the old one"]
    b = a.blocks[0]
    assert len(a.blocks) == 1 and b.use_from and not b.name and b.start_rule == "AFTER"
    assert (b.start, b.duration, round(b.to_angle, 5)) == (0.0, 2.0, 0.3)


def test_a_wrong_setting_leaves_nothing_behind(crane):
    sc, a = crane
    for thing in (ks.Thing("WEATHER", {"wx_preset": "FROGS"}), ks.Thing("POSE", {"nothing": 1}),
                  ks.Thing("CAMERA", {"camera": "Side"}), ks.Thing("WEATHER", {}, float("nan"))):
        for call in (ks.preview, ks.drop):
            with pytest.raises(ValueError):
                call(sc, a, thing, 2.0)
    assert not len(a.blocks)
    assert ks.drop(sc, a, ks.Thing("WEATHER", {"wx_preset": "THUNDERSTORM"}), 2.0).ok
    for t in (float("inf"), float("nan"), 1e9):
        assert ks.drop(sc, a, ks.pose("Home"), t).refused and ks.move(sc, a, 0, t).refused
    assert ks.drop(sc, a, ks.orbit(1.0, 0.0), 2.0).refused == "Camera: it needs a length to play"


def test_taking_the_only_step_off_a_built_film_says_so(crane):
    sc, a = crane
    ks.drop(sc, a, ks.pose("Lifted"), 3.0)
    build(sc, a)
    ks.remove(sc, a, 0)
    assert not len(a.blocks) and animation.is_stale(sc)


def test_a_move_that_stops_says_where(crane):
    sc, a = crane
    ks.drop(sc, a, ks.pose("Lifted"), 3.0)
    ks.drop(sc, a, ks.pose("Home"), 6.0)
    assert ks.preview_move(sc, a, 0, 8.0).said == ["It stops at its neighbour on the time line"]
    assert ks.preview_move(sc, a, 0, 0.0).said[0].startswith("A move needs a moment")
    assert ks.preview_move(sc, a, 0, 4.0).said == []


def test_a_program_is_read_from_where_the_axes_stand(tmp_path):
    """The length at the drop is the one Build works out, and the pose after it starts on the next whole frame."""
    import test_gcode as G
    from mathutils import Vector

    from fresing_render.blender import gcode
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    gcode._CACHE.clear()
    gcode._INFO.clear()
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path)
    assert bpy.ops.fresing.import_step(filepath=G.GANTRY, quality="draft") == {"FINISHED"}
    for name, asm, d in (("Y", "Y.ASM", (0, 1, 0)), ("X", "X.ASM", (1, 0, 0)), ("Z", "Z.ASM", (0, 0, 1))):
        o = G.ob(sc, asm)
        joints.create(sc, "SLIDE", [o], o.matrix_world.translation, Vector(d), name=name)
    G.set_up(sc)
    for name, x in (("Away", 0.15), ("Home", 0.0)):
        joints.set_value(joints.find(sc, "X"), x)
        states.save_pose(sc, name)
    a = sc.fresing.animations.add()
    a.name, a.fps, a.tail = "Program", "25", 0.0
    sc.fresing.animations_index = 0
    path = tmp_path / "run.nc"
    path.write_text("G21 G90 G94\nG1 X30 F1500\nG1 Y20.3\nM30\n")
    ks.drop(sc, a, ks.pose("Away"), 2.0)
    run = ks.drop(sc, a, ks.program(str(path)), 3.0)
    assert run.ok, run.refused
    after = ks.drop(sc, a, ks.pose("Home"), run.end + 2.0)
    assert after.ok and after.start >= run.end - 1e-3
    warnings = build(sc, a)
    assert not [w for w in warnings if "at the same time" in w], warnings
    assert a.blocks[1].start + a.blocks[1].duration == pytest.approx(run.end, abs=2e-3)
    got = ks.drop(sc, a, ks.pose("Home"), 1.0)                  # before the state the program starts from: no word
    assert not [x for x in got.said if "starts from another place" in x]
    got = ks.drop(sc, a, ks.pose("Home"), 2.0)
    assert [x for x in got.said if "starts from another place" in x]


def test_a_drive_plays_its_path_and_is_never_cut(crane):
    from fresing_render.blender import drive as DR, surroundings
    sc, a = crane
    assert ks.drop(sc, a, ks.drive("Nope"), 1.0).refused == "Drive: the drive 'Nope' is gone – pick one"
    thing = surroundings.add_prop(sc, "TOOL_TROLLEY")
    bpy.context.view_layer.update()
    there = DR.add(sc, thing, [(0, 0), (4, 0), (8, 3)]).name
    back = DR.add(sc, thing, [(8, 3), (4, 0), (0, 0)]).name
    ks.drop(sc, a, ks.pose("Lifted"), 3.0)
    got = ks.drop(sc, a, ks.drive(there), 1.0)
    seconds = DR.track_of(sc, DR.get(sc, there), 25).seconds
    assert got.ok and got.role == "PLAY" and got.end - got.start == pytest.approx(seconds, abs=1e-3)
    inside = ks.drop(sc, a, ks.drive(back), 2.0)                 # another path of the same thing
    assert not inside.ok and "plays from 1 s" in inside.refused
    assert ks.drop(sc, a, ks.drive(back), got.end + 0.5).ok
    assert ks.drop(sc, a, ks.pose("Home"), 5.0).ok               # the crane meanwhile: another track
    assert not [w for w in build(sc, a) if "same time" in w or "takes over" in w]      # (its path's own words stay)


def test_a_drop_costs_little(crane):
    """Under 5 ms of its own on a film of 40 steps – and the parts do not count: no pass over the scene (1 – 2 ms with
    25,000 parts, tasks/0856/KEYS-API.md)."""
    import inspect
    import time

    import steady
    sc, a = crane
    names = list(POSES)
    for n in range(40):
        ks.drop(sc, a, ks.pose(names[n % 4]) if n % 2 else ks.camera(cam(sc, "Side")), 1.0 + n)
    side = cam(sc, "Side")
    took = [time.thread_time()]
    for n in range(20):
        ks.drop(sc, a, ks.pose("Lifted") if n % 2 else ks.camera(side), 1.52 + n)
        took.append(time.thread_time())
    best = min(b - a_ for a_, b in zip(took, took[1:]))
    assert steady.scaled(best, steady.yard()) < 0.005, best
    src = inspect.getsource(ks) + inspect.getsource(K)
    for word in (".objects", "children", "Tree(", "by_uid", "view_layer"):
        assert word not in src, word


def test_replacing_a_pose_changes_the_next_real_travel(crane):
    from fresing_render.blender import ops_add_drag
    sc, a = crane
    sc.fresing.bars_view = "STATES"
    joints.find(sc, "Boom").real_turn = 20
    joints.find(sc, "Trolley").real_slide = 3
    for name, t in (("Lifted", 3), ("Home", 8), ("Reached", 14)):
        assert ks.drop(sc, a, ks.pose(name), t).ok
    a.blocks[1].length_rule = "REAL"
    animation.resolve_times(a)
    d = ops_add_drag.held(sc, ("POSE", "Low reach", ""), 3.0)
    assert d.ghost.ok and a.blocks[1].duration == pytest.approx(2.25)
    ghost = {b.index: (b.start, b.end) for b in d.ghost.bars}
    assert d.drop()[0]
    assert ghost[1] == pytest.approx((3, 10.854), abs=0.001)
    assert ghost[2] == pytest.approx((ghost[1][1], 14), abs=0.02)
    assert not build(sc, a)
    for i in (1, 2):
        b = a.blocks[i]
        assert (b.start, b.start + b.duration) == pytest.approx(ghost[i], abs=0.001)
    assert a.blocks[1].length_rule == "REAL"
    near(played(sc, ghost[1][1]), POSES["Home"])
    near(played(sc, 14), POSES["Reached"])


def test_no_room_for_real_travel_leaves_the_old_pose_in_place(crane):
    sc, a = crane
    joints.find(sc, "Boom").real_turn = 20
    joints.find(sc, "Trolley").real_slide = 3
    for name, t in (("Lifted", 3), ("Home", 8), ("Reached", 10)):
        assert ks.drop(sc, a, ks.pose(name), t).ok
    a.blocks[1].length_rule = "REAL"
    animation.resolve_times(a)
    before = bars(sc, a, "motion")
    pose = ks.pose("Low reach")
    why = ks.preview(sc, a, pose, 3).refused
    assert "real speed" in why and ks.preview_all(sc, a, [pose], 3) == why
    assert ks.drop(sc, a, pose, 3).refused == why
    assert bars(sc, a, "motion") == before


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-q"]))
