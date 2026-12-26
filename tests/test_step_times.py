"""Task 0480b: animation steps that start together and last the whole animation (study 0480 pick A).

Pure Python (``core/step_times.py``): a table of steps -> starts and lengths, the steps that cannot be worked out, old
steps unchanged. Blender as a Python module, test crane: an old project keeps every step where it was, the + gives a
new step "After the one above" and the first free joint, a riding camera "With the one above" + "The whole animation"
follows a longer lift and keeps the user's own camera key (the 0422 rule), "Start scene" lists the newest scene first.
"""

import os

import pytest

from fresing_render.core import step_times as st
from fresing_render.core.step_times import AFTER, AT, SAME, WHOLE, WITH, Step


def times(steps):
    return [(t.start, t.duration) for t in st.work_out(steps)]


# ---------------------------------------------------------------------------
# the rules, pure Python
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("steps, want", [
    # old steps (no rules set): exactly their typed values, overlaps and gaps included
    ([Step(0, 2), Step(1, 3), Step(7, 1)], [(0, 2), (1, 3), (7, 1)]),
    # after the one above: one after the other; the first at 0 whatever was typed
    ([Step(5, 2, AFTER), Step(0, 3, AFTER), Step(0, 1, AFTER)], [(0, 2), (2, 3), (5, 1)]),
    # with the one above: together
    ([Step(0, 2, AFTER), Step(0, 3, AFTER), Step(9, 1, WITH)], [(0, 2), (2, 3), (2, 1)]),
    # at a time between rule steps: the next one follows it
    ([Step(0, 2, AFTER), Step(10, 1, AT), Step(0, 2, AFTER)], [(0, 2), (10, 1), (11, 2)]),
    # as long as the one above
    ([Step(0, 4, AFTER), Step(0, 1, WITH, SAME)], [(0, 4), (0, 4)]),
    # the whole animation: to the end of the last other step, wherever it is in the list
    ([Step(0, 2, AFTER), Step(0, 1, WITH, WHOLE), Step(0, 3, AFTER)], [(0, 2), (0, 5), (2, 3)]),
    # a whole-animation step is no "one above": the step under it follows the lift above it
    ([Step(0, 2, AFTER), Step(0, 1, WITH, WHOLE), Step(0, 1, AFTER, SAME)], [(0, 2), (0, 4), (2, 2)]),
    # a step that is off is no "one above" either, and its end does not count for the whole animation
    ([Step(0, 2, AFTER), Step(0, 9, AFTER, enabled=False), Step(0, 1, AFTER), Step(0, 0, AT, WHOLE)],
     [(0, 2), (2, 9), (2, 1), (0, 3)]),
    # instant steps (Show, Cut to) have no length; a step after one starts where it is
    ([Step(0, 2, AFTER), Step(0, 5, AFTER, WHOLE, instant=True), Step(0, 1, AFTER)], [(0, 2), (2, 0), (2, 1)]),
    # a G-code program's length is its own time, whatever the rule says
    ([Step(0, 12.5, AFTER, WHOLE, own_length=True), Step(0, 1, WITH, WHOLE)], [(0, 12.5), (0, 12.5)]),
])
def test_the_rules_work_out_every_time(steps, want):
    assert times(steps) == [(float(a), float(b)) for a, b in want]


def test_a_longer_program_carries_the_whole_animation_and_the_steps_after_it():
    steps = [Step(0, 10, AFTER, own_length=True), Step(0, 1, WITH, WHOLE), Step(0, 2, AFTER)]
    assert times(steps) == [(0, 10), (0, 12), (10, 2)]
    steps[0].duration = 15.0
    assert times(steps) == [(0, 15), (0, 17), (15, 2)]


def test_what_cannot_be_worked_out_keeps_its_own_time_and_says_why():
    only = st.work_out([Step(0, 3, AFTER, WHOLE)])
    assert (only[0].start, only[0].duration, only[0].problem) == (0, 3, st.NO_OTHER)
    late = st.work_out([Step(0, 2, AFTER), Step(5, 4, AT, WHOLE)])
    assert (late[1].start, late[1].duration, late[1].problem) == (5, 4, st.AFTER_END)
    first = st.work_out([Step(0, 3, AFTER, SAME)])
    assert (first[0].duration, first[0].problem) == (3, st.NO_ABOVE)
    assert not any(t.problem for t in st.work_out([Step(0, 2, AFTER), Step(0, 1, WITH, WHOLE)]))


