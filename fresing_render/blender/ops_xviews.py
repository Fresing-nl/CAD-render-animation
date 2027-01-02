"""The Exploded views window's buttons (task 0480c): the window, Explode, the list, the clicked piece's row, the drag.

The work is in ``blender/xviews.py`` (apply, click, overlay) and ``core/xviews.py`` (the plan); the window's page is
drawn by ``ui_xviews.py``. Every button that changes the view is one undo step.
"""

from __future__ import annotations

import time

import bpy
from bpy.props import BoolProperty, StringProperty
from mathutils import Vector

from ..core.words import plural
from ..importer import packed
from . import build, xviews

WINDOW = xviews.WINDOW


def _scene_ok(context) -> bool:
    scene = getattr(context, "scene", None)
    if scene is None or not hasattr(scene, "fresing"):
        return False
    from . import surroundings_first           # (kept per file state: the scene's walk cost 0.1 s per poll at 100k)
    from . import samples
    return bool(surroundings_first.machine_count(scene) or samples.roots(scene))


def _new_view(scene, target: str = "", name: str = ""):
    vs = xviews.views(scene)
    v = vs.add()
    v.name = name or f"Exploded view {len(vs)}"
    v.target = target
    v.kind = xviews.guess_kind(scene, target)
    return v


class FRESING_OT_xv_window(bpy.types.Operator):
    """Opens the Exploded views window beside the 3D view: Explode makes an exploded view in one click, then click any
    part or sub-assembly in the 3D view and drag it or type where it goes. Each view keeps its name and opens again
    here, ready to edit"""
    bl_idname = "fresing.xv_window"
    fr_form = "window"
    bl_label = "Exploded views…"

    @classmethod
    def poll(cls, context):
        return context.scene is not None

    def invoke(self, context, event):
        from . import form_window
        scene = context.scene
        xviews.overlay_on()
        if xviews.active_view(scene) is not None and not xviews.shown_now(scene):
            xviews.show(scene)          # opened again: the same view, ready to edit
        return form_window.open(self, context, width=440, height=800, title="Exploded views", confirm=None,
                                icon="FULLSCREEN_EXIT")

    def execute(self, context):
        return {"FINISHED"}

    def cancel(self, context):
        xviews.overlay_off()            # the view stays shown (for a picture); Shown 0 % puts the parts back

    def draw(self, context):
        from . import ui_xviews
        if not _scene_ok(context):
            from . import samples
            samples.help_row(self.layout, "Exploded views move parts apart.")
            return
        ui_xviews.draw_page(self.layout, context)


class FRESING_OT_xv_explode(bpy.types.Operator):
    """Works the exploded view out again from where the CAD file has the parts and shows it at 100 %. Parts you moved or
    kept in place stay where you put them. With no view yet, it makes one of the whole model"""
    bl_idname = "fresing.xv_explode"
    bl_label = "Explode"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return _scene_ok(context)

    def execute(self, context):
        scene = context.scene
        t = time.perf_counter()
        v = xviews.active_view(scene)
        if v is None:
            v = _new_view(scene)
            scene.fresing.exploded_views_index = len(xviews.views(scene)) - 1
        if v.kind == "REALISTIC" and not bpy.app.background:      # task 0480i: a big one as a job (progress, Cancel)
            from . import freeways
            if not freeways.ready(scene, v) and freeways.big(scene, v):
                bpy.ops.fresing.xv_realistic("INVOKE_DEFAULT")
                return {"FINISHED"}
        n = xviews.explode(scene, v)
        xviews.STATS["explode_s"] = time.perf_counter() - t
        xviews.redraw()
        self.report({"INFO"}, f"{plural(n, 'piece')} placed")
        return {"FINISHED"}


class FRESING_OT_xv_new(bpy.types.Operator):
    """Makes a new exploded view of the whole model and explodes it at once (the kind is guessed: by assembly level)"""
    bl_idname = "fresing.xv_new"
    bl_label = "New exploded view"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return _scene_ok(context)

    def execute(self, context):
        scene = context.scene
        v = _new_view(scene)
        xviews.explode(scene, v)
        xviews.redraw()
        return {"FINISHED"}


class FRESING_OT_xv_duplicate(bpy.types.Operator):
    """Makes a copy of the selected exploded view with all your moves, to try something else on it"""
    bl_idname = "fresing.xv_duplicate"
    bl_label = "Duplicate"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return xviews.active_view(context.scene) is not None

    def execute(self, context):
        scene = context.scene
        v0 = xviews.active_view(scene)
        v = xviews.views(scene).add()
        v.name = v0.name + " copy"
        _copy_fields(v0, v, skip=("name", "parts", "unscrew"))   # task 0696: every choice (trail lines, unscrew too)
        for p in v0.parts:
            _copy_fields(p, v.parts.add())
        xviews.explode(scene, v)
        xviews.redraw()
        return {"FINISHED"}


