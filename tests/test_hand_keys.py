"""Task 0527 (user tests M1, M4; B4 P4, B5 P7): the animator's own keys and "Show its keys".

On the test crane (tests/data), Blender as a Python module: I (the Key button and the key's own function) on the
boom's value while "Boom up" is built sets a key at the playhead that plays at once and that Build keeps on top of the
steps' keys; a step that gets another time takes it along, and the Build button asks first; Stop animation keeps it,
Forget lets it go; Alt+I takes one away; keys changed in the Graph Editor are still kept (task 0387/0422); Show its
keys shows the boom's helper for the Graph Editor and selects its parts; a project without hand keys builds as before.
"""

import json
import math
import os

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, joints, ops_motion, tour, ui_motion  # noqa: E402
from fresing_render.core import hand_keys as HK  # noqa: E402

HERE = os.path.dirname(__file__)
CRANE_A = os.path.join(HERE, "data", "test_crane_a.step")
DEG = math.radians
VALUE = f'["{joints.VALUE}"]'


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


def boom(sc):
    return joints.find(sc, "Boom")


def boom_up(sc, start=0.0):
    a = sc.fresing.animations.add()
    a.name, a.fps, a.tail = "Boom up", "25", 0.0
    tour._joint_step(a, "Boom", start, 2.0, DEG(30))
    return a


def curve(sc):
    cb = animation._bag(boom(sc).motion)
    return cb.fcurves.find(VALUE, index=0)


def at(sc, f):
    sc.frame_set(f)
    return joints.get_value(boom(sc))


def key(sc, frame, value, delete=False):
    """What I does with the mouse over the boom's value: drag it there first, then the key."""
    sc.frame_set(frame)
    if not delete:
        boom(sc).motion[joints.VALUE] = value
    return animation.set_hand_key(sc, boom(sc), delete=delete)


def test_i_keys_the_built_animation_and_build_keeps_it(scene):
    sc = scene
    a = boom_up(sc, start=0.0)                    # frames 1 … 51
    assert not animation.bake(sc, a)["warnings"]
    ok, msg = key(sc, 20, DEG(5))                 # inside the move: the boom dips
    assert ok and "frame 20" in msg and "5.0°" in msg, msg
    assert at(sc, 20) == pytest.approx(DEG(5), abs=1e-4)          # plays at once, also after a frame change
    assert at(sc, 21) != pytest.approx(DEG(5), abs=1e-3)
    assert animation.edited_text(sc) == ""         # not taken for a change in the Graph Editor
    assert animation.hand_keys_of(sc, "Boom up", boom(sc)) == [[20.0, pytest.approx(DEG(5))]]
    shown = [(round(k.co[0], 3), round(k.co[1], 5), k.interpolation) for k in curve(sc).keyframe_points]
    r = animation.bake(sc, a)                      # Build again: the same keys, nothing to say
    assert not r["warnings"], r
    again = [(round(k.co[0], 3), round(k.co[1], 5), k.interpolation) for k in curve(sc).keyframe_points]
    assert again == shown
    assert at(sc, 20) == pytest.approx(DEG(5), abs=1e-4)
    assert at(sc, 51) == pytest.approx(DEG(30), abs=1e-4)         # the step's own end is kept
    # Stop animation keeps it (the animation's own work); the next Build lays it again
    animation.clear_keys(sc, forget=True)
    assert animation.kept_edits(sc, "Boom up") == ["joint 'Boom'"]
    animation.bake(sc, a)
    assert at(sc, 20) == pytest.approx(DEG(5), abs=1e-4)
    # the operator says it too and Forget lets it go
    animation.clear_keys(sc, forget=True)
    with bpy.context.temp_override(scene=sc):
        assert bpy.ops.fresing.anim_forget(name="Boom up") == {"FINISHED"}
    assert animation.hand_store(sc) == {}
    animation.bake(sc, a)
    assert at(sc, 20) != pytest.approx(DEG(5), abs=1e-3)


