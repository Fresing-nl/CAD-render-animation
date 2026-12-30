"""Taking hold of a railway track in the Surroundings maker's view (task 0904c; as a road's points, ``maker_roads_view``: **no button first**).
On the Outdoor tab, in the 3D view and on the Map, with and without a terrain:

* the track under the mouse says so on the help line; a click picks it. A turnout or crossing is picked at its middle;
* the **picked track** shows its line, its points and the radius of each bend: press on a point and drag it, press on the line to put a point
  in and drag on, **X** over a point deletes it. An end dropped on another track makes a turnout there, one pulled off lets go;
* while a point moves **a light form follows the mouse**; the real track, its bed and the ground come after as fast as they can be worked out
  (``Hold.due``) and always at the release. Esc puts everything back;
* what does not fit is a red dot at its place, with its words for the picked track.

**One undo step per edit**, pushed at the release (task 0565); Ctrl+Z is swallowed while a point is held. The mouse handling, the lines and the
help line's manners are ``maker_site_view``'s and ``maker_roads_view``'s. What is under the mouse is found in the picture (pixels), so a track
on a bank, a bridge or a machine is found where it is seen. Nothing here is saved.
"""

from __future__ import annotations

import math
import time

import bpy
import numpy as np

from ..core import rail_draw as D
from ..core import rail_net as N
from ..core.rail_line import RailError
from . import maker_rail_works as K
from . import maker_rails as W
from . import maker_window
from . import ops_maker_rails as OR
from . import ops_maker_water as OW
from . import ops_rail_works as OP
from . import rails

POINT_PX, LINE_PX, CLICK_PX = 12, 9, 4       # as the roads'
REST, QUICK = 0.2, 0.12
STEP = 4.0                       # m between the places of a track the mouse is held against
SAID_MOST = 6                    # problems whose words stand in the view
LIGHT, WARM, PINNED, BAD = (0.35, 0.75, 1.0), (1.0, 0.55, 0.1), (1.0, 0.85, 0.2), (1.0, 0.25, 0.2)

# hover = ("point", Handle) | ("line", metre) | ("track", id) | ("node", id)
STATE: dict = {"hover": None, "hold": None, "mine": ""}
_SHAPE: dict = {}
_H: list = []
_KEYS: list = []
WORDS = {"point": "Point {n} of {name}: drag to move it · X deletes it", "join": "The end of {name}: drag it along the track it joins, or off it",
         "line": "Press on {name}'s line to put a point in, and drag it", "track": "Click to pick {name}", "node": "Click to pick {name}",
         "end": "An end of {name}: drag it along the track"}
DRAG = "Let go to keep it · Esc puts it back"


def _site():
    from . import maker_site_view
    return maker_site_view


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
    """Tracks can be taken hold of now: the Outdoor tab with tracks, no tool, no drag, no lock."""
    if scene is None or getattr(scene, "fresing", None) is None or scene.fresing.maker.tab != "OUTDOOR":
        return False
    from . import maker_roads_view
    if STATE["hold"] is not None or maker_roads_view.STATE["hold"] is not None or _site().STATE["hold"] is not None:
        return False
    return not _others() and not _site()._lock_on() and rails.collection(scene) is not None and rails.net(scene) is not None


# ------------------------------------------------------------------------------------------------- what is under it

