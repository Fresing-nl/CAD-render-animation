"""Drag over the ground (task 0797): the mouse, the keys and the drawing of ``ground_drag.py``.

**The gesture.** With the thing selected, press on it and drag: that is the whole of it (``here=True``). The key sits in
Blender's select tools' own keymaps as a click-drag *without* Shift, Ctrl or Alt (``ops_xviews`` works the same way), so
  - a click still selects, one level deeper at every click (a click-drag starts only after the mouse moved),
  - a drag that starts on empty ground, on anything not selected, on a single part of a locked machine, or with Shift /
    Ctrl held is Blender's box select as before (the event is passed on),
  - the middle mouse and the wheel turn and zoom the view, also while something is dragged.
It takes only what ``ground_drag.what_moves`` gives: the whole machine, a prop, an unlocked subassembly. While the
Exploded views window is open a press belongs to that window's drag.

**From a button or the right-click menu** (``here=False``): the thing comes to the mouse, a click puts it down. A locked part
offers its whole machine there.

Nothing in the project changes before the release: then Place's move once, one undo step.
"""

from __future__ import annotations

import math
import time
import types

import bpy
from bpy.props import BoolProperty, EnumProperty
from bpy_extras import view3d_utils
from mathutils import Vector

from ..core import ground_place as G
from ..core import place as core
from ..core import ground_catch
from ..core import units_text as ut
from . import ground_drag as D
from . import hover, place

SNAP_PX = 14                       # px: it catches on a wall or a neighbour within this
OUTLINED = 40                      # at most this many parts' boxes are drawn
HINT = ("R turns 15° (R 9 0 = 90°) · Ctrl: no catching · type a distance in m · H 0.2 = higher · L: lean or upright · "
        "arrow keys: a step · Page Up / Down: another level · Esc puts it back")
RUNNING: dict = {"op": None}       # the drag that runs (the drawing, tests)
_DRAW: list = []
_KEYMAPS: list = []
DRAG_TOOLS = ("3D View Tool: Select Box", "3D View Tool: Select Lasso")


def _hits(objs, ob) -> bool:
    """Is ``ob`` (what the mouse pressed on) one of the things, or part of one?"""
    from . import build
    names = {o.name for o in objs}
    for up in (build.logical_parent, lambda o: o.parent):
        p, n = ob, 0
        while p is not None and n < 200:
            if p.name in names:
                return True
            p, n = up(p), n + 1
    return any(o.type == "EMPTY" and o.instance_type == "COLLECTION" and o.instance_collection is not None
               and ob.name in o.instance_collection.all_objects for o in objs)


