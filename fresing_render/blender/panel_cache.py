"""What the side panel asks at every redraw, kept per file state (task 0482, study 0468 rows 9-11).

A mouse over a button redraws the side panel. Before this file each redraw made a new part tree for the "Explodes:"
line, counted every part for the 2 Structure header and passed over every scene object for the model roots and the
house root: 0.14 / 0.29 / 0.60 / 1.20 s at 11k / 25k / 50k / 100k objects. Now each answer is worked out once and
kept while the file state is the same.

The **file state** is the scene's name, the file's object count and ``logic``'s tree generation
(raised at every load, undo / redo, import, place, remove, copy, joint attach, and at an object's move or new object
while a part tree is kept). Nothing here is saved in the project: everything is worked out again from the scene.
When unsure, the answer is worked out again – a stale answer is never kept on purpose: a kept object that Blender has
freed is noticed (``ReferenceError``) and the answer is made again.
"""
from __future__ import annotations

import bpy

from . import build, logic

_C: dict = {"key": None}
STATS = {"made": 0, "kept": 0}        # tests: how many times an answer was worked out / taken from the keeping


def state_key(scene) -> tuple:
    """The file state the answers belong to (cheap: the file's object count – 1.1 ms at 25k, about 4 ms at 100k – and a number)."""
    return (scene.name, len(bpy.data.objects), logic._TREE["gen"])


def drop() -> None:
    """Forget everything kept (load, undo, import, model update – and tests)."""
    _C.clear()
    _C["key"] = None


def _slot(scene) -> dict:
    key = state_key(scene)
    if _C.get("key") != key:
        _C.clear()
        _C["key"] = key
    return _C


def _kept(name: str, scene, make):
    c = _slot(scene)
    if name in c:
        STATS["kept"] += 1
        return c[name]
    STATS["made"] += 1
    c[name] = value = make()
    return value


def model_roots(scene=None) -> list:
    """``build.model_roots`` kept per file state (a list the caller may not change)."""
    scene = scene or bpy.context.scene
    roots = _kept("roots", scene, lambda: build.model_roots(scene))
    try:
        for r in roots:
            r.name                                      # a root Blender has freed since: make the list again
    except ReferenceError:
        _C.pop("roots", None)
        roots = _kept("roots", scene, lambda: build.model_roots(scene))
    return roots


def part_count(scene=None) -> int:
    """The number of parts (what the 2 Structure header says), kept per file state."""
    scene = scene or bpy.context.scene
    return _kept("parts", scene, lambda: sum(1 for _ in build.iter_parts(scene)))


def house_walked(scene) -> bool:
    """Is a house root in the scene, found by a walk (a project saved before the house mark): once per file state."""
    from . import house_import
    return _kept("house", scene, lambda: house_import.root(scene) is not None)


def explodes_target(context):
    """``ops_motion._target_subassembly`` on the kept part tree (``logic.cached_tree``), for the "Explodes:" line."""
    s = context.scene.fresing
    ob = context.active_object
    tree = None
    if ob is not None and ob.get(build.PROP_KIND) in build.MODEL_KINDS and ob.select_get():
        if ob.get(build.PROP_KIND) == "part" and s.pick_mode == "SUBASSEMBLY":
            ob = logic.subassembly_for_pick(ob, logic.cached_tree(context.scene))
        return ob
    if 0 <= s.tree_index < len(s.tree) and s.tree[s.tree_index].obj is not None:
        return s.tree[s.tree_index].obj
    roots = model_roots(context.scene)
    return logic.top_level(roots[0], logic.cached_tree(context.scene)) if roots else None
