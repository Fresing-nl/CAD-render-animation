"""Task 0304: the Learn window's Basics chapter (how the app works, on the test crane) and one short lesson per workspace.

* without Blender: the chapters are read from their files; every built-in workspace but All functions, the Client view
  and Full access has its lesson; every step's function is linked (the learning list opens it);
* in Blender: View (the tour's recipe), Show me and Build it yourself make the same project for every new lesson; every
  step's done is false before its do and true after; a workspace lesson points at a function its workspace shows and
  ends back in All functions; a view step is done by the view's own change (not by a key); the Learn window lists
  Basics first.
"""

import os

import pytest

from fresing_render.core import functions
from fresing_render.core import workspaces as W

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
LESSONS = os.path.join(ROOT, "fresing_render", "blender", "lessons")
BASICS = ["basics_app", "basics_view", "basics_select", "basics_place", "basics_camera", "basics_animate",
          "basics_render"]
WORKSPACE_KEYS = [k for k in W.BUILTIN if k not in ("all", "client", "full")]


def test_the_chapters_are_read_without_blender():
    steps = functions.read_lessons(LESSONS)
    for lid in BASICS:
        assert lid in steps and 2 <= len(steps[lid]) <= 7, lid
        assert steps[lid][0] == "import.step"
    for key in WORKSPACE_KEYS:
        fids = steps[f"ws_{key}"]
        assert len(fids) == 3 and fids[2] == "panel.workspace", key
    for name, fids in steps.items():
        for fid in fids:
            assert functions.FUNCTIONS[fid].lesson, (name, fid)
    got = functions.read_repo(ROOT)
    assert functions.problems(**got) == []


# ---------------------------------------------------------------------------
# in Blender
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def blender(tmp_path_factory):
    bpy = pytest.importorskip("bpy")
    import addon_utils

    import fresing_render
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    from fresing_render.blender import lesson
    real = lesson.lessons_folder
    folder = str(tmp_path_factory.mktemp("lessons"))
    lesson.lessons_folder = lambda: folder                 # the first lesson saves its project here
    yield bpy
    lesson.lessons_folder = real
    fresing_render.unregister()


def test_the_view_moves_are_judged_by_the_view_itself(blender):
    from mathutils import Quaternion, Vector

    from fresing_render.blender import lesson
    q = Quaternion((0.8, 0.35, 0.2, 0.45)).normalized()
    ref = (q, Vector((0, 0, 0)), 10.0, "PERSP")
    same = (q.copy(), Vector((0, 0, 0)), 10.0, "PERSP")
    assert not any(lesson.view_changed(k, ref, same, Vector((5, 0, 0))) for k in ("turn", "pan", "zoom", "axis", "frame"))
    turned = (q @ Quaternion(Vector((0, 0, 1)), 0.6), ref[1], 10.0, "PERSP")
    assert lesson.view_changed("turn", ref, turned) and not lesson.view_changed("pan", ref, turned)
    assert not lesson.view_changed("turn", ref, (q @ Quaternion(Vector((0, 0, 1)), 0.1), ref[1], 10.0, "PERSP"))
    slid = (q, Vector((2.0, 0, 0)), 10.0, "PERSP")
    assert lesson.view_changed("pan", ref, slid) and not lesson.view_changed("turn", ref, slid)
    assert lesson.view_changed("zoom", ref, (q, ref[1], 6.0, "PERSP"))
    assert not lesson.view_changed("zoom", ref, (q, ref[1], 9.0, "PERSP"))
    front = Quaternion(Vector((1, 0, 0)), 1.5707963)              # Numpad 1: looking along +Y
    assert lesson.view_changed("axis", ref, (front, ref[1], 10.0, "PERSP"))
    assert not lesson.view_changed("axis", (front, ref[1], 10.0, "PERSP"), (front, ref[1], 8.0, "PERSP"))
    centre = Vector((5.0, 1.0, 2.0))
    assert lesson.view_changed("frame", ref, (q, centre.copy(), 4.0, "PERSP"), centre)
    assert not lesson.view_changed("frame", ref, (q, Vector((3.0, 1.0, 2.0)), 4.0, "PERSP"), centre)
    assert not lesson.view_changed("turn", None, same)


