"""Taking hold of a road's points in the Surroundings maker's view (task 0629c; as the buildings, ``tasks/0756/MOVE.md``:
**no button first**). On the Outdoor tab, in the 3D view and on the Map:

* the road under the mouse says so on the help line; a click picks it;
* the **picked road** shows its middle line and its points: press on a point and drag it, press on the line to put a
  point in (drag on to bend the road there), **X** or Delete with the mouse over a point deletes it, a **right click**
  on a point pins its height or lets it go;
* while a point moves **a light form follows the mouse** (the road's two edges); the real road, its banks and the side
  roads joined to it come after as fast as the ground can be worked out: at once on a small area, when the mouse rests on
  a big one (``Hold.due``), and always at the release. An end dropped on another road joins it, one pulled off lets go;
* Esc puts everything back. A place that cannot be is said in words, the light form is red and the road stays where it
  was;
* a **crossing or roundabout** (task 0629d) is picked by a click too: drag its middle (its roads come along) or a
  roundabout's edge (its size), right click on the middle pins its height, X there takes a roundabout away.

**One undo step per edit**, pushed at the release (``ops_panels.undo_step``; no ``UNDO`` flag, task 0565); Ctrl+Z is
swallowed while a point is held. The mouse handling, the drawing's lines and the help line's manners (only one tool
speaks at a time) are ``maker_site_view``'s. Nothing here is saved.
"""

from __future__ import annotations

import math
import time

import bpy

from ..core import road_interchange as I
from ..core import road_junctions as J
from ..core import terrain as T
from . import maker_roads as MR
from . import maker_window
from . import ops_maker_roads as OR
from . import ops_maker_water as OW

POINT_PX = 12                    # the mouse this near a point takes hold of it (pixels)
LINE_PX = 10                     # … this near the middle line: a new point there
CLICK_PX = 4                     # less than this between press and release = a click
REST = 0.2                       # s: the mouse rests this long before a slow road is worked out again
QUICK = 0.12                     # s: a road worked out faster than this follows the mouse all the time
LIGHT = (0.35, 0.75, 1.0)
WARM = (1.0, 0.55, 0.1)          # the point under the mouse
PINNED = (1.0, 0.85, 0.2)
BAD = (1.0, 0.25, 0.2)
WHITE = (1.0, 1.0, 1.0)

# hover = ("point", i) | ("line", s) | ("road", id: a road, crossing or roundabout to pick) | ("middle", id) | ("ring", id)
STATE: dict = {"hover": None, "hold": None, "mine": "", "mouse": (0, 0)}
_SHAPE: dict = {}
_H: list = []
_KEYS: list = []
WORDS = {"point": "Point {n} of {road}: drag to move it · X deletes it · right click pins its height",
         "line": "Press on {road}'s line to put a point in, and drag it",
         "road": "Click to pick {road}",
         "middle": "{road}: drag to move it, its roads come along · right click pins its height",
         "ring": "{road}'s edge: drag it for its size",
         "size": "{road}: drag this dot for its size, wider or tighter bends"}
DRAG = "Let go to keep it · Esc puts it back"


def _site():
    from . import maker_site_view
    return maker_site_view


# ----------------------------------------------------------------------------------------------------- the help line

def _say(text: str, bad: bool = False) -> None:
    STATE["mine"] = text
    maker_window.say(text, bad=bad)


def _others() -> bool:
    text = maker_window.HELP["text"]
    return bool(text) and text != STATE["mine"]


def _quiet() -> None:
    if STATE["mine"] and maker_window.HELP["text"] == STATE["mine"]:
        maker_window.done()
    STATE["mine"] = ""


def ready(scene) -> bool:
    """Roads can be taken hold of now: the Outdoor tab with roads on it, no tool, no drag, no lock."""
    if scene is None or getattr(scene, "fresing", None) is None or scene.fresing.maker.tab != "OUTDOOR":
        return False
    if STATE["hold"] is not None or _site().STATE["hold"] is not None or _others() or _site()._lock_on():
        return False
    return bool(MR.roads(scene) or MR.junctions(scene) or MR.interchanges(scene))


# ------------------------------------------------------------------------------------------------- what is under it

def knots(r) -> list:
    """A road's points where they are drawn: (x, y, the road's height + ``OR.LIFT``)."""
    return shape(r)["knots"]