def _copy_fields(src, dst, skip=()) -> None:
    """Task 0696 (review 0667 anim #14): every stored field of a view (or a part's row) copied, so a field added later
    is copied too – Duplicate dropped the trail lines and the Unscrew choice. ``skip``: collections, the name, and
    fields worked out by ``get`` / ``set`` from another field."""
    for prop in src.bl_rna.properties:
        k = prop.identifier
        if k == "rna_type" or k in skip or prop.is_readonly or prop.type in ("COLLECTION", "POINTER"):
            continue
        val, now = getattr(src, k), getattr(dst, k)
        if getattr(prop, "is_array", False):
            val, now = tuple(val), tuple(now)
        if now != val:
            setattr(dst, k, val)


class FRESING_OT_xv_remove(bpy.types.Operator):
    """Deletes the selected exploded view (the parts it moved go back). Ctrl+Z brings it back"""
    bl_idname = "fresing.xv_remove"
    bl_label = "Delete"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return xviews.active_view(context.scene) is not None

    def execute(self, context):
        scene = context.scene
        s = scene.fresing
        i = s.exploded_views_index
        s.exploded_views.remove(i)
        xviews._S["quiet"] = True
        try:
            s.exploded_views_index = max(0, min(i, len(s.exploded_views) - 1))
        finally:
            xviews._S["quiet"] = False
        xviews.forget()
        if xviews.active_view(scene) is not None:
            xviews.show(scene)
        else:
            xviews.reset(scene)
        xviews.redraw()
        return {"FINISHED"}


def _explodable(mdl, ob):
    """``ob`` if it has pieces to move apart, else the sub-assembly it sits in."""
    while ob is not None and len(mdl.kids(ob)) < 2:
        ob = build.logical_parent(ob)
        if ob is not None and ob.get(build.PROP_ROOT):
            return None
    return ob


class FRESING_OT_xv_use_clicked(bpy.types.Operator):
    """This view explodes only the sub-assembly you clicked (or the one the clicked part sits in), with the kind that
    suits it, and Explode runs at once"""
    bl_idname = "fresing.xv_use_clicked"
    bl_label = "Use clicked"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        if xviews.active_view(context.scene) is None or not context.window_manager.fresing_xv.current:
            cls.poll_message_set("Click a sub-assembly in the 3D view first")
            return False
        return True

    def execute(self, context):
        scene = context.scene
        mdl = xviews.model(scene)
        ob = _explodable(mdl, mdl.by_uid.get(context.window_manager.fresing_xv.current))
        if ob is None:
            self.report({"WARNING"}, "Nothing to take apart there: click a sub-assembly")
            return {"CANCELLED"}
        v = xviews.active_view(scene)
        v.target = xviews.uid_of(ob)
        v.kind = xviews.guess_kind(scene, v.target)
        xviews.explode(scene, v)
        xviews.redraw()
        return {"FINISHED"}


class FRESING_OT_xv_whole(bpy.types.Operator):
    """This view explodes the whole model again (by assembly level), and Explode runs at once"""
    bl_idname = "fresing.xv_whole"
    bl_label = "Whole model"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        v = xviews.active_view(context.scene)
        return v is not None and bool(v.target)

    def execute(self, context):
        scene = context.scene
        v = xviews.active_view(scene)
        v.target = ""
        v.kind = xviews.guess_kind(scene, "")
        xviews.explode(scene, v)
        xviews.redraw()
        return {"FINISHED"}


class FRESING_OT_xv_level(bpy.types.Operator):
    """Moves this level: the clicked part itself or one of the sub-assemblies it sits in"""
    bl_idname = "fresing.xv_level"
    fr_try_gate = "shows an exploded view: its places would go into a tried axis"  # task 0777
    bl_label = "Level"
    bl_options = {"INTERNAL"}
    uid: StringProperty(options={"HIDDEN", "SKIP_SAVE"})

    def execute(self, context):
        context.window_manager.fresing_xv.current = self.uid
        xviews._S["batch"]["key"] = None
        xviews.redraw()
        return {"FINISHED"}


def _current(context):
    scene = context.scene
    v = xviews.active_view(scene)
    uid = context.window_manager.fresing_xv.current
    return v, uid


class FRESING_OT_xv_reset_part(bpy.types.Operator):
    """This piece goes back to where Explode puts it: your move (or Keep in place) is forgotten"""
    bl_idname = "fresing.xv_reset_part"
    bl_label = "Reset this part"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        v, uid = _current(context)
        return v is not None and xviews.row_of(v, uid) is not None

    def execute(self, context):
        v, uid = _current(context)
        for i, p in enumerate(v.parts):
            if p.uid == uid:
                if p.together:                 # task 0480i: the group it leaves with stays, the rest is forgotten
                    p.keep, p.win_set, p.order_only = False, False, True
                    p.offset, p.spread_at = (0.0, 0.0, 0.0), 0.0
                else:
                    v.parts.remove(i)
                break
        xviews.show(context.scene)
        xviews.redraw()
        return {"FINISHED"}


