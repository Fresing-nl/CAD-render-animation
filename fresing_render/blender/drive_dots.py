"""The drives' paths in the 3D view (task 0846c): the ``Source`` of ``drive_view.py`` for ``scene.fresing.drives``.

Which path shows: with 4 Motion > Drive along a path open every drive, the picked one with its dots; else the drive of the
machine or prop that is selected. A line is worked out once and kept until its drive changes; its heights are looked at
again in a quiet moment after the scene changed (never while something is drawn).
"""

from __future__ import annotations

import math
import time
from dataclasses import replace

import bpy
import numpy as np

from ..core import drive as D
from ..core import drive_edit as E
from ..core import drive_take
from ..core import manoeuvres as M
from . import drive as DR
from . import drive_view as V
from . import hover

LIFT = 0.03                        # m: the line lies this much over the ground
FINE, COARSE = 600, 220             # places along a line: standing still, in a drag
QUIET = 0.7                        # s after the scene's last change before the heights are looked at again
_LINES: dict = {}                  # name -> {"key", "line", "gen"}
_AGAIN = {"due": 0.0}


class DriveLine(V.Line):
    """A drive's line with what its words need: per row of ``way`` the piece, the metres and the place along it."""
    piece: np.ndarray
    s: np.ndarray
    place: np.ndarray
    dirs: np.ndarray
    track = None


def _label(p: D.Piece, kind: str, k: int, unit) -> tuple:
    v = float(getattr(p, DR.KEYS[kind])[k, 1])
    if kind == "speed":
        t = f"{v / unit[0]:.3g} {unit[1]}"
        return t, f"Speed {t}"
    t = f"{math.degrees(v):+.0f}°"
    return t, f"Turned {t[1:]} to the {'left' if v >= 0 else 'right'}"


def make_line(scene, item, drive: D.Drive, surface, most: int = FINE, track=None) -> DriveLine:
    """The line of ``drive`` (the item's own, or the copy in the hand)."""
    model = DR.model_of(item, drive)
    runs = [(i, p, D.curve_of(p, model)) for i, p in enumerate(drive.pieces) if p.kind == "drive"]
    total = sum(cv.length for _i, _p, cv in runs) or 1.0
    way, piece, ss, place, dirs, breaks = [], [], [], [], [], []
    for i, p, cv in runs:
        n = max(int(cv.length / max(total / most, 0.05)), 2)
        s = np.unique(np.r_[np.linspace(0.0, cv.length, n + 1), cv.at_to_s(np.arange(p.last + 1.0))])
        if way:
            breaks.append(sum(len(w) for w in way))
        way.append(np.asarray(cv.point(s), float).reshape(-1, 2))
        ss.append(s)
        place.append(np.asarray(cv.s_to_at(s), float))
        dirs.append(np.asarray(cv.heading(s), float) + (math.pi if p.reverse else 0.0))
        piece.append(np.full(len(s), i))
    for i, a in _own(item, drive, model):                          # task 0843c: from where she lies to her bow, for the dot of a turn or a wait
        if way:
            breaks.append(sum(len(w) for w in way))
        way.append(a)
        s = np.linspace(0.0, math.dist(a[0], a[-1]), len(a))
        ss.append(s)
        place.append(s / max(s[-1], 1e-9))
        dirs.append(np.full(len(a), math.atan2(a[-1][1] - a[0][1], a[-1][0] - a[0][0])))
        piece.append(np.full(len(a), i))
    xy = np.vstack(way) if way else np.zeros((0, 2))
    m = DR.measured(item)
    if not len(xy):
        z = np.zeros(0)
    elif item.ride == DR.LEVEL and hasattr(surface, "walk"):
        z = np.full(len(xy), surface.z + m["gap"])
    elif hasattr(surface, "line"):
        z = surface.line(xy) + LIFT
    else:
        z = np.asarray(surface.height(xy[:, 0], xy[:, 1]), float) + LIFT
    ln = DriveLine(key="drive:" + item.name, way=np.c_[xy, z], title=item.name, breaks=tuple(breaks))
    ln.piece, ln.s, ln.place = (np.concatenate(v) if v else np.zeros(0) for v in (piece, ss, place))
    ln.dirs = np.concatenate(dirs) if dirs else np.zeros(0)
    ln.dots = _dots(ln, drive, item)
    if track is not None:
        _real(ln, drive, item, model, track)
    return ln


