"""Moving the 3D view where the pointer is, and a way home (task 0564; the maths in ``core/view_nav.py``).

* **Zoom** (the mouse wheel, a touchpad pinch, Ctrl + middle-mouse drag) and **pan** (Shift + middle-mouse drag): one
  ray under the pointer (the app's own, ``hover``'s part boxes – no drawing), and on a hit the view's pivot moves to
  that depth on the view's middle line **without moving the view**; then Blender's own operator runs (the keymap item
  passes the event on). Zoom to Mouse Position then zooms straight at the point and never stalls in front of it; close
  to a surface the pivot is kept a small step ahead (``core.min_step``), so the wheel keeps going in. A pan moves the
  part 1:1 with the mouse.
* **Turn** (middle-mouse drag): the app's own turn (``FRESING_OT_view_turn``) – Blender's turntable / trackball with
  Blender's own numbers and preferences, about the point under the pointer when the drag starts; on empty space about
  the last pivot. Blender's own turn cannot turn about a point off the view's middle line unless it draws the depth
  (Auto Depth) or uses the selection (findings in the task file).
* **Home:** a double-click of the middle mouse button = Show the whole model (every workspace); Home = Show the whole
  model outside Full access, Blender's Frame All in Full access.
* Nothing is done while the view looks through a camera, a view is locked to an object or the 3D cursor, or its
  turn is locked (Blender's own navigation runs as before).
* **A lost view heals itself** (task 0747): Blender keeps the view's matrix in 32-bit numbers, and a near clip that is
  tiny next to the view's reach makes it impossible to invert – the view draws nothing and every wheel tick raised
  "matrix does not have an inverse" (the owner's bug: a wheel tick back out close to a wall set the near clip to
  0.01 mm, and 240 m out the view was gone). The near clip now never goes below ``core.clip_floor`` (a share of the
  reach) at a wheel tick, a pan or a turn, and a view whose numbers are unusable anyway (``lost``: its matrix cannot be
  inverted, a number is not a number, or a page window's empty place in a normal window) is put right by the wheel, a
  turn or Home (``heal``): the clips set to what fits, or – when the place itself is lost – Show the whole model.

**Big models:** one ray per event, through ``hover``'s part boxes only when they are up to date. When they are not
(the model changed since) and they are quick to make (``BUILD_NOW_S``), they are made at the event; else a big model
keeps the last pivot for that event and the boxes are made once the view has stood still for a moment (``_later``) –
never a pause while the user moves the view. Small models (``SMALL``
objects) use ``hover.ray`` as it is.

Own keymap items in the add-on keyconfig's "3D View" keymap (``_ITEMS``, at its head so they come before Blender's
own); the three operators are allowed in the Client view (``fr_client_view`` on each class). Nothing is stored in
the project.
"""

from __future__ import annotations

import math
import time

import bpy
from .redraw import regions as redraw_regions
from bpy.props import EnumProperty

from ..core import view_nav as core
from . import lock

# The view moves in the Client view too: the three view operators say so on their classes (``fr_client_view``, task
# 0585c).
OPS = ("fresing.view_pivot", "fresing.view_turn", "fresing.view_home")

SMALL = 5000                   # objects: below this, hover's ray as it is (boxes made at once, or Blender's ray)
IDLE_S = 0.6                   # s without a view event before the boxes of a big model are made
BUILD_NOW_S = 0.15             # s: boxes whose last making took at most this are made at the event itself (the
                               # stress model's 11,000 objects: 0.05 s; the 100k ship: 0.44 s – made when it stands still)
_S: dict = {"last": 0.0, "pending": False, "size": None, "times": {"zoom": [], "turn": []}, "events": 0,
            "skipped": 0, "hits": 0}
_KEYMAPS: list = []


# ---------------------------------------------------------------------------
# the view under the pointer
# ---------------------------------------------------------------------------

def _region_under(context, event):
    """(area, region) of the 3D view's main region under the mouse, or None (side panel, header, another editor)."""
    from .ops_motion import _inside, over_panel
    area = context.area
    if area is None or area.type != "VIEW_3D" or over_panel(context, event):
        return None
    region = next((r for r in area.regions if r.type == "WINDOW" and _inside(r, event)), None)
    if region is None or region.data is None:
        return None
    return area, region


def _view_under(context, event):
    """(area, region, rv3d, origin, direction) of the 3D view under the mouse, or None (side panel, header …, or a
    view that cannot give a ray)."""
    from . import hover
    got = hover._region_ray(context, event)
    if got is None:
        return None
    region, origin, direction = got
    return context.area, region, region.data, origin, direction


