"""Task 0422: the animation keeps edits, round 2 (bug hunt 10 rows 4, 15, 16, 18, 25; AI user tests B4 rows 7, 13, 14,
B5 rows 4, 6, B6 row 11).

Row 4: a renamed joint keeps its hand edit (edits and prints go by the joint's id). Row 15: an edit that added, deleted
or changed keys survives a lead slider that moved the joint's start – matched by frame; only the keys the steps
changed go, with the true reason. B4 row 7: a step's new Duration carries a hand-moved key along. Row 16 / B5 row 6: a
kept key past the end stretches the end. Row 18: Forget on the hint row; X names only its own animation; the Built
line after an edit. Row 25: "Build replaced …" in the message row. B5 row 4: a changed step marks the Build out of
date. B4 rows 13, 14: the value field while built, the Graph Editor for a camera-only animation.

Test crane (tests/data), Blender as a Python module.
"""

import json
import math
import os

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, joints, lead_motions, tour, turntable  # noqa: E402
from fresing_render.core import lead_motions as core  # noqa: E402

HERE = os.path.dirname(__file__)
CRANE_A = os.path.join(HERE, "data", "test_crane_a.step")
DEG = math.radians
EDIT = 0.444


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


def add_anim(sc, name="Boom up", angle=30.0, seconds=2.0):
    a = sc.fresing.animations.add()
    a.name, a.fps, a.tail = name, "25", 0.0
    tour._joint_step(a, "Boom", 0.0, seconds, DEG(angle))
    sc.fresing.animations_index = len(sc.fresing.animations) - 1
    return a


def curve(sc, j=None):
    j = j or joints.find(sc, "Boom")
    return animation._bag(j.motion).fcurves.find(f'["{joints.VALUE}"]', index=0)


def keys(sc, j=None):
    return [(round(k.co[0], 3), round(k.co[1], 4)) for k in curve(sc, j).keyframe_points]


def set_key(fc, i, v=None, frame=None):
    k = fc.keyframe_points[i]
    if v is not None:
        k.co[1] = v
        k.handle_left[1] = k.handle_right[1] = v
    if frame is not None:
        d = frame - k.co[0]
        k.co[0] = frame
        k.handle_left[0] += d
        k.handle_right[0] += d


def lead_slider(sc, deg=25.0):
    lm = lead_motions.add(sc, "Boom out", [core.Row("Boom", 0.0, DEG(deg))])
    lead_motions.set_position(lm, 100.0)


def rename(sc, old, new):
    joints.find(sc, old).name = new


# ---------------------------------------------------------------------------
# row 4: a renamed joint keeps the edit
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("when", ["built", "after turntable"])
def test_a_renamed_joint_keeps_the_edit(scene, when):
    sc = scene
    a = add_anim(sc)
    assert not animation.bake(sc, a)["warnings"]
    set_key(curve(sc), -1, EDIT)
    if when == "built":
        rename(sc, "Boom", "Boom arm")
    else:
        turntable.make(sc)
        rename(sc, "Boom", "Boom arm")
        assert animation.kept_edits(sc, "Boom up") == ["joint 'Boom arm'"]   # its name now
    r = animation.bake(sc, sc.fresing.animations["Boom up"])
    j = joints.find(sc, "Boom arm")
    assert keys(sc, j)[-1][1] == pytest.approx(EDIT, abs=1e-4), r
    assert any("Kept your own change to the keys of joint 'Boom arm'" in w for w in r["warnings"]), r
    assert not any(w.startswith(animation.LOST_LINE) for w in r["warnings"]), r


def test_edits_stored_by_the_helper_name_are_read_once(scene):
    """A project saved before task 0422 keyed its edits ``OB:Joint Boom (motion):…``: the next Build still finds them."""
    sc = scene
    a = add_anim(sc)
    animation.bake(sc, a)
    set_key(curve(sc), -1, EDIT)
    turntable.make(sc)
    store = json.loads(sc[animation.EDITS])
    m = joints.find(sc, "Boom").motion
    old = {}
    for key, v in store["Boom up"]["edits"].items():
        assert key.startswith("J:")
        old["OB:" + m.name + ":" + key.split(":", 2)[2]] = v[:4]          # the old form: no info, no id
    store["Boom up"]["edits"] = old
    sc[animation.EDITS] = json.dumps(store)
    r = animation.bake(sc, a)
    assert keys(sc)[-1][1] == pytest.approx(EDIT, abs=1e-4), r


