"""PREP 0611 PROTOTYPE (branch prep/0611-multi-crane-window, never merged): the Multi-crane lift window's page and its
buttons. The build splits this into ``ui_multi_window.py`` (the page) and ``ops_multi_window.py`` (the operators)."""

from __future__ import annotations

import math

import bpy
import numpy as np
from bpy.props import EnumProperty, FloatProperty, IntProperty, StringProperty

from ..core import lifting_multi as MM
from . import lifting, lifting_multi as ML
from . import multi_window as MW

OFFER_LIMIT = 75.0           # pick 5: offered, never put in by itself
OFFER_PLUMB = 2.0            # pick 9


def _it(context):
    return MW.the_lift(context.scene)


def _say(text: str) -> None:
    MW.W["said"] = text
    MW.redraw()


# --------------------------------------------------------------------------------------------------------------------
# the window's own choices (window manager: never saved, never undone)

class FRMultiWindowFields(bpy.types.PropertyGroup):
    recipe: EnumProperty(name="Recipe", items=[(k, t, "") for k, t in MW.RECIPES], default="TANDEM",
                         description="How the load goes: a recipe fills the poses below, you may touch them up")
    main: StringProperty(name="Main crane", description="Upending: the crane on the load's top lift points")
    tail: StringProperty(name="Tailing crane", description="Upending: the crane on the load's foot; it lets go")
    lift_off: FloatProperty(name="Lift off", default=0.5, min=0.0, unit="LENGTH",
                            description="Upending: how far the load is lifted straight up first")
    move: FloatProperty(name="Top moves", default=0.0, unit="LENGTH",
                        description="Upending: how far the top lift points travel along the load in plan")
    set_down: FloatProperty(name="Set down", default=0.0, min=0.0, unit="LENGTH",
                            description="How far the load comes down at the end (0: it stays up)")
    lift_by: FloatProperty(name="Lift by", default=1.0, min=0.0, unit="LENGTH",
                           description="Tandem: how far the load goes straight up")
    dx: FloatProperty(name="Travel x", default=0.0, unit="LENGTH", description="Tandem: travel level, x")
    dy: FloatProperty(name="Travel y", default=3.0, unit="LENGTH", description="Tandem: travel level, y")
    turn: FloatProperty(name="Turn", default=0.0, description="Tandem: turn about the upright line through the CoG, °")


def fields(context):
    return context.window_manager.fresing_multi_window


# --------------------------------------------------------------------------------------------------------------------
# operators

class FRESING_OT_multi_window(bpy.types.Operator):
    """Opens the Multi-crane lift window: hook each crane to the load, give the load its way (a recipe or poses you
    drag), Propose, then drag the lift's slider and see each crane's share"""

    bl_idname = "fresing.multi_window"
    bl_label = "Multi-crane lift…"
    lift: StringProperty(options={"HIDDEN"})

    def execute(self, context):
        it = ML.find(context.scene, self.lift) if self.lift else None
        why = MW.open_window(context, it)
        if why:
            self.report({"WARNING"}, why)
            return {"CANCELLED"}
        return {"FINISHED"}


class FRESING_OT_multi_new(bpy.types.Operator):
    """Makes a multi-crane lift of the active load on the placed cranes (2 or 3; 4 or more are refused)"""

    bl_idname = "fresing.multi_new"
    bl_label = "New multi-crane lift"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        sc = context.scene
        ld = lifting.active_load(sc)
        cranes = list(lifting.plan(sc).cranes)
        try:
            if ld is None:
                raise ValueError("Make the load first (8 Lifting plan > Load).")
            it = ML.add(sc, ld, cranes)
        except (ValueError, MM.LiftError) as e:
            self.report({"ERROR"}, str(e))
            return {"CANCELLED"}
        MW.W["lift"] = it.name
        auto_holds(sc, it)
        return {"FINISHED"}


def auto_holds(scene, it) -> int:
    """Each lift point of the load to the nearest crane (by its place in plan) – the user changes any of them."""
    load = ML._load(scene, it)
    from . import lifting_rig as RG
    cranes = [(r.crane, np.array(ML._crane(scene, r.crane).root.matrix_world.translation)[:2]) for r in it.cranes
              if ML._crane(scene, r.crane) is not None]
    n = 0
    for p in load.points:
        w = np.asarray(RG.point_world(p), float)[:2]
        k = min(cranes, key=lambda c: float(np.linalg.norm(c[1] - w)))[0]
        ML.hold(it, p.name, k)
        n += 1
    return n


class FRESING_OT_multi_holds_auto(bpy.types.Operator):
    """Gives each lift point of the load to the crane nearest to it; change any of them in the list"""

    bl_idname = "fresing.multi_holds_auto"
    bl_label = "Nearest crane"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        it = _it(context)
        if it is None:
            return {"CANCELLED"}
        auto_holds(context.scene, it)
        return {"FINISHED"}