class Hold:
    """What the mouse holds: the drag, what was typed, the view. A plain Python object – Blender frees the operator by
    itself (an error, an undo, another project), and the drawing must never read a freed one."""

    def __init__(self, context, event, objs, point, here: bool):
        from . import vessel_motion
        self.here = here
        self.region, self.rv3d, self.area = context.region, context.region_data, context.area
        self.typing, self.turned, self.base = "", 0.0, 0.0
        self.nudge = Vector((0.0, 0.0))
        self.fixed = None                                          # (x, y) of a typed distance a turn or height came after
        self.mouse = Vector((event.mouse_x, event.mouse_y))
        self.ctrl, self.moved = False, False
        self.flash, self.status, self.shown = "", None, []
        self.box = None
        self.what = D.name_of(objs[0]) + (f" +{len(objs) - 1}" if len(objs) > 1 else "")
        self.scene_name = context.scene.name
        self.rest = vessel_motion.at_rest(context.scene)           # on a moving ship: where things stand on a still sea
        self.rest.__enter__()
        try:
            self.drag = D.Drag(context.scene, objs)
            if point is not None:
                self.drag.take_hold(point)
            self.ties = D.tie_words(D.ties(context.scene, self.drag.thing.names))
        except Exception:
            self.close()
            raise
        self.at = (self.drag.x0, self.drag.y0)

    def close(self) -> None:
        """The drawing, the drag and the still sea end. Safe to call twice."""
        if RUNNING["op"] is self:
            RUNNING["op"] = None
            _draw_off()
        rest, self.rest = self.rest, None
        if rest is not None:
            rest.__exit__(None, None, None)

    # ---- the mouse ----
    def _ray(self):
        co = (self.mouse.x - self.region.x, self.mouse.y - self.region.y)
        return (view3d_utils.region_2d_to_origin_3d(self.region, self.rv3d, co),
                view3d_utils.region_2d_to_vector_3d(self.region, self.rv3d, co))

    def _radius(self) -> float:
        """How far it catches: SNAP_PX pixels, in metres where it stands."""
        p = Vector((self.drag.x, self.drag.y, self.drag.level))
        a = view3d_utils.location_3d_to_region_2d(self.region, self.rv3d, p)
        if a is None:
            return 0.3
        b = view3d_utils.region_2d_to_location_3d(self.region, self.rv3d, a + Vector((SNAP_PX, 0)), p)
        return max(0.02, min(3.0, (b - p).length))

    def follow(self, context) -> None:
        """Stand it where the mouse is now."""
        dr = self.drag
        if self.fixed is not None:                                 # a typed distance holds: the mouse does not change it
            return
        try:
            o, v = self._ray()
        except (ValueError, ReferenceError):
            return
        self.moved = True
        x, y = dr.aim(o, v, self.rv3d.view_rotation @ Vector((0.0, 0.0, -1.0)))
        self.at = (x, y)
        dr.put(x + self.nudge.x, y + self.nudge.y, self.turned, snap=not self.ctrl, radius=self._radius(),
               pointed=lambda: dr.ground.ray(o, v))
        self.say(context)

    def again(self, context) -> None:
        """The same mouse, something typed or chosen."""
        dr = self.drag
        kind = self.typing[:1]
        if self.typing and kind not in ("r", "h"):
            x, y = self._typed_place()
            dr.put(x + self.nudge.x, y + self.nudge.y, self.turned)
        elif self.fixed is not None:
            dr.put(self.fixed[0] + self.nudge.x, self.fixed[1] + self.nudge.y, self.turned)
        elif self.moved:
            dr.put(self.at[0] + self.nudge.x, self.at[1] + self.nudge.y, self.turned, snap=not self.ctrl,
                   radius=self._radius())
        else:
            dr.put(dr.x0 + self.nudge.x, dr.y0 + self.nudge.y, self.turned)
        self.say(context)

    def _typed_place(self) -> tuple:
        dr = self.drag
        try:
            kind, *v = ground_catch.typed(self.typing, (self.at[0] - dr.x0, self.at[1] - dr.y0))
        except Exception:  # noqa: BLE001 - "-" or "2," on its way to a number
            return dr.x, dr.y
        return (dr.x0 + v[0], dr.y0 + v[1]) if kind == "shift" else (dr.x, dr.y)

    # ---- the keys ----
    def key(self, context, t, uni, event) -> bool:
        """A key of the drag's own. True when it was one."""
        dr = self.drag
        if t == "BACK_SPACE":
            if self.typing:
                self.typing = self.typing[:-1]
                if not self.typing:
                    self.fixed = None
                self._read()
                self.again(context)
            return True
        number = uni if uni and uni in "0123456789.,-;" else ""
        letters = uni and uni.lower() in "m\"'fticn " and self.typing and self.typing[-1:] not in ("r", "h")
        if number or letters:
            was = self.typing
            self.typing += uni.lower()
            if self.typing[:1] not in ("r", "h"):
                self.fixed = None
            elif not self._read() and not (letters and self.typing[0] == "h"):     # ("h6f" on its way to "h6ft")
                self.typing = was
                return True
            self.again(context)
            return True
        if t in ("R", "H") and self.typing and self.typing[:1] not in ("r", "h"):
            self.fixed = self._typed_place()
        if t == "R":
            step = -ground_catch.TURN_STEP if event is not None and event.shift else ground_catch.TURN_STEP
            self.base = self.turned                                # digits after it: that many degrees from here
            self.turned += step
            self.typing = "r"
            self.again(context)
            return True
        if t == "H":
            self.typing = "h"
            self.again(context)
            return True
        if t == "L":
            dr.mode = G.FOLLOW if dr.mode == G.UPRIGHT else G.UPRIGHT
            self.again(context)
            return True
        if t in ("PAGE_UP", "PAGE_DOWN"):
            if not dr.other_level(t == "PAGE_UP"):
                self.flash = "Nothing to stand on " + ("above" if t == "PAGE_UP" else "below")
            self.say(context)
            return True
        if t in ("LEFT_ARROW", "RIGHT_ARROW", "UP_ARROW", "DOWN_ARROW"):
            self.nudge += self._arrow(t) * core.size_of(core.STEP_MOVE, context.scene.fresing.place.step_move) / 1000.0
            self.again(context)
            return True
        return False

    def _read(self) -> bool:
        """The typed turn or height, taken over. False when it is no number."""
        t = self.typing
        if t[:1] == "r":
            if t == "r":
                self.turned = self.base + ground_catch.TURN_STEP
                return True
            if t == "r-":
                return True
            try:
                self.turned = self.base + float(t[1:].replace(",", "."))
            except ValueError:
                return False
            return math.isfinite(self.turned)
        if t[:1] == "h":
            from ..core import units
            if t in ("h", "h-"):
                self.drag.offset = 0.0
                return True
            try:
                self.drag.offset = max(-20.0, min(200.0, float(units.read(t[1:], "distance"))))
            except Exception:  # noqa: BLE001
                return t[-1:] in ".,"
            return True
        return True

    def _arrow(self, t) -> Vector:
        """The world axis nearest to that arrow key on the screen."""
        q = self.rv3d.view_rotation
        right, up = q @ Vector((1.0, 0.0, 0.0)), q @ Vector((0.0, 1.0, 0.0))
        if Vector((up.x, up.y)).length < 0.3:                      # a level view: up the screen = away from the viewer
            up = q @ Vector((0.0, 0.0, -1.0))
        v = right if t in ("LEFT_ARROW", "RIGHT_ARROW") else up
        a = Vector((math.copysign(1.0, v.x), 0.0)) if abs(v.x) >= abs(v.y) else Vector((0.0, math.copysign(1.0, v.y)))
        return -a if t in ("LEFT_ARROW", "DOWN_ARROW") else a

    # ---- the words ----
    def lines(self) -> list:
        """What the box beside the mouse says: [text, …], the first line in front."""
        dr = self.drag
        if dr.stand is None:
            return [f"Move the mouse: {self.what} comes along"]
        far = math.hypot(dr.x - dr.x0, dr.y - dr.y0)
        head = f"{ut.m(far, 2)}"
        if self.typing and self.typing[:1] not in ("r", "h"):
            head = f"{self.typing} ({ut.m(far, 2)})"
        if abs(self.turned) > 1e-6:
            head += f" · turned {ut.deg(self.turned, 0)}"
        if self.typing[:1] == "h":
            head += f" · height {self.typing[1:] or '0'}"
        snaps = dr.placed.words
        out = [head + (f" · {snaps}" if snaps else ""), dr.words()]
        flash, self.flash = self.flash, ""
        if flash:
            out.append(flash)
        if self.ties:
            out.append(self.ties)
        return out

    def say(self, context) -> None:
        self.shown = self.lines()
        head = f"{'Drag, let go' if self.here else 'Click'} to put it down"
        text = f"{head} · {HINT}"
        if self.status != text:                  # (Blender redraws the whole window for it: once)
            self.status = text
            try:
                context.workspace.status_text_set(text)
            except (AttributeError, ReferenceError):
                pass
        try:
            self.region.tag_redraw()
        except ReferenceError:
            pass


