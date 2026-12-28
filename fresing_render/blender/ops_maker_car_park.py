"""The Outdoor tab's **Car parks** step (task 0895c): its buttons and the clicks in the view. The changes are ``maker_car_park.py``'s
plain functions, the page is ``ui_maker_car_park.py``.

One click tool, ``fresing.car_park_draw`` (``kind``): DRAW = the outline corner by corner, GATE = where one comes in, SURFACE = "Slots
here…": a flat face of the user's own model, then where one comes onto it. It pushes ONE undo step per finished change and has no ``UNDO``
flag (task 0565); while corners are half drawn Ctrl+Z is swallowed.
"""

from __future__ import annotations

import math

import bpy
import numpy as np
from bpy.props import EnumProperty, StringProperty

from ..core import car_parks as C
from . import maker_car_park as M
from . import maker_window
from . import ops_maker_water as OW

KINDS = [("yard", "Car park", "A car park of 64 x 35 m for cars, with trees, lamps and a barrier", "AUTO", 0),
         ("trucks", "Lorry yard", "A yard of 110 x 70 m with slanted bays for lorries with their trailer", "AUTO", 1),
         ("storeys", "Multi-storey", "A car park of three floors with ramps, columns and lamps", "HOME", 2)]
RECIPES = {"yard": {}, "trucks": {"use": "truck", "angle": 45, "length": 110.0, "width": 70.0, "charging": 0, "barriers": False}, "storeys": {"kind": "storeys"}}
WORDS = {"DRAW": "Click the car park's corners · the first one again or Enter closes it · Backspace: back · Esc stops",
         "GATE": "Click where one comes in, on the edge · Esc stops",
         "SURFACE": "Click a flat surface of your model: a deck, a floor, a yard · Esc stops"}
SECOND = "Now click where one comes onto it, near its edge · Backspace: another surface · Esc stops"


def _refuse(op, scene, exc) -> set:
    text = " ".join(str(exc).split())
    M.say(scene, text, True)
    op.report({"ERROR"}, text)
    maker_window.redraw()
    return {"CANCELLED"}


def _told(scene, pid) -> str:
    s = M.park(scene, pid)
    t = f"{M.name_of(s)}: {M.words(scene, s)}"
    M.say(scene, t)
    return t


class FRESING_OT_car_park_add(bpy.types.Operator):
    """Adds a car park beside your model, half full. Change its size, its bays and its place below; on a terrain the ground
    under it is made level"""

    bl_idname = "fresing.car_park_add"
    bl_label = "Add car park"
    bl_options = {"REGISTER", "UNDO"}

    kind: EnumProperty(name="Car park", items=KINDS, default="yard", options={"SKIP_SAVE"}, description="Which car park to begin with")

    @classmethod
    def description(cls, context, properties):
        k = next((x for x in KINDS if x[0] == getattr(properties, "kind", "")), KINDS[0])
        return f"{k[2]}, half full, beside your model. Everything about it can be changed below"

    def execute(self, context):
        sc = context.scene
        try:
            self.report({"INFO"}, _told(sc, M.add(sc, dict(RECIPES[self.kind]))))
        except C.ParkError as e:
            return _refuse(self, sc, e)
        maker_window.redraw()
        return {"FINISHED"}


class FRESING_MT_car_park_add(bpy.types.Menu):
    """The car parks to begin with; everything about them can be changed afterwards"""

    bl_idname = "FRESING_MT_car_park_add"
    bl_label = "Add car park"

    def draw(self, context):
        for k, name, _t, icon, _n in KINDS:
            self.layout.operator("fresing.car_park_add", text=name, icon=icon).kind = k


class FRESING_OT_car_park_pick(bpy.types.Operator):
    """Picks this car park: its settings show under the list"""

    bl_idname = "fresing.car_park_pick"
    bl_label = "Pick a car park"
    bl_options = {"REGISTER", "UNDO"}

    pid: StringProperty(name="Car park", default="", options={"SKIP_SAVE", "HIDDEN"}, description="The car park to pick")

    def execute(self, context):
        context.scene.fresing.maker.car_park_pick = self.pid
        M.say(context.scene, "")
        maker_window.redraw()
        return {"FINISHED"}


class _Picked:
    @classmethod
    def poll(cls, context):
        return context.scene is not None and M.picked(context.scene) is not None


class FRESING_OT_car_park_shuffle(_Picked, bpy.types.Operator):
    """Other vehicles in other bays, as many as now"""

    bl_idname = "fresing.car_park_shuffle"
    bl_label = "Shuffle"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        sc = context.scene
        s = M.picked(sc)
        try:
            M.change(sc, s["id"], seed=s["seed"] + 1)
        except C.ParkError as e:
            return _refuse(self, sc, e)
        return {"FINISHED"}