def test_a_joint_made_again_without_its_id_is_found_by_name(scene):
    """A model update makes a joint's helper again (no id): the edit is found by the joint's name."""
    sc = scene
    a = add_anim(sc)
    animation.bake(sc, a)
    set_key(curve(sc), -1, EDIT)
    turntable.make(sc)
    del joints.find(sc, "Boom").motion[animation.JOINT_ID]
    r = animation.bake(sc, a)
    assert keys(sc)[-1][1] == pytest.approx(EDIT, abs=1e-4), r


# ---------------------------------------------------------------------------
# row 15: keys matched by frame when their count changed
# ---------------------------------------------------------------------------

def test_an_added_key_and_an_edit_survive_a_lead_slider(scene):
    sc = scene
    a = add_anim(sc)
    animation.bake(sc, a)
    fc = curve(sc)
    set_key(fc, -1, EDIT)
    fc.keyframe_points.insert(25, 0.2)                    # a key of the user's own: the count changes
    lead_slider(sc)                                       # the joint starts at 25° now
    assert not animation.has_keys(sc)
    r = animation.bake(sc, a)
    got = keys(sc)
    assert got[0] == (1.0, pytest.approx(round(DEG(25), 4), abs=1e-4))     # the steps' new start
    assert (25.0, 0.2) in got                                               # the added key
    assert got[-1][1] == pytest.approx(EDIT, abs=1e-4)                      # the edit
    assert not any(w.startswith(animation.LOST_LINE) for w in r["warnings"]), r


def test_a_deleted_key_stays_deleted(scene):
    sc = scene
    a = add_anim(sc, seconds=2.0)
    tour._joint_step(a, "Boom", 3.0, 1.0, DEG(10))       # a second step: keys at 1, 51, 76, 101
    animation.bake(sc, a)
    fc = curve(sc)
    n = len(fc.keyframe_points)
    fc.keyframe_points.remove(fc.keyframe_points[2])     # the user deletes the second step's start key
    turntable.make(sc)
    animation.bake(sc, a)
    assert len(curve(sc).keyframe_points) == n - 1


def test_an_edited_first_key_goes_with_the_true_reason_the_rest_stays(scene):
    sc = scene
    a = add_anim(sc)
    animation.bake(sc, a)
    fc = curve(sc)
    set_key(fc, 0, 0.1)                                  # the first key …
    set_key(fc, -1, EDIT)                                # … and the last
    lead_slider(sc)                                      # moves the joint's start: the steps' first key changes
    r = animation.bake(sc, a)
    got = keys(sc)
    assert got[0][1] == pytest.approx(DEG(25), abs=1e-4)                    # the steps win where they changed
    assert got[-1][1] == pytest.approx(EDIT, abs=1e-4)                      # the rest stays
    lost = [w for w in r["warnings"] if w.startswith(animation.LOST_LINE)]
    assert lost and "part of your own change" in lost[0] and "stood elsewhere" in lost[0], r


# ---------------------------------------------------------------------------
# B4 row 7: a step's new duration carries the hand-moved key along
# ---------------------------------------------------------------------------

def test_a_new_duration_moves_the_edited_key_with_its_step(scene):
    sc = scene
    a = add_anim(sc, seconds=3.0)                        # keys at 1 and 76
    animation.bake(sc, a)
    set_key(curve(sc), -1, EDIT)
    a.blocks[0].duration = 2.5                           # ends at frame 63 now
    end = animation.frame_of(a, 2.5)
    r = animation.bake(sc, a)
    got = keys(sc)
    assert got[-1] == (float(end), pytest.approx(EDIT, abs=1e-4)), (got, r)
    assert len(got) == 2
    assert any("Kept your own change" in w for w in r["warnings"]), r