def test_no_rule_can_depend_on_itself():
    """Every mix of rules on a few steps is worked out (no loop, no error), and a step only reads the steps above it:
    a change under a step never moves it – unless it lasts the whole animation."""
    import itertools
    rules = [(s, ln) for s in st.START_RULES for ln in st.LENGTH_RULES]
    for combo in itertools.product(rules, repeat=3):
        steps = [Step(1.0 + i, 2.0 + i, s, ln) for i, (s, ln) in enumerate(combo)]
        before = st.work_out(steps)
        steps[-1].duration += 5.0
        after = st.work_out(steps)
        for k in range(len(steps) - 1):
            if st.length_rule_of(steps[k]) != WHOLE:
                assert (before[k].start, before[k].duration) == (after[k].start, after[k].duration), combo


def test_follows_says_which_typed_values_are_worked_out():
    assert st.follows(Step()) == (False, False)
    assert st.follows(Step(start_rule=WITH, length_rule=WHOLE)) == (True, True)
    assert st.follows(Step(start_rule=AT, length_rule=SAME, instant=True)) == (False, False)
    assert st.follows(Step(start_rule="??", length_rule="??")) == (False, False)      # unknown: as typed


# ---------------------------------------------------------------------------
# in Blender (bpy module): test crane
# ---------------------------------------------------------------------------

HERE = os.path.dirname(__file__)
CRANE_A = os.path.join(HERE, "data", "test_crane_a.step")


@pytest.fixture(scope="module")
def addon():
    bpy = pytest.importorskip("bpy")
    import addon_utils

    import fresing_render
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield bpy
    fresing_render.unregister()


@pytest.fixture
def scene(addon, tmp_path):
    import addon_utils
    bpy = addon
    from fresing_render.blender import tour
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path)
    assert bpy.ops.fresing.import_step(filepath=CRANE_A, quality="draft") == {"FINISHED"}
    tour._boom_joint(sc)
    return sc


def _new_anim(bpy, sc):
    from fresing_render.blender import animation
    assert bpy.ops.fresing.anim_add() == {"FINISHED"}
    a = animation.active(sc)
    a.fps, a.tail = "25", 0.0
    return a


