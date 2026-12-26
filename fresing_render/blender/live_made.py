"""What a live update makes, kept safe from undo (task 0810).

The milled workpiece, its chips and the coolant are drawn by frame handlers and timers – after the last undo step.
Blender's undo keeps an object, a collection or a material that is the same in the step it leaves and the step it loads
**as it is in memory**. When a live update has meanwhile put a datablock in there that neither step holds, the undo frees
that datablock and the kept one points at freed memory: the app stops at the next read (0682's hoses, 0724's F7: the
"FR Chip shapes" collection after a model update, Ctrl+Z twice, Ctrl+Shift+Z).

Two rules, and this module is the second one:

1. A live update writes into the datablocks that are there; it never removes one and makes it again.
2. A datablock it has to make (the first chips, a coolant jet) is told to ``made``. Just before an undo or redo loads,
   ``_on_undo_pre`` takes those out again – Blender clears every pointer to them itself – and right after it the live
   updates draw anew. (No undo step of their own: after a Ctrl+Z the live update would make them again and add a step
   again, and the user would never get past it, nor redo.) One that a later step holds is read from that step.

``with updating():`` marks a live update; what a button makes is in the button's own undo step and not told."""

from __future__ import annotations

from contextlib import contextmanager

import bpy
from bpy.app.handlers import persistent

_STATE = {"live": 0, "undoing": False}
_MADE: dict = {}                      # session_uid -> (collection of bpy.data, name)
_BACK: dict = {}                      # key -> function() that puts something back just before the next undo
_AFTER: list = []                     # functions(scene) that draw a live update anew after an undo


@contextmanager
def updating():
    _STATE["live"] += 1
    try:
        yield
    finally:
        _STATE["live"] -= 1


def made(kind: str, idb):
    """``idb`` was just made (``kind``: its list in ``bpy.data``). Returns it."""
    if _STATE["live"]:
        _MADE[idb.session_uid] = (kind, idb.name)
    return idb


def put_back(key, fn) -> None:
    """A live update gave a part a mesh of its own: ``fn()`` gives the part its old one back just before an undo."""
    if _STATE["live"]:
        _BACK[key] = fn


def undoing() -> bool:
    """True while an undo or redo loads: the project is half read, no live update may write."""
    return _STATE["undoing"]


def draw_again_after_undo(fn) -> None:
    if fn not in _AFTER:
        _AFTER.append(fn)


def take_out() -> int:
    """Takes out what live updates made since the project was opened or the last undo. Returns how many."""
    back = list(_BACK.values())
    _BACK.clear()
    for fn in back:
        fn()
    if not _MADE:
        return 0
    gone, by_uid = [], {}
    for uid, (kind, name) in _MADE.items():
        ids = getattr(bpy.data, kind)
        idb = ids.get(name)
        if idb is None or idb.session_uid != uid:                   # renamed since
            if kind not in by_uid:
                by_uid[kind] = {i.session_uid: i for i in ids}
            idb = by_uid[kind].get(uid)
        if idb is not None:
            gone.append(idb)
    _MADE.clear()
    # a mesh leaves together with every object that shows it (Blender removes those): never a part's
    own = {i for i in gone if isinstance(i, bpy.types.Object)}
    meshes = {i for i in gone if isinstance(i, bpy.types.Mesh)}
    if meshes:
        kept = {ob.data for ob in bpy.data.objects if ob.type == "MESH" and ob.data in meshes and ob not in own}
        gone = [i for i in gone if i not in kept]
    if gone:
        bpy.data.batch_remove(gone)
    return len(gone)


@persistent
def _on_undo_pre(_scene=None, _dummy=None):
    _STATE["undoing"] = True
    if not bpy.app.background and not bpy.app.timers.is_registered(_undo_done):
        bpy.app.timers.register(_undo_done, first_interval=0.0)     # (an undo that sends no post)
    try:
        take_out()
    except Exception as exc:                    # never break an undo over this
        print("Fresing Render: what the live update made could not be taken out:", exc)


def _undo_done():
    _STATE["undoing"] = False
    return None


@persistent
def _on_undo_post(_scene=None, _dummy=None):
    _STATE["undoing"] = False
    if not bpy.app.background and not bpy.app.timers.is_registered(_draw_again):
        bpy.app.timers.register(_draw_again, first_interval=0.05)


def _draw_again():
    if _STATE["undoing"]:
        return 0.05
    for scene in bpy.data.scenes:
        if not hasattr(scene, "fresing"):
            continue
        for fn in _AFTER:
            try:
                with updating():
                    fn(scene)
            except Exception as exc:            # never break the app over a preview update
                print("Fresing Render: not drawn again after undo:", exc)
    return None


@persistent
def _on_load(_dummy=None):
    _MADE.clear()
    _BACK.clear()
    _STATE["undoing"] = False


def _handlers():
    h = bpy.app.handlers
    return ((h.undo_pre, _on_undo_pre), (h.redo_pre, _on_undo_pre), (h.undo_post, _on_undo_post),
            (h.redo_post, _on_undo_post), (h.load_post, _on_load))


def register():
    for lst, fn in _handlers():
        if fn not in lst:
            lst.append(fn)


def unregister():
    for lst, fn in _handlers():
        while fn in lst:
            lst.remove(fn)
    for timer in (_undo_done, _draw_again):
        if bpy.app.timers.is_registered(timer):
            bpy.app.timers.unregister(timer)
    _MADE.clear()
    _BACK.clear()
    _AFTER.clear()
    _STATE.update(live=0, undoing=False)