class FRESING_OT_ground_drag(bpy.types.Operator):
    """Takes hold of what is selected and lets you put it down anywhere: it stands on what is under it (terrain, floor,
    quay, deck). Move the mouse, click to put it down. Quicker: press on the selected thing in the view and drag it"""

    bl_idname = "fresing.ground_drag"
    bl_label = "Drag over the ground"
    bl_options = {"UNDO"}

    here: BoolProperty(options={"HIDDEN", "SKIP_SAVE"},
                       description="Pressed on the thing in the 3D view and dragged: letting go puts it down")

    @classmethod
    def poll(cls, context):
        from . import lock
        if getattr(context.scene, "fresing", None) is None or context.mode != "OBJECT":
            return False
        if lock.ON[0]:
            cls.poll_message_set(lock.MESSAGE)
            return False
        return True

    # ---- start ----
    def invoke(self, context, event):
        if RUNNING["op"] is not None:
            return {"PASS_THROUGH"} if self.here else {"CANCELLED"}
        if self.here:
            return self._invoke_here(context, event)
        objs, _offered, why = D.what_moves(context)
        if not objs:
            self.report({"WARNING"}, why)
            return {"CANCELLED"}
        from . import ops_setup
        win, area, region = ops_setup.main_view(context)
        if area is None or region is None:
            self.report({"WARNING"}, "Open a 3D view first")
            return {"CANCELLED"}
        if context.area != area or context.region != region:       # pressed in a panel or a window: it runs in the view
            with context.temp_override(window=win, screen=win.screen, area=area, region=region):
                r = bpy.ops.fresing.ground_drag("INVOKE_DEFAULT", True)
            return {"FINISHED"} if "FINISHED" in r else {"CANCELLED"}
        return self._start(context, event, objs)

    def _invoke_here(self, context, event):
        """A press in the view and a drag: ours when it is on the selected thing, else Blender's own (a box)."""
        why = self._not_ours(context, event)
        D.STATS["here"] = why or "taken"                           # (tests: why a press was passed on)
        return {"PASS_THROUGH"} if why else self._start(context, event, self.objs, self.point)

    def _not_ours(self, context, event) -> str:
        from . import form_window, ops_xviews
        if context.area is None or context.area.type != "VIEW_3D" or context.region is None \
                or context.region.type != "WINDOW":
            return "not in the 3D view"
        if form_window.is_open(ops_xviews.WINDOW):
            return "the Exploded views window is open"
        self.objs, _offered, why = D.what_moves(context, offer=False)
        if not self.objs:
            return why
        # a click-drag's event stands where the mouse is NOW: after a quick flick that is past a small thing already
        press = types.SimpleNamespace(mouse_x=event.mouse_prev_press_x, mouse_y=event.mouse_prev_press_y)
        ray = hover._region_ray(context, press)
        if ray is None:
            return "not in the 3D view"
        hit, loc, _n, _i, ob, _m = hover.ray(context.scene, context.evaluated_depsgraph_get(), ray[1], ray[2])
        if not hit or ob is None:
            return "pressed on nothing"
        ob = getattr(ob, "original", ob)                           # (not hover.pick: that knows a machine's parts only)
        if not _hits(self.objs, ob):
            return f"pressed on {ob.name}, not on what is selected"
        self.point = Vector(loc)
        return ""

    def _start(self, context, event, objs, point=None):
        try:
            h = Hold(context, event, objs, point, self.here)
        except Exception as exc:  # noqa: BLE001 - nothing is changed yet: say why, leave the project as it is
            if not isinstance(exc, RuntimeError):
                print("Fresing Render (drag over the ground):", exc)
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        self.hold = h
        hover.watch(self)
        RUNNING["op"] = h
        _draw_on()
        try:
            if h.here:
                h.follow(context)
            h.say(context)
        except Exception as exc:  # noqa: BLE001
            return self._failed(context, exc)
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def _failed(self, context, exc):
        """An error while it is held: it goes back where it was, never half a move."""
        import traceback
        traceback.print_exc()
        try:
            self.hold.drag.put_back()
        except Exception:  # noqa: BLE001
            pass
        self.report({"WARNING"}, f"The drag stopped, {self.hold.what} is back where it was: {exc}")
        return self._end(context, {"CANCELLED"})

    # ---- the modal ----
    def modal(self, context, event):
        asked = hover.undo_asked(self, event)
        if asked == "done" or RUNNING["op"] is not self.hold:      # an undo ran, another project: touch nothing
            return self._end(context, {"CANCELLED"})
        try:
            return self._event(context, event, asked)
        except Exception as exc:  # noqa: BLE001
            return self._failed(context, exc)

    def _event(self, context, event, asked):
        h, t = self.hold, event.type
        if asked == "key" or (event.value == "PRESS" and t in ("ESC", "RIGHTMOUSE")):
            h.drag.put_back()
            self.report({"INFO"}, f"{h.what} is back where it was")
            return self._end(context, {"CANCELLED"})
        if t in ("MIDDLEMOUSE", "WHEELUPMOUSE", "WHEELDOWNMOUSE", "TRACKPADPAN", "TRACKPADZOOM", "NDOF_MOTION",
                 "WINDOW_DEACTIVATE") or t.startswith("TIMER"):
            return {"PASS_THROUGH"}
        if t in ("MOUSEMOVE", "INBETWEEN_MOUSEMOVE"):
            if t == "MOUSEMOVE":
                h.mouse = Vector((event.mouse_x, event.mouse_y))
                h.ctrl = event.ctrl
                if not h.typing or h.typing[:1] in ("r", "h"):
                    h.follow(context)
            return {"RUNNING_MODAL"}
        if t in ("LEFT_CTRL", "RIGHT_CTRL"):
            h.ctrl = event.value == "PRESS"
            if not h.typing and h.moved:
                h.follow(context)
            return {"RUNNING_MODAL"}
        if t == "LEFTMOUSE" and event.value == ("RELEASE" if h.here else "PRESS"):
            return self._put_down(context)
        if event.value != "PRESS":
            return {"RUNNING_MODAL"}
        if t in ("RET", "NUMPAD_ENTER"):
            return self._put_down(context)
        h.key(context, t, event.unicode, event)
        return {"RUNNING_MODAL"}

    def _put_down(self, context):
        h = self.hold
        dr = h.drag
        if dr.stand is None:
            h.again(context)
        note = dr.release()
        msg = f"{h.what}: {dr.words()}" + "".join(f" · {x}" for x in (h.ties, note) if x)
        context.scene.fresing.last_message = msg
        place.NOTE[0] = msg
        self.report({"WARNING" if dr.stand.leans > G.LEAN_SAY else "INFO"}, msg)
        return self._end(context, {"FINISHED"})

    def _end(self, context, result):
        self.hold.close()
        try:
            context.workspace.status_text_set(None)
        except (AttributeError, ReferenceError):
            pass
        _redraw(context)
        return result

    def cancel(self, context):
        """Blender took the handler away (another project, the app closes)."""
        h = self.hold
        try:
            if context.scene is not None and context.scene.name == h.scene_name:
                h.drag.put_back()
        except (ReferenceError, AttributeError, KeyError, RuntimeError):
            pass
        h.close()


