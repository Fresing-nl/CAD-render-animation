"""Task 0309: lead motions in the app – the slider moves exactly its joints (followers along), the three ways of making
one (two poses, Record, picking a joint), stages, "moved by …", ▶ / Test / Back to start, the Lead motion step (Build
gives the slider's values, overlap warned), + Add to animation, Show every function, and what is kept: save and reopen,
a model update, a renamed or removed joint, backups; the Client view moves the sliders but cannot edit.

Test crane (tests/data), Blender as a Python module.
"""

import math
import os

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, joints, lead_motions, states, tour  # noqa: E402
from fresing_render.blender.lessons import crane  # noqa: E402
from fresing_render.core import lead_motions as core  # noqa: E402

HERE = os.path.dirname(__file__)
CRANE_A = os.path.join(HERE, "data", "test_crane_a.step")
CRANE_B = os.path.join(HERE, "data", "test_crane_b.step")
DEG = math.radians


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
    tour._boom_joint(sc)                       # Boom (rotate; the luffing cylinder follows it)
    crane._trolley(sc)                         # Trolley (slide, stacked on the boom)
    return sc


def val(sc, name):
    return joints.get_value(joints.find(sc, name))


def boom_and_trolley(sc):
    return lead_motions.add(sc, "Boom and trolley", [core.Row("Boom", 0.0, DEG(30), 0, 60),
                                                     core.Row("Trolley", 0.0, 1.5, 40, 100, "LINEAR")])


def test_the_slider_moves_its_joints_and_only_those(scene):
    sc = scene
    lm = lead_motions.add(sc, "Boom up", [core.Row("Boom", 0.0, DEG(35))])
    joints.set_value(joints.find(sc, "Trolley"), 0.4)
    for pct in (0.0, 25.0, 50.0, 100.0):
        lm.position = pct
        assert val(sc, "Boom") == pytest.approx(core.values(lead_motions.to_core(lm), pct)["Boom"], abs=1e-6)
        assert val(sc, "Trolley") == pytest.approx(0.4, abs=1e-7)       # not in this lead motion: untouched
    assert val(sc, "Boom") == pytest.approx(DEG(35), abs=1e-6)
    assert lead_motions.status(sc, lm) == ""


def test_windows_order_the_joints(scene):
    sc = scene
    lm = boom_and_trolley(sc)
    lm.position = 25.0
    assert val(sc, "Trolley") == pytest.approx(0.0, abs=1e-7)            # its window starts at 40 %
    assert 0.0 < val(sc, "Boom") < DEG(30)
    lm.position = 50.0
    want = core.values(lead_motions.to_core(lm), 50.0)
    assert val(sc, "Boom") == pytest.approx(want["Boom"], abs=1e-6)
    assert val(sc, "Trolley") == pytest.approx(1.5 * 10 / 60, abs=1e-6)
    lm.position = 100.0
    assert val(sc, "Boom") == pytest.approx(DEG(30), abs=1e-6) and val(sc, "Trolley") == pytest.approx(1.5, abs=1e-6)


def test_a_follower_moves_along_and_is_never_listed(scene):
    from fresing_render.blender import cylinders
    sc = scene
    c = cylinders.find(sc, tour.LUFF)
    assert c is not None
    lm = lead_motions.add(sc, "Boom up", [core.Row("Boom", 0.0, DEG(30))])
    s0 = cylinders.stroke_now(sc, c)
    lm.position = 100.0
    bpy.context.view_layer.update()
    assert cylinders.stroke_now(sc, c) != pytest.approx(s0, abs=1e-4)       # the luffing cylinder followed the boom
    names = {j.name for j in lead_motions.free_joints(sc)}
    assert names == {j.name for j in sc.fresing.joints if not j.follows}


