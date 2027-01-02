"""Buttons of 4 Motion > Drive along a path (task 0846c): draw a path, add to it, its thing and front, the short menu on the
line, the step. The work is ``drive.py``'s, the lines in the view ``drive_dots.py``'s."""

from __future__ import annotations

import math

import bpy
import numpy as np
from bpy.props import BoolProperty, EnumProperty, StringProperty

from ..core import drive as D
from ..core import drive_edit as E
from ..core import manoeuvres as M
from . import drive as DR
from . import drive_dots as DD
from . import drive_view as V
from . import hover

WORDS = "Click along the way · Enter ends it · Backspace: back · Esc stops"
NEAR_PX = 6                        # a second click this near the last one is the same click


def _poll(cls, context, need: bool = False) -> bool:
    from . import lock
    if getattr(context.scene, "fresing", None) is None or context.mode != "OBJECT":
        return False
    if lock.ON[0]:
        cls.poll_message_set(lock.MESSAGE)
        return False
    if need and DR.active(context.scene) is None:
        cls.poll_message_set("Draw a path first")
        return False
    return True


def thing_from_selection(context) -> tuple:
    """(object, why not): what a new drive moves – the machine, prop or unlocked subassembly that is selected (a locked part
    offers its whole machine)."""
    from . import ground_drag as GD
    objs, _offered, why = GD.what_moves(context)
    if not objs:
        return None, why
    if len(objs) > 1:
        return None, "Select one machine, vehicle or prop – each has a path of its own"
    why = DR.check_thing(context.scene, objs[0])
    return (None, why) if why else (objs[0], "")


class Tool:
    """The path being drawn: plain Python state, read by ``drive_view``'s drawing."""

    def __init__(self, context, area, region, ob, item=None):
        self.scene, self.area, self.region = context.scene, area, region
        self.item, self.ob = item, ob
        self.name = DR.shown_name(ob)
        self.from_here = True                                      # it starts where the thing stands
        self.clicks: list = []                                     # [(x, y, z)]
        self.mouse = None
        self.last = None
        self.line = None
        self.status = None
        from . import ground_drag as GD, vessel_motion
        from . import drive_sea
        with vessel_motion.at_rest(self.scene):
            water = drive_sea.drawn_on(self.scene, ob, item)       # task 0843b: a vessel's way lies on the water
            if item is not None:
                self.below = DR._ground(self.scene, item) if water is None else water[0]
                self.old = DR.read(item)
                self.model = DR.model_of(item, self.old) if water is not None else None
                if water is not None:                              # task 0843c: she may have turned or held her place since
                    x, y, _h = M.end_of(self.old, self.model)
                else:
                    p = next(q for q in reversed(self.old.pieces) if q.kind == "drive")
                    x, y = p.points[0] if p.closed else p.points[-1]
                ln = DD.line_of(self.scene, item, True)
                self.start = (float(x), float(y), float(ln.way[-1, 2]) if ln is not None else 0.0)
                self.climb = DR._climb(DR.measured(item)["size"][2])
            elif water is not None:
                self.below, self.start = water
                self.climb = 1.0
            else:
                self.below = GD.Ground(self.scene, DR.moving(self.scene) | set(GD.members(self.scene, [ob])))
                th = GD.Thing(self.scene, [ob])
                x, y, z = th.now()
                self.climb = DR._climb(float(th.hi[2] - th.lo[2]))
                got, _who = self.below.under([[x, y]], z + self.climb)
                self.start = (x, y, float(got[0]))

    def points(self, mouse: bool = False) -> list:
        pts = ([self.start] if self.from_here or self.item is not None else []) + self.clicks
        return pts + ([self.mouse] if mouse and self.mouse is not None else [])

    def aim(self, m) -> None:
        from bpy_extras import view3d_utils
        rv3d = V.rv3d_of(self.area)
        o = np.array(view3d_utils.region_2d_to_origin_3d(self.region, rv3d, m), float)
        v = np.array(view3d_utils.region_2d_to_vector_3d(self.region, rv3d, m), float)
        z = self.below.ray(o, v)
        if z is None:
            z = (self.clicks[-1] if self.clicks else self.start)[2]
        t = (z - o[2]) / v[2] if abs(v[2]) > 1e-6 else -1.0
        self.mouse = tuple(float(c) for c in o + v * t) if 0.0 < t < 5000.0 else None
        self.show()

    def show(self) -> None:
        """The line as it will be, through the place under the mouse."""
        pts = self.points(True)
        dots = [V.Dot(("new", k), "point", p, k) for k, p in enumerate(self.points())]
        P = np.asarray(pts, float).reshape(-1, 3)
        way = P
        try:
            if len(P) > 1:
                cv = D.curve_of(D.drawn("glide", P[:, :2]).pieces[0])
                s = np.linspace(0.0, cv.length, min(DD.COARSE, max(int(cv.length / 0.1), 2) + 1))
                xy = np.asarray(cv.point(s), float)
                z = DR.Underfoot(self.below, float(P[0, 2]), self.climb).line(xy) + DD.LIFT
                way = np.c_[xy, z]
        except ValueError:                                         # two at one place, straight back: said when it is clicked
            pass
        self.line = V.Line("new", way, dots, True, self.name)

    def words(self) -> list:
        n = len(self.points())
        if len(self.line.way) > 1 if self.line is not None else False:
            d = float(np.linalg.norm(np.diff(self.line.way, axis=0), axis=1).sum())
            head = f"{self.name}: {D.length_text(d)}"
        else:
            head = f"{self.name}: click along the way it goes"
        return [head, "Enter ends it" if n > 1 else "Click the next place" if n else "Click where it starts"]

    def click(self) -> None:
        """A place added. ValueError in words when the way cannot go there."""
        if self.mouse is None:
            raise ValueError("Click on the ground")
        self.clicks.append(self.mouse)
        try:
            self.drive()
        except ValueError:
            if len(self.points()) > 1:
                self.clicks.pop()
                raise

    def drive(self) -> D.Drive:
        P = np.asarray(self.points(), float).reshape(-1, 3)[:, :2]
        if self.item is not None:
            return E.extend(self.old, P[1:]) if self.model is None else M.go_on(self.old, P[1:], self.model)
        return D.drawn("glide", P)

    def ready(self) -> bool:
        return len(self.points()) > 1


