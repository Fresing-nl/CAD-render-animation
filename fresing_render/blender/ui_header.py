"""The app's window stays the app's window (task 0198).

* Every project the app opens (File > Open, a test tour set, the demo, Revert, an older version's project) gets the
  side panel shown on the Fresing tab and Blender's toolbar folded. Nothing else of the project's own view changes
  (camera, shading, sizes, the far clip of task 0193).
* Live preview keeps the user's last choice (stored in the extension's preferences) through the test tour and the
  demo; a project of his own opens as it was saved.
* Task 0221: Blender's Outliner and Properties column follows the user's choice (``editors.py``, hidden by default).
* A "Fresing" button at the right of the 3D view's header brings a hidden side panel back (``fresing.show_panel``).
"""

from __future__ import annotations

import bpy
from bpy.app.handlers import persistent

from .areas import set_regions
from .panels import side_window

TAB = "Fresing"


# ---------------------------------------------------------------------------
# finding the views
# ---------------------------------------------------------------------------

def _view_areas():
    """The 3D views of the app's windows – not the Set-up window (task 0062): its side panel shows the tab
    "Set-up" and must keep it when a project opens."""
    wm = bpy.context.window_manager
    for win in wm.windows:
        if side_window(win):           # task 0260: the output windows of Make too
            continue
        for area in win.screen.areas:
            if area.type == "VIEW_3D":
                yield win, area


def _ui_region(area):
    return next((r for r in area.regions if r.type == "UI"), None)


def panel_visible(area) -> bool:
    """True when this 3D view shows the side panel on the Fresing tab."""
    space = area.spaces.active
    if not getattr(space, "show_region_ui", False):
        return False
    region = _ui_region(area)
    if region is None:
        return True
    try:
        return region.active_panel_category == TAB
    except (AttributeError, TypeError):
        return True


def show_panel(area) -> bool:
    """Show the side panel of a 3D view and open its Fresing tab. False when the tab could not be chosen yet."""
    space = area.spaces.active
    set_regions(area, show_region_ui=True)
    if not space.show_region_toolbar:         # task 0260: the left panel comes back with it
        set_regions(area, show_region_toolbar=True)
    region = _ui_region(area)
    ok = False
    if region is not None:
        try:
            region.active_panel_category = TAB
            ok = True
        except (AttributeError, TypeError, ValueError):
            pass
    area.tag_redraw()
    return ok


# ---------------------------------------------------------------------------
# Live preview
# ---------------------------------------------------------------------------

_OWNER = object()
_TEXT_OFF = set()
_VIEWS = {}


def _samples(space):
    """Use Cycles' own current sample, Done and errors instead of guessing
    from redraws. Put a hidden text overlay back when leaving the preview."""
    key = space.as_pointer()
    if space.shading.type == "RENDERED":
        if not space.overlay.show_text:
            _TEXT_OFF.add(key)
            space.overlay.show_text = True
    elif key in _TEXT_OFF:
        _TEXT_OFF.remove(key)
        space.overlay.show_text = False


def _sync_views():
    """Only on a change of view. A window may have a scene of its own."""
    from . import render
    seen = set()
    _VIEWS.clear()
    for win, area in _view_areas():
        scene = win.scene
        if not scene:
            continue
        if scene.library is None and scene not in seen:
            render.preview_settings(scene)
            seen.add(scene)
        space = area.spaces.active
        _samples(space)
        if space.shading.type == "RENDERED":
            for region in area.regions:
                if region.type in {"HEADER", "TOOLS"}:
                    region.tag_redraw()
        _VIEWS[space.as_pointer()] = (scene.session_uid, space.shading.type)
    _TEXT_OFF.intersection_update(_VIEWS)


def _sync_later():
    if not bpy.app.timers.is_registered(_sync_views):
        bpy.app.timers.register(_sync_views)


def _watch_views():
    from . import props
    bpy.msgbus.clear_by_owner(_OWNER)
    for key in ((bpy.types.View3DShading, "type"), (bpy.types.Window, "workspace"),
                (bpy.types.Window, "scene"), (props.FRSceneSettings, "use_gpu")):
        bpy.msgbus.subscribe_rna(key=key, owner=_OWNER, args=(), notify=_sync_later)


def apply_preview(scene, space, on: bool) -> None:
    """Live preview on or off in one 3D view."""
    from . import render, world
    if on:
        render.preview_settings(scene)
        world.apply(scene, scene.fresing)
    render._set(space.shading, "type", "RENDERED" if on else "SOLID")
    _samples(space)


