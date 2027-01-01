"""Buttons of 4 Motion > Drive along a path > Ready manoeuvre… (task 0843c). The work is ``manoeuvres.py``'s and ``vessel_tow.py``'s."""

from __future__ import annotations

import math

import bpy
import numpy as np
from bpy.props import EnumProperty, FloatProperty, FloatVectorProperty, StringProperty

from . import drive as DR
from . import drive_sea as SEA
from . import drive_view as V
from . import hover
from . import manoeuvres as MV
from . import vessel_tow
from .ops_drive import _poll, thing_from_selection

WHAT = [("SIDE", "Come alongside…", "Click a quay, or another vessel's side: she comes up to it, lies along it without touching anything and "
                                    "waits there. The place you click is where her middle lies", 0),
        ("BOW", "Push on…", "Click a turbine's foot or a quay: she puts her bow against it and pushes on, as a crew boat does while people step "
                            "over. Her bow then stays at one height until the waves lift it by more than about 0.75 m", 1),
        ("TOW", "Tow…", "Click a barge (any imported model): she takes it in tow on a line, and it follows her in the film", 2)]
ASK = {"SIDE": "Click the quay, or the side, she comes alongside", "BOW": "Click what she pushes on, just above the water",
       "TOW": "Click the barge she tows"}


def ship_from(context) -> tuple:
    """(object, why not): the vessel a ready manoeuvre is for – the selected one, else the one whose drive is picked."""
    scene = context.scene
    if not SEA.at_sea(scene):
        return None, SEA.NO_SEA
    ob, why = thing_from_selection(context)
    item = DR.active(scene)
    hers = DR.thing_of(scene, item) if item is not None and SEA.ship_of(scene, item) is not None else None
    if ob is not None and (SEA.vessel_of(scene, ob) is not None or hers is None):
        return ob, ""
    return (hers, "") if hers is not None else (None, why or "Select the vessel first")


class _Ready:
    why = ""                                                                # why it could not be done, in words
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        if not _poll(cls, context):
            return False
        if not SEA.at_sea(context.scene):
            cls.poll_message_set(SEA.NO_SEA)
            return False
        return True

    def _done(self, context, make) -> set:
        """``make(scene, ob)`` gives her drive's row."""
        scene = context.scene
        ob, why = ship_from(context)
        if ob is None:
            self.why = why
            self.report({"WARNING"}, why)
            return {"CANCELLED"}
        self.why, ships = "", len(scene.fresing.vessel.ships)
        try:
            item = make(scene, ob)
            text = f"{item.name}: {DR.summary(scene, item)}"
            notes = [n for n in DR.track_of(scene, item).notes if "she" in n]
            way = MV.in_the_way(scene, item)
        except (ValueError, RuntimeError) as exc:
            self.why = str(exc)
            self.report({"WARNING"}, self.why)
            return {"FINISHED"} if len(scene.fresing.vessel.ships) != ships else {"CANCELLED"}       # (she became a vessel: an undo step)
        from . import panels
        panels.open_to("FRESING_PT_drive")
        if way:
            self.report({"WARNING"}, f"{text}. Her line runs through {', '.join(way[:3])}: drag its points round it")
        else:
            self.report({"INFO"}, text + (f". {notes[-1]}" if notes else ""))
        V.redraw()
        return {"FINISHED"}


class _Ask:
    """What the view says while it waits for the click."""
    line = None

    def __init__(self, text: str):
        self.text = text

    def words(self) -> list:
        return [self.text, "Esc stops"]