def test_from_two_poses(scene):
    sc = scene
    states.save_pose(sc, "Stowed")
    joints.set_value(joints.find(sc, "Boom"), DEG(20))
    joints.set_value(joints.find(sc, "Trolley"), 0.8)
    states.save_pose(sc, "Working")
    sc.fresing.lead_pose_a, sc.fresing.lead_pose_b = "Stowed", "Working"
    assert bpy.ops.fresing.lead_from_poses() == {"FINISHED"}
    lm = sc.fresing.lead_motions[0]
    assert [(r.joint, round(r.v0, 6), round(r.v1, 6)) for r in lm.rows] == [("Boom", 0.0, round(DEG(20), 6)),
                                                                            ("Trolley", 0.0, 0.8)]
    assert lm.position == 0.0 and val(sc, "Boom") == pytest.approx(0.0, abs=1e-7)   # the model went to the start pose
    lm.position = 100.0
    assert val(sc, "Trolley") == pytest.approx(0.8, abs=1e-6)
    sc.fresing.lead_pose_b = "Stowed"
    assert bpy.ops.fresing.lead_from_poses() == {"CANCELLED"}              # the same pose twice: refused


def test_record_start_and_end(scene):
    sc = scene
    assert not lead_motions.recording(sc)
    assert bpy.ops.fresing.lead_record_start() == {"FINISHED"}
    assert lead_motions.recording(sc)
    with pytest.raises(RuntimeError):                    # nothing moved yet
        lead_motions.record_end(sc, lead_motions.add(sc, "Nothing"))
    joints.set_value(joints.find(sc, "Trolley"), 1.2)
    sc.fresing.lead_index = -1                           # none picked: Set end makes a new one
    assert bpy.ops.fresing.lead_record_end() == {"FINISHED"}
    lm = sc.fresing.lead_motions[-1]
    assert [(r.joint, r.v0, round(r.v1, 6)) for r in lm.rows] == [("Trolley", 0.0, 1.2)]
    assert lm.position == 100.0 and lead_motions.status(sc, lm) == ""   # the slider stands where the model is
    assert not lead_motions.recording(sc)


def test_pick_a_joint_type_values_and_order_by_stages(scene):
    sc = scene
    assert bpy.ops.fresing.lead_new() == {"FINISHED"}
    lm = lead_motions.active(sc)
    for name in ("Boom", "Trolley"):
        sc.fresing.lead_pick = name
        assert bpy.ops.fresing.lead_row_add() == {"FINISHED"}
    boom, trolley = lm.rows
    boom.v1_angle = DEG(25)
    trolley.v1_dist = 1.0
    boom.stage, trolley.stage = 1, 2
    sc.fresing.lead_overlap = 0.0
    assert bpy.ops.fresing.lead_stages() == {"FINISHED"}
    assert (boom.start, boom.end, trolley.start, trolley.end) == (0.0, 50.0, 50.0, 100.0)
    lm.position = 50.0
    assert val(sc, "Boom") == pytest.approx(DEG(25), abs=1e-6) and val(sc, "Trolley") == pytest.approx(0.0, abs=1e-7)
    # a follower cannot be a row
    sc.fresing.lead_pick = next(j.name for j in sc.fresing.joints if j.follows) if any(
        j.follows for j in sc.fresing.joints) else ""
    if sc.fresing.lead_pick:
        assert bpy.ops.fresing.lead_row_add() == {"CANCELLED"}


def test_editing_a_row_moves_the_model_where_the_slider_stands(scene):
    sc = scene
    lm = lead_motions.add(sc, "Boom up", [core.Row("Boom", 0.0, DEG(30))])
    lm.position = 100.0
    lm.rows[0].v1_angle = DEG(10)
    assert val(sc, "Boom") == pytest.approx(DEG(10), abs=1e-6)


def test_two_lead_motions_on_one_joint_the_last_moved_wins(scene):
    sc = scene
    a = boom_and_trolley(sc)
    b = lead_motions.add(sc, "Boom up", [core.Row("Boom", 0.0, DEG(35))])
    a.position = 100.0
    b.position = 50.0
    assert val(sc, "Boom") == pytest.approx(DEG(17.5), abs=1e-6)
    assert lead_motions.status(sc, a) == "moved by Boom up" and lead_motions.status(sc, b) == ""
    a.position = 100.0                                    # moved again: it wins again
    assert lead_motions.status(sc, b) == "moved by Boom and trolley"
    joints.set_value(joints.find(sc, "Trolley"), 0.2)
    assert lead_motions.status(sc, a) == "moved by Boom up" or lead_motions.status(sc, a) == "moved by hand"


