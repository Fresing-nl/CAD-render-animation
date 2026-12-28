"""The Outdoor tab's step **10 Bumps and ruts** (task 0847d): brush strokes that lie in the ground with their real depth – potholes,
ruts, and Fill up, which takes them away. The strokes become stamps (``core/terrain_marks.py``) through ``vehicle_terrain``.

While the mouse drags only the line is drawn; at the release the stroke is worked out once and is one undo step."""

from __future__ import annotations

import bpy
from bpy.props import BoolProperty, EnumProperty, FloatProperty, StringProperty

from ..core import terrain_marks as G
from ..core import terrain as T
from ..core import units
from ..core.words import plural
from . import maker_window, units_fields, vehicle_terrain
from . import ops_maker_terrain as OMT

TOOLS = (("HOLES", "Potholes", "Drag over the ground: potholes come where you go, some smaller and shallower than the first", "SPHERE", 0),
         ("RUTS", "Ruts", "Drag along the ground: two wheel tracks (or one) pressed into it, with the mud pushed up beside them",
          "TRACKING_FORWARDS", 1),
         ("FILL", "Fill up", "Drag over potholes and ruts: the ground is level again there", "REMOVE", 2))
WORDS = {"HOLES": "make potholes", "RUTS": "press ruts into it", "FILL": "fill up potholes and ruts"}
_TOOL: dict = {"op": None}


def _field(name, text, default, lo, hi, kind="size"):
    return units_fields.shown_in(FloatProperty(name=name, description=text, default=default, min=lo, max=hi, unit="LENGTH",
                                               precision=3), kind)


MAKER_PROPS = {
    "marks_tool": EnumProperty(name="Brush", items=TOOLS, default="RUTS", description="What a stroke over the ground does"),
    "marks_size": _field("Pothole", "How wide a pothole is; the ones beside it are smaller", 0.6, 2 * G.HOLE_R[0], 2 * G.HOLE_R[1]),
    "marks_hole_depth": _field("Deep", "How deep the deepest pothole of a stroke is, straight down", 0.08, *G.DEPTH),
    "marks_amount": FloatProperty(name="How many", description="How close together the potholes come", default=0.4, min=0.0, max=1.0,
                                  subtype="FACTOR"),
    "marks_width": _field("Track wide", "How wide one wheel track is", 0.35, *G.WIDTH),
    "marks_rut_depth": _field("Deep", "How deep a track is pressed in, straight down", 0.10, *G.DEPTH),
    "marks_two": BoolProperty(name="Two tracks", description="Two wheel tracks beside each other, as a car or truck leaves them; "
                              "off: one track", default=True),
    "marks_gauge": _field("Apart", "The distance between the middles of the two tracks", 1.8, 0.4, 6.0),
    "marks_reach": _field("Brush", "How far from the mouse the brush reaches. In the view: [ and ]", 1.5, 0.25, 25.0, "distance"),
}


def terrain(scene):
    return OMT.terrain(scene)


def stroke(scene, points, tool: str = "") -> str:
    """One stroke over the ground (world x, y) with the page's settings. What it did, in words; ``TerrainError`` = refused."""
    mk = scene.fresing.maker
    tool = tool or mk.marks_tool
    if tool == "HOLES":
        st = vehicle_terrain.add_holes(scene, points, mk.marks_reach, mk.marks_size, mk.marks_hole_depth, mk.marks_amount)
        return f"{plural(len(st.holes), 'pothole')}, up to {units.show(max(h[3] for h in st.holes), 'size')} deep"
    if tool == "RUTS":
        vehicle_terrain.add_ruts(scene, points, mk.marks_gauge if mk.marks_two else 0.0, mk.marks_width, mk.marks_rut_depth)
        return f"Ruts, {units.show(mk.marks_rut_depth, 'size')} deep"
    n = vehicle_terrain.fill(scene, points, mk.marks_reach)
    if not n:
        raise T.TerrainError("There is no pothole and no rut there")
    return "Filled up"