class FRESING_OT_xv_keep(bpy.types.Operator):
    """This piece stays where the CAD file has it, whatever Explode does (press again to let Explode place it)"""
    bl_idname = "fresing.xv_keep"
    bl_label = "Keep in place"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        v, uid = _current(context)
        return v is not None and bool(uid)

    def execute(self, context):
        v, uid = _current(context)
        r = xviews.row_of(v, uid)
        if r is not None and r.keep:
            if r.together or r.win_set:        # task 0480i: its group and window stay
                r.keep, r.order_only = False, True
            else:
                v.parts.remove(list(v.parts).index(r))
        else:
            r = xviews.row_of(v, uid, make=True)
            r.keep, r.order_only = True, False
            r.offset, r.spread_at = (0.0, 0.0, 0.0), 0.0
        xviews.show(context.scene)
        xviews.redraw()
        return {"FINISHED"}


class FRESING_OT_xv_remove_gone(bpy.types.Operator):
    """Deletes the rows of parts the model no longer has (after a model update). They do nothing while they wait"""
    bl_idname = "fresing.xv_remove_gone"
    bl_label = "Remove rows of parts that are gone"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        v = xviews.active_view(context.scene)
        return v is not None and bool(xviews.gone(context.scene, v))

    def execute(self, context):
        scene = context.scene
        v = xviews.active_view(scene)
        gone = set(xviews.gone(scene, v))
        for i in reversed(range(len(v.parts))):
            if v.parts[i].uid in gone:
                v.parts.remove(i)
        self.report({"INFO"}, f"{plural(len(gone), 'row')} removed")
        return {"FINISHED"}


class FRESING_OT_xv_import_settings(bpy.types.Operator):
    """Opens the model's import settings: a sub-assembly imported as one object comes apart only when the model is
    imported again with "One object per sub-assembly" at a deeper level, or off (More options)"""
    bl_idname = "fresing.xv_import_settings"
    bl_label = "Import settings…"

    @classmethod
    def poll(cls, context):
        from . import surroundings_first
        return surroundings_first.machine_count(context.scene) > 0

    def execute(self, context):
        import os

        from . import logic
        mdl = xviews.model(context.scene)
        ob = mdl.by_uid.get(context.window_manager.fresing_xv.current)
        root = logic.root_of(ob) if ob is not None else None
        if root is None:
            return {"CANCELLED"}
        src = bpy.path.abspath(root.get(build.PROP_SOURCE, "") or "")
        from . import ops_setup
        win, area, region = ops_setup.main_view(context)
        with context.temp_override(window=win, screen=win.screen, area=area, region=region):
            if packed.isfile(src):
                bpy.ops.fresing.import_settings("INVOKE_DEFAULT", filepath=src, update_root=root.name, more=True)
            else:
                bpy.ops.fresing.import_step("INVOKE_DEFAULT", update_root=root.name)
        return {"FINISHED"}


# ---------------------------------------------------------------------------
# the drag (R1)
# ---------------------------------------------------------------------------

AXES = {"X": Vector((1, 0, 0)), "Y": Vector((0, 1, 0)), "Z": Vector((0, 0, 1))}


