"""Drive along this road (task 0847d): the right-click entry on a road and the button in 4 Motion > Drive along a path.

The path runs in the lane of the side the country drives on. At a crossing or a roundabout every way out has a dot with its
words: a click takes it. ``Tool`` is plain Python state that ``drive_view`` draws (its ``STATE["tool"]``)."""

from __future__ import annotations

import math

import bpy
import numpy as np
from bpy.props import BoolProperty, FloatVectorProperty

from ..core import drive as D
from ..core import road_way as W
from ..core import roads as R
from . import drive as DR
from . import drive_road as RD
from . import drive_view as V
from . import hover, ops_drive

WORDS = "Click a way out to go there · click on the path: it stops there · R: the other way · Enter: ready · Esc stops"
PICK_PX = 22                        # a click this near a way out takes it
LIFT = 0.05


def thing(context) -> tuple:
    """(what drives, why not): the selected machine, else the picked drive's, else the only vehicle on wheels."""
    ob, why = ops_drive.thing_from_selection(context)
    if ob is not None:
        return ob, ""
    from . import vehicle_rig
    tops = [r.top for r in vehicle_rig.rigs(context.scene) if r.top is not None and vehicle_rig.is_made(r)]
    if len(tops) == 1 and not DR.check_thing(context.scene, tops[0]):
        return tops[0], ""
    return None, "Select the machine or vehicle that drives along the road first" if len(tops) != 1 else why


def road_under(scene, hit) -> tuple | None:
    """The place on a road a click ``hit`` = (object, face, place, …) landed on, or None: a road's own ribbon or the ground."""
    if not hit:
        return None
    from . import maker_roads, maker_terrain
    ob = hit[0]
    if ob.get(maker_roads.TAG) is None and ob.get(maker_terrain.TAG) is None and ob.get("fr_ground_fine") is None:
        return None
    t = RD.terrain(scene)
    p = tuple(float(v) for v in hit[2])
    return p if t is not None and W.road_at(t, p[0], p[1], 0.3) is not None else None


class Tool:
    def __init__(self, scene, ob, area=None, region=None, at=None):
        self.scene, self.ob, self.area, self.region = scene, ob, area, region
        self.t = RD.terrain(scene)
        if self.t is None:
            raise ValueError("There is no terrain with roads in this project")
        self.name = DR.shown_name(ob)
        self.wide = RD.wide_of(scene, ob)
        self.route = self.way = self.line = None
        if at is not None:
            self.begin(at)

    # -- what the clicks do (no mouse in them: tests, tour and the view call the same)
    def begin(self, at) -> None:
        self.set(dict(W.start_at(self.t, float(at[0]), float(at[1])), wide=self.wide))

    def set(self, route: dict) -> None:
        way = W.walk(self.t, route)
        self.route, self.way = route, way
        z = self.t.height(way.xy[:, 0], way.xy[:, 1]) + LIFT
        P = np.c_[way.xy, z]
        dots = [V.Dot(("start",), "point", tuple(P[0]), 0.0)]
        for i, e in enumerate(way.exits):
            q = (*e.at, float(self.t.height(np.array([e.at[0]]), np.array([e.at[1]]))[0]) + LIFT)
            dots.append(V.Dot(("exit", i), "heading", q, float(len(P) - 1), e.words))
        self.line = V.Line("road", P, dots, True, self.name)

    def take(self, i: int) -> None:
        e = self.way.exits[i]
        self.set(dict(self.route, turns=[*self.route["turns"], [e.road, e.dir]], to=None))

    def stop_at(self, x: float, y: float) -> None:
        d = np.hypot(self.way.xy[:, 0] - x, self.way.xy[:, 1] - y)
        i = int(np.argmin(d))
        if d[i] > 4.0:
            raise ValueError("Click on a way out, or on the path: it stops there")
        gone = float(np.hypot(*np.diff(self.way.xy[:i + 1], axis=0).T).sum()) if i else 0.0
        r = dict(self.route, to=[round(float(x), 3), round(float(y), 3)])
        way = W.walk(self.t, r)
        if way.length > gone + 2.0:
            raise ValueError("It can only stop on the last road it takes: Backspace takes the last way out back")
        self.set(r)

    def turn(self) -> None:
        self.set(W.turned(self.route))

    def back(self) -> bool:
        """One choice back; False = nothing left."""
        if self.route is None:
            return False
        if self.route.get("to") is not None:
            self.set(dict(self.route, to=None))
        elif self.route["turns"]:
            self.set(dict(self.route, turns=self.route["turns"][:-1]))
        else:
            self.route = self.way = self.line = None
        return True

    def done(self):
        if self.way is None or self.way.length < 0.5:
            raise ValueError("Click on a road first")
        return RD.add(self.scene, self.ob, self.route)

    def words(self) -> list:
        if self.way is None:
            return [f"{self.name}: click on a road", "It drives in the lane you click"]
        end = "it stops here" if self.route.get("to") is not None else self.way.words
        return [f"{self.name}: {D.length_text(self.way.length)}", end[0].upper() + end[1:]]

    # -- the mouse
    def ray(self, m):
        from bpy_extras import view3d_utils
        rv3d = V.rv3d_of(self.area)
        o = view3d_utils.region_2d_to_origin_3d(self.region, rv3d, m)
        v = view3d_utils.region_2d_to_vector_3d(self.region, rv3d, m)
        return self.t.ray(tuple(o), tuple(v))

    def near_exit(self, m) -> int | None:
        from bpy_extras import view3d_utils
        if self.way is None:
            return None
        best = None
        rv3d, k = V.rv3d_of(self.area), V._scale()
        for d in self.line.dots:
            if d.id[0] != "exit":
                continue
            p = view3d_utils.location_3d_to_region_2d(self.region, rv3d, d.at)
            if p is not None and math.dist(p, m) < PICK_PX * k and (best is None or math.dist(p, m) < best[0]):
                best = (math.dist(p, m), d.id[1])
        return None if best is None else best[1]

    def click(self, m) -> None:
        i = self.near_exit(m)
        if i is not None:
            return self.take(i)
        got = self.ray(m)
        if got is None:
            raise ValueError("Click on a road")
        if self.way is None:
            return self.begin(got)
        return self.stop_at(got[0], got[1])