def help_text(scene) -> str:
    mk = scene.fresing.maker
    size = "" if mk.marks_tool == "RUTS" else f" (brush {units.show(mk.marks_reach, 'distance')}) · [ ]: size"
    return f"Drag on the ground to {WORDS[mk.marks_tool]}{size} · Ctrl: fill up · Esc ends"


def running() -> bool:
    op = _TOOL["op"]
    try:
        return op is not None and bool(op.bl_idname)
    except ReferenceError:                       # (Blender freed it)
        _TOOL["op"] = None
        return False


class FRESING_OT_terrain_marks_brush(bpy.types.Operator):
    """Makes potholes and ruts in the ground with the mouse in the window's view, with their real depth: wheels sink into them
    at the next Build. Ctrl fills up, [ and ] change the brush. Esc or a right click ends it"""

    bl_idname = "fresing.terrain_marks_brush"
    bl_label = "Bumps and ruts brush"
    bl_options = set()                           # no UNDO: each stroke pushes its own step (task 0565)

    tool: StringProperty(default="", options={"SKIP_SAVE", "HIDDEN"}, description="HOLES, RUTS or FILL")

    @classmethod
    def description(cls, context, properties):
        tip = next((f"{t[1]}: {t[2]}" for t in TOOLS if t[0] == getattr(properties, "tool", "")), "")
        return f"{tip}. In the window's view; Esc ends the brush" if tip else " ".join(cls.__doc__.split())

    @classmethod
    def poll(cls, context):
        if context.scene is None or terrain(context.scene) is None:
            cls.poll_message_set("Make the terrain first (step 1)")
            return False
        return True

    def invoke(self, context, event):
        scene = context.scene
        if self.tool in WORDS:
            scene.fresing.maker.marks_tool = self.tool
        if running():                            # the running brush takes it at its next press
            maker_window.say(help_text(scene))
            return {"FINISHED"}
        area = maker_window.area_of(maker_window.window_of(context) or maker_window.window())
        if area is None or bpy.app.background:
            self.report({"INFO"}, "Open the Surroundings maker first (Fresing > Surroundings maker…)")
            return {"CANCELLED"}
        self._others(end=True)                   # one brush at a time
        self._area, self._line, self._fill = area, None, False
        _TOOL["op"] = self
        OMT._add_ring_handler()
        maker_window.say(help_text(scene))
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    @staticmethod
    def _others(end: bool = False) -> bool:
        """Another brush of the page runs (``end``: it is asked to stop)."""
        from . import ops_maker_scatter as OS
        found = False
        for m in (OMT, OS):
            op = m._TOOL.get("op") if m.running() else None
            if op is not None and not getattr(op, "_end_asked", False):
                found = True
                if end:
                    op._end_asked = True
        return found

    def _finish(self, how: str = "FINISHED") -> set:
        _TOOL["op"] = None
        if not OMT.running():
            OMT._remove_ring_handler()
        maker_window.done()
        return {how}

    def cancel(self, context):
        self._finish("CANCELLED")

    def modal(self, context, event):
        from . import ops_maker_scatter as OS
        scene, ev = context.scene, event.type
        try:
            alive = self._area.as_pointer() and self._area.spaces.active is not None
        except (ReferenceError, AttributeError):
            alive = False
        t = terrain(scene) if alive else None
        if t is None or self._others():
            return self._finish("CANCELLED")
        if ev in {"ESC", "RIGHTMOUSE"} and event.value == "PRESS":
            if self._line is not None and ev == "ESC":       # the stroke in the hand is dropped, the brush stays
                self._line = None
                return {"RUNNING_MODAL"}
            return self._finish()
        if ev in OMT.NAVIGATE or ev.startswith("NDOF"):
            return {"PASS_THROUGH"}
        ray = OS._ray(self._area, event)
        if ray is None and self._line is None:
            OMT._TOOL["ring"] = None
            return {"PASS_THROUGH"}                          # the page, another area: the user's own clicks
        mk = scene.fresing.maker
        if ev in {"LEFT_BRACKET", "RIGHT_BRACKET"}:
            if event.value == "PRESS":
                mk.marks_reach = OMT.resized(mk.marks_reach, ev)
                maker_window.say(help_text(scene))
            return {"RUNNING_MODAL"}
        if ev == "Z" and event.ctrl and self._line is None:
            return {"PASS_THROUGH"}                          # each stroke pushed its step: Blender's undo is right
        if ev == "LEFTMOUSE" and event.value == "RELEASE":
            self._done(scene)
            return {"RUNNING_MODAL"}
        if ev not in OMT.MOVES and ev != "LEFTMOUSE" and ev not in {"LEFT_CTRL", "RIGHT_CTRL"}:
            return {"RUNNING_MODAL"}
        hit = t.ray(*ray) if ray is not None else None
        if hit is None:
            OMT._TOOL["ring"] = None
            maker_window.redraw()
            return {"RUNNING_MODAL"}
        p = tuple(float(v) for v in hit)
        if ev == "LEFTMOUSE" and event.value in {"PRESS", "DOUBLE_CLICK"} and self._line is None:
            self._line, self._fill = [p], bool(event.ctrl) or mk.marks_tool == "FILL"
        elif self._line is not None and (p[0] - self._line[-1][0]) ** 2 + (p[1] - self._line[-1][1]) ** 2 > 0.01:
            self._line.append(p)
        fill = self._fill if self._line is not None else bool(event.ctrl) or mk.marks_tool == "FILL"
        wide = mk.marks_reach if fill or mk.marks_tool == "HOLES" else \
            (mk.marks_gauge / 2 if mk.marks_two else 0.0) + mk.marks_width / 2
        OMT._TOOL["ring"] = [(x, y, z + 0.05) for x, y, z in self._line or ()] + [tuple(q) for q in t.circle(p[0], p[1], wide)]
        OMT._TOOL["colour"] = OMT.RING["raise" if fill else "lower"]
        maker_window.redraw()
        return {"RUNNING_MODAL"}

    def _done(self, scene) -> None:
        line, self._line = self._line, None
        if not line:
            return
        from . import ops_panels
        try:
            said = stroke(scene, [q[:2] for q in line], "FILL" if self._fill else "")
        except T.TerrainError as exc:
            maker_window.say(str(exc), bad=True)
        else:
            maker_window.say(f"{said} · Esc ends")
            ops_panels.undo_step("Fill up" if self._fill else "Potholes or ruts")
        maker_window.redraw()