class FRESING_OT_xv_drag(bpy.types.Operator):
    """Drag the piece in the 3D view along its round axis (the yellow line), or along the way Explode moved it. Press
    this, move the mouse into the 3D view and drag; or press on the piece in the 3D view and drag it straight away.
    X, Y, Z switch to its sub-assembly's axis; type a distance in mm. Click, release or Return keeps it, Esc or
    right-click puts it back; a press anywhere else keeps it and does its own thing"""
    bl_idname = "fresing.xv_drag"
    fr_try_gate = "shows an exploded view: its places would go into a tried axis"  # task 0777
    bl_label = "Drag in the view"
    # task 0600: no BLOCKING / GRAB_CURSOR – Blender held the mouse with them (in the function window the button was
    # pressed in, and in the main 3D view); the drag pushes its own undo step when it keeps (``finish``)
    bl_options = {"REGISTER"}

    armed: BoolProperty(options={"HIDDEN", "SKIP_SAVE"},
                        description="Started from another window or panel: the drag counts from where the mouse first "
                                    "moves in the 3D view")
    here: BoolProperty(options={"HIDDEN", "SKIP_SAVE"},
                       description="Pressed on the piece in the 3D view and dragged: releasing the mouse keeps it")

    @classmethod
    def poll(cls, context):
        v, uid = _current(context)
        if v is None or not uid:
            cls.poll_message_set("Click a part in the 3D view first")
            return False
        return True

    def invoke(self, context, event):
        from . import ops_setup
        if self.here:
            return self._invoke_here(context, event)
        finish("keep")                            # one drag at a time
        win, area, region = ops_setup.main_view(context)
        if area is None or region is None:
            return {"CANCELLED"}
        if context.area != area or context.region != region:
            # pressed in the window (or a panel): the drag runs in the main 3D view. This press ends here – a
            # RUNNING_MODAL returned from here made Blender hold the mouse in the window it was pressed in (task 0600)
            with context.temp_override(window=win, screen=win.screen, area=area, region=region):
                r = bpy.ops.fresing.xv_drag("INVOKE_DEFAULT", armed=True)
            return {"FINISHED"} if "RUNNING_MODAL" in r else {"CANCELLED"}
        return self.start(context, event.mouse_region_x, event.mouse_region_y)

    def _invoke_here(self, context, event):
        """Task 0600 (b): a press on the window's piece in the 3D view, then a drag – else Blender's own (a box)."""
        from . import form_window, hover
        if not form_window.is_open(WINDOW) or context.area is None or context.area.type != "VIEW_3D" \
                or context.region is None or context.region.type != "WINDOW":
            xviews.STATS["drag_here"] = "not in the main 3D view, or the window is closed"
            return {"PASS_THROUGH"}
        v, uid = _current(context)
        mdl = xviews.model(context.scene)
        piece = mdl.by_uid.get(uid) if v is not None else None
        hit = hover.pick(context, event)              # (a drag's event stands where the press was)
        if piece is None or not hit or hit[0] not in xviews._piece_objects(piece, mdl):
            xviews.STATS["drag_here"] = f"pressed on {hit[0].name if hit else 'nothing'}, not on the piece"
            return {"PASS_THROUGH"}
        xviews.STATS["drag_here"] = "dragged"
        finish("keep")
        return self.start(context, event.mouse_region_x, event.mouse_region_y)

    def start(self, context, mx, my):
        scene = context.scene
        self.view, self.uid = _current(context)
        mdl = xviews.model(scene)
        self.ob = mdl.by_uid.get(self.uid)
        if self.view is None or self.ob is None:
            return {"CANCELLED"}
        self.big = xviews.big(scene)
        self.shown = context.window_manager.fresing_xv.shown / 100.0
        if xviews.drawn_share(scene, self.uid, self.shown) < xviews.DRAWN_MIN:
            self.shown = 1.0                      # not drawn apart yet (Shown 0 %, or before its part of the slider):
            xviews._S["quiet"] = True             # the view at 100 % first, so the drag shows what it does
            try:
                context.window_manager.fresing_xv.shown = 100.0
            finally:
                xviews._S["quiet"] = False
            xviews.show(scene, 1.0)
        # task 0551b (review 0551, 0480c #7): the mouse and typed mm move what is drawn – the piece at Shown x its
        # offset; the stored (100 %) offset is that divided by the piece's share of the slider
        self.share = xviews.drawn_share(scene, self.uid, self.shown)
        self.start_off = Vector(xviews.current_offset(scene) or (0, 0, 0))
        self.had_row = xviews.row_of(self.view, self.uid) is not None
        _name, way = xviews.way_of(self.ob)
        if way is None and self.start_off.length > 1e-9:
            way = self.start_off.normalized()
        self.region, self.rv3d = context.region, context.region_data
        self.lp_rot = xviews.turn_of(self.ob)            # (task 1000a: a carried piece goes as it stands now)
        self.typed = ""
        self.times = []
        self.now = self.start_off.copy()
        self.slow = False
        self._base(way or AXES["Z"], mx, my)
        if self.armed:
            self.last = None                      # task 0600: the main window's mouse place is old – count from where
            #                                       the mouse first moves in the 3D view (no jump)
        xviews._S["drag"] = {"uid": self.uid, "world": xviews.world_at(self.ob, self.now, self._share())}
        wm = context.window_manager
        self.timer = wm.event_timer_add(TICK, window=context.window)
        _DRAG.update(op=self, end=None, keys=[], out=False, n=_DRAG["n"] + 1)
        context.window_manager.modal_handler_add(self)
        _watch(context)
        context.workspace.status_text_set(HINT_HERE if self.here else HINT)
        xviews.redraw()
        return {"RUNNING_MODAL"}

    def _share(self):
        return getattr(self, "share", 1.0) or 1.0

    def _base(self, way, mx, my):
        """Start measuring from here along ``way`` (CAD parent's frame). Task 0551b (0550, A's small rows): the mouse
        moves the piece by what one pixel is at the piece's distance from the eye – a way seen almost end on moves
        at most ``FORESHORTEN`` x that (it moved metres for 50 px), one pointing at the eye moves with up / down."""
        from bpy_extras.view3d_utils import location_3d_to_region_2d as l2r
        self.way = way.normalized()
        self.from_off = self.now.copy()
        self.p0 = Vector((mx, my))
        self.last = Vector((mx, my))
        self.drawn = 0.0                          # metres drawn along the way since the base (the mouse's)
        w = xviews.world_at(self.ob, self.now, self._share())
        c = w.translation
        wd = self.lp_rot @ self.way
        size = max(0.05, max(self.ob.dimensions) if self.ob.type == "MESH" else 0.1)
        self.m_per_px = pixel_size(self.region, self.rv3d, c)
        a = l2r(self.region, self.rv3d, c)
        b = l2r(self.region, self.rv3d, c + wd * size)
        on_screen = (b - a).length if (a is not None and b is not None) else 0.0
        full = size / self.m_per_px                 # pixels the way would have lying square to the eye
        if on_screen > 1.0 and on_screen >= 0.1 * full:
            self.dir = (b - a).normalized()
            self.m_per_px *= full / max(on_screen, full / FORESHORTEN)
        else:                                     # the way points at the eye: up on the screen moves it
            self.dir = Vector((0.0, 1.0))

    def _apply(self, context, off, store=False):
        t = time.perf_counter()
        self.now = Vector(off)
        if not self.big or store:
            xviews.move_piece(context.scene, self.uid, self.now, store=store, shown=self.shown)
        xviews._S["drag"] = {"uid": self.uid, "world": xviews.world_at(self.ob, self.now, self._share())}
        dt = time.perf_counter() - t
        self.times.append(dt)
        xviews.STATS.setdefault("drag_steps", []).append(dt)
        if self.region is not None:
            self.region.tag_redraw()

    def _inside(self, event) -> bool:
        """The mouse is over the main 3D view's region (window coordinates: the modal's own region numbers)."""
        r = self.region
        try:
            return r.x <= event.mouse_x < r.x + r.width and r.y <= event.mouse_y < r.y + r.height
        except ReferenceError:
            return False

    def modal(self, context, event):
        if _DRAG.get("op") is not self or _DRAG.get("end"):        # ended from another window, the window closed
            how = _DRAG.get("end") if _DRAG.get("op") is self else None
            if how == "closed":                   # (closing a window may not change the project: kept here)
                self.keep(context)
            return self._end(context, {"CANCELLED"} if how in (None, "back") else {"FINISHED"})
        for typ, uni in _DRAG["keys"]:            # keys typed while the mouse was over another window
            r = self._key(context, typ, uni, None)
            if r is not None:
                _DRAG["keys"].clear()
                return r
        _DRAG["keys"].clear()
        if event.type == "TIMER":
            return {"PASS_THROUGH"}
        inside = self._inside(event)
        if event.type in ("MOUSEMOVE", "INBETWEEN_MOUSEMOVE"):
            if _DRAG["out"] or not inside:        # over another window or area: the drag waits (task 0600)
                _DRAG["out"] = False
                self.last = None
                return {"RUNNING_MODAL"} if inside else {"PASS_THROUGH"}
            p = Vector((event.mouse_x - self.region.x, event.mouse_y - self.region.y))
            if self.last is None:                 # (back in the view: it counts from here – no jump)
                self.last = p
                return {"RUNNING_MODAL"}
            step = (p - self.last).dot(self.dir) * self.m_per_px * (SLOW if event.shift else 1.0)
            self.last = p
            if not self.typed:
                self.drawn += step
                self._apply(context, self.from_off + self.way * (self.drawn / self._share()))
            return {"RUNNING_MODAL"}
        if event.type in ("WINDOW_DEACTIVATE", "NDOF_MOTION"):
            self.last = None
            return {"PASS_THROUGH"}
        if self.here and event.type == "LEFTMOUSE" and event.value == "RELEASE":
            self.keep(context)                    # (b): pressed on the piece, dragged, released
            return self._end(context, {"FINISHED"})
        if event.value != "PRESS":
            return {"RUNNING_MODAL"} if inside else {"PASS_THROUGH"}
        if event.type in ("ESC", "RIGHTMOUSE"):
            self.back(context)
            return self._end(context, {"CANCELLED"})
        if not inside and ((event.type.endswith("MOUSE") and not event.type.startswith("WHEEL"))
                           or event.ctrl or event.alt or event.oskey):
            self.keep(context)                    # task 0600: a press on another area of the main window: the drag
            return self._end(context, {"FINISHED", "PASS_THROUGH"})      # keeps, then the press does its own thing
        r = self._key(context, event.type, event.unicode, event)
        if r is not None:
            return r
        return {"RUNNING_MODAL"} if inside else {"PASS_THROUGH"}

    def _key(self, context, typ, uni, event):
        """A key of the drag's own (X Y Z, digits, Backspace, Return, a left click): what it returns, or None."""
        if typ in AXES:
            self.typed = ""
            if event is not None and self._inside(event):
                self._base(AXES[typ], event.mouse_x - self.region.x, event.mouse_y - self.region.y)
            else:
                self._base(AXES[typ], 0, 0)
                self.last = None
            return {"RUNNING_MODAL"}
        if typ == "BACK_SPACE" and self.typed:
            self.typed = self.typed[:-1]
            self._typed(context)
            return {"RUNNING_MODAL"}
        if uni and uni in "0123456789.,-":               # task 0536d: 2,5 and 2.5 alike (units.read)
            self.typed += uni
            self._typed(context)
            return {"RUNNING_MODAL"}
        if typ in ("LEFTMOUSE", "RET", "NUMPAD_ENTER"):
            self.keep(context)
            return self._end(context, {"FINISHED"})
        return None

    def keep(self, context):
        """The choice, once – and its undo step (the operator has no UNDO flag: it may end from another window)."""
        from . import ops_panels
        t = time.perf_counter()
        self._apply(context, self.now, store=True)
        xviews.STATS["release_s"] = time.perf_counter() - t
        _DRAG["end"] = _DRAG.get("end") or "keep"
        xviews._S["drag"] = None
        ops_panels.undo_step(self.bl_label)

    def back(self, context):
        if self.big:
            xviews._S["drag"] = None
        else:
            xviews.move_piece(context.scene, self.uid, self.start_off, store=False, shown=self.shown)
        _DRAG["end"] = _DRAG.get("end") or "back"
        xviews._S["drag"] = None

    def _typed(self, context):
        from . import units_fields as UF
        mm = UF.typed_number(self.typed, "size", "mm")       # task 0536d: in the user's unit of sizes
        if mm is None:
            return
        self._apply(context, self.from_off + self.way * (mm / 1000.0 / self._share()))     # mm as drawn (#7)
        try:
            context.workspace.status_text_set(f"{self.typed} {UF.unit_word('size', 'mm')} along its way · Return: "
                                              f"keep · Esc: put back")
        except (AttributeError, ReferenceError):
            pass

    def _end(self, context, result):
        mine = self._tidy(context)
        if mine:
            try:
                context.workspace.status_text_set(None)
            except (AttributeError, ReferenceError):
                pass
        xviews.redraw()
        return result

    def _tidy(self, context) -> bool:
        """Timer and shared state away. False when a newer drag runs already (its state stays)."""
        t = getattr(self, "timer", None)
        if t is not None:
            try:
                context.window_manager.event_timer_remove(t)
            except (ReferenceError, ValueError, RuntimeError):
                pass
            self.timer = None
        if _DRAG.get("op") is not self and _DRAG.get("op") is not None:
            return False
        _DRAG.update(op=None, keys=[], out=False)
        xviews._S["drag"] = None
        return True

    def cancel(self, context):
        """Blender took the handler away (another project opened, the app closes): nothing is stored."""
        self._tidy(context)


