"""Taking hold of a building in the Surroundings maker's view (task 0630b; design ``tasks/0756/MOVE.md``, gestures A
and B). **No button first:** the building under the mouse is outlined, press and drag moves it, a click picks it.

* While it moves, **only a light form follows the mouse** (``core/site_move.form``: its outer faces to the eaves, its
  doors and aprons): one GPU batch drawn with one matrix – the scene is not touched, so it is as quick with 25,000
  objects as with none. The walls, roof, aprons, doors and the ground are made ONCE, at the release
  (``maker_site.move``), with one undo step.
* ``R`` turns 15° (Shift+R back), ``R`` then a number = that many degrees; a typed number + Enter = an exact distance
  along the drag, "-6; 0" a shift; it catches on the other buildings, the yards and the road (``Grab.place``; Ctrl =
  no catching); Esc or a right click puts it back.
* The **picked** building has a ring with a round knob (drag it: turn) and two arrows (drag one: straight along).
* The machine's building takes the machine along.

``Hold`` is that state for one drag; three tools use it: the grab here, ``fresing.site_add`` (a new building's form
before the click) and ``fresing.ws_pick`` (the Workshop tab's Pick: press on a wall or in a room). The two operators
the keymap starts are no Fresing buttons (``frmaker.*``: never counted, never in the Client view's list – the grab
refuses there itself); nothing is registered in a background run.
"""

from __future__ import annotations

import dataclasses
import math
import time

import bpy

from ..core import site_move as M
from ..core import workshop_site as S
from . import maker_site as MS
from . import maker_window

SNAP_PX = 12                     # a wall, a yard's edge, the road this near the mouse's place catches (pixels)
CLICK_PX = 4                     # less than this between press and release = a click
HANDLE_PX = 13                   # the ring's knob and the arrows are taken hold of this near (pixels)
EYE_OVER = 3.0                   # m: the eye this far above the point taken hold of: the drag runs on its height
LIGHT = (0.35, 0.75, 1.0)        # the form that follows (blue), a picked building's ring
BAD = (1.0, 0.25, 0.2)           # … on another building or off the terrain
WARM = (1.0, 0.55, 0.1)          # what it caught on, the outline under the mouse
WHITE = (1.0, 1.0, 1.0)

STATE: dict = {"hover": "", "hold": None, "mine": "", "mouse": (0, 0)}      # building id under the mouse, the drag
TIMES: dict = {"follow": [], "put": 0.0, "hover": []}                       # seconds (tests, the PC check)
_GPU: dict = {}
_H: list = []
_KEYS: list = []
HOVER_WORDS = "Press and drag to move the {name} · click to pick it"
DRAG_WORDS = "R turns it 15° · type a distance + Enter · Ctrl: no catching · Esc puts it back"


def _show(v: float, kind: str = "distance") -> str:
    return MS._show(v, kind)


def _lock_on() -> bool:
    try:
        from . import lock
        return bool(lock.ON[0])
    except Exception:  # noqa: BLE001
        return False


# --------------------------------------------------------------------------------------------- the mouse in the view

def _spot(event, area):
    """(region, region 3D, x, y) of the mouse in the maker's view, or None (outside it, over the page)."""
    region = maker_window.view_region(area)
    if region is None:
        return None
    x, y = event.mouse_x - region.x, event.mouse_y - region.y
    if not (0 <= x < region.width and 0 <= y < region.height):
        return None
    for r in area.regions:
        if r.type in {"TOOLS", "HEADER", "TOOL_HEADER", "UI"} and r.width > 1 and r.height > 1 \
                and r.x <= event.mouse_x < r.x + r.width and r.y <= event.mouse_y < r.y + r.height:
            return None
    return region, area.spaces.active.region_3d, x, y


def _ray(spot):
    from bpy_extras.view3d_utils import region_2d_to_origin_3d, region_2d_to_vector_3d
    region, rv, x, y = spot
    return tuple(region_2d_to_origin_3d(region, rv, (x, y))), tuple(region_2d_to_vector_3d(region, rv, (x, y)))


def _on_plane(ray, z: float):
    o, d = ray
    if abs(d[2]) < 1e-9:
        return None
    k = (z - o[2]) / d[2]
    return (o[0] + k * d[0], o[1] + k * d[1]) if k > 0 else None