class FRESING_OT_car_park_remove(_Picked, bpy.types.Operator):
    """Takes the picked car park away; the ground under it comes back as you made it. Ctrl+Z brings it back"""

    bl_idname = "fresing.car_park_remove"
    bl_label = "Remove"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        sc = context.scene
        s = M.picked(sc)
        M.remove(sc, s["id"])
        M.say(sc, f"{M.name_of(s)} removed")
        maker_window.redraw()
        return {"FINISHED"}


class FRESING_OT_car_park_draw(OW._WaterTool, bpy.types.Operator):
    """Clicks in the window's view make a car park: its outline, its way in, or bays on a surface of your own model"""

    bl_idname = "fresing.car_park_draw"
    bl_label = "Draw a car park"
    bl_options = set()                       # no UNDO: every finished change pushes its own step (task 0565)

    kind: EnumProperty(
        name="Clicks", default="DRAW", options={"SKIP_SAVE"}, description="What the clicks make",
        items=[("DRAW", "Draw a car park", "Click its outline corner by corner; the first one again, or Enter, closes it. Its lanes run along its longest side"),
               ("GATE", "Move the way in", "Click on the edge where one comes in; the lanes and the barrier follow"),
               ("SURFACE", "Slots here…", "Click a flat surface of your own model, a deck, a floor or a yard, then where one comes onto it. Lanes and bays are laid "
                                          "round what stands on it, and stay on it when it moves")])

    @classmethod
    def description(cls, context, properties):
        it = cls.bl_rna.properties["kind"].enum_items.get(getattr(properties, "kind", "DRAW"))
        return f"{it.description}. Esc stops, Ctrl+Z takes it back"

    def begin(self, context, words: str) -> set:
        win = maker_window.window_of(context) or maker_window.window()
        area = maker_window.area_of(win)
        if area is None or bpy.app.background:
            self.report({"INFO"}, "Open the Surroundings maker first (Fresing > Surroundings maker…)")
            return {"CANCELLED"}
        if OW.running():
            OW.end_tool()
        from . import ops_maker_terrain
        ops_maker_terrain.end_tool()                         # one tool in the view at a time
        self._area, self._end_asked = area, False
        OW._TOOL.update(op=self, line=[], dots=[], closed=False)
        OW._add_handler()
        maker_window.say(words)
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def invoke(self, context, event):
        sc = context.scene
        if self.kind == "GATE" and (M.picked(sc) is None or M.picked(sc)["kind"] == "storeys"):
            self.report({"INFO"}, "Pick a car park on the ground or bays of your own first")
            return {"CANCELLED"}
        self._pts, self._made, self._on = [], 0, None
        out = self.begin(context, WORDS[self.kind])
        OW._TOOL["kind"] = f"PARK {self.kind}"
        return out

    # ---- what is under the mouse

    def _ray(self, event):
        from bpy_extras.view3d_utils import region_2d_to_origin_3d, region_2d_to_vector_3d
        region = maker_window.view_region(self._area)
        if region is None:
            return None
        x, y = event.mouse_x - region.x, event.mouse_y - region.y
        tools = next((r for r in self._area.regions if r.type == "TOOLS"), None)
        if not (0 <= x < region.width and 0 <= y < region.height) or tools is not None and tools.width > 1 and tools.x <= event.mouse_x < tools.x + tools.width:
            return None
        rv = self._area.spaces.active.region_3d
        return np.array(region_2d_to_origin_3d(region, rv, (x, y)), float), np.array(region_2d_to_vector_3d(region, rv, (x, y)), float)

    @staticmethod
    def _on_plane(ray, o, n):
        k = float(ray[1] @ n)
        if abs(k) < 1e-6:
            return None
        t = float((o - ray[0]) @ n) / k
        return tuple(float(v) for v in ray[0] + ray[1] * t) if t > 0 else None

    def _point(self, sc, ray):
        """A place on the ground, on the floor without a terrain, or on the surface the picked bays lie on."""
        if self.kind == "GATE":
            m = M.matrix(sc, M.picked(sc))
            return self._on_plane(ray, m[:3, 3], m[:3, 2])
        if self._on is not None:
            return self._on_plane(ray, self._on[2][:3, 3], self._on[2][:3, 2])
        t = M.terrain(sc)
        if t is None:
            return self._on_plane(ray, np.zeros(3), np.array([0, 0, 1.0]))
        hit = t.ray(tuple(ray[0]), tuple(ray[1]))
        return tuple(float(v) for v in hit[:3]) if hit is not None else None

    def _show(self, sc, mouse=None) -> None:
        up = np.array([0, 0, OW.LIFT])
        line = [tuple(np.array(p) + up) for p in [*self._pts, *([mouse] if mouse is not None else [])]]
        if self._on is not None:
            M4 = self._on[2]
            line = [tuple((M4 @ np.array([*p, 0.02, 1.0]))[:3]) for p in self._on[3]]
        dots = [tuple(np.array(p) + up) for p in ([mouse] if self._on is not None and mouse is not None else self._pts)]
        OW._TOOL.update(line=line, dots=dots, closed=True)
        maker_window.redraw()

    # ---- what a click makes

    def _done(self, context, fn, message: str) -> bool:
        from . import ops_panels
        sc = context.scene
        try:
            pid = fn()
        except C.ParkError as e:
            M.say(sc, str(e), True)
            maker_window.say(f"{e} · Esc stops", bad=True)
            return False
        self._made += 1
        self._pts, self._on = [], None
        ops_panels.undo_step(message)
        maker_window.say(f"{_told(sc, pid)} · {WORDS[self.kind]}")
        self._show(sc)
        return True

    def _outline(self, context) -> None:
        sc, pts = context.scene, [p[:2] for p in self._pts]
        self._done(context, lambda: M.add(sc, C.from_outline(pts)), "Draw a car park")

    def _click(self, context, ray) -> set:
        sc = context.scene
        if self.kind == "SURFACE" and self._on is None:
            from . import hover
            ob, poly, _loc, _n = hover.cast(sc, context.evaluated_depsgraph_get(), tuple(ray[0]), tuple(ray[1]))
            if poly < 0:
                maker_window.say("That is not a part of your model · " + WORDS["SURFACE"], bad=True)
                return {"RUNNING_MODAL"}
            try:
                m, outline, _h = M.surface(sc, ob, poly)
            except C.ParkError as e:
                maker_window.say(f"{e} · {WORDS['SURFACE']}", bad=True)
                return {"RUNNING_MODAL"}
            self._on = (ob, poly, m, outline)
            maker_window.say(SECOND)
            self._show(sc)
            return {"RUNNING_MODAL"}
        p = self._point(sc, ray)
        if p is None:
            return {"RUNNING_MODAL"}
        if self.kind == "SURFACE":
            ob, poly = self._on[:2]
            if self._done(context, lambda: M.on_surface(sc, ob, poly, p), "Slots here"):
                return self.finish("FINISHED")
        elif self.kind == "GATE":
            if self._done(context, lambda: M.way_in(sc, M.picked(sc)["id"], p), "Move the way in"):
                return self.finish("FINISHED")
        else:
            if len(self._pts) >= 3 and self.pixels(self._pts[0], p) <= OW.CLOSE_PX:
                self._outline(context)
            elif not self._pts or math.dist(self._pts[-1], p) > 1e-3:
                self._pts.append(p)
                n = len(self._pts)
                maker_window.say(f"{n} corner{'s' if n != 1 else ''} · " + WORDS["DRAW"])
                self._show(sc, p)
        return {"RUNNING_MODAL"}

    def modal(self, context, event):
        sc = context.scene
        if self.gone() or self._end_asked:
            return self.finish("FINISHED" if self._made else "CANCELLED")
        if event.type in OW.NAVIGATE or event.type.startswith("NDOF"):
            return {"PASS_THROUGH"}
        half = bool(self._pts) or self._on is not None
        if OW._undo_key(event):
            if half:
                maker_window.say("Backspace goes one click back; Esc stops")
                return {"RUNNING_MODAL"}
            return {"PASS_THROUGH"}
        if event.type in {"ESC", "RIGHTMOUSE"} and event.value == "PRESS":
            if half:
                self._pts, self._on = [], None
                self._show(sc)
                maker_window.say(WORDS[self.kind])
                return {"RUNNING_MODAL"}
            return self.finish("FINISHED" if self._made else "CANCELLED")
        if event.type == "BACK_SPACE" and event.value == "PRESS":
            if self._on is not None:
                self._on = None
            elif self._pts:
                self._pts.pop()
            self._show(sc)
            maker_window.say(WORDS[self.kind])
            return {"RUNNING_MODAL"}
        if event.type in {"RET", "NUMPAD_ENTER"} and event.value == "PRESS" and self.kind == "DRAW":
            if len(self._pts) >= 3:
                self._outline(context)
            else:
                maker_window.say("A car park needs 3 corners · " + WORDS["DRAW"], bad=bool(self._pts))
            return {"RUNNING_MODAL"}
        if event.type not in OW.MOVES and event.type != "LEFTMOUSE":
            return {"RUNNING_MODAL"}
        ray = self._ray(event)
        if ray is None:
            return {"PASS_THROUGH"} if event.type == "LEFTMOUSE" else {"RUNNING_MODAL"}
        if event.type == "LEFTMOUSE":
            return self._click(context, ray) if event.value == "PRESS" else {"RUNNING_MODAL"}
        if self.kind == "DRAW" or self._on is not None:
            self._show(sc, self._point(sc, ray))
        return {"RUNNING_MODAL"}


CLASSES = (FRESING_OT_car_park_add, FRESING_MT_car_park_add, FRESING_OT_car_park_pick, FRESING_OT_car_park_shuffle, FRESING_OT_car_park_remove,
           FRESING_OT_car_park_draw)
