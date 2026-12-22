"""The "Lay line" window's list (task 0532e; study 0532 route C) – the rules, without Blender.

The user names the stations a cable runs over in order, from the carousel to the seabed; the window makes the one
cable of task 0532b over them. A **station** is one ``Row``: the carousel or drum the cable starts on, a tensioner (one
row: its cable rollers go with it), a sheave, a roller, a chute, a flat face where the cable starts or ends, the sea.
Rows are plain values – names and numbers, never a Blender object – kept while the app runs, never saved: a cable keeps
its own contacts, and the list is filled from those again.

Here: where a new row goes in the list and what may move (``place``, ``can_move``), what is wrong with the list before
any geometry is looked at (``list_fault``), which side of a wheel the cable passes when nobody clicked it (``sides``:
the shortest line over them all), where it comes off a carousel (``carousel_leave``), what lies on the tensioners' line
(``Line``), which two rows a refusal lies between (``between``) and its words (``cut_words``), and the metres a coil
holds (``coil_length``).

**The second end's quadrant** (task 0532g) is no row among them: it is no station of the lay. One ``Row`` of the kind
``SECOND``, kept beside the list and shown between its last station and the sea; ``on`` = ticked, the cable has it (or gets
it with Make / Update). ``second_state_words`` says where the end is.

``blender/lay_window.py`` reads the parts and asks ``blender/paths.py`` for the route itself.

Units: metres, world coordinates.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field, replace

import numpy as np

from . import units_text as ut
from .words import plural

SPOOL, START, TENSIONER, SHEAVE, ROLLER, CHUTE, END, SEA = (
    "SPOOL", "START", "TENSIONER", "SHEAVE", "ROLLER", "CHUTE", "END", "SEA")
SECOND = "SECOND"                       # the quadrant the cable's second end goes down with (never among the rows)
STARTS, ENDS = (SPOOL, START), (END, SEA)
WORDS = {SPOOL: "Carousel", START: "Start", TENSIONER: "Tensioner", SHEAVE: "Sheave", ROLLER: "Roller",
         CHUTE: "Chute", END: "End", SEA: "Sea", SECOND: "Quadrant – second end"}
WRAP_BACK = math.radians(30.0)          # the cable starts this far round a carousel's coil before it comes off (as the
#                                         lay line of task 0532b was clicked): it lies on the coil, not beside it
ON_LINE = 0.005                         # m: a roller's top or a chute's surface this near the tensioners' line is on it


@dataclass
class Row:
    """One station. ``part``: the Blender name of the clicked part (a tensioner: its assembly), ``uid`` its part ID.
    ``point`` / ``dir`` / ``hit``: a click's place in the part's own coordinates (None: picked by name, the app works
    the place out), ``side`` +1 / -1: the side the cable passes, known from the cable itself (0: from the click, or the
    shortest line), ``flip``: the other side than that."""
    kind: str
    name: str
    part: str = ""
    uid: str = ""
    point: tuple | None = None
    dir: tuple | None = None
    hit: tuple | None = None
    round: bool = False
    diameter: float = 0.0
    side: int = 0
    flip: bool = False
    drum: bool = False                  # a SPOOL lying down (a winch drum, a reel), not a carousel
    on: bool = True                     # a SECOND: ticked (Find stations only proposes it)

    def copy(self) -> "Row":
        return replace(self)

    @property
    def word(self) -> str:
        return "Drum" if self.kind == SPOOL and self.drum else WORDS.get(self.kind, self.kind)


@dataclass
class Fault:
    """What is wrong with the line, in one sentence; ``rows``: the rows it lies between (marked in the list);
    ``add``: (part name, its name, the place in the list) – a station that puts it right in one click, or None."""
    text: str
    rows: tuple = ()
    add: tuple | None = None
    wait: bool = False                  # not wrong, only not finished (nothing to mark red)


# ---------------------------------------------------------------------------------------------------------------------
# the list
# ---------------------------------------------------------------------------------------------------------------------

def place(rows: list, picked: int, kind: str) -> int:
    """Where a new station goes: a start first, an end last, the rest after the picked row (none picked: after the
    last), never before the start or behind the end."""
    n = len(rows)
    if kind in STARTS:
        return 0
    if kind in ENDS:
        return n
    lo = 1 if n and rows[0].kind in STARTS else 0
    hi = n - 1 if n and rows[-1].kind in ENDS else n
    at = picked + 1 if 0 <= picked < n else n
    return min(max(at, lo), max(hi, lo))


def put(rows: list, picked: int, row: Row) -> int:
    """Put ``row`` in the list; a new start or end takes the place of the one there. Returns its index."""
    if row.kind in STARTS and rows and rows[0].kind in STARTS:
        rows[0] = row
        return 0
    if row.kind in ENDS and rows and rows[-1].kind in ENDS:
        rows[-1] = row
        return len(rows) - 1
    at = place(rows, picked, row.kind)
    rows.insert(at, row)
    return at


def can_move(rows: list, i: int, step: int) -> bool:
    """The start stays first and the end last; the stations between them change places."""
    j = i + step
    if not (0 <= i < len(rows) and 0 <= j < len(rows)):
        return False
    return rows[i].kind not in STARTS + ENDS and rows[j].kind not in STARTS + ENDS


def move(rows: list, i: int, step: int) -> int:
    if not can_move(rows, i, step):
        return i
    rows[i], rows[i + step] = rows[i + step], rows[i]
    return i + step


def _said(rows: list, i: int) -> str:
    return f"{i + 1} '{rows[i].name}'"


def list_fault(rows: list) -> Fault | None:
    """What the list itself says before any geometry is looked at; None: the route can be tried."""
    if not rows:
        return Fault("The list is empty. Press Find stations, or add the carousel the cable starts on.", wait=True)
    if rows[0].kind not in STARTS:
        return Fault("The line has no start. Add the carousel or drum the cable comes off: it goes on top of the "
                     "list.", (0,), wait=True)
    for i in range(len(rows) - 1):
        a, b = rows[i], rows[i + 1]
        if a.part and a.part == b.part:
            return Fault(f"'{b.name}' is in the list twice in a row. Remove row {i + 2}. To pass the cable on its other "
                         "side, press Other side on the row that stays.", (i, i + 1))
    wheels = [r for r in rows if r.kind not in STARTS + ENDS]
    if rows[-1].kind == SEA and (not wheels or rows[-2].kind == TENSIONER):
        return Fault("The cable needs a chute, a sheave or a roller to hang from into the sea. Add it before the last "
                     "row.", (len(rows) - 2, len(rows) - 1), wait=not wheels)
    if len(rows) == 1:
        return Fault(f"The cable starts on '{rows[0].name}'. Add the next station it runs over.", wait=True)
    return None


# ---------------------------------------------------------------------------------------------------------------------
# where a station picked by name carries the cable
# ---------------------------------------------------------------------------------------------------------------------

def unit(v) -> np.ndarray:
    v = np.asarray(v, dtype=float)
    n = float(np.linalg.norm(v))
    return v / n if n > 1e-12 else np.zeros(3)


def _square(centre, axis, a, b) -> np.ndarray | None:
    """The direction square to the wheel's axis and to the way from ``a`` to ``b``: the cable passes on it or
    opposite to it."""
    ax = unit(axis)
    h = np.asarray(b, dtype=float) - np.asarray(a, dtype=float)
    h = h - ax * float(h @ ax)
    n = np.cross(ax, h)
    return unit(n) if float(np.linalg.norm(n)) > 1e-9 else None


def _fan(w: dict) -> list:
    """Points along a chute's surface, one end to the other."""
    c, ax, u = np.asarray(w["centre"], dtype=float), unit(w["axis"]), unit(w["only"])
    v, half = np.cross(ax, u), float(w.get("half") or 0.0)
    return [c + (u * math.cos(a) + v * math.sin(a)) * float(w["radius"])
            for a in (np.linspace(-half, half, 17) if half > 1e-6 else (0.0,))]


