"""Task 0585g: the step kinds of 6 Animation, one file each in ``fresing_render/blender/steps/``.

- the kinds' ids and numbers are the saved ones (``tests/data/compat/fields.json``): a renumber or an insert fails;
- ``props.BLOCK_KINDS`` and the + menu are built from the registry, in number order;
- a used id or number is refused at register;
- a kind file imports nothing but the registry at its top (``props.py`` imports the registry while it loads);
- **a new kind is one new file**: a copy of the app with one more file in ``steps/`` (number 99, test only) shows the
  kind in the + menu, adds it, labels it, bakes it and draws its box – no other file touched;
- the dump of every step kind in 16 tour sets (labels, list rows, step boxes, Build's keys) equals the one made on
  ``main`` before the move (``tests/data/steps_0585g/``, ``tools/steps_dump_0585g.py``).
"""

from __future__ import annotations

import ast
import json
import os
import shutil
import subprocess
import sys

import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
STEPS = os.path.join(ROOT, "fresing_render", "blender", "steps")
FIELDS = os.path.join(ROOT, "tests", "data", "compat", "fields.json")
DUMP = os.path.join(ROOT, "tests", "data", "steps_0585g", "dump.json.gz")


def _registry():
    from fresing_render.blender import steps
    return steps


def test_ids_and_numbers_are_the_saved_ones():
    """Blender stores a step's kind as its number: every kind keeps the number fields.json froze, none is missing."""
    with open(FIELDS, encoding="utf-8") as fh:
        frozen = json.load(fh)["fields"]["FRAnimBlock.kind"]["items"]
    steps = _registry()
    got = {k.id: k.number for k in steps.all()}
    assert got["JET"] == 26
    assert got == frozen
    assert [k.number for k in steps.all()] == sorted(got.values())


def test_block_kinds_and_the_plus_menu_come_from_the_registry():
    steps = _registry()
    items = steps.enum_items()
    assert [i[0] for i in items] == [k.id for k in steps.all()]
    assert all(len(i) == 5 and i[1] and i[2] and i[3] for i in items)
    # the + menu's own words for a few kinds (as before the move)
    menu = {k.id: k.menu_label() for k in steps.all()}
    assert menu["SHOW"] == "Show subassembly" and menu["FADE_IN"] == "Fade in subassembly"
    assert menu["JOINT"] == "Move joint" and menu["XVIEW"] == "Explode to view"


def test_the_flags_say_what_the_old_lists_said():
    steps = _registry()
    assert set(steps.ids(motion=True)) == {"JOINT", "MOTOR", "CYLINDER", "MECHANISM", "GCODE", "POSE", "SEQUENCE",
                                           "CAD", "XVIEW", "DRIVE", "BED", "CABLE_LIFT", "SHIP", "TRAIN", "RAIL_WORK", "TRUCK_CRANE"}
    assert set(steps.ids(picks_joint=True)) == {"JOINT", "MOTOR"}
    assert set(steps.ids(instant_always=True)) == {"SHOW", "HIDE", "SCREEN"}
    assert {k.id for k in steps.all() if k.length != steps.LASTS} == {"GCODE", "SEQUENCE", "DRIVE", "CABLE_LIFT", "TRAIN", "RAIL_WORK", "TRUCK_CRANE"}
    assert {k.id: k.new_duration for k in steps.all() if k.new_duration != 2.0} == {
        "SHOW": 0.0, "HIDE": 0.0, "SCREEN": 0.0, "FADE_OUT": 1.0, "FADE_IN": 1.0, "CAMERA_MOVE": 6.0, "BED": 12.0, "SHIP": 15.0, "JET": 3.0}
    assert all(k.label_of and k.draw and (k.bake or k.after) for k in steps.all())    # SCREEN keys once, in after (0579d)


def test_a_used_id_or_number_is_refused():
    steps = _registry()
    with pytest.raises(ValueError, match="there already"):
        steps.register(steps.Kind("JOINT", 99, "x", "x", "DOT"))
    with pytest.raises(ValueError, match="number 16 is taken by 'XVIEW'"):
        steps.register(steps.Kind("NEWKIND", 16, "x", "x", "DOT"))
    assert steps.get("NEWKIND") is None and 99 not in {k.number for k in steps.all()}
    k = steps.register(steps.Kind("NEWKIND", 99, "x", "x", "DOT"))
    try:
        assert steps.all()[-1] is k
    finally:
        steps.unregister("NEWKIND")
    assert steps.get("NEWKIND") is None