def test_an_old_project_keeps_every_step_where_it_was(scene, addon, tmp_path):
    """Steps saved without the rules (every project before this task – Blender does not store a default) read "At a
    time" + "Its own time", and nothing moves: not when the file opens, not when a step changes, not at Build."""
    bpy = addon
    from fresing_render.blender import animation, tour
    sc = scene
    a = sc.fresing.animations.add()
    a.name, a.fps, a.tail = "Old", "25", 0.0
    tour._joint_step(a, "Boom", 1.0, 2.0, 0.5)
    tour._joint_step(a, "Boom", 0.5, 4.0, 0.0)                    # overlapping, out of order: as it was saved
    sc.fresing.animations_index = len(sc.fresing.animations) - 1
    path = str(tmp_path / "old.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    a = sc.fresing.animations["Old"]
    assert [(b.start_rule, b.length_rule) for b in a.blocks] == [("AT", "OWN")] * 2
    want = [(1.0, 2.0), (0.5, 4.0)]
    a.blocks[0].easing = "LINEAR"                                # a change goes through timing_changed
    assert not animation.resolve_times(a)
    assert [(b.start, b.duration) for b in a.blocks] == want
    r = animation.bake(sc, a)
    assert [(b.start, b.duration) for b in a.blocks] == want and r["frames"] == animation.frame_of(a, 4.5)


def test_the_plus_gives_after_the_one_above_and_the_first_free_joint(scene, addon):
    bpy = addon
    from fresing_render.blender import joints, tour
    sc = scene
    s = sc.fresing
    a = _new_anim(bpy, sc)
    trolley = tour._ob(sc, "TROLLEY")
    tj = joints.create(sc, "SLIDE", [trolley], (0, 0, 0), (1, 0, 0), name="Trolley")
    s.joints_index = list(s.joints).index(tj)                    # 4 Motion's selected joint: the trolley …
    assert bpy.ops.fresing.block_add(kind="JOINT") == {"FINISHED"}
    assert bpy.ops.fresing.block_add(kind="JOINT") == {"FINISHED"}
    assert bpy.ops.fresing.block_add(kind="JOINT") == {"FINISHED"}
    b1, b2, b3 = a.blocks
    assert (b1.joint, b2.joint, b3.joint) == ("Boom", "Trolley", "Trolley")  # … but first the joint no step moves
    assert all(b.start_rule == "AFTER" and b.length_rule == "OWN" for b in a.blocks)
    assert [(b.start, b.duration) for b in a.blocks] == [(0.0, 2.0), (2.0, 2.0), (4.0, 2.0)]
    b1.duration = 3.0                                            # the steps under it follow at once
    assert [b.start for b in a.blocks] == [0.0, 3.0, 5.0]
    a.blocks_index = 2
    assert bpy.ops.fresing.block_move(direction="UP") == {"FINISHED"}
    a.blocks[1].duration = 1.0
    assert [b.start for b in a.blocks] == [0.0, 3.0, 4.0]
    a.blocks[1].enabled = False                                  # a step that is off is skipped
    assert a.blocks[2].start == 3.0
    a.blocks[1].enabled = True
    a.blocks_index = 0
    assert bpy.ops.fresing.block_remove() == {"FINISHED"}
    assert [b.start for b in a.blocks] == [0.0, 1.0]


def test_a_riding_camera_lasts_the_whole_lift_and_keeps_your_own_key(scene, addon):
    """The owner's check: a camera Ride along step "With the one above" + "The whole animation"; the lift made longer
    -> the camera's keys run to its new end, and a key the user changed on the camera stays (task 0422)."""
    bpy = addon
    from fresing_render.blender import animation, build, tour
    sc = scene
    a = _new_anim(bpy, sc)
    assert bpy.ops.fresing.block_add(kind="JOINT") == {"FINISHED"}
    assert bpy.ops.fresing.block_add(kind="CAMERA") == {"FINISHED"}
    lift, cam = a.blocks
    cam.camera_mode, cam.cam_blend = "RIDE", 0.0
    cam.target_uid, cam.target_name = tour._ob(sc, "BOOM")[build.PROP_UID], "BOOM"
    cam.start_rule, cam.length_rule = "WITH", "WHOLE"
    assert (cam.start, cam.duration) == (0.0, 2.0)
    r = animation.bake(sc, a)
    assert r["frames"] == 51, r
    ob = bpy.data.objects[animation.ANIM_CAMERA]
    fc = animation._bag(ob).fcurves.find("location", index=2)
    assert fc.keyframe_points[-1].co[0] == 51.0
    mine = fc.keyframe_points[0].co[1] + 0.5                    # the user lifts the camera's first key
    k = fc.keyframe_points[0]
    k.co[1] = k.handle_left[1] = k.handle_right[1] = mine
    fc.update()
    lift.duration = 3.0                                          # the lift gets longer: the camera follows at once
    assert (cam.start, cam.duration) == (0.0, 3.0)
    assert animation.is_stale(sc)                                # … as a typed change does (task 0422)
    r = animation.bake(sc, a)
    assert r["frames"] == 76, r
    fc = animation._bag(ob).fcurves.find("location", index=2)
    assert fc.keyframe_points[-1].co[0] == 76.0                  # the camera rides to the new end
    assert fc.keyframe_points[0].co[1] == pytest.approx(mine, abs=1e-5)
    assert any("Kept your own change" in w for w in r["warnings"]), r


def test_start_scene_lists_the_scene_made_last_first(scene, addon):
    bpy = addon
    from fresing_render.blender import states
    sc = scene
    a = _new_anim(bpy, sc)
    states.save_shot(sc, "First")
    states.save_shot(sc, "Second")
    from fresing_render.blender import props
    names = [it[1] for it in props._start_shot_items(a, bpy.context)]
    assert names == ["As the model is now", "Second", "First"]
    assert a.start_shot_pick == "NONE"
    a.start_shot = "First"
    assert a.start_shot_pick == "S1"
    a.start_shot_pick = "S0"
    assert a.start_shot == "Second"
    a.start_shot_pick = "NONE"
    assert a.start_shot == ""


def test_the_poses_hint_and_the_crane_lesson_say_the_same(addon):
    """Task 0480c (O1) took the Poses box's Explode and its hint out: the box and the crane lesson's step both send the
    user to the Exploded views window (0480b's check of the old hint, kept for the new words)."""
    import inspect

    from fresing_render.blender import lesson, ui_motion
    src = inspect.getsource(ui_motion.FRESING_PT_poses)          # (its draw is wrapped by panels.install)
    assert '"fresing.xv_window", "Exploded views…"' in src and "as a pose" not in src
    assert '"fresing.explode"' not in src
    step = next(x for x in lesson.LESSONS["crane"].steps if x.function == "poses.exploded_views")
    assert "Exploded views…" in step.say and step.point["button"] == "fresing.xv_window"


def test_to_the_end_of_the_film_from_exactly_its_end():
    """Task 0856g: stored in 32 bits the film's end read 0.01 ms after the step's start: the step got length 0."""
    from fresing_render.core import step_times as T
    steps = [T.Step(1.0, 4.00001, "AT", "OWN"), T.Step(5.0, 1.5, "AT", "WHOLE")]
    got = T.work_out(steps)[1]
    assert got.duration == 1.5 and got.problem == T.AFTER_END