def metres_per_px(area, p) -> float:
    """How many metres one pixel is at the point ``p``."""
    from bpy_extras.view3d_utils import location_3d_to_region_2d, region_2d_to_location_3d
    from mathutils import Vector
    region = maker_window.view_region(area)
    rv = area.spaces.active.region_3d
    p = Vector(p)
    q = location_3d_to_region_2d(region, rv, p)
    if q is None:
        return 0.05
    return (region_2d_to_location_3d(region, rv, (q.x + 1.0, q.y), p)
            - region_2d_to_location_3d(region, rv, (q.x, q.y), p)).length


def _pixel(area, p):
    from bpy_extras.view3d_utils import location_3d_to_region_2d
    from mathutils import Vector
    return location_3d_to_region_2d(maker_window.view_region(area), area.spaces.active.region_3d, Vector(p))


def under(scene, ray):
    """(building, distance along the ray) the mouse's ray meets first, or None."""
    return M.ray_building([(b, MS.form(scene, b)) for b in MS.buildings(scene)], *ray)


# ------------------------------------------------------------------------------------ the picked building's handles

def handles(b, t=None) -> dict:
    """Where the picked building's ring, knob and arrows are: {"ring": points, "knob": p, "x": (a, b), "y": (a, b)}
    (world metres; on the ground ``t`` where it rises over the floor, so a hill does not hide them)."""
    mx, my = b.middle
    r = max((math.hypot(x - mx, y - my) for p in b.polys for x, y in p), default=3.0) + 1.0
    a = math.radians(MS.direction(b))

    def on(x, y):
        z = b.level + 0.2
        return x, y, (max(z, float(t.height(x, y)) + 0.6) if t is not None else z)
    ring = [on(mx + r * math.cos(k * math.tau / 72), my + r * math.sin(k * math.tau / 72)) for k in range(73)]
    long = max(4.0, 0.35 * r)

    def arrow(t):
        c, s = math.cos(t), math.sin(t)
        return on(mx + (r + 0.6) * c, my + (r + 0.6) * s), on(mx + (r + 0.6 + long) * c, my + (r + 0.6 + long) * s)
    k = a + math.pi / 4.0
    return {"ring": ring, "knob": on(mx + r * math.cos(k), my + r * math.sin(k)), "x": arrow(a),
            "y": arrow(a + math.pi / 2.0)}


def _handle_at(scene, area, spot, b) -> str:
    """"knob" | "x" | "y" when the mouse is on the picked building's handle, else "". One that a building hides is not
    there: the press takes the building."""
    from mathutils import Vector
    from mathutils.geometry import intersect_point_line
    h = handles(b, MS.terrain(scene))
    m = Vector((spot[2], spot[3]))
    ray = _ray(spot)
    front = under(scene, ray)

    def seen(p) -> bool:
        return front is None or math.dist(ray[0], p) < front[1] * math.hypot(*ray[1]) + 0.5
    q = _pixel(area, h["knob"])
    if q is not None and (q - m).length <= HANDLE_PX and seen(h["knob"]):
        return "knob"
    for key in ("x", "y"):
        p, q = (_pixel(area, e) for e in h[key])
        if p is None or q is None:
            continue
        c, k = intersect_point_line(m, p, q)
        k = min(1.0, max(0.0, k))
        if (p.lerp(q, k) - m).length <= HANDLE_PX - 3 and seen(h[key][0]):
            return key
    return ""


# --------------------------------------------------------------------------------------------------------- one drag

