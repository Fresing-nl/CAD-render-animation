"""The cable run's line in the 3D view (task 0879b): the ``Source`` of ``drive_view.py`` for ``scene.fresing.cable_run``.

Its dots: the points the user set (a red one: the machine turns on the spot there), and where each section starts (it slides along the line).
Points that Round it added are no dots; a drag of a point beside them takes them away. What is too tight is drawn red, with its reason beside it.
In a drag the checks run in the moments the mouse stands still."""

from __future__ import annotations

import math

import bpy
import numpy as np

from ..core import drive as D
from ..core import run_ground as G
from ..core import units_text as ut
from . import cable_run as R
from . import drive as DR
from . import drive_dots as DD
from . import drive_view as V

KEY = "run:"
_LINE: dict = {}                   # {"key", "line"}: the line as it was drawn last


class RunLine(V.Line):
    s: np.ndarray                  # metres along it, per row
    knots: np.ndarray              # the row of every point of the line
    dirs: np.ndarray


def _way(q: dict, most: int) -> tuple:
    """(s, xy, heading, the row of each point): one row for every place, points included."""
    P, cut = np.asarray(q["points"], float), [0, *q["marks"], len(q["points"]) - 1]
    curves = [D.Curve(P[a:b + 1]) for a, b in zip(cut[:-1], cut[1:])]
    total = sum(c.length for c in curves)
    ss, xy, dirs, knots, at = [], [], [], [], 0.0
    n = 0
    for k, c in enumerate(curves):
        s = np.unique(np.r_[np.linspace(0.0, c.length, max(int(c.length / max(total / most, 0.05)), 2) + 1), c.knot_s])
        rows = np.searchsorted(s, np.asarray(c.knot_s) - 1e-9)
        knots += (n + rows[1 if k else 0:]).tolist()
        ss.append(at + s)
        xy.append(np.asarray(c.point(s), float).reshape(-1, 2))
        dirs.append(np.asarray(c.heading(s), float))
        at += c.length
        n += len(s)
    return np.concatenate(ss), np.concatenate(xy), np.concatenate(dirs), np.array(knots)


def make_line(scene, q: dict, rows: list, surface, worked=None, most: int = DD.FINE) -> RunLine:
    s, xy, dirs, knots = _way(q, most)
    if q["back"]:
        dirs = dirs + math.pi
    z = np.asarray(surface.line(xy), float) + DD.LIFT if surface is not None else np.full(len(xy), q["z"] or 0.0)
    ln = RunLine(key=KEY, way=np.c_[xy, z], title="Cable run")
    ln.s, ln.knots, ln.dirs = s, knots, dirs
    n = 0
    for i, row in enumerate(knots):
        if not q["own"][i] and i not in q["marks"]:
            continue
        n += 1
        turns = i in q["marks"]
        ln.dots.append(V.Dot(("point", i), "stop" if turns else "point", V.place_at(ln.way, float(row)), float(row), "turns here" if turns else "",
                             f"Point {n}" + (": tool up, turn on the spot, tool down" if turns else "")))
    for i, r in enumerate(rows):
        row = float(np.interp(r.start, s, np.arange(len(s))))
        what = f"{G.NAMES[r.kind]} · {ut.m(r.depth)}" if r.depth > 0 else f"{G.NAMES[r.kind]} · tool up"
        ln.dots.append(V.Dot(("section", i), "speed", V.place_at(ln.way, row), row, what, f"{what} from {ut.about(r.start)} on"))
    show(ln, worked)
    return ln


def show(ln: RunLine, worked) -> None:
    """What the check found, into the line."""
    ln.tight, ln.notes, ln.foot = [], [], ut.about(float(ln.s[-1]))
    run = worked.run if worked is not None else None
    if run is None:
        return
    def red(start, end):
        k = np.flatnonzero((ln.s >= start - 0.5) & (ln.s <= end + 0.5))
        if len(k) > 1:
            ln.tight.append(ln.way[k])

    for gap in run.gaps:
        if gap.slot > 0.0:
            red(gap.start, gap.end)
            p = tuple(float(np.interp(gap.start, ln.s, col)) for col in ln.way.T)
            ln.notes.append((p, f"{ut.m(gap.slot)} uncut"))
    for f in run.findings:
        if not (f.tight or f.fault):
            continue
        red(f.s0, f.s1)
        z = float(np.interp(f.s, ln.s, ln.way[:, 2]))
        ln.notes.append(((float(f.at[0]), float(f.at[1]), z), f"Too tight: {ut.about(f.radius)}, needs {ut.about(f.needs)}" if f.tight and math.isfinite(f.needs)
                         and math.isfinite(f.radius) else f.summary))


def without_added(q: dict, i: int) -> tuple:
    """(the line without the points that were added between its own points beside point ``i``, the new number of that point)."""
    own = q["own"]
    a = next((k for k in range(i - 1, -1, -1) if own[k] or k in q["marks"]), 0)
    b = next((k for k in range(i + 1, len(own)) if own[k] or k in q["marks"]), len(own) - 1)
    keep = [k for k in range(len(own)) if not a < k < b or k == i]
    return _only(q, keep), keep.index(i)