class FRESING_OT_preview_card(bpy.types.Operator):
    """Use the graphics card for this project and set Graphics to Automatic on this PC.
    If the card runs out of memory, switch to Solid and reduce detail before trying again"""

    bl_idname = "fresing.preview_card"
    bl_label = "Use graphics card"
    bl_options = {"UNDO"}

    def execute(self, context):
        from . import compat, gpu_choice
        why = compat.blocked(context.scene)
        if why:
            self.report({"WARNING"}, why)
            return {"CANCELLED"}
        state = gpu_choice.load()
        state["render_device"] = gpu_choice.core.AUTO
        gpu_choice.save(state)
        context.scene.fresing.use_gpu = True
        _sync_views()
        if context.scene.cycles.device != "GPU":
            self.report({"WARNING"}, "No usable card. Check the driver in Settings > General > Graphics")
        return {"FINISHED"}


def remember_preview(on: bool) -> None:
    from . import prefs
    p = prefs.get()
    if p is not None and p.live_preview != on:
        p.live_preview = on


def _restore_preview() -> None:
    """A test tour set or the demo opens with Live preview as the user last chose it."""
    _sync_views()
    from . import demo, prefs, tour
    scene = bpy.context.scene
    if scene is None or not (tour.is_tour(scene) or demo.is_demo(scene)):
        return
    p = prefs.get()
    if p is None:
        return
    for _win, area in _view_areas():
        space = area.spaces.active
        if (space.shading.type == "RENDERED") != bool(p.live_preview):
            try:
                apply_preview(scene, space, bool(p.live_preview))
            except Exception as exc:  # noqa: BLE001 - never break loading over the preview
                print("Fresing Render: Live preview not restored:", exc)
        break


# ---------------------------------------------------------------------------
# the layout of every load
# ---------------------------------------------------------------------------

def put_layout_right() -> bool:
    """Side panel shown on the Fresing tab and the left panel at its width (task 0260; before it: the toolbar folded),
    in every 3D view. True when every tab was set."""
    from . import editors
    if not editors.settled():             # task 0221: an area was just closed beside it – after the next draw
        return False
    from . import ui_left
    done = True
    for _win, area in _view_areas():
        done = ui_left.ensure(area) and done      # task 0260: the left panel (the toolbar region) shown, its width
        done = show_panel(area) and done
    return done


@persistent
def _on_load(_dummy=None):
    if bpy.app.background:
        return
    try:                                   # task 0557: the kept text size, before the window is drawn
        from . import view_start
        view_start.apply_kept()
    except Exception as exc:  # noqa: BLE001 - never break loading
        print("Fresing Render: the text size was not put back:", exc)
    try:
        _TEXT_OFF.clear()
        _watch_views()
        _restore_preview()
        put_layout_right()
    except Exception as exc:  # noqa: BLE001 - never break loading
        print("Fresing Render: layout not tidied:", exc)
    try:                                   # task 0221: Blender's right-hand column as the user chose (hidden)
        from . import editors
        editors.on_load()
    except Exception as exc:  # noqa: BLE001 - never break loading
        print("Fresing Render: Blender's editors not tidied:", exc)
    try:                                   # task 0062: a Set-up window saved with the project is back on its tab
        from . import ops_setup
        ops_setup.restore_tabs()
    except Exception:  # noqa: BLE001 - no Set-up window code, or none open
        pass
    tries = {"n": 0}

    def _tab():                       # the side panel's region exists only after the first redraw
        tries["n"] += 1
        try:
            return None if put_layout_right() or tries["n"] > 20 else 0.3
        except Exception:  # noqa: BLE001
            return None

    bpy.app.timers.register(_tab, first_interval=0.3)


# ---------------------------------------------------------------------------
# the button and the operator
# ---------------------------------------------------------------------------

class FRESING_OT_show_panel(bpy.types.Operator):
    """Shows the Fresing side panel again (all the steps 1–8) when it is hidden or another tab is open.
    Same as View > Sidebar, then the Fresing tab"""

    bl_idname = "fresing.show_panel"
    fr_client_view = "shows a part of the side panel – changes nothing"
    bl_label = "Show the Fresing panel"

    def execute(self, context):
        area = context.area if context.area and context.area.type == "VIEW_3D" else None
        if area is None:
            area = next((a for _w, a in _view_areas()), None)
        if area is None:
            self.report({"WARNING"}, "There is no 3D view in this window: pick a workspace with one "
                                     "(Layout, at the top)")
            return {"CANCELLED"}
        show_panel(area)
        return {"FINISHED"}


# task 0519 (user tests P11): "Show the whole model" beside the view's zoom buttons. It frames the model's parts – a
# house too –, not the surroundings (hall, sea, seabed, quay, props), whose box would make the model a dot.

