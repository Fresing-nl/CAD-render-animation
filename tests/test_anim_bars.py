"""Task 0480d (study 0480 picks D + E): the animation's steps as bars on the time line.

The layout without Blender (rows, the hit test, whole frames, Shift's snap), then on the test crane (Blender as a
Python module): a bar dragged moves its step (a step that started "after the one above" starts at a time now), its end
changes its length, both built again at once and the user's own keys carried along (0422's cases), Esc puts it back,
a G-code / Assembly sequence step's length and an instant step's end are refused in words, the scrub of one step holds
the other steps' joints and the camera at the step's start, and the drawing never walks the scene's objects.
"""

import math
import os

import pytest

from fresing_render.core import anim_bars as core

HERE = os.path.dirname(__file__)
CRANE_A = os.path.join(HERE, "data", "test_crane_a.step")
DEG = math.radians


def x_of(t):
    return 40.0 + 50.0 * t                 # 50 px a second, 0 s at x = 40


def bar(i, start, dur, instant=False, with_above=False):
    return core.Bar(i, start, dur, f"Step {i}", instant=instant, with_above=with_above)


# ---------------------------------------------------------------------------
# the layout (no Blender)
# ---------------------------------------------------------------------------

def test_steps_one_after_another_share_a_row_steps_together_get_their_own():
    bars = [bar(0, 0, 2), bar(1, 0, 2, with_above=True), bar(2, 2, 2), bar(3, 3, 1)]
    assert core.rows_of(bars) == [0, 1, 0, 1]


def test_an_instant_step_takes_a_row_of_its_own_at_the_same_moment():
    bars = [bar(0, 1, 0, instant=True), bar(1, 1, 0, instant=True), bar(2, 0, 1)]
    assert core.rows_of(bars) == [0, 1, 0]


def test_the_rows_fit_between_the_frame_numbers_and_the_markers():
    bars = [bar(0, 0, 2), bar(1, 0, 2), bar(2, 2, 1)]
    lay = core.lay_out(bars, x_of, 71.0)
    assert lay.rows == 2 and lay.hidden == 0 and lay.text          # two rows of 9.5 px: names still fit
    top = 71.0 - core.TOP
    for p in lay.placed:
        assert core.BOTTOM <= p.y0 < p.y1 <= top
    p0 = lay.placed[0]
    assert (p0.x0, p0.x1) == (40.0, 140.0)


def test_too_many_rows_are_left_out_and_counted():
    bars = [bar(i, 0, 2) for i in range(10)]           # ten steps at once: ten rows
    lay = core.lay_out(bars, x_of, 71.0)
    assert lay.row_h == core.ROW_MIN and 0 < lay.shown_rows < 10
    assert lay.hidden == 10 - lay.shown_rows and not lay.text


def test_at_200_percent_the_short_time_line_has_no_room():
    lay = core.lay_out([bar(0, 0, 2)], x_of, 71.0, scale=2.0)
    assert lay.placed == [] and lay.hidden == 1


def test_hit_body_end_and_scrub_handle():
    lay = core.lay_out([bar(0, 0, 2), bar(1, 2, 2)], x_of, 71.0)
    p = lay.placed[0]
    y = (p.y0 + p.y1) / 2
    assert core.hit(lay, p.x0 + 3, y)[1] == core.SCRUB
    assert core.hit(lay, p.x0 + 50, y)[1] == core.BODY
    assert core.hit(lay, p.x1 - 2, y)[1] == core.END
    assert core.hit(lay, p.x1 + 3, y)[0].bar.index == 1       # the next bar's handle at the shared edge
    assert core.hit(lay, p.x0 + 50, p.y1 + 3) is None            # above the bars: Blender's
    assert core.hit(lay, 2000, y) is None


def test_a_short_bar_has_no_handle_an_instant_one_no_end():
    lay = core.lay_out([bar(0, 0, 0.4), bar(1, 1, 0, instant=True)], x_of, 71.0)
    short, inst = lay.placed
    y = (short.y0 + short.y1) / 2
    assert not short.has_handle() and core.hit(lay, short.x0 + 2, y)[1] == core.BODY
    assert core.hit(lay, inst.x1, y)[1] == core.BODY