def shape(r) -> dict:
    """The picked road's drawing: its middle line and points in the world, worked out once per change of the road."""
    key = (r.id, r.points, r.levels, r.pins, r.width)
    if _SHAPE.get("key") != key:
        import numpy as np
        ln = r.line()
        s = np.linspace(0.0, ln.length, max(2, int(ln.length) + 1))
        xy, _t, _k = ln.at(s)
        z = r.z_centre(s) + OR.LIFT
        kz = r.z_centre(np.asarray(ln.knot_s, float)) + OR.LIFT
        _SHAPE.clear()
        _SHAPE.update(key=key, line=[(float(p[0]), float(p[1]), float(h)) for p, h in zip(xy, z)],
                      knots=[(float(p[0]), float(p[1]), float(h)) for p, h in zip(r.points, kz)])
    return _SHAPE


def rings(j) -> list:
    """The circles that show a picked crossing (round its middle) or roundabout (its ring): (x, y, radius)."""
    if j.kind == "roundabout":
        return [(*j.at, j.radius), (*j.at, j.radius - j.ring)]
    return [(*j.at, 1.5)]


def circle(t, x: float, y: float, r: float) -> list:
    """A circle on the ground as points in the world, ``OR.LIFT`` over it."""
    import numpy as np
    k = np.linspace(0.0, 2.0 * math.pi, max(24, int(4 * r)) + 1)
    X, Y = x + r * np.cos(k), y + r * np.sin(k)
    Z = t.height(X, Y) + OR.LIFT
    return [(float(a), float(b), float(c)) for a, b, c in zip(X, Y, Z)]


def _ground(scene, spot):
    """The ground under the mouse, or None: nothing there, or a building stands in front of it (3D view)."""
    t = OR.terrain(scene)
    ray = _site()._ray(spot)
    hit = t.ray(*ray) if t is not None else None
    if hit is None:
        return None
    hit = tuple(float(v) for v in hit)
    if scene.fresing.maker.outdoor.view != "MAP" and _site().MS.buildings(scene):
        front = _site().under(scene, ray)
        if front is not None and front[1] * math.hypot(*ray[1]) < math.dist(ray[0], hit):
            return None
    return hit


def _top(iv) -> float:
    """The upper road over the plane at the middle."""
    return max(iv.layout().level)


def find(scene, event, area):
    """What a press here would take: ("point", i) | ("line", station) of the picked road, ("road", id) of another
    one, or None; and the ground point under the mouse."""
    import numpy as np
    spot = _site()._spot(event, area)
    if spot is None:
        return None, None
    g = _ground(scene, spot)
    if g is None:
        return None, None
    r, on, j = OR.picked(scene), J.over(OR.terrain(scene), g[0], g[1]), OR.picked_junction(scene)
    iv = OR.picked_interchange(scene)
    if iv is not None:                                   # task 0629e
        for what, at in (("middle", (*iv.at, iv.z + _top(iv) + OR.LIFT)), ("size", OR.size_spot(iv))):
            q = _site()._pixel(area, at)
            if q is not None and math.dist((q.x, q.y), spot[2:]) <= POINT_PX:
                return (what, iv.id), g
    if j is not None:
        q = _site()._pixel(area, (*j.at, j.z + OR.LIFT))
        if q is not None and math.dist((q.x, q.y), spot[2:]) <= POINT_PX:
            return ("middle", j.id), g
        far = LINE_PX * _site().metres_per_px(area, g)
        if j.kind == "roundabout" and abs(math.dist(j.at, g[:2]) - j.radius) <= max(far, 0.3):
            return ("ring", j.id), g
        if on is j:
            return None, g
    if r is not None:
        best = None
        for i, k in enumerate(knots(r)):
            q = _site()._pixel(area, k)
            d = math.dist((q.x, q.y), spot[2:]) if q is not None else math.inf
            if d <= POINT_PX and (best is None or d < best[0]):
                best = (d, i)
        if best is not None:
            return ("point", best[1]), g
    if on is None:
        on = I.over(OR.terrain(scene), g[0], g[1])
        if on is not None and on is iv:
            return None, g
    if on is not None:                                   # on a crossing or roundabout: it, not a road's line through it
        return ("road", on.id), g
    if r is not None:
        far = min(LINE_PX * _site().metres_per_px(area, g), max(r.half, 1.0))
        s, o, a, near = r.locate(np.array([g[0]]), np.array([g[1]]), far=far + 0.5)
        if near[0] and a[0] <= 0.0 and abs(o[0]) <= far:
            return ("line", float(s[0])), g
    other = OR.road_at(OR.terrain(scene), g[0], g[1])
    if other is not None and (r is None or other.id != r.id):
        return ("road", other.id), g
    return None, g