# ---------------------------------------------------------------------------
# a lost view (task 0747)
# ---------------------------------------------------------------------------

LOST_PLACE = "The view was lost: showing everything again"
LOST_CLIP = "The view was lost: its depth is put right again"
_HEALS: list = []                   # what ``heal`` did, the last 20 (tests, the PC check)
START_TURN = (0.7124, 0.4411, 0.2874, 0.4641)   # Blender's start view (front right, above): a lost turn's stand-in


def _far_ok(window) -> bool:
    """May this window's views look at the page windows' empty place (``ops_setup.FAR``)?"""
    from . import ops_setup
    return ops_setup.far_allowed(window)


def lost(window, area, rv3d) -> str:
    """Why this view's numbers are unusable: "" = they are fine (a wheel tick's normal case: one read of the matrix,
    a few microseconds), "clip" = its matrix cannot be inverted but its place is real (the near clip is too small for
    the reach), "place" = the place itself is lost (a number is not a number, the distance 0, or the page windows'
    empty place in a normal window). A view through a camera is the camera's and never lost here."""
    try:
        if rv3d is None or rv3d.view_perspective == "CAMERA":
            return ""
        loc, rot, dist = tuple(rv3d.view_location), tuple(rv3d.view_rotation), float(rv3d.view_distance)
    except (AttributeError, ReferenceError):
        return ""
    if not core.usable(loc + rot + (dist,)):
        return "place"
    from . import ops_setup
    if loc == ops_setup.FAR and not _far_ok(window):
        return "place"
    try:
        det = rv3d.perspective_matrix.determinant()
    except (AttributeError, ReferenceError, ValueError):
        return ""
    if det != 0.0 and math.isfinite(det):
        return ""
    return "clip" if rv3d.is_perspective else "place"


def floor_clip(space, rv3d) -> bool:
    """Raise the near clip to ``core.clip_floor`` (and the far clip above it); True when a clip changed."""
    if space is None or rv3d is None or not rv3d.is_perspective:
        return False
    near = core.clip_near_safe(space.clip_start, tuple(rv3d.view_location), tuple(rv3d.view_rotation),
                               rv3d.view_distance)
    changed = False
    if near != space.clip_start:
        space.clip_start = near
        changed = True
    if space.clip_end <= space.clip_start * 10.0:
        space.clip_end = max(space.clip_start * 1000.0, 1000.0)
        changed = True
    return changed


def _update(rv3d) -> None:
    """The view's matrices worked out again now (Blender does it at the next draw; the event needs them at once)."""
    try:
        rv3d.update()
    except (AttributeError, RuntimeError, ReferenceError):
        pass


def heal(context, area, region) -> str:
    """Puts a lost view right (``lost``): "" when it was fine (nothing done), else what was done – "clip" (the clips
    set to what fits the reach: the next event works as always) or "place" (Show the whole model – the model, else
    the workshop or the terrain the Surroundings maker made, else everything)."""
    rv3d = region.data if region is not None else None
    why = lost(context.window, area, rv3d)
    if not why:
        return ""
    space = area.spaces.active
    if why == "clip":
        floor_clip(space, rv3d)
        _update(rv3d)
        if not lost(context.window, area, rv3d):
            _HEALS.append("clip")
            del _HEALS[:-20]
            area.tag_redraw()
            return "clip"
    # the place is lost (or the clips alone did not do it): a view that can be worked out, then the whole model
    try:
        if not core.usable(tuple(rv3d.view_location) + tuple(rv3d.view_rotation) + (float(rv3d.view_distance),)):
            rv3d.view_rotation = START_TURN
            rv3d.view_location = (0.0, 0.0, 0.0)
            rv3d.view_distance = 15.0
        elif tuple(rv3d.view_location) == _far_value() and not _far_ok(context.window):
            rv3d.view_location = (0.0, 0.0, 0.0)
            rv3d.view_distance = 15.0
        from . import ui_header
        if not ui_header.show_whole(context.scene, area, rv3d):
            with context.temp_override(window=context.window, area=area, region=region):
                bpy.ops.view3d.view_all(center=False)            # nothing to frame: what there is
    except (AttributeError, RuntimeError, ReferenceError, TypeError, ValueError) as exc:
        print("Fresing Render: the lost view was not shown whole:", exc)
    floor_clip(space, rv3d)
    _update(rv3d)
    _HEALS.append("place")
    del _HEALS[:-20]
    area.tag_redraw()
    return "place"