def _only(q: dict, keep: list) -> dict:
    to = {k: n for n, k in enumerate(keep)}
    return {**q, "points": np.asarray(q["points"])[keep], "own": [q["own"][k] for k in keep],
            "marks": [to[k] for k in q["marks"] if k in to and 0 < to[k] < len(keep) - 1]}


class RunWork(V.Work):
    name = "Change the cable run"

    def __init__(self, scene, line: RunLine):
        self.scene, self.line = scene, line
        self.q, self.rows = R.read(scene), R.rows_of(scene)
        self.was = self.q
        self.own = R.settings(scene).own_sections
        self.own_set = False
        self.below, self.wants = None, False

    def _ground(self):
        if self.below is None:
            self.below = DR._ground(self.scene, R.item_of(self.scene))
        return self.below

    def _surface(self):
        item = R.item_of(self.scene)
        return DR.surface_of(self.scene, item, self._ground(), DR.read(item))

    def _is(self, q: dict, dot_id=None, rows=None):
        _way(q, 50)                                               # (refused in words here)
        if rows is None:
            rows = R.rows_for(self.scene, q, [R.C.replace(r) for r in R.rows_of(self.scene)], self.own or self.own_set, self.was)
        ln = make_line(self.scene, q, rows, self._surface(), None, DD.COARSE)
        self.q, self.rows, self.line, self.wants = q, rows, ln, True
        return next((d for d in ln.dots if d.id == dot_id), None)

    def rest(self, budget: float) -> bool:
        if not self.wants:
            return True
        self.wants = False
        try:
            show(self.line, R.work_out(self.scene, self.q, self.rows))
        except ValueError as exc:
            V.say(exc, bad=True)
        return False

    def ground(self, origin, direction):
        z = self._ground().ray(origin, direction)
        z = float(self.line.way[0, 2]) if z is None else z
        if abs(direction[2]) < 1e-6:
            return None
        t = (z - origin[2]) / direction[2]
        if not 0.0 < t < 5000.0:
            return None
        p = origin + direction * t
        return float(p[0]), float(p[1]), z

    def move(self, dot, at):
        what, i = dot.id
        if what != "point":
            raise ValueError("A section's start moves along the line.")
        self.name = "Move a point of the cable run"
        q, i = without_added(self.q, i)
        q["points"] = q["points"].copy()
        q["points"][i] = at[:2]
        q["own"] = [v or k == i for k, v in enumerate(q["own"])]
        if i == 0 and len(at) > 2:
            q["z"] = float(at[2])
        return self._is(q, ("point", i))

    def slide(self, dot, row):
        what, i = dot.id
        if what != "section":
            raise ValueError("Drag a point over the ground.")
        if i == 0:
            raise ValueError("The first section starts where the line starts.")
        self.name = "Move where a section starts"
        rows = [R.C.replace(r) for r in self.rows]
        s = float(np.interp(row, np.arange(len(self.line.s)), self.line.s))
        lo = rows[i - 1].start + 1.0
        hi = rows[i + 1].start - 1.0 if i + 1 < len(rows) else float(self.line.s[-1]) - 1.0
        rows[i].start = round(min(max(s, lo), max(hi, lo)), 1)
        self.own_set = True
        return self._is(self.q, dot.id, rows)

    def turn(self, dot, notches, fine):
        what, i = dot.id
        if what != "section":
            raise ValueError("The wheel changes how deep a section is: put the mouse on its start.")
        self.name = "Change a section's depth"
        rows = [R.C.replace(r) for r in self.rows]
        rows[i].depth = round(min(max(rows[i].depth + notches * (0.05 if fine else 0.25), 0.0), 10.0), 2)
        return self._is(self.q, dot.id, rows)

    def add(self, row):
        self.name = "Add a point to the cable run"
        k = int(np.searchsorted(self.line.knots, row, side="right"))
        k = min(max(k, 1), len(self.line.knots) - 1)
        P = np.insert(np.asarray(self.q["points"], float), k, np.asarray(V.place_at(self.line.way, row))[:2], axis=0)
        own = list(self.q["own"])
        own.insert(k, True)
        return self._is({**self.q, "points": P, "own": own, "marks": [m + (m >= k) for m in self.q["marks"]]}, ("point", k))

    def mark(self, dot, row, on: bool):
        """The machine turns on the spot at this point, or no longer."""
        dot = dot or self.add(row)
        i = dot.id[1]
        if on and not 0 < i < len(self.q["own"]) - 1:
            raise ValueError("The line's first and last point have nothing to turn between.")
        self.name = "Turn on the spot" if on else "No turn on the spot"
        return self._is({**self.q, "marks": sorted({*self.q["marks"], i} if on else {*self.q["marks"]} - {i})}, ("point", i))

    def delete(self, dot):
        what, i = dot.id
        if what == "section":
            if i == 0:
                raise ValueError("The first section stays: every line has one.")
            self.name = "Delete a section"
            self.own_set = True
            self._is(self.q, None, [r for k, r in enumerate(self.rows) if k != i])
            return
        q, i = without_added(self.q, i)
        if len(q["own"]) < 3:
            raise ValueError("A line needs two points. Remove takes the whole run away.")
        self.name = "Delete a point of the cable run"
        self._is(_only(q, [k for k in range(len(q["own"])) if k != i]))

    def cut(self, row: float):
        """A new section from here on."""
        s = float(np.interp(row, np.arange(len(self.line.s)), self.line.s))
        here = [r for r in self.rows if r.start <= s][-1]
        if min(abs(r.start - s) for r in self.rows) < 1.0 or self.line.s[-1] - s < 1.0:
            raise ValueError("Another section starts here already.")
        self.name = "New section of the cable run"
        self.own_set = True
        rows = sorted([*self.rows, R.C.replace(here, start=round(s, 1))], key=lambda r: r.start)
        return self._is(self.q, ("section", next(k for k, r in enumerate(rows) if r.start == round(s, 1))), rows)

    def keep(self, context):
        q, s = self.q, R.settings(self.scene)
        if self.own_set:
            s["own_sections"] = True
        R.put(self.scene, q["points"], q["own"], q["marks"], q["back"], q["z"])
        R.keep_rows(self.scene, self.rows)
        R.apply(self.scene, sections=False)