def hover(context, event):
    """One mouse move: what is under it, said on the help line."""
    scene = context.scene
    if not ready(scene):
        if STATE["hold"] is None and STATE["hover"] is not None:
            STATE["hover"] = None
            maker_window.redraw()
        return None
    area = maker_window.area_of(maker_window.window_of(context))
    now, _g = find(scene, event, area) if area is not None else (None, None)
    was = STATE["hover"]
    if now != was:
        STATE["hover"] = now
        if now is None:
            _quiet()
        elif was is None or was[0] != now[0] or now[0] != "line":
            r = OR.picked(scene)
            _say(WORDS[now[0]].format(n=now[1] + 1 if now[0] == "point" else "",
                                      road=r.id if now[0] in ("point", "line") else now[1]))
        maker_window.redraw()
    return now


# ---------------------------------------------------------------------------------------------------------- one drag

class Hold:
    """A road's point taken hold of (``new``: one put in on the line). The road as it was is in ``snap``."""

    def __init__(self, scene, rid: str, i: int, xy, g, new: bool = False):
        self.scene, self.rid, self.i, self.new = scene, rid, i, new
        self.snap = OR.snapshot(scene)
        self.xy = tuple(xy)                              # where the point goes
        self.off = (xy[0] - g[0], xy[1] - g[1])          # the point against the ground under the press
        self.shown = None                                # the place the real road stands at (None: as it was)
        self.changed = False                             # the project was written since the press
        self.moved = False
        self.pressed = None
        self.cost = 0.0
        self.at = time.perf_counter()                    # the last move
        self.done_at = 0.0
        self.bad = ""

    def to(self, g) -> None:
        self.moved = True
        self.xy = (g[0] + self.off[0], g[1] + self.off[1])
        self.at = time.perf_counter()
        self.light()

    def light(self) -> None:
        was = self.snap[self.rid]
        pts = list(was["points"])
        if self.new:
            pts.insert(self.i, self.xy)
        else:
            pts[self.i] = self.xy
        OR.light(was["kind"], pts, bool(self.bad), base=was)

    def due(self, now: float) -> bool:
        """The real road may follow now: always when it is quick, else once the mouse rests."""
        if not self.moved or self.shown == self.xy:
            return False
        if self.cost <= QUICK:
            return now - self.done_at >= 2.0 * self.cost
        return now - self.at >= REST

    def follow(self) -> None:
        """The real road, its banks and its side roads at the point's place; a refusal is kept in ``bad``."""
        t0 = time.perf_counter()
        self.changed = True
        try:
            OR.shift(self.scene, self.rid, self.i, self.xy, self.new, self.snap)
            self.bad = ""
        except T.TerrainError as exc:
            self.bad = " ".join(str(exc).split())
        self.shown = self.xy
        self.done_at = time.perf_counter()
        self.cost = self.done_at - t0
        self.light()

    def words(self) -> None:
        if self.bad:
            _say(f"{self.bad} · {DRAG}", bad=True)
            return
        r = OR.road(self.scene, self.rid)
        k = OR.end_of(r, self.i) if r is not None else None
        joined = r.joins[k] if k is not None else ""
        _say((f"Joins {joined} · " if joined else "") + DRAG)

    def back(self) -> None:
        """Esc: as it was. The ground was written meanwhile: one undo step (task 0565)."""
        if self.changed:
            OR.put_back(self.scene, self.snap)
            OW._push("Road put back")

    def drop(self) -> bool:
        """Released: the last place made real, one undo step. False: refused – the road is as it was."""
        if self.shown != self.xy:
            self.follow()
        if self.bad:
            OR.say(self.bad, bad=True)
            if self.changed:
                OW._push("Road put back")
            return False
        OR.pick(self.scene, self.rid, self.i)
        OW._push("Add a road point" if self.new else "Move a road point")
        r = OR.road(self.scene, self.rid)
        words = OR.problems(self.scene, r)
        k = OR.end_of(r, self.i)
        joined = r.joins[k] if k is not None else ""
        was = self.snap[self.rid]["joins"][k] if k is not None else ""
        said = f"{self.rid} joins {joined}" if joined and joined != was else (
            f"{self.rid} let go of {was}" if was and not joined else "")
        OR.say(words[0] if words and not said else said, bad=bool(words) and not said)
        return True