def fingerprint(scene) -> dict:
    """test_lessons' fingerprint + what the new lessons make: the marks, the workspace, the crane's place and lock,
    the hidden parts, the camera paths."""
    import test_lessons

    from fresing_render.blender import build, lesson, place, workspaces
    out = test_lessons.fingerprint(scene)
    roots = build.model_roots(scene)
    out["marks"] = sorted(lesson.marks(scene))
    out["workspace"] = workspaces.name_of(scene)
    out["place"] = [tuple(round(v, 2) for v in place.numbers(scene, r, "MODEL")) + (place.locked(r),) for r in roots]
    out["hidden"] = sorted(o.get(build.PROP_NAME, "") for o in scene.objects if o.get("fr_hidden"))
    out["paths"] = [(b.camera_mode, len(b.path_points)) for a in scene.fresing.animations for b in a.blocks
                    if b.kind == "CAMERA"]
    return out


@pytest.mark.parametrize("lesson_id", BASICS + [f"ws_{k}" for k in WORKSPACE_KEYS])
def test_view_show_me_and_build_it_yourself_make_the_same_project(blender, lesson_id):
    import test_lessons

    from fresing_render.blender import highlight, lesson
    les = lesson.LESSONS[lesson_id]
    assert les.chapter == (lesson.BASICS if lesson_id.startswith("basics") else lesson.WORKSPACES)
    assert lesson.handlers_left() == [] and highlight.handlers_left() == []
    sc = lesson.new_project(lesson_id)
    first = lesson.first_not_done(sc, les)
    assert first == (1 if les.chapter == lesson.BASICS else 0)      # the import is in; a workspace lesson has none
    for k, st in enumerate(les.steps[first:], first):
        assert not lesson.is_done(sc, st), f"step {k + 1} '{st.title}' counts as done before it was done"
        lesson.do(sc, st)
        assert lesson.is_done(sc, st), f"step {k + 1} '{st.title}': done() is false after do()"
        assert lesson.first_not_done(sc, les) == k + 1, f"step {k + 1} '{st.title}' undid an earlier step"
    sc = lesson.new_project(lesson_id)
    lesson.run(sc, lesson_id)
    view = fingerprint(sc)
    sc = lesson.new_project(lesson_id)
    lesson.start(sc, lesson_id, "SHOW")
    test_lessons._show_me_to_the_end(blender, sc, lesson)
    show = fingerprint(sc)
    lesson.stop(forget=True)
    sc = lesson.new_project(lesson_id)
    lesson.start(sc, lesson_id, "BUILD")
    test_lessons._build_to_the_end(sc, lesson)
    build = fingerprint(sc)
    lesson.stop(forget=True)
    assert show == build
    left_out = [st for st in les.steps if not st.view]
    if left_out:                                   # View neither saves nor renders: those steps are only yours
        assert not any(lesson.is_done(lesson.new_project(lesson_id), st) for st in left_out)
    assert view == show
    if les.chapter == lesson.WORKSPACES:
        assert show["workspace"] == "All functions"
    assert lesson.handlers_left() == [] and highlight.handlers_left() == []


@pytest.mark.parametrize("key", WORKSPACE_KEYS)
def test_a_workspace_lesson_points_at_what_its_workspace_shows(blender, key):
    from fresing_render.blender import lesson, workspaces
    les = lesson.LESSONS[f"ws_{key}"]
    name = W.BUILTIN[key][0]
    assert les.title == name and name in les.steps[0].title
    sc = lesson.new_project(les.id)
    lesson.do(sc, les.steps[0])
    assert workspaces.name_of(sc) == name and lesson.is_done(sc, les.steps[0])
    look = les.steps[1]
    assert look.read and workspaces.shows(sc, look.function), f"{name} does not show {look.function}"
    f = functions.FUNCTIONS[look.function]
    assert f.panel.startswith("FRESING_PT_") and not workspaces.panel_hidden(sc, f.panel), (name, f.panel)
    lesson.do(sc, les.steps[1])
    lesson.do(sc, les.steps[2])
    assert workspaces.name_of(sc) == "All functions" and lesson.first_not_done(sc, les) == 3