def shape(scene) -> dict:
    """Every track as places in the world, and the picked one's line, points and bends: worked out once per change."""
    w = rails.worked(scene)
    i = OR.picked(scene)
    if _SHAPE.get("w") is w and _SHAPE.get("pick") == i:
        return _SHAPE
    if _SHAPE.get("w") is not w:
        ids, pts, ms, who = [], [], [], []
        for k, t in (w.tracks.items() if w is not None else ()):
            if "/" in k:
                continue
            s = np.linspace(0.0, t.length, max(2, int(t.length / STEP) + 1))
            pts.append(np.column_stack([t.line.at(s)[0], t.height(s)[0] + OR.LIFT]))
            ms.append(s)
            who.append(np.full(len(s), len(ids)))
            ids.append(k)
        nodes = []
        for k in (w.net.works if w is not None else ()):
            q = K.middle(scene, k.id)
            if q is not None:
                nodes.append((k.id, (q[0], q[1], q[2] + OR.LIFT)))
        for k, n in (w.nodes.items() if w is not None else ()):
            t = w.tracks[n.track]
            m = n.mid[0] if n.mid else n.m
            q = t.line.at(m)[0]
            nodes.append((k, (float(q[0]), float(q[1]), float(t.height(m)[0]) + OR.LIFT)))
        _SHAPE.clear()
        _SHAPE.update(w=w, ids=ids, pts=np.vstack(pts) if pts else np.zeros((0, 3)), m=np.concatenate(ms) if ms else np.zeros(0),
                      who=np.concatenate(who) if who else np.zeros(0, int), nodes=nodes,
                      problems=[(p, _at(w, p)) for p in (w.problems if w is not None else ())])
    _SHAPE.update(pick=i, line=[], handles=[], bends=[], ends=[(*p[:2], p[2] + OR.LIFT) for p in K.ends(scene, i)] if w is not None else [])
    if w is not None and i in w.tracks:
        t = w.tracks[i]
        s = np.linspace(0.0, t.length, max(2, int(t.length / 2.0) + 1))
        _SHAPE.update(line=np.column_stack([t.line.at(s)[0], t.height(s)[0] + OR.LIFT]).tolist())
        for h in D.handles(w, i):
            _SHAPE["handles"].append((h, (h.x, h.y, float(t.height(h.m)[0]) + OR.LIFT)))
            r = D.radius_of(w, i, h.i)[0] if h.what == "point" else 0.0
            if r:
                q = t.line.at(h.m)[0]
                _SHAPE["bends"].append(((float(q[0]), float(q[1]), float(t.height(h.m)[0]) + OR.LIFT), r))
    return _SHAPE


def _at(w, p) -> tuple:
    t = w.tracks.get(p.track)
    return p.x, p.y, (float(t.height(min(max(p.m, 0.0), t.length))[0]) if t is not None else 0.0) + OR.LIFT


def _pixels(area, P) -> tuple:
    """(pixels Nx2, whether in front of the eye) of places in the world."""
    region = maker_window.view_region(area)
    M = np.array(area.spaces.active.region_3d.perspective_matrix)
    q = np.asarray(P, float).reshape(-1, 3) @ M[:, :3].T + M[:, 3]
    front = q[:, 3] > 1e-6
    k = np.where(front, q[:, 3], 1.0)
    return np.column_stack([(0.5 + 0.5 * q[:, 0] / k) * region.width, (0.5 + 0.5 * q[:, 1] / k) * region.height]), front


def nearest(area, sh: dict, x: float, y: float) -> tuple | None:
    """(pixels off, track's id, metre, place) of the track line nearest the mouse."""
    if len(sh["pts"]) < 2:
        return None
    q, front = _pixels(area, sh["pts"])
    a, b = q[:-1], q[1:]
    ok = (sh["who"][:-1] == sh["who"][1:]) & front[:-1] & front[1:]
    d = b - a
    k = np.clip(((x - a[:, 0]) * d[:, 0] + (y - a[:, 1]) * d[:, 1]) / np.maximum((d * d).sum(1), 1e-9), 0.0, 1.0)
    off = np.hypot(a[:, 0] + k * d[:, 0] - x, a[:, 1] + k * d[:, 1] - y)
    off[~ok] = np.inf
    i = int(np.argmin(off))
    if not np.isfinite(off[i]):
        return None
    f = float(k[i])
    return float(off[i]), sh["ids"][int(sh["who"][i])], float((1 - f) * sh["m"][i] + f * sh["m"][i + 1]), (1 - f) * sh["pts"][i] + f * sh["pts"][i + 1]


