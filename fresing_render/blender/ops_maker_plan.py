"""The Plan step's buttons (task 0619): Load plan…, Set the scale (two clicks + a typed distance), Move, Turn, Make it
smaller, Remove.

**Set the scale** is two operators: ``fresing.plan_scale_clicks`` (a modal in the Surroundings maker's view: two
clicks, snapped to the plan's lines – a DXF's, a PDF page's –, Esc stops) hands the two floor points to
``fresing.plan_scale`` – a function window (``form_window``, task 0282) with the measured distance filled in: type the
real one, Set the scale. Its execute is the one undo step.

**Move / Turn** drag the plan in the view: the empty moves while the mouse moves (nothing is stored, nothing else is
updated – fast on a big model); a click puts it down (one undo step), Esc or a right click puts it back. Ctrl+Z is
swallowed while a click tool runs (CLAUDE.md section 8, task 0565). The wheel and the middle mouse button still move
the view.
"""

from __future__ import annotations

import math

import bpy
from bpy.props import BoolProperty, FloatVectorProperty, StringProperty

from ..core import plan as P
from ..core import units
from . import maker_plan, maker_window

NAVIGATE = {"MIDDLEMOUSE", "WHEELUPMOUSE", "WHEELDOWNMOUSE", "WHEELINMOUSE", "WHEELOUTMOUSE", "TRACKPADPAN",
            "TRACKPADZOOM", "MOUSEROTATE", "MOUSESMARTZOOM"}
SNAP_PX = 12                     # a plan line's end / middle / the line itself this near the mouse catches it
GLOB = "*.png;*.jpg;*.jpeg;*.tif;*.tiff;*.bmp;*.webp;*.pdf;*.dxf;*.dwg"


def _report_error(op, exc) -> set:
    op.report({"ERROR"}, " ".join(str(exc).split()) or type(exc).__name__)
    return {"CANCELLED"}


def start_path(scene) -> str:
    """Where Load plan…'s file browser opens (task 0701, 0665 row 22 – it opened with the project's own name as the
    file to load): the folder of the plan loaded last, else the project's folder, else the home folder – always a
    folder with an empty file name."""
    import os
    p = maker_plan.state(scene) if scene is not None else None
    for folder in (os.path.dirname(p.source_path) if p is not None and p.source_path else "",
                   os.path.dirname(bpy.data.filepath) if bpy.data.filepath else "",
                   os.path.expanduser("~")):
        if folder and os.path.isdir(folder):
            return os.path.join(folder, "")
    return ""


class FRESING_OT_plan_load(bpy.types.Operator):
    """Loads the floor plan of your workshop: a picture (a photo or a scan), a PDF page or a DXF from your CAD
    program. It lies on the floor under the machine, 2 mm up; then set its scale with two clicks. The plan is kept
    inside the project, so it opens on any PC"""

    bl_idname = "fresing.plan_load"
    bl_label = "Load plan…"
    bl_options = {"REGISTER", "UNDO"}

    filepath: StringProperty(subtype="FILE_PATH", options={"SKIP_SAVE"})
    filter_glob: StringProperty(default=GLOB, options={"HIDDEN", "SKIP_SAVE"})

    def invoke(self, context, event):
        self.filepath = start_path(context.scene)          # task 0701: a folder, no file name filled in
        context.window_manager.fileselect_add(self)
        return {"RUNNING_MODAL"}

    def execute(self, context):
        from ..core import dxf_read
        path = bpy.path.abspath(self.filepath)
        try:
            text = maker_plan.load(context.scene, path)
        except (P.PlanError, dxf_read.DxfError, OSError, RuntimeError) as exc:
            return _report_error(self, exc)
        p = maker_plan.state(context.scene)
        more = " – a DXF is to scale already" if p.kind == "DXF" else " – now Set the scale: click two points"
        self.report({"INFO"}, text + more)
        if maker_window.window() is not None:
            maker_window.frame()
        maker_window.redraw()
        return {"FINISHED"}