def test_moves_land_on_whole_frames_and_shift_snaps_to_other_steps():
    assert core.moved(1.0, 0.513, 25) == pytest.approx(1.52)
    assert core.moved(1.0, -5.0, 25) == 0.0
    targets = [0.0, 2.0, 4.0]
    # its start near 2 s (6 px off at 50 px a second): Shift puts it on 2 s
    assert core.moved(1.0, 0.88, 25, targets, True, 50.0) == pytest.approx(2.0)
    # its end (1 s long) near 4 s: Shift puts the end there
    assert core.moved(1.0, 1.92, 25, targets, True, 50.0, length=1.0) == pytest.approx(3.0)
    # nothing near: whole frames
    assert core.moved(1.0, 0.48, 25, targets, True, 50.0) == pytest.approx(1.48)


def test_stretch_keeps_whole_frames_at_least_one_frame():
    assert core.stretched(1.0, 2.0, 0.51, 25) == pytest.approx(2.52)
    assert core.stretched(1.0, 2.0, -9.0, 25) == pytest.approx(0.04)
    assert core.stretched(1.0, 2.0, 0.95, 25, [4.0], True, 50.0) == pytest.approx(3.0)


def test_the_hover_line():
    assert core.tip(bar(0, 1, 2)) == "Step 0 · 1.00 s – 3.00 s · lasts 2.00 s"
    assert core.tip(bar(1, 1, 0, instant=True)) == "Step 1 · at 1.00 s"


def test_the_scrub_frame_stays_inside_its_step():
    assert core.frame_in(10, lambda x: x, 20, 40) == 20
    assert core.frame_in(33.4, lambda x: x, 20, 40) == 33
    assert core.frame_in(90, lambda x: x, 20, 40) == 40


# ---------------------------------------------------------------------------
# on the test crane (Blender as a Python module)
# ---------------------------------------------------------------------------

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import anim_bars, animation, build, joints, ops_anim_bars, tour  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture
def scene(tmp_path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path)
    assert bpy.ops.fresing.import_step(filepath=CRANE_A, quality="draft") == {"FINISHED"}
    tour._boom_joint(sc)
    return sc


def lift_ride_back(sc):
    """0: the boom up 0–2 s; 1: a camera riding on the boom with it, as long; 2: the boom down after it."""
    a = sc.fresing.animations.add()
    a.name, a.fps, a.tail = "Bars", "25", 0.0
    sc.fresing.animations_index = len(sc.fresing.animations) - 1
    tour._joint_step(a, "Boom", 0.0, 2.0, DEG(30))
    ride = a.blocks.add()
    ride.kind, ride.camera_mode, ride.cam_blend = "CAMERA", "RIDE", 0.0
    ride.target_uid, ride.target_name = tour._ob(sc, "BOOM")[build.PROP_UID], "BOOM"
    ride.start_rule, ride.length_rule = "WITH", "SAME"
    back = tour._joint_step(a, "Boom", 0.0, 2.0, 0.0)
    back.start_rule = "AFTER"
    animation.resolve_times(a)
    return a


def curve(sc):
    j = joints.find(sc, "Boom")
    return animation._bag(j.motion).fcurves.find(f'["{joints.VALUE}"]', index=0)


def keys(sc):
    return [(round(k.co[0], 3), round(k.co[1], 4)) for k in curve(sc).keyframe_points]


def test_bars_of_the_steps(scene):
    a = lift_ride_back(scene)
    a.blocks_index = 2
    bars = anim_bars.bars_of(scene, a)
    assert [(b.index, b.start, b.duration, b.with_above, b.selected) for b in bars] == [
        (0, 0.0, 2.0, False, False), (1, 0.0, 2.0, True, False), (2, 2.0, 2.0, False, True)]
    a.blocks[1].enabled = False
    assert [b.index for b in anim_bars.bars_of(scene, a)] == [0, 2]


