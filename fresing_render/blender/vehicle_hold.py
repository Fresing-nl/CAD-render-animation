"""A vehicle on the mouse (task 0836g): ``fresing.veh_place`` shows the vehicle of the page on the ground under the mouse, a click puts it
there; ``fresing.veh_line`` asks for the two places of a queue or a row of parking bays.

Nothing is in the project before the click. While it hangs on the mouse it is drawn from its picture's shape; the drawing reads ``RUNNING``, a
plain Python state, never the operator. Beside a road it turns with the lane (until R is pressed)."""
from __future__ import annotations

import math

import bpy
import numpy as np
from mathutils import Vector

from ..core.vehicles import many as M, picture as P, spec as SP
from . import drive_view as V, hover, keep_open as K, ops_vehicles as O, vehicle_ahead, vehicle_pictures as VP, vehicle_sets as S
from .ops_parts import _Base, wait_cursor

RUNNING: dict = {"hold": None}
_DRAW: list = []


def start_soon(idname: str) -> None:
    """After a window's button: its window closes (it lies over the view), then ``idname`` starts in the main view."""
    if bpy.app.background:
        return
    name = idname.partition(".")[2]

    def go():
        from . import editors, ops_setup
        if editors.busy() or ops_setup.busy():
            return .1
        win, area, region = ops_setup.main_view()
        if area is None or region is None:
            return None
        try:
            with bpy.context.temp_override(window=win, area=area, region=region):
                getattr(bpy.ops.fresing, name)("INVOKE_DEFAULT")
        except RuntimeError as exc:
            print("Fresing Render (vehicles):", exc)
        return None
    bpy.app.timers.register(go, first_interval=.35)


class Hold:
    """What hangs on the mouse, without a mouse: ``aim(origin, direction)`` finds the ground, ``at`` = (x, y, z) there."""

    def __init__(self, scene, sp: dict):
        self.scene, self.sp, self.ground = scene.name, sp, S.ground_of(scene)
        self.pts = S.feet(sp)
        self.turn, self.turned = O.PAGE.get("turn", 0.0), False
        self.at, self.frame, self.words, self.mouse, self.area = None, None, "", (0, 0), None
        self.shape = None
        self.shape_of(sp)
        self.lanes = [(n, M.Line(xy)) for r in S.roads(scene) for n, xy, _o in S.lanes(r)]

    def shape_of(self, sp: dict) -> None:
        """What is drawn of it: its picture's shape once that is made, till then only its box."""
        self.sp, a = sp, VP.S["shapes"].get(SP.shape_key(sp))
        self.shape = shaded(a, sp) if a is not None else None

    def change(self, sp: dict) -> None:
        """Another vehicle on the mouse, at the same place (the page, while it stays open)."""
        self.shape_of(sp)
        self.pts = S.feet(sp)

    def box(self) -> np.ndarray:
        return box_lines(self.sp)

    def hit(self, origin, direction) -> bool:
        z = self.ground.ray(origin, direction)
        o, d = np.asarray(origin, float), np.asarray(direction, float)
        if z is None:                                                    # empty air: the floor
            z = self.ground.floor
        if abs(d[2]) < 1e-6 or (z - o[2]) / d[2] <= 0:
            self.at = self.frame = None
            return False
        t = (z - o[2]) / d[2]
        if t * np.linalg.norm(d) > 3000.0:
            self.at = self.frame = None
            return False
        p = o + d * t
        self.at = (float(p[0]), float(p[1]), float(z))
        return True

    def aim(self, origin, direction) -> None:
        if self.shape is None:
            self.shape_of(self.sp)
        if not self.hit(origin, direction):
            return
        x, y, z = self.at
        size = SP.design_of(self.sp).size(self.sp)
        self.words = "Click puts it there · R turns it 15° · Esc stops"
        head = self.turn
        if not self.turned:
            near = min(((ln.nearest((x, y))[1], ln.nearest((x, y))[0], ln) for _n, ln in self.lanes if ln.length > 5), key=lambda r: r[0], default=None)
            if near is not None and near[0] < 2.2:
                a, b = near[2].at(near[1] - 1), near[2].at(near[1] + 1)
                head = math.atan2(b[1] - a[1], b[0] - a[0])
                x, y = near[2].at(near[1])
                self.words = "On the lane · " + self.words
        m = (size.front + size.rear) / 2                                 # its middle hangs on the mouse
        x, y = x - m * math.cos(head), y - m * math.sin(head)
        self.heading, self.place = head, (float(x), float(y))
        self.frame = S.stand(self.ground, self.pts, x, y, head, z)

    def rotate(self, degrees: float) -> None:
        if not self.turned and self.frame is not None:
            self.turn = self.heading
        self.turned = True
        self.turn = (self.turn + math.radians(degrees)) % (2 * math.pi)

    def what(self) -> tuple:
        """The click: what ``vehicle_sets.put`` is asked for."""
        O.PAGE["turn"] = self.heading
        sp = {**self.sp, "seed": O._new_seed()}                          # another number plate, another flash
        if SP.get(sp["kind"]).plates:
            from ..core.vehicles import paint
            sp["plate"] = paint.plate_text(sp["seed"])
        return sp, *self.place, self.heading, self.at[2]

    def put(self, scene):
        """The click where nobody waits (tests)."""
        return S.put(scene, *self.what())


