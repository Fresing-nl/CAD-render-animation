"""1054b. A view change is the signal, independent of the kind of mouse or navigation.

The draw callback only records numbers. Apply Cycles' three preview controls once per
gesture in the main loop, never reapply render quality, the world or the device.
"""
from __future__ import annotations

import time
from typing import NamedTuple

import bpy
from bpy.app.handlers import persistent
from bpy.props import EnumProperty

REST = .2
_NAVIGATION = {"VIEW3D_OT_fly", "VIEW3D_OT_walk", "VIEW3D_OT_rotate", "VIEW3D_OT_move",
               "VIEW3D_OT_zoom", "VIEW3D_OT_dolly"}


class _View(NamedTuple):
    signature: tuple
    when: float
    seconds: float
    pixels: int
    moved: bool
    observed: bool = False


_views = {}
_live = set()
_RESTORE = "_fr_view_restore"
_handles = []
_started = {}


def _changed(self, context):
    reset()
    if context and context.window_manager:
        for win in context.window_manager.windows:
            for area in win.screen.areas:
                if area.type == "VIEW_3D":
                    area.tag_redraw()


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


# Only change the drawing flag on Blender's *evaluated viewport copy*. A
# render has its own graph. The original, including every modifier, remains
# the source for saving, ray casts, measurements, clash and animation.
_pending = {}
_boxes = {}
_dirty = set()


def _size(ob, evaluated, patterns):
    """Metres across one visible thing, and depth allowance for a group."""
    if "fr_pattern" in ob:
        # Collection empties have no useful dimensions. Pattern sizes include
        # the source's children, even when the car has its own moving parts.
        size = patterns.get(ob["fr_pattern"])
        if size:
            return size, size
    if ob.get("fr_place_source") == "Seasonal plants":
        # An entire layer uses one instancer. Keep it detailed as soon as its
        # nearest edge is close. Regular scatter already has a light View level.
        return 16., 0.  # the test wood’s mature trees are 14 to 18 metres tall
    if "fr_vehicle" in ob or "fr_vehicle_part" in ob:
        size = max(evaluated.dimensions)
        return max(size, 2.), size
    if ob.type == "MESH" and ("fr_ws_part" in ob or "fr_extra" in ob or "fr_thing" in ob
                             or "fr_place_source" in ob or "fr_slots" in ob):
        if len(ob.data.polygons) >= 100:
            size = max(evaluated.dimensions)
            return size, size
    return 0., 0.


def set_detail(ob, evaluated, layer, eyes, patterns, smooth):
    """One projected-size rule. Every window sharing the layer must agree."""
    if ob == evaluated or not evaluated.is_evaluated or ob.display_type not in {'TEXTURED', 'SOLID'}:
        return False
    size, depth = _size(ob, evaluated, patterns)
    if size <= 0:
        return False
    small = bool(eyes and not ob.select_get(view_layer=layer))
    if small:
        matrix = evaluated.matrix_world
        # Two thresholds keep a small turn from changing back and forth.
        limit = (56 if smooth else 32) * (1.25 if evaluated.display_type == 'BOUNDS' else 1)
        for transform, focal, perspective in eyes:
            distance = 1.
            if perspective:
                row = (transform @ matrix)[2]
                if depth and "fr_pattern" in ob:
                    distance = -row[3] - depth
                else:
                    distance = min(-(row[0]*x + row[1]*y + row[2]*z + row[3])
                                   for x, y, z in evaluated.bound_box)
            if distance <= 0 or size*focal >= limit*distance:
                small = False
                break
    want = 'BOUNDS' if small else ob.display_type
    if evaluated.display_type == want:
        return False
    evaluated.display_type = want
    return True


