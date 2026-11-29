"""Task 0387 (bug hunt 0380 rows 2, 3, 7, 17, 20, 27, 30): the animation keeps every edit.

Row 2: a built key changed by hand survives whatever takes the Build off – a lead slider, Make turntable, Hide
selected, Go to a saved scene, Fit camera – and comes back at the next Build of that animation; only Stop animation
lets it go. Row 3: a curve of the user's own on a channel the Build does not key (the camera's f-stop, a new curve on a
joint's motion helper) survives the next Build; an edit stays with its animation while another one is built. Row 7:
Build leaves the Picture settings (Quality, Size) alone. Row 17: Edit keys in the Graph Editor shows the hidden motion
helpers. Row 20: 4 Motion's state is one row, built or not. Row 27: the state is said in 6 Animation and in the X's
tooltip. Row 30: the product video's fold and the queue's animation line.

Test crane (tests/data), Blender as a Python module.
"""

import math
import os

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, build, joints, lead_motions, states, tour, turntable  # noqa: E402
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


def part(sc, name):
    return next(o for o in sc.objects if o.get(build.PROP_NAME) == name)


def add_anim(sc, name="Boom up", angle=30.0):
    a = sc.fresing.animations.add()
    a.name, a.fps, a.tail = name, "25", 0.0
    tour._joint_step(a, "Boom", 0.0, 2.0, DEG(angle))
    sc.fresing.animations_index = len(sc.fresing.animations) - 1
    return a


def value_curve(sc):
    cb = animation._bag(joints.find(sc, "Boom").motion)
    return cb.fcurves.find(f'["{joints.VALUE}"]', index=0)


def edit_last_key(sc, v=EDIT):
    k = value_curve(sc).keyframe_points[-1]
    k.co[1] = v
    k.handle_left[1] = k.handle_right[1] = v


def last_value(sc):
    return value_curve(sc).keyframe_points[-1].co[1]


def built_and_edited(sc):
    a = add_anim(sc)
    r = animation.bake(sc, a)
    assert not r["warnings"], r
    edit_last_key(sc)
    return a


# ---------------------------------------------------------------------------
# row 2: five ways the Build comes off – the edit comes back at the next Build
# ---------------------------------------------------------------------------

def _lead_slider(sc):
    lm = lead_motions.add(sc, "Boom out", [core.Row("Boom", 0.0, DEG(25))])
    lead_motions.set_position(lm, 100.0)


def _turntable(sc):
    turntable.make(sc)


def _hide_selected(sc):
    for o in sc.objects:
        o.select_set(False)
    part(sc, "COVER").select_set(True)
    assert bpy.ops.fresing.hide_selected() == {"FINISHED"}


def _go_to_scene(sc):
    states.save_shot(sc, "Front")
    assert bpy.ops.fresing.shot_apply(name="Front") == {"FINISHED"}


@pytest.mark.parametrize("take_off", [_lead_slider, _turntable, _hide_selected, _go_to_scene],
                         ids=["lead slider", "turntable", "hide selected", "go to scene"])
def test_an_edit_survives_what_takes_the_build_off(scene, take_off):
    sc = scene
    a = built_and_edited(sc)
    take_off(sc)
    assert not animation.has_keys(sc)
    assert animation.kept_edits(sc, "Boom up") == ["joint 'Boom'"]
    r = animation.bake(sc, sc.fresing.animations["Boom up"])
    assert any("Kept your own change" in w and "'Boom'" in w for w in r["warnings"]), r
    assert last_value(sc) == pytest.approx(EDIT, abs=1e-5)
    assert sc.get(animation.KEPT) == "joint 'Boom'"
    assert animation.kept_edits(sc, "Boom up") == []        # it lives on the built keys again
    del a


def test_fit_camera_keeps_the_edit(scene):
    sc = scene
    built_and_edited(sc)
    cam = sc.camera or next(o for o in sc.objects if o.type == "CAMERA")
    sc.camera = cam
    assert bpy.ops.fresing.anim_fit_camera() == {"FINISHED"}
    assert animation.has_keys(sc)
    assert last_value(sc) == pytest.approx(EDIT, abs=1e-5)