def test_drawing_reads_no_object():
    """The 100k ship's rule: what draws the bars reads the steps list only – never the scene's objects, a part tree
    or a child list (the scrub, a press, may read a joint and the camera)."""
    import inspect
    for fn in (anim_bars.bars_of, anim_bars.layout, anim_bars.hit_at, anim_bars._draw, anim_bars._draw_bars,
               anim_bars._tip, anim_bars.colours):
        src = inspect.getsource(fn)
        for word in (".objects", "children", "Tree(", "users_collection", "selected_"):
            assert word not in src, (fn.__name__, word)


def test_drag_moves_a_step_that_followed_and_builds_again(scene):
    a = lift_ride_back(scene)
    animation.bake(scene, a)
    d = ops_anim_bars.Drag(scene, a, 2, core.BODY, 50.0)
    assert a.blocks_index == 2                          # the press selects the step
    d.to(2.0)                                           # under 3 px: not a drag yet
    assert a.blocks[2].start == 2.0 and a.blocks[2].start_rule == "AFTER"
    d.to(24.0)                                          # 0.48 s = 12 frames later
    text, changed = d.finish()
    b = a.blocks[2]
    assert (b.start, b.start_rule) == (pytest.approx(2.48), "AT") and changed
    assert text.startswith("'Boom' starts at 2.48 s (it started after the one above)") and "built again" in text
    assert keys(scene)[-1][0] == 113.0 and not animation.is_stale(scene)


def test_a_new_length_carries_the_users_key_along(scene):
    """0422's case through a bar: the user's changed key at the lift's end goes with the end."""
    a = lift_ride_back(scene)
    animation.bake(scene, a)
    fc = curve(scene)
    k = next(k for k in fc.keyframe_points if k.co[0] == 51.0)
    mine = k.co[1] - 0.05
    k.co[1] = k.handle_left[1] = k.handle_right[1] = mine
    d = ops_anim_bars.Drag(scene, a, 0, core.END, 50.0)
    d.to(24.0)
    text, _changed = d.finish()
    assert a.blocks[0].duration == pytest.approx(2.48) and a.blocks[1].duration == pytest.approx(2.48)
    assert a.blocks[2].start == pytest.approx(2.48)       # "after the one above" followed
    got = keys(scene)
    assert (63.0, pytest.approx(round(mine, 4), abs=1e-4)) in got, (got, text)
    assert 51.0 not in [f for f, _v in got]


def test_a_rule_length_becomes_its_own_time(scene):
    a = lift_ride_back(scene)
    d = ops_anim_bars.Drag(scene, a, 1, core.END, 50.0)
    d.to(-24.0)
    text, _changed = d.finish()
    assert (a.blocks[1].length_rule, a.blocks[1].duration) == ("OWN", pytest.approx(1.52))
    assert "(it lasted as the one above)" in text and "built again" not in text      # not built: nothing to build


def test_esc_puts_it_back(scene):
    a = lift_ride_back(scene)
    a.blocks_index = 0
    d = ops_anim_bars.Drag(scene, a, 2, core.BODY, 50.0)
    d.to(60.0)
    assert a.blocks[2].start != 2.0
    d.cancel()
    b = a.blocks[2]
    assert (b.start, b.start_rule, a.blocks_index) == (2.0, "AFTER", 0)


def test_esc_on_a_built_animation_leaves_it_built(scene):
    """The real app found it: after Esc the steps were back, but the animation still counted as changed since Build,
    so the scrub handle showed the plain frame (the riding camera moved too)."""
    a = lift_ride_back(scene)
    animation.bake(scene, a)
    assert not animation.is_stale(scene)
    d = ops_anim_bars.Drag(scene, a, 0, core.END, 50.0)
    d.to(24.0)
    assert animation.is_stale(scene)
    d.cancel()
    assert not animation.is_stale(scene) and a.blocks[0].duration == 2.0
    animation.timing_changed(scene, a.blocks[0])                   # changed before the press: Esc keeps that
    d = ops_anim_bars.Drag(scene, a, 0, core.END, 50.0)
    d.to(24.0)
    d.cancel()
    assert animation.is_stale(scene)


