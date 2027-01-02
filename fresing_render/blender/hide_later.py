"""The slow half of a hide waits until the mouse rests (task 0875b).

Hiding parts is three things: the eye (the picture), the switches "not rendered" and "disabled in viewports" (the
project's data), and Blender putting its order of work together again so that disabled parts leave every scene update.
Measured: that last one is 1.2-1.7 s of the 2-2.5 s a Hide took on a ship of 25,000 parts, and all it brings is speed (a
drag step 65 instead of 90 ms). So in a window the eye **and the switches are written at once** – the project is right the
moment Hide returns: undo, save, Build, a render, the queue and another project have nothing to finish – and only the new
order of work waits for a moment in which the mouse has rested (``REST``), nothing plays and no click picker, drag or job
runs. On large models the idle check keeps parts ready for Show while their evaluation is still current. No timer
runs then. The first change that makes them stale schedules the slow half again. Playback always calls ``finish``.

**Showing.** A part hidden this way still takes part in every update until then, so showing it again needs no new order of
work either. That is only true while nothing happened since: Blender does not work out what is out of the picture, so a part
whose place, shape, look, joint or constraint changed meanwhile would come back as it was, and an order of work Blender put
together by itself no longer has the part. ``_watch`` reads every update and forgets the parts (``_S["still_in"]``) at
anything but a selection or an eye. When unsure – a change, another frame, an undo, a part not known here – the switch is
written the ordinary way, as before. Parts that another scene or view layer has too are always hidden and shown the
ordinary way: each of those has an order of work of its own.

Never used without a window (tests, the queue, the PC check's own runs): there everything is done at once.
"""

from __future__ import annotations

import functools
import time

import bpy
from bpy.app.handlers import persistent

REST = 1.0                          # s without a mouse move, click or key before the slow half is done
LARGE = 3000                        # keep an unchanged big model ready for Show (1054d)
STEP = 0.25                         # s between two looks
_S: dict = {"still_in": set(),      # session ids: disabled, but still in Blender's order of work
            "layer": None,          # (scene, view layer) they belong to
            "out": set(),           # session ids that a new order of work will leave out: it is due while there are any
            "own": None,            # the next update brings what ``written`` itself told Blender: the stickers it named
            "seen": 0.0, "xy": None}
STATS = {"waited": 0, "made": 0, "silent": 0}      # tests: hides that waited, orders of work made later, silent shows
ALWAYS = [False]                    # tests: also without a window


# ---------------------------------------------------------------------------
# the mouse rests
# ---------------------------------------------------------------------------

def input_seen(kind: str = "", x: int = 0, y: int = 0) -> None:
    """The user's own input (``ops_settings.FRESING_OT_presence``). A move at the same spot is Blender's own, not theirs."""
    if kind in ("MOUSEMOVE", "INBETWEEN_MOUSEMOVE"):
        if _S["xy"] == (x, y):
            return
        _S["xy"] = (x, y)
    _S["seen"] = time.monotonic()


def busy() -> bool:
    """Something runs that a second's stop would disturb: a click picker, a drag, a job, a film, a render."""
    from . import ops_add_drag
    wm = bpy.context.window_manager
    for win in (wm.windows if wm is not None else ()):
        if ops_add_drag.others(win) or (win.screen is not None and win.screen.is_animation_playing):
            return True
    return bpy.app.is_job_running("RENDER") or bpy.app.is_job_running("OBJECT_BAKE")


def rested(seconds: float = REST) -> bool:
    """No input of the user for ``seconds`` and nothing going on."""
    if busy():
        _S["seen"] = time.monotonic()
        return False
    return time.monotonic() - _S["seen"] >= seconds


# ---------------------------------------------------------------------------
# hiding and showing (logic.set_visible_flags_many)
# ---------------------------------------------------------------------------

def _layer(vl):
    return (vl.id_data.session_uid, vl.name)


def can_wait(vl) -> bool:
    """Every window shows this view layer, and no job reads parts that must be out of (or in) the updates right now."""
    from . import logic
    if logic.awake._depth.get(vl.id_data.name, 0):
        return False
    if ALWAYS[0]:
        return True
    wm = bpy.context.window_manager
    if bpy.app.background or wm is None:
        return False
    here = _layer(vl)
    return all(_layer(w.view_layer) == here and not (w.screen is not None and w.screen.is_animation_playing)
               for w in wm.windows)


def _only_here(vl, objs) -> bool:
    """No other scene or view layer has one of ``objs``, nor a copy of a collection that could hold them."""
    here = vl.id_data
    if len(here.view_layers) != 1:
        return False
    others = [sc for sc in bpy.data.scenes if sc != here and (len(sc.objects) or sc.background_set is not None)]
    if not others:
        return True
    ours = {o.session_uid for o in objs}
    return not any(sc.background_set is not None or any(o.session_uid in ours or o.instance_collection is not None
                                                        for o in sc.objects) for sc in others)


def silent(vl, off: list, on: list) -> bool:
    """May ``off`` be disabled and ``on`` be enabled without a new order of work now? ``on`` only when each of them is
    known to be in it still."""
    if not (off or on) or not can_wait(vl) or not _only_here(vl, off + on):
        return False
    here = _layer(vl)
    if not on:
        return True
    if _S["layer"] != here or any(o.session_uid not in _S["still_in"] for o in on):
        return False
    dg = vl.depsgraph
    return dg is not None and all(o.evaluated_get(dg).is_evaluated for o in on)