class Hold:
    """A building taken hold of (or a new one before its click). Nothing of the scene changes until ``MS.move``."""

    def __init__(self, scene, b, form, start, z: float, mode: str = "move", new: bool = False):
        self.scene = scene
        self.b = b
        self.name = b.name
        self.form = form
        self.start = start                          # the floor point taken hold of
        self.z = z                                  # the height the drag runs on
        self.mode = mode                            # "move" | "knob" | "x" | "y"
        self.new = new
        self.t = MS.terrain(scene)
        self.machine = bool(not new and MS.machines_in(scene, b))
        roads = []
        for st in (self.t.stamps if self.t is not None else ()):
            if st.KIND == "road":
                try:
                    roads.append((st.id, [tuple(p[:2]) for p in st.points], float(st.width)))
                except (TypeError, ValueError):
                    continue
        ws = MS.MW.get(scene) or M.W.Workshop()
        self.grab = M.Grab(ws, b, roads)
        self.want = [0.0, 0.0, 0.0]                 # the mouse's own dx, dy, turn
        self.text = ""                              # what is typed
        self.turned = None                          # the turn before the last R (a number typed after it replaces it)
        self.radius, self.snap = 0.5, True
        self.placed = M.Placed(0.0, 0.0, 0.0)
        self.overlaps: list = []
        self.off = False
        self.dz = 0.0
        self.wrong = ""                             # what is typed cannot be read
        self.busy = False
        self.pressed = None                         # the press, in pixels (a click is no drag)
        self.moved = new
        self.id = id(self)
        self.place()

    def point(self, ray):
        return _on_plane(ray, self.z)

    def follow(self, p, radius: float, snap: bool) -> None:
        self.radius, self.snap = radius, snap
        mx, my = self.b.middle
        if self.new:
            self.want[0], self.want[1] = p[0] - mx, p[1] - my
        elif self.mode == "knob":
            a = math.atan2(p[1] - my, p[0] - mx) - math.atan2(self.start[1] - my, self.start[0] - mx)
            self.want[2] = M._norm(math.degrees(a))
        else:
            dx, dy = p[0] - self.start[0], p[1] - self.start[1]
            if self.mode in ("x", "y"):
                a = math.radians(MS.direction(self.b)) + (math.pi / 2.0 if self.mode == "y" else 0.0)
                k = dx * math.cos(a) + dy * math.sin(a)
                dx, dy = k * math.cos(a), k * math.sin(a)
            self.want[0], self.want[1] = dx, dy
        self.place()

    def place(self) -> None:
        """Where it lands now (the snaps, the typed text), and whether that is a good place."""
        t0 = time.perf_counter()
        dx, dy, turn = self.want
        snap, self.wrong = self.snap, ""
        text = self.text
        if text and text.lower() != "r":
            try:
                got = M.typed(text, (dx, dy))
                if got[0] == "turn":
                    turn = (self.turned or 0.0) + got[1]
                else:
                    dx, dy = got[1], got[2]
                snap = False
            except S.SiteError as exc:
                self.wrong = str(exc)
        self.placed = self.grab.place(dx, dy, turn, self.radius, snap)
        if self.mode in ("x", "y") and snap:        # straight along the arrow: a catch may only change that length
            a = math.radians(MS.direction(self.b)) + (math.pi / 2.0 if self.mode == "y" else 0.0)
            k = self.placed.dx * math.cos(a) + self.placed.dy * math.sin(a)
            self.placed.dx, self.placed.dy = k * math.cos(a), k * math.sin(a)
        self.overlaps = self.grab.overlaps(self.placed)
        self.off = self.t is not None and M.off_ground(self.t, self.grab.rings(self.placed))
        self.dz = 0.0
        if self.t is not None and not self.machine and not self.off:
            x, y = self.middle_now()
            self.dz = float(self.t.height(x, y)) - self.b.level
            if abs(self.dz) <= S.STEP_DOWN + 0.02:
                self.dz = 0.0
        TIMES["follow"].append(time.perf_counter() - t0)
        del TIMES["follow"][:-500]

    def middle_now(self) -> tuple:
        mx, my = self.b.middle
        return mx + self.placed.dx, my + self.placed.dy

    def matrix(self):
        from mathutils import Matrix
        mx, my = self.b.middle
        x, y = self.middle_now()
        return (Matrix.Translation((x, y, self.dz)) @ Matrix.Rotation(math.radians(self.placed.turn), 4, "Z")
                @ Matrix.Translation((-mx, -my, 0.0)))

    @property
    def bad(self) -> bool:
        return bool(self.overlaps) or self.off

    def key(self, event) -> bool:
        """A key of the drag: R, Shift+R, a number, Backspace. True = it was one."""
        if event.value != "PRESS" or event.ctrl or event.alt or event.oskey:
            return False
        if event.type == "R":
            self.turned = self.want[2]
            self.want[2] = M._norm(self.want[2] + (-M.TURN_STEP if event.shift else M.TURN_STEP))
            self.text = ""
            self.place()
            return True
        if event.type == "BACK_SPACE":
            self.text = self.text[:-1]
            if self.text.lower() == "r":
                self.text = ""
            self.place()
            return True
        ch = getattr(event, "unicode", "") or ""
        if ch and ch in "0123456789.,;-°'\"" or (self.text and ch and ch in " mcftin"):
            if not self.text and self.turned is not None:
                self.text = "r"                      # R, then a number: degrees
            self.text += ch
            self.place()
            return True
        return False

    def label(self) -> str:
        """The words beside the mouse: how far, how much turned."""
        p = self.placed
        out = []
        if self.new:
            out.append(self.name)
        elif self.mode != "knob" or abs(p.dx) + abs(p.dy) > 1e-6:
            out.append(_show(math.hypot(p.dx, p.dy)))
        if abs(p.turn) > 1e-6 or self.mode == "knob":
            out.append(f"{p.turn:g}°" if abs(p.turn - round(p.turn)) < 0.05 else f"{p.turn:.1f}°")
        return " · ".join(out)

    def words(self) -> None:
        """The help line: what caught, what is typed, what is wrong with the place, the keys."""
        out = []
        if self.wrong:
            out.append(self.wrong)
        if self.text:
            out.append("Typed: " + (self.text[1:] + "°" if self.text[:1] == "r" else self.text) + " (Enter)")
        if self.overlaps:
            out.append(f"On the {self.overlaps[0]}")
        if self.off:
            out.append("Partly off the terrain")
        if self.placed.words:
            out.append(self.placed.words[:1].upper() + self.placed.words[1:])
        if self.machine:
            out.append("The machine goes along; the floor stays at " + _show(self.b.level))
        if self.new:
            out.append("Click where it stands · R turns it 15° · Ctrl: no catching · Esc stops")
        else:
            out.append(DRAG_WORDS)
        _say(" · ".join(out), bad=bool(self.wrong))

    # ------------------------------------------------------------------------- the events of a drag (a mouse held)

    def event(self, op, context, event, area) -> str:
        """One event of a drag → "run" | "back" (Esc) | "click" (released where it was pressed) | "put" (made) |
        "failed" | "pass"."""
        if self.busy:
            if event.type == "TIMER":
                stop_timer(op)
                return self.put(context)
            return "run"
        if event.type in {"ESC", "RIGHTMOUSE"} and event.value == "PRESS":
            return "back"
        if self.key(event):
            self.moved = True
            self.words()
            return "run"
        if event.type in {"RET", "NUMPAD_ENTER"} and event.value == "PRESS":
            return self.drop(op, context)
        if event.type == "LEFTMOUSE" and event.value == "RELEASE":
            return self.drop(op, context) if self.moved else "click"
        if event.type in {"MOUSEMOVE", "INBETWEEN_MOUSEMOVE", "LEFT_CTRL", "RIGHT_CTRL"}:
            STATE["mouse"] = (event.mouse_x, event.mouse_y)
            if not self.moved and self.pressed is not None and math.dist(
                    self.pressed, (event.mouse_x, event.mouse_y)) < CLICK_PX:
                return "run"
            spot = _spot(event, area)
            p = self.point(_ray(spot)) if spot is not None else None
            if p is not None:
                self.moved = True
                self.follow(p, SNAP_PX * metres_per_px(area, (p[0], p[1], self.z)), not event.ctrl)
                self.words()
            return "run"
        from .ops_maker_water import NAVIGATE
        return "pass" if event.type in NAVIGATE or event.type.startswith("NDOF") else "run"

    def drop(self, op, context) -> str:
        """Released: say so first (the line is drawn), the walls and the ground right after."""
        if self.wrong:
            return "run"
        p = self.placed
        if math.hypot(p.dx, p.dy) < 1e-6 and abs(p.turn) < 1e-6:
            return "back"
        self.busy = True
        _say(f"Putting the {self.name} down …")
        start_timer(op, context)
        return "run"

    def put(self, context) -> str:
        from . import ops_maker_site as OS
        p = self.placed
        t0 = time.perf_counter()
        try:
            with MS.MF.film(self.scene) as film:
                words = MS.move(self.scene, self.b.id, p.dx, p.dy, p.turn)
        except MS.ERRORS as exc:
            OS.say(self.scene, str(exc), bad=True)
            _say(str(exc), bad=True)
            return "failed"
        MS.pick(self.scene, self.b.stamp_id)
        TIMES["put"] = time.perf_counter() - t0
        OS._push(f"Move the {self.name}")
        now = MS.building(self.scene, self.b.id)
        OS.say(self.scene, film.add(words or (f"{self.name}: floor at {_show(now.level)}" + (
            f", {MS.FIT_WORDS[now.stamp_id]}" if now.stamp_id in MS.FIT_WORDS else "") if now is not None else "")),
            bool(words))
        return "put"