def _behind(context, spot, p) -> bool:
    """Something of the user's, a hall or a hill stands in front of the place ``p``."""
    if context.scene.fresing.maker.outdoor.view == "MAP":
        return False
    from . import hover as H
    o, d = _site()._ray(spot)
    d = np.asarray(d, float) / max(math.hypot(*d), 1e-12)
    far = float((np.asarray(p, float) - np.asarray(o)) @ d)
    ok, loc, _n, _i, ob, _m = H.ray(context.scene, context.evaluated_depsgraph_get(), o, tuple(d))
    if not ok or ob is None or rails.is_track(getattr(ob, "original", ob)):
        return False
    return float((np.asarray(loc) - np.asarray(o)) @ d) < far - max(1.0, 0.01 * far)


def find(context, event, area) -> tuple:
    """(what a press here would take, its place in the world)."""
    scene = context.scene
    spot = _site()._spot(event, area)
    if spot is None:
        return None, None
    x, y = spot[2:]
    sh = shape(scene)
    if sh["handles"]:
        q, front = _pixels(area, [p for _h, p in sh["handles"]])
        off = np.where(front, np.hypot(q[:, 0] - x, q[:, 1] - y), np.inf)
        i = int(np.argmin(off))
        if off[i] <= POINT_PX and not _behind(context, spot, sh["handles"][i][1]):
            return ("point", sh["handles"][i][0]), sh["handles"][i][1]
    if sh["ends"]:
        q, front = _pixels(area, sh["ends"])
        off = np.where(front, np.hypot(q[:, 0] - x, q[:, 1] - y), np.inf)
        i = int(np.argmin(off))
        if off[i] <= POINT_PX:
            return ("end", i), sh["ends"][i]
    if sh["nodes"]:
        q, front = _pixels(area, [p for _k, p in sh["nodes"]])
        off = np.where(front, np.hypot(q[:, 0] - x, q[:, 1] - y), np.inf)
        i = int(np.argmin(off))
        if off[i] <= POINT_PX and sh["nodes"][i][0] != sh["pick"] and not _behind(context, spot, sh["nodes"][i][1]):
            return ("node", sh["nodes"][i][0]), sh["nodes"][i][1]
    got = nearest(area, sh, x, y)
    if got is None:
        return None, None
    off, tid, m, p = got
    if off > max(LINE_PX, min(1.0 / max(_site().metres_per_px(area, tuple(p)), 1e-6), 60.0)) or _behind(context, spot, p):
        return None, None                                # (near by, the whole width between the rails is the track)
    if tid != sh["pick"]:
        return ("track", tid), tuple(p)
    if off <= LINE_PX and not next(t for t in rails.net(scene).tracks if t.id == tid).beside:
        return ("line", m), tuple(p)
    return None, None


def hover(context, event):
    """One mouse move: what is under it, said on the help line."""
    scene = context.scene
    if not ready(scene):
        if STATE["hold"] is None and STATE["hover"] is not None:
            STATE["hover"] = None
            maker_window.redraw()
        return None
    area = maker_window.area_of(maker_window.window_of(context))
    now, _p = find(context, event, area) if area is not None else (None, None)
    was = STATE["hover"]
    if now != was:
        STATE["hover"] = now
        if now is None:
            _quiet()
        elif was is None or was[0] != now[0] or now[0] != "line":
            net, i = rails.net(scene), OR.picked(scene)
            key = now[1].what if now[0] == "point" else now[0]
            _say(WORDS[key].format(n=now[1].i + 1 if now[0] == "point" else "", name=OR.name(net, i if now[0] in ("point", "line", "end") else now[1])))
        maker_window.redraw()
    return now


# ---------------------------------------------------------------------------------------------------------- one drag