def state(t) -> str:
    holes = sum(len(s.holes) for s in G.of(t) if isinstance(s, G.Potholes))
    ruts = sum(isinstance(s, G.Ruts) for s in G.of(t))
    return " · ".join(p for p in (plural(holes, "pothole") if holes else "", plural(ruts, "rut stroke") if ruts else "") if p) \
        or "none yet"


def draw(col, context, number, more: bool) -> None:
    """The step's box (``ui_maker_outdoor.STEPS``)."""
    from .ui import hint
    from .ui_maker import _box_title
    mk = context.scene.fresing.maker
    _box_title(col, str(number), "Bumps and ruts", state(terrain(context.scene)))
    row = col.row(align=True)
    row.scale_y = 1.3
    on = running()
    for key, name, _d, icon, _n in TOOLS:
        row.operator("fresing.terrain_marks_brush", text=name, icon=icon, depress=on and mk.marks_tool == key).tool = key
    c = col.column(align=True)
    if mk.marks_tool == "RUTS":
        units_fields.prop(c, mk, "marks_rut_depth")
        units_fields.prop(c, mk, "marks_width")
        r = c.row(align=True)
        r.prop(mk, "marks_two")
        s = r.row(align=True)
        s.active = mk.marks_two
        units_fields.prop(s, mk, "marks_gauge")
    else:
        c.active = mk.marks_tool == "HOLES"
        units_fields.prop(c, mk, "marks_hole_depth")
        units_fields.prop(c, mk, "marks_size")
        c.prop(mk, "marks_amount")
    c = col.column(align=True)
    c.active = mk.marks_tool != "RUTS"
    units_fields.prop(c, mk, "marks_reach")
    if more:
        hint(col, context, "Speed bumps and kerbs are props: right click on a road, or Props in the Assets window.")


CLASSES = (FRESING_OT_terrain_marks_brush,)