class FRESING_OT_drive_draw(bpy.types.Operator):
    """Draws the way the selected machine, vehicle or prop drives: click along the ground, Enter ends it. It starts where the
    thing stands. After that press on a point in the view and drag it – no button first"""

    bl_idname = "fresing.drive_draw"
    bl_label = "Draw a path"
    bl_options = {"UNDO"}

    more: BoolProperty(options={"HIDDEN", "SKIP_SAVE"}, description="Go on at the end of the picked drive's path")

    @classmethod
    def description(cls, context, properties):
        if properties.more:
            return ("Goes on at the end of this path: click along the ground, Enter ends it. Click behind it and it stops "
                    "there and drives backwards")
        return " ".join(cls.__doc__.split())

    @classmethod
    def poll(cls, context):
        return _poll(cls, context)

    def invoke(self, context, event):
        if V.STATE["tool"] is not None or V.STATE["hold"] is not None:
            return {"CANCELLED"}
        scene, item = context.scene, None
        if self.more:
            item = DR.active(scene)
            why = DR.problem(scene, item)
            ob = DR.thing_of(scene, item) if item is not None else None
        else:
            ob, why = thing_from_selection(context)
        if ob is None or why:
            self.report({"WARNING"}, why or "Select a machine, vehicle or prop first")
            return {"CANCELLED"}
        win, area, region = V.view(context)
        if area is None or region is None:
            self.report({"WARNING"}, "Open a 3D view first")
            return {"CANCELLED"}
        if context.area != area or context.region != region:       # pressed in a panel: it runs in the view
            with context.temp_override(window=win, area=area, region=region):
                r = bpy.ops.fresing.drive_draw("INVOKE_DEFAULT", True, more=self.more)
            return {"FINISHED"} if "FINISHED" in r else {"CANCELLED"}
        try:
            self.tool = Tool(context, area, region, ob, item)
            self.tool.show()
        except (ValueError, RuntimeError, StopIteration) as exc:
            self.report({"WARNING"}, str(exc) or "This drive has no path to go on from")
            return {"CANCELLED"}
        V._forget()
        V.STATE["tool"] = self.tool
        hover.watch(self)
        self._said(context, WORDS + ("" if item is not None else " · S: start at the first click · C: closes a loop"))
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
        except ValueError as exc:
            V.say(exc, bad=True)
            V.redraw()
            return {"RUNNING_MODAL"}
        except Exception as exc:  # noqa: BLE001 - nothing is written before the end
            print("Fresing Render (draw a path):", exc)
            self.report({"WARNING"}, f"The path was not drawn: {exc}")
            return self._end(context, {"CANCELLED"})

    def _event(self, context, event, asked):
        tl, t = self.tool, event.type
        press = event.value == "PRESS"
        if press and t in {"ESC", "RIGHTMOUSE"}:
            return self._end(context, {"CANCELLED"})
        if t == "MOUSEMOVE":
            m = (event.mouse_x - tl.region.x, event.mouse_y - tl.region.y)
            V.STATE["mouse"] = m
            tl.aim(m)
            V.redraw()
            return {"PASS_THROUGH"}
        if t == "LEFTMOUSE" and event.value in {"PRESS", "DOUBLE_CLICK"}:
            m = (event.mouse_x - tl.region.x, event.mouse_y - tl.region.y)
            if not (0 <= m[0] < tl.region.width and 0 <= m[1] < tl.region.height):
                return {"PASS_THROUGH"}                            # a button beside the view
            if tl.last is not None and math.dist(tl.last, m) < NEAR_PX:
                return {"RUNNING_MODAL"}
            V.say("")
            tl.aim(m)
            tl.click()
            tl.last = m
            tl.show()
            V.redraw()
            return {"RUNNING_MODAL"}
        if press and t == "BACK_SPACE" or asked == "key":          # (Ctrl+Z while drawing: the last click)
            if tl.clicks:
                tl.clicks.pop()
            tl.last = None
            tl.show()
            V.redraw()
            return {"RUNNING_MODAL"}
        if press and t == "S" and tl.item is None:
            tl.from_here = not tl.from_here
            tl.show()
            V.redraw()
            return {"RUNNING_MODAL"}
        if press and t in {"RET", "NUMPAD_ENTER", "C"} and (t != "C" or tl.item is None):
            if not tl.ready():
                V.say("Click at least one more place", bad=True)
                V.redraw()
                return {"RUNNING_MODAL"}
            return self._done(context, t == "C")
        if t in {"MIDDLEMOUSE", "WHEELUPMOUSE", "WHEELDOWNMOUSE", "TRACKPADPAN", "TRACKPADZOOM"} or t.startswith(("NDOF", "TIMER")):
            return {"PASS_THROUGH"}
        return {"RUNNING_MODAL"}

    def _done(self, context, loop: bool):
        tl, scene = self.tool, context.scene
        if tl.item is not None:
            item = tl.item
            DR.write(scene, item, tl.drive())
        else:
            P = np.asarray(tl.points(), float)
            try:
                item = DR.add(scene, tl.ob, P[:, :2], float(P[0, 2]), closed=loop)
            except RuntimeError as exc:
                raise ValueError(str(exc)) from None
        from . import panels
        panels.open_to("FRESING_PT_drive")
        self.report({"INFO"}, f"{item.name}: {DR.summary(scene, item)}")
        return self._end(context, {"FINISHED"})


