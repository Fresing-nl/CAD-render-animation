"""**What fits here** (task 0629f): the shapes of interchange that can stand at a place, smallest first, with their length, width,
height and metres of bridge – for a place clicked in the view (``place``) or where the picked interchange stands. A click on
one makes it. The numbers: ``core/road_interchange.fits`` / ``fits_instead``."""

from __future__ import annotations

import re

import bpy
from bpy.props import BoolProperty, FloatProperty, StringProperty

from ..core import road_interchange as I
from ..core import terrain as T
from . import maker_window
from . import ops_maker_roads as OR
from . import ops_maker_water as OW

FITS: dict = {"rows": [], "at": None, "turn": 0.0, "iid": "", "forms": 0}       # what the open menu shows


def whole(metres: float) -> str:
    """A length in the user's unit without decimals: it is a rough size."""
    return re.sub(r"(?<=\d)[.,]\d+(?=\s*\D*$)", "", OR._show(metres))


def row_words(d: dict) -> str:
    """"Diamond · 1590 m x 730 m · 6.97 m high · 52 m of bridge"."""
    words = f"{I.SHAPES[d['form']]} · {whole(round(d['long'], -1))} x {whole(round(d['wide'], -1))}"
    return words + (f" · {OR._show(d['height'])} high" if d["height"] > 0.5 else "") + \
        (f" · {whole(round(float(d['bridge'])))} of bridge" if d["bridge"] > 0.5 else "")


def look(scene, xy=None) -> list:
    """The rows for a place (its own middle and direction found as the tool finds them), or for the picked interchange."""
    t = OR.terrain(scene)
    if xy is None:
        iv = OR.picked_interchange(scene)
        FITS.update(rows=I.fits_instead(t, iv), at=None, iid=iv.id)
    else:
        at, along, _name = OR.snap_middle(scene, xy, "diamond")
        cid = OR.MR.country(scene)
        FITS.update(at=at, turn=along or 0.0, iid="",
                    rows=I.fits(t, at, turn=along or 0.0, country=cid, drive=OR.RL.COUNTRIES[cid].drive if cid else "right"))
    return FITS["rows"]


class FRESING_MT_interchange_fits(bpy.types.Menu):
    """The interchanges that can stand here, smallest first"""

    bl_idname = "FRESING_MT_interchange_fits"
    bl_label = "What fits here"

    def draw(self, context):
        col = self.layout
        good = [d for d in FITS["rows"] if d["why"] is None]
        for d in good:
            op = col.operator("fresing.interchange_put", text=row_words(d), icon=OR.FORM_ICONS[d["form"]])
            op.form, op.iid = d["form"], FITS["iid"]
            if FITS["at"] is not None:
                op.x, op.y, op.turn = *FITS["at"], FITS["turn"]
        bad = [d for d in FITS["rows"] if d["why"] is not None]
        if not good:
            col.label(text="No interchange fits here", icon="ERROR")
        if bad:
            col.separator()
            col.label(text="These do not fit – the reason is in the tooltip")
            for d in bad:
                row = col.row()
                op = row.operator("fresing.interchange_put", text=I.SHAPES[d["form"]], icon="X")
                op.form, op.iid, op.why = d["form"], FITS["iid"], d["why"]