class Hold:
    """A point of the picked track taken hold of (``m``: a new one put in at that metre). The net before it is ``base``: every place is
    worked out from it."""

    def __init__(self, scene, tid: str, h, p, m: float | None = None):
        self.scene, self.tid, self.h, self.m, self.z = scene, tid, h, m, float(p[2])
        self.snap, self.base = W.snapshot(scene), rails.worked(scene)
        self.follows = self.base.net.track(tid).follow
        self.xy = (float(p[0]), float(p[1]))
        self.off = (0.0, 0.0)
        self.on = None                                   # the track an end is over
        self.shown, self.changed, self.moved, self.pressed = None, False, False, None
        self.cost, self.at, self.done_at, self.bad = 0.0, time.perf_counter(), 0.0, ""

    def is_end(self) -> bool:
        t = self.base.net.track(self.tid)
        return self.h is not None and not t.closed and (self.h.what == "join" or self.h.i in (0, len(t.points) - 1))

    def ground(self, ray):
        """The place under the mouse a point is dragged to: on the ground for a track that follows it, else at the track's own height."""
        from . import maker_terrain as MT
        t = MT.current(self.scene)
        g = t.ray(*ray) if self.follows and t is not None else None
        g = tuple(float(v) for v in g[:2]) if g is not None else _site()._on_plane(ray, self.z - OR.LIFT)
        return g

    def to(self, g, reach: float) -> None:
        self.moved = True
        self.xy = (g[0] + self.off[0], g[1] + self.off[1])
        self.on = D.hit(self.base, *self.xy, reach, skip=(self.tid,)) if self.is_end() else None
        self.at = time.perf_counter()
        self.light()

    def net(self) -> N.Net:
        return D.insert(self.base, self.tid, self.m, self.xy)[0] if self.m is not None else D.move(self.base, self.tid, self.h, self.xy, self.on)

    def light(self) -> None:
        try:
            w = N.work(D.only(self.net(), (self.tid,)))
            t = w.tracks[self.tid]
            off = [p for p in w.problems if p.track == self.tid and p.kind in ("bend", "room", "s_bend", "turnout")]
            z0 = self.base.tracks[self.tid]
            lines = OR.rail_lines(t, OR.LIFT)
            if self.follows:                             # over the ground as it lies now
                g = W.ground(self.scene)
                for ln in lines:
                    q = np.asarray(ln)
                    q[:, 2] = g(q[:, 0], q[:, 1]) + OR.LIFT + 0.7
                    ln[:] = q.tolist()
            OR.LIGHT.update(lines=lines, dots=[(*self.xy, float(z0.height(0.0)[0]) if not self.follows else lines[0][0][2])], bad=bool(off))
            self.bad, self.warn = "", off[0].words if off else ""
        except RailError as exc:
            self.bad, self.warn = str(exc), ""
            OR.LIGHT["bad"] = True

    def due(self, now: float) -> bool:
        if not self.moved or self.shown == self.xy or self.bad:
            return False
        return now - self.done_at >= 2.0 * self.cost if self.cost <= QUICK else now - self.at >= REST

    def follow(self) -> None:
        """The real track, its bed and what hangs on it at the point's place; a refusal is kept in ``bad``."""
        t0 = time.perf_counter()
        try:
            net = self.net()
            self.changed = True
            W.apply(self.scene, net, (self.tid,), old=self.base)
            self.bad = ""
        except OR.ERRORS as exc:
            self.bad = " ".join(str(exc).split())
        self.shown = self.xy
        self.done_at = time.perf_counter()
        self.cost = self.done_at - t0

    def words(self) -> None:
        text = self.bad or self.warn
        if text:
            _say(f"{text} · {DRAG}", bad=True)
            return
        _say((f"Joins {OR.name(self.base.net, self.on.track)} · " if self.on is not None else "") + DRAG)

    def back(self) -> None:
        """Esc: as it was. The ground was written meanwhile: one undo step (task 0565)."""
        if self.changed:
            W.put_back(self.scene, self.snap)
            OW._push("Track put back")

    def drop(self) -> bool:
        """Released: the last place made real, one undo step. False: refused – the track is as it was."""
        if self.shown != self.xy or self.bad:
            self.follow()
        if self.bad:
            OR.say(self.bad, bad=True)
            if self.changed:
                W.put_back(self.scene, self.snap)
                OW._push("Track put back")
            return False
        OR.pick(self.scene, self.tid, self._place())
        OW._push("Add a track point" if self.m is not None else "Move a track point")
        ps = OR.problems(self.scene, self.tid)
        joined = f"{OR.name(rails.net(self.scene), self.tid)} joins {OR.name(self.base.net, self.on.track)}" if self.on is not None else ""
        OR.say(joined or (ps[0].words if ps else ""), bad=bool(ps) and not joined)
        return True

    def _place(self) -> int:
        """Which point it is now (an end that joined or came off changes the count)."""
        hs = [(math.dist((h.x, h.y), self.xy), h.i) for h in D.handles(rails.worked(self.scene), self.tid) if h.what == "point"]
        return min(hs)[1] if hs else 0


