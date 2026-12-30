"""Task 0681: a pick or a modal of the app ends itself when the user undoes (0670's crashes C1 and C5, 0668's modals).

The real-app tests (``tools/ui_test_pick_undo.py``, ``tools/ui_test_modal_undo.py``) press the keys; these check the
rule's pieces in Blender as a Python module: which keys count, what a modal returns, the undo handler, and that every
modal of the task's list asks first."""

import ast
import os
import re

import pytest

bpy = pytest.importorskip("bpy")

from fresing_render.blender import hover  # noqa: E402

BLENDER = os.path.join(os.path.dirname(__file__), "..", "fresing_render", "blender")


class Event:
    def __init__(self, type="Z", value="PRESS", ctrl=False, shift=False, alt=False, oskey=False):
        self.type, self.value, self.ctrl, self.shift, self.alt, self.oskey = type, value, ctrl, shift, alt, oskey


class Op:
    pass


def test_the_undo_and_redo_keys_count_and_nothing_else():
    assert hover.undo_key(Event("Z", ctrl=True))
    assert hover.undo_key(Event("Z", ctrl=True, shift=True))
    assert not hover.undo_key(Event("Z", value="RELEASE", ctrl=True))       # the press only
    assert not hover.undo_key(Event("Z"))                                    # plain Z
    assert not hover.undo_key(Event("Y", ctrl=True))
    assert not hover.undo_key(Event("MOUSEMOVE", value="NOTHING"))
    assert not hover.undo_key(Event("ESC"))


def test_a_modal_is_told_of_the_key_and_of_an_undo_that_already_ran():
    op = Op()
    hover.watch(op)
    assert hover.undo_asked(op, Event("MOUSEMOVE", value="NOTHING")) == ""
    assert hover.undo_asked(op, Event("Z", ctrl=True)) == "key"
    hover._before_undo()                               # Edit > Undo while the modal waited
    assert hover.undo_asked(op, Event("MOUSEMOVE", value="NOTHING")) == "done"
    late = Op()                                        # a modal that never called watch: from its first event on
    assert hover.undo_asked(late, Event("A")) == ""
    hover._before_undo()
    assert hover.undo_asked(late, Event("A")) == "done"


def test_what_a_modal_returns_when_it_ends_for_the_undo():
    # the key: handed on to Blender's undo; a modal that changed the project gives its work one step first
    assert hover.passed("key", changed=True) == {"FINISHED", "PASS_THROUGH"}
    assert hover.passed("key") == {"CANCELLED", "PASS_THROUGH"}
    # an undo that already ran: a step now would wipe what Ctrl+Shift+Z could bring back
    assert hover.passed("done", changed=True) == {"CANCELLED"}


def test_the_undo_ends_the_running_pick_before_blender_loads_the_step():
    assert ("undo_pre", hover._before_undo) in hover._HANDLERS
    assert ("redo_pre", hover._before_undo) in hover._HANDLERS
    called = []
    hover._S.update(op=Op(), refuse=lambda *a: called.append(a) or "", note=None, hover=None)
    n = hover.undo_count()
    hover._before_undo()
    assert hover.undo_count() == n + 1
    assert hover._S.get("op") is None and hover._S.get("refuse") is None    # its callbacks went with it


def test_check_rotary_axes_has_its_own_undo_step():
    """0670's C5: the check took the built animation off and built it again with no undo step of its own."""
    from fresing_render.blender import ops_doublearm, ops_gcode
    assert "UNDO" in ops_gcode.FRESING_OT_cnc_rotary_check.bl_options
    assert "UNDO" in ops_doublearm.FRESING_OT_cnc_arm_check.bl_options


# The modals of 0668's list (row 2) and the CNC picks: every ``modal`` asks before it does anything else. (A long job in a timer
# keeps the undo away while it runs: ``longjob.swallow_undo``, task 0858e.)
AREA = ("ops_gcode.py", "ops_coolant.py", "ops_lifting.py", "ops_camera_path.py", "ops_cylinders.py", "ops_decals.py",
        "ops_doublearm.py", "ops_lifting_rig.py", "ops_people.py", "ops_route.py")
ASKS = re.compile(r"hover\.undo_asked\(|_undo_end\(|self\._undone\(|longjob\.swallow_undo\(")


def _modals(path):
    tree = ast.parse(open(path, encoding="utf-8").read())
    for cls in (n for n in tree.body if isinstance(n, ast.ClassDef)):
        for fn in cls.body:
            if isinstance(fn, ast.FunctionDef) and fn.name == "modal":
                yield cls.name, ast.get_source_segment(open(path, encoding="utf-8").read(), fn)


def test_every_modal_of_the_list_ends_on_undo():
    missing = []
    seen = 0
    for name in AREA:
        for cls, src in _modals(os.path.join(BLENDER, name)):
            seen += 1
            first = src.split("\n")[1:8]               # the first lines of its body
            if not ASKS.search("\n".join(first)):
                missing.append(f"{name}: {cls}")
    assert seen >= 20
    assert not missing, missing


def test_no_cnc_pick_keeps_the_set_up_from_its_invoke():
    """0670's C1: the refusal kept ``c = gcode.settings(scene)`` from ``invoke`` and read it after the undo freed it."""
    for name in ("ops_gcode.py", "ops_coolant.py"):
        src = open(os.path.join(BLENDER, name), encoding="utf-8").read()
        assert not re.search(r"refuse=lambda[^\n]*\bc\.", src), name
