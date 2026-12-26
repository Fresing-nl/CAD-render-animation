"""Task 0600: Exploded views' "Drag in the view" never holds the mouse.

* Only the operators listed in ``GRABS`` may hold the mouse (``BLOCKING`` / ``GRAB_CURSOR`` in ``bl_options``): Blender
  then wraps the pointer in the window the operator was started in. ``fresing.xv_drag`` had both and, pressed in the
  Exploded views window, trapped the mouse there (failed before the fix: the list held ``fresing.xv_drag``).
* A press in another window while a drag runs ends it first: Esc / right-click put the piece back, the drag's own keys
  (X Y Z, digits, Return) go to it, anything else keeps the move and then does its own thing.
"""
from __future__ import annotations

import ast
import os

import pytest

ROOT = os.path.join(os.path.dirname(__file__), "..", "fresing_render")

# operator id -> why it may hold the mouse
GRABS = {
    "fresing.view_turn": "turning the view with the middle mouse button wraps the pointer like Blender's own turn; it "
                         "starts only in the window whose 3D view the button is pressed in",
}


def _grabbing_operators():
    found = {}
    for top, _dirs, files in os.walk(ROOT):
        for name in files:
            if not name.endswith(".py"):
                continue
            path = os.path.join(top, name)
            with open(path, encoding="utf-8") as fh:
                tree = ast.parse(fh.read(), path)
            for cls in (n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)):
                idname, options = None, set()
                for st in cls.body:
                    if not isinstance(st, ast.Assign):
                        continue
                    for t in st.targets:
                        if isinstance(t, ast.Name) and t.id == "bl_idname" and isinstance(st.value, ast.Constant):
                            idname = st.value.value
                        if isinstance(t, ast.Name) and t.id == "bl_options":
                            options |= {c.value for c in ast.walk(st.value) if isinstance(c, ast.Constant)}
                if options & {"BLOCKING", "GRAB_CURSOR", "GRAB_CURSOR_X", "GRAB_CURSOR_Y"}:
                    found[idname or cls.name] = os.path.relpath(path, ROOT)
    return found


def test_only_the_listed_operators_hold_the_mouse():
    found = _grabbing_operators()
    assert set(found) == set(GRABS), (
        "Operators with BLOCKING / GRAB_CURSOR hold the mouse in the window they start in (task 0600). New: "
        f"{sorted(set(found) - set(GRABS))}, gone: {sorted(set(GRABS) - set(found))} – {found}")


def test_the_drag_does_not_hold_the_mouse():
    assert "fresing.xv_drag" not in _grabbing_operators()


bpy = pytest.importorskip("bpy")

from fresing_render.blender import ops_xviews  # noqa: E402


class _Op:
    def __init__(self):
        self.done = []

    def keep(self, context):
        self.done.append("keep")

    def back(self, context):
        self.done.append("back")


@pytest.fixture
def drag():
    saved = dict(ops_xviews._DRAG)
    op = _Op()
    ops_xviews._DRAG.update(op=op, end=None, keys=[], out=False)
    yield op
    ops_xviews._DRAG.clear()
    ops_xviews._DRAG.update(saved)


def test_no_drag_no_rule():
    saved = dict(ops_xviews._DRAG)
    ops_xviews._DRAG.update(op=None, end=None)
    try:
        assert ops_xviews.press_elsewhere("LEFTMOUSE") == ""
        assert not ops_xviews.dragging()
    finally:
        ops_xviews._DRAG.update(saved)


@pytest.mark.parametrize("kind", ["ESC", "RIGHTMOUSE"])
def test_esc_or_right_click_elsewhere_puts_back(drag, kind):
    assert ops_xviews.press_elsewhere(kind) == "back"
    assert drag.done == ["back"] and not ops_xviews.dragging()


@pytest.mark.parametrize("kind", ["LEFTMOUSE", "MIDDLEMOUSE", "A", "TAB"])
def test_any_other_press_elsewhere_keeps_first(drag, kind):
    assert ops_xviews.press_elsewhere(kind) == "keep"
    assert drag.done == ["keep"] and ops_xviews._DRAG["end"] == "keep" and not ops_xviews.dragging()
    assert ops_xviews.press_elsewhere("ESC") == ""          # ended: a second press does nothing to it
    assert drag.done == ["keep"]


def test_ctrl_z_elsewhere_keeps_first(drag):
    assert ops_xviews.press_elsewhere("Z", "z", ctrl=True) == "keep"
    assert drag.done == ["keep"]


@pytest.mark.parametrize("kind,uni", [("X", "x"), ("Y", "y"), ("Z", "z"), ("ONE", "1"), ("PERIOD", "."),
                                      ("MINUS", "-"), ("BACK_SPACE", ""), ("RET", "")])
def test_the_drags_own_keys_go_to_it(drag, kind, uni):
    assert ops_xviews.press_elsewhere(kind, uni) == "key"
    assert ops_xviews._DRAG["keys"] == [(kind, uni)] and ops_xviews.dragging() and drag.done == []