class FRESING_OT_ground_stand(bpy.types.Operator):
    """Stands what is selected on what is under it, where it is: on its lowest feet, upright or leaning as chosen here.
    Use it after the ground changed (a brush, another workshop, another background): nothing moves by itself"""

    bl_idname = "fresing.ground_stand"
    bl_label = "Stand on it again"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return FRESING_OT_ground_drag.poll.__func__(cls, context)

    def execute(self, context):
        objs, _offered, why = D.what_moves(context)
        if not objs:
            self.report({"WARNING"}, why)
            return {"CANCELLED"}
        from . import vehicle_sets as VS
        still = [o for o in objs if VS.by(o)[0]]
        still = [o for o in still if o not in VS.hands_on(context.scene, still)]
        try:
            up, words, note = D.stand_again(context.scene, objs)
            VS.stood_again(context.scene, still)                    # task 0931: a set's vehicle on changed ground is not changed by hand
        except RuntimeError as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        way = ("" if abs(up) < 0.0005 else
               f" · {ut.mm(abs(up), 0)} {'higher' if up > 0 else 'lower'} than it was")
        msg = f"{D.name_of(objs[0])}: {words}{way}" + (f" · {note}" if note else "")
        context.scene.fresing.last_message = msg
        place.NOTE[0] = msg
        self.report({"INFO"}, msg)
        return {"FINISHED"}