def sides(start, wheels: list, end=None) -> list:
    """The point of each wheel the cable touches (world): the shortest line from ``start`` over them all.
    ``wheels``: [{"centre", "axis", "radius", "at": a point when it is known (a click, a tensioner's roller), else
    None, "only": a direction out of the axis the wheel's surface lies on (a chute), else None, "half": how far that
    surface goes to both sides of it (rad)}] in order; ``end`` a point or None. A tight string: over a deck roller, under a loading arm's sheave – whichever side makes the whole
    line shortest."""
    pts = [np.asarray(start, dtype=float)]
    for w in wheels:
        if w.get("at") is not None:
            pts.append(np.asarray(w["at"], dtype=float))
        elif w.get("only") is not None and float(np.linalg.norm(w["only"])) > 1e-9:
            fan = _fan(w)                       # a chute: where the cable from before it comes onto its surface
            pts.append(min(fan, key=lambda q: float(np.linalg.norm(q - pts[-1]))))
        else:
            pts.append(np.asarray(w["centre"], dtype=float))
    if end is not None:
        pts.append(np.asarray(end, dtype=float))
    known = [0] + [i + 1 for i, w in enumerate(wheels) if w.get("at") is not None]
    if end is not None:
        known.append(len(pts) - 1)
    options = []
    for i, w in enumerate(wheels):
        if w.get("at") is not None:
            options.append([np.asarray(w["at"], dtype=float)])
            continue
        c, r = np.asarray(w["centre"], dtype=float), float(w["radius"])
        a = pts[max(k for k in known if k <= i)]            # (the way the cable runs: between the places that are sure)
        later = [k for k in known if k > i + 1]
        b = pts[min(later)] if later else (pts[-1] if i + 1 < len(pts) - 1 else c + (c - a))
        n = _square(c, w["axis"], a, b)
        only = w.get("only")
        if only is not None and float(np.linalg.norm(only)) > 1e-9:
            options.append(_fan(w))
        elif n is None:
            options.append([c + r * unit(np.cross(unit(w["axis"]), (0.0, 0.0, 1.0)) if abs(unit(w["axis"])[2]) < 0.9
                                         else (1.0, 0.0, 0.0))])
        else:
            options.append([c + n * r, c - n * r])
    # the shortest way through one option each (a forward pass, then back)
    cost, back = [np.zeros(1)], []
    prev = [np.asarray(start, dtype=float)]
    for opts in options:
        d = np.array([[float(np.linalg.norm(q - p)) for p in prev] for q in opts]) + cost[-1][None, :]
        back.append(d.argmin(axis=1))
        cost.append(d.min(axis=1))
        prev = opts
    last = cost[-1]
    if end is not None:
        last = last + np.array([float(np.linalg.norm(np.asarray(end, dtype=float) - p)) for p in prev])
    k = int(np.argmin(last)) if len(last) else 0
    out = []
    for opts, b in zip(reversed(options), reversed(back)):
        out.append(opts[k])
        k = int(b[k])
    return out[::-1]