def _panel_open() -> bool:
    from . import panels
    try:
        return panels.is_open("FRESING_PT_cable_run") and panels.is_open("FRESING_PT_motion")
    except Exception:  # noqa: BLE001 - before the panels are there
        return False


def shows(context) -> bool:
    scene = context.scene
    if scene is None or not R.there(scene):
        return False
    if _panel_open():
        return True
    ob = context.view_layer.objects.active if context.view_layer is not None else None
    top = R.machine_of(scene)
    return ob is not None and top is not None and ob.select_get() and R._below(ob, top)


def line_of(scene) -> RunLine | None:
    w = R.worked(scene)
    if w is None:
        return None
    if _LINE.get("key") is not w or _LINE.get("line") is None:
        item = R.item_of(scene)
        try:
            surface = DR.surface_of(scene, item, DR._ground(scene, item), DR.read(item)) if DR.thing_of(scene, item) is not None else None
            ln = make_line(scene, R.read(scene), R.rows_of(scene), surface, w)
        except (ValueError, RuntimeError):
            ln = None
        _LINE.update(key=w, line=ln)
    return _LINE["line"]


class Run(V.Source):
    def shown(self, context) -> list:
        ln = line_of(context.scene) if shows(context) else None
        return [ln] if ln is not None else []

    def work(self, context, line):
        return RunWork(context.scene, line)

    def pick(self, context, line, dot):
        s = R.settings(context.scene)
        if dot is not None and dot.id[0] == "section":
            s.sections_index = dot.id[1]
        for a in context.window.screen.areas if context.window is not None else ():
            a.tag_redraw()

    def outline(self, context, line, row):
        item = R.item_of(context.scene)
        m = DR.measured(item)
        x, y, z = V.place_at(line.way, row)
        h = float(line.dirs[int(min(max(round(row), 0), len(line.dirs) - 1))])
        L, W = m["size"][0] / 2, m["size"][1] / 2
        p = np.array([(L, W), (L, -W), (-L, -W), (-L, W), (L, W)]) + m["box"]
        c, s = math.cos(h), math.sin(h)
        return np.c_[x + p[:, 0] * c - p[:, 1] * s, y + p[:, 0] * s + p[:, 1] * c, np.full(len(p), z)]

    def words(self, context, line, dot, row):
        s = float(np.interp(row, np.arange(len(line.s)), line.s))
        out = [dot.text] if dot is not None and dot.text else []
        out.append(f"{ut.about(s)} of {ut.about(float(line.s[-1]))}")
        w = R.known(context.scene)
        if V.STATE["hold"] is not None:
            return out
        if w is not None and w.run is not None:
            f = next((f for f in w.run.findings if (f.tight or f.fault) and f.s0 - 0.5 <= s <= f.s1 + 0.5), None)
            if f is not None:
                out.append(f.words)
            for gap in w.run.gaps:
                if gap.slot > 0 and gap.start - 0.5 <= s <= gap.end + 0.5:
                    out.append(gap.words)
        out.append({None: "Press for a new point · right click: turn on the spot, new section",
                    "point": "Drag it · X deletes it · right click: turn on the spot"}
                   .get(dot.id[0] if dot is not None else None, "Drag it along the line · wheel: how deep · X deletes it"))
        return out

    def menu(self, layout, context, line, dot, row):
        def do(what, text, icon):
            layout.operator("fresing.run_here", text=text, icon=icon).what = what
        if dot is None or dot.id[0] == "point":
            turns = dot is not None and dot.kind == "stop"
            do("GO" if turns else "TURN", "Drive through without turning" if turns else "Turn on the spot here", "FILE_REFRESH")
        if dot is None:
            do("SECTION", "New section from here", "ADD")
        else:
            do("DELETE", "Delete it", "X")


SOURCE = Run()


def register():
    if SOURCE not in V.SOURCES:
        V.SOURCES.append(SOURCE)


def unregister():
    if SOURCE in V.SOURCES:
        V.SOURCES.remove(SOURCE)
    _LINE.clear()
