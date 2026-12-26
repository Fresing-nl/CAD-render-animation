"""What the side panel asks at every redraw, kept per file state (task 0482, study 0468 rows 9-11).

A mouse over a button redraws the side panel. Before this file each redraw made a new part tree for the "Explodes:"
line, counted every part for the 2 Structure header and passed over every scene object for the model roots and the
house root: 0.14 / 0.29 / 0.60 / 1.20 s at 11k / 25k / 50k / 100k objects. Now each answer is worked out once and
kept while the file state is the same.

The **file state** is the scene, the file's object count and ``logic``'s tree generation
(raised at every load, undo / redo, import, place, remove, copy, joint attach, and at an object's move or new object
while a part tree is kept). Nothing here is saved in the project: everything is worked out again from the scene.
Since task 0875a also: every update that says an object came, went, was re-parented or hidden (``changed``, called by
``handlers._on_depsgraph``) – and the count, which walks every object, is asked once per redraw instead of 16 times
(``drawing``). When unsure, the answer is worked out again – a stale answer is never kept on purpose: a kept object that Blender has
freed is noticed (``ReferenceError``) and the answer is made again.
"""
from __future__ import annotations

import time

import bpy

from . import build, logic

_C: dict = {"key": None}
STATS = {"made": 0, "kept": 0, "counted": 0}    # tests: answers worked out / taken from the keeping, objects counted
COUNT_S = 0.02                        # s: the panels of one redraw are drawn right after each other
_N: dict = {"n": 0, "at": -1.0, "changed": -1}
_CHANGED = [0]                        # + 1 at every update that says an object came, went, moved in the tree or was hidden
_DRAWING = [0]


def changed() -> None:
    """The scene's objects or collections changed (``handlers._on_depsgraph``)."""
    _CHANGED[0] += 1


class drawing:
    """``with drawing(context):`` round one panel's poll or draw (``panels.install``). While Blender draws a region
    nothing can come or go, so the panels of one redraw share one count of the file's objects."""

    def __init__(self, context):
        self.on = getattr(context, "region", None) is not None

    def __enter__(self):
        _DRAWING[0] += self.on

    def __exit__(self, *_exc):
        _DRAWING[0] -= self.on


def _count() -> int:
    """The file's object count (1.1 ms at 25k, about 4 ms at 100k: Blender walks its list)."""
    if _DRAWING[0]:
        now = time.perf_counter()
        if _N["changed"] == _CHANGED[0] and now - _N["at"] < COUNT_S:
            return _N["n"]
    STATS["counted"] += 1
    n = len(bpy.data.objects)
    if _DRAWING[0]:
        _N.update(n=n, at=now, changed=_CHANGED[0])
    return n


def state_key(scene) -> tuple:
    """The file state the answers belong to (cheap: the file's object count and two numbers)."""
    return (scene.session_uid, _count(), logic._TREE["gen"], _CHANGED[0])     # (two scenes may share a name: a linked one)


def drop() -> None:
    """Forget everything kept (load, undo, import, model update – and tests)."""
    _C.clear()
    _C["key"] = None
    _N["at"] = -1.0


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


def film_camera(scene):
    """The camera a built animation moves (tag ``fr_anim_camera``), or None: found once per file state (task 0875a:
    5 Scene & Render > Web 3D model looked through every object five times a redraw)."""
    def find():
        return next((o for o in scene.objects if o.get("fr_anim_camera") and o.type == "CAMERA"), None)
    ob = _kept("film_camera", scene, find)
    try:
        if ob is None or ob.get("fr_anim_camera"):
            return ob
    except ReferenceError:
        pass
    _C.pop("film_camera", None)                         # freed, or no longer the film's: look again
    return _kept("film_camera", scene, find)


def work_lights(scene) -> list:
    """``weather_sky.work_lights`` kept per file state (14 ms a redraw on a 25,000-part ship)."""
    from . import weather_sky
    try:
        return [o for o in _kept("work_lights", scene, lambda: weather_sky.work_lights(scene))
                if o.get(weather_sky.WORK_TAG) is not None]
    except ReferenceError:                              # one was freed since: look again
        _C.pop("work_lights", None)
        return _kept("work_lights", scene, lambda: weather_sky.work_lights(scene))


def joint_parts(scene, j) -> list:
    """The parts joint ``j`` moves, riders too (``joint_show.joint_parts``), kept per file state – under the joint's own
    motion object, not its name: a rename is no change of the file state, and another joint may take the name."""
    from . import joint_show

    def find():
        main, riders = joint_show.joint_parts(scene, j)
        return main + riders
    key = f"joint:{j.motion.session_uid if j.motion is not None else j.name}"
    parts = _kept(key, scene, find)
    try:
        for o in parts:
            o.name                                      # noqa: B018 - raises for a part that Blender has freed
    except ReferenceError:
        _C.pop(key, None)
        parts = _kept(key, scene, find)
    return parts


def house_walked(scene) -> bool:
    """Is a house root in the scene, found by a walk (a project saved before the house mark): once per file state."""
    from . import house_import
    return _kept("house", scene, lambda: house_import.root(scene) is not None)


def explodes_target(context):
    """``ops_motion._target_subassembly`` on the kept part tree (``logic.cached_tree``), for the "Explodes:" line."""
    s = context.scene.fresing
    ob = context.active_object
    if ob is not None and ob.get(build.PROP_KIND) in build.MODEL_KINDS and ob.select_get():
        return logic.pick_target(context.scene, ob)        # the app's one pick rule (task 0553a)
    if 0 <= s.tree_index < len(s.tree) and s.tree[s.tree_index].obj is not None:
        return s.tree[s.tree_index].obj
    roots = model_roots(context.scene)
    return logic.top_level(roots[0], logic.cached_tree(context.scene)) if roots else None