class LineHold(Hold):
    """Two clicks: a queue's gate and tail, or both ends of a row of bays."""

    def __init__(self, scene, ask: dict):
        self.ask, self.points = ask, []
        self.scene, self.ground = scene.name, S.ground_of(scene)
        self.at, self.mouse, self.area, self.frame, self.words = None, (0, 0), None, None, ""

    def aim(self, origin, direction) -> None:
        self.hit(origin, direction)
        first, second = ("the gate: the first one stands there", "where the tail goes") if self.ask["way"] == "QUEUE" else ("where the bays start", "where they end")
        self.words = f"Click {second if self.points else first} · Esc stops"
        got = self.outlines()
        if got and self.ask["way"] == "BAYS":
            self.words = f"{len(got)} bays · " + self.words

    def click(self) -> bool:
        if self.at is None or self.points and math.dist(self.points[-1][:2], self.at[:2]) < .5:
            return False
        self.points.append(self.at)
        return len(self.points) == 2

    def outlines(self) -> list:
        """What is drawn on the ground: the bays, or nothing."""
        q = self.points + ([self.at] if self.at is not None and len(self.points) == 1 else [])
        if len(q) < 2 or self.ask["way"] != "BAYS":
            return []
        a = self.ask
        out = []
        for b in M.bays_beside(q[0][:2], q[1][:2], a["bay"], a["angle"], a["other_side"], a["deep"]):
            c, s = math.cos(b.inward), math.sin(b.inward)
            out.append([(b.x + c * u - s * v, b.y + s * u + c * v, q[0][2] + .05) for u, v in ((0, -b.wide / 2), (b.deep, -b.wide / 2), (b.deep, b.wide / 2), (0, b.wide / 2))])
        return out

    def wishes(self, scene) -> dict:
        p, q = self.points[0], self.points[1]
        line = S.tail_line(scene, p[:2], q[:2]).tolist() if self.ask["way"] == "QUEUE" else [list(p[:2]), list(q[:2])]
        return {**self.ask, "line": [[round(float(c), 3) for c in r] for r in line], "z": round(p[2], 3)}


