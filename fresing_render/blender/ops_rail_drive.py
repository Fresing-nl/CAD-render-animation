"""The buttons of trains on tracks (task 0905e2): put one down with a click, send it along the track with clicks, the right-click menu of its way,
turn it round, take it out, add it to the animation. The work: ``rail_drive.py``, ``rail_drive_view.py``."""

from __future__ import annotations

import math
from dataclasses import replace

import bpy
import numpy as np
from bpy.props import BoolProperty, EnumProperty

from ..core import rail_drive as R
from ..core.drive import length_text
from ..core.rail_net import Place
from . import drive_view as V
from . import hover
from . import rail_drive as T
from . import rail_drive_view as TV
from .ops_drive import NEAR_PX

NODE_PX = 14                         # px: a click this near a turnout on its way means the turnout


def _poll(cls, context, need: bool = False) -> bool:
    from . import lock, rails
    if getattr(context.scene, "fresing", None) is None or context.mode != "OBJECT":
        return False
    if lock.ON[0]:
        cls.poll_message_set(lock.MESSAGE)
        return False
    if not rails.text(context.scene):
        cls.poll_message_set("Draw tracks first: Fresing > Surroundings maker… > Outdoor > Railway tracks")
        return False
    if need and T.active(context.scene) is None:
        cls.poll_message_set("Put a train on the track first")
        return False
    return True


# ------------------------------------------------------------------------------------------------- one click tool

class _Tool:
    """Plain Python state, read by ``drive_view``'s drawing."""
    line = None

    def __init__(self, context, area, region):
        self.scene, self.area, self.region = context.scene, area, region
        self.w = T.worked(self.scene)
        self.on, self.mouse, self.last = None, None, None

    def aim(self, m) -> None:
        self.mouse = m
        rv3d = V.rv3d_of(self.area)
        was = self.on
        self.on = TV.pointed(self.w, *TV.ray(self.region, rv3d, m), TV.reach(self.region, rv3d))
        if (was and was[:2]) != (self.on and self.on[:2]):
            self.show()

    def show(self) -> None: ...

    def words(self) -> list: return []


class PutTool(_Tool):
    """Where the train's front will stand, its whole length drawn on the track."""

    def __init__(self, context, area, region, train, name: str):
        super().__init__(context, area, region)
        self.train, self.name, self.way, self.place, self.why = train, name, 1, None, ""
        self.show()

    def show(self) -> None:
        self.place, self.why, self.line = None, "", None
        if self.on is None:
            return
        try:
            self.place = T.settled(self.w, self.train, Place(self.on[0], self.on[1], self.way))
            q = R.drive(self.w, R.Trip(at=self.place), self.train).stretches[0]
        except ValueError as exc:
            self.why = str(exc)
            return
        ride = type("Stands", (), {"train": self.train, "worked": self.w})
        self.line = V.Line("put", TV.outline_at(ride, q, q.a), [V.Dot(("at",), "stop", TV.spot(self.w, self.place.track, self.place.m), 0.0)],
                           True, self.name, heads=False)

    def words(self) -> list:
        if self.why:
            return [self.why]
        head = f"{self.name}: {length_text(self.train.length)}"
        return [head, "Click where its front stands · R turns it round"] if self.place is not None else [head, "Click on a track"]