class FRESING_OT_vessel_click(_Ready, bpy.types.Operator):
    """A ready manoeuvre with one click in the view. It is added to the end of her path, as points and dots you can change like any other"""

    bl_idname = "fresing.vessel_click"
    bl_label = "Ready manoeuvre"

    what: EnumProperty(name="What", items=WHAT, options={"SKIP_SAVE", "HIDDEN"}, description="What she does")
    seconds: FloatProperty(name="Stays there (s)", default=30.0, min=0.0, soft_max=600.0, step=100, precision=1,
                           description="How long she lies there or pushes on, in seconds")
    line: FloatProperty(name="Tow line (m)", default=0.0, min=0.0, soft_max=500.0, step=500, precision=1,
                        description="How long the tow line is. 0: as far as the barge lies behind her now")
    at: FloatVectorProperty(options={"HIDDEN", "SKIP_SAVE"}, description="Where was clicked")
    normal: FloatVectorProperty(options={"HIDDEN", "SKIP_SAVE"}, description="The way the clicked face looks")
    other: StringProperty(options={"HIDDEN", "SKIP_SAVE"}, description="What was clicked")

    @classmethod
    def description(cls, context, properties):
        return next(i[2] for i in WHAT if i[0] == properties.what)

    def draw(self, context):
        col = self.layout.column()
        col.prop(self, "line" if self.what == "TOW" else "seconds")

    def execute(self, context):
        other = context.scene.objects.get(self.other)
        if other is None:
            self.report({"WARNING"}, "Click in the view what she is to go to")
            return {"CANCELLED"}
        if self.what == "TOW":
            return self._done(context, lambda s, ob: MV.tow(s, ob, other, self.line))
        fn = MV.alongside if self.what == "SIDE" else MV.push_on
        return self._done(context, lambda s, ob: fn(s, ob, np.array(self.at), np.array(self.normal), self.seconds))

    def invoke(self, context, event):
        if V.STATE["tool"] is not None or V.STATE["hold"] is not None:
            return {"CANCELLED"}
        ob, why = ship_from(context)
        if ob is None:
            self.report({"WARNING"}, why)
            return {"CANCELLED"}
        win, area, region = V.view(context)
        if area is None or region is None:
            self.report({"WARNING"}, "Open a 3D view first")
            return {"CANCELLED"}
        if context.area != area or context.region != region:                # pressed in a panel: it runs in the view
            with context.temp_override(window=win, area=area, region=region):
                r = bpy.ops.fresing.vessel_click("INVOKE_DEFAULT", True, what=self.what)
            return {"FINISHED"} if "FINISHED" in r else {"CANCELLED"}
        self.ship, self.area, self.region = ob.name, area, region
        self.tool = _Ask(ASK[self.what])
        V._forget()
        V.STATE["tool"] = self.tool
        hover.watch(self)
        context.workspace.status_text_set(ASK[self.what] + " · Esc stops")
        context.window_manager.modal_handler_add(self)
        V.redraw()
        return {"RUNNING_MODAL"}

    def _end(self, context, how):
        if V.STATE["tool"] is self.tool:
            V.STATE["tool"] = None
        V.say("")
        try:
            context.workspace.status_text_set(None)
        except (AttributeError, ReferenceError):
            pass
        V.redraw()
        return how

    def cancel(self, context):
        self._end(context, None)

    def modal(self, context, event):
        asked = hover.undo_asked(self, event)
        if asked:
            return self._end(context, hover.passed(asked))
        if V.STATE["tool"] is not self.tool:
            return self._end(context, {"CANCELLED"})
        t = event.type
        if event.value == "PRESS" and t in {"ESC", "RIGHTMOUSE"}:
            return self._end(context, {"CANCELLED"})
        m = (event.mouse_x - self.region.x, event.mouse_y - self.region.y)
        if t == "MOUSEMOVE":
            V.STATE["mouse"] = m
            V.redraw()
            return {"PASS_THROUGH"}
        if t == "LEFTMOUSE" and event.value == "PRESS":
            if not (0 <= m[0] < self.region.width and 0 <= m[1] < self.region.height):
                return {"PASS_THROUGH"}
            return self._click(context, m)
        if t in {"MIDDLEMOUSE", "WHEELUPMOUSE", "WHEELDOWNMOUSE", "TRACKPADPAN", "TRACKPADZOOM"} or t.startswith(("NDOF", "TIMER")):
            return {"PASS_THROUGH"}
        return {"RUNNING_MODAL"}

    def _click(self, context, m) -> set:
        from bpy_extras import view3d_utils
        scene, rv3d = context.scene, V.rv3d_of(self.area)
        ob = scene.objects.get(self.ship)
        if ob is None:
            return self._end(context, {"CANCELLED"})
        got = MV.hit(scene, ob, view3d_utils.region_2d_to_origin_3d(self.region, rv3d, m), view3d_utils.region_2d_to_vector_3d(self.region, rv3d, m))
        if got is None:
            V.say("Nothing stands there: " + ASK[self.what][0].lower() + ASK[self.what][1:], bad=True)
            V.redraw()
            return {"RUNNING_MODAL"}
        self.at, self.normal, self.other = got[0], got[1], got[2].name
        how = self.execute(context)
        if self.why:                                                        # it says why, and waits for a better place
            if "FINISHED" in how:
                bpy.ops.ed.undo_push(message="Kind of vehicle")
            V.say(self.why, bad=True)
            V.redraw()
            return {"RUNNING_MODAL"}
        return self._end(context, how)