class FRESING_OT_ground_mode(bpy.types.Operator):
    """How this thing stands on a slope. It is kept for this thing; one that stands on the ground already is stood again
    at once"""

    bl_idname = "fresing.ground_mode"
    bl_label = "Upright or leaning"
    bl_options = {"REGISTER", "UNDO"}

    mode: EnumProperty(name="On a slope", default=G.UPRIGHT, options={"SKIP_SAVE"}, items=[
        (G.UPRIGHT, "Stay upright", "It stays straight up: its highest foot decides, the largest gap under it is said", 0),
        (G.FOLLOW, "Follow the ground", "It leans with the ground, so at least three of its feet touch; the way it "
                                        "faces stays", 1)])

    @classmethod
    def poll(cls, context):
        return FRESING_OT_ground_drag.poll.__func__(cls, context)

    @classmethod
    def description(cls, context, properties):
        if properties.mode == G.FOLLOW:
            return ("It leans with the ground, so at least three of its feet touch; the way it faces stays. Things on "
                    "wheels or tracks do this by themselves. Kept for this thing; one that stands already leans at once")
        return ("It stays straight up on a slope: its highest foot decides, and Place says how big the largest gap under "
                "it is. Kept for this thing; one that stands already is set upright at once")

    def execute(self, context):
        objs, _offered, why = D.what_moves(context)
        if not objs:
            self.report({"WARNING"}, why)
            return {"CANCELLED"}
        from . import vessel_motion
        words = ""
        with vessel_motion.at_rest(context.scene):
            stood = [o for o in objs if D.stands_there(o)]         # (one lifted since keeps its place: only the choice)
            for o in objs:
                D.set_mode(o, self.mode)
            try:
                for o in stood:
                    words = " · " + D.stand_again(context.scene, [o])[1]
            except RuntimeError as exc:
                self.report({"WARNING"}, str(exc))
        what = "leans with the ground" if self.mode == G.FOLLOW else "stays upright"
        self.report({"INFO"}, f"{D.name_of(objs[0])} {what}{words}")
        return {"FINISHED"}