def _own(item, drive: D.Drive, model) -> list:
    """[(piece, points from where she lies to her bow)] of the turns on the spot and the waits no path point stands for."""
    own = [i for i, p in enumerate(drive.pieces) if p.kind == "spin"] + E.own_waits(drive)
    if not own:
        return []
    ahead = 0.5 * DR.measured(item)["size"][0]
    at = M.places(drive, model)
    out = []
    for i in own:
        x, y, h = at[i][1]
        k = np.linspace(0.0, ahead * (1.0 if drive.pieces[i].kind == "spin" else 0.5), 9)
        out.append((i, np.c_[x + k * math.cos(h), y + k * math.sin(h)]))
    return out


def row_of(ln: DriveLine, i: int, at: float) -> float:
    k = np.nonzero(ln.piece == i)[0]
    return float(np.interp(at, ln.place[k], k)) if len(k) else 0.0


def at_of(ln: DriveLine, row: float) -> tuple:
    """(piece, place along it in points) of a row."""
    j = int(min(max(round(row), 0), len(ln.piece) - 1))
    i = int(ln.piece[j])
    k = np.nonzero(ln.piece == i)[0]
    return i, float(np.interp(row, k, ln.place[k]))


def _end(p) -> int:
    """The point a piece ends at: a loop's is its first one."""
    return 0 if p.closed else len(p.points) - 1


def _dots(ln: DriveLine, drive: D.Drive, item) -> list:
    unit = DR.unit_of(item)
    out: list = []
    n = 0
    alone = set(E.own_waits(drive))
    for i, p in enumerate(drive.pieces):
        if p.kind == "spin" or i in alone:
            row = row_of(ln, i, 1.0)
            if p.kind == "spin":
                a = math.degrees(E.turned_by(p))
                out.append(V.Dot(("turn", i, 0), "heading", V.place_at(ln.way, row), row, f"turns {a:+.0f}°",
                                 f"Turns {abs(a):.0f}° to the {'left' if a >= 0 else 'right'} on the spot"))
            else:
                out.append(V.Dot(("stand", i, 0), "stop", V.place_at(ln.way, row), row, f"stands {p.seconds:.3g} s",
                                 f"Holds her place for {p.seconds:.3g} s"))
        if p.kind != "drive":
            continue
        for j in range(len(p.points)):
            if j == 0 and any(len(D._joined(drive, a, _end(drive.pieces[a]))) > 1 and
                              math.hypot(*(drive.pieces[a].points[_end(drive.pieces[a])] - p.points[0])) <= E.SAME
                              for a in range(i) if drive.pieces[a].kind == "drive"):
                continue                                         # the place where the piece before it ended has its dot
            n += 1
            wait = E.wait_at(drive, i, j)
            middle = wait is not None and 0 < j == len(p.points) - 1 and E._next_drive(drive, i) is not None
            stop = bool(wait) or middle
            row = row_of(ln, i, float(j))
            label = f"stands {wait:.3g} s" if wait and wait >= 0.1 else "stops" if middle else ""      # (a driven way stands for one row)
            out.append(V.Dot(("point", i, j), "stop" if stop else "point", V.place_at(ln.way, row), row, label,
                             f"Point {n}" + (f", it {label}" if label else "")))
        for kind in ("speed", "heading"):
            keys = getattr(p, DR.KEYS[kind])
            for k in range(len(keys) if keys is not None else 0):
                if kind == "speed" and keys[k, 1] <= 0.0:        # (a recording's own start and end)
                    continue
                row = row_of(ln, i, float(keys[k, 0]))
                out.append(V.Dot((kind, i, k), kind, V.place_at(ln.way, row), row, *_label(p, kind, k, unit)))
    return out