def whole_model_objects(scene) -> list:
    """The shown meshes of the project's models (parts, a house), never the surroundings."""
    from . import build
    kinds = build.MODEL_KINDS
    out = []
    for ob in scene.objects:
        if ob.type == "MESH" and ob.get(build.PROP_KIND) in kinds:
            try:
                if ob.visible_get():
                    out.append(ob)
            except (RuntimeError, ReferenceError):
                continue
    return out


def whole_model_box(scene):
    """(low, high) of the shown model parts: from hover's kept part boxes when they fit the model as it is (task 0712:
    0.1 s at 100,000 parts, ``frame_box`` took ~3 s), else measured part by part. None when there is no model."""
    if not bpy.app.background:
        try:
            from . import view_nav
            got = view_nav.boxes_box(scene)
        except (AttributeError, ReferenceError, RuntimeError):
            got = None
        if got is not None:
            return got
    return frame_box(whole_model_objects(scene))


def frame_box(objs):
    """(low, high) corners of these objects' world boxes, or None."""
    import numpy as np
    if not objs:
        return None
    lo = np.full(3, np.inf)
    hi = np.full(3, -np.inf)
    for ob in objs:
        m = np.array(ob.matrix_world, dtype=float)
        c = np.array(ob.bound_box, dtype=float)
        w = c @ m[:3, :3].T + m[:3, 3]
        lo = np.minimum(lo, w.min(axis=0))
        hi = np.maximum(hi, w.max(axis=0))
    return lo, hi


class FRESING_OT_view_whole(bpy.types.Operator):
    """Shows the whole model in the 3D view: the view turns to look at all its shown parts, from where it looks now.
    Only the model – the hall, sea, seabed, quay and props for scale are left out, so the model fills the view
    (Blender's View > Frame All takes them too). Also: double-click the middle mouse button, or press Home (Home is
    Blender's Frame All in Full access)"""

    bl_idname = "fresing.view_whole"
    fr_client_view = "the view and the text size (task 0519)"
    bl_label = "Show the whole model"
    bl_options = set()

    def execute(self, context):
        area = context.area if context.area is not None and context.area.type == "VIEW_3D" else None
        if area is None:
            area = next((a for _w, a in _view_areas()), None)
        region = next((r for r in area.regions if r.type == "WINDOW"), None) if area is not None else None
        rv3d = region.data if region is not None else None
        if rv3d is None:
            self.report({"WARNING"}, "There is no 3D view in this window")
            return {"CANCELLED"}
        if show_whole(context.scene, area, rv3d):
            return {"FINISHED"}
        if context.scene.objects:            # no model, nothing the maker made: what there is
            with context.temp_override(area=area, region=region):
                bpy.ops.view3d.view_all(center=False)
            _clip_floor(area.spaces.active, rv3d)
            return {"FINISHED"}
        self.report({"INFO"}, "There is no model to show yet: 1 Import > Import STEP… brings one in")
        _clip_floor(area.spaces.active, rv3d)
        return {"CANCELLED"}


def show_whole(scene, area, rv3d) -> bool:
    """Frames the whole model in this view – or, with no model, the workshop / terrain the Surroundings maker made
    (task 0747) – and fits the clips to it; False when there is none of them (nothing changed)."""
    import numpy as np
    from mathutils import Vector

    from ..core import view_nav
    box = whole_model_box(scene)
    if not _has_model(scene):
        # no model imported: the workshop / terrain the maker made, with whatever else counts as a model (its own
        # doors are a model root of their own – framed alone they showed one door, task 0747)
        made = made_surroundings_box(scene)
        if made is not None:
            box = made if box is None else (np.minimum(box[0], made[0]), np.maximum(box[1], made[1]))
    if box is None:
        return False
    lo, hi = Vector(box[0]), Vector(box[1])
    if rv3d.view_perspective == "CAMERA":
        rv3d.view_perspective = "PERSP"
    space = area.spaces.active
    mid, dist = view_nav.frame(tuple(lo), tuple(hi), getattr(space, "lens", 50.0) or 50.0)
    rv3d.view_location = mid
    rv3d.view_distance = dist
    # task 0564: the near / far clip fit the model (a far view with a 1 mm near clip loses its depth, a close one
    # with a big near clip cuts the part); Blender's own values stay when they already fit
    near, far = view_nav.clip_range(space.clip_start, space.clip_end, (hi - lo).length, dist)
    if near != space.clip_start:
        space.clip_start = near
    if far != space.clip_end:
        space.clip_end = far
    _clip_floor(space, rv3d)                 # task 0747: never below the floor of the view's reach
    area.tag_redraw()
    return True


def _has_model(scene) -> bool:
    """A model besides the workshop's own doors (task 0747: since task 0746 the doors' root counts in model_count)."""
    from . import maker_doors, panel_cache
    try:
        return any(not r.get(maker_doors.ROOT_TAG) for r in panel_cache.model_roots(scene))
    except (AttributeError, ReferenceError, RuntimeError):
        return True