class FRESING_OT_multi_recipe(bpy.types.Operator):
    """Fills the load's poses from the recipe and its numbers; the handle goes to the last pose"""

    bl_idname = "fresing.multi_recipe"
    bl_label = "Use the recipe"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        it = _it(context)
        f = fields(context)
        try:
            if f.recipe == "UPEND":
                poses = MW.use_recipe(context.scene, it, "UPEND", main=f.main or None, tail=f.tail or None,
                                      lift_off=f.lift_off, move=f.move, set_down=f.set_down)
            else:
                poses = MW.use_recipe(context.scene, it, "TANDEM", lift_by=f.lift_by, dx=f.dx, dy=f.dy, turn=f.turn,
                                      set_down=f.set_down if f.set_down > 0 else None)
        except MM.LiftError as e:
            self.report({"ERROR"}, str(e))
            return {"CANCELLED"}
        last = next((p for p in reversed(poses) if p.matrix is not None), None)
        if last is not None:
            MW.ghost_to(context.scene, it, np.asarray(last.matrix if not callable(last.matrix) else last.matrix, float))
        return {"FINISHED"}


class FRESING_OT_multi_pose(bpy.types.Operator):
    """Add: keeps where the pose handle stands as the load's next pose. Go: puts the handle on this pose. Set: this
    pose becomes where the handle stands. Remove: takes the pose out"""

    bl_idname = "fresing.multi_pose"
    bl_label = "Pose"
    bl_options = {"REGISTER", "UNDO"}

    what: EnumProperty(items=[("ADD", "Add", ""), ("GO", "Go", ""), ("SET", "Set", ""), ("REMOVE", "Remove", "")])
    index: IntProperty(default=-1)

    def execute(self, context):
        sc, it = context.scene, _it(context)
        if self.what == "ADD":
            MW.add_pose(sc, it)
        elif self.what == "GO":
            MW.go_pose(sc, it, self.index)
        elif self.what == "SET":
            MW.set_pose(sc, it, self.index)
        else:
            d = MW.draft(it)
            ps = MW.draft_poses(it)
            del ps[self.index]
            d.update(recipe="HAND", poses=MM.plan_to_data(ps))
            MW.set_draft(it, d)
        return {"FINISHED"}


class FRESING_OT_multi_offer(bpy.types.Operator):
    """Puts the offered limit in (75 % of the chart per crane, 2° off plumb) with your name as who entered it; the app
    never decides a limit – change it to what your lift plan says"""

    bl_idname = "fresing.multi_offer"
    bl_label = "Enter the offered limits"
    bl_options = {"REGISTER", "UNDO"}

    by: StringProperty(name="Entered by", default="")

    def execute(self, context):
        it = _it(context)
        for r in it.cranes:
            if r.limit <= 0:
                r.limit, r.limit_by = OFFER_LIMIT, self.by or r.limit_by
        if it.plumb_limit <= 0:
            it.plumb_limit, it.plumb_by = OFFER_PLUMB, self.by or it.plumb_by
        return {"FINISHED"}


class FRESING_OT_multi_window_propose(bpy.types.Operator):
    """Works out each crane's lead motions and the lift's slider from the load's poses above"""

    bl_idname = "fresing.multi_window_propose"
    bl_label = "Propose"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        it = _it(context)
        try:
            pr = MW.propose(context.scene, it)
        except (MM.LiftError, ValueError) as e:
            _say(str(e))
            self.report({"ERROR"}, str(e))
            return {"CANCELLED"}
        _say((list(pr.problems) + list(pr.notes) + [""])[0])
        return {"FINISHED"}


class FRESING_OT_multi_go(bpy.types.Operator):
    """Puts the lift's slider at this moment"""

    bl_idname = "fresing.multi_go"
    bl_label = "Go"
    at: FloatProperty()

    def execute(self, context):
        it = _it(context)
        MW.set_now(context.scene, it, self.at)
        MW.redraw()
        return {"FINISHED"}


class FRESING_OT_multi_event_name(bpy.types.Operator):
    """Your name for this moment of the lift: the slider's stop and the plan sheet use it"""

    bl_idname = "fresing.multi_event_name"
    bl_label = "Rename"
    bl_options = {"REGISTER", "UNDO"}
    event: StringProperty(options={"HIDDEN"})
    name: StringProperty(name="Name")

    def invoke(self, context, event):
        it = _it(context)
        e = next((x for x in it.events if x.event == self.event), None)
        self.name = e.name if e is not None else ""
        return context.window_manager.invoke_props_dialog(self)

    def execute(self, context):
        it = _it(context)
        try:
            ML.rename_event(context.scene, it, self.event, self.name)
        except KeyError:
            return {"CANCELLED"}
        MW.redraw()
        return {"FINISHED"}


class FRESING_OT_multi_window_close(bpy.types.Operator):
    """Closes the Multi-crane lift window (the lift stays in the project)"""

    bl_idname = "fresing.multi_window_close"
    bl_label = "Close"

    def execute(self, context):
        MW.close()
        return {"FINISHED"}


# --------------------------------------------------------------------------------------------------------------------
# the page