def test_play_test_and_back_to_start(scene):
    sc = scene
    a = boom_and_trolley(sc)
    b = lead_motions.add(sc, "Trolley out", [core.Row("Trolley", 0.0, 1.0)])
    assert bpy.ops.fresing.lead_play(index=0) == {"FINISHED"}         # no window: straight to the end
    assert a.position == 100.0 and val(sc, "Trolley") == pytest.approx(1.5, abs=1e-6)
    assert bpy.ops.fresing.lead_play(index=0) == {"FINISHED"}         # again at 100 %: back to 0 %
    assert a.position == 0.0
    assert bpy.ops.fresing.lead_test(index=1) == {"FINISHED"}         # there and back
    assert b.position == 0.0
    a.position, b.position = 100.0, 100.0
    assert bpy.ops.fresing.lead_back_to_start() == {"FINISHED"}
    assert a.position == b.position == 0.0
    assert val(sc, "Boom") == pytest.approx(0.0, abs=1e-7) and val(sc, "Trolley") == pytest.approx(0.0, abs=1e-7)


def _anim(sc):
    assert bpy.ops.fresing.anim_add() == {"FINISHED"}
    a = sc.fresing.animations[sc.fresing.animations_index]
    a.fps = "25"
    return a


def _step_frames(a, b):
    return animation.frame_of(a, b.start), animation.frame_of(a, b.start + b.duration)


