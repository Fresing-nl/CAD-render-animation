"""1054b. A view change is the signal, independent of the kind of mouse or navigation.

The draw callback only records numbers. Apply Cycles' three preview controls once per
gesture in the main loop, never reapply render quality, the world or the device.
"""
from __future__ import annotations

import time

import bpy
from bpy.app.handlers import persistent
from bpy.props import EnumProperty

REST = .2
_views = {}
_live = set()
_RESTORE = "_fr_view_restore"
_handle = None


def _changed(self, context):
    reset()


PREFS = {
    "view_motion": EnumProperty(
        name="Moving the view", default="BALANCED", update=_changed,
        description="Choose how much detail to keep while moving. Live preview clears up when you stop. "
                    "Saved pictures and films keep their quality",
        items=(("SMOOTH", "Smooth", "Use fewer dots in Live preview for easier movement"),
               ("BALANCED", "Balanced", "Adjust to the size and speed of the view"),
               ("SHARP", "Always sharp", "Keep all the detail even while turning or zooming")))
}


def _choice():
    from . import prefs
    return getattr(prefs.get(), "view_motion", "BALANCED")


def pixel_size(choice, pixels, seconds):
    """Choose one step per gesture. A slow previous draw halves each dimension once more."""
    if choice == "SHARP":
        return 1
    step = 1 if pixels <= 600_000 else 2 if pixels <= 2_400_000 else 4
    if choice == "SMOOTH" or seconds > .05:
        step *= 2
    return min(8, step)


def preview(sc):
    return sc.render.preview_pixel_size, sc.cycles.preview_samples, sc.cycles.use_preview_denoising


def _write(sc, values):
    for (owner, name), val in zip(((sc.render, "preview_pixel_size"), (sc.cycles, "preview_samples"),
                                   (sc.cycles, "use_preview_denoising")), values):
        if getattr(owner, name) != val:
            setattr(owner, name, val)


def moving(sc, step):
    key = sc.session_uid
    if key in _live or sc.library:
        return
    old = preview(sc)
    step = max(step, 1 if old[0] == "AUTO" else int(old[0]))
    rough = (str(step), 1, False)
    # Undo can snapshot a gesture. A temporary note on the Cycles settings
    # follows that snapshot (and a scene copy). Remove it before any save.
    sc.cycles[_RESTORE] = f"{old[0]} {old[1]} {int(old[2])} {step}"
    _live.add(key)
    _write(sc, rough)


def _restore(sc):
    _live.discard(sc.session_uid)
    if sc.library or _RESTORE not in sc.cycles:
        return
    note = sc.cycles[_RESTORE]
    del sc.cycles[_RESTORE]
    try:
        pixel, samples, denoise, step = note.split()
        old = pixel, int(samples), bool(int(denoise))
        if pixel not in {"AUTO", "1", "2", "4", "8"}:
            return
    except (AttributeError, ValueError):
        return
    rough = step, 1, False
    # A user or the preview button may have changed a setting meanwhile.
    _write(sc, tuple(a if c == b else c for a, b, c in zip(old, rough, preview(sc))))


@persistent
def reset(*_):
    for sc in bpy.data.scenes:
        if hasattr(sc, "cycles"):
            _restore(sc)
    _live.clear()
    _views.clear()


def _draw():
    ctx = bpy.context
    rv = ctx.region_data
    if rv is None:
        return
    sc = ctx.scene
    region = ctx.region
    key = region.as_pointer()
    live = ctx.space_data.shading.type == "RENDERED" and sc.render.engine == "CYCLES"
    signature = (sc.session_uid, live, tuple(tuple(r) for r in rv.perspective_matrix))
    now = time.monotonic()
    prior = _views.get(key)
    if prior and prior[0] == signature:
        return
    # Redrawing a panel or taking the next sample is not motion. Neither is
    # the first view of another project, nor a switch of shading mode.
    same = prior and prior[0][:2] == signature[:2]
    elapsed = now - prior[1] if same else 0
    # Carry the speed into the next gesture. The pause between gestures
    # measures the user, not the renderer.
    seconds = prior[2] if same else 0
    if same and (elapsed < REST or elapsed < .4 and prior[4]):
        seconds = elapsed
    _views[key] = (signature, now, seconds, region.width * region.height, bool(same))
    if live and same or _live:
        _wake()


def _wake():
    if not bpy.app.timers.is_registered(_tick):
        bpy.app.timers.register(_tick)


def _tick():
    try:
        return _advance()
    except Exception as exc:  # an editor may have gone away
        reset()
        print("Fresing Render: could not lighten the view:", exc)
        return None


def _advance():
    now = time.monotonic()
    choice = _choice()
    active = {}
    seen = set()
    for win in bpy.context.window_manager.windows:
        sc = win.scene
        for area in win.screen.areas:
            if area.type != "VIEW_3D":
                continue
            for region in area.regions:
                if region.type != "WINDOW":
                    continue
                key = region.as_pointer()
                seen.add(key)
                state = _views.get(key)
                if (state and state[0][:2] == (sc.session_uid, True) and state[4]
                        and area.spaces.active.shading.type == "RENDERED" and now - state[1] < REST):
                    active[sc.session_uid] = max(active.get(sc.session_uid, (0, 0, 0)), state[1:4])
    for key in _views.keys() - seen:
        del _views[key]
    if choice == "SHARP" or bpy.app.is_job_running("RENDER"):
        reset()
        return None
    for sc in bpy.data.scenes:
        state = active.get(sc.session_uid)
        if state:
            _, seconds, pixels = state
            moving(sc, pixel_size(choice, pixels, seconds))
        else:
            _restore(sc)
    _live.intersection_update(active)
    if active:
        return max(.001, min(s[0] + REST - now for s in active.values()))
    return None


_HOOKS = (("load_pre", reset), ("load_post", reset), ("undo_pre", reset), ("redo_pre", reset), ("save_pre", reset),
          ("undo_post", reset), ("redo_post", reset), ("render_pre", reset))


def register():
    global _handle
    if not bpy.app.background and _handle is None:
        _handle = bpy.types.SpaceView3D.draw_handler_add(_draw, (), "WINDOW", "POST_PIXEL")
        for name, fn in _HOOKS:
            getattr(bpy.app.handlers, name).append(fn)


def unregister():
    global _handle
    if _handle is not None:
        bpy.types.SpaceView3D.draw_handler_remove(_handle, "WINDOW")
        _handle = None
    if bpy.app.timers.is_registered(_tick):
        bpy.app.timers.unregister(_tick)
    for name, fn in _HOOKS:
        hooks = getattr(bpy.app.handlers, name)
        if fn in hooks:
            hooks.remove(fn)
    reset()