def test_a_key_where_the_joint_holds_still_runs_smoothly_into_it(scene):
    sc = scene
    a = boom_up(sc, start=2.0)                     # holds at 0 until frame 51
    animation.bake(sc, a)
    key(sc, 30, DEG(10))
    v = [at(sc, f) for f in range(1, 52)]
    assert v[29] == pytest.approx(DEG(10), abs=1e-4)
    assert max(abs(b - c) for b, c in zip(v, v[1:])) < DEG(3)      # no jump into the key or out of it
    animation.bake(sc, a)
    assert [at(sc, f) for f in range(1, 52)] == pytest.approx(v, abs=1e-5)


def test_alt_i_takes_a_key_away(scene):
    sc = scene
    a = boom_up(sc)
    animation.bake(sc, a)
    key(sc, 20, DEG(5))
    key(sc, 40, DEG(25))
    ok, msg = key(sc, 20, None, delete=True)
    assert ok and "gone" in msg
    assert [f for f, _v in animation.hand_keys_of(sc, "Boom up", boom(sc))] == [40.0]
    assert not key(sc, 33, None, delete=True)[0]                   # no key of yours there
    animation.bake(sc, a)
    assert at(sc, 40) == pytest.approx(DEG(25), abs=1e-4)
    assert not any(abs(k.co[0] - 20) < 1e-6 for k in curve(sc).keyframe_points)


def test_a_retimed_step_takes_the_key_along_and_build_asks_first(scene):
    sc = scene
    a = boom_up(sc, start=1.0)                     # frames 26 … 76 (1 s = 25 frames)
    animation.bake(sc, a)
    key(sc, 51, DEG(20))                           # halfway through the move
    assert animation.hand_moves(sc, a) == []
    a.blocks[0].start = 2.0                        # the step starts a second later: frames 51 … 101
    lines = animation.hand_moves(sc, a)
    assert lines == ["joint 'Boom': your key at frame 51 → 76 (its step got another time)"], lines
    r = animation.bake(sc, a)
    assert any("Moved your own key of joint 'Boom'" in w and "51 → 76" in w for w in r["warnings"]), r
    assert at(sc, 76) == pytest.approx(DEG(20), abs=1e-4)
    assert animation.hand_moves(sc, a) == []      # moved for good: the next Build has nothing to say
    # a joint that is gone: said before, and its keys go at the Build
    store = animation.hand_store(sc)
    entry = next(iter(store["Boom up"].values()))
    entry["name"] = "Gone"
    store["Boom up"] = {"nobody": entry}
    animation._hand_write(sc, store)
    assert "not in the project any more" in animation.hand_moves(sc, a)[0]
    r = animation.bake(sc, a)
    assert any("are let go" in w for w in r["warnings"]), r
    assert animation.hand_store(sc) == {}


def test_the_build_button_asks_only_when_keys_move(scene):
    sc = scene
    a = boom_up(sc, start=1.0)
    animation.bake(sc, a)
    key(sc, 51, DEG(20))
    asked, built = [], []

    class Op:                                      # the operator's invoke, with a stand-in for the window's question
        def execute(self, context):
            built.append(1)
            return {"FINISHED"}

    class WM:
        def invoke_confirm(self, op, event, **kw):
            asked.append(kw["message"])
            return {"RUNNING_MODAL"}

    ctx = type("C", (), {"scene": sc, "window_manager": WM()})()
    invoke = ops_motion.FRESING_OT_anim_build.invoke
    ops_motion._active_anim, keep = (lambda c: a), ops_motion._active_anim
    try:
        assert invoke(Op(), ctx, None) == {"FINISHED"} and built and not asked     # nothing moves: no question
        a.blocks[0].start = 2.0
        assert invoke(Op(), ctx, None) == {"RUNNING_MODAL"} and len(built) == 1
        assert "51 → 76" in asked[0] and "Ctrl+Z" in asked[0]
    finally:
        ops_motion._active_anim = keep