def _far_value():
    from . import ops_setup
    return ops_setup.FAR


def heals() -> list:
    """What the last heals did ("clip" / "place"), oldest first (tests, the PC check)."""
    return list(_HEALS)


def _healed(op, context, event):
    """A lost view under the mouse is put right first (task 0747): None when it was fine, else the operator's answer
    (the event is used up, a quiet line at the bottom says so)."""
    got = _region_under(context, event)
    if got is None:
        return None
    did = heal(context, *got)
    if not did:
        return None
    op.report({"INFO"}, LOST_PLACE if did == "place" else LOST_CLIP)
    return {"FINISHED"}


def pointer_on() -> bool:
    """Task 0525: "Turn and zoom around the point under the pointer" (on unless the user switched it off)."""
    try:
        from . import prefs
        p = prefs.get()
        return True if p is None else bool(p.view_pointer)
    except Exception:  # noqa: BLE001 - never stop the view over a setting
        return True


def free(area, rv3d, turn: bool = False) -> bool:
    """May the app move this view? Not through a camera, not locked to an object or the 3D cursor, not a locked turn
    (a quad view's side views) – Blender's own navigation does those as before."""
    if rv3d is None or rv3d.view_perspective == "CAMERA":
        return False
    if not pointer_on():                       # task 0525: Settings > General > View – Blender's own way
        return False
    space = area.spaces.active if area is not None else None
    if space is not None and (getattr(space, "lock_object", None) is not None or getattr(space, "lock_cursor", False)):
        return False
    return not (turn and rv3d.lock_rotation)


def _remember(kind: str, ms: float) -> None:
    t = _S["times"][kind]
    t.append(ms)
    del t[:-50]


def times() -> dict:
    """ms of the app's own work per event, the last 50: {'zoom': [...], 'turn': [...]} (tests, the PC check)."""
    return {k: list(v) for k, v in _S["times"].items()}


def stats() -> dict:
    return {"events": _S["events"], "hits": _S["hits"], "skipped": _S["skipped"]}


def _count(scene) -> int:
    """The scene's object count, asked once per model state (``len(scene.objects)`` walks the scene: ~2 ms at 100,000
    objects – four of them made a wheel tick cost 20 ms)."""
    from . import hover
    key = (hover._B.get("gen"), scene.session_uid)
    got = _S.get("count")
    if got is None or got[0] != key:
        got = _S["count"] = (key, len(scene.objects))
    return got[1]


def _fresh_index(scene, depsgraph):
    """hover's boxes when they fit the model as it is now, else None (never made here)."""
    from . import hover
    idx = hover._B.get("index")
    key = hover._key(scene, depsgraph)
    return idx if idx is not None and key is not None and idx.key == key else None


def playing() -> bool:
    """Is an animation playing in this window? (Task 0707: then every frame makes the boxes stale.)"""
    try:
        screen = bpy.context.screen
        return bool(screen is not None and screen.is_animation_playing)
    except (AttributeError, ReferenceError):
        return False


def hit_under(scene, depsgraph, origin, direction):
    """(point, part size m) of what the ray meets first, or None (empty space, or a big model whose boxes are not up to
    date: then they are made once the view stands still). While an animation plays a big model's boxes are never made
    at the event (task 0707, 0668 D 2: every frame makes them stale, and a wheel tick cost ~140 ms at 30,000 parts):
    the pivot stays where it was."""
    from . import hover
    if _count(scene) <= SMALL:
        res = hover.ray(scene, depsgraph, origin, direction)
    else:
        idx = _fresh_index(scene, depsgraph)
        if (idx is None and hover._B.get("builds", 0) and hover._B.get("build_s", 1.0) <= BUILD_NOW_S
                and not playing()):
            idx = hover.box_index(scene, depsgraph, build_now=True)       # cheap to make: no pause the user feels
        res = idx.ray(depsgraph, origin, direction) if idx is not None else None
        if res is None:                    # stale boxes, or an instance in the way: keep the pivot, no slow ray
            _S["skipped"] += 1
            _later(scene)
            return None
    if not res[0]:
        return None
    ob = res[4]
    size = 0.0
    try:
        size = max(ob.dimensions) if ob is not None else 0.0
    except (AttributeError, ReferenceError):
        pass
    _S["hits"] += 1
    return tuple(res[1]), float(size)