class SendTool(_Tool):
    """The train goes to the places that are clicked; the way to the one under the mouse shows meanwhile."""

    def __init__(self, context, area, region, item=None):
        super().__init__(context, area, region)
        self.item_name, self.trip, self.train = "", None, None
        self.before: list = []                             # the trips before each click: Backspace
        self.ride = self.node = None
        self.why = ""
        self.set = []                                      # the turnouts on its way: (id, place in the world)
        if item is not None:
            self.take(item)
        self.show()

    def take(self, item) -> None:
        if item.plays == "HAND":
            item.plays = "TRIP"
        self.item_name, self.trip, self.train = item.name, T.read(item), T.train_of(self.scene, item)
        self.ways()

    def ways(self) -> None:
        self.ride = R.drive(self.w, self.trip, self.train)
        self.set = [(n, TV.spot(self.w, q.track, q.m)) for n, q in TV.choices(self.w, self.ride).items()]
        self.show()

    def aim(self, m) -> None:
        was, self.node = self.node, None
        if self.set:
            px = V.pixels(self.region, V.rv3d_of(self.area), [p for _n, p in self.set])
            e = np.hypot(*(px - np.asarray(m, float)).T)
            e = np.where(np.isfinite(e), e, np.inf)
            i = int(np.argmin(e))
            self.node = self.set[i][0] if e[i] <= NODE_PX * V._scale() else None
        super().aim(m)
        if was != self.node:
            self.show()

    def goal(self) -> R.Goal | None:
        return R.Goal(self.on[0], self.on[1]) if self.on is not None else None

    def show(self) -> None:
        self.why = ""
        if self.trip is None:
            self.line = None
            return
        ride, trip = self.ride, self.trip
        if self.on is not None and self.node is None:
            try:
                new = replace(trip, goals=(*trip.goals, self.goal()))
                ride, trip = R.drive(self.w, new, self.train), new
            except ValueError as exc:
                self.why = str(exc)
        self.line = TV.make_line(self.scene, self.item_name, ride, trip)
        if len(self.line.way) < 2:
            self.line.way = np.repeat(np.array([TV.spot(self.w, trip.at.track, trip.at.m)]), 2, 0)

    def words(self) -> list:
        if self.trip is None:
            return ["Click the train that goes"]
        if self.node is not None:
            return [self.w.name(self.node), "Click: the other way"]
        if self.why:
            return [self.why]
        n = len(self.trip.goals)
        end = "Enter ends it" if n else "Esc stops"
        if self.on is None:
            return [f"{self.item_name}: click on a track where it goes", end]
        return [f"{self.item_name}: {self.line.foot}", ("Click: stop here · " if n else "Click: it goes here · ") + end]

    def click(self) -> None:
        if self.node is not None:
            new = R.other_way(self.w, self.trip, self.node, self.train)
        elif self.on is None:
            raise ValueError("Click on a track")
        else:
            new = replace(self.trip, goals=(*self.trip.goals, self.goal()))
        R.drive(self.w, new, self.train)
        self.before.append(self.trip)
        self.trip = new
        self.ways()

    def back(self) -> None:
        if self.before:
            self.trip = self.before.pop()
        elif self.trip is not None and self.trip.goals:    # (what it had already)
            goals = self.trip.goals[:-1]
            while goals and goals[-1].through:
                goals = goals[:-1]
            self.trip = replace(self.trip, goals=goals)
        if self.trip is not None:
            self.ways()