class FRESING_OT_plan_remove(bpy.types.Operator):
    """Takes the floor plan away: its picture on the floor and its copy inside the project. Ctrl+Z brings it back"""

    bl_idname = "fresing.plan_remove"
    bl_label = "Remove"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return context.scene is not None and maker_plan.has_plan(context.scene)

    def execute(self, context):
        maker_plan.remove(context.scene)
        maker_window.redraw()
        self.report({"INFO"}, "The floor plan was removed")
        return {"FINISHED"}


class FRESING_OT_plan_smaller(bpy.types.Operator):
    """Makes the plan's photo 4096 pixels on its long side, so the project stays lighter. It keeps its size on the
    floor; a plan's lines stay sharp enough to draw walls over"""

    bl_idname = "fresing.plan_smaller"
    bl_label = "Make it smaller (4096 px)"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        text = maker_plan.make_smaller(context.scene)
        if not text:
            return {"CANCELLED"}
        self.report({"INFO"}, text)
        maker_window.redraw()
        return {"FINISHED"}


# --------------------------------------------------------------------------------------------------------------------
# the mouse on the floor

def floor_at(context, event, area, level: float | None = None):
    """(floor point x, y, px → m) under the mouse in the maker's view, or None outside it. Task 0834c: the floor of the
    building under the mouse, also when it is not at 0 (else z = 0); ``level`` = the plane at this height only (a drag
    that began on that floor, the plan's own)."""
    from bpy_extras.view3d_utils import region_2d_to_origin_3d, region_2d_to_vector_3d
    region = maker_window.view_region(area)
    if region is None:
        return None
    tools = next((r for r in area.regions if r.type == "TOOLS"), None)
    x, y = event.mouse_x - region.x, event.mouse_y - region.y
    if not (0 <= x < region.width and 0 <= y < region.height):
        return None
    if tools is not None and tools.width > 1 and tools.x <= event.mouse_x < tools.x + tools.width \
            and tools.y <= event.mouse_y < tools.y + tools.height:
        return None                                       # over the page (a view with its regions overlapping)
    rv = area.spaces.active.region_3d

    from . import machine_floor

    def hit(px, py, on):
        o = region_2d_to_origin_3d(region, rv, (px, py))
        d = region_2d_to_vector_3d(region, rv, (px, py))
        return machine_floor.on_ray(context.scene, o, d, on, P.LIFT)

    a = hit(x, y, level)
    b = hit(x + 1, y, a[2]) if a is not None else None       # (the next pixel on the same floor)
    if a is None or b is None:
        return None
    return a[0], a[1], math.hypot(b[0] - a[0], b[1] - a[1])


class _ViewTool:
    """A click tool in the Surroundings maker's view (the base of Set the scale, Move and Turn)."""

    def start(self, context) -> set:
        win = maker_window.window_of(context)
        area = maker_window.area_of(win)
        if area is None:
            self.report({"INFO"}, "Open the Surroundings maker first (Fresing > Surroundings maker…)")
            return {"CANCELLED"}
        if not maker_plan.has_plan(context.scene):
            self.report({"INFO"}, "Load a plan first")
            return {"CANCELLED"}
        self._area = area
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def floor(self, context, event):
        try:
            return floor_at(context, event, self._area, self.level(context.scene))
        except ReferenceError:
            return None

    def level(self, scene) -> float | None:
        """The one floor the clicks land on (task 0834c): the plan's; None = the floor under the mouse."""
        return maker_plan.floor(scene)

    def passes(self, event) -> bool:
        return event.type in NAVIGATE or event.type.startswith("NDOF")

    def stops(self, event) -> bool:
        return event.type in {"ESC", "RIGHTMOUSE"} and event.value == "PRESS"