class FRESING_OT_interchange_put(bpy.types.Operator):
    """Makes this interchange here"""

    bl_idname = "fresing.interchange_put"
    bl_label = "Make this interchange"
    bl_options = {"REGISTER", "UNDO", "INTERNAL"}

    form: StringProperty(name="Shape", options={"SKIP_SAVE", "HIDDEN"}, description="How the roads meet")
    iid: StringProperty(name="Instead of", options={"SKIP_SAVE", "HIDDEN"}, description="The interchange that gets this shape")
    why: StringProperty(name="Why not", options={"SKIP_SAVE", "HIDDEN"}, description="Why it does not fit")
    x: FloatProperty(name="X", options={"SKIP_SAVE", "HIDDEN"}, description="Its middle")
    y: FloatProperty(name="Y", options={"SKIP_SAVE", "HIDDEN"}, description="Its middle")
    turn: FloatProperty(name="Direction", options={"SKIP_SAVE", "HIDDEN"}, description="The motorway's direction in degrees")

    @classmethod
    def poll(cls, context):
        return context.scene is not None and OR.terrain(context.scene) is not None

    @classmethod
    def description(cls, context, properties):
        if properties.why:
            return f"It does not fit: {properties.why}"
        return f"{OR.FORM_TIPS.get(properties.form, 'An interchange')}. A click makes it here; Ctrl+Z takes it away again"

    def execute(self, context):
        scene = context.scene
        if self.why or self.form not in I.SHAPES:
            OR.say(self.why or "Pick a shape", bad=True)
            maker_window.redraw()
            return {"CANCELLED"}
        try:
            if self.iid:
                did = OR.change_interchange(scene, self.iid, form=self.form)
                iv = OR.interchange(scene, self.iid)
            else:
                iid, did = OR.place_interchange(scene, self.form, (self.x, self.y), self.turn)
                iv = OR.interchange(scene, iid)
        except T.TerrainError as exc:
            return OR._refuse(self, exc)
        words = OR.problems(scene, iv)
        OR.say(f"Made: {OR.label(iv)}" + (f". {did}" if did else "") + (f" – {words[0]}" if words else ""), bad=bool(words))
        maker_window.redraw()
        return {"FINISHED"}


class FRESING_OT_interchange_fits(OW._WaterTool, bpy.types.Operator):
    """Lists the interchanges that fit, smallest first"""

    bl_idname = "fresing.interchange_fits"
    bl_label = "What fits here"
    bl_options = set()                   # (it changes nothing: the shape picked in its list does)

    place: BoolProperty(name="Click a place", default=True, options={"SKIP_SAVE", "HIDDEN"},
                        description="Ask for a place in the view; else the picked interchange's own")

    @classmethod
    def description(cls, context, properties):
        what = "Click a place in the window's view – on a motorway, or where two roads cross. A list opens" if properties.place else \
            "Opens a list"
        return (f"{what} with the shapes that can stand there, smallest first, with their size, height and metres of bridge. "
                "A click on one makes it")

    @classmethod
    def poll(cls, context):
        return context.scene is not None and OR.terrain(context.scene) is not None

    def words(self) -> str:
        return "What fits here · click a place – on a motorway, or where two roads cross · Esc stops"

    def invoke(self, context, event):
        if not self.place:
            if OR.picked_interchange(context.scene) is None:
                return {"CANCELLED"}
            look(context.scene)
            bpy.ops.wm.call_menu(name="FRESING_MT_interchange_fits")
            return {"FINISHED"}
        OW._TOOL["kind"] = "INTERCHANGE"
        OR.say("")
        OR.no_light()
        return self.begin(context, self.words())

    def modal(self, context, event):
        scene = context.scene
        if self.gone() or self._end_asked or OR.terrain(scene) is None:
            return self.finish()
        if event.type in OW.NAVIGATE or event.type.startswith("NDOF") or OW._undo_key(event):
            return {"PASS_THROUGH"}
        if event.type in {"ESC", "RIGHTMOUSE"} and event.value == "PRESS":
            return self.finish()
        if event.type != "LEFTMOUSE":
            return {"RUNNING_MODAL"}
        g = self.ground(event)
        if g is None:
            return {"PASS_THROUGH"}
        if event.value == "PRESS":                      # (the list opens when the button comes up: else letting go picks its first row)
            self.pressed = True
        if event.value != "RELEASE" or not getattr(self, "pressed", False):
            return {"RUNNING_MODAL"}
        try:
            look(scene, (g[0], g[1]))
        except T.TerrainError as exc:
            OR.say(str(exc), bad=True)
            return {"RUNNING_MODAL"}
        self.finish()
        self.show()
        return {"FINISHED"}

    @staticmethod
    def show() -> None:
        bpy.ops.wm.call_menu(name="FRESING_MT_interchange_fits")


CLASSES = (FRESING_MT_interchange_fits, FRESING_OT_interchange_put, FRESING_OT_interchange_fits)