def _later(scene) -> None:
    """Make the boxes (and the model's size) once no view event came for ``IDLE_S``."""
    if _S["pending"] or bpy.app.background:
        return
    _S["pending"] = True
    name = scene.name

    def tick():
        if time.perf_counter() - _S["last"] < IDLE_S or playing():
            return IDLE_S                  # task 0707: not while the frames run (they make the boxes stale again)
        _S["pending"] = False
        sc = bpy.data.scenes.get(name)
        if sc is None:
            return None
        try:
            from . import hover
            dg = bpy.context.evaluated_depsgraph_get()
            if _fresh_index(sc, dg) is None:
                hover.box_index(sc, dg, build_now=True)
            model_size(sc, now=True)
        except (AttributeError, ReferenceError, RuntimeError):
            pass
        return None
    bpy.app.timers.register(tick, first_interval=IDLE_S)


def model_size(scene, now: bool = False) -> float:
    """The model's size (its box's diagonal, m) – the model's parts only, never the surroundings. Kept per model state
    (hover's ``gen``): one pass over the scene after a change (~2 s at 100,000 objects), so a big model works it out
    only once the view stands still (``_later``) and keeps the last one (or 0: the smallest step) meanwhile."""
    from . import hover
    key = (hover._B.get("gen"), scene.session_uid)
    got = _S.get("size")
    if got is not None and got[0] == key:
        return got[1]
    if not now and not bpy.app.background and _count(scene) > SMALL:
        _later(scene)
        return got[1] if got is not None else 0.0
    size = _size_from_boxes(scene)
    if size is None:
        from . import ui_header
        box = ui_header.frame_box(ui_header.whole_model_objects(scene))
        size = float(((box[1] - box[0]) ** 2).sum() ** 0.5) if box is not None else 0.0
    _S["size"] = (key, size)
    return size


def boxes_box(scene):
    """(low, high) of the model's shown parts from hover's part boxes when they are up to date, else None. 0.0-sized
    (zeros) when the boxes hold no model part."""
    import numpy as np

    from . import build
    try:
        idx = _fresh_index(scene, bpy.context.evaluated_depsgraph_get())
    except (AttributeError, ReferenceError, RuntimeError):
        return None
    if idx is None:
        return None
    kinds = build.MODEL_KINDS
    try:
        keep = np.fromiter((ob.get(build.PROP_KIND) in kinds for ob in idx.objs), dtype=bool, count=len(idx.objs))
    except ReferenceError:
        return None
    if not keep.any():
        return None
    return idx.boxes.lo[keep].min(axis=0), idx.boxes.hi[keep].max(axis=0)


def _size_from_boxes(scene):
    """The model's size from hover's part boxes when they are up to date (the same shown meshes as Show the whole
    model takes: 0.1 s at 100,000 objects, ``frame_box`` 2 s), else None."""
    import numpy as np
    box = boxes_box(scene)
    if box is None:
        return None if _fresh_index(scene, bpy.context.evaluated_depsgraph_get()) is None else 0.0
    return float(np.linalg.norm(box[1] - box[0]))


@bpy.app.handlers.persistent
def _on_load(_dummy=None):
    """A big project just opened: its boxes and size are made once the view stands still, not at the first wheel."""
    if bpy.app.background:
        return
    _S["size"] = None
    _S["count"] = None
    try:
        sc = bpy.context.scene
        if sc is not None and _count(sc) > SMALL:
            _later(sc)
    except (AttributeError, ReferenceError, RuntimeError):
        pass


# ---------------------------------------------------------------------------
# what each event does to the view
# ---------------------------------------------------------------------------

def _values(rv3d):
    return (tuple(rv3d.view_location), tuple(rv3d.view_rotation), float(rv3d.view_distance),
            not rv3d.is_perspective)


def pivot_step(scene, depsgraph, rv3d, origin, direction, zoom_in: bool = False, space=None) -> bool:
    """The work before Blender's zoom / pan: the pivot to the depth under the pointer (and kept a step ahead while
    zooming in); the near clip lowered when it would cut what is under the pointer (never raised: task 0707). True when the view's numbers changed (the picture never does)."""
    loc, rot, dist, ortho = _values(rv3d)
    got = hit_under(scene, depsgraph, origin, direction)
    if got is not None:
        _S["part"] = got[1]
    loc, dist = core.plan_zoom(loc, rot, dist, got[0] if got is not None else None, model_size(scene),
                               _S.get("part", 0.0), zoom_in, ortho)
    changed = False
    if max(abs(a - b) for a, b in zip(loc, rv3d.view_location)) > 0 or abs(dist - rv3d.view_distance) > 0:
        rv3d.view_location = loc
        rv3d.view_distance = dist
        changed = True
    if space is not None and not ortho:
        near = core.clip_near_lower(space.clip_start, dist) if got is not None else space.clip_start
        # task 0747: never below the floor of the view's reach (a near clip lowered close to a wall comes back up as
        # the eye goes out; a tiny one made the view's matrix impossible to invert)
        near = core.clip_near_safe(near, loc, rot, dist)
        if near != space.clip_start:
            space.clip_start = near
    return changed