def test_stop_animation_lets_the_edit_go(scene):
    sc = scene
    a = built_and_edited(sc)
    assert bpy.ops.fresing.anim_clear() == {"FINISHED"}
    assert animation.kept_edits(sc, "Boom up") == []
    assert animation.EDITS not in sc
    r = animation.bake(sc, a)
    assert not r["warnings"], r
    assert last_value(sc) == pytest.approx(DEG(30), abs=1e-4)


def test_the_edit_survives_a_save_while_taken_off(scene, tmp_path):
    sc = scene
    built_and_edited(sc)
    _lead_slider(sc)
    path = str(tmp_path / "kept.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    animation.bake(sc, sc.fresing.animations["Boom up"])
    assert last_value(sc) == pytest.approx(EDIT, abs=1e-5)


def test_renaming_or_removing_the_animation_carries_its_edits(scene):
    sc = scene
    a = built_and_edited(sc)
    _turntable(sc)
    a.name = "Boom high"
    assert animation.kept_edits(sc, "Boom high") == ["joint 'Boom'"]
    sc.fresing.animations_index = list(sc.fresing.animations).index(a)
    assert bpy.ops.fresing.anim_remove() == {"FINISHED"}
    assert animation.kept_edits(sc, "Boom high") == []


# ---------------------------------------------------------------------------
# row 3: curves of the user's own, and edits per animation
# ---------------------------------------------------------------------------

def test_a_new_curve_on_the_camera_survives_the_next_build(scene):
    sc = scene
    a = turntable.make(sc)["animation"]
    animation.bake(sc, a)
    cam = sc.camera
    assert cam is not None and cam.type == "CAMERA"
    cam.data.dof.aperture_fstop = 2.0
    cam.data.keyframe_insert("dof.aperture_fstop", frame=1)
    cam.data.dof.aperture_fstop = 11.0
    cam.data.keyframe_insert("dof.aperture_fstop", frame=20)
    r = animation.bake(sc, a)
    assert not any("replaced" in w for w in r["warnings"]), r
    cam = sc.camera
    sc.frame_set(20)
    assert cam.data.dof.aperture_fstop == pytest.approx(11.0, abs=1e-4)
    sc.frame_set(1)
    assert cam.data.dof.aperture_fstop == pytest.approx(2.0, abs=1e-4)


def test_a_new_curve_on_a_joint_helper_survives_the_next_build(scene):
    sc = scene
    a = add_anim(sc)
    animation.bake(sc, a)
    m = joints.find(sc, "Boom").motion
    m["my_glow"] = 0.0
    m.keyframe_insert('["my_glow"]', frame=1)
    m["my_glow"] = 5.0
    m.keyframe_insert('["my_glow"]', frame=30)
    assert m.animation_data.action.get(animation.TAG)            # it went into the built action
    r = animation.bake(sc, a)
    assert any("Kept your own change" in w and "joint 'Boom'" in w for w in r["warnings"]), r
    fc = animation._bag(m).fcurves.find('["my_glow"]', index=0)
    assert fc is not None and len(fc.keyframe_points) == 2
    sc.frame_set(30)
    assert m["my_glow"] == pytest.approx(5.0, abs=1e-4)


def test_an_edit_stays_with_its_animation_while_another_is_built(scene):
    sc = scene
    built_and_edited(sc)
    b = add_anim(sc, "Boom a bit", angle=10.0)
    r = animation.bake(sc, b)
    assert not any("replaced" in w for w in r["warnings"]), r                 # (0380 row 3b: the wrong reason)
    assert any("'Boom up' is kept for its next Build" in w for w in r["warnings"]), r
    assert last_value(sc) == pytest.approx(DEG(10), abs=1e-4)
    r = animation.bake(sc, sc.fresing.animations["Boom up"])
    assert any("Kept your own change" in w for w in r["warnings"]), r
    assert last_value(sc) == pytest.approx(EDIT, abs=1e-5)


# ---------------------------------------------------------------------------
# row 7: Build leaves Quality and Size alone
# ---------------------------------------------------------------------------

def test_build_leaves_the_picture_settings_alone(scene):
    sc = scene
    s = sc.fresing
    s.quality, s.out_resolution = "final", "hd"
    states.save_shot(sc, "Start")
    a = add_anim(sc)
    a.start_shot = "Start"
    s.quality, s.out_resolution = "draft", "preview"
    animation.bake(sc, a)
    assert (s.quality, s.out_resolution) == ("draft", "preview")
    animation.clear_keys(sc)
    states.apply_shot(sc, "Start")                               # Go to the scene still puts them back
    assert (s.quality, s.out_resolution) == ("final", "hd")


# ---------------------------------------------------------------------------
# row 17: Edit keys in the Graph Editor
# ---------------------------------------------------------------------------

def test_the_graph_editor_button_shows_the_joint_helpers(scene):
    sc = scene
    a = add_anim(sc)
    assert not bpy.ops.fresing.anim_graph.poll()                 # nothing built
    animation.bake(sc, a)
    m = joints.find(sc, "Boom").motion
    assert animation.graph_targets(sc, [part(sc, "BOOM")]) == [m]
    assert animation.graph_targets(sc, []) == [m]                 # nothing picked: every built joint
    assert m.hide_get()
    assert bpy.ops.fresing.anim_graph() == {"FINISHED"}
    assert not m.hide_get() and m.select_get()
    animation.clear_keys(sc)
    assert m.hide_get() and animation.GRAPH_SHOWN not in m        # hidden again with the Build


# ---------------------------------------------------------------------------
# rows 20, 27, 30: the panels
# ---------------------------------------------------------------------------

class Layout:
    """Records what a panel draws: rows, labels, operators, folds."""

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


def _draw(cls, sc, monkeypatch, mod):
    lay = Layout()
    monkeypatch.setattr(mod, "big", lambda layout, op, text="", *a, **k: lay.log.append(("op", op, text)))
    monkeypatch.setattr(mod, "wrap", lambda layout, ctx, text, **k: lay.log.append(("wrap", text)))
    monkeypatch.setattr(mod, "gap", lambda *a, **k: None)
    cls.draw(type("P", (), {"layout": lay})(), type("C", (), {"scene": sc})())
    return lay.log


def test_the_motion_panel_draws_the_same_rows_built_or_not(scene, monkeypatch):
    from fresing_render.blender import ui_motion
    sc = scene
    a = add_anim(sc)
    before = _draw(ui_motion.FRESING_PT_motion, sc, monkeypatch, ui_motion)
    animation.bake(sc, a)
    after = _draw(ui_motion.FRESING_PT_motion, sc, monkeypatch, ui_motion)
    kinds = [x[0] if x[0] in ("row", "wrap") else "item" for x in before]
    assert kinds == [x[0] if x[0] in ("row", "wrap") else "item" for x in after]   # the same rows: nothing moves
    assert ("op", "fresing.anim_clear", "Stop it to move joints by hand") in after
    assert not any(x[0] == "wrap" for x in after)                 # no box of lines that comes and goes


def test_the_stop_tooltip_says_your_changed_keys_go(scene):
    sc = scene
    built_and_edited(sc)
    ctx = type("C", (), {"scene": sc})()
    cls = bpy.types.FRESING_OT_anim_clear
    text = cls.description(ctx, None)
    assert "'Boom up' is built" in text
    assert "Your own change to the keys of joint 'Boom' goes too" in text
    assert "your own change" not in cls.description(type("C", (), {"scene": None})(), None).lower()


def test_build_says_the_kept_keys_in_6_animation(scene):
    sc = scene
    a = built_and_edited(sc)
    _turntable(sc)
    sc.fresing.animations_index = list(sc.fresing.animations).index(a)
    assert bpy.ops.fresing.anim_build() == {"FINISHED"}
    assert "your own keys of joint 'Boom' kept" in sc.fresing.last_message
    assert sc.get(animation.KEPT) == "joint 'Boom'"
    animation.clear_keys(sc, forget=True)
    assert animation.KEPT not in sc


def test_the_product_video_fold_and_the_queue_line_words(scene, monkeypatch):
    from fresing_render.blender import ui_motion
    titles = []
    monkeypatch.setattr(ui_motion, "fold", lambda layout, key, title, *a, **k: titles.append(title) or None)
    monkeypatch.setattr(ui_motion, "big", lambda *a, **k: None)
    monkeypatch.setattr(ui_motion, "wrap", lambda *a, **k: None)
    ui_motion._draw_product_video(Layout(), type("C", (), {"scene": scene})())
    assert titles == ["Product video settings"]                   # not the button's own words again
    src = open(ui_motion.__file__, encoding="utf-8").read()
    assert "Render animation in {where('animation')}" not in src  # 6 Animation is hidden in the Client view