class FRESING_OT_vessel_turn(_Ready, bpy.types.Operator):
    """She turns on the spot, with her thrusters. Drag the dot at her bow afterwards, or turn the wheel over it"""

    bl_idname = "fresing.vessel_turn"
    bl_label = "Turn on the spot"

    degrees: FloatProperty(name="Turns (°)", default=90.0, soft_min=-360.0, soft_max=360.0, step=500, precision=0,
                           description="How far she turns: more than 0 is to port (left), less than 0 to starboard (right)")

    def execute(self, context):
        return self._done(context, lambda s, ob: MV.turn(s, ob, math.radians(self.degrees)))


class FRESING_OT_vessel_hold(_Ready, bpy.types.Operator):
    """She holds her place with her thrusters, whatever current and wind do. Alongside or pushing on, she stays there so much longer"""

    bl_idname = "fresing.vessel_hold"
    bl_label = "Hold place"

    seconds: FloatProperty(name="For (s)", default=30.0, min=0.1, soft_max=600.0, step=100, precision=1,
                           description="How long she stays where she is, in seconds")

    def execute(self, context):
        return self._done(context, lambda s, ob: MV.hold(s, ob, self.seconds))


class FRESING_OT_vessel_tow_line(bpy.types.Operator):
    """How long the tow line is"""

    bl_idname = "fresing.vessel_tow_line"
    bl_label = "Tow line"
    fr_form = "popup"  # One length for the active tow, like the length of a selected sling.
    bl_options = {"REGISTER", "UNDO"}

    line: FloatProperty(name="Tow line (m)", default=50.0, min=2.0, soft_max=500.0, step=500, precision=1,
                        description="How long the tow line is. When the barge lies further off at the start, it is that long")

    @classmethod
    def poll(cls, context):
        return _poll(cls, context, need=True) and vessel_tow.of(DR.active(context.scene)) is not None

    def invoke(self, context, event):
        self.line = vessel_tow.of(DR.active(context.scene))[1]
        return context.window_manager.invoke_props_dialog(self, width=260)

    def execute(self, context):
        vessel_tow.set_line(context.scene, DR.active(context.scene), self.line)
        V.redraw()
        return {"FINISHED"}


class FRESING_OT_vessel_let_go(bpy.types.Operator):
    """Ends the tow: the barge stays where she lies, the tug keeps her path"""

    bl_idname = "fresing.vessel_let_go"
    bl_label = "Let the tow go"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return _poll(cls, context, need=True) and vessel_tow.of(DR.active(context.scene)) is not None

    def execute(self, context):
        vessel_tow.let_go(context.scene, DR.active(context.scene))
        V.redraw()
        return {"FINISHED"}


class FRESING_MT_vessel_ready(bpy.types.Menu):
    """What vessels often do, ready made: each is added to the end of her path, as points and dots you can change"""

    bl_label = "Ready manoeuvre"

    def draw(self, context):
        lay = self.layout
        lay.operator_context = "INVOKE_DEFAULT"
        for what, icon in (("SIDE", "SNAP_EDGE"), ("BOW", "SNAP_FACE")):
            lay.operator("fresing.vessel_click", text=next(i[1] for i in WHAT if i[0] == what), icon=icon).what = what
        lay.operator("fresing.vessel_turn", icon="LOOP_FORWARDS")
        lay.operator("fresing.vessel_click", text="Tow…", icon="LINKED").what = "TOW"
        lay.operator("fresing.vessel_hold", icon="PAUSE")


def draw_menu(layout, context) -> None:
    """The row in Drive along a path: always there, grey away from the sea."""
    row = layout.row()
    row.enabled = SEA.at_sea(context.scene)
    row.menu("FRESING_MT_vessel_ready", text="Ready manoeuvre…", icon="MOD_OCEAN")


def draw_tow(layout, scene, item) -> None:
    """What she tows, when she tows."""
    t = vessel_tow.of(item)
    if t is None:
        return
    from . import vessel_sail as VS
    sh = VS.ship(scene, t[0])
    row = layout.row(align=True)
    row.label(text=f"Tows '{sh.name}'" if sh is not None else "What she towed is gone", icon="LINKED" if sh is not None else "ERROR")
    row.operator("fresing.vessel_tow_line", text=f"{t[1]:.0f} m")
    row.operator("fresing.vessel_let_go", text="", icon="X")


CLASSES = (FRESING_OT_vessel_click, FRESING_OT_vessel_turn, FRESING_OT_vessel_hold, FRESING_OT_vessel_tow_line, FRESING_OT_vessel_let_go,
           FRESING_MT_vessel_ready)