def side_point(centre, axis, radius: float, side: int, heading) -> np.ndarray:
    """The point of a wheel on the side a cable that runs along ``heading`` passes it, ``side`` as ``core/paths`` has
    it (the sign of ((p - centre) x heading) · axis)."""
    ax = unit(axis)
    h = np.asarray(heading, dtype=float)
    h = unit(h - ax * float(h @ ax))
    n = np.cross(h, ax)                      # (n x h) · ax = 1 for this n
    return np.asarray(centre, dtype=float) + unit(n) * float(radius) * (1.0 if side >= 0 else -1.0)


def carousel_leave(origin, axis, top: float, r_in: float, r_out: float, towards, plane_axis, cable_r: float):
    """Where a cable that goes to a wheel (``towards`` a point in the wheel's middle plane, ``plane_axis`` its axis)
    comes off a carousel's coil without a sideways kink: the turn that touches the wheel's plane. Returns (the point on
    the coil's top the cable starts at – ``WRAP_BACK`` before it comes off –, the turn's radius), or None when no turn
    of the coil touches that plane (it passes inside the core or outside the rim). ``origin`` on the axis, ``axis`` up,
    ``top``: the coil's top along the axis from ``origin``."""
    o, ax = np.asarray(origin, dtype=float), unit(axis)
    m = unit(plane_axis)
    m = unit(m - ax * float(m @ ax))
    if float(np.linalg.norm(m)) < 0.5:
        return None                             # (a wheel lying flat: its plane does not cross the coil's top)
    off = float((np.asarray(towards, dtype=float) - o) @ m)
    rho = abs(off)
    if not r_in + 0.5 * cable_r <= rho <= r_out - 0.5 * cable_r:
        return None
    n = m * (1.0 if off >= 0.0 else -1.0)       # out of the axis to where the turn touches the plane
    go = np.asarray(towards, dtype=float) - (o + n * rho)
    go = go - ax * float(go @ ax) - n * float(go @ n)
    if float(np.linalg.norm(go)) < 1e-6:
        return None
    t = unit(go)                                # the way the cable leaves there
    p = o + ax * float(top) + (n * math.cos(WRAP_BACK) - t * math.sin(WRAP_BACK)) * rho
    return p, rho


# ---------------------------------------------------------------------------------------------------------------------
# finding: what lies on the tensioners' line
# ---------------------------------------------------------------------------------------------------------------------