class _Click:
    """What the two click operators share: they run in the main view."""
    bl_options = set()                       # no UNDO: their end pushes one step (task 0565)

    @classmethod
    def poll(cls, context):
        return _poll(cls, context)

    def invoke(self, context, event):
        if V.STATE["tool"] is not None or V.STATE["hold"] is not None:
            return {"CANCELLED"}
        win, area, region = V.view(context)
        if area is None or region is None:
            self.report({"WARNING"}, "Open a 3D view first")
            return {"CANCELLED"}
        if context.area != area or context.region != region:       # pressed in a panel: it runs in the view
            with context.temp_override(window=win, area=area, region=region):
                r = getattr(bpy.ops.fresing, type(self).__name__.partition("_OT_")[2])("INVOKE_DEFAULT", True)
            return {"FINISHED"} if "FINISHED" in r else {"CANCELLED"}
        try:
            self.tool = self._tool(context, area, region)
        except (ValueError, RuntimeError, KeyError) as exc:
            self.report({"WARNING"}, str(exc.args[0]) if exc.args else "It cannot go there")
            return {"CANCELLED"}
        V._forget()
        V.STATE["tool"] = self.tool
        hover.watch(self)
        self._said(context, self.WORDS)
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
        tl, t, press = self.tool, event.type, event.value == "PRESS"
        try:
            if press and t in {"ESC", "RIGHTMOUSE"}:
                return self._end(context, {"CANCELLED"})
            if t in {"MOUSEMOVE", "LEFTMOUSE"}:
                m = (event.mouse_x - tl.region.x, event.mouse_y - tl.region.y)
                if t == "MOUSEMOVE":
                    V.STATE["mouse"] = m
                    tl.aim(m)
                    V.redraw()
                    return {"PASS_THROUGH"}
                if not (0 <= m[0] < tl.region.width and 0 <= m[1] < tl.region.height):
                    return {"PASS_THROUGH"}                        # a button beside the view
                if not (press or event.value == "DOUBLE_CLICK") or tl.last is not None and math.dist(tl.last, m) < NEAR_PX:
                    return {"RUNNING_MODAL"}
                V.say("")
                tl.aim(m)
                tl.last = m
                return self._click(context, m)
            if t in {"MIDDLEMOUSE", "WHEELUPMOUSE", "WHEELDOWNMOUSE", "TRACKPADPAN", "TRACKPADZOOM"} or t.startswith(("NDOF", "TIMER")):
                return {"PASS_THROUGH"}
            if press or asked == "key":
                return self._key(context, "BACK_SPACE" if asked == "key" else t)
        except (ValueError, RuntimeError) as exc:
            V.say(exc, bad=True)
            V.redraw()
        except Exception as exc:  # noqa: BLE001 - nothing is written before the end
            print("Fresing Render (trains):", exc)
            self.report({"WARNING"}, f"It was stopped: {exc}")
            return self._end(context, {"CANCELLED"})
        return {"RUNNING_MODAL"}


class FRESING_OT_train_put(_Click, bpy.types.Operator):
    """Puts the picked train on a track: click where its front stands, R turns it round. It comes with bogies and wheels that turn, ready to go"""

    bl_idname = "fresing.train_put"
    bl_label = "Put a train on the track"
    WORDS = "Click on a track where the train's front stands · R: turn it round · Esc: stop"

    def _tool(self, context, area, region):
        from ..core.vehicles import consist
        s = context.scene.fresing
        cars = T.ready_cars(s.train_kind, s.train_wagons)
        train = R.train_of(consist.write({"fmt": consist.FORMAT, "cars": cars}))
        return PutTool(context, area, region, train, next(r[1] for r in T.READY if r[0] == s.train_kind))

    def _key(self, context, t):
        if t == "R":
            self.tool.way *= -1
            self.tool.show()
            V.redraw()
        return {"RUNNING_MODAL"}

    def _click(self, context, m):
        tl = self.tool
        if tl.place is None:
            raise ValueError(tl.why or "Click on a track")
        place, s = tl.place, context.scene.fresing
        cars = T.ready_cars(s.train_kind, s.train_wagons)
        self._end(context, {"FINISHED"})
        from . import vehicle_ahead
        scene_name = context.scene.name

        def do(op, ctx):
            return put_now(op, ctx, scene_name, cars, place)
        done = vehicle_ahead.when_ready(self, context, [c["v"] for c in cars], do, "train", parts=True)
        return done if "FINISHED" in done else {"CANCELLED"}


def put_now(op, context, scene_name: str, cars: list, place):
    scene = bpy.data.scenes.get(scene_name)
    if scene is None:
        return {"CANCELLED"}
    try:
        it = T.put(scene, cars, place)
    except (ValueError, RuntimeError, KeyError) as exc:
        op.report({"WARNING"}, str(exc.args[0]) if exc.args else "The train could not be put there")
        return {"CANCELLED"}
    select(context, T.cars(scene, it)[0])
    show(context)
    from .ops_panels import undo_step
    undo_step("Put a train on the track")
    op.report({"INFO"}, f"{it.name} stands on the track. Press Send it… and click where it goes")
    return {"FINISHED"}