class JunctionHold(Hold):
    """A crossing's or roundabout's middle (``what`` "middle") or a roundabout's edge ("ring") taken hold of."""

    def __init__(self, scene, jid: str, what: str, g):
        j = OR.junction(scene, jid)
        super().__init__(scene, jid, 0, tuple(j.at) if what == "middle" else g[:2], g)
        self.what, self.at0, self.was = what, tuple(j.at), rings(j)
        self.size = float(j.radius)
        self.grip = float(j.radius) - math.dist(self.at0, g[:2])     # the edge against the ground under the press

    def _radius(self) -> float:
        r = math.dist(self.at0, self.xy) + self.grip
        return round(2.0 * min(max(r, J.RADIUS_MIN), J.RADIUS_MAX)) / 2.0

    def light(self) -> None:
        if self.what == "middle":
            c = [(*self.xy, q[2]) for q in self.was]
        else:
            c = [(*self.at0, self._radius())]
        OR.LIGHT.update(road=None, dots=[], bad=bool(self.bad), rings=c)

    def follow(self) -> None:
        t0 = time.perf_counter()
        self.changed = True
        try:
            if self.what == "middle":
                OR.change_junction(self.scene, self.rid, self.snap, at=self.xy)
            else:
                r = self._radius()
                ring = self.snap[self.rid]["ring"]
                OR.change_junction(self.scene, self.rid, self.snap, radius=r,
                                   ring=max(min(ring, r - J.ISLAND_MIN), J.RING_MIN))
            self.bad = ""
        except T.TerrainError as exc:
            self.bad = " ".join(str(exc).split())
        self.shown = self.xy
        self.done_at = time.perf_counter()
        self.cost = self.done_at - t0
        self.light()

    def words(self) -> None:
        if self.bad:
            _say(f"{self.bad} · {DRAG}", bad=True)
        else:
            _say((f"{OR._show(2 * self._radius())} across · " if self.what == "ring" else "") + DRAG)

    def drop(self) -> bool:
        if self.shown != self.xy:
            self.follow()
        if self.bad:
            OR.say(self.bad, bad=True)
            if self.changed:
                OW._push("Road put back")
            return False
        OW._push("Move a junction" if self.what == "middle" else "Resize a roundabout")
        words = OR.problems(self.scene, OR.junction(self.scene, self.rid))
        OR.say(words[0] if words else "", bad=bool(words))
        return True


class InterchangeHold(Hold):
    """An interchange's middle taken hold of (task 0629e): its outline follows the mouse, the ground is worked out once, at
    the release."""

    def __init__(self, scene, iid: str, g):
        iv = OR.interchange(scene, iid)
        super().__init__(scene, iid, 0, tuple(iv.at), g)
        self.off = (0.0, 0.0)                            # (its middle lies on the bridge: the ground under the mouse is it)
        self.form, self.more = iv.form, OR.outline_of(iv)

    def light(self) -> None:
        OR.LIGHT.update(road=None, dots=[], bad=bool(self.bad), rings=[], lines=OR.outline(self.form, self.xy, **self.more))

    def due(self, now: float) -> bool:
        return False

    def follow(self) -> None:
        self.changed, self.did = True, ""
        try:
            self.did = OR.change_interchange(self.scene, self.rid, self.snap, at=self.xy)
            self.bad = ""
        except T.TerrainError as exc:
            self.bad = " ".join(str(exc).split())
        self.shown = self.xy

    def words(self) -> None:
        _say(DRAG)

    def drop(self) -> bool:
        self.follow()
        if self.bad:
            OR.say(self.bad, bad=True)
            OW._push("Interchange put back")
            return False
        OW._push("Move an interchange")
        words = OR.problems(self.scene, OR.interchange(self.scene, self.rid))
        OR.say(words[0] if words else self.did, bad=bool(words))
        return True