def start_timer(op, context) -> None:
    op._timer = context.window_manager.event_timer_add(0.02, window=context.window)


def stop_timer(op) -> None:
    timer, op._timer = getattr(op, "_timer", None), None
    if timer is not None:
        bpy.context.window_manager.event_timer_remove(timer)


def new_hold(scene, kind: str) -> Hold:
    """A ready-made building before its click (its form at (0, 0), its floor at 0)."""
    ws, b = MS.new_building(scene, kind, 0.0, 0.0)
    form = M.form(ws, b)
    b = dataclasses.replace(b, id="(new)", name=S.RECIPE_WORDS[kind])
    return Hold(scene, b, form, (0.0, 0.0), 0.0, new=True)


def hold_at(scene, event, area) -> Hold | None:
    """The building – or the picked one's knob or arrow – under the mouse, taken hold of; None: nothing there."""
    spot = _spot(event, area)
    if spot is None:
        return None
    ray = _ray(spot)
    kind, b = MS.picked(scene)
    mode = _handle_at(scene, area, spot, b) if kind == "bld" else ""
    if mode:
        z = b.level + 0.2
    else:
        got = under(scene, ray)
        if got is None:
            return None
        b, far = got
        z = ray[0][2] + far * ray[1][2]
        if ray[0][2] - z <= EYE_OVER:                # a flat look at a wall: the drag runs on the floor
            z = b.level
    start = _on_plane(ray, z)
    if start is None:
        return None
    h = Hold(scene, b, MS.form(scene, b), start, z, mode or "move")
    h.pressed = (event.mouse_x, event.mouse_y)
    return h