def select(context, ob) -> None:
    vl = context.view_layer
    for o in list(context.selected_objects):
        o.select_set(False)
    try:
        ob.select_set(True)
        vl.objects.active = ob
    except RuntimeError:                                   # (not in this view layer)
        pass


def show(context) -> None:
    """The part of the panel with the trains stands open."""
    from . import panels, ui
    ui.fold_set("trains", True)
    panels.open_to("FRESING_PT_drive")
    V.redraw()


class FRESING_OT_train_send(_Click, bpy.types.Operator):
    """Sends a train along the tracks: click the train, then where it goes. The way and the turnouts come by themselves; more clicks are more stops, a click
    on a turnout on its way takes the other way. Enter ends it, and it is in the animation. Your own crane or machine on rails goes the same way"""

    bl_idname = "fresing.train_send"
    bl_label = "Send it along the track"
    WORDS = "Click the train, then the track where it goes · more clicks: more stops · on a turnout: the other way · Backspace: last click · Enter: done · Esc: stop"

    def _tool(self, context, area, region):
        self.new = False
        scene, ob = context.scene, context.view_layer.objects.active
        item = T.of_object(scene, ob) if ob is not None and ob.select_get() else None
        return SendTool(context, area, region, item)

    def _key(self, context, t):
        if t == "BACK_SPACE":
            self.tool.back()
            self.tool.last = None
            V.redraw()
        elif t in {"RET", "NUMPAD_ENTER"}:
            tl = self.tool
            if tl.trip is None or not tl.trip.goals:
                raise ValueError("Click where it goes first")
            return self._done(context)
        return {"RUNNING_MODAL"}

    def _click(self, context, m):
        tl = self.tool
        if tl.trip is None:
            tl.last = None                                 # (the next click may be close by)
            item = self._pick(context, m)
            tl.take(item)
            T.pick(context.scene, item)
            tl.aim(m)
        else:
            tl.click()
        V.redraw()
        return {"RUNNING_MODAL"}

    def _pick(self, context, m):
        scene, tl = context.scene, self.tool
        o, d = TV.ray(tl.region, V.rv3d_of(tl.area), m)
        ok, _p, _n, _i, ob, _m = hover.ray(scene, context.evaluated_depsgraph_get(), tuple(o), tuple(d))
        ob = getattr(ob, "original", ob) if ok else None
        if ob is None:
            raise ValueError("Click the train that goes")
        n = len(T.items(scene))
        T.NOTE[0] = ""
        try:
            item = T.take(scene, ob)
        except ValueError:
            if tl.on is None:
                raise
            item = T.take(scene, ob, Place(tl.on[0], tl.on[1], 1))
        self.new = len(T.items(scene)) > n
        if T.NOTE[0]:
            self.report({"INFO"}, T.NOTE[0])
        return item

    def _end(self, context, how):
        if "CANCELLED" in how and getattr(self, "new", False):     # Esc after a new one was clicked: it stands on its track, as a step of its own
            self.new = False
            from .ops_panels import undo_step
            undo_step("Take a train")
        return super()._end(context, how)

    def _done(self, context):
        tl, scene = self.tool, context.scene
        item = T.get(scene, tl.item_name)
        if item is None:
            return self._end(context, {"CANCELLED"})
        T.write(scene, item, tl.trip)
        a, _b = T.add_step(scene, item)
        self.new = False
        T.pick(scene, item, len(tl.trip.goals) - 1)
        show(context)
        from .ops_panels import undo_step
        undo_step("Send a train")
        notes = T.ride_of(scene, item).notes
        self.report({"INFO"}, f"{item.name}: {T.summary(scene, item)}. It is in '{a.name}': press Build & play" + (f". {notes[0]}" if notes else ""))
        return self._end(context, {"FINISHED"})


# ------------------------------------------------------------------------------------------------- the other buttons

HERE = [("STOP", "Stop here", "It stops at this place; the wheel over the dot changes how long it stands", 0),
        ("GO", "Go on without a stop", "It runs on through this place", 1),
        ("OTHER", "The other way", "It takes the other way at this turnout and still gets to its stops", 2),
        ("DELETE", "Delete it", "Takes this stop away", 3)]