class SizeHold(InterchangeHold):
    """Its size (task 0629f): the outline grows with the mouse's distance from the middle; worked out at the release."""

    def __init__(self, scene, iid: str, g):
        super().__init__(scene, iid, g)
        iv = OR.interchange(scene, iid)
        self.middle, self.was, self.size = tuple(iv.at), float(iv.size), float(iv.size)
        self.from_ = max(math.dist(self.middle, g[:2]), 1.0)

    def light(self) -> None:
        self.size = round(min(max(self.was * math.dist(self.middle, self.xy) / self.from_, 0.5), 2.5) / 0.05) * 0.05
        OR.LIGHT.update(road=None, dots=[], bad=bool(self.bad), rings=[],
                        lines=OR.outline(self.form, self.middle, bigger=self.size / self.was, **self.more))

    def follow(self) -> None:
        self.changed, self.did = True, ""
        try:
            self.did = OR.change_interchange(self.scene, self.rid, self.snap, size=round(self.size, 2))
            self.bad = ""
        except T.TerrainError as exc:
            self.bad = " ".join(str(exc).split())
        self.shown = self.xy

    def words(self) -> None:
        _say(f"Size {self.size:.2f} (1 = what its speed asks for) · release to make it · Esc puts it back")

    def drop(self) -> bool:
        self.follow()
        words = OR.problems(self.scene, OR.interchange(self.scene, self.rid))
        OR.say(self.bad or (words[0] if words else self.did), bad=bool(self.bad or words))
        OW._push("Interchange put back" if self.bad else "Resize an interchange")
        return not self.bad


def take(scene, event, area):
    """The press: a Hold, "picked" (another road was picked) or None (not ours)."""
    what, g = find(scene, event, area)
    if what is None:
        return None
    if what[0] == "road":
        OR.pick(scene, what[1], 0)
        OR.say("")
        return "picked"
    if what[0] == "middle" and OR.interchange(scene, what[1]) is not None:
        h = InterchangeHold(scene, what[1], g)
        h.pressed = (event.mouse_x, event.mouse_y)
        return h
    if what[0] == "size":
        h = SizeHold(scene, what[1], g)
        h.pressed = (event.mouse_x, event.mouse_y)
        return h
    if what[0] in ("middle", "ring"):
        h = JunctionHold(scene, what[1], what[0], g)
        h.pressed = (event.mouse_x, event.mouse_y)
        return h
    r = OR.picked(scene)
    if what[0] == "point":
        h = Hold(scene, r.id, what[1], r.points[what[1]], g)
        OR.pick(scene, r.id, what[1])
    else:
        import numpy as np
        ks = np.asarray(r.line().knot_s, float)
        i = int(min(max(np.searchsorted(ks, what[1], side="right"), 1), len(ks) - 1))
        at = r.line().at(np.array([what[1]]))[0][0]
        h = Hold(scene, r.id, i, (float(at[0]), float(at[1])), g, new=True)
    h.pressed = (event.mouse_x, event.mouse_y)
    return h


# ------------------------------------------------------------------------------------ the operators the keymap starts

class FRMAKER_OT_road_hover(bpy.types.Operator):
    """The Surroundings maker: says what a press on the road under the mouse does"""
    bl_idname = "frmaker.road_hover"
    bl_label = "Surroundings maker: road under the mouse"
    bl_options = {"INTERNAL"}

    @classmethod
    def poll(cls, context):
        return maker_window.window_of(context) is not None

    def invoke(self, context, event):
        try:
            hover(context, event)
        except Exception as exc:  # noqa: BLE001 – a mouse move never stops the app
            print("Fresing Render: the road under the mouse was not found:", exc)
        return {"PASS_THROUGH"}


