"""Where a train goes, in the 3D view (task 0905e2): the ``Source`` of ``drive_view.py`` for ``scene.fresing.trains``.

The line is the way of the end that goes first. On it: where the train stands (drag it to another place on a track), its stops (drag, wheel = how long
it stands, X), the turnouts it meets the blades of first (a click or the wheel: the other way) and the points it only passes. A press on the line puts a
point there it has to pass; dragged to another track it goes that way.
"""

from __future__ import annotations

from dataclasses import replace

import bpy
import numpy as np

from ..core import rail_drive as R
from ..core.drive import length_text
from ..core.rail_net import Place
from . import drive_view as V
from . import rail_drive as T

LIFT = 0.05                          # m the line lies over the rails
MOST = 500                           # places along a line
WIDE = 1.6                           # m from the middle of the outline to its side
REACH_PX = 16                        # px: the mouse this near a track means it
_LINES: dict = {}                    # name -> (ride, its line)


class TripLine(V.Line):
    """Per row of ``way``: the track, its metre, the way along it, the second, the stretch."""
    track: list
    m: np.ndarray
    d: np.ndarray
    t: np.ndarray
    k: np.ndarray
    ride = None


def make_line(scene, name: str, ride: R.Ride, trip: R.Trip | None) -> TripLine:
    w, L = ride.worked, ride.train.length
    runs = [(k, q) for k, q in enumerate(ride.stretches) if q.move is None and abs(q.b - q.a) > 1e-6]
    total = sum(abs(q.b - q.a) for _k, q in runs) or 1.0
    way, breaks, track, ms, ds, ts, ks = [], [], [], [], [], [], []
    n, last = 0, None
    for k, q in runs:
        fwd = q.b > q.a
        lo, hi = (q.a, q.b) if fwd else (q.b - L, q.a - L)
        when = np.linspace(q.t0, q.t1, max(int((q.t1 - q.t0) * 2), 8))
        s_at = np.asarray(q.at(when)[0], float) - (0.0 if fwd else L)
        legs, s = q.line.cut(lo, hi), []
        rows = []
        for tid, a, b, d in legs:
            c = max(int(abs(b - a) / max(total / MOST, 0.25)), 1) + 1
            at = np.linspace(a, b, c)
            rows.append((tid, at, d))
            s.append(np.abs(at - a) + (s[-1][-1] if s else lo))
        if not fwd:
            rows, s = [(tid, at[::-1], -d) for tid, at, d in rows[::-1]], [x[::-1] for x in s[::-1]]
        if n and last != fwd:
            breaks.append(n)
        last = fwd
        for (tid, at, d), x in zip(rows, s):
            way.append(w.tracks[tid].at(at).mid + (0.0, 0.0, LIFT))
            track += [tid] * len(at)
            ms.append(at)
            ds.append(np.full(len(at), d))
            ts.append(np.interp(x, s_at, when) if fwd else np.interp(-x, -s_at, when))
            ks.append(np.full(len(at), k))
            n += len(at)
    ln = TripLine(key="train:" + name, way=np.vstack(way) if way else np.zeros((0, 3)), title=name, breaks=tuple(breaks))
    ln.track, ln.ride = track, ride
    ln.m, ln.d, ln.t, ln.k = (np.concatenate(v) if v else np.zeros(0) for v in (ms, ds, ts, ks))
    if trip is not None:
        ln.dots = _dots(ln, w, ride, trip)
    ln.foot = f"{length_text(total if runs else 0.0)} · {ride.seconds:.0f} s"
    return ln


def spot(w, track: str, m: float) -> tuple:
    p = w.tracks[track].at(np.array([float(m)])).mid[0]
    return float(p[0]), float(p[1]), float(p[2]) + LIFT


def goal_rows(ln: TripLine, trip: R.Trip) -> list:
    """The row of the line where each of its places lies."""
    out, at = [], 0
    tracks = np.array(ln.track)
    for g in trip.goals:
        k = np.nonzero(tracks[at:] == g.track)[0] + at if len(ln.track) else np.zeros(0, int)
        if len(k):
            off = np.abs(ln.m[k] - g.m)
            near = k[off <= off.min() + 0.05]
            at = int(near[0])
        out.append(at)
    return out