def clear() -> None:
    STATE.update(hold=None, hover="")
    _GPU.clear()
    maker_window.redraw()


# ----------------------------------------------------------------------------------------------------- the help line

def _say(text: str, bad: bool = False) -> None:
    STATE["mine"] = text
    maker_window.say(text, bad=bad)


def _others() -> bool:
    """A click tool of the maker runs (its words are on the help line, not ours)."""
    text = maker_window.HELP["text"]
    return bool(text) and text != STATE["mine"]


def _quiet() -> None:
    if STATE["mine"] and maker_window.HELP["text"] == STATE["mine"]:
        maker_window.done()
    STATE["mine"] = ""


def _ready(scene) -> bool:
    """Buildings can be taken hold of now: a workshop, the 3D or camera view (not the Map), no tool, no lock."""
    if scene is None or STATE["hold"] is not None or _others() or _lock_on():
        return False
    mk = scene.fresing.maker
    if mk.tab == "OUTDOOR" and mk.outdoor.view == "MAP":
        return False
    return bool(MS.buildings(scene)) and not MS.MW.locked(scene)


def hover(context, event) -> str:
    """One mouse move: the building under it ("" = none)."""
    scene = context.scene
    if not _ready(scene):
        if STATE["hold"] is None and STATE["hover"]:
            STATE["hover"] = ""
            maker_window.redraw()
        return ""
    t0 = time.perf_counter()
    area = maker_window.area_of(maker_window.window_of(context))
    spot = _spot(event, area) if area is not None else None
    now, text = "", ""
    if spot is not None:
        kind, b = MS.picked(scene)
        mode = _handle_at(scene, area, spot, b) if kind == "bld" else ""
        if mode:
            now = f"{b.id} {mode}"
            text = (f"Drag the knob to turn the {b.name}" if mode == "knob"
                    else f"Drag the arrow to move the {b.name} straight")
        else:
            got = under(scene, _ray(spot))
            if got is not None:
                now, text = got[0].id, HOVER_WORDS.format(name=got[0].name)
    if now != STATE["hover"]:
        STATE["hover"] = now
        _say(text) if text else _quiet()
        maker_window.redraw()
    TIMES["hover"].append(time.perf_counter() - t0)
    del TIMES["hover"][:-500]
    return now