class FRESING_OT_drive_remove(bpy.types.Operator):
    """Removes the picked drive: its path goes, the thing itself stays. A Drive step that played it says what is missing"""

    bl_idname = "fresing.drive_remove"
    bl_label = "Remove drive"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return _poll(cls, context, need=True)

    def execute(self, context):
        DR.remove(context.scene, DR.active(context.scene))
        V.redraw()
        return {"FINISHED"}


class FRESING_OT_drive_thing(bpy.types.Operator):
    """The machine, vehicle or prop that is selected goes along this path from now on"""

    bl_idname = "fresing.drive_thing"
    bl_label = "Use selected"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return _poll(cls, context, need=True)

    def execute(self, context):
        ob, why = thing_from_selection(context)
        if ob is None:
            self.report({"WARNING"}, why)
            return {"CANCELLED"}
        try:
            DR.take(context.scene, DR.active(context.scene), ob)
        except (RuntimeError, ValueError) as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        V.redraw()
        return {"FINISHED"}


class FRESING_OT_drive_front(bpy.types.Operator):
    """Another side of the thing is its front: a quarter turn to the left at every press. The outline under the mouse shows
    the front with a point"""

    bl_idname = "fresing.drive_front"
    bl_label = "Turn the front 90°"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return _poll(cls, context, need=True)

    def execute(self, context):
        try:
            DR.turn_front(context.scene, DR.active(context.scene))
        except (RuntimeError, ValueError) as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        V.redraw()
        return {"FINISHED"}