def _dots(ln: TripLine, w, ride, trip) -> list:
    """The places first, then the turnouts it can take another way at."""
    a = trip.at
    out = [V.Dot(("at",), "point", spot(w, a.track, a.m), 0.0, "" if trip.goals else "stands here", "The front of the train stands here")]
    for i, (g, row) in enumerate(zip(trip.goals, goal_rows(ln, trip))):
        last = i == len(trip.goals) - 1
        label = "" if g.through else f"stands {g.wait:.3g} s" if g.wait else "ends" if last else "stops"
        text = "It runs on through here" if g.through else f"Stop {1 + sum(1 for q in trip.goals[:i] if not q.through)}" + \
            (f", it stands {g.wait:.3g} s" if g.wait else "")
        out.append(V.Dot(("goal", i), "point" if g.through else "stop", spot(w, g.track, g.m), float(row), label, text))
    for node, n in choices(w, ride, trip).items():
        at = spot(w, n.track, n.m)
        row = int(np.argmin(np.linalg.norm(ln.way - at, axis=1))) if len(ln.way) else 0
        out.append(V.Dot(("node", node), "heading", at, float(row), "", f"Turnout {w.name(node)}"))
    return out


def choices(w, ride, trip) -> dict:
    """{turnout: its ``Node``} of those the train meets the blades of first on its way."""
    out = {}
    for _n, r in ride.routes:
        for _m, node, *_x in r.sets:
            if node not in out and node in w.nodes and w.nodes[node].shape not in R.TABLES and R._choices(w, ride, node):
                try:                                       # (only where there is another way to the same places)
                    R.other_way(w, trip, node, ride.train)
                except ValueError:
                    continue
                out[node] = w.nodes[node]
    return out


def pointed(w, o, d, reach_of) -> tuple | None:
    """(track, metre, (x, y, z)) of the track a ray means; ``reach_of(metres away)`` -> how far beside it still counts. What stands on the track, trees
    and the ground are looked through: only the tracks count."""
    from ..core import rail_draw
    o, d = np.asarray(o, float), np.asarray(d, float)
    d = d / max(float(np.linalg.norm(d)), 1e-12)
    if abs(d[2]) < 1e-6:
        return None
    if getattr(w, "_fr_floors", None) is None:             # the heights where tracks lie, half a metre apart
        z = np.concatenate([np.asarray(t.height(np.linspace(0.0, t.length, int(t.length / 40.0) + 2))[0], float) for i, t in w.tracks.items() if "/" not in i]
                           or [np.zeros(1)])
        f = np.unique(np.round(z * 2.0) / 2.0)
        w._fr_floors = f if len(f) <= 16 else np.linspace(f[0], f[-1], 16)
    best = None
    for z in w._fr_floors:
        got = None
        for _ in range(3):
            t = (z - o[2]) / d[2]
            if not 0.0 < t < 20000.0:
                got = None
                break
            p = o + d * t
            got = rail_draw.hit(w, float(p[0]), float(p[1]), max(reach_of(t), 4.0 if got is None else 0.0))
            if got is None:
                break
            m = got.m
            laid = w.tracks[got.track]
            if got.end:                                    # (near a free end ``hit`` means the end itself)
                m = float(np.clip(laid.line.locate(np.array([p[0]]), np.array([p[1]]))[0][0], 0.0, laid.length))
            z = float(laid.height(np.array([m]))[0][0])
        if got is None:
            continue
        q = laid.at(np.array([m])).mid[0]
        off = float(np.linalg.norm(np.cross(q - o, d)))
        if off <= reach_of(t) and (best is None or off < best[0] - 1e-6):
            best = (off, got.track, round(m, 2), (float(q[0]), float(q[1]), float(q[2])))
    return best[1:] if best else None


def reach(region, rv3d):
    """``reach_of`` for a view: some pixels, at least a rail's half gauge beside the middle."""
    P = np.array(rv3d.window_matrix, float)
    flat = not rv3d.is_perspective
    per = 2.0 / max(abs(P[1, 1]) * region.height, 1e-9) * REACH_PX * V._scale()
    return lambda t: max(per if flat else per * t, 1.2)


def ray(region, rv3d, m) -> tuple:
    from bpy_extras import view3d_utils
    return np.array(view3d_utils.region_2d_to_origin_3d(region, rv3d, m), float), np.array(view3d_utils.region_2d_to_vector_3d(region, rv3d, m), float)


def outline_at(ride, stretch, s: float) -> np.ndarray:
    """A ring round the train with its front at the metre ``s`` of the stretch's line, flat over the track."""
    L, line, w = ride.train.length, stretch.line, ride.worked
    left, right = [], []
    for tid, a, b, d in line.cut(s - L, s):
        at = w.tracks[tid].at(np.linspace(a, b, max(int(abs(b - a) / 3.0), 1) + 1))
        side = np.stack([-at.ahead[:, 1], at.ahead[:, 0], np.zeros(len(at.m))], -1) * d * WIDE
        left.append(at.mid + side + (0.0, 0.0, LIFT))
        right.append(at.mid - side + (0.0, 0.0, LIFT))
    if not left:
        return np.zeros((0, 3))
    a, b = np.vstack(left), np.vstack(right)
    tip = 0.5 * (a[-1] + b[-1])
    u = b[-1] - a[-1]
    tip = tip + np.array([-u[1], u[0], 0.0]) / max(np.linalg.norm(u), 1e-9) * 1.5
    return np.vstack([a, tip[None], b[::-1], a[:1]])