@dataclass
class Line:
    """The straight the cable runs through the tensioners: a point on it (the cable's middle), the way it runs."""
    point: np.ndarray
    dir: np.ndarray

    def at(self, p) -> float:
        return float((np.asarray(p, dtype=float) - self.point) @ self.dir)

    def off(self, p) -> np.ndarray:
        """From the line to ``p``, square to the line."""
        v = np.asarray(p, dtype=float) - self.point
        return v - self.dir * float(v @ self.dir)


def common_line(tops: list, cable_r: float, start) -> Line | None:
    """The one line through all tensioners from their cable rollers' tops ``tops`` ([[top, …] per tensioner], each top
    with the way it faces: (point, out of the roller)); None when they do not lie on one line (two lay lanes)."""
    mids = [np.asarray(p, dtype=float) + unit(n) * cable_r for one in tops for p, n in one]
    if len(mids) < 2:
        return None
    pts = np.array(mids)
    c = pts.mean(axis=0)
    _u, _s, vt = np.linalg.svd(pts - c)
    d = vt[0]
    if float((c - np.asarray(start, dtype=float)) @ d) < 0.0:
        d = -d
    line = Line(c, d)
    if max(float(np.linalg.norm(line.off(p))) for p in pts) > ON_LINE:
        return None
    return line


def line_meets_box(line: "Line", lo, hi) -> bool:
    """Does the (endless) line pass through the box?"""
    a, b = -math.inf, math.inf
    for p, d, x, y in zip(line.point, line.dir, lo, hi):
        if abs(d) < 1e-12:
            if not x <= p <= y:
                return False
            continue
        t0, t1 = sorted(((x - p) / d, (y - p) / d))
        a, b = max(a, t0), min(b, t1)
    return a <= b


def plane_meets_box(point, normal, lo, hi) -> bool:
    """Does the plane through ``point`` square to ``normal`` cut the box?"""
    lo, hi, n = np.asarray(lo, dtype=float), np.asarray(hi, dtype=float), np.asarray(normal, dtype=float)
    off = float((0.5 * (lo + hi) - np.asarray(point, dtype=float)) @ n)
    return abs(off) <= float(0.5 * (hi - lo) @ np.abs(n))


def on_line(line: Line, centre, axis, radius: float, length: float, cable_r: float) -> bool:
    """Does a round part (``radius`` to its surface, ``length`` along its axis from ``centre`` its middle) carry the
    cable where the line passes it: square to it, the line within its length, its surface at the cable's skin?"""
    ax = unit(axis)
    if abs(float(ax @ line.dir)) > 0.02:
        return False
    v = -line.off(centre)                       # from the part's middle to the line
    along = float(v @ ax)
    if abs(along) > 0.5 * float(length):
        return False
    gap = float(np.linalg.norm(v - ax * along)) - float(radius) - cable_r
    return abs(gap) <= ON_LINE


# ---------------------------------------------------------------------------------------------------------------------
# a refusal: which two rows, in which words
# ---------------------------------------------------------------------------------------------------------------------

def between(starts, owners: list, s: float, n_rows: int) -> tuple:
    """The rows on both sides of the place ``s`` m along a route: ``starts[i]`` = where wheel i of the route begins,
    ``owners[i]`` = its row. (a, b), b the row after it; one row when the place lies inside a tensioner's row."""
    a, b = 0, None
    for at, row in zip(starts, owners):
        if at <= s + 1e-9:
            a = row
        elif b is None:
            b = row
    if b is None:
        b = min(a + 1, n_rows - 1)
    return (a,) if a == b else (a, b)


def contact_words(why: str, names: dict) -> tuple:
    """The solver's reason with "contact 3" said as the row the user sees: (text, the rows it names). ``names``:
    {contact number: (row, name)}."""
    rows = []

    def say(m):
        got = names.get(int(m.group(1)))
        if got is None:
            return m.group(0)
        rows.append(got[0])
        return f"row {got[0] + 1} '{got[1]}'"
    text = re.sub(r"[Cc]ontact (\d+)", say, why)
    return text, tuple(sorted(set(rows)))


def cut_words(depth: float, off: float, part: str, home: str, rows: list, marks: tuple, tensioner: bool,
              again: str = "") -> str:
    """A route that runs into a part that is not in the list (task 0715's words, for a list: the fix is a row).
    ``again``: the row's name when the cable passes a part on the side with nothing to carry it."""
    a, b = marks[0], marks[-1]
    into = f"'{part}'" + (f" (in '{home}')" if home and home != part else "")
    where = f"{ut.m(off, 1)} after row {_said(rows, a)}" + (f", before row {_said(rows, b)}" if b != a else "")
    text = f"The cable would run {ut.mm(depth, 0)} into {into}, {where}. "
    spot = f"between rows {a + 1} and {b + 1}" if b != a else f"after row {a + 1}"
    if again:
        return text + f"'{again}' is set to its other side: press Other side on that row again."
    if tensioner:
        return text + f"Add '{home}' {spot}: one row takes all its cable rollers."
    return text + f"Add the roller or sheave that carries it past '{part}' {spot}."