def take(context, event, area):
    """The press: a Hold, "picked" (another track, a turnout, a crossing) or None (not ours)."""
    scene = context.scene
    what, p = find(context, event, area)
    if what is None:
        return None
    if what[0] in ("track", "node"):
        OR.pick(scene, what[1], 0)
        OR.say("")
        return "picked"
    i = OR.picked(scene)
    if what[0] == "end":
        h = OP.Hold(scene, i, what[1], p)
    elif what[0] == "point":
        h = Hold(scene, i, what[1], p)
        if what[1].what == "point":
            OR.pick(scene, i, what[1].i)
    else:
        h = Hold(scene, i, None, p, what[1])
    h.pressed = (event.mouse_x, event.mouse_y)
    g = h.ground(_site()._ray(_site()._spot(event, area)))
    h.off = (p[0] - g[0], p[1] - g[1]) if g is not None else (0.0, 0.0)
    return h


# ------------------------------------------------------------------------------------ the operators the keymap starts

class FRMAKER_OT_rail_hover(bpy.types.Operator):
    """The Surroundings maker: says what a press on the track under the mouse does"""
    bl_idname = "frmaker.rail_hover"
    bl_label = "Surroundings maker: track under the mouse"
    bl_options = {"INTERNAL"}

    @classmethod
    def poll(cls, context):
        return maker_window.window_of(context) is not None

    def invoke(self, context, event):
        try:
            hover(context, event)
        except Exception as exc:  # noqa: BLE001 – a mouse move never stops the app
            print("Fresing Render: the track under the mouse was not found:", exc)
        return {"PASS_THROUGH"}


class FRMAKER_OT_rail_grab(bpy.types.Operator):
    """The Surroundings maker: drag a track's point, press on its line to add one, click another track to pick it"""
    bl_idname = "frmaker.rail_grab"
    bl_label = "Surroundings maker: change a track"
    bl_options = set()                       # no UNDO: the release pushes its own step (task 0565)

    @classmethod
    def poll(cls, context):
        return maker_window.is_view(context) and ready(context.scene)

    def invoke(self, context, event):
        try:
            h = take(context, event, context.area)
        except Exception as exc:  # noqa: BLE001 – then the click is Blender's own
            print("Fresing Render: the track was not taken hold of:", exc)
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
            net = rails.net(context.scene)
            gone = maker_window.window() is None or not self._area.spaces or net is None or not any(t.id == h.tid for t in net.tracks)
        except ReferenceError:
            gone = True
        if gone or STATE["hold"] is not h:
            return self._end("CANCELLED")
        if event.type in {"ESC", "RIGHTMOUSE"} and event.value == "PRESS":
            h.back()
            return self._end("CANCELLED")
        if event.type == "LEFTMOUSE" and event.value == "RELEASE":
            if not h.moved:                              # a click on a point: picked (its bend shows on the page)
                return self._end("FINISHED")
            return self._end("FINISHED" if h.drop() else "CANCELLED")
        if event.type in OW.MOVES:
            if not h.moved and math.dist(h.pressed, (event.mouse_x, event.mouse_y)) < CLICK_PX:
                return {"RUNNING_MODAL"}
            spot = _site()._spot(event, self._area)
            g = h.ground(_site()._ray(spot)) if spot is not None else None
            if g is not None:
                h.to(g, min(max(LINE_PX * _site().metres_per_px(self._area, (*g, h.z)), 1.5), 25.0))
        if h.due(time.perf_counter()):
            h.follow()
        if h.moved:
            h.words()
            maker_window.redraw()
        if event.type in OW.NAVIGATE or event.type.startswith("NDOF"):
            return {"PASS_THROUGH"}
        return {"RUNNING_MODAL"}                         # (Ctrl+Z too: the edit is not finished)