class FRESING_PT_multi_page(bpy.types.Panel):
    """The Multi-crane lift window: the lift, hooks, the load's way, limits, Propose / Check, events"""
    bl_space_type = "VIEW_3D"
    bl_region_type = "TOOLS"
    bl_label = "Multi-crane lift"
    bl_options = {"HIDE_HEADER"}

    @classmethod
    def poll(cls, context):
        return MW.is_page(context)

    def draw(self, context):
        import time
        t0 = time.perf_counter()
        lay = self.layout
        sc = context.scene
        it = MW.the_lift(sc)
        if it is None:
            lay.label(text="No multi-crane lift yet", icon="INFO")
            lay.operator("fresing.multi_new", icon="ADD")
            return
        plan = lifting.plan(sc)
        lay.label(text=f"1  {it.name} · {it.load}", icon="CON_TRACKTO")
        box = lay.box().column()
        for r in it.cranes:
            box.label(text=r.crane, icon="OUTLINER_OB_ARMATURE")
        lay.label(text="2  Hooks: which crane holds which lift point", icon="EMPTY_SINGLE_ARROW")
        box = lay.box().column()
        for h in it.holds:
            row = box.row(align=True)
            row.label(text=h.point)
            row.prop_search(h, "crane", plan, "cranes", text="")
        box.operator("fresing.multi_holds_auto", icon="SNAP_ON")
        lay.label(text="3  The load's way", icon="CURVE_PATH")
        box = lay.box().column()
        f = fields(context)
        box.row().prop(f, "recipe", expand=False)
        if f.recipe == "UPEND":
            box.prop_search(f, "main", plan, "cranes")
            box.prop_search(f, "tail", plan, "cranes")
            row = box.row(align=True)
            row.prop(f, "lift_off")
            row.prop(f, "move")
            box.prop(f, "set_down")
        elif f.recipe == "TANDEM":
            row = box.row(align=True)
            row.prop(f, "lift_by")
            row.prop(f, "turn")
            row = box.row(align=True)
            row.prop(f, "dx")
            row.prop(f, "dy")
            box.prop(f, "set_down")
        if f.recipe != "HAND":
            box.operator("fresing.multi_recipe", icon="IMPORT")
        for i, p in MW.shown_poses(it):
            row = box.row(align=True)
            row.label(text=p.name)
            row.label(text=MW.pose_words(p))
            o = row.operator("fresing.multi_pose", text="", icon="RESTRICT_SELECT_OFF")
            o.what, o.index = "GO", i
            o = row.operator("fresing.multi_pose", text="", icon="FILE_REFRESH")
            o.what, o.index = "SET", i
            o = row.operator("fresing.multi_pose", text="", icon="X")
            o.what, o.index = "REMOVE", i
        o = box.operator("fresing.multi_pose", text="Add pose: where the handle stands", icon="ADD")
        o.what = "ADD"
        lay.label(text="4  Limits (entered by you, never by the app)", icon="CHECKMARK")
        box = lay.box().column()
        for r in it.cranes:
            row = box.row(align=True)
            row.label(text=r.crane)
            row.prop(r, "limit", text="Tandem %")
            row.prop(r, "limit_by", text="")
        row = box.row(align=True)
        row.prop(it, "plumb_limit")
        row.prop(it, "plumb_by", text="")
        row = box.row(align=True)
        row.prop(it, "apart_m")
        row.prop(it, "apart_by", text="")
        box.operator("fresing.multi_offer", icon="PASTEDOWN")
        lay.separator()
        row = lay.row(align=True)
        row.scale_y = 1.4
        row.operator("fresing.multi_window_propose", icon="PLAY")
        row.operator("fresing.multi_check", icon="VIEWZOOM").lift = it.name
        lay.label(text="5  Events", icon="MARKER_HLT")
        box = lay.box().column()
        for at, name in MW.events_of(it):
            row = box.row(align=True)
            row.operator("fresing.multi_go", text=f"{at:.0f} %").at = at
            row.label(text=name)
            ev = next((e for e in it.events if e.name == name), None)
            if ev is not None:
                o = row.operator("fresing.multi_event_name", text="", icon="GREASEPENCIL")
                o.event = ev.event
        if not it.events:
            box.label(text="Press Check to find them")
        if MW.W["said"]:
            lay.label(text=MW.W["said"], icon="INFO")
        lay.operator("fresing.multi_window_close", icon="X")
        MW.W.setdefault("page_ms", []).append((time.perf_counter() - t0) * 1000.0)
        del MW.W["page_ms"][:-50]


CLASSES = (FRMultiWindowFields, FRESING_OT_multi_window, FRESING_OT_multi_new, FRESING_OT_multi_holds_auto,
           FRESING_OT_multi_recipe, FRESING_OT_multi_pose, FRESING_OT_multi_offer, FRESING_OT_multi_window_propose,
           FRESING_OT_multi_go, FRESING_OT_multi_event_name, FRESING_OT_multi_window_close, FRESING_PT_multi_page)