def turn_pivot(scene, depsgraph, rv3d, origin, direction):
    """The point a turn goes about: what is under the pointer, else the view's pivot (the last point)."""
    got = hit_under(scene, depsgraph, origin, direction)
    if got is not None:
        return got[0]
    return tuple(rv3d.view_location)


def _sensitivity(trackball: bool) -> float:
    prefs = bpy.context.preferences
    inp = prefs.inputs
    if trackball:
        return float(inp.view_rotate_sensitivity_trackball)
    scale = max(float(getattr(prefs.system, "dpi", 72) or 72) / 72.0, 0.1)        # Blender's UI_SCALE_FAC
    return float(inp.view_rotate_sensitivity_turntable) / scale


# ---------------------------------------------------------------------------
# the operators (no undo step: the view is not the project)
# ---------------------------------------------------------------------------

class FRESING_OT_view_pivot(bpy.types.Operator):
    """Zooms and pans where the pointer is: moves the view's pivot to the part under the mouse pointer (the view does
    not move), then Blender's own zoom or pan goes on. Zooming never stops in front of the part"""

    bl_idname = "fresing.view_pivot"
    fr_client_view = "the view moves in the Client view too (view_nav)"
    bl_label = "Zoom and pan where the pointer is"
    bl_options = {"INTERNAL"}

    kind: EnumProperty(items=[("IN", "Zoom in", "The wheel forward"),
                              ("OUT", "Zoom out", "The wheel back"),
                              ("DRAG", "Zoom by dragging", "Ctrl + middle mouse, or a touchpad pinch"),
                              ("PAN", "Pan", "Shift + middle mouse")],
                       default="IN", options={"SKIP_SAVE"})

    def invoke(self, context, event):
        _S["last"] = time.perf_counter()
        _S["events"] += 1
        try:
            healed = _healed(self, context, event)
            if healed is not None:
                return healed
            got = _view_under(context, event)
        except (AttributeError, ReferenceError, RuntimeError, ValueError) as exc:   # never an error box (task 0747)
            print("Fresing Render: the view under the mouse was not read:", exc)
            return {"PASS_THROUGH"}
        if got is None:
            return {"PASS_THROUGH"}
        area, _region, rv3d, origin, direction = got
        if not free(area, rv3d):
            return {"PASS_THROUGH"}
        t0 = time.perf_counter()
        try:
            pivot_step(context.scene, context.evaluated_depsgraph_get(), rv3d, origin, direction,
                       zoom_in=self.kind in ("IN", "DRAG"), space=area.spaces.active)
        except (AttributeError, ReferenceError, RuntimeError, ValueError) as exc:
            print("Fresing Render: the view's pivot was not moved:", exc)
        _remember("zoom", (time.perf_counter() - t0) * 1000)
        return {"PASS_THROUGH"}