class _Modal(_Base):
    """What both share. Undo while it hangs on the mouse ends it (``hover``)."""

    thing = "vehicle"

    def begin(self, context, event, h, **kw) -> set:
        h.area = context.area
        self.hold = RUNNING["hold"] = h
        K.begin(self, context, **kw)
        hover.watch(self)
        _draw_on()
        context.window_manager.modal_handler_add(self)
        self._aim(context, event)
        try:
            context.workspace.status_text_set(self.status())
        except (AttributeError, ReferenceError):
            pass
        return {"RUNNING_MODAL"}

    def status(self) -> str:
        return self.bl_label + ": click in the 3D view · Esc stops"

    def refused(self, context) -> str:
        if RUNNING["hold"] is not None or V._busy() or V.STATE["hold"] is not None:
            return "Something else hangs on the mouse: click or press Esc first"
        if context.area is None or context.area.type != "VIEW_3D":
            return "Open a 3D view first"
        return ""

    def _aim(self, context, event) -> None:
        ray = hover._region_ray(context, event)
        h = self.hold
        if ray is None:
            h.at = h.frame = None
            K.flush()                                                    # (a button may be pressed there: the project is whole)
        else:
            h.mouse = (event.mouse_x - ray[0].x, event.mouse_y - ray[0].y)
            h.aim(ray[1], ray[2])
        V.redraw()

    def end(self, context, how: set, stopped: bool = False) -> set:
        try:
            context.workspace.status_text_set(None)
        except (AttributeError, ReferenceError):
            pass
        if stopped:
            K.stopped(self, context)
        self.cancel(context)
        V.redraw()
        return how

    def cancel(self, context):
        K.ended(self, context)
        if RUNNING["hold"] is self.hold:
            RUNNING["hold"] = None
            _draw_off()

    def modal(self, context, event):
        h = self.hold
        if K.over(self):
            return self.end(context, {"CANCELLED"})
        asked = hover.undo_asked(self, event)
        if asked == "key" and not event.shift and K.take_back():             # it was only noted: nothing of the project changes
            V.redraw()
            return {"RUNNING_MODAL"}
        if asked:
            K.undone(self, context, event, asked)
        if asked == "done" or RUNNING["hold"] is not h or context.scene is None or context.scene.name != h.scene:
            return self.end(context, {"CANCELLED"})
        if asked == "key":
            return self.end(context, hover.passed("key"))
        try:
            return self.on(context, event)
        except Exception as exc:  # noqa: BLE001 - never a vehicle stuck on the mouse
            import traceback
            traceback.print_exc()
            self.report({"WARNING"}, f"The {self.thing} was not put down: {exc}")
        return self.end(context, {"CANCELLED"})

    def on(self, context, event):
        h, t = self.hold, event.type
        self.last = event
        if t in {"MOUSEMOVE", "INBETWEEN_MOUSEMOVE"}:
            if t == "MOUSEMOVE":
                K.moved(event)
                self._aim(context, event)
            return {"PASS_THROUGH"} if hover._region_ray(context, event) is None else {"RUNNING_MODAL"}
        if t in {"MIDDLEMOUSE", "WHEELUPMOUSE", "WHEELDOWNMOUSE", "TRACKPADPAN", "TRACKPADZOOM", "TIMER"} or t.startswith(("NDOF", "TIMER")):
            return {"PASS_THROUGH"}
        if event.value != "PRESS":
            return {"RUNNING_MODAL"}
        if t in {"ESC", "RIGHTMOUSE"}:
            return self.end(context, {"CANCELLED"}, stopped=True)
        if t == "R" and hasattr(h, "turned"):
            h.rotate(-15.0 if event.shift else 15.0)
            self._aim(context, event)
        if t == "LEFTMOUSE":
            if hover._region_ray(context, event) is None:                # a button of the panel: not ours
                return {"PASS_THROUGH"}
            self._aim(context, event)
            return self.click(context)
        return {"RUNNING_MODAL"}