def on_point(scene) -> bool:
    """X with the mouse over one of the picked track's points: deleted, one undo step. False: the key is somebody else's."""
    h, i = STATE["hover"], OR.picked(scene)
    if not ready(scene) or h is None or h[0] != "point" or not i:
        return False
    try:
        W.delete_point(scene, i, h[1])
        STATE["hover"] = None
        _quiet()
        net = rails.net(scene)
        OR.pick(scene, i, max(h[1].i - 1, 0))
        OW._push("Delete a track point")
        OR.say(f"A point of {OR.name(net, i)} was deleted")
    except OR.ERRORS as exc:
        OR.say(str(exc), bad=True)
        _say(" ".join(str(exc).split()), bad=True)
    maker_window.redraw()
    return True


def point_under(context) -> bool:
    """The mouse is over one of the picked track's points: X is the track's there (the app's own X asks this in its poll)."""
    h = STATE["hover"]
    return h is not None and h[0] == "point" and maker_window.is_view(context) and ready(context.scene)


class FRMAKER_OT_rail_point(bpy.types.Operator):
    """The Surroundings maker: deletes the track's point under the mouse (X)"""
    bl_idname = "frmaker.rail_point"
    bl_label = "Surroundings maker: a track's point"
    bl_options = set()                       # no UNDO: ``on_point`` pushes its own step (task 0565)

    @classmethod
    def poll(cls, context):
        return point_under(context)

    def invoke(self, context, _event):
        return {"FINISHED"} if on_point(context.scene) else {"PASS_THROUGH"}


# ------------------------------------------------------------------------------------------------------ the drawing

def _shown(ctx) -> bool:
    return maker_window.is_view(ctx) and ctx.scene is not None and ctx.scene.fresing.maker.tab == "OUTDOOR"


def _failed(exc) -> None:
    if not _H or not getattr(_failed, "said", False):    # drawing must never break the view
        _failed.said = True
        print("Fresing Render: the track's points could not be drawn:", exc)


def draw_view() -> None:
    ctx = bpy.context
    if not _shown(ctx):
        return
    try:
        import gpu
        from .maker_roads_view import _dots
        lines = _site()._lines
        gpu.state.blend_set("ALPHA")
        gpu.state.depth_test_set("NONE")
        colour = BAD if OR.LIGHT["bad"] else LIGHT
        for ln in OR.LIGHT["lines"]:
            lines(ln, (*colour, 1.0), 2.0, "LINE_STRIP")
        _dots(OR.LIGHT["dots"], LIGHT, 7.0)
        if rails.collection(ctx.scene) is not None and STATE["hold"] is None and not _others():
            sh = shape(ctx.scene)
            on = STATE["hover"][1] if STATE["hover"] is not None and STATE["hover"][0] in ("point", "node") else None
            if sh["line"]:
                lines(sh["line"], (*LIGHT, 1.0), 1.5, "LINE_STRIP")
                _dots([p for h, p in sh["handles"] if h.what == "point" and h != on], LIGHT, 8.0)
                _dots([p for h, p in sh["handles"] if h.what == "join" and h != on], PINNED, 8.0)
                _dots([p for h, p in sh["handles"] if h == on], WARM, 11.0)
            _dots([p for k, p in sh["nodes"] if k in (sh["pick"], on)], WARM, 10.0)
            _dots(sh["ends"], LIGHT, 9.0)
            _dots([p for _p, p in sh["problems"][:200]], BAD, 7.0)
        gpu.state.blend_set("NONE")
    except Exception as exc:  # noqa: BLE001
        _failed(exc)