def _clip_floor(space, rv3d) -> None:
    """Task 0747: the near clip raised to the floor of the view's reach (a perspective view only)."""
    from . import view_nav
    try:
        view_nav.floor_clip(space, rv3d)
    except (AttributeError, ReferenceError, TypeError, ValueError):
        pass


def made_surroundings_box(scene):
    """(low, high) of what the Surroundings maker made when there is no model (task 0747): the workshop's parts, else
    the terrain's tiles; None when it made neither."""
    from . import maker_terrain, maker_workshop
    try:
        coll = maker_workshop.collection(scene, make=False)
        obs = [o for o in coll.all_objects if o.type == "MESH"] if coll is not None else []
        if not obs:
            obs = [o for o in maker_terrain.tiles(scene) if o.type == "MESH"]
    except (AttributeError, ReferenceError, RuntimeError):
        return None
    obs = [o for o in obs if _shown(o)]
    return frame_box(obs) if obs else None


def _shown(ob) -> bool:
    try:
        return bool(ob.visible_get())
    except (RuntimeError, ReferenceError):
        return False


# task 0660 (owner 12 Dec): the lifting plan's drawing on the ground – exclusion zone, outlines, reach rings, footprint
# – on and off from the 3D view's header, off by default; shown only in a project with a crane.

GROUND_ICON = "MESH_GRID"


def has_crane(scene) -> bool:
    try:
        return bool(scene.fresing.lifting.cranes)
    except AttributeError:
        return False


class FRESING_OT_lifting_ground(bpy.types.Operator):
    """Shows the lifting plan's drawing on the ground: exclusion zone, outlines, reach rings, footprint. Off: nothing
    of it is worked out. What it shows: the four ticks in 8 Lifting plan > Clearance & zones"""

    bl_idname = "fresing.lifting_ground"
    fr_client_view = "only what the 3D view draws on the ground – changes nothing in the project's model"
    bl_label = "Lifting plan on the ground"
    bl_options = {"UNDO"}

    @classmethod
    def poll(cls, context):
        return context.scene is not None and has_crane(context.scene)

    def execute(self, context):
        from . import lifting
        L = lifting.plan(context.scene)
        L.show_ground = not L.show_ground
        for _w, area in _view_areas():
            area.tag_redraw()
        return {"FINISHED"}


def _draw_header(self, context):
    area = context.area
    if area is None or area.type != "VIEW_3D":
        return
    space = area.spaces.active
    # A key operator, a script and a new window need not publish an RNA
    # change. Do not write to the scene from a draw, or poll it at rest.
    shading = getattr(space, "shading", None)
    if shading and not side_window(context.window) and context.scene:
        if (_VIEWS.get(space.as_pointer()) != (context.scene.session_uid, shading.type)
                or (shading.type == "RENDERED" and not space.overlay.show_text)):
            _sync_later()
    if shading and shading.type == "RENDERED" and hasattr(context.scene, "cycles"):
        from . import lock, render
        device, repair = render.preview_device(context.scene)
        self.layout.label(text=f"{device} · {context.scene.cycles.preview_samples} samples")
        if repair and not lock.scene_locked(context):
            self.layout.operator("fresing.preview_card", icon="DESKTOP")
    self.layout.operator("fresing.view_whole", text="", icon="ZOOM_ALL")      # task 0519 (P11)
    if has_crane(context.scene):                                             # task 0660
        on = bool(context.scene.fresing.lifting.show_ground)
        self.layout.operator("fresing.lifting_ground", text="", icon=GROUND_ICON, depress=on)
    if panel_visible(area) and area.spaces.active.show_region_toolbar:
        return
    self.layout.operator("fresing.show_panel", text="Fresing", icon="PREFERENCES")


CLASSES = (FRESING_OT_preview_card, FRESING_OT_show_panel, FRESING_OT_view_whole, FRESING_OT_lifting_ground)


def register_handlers():
    if not bpy.app.background:
        _watch_views()
        # The template can enable us inside load_post. Wait for the window
        # before querying any driver, including on the very first start.
        _sync_later()
    if _on_load not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(_on_load)
    bpy.types.VIEW3D_HT_header.remove(_draw_header)
    bpy.types.VIEW3D_HT_header.append(_draw_header)


def unregister_handlers():
    bpy.msgbus.clear_by_owner(_OWNER)
    _TEXT_OFF.clear()
    _VIEWS.clear()
    if bpy.app.timers.is_registered(_sync_views):
        bpy.app.timers.unregister(_sync_views)
    while _on_load in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(_on_load)
    bpy.types.VIEW3D_HT_header.remove(_draw_header)