class FRESING_OT_veh_place(_Modal, bpy.types.Operator):
    """The vehicle of the page hangs on the mouse: click where it goes. It stands on the ground and leans with it; R turns it, on a road it turns
    with the lane"""
    bl_idname = "fresing.veh_place"
    bl_label = "Place the vehicle"
    bl_options = {"UNDO"}

    def invoke(self, context, event):
        why = self.refused(context)
        p = O.page()
        if why or p is None:
            self.report({"INFO"}, why or "Choose a vehicle first: Add vehicle…")
            return {"CANCELLED"}
        h = Hold(context.scene, dict(p.sp))
        if K.on():
            h.turned = bool(K.S["carry"] and K.S["carry"].get("turned"))
        return self.begin(context, event, h)

    def status(self) -> str:
        return K.words("Place the vehicle: click in the 3D view · R turns it 15°")

    def execute(self, context):
        self.report({"INFO"}, "A vehicle is put down with the mouse in the 3D view")
        return {"CANCELLED"}

    def click(self, context) -> set:
        h = self.hold
        if h.frame is None:
            return {"RUNNING_MODAL"}
        what, turned = h.what(), h.turned
        if K.slow() and not vehicle_ahead.ahead.missing([what[0]], vehicle_ahead.folder()):
            frame, shape, lines, size = h.frame.copy(), h.shape, h.box(), SP.design_of(what[0]).size(what[0])

            def write(ctx) -> None:
                now = RUNNING["hold"]                                    # (its ground leaves the vehicles out: still true)
                _chosen(ctx, S.put(ctx.scene, *what, ground=now.ground if type(now) is Hold else None))
            K.later(context, "Place the vehicle", write, lambda: draw_thing(frame, shape, lines), h.at, size.front - size.rear)
            O.next_one()
            self._aim(context, self.last)
            return {"RUNNING_MODAL"}
        K.waits(self, context)

        def put(op, ctx) -> set:
            with wait_cursor(ctx):
                root = S.put(ctx.scene, *what)
                _chosen(ctx, root)
            if op is not self:                                           # its shape had to be made first: this operator is over
                from .ops_panels import undo_step
                undo_step("Place the vehicle")
            op.report({"INFO"}, f"{root.name} stands there. Change… in {_where()} alters it")
            if K.on():
                O.next_one()
                K.placed(ctx, "fresing.veh_place", {"turned": turned})
            return {"FINISHED"}
        return self.end(context, vehicle_ahead.when_ready(self, context, [what[0]], put))


class FRESING_OT_veh_line(_Modal, bpy.types.Operator):
    """Click two places in the 3D view: the gate and the tail of the queue, or both ends of the line the bays lie along"""
    bl_idname = "fresing.veh_line"
    bl_label = "Where do they stand?"
    bl_options = set()                                                   # ``put_many`` pushes the undo step

    def invoke(self, context, event):
        why = self.refused(context)
        if why or not O.PAGE.get("ask"):
            self.report({"INFO"}, why or "Start with Many at once…")
            return {"CANCELLED"}
        return self.begin(context, event, LineHold(context.scene, O.PAGE["ask"]))

    def execute(self, context):
        self.report({"INFO"}, "The places are clicked in the 3D view")
        return {"CANCELLED"}

    def click(self, context) -> set:
        h = self.hold
        if not h.click():
            return {"RUNNING_MODAL"}
        a, sid = h.wishes(context.scene), O.PAGE.get("ask_sid", "")
        self.end(context, set())
        return O.put_many(self, context, a, sid)


def _chosen(ctx, root) -> None:
    for o in list(ctx.selected_objects):
        o.select_set(False)
    root.select_set(True)
    ctx.view_layer.objects.active = root


def follow_page(p) -> None:
    """Another choice on the page while its vehicle hangs on the mouse (its window stayed open): that one hangs there now."""
    h = RUNNING["hold"]
    if h is None or not hasattr(h, "sp") or p.change or not K.on():       # (a prop or a queue's line has no vehicle to change)
        return
    h.change(dict(p.sp))
    V.redraw()


def _where() -> str:
    from ..core import places
    return places.where("road_vehicles")


# ---- its drawing ------------------------------------------------------------------------------------------------------------------------