class FRESING_OT_view_turn(bpy.types.Operator):
    """Turns the view about the point under the mouse pointer (drag with the middle mouse button). On empty space it
    turns about the last point. Blender's own turn settings (turntable or trackball, speed) are used"""

    bl_idname = "fresing.view_turn"
    fr_client_view = "the view moves in the Client view too (view_nav)"
    bl_label = "Turn the view where the pointer is"
    bl_options = {"INTERNAL", "BLOCKING", "GRAB_CURSOR"}

    def invoke(self, context, event):
        _S["last"] = time.perf_counter()
        _S["events"] += 1
        try:
            healed = _healed(self, context, event)
            if healed is not None:
                return healed
            got = _view_under(context, event)
        except (AttributeError, ReferenceError, RuntimeError, ValueError) as exc:   # never an error box (task 0747)
            print("Fresing Render: the view under the mouse was not read:", exc)
            return {"PASS_THROUGH"}
        if got is None:
            return {"PASS_THROUGH"}
        area, region, rv3d, origin, direction = got
        if not free(area, rv3d, turn=True):
            return {"PASS_THROUGH"}
        t0 = time.perf_counter()
        try:
            self._pivot = turn_pivot(context.scene, context.evaluated_depsgraph_get(), rv3d, origin, direction)
        except (AttributeError, ReferenceError, RuntimeError, ValueError):
            return {"PASS_THROUGH"}
        _remember("turn", (time.perf_counter() - t0) * 1000)
        self._rv3d = rv3d
        self._area = area
        self._rect = (region.x, region.y, region.width, region.height)
        self._loc0, self._rot0, self._dist0, _o = _values(rv3d)
        self._persp0 = rv3d.view_perspective
        self._rot = self._rot0
        self._xy0 = (event.mouse_x, event.mouse_y)
        self._prev = self._xy0
        self._trackball = context.preferences.inputs.view_rotate_method == "TRACKBALL"
        self._sens = _sensitivity(self._trackball)
        self._reverse = core.reverse_of(self._rot0)
        self._moved = False
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def modal(self, context, event):
        _S["last"] = time.perf_counter()
        if event.type in ("MOUSEMOVE", "INBETWEEN_MOUSEMOVE"):
            xy = (event.mouse_x, event.mouse_y)
            if xy != self._prev:
                self._apply(context, xy)
            return {"RUNNING_MODAL"}
        if event.type == "MIDDLEMOUSE" and event.value == "RELEASE":
            try:
                floor_clip(self._area.spaces.active, self._rv3d)    # task 0747: the turn moved the eye
            except (AttributeError, ReferenceError):
                pass
            return {"FINISHED"}
        if event.type in ("ESC", "RIGHTMOUSE") and event.value == "PRESS":
            try:
                self._rv3d.view_perspective = self._persp0
                self._rv3d.view_rotation = self._rot0
                self._rv3d.view_location = self._loc0
                redraw_regions(self._area, "WINDOW")
            except ReferenceError:
                pass
            return {"CANCELLED"}
        return {"RUNNING_MODAL"}

    def _apply(self, context, xy):
        rv3d = self._rv3d
        try:
            if not self._moved:
                self._moved = True
                inp = context.preferences.inputs
                if inp.use_auto_perspective and rv3d.view_perspective == "ORTHO" and rv3d.is_orthographic_side_view:
                    rv3d.view_perspective = "PERSP"        # Blender's Auto Perspective, as its own turn does
            if self._trackball:
                rot = core.trackball(self._rot0, self._rect, self._xy0, xy, self._sens)
            else:
                rot = core.turntable(self._rot, xy[0] - self._prev[0], xy[1] - self._prev[1], self._sens,
                                     self._reverse)
            self._rot = rot
            self._prev = xy
            rv3d.view_rotation = rot
            rv3d.view_location = core.turn_about(self._loc0, self._rot0, rot, self._pivot)
            if rv3d.is_orthographic_side_view:
                rv3d.is_orthographic_side_view = False       # "User", as Blender's turn sets it
            redraw_regions(self._area, "WINDOW")
        except ReferenceError:
            pass


class FRESING_OT_view_home(bpy.types.Operator):
    """Home: shows the whole model (outside Full access); in Full access Home stays Blender's Frame All"""

    bl_idname = "fresing.view_home"
    fr_client_view = "the view moves in the Client view too (view_nav)"
    bl_label = "Show the whole model (Home)"
    bl_options = {"INTERNAL"}

    def invoke(self, context, event):
        try:
            healed = _healed(self, context, event)          # task 0747: a lost view first, in Full access too
        except (AttributeError, ReferenceError, RuntimeError, ValueError):
            healed = None
        if healed is not None:
            return healed
        if not lock.keys_quiet():
            return {"PASS_THROUGH"}              # Full access: Blender's own Home (Frame All)
        _S["last"] = time.perf_counter()
        return bpy.ops.fresing.view_whole("EXEC_DEFAULT")


CLASSES = (FRESING_OT_view_pivot, FRESING_OT_view_turn, FRESING_OT_view_home)