# ------------------------------------------------------------------------------------------------------- one edit

class TripWork(V.Work):
    def __init__(self, scene, item, line: TripLine):
        if item.plays == "HAND" and item.hand:
            raise ValueError("This is your drive by hand. Choose 'Where you click' in the panel to change its stops")
        self.scene, self.item_name, self.line = scene, item.name, line
        self.trip, self.w, self.train = T.read(item), T.worked(scene), T.train_of(scene, item)
        self.on = None
        self.name = "Change where a train goes"

    def _is(self, trip: R.Trip, dot_id=None):
        ride = R.drive(self.w, trip, self.train)
        self.trip, self.line = trip, make_line(self.scene, self.item_name, ride, trip)
        return next((d for d in self.line.dots if d.id == dot_id), None)

    def ground(self, origin, direction):
        self.on = pointed(self.w, origin, direction, lambda t: max(0.02 * t, 3.0))
        return self.on[2] if self.on is not None else None

    def move(self, dot, at):
        if self.on is None:
            raise ValueError("A train stays on the tracks")
        tid, m, _p = self.on
        if dot.id[0] == "at":
            was = self.w.tracks[self.trip.at.track].line.at(np.array([self.trip.at.m]))[1][0] * self.trip.at.way
            new = self.w.tracks[tid].line.at(np.array([m]))[1][0]
            place = T.settled(self.w, self.train, Place(tid, m, 1 if float(was @ new) >= 0.0 else -1))
            self.name = "Move a train"
            return self._is(replace(self.trip, at=place), dot.id)
        if dot.id[0] != "goal":
            raise ValueError("Click the turnout for its other way")
        self.name = "Move a train's stop"
        return self._is(T.with_goal(self.trip, dot.id[1], track=tid, m=m, way=0), dot.id)

    def slide(self, dot, row):
        raise ValueError("Click the turnout for its other way")

    def turn(self, dot, notches, fine):
        if dot.id[0] == "node":
            return self.other(dot)
        if dot.id[0] != "goal":
            raise ValueError("Drag it along the track")
        g = self.trip.goals[dot.id[1]]
        self.name = "Change how long a train stands"
        return self._is(T.with_goal(self.trip, dot.id[1], wait=max(round(g.wait + notches * (0.5 if fine else 5.0 if g.wait >= 30 + 5 * (notches < 0) else 1.0), 1), 0.0)),
                        dot.id)

    def other(self, dot):
        self.name = "Take the other way at a turnout"
        return self._is(R.other_way(self.w, self.trip, dot.id[1], self.train), dot.id)

    def add(self, row, through: bool = True):
        ln = self.line
        if not len(ln.track):
            raise ValueError("Press Send it and click where it goes")
        j = int(min(max(round(row), 0), len(ln.track) - 1))
        i = next((i for i, r in enumerate(goal_rows(ln, self.trip)) if r >= j), len(self.trip.goals))
        speed = self.trip.goals[i].speed if i < len(self.trip.goals) else 0.0
        g = R.Goal(ln.track[j], round(float(ln.m[j]), 2), speed=speed, through=through)
        self.name = "Add a place a train passes" if through else "Add a stop of a train"
        return self._is(replace(self.trip, goals=(*self.trip.goals[:i], g, *self.trip.goals[i:])), ("goal", i))

    def stop(self, dot, row, on: bool = True):
        """It stops here (on the line: a new place), or runs on through."""
        if dot is None or dot.id[0] != "goal":
            return self.add(row, not on)
        i = dot.id[1]
        if not on and i == len(self.trip.goals) - 1:
            raise ValueError("Its last place is where it ends: click another one after it first")
        self.name = "Stop on the way" if on else "Go on without a stop"
        return self._is(T.with_goal(self.trip, i, through=not on, **({} if on else {"wait": 0.0})), dot.id)

    def delete(self, dot):
        if dot.id[0] != "goal":
            raise ValueError("The train has to stand somewhere" if dot.id[0] == "at" else "A turnout stays: click it for its other way")
        i = dot.id[1]
        goals = [g for k, g in enumerate(self.trip.goals) if k != i]
        while goals and goals[-1].through:                 # (a way ends at a stop)
            goals.pop()
        self.name = "Delete a stop of a train"
        self._is(replace(self.trip, goals=tuple(goals)))

    def keep(self, context):
        item = T.get(self.scene, self.item_name)
        if item is None:
            raise ValueError("This train is gone")
        T.write(self.scene, item, self.trip)


# -------------------------------------------------------------------------------------------------- what is shown

def _panel_open() -> bool:
    from . import panels, ui
    try:
        return panels.is_open("FRESING_PT_drive") and panels.is_open("FRESING_PT_motion") and ui.fold_is_open("trains")
    except Exception:  # noqa: BLE001 - before the panels are there
        return False