def test_a_key_moved_in_time_inside_a_step_is_carried_along(scene):
    sc = scene
    a = add_anim(sc, seconds=3.0)                        # keys at 1 and 76
    tour._joint_step(a, "Boom", 4.0, 2.0, DEG(0))        # keys at 101 and 151
    animation.bake(sc, a)
    set_key(curve(sc), 1, EDIT, frame=61.0)              # 4/5 into the first step
    a.blocks[0].duration = 2.5                           # its end: 76 -> 63; the second step stays
    end = animation.frame_of(a, 2.5)
    r = animation.bake(sc, a)
    got = keys(sc)
    want = round(1 + 60 * (end - 1) / 75, 3)
    assert (want, pytest.approx(EDIT, abs=1e-4)) in got, (got, r)           # still 4/5 into the step
    assert [f for f, _v in got][-2:] == [101.0, 151.0]


def test_a_step_from_the_start_moved_later_carries_its_key(scene):
    """Found by the independent tester: a step that started at frame 1 and got a later Start kept the edit at its old
    frame (in the middle of the motion) and blamed a lead motion."""
    sc = scene
    a = add_anim(sc, seconds=2.0)                        # keys at 1 and 51
    animation.bake(sc, a)
    set_key(curve(sc), -1, EDIT)
    a.blocks[0].start = 1.0                              # now 26 … 76
    r = animation.bake(sc, a)
    got = keys(sc)
    assert got[-1] == (76.0, pytest.approx(EDIT, abs=1e-4)), (got, r)
    assert 51.0 not in [f for f, _v in got]
    assert not any(w.startswith(animation.LOST_LINE) for w in r["warnings"]), r


# ---------------------------------------------------------------------------
# row 16, B5 row 6: a kept key past the end
# ---------------------------------------------------------------------------

def test_a_kept_key_past_the_end_stretches_the_end(scene):
    sc = scene
    a = add_anim(sc)                                     # 2 s: ends at frame 51
    animation.bake(sc, a)
    assert sc.frame_end == 51
    set_key(curve(sc), -1, EDIT, frame=76.0)             # B5: her slow end, moved later
    turntable.make(sc)
    r = animation.bake(sc, a)
    assert sc.frame_end == 76 and r["frames"] == 76, r
    assert any("past the end of the steps (frame 51)" in w and "runs to frame 76" in w for w in r["warnings"]), r


# ---------------------------------------------------------------------------
# B5 row 4: a changed step marks the Build out of date; row 25: the message row
# ---------------------------------------------------------------------------

def test_a_changed_step_marks_the_build_out_of_date(scene):
    sc = scene
    a = add_anim(sc)
    animation.bake(sc, a)
    assert not animation.is_stale(sc)
    job = sc.fresing.queue.add()
    job.kind, job.animation, job.status, job.job_id = "TEST", a.name, "DONE", "t1"
    for attr, v in (("duration", 3.0), ("start", 0.5), ("easing", "LINEAR")):
        animation.bake(sc, a)
        assert not animation.is_stale(sc)
        setattr(a.blocks[0], attr, v)
        assert animation.is_stale(sc), attr
    assert a.get(animation.TEST_OLD) == "t1"             # the old time test goes from the panel
    animation.clear_keys(sc)
    assert animation.STALE not in sc


def test_build_says_a_replaced_edit_in_the_message_row(scene):
    sc = scene
    a = add_anim(sc)
    animation.bake(sc, a)
    set_key(curve(sc), 0, 0.1)                           # the first key only
    lead_slider(sc)
    assert bpy.ops.fresing.anim_build() == {"FINISHED"}
    assert animation.LOST_LINE in sc.fresing.last_message


# ---------------------------------------------------------------------------
# row 18: Forget, X's tooltip, the Built line
# ---------------------------------------------------------------------------

def test_forget_lets_the_kept_edit_go_and_only_its_own(scene):
    sc = scene
    a = add_anim(sc)
    animation.bake(sc, a)
    set_key(curve(sc), -1, EDIT)
    b = add_anim(sc, "Boom down", angle=-10.0)
    animation.bake(sc, b)                                # A's edit is kept for A
    set_key(curve(sc), -1, 0.05)
    turntable.make(sc)                                   # B's too
    assert animation.kept_edits(sc, "Boom up") and animation.kept_edits(sc, "Boom down")
    assert bpy.ops.fresing.anim_forget(name="Boom up") == {"FINISHED"}
    assert animation.kept_edits(sc, "Boom up") == []
    assert animation.kept_edits(sc, "Boom down") == ["joint 'Boom'"]
    tip = bpy.types.FRESING_OT_anim_clear.__doc__
    assert "in this animation" in tip and "other animations keep theirs" in tip