def test_every_kind_file_is_found_and_imports_only_the_registry_at_its_top():
    """``props.py`` builds ``BLOCK_KINDS`` while it loads: a kind file that imported ``bpy`` types, ``props`` or another
    app module at its top could come back to a half-loaded ``props``."""
    steps = _registry()
    files = steps.found()
    assert len(files) == 26 and "_common" not in files          # 15 of 0585g + screen (0579d) + drive (0846c) +
    #                                                              camera_move (0854b) + ground (0869b) + bed (0889c) + cable_lift (0870d) + ship (0890f) + train (0905e2) + rail_work (0905f) + jet (0898c)
    for name in files + ["_common"]:
        with open(os.path.join(STEPS, name + ".py"), encoding="utf-8") as fh:
            tree = ast.parse(fh.read())
        for node in tree.body:
            if isinstance(node, ast.Import):          # (the standard library is fine; bpy, mathutils are not)
                for n in node.names:
                    assert n.name.split(".")[0] in sys.stdlib_module_names, \
                        f"{name}.py: 'import {n.name}' at its top – import it inside a function"
            if isinstance(node, ast.ImportFrom):
                ok = node.module == "__future__" or (node.level == 1 and node.module in (None, "_common"))
                assert ok, f"{name}.py imports '{node.module}' at its top: only the registry (props.py loads it)"


def test_no_kind_chain_is_left_in_the_four_files():
    """The four files ask the registry: no ``kind ==`` chain over the step kinds is left in them."""
    ids = [k.id for k in _registry().all()]
    for rel in ("animation.py", "ui_motion.py", "ops_motion.py"):
        with open(os.path.join(ROOT, "fresing_render", "blender", rel), encoding="utf-8") as fh:
            text = fh.read()
        n = sum(text.count(f'kind == "{i}"') + text.count(f'kind != "{i}"') for i in ids)
        # left on purpose (named in the task's report): Back to CAD's look past a Take apart (apart_before, 2),
        # the light Build of joint steps only (_joints_only, 1), the cameras the steps cut to (_cameras_of, 1)
        assert n <= {"animation.py": 4}.get(rel, 0), (rel, n)


# ---------------------------------------------------------------------------
# in Blender (the bpy module)
# ---------------------------------------------------------------------------

DUMMY = '''"""A step kind for the test only (task 0585g): one file, number 99."""

from __future__ import annotations

from . import Kind


def label(b) -> str:
    return f"Dummy for {b.duration:.1f} s"


def bake(k, b, f0, f1) -> None:
    k.warnings.append(f"dummy baked {f0}-{f1}")


def draw(context, box, col, scene, a, b) -> None:
    box.label(text="The dummy's own row")


def add(context, a, b) -> None:
    b.duration = 3.0


KINDS = (Kind("DUMMY", 99, "Dummy step", "A step kind made by a test", "QUESTION", label_of=label, bake=bake,
              draw=draw, add=add),)
'''

CHILD = r'''
import json, sys
import bpy
import addon_utils
sys.path.insert(0, sys.argv[1])
import fresing_render
assert fresing_render.__file__.startswith(sys.argv[1]), fresing_render.__file__
bpy.ops.wm.read_factory_settings(use_empty=True)
fresing_render.register()
from fresing_render.blender import animation, ui_motion
out = {}
op = bpy.ops.fresing.block_add.get_rna_type().properties["kind"]
out["menu"] = [(i.identifier, i.name, i.value) for i in op.enum_items]
from fresing_render.blender import props
prop = props.FRAnimBlock.bl_rna.properties["kind"]
out["enum"] = [(i.identifier, i.value) for i in prop.enum_items]
bpy.ops.fresing.anim_add()
assert bpy.ops.fresing.block_add(kind="DUMMY") == {"FINISHED"}
scene = bpy.context.scene
a = animation.active(scene)
b = a.blocks[-1]
out["kind"], out["duration"], out["label"] = b.kind, b.duration, animation.block_label(b)
out["instant"] = animation.is_instant(b)
out["warnings"] = animation.bake(scene, a)["warnings"]
log = []
class L:
    def __getattr__(self, name):
        def f(*a, **k):
            log.append([name, k.get("text", ""), k.get("icon", "")])
            return L()
        return f
    def __setattr__(self, n, v):
        pass
ui_motion.FRESING_PT_animation.draw(type("P", (), {"layout": L()})(), bpy.context)
out["drawn"] = log
fresing_render.unregister()
print("RESULT " + json.dumps(out))
'''


def _python():
    pytest.importorskip("bpy")
    return sys.executable