# ------------------------------------------------------------------------------------ the operators the keymap starts

class FRMAKER_OT_hover(bpy.types.Operator):
    """The Surroundings maker: outlines the building under the mouse"""
    bl_idname = "frmaker.hover"
    bl_label = "Surroundings maker: building under the mouse"
    bl_options = {"INTERNAL"}

    @classmethod
    def poll(cls, context):
        return maker_window.window_of(context) is not None

    def invoke(self, context, event):
        try:
            hover(context, event)
        except Exception as exc:  # noqa: BLE001 – a mouse move never stops the app
            print("Fresing Render: the building under the mouse was not found:", exc)
        return {"PASS_THROUGH"}


class FRMAKER_OT_grab(bpy.types.Operator):
    """The Surroundings maker: press on a building and drag it to move it, click it to pick it"""
    bl_idname = "frmaker.grab"
    bl_label = "Surroundings maker: move a building"
    bl_options = set()                       # no UNDO: the release pushes its own step (task 0565)

    @classmethod
    def poll(cls, context):
        return maker_window.is_view(context) and _ready(context.scene)

    def invoke(self, context, event):
        area = context.area
        try:
            h = hold_at(context.scene, event, area)
        except Exception as exc:  # noqa: BLE001 – then the click is Blender's own
            print("Fresing Render: the building was not taken hold of:", exc)
            h = None
        if h is None:
            return {"PASS_THROUGH"}
        self._area, self._hold, self._timer = area, h, None
        STATE.update(hold=h, mouse=(event.mouse_x, event.mouse_y))
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def _end(self, how: str) -> set:
        stop_timer(self)
        clear()
        if how != "failed":
            _quiet()
        return {"FINISHED"} if how in ("put", "click") else {"CANCELLED"}

    def modal(self, context, event):
        try:
            gone = maker_window.window() is None or not self._area.spaces or STATE["hold"] is not self._hold
        except ReferenceError:
            gone = True
        if gone:
            return self._end("back")
        got = self._hold.event(self, context, event, self._area)
        if got == "pass":
            return {"PASS_THROUGH"}
        if got == "run":
            return {"RUNNING_MODAL"}                 # (Ctrl+Z too: nothing has changed yet)
        if got == "click":
            click(context, event, self._area, self._hold)
        return self._end(got)


def click(context, event, area, h) -> None:
    """A click on a building: picked – on the Workshop tab what the Pick tool would pick there."""
    from . import ops_maker_site as OS
    scene = context.scene
    if scene.fresing.maker.tab == "WORKSHOP":
        from . import maker_workshop_draw as DR
        from .ops_maker_plan import floor_at
        from .ops_maker_workshop import SNAP_PX as px
        from .ops_maker_workshop import _pick, wall_hit
        f = wall_hit(context, event, area) or floor_at(context, event, area)
        if f is not None:
            _pick(scene, f[:2], px * f[2])
        DR.redraw()
    MS.pick(scene, h.b.stamp_id)
    OS.say(scene, "")
    maker_window.redraw()


# ------------------------------------------------------------------------------------------------------ the drawing

def _batches(h: Hold) -> dict:
    """The form's GPU batches, made once per drag."""
    if _GPU.get("id") == h.id:
        return _GPU
    import gpu
    from gpu_extras.batch import batch_for_shader
    flat = gpu.shader.from_builtin("UNIFORM_COLOR")
    line = gpu.shader.from_builtin("POLYLINE_UNIFORM_COLOR")

    def tris(quads):
        return [p for q in quads for p in (q[0], q[1], q[2], q[0], q[2], q[3])]
    f = h.form
    _GPU.clear()
    _GPU.update(id=h.id, flat=flat, line=line,
                faces=batch_for_shader(flat, "TRIS", {"pos": tris(f.walls) + [p for t in f.tops for p in t]}),
                doors=batch_for_shader(flat, "TRIS", {"pos": tris(f.doors)}) if f.doors else None,
                lines=batch_for_shader(line, "LINES", {"pos": [p for q in f.lines for p in q]}))
    return _GPU