class FRESING_OT_train_here(bpy.types.Operator):
    """Changes a train's way at the place that was clicked with the right mouse button, or its picked stop"""

    bl_idname = "fresing.train_here"
    bl_label = "Change its way here"
    bl_options = set()                       # no UNDO: ``drive_view.edit`` pushes the step

    what: EnumProperty(name="What", items=HERE, options={"SKIP_SAVE"}, description="What happens at this place")
    picked: BoolProperty(options={"HIDDEN", "SKIP_SAVE"}, description="Works on the stop picked in the panel")

    @classmethod
    def poll(cls, context):
        return _poll(cls, context, need=True)

    @classmethod
    def description(cls, context, properties):
        return next(i[2] for i in HERE if i[0] == properties.what)

    def execute(self, context):
        if self.picked:
            item = T.active(context.scene)
            ln = TV.line_of(context.scene, item)
            dot = next((d for d in ln.dots if d.id == ("goal", item.goal)), None) if ln is not None else None
            at = (TV.SOURCE, ln, dot, dot.row) if dot is not None else None
        else:
            at, V.STATE["menu"] = V.STATE["menu"], None
        if at is None or not at[1].key.startswith("train:"):
            self.report({"WARNING"}, "Click one of its stops in the view first" if self.picked else "Right-click a train's way in the view first")
            return {"CANCELLED"}
        src, line, dot, row = at
        what, new = self.what, []

        def change(w):
            if what == "DELETE":
                w.delete(dot)
            elif what == "OTHER":
                w.other(dot)
            else:
                new.append(w.stop(dot, row, what == "STOP"))
        if not V.edit(context, src, line, change):
            self.report({"WARNING"}, V.STATE["said"])
            return {"CANCELLED"}
        T.pick(context.scene, src._item(context, line), new[0].id[1] if new and new[0] is not None else -1)
        return {"FINISHED"}


class _Button:
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return _poll(cls, context, need=True)

    def execute(self, context):
        try:
            said = self.do(context.scene, T.active(context.scene))
        except (ValueError, RuntimeError, KeyError) as exc:
            self.report({"WARNING"}, str(exc.args[0]) if exc.args else "It cannot be done")
            return {"CANCELLED"}
        if said:
            self.report({"INFO"}, said)
        V.redraw()
        return {"FINISHED"}


class FRESING_OT_train_turn(_Button, bpy.types.Operator):
    """The train looks the other way from now on: its front stands where its rear stood. Its stops stay"""
    bl_idname = "fresing.train_turn"
    bl_label = "Turn it round"

    def do(self, scene, item):
        T.turn_round(scene, item)


class FRESING_OT_train_add_step(_Button, bpy.types.Operator):
    """Adds a Train step for this train to the animation in 6 Animation. Several trains run side by side. Then press Build & play"""
    bl_idname = "fresing.train_add_step"
    bl_label = "Add to animation"

    def do(self, scene, item):
        a, b = T.add_step(scene, item)
        return f"{item.name} is in '{a.name}' ({b.duration:.1f} s): press Build & play"


class FRESING_OT_train_remove(_Button, bpy.types.Operator):
    """Takes the picked train out of the list with where it goes. A model of your own stays; the app's train goes with it, unless you hold Shift"""
    bl_idname = "fresing.train_remove"
    bl_label = "Remove train"

    keep: BoolProperty(name="Leave its vehicles standing", options={"SKIP_SAVE"}, description="The vehicles stay where they stand; only the way they go is taken away")

    def invoke(self, context, event):
        self.keep = event.shift
        return self.execute(context)

    def do(self, scene, item):
        T.remove(scene, item, vehicles_too=not self.keep)


CLASSES = (FRESING_OT_train_put, FRESING_OT_train_send, FRESING_OT_train_here, FRESING_OT_train_turn, FRESING_OT_train_add_step, FRESING_OT_train_remove)