def test_build_gives_the_slider_values(scene):
    sc = scene
    lm = boom_and_trolley(sc)
    a = _anim(sc)
    assert bpy.ops.fresing.block_add(kind="LEAD") == {"FINISHED"}
    b = a.blocks[-1]
    assert b.lead == lm.name and b.duration == pytest.approx(lm.seconds)
    assert animation.block_label(b) == "Boom and trolley: 0 % → 100 %"      # task 0767: the first one from 0 %
    assert bpy.ops.fresing.anim_build() == {"FINISHED"}
    f0, f1 = _step_frames(a, b)
    c = lead_motions.to_core(lm)
    for f in (f0, (f0 + f1) // 2, f0 + (f1 - f0) // 4, f1):
        sc.frame_set(f)
        p = core.step_position(0.0, 100.0, b.easing, (f - f0) / (f1 - f0))
        want = core.values(c, p)
        assert val(sc, "Boom") == pytest.approx(want["Boom"], abs=1e-5), f
        assert val(sc, "Trolley") == pytest.approx(want["Trolley"], abs=1e-5), f
    sc.frame_set((f0 + f1) // 2)
    assert (f0 + f1) % 2 == 0                               # a frame exactly in the middle: the slider at 50 %
    want = core.values(c, 50.0)
    assert val(sc, "Boom") == pytest.approx(want["Boom"], abs=1e-5)


def test_a_step_from_where_it_is_and_the_jump_and_overlap_warnings(scene):
    sc = scene
    lm = boom_and_trolley(sc)
    a = _anim(sc)
    b1 = lead_motions.add_step(sc, a, lm, 0.0, 50.0, start=0.0, seconds=2.0, use_from=True)
    b2 = lead_motions.add_step(sc, a, lm, 0.0, 100.0, start=2.0, seconds=2.0, use_from=True)
    assert bpy.ops.fresing.anim_build() == {"FINISHED"}
    f0, f1 = _step_frames(a, b2)
    sc.frame_set(f0)
    assert val(sc, "Trolley") == pytest.approx(core.values(lead_motions.to_core(lm), 50.0)["Trolley"], abs=1e-5)
    assert "at the same time" not in sc.fresing.last_message and "jumps" not in sc.fresing.last_message
    # From 0 % while it stands at 50 %: it jumps (warned); a joint step on the boom meanwhile: the later one wins
    b2.lead_use_from = False
    j = a.blocks.add()
    j.kind, j.joint, j.start, j.duration, j.to_angle = "JOINT", "Boom", 3.0, 1.0, DEG(5)
    res = animation.bake(sc, a)
    text = " ".join(res.get("warnings", [])) if isinstance(res, dict) else str(res)
    assert "jumps there" in text and "Two steps move 'Boom' at the same time" in text
    from fresing_render.blender.ui_lead_motions import _same_joint_steps
    assert _same_joint_steps(a, b2, {"Boom", "Trolley"}) == [animation.block_label(j)]


def test_add_to_animation_and_show_every_function(scene):
    sc = scene
    boom_and_trolley(sc)
    lead_motions.add(sc, "Trolley out", [core.Row("Trolley", 0.0, 1.0)], seconds=2.0)
    a = _anim(sc)
    a.fin_captions = True
    assert bpy.ops.fresing.lead_add_step(index=1) == {"FINISHED"}
    assert [(b.kind, b.lead, b.lead_from, b.lead_to) for b in a.blocks] == [("LEAD", "Trolley out", 0.0, 100.0)]
    assert bpy.ops.fresing.lead_show_all() == {"FINISHED"}
    steps = [(b.lead, b.lead_from, b.lead_to, round(b.start, 2), b.name) for b in a.blocks][1:]
    assert steps == [("Boom and trolley", 0.0, 100.0, 2.0, "Boom and trolley"), ("Boom and trolley", 100.0, 0.0, 6.0, ""),
                     ("Trolley out", 0.0, 100.0, 10.5, "Trolley out"), ("Trolley out", 100.0, 0.0, 12.5, "")]
    assert bpy.ops.fresing.anim_build() == {"FINISHED"}
    sc.frame_set(sc.frame_end)
    assert val(sc, "Trolley") == pytest.approx(0.0, abs=1e-6)


def test_renaming_kept_through_save_reopen_and_a_model_update(scene, tmp_path):
    sc = scene
    lm = boom_and_trolley(sc)
    a = _anim(sc)
    lead_motions.add_step(sc, a, lm)
    lm.name = "Luff and run"                                 # the step follows the lead motion's new name
    assert a.blocks[0].lead == "Luff and run"
    joints.find(sc, "Trolley").name = "Carriage"             # the row follows the joint's new name
    assert [r.joint for r in lm.rows] == ["Boom", "Carriage"]
    lm.position = 50.0
    path = str(tmp_path / "lead.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    lm = sc.fresing.lead_motions["Luff and run"]
    assert [(r.joint, r.start, r.end) for r in lm.rows] == [("Boom", 0.0, 60.0), ("Carriage", 40.0, 100.0)]
    assert lm.position == 50.0 and lead_motions.status(sc, lm) == ""
    root = __import__("fresing_render.blender.build", fromlist=["x"]).model_roots(sc)[0]
    assert bpy.ops.fresing.import_step(filepath=CRANE_B, quality="draft", update_root=root.name) == {"FINISHED"}
    lm = sc.fresing.lead_motions["Luff and run"]
    assert [r.joint for r in lm.rows] == ["Boom", "Carriage"]
    assert not any(lead_motions.row_problem(sc, r) for r in lm.rows)
    lm.position = 100.0
    assert val(sc, "Carriage") == pytest.approx(1.5, abs=1e-6)


def test_a_removed_joint_marks_its_row_and_the_rest_still_works(scene):
    sc = scene
    lm = boom_and_trolley(sc)
    a = _anim(sc)
    lead_motions.add_step(sc, a, lm, 0.0, 100.0, use_from=False)
    joints.remove(sc, joints.find(sc, "Trolley"))
    lm = sc.fresing.lead_motions["Boom and trolley"]
    assert [lead_motions.row_problem(sc, r) for r in lm.rows] == ["", "missing"]
    lm.position = 100.0
    assert val(sc, "Boom") == pytest.approx(DEG(30), abs=1e-6)
    res = animation.bake(sc, a)
    assert any("'Trolley'" in w and "missing" in w for w in res.get("warnings", []))


def test_a_backup_carries_them(scene, tmp_path):
    from fresing_render.blender import backups
    sc = scene
    boom_and_trolley(sc)
    path = str(tmp_path / "proj.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    sc.fresing.lead_motions[0].position = 70.0              # a change, so a backup is made
    made = backups.make(sc, force=True, note=False)
    assert made and os.path.isfile(made)
    bpy.ops.wm.open_mainfile(filepath=made)
    lm = bpy.context.scene.fresing.lead_motions["Boom and trolley"]
    assert lm.position == 70.0 and len(lm.rows) == 2


def test_client_view_moves_the_sliders_but_cannot_edit(scene):
    from fresing_render.blender import lock, workspaces
    sc = scene
    lm = boom_and_trolley(sc)
    workspaces.switch(sc, "Client view")
    try:
        assert lock.ON[0]
        assert bpy.ops.fresing.lead_play.poll() and bpy.ops.fresing.lead_back_to_start.poll()
        assert not bpy.ops.fresing.lead_edit.poll() and not bpy.ops.fresing.lead_add_step.poll()
        assert not bpy.ops.fresing.lead_show_all.poll()
        lm.position = 100.0
        assert val(sc, "Trolley") == pytest.approx(1.5, abs=1e-6)
        assert bpy.ops.fresing.lead_back_to_start() == {"FINISHED"}
        assert val(sc, "Trolley") == pytest.approx(0.0, abs=1e-7)
    finally:
        workspaces.switch(sc, "All functions")


def test_the_top_bar_shows_the_button_in_every_workspace(scene):
    from fresing_render.blender import ui_topbar
    from fresing_render.core import functions as F
    funcs = bpy.types.TOPBAR_MT_editor_menus._dyn_ui_initialize()
    assert ui_topbar._draw_in_editor_menus in funcs
    f = F.FUNCTIONS["motion.lead_motions"]
    assert all(f.shown_in(k) for k in F.WORKSPACE_KEYS)


# ---- task 0389 (hunt 9 rows 5, 8, 28) ----

def _built(sc):
    lm = boom_and_trolley(sc)
    a = _anim(sc)
    lead_motions.add_step(sc, a, lm, 0.0, 100.0, start=0.0, seconds=2.0, use_from=True)
    assert bpy.ops.fresing.anim_build() == {"FINISHED"}
    assert animation.has_keys(sc)
    return lm


def test_client_view_lead_motion_sets_the_build_aside_and_back_to_start_builds_it_again(scene):
    """Row 5: before the fix the Build came off for good, Play went and nothing could build it again."""
    from fresing_render.blender import ui_left, workspaces
    sc = scene
    lm = _built(sc)
    workspaces.switch(sc, "Client view")
    try:
        class Ctx:
            scene = sc
            screen = bpy.context.screen
        assert ui_left.client_play(Ctx)
        lm.position = 100.0
        assert not animation.has_keys(sc) and lead_motions.set_aside(sc)
        assert val(sc, "Trolley") == pytest.approx(1.5, abs=1e-6)
        assert ui_left.client_play(Ctx)                  # the button is still there (as Back to start)
        assert bpy.ops.fresing.lead_back_to_start() == {"FINISHED"}
        assert animation.has_keys(sc) and not lead_motions.set_aside(sc)
        assert sc.get(animation.PRINT) is not None
    finally:
        workspaces.switch(sc, "All functions")


def test_outside_the_client_view_the_build_still_just_comes_off(scene):
    sc = scene
    lm = _built(sc)
    lm.position = 100.0
    assert not animation.has_keys(sc) and not lead_motions.set_aside(sc)
    assert lead_motions.BUILT_OFF == sc.fresing.last_message


def test_left_panel_messages_show_last_message_and_look_only_once(scene):
    """Rows 8 and 28."""
    from fresing_render.blender import compat, ui_left
    sc = scene

    class Ctx:
        scene = sc
    sc.fresing.last_message = "Hello"
    sc.fresing.report_title = ""
    assert ui_left.messages(Ctx) == [("INFO", "Hello")]
    sc.fresing.report_title = "Hello"                   # the import report already says it
    assert ui_left.messages(Ctx) == []
    compat.STATE["newer"] = {"format": 99, "saved_by": "9.9", "path": "", "note": "From a newer app: look only"}
    try:
        assert ("ERROR", "From a newer app: look only") in ui_left.messages(Ctx)
    finally:
        compat.STATE["newer"] = None


# ---- task 0423 (hunt 10 rows 14, 19, 25; in use) ----

def test_a_saved_message_is_not_current_and_the_message_row_keeps_its_height(scene, monkeypatch):
    from fresing_render.blender import project_lock, ui_left
    sc = scene

    class Ctx:
        scene = sc
    sc.fresing.report_title = ""
    sc.fresing.last_message = "Saved with the file"
    ui_left._LOADED.clear()
    ui_left._on_load()                                    # what a load does
    assert ui_left.messages(Ctx) == []                    # not current
    sc.fresing.last_message = "A new one"
    assert ui_left.messages(Ctx) == [("INFO", "A new one")]
    monkeypatch.setitem(project_lock._STATE, "other", {"user": "Kim", "computer": "PC9", "since": 0})
    msgs = ui_left.messages(Ctx)
    assert msgs[0][0] == "ERROR" and msgs[0][1].startswith("In use by Kim on PC9")


def test_the_message_row_is_two_lines_whatever_the_message(scene, monkeypatch):
    from fresing_render.blender import ui_left

    class Lay:
        def __init__(self, log):
            self.log = log

        def row(self, **k):
            return self

        def column(self, **k):
            return self

        def label(self, text="", icon="NONE"):
            self.log.append(text)

        def operator(self, *a, **k):
            return self

        ui_units_x = 0
        enabled = True
        alert = False

    sc = scene

    class Ctx:
        scene = sc
    monkeypatch.setattr(ui_left.ui, "_chars_per_line", lambda *a, **k: 40)
    for text in ("", "Short", "A very long message " * 30):
        scene.fresing.report_title = ""
        scene.fresing.last_message = text
        ui_left._LOADED.clear()
        log = []
        ui_left.draw_messages(Lay(log), Ctx)
        assert len(log) == ui_left.LINES
    assert log[-1].endswith("…")


def test_a_stale_set_aside_flag_goes_when_the_animation_is_built_again(scene):
    sc = scene
    lm = _built(sc)
    sc[lead_motions.REBUILD] = 1                          # left over in the file
    assert animation.has_keys(sc) and not lead_motions.set_aside(sc)
    lead_motions.took_off(sc, False)
    assert sc.get(lead_motions.REBUILD) is None


def _crane_case(sc):
    """B4 row 3 (task 0460): Boom 0–3 s up to 37° (the test crane's limit is 37.6°; the tester's crane had 38°), Trolley 2–4 s out to 500 mm, then the lead step "Boom up and out"
    4–8 s From where it is."""
    lm = lead_motions.add(sc, "Boom up and out", [core.Row("Boom", 0.0, DEG(35), 0, 60),
                                                  core.Row("Trolley", 0.0, 1.75, 40, 100)])
    a = _anim(sc)
    jb = a.blocks.add()
    jb.kind, jb.joint, jb.start, jb.duration, jb.to_angle = "JOINT", "Boom", 0.0, 3.0, DEG(37)
    jt = a.blocks.add()
    jt.kind, jt.joint, jt.start, jt.duration, jt.to_dist = "JOINT", "Trolley", 2.0, 2.0, 0.5
    b = lead_motions.add_step(sc, a, lm, 0.0, 100.0, start=4.0, seconds=4.0, use_from=True)
    return lm, a, jb, jt, b


def test_a_lead_step_from_where_it_is_starts_where_the_joints_are(scene):
    """Task 0460, B4 row 3: no jump at 4 s, the Trolley step's keys stay, the step ends on the lead motion at 100 %."""
    sc = scene
    lm, a, jb, jt, b = _crane_case(sc)
    # the note is on the step's row before Build, and names the earlier step
    text, warn = lead_motions.start_note(sc, a, b)
    assert warn and f"after '{animation.block_label(jb)}'" in text and "eases" in text, text
    assert bpy.ops.fresing.anim_build() == {"FINISHED"}
    f0, f1 = _step_frames(a, b)
    sc.frame_set(f0)
    assert val(sc, "Boom") == pytest.approx(DEG(37), abs=1e-5)
    assert val(sc, "Trolley") == pytest.approx(0.5, abs=1e-5)
    sc.frame_set(f0 + 1)                                    # one frame on: a small step, not a jump to 0
    assert abs(val(sc, "Boom") - DEG(37)) < DEG(1) and abs(val(sc, "Trolley") - 0.5) < 0.02
    sc.frame_set(animation.frame_of(a, 3.0))                # the Trolley step's keys stay: half way out at 3 s
    assert 0.05 < val(sc, "Trolley") < 0.45
    big = 0.0
    for f in range(f0, f1):
        sc.frame_set(f)
        v0 = (val(sc, "Boom"), val(sc, "Trolley"))
        sc.frame_set(f + 1)
        big = max(big, abs(val(sc, "Boom") - v0[0]) / DEG(35), abs(val(sc, "Trolley") - v0[1]) / 1.75)
    assert big < 0.05                                       # no frame moves a joint more than 5 % of its travel
    sc.frame_set(f1)
    want = core.values(lead_motions.to_core(lm), 100.0)
    assert val(sc, "Boom") == pytest.approx(want["Boom"], abs=1e-5)
    assert val(sc, "Trolley") == pytest.approx(want["Trolley"], abs=1e-5)


def test_a_lead_step_note_when_the_joints_fit_and_when_from_jumps(scene):
    sc = scene
    lm = boom_and_trolley(sc)
    a = _anim(sc)
    lead_motions.add_step(sc, a, lm, 0.0, 50.0, start=0.0, seconds=2.0, use_from=True)
    b2 = lead_motions.add_step(sc, a, lm, 0.0, 100.0, start=2.0, seconds=2.0, use_from=True)
    text, warn = lead_motions.start_note(sc, a, b2)
    assert not warn and text == "Starts at 50 % – where the joints are"
    b2.lead_use_from = False                                # From 0 % while they stand at 50 %: a jump, said
    text, warn = lead_motions.start_note(sc, a, b2)
    assert warn and "jumps" in text and "after 'Boom and trolley" in text, text


def test_the_core_start_fit():
    lm = core.LeadMotion("x", [core.Row("A", 0.0, 1.0, 0, 60), core.Row("B", 0.0, 2.0, 40, 100)])
    p, off = core.start_from(lm, core.values(lm, 70.0))
    assert p == pytest.approx(70.0, abs=0.01) and off == {}
    p, off = core.start_from(lm, {"A": 1.2, "B": 0.4})       # A past its end: off, eased away over the step
    assert "A" in off
    v0 = core.step_values_from(lm, p, 100.0, "SMOOTH", 0.0, off)
    v1 = core.step_values_from(lm, p, 100.0, "SMOOTH", 1.0, off)
    assert v0["A"] == pytest.approx(1.2) and v0["B"] == pytest.approx(0.4, abs=1e-6)
    assert v1 == pytest.approx(core.values(lm, 100.0))


def test_a_joint_step_beyond_the_limits_is_said_and_test_says_it_takes_the_build_off(scene):
    """Task 0460, B4 row 24."""
    from fresing_render.blender import ui_lead_motions, ui_motion
    sc = scene
    j = joints.find(sc, "Boom")
    j.use_limits = True
    j.rot_min, j.rot_max = DEG(-2), DEG(38)
    a = _anim(sc)
    b = a.blocks.add()
    b.kind, b.joint, b.start, b.duration, b.to_angle = "JOINT", "Boom", 0.0, 2.0, DEG(400)
    assert ui_motion._beyond_limits(j, b) == "To 400° is beyond them: it stops at 38°"
    b.to_angle = DEG(20)
    assert ui_motion._beyond_limits(j, b) == ""
    assert ui_lead_motions.test_text(sc) == "Test"
    assert bpy.ops.fresing.anim_build() == {"FINISHED"}
    assert ui_lead_motions.test_text(sc) == "Test (takes the Build off)"