def _restore_boxes():
    for sc in bpy.data.scenes:
        for layer in sc.view_layers:
            names = _boxes.get((sc.session_uid, layer.name))
            if names:
                dg = layer.depsgraph
                if dg is None:
                    continue
                for name in names:
                    ob = layer.objects.get(name)
                    if ob is not None:
                        ev = ob.evaluated_get(dg)
                        if ev != ob and ev.display_type == 'BOUNDS':
                            ev.display_type = ob.display_type
    _boxes.clear()
    _pending.clear()
    _dirty.clear()


def _plain_views():
    """A second view needing full detail wins, including material and Client views without overlays."""
    layers = {}
    for win in bpy.context.window_manager.windows:
        sc, layer = win.scene, win.view_layer
        key = sc.session_uid, layer.name
        if key not in _dirty and key not in _pending:
            continue
        _, _, areas, eyes = layers.setdefault(key, (sc, layer, [], []))
        for area in win.screen.areas:
            if area.type != 'VIEW_3D':
                continue
            areas.append(area)
            space = area.spaces.active
            if (space.shading.type != 'SOLID' or not space.overlay.show_overlays or
                    space.region_quadviews or win.screen.is_animation_playing):
                eyes.append(None)
                continue
            rv = space.region_3d
            width = next((r.width for r in area.regions if r.type == 'WINDOW'), 0)
            eyes.append((rv.view_matrix.copy(), abs(rv.window_matrix[0][0])*width*.5, rv.is_perspective))
    return layers


def _settle(now, choice):
    """Do no work during a turn. Keep names, never RNA pointers, between small batches."""
    if not (_dirty or _pending):
        return None
    layers = _plain_views()
    _dirty.intersection_update(layers)
    for key in _pending.keys() - layers.keys():
        del _pending[key]
    latest = max((s.when for s in _views.values() if s.signature[3] in layers), default=0.)
    if now < latest + REST:
        return latest + REST - now
    until = time.monotonic() + .004
    for key, (sc, layer, areas, eyes) in layers.items():
        boxes = _boxes.setdefault(key, set())
        if None in eyes or 'fr_real_made' not in sc:
            eyes = []
        if key in _dirty:
            _dirty.remove(key)
            names = [o.name for o in layer.objects] if eyes else list(boxes)
            _pending[key] = names, False
        names, changed = _pending[key]
        patterns = {p.key: max(p.size) for p in getattr(getattr(sc, "fresing", None), "patterns", ())}
        dg = layer.depsgraph
        if dg is None:
            del _pending[key]
            continue
        while names:
            name = names.pop()
            ob = layer.objects.get(name)
            if ob is not None and ob.type in {'MESH', 'EMPTY'}:
                ev = ob.evaluated_get(dg)
                if set_detail(ob, ev, layer, eyes, patterns, choice == 'SMOOTH'):
                    changed = True
                    if ev.display_type == 'BOUNDS':
                        boxes.add(name)
                    else:
                        boxes.discard(name)
            if len(names) % 32 == 0 and time.monotonic() >= until:
                break
        if names:
            # One redraw at the end. A redraw per batch can cost more than
            # evaluating every object in the place.
            _pending[key] = names, changed
            return .01
        if changed:
            for area in areas:
                area.tag_redraw()
        if not boxes and not eyes:
            del _boxes[key]
        del _pending[key]
    return None


@persistent
def _end_preview(*_):
    # A render uses a separate graph. Avoid touching the viewport graph
    # from its render handler.
    for sc in bpy.data.scenes:
        if hasattr(sc, "cycles"):
            _restore(sc)
    _live.clear()
    _views.clear()
    _started.clear()


@persistent
def reset(*_):
    _restore_boxes()
    _end_preview()


@persistent
def _selection(sc, dg):
    """Box selection can leave the same object active (handlers._only_selection)."""
    if _boxes and dg is not None and dg.mode == 'VIEWPORT' and dg.id_type_updated("SCENE"):
        key = sc.session_uid, dg.view_layer.name
        if key in _boxes:
            _dirty.add(key)
            _wake()


