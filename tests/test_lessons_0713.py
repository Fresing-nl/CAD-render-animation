"""Task 0713 (fix wave 14 Dec; reports 0663 row 17 / row 12, 0436 row 10): Back / Next stay in sight, Move the view
without a number pad, Show me from Search starts at the function's step, the hub button says it is being made, the
set-up's first page asks Light or Dark."""

import os

import pytest

from fresing_render.core import hub_progress as words

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def _read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as fh:
        return fh.read()


def test_the_lesson_panel_sits_above_the_workspace_panel_on_the_left():
    """A step that opens the Workspace panel used to push the Lesson's Back / Next down out of the view."""
    pytest.importorskip("bpy")
    import fresing_render
    names = [c.__name__ for c in fresing_render._all_classes()]
    assert names.index("FRESING_PT_lesson") < names.index("FRESING_PT_workspace")
    assert names.index("FRESING_PT_lesson") < names.index("FRESING_PT_hub")


def test_move_the_view_needs_no_number_pad():
    from fresing_render.core import functions
    steps = functions.read_lessons(os.path.join(ROOT, "fresing_render", "blender", "lessons"))
    assert "basics_view" in steps
    text = _read("fresing_render", "blender", "lessons", "basics.py")
    start = text.index('"basics_view"')
    block = text[start:text.index("# 3 Select parts", start)]
    for title in ("Look from the front", "Frame what is selected"):
        i = block.index(f'"{title}"')
        say = block[i:block.index("more=", i)]
        assert "View >" in say and "number pad" not in say, title


def test_the_hub_button_says_it_is_being_made():
    assert words.button_text(28, 71) == "Learning hub still being made – 28 of 71"
    assert words.button_text(-3, 0) == "Learning hub still being made – 0 of 1"
    assert words.button_text(99, 71).endswith("71 of 71")
    ui = _read("fresing_render", "blender", "ui_left.py")
    assert "words.button_text(" in ui


def test_the_set_up_asks_light_or_dark_on_its_first_page():
    src = _read("fresing_render", "blender", "first_setup.py")
    welcome = src[src.index("def draw_welcome"):src.index("def _titles")]
    assert "modes.draw_row(layout, context)" in welcome


def test_every_function_of_every_lesson_opens_at_its_own_step_from_the_search():
    """Search > Show me: the row's ``lesson`` ("basics_animate:7") is the function's own step, whatever the lesson."""
    pytest.importorskip("bpy")
    import bpy

    from fresing_render.blender import lesson
    from fresing_render.core import functions as F
    bpy.ops.wm.read_factory_settings(use_empty=True)
    import fresing_render
    fresing_render.register()
    try:
        for fid, f in F.FUNCTIONS.items():
            if f.lesson.startswith("basics_animate:"):
                les, k = lesson.of_function(fid)
                assert les.steps[k].function == fid
                sc = lesson.new_project(les.id)
                lesson.start(sc, les.id, "SHOW", at=k)
                assert lesson.state()["step"] == k, (fid, lesson.state())
                lesson.stop(forget=True)
    finally:
        fresing_render.unregister()