TICK = 0.05                # s: the drag looks at what another window did this often (it never waits for the mouse)
HINT = ("Move to the 3D view and drag · Shift: slow · X Y Z: its sub-assembly's axis · type mm · click / Return: keep "
        "· Esc / right-click: put back")
HINT_HERE = "Drag along its way · Shift: slow · release: keep · Esc / right-click: put back"
LINE = "Move to the 3D view and drag · click: keep · Esc / right-click: put back"     # the window's row meanwhile

# task 0600: the drag's state between its modal (main window) and the watchers in the other windows
_DRAG = {"op": None, "end": None, "keys": [], "out": False, "n": 0}


def dragging() -> bool:
    """A drag runs and has not ended."""
    return _DRAG.get("op") is not None and not _DRAG.get("end")


def finish(how: str = "keep") -> bool:
    """Ends a running drag now: ``"keep"`` stores what is drawn (one undo step), ``"back"`` puts the piece back. The
    drag's modal tidies up at its next tick. False when no drag runs."""
    op = _DRAG.get("op")
    if op is None or _DRAG.get("end"):
        return False
    try:
        op.keep(bpy.context) if how == "keep" else op.back(bpy.context)
    except (AttributeError, ReferenceError, RuntimeError) as exc:
        print("Fresing Render (exploded views): the drag ended:", exc)
        xviews._S["drag"] = None
    _DRAG["end"] = how
    xviews.redraw()
    return True