class FRESING_OT_plan_scale_clicks(_ViewTool, bpy.types.Operator):
    """Sets the plan's scale: click two points in the view whose real distance you know – the ends of a wall, of a
    dimension line, or a known door width – then type that distance. Points catch on the plan's lines (a DXF's,
    a PDF's). Esc stops"""

    bl_idname = "fresing.plan_scale_clicks"
    bl_label = "Set the scale"
    bl_options = set()

    def invoke(self, context, event):
        self._a = None
        self._b = None
        maker_window.say("Click the first end of a distance you know (a wall, a dimension line) · Esc stops")
        return self.start(context)

    def modal(self, context, event):
        if self.passes(event):
            return {"PASS_THROUGH"}
        if self.stops(event):
            maker_window.done()
            return {"CANCELLED"}
        if event.type not in {"MOUSEMOVE", "LEFTMOUSE"}:
            return {"RUNNING_MODAL"}                            # (Ctrl+Z too: nothing has changed yet)
        f = self.floor(context, event)
        if f is None:
            if event.type == "LEFTMOUSE" and event.value == "PRESS":
                maker_window.say("Click in the view on the right, on the plan · Esc stops", self._a, None,
                                 bad=True)
            return {"RUNNING_MODAL"}
        kind, q = maker_plan.snap(context.scene, f[:2], SNAP_PX * f[2])
        words = {"end": "end of a line", "middle": "middle of a line", "on line": "on a line"}.get(kind, "")
        label = units.show(math.dist(self._a, q), "distance") if self._a is not None else ""
        if event.type == "LEFTMOUSE" and event.value == "PRESS":
            if self._a is None:
                self._a = q
                maker_window.say("Click the other end · Esc stops", self._a, q, words, "")
                return {"RUNNING_MODAL"}
            if math.dist(self._a, q) < 1e-6:
                maker_window.say("Click a second point away from the first · Esc stops", self._a, q, bad=True)
                return {"RUNNING_MODAL"}
            maker_window.done()
            bpy.ops.fresing.plan_scale("INVOKE_DEFAULT", a=self._a, b=q)
            return {"FINISHED"}
        text = ("Click the other end · Esc stops" if self._a is not None else
                "Click the first end of a distance you know (a wall, a dimension line) · Esc stops")
        maker_window.say(text, self._a, q, words if kind != "none" else "none", label)
        return {"RUNNING_MODAL"}


class FRESING_OT_plan_scale(bpy.types.Operator):
    """Scales the plan so the two points you clicked lie the distance you type apart. The first point stays where
    it is; a line clicked within 10° of X or Y is turned onto it"""

    bl_idname = "fresing.plan_scale"
    bl_label = "Set the scale"
    fr_form = "window"                            # task 0619: the typed distance in a function window
    bl_options = {"REGISTER", "UNDO"}

    a: FloatVectorProperty(size=2, options={"HIDDEN", "SKIP_SAVE"})
    b: FloatVectorProperty(size=2, options={"HIDDEN", "SKIP_SAVE"})
    distance: StringProperty(
        name="Real distance", options={"SKIP_SAVE"},
        description="The real distance between the two points you clicked, e.g. 40.3 m, 12500 mm or 132 ft")
    straighten: BoolProperty(
        name="Straighten it", default=True, options={"SKIP_SAVE"},
        description="When the line you clicked lies within 10° of the floor's X or Y, the plan is turned so it lies "
                    "exactly along it – walls drawn over it come out square")

    def _measured(self) -> float:
        return math.dist(tuple(self.a), tuple(self.b))

    def invoke(self, context, event):
        if not maker_plan.has_plan(context.scene):
            self.report({"INFO"}, "Load a plan first")
            return {"CANCELLED"}
        if not self.distance:
            self.distance = units.show(self._measured(), "distance")
        from . import form_window
        return form_window.open(self, context, width=440, height=230, title="Set the scale", confirm="Set the scale",
                                icon="DRIVER_DISTANCE")

    def draw(self, context):
        lay = self.layout
        p = maker_plan.state(context.scene)
        col = lay.column(align=True)
        col.label(text=f"The two points lie {units.show(self._measured(), 'distance')} apart on the plan now.")
        if p.kind == "DXF":
            col.label(text="A DXF is to scale already: the real distance should be the same.")
        lay.prop(self, "distance")
        lay.prop(self, "straighten")
        hint = lay.column(align=True)
        hint.active = False
        hint.label(text="Type it as on the drawing: 40.3 m, 12500 mm, 132 ft.")

    def execute(self, context):
        try:
            metres = units.read(self.distance, "distance")
        except (units.ReadError, ValueError) as exc:
            return _report_error(self, exc)
        try:
            r = maker_plan.set_scale(context.scene, tuple(self.a), tuple(self.b), metres, self.straighten)
        except P.PlanError as exc:
            return _report_error(self, exc)
        long = units.show(maker_plan.long_side_m(context.scene), "distance")
        turned = f", turned {r.turned_deg:+.1f}° to lie square" if abs(r.turned_deg) > 0.01 else ""
        self.report({"INFO"}, f"Scale set: the plan is {long} on its long side{turned}")
        if maker_window.window() is not None:
            maker_window.frame()
        maker_window.redraw()
        return {"FINISHED"}