# (operator, key, value, modifiers, properties) – in the add-on keyconfig's "3D View" keymap, at its head
_ITEMS = (
    # wheel in / out as Blender's own zoom has them: they match wheel up / down as the user's "Invert Zoom Wheel"
    # says (both kinds at once ran every tick twice)
    ("fresing.view_pivot", "WHEELINMOUSE", "PRESS", {}, {"kind": "IN"}),
    ("fresing.view_pivot", "WHEELOUTMOUSE", "PRESS", {}, {"kind": "OUT"}),
    ("fresing.view_pivot", "TRACKPADZOOM", "ANY", {}, {"kind": "DRAG"}),
    ("fresing.view_pivot", "MIDDLEMOUSE", "PRESS", {"ctrl": True}, {"kind": "DRAG"}),
    ("fresing.view_pivot", "MIDDLEMOUSE", "PRESS", {"shift": True}, {"kind": "PAN"}),
    ("fresing.view_turn", "MIDDLEMOUSE", "PRESS", {}, {}),
    ("fresing.view_whole", "MIDDLEMOUSE", "DOUBLE_CLICK", {}, {}),
    ("fresing.view_home", "HOME", "PRESS", {}, {}),
)


def items() -> list:
    """The keymap items the app has added now: [(operator, key, value, modifiers)] (tests, the PC check)."""
    out = []
    for _km, kmi in _KEYMAPS:
        try:
            mods = {m: True for m in ("ctrl", "shift", "alt") if getattr(kmi, m) == 1}
            out.append((kmi.idname, kmi.type, kmi.value, mods))
        except ReferenceError:
            pass
    return out


def _add_keys() -> None:
    wm = bpy.context.window_manager
    kc = wm.keyconfigs.addon if wm is not None else None
    if kc is None:
        return
    _remove_keys()
    km = kc.keymaps.new(name="3D View", space_type="VIEW_3D")
    for idname, key, value, mods, props in reversed(_ITEMS):      # head=True: the last one added comes first
        kmi = km.keymap_items.new(idname, key, value, head=True, **mods)
        for k, v in props.items():
            setattr(kmi.properties, k, v)
        _KEYMAPS.append((km, kmi))


def _remove_keys() -> None:
    for km, kmi in _KEYMAPS:
        try:
            km.keymap_items.remove(kmi)
        except (RuntimeError, ReferenceError):
            pass
    _KEYMAPS.clear()


def register() -> None:
    if not bpy.app.background:
        _add_keys()
    if _on_load not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(_on_load)


def unregister() -> None:
    _remove_keys()
    if _on_load in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(_on_load)


# ---------------------------------------------------------------------------
# the check of the test tour's stop and the PC check (no window needed)
# ---------------------------------------------------------------------------

class StandIn:
    """A view's numbers without a window (the PC check, the tour's check, tests): what ``pivot_step`` reads and
    writes of a RegionView3D."""

    def __init__(self, location, rotation, distance, ortho: bool = False):
        self.view_location = tuple(location)
        self.view_rotation = tuple(rotation)
        self.view_distance = float(distance)
        self.is_perspective = not ortho
        self.view_perspective = "ORTHO" if ortho else "PERSP"