def test_the_built_line_says_your_own_keys_right_after_an_edit(scene):
    sc = scene
    a = add_anim(sc)
    animation.bake(sc, a)
    animation._EDITED_NOW.clear()
    assert not animation.edited_now(sc)
    set_key(curve(sc), -1, EDIT)
    animation._EDITED_NOW.clear()
    assert animation.edited_now(sc)


class Layout:
    def __init__(self, log=None):
        self.log = log if log is not None else []

    def row(self, **_kw):
        self.log.append(("row",))
        return self

    def column(self, **_kw):
        return self

    box = split = column

    def label(self, text="", **_kw):
        self.log.append(("label", text))

    def operator(self, idname, text="", **_kw):
        self.log.append(("op", idname, text))
        return type("P", (), {})()

    def prop(self, *a, **kw):
        return None

    def __getattr__(self, name):
        return lambda *a, **k: self


def _rows(sc, monkeypatch):
    from fresing_render.blender import ui_motion
    lay = Layout()
    for name in ("big", "primary"):
        monkeypatch.setattr(ui_motion, name, lambda layout, op, text="", *a, **k:
                            lay.log.append(("op", op, text)) or type("P", (), {})())
    monkeypatch.setattr(ui_motion, "hint", lambda layout, ctx, text, **k: lay.log.append(("hint", text)))
    monkeypatch.setattr(ui_motion, "wrap", lambda layout, ctx, text, **k: lay.log.append(("wrap", text)))
    for name in ("gap", "steps", "fold", "_draw_product_video"):
        monkeypatch.setattr(ui_motion, name, lambda *a, **k: None)
    ui_motion.FRESING_PT_animation.draw(type("P", (), {"layout": lay})(), type("C", (), {"scene": sc})())
    return lay.log


def test_the_hint_row_has_forget(scene, monkeypatch):
    sc = scene
    a = add_anim(sc)
    animation.bake(sc, a)
    set_key(curve(sc), -1, EDIT)
    turntable.make(sc)
    sc.fresing.animations_index = list(sc.fresing.animations).index(a)
    log = _rows(sc, monkeypatch)
    assert ("op", "fresing.anim_forget", "Forget") in log
    assert any(x[0] == "hint" and "come back at the next Build" in x[1] for x in log)
    animation.forget_edits(sc, a.name)
    log = _rows(sc, monkeypatch)
    assert ("op", "fresing.anim_forget", "Forget") not in log


# ---------------------------------------------------------------------------
# B4 rows 13, 14: the value field while built; the Graph Editor for a camera-only animation
# ---------------------------------------------------------------------------

def test_the_value_field_while_built(scene):
    """0455 row 13 greyed it ("· from the steps"); task 0527 (user tests M1): it is a field again, so I keys it – the
    keys still set the joint, and a value dragged without a key is gone at the next frame (its tooltip says so)."""
    from fresing_render.blender import ui_motion
    sc = scene
    j = joints.find(sc, "Boom")
    lay = Layout()
    ui_motion._value_row(lay, j, "Angle")
    assert not any(x[0] == "op" for x in lay.log)        # a field to drag
    animation.bake(sc, add_anim(sc))
    lay = Layout()
    ui_motion._value_row(lay, j, "Angle")
    assert not any(x[0] == "op" for x in lay.log)        # still the field: I on it keys the built animation
    assert "Key" in ui_motion._value_row.__doc__
    tip = bpy.types.FRESING_OT_anim_value_note.description(type("C", (), {"scene": sc})(),
                                                          type("P", (), {"joint": "Boom"})())
    assert "'Boom'" in tip and "fr_value" not in tip


def test_the_graph_editor_opens_for_a_camera_only_animation(scene):
    sc = scene
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    a = sc.fresing.animations.add()
    a.name, a.fps, a.tail = "Orbit", "25", 0.0
    b = a.blocks.add()
    b.kind, b.camera_mode, b.duration = "CAMERA", "ORBIT", 2.0
    sc.fresing.animations_index = len(sc.fresing.animations) - 1
    animation.bake(sc, a)
    assert animation.graph_targets(sc, []) == []
    cams = animation.graph_cameras(sc)
    assert cams
    assert bpy.ops.fresing.anim_graph() == {"FINISHED"}
    assert cams[0].select_get()