class _Drag(_ViewTool):
    WORDS = ""

    def invoke(self, context, event):
        self._was = maker_plan.placement(context.scene)
        self._from = None
        self._now = self._was
        maker_window.say(self.WORDS)
        return self.start(context)

    def put_back(self, context):
        maker_plan.apply_place(context.scene)
        maker_window.done()

    def modal(self, context, event):
        if self.passes(event):
            return {"PASS_THROUGH"}
        if self.stops(event):
            self.put_back(context)
            return {"CANCELLED"}
        if event.type not in {"MOUSEMOVE", "LEFTMOUSE"}:
            return {"RUNNING_MODAL"}
        f = self.floor(context, event)
        if f is None:
            return {"RUNNING_MODAL"}
        if self._from is None:
            self._from = f[:2]
        self._now, label = self.moved(context, event, self._from, f[:2])
        maker_plan.apply_place(context.scene, self._now)
        if event.type == "LEFTMOUSE" and event.value == "PRESS":
            maker_plan._store_place(context.scene, self._now)
            maker_plan.apply_place(context.scene)
            maker_window.done()
            return {"FINISHED"}
        maker_window.say(self.WORDS, None, f[:2], "", label)
        return {"RUNNING_MODAL"}


class FRESING_OT_plan_move(_Drag, bpy.types.Operator):
    """Moves the plan on the floor: move the mouse and the plan follows, click to put it down. Esc puts it back"""

    bl_idname = "fresing.plan_move"
    bl_label = "Move"
    bl_options = {"UNDO"}
    WORDS = "Move the mouse: the plan follows · click to put it down · Esc puts it back"

    def moved(self, context, event, a, b):
        w = self._was
        dx, dy = b[0] - a[0], b[1] - a[1]
        return P.Placement(w.unit_m, w.turn, w.x + dx, w.y + dy), units.show(math.hypot(dx, dy), "distance")


class FRESING_OT_plan_turn(_Drag, bpy.types.Operator):
    """Turns the plan about its middle: move the mouse round it, click to put it down (hold Ctrl for steps of 15°).
    Esc puts it back"""

    bl_idname = "fresing.plan_turn"
    bl_label = "Turn"
    bl_options = {"UNDO"}
    WORDS = "Move the mouse round the plan's middle: it turns · Ctrl: steps of 15° · click to put it down · Esc"

    def invoke(self, context, event):
        self._centre = maker_plan.centre(context.scene)
        return super().invoke(context, event)

    def moved(self, context, event, a, b):
        c = self._centre
        ang = math.atan2(b[1] - c[1], b[0] - c[0]) - math.atan2(a[1] - c[1], a[0] - c[0])
        deg = P.norm_deg(math.degrees(ang))
        deg = round(deg / 15.0) * 15.0 if event.ctrl else round(deg, 1)
        return P.turned_about(self._was, math.radians(deg), c), f"{deg:+.1f}°"


CLASSES = (FRESING_OT_plan_load, FRESING_OT_plan_remove, FRESING_OT_plan_smaller, FRESING_OT_plan_scale_clicks,
           FRESING_OT_plan_scale, FRESING_OT_plan_move, FRESING_OT_plan_turn)