class FRMAKER_OT_road_grab(bpy.types.Operator):
    """The Surroundings maker: drag a road's point, press on its line to add one, click another road to pick it"""
    bl_idname = "frmaker.road_grab"
    bl_label = "Surroundings maker: change a road"
    bl_options = set()                       # no UNDO: the release pushes its own step (task 0565)

    @classmethod
    def poll(cls, context):
        return maker_window.is_view(context) and ready(context.scene)

    def invoke(self, context, event):
        try:
            h = take(context.scene, event, context.area)
        except Exception as exc:  # noqa: BLE001 – then the click is Blender's own
            print("Fresing Render: the road was not taken hold of:", exc)
            h = None
        if h is None:
            return {"PASS_THROUGH"}
        if h == "picked":
            STATE["hover"] = None
            _quiet()
            maker_window.redraw()
            return {"FINISHED"}
        self._area, self._hold = context.area, h
        STATE["hold"] = h
        self._timer = context.window_manager.event_timer_add(0.04, window=context.window)
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def _end(self, how: str) -> set:
        timer, self._timer = self._timer, None
        if timer is not None:
            bpy.context.window_manager.event_timer_remove(timer)
        STATE.update(hold=None, hover=None)
        OR.no_light()
        _quiet()
        maker_window.redraw()
        return {how}

    def modal(self, context, event):
        h = self._hold
        try:
            gone = maker_window.window() is None or not self._area.spaces or (
                OR.road(context.scene, h.rid) is None and OR.junction(context.scene, h.rid) is None
                and OR.interchange(context.scene, h.rid) is None)
        except ReferenceError:
            gone = True
        if gone or STATE["hold"] is not h:
            return self._end("CANCELLED")
        if event.type in {"ESC", "RIGHTMOUSE"} and event.value == "PRESS":
            h.back()
            return self._end("CANCELLED")
        if event.type == "LEFTMOUSE" and event.value == "RELEASE":
            if not h.moved and not h.new:                # a click on a point: picked (its height shows on the page)
                return self._end("FINISHED")
            return self._end("FINISHED" if h.drop() else "CANCELLED")
        if event.type in OW.MOVES:
            if not h.moved and math.dist(h.pressed, (event.mouse_x, event.mouse_y)) < CLICK_PX:
                return {"RUNNING_MODAL"}
            spot = _site()._spot(event, self._area)
            t = OR.terrain(context.scene)
            g = t.ray(*_site()._ray(spot)) if spot is not None and t is not None else None
            if g is not None:
                h.to((float(g[0]), float(g[1])))
        if h.due(time.perf_counter()):
            h.follow()
        if h.moved:
            h.words()
            maker_window.redraw()
        if event.type in OW.NAVIGATE or event.type.startswith("NDOF"):
            return {"PASS_THROUGH"}
        return {"RUNNING_MODAL"}                         # (Ctrl+Z too: the edit is not finished)


def on_point(scene, action: str) -> bool:
    """X or a right click with the mouse over one of the picked road's points: done with one undo step. False: the
    mouse is not on a point – the key is somebody else's."""
    h = STATE["hover"]
    r = OR.picked(scene)
    if ready(scene) and h is not None and h[0] == "middle" and OR.picked_junction(scene) is not None:
        return _on_middle(scene, action)
    if ready(scene) and h is not None and h[0] == "middle" and OR.picked_interchange(scene) is not None:
        return _on_interchange(scene, action)
    if not ready(scene) or h is None or h[0] != "point" or r is None or h[1] >= len(r.points):
        return False
    i = h[1]
    try:
        if action == "PIN":
            words = OR.pin_words(scene, r.id, i)
            OR.pick(scene, r.id, i)
        else:
            OR.delete_point(scene, r.id, i)
            words = f"Point {i + 1} of {r.id} was deleted"
            STATE["hover"] = None
            _quiet()
            OR.pick(scene, r.id, max(i - 1, 0))
        OW._push("Pin a road's height" if action == "PIN" else "Delete a road point")
        OR.say(words)
    except T.TerrainError as exc:
        OR.say(str(exc), bad=True)
        _say(" ".join(str(exc).split()), bad=True)
    maker_window.redraw()
    return True


def _on_middle(scene, action: str) -> bool:
    """X / a right click on the picked crossing's or roundabout's middle."""
    j = OR.picked_junction(scene)
    try:
        if action == "PIN":
            jid = j.id
            on = not j.follow
            OR.change_junction(scene, jid, **({"follow": True} if on else {"z": round(float(j.z), 3)}))
            words = f"{jid} follows the ground again" if on else \
                f"{jid} is pinned at {OR._show(OR.junction(scene, jid).z)} – Follow the ground is off"
        else:
            words = OR.remove_junction(scene, j.id)
            STATE["hover"] = None
            _quiet()
        OW._push("Pin a junction's height" if action == "PIN" else "Remove the roundabout")
        OR.say(words)
    except T.TerrainError as exc:
        OR.say(str(exc), bad=True)
        _say(" ".join(str(exc).split()), bad=True)
    maker_window.redraw()
    return True