def press_elsewhere(kind: str, unicode: str = "", ctrl: bool = False) -> str:
    """What a press in another window does while a drag runs (the watcher's rule; the PC check calls it): "back" (Esc,
    right-click: put back, the press is used up), "key" (a key of the drag's own: handed to it), "keep" (anything
    else: kept first, then the press does its own thing) or "" (no drag)."""
    if not dragging():
        return ""
    if kind in ("ESC", "RIGHTMOUSE"):
        finish("back")
        return "back"
    if not ctrl and (kind in AXES or kind in ("BACK_SPACE", "RET", "NUMPAD_ENTER")
                     or (unicode and unicode in "0123456789.-")):
        _DRAG["keys"].append((kind, unicode))
        return "key"
    finish("keep")
    return "keep"


def _watch(context) -> None:
    """A watcher in every other window: a press there ends the drag first (task 0600)."""
    main = context.window
    for w in context.window_manager.windows:
        if w == main:
            continue
        try:
            with context.temp_override(window=w, screen=w.screen):
                bpy.ops.fresing.xv_drag_watch("INVOKE_DEFAULT")
        except (RuntimeError, TypeError) as exc:
            print("Fresing Render (exploded views): no drag watcher in a window:", exc)


class FRESING_OT_xv_drag_watch(bpy.types.Operator):
    """While a piece is dragged in the main 3D view: a press in this window keeps the drag first and then does its own
    thing; Esc or right-click puts the piece back"""
    bl_idname = "fresing.xv_drag_watch"
    bl_label = "Watch the drag"
    bl_options = {"INTERNAL"}

    def invoke(self, context, event):
        if not dragging():
            return {"CANCELLED"}
        self.n = _DRAG["n"]
        self.timer = context.window_manager.event_timer_add(TICK * 2, window=context.window)
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def modal(self, context, event):
        if not dragging() or _DRAG["n"] != self.n:
            self._tidy(context)
            return {"FINISHED", "PASS_THROUGH"}
        if event.type in ("MOUSEMOVE", "INBETWEEN_MOUSEMOVE"):
            _DRAG["out"] = True                   # the mouse is over this window: the drag waits
            return {"PASS_THROUGH"}
        if event.value != "PRESS" or event.type in ("TIMER", "WINDOW_DEACTIVATE") or event.type.startswith("WHEEL") \
                or event.type in ("LEFT_SHIFT", "RIGHT_SHIFT", "LEFT_CTRL", "RIGHT_CTRL", "LEFT_ALT", "RIGHT_ALT",
                                  "OSKEY"):
            return {"PASS_THROUGH"}
        what = press_elsewhere(event.type, event.unicode, event.ctrl or event.alt or event.oskey)
        if what == "key":
            return {"RUNNING_MODAL"}
        self._tidy(context)
        return {"FINISHED"} if what == "back" else {"FINISHED", "PASS_THROUGH"}

    def _tidy(self, context):
        t = getattr(self, "timer", None)
        if t is not None:
            try:
                context.window_manager.event_timer_remove(t)
            except (ReferenceError, ValueError, RuntimeError):
                pass
            self.timer = None

    def cancel(self, context):
        """This window closes (or another project opens): the drag keeps what is drawn at its next tick."""
        self._tidy(context)
        if dragging() and _DRAG["n"] == getattr(self, "n", -1):
            _DRAG["end"] = "closed"