def ok_words(rows: list, low: list) -> str:
    """The check's sentence for a line that can be made; ``low``: [(row, name)] that bend it tighter than its smallest
    bend."""
    n = plural(len(rows), "station")
    if low:
        first = f"row {low[0][0] + 1} '{low[0][1]}'"
        more = f" and {plural(len(low) - 1, 'other row')}" if len(low) > 1 else ""
        return f"The line fits: {n}. It bends tighter than its smallest bend at {first}{more}."
    return f"The line fits: {n}, nothing in the way."


# ---------------------------------------------------------------------------------------------------------------------
# lengths
# ---------------------------------------------------------------------------------------------------------------------

def coil_length(r_in: float, r_out: float, height: float, diameter: float, leave: float | None = None,
                drum: bool = False) -> float:
    """The metres of cable of ``diameter`` a coil drawn as one solid holds (``r_in`` / ``r_out``: the solid's radii,
    ``height``: its height along the axis). A carousel's as the app winds it (``core/spool``): a spiral per layer, the
    first from the core outwards, the next back in …; ``leave``: the radius the cable comes off at, so the top layer
    counts only as far as it is still wound. A ``drum``: whole wraps side by side in whole layers. 0 when it holds
    none."""
    d = float(diameter)
    if d <= 0.0:
        return 0.0
    layers = int(math.floor(float(height) / d + 1e-3))
    if layers < 1 or float(r_out) - float(r_in) < d * (1.0 - 1e-3):
        return 0.0
    if drum:
        n = int(math.floor((float(r_out) - float(r_in)) / d + 1e-3))
        return layers * sum(2.0 * math.pi * (float(r_in) + d * (k + 0.5)) for k in range(n))
    lo, hi = float(r_in) + 0.5 * d, float(r_out) - 0.5 * d
    full = math.pi * (hi * hi - lo * lo) / d
    if leave is None:
        return layers * full
    at = min(max(float(leave), lo), hi)
    top = at * at - lo * lo if layers % 2 else hi * hi - at * at        # (odd layers run outwards, even ones inwards)
    return (layers - 1) * full + math.pi * top / d


def reel_words(route: float, reel: float | None) -> tuple:
    """("Route 119.5 m · on the reel 297 m", too short?) – the two lengths beside each other."""
    if reel is None:
        return f"Route {ut.m(route, 1)}", False
    short = reel < route
    text = f"Route {ut.m(route, 1)}  ·  on the reel {ut.m(reel, 0)}"
    return text + (f"  ·  {ut.m(route - reel, 1)} too short" if short else ""), short


@dataclass
class Found:
    """What Find stations came back with: the rows it is sure of, and one line on what it left out."""
    rows: list = field(default_factory=list)
    note: str = ""
    sure: bool = False
    second: Row | None = None           # the second end's quadrant, proposed (not ticked)


# ---------------------------------------------------------------------------------------------------------------------
# the second end's quadrant
# ---------------------------------------------------------------------------------------------------------------------

def same_line(a: list, b: list) -> bool:
    """Do two lists name the same stations in the same order (the sea left out: Find stations only proposes one when the
    project has it)?"""
    def key(rows):
        return [(r.kind, r.uid or r.part) for r in rows if r.kind != SEA]
    return key(a) == key(b)


def second_state_words(state: str, name: str, ahead: float = 0.0, on: bool = False) -> str:
    """Where the cable's second end is, in one sentence. ``state`` as ``blender/second_end.state`` says it; "" = the
    quadrant is not on the cable yet (``on``: it is ticked)."""
    if state == "NONE":
        return "Type how many metres are paid out when the cable's end comes off the carousel."
    if state == "SPOOL":
        return "The end is still on the carousel."
    if state == "OFF":
        return f"The end runs along the line. Hold it when it lies on '{name}'."
    if state == "HELD":
        gone = f"; the vessel has gone on {ut.m(ahead, 1)} since" if abs(ahead) >= 0.05 else ""
        return f"'{name}' holds the end{gone}."
    return ("Make or update" if on else f"Tick '{name}', then make or update") + \
        " the cable: its second end can then go down with the quadrant."