class FRESING_OT_drive_road(bpy.types.Operator):
    """Lets the selected machine or vehicle drive along a road, in the lane you click and on the side that country drives on. At
    a crossing or roundabout click the way it goes; Enter ends it. Move the road later and the path goes along"""

    bl_idname = "fresing.drive_road"
    bl_label = "Drive along a road"
    bl_options = {"UNDO"}

    here: BoolProperty(options={"HIDDEN", "SKIP_SAVE"}, description="Start at the place given")
    at: FloatVectorProperty(size=3, options={"HIDDEN", "SKIP_SAVE"}, description="The place on the road that was clicked")

    @classmethod
    def poll(cls, context):
        if not ops_drive._poll(cls, context):
            return False
        t = RD.terrain(context.scene)
        if t is None or not R.roads(t):
            cls.poll_message_set("There is no road yet: draw one in the Surroundings maker, Outdoor tab, step 6 Roads")
            return False
        return True

    def execute(self, context):
        """Without the view (a script): the whole way ahead from the place given."""
        ob, why = thing(context)
        try:
            if ob is None:
                raise ValueError(why)
            self.tool = Tool(context.scene, ob, at=self.at)
            item = self.tool.done()
        except (ValueError, RuntimeError) as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        self.report({"INFO"}, f"{item.name}: {DR.summary(context.scene, item)}")
        return {"FINISHED"}

    def invoke(self, context, event):
        if V.STATE["tool"] is not None or V.STATE["hold"] is not None:
            return {"CANCELLED"}
        ob, why = thing(context)
        if ob is None:
            self.report({"WARNING"}, why)
            return {"CANCELLED"}
        win, area, region = V.view(context)
        if area is None or region is None:
            self.report({"WARNING"}, "Open a 3D view first")
            return {"CANCELLED"}
        if context.area != area or context.region != region:       # pressed in a panel or a menu: it runs in the view
            with context.temp_override(window=win, area=area, region=region):
                r = bpy.ops.fresing.drive_road("INVOKE_DEFAULT", True, here=self.here, at=self.at)
            return {"FINISHED"} if "FINISHED" in r else {"CANCELLED"}
        try:
            self.tool = Tool(context.scene, ob, area, region, self.at if self.here else None)
        except ValueError as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        V._forget()
        V.STATE["tool"] = self.tool
        hover.watch(self)
        self._said(context, WORDS)
        context.window_manager.modal_handler_add(self)
        V.redraw()
        return {"RUNNING_MODAL"}

    def _said(self, context, text) -> None:
        try:
            context.workspace.status_text_set(text)
        except (AttributeError, ReferenceError):
            pass

    def _end(self, context, how):
        if V.STATE["tool"] is self.tool:
            V.STATE["tool"] = None
        V.say("")
        self._said(context, None)
        V.redraw()
        return how

    def cancel(self, context):
        if V.STATE["tool"] is self.tool:
            V.STATE["tool"] = None

    def modal(self, context, event):
        asked = hover.undo_asked(self, event)
        if asked == "done" or V.STATE["tool"] is not self.tool:
            return self._end(context, {"CANCELLED"})
        try:
            return self._event(context, event, asked)
        except (ValueError, RuntimeError) as exc:
            V.say(exc, bad=True)
            V.redraw()
            return {"RUNNING_MODAL"}
        except Exception as exc:  # noqa: BLE001 - nothing is written before the end
            print("Fresing Render (drive along a road):", exc)
            self.report({"WARNING"}, f"The path was not made: {exc}")
            return self._end(context, {"CANCELLED"})

    def _event(self, context, event, asked):
        tl, t = self.tool, event.type
        press = event.value == "PRESS"
        if press and t in {"ESC", "RIGHTMOUSE"}:
            return self._end(context, {"CANCELLED"})
        m = (event.mouse_x - tl.region.x, event.mouse_y - tl.region.y)
        if t == "MOUSEMOVE":
            V.STATE["mouse"] = m
            V.redraw()
            return {"PASS_THROUGH"}
        if t == "LEFTMOUSE" and press:
            if not (0 <= m[0] < tl.region.width and 0 <= m[1] < tl.region.height):
                return {"PASS_THROUGH"}                            # a button beside the view
            V.say("")
            tl.click(m)
            V.redraw()
            return {"RUNNING_MODAL"}
        if press and t == "BACK_SPACE" or asked == "key":
            V.say("")
            tl.back()
            V.redraw()
            return {"RUNNING_MODAL"}
        if press and t == "R" and tl.route is not None:
            V.say("")
            tl.turn()
            V.redraw()
            return {"RUNNING_MODAL"}
        if press and t in {"RET", "NUMPAD_ENTER"}:
            item = tl.done()
            from . import panels
            panels.open_to("FRESING_PT_drive")
            self.report({"INFO"}, f"{item.name}: {DR.summary(context.scene, item)}")
            return self._end(context, {"FINISHED"})
        if t in {"MIDDLEMOUSE", "WHEELUPMOUSE", "WHEELDOWNMOUSE", "TRACKPADPAN", "TRACKPADZOOM"} or t.startswith(("NDOF", "TIMER")):
            return {"PASS_THROUGH"}
        return {"RUNNING_MODAL"}


class FRESING_OT_road_bump(bpy.types.Operator):
    """Puts a speed bump on the road where you right-clicked, one on every lane. Wheels feel it at the next Build. It is an
    ordinary prop: drag it, copy it or press X"""

    bl_idname = "fresing.road_bump"
    bl_label = "Speed bump here"
    bl_options = {"REGISTER", "UNDO"}

    at: FloatVectorProperty(size=3, options={"HIDDEN", "SKIP_SAVE"}, description="The place on the road that was clicked")

    @classmethod
    def poll(cls, context):
        return ops_drive._poll(cls, context)

    def execute(self, context):
        try:
            obs = RD.put_bumps(context.scene, self.at)
        except ValueError as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        for o in list(context.selected_objects):
            o.select_set(False)
        for o in obs:
            if o.visible_get():
                o.select_set(True)
                context.view_layer.objects.active = o
        return {"FINISHED"}


CLASSES = (FRESING_OT_drive_road, FRESING_OT_road_bump)