def test_lengths_that_are_not_the_steps_own_are_refused_in_words(scene):
    a = lift_ride_back(scene)
    for kind, words in (("GCODE", "A G-code step lasts as its program"),
                        ("SEQUENCE", "An Assembly sequence lasts as its parts")):
        b = a.blocks.add()
        b.kind, b.start, b.duration = kind, 5.0, 2.0
        d = ops_anim_bars.Drag(scene, a, len(a.blocks) - 1, core.END, 50.0)
        d.to(40.0)
        text, _changed = d.finish()
        assert text.startswith(words) and a.blocks[-1].duration == 2.0
        a.blocks.remove(len(a.blocks) - 1)
    b = a.blocks.add()
    b.kind, b.target_name, b.start = "SHOW", "BOOM", 1.0
    d = ops_anim_bars.Drag(scene, a, len(a.blocks) - 1, core.END, 50.0)
    assert "has no length" in d.problem


def test_scrub_shows_only_this_steps_motion(scene):
    a = lift_ride_back(scene)
    animation.bake(scene, a)
    cam = bpy.data.objects[animation.ANIM_CAMERA]
    j = joints.find(scene, "Boom")
    s = anim_bars.Scrub(scene, a, 0)
    assert s.mode == "motion" and (s.first, s.last) == (1, 51)
    s.show(1)
    at = cam.matrix_world.copy()
    s.show(26)
    assert 5.0 < math.degrees(joints.get_value(j)) < 25.0
    s.show(99)                                          # held inside the step
    assert scene.frame_current == 51 and math.degrees(joints.get_value(j)) == pytest.approx(30.0, abs=0.01)
    assert (cam.matrix_world.translation - at.translation).length < 1e-6
    s.end(keep=False)
    assert scene.frame_current == 1


def test_scrub_holds_the_other_joint_steps(scene):
    """The camera step's scrub: the boom (moved by the lift beside it) stays at the step's start."""
    a = lift_ride_back(scene)
    a.blocks[1].start_rule = "AT"
    a.blocks[1].start = 0.4                              # the camera starts when the boom is on its way
    animation.bake(scene, a)
    j = joints.find(scene, "Boom")
    s = anim_bars.Scrub(scene, a, 1)
    assert s.mode == "motion" and [n for n, _v in s.holds] == ["Boom"]
    s.show(s.first)
    v0 = joints.get_value(j)
    s.show(s.last)
    assert joints.get_value(j) == pytest.approx(v0, abs=1e-6)
    s.end(keep=True)
    assert joints.get_value(j) != pytest.approx(v0, abs=1e-3)       # released: the whole animation again


def test_scrub_before_a_build_is_the_plain_frame(scene):
    a = lift_ride_back(scene)
    s = anim_bars.Scrub(scene, a, 2)
    assert s.mode == "frame" and (s.first, s.last) == (51, 101)
    s.show(70)
    assert scene.frame_current == 70
    animation.bake(scene, a)
    a.blocks[0].duration = 3.0                           # built, then changed: the keys are old
    assert anim_bars.Scrub(scene, a, 0).mode == "frame"
    d = ops_anim_bars.Drag(scene, a, 2, core.SCRUB, 50.0)
    assert "Build & play to see only its motion" in d.said()


def test_the_toggle(scene):
    assert scene.fresing.anim_bars
    a = lift_ride_back(scene)
    scene.fresing.anim_bars = False
    assert not anim_bars.is_on(scene)
    assert anim_bars.anim_of(scene) == a


def test_a_hand_key_makes_the_drop_ask_for_build(scene):
    """0527: a Build that would move keys set with I asks first, so the drop does not build by itself."""
    a = lift_ride_back(scene)
    animation.bake(scene, a)
    j = joints.find(scene, "Boom")
    scene.frame_set(80)
    joints.set_value(j, DEG(10))
    ok, _msg = animation.set_hand_key(scene, j)
    assert ok
    d = ops_anim_bars.Drag(scene, a, 0, core.END, 50.0)    # the lift longer: the boom's way down (and the key) later
    d.to(24.0)
    text, _changed = d.finish()
    assert "Build & play to carry your own keys along" in text and animation.is_stale(scene)