def _real(ln: DriveLine, drive, item, model, track) -> None:
    """Where it really goes beside its path, and why."""
    ln.track = track
    ln.real, ln.notes = [], []
    tol = max(0.05, D.tolerance(model))
    for a, b, most in E.off_line(track, tol):
        a, b = max(a - 1, 0), min(b + 1, len(track) - 1)
        k = np.unique(np.linspace(a, b, min(b - a + 1, 300)).astype(int))
        i = int(track.piece[(a + b) // 2])
        r = np.nonzero(ln.piece == i)[0]
        if not len(r):
            continue
        z = np.interp(track.s[k], ln.s[r], ln.way[r, 2])
        ln.real.append(np.c_[track.x[k], track.y[k], z])
        j = a + int(np.argmax(np.abs(track.off[a:b + 1])))
        lim = model.limits(0.0)
        why = f"turns no tighter than {D.length_text(lim.r_min)}" if D.curve_of(drive.pieces[i], model).too_tight(lim.r_min) \
            else "steers onto its path"
        ln.notes.append(((float(track.x[j]), float(track.y[j]), float(np.interp(track.s[j], ln.s[r], ln.way[r, 2]))),
                         f"{D.length_text(most)} wide: {why}"))
    ln.foot = f"{D.length_text(E.metres(track))} · {track.seconds:.1f} s"


# ------------------------------------------------------------------------------------------------------- one edit

class DriveWork(V.Work):
    def __init__(self, scene, item, line: DriveLine):
        self.scene, self.item_name = scene, item.name
        self.drive = DR.read(item)
        self.drive = replace(self.drive, extra=dict(self.drive.extra))
        self.below = None                                         # the ground: looked at when something moves over it
        self.line = line
        self.job = None
        self.name = "Change a path"

    @property
    def item(self):
        it = DR.get(self.scene, self.item_name)
        if it is None:
            raise ValueError("This drive is gone.")
        return it

    def _ground(self):
        if self.below is None:
            self.below = DR._ground(self.scene)
        return self.below

    def _below(self, drive):
        """The ground for a plan; a vessel's sea needs none (task 0843b)."""
        return None if drive.kind in DR.SURFACES else self._ground()

    def _is(self, drive: D.Drive, dot_id=None):
        """The copy is ``drive`` now: checked, its line drawn at once, its real way in the moments after (``rest``)."""
        item = self.item
        D.check(drive, DR.model_of(item, drive))
        ln = make_line(self.scene, item, drive, DR.surface_of(self.scene, item, self._below(drive), drive), COARSE)
        ln.foot = self.line.foot
        self.drive, self.line = drive, ln
        self.job = None
        self.wants = True
        return next((d for d in ln.dots if d.id == dot_id), None)

    wants = False

    def rest(self, budget: float) -> bool:
        if not self.wants:
            return True
        item = self.item
        try:
            if self.job is None:
                self.job = DR.planner(self.scene, item, 25.0, self.drive, self._below(self.drive))
            if self.job.step(budget):
                self.wants = False
                _real(self.line, self.drive, item, DR.model_of(item, self.drive), self.job.track)
        except ValueError as exc:
            self.wants = False
            V.say(exc, bad=True)
        return False                                             # (drawn once more with it)

    def ground(self, origin, direction):
        item = self.item
        z = None
        if item.ride != DR.LEVEL and self.drive.kind not in DR.CARRIED:
            z = self._ground().ray(origin, direction)
        if z is None:
            z = float(self.line.way[0, 2]) if len(self.line.way) else 0.0
        if abs(direction[2]) < 1e-6:
            return None
        t = (z - origin[2]) / direction[2]
        if not 0.0 < t < 5000.0:
            return None
        p = origin + direction * t
        return float(p[0]), float(p[1]), z

    # ---- the edits ----
    def move(self, dot, at):
        what, i, j = dot.id
        if what == "stand":
            raise ValueError("She lies here: draw a path to have her go somewhere else.")
        if what == "turn":                                         # her bow follows the mouse
            x, y, h = M.places(self.drive, DR.model_of(self.item, self.drive))[i][0]
            to = math.atan2(at[1] - y, at[0] - x)
            was = E.turned_by(self.drive.pieces[i])
            a = D.nearest_turn(to, h + was) - h
            self.name = "Change a turn"
            return self._is(E.set_own(self.drive, i, math.radians(round(math.degrees(a)))), dot.id)
        d = D.move_point(self.drive, i, j, at[:2])
        d.extra = dict(d.extra)
        first = next(k for k, p in enumerate(d.pieces) if p.kind == "drive")
        if (i, j) == (first, 0) and len(at) > 2 and self.item.ride != DR.LEVEL:
            d.extra["z"] = round(float(at[2]), 4)
        self.name = "Move a path's point"
        return self._is(d, dot.id)

    def slide(self, dot, row):
        what, i, k = dot.id
        if what in DR.OWN_DOTS:
            return dot
        to, at = at_of(self.line, row)
        p = self.drive.pieces[i]
        at = at if to == i else 0.0 if to < i else float(p.last)
        d, k = E.set_key(self.drive, i, DR.KEYS[what], at, float(getattr(p, DR.KEYS[what])[k, 1]), k)
        self.name = f"Move a {what} dot"
        return self._is(d, (what, i, k))

    def turn(self, dot, notches, fine):
        what, i, k = dot.id
        if what == "point":
            was = E.wait_at(self.drive, i, k)
            step = 0.1 if fine else 1.0
            d, i, k = E.stop_at(self.drive, i, k, max(round((was or 0.0) + notches * step, 1), 0.0))
            self.name = "Change how long it stands"
            return self._is(d, ("point", i, k))
        if what in DR.OWN_DOTS:
            p = self.drive.pieces[i]
            if what == "stand":
                v = max(round(p.seconds + notches * (0.1 if fine else 1.0), 1), 0.0)
            else:
                v = round(math.degrees(E.turned_by(p)) + notches * (1.0 if fine else 5.0), 1)
                v = math.radians(v if abs(v) >= 1.0 else math.copysign(5.0, notches))      # (past 0 it turns the other way)
            self.name = "Change how long it stands" if what == "stand" else "Change a turn"
            return self._is(E.set_own(self.drive, i, v), dot.id)
        at, v = getattr(self.drive.pieces[i], DR.KEYS[what])[k]
        if what == "speed":
            one = DR.unit_of(self.item)[0]
            q = v / one
            q = round(q + notches * (0.1 if fine else 1.0 if q >= 3.0 + (notches < 0) else 0.5), 2)
            v = max(q, 0.1) * one
        else:
            v = math.radians(round(math.degrees(v) + notches * (1.0 if fine else 5.0), 1))
        d, k = E.set_key(self.drive, i, DR.KEYS[what], float(at), v, k)
        self.name = f"Change a {what} dot"
        return self._is(d, (what, i, k))

    def add(self, row):
        i, at = at_of(self.line, row)
        d = D.add_point(self.drive, i, at)
        self.name = "Add a path point"
        return self._is(d, ("point", i, int(math.floor(at)) + 1))

    def add_key(self, what: str, row: float):
        i, at = at_of(self.line, row)
        if what == "speed":
            v = E.speed_at(self.drive, i, at, float(self.item.speed))
        else:
            if not DR.slides(self.item):
                raise ValueError("This thing always looks the way it goes.")
            v = E.heading_at(self.drive, i, at)
        d, k = E.set_key(self.drive, i, DR.KEYS[what], at, v)
        self.name = f"Add a {what} dot"
        return self._is(d, (what, i, k))

    def stop(self, dot, row, on: bool = True):
        """It stops here (on the line: a new point there), or goes on again."""
        if dot is None:
            dot = self.add(row)
        _w, i, j = dot.id
        d, i, j = E.stop_at(self.drive, i, j, 2.0) if on else E.go_on(self.drive, i, j)
        self.name = "Stop on the way" if on else "Go on without a stop"
        return self._is(d, ("point", i, j))

    def delete(self, dot):
        what, i, k = dot.id
        d = self.drive
        if what in DR.OWN_DOTS:
            self._is(E.drop_own(d, i))
            self.name = "Delete a turn" if what == "turn" else "Delete a wait"
            return
        if what != "point":
            self._is(E.delete_key(d, i, DR.KEYS[what], k))
            self.name = f"Delete a {what} dot"
            return
        if len(D._joined(d, i, k)) > 1:                            # a stop on the way: the stop and its point go
            d, i, k = E.go_on(d, i, k)
        self._is(D.delete_point(d, i, k))
        self.name = "Delete a path point"

    def keep(self, context):
        DR.write(context.scene, self.item, self.drive)


# -------------------------------------------------------------------------------------------------- what is shown

def _panel_open() -> bool:
    from . import panels
    try:
        return panels.is_open("FRESING_PT_drive") and panels.is_open("FRESING_PT_motion")
    except Exception:  # noqa: BLE001 - before the panels are there
        return False


def current(context):
    """The drive whose dots show: the picked row while the panel is open, else the one of what is selected."""
    scene = context.scene
    if scene is None or getattr(scene, "fresing", None) is None or not len(DR.items(scene)):
        return None
    if _panel_open():
        return DR.active(scene)
    ob = context.view_layer.objects.active if context.view_layer is not None else None
    if ob is None or not ob.select_get():
        return None
    got = DR.drive_of(scene, ob)
    it = DR.active(scene)
    return it if got is not None and it is not None and it.thing == got.thing else got


def line_of(scene, item, active: bool) -> DriveLine | None:
    """The item's line, kept. None when it cannot be drawn (its thing is gone, its data is damaged)."""
    key = (item.data, round(item.speed, 6), round(item.radius, 6), item.measured, item.ride, DR.unit_of(item)[1])
    got = _LINES.get(item.name)
    if got is None or got["key"] != key:
        got = {"key": key, "line": None, "gen": hover._B["gen"], "why": ""}
        try:
            got["why"] = DR.problem(scene, item)
            if not got["why"]:
                got["line"] = make_line(scene, item, DR.read(item), DR.surface_of(scene, item), track=DR.track_of(scene, item))
        except (ValueError, RuntimeError) as exc:
            got["why"] = str(exc)
        if len(_LINES) > 60:
            _LINES.clear()
        _LINES[item.name] = got
    elif got["gen"] != hover._B["gen"]:
        _ask_again()
    if got["line"] is not None:
        got["line"].active = active
    return got["line"]


def _ask_again() -> None:
    _AGAIN["due"] = time.monotonic() + QUIET
    if not bpy.app.background and not bpy.app.timers.is_registered(_again):
        bpy.app.timers.register(_again, first_interval=QUIET)


def _again():
    """The scene changed a moment ago: the lines' heights are looked at again."""
    left = _AGAIN["due"] - time.monotonic()
    if left > 0.01:
        return left
    screen = getattr(bpy.context, "screen", None)
    if V.STATE["hold"] is not None or V._busy() or getattr(screen, "is_animation_playing", False):
        return QUIET
    gen = hover._B["gen"]
    old = [n for n, g in _LINES.items() if g["gen"] != gen]
    for n in old:
        del _LINES[n]
    if old:
        V.STATE["hover"] = None
        V.redraw()
    return None


class Drives(V.Source):
    def shown(self, context) -> list:
        it = current(context)
        from . import cable_run
        if it is None or cable_run.owns(it):                       # (the cable run draws its own line)
            return []
        scene = context.scene
        every = DR.items(scene) if _panel_open() else (it,)
        return [ln for ln in (line_of(scene, q, q == it) for q in every if not cable_run.owns(q)) if ln is not None]

    def _item(self, context, line):
        it = DR.get(context.scene, line.key.partition(":")[2])
        if it is None:
            raise ValueError("This drive is gone.")
        return it

    def work(self, context, line):
        return DriveWork(context.scene, self._item(context, line), line)

    def pick(self, context, line, dot):
        it = self._item(context, line)
        context.scene.fresing.drives_index = context.scene.fresing.drives.find(it.name)
        DR.pick(it, dot.id if dot is not None else None)
        for a in context.window.screen.areas if context.window is not None else ():
            a.tag_redraw()

    def outline(self, context, line, row):
        it = self._item(context, line)
        m = DR.measured(it)
        j = int(min(max(round(row), 0), len(line.way) - 1))
        x, y, z = V.place_at(line.way, row)
        h = float(line.dirs[j])
        if line.track is not None:
            t = _row_in_track(line, row)
            if t is not None:
                x, y, h = float(line.track.x[t]), float(line.track.y[t]), float(line.track.heading[t])
        L, W = m["size"][0] / 2, m["size"][1] / 2
        nose = min(0.3 * L, W)
        p = np.array([(L - nose, W), (L, 0.0), (L - nose, -W), (-L, -W), (-L, W), (L - nose, W)]) + m["box"]
        c, s = math.cos(h), math.sin(h)
        return np.c_[x + p[:, 0] * c - p[:, 1] * s, y + p[:, 0] * s + p[:, 1] * c, np.full(len(p), z)]

    def words(self, context, line, dot, row):
        out = []
        if dot is not None and dot.text:
            out.append(dot.text)
        item = self._item(context, line)
        i = dot.id[1] if dot is not None else at_of(line, row)[0]
        hold = V.STATE["hold"]
        drive = hold.work.drive if hold is not None and hold.line is line else DR.read(item)
        if i < len(drive.pieces) and drive.pieces[i].samples is not None:      # task 0846d: said before it is changed
            out.append(drive_take.stretch_words(drive.pieces[i]))
        t = _row_in_track(line, row)
        if t is not None:
            tr = line.track
            one, unit = DR.unit_of(item)
            way = float(np.hypot(np.diff(tr.x[:t + 1]), np.diff(tr.y[:t + 1])).sum())
            v = math.hypot(tr.u[t], tr.v[t])
            out.append(f"{D.length_text(way)} · {tr.t[t]:.1f} s · {v / one:.3g} {unit}")
        if V.STATE["hold"] is not None:
            out.append(line.foot)
            return out
        out.append({None: "Press for a new point · right click: stop here, speed",
                    "point": "Drag it · X deletes it · right click: stop here",
                    "stop": "Drag it · wheel: how long it stands · X deletes it",
                    "turn": "Drag her bow round · wheel changes it · X deletes it", "stand": "Wheel: how long she holds it · X deletes it"}
                   .get((dot.id[0] if dot.id[0] in DR.OWN_DOTS else dot.kind) if dot is not None else None, "Drag it along the line · wheel changes it · X deletes it"))
        return out

    def menu(self, layout, context, line, dot, row):
        def do(what, text, icon):
            layout.operator("fresing.drive_here", text=text, icon=icon).what = what
        i = dot.id[1] if dot is not None else at_of(line, row)[0]
        P = DR.read(self._item(context, line)).pieces
        if i < len(P) and P[i].kind == "drive" and (dot is None or dot.id[0] == "point"):
            do("STOP", "Stop here", "PAUSE") if dot is None or dot.kind != "stop" else do("GO", "Go on without a stop", "PLAY")
            do("SPEED", "Speed dot here", "DRIVER_DISTANCE")
            if DR.slides(self._item(context, line)):
                do("HEADING", "Turn dot here", "ORIENTATION_GIMBAL")
        if dot is not None:
            do("DELETE", "Delete it", "X")
        layout.separator()
        layout.operator_context = "INVOKE_DEFAULT"
        op = layout.operator("fresing.drive_live", text="Drive again from here…", icon="LOOP_FORWARDS")
        op.again, op.here = True, True
        layout.operator("fresing.drive_draw", text="Add to the end of the path…", icon="GREASEPENCIL").more = True


def _row_in_track(line: DriveLine, row: float) -> int | None:
    """The frame at which it passes a place of its line."""
    if line.track is None or not len(line.piece):
        return None
    i, _at = at_of(line, row)
    k = np.nonzero(line.track.piece == i)[0]
    if not len(k):
        return None
    r = np.nonzero(line.piece == i)[0]
    s = float(np.interp(row, r, line.s[r]))
    return int(k[min(int(np.searchsorted(line.track.s[k], s - 1e-6)), len(k) - 1)])


SOURCE = Drives()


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