def _on_interchange(scene, action: str) -> bool:
    """X / a right click on the picked interchange's middle."""
    iid = OR.picked_interchange(scene).id
    try:
        if action == "PIN":
            iv = OR.interchange(scene, iid)
            on = not iv.follow
            OR.change_interchange(scene, iid, **({"follow": True} if on else {"z": round(float(iv.z), 3)}))
            words = f"{iid} follows the ground again" if on else \
                f"{iid} is pinned at {OR._show(OR.interchange(scene, iid).z)} – Follow the ground is off"
        else:
            OR.remove_interchange(scene, iid)
            words = f"{iid} was removed"
            STATE["hover"] = None
            _quiet()
        OW._push("Pin an interchange's height" if action == "PIN" else "Remove the interchange")
        OR.say(words)
    except T.TerrainError as exc:
        OR.say(str(exc), bad=True)
        _say(" ".join(str(exc).split()), bad=True)
    maker_window.redraw()
    return True


def point_under(context) -> bool:
    """The mouse is over one of the picked road's points (or the picked junction's middle): X and the right mouse button are the road's there (the app's
    own X and right-click menu ask this in their poll – which add-on key Blender looks at first is not ours to say)."""
    h = STATE["hover"]
    return h is not None and h[0] in ("point", "middle") and maker_window.is_view(context) and ready(context.scene)


class FRMAKER_OT_road_point(bpy.types.Operator):
    """The Surroundings maker: deletes the road's point under the mouse (X) or pins its height (right click)"""
    bl_idname = "frmaker.road_point"
    bl_label = "Surroundings maker: a road's point"
    bl_options = set()                       # no UNDO: ``on_point`` pushes its own step (task 0565)

    action: bpy.props.EnumProperty(name="What", items=(("DELETE", "Delete", "Delete the point"),
                                                       ("PIN", "Pin", "Pin its height, or let it go")),
                                   description="What the key does with the point under the mouse")

    @classmethod
    def poll(cls, context):
        return point_under(context)

    def invoke(self, context, _event):
        return {"FINISHED"} if on_point(context.scene, self.action) else {"PASS_THROUGH"}


# ------------------------------------------------------------------------------------------------------ the drawing

def _dots(pts, colour, size: float) -> None:
    import gpu
    from gpu_extras.batch import batch_for_shader
    if not pts:
        return
    sh = gpu.shader.from_builtin("POINT_UNIFORM_COLOR")
    b = batch_for_shader(sh, "POINTS", {"pos": pts})
    for k, c in ((size + 4.0, (0.0, 0.0, 0.0, 0.8)), (size, (*colour, 1.0))):
        gpu.state.point_size_set(k)
        sh.uniform_float("color", c)
        b.draw(sh)
    gpu.state.point_size_set(1.0)


def _draw_light(scene) -> None:
    r = OR.LIGHT["road"]
    t = OR.terrain(scene)
    if t is None:
        return
    if r is not None:
        c = (*(BAD if OR.LIGHT["bad"] else LIGHT), 1.0)
        for e in OR.edge_lines(r):
            z = t.height(e[:, 0], e[:, 1]) + OR.LIFT
            _site()._lines([(float(p[0]), float(p[1]), float(h)) for p, h in zip(e, z)], c, 2.0, "LINE_STRIP")
    for x, y, k in OR.LIGHT["rings"]:
        _site()._lines(circle(t, x, y, k), (*(BAD if OR.LIGHT["bad"] else LIGHT), 1.0), 2.0, "LINE_STRIP")
    for P in OR.LIGHT["lines"]:
        z = t.height(P[:, 0], P[:, 1]) + OR.LIFT
        _site()._lines([(float(p[0]), float(p[1]), float(h)) for p, h in zip(P, z)],
                       (*(BAD if OR.LIGHT["bad"] else LIGHT), 1.0), 2.0, "LINE_STRIP")
    _dots(OR.LIGHT["dots"], LIGHT, 7.0)