FORESHORTEN = 4.0          # a way seen almost end on moves at most this many times what a pixel is at the piece
SLOW = 0.1                 # Shift while dragging: a tenth of the speed (as Blender's G)


def pixel_size(region, rv3d, at) -> float:
    """Metres one pixel spans at the point ``at`` (world) in this 3D view – by its distance from the eye."""
    from bpy_extras.view3d_utils import location_3d_to_region_2d as l2r, region_2d_to_location_3d as r2l
    a = l2r(region, rv3d, at)
    if a is None:
        return 0.001
    b = r2l(region, rv3d, a + Vector((100.0, 0.0)), at)
    d = (b - at).length / 100.0 if b is not None else 0.0
    return d if d > 1e-9 else 0.001


class FRESING_OT_xv_from_pose(bpy.types.Operator):
    """Makes an exploded view from the selected pose's moved parts: each part it moved becomes a part you moved in the
    view, so you can change it in the Exploded views window. The pose itself stays as it is"""
    bl_idname = "fresing.xv_from_pose"
    bl_label = "Make an exploded view from this pose"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        if not _scene_ok(context):
            return False
        pose = exploded_pose(context.scene)
        if pose is None:
            cls.poll_message_set("Pick a pose that moved parts apart")
            return False
        return True

    def execute(self, context):
        return _from_pose(self, context, exploded_pose(context.scene))

    def invoke(self, context, event):
        r = self.execute(context)
        if r == {"FINISHED"} and not bpy.app.background:
            bpy.ops.fresing.xv_window("INVOKE_DEFAULT")      # where it is edited
        return r


class FRESING_OT_xv_from_saved_pose(bpy.types.Operator):
    """Makes a new exploded view from a saved pose that moved parts apart: each part the pose moved becomes a part you
    moved in the view, so you can change it here. The pose itself stays as it is"""
    bl_idname = "fresing.xv_from_saved_pose"
    bl_label = "New exploded view from a saved pose"
    bl_options = {"REGISTER", "UNDO"}

    pose: bpy.props.StringProperty(name="Pose", description="The saved pose the new view is made from")

    @classmethod
    def poll(cls, context):
        if not _scene_ok(context):
            return False
        if not exploded_poses(context.scene):
            cls.poll_message_set("No saved pose moves parts apart (4 Motion > Poses)")
            return False
        return True

    def execute(self, context):
        pose = next((p for p in exploded_poses(context.scene) if p.name == self.pose), None)
        if pose is None:
            self.report({"WARNING"}, f"No saved pose '{self.pose}' that moves parts apart")
            return {"CANCELLED"}
        return _from_pose(self, context, pose)