def _dashes(p, q, n: int = 40) -> list:
    out = []
    for k in range(0, n, 2):
        a, b = k / n, (k + 1) / n
        out += [tuple(p[i] + (q[i] - p[i]) * a for i in range(3)), tuple(p[i] + (q[i] - p[i]) * b for i in range(3))]
    return out


def _lines(pts, colour, width: float, kind: str = "LINES") -> None:
    """Lines in the view: a dark line under the coloured one, so they read on grass and on concrete."""
    import gpu
    from gpu_extras.batch import batch_for_shader
    if len(pts) < 2:
        return
    sh = gpu.shader.from_builtin("POLYLINE_UNIFORM_COLOR")
    vp = gpu.state.viewport_get()
    sh.uniform_float("viewportSize", (vp[2], vp[3]))
    batch = batch_for_shader(sh, kind, {"pos": pts})
    for w, c in ((width + 2.5, (0.0, 0.0, 0.0, 0.55)), (width, colour)):
        sh.uniform_float("lineWidth", w)
        sh.uniform_float("color", c)
        batch.draw(sh)


def _draw_hold(h: Hold) -> None:
    import gpu
    g = _batches(h)
    colour = BAD if h.bad else LIGHT
    vp = gpu.state.viewport_get()
    with gpu.matrix.push_pop():
        gpu.matrix.multiply_matrix(h.matrix())
        gpu.state.depth_test_set("LESS_EQUAL")
        g["flat"].uniform_float("color", (*colour, 0.22))
        g["faces"].draw(g["flat"])
        if g["doors"] is not None:
            g["flat"].uniform_float("color", (*WHITE, 0.55))
            g["doors"].draw(g["flat"])
        gpu.state.depth_test_set("NONE")
        g["line"].uniform_float("viewportSize", (vp[2], vp[3]))
        for w, c in ((4.0, (0.0, 0.0, 0.0, 0.45)), (1.8, (*colour, 1.0))):
            g["line"].uniform_float("lineWidth", w)
            g["line"].uniform_float("color", c)
            g["lines"].draw(g["line"])
    z = h.b.level + h.dz + 0.15
    for a, b in h.placed.guides:
        _lines(_dashes((*a, z), (*b, z)), (*WARM, 1.0), 2.5)


def draw_view() -> None:
    ctx = bpy.context
    if not maker_window.is_view(ctx):
        return
    scene = ctx.scene
    h = STATE["hold"]
    try:
        import gpu
        gpu.state.blend_set("ALPHA")
        gpu.state.depth_test_set("NONE")
        if h is not None:
            if h.moved:
                _draw_hold(h)
        elif not _others():
            bid = STATE["hover"].split(" ")[0]
            b = MS.building(scene, bid) if bid else None
            if b is not None:
                _lines([p for q in MS.form(scene, b).lines for p in q], (*WARM, 1.0), 1.8)
            kind, b = MS.picked(scene)
            if kind == "bld" and scene.fresing.maker.tab == "OUTDOOR" and scene.fresing.maker.outdoor.view != "MAP":
                q = handles(b, MS.terrain(scene))
                gpu.state.depth_test_set("LESS_EQUAL")          # a wall in front hides them (as the press does)
                on = STATE["hover"].partition(" ")[2]
                _lines(q["ring"], (*(WARM if on == "knob" else LIGHT), 1.0), 2.0, "LINE_STRIP")
                for key in ("x", "y"):
                    _lines(_arrow(*q[key]), (*(WARM if on == key else LIGHT), 1.0), 3.0)
                _knob(q["knob"], WARM if on == "knob" else LIGHT)
                gpu.state.depth_test_set("NONE")
            elif kind == "yard":
                c, gx, gy = b["plane"]
                pts = [(x, y, c + gx * x + gy * y + 0.1) for x, y in b["points"]]
                _lines(pts + pts[:1], (*LIGHT, 1.0), 2.0, "LINE_STRIP")
        gpu.state.blend_set("NONE")
    except Exception as exc:  # noqa: BLE001 – drawing must never break the view
        if not _GPU.get("said"):
            _GPU["said"] = True
            print("Fresing Render: the building's outline could not be drawn:", exc)