def shaded(a: dict, sp: dict) -> tuple:
    """(points, colours) of its light shape, three per triangle."""
    pos = a["V"][a["T"]]
    n = np.cross(pos[:, 1] - pos[:, 0], pos[:, 2] - pos[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
    light = .45 + .4 * np.clip(n @ (.3, .4, .86), 0, 1) + .2 * np.abs(n @ (.8, -.5, .3))
    col = np.clip(P.colours(a, sp) * light[:, None], 0, 1)
    return pos.reshape(-1, 3).astype(np.float32), np.repeat(np.c_[col, np.ones(len(col))], 3, axis=0).astype(np.float32)


def _draw_on() -> None:
    if bpy.app.background or _DRAW:
        return
    add = bpy.types.SpaceView3D.draw_handler_add
    _DRAW.extend((add(_draw_view, (), "WINDOW", "POST_VIEW"), add(_draw_text, (), "WINDOW", "POST_PIXEL")))


def _draw_off() -> None:
    while _DRAW:
        try:
            bpy.types.SpaceView3D.draw_handler_remove(_DRAW.pop(), "WINDOW")
        except ValueError:
            pass


def _mine(ctx):
    h = RUNNING["hold"]
    return h if h is not None and h.area == ctx.area else None


def box_lines(sp: dict) -> np.ndarray:
    """The edges of the room it takes, and an arrow where its front is."""
    z = SP.design_of(sp).size(sp)
    w = z.width / 2
    c = [(x, y, h) for h in (.02, z.height) for x, y in ((z.rear, -w), (z.front, -w), (z.front, w), (z.rear, w))]
    e = [(i, (i + 1) % 4) for i in range(4)] + [(4 + i, 4 + (i + 1) % 4) for i in range(4)] + [(i, i + 4) for i in range(4)]
    f = z.front + .4
    tip = [(f, -.6, .03), (f + 1.4, 0, .03), (f + 1.4, 0, .03), (f, .6, .03), (f, .6, .03), (f, -.6, .03)]
    return np.array([c[i] for q in e for i in q] + tip, np.float32)


def draw_thing(frame, shape, lines) -> None:
    """A thing that is not in the project (yet): its shape and the room it takes."""
    import gpu
    from gpu_extras.batch import batch_for_shader
    gpu.state.blend_set("ALPHA")
    gpu.matrix.push()
    gpu.matrix.multiply_matrix(frame)
    try:
        if shape is not None:
            gpu.state.depth_test_set("LESS_EQUAL")
            gpu.state.depth_mask_set(True)
            sh = gpu.shader.from_builtin("SMOOTH_COLOR")
            batch_for_shader(sh, "TRIS", {"pos": shape[0], "color": shape[1]}).draw(sh)
        sh = gpu.shader.from_builtin("UNIFORM_COLOR")
        gpu.state.depth_mask_set(False)
        gpu.state.depth_test_set("NONE")
        sh.uniform_float("color", (*V._c()["line"][:3], .9))
        batch_for_shader(sh, "LINES", {"pos": lines}).draw(sh)
    finally:
        gpu.state.depth_mask_set(False)
        gpu.state.depth_test_set("NONE")
        gpu.state.blend_set("NONE")
        gpu.matrix.pop()


def _draw_view() -> None:
    ctx = bpy.context
    try:
        h = _mine(ctx)
        if h is None:
            return
        import gpu
        col = V._c()
        gpu.state.blend_set("ALPHA")
        if h.frame is not None:
            draw_thing(h.frame, h.shape, h.box())
        if isinstance(h, LineHold):
            sh = gpu.shader.from_builtin("POLYLINE_UNIFORM_COLOR")
            sh.uniform_float("viewportSize", (ctx.region.width, ctx.region.height))
            pts = [Vector(p) for p in h.points + ([h.at] if h.at is not None else [])]
            for r in h.outlines():
                V._strip(sh, [*r, r[0]], col["line"], 1.4)
            V._strip(sh, pts, col["hot"], 2.0)
            V._dots(pts, col["hot"], 9.0)
    except Exception as exc:  # noqa: BLE001 - a drawing never breaks the view
        V._once("the vehicle on the mouse could not be drawn", exc)
    finally:
        try:
            import gpu
            gpu.state.depth_mask_set(False)
            gpu.state.depth_test_set("NONE")
            gpu.state.blend_set("NONE")
        except Exception:  # noqa: BLE001
            pass


def _draw_text() -> None:
    ctx = bpy.context
    try:
        h = _mine(ctx)
        if h is not None and h.at is not None:
            import gpu
            gpu.state.blend_set("ALPHA")
            V.text_box([h.words], *h.mouse, ctx.region)
            gpu.state.blend_set("NONE")
    except Exception as exc:  # noqa: BLE001
        V._once("the vehicle's words could not be drawn", exc)


CLASSES = (FRESING_OT_veh_place, FRESING_OT_veh_line)


def unregister() -> None:
    _draw_off()
    RUNNING["hold"] = None