def test_a_read_step_waits_for_got_it_and_back_takes_it_away(blender):
    import time

    from fresing_render.blender import lesson
    sc = lesson.new_project("basics_app")
    lesson.start(sc, "basics_app", "BUILD")
    st = lesson.step()
    assert st.read and lesson.state()["step"] == 1
    lesson.tick(sc, now=time.time() + 60)
    assert lesson.state()["step"] == 1 and lesson.state()["phase"] == "wait"     # reading takes as long as it takes
    assert lesson.do_step(sc)                                                    # Got it
    lesson.tick(sc, now=time.time() + lesson.DONE_PAUSE + 0.1)
    assert lesson.state()["step"] == 2
    del sc[lesson.MARKS]                                                         # as undo takes the mark away
    lesson._after_undo()
    assert lesson.state()["step"] == 1
    lesson.stop(forget=True)


def test_a_workspace_switch_counts_however_it_was_done(blender):
    from fresing_render.blender import lesson, workspaces
    sc = lesson.new_project("ws_cnc")
    les = lesson.LESSONS["ws_cnc"]
    workspaces.switch(sc, "CNC & machining")             # not the lesson's button: the user's own way
    assert lesson.first_not_done(sc, les) == 1
    workspaces.switch(sc, "Essentials")                  # back somewhere else than All functions: done too
    assert lesson.first_not_done(sc, les) == 1           # (the look is still to read)
    lesson.do(sc, les.steps[1])
    assert lesson.first_not_done(sc, les) == 3


def test_the_learn_window_lists_basics_first_then_the_samples_then_the_workspaces(blender):
    from fresing_render.blender import lesson, ops_learning
    rows = []

    class Op:
        def __init__(self, idname):
            self.idname = idname

        def __setattr__(self, k, v):
            object.__setattr__(self, k, v)
            if k in ("lesson", "set"):
                rows.append((self.idname, v))

    class Lay:
        enabled = active = True

        def operator(self, idname, **kw):
            return Op(idname)

        def panel(self, idname, default_closed=False):
            return Lay(), Lay()

        def split(self, **kw):
            return Lay()

        def __getattr__(self, name):
            if name in ("row", "column", "box", "grid_flow"):
                return lambda *a, **k: Lay()
            return lambda *a, **k: None

    ops_learning.draw_lessons(Lay())
    started = [v for op, v in rows if op == "fresing.learn_start"]
    order = list(dict.fromkeys(started))
    assert order[:7] == BASICS
    assert order[7:11] == ["crane", "mill", "lay", "weather"]    # 0535: Lay vessel (set order 225)
    assert order[11:] == [f"ws_{k}" for k in WORKSPACE_KEYS]
    views = [v for op, v in rows if op == "fresing.learn_view"]
    assert views[:7] == ["basics"] * 7 and "" in views                       # a workspace lesson has nothing to View
    assert lesson.set_of("basics_view") == "basics" and lesson.set_of("crane") == "crane"


def test_the_view_steps_need_no_number_pad_and_the_lesson_panel_comes_first():
    """Task 0713 (B11 row 17): the view steps' own text names the header menu, the number pad only in More; and the
    Lesson panel is above every other left panel, so a step that opens Workspace never pushes Back / Next away."""
    import bpy  # noqa: F401
    from fresing_render.blender import lesson, ui_left, ui_lesson, ui_tour, ui_top, ui_usage  # noqa: F401
    for st in lesson.LESSONS["basics_view"].steps:
        assert "number pad" not in st.say, st.title
    others = [c for c in ui_left.LeftPanel.__subclasses__() if c is not ui_lesson.FRESING_PT_lesson]
    assert ui_lesson.FRESING_PT_lesson in ui_left.LeftPanel.__subclasses__() and len(others) >= 6
    assert all(c.bl_order > ui_lesson.FRESING_PT_lesson.bl_order for c in others), \
        [(c.__name__, c.bl_order) for c in others if c.bl_order <= ui_lesson.FRESING_PT_lesson.bl_order]