class FRESING_MT_xv_from_pose(bpy.types.Menu):
    """Makes a new exploded view from a saved pose that moved parts apart"""
    bl_idname = "FRESING_MT_xv_from_pose"
    bl_label = "From pose"
    bl_description = ("Makes a new exploded view from a saved pose that moved parts apart: its moves become moves "
                      "you can change here")

    def draw(self, context):
        poses = exploded_poses(context.scene)
        if not poses:
            self.layout.label(text="No saved pose moves parts apart", icon="INFO")
            return
        for pose in poses:
            self.layout.operator("fresing.xv_from_saved_pose", text=pose.name, icon="ARMATURE_DATA").pose = pose.name


def _from_pose(op, context, pose):
    """Task 0551b (0550 row 24): a new view whose rows are the pose's moves (the Poses panel's button and the
    window's From pose menu)."""
    scene = context.scene
    if pose is None:
        op.report({"WARNING"}, "Pick a pose that moved parts apart")
        return {"CANCELLED"}
    rows = xviews.rows_from_pose(scene, pose)
    if not rows:
        op.report({"WARNING"}, f"Pose '{pose.name}' moves no part of the model")
        return {"CANCELLED"}
    names = {v.name for v in xviews.views(scene)}
    name = pose.name if pose.name not in names else f"{pose.name} (from the pose)"
    v = _new_view(scene, name=name)
    v.kind, v.spread = "LEVELS", 0.0          # only the pose's moves: nothing else moves
    for r in rows:
        q = v.parts.add()
        q.uid, q.offset = r.uid, r.offset
    xviews._S["quiet"] = True
    try:
        scene.fresing.exploded_views_index = len(xviews.views(scene)) - 1
    finally:
        xviews._S["quiet"] = False
    mdl = xviews.model(scene)                 # the pose's moved parts at CAD, then the view on them (task 0551b,
    for r in rows:                             # 0480c #6: only those – a part moved by hand elsewhere stays)
        ob = mdl.by_uid.get(r.uid)
        if ob is not None and not ob.get(build.PROP_ROOT):
            ob.matrix_basis = build.rest_basis(ob)
    n = xviews.explode(scene, v)
    xviews.redraw()
    op.report({"INFO"}, f"Exploded view '{v.name}': {plural(n, 'part')} moved as in the pose")
    return {"FINISHED"}


def exploded_poses(scene) -> list:
    """The saved poses that moved parts (in the list's order)."""
    return [p for p in scene.fresing.poses if len(p.places)]


def exploded_pose(scene):
    """The selected pose when it moved parts (an exploded pose of the old Explode button), else None."""
    s = scene.fresing
    if not (0 <= s.poses_index < len(s.poses)):
        return None
    pose = s.poses[s.poses_index]
    return pose if len(pose.places) else None


CLASSES = (FRESING_OT_xv_window, FRESING_OT_xv_explode, FRESING_OT_xv_new, FRESING_OT_xv_duplicate,
           FRESING_OT_xv_remove, FRESING_OT_xv_use_clicked, FRESING_OT_xv_whole, FRESING_OT_xv_level,
           FRESING_OT_xv_reset_part, FRESING_OT_xv_keep, FRESING_OT_xv_remove_gone, FRESING_OT_xv_import_settings,
           FRESING_OT_xv_drag, FRESING_OT_xv_drag_watch, FRESING_OT_xv_from_pose, FRESING_OT_xv_from_saved_pose,
           FRESING_MT_xv_from_pose)


# task 0600 (b): a press on the window's piece in the 3D view, then a drag, drags it. Blender's select tool takes a
# click-drag before the "3D View" keymap (a box select), so the key sits in the select tools' own keymaps, at their
# head; while the window is closed or the press is not on the piece the operator passes the event on (Blender's box).
DRAG_TOOLS = ("3D View Tool: Select Box", "3D View Tool: Select Lasso")
_KEYMAPS: list = []


def add_keys() -> None:
    wm = bpy.context.window_manager
    kc = wm.keyconfigs.addon if wm is not None else None
    if kc is None or bpy.app.background:
        return
    remove_keys()
    for name in DRAG_TOOLS:
        km = kc.keymaps.new(name=name, space_type="VIEW_3D", region_type="WINDOW", tool=True)
        kmi = km.keymap_items.new(FRESING_OT_xv_drag.bl_idname, "LEFTMOUSE", "CLICK_DRAG", head=True)
        kmi.properties.here = True
        _KEYMAPS.append((km, kmi))


def remove_keys() -> None:
    for km, kmi in _KEYMAPS:
        try:
            km.keymap_items.remove(kmi)
        except (RuntimeError, ReferenceError):
            pass
    _KEYMAPS.clear()


def keys() -> list:
    """The keymap items added now: [(keymap, operator, key, value)] (tests, the PC check)."""
    out = []
    for km, kmi in _KEYMAPS:
        try:
            out.append((km.name, kmi.idname, kmi.type, kmi.value))
        except ReferenceError:
            pass
    return out