def draw_view() -> None:
    ctx = bpy.context
    if not maker_window.is_view(ctx) or ctx.scene is None:
        return
    scene = ctx.scene
    try:
        import gpu
        gpu.state.blend_set("ALPHA")
        gpu.state.depth_test_set("NONE")
        h = STATE["hold"]
        if OR.LIGHT["road"] is not None or OR.LIGHT["dots"] or OR.LIGHT["rings"] or OR.LIGHT["lines"]:
            _draw_light(scene)
        r = OR.picked(scene) if scene.fresing.maker.tab == "OUTDOOR" else None
        if r is not None and (h is not None or not _others()):
            sh = shape(r)
            _site()._lines(sh["line"], (*LIGHT, 1.0), 1.5, "LINE_STRIP")
            pinned = {i for i, _z in r.pins} | {i for i in range(len(r.points)) if OR.pinned(scene, r, i)}
            on = STATE["hover"][1] if STATE["hover"] is not None and STATE["hover"][0] == "point" else -1
            _dots([k for i, k in enumerate(sh["knots"]) if i not in pinned], LIGHT, 8.0)
            _dots([k for i, k in enumerate(sh["knots"]) if i in pinned], PINNED, 8.0)
            _dots([k for i, k in enumerate(sh["knots"]) if i == on], WARM, 11.0)
        j = OR.picked_junction(scene) if scene.fresing.maker.tab == "OUTDOOR" else None
        if j is not None and (h is not None or not _others()):
            t = OR.terrain(scene)
            on = STATE["hover"][0] if STATE["hover"] is not None else ""
            for k, (x, y, q) in enumerate(rings(j)):
                _site()._lines(circle(t, x, y, q), (*(WARM if on == "ring" and k == 0 else LIGHT), 1.0), 1.5,
                               "LINE_STRIP")
            _dots([(*j.at, j.z + OR.LIFT)], WARM if on == "middle" else (LIGHT if j.follow else PINNED),
                  11.0 if on == "middle" else 9.0)
        iv = OR.picked_interchange(scene) if scene.fresing.maker.tab == "OUTDOOR" else None
        if iv is not None and h is None:                 # task 0629e: its middle, and the ends a road goes on from
            on = STATE["hover"] is not None and STATE["hover"][0] == "middle"
            _dots([(*iv.at, iv.z + _top(iv) + OR.LIFT)], WARM if on else (LIGHT if iv.follow else PINNED), 11.0 if on else 9.0)
            on = STATE["hover"] is not None and STATE["hover"][0] == "size"
            _dots([OR.size_spot(iv)], WARM if on else LIGHT, 11.0 if on else 9.0)
        if iv is not None or (OR.drawing() is not None and MR.interchanges(scene)):
            _dots([(*p.at, q.port_z(p) + OR.LIFT) for q in ([iv] if iv is not None else MR.interchanges(scene))
                   for p in q.ports()], PINNED, 8.0)
        gpu.state.blend_set("NONE")
    except Exception as exc:  # noqa: BLE001 – drawing must never break the view
        if not _SHAPE.get("said"):
            _SHAPE["said"] = True
            print("Fresing Render: the road's points could not be drawn:", exc)


# ---------------------------------------------------------------------------------------------------- the registering

REGISTERS_ITSELF = True                     # task 0585e: its register() registers CLASSES (blender/registry.py)
CLASSES = (FRMAKER_OT_road_hover, FRMAKER_OT_road_grab, FRMAKER_OT_road_point)


@bpy.app.handlers.persistent
def _on_load(_d=None):
    STATE.update(hover=None, hold=None, mine="", mouse=(0, 0))
    _SHAPE.clear()
    OR.no_light()


def register():
    for c in CLASSES:
        c.__doc__ = " ".join((c.__doc__ or "").split())
        bpy.utils.register_class(c)
    if _on_load not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(_on_load)
    if bpy.app.background:
        return
    _H.append(bpy.types.SpaceView3D.draw_handler_add(draw_view, (), "WINDOW", "POST_VIEW"))
    kc = bpy.context.window_manager.keyconfigs.addon
    if kc is None:
        return
    km = kc.keymaps.new(name="Window", space_type="EMPTY")
    _KEYS.append((km, km.keymap_items.new(FRMAKER_OT_road_hover.bl_idname, "MOUSEMOVE", "ANY", head=True)))
    km = kc.keymaps.new(name="3D View", space_type="VIEW_3D")
    for value in ("PRESS", "DOUBLE_CLICK"):
        _KEYS.append((km, km.keymap_items.new(FRMAKER_OT_road_grab.bl_idname, "LEFTMOUSE", value, head=True)))
    # beside the app's own X (Remove) and right-click menu: over a point these, else theirs (``point_under``)
    km = kc.keymaps.new(name="Object Mode", space_type="EMPTY")
    for key, action in (("X", "DELETE"), ("DEL", "DELETE"), ("RIGHTMOUSE", "PIN")):
        kmi = km.keymap_items.new(FRMAKER_OT_road_point.bl_idname, key, "PRESS")
        kmi.properties.action = action
        _KEYS.append((km, kmi))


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