def current(context):
    """The train whose dots show: the picked row while its part of the panel is open, else the one that is selected."""
    scene = context.scene
    if scene is None or getattr(scene, "fresing", None) is None or not len(T.items(scene)):
        return None
    ob = context.view_layer.objects.active if context.view_layer is not None else None
    if ob is not None and ob.select_get():
        got = T.of_object(scene, ob)
        if got is not None:
            return got
    return T.active(scene) if _panel_open() else None


def line_of(scene, item, active: bool = True) -> TripLine | None:
    """Its line, kept; None while it cannot drive."""
    try:
        ride = T.ride_of(scene, item)
    except ValueError:
        return None
    got = _LINES.get(item.name)
    if got is None or got[0] is not ride:
        hand = item.plays == "HAND" and item.hand
        got = (ride, make_line(scene, item.name, ride, None if hand else T.read(item)))
        if len(_LINES) > 40:
            _LINES.clear()
        _LINES[item.name] = got
    got[1].active = active
    return got[1]


class Trains(V.Source):
    def shown(self, context) -> list:
        it = current(context)
        if it is None:
            return []
        every = T.items(context.scene) if _panel_open() else (it,)
        return [ln for ln in (line_of(context.scene, q, q == it) for q in every) if ln is not None]

    def _item(self, context, line):
        it = T.get(context.scene, line.key.partition(":")[2])
        if it is None:
            raise ValueError("This train is gone")
        return it

    def work(self, context, line):
        return TripWork(context.scene, self._item(context, line), line)

    def pick(self, context, line, dot):
        it = self._item(context, line)
        if dot is not None and dot.id[0] == "node" and not (V.STATE["hold"] is not None and V.STATE["hold"].changed):
            V.edit(context, self, line, lambda w: w.other(dot))
            return
        T.pick(context.scene, it, dot.id[1] if dot is not None and dot.id[0] == "goal" else -1)
        for a in context.window.screen.areas if context.window is not None else ():
            a.tag_redraw()

    def outline(self, context, line, row):
        if not len(line.track):
            return outline_at(line.ride, line.ride.stretches[0], line.ride.stretches[0].a) if line.ride.stretches else None
        j = int(min(max(round(row), 0), len(line.track) - 1))
        q = line.ride.stretches[int(line.k[j])]
        return outline_at(line.ride, q, float(q.at(np.array([line.t[j]]))[0][0]))

    def words(self, context, line, dot, row):
        out = [dot.text] if dot is not None and dot.text else []
        if len(line.track) and (dot is None or dot.id[0] != "at"):
            j = int(min(max(round(row), 0), len(line.track) - 1))
            one, unit = T._unit()
            v = abs(float(line.ride.motion(np.array([line.t[j]]))[1][0])) * 3.6 / one
            out.append(f"{line.t[j]:.0f} s · {v:.0f} {unit}" if dot is None or dot.id[0] != "goal" else f"{line.t[j]:.0f} s")
        if V.STATE["hold"] is not None:
            return out + [line.foot]
        if not line.dots:
            return out + ["As you drove it by hand"]
        kind = dot.id[0] if dot is not None else ""
        return out + [{"": "Press for a place it has to pass, drag that to another track · right click: stop here",
                       "at": "Drag it to another place on a track", "node": "Click: the other way",
                       "goal": "Drag it to another place on a track · " + ("X deletes it" if dot is not None and dot.kind == "point" else
                                                                        "wheel: how long it stands · X deletes it")}[kind]]

    def menu(self, layout, context, line, dot, row):
        def do(what, text, icon):
            layout.operator("fresing.train_here", text=text, icon=icon).what = what
        kind = dot.id[0] if dot is not None else ""
        if kind == "node":
            do("OTHER", "The other way", "ARROW_LEFTRIGHT")
        elif kind == "goal" and dot.kind == "stop":
            do("GO", "Go on without a stop", "PLAY")
        elif kind != "at" and line.dots:
            do("STOP", "Stop here", "PAUSE")
        if kind == "goal":
            do("DELETE", "Delete it", "X")
        if kind == "at":
            layout.operator("fresing.train_turn", icon="FILE_REFRESH")
        layout.separator()
        layout.operator_context = "INVOKE_DEFAULT"
        layout.operator("fresing.train_send", text="Send it further…", icon="TRACKING")


SOURCE = Trains()


@bpy.app.handlers.persistent
def _forget(_d=None):
    _LINES.clear()


def register():
    if SOURCE not in V.SOURCES:
        V.SOURCES.append(SOURCE)
    if _forget not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(_forget)


def unregister():
    if SOURCE in V.SOURCES:
        V.SOURCES.remove(SOURCE)
    if _forget in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(_forget)