def _before():
    ctx = bpy.context
    if ctx.space_data.shading.type == "RENDERED":
        _started[ctx.region.as_pointer()] = time.monotonic()


def _draw():
    ctx = bpy.context
    rv = ctx.region_data
    if rv is None:
        return
    sc = ctx.scene
    region = ctx.region
    key = region.as_pointer()
    live = ctx.space_data.shading.type == "RENDERED" and sc.render.engine == "CYCLES"
    layer = sc.session_uid, ctx.view_layer.name
    ob = ctx.active_object
    plain = (ctx.space_data.shading.type == "SOLID" and ctx.space_data.overlay.show_overlays
             and not ctx.screen.is_animation_playing)
    signature = (sc.session_uid, live, tuple(tuple(r) for r in rv.perspective_matrix), layer,
                 plain, ob.session_uid if ob else None, region.width, region.height)
    now = time.monotonic()
    prior = _views.get(key)
    duration = now - _started.pop(key, now)
    if prior and prior.signature == signature:
        return
    # Redrawing a panel or taking the next sample is not motion. Neither is
    # the first view of another project, nor a switch of shading mode.
    moved = bool(prior and prior.signature[:2] == signature[:2] and prior.signature[2] != signature[2])
    elapsed = now - prior.when if moved else 0
    # Carry the speed into the next gesture. The pause between gestures
    # measures the user, not the renderer.
    seconds = prior.seconds if moved else 0
    if moved and elapsed < REST:
        seconds = elapsed
    _views[key] = _View(signature, now, max(duration, seconds), region.width * region.height, moved)
    if (plain and "fr_real_made" in sc) or layer in _boxes:
        _dirty.add(layer)
    if (live and moved) or _live or _dirty:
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
                if (state and state.signature[:2] == (sc.session_uid, True) and state.moved
                        and area.spaces.active.shading.type == "RENDERED" and not win.screen.is_animation_playing):
                    # On a slow screen the window swap *after* POST_PIXEL can
                    # take longer than REST. Only accept that late frame if
                    # navigation is still in progress, and only once. Holding
                    # the mouse still during a drag must let the view clear.
                    if not state.observed:
                        late = now - state.when >= REST and any(
                            op.bl_idname in _NAVIGATION for op in win.modal_operators)
                        state = state._replace(when=now if late else state.when, observed=True)
                        _views[key] = state
                    if now - state.when < REST:
                        active[sc.session_uid] = max(active.get(sc.session_uid, (0, 0, 0)), state[1:4])
    for key in _views.keys() - seen:
        del _views[key]
    if bpy.app.is_job_running("RENDER"):
        if _live:
            _end_preview()
        return None
    if choice == "SHARP":
        _dirty.clear()
        _pending.clear()
        if _live or _boxes:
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
    wait = _settle(now, choice)
    if active:
        waits = [s[0] + REST - now for s in active.values()]
        return max(.001, min(waits + ([] if wait is None else [wait])))
    return wait


_HOOKS = (("depsgraph_update_post", _selection), ("render_pre", _end_preview),
          ("load_pre", reset), ("load_post", reset), ("save_pre", reset),
          ("undo_pre", reset), ("redo_pre", reset), ("undo_post", reset), ("redo_post", reset))


def register():
    if not bpy.app.background and not _handles:
        for callback, stage in ((_before, "PRE_VIEW"), (_draw, "POST_PIXEL")):
            _handles.append(bpy.types.SpaceView3D.draw_handler_add(callback, (), "WINDOW", stage))
        for name, fn in _HOOKS:
            getattr(bpy.app.handlers, name).append(fn)


def unregister():
    while _handles:
        bpy.types.SpaceView3D.draw_handler_remove(_handles.pop(), "WINDOW")
    if bpy.app.timers.is_registered(_tick):
        bpy.app.timers.unregister(_tick)
    for name, fn in _HOOKS:
        hooks = getattr(bpy.app.handlers, name)
        if fn in hooks:
            hooks.remove(fn)
    reset()