def test_graph_editor_changes_are_still_kept_beside_hand_keys(scene):
    sc = scene
    a = boom_up(sc)
    animation.bake(sc, a)
    fc = curve(sc)
    last = fc.keyframe_points[-1]
    f_last = int(round(last.co[0]))
    last.co[1] = 0.444                              # 0387: a key dragged in the Graph Editor
    last.handle_left[1] = last.handle_right[1] = 0.444
    key(sc, 20, DEG(5))                             # and a key of one's own on the same curve
    r = animation.bake(sc, a)
    assert any("Kept your own change" in w for w in r["warnings"]), r
    assert not any(w.startswith(animation.LOST_LINE) for w in r["warnings"]), r
    assert at(sc, f_last) == pytest.approx(0.444, abs=1e-4)
    assert at(sc, 20) == pytest.approx(DEG(5), abs=1e-4)


def test_a_joint_no_step_moves_gets_a_curve_and_keeps_it(scene):
    sc = scene
    a = sc.fresing.animations.add()
    a.name, a.fps, a.tail = "Still", "25", 0.0
    tour._joint_step(a, "Boom", 0.0, 2.0, 0.0)      # the boom goes nowhere … then the key
    other = joints.create(sc, "ROTATE", [tour._ob(sc, "COVER")],
                          bpy.context.scene.cursor.location.copy(), __import__("mathutils").Vector((0, 0, 1)),
                          name="Spare")
    assert other is not None
    animation.bake(sc, a)
    j = joints.find(sc, "Spare")
    sc.frame_set(30)
    j.motion[joints.VALUE] = DEG(15)
    assert animation.set_hand_key(sc, j)[0]
    sc.frame_set(30)
    assert joints.get_value(j) == pytest.approx(DEG(15), abs=1e-4)
    sc.frame_set(1)
    assert joints.get_value(j) == pytest.approx(0.0, abs=1e-6)
    animation.bake(sc, a)
    sc.frame_set(30)
    assert joints.get_value(j) == pytest.approx(DEG(15), abs=1e-4)


def test_show_its_keys_shows_the_boom_curve_and_selects_its_parts(scene):
    sc = scene
    a = boom_up(sc)
    with bpy.context.temp_override(scene=sc):
        assert bpy.ops.fresing.joint_keys.poll() is False          # not built: greyed, says why
    animation.bake(sc, a)
    with bpy.context.temp_override(scene=sc):
        assert bpy.ops.fresing.joint_keys(joint="Boom") == {"FINISHED"}
    m = boom(sc).motion
    assert ops_motion.SHOWN_KEYS[0] == "Boom"
    assert m.select_get() and bpy.context.view_layer.objects.active == m
    assert any(o.select_get() for o in joints.moved_objects(sc, boom(sc)))
    animation.clear_keys(sc, forget=True)
    assert m.hide_get() or m.hide_viewport                            # hidden again when the Build comes off


def test_show_its_keys_puts_the_timeline_back(scene):
    """Task 0558 (0550 row 7): the timeline strip turned into the Graph Editor comes back – Show its keys pressed again,
    Esc (graph_back), and Blender's own Back to Previous (the app's watcher sees the window back from full screen)."""
    sc = scene
    a = boom_up(sc)
    animation.bake(sc, a)
    screen = bpy.context.screen
    strip = next(x for x in screen.areas if x.type == "DOPESHEET_EDITOR")
    ptr = strip.as_pointer()                 # its size changes with its type

    def kind():
        return next(x.ui_type for x in screen.areas if x.as_pointer() == ptr)

    assert kind() == "TIMELINE"
    with bpy.context.temp_override(scene=sc):
        assert bpy.ops.fresing.joint_keys(joint="Boom") == {"FINISHED"}
    assert kind() == "FCURVES"
    with bpy.context.temp_override(scene=sc):                    # pressed again: the timeline is back
        assert bpy.ops.fresing.joint_keys(joint="Boom") == {"FINISHED"}
    assert kind() == "TIMELINE" and not ops_motion._TURNED_FROM
    with bpy.context.temp_override(scene=sc):                    # Blender's Back to Previous: the watcher
        assert bpy.ops.fresing.joint_keys(joint="Boom") == {"FINISHED"}
    assert kind() == "FCURVES"
    assert not screen.show_fullscreen
    assert ops_motion._watch() is None
    assert kind() == "TIMELINE"
    with bpy.context.temp_override(scene=sc):                    # Esc in the Graph Editor
        assert bpy.ops.fresing.joint_keys(joint="Boom") == {"FINISHED"}
    graph = next(x for x in screen.areas if x.type == "GRAPH_EDITOR")
    region = next(r for r in graph.regions if r.type == "WINDOW")
    with bpy.context.temp_override(area=graph, region=region):
        assert bpy.ops.fresing.graph_back.poll()
        assert bpy.ops.fresing.graph_back() == {"FINISHED"}
    assert kind() == "TIMELINE"
    animation.clear_keys(sc, forget=True)