def check_on(scene) -> dict:
    """On the open model: a view from the front-right above, the pointer on a part's middle. The wheel's work (the
    pivot to the part's depth, the view unchanged), 80 wheel ticks as Blender's zoom does them (``tick_ms`` = their
    median; ``first_ms`` = the first, with the model's size worked out) (a sixth of the pivot's
    distance each) – the eye must reach the part –, a turn about the point under the pointer (it stays put on the
    screen), and Show the whole model's box (the model only). Raises ``RuntimeError`` with a plain reason."""
    import math

    from mathutils import Euler, Vector

    from . import hover, ui_header
    objs = ui_header.whole_model_objects(scene)
    box = ui_header.frame_box(objs)
    if box is None:
        raise RuntimeError("there is no model to look at")
    lo, hi = Vector(box[0]), Vector(box[1])
    size = (hi - lo).length
    dg = bpy.context.evaluated_depsgraph_get()
    hover.box_index(scene, dg, build_now=True)
    rot = tuple(Euler((math.radians(65), 0.0, math.radians(30))).to_quaternion())
    target = max(objs, key=lambda o: max(o.dimensions))
    tlo, thi = ui_header.frame_box([target])
    aim = (Vector(tlo) + Vector(thi)) / 2
    view = StandIn((lo + hi) / 2, rot, size)
    eye0 = Vector(core.eye(view.view_location, rot, view.view_distance))
    direction = (aim - eye0).normalized()
    got = hit_under(scene, dg, eye0, direction)
    if got is None:
        raise RuntimeError("the ray to the biggest part's middle meets nothing")
    point = Vector(got[0])
    t0 = time.perf_counter()
    pivot_step(scene, dg, view, eye0, direction, zoom_in=True)
    first_ms = (time.perf_counter() - t0) * 1000          # with the model's size worked out after a change
    eye1 = Vector(core.eye(view.view_location, rot, view.view_distance))
    if (eye1 - eye0).length > 1e-5:
        raise RuntimeError(f"the wheel moved the eye by {(eye1 - eye0).length:.6f} m before Blender's zoom")
    depth = core.depth_of(view.view_location, rot, view.view_distance, point)
    if abs(view.view_distance - depth) > 1e-4:
        raise RuntimeError(f"the pivot is {abs(view.view_distance - depth):.4f} m off the part's depth")
    # Blender's wheel with Zoom to Mouse Position: the eye goes a sixth of the way to the point under the pointer on
    # the pivot's plane (the distance / 1.2)
    closest = (eye1 - point).length
    fwd = Vector(core.forward(rot))
    ticks = []
    for _ in range(80):
        e = Vector(core.eye(view.view_location, rot, view.view_distance))
        t0 = time.perf_counter()
        pivot_step(scene, dg, view, e, direction, zoom_in=True)
        ticks.append((time.perf_counter() - t0) * 1000)
        dist = view.view_distance
        on_plane = e + direction * (dist / direction.dot(fwd))
        e2 = e + (on_plane - e) * (1 - 1 / 1.2)
        view.view_distance = dist / 1.2
        view.view_location = tuple(e2 + fwd * view.view_distance)
        closest = min(closest, (e2 - point).length)
    tick_ms = sorted(ticks)[len(ticks) // 2]
    step = core.min_step(size, got[1])
    if closest > 2 * step:
        raise RuntimeError(f"80 wheel ticks stopped {closest:.3f} m in front of the part (step {step:.3f} m)")
    # the turn: the point under the pointer stays on the screen
    view = StandIn((lo + hi) / 2, rot, size)
    t0 = time.perf_counter()
    pivot = turn_pivot(scene, dg, view, eye0, direction)
    turn_ms = (time.perf_counter() - t0) * 1000
    rot2 = core.turntable(rot, 120.0, 40.0, math.radians(0.4), core.reverse_of(rot))
    loc2 = core.turn_about(view.view_location, rot, rot2, pivot)

    def seen(loc, r):
        from mathutils import Quaternion
        q = Quaternion(r)
        e = Vector(loc) + q @ Vector((0.0, 0.0, size))
        c = q.inverted() @ (Vector(pivot) - e)
        return Vector((c.x / -c.z, c.y / -c.z))
    moved = (seen(view.view_location, rot) - seen(loc2, rot2)).length
    if moved > 1e-4:
        raise RuntimeError(f"the turn moved the point under the pointer by {moved:.5f} of the view's width")
    # Show the whole model: the model only
    every = ui_header.frame_box([o for o in scene.objects if o.type == "MESH" and o.visible_get()])
    whole = (Vector(every[1]) - Vector(every[0])).length if every is not None else size
    return {"tick_ms": tick_ms, "first_ms": first_ms, "turn_ms": turn_ms, "closest": closest, "step": step, "size": size,
            "everything": whole, "part": got[1], "parts": len(objs)}


# ---------------------------------------------------------------------------------------------------------------------
# Task 0585f: Settings > General > View and its preference, declared here (order 30).
# ---------------------------------------------------------------------------------------------------------------------

from bpy.props import BoolProperty  # noqa: E402

from ..core.settings_pages import Section  # noqa: E402

PREFS = {
    "view_pointer": BoolProperty(
        name="Turn and zoom around the point under the pointer", default=True,
        description="The wheel and the middle-mouse drag zoom and turn around the point under the mouse pointer, and "
                    "the view keeps going into a part instead of stopping in front of it (the app's own way). Off: "
                    "Blender's own way, around the middle of the view"),
}


def draw_settings(layout, context, p) -> None:
    """Task 0525: Settings > General > View – the two switches of moving the 3D view (0519's zoom, 0564's turn)."""
    from . import ui
    col = layout.column()
    col.label(text="View", icon="VIEW3D")
    try:
        col.prop(context.preferences.inputs, "use_zoom_to_mouse", text="Zoom where the mouse points")
    except AttributeError:
        pass
    col.prop(p, "view_pointer")
    ui.hint(col, context, "Home and a double-click with the middle mouse button always show the whole model")


SETTINGS_SECTIONS = (Section("general", "view", 30, draw_settings),)