def draw_words() -> None:
    """The picked track's bends ("R 190 m") and what does not fit about it, at the place."""
    ctx = bpy.context
    if not _shown(ctx) or rails.collection(ctx.scene) is None or STATE["hold"] is not None or _others():
        return
    try:
        import blf
        sh = shape(ctx.scene)
        if not sh["pick"]:
            return
        said = {id(p) for p in OR.problems(ctx.scene, sh["pick"])}
        text = [(p, f"R {OR._show(r)}", (1.0, 1.0, 1.0, 1.0)) for p, r in sh["bends"]]
        text += [(at, p.words, (*BAD, 1.0)) for p, at in sh["problems"] if id(p) in said][:SAID_MOST]
        if not text:
            return
        q, front = _pixels(ctx.area, [t[0] for t in text])
        size = 12.0 * ctx.preferences.system.ui_scale
        blf.size(0, size)
        blf.enable(0, blf.SHADOW)
        blf.shadow(0, 5, 0.0, 0.0, 0.0, 1.0)
        taken = []
        for (_p, words, colour), (x, y), ok in zip(text, q, front):
            if not ok or not (0 <= x < ctx.region.width and 0 <= y < ctx.region.height):
                continue
            x, y = x + size, y + 0.6 * size
            while any(abs(y - b) < 1.3 * size and abs(x - a) < 20 * size for a, b in taken):
                y += 1.3 * size
            taken.append((x, y))
            blf.color(0, *colour)
            blf.position(0, float(x), float(y), 0)
            blf.draw(0, words)
        blf.disable(0, blf.SHADOW)
    except Exception as exc:  # noqa: BLE001
        _failed(exc)


# ---------------------------------------------------------------------------------------------------- the registering

REGISTERS_ITSELF = True                     # task 0585e: its register() registers CLASSES (blender/registry.py)
CLASSES = (FRMAKER_OT_rail_hover, FRMAKER_OT_rail_grab, FRMAKER_OT_rail_point)


@bpy.app.handlers.persistent
def _on_load(_d=None):
    STATE.update(hover=None, hold=None, mine="")
    _SHAPE.clear()
    OR.no_light()
    OR.say("")


def register():
    for c in CLASSES:
        c.__doc__ = " ".join((c.__doc__ or "").split())
        bpy.utils.register_class(c)
    if _on_load not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(_on_load)
    if bpy.app.background:
        return
    _H.append(bpy.types.SpaceView3D.draw_handler_add(draw_view, (), "WINDOW", "POST_VIEW"))
    _H.append(bpy.types.SpaceView3D.draw_handler_add(draw_words, (), "WINDOW", "POST_PIXEL"))
    kc = bpy.context.window_manager.keyconfigs.addon
    if kc is None:
        return
    km = kc.keymaps.new(name="Window", space_type="EMPTY")
    _KEYS.append((km, km.keymap_items.new(FRMAKER_OT_rail_hover.bl_idname, "MOUSEMOVE", "ANY", head=True)))
    km = kc.keymaps.new(name="3D View", space_type="VIEW_3D")
    for value in ("PRESS", "DOUBLE_CLICK"):
        _KEYS.append((km, km.keymap_items.new(FRMAKER_OT_rail_grab.bl_idname, "LEFTMOUSE", value, head=True)))
    km = kc.keymaps.new(name="Object Mode", space_type="EMPTY")      # beside the app's own X (Remove): ``point_under``
    for key in ("X", "DEL"):
        _KEYS.append((km, km.keymap_items.new(FRMAKER_OT_rail_point.bl_idname, key, "PRESS")))


def unregister():
    while _KEYS:
        km, kmi = _KEYS.pop()
        try:
            km.keymap_items.remove(kmi)
        except (ReferenceError, RuntimeError):
            pass
    while _H:
        h = _H.pop()
        try:
            bpy.types.SpaceView3D.draw_handler_remove(h, "WINDOW")
        except (ValueError, RuntimeError):
            pass
    if _on_load in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(_on_load)
    for c in reversed(CLASSES):
        try:
            bpy.utils.unregister_class(c)
        except RuntimeError:
            pass