# --------------------------------------------------------------------------------------------------- the drawing

def _redraw(context) -> None:
    screen = getattr(context, "screen", None)
    for a in screen.areas if screen is not None else ():
        if a.type == "VIEW_3D":
            a.tag_redraw()


def _draw_on() -> None:
    _draw_off()
    if bpy.app.background:
        return
    V = bpy.types.SpaceView3D
    _DRAW.append(V.draw_handler_add(_draw_view, (), "WINDOW", "POST_VIEW"))
    _DRAW.append(V.draw_handler_add(_draw_text, (), "WINDOW", "POST_PIXEL"))


def _draw_off() -> None:
    while _DRAW:
        try:
            bpy.types.SpaceView3D.draw_handler_remove(_DRAW.pop(), "WINDOW")
        except (ValueError, RuntimeError):
            pass


_EDGES = [(i, i ^ b) for i in range(8) for b in (1, 2, 4) if i < i ^ b]


def _outline(op) -> list:
    """Line points (thing's coordinates) of its biggest parts' boxes – worked out once a drag."""
    got = op.box
    if got is None:
        import numpy as np
        lo, hi = op.drag.thing.boxes
        k = np.argsort(-(hi - lo).prod(axis=1) - 1e-3 * np.linalg.norm(hi - lo, axis=1))[:OUTLINED]
        c = np.stack([np.stack([np.where(i & (1 << a), hi[k, a], lo[k, a]) for a in range(3)], axis=1)
                      for i in range(8)], axis=1)                  # (boxes, 8, 3)
        got = op.box = c[:, np.array(_EDGES).reshape(-1)].reshape(-1, 3)
    return got


def _colours() -> tuple:
    from ..core import colours as C
    from . import ui_colours
    p = ui_colours.palette()
    return C.floats(p.highlight.line), C.floats(p.app.line), p.under