def written(vl, off: list, on: list, told=()) -> None:
    """``off`` were disabled and ``on`` enabled silently; ``told``: their stickers, worked out anew at every hide and show."""
    from . import logic, panel_cache
    here = _layer(vl)
    if _S["layer"] != here:
        if _S["out"]:
            _make(vl)                               # the other layer's: together with this one
        _S["layer"], _S["still_in"] = here, set()
    _S["still_in"] -= {o.session_uid for o in on}
    _S["still_in"] |= {o.session_uid for o in off}
    _S["out"] -= {o.session_uid for o in on}
    _S["out"] |= {o.session_uid for o in off}
    _S["own"] = {c.session_uid for c in told}
    if off:
        STATS["waited"] += 1
    if on:
        STATS["silent"] += 1
    logic._TREE["gen"] += 1                         # what a hide always made old: 0482's kept panel answers
    panel_cache.changed()
    _S["seen"] = time.monotonic()
    _schedule()


def _schedule():
    if _S["out"] and not bpy.app.background and not bpy.app.timers.is_registered(_tick):
        bpy.app.timers.register(_tick, first_interval=REST, persistent=True)


def waiting() -> bool:
    return bool(_S["out"])


def _make(vl) -> None:
    from . import logic
    for ob in vl.objects:
        logic._nudge(ob)                            # one object is enough: Blender goes over them all
        break


def finish() -> bool:
    """Make the new order of work now. True when one was waiting."""
    if not _S["out"]:
        return False
    _S["out"] = set()
    _S["still_in"] = set()                          # from the next update on they are out
    try:
        for sc in bpy.data.scenes:
            if _S["layer"] is not None and sc.session_uid == _S["layer"][0]:
                vl = sc.view_layers.get(_S["layer"][1])
                if vl is not None:
                    _make(vl)
                    STATS["made"] += 1
                    return True
    except (ReferenceError, RuntimeError, AttributeError) as exc:    # AttributeError: Blender refuses while it draws
        print("Fresing Render: hidden parts stay in the updates:", exc)
    return False


def at_rest() -> bool:
    """Dropping still-current parts would force a second full rebuild on Show.
    Keep them only while we can prove they are current. All visibility flags are already written.
    """
    if _S["still_in"] and _S["out"] == _S["still_in"] and len(bpy.data.objects) >= LARGE:
        return False
    return finish()


def _tick():
    if not _S["out"]:
        return None
    if not rested():
        return STEP
    if not at_rest():
        return None
    from . import hover
    hover.warm()                                    # the new order drops the click's boxes and tree: made in idle time
    return None


# ---------------------------------------------------------------------------
# handlers
# ---------------------------------------------------------------------------

@functools.lru_cache(maxsize=1)
def _others() -> tuple:
    """Every kind of thing but objects and scenes."""
    kinds = bpy.types.ID.bl_rna.properties["id_type"].enum_items
    return tuple(k.identifier for k in kinds if k.identifier not in ("OBJECT", "SCENE"))


def _nothing_new(depsgraph) -> bool:
    """This update brings a selection, an eye, a switch or what ``written`` said – nothing a hidden part would have to follow
    (an object's own numbers, its colour too, are read again when its switch is written)."""
    own, _S["own"] = _S["own"], None
    if any(depsgraph.id_type_updated(k) for k in _others()):     # (first: an update may name a mesh that was freed, and
        return False                                             # reading that one stops Blender, task 0475)
    for u in depsgraph.updates:
        if isinstance(u.id, bpy.types.Scene):
            continue
        if own and u.id.original.session_uid in own:
            continue
        if u.is_updated_transform or u.is_updated_geometry:
            return False
    return True


def _forget():
    if _S["still_in"]:
        _S["still_in"] = set()
        _schedule()


@persistent
def _watch(scene=None, depsgraph=None):
    """What an update of the scene means for the hidden parts. One that names the collections is Blender's new order of
    work (after every new, removed, re-parented or disabled object): they have left it, nothing waits any more. Anything
    else than a selection or an eye: they may be old, so they come back the ordinary way. Runs during
    ``handlers.pause_live`` too: it only notes."""
    if not (_S["out"] or _S["still_in"]):
        return
    try:
        if depsgraph is None:
            _forget()
            return
        if _S["layer"] is not None and _layer_of(depsgraph) != _S["layer"]:
            return                                  # another scene's or view layer's: this one's is still to be made
        if not depsgraph.id_type_updated("COLLECTION"):
            if _S["still_in"] and not _nothing_new(depsgraph):
                _forget()
            return
    except (AttributeError, ReferenceError, RuntimeError, TypeError):
        _forget()
        return
    _S["out"] = set()
    _forget()


def _layer_of(depsgraph):
    sc = depsgraph.scene
    return (getattr(sc, "original", sc).session_uid, depsgraph.view_layer.name)


@persistent
def _on_frame(scene=None, depsgraph=None):
    """Another frame: everything may stand somewhere else."""
    _watch(scene, depsgraph)
    _forget()


_on_frame.runs_always = True
_watch.runs_always = True                             # handlers.pause_live leaves it on


@persistent
def _unsure(_dummy=None):
    """An undo or redo: Blender may keep or make its order of work. What is due stays due, nothing is taken as known."""
    _forget()


@persistent
def _on_load(_dummy=None):
    _S.update(still_in=set(), layer=None, out=set(), own=None)


@persistent
def _on_play(_scene=None, _depsgraph=None):
    finish()


def _lists():
    h = bpy.app.handlers
    return ((h.depsgraph_update_post, _watch), (h.frame_change_post, _on_frame), (h.undo_post, _unsure),
            (h.redo_post, _unsure), (h.load_post, _on_load), (h.animation_playback_pre, _on_play))


def register():
    _on_load()
    for lst, fn in _lists():
        if fn not in lst:
            lst.append(fn)


def unregister():
    for lst, fn in _lists():
        while fn in lst:
            lst.remove(fn)
    if bpy.app.timers.is_registered(_tick):
        bpy.app.timers.unregister(_tick)