def _arrow(p, q) -> list:
    dx, dy = q[0] - p[0], q[1] - p[1]
    n = math.hypot(dx, dy) or 1.0
    ux, uy, k = dx / n, dy / n, 0.35 * n
    return [p, q, q, (q[0] - k * (ux + 0.6 * uy), q[1] - k * (uy - 0.6 * ux), q[2]),
            q, (q[0] - k * (ux - 0.6 * uy), q[1] - k * (uy + 0.6 * ux), q[2])]


def _knob(p, colour) -> None:
    import gpu
    from gpu_extras.batch import batch_for_shader
    sh = gpu.shader.from_builtin("POINT_UNIFORM_COLOR")
    b = batch_for_shader(sh, "POINTS", {"pos": [p]})
    for size, c in ((17.0, (0.0, 0.0, 0.0, 0.8)), (13.0, (*colour, 1.0)), (6.0, (*WHITE, 1.0))):
        gpu.state.point_size_set(size)
        sh.uniform_float("color", c)
        b.draw(sh)
    gpu.state.point_size_set(1.0)


def draw_pixel() -> None:
    """The distance and the turn beside the mouse."""
    ctx = bpy.context
    h = STATE["hold"]
    if h is None or not h.moved or not maker_window.is_view(ctx) or ctx.region is None:
        return
    text = h.label()
    if not text:
        return
    import blf
    scale = ctx.preferences.system.ui_scale or 1.0
    x, y = STATE["mouse"][0] - ctx.region.x + 16 * scale, STATE["mouse"][1] - ctx.region.y + 14 * scale
    if h.new:
        q = _pixel(ctx.area, (*h.middle_now(), h.dz))
        if q is None:
            return
        x, y = q.x + 16 * scale, q.y + 14 * scale
    blf.size(0, int(15 * scale))
    for d, c in ((1, (0.0, 0.0, 0.0, 0.9)), (0, (*WHITE, 1.0))):
        blf.color(0, *c)
        blf.position(0, x + d, y - d, 0)
        blf.draw(0, text)


# ---------------------------------------------------------------------------------------------------- the registering

REGISTERS_ITSELF = True                     # task 0585e: its register() registers CLASSES (blender/registry.py)
CLASSES = (FRMAKER_OT_hover, FRMAKER_OT_grab)


@bpy.app.handlers.persistent
def _on_load(_d=None):
    STATE.update(hover="", hold=None, mine="", mouse=(0, 0))
    _GPU.clear()


def register():
    for c in CLASSES:
        c.__doc__ = " ".join((c.__doc__ or "").split())
        bpy.utils.register_class(c)
    if _on_load not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(_on_load)
    if bpy.app.background:
        return
    space = bpy.types.SpaceView3D
    _H.append(space.draw_handler_add(draw_view, (), "WINDOW", "POST_VIEW"))
    _H.append(space.draw_handler_add(draw_pixel, (), "WINDOW", "POST_PIXEL"))
    kc = bpy.context.window_manager.keyconfigs.addon
    if kc is not None:
        km = kc.keymaps.new(name="Window", space_type="EMPTY")
        _KEYS.append((km, km.keymap_items.new(FRMAKER_OT_hover.bl_idname, "MOUSEMOVE", "ANY", head=True)))
        km = kc.keymaps.new(name="3D View", space_type="VIEW_3D")
        for value in ("PRESS", "DOUBLE_CLICK"):
            _KEYS.append((km, km.keymap_items.new(FRMAKER_OT_grab.bl_idname, "LEFTMOUSE", value, head=True)))


def unregister():
    while _KEYS:
        km, kmi = _KEYS.pop()
        try:
            km.keymap_items.remove(kmi)
        except (ReferenceError, RuntimeError):
            pass
    while _H:
        try:
            bpy.types.SpaceView3D.draw_handler_remove(_H.pop(), "WINDOW")
        except (ValueError, RuntimeError):
            pass
    if _on_load in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(_on_load)
    for c in reversed(CLASSES):
        try:
            bpy.utils.unregister_class(c)
        except RuntimeError:
            pass