def test_the_panel_has_the_field_and_the_key_row_while_built(scene):
    sc = scene
    a = boom_up(sc)
    animation.bake(sc, a)

    class Layout:
        def __init__(self, log):
            self.log, self.enabled, self.active, self.alert, self.scale_y = log, True, True, False, 1.0

        def row(self, **_k):
            return Layout(self.log)

        def prop(self, owner, path, text="", **_k):
            self.log.append(("prop", path))

        def operator(self, idname, text="", **_k):
            self.log.append(("op", idname, text))
            return type("P", (), {})()

        def label(self, text="", **_k):
            self.log.append(("label", text))

    log = []
    ui_motion._value_row(Layout(log), boom(sc), "Angle")
    assert ("prop", VALUE) in log                                   # a field again while built (I works on it)
    log = []
    with bpy.context.temp_override(scene=sc):
        ui_motion.key_row(Layout(log), bpy.context, boom(sc))
    ops = [x[1] for x in log if x[0] == "op"]
    assert ops.count("fresing.joint_key") == 2 and "fresing.joint_keys" in ops


def test_old_projects_without_hand_keys_build_as_before(scene):
    sc = scene
    a = boom_up(sc)
    animation.bake(sc, a)
    before = [tuple(k.co) for k in curve(sc).keyframe_points]
    assert HK.KEY not in sc
    sc[HK.STEP_WINDOWS] = "not json"               # a broken record is no error either
    del a.blocks[0][HK.STEP_ID]                    # a step from before task 0527: no id yet
    r = animation.bake(sc, a)
    assert not r["warnings"], r
    assert [tuple(k.co) for k in curve(sc).keyframe_points] == before
    assert json.loads(sc[HK.STEP_WINDOWS])["Boom up"]


def test_the_key_lock_lets_i_pass_over_a_joint_value_only(scene, monkeypatch):
    """Found by the real-app test: outside Full access the lock's own I ("keyframe on a setting") came first in
    Blender's merged keymap and swallowed the app's I. Over a joint's value field it now steps aside – not in the
    Client view, and nowhere else."""
    from types import SimpleNamespace

    from fresing_render.blender import lock
    sc = scene
    over = SimpleNamespace(scene=sc, property=(boom(sc).motion, VALUE, -1), area=None, window=None)
    elsewhere = SimpleNamespace(scene=sc, property=(sc.fresing, "anim_baked", -1), area=None, window=None)
    monkeypatch.setattr(lock, "keys_quiet", lambda: True)
    assert ops_motion.hovered_joint(over) is not None
    assert lock.FRESING_OT_blender_key.poll(over) is False
    assert lock.FRESING_OT_blender_key.poll(elsewhere) is True
    monkeypatch.setattr(lock, "ON", [True])                # the Client view keeps every Blender key away
    assert lock.FRESING_OT_blender_key.poll(over) is True


def test_building_another_animation_says_nothing_about_your_keys(scene):
    """Found by the PC check's test tour on GitHub: Go on the stop after "Your own key with I" built another animation
    and Build said "Your own change to the keys of … is kept" – your keys are kept by design: no note. A change in the
    Graph Editor still gets it (task 0422)."""
    sc = scene
    a = boom_up(sc)
    assert not animation.bake(sc, a)["warnings"]
    assert key(sc, 20, DEG(5))[0]
    b = sc.fresing.animations.add()
    b.name, b.fps, b.tail = "Other", "25", 0.0
    tour._joint_step(b, "Boom", 0.0, 1.0, DEG(10))
    r = animation.bake(sc, b)
    assert not r["warnings"], r
    assert animation.kept_edits(sc, "Boom up") == ["joint 'Boom'"]      # the panel still names them
    assert animation.kept_edits(sc, "Boom up", hand=False) == []