def test_a_new_kind_is_one_new_file(tmp_path):
    """A copy of the app with ONE more file, ``steps/dummy.py`` (number 99): the + menu lists it, the + adds it with
    its own settings, its label, Build and step box are its own – nothing else of the app was changed."""
    py = _python()
    app = tmp_path / "app"
    shutil.copytree(os.path.join(ROOT, "fresing_render"), app / "fresing_render",
                    ignore=shutil.ignore_patterns("__pycache__", "data"))
    os.symlink(os.path.join(ROOT, "fresing_render", "data"), app / "fresing_render" / "data")
    (app / "fresing_render" / "blender" / "steps" / "dummy.py").write_text(DUMMY, encoding="utf-8")
    script = tmp_path / "child.py"
    script.write_text(CHILD, encoding="utf-8")
    env = dict(os.environ, FRESING_WORKSPACE_START="All functions")
    r = subprocess.run([py, str(script), str(app)], capture_output=True, text=True, timeout=600, env=env)
    line = next((x for x in r.stdout.splitlines() if x.startswith("RESULT ")), None)
    assert line, r.stdout[-3000:] + r.stderr[-3000:]
    out = json.loads(line[7:])
    assert out["menu"][-1] == ["DUMMY", "Dummy step", 99]
    assert out["enum"][-1] == ["DUMMY", 99] and ["XVIEW", 16] in out["enum"]
    assert (out["kind"], out["duration"], out["label"], out["instant"]) == ("DUMMY", 3.0, "Dummy for 3.0 s", False)
    assert any(w.startswith("dummy baked 1-") for w in out["warnings"]), out["warnings"]
    assert ["label", "The dummy's own row", ""] in out["drawn"]
    assert ["label", "Dummy for 3.0 s", "QUESTION"] in out["drawn"]         # the box's title: its label and icon


def test_the_dump_equals_the_one_made_on_main_before_the_move(tmp_path):
    """Every step of 16 tour sets, and one step of each kind added in each: settings, label, instant, list row, step
    box, and Build's warnings and keys – the same as on main before the move (``tools/steps_dump_0585g.py``)."""
    py = _python()
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    try:
        import steps_dump_0585g as D
    finally:
        sys.path.pop(0)
    out = str(tmp_path / "now.json.gz")
    r = subprocess.run([py, os.path.join(ROOT, "tools", "steps_dump_0585g.py"), out], capture_output=True, text=True,
                       timeout=900)
    assert r.returncode == 0 and os.path.isfile(out), r.stdout[-3000:] + r.stderr[-3000:]
    want, got = D.read(DUMP), D.read(out)
    # the dump holds the kinds of 0585g; a kind added later (SCREEN 0579d, DRIVE 0846c, CAMERA_MOVE 0854b, GROUND 0869b, BED 0889c,
    # CABLE_LIFT 0870d, SHIP 0890f, TRAIN 0905e2, RAIL_WORK 0905f, JET 0898c) is in the new dump only, and its fields
    # (appended to FRAnimBlock) are compared only where the old dump has them
    later = {"SCREEN", "DRIVE", "CAMERA_MOVE", "GROUND", "BED", "CABLE_LIFT", "SHIP", "TRAIN", "RAIL_WORK", "JET", "TRUCK_CRANE"}             # (the crane set has a film of CAMERA_MOVE steps)
    assert set(got["kinds_seen"]) - later == set(D.KINDS) == {k.id for k in _registry().all()} - later
    assert got["errors"] == {} and sorted(got["sets"]) == sorted(want["sets"])
    for set_id, anims in want["sets"].items():
        assert sorted(got["sets"][set_id]) == sorted(anims), set_id
        for name, a in anims.items():
            g = got["sets"][set_id][name]
            for i, (sw, sg) in enumerate(zip(a["steps"], g["steps"])):
                for key in sw:
                    w, g_ = sw[key], sg[key]
                    if key == "settings":
                        g_ = {k: v for k, v in g_.items() if k in w}
                    assert g_ == w, f"{set_id} / {name} / step {i + 1} ({sw['kind']}): {key} differs"
            assert len(g["steps"]) == len(a["steps"]), (set_id, name)
            _same_build(g["build"], a["build"], f"{set_id} / {name}: Build differs")


def _near(a, b, tol=1e-4) -> bool:
    """Two key points (frame, value, interpolation, easing) alike but for rounding noise."""
    if a is None or b is None or len(a) != len(b):
        return a == b
    return all(abs(x - y) <= tol if isinstance(x, float) and isinstance(y, float) else x == y for x, y in zip(a, b))


def _same_build(got: dict, want: dict, why: str) -> None:
    """Build's warnings, frames and keys as in the dump. A key's hash is taken over its points rounded to 5 decimals,
    so a value lying on a rounding boundary flips it on another processor (task 0704: the lay set's camera x after task
    0716's model, -47.48219 on GitHub's runners and -47.48217 in the dump): such a key must keep its count and its
    first and last point (and, since task 0853, what it does between them) within 0.0001. Everything else stays exact."""
    if set(got) != {"warnings", "frames", "keys"} or set(want) != set(got):
        assert got == want, why
        return
    assert got["warnings"] == want["warnings"] and got["frames"] == want["frames"], why
    assert sorted(got["keys"]) == sorted(want["keys"]), why
    for key, w in want["keys"].items():
        g = got["keys"][key]
        if g == w:
            continue
        mid = len(g) == 4 or len(w) == 4 or _near(g[4], w[4])      # what it does between its ends (task 0853)
        assert g[0] == w[0] and _near(g[2], w[2]) and _near(g[3], w[3]) and mid, f"{why}: {key} {g} != {w}"