def _draw_view() -> None:
    op = RUNNING["op"]
    if op is None or op.drag.stand is None or bpy.context.area != op.area:
        return
    try:
        import gpu
        import numpy as np
        from gpu_extras.batch import batch_for_shader
        st, dr = op.drag.stand, op.drag
        hi, app, _under = _colours()
        line = gpu.shader.from_builtin("POLYLINE_UNIFORM_COLOR")
        region = bpy.context.region
        line.uniform_float("viewportSize", (region.width, region.height))
        gpu.state.blend_set("ALPHA")

        def draw(pts, col, width):
            line.uniform_float("lineWidth", width)
            line.uniform_float("color", col)
            batch_for_shader(line, "LINES", {"pos": pts}).draw(line)
        if not dr.real:
            p = (_outline(op) @ st.matrix[:3, :3].T + st.matrix[:3, 3]).astype(np.float32)
            draw(p, (0.0, 0.0, 0.0, 0.35), 3.5)                    # its own dark edge: it reads on any view
            draw(p, (*hi, 0.95), 1.5)
        if dr.placed.guides:
            z = dr.level + 0.02
            g = [(a[0], a[1], z) for pair in dr.placed.guides for a in pair]
            draw(g, (0.0, 0.0, 0.0, 0.5), 4.0)
            draw(g, (*app, 1.0), 2.0)
        if len(st.points):
            gpu.state.depth_test_set("NONE")
            dot = gpu.shader.from_builtin("POINT_UNIFORM_COLOR")
            pts = np.unique(np.round(st.points, 2), axis=0)[:200].astype(np.float32)
            for size, col in ((9.0, (0.0, 0.0, 0.0, 0.6)), (6.0, (*app, 1.0))):
                gpu.state.point_size_set(size)
                dot.uniform_float("color", col)
                batch_for_shader(dot, "POINTS", {"pos": pts}).draw(dot)
        gpu.state.blend_set("NONE")
    except Exception as exc:  # noqa: BLE001 - a drawing must never stop the drag
        D.STATS["draw_error"] = str(exc)


def _draw_text() -> None:
    op = RUNNING["op"]
    if op is None or not op.shown or bpy.context.area != op.area:
        return
    try:
        import blf
        import gpu
        from gpu_extras.batch import batch_for_shader
        region = bpy.context.region
        scale = bpy.context.preferences.system.ui_scale or 1.0
        blf.size(0, 13 * scale)
        pad, step = 6 * scale, 18 * scale
        w = max(blf.dimensions(0, t)[0] for t in op.shown)
        h = step * len(op.shown)
        x = min(op.mouse.x - region.x + 22 * scale, region.width - w - 2 * pad)
        y = op.mouse.y - region.y - 28 * scale
        if y - h < pad:
            y = op.mouse.y - region.y + h + 16 * scale
        x = max(pad, x)
        box = [(x - pad, y + step * 0.8), (x + w + pad, y + step * 0.8), (x + w + pad, y - h + step * 0.6),
               (x - pad, y - h + step * 0.6)]
        flat = gpu.shader.from_builtin("UNIFORM_COLOR")
        gpu.state.blend_set("ALPHA")
        flat.uniform_float("color", hover.DARK)
        batch_for_shader(flat, "TRI_FAN", {"pos": box}).draw(flat)
        lean = op.drag.stand is not None and op.drag.stand.leans > G.LEAN_SAY
        for i, t in enumerate(op.shown):
            blf.color(0, *((1.0, 0.75, 0.25, 1.0) if lean and i == 1 else (1.0, 1.0, 1.0, 1.0)))
            blf.position(0, x, y - i * step, 0)
            blf.draw(0, t)
        gpu.state.blend_set("NONE")
    except Exception as exc:  # noqa: BLE001
        D.STATS["draw_error"] = str(exc)


# ------------------------------------------------------------------------- "the ground under it changed": a quiet look

_ASK: dict = {"name": None, "gen": None, "due": 0.0}
LOOK_S = 0.6                       # s after the last change


def selected(ob):
    """Prepare a whole large machine even with Place folded."""
    if bpy.app.background or not ob or not ob.select_get() or len(bpy.data.objects) < D.REAL_FILE:
        return
    from . import build
    root = build.model_root_of(ob)
    if root is not None and root.select_get():
        ask(root)


def _large(ob):
    from . import build
    return bool(ob.get(build.PROP_ROOT)) and len(bpy.data.objects) >= D.REAL_FILE