HERE = [("STOP", "Stop here", "It stops at this place and stands there for a moment; the wheel over the dot changes how long", 0),
        ("GO", "Go on without a stop", "It drives past this point without stopping", 1),
        ("SPEED", "Speed dot here", "A dot with a speed: drag it along the line, the wheel changes the speed", 2),
        ("HEADING", "Turn dot here", "A dot with an angle: its nose is turned that far from the way it goes", 3),
        ("DELETE", "Delete it", "Takes this dot away", 4)]


class FRESING_OT_drive_here(bpy.types.Operator):
    """Changes the path at the place that was clicked with the right mouse button, or at the picked dot"""

    bl_idname = "fresing.drive_here"
    bl_label = "Change the path here"
    bl_options = set()                       # no UNDO: ``drive_view.edit`` pushes the step

    what: EnumProperty(name="What", items=HERE, options={"SKIP_SAVE"}, description="What happens at this place")
    picked: BoolProperty(options={"HIDDEN", "SKIP_SAVE"}, description="Works on the dot picked in the panel")

    @classmethod
    def poll(cls, context):
        return _poll(cls, context)

    @classmethod
    def description(cls, context, properties):
        return next(i[2] for i in HERE if i[0] == properties.what)

    def execute(self, context):
        if self.picked:
            item = DR.active(context.scene)
            got = DR.picked(item) if item is not None else None
            ln = DD.line_of(context.scene, item, True) if got is not None else None
            dot = next((d for d in ln.dots if d.id == got), None) if ln is not None else None
            if dot is None:
                self.report({"WARNING"}, "Click a dot of the path first")
                return {"CANCELLED"}
            at = (DD.SOURCE, ln, dot, dot.row)
        else:
            at, V.STATE["menu"] = V.STATE["menu"], None
        if at is None:
            self.report({"WARNING"}, "Right-click a path in the view first")
            return {"CANCELLED"}
        src, line, dot, row = at
        what, new = self.what, []

        def change(w):
            if what in ("STOP", "GO"):
                new.append(w.stop(dot, row, what == "STOP"))
            elif what == "DELETE":
                w.delete(dot)
            else:
                new.append(w.add_key(what.lower(), row))
        if not V.edit(context, src, line, change):
            self.report({"WARNING"}, V.STATE["said"])
            return {"CANCELLED"}
        src.pick(context, line, new[0] if new else None)
        return {"FINISHED"}


class FRESING_OT_drive_add_step(bpy.types.Operator):
    """Adds a Drive step for this path at the end of the animation in 6 Animation. Its length is the time the drive takes"""

    bl_idname = "fresing.drive_add_step"
    bl_label = "Add to animation"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return _poll(cls, context, need=True)

    def execute(self, context):
        a, b = DR.add_step(context.scene, DR.active(context.scene))
        self.report({"INFO"}, f"Added to '{a.name}' as its last step ({b.duration:.1f} s): press Build & play")
        return {"FINISHED"}


class FRESING_OT_drive_kind(bpy.types.Operator):
    """Changes how it turns, speeds up and brakes. On land Speed stays as typed. Speed dots and cable run sections set their own
    speeds, within the machine's limits"""

    bl_idname = "fresing.drive_kind"
    bl_label = "Kind of vehicle"
    bl_options = {"REGISTER", "UNDO"}

    kind: StringProperty(options={"SKIP_SAVE"}, description="The kind of vehicle")
    preset: StringProperty(options={"SKIP_SAVE"}, description="The vehicle of that kind")

    @classmethod
    def poll(cls, context):
        return _poll(cls, context, need=True)

    def execute(self, context):
        item = DR.active(context.scene)
        try:
            DR.set_kind(context.scene, item, self.kind, self.preset)
        except ValueError as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        from . import cable_run
        if cable_run.owns(item):
            words = "Cable run uses each section's Speed within the machine's limits. Change it under Cable run."
        else:
            words = (f"Speed is set to {item.speed_shown:g} {DR.unit_of(item)[1]}. "
                     "Speed dots take priority. The vehicle's limits and bends can slow it down.")
        self.report({"INFO"}, words)
        V.redraw()
        return {"FINISHED"}


CLASSES = (FRESING_OT_drive_draw, FRESING_OT_drive_remove, FRESING_OT_drive_thing, FRESING_OT_drive_front, FRESING_OT_drive_here,
           FRESING_OT_drive_add_step, FRESING_OT_drive_kind)