def ask(ob) -> None:
    """Place draws this thing: look (in a quiet moment, never in the drawing) whether its ground changed."""
    if ob is None:
        return
    d = D.stored(ob)
    if not d.get("at") and (d.get("mode") or ob.name in D.MODE) and not _large(ob):
        return
    gen = hover._B["gen"]
    if _ASK["name"] == ob.name and _ASK["gen"] == gen:
        return
    _ASK.update(name=ob.name, gen=gen, due=time.monotonic() + LOOK_S, work=None)
    if not bpy.app.timers.is_registered(_look):
        bpy.app.timers.register(_look, first_interval=LOOK_S)


def _look():
    left = _ASK["due"] - time.monotonic()
    if left > 0.01:
        return left
    scene = getattr(bpy.context, "scene", None)
    ob = scene.objects.get(_ASK["name"] or "") if scene is not None else None
    if ob is None or (_ASK.get("work") is not None and _ASK["gen"] != hover._B["gen"]):
        _ASK.update(gen=None, work=None)
        return None
    from . import vessel_motion
    screen = getattr(bpy.context, "screen", None)
    if RUNNING["op"] is not None or getattr(screen, "is_animation_playing", False) or _busy(scene):
        _ASK.update(gen=None, work=None)                             # asked again at the next drawing
        return None
    was = D.changed(scene, ob), D.MODE.get(ob.name)
    try:
        if _large(ob):
            from . import hide_later
            if not hide_later.rested(.25):
                return .25
            if _ASK.get("work") is None:
                _ASK.update(work=D.prepare(scene, ob), gen=hover._B["gen"], was=was)
            try:
                next(_ASK["work"])
                return .01
            except StopIteration:
                _ASK["work"] = None
                if not D._READY:
                    _ASK["gen"] = None
                    return None
                was = _ASK["was"]
        with vessel_motion.at_rest(scene):
            if not D.stored(ob).get("mode") and not _large(ob):
                D.find_mode(scene, ob)
            now = D.changed(scene, ob, look=True), D.MODE.get(ob.name)
    except Exception as exc:  # noqa: BLE001 - a look never disturbs the work
        _ASK["work"] = None
        print("Fresing Render (the ground under it):", exc)
        return None
    _ASK["gen"] = hover._B["gen"]
    if now != was:
        for w in bpy.context.window_manager.windows:
            for a in w.screen.areas:
                if a.type == "VIEW_3D":
                    a.tag_redraw()
    return None


def _busy(scene) -> bool:
    from . import queue
    try:
        return bool(queue.busy_job(scene))
    except Exception:  # noqa: BLE001
        return False


# --------------------------------------------------------------------------------------------------- the keys

def _add_keys() -> None:
    wm = bpy.context.window_manager
    kc = wm.keyconfigs.addon if wm is not None else None
    if kc is None or bpy.app.background:
        return
    _remove_keys()
    for name in DRAG_TOOLS:
        km = kc.keymaps.new(name=name, space_type="VIEW_3D", region_type="WINDOW", tool=True)
        kmi = km.keymap_items.new(FRESING_OT_ground_drag.bl_idname, "LEFTMOUSE", "CLICK_DRAG", head=True)
        kmi.properties.here = True
        _KEYMAPS.append((km, kmi))


def _remove_keys() -> None:
    for km, kmi in _KEYMAPS:
        try:
            km.keymap_items.remove(kmi)
        except (RuntimeError, ReferenceError):
            pass
    _KEYMAPS.clear()


@bpy.app.handlers.persistent
def _on_load(_dummy=None):
    if RUNNING["op"] is not None:
        RUNNING["op"].close()
    _draw_off()
    _ASK.update(name=None, gen=None, work=None)
    D.forget()


CLASSES = (FRESING_OT_ground_drag, FRESING_OT_ground_stand, FRESING_OT_ground_mode)


def register() -> None:
    if _on_load not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(_on_load)
    _add_keys()


def unregister() -> None:
    _remove_keys()
    _draw_off()
    if bpy.app.timers.is_registered(_look):
        bpy.app.timers.unregister(_look)
    _ASK.update(name=None, gen=None, work=None)
    D.forget()
    if _on_load in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(_on_load)
