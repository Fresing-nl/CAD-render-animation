"""What the view's tools for mezzanines, stairs and floor markings work out (task 0624c; DESIGN §6 of prep P0624).

Pure Python, no Blender – ``blender/ops_maker_mezz.py`` asks it at every mouse move and gives what comes out to
0624a's change calls (``maker_workshop.add_mezzanine`` / ``add_stair`` / ``add_marking`` / ``set_mezzanine``), so a tool
makes exactly the dict those calls make.

* **Snaps** (``Snapper``): the rooms' inner wall faces (a deck against a wall stands at its face, never in it) and their
  corners, single columns, the corners of the mezzanines already there, then the plan's lines (0620's
  ``workshop_trace.Snapper`` on the plan alone); else the point on whole 5 cm.
* **Draw mezzanine** (``from_corners``): two corners. The deck lies along the room's ridge (its ``turn`` stays None) –
  unless the first corner caught on a wall face or a plan line that runs at another angle: then the deck lies along
  that line. Its deck height is as high as the roof leaves head room for (0624a's ``along_wall`` rule, ≤ 3.2 m) and it
  gets one stair at its longest free edge where one fits (``first_stair``).
* **Add stair** (``stair_at``): the mezzanine edge nearest the mouse, the stair's middle on whole 0.1 m along it, the
  run out / left / right; ``why`` says in words when it cannot stand there.
* **Draw marking** (``MarkChain``): a chain of clicks; a click on the first point closes it.
* **Drag a mezzanine** (``deck_at``, ``dragged``): the deck under the mouse follows it; a corner that comes near a
  wall face, a corner or a column catches there.
"""

from __future__ import annotations

import json
import math

from . import workshop as W
from . import workshop_marks as MK
from . import workshop_mezz as MZ
from . import workshop_trace as TR

GRID = 0.05                    # a point that caught on nothing lands on whole 5 cm
AT_STEP = 0.1                  # a stair's middle on whole 0.1 m along its edge
SQUARE_DEG = 1.0               # a wall within this of the room's own directions keeps the deck on the ridge
SNAP_WORDS = {"face": "On a wall's face", "face corner": "Corner of a room", "column": "Column",
              "deck": "Corner of a mezzanine", **TR.SNAP_WORDS}
STAIR_CODES = ("stair_wall", "stair_edge", "stair_head", "stair_deck")


def _snapped(v: float, step: float) -> float:
    return round(round(v / step) * step, 6)


class Snap:
    """Where a click lands: ``kind`` (a key of ``SNAP_WORDS``, "none" = as clicked), the point, and the direction of
    the face or line it caught on (or None)."""

    __slots__ = ("kind", "point", "along")

    def __init__(self, kind: str, point, along=None):
        self.kind, self.point, self.along = kind, (float(point[0]), float(point[1])), along

    def __repr__(self) -> str:
        return f"Snap({self.kind!r}, {self.point}, {self.along})"


def faces(T) -> list:
    """Every room's inner wall faces: per room the closed outline where its floor meets its walls (the walls' centre
    line moved in by half the thickest wall round it, as 0624a's checks measure)."""
    out = []
    for sh in T.shapes:
        poly = list(sh.poly)
        if len(poly) < 3:
            continue
        if W._area(poly) < 0:
            poly = poly[::-1]
        out.append(MK._offset_line(poly, W._wall_gap(T, sh), True))
    return out


class Snapper:
    """Snaps for the mezzanine and marking tools; make it once per workshop text (and plan)."""

    def __init__(self, ws, segments=(), skip: str = ""):
        self.T = W._Topo(ws)
        self.faces = faces(self.T)
        self.corners = [(p, "face corner") for f in self.faces for p in f]
        self.corners += [((c.x, c.y), "column") for c in self.T.columns]
        for m in MZ._read(ws):
            if m.id != skip:
                self.corners += [(p, "deck") for p in MZ._Placed(self.T, m).corners()]
        self.edges = [(f[i], f[(i + 1) % len(f)]) for f in self.faces for i in range(len(f))]
        self.plan = TR.Snapper(segments) if segments else None

    def snap(self, p, radius: float) -> Snap:
        p = (float(p[0]), float(p[1]))
        best = None
        for q, kind in self.corners:
            d = math.hypot(q[0] - p[0], q[1] - p[1])
            if d <= radius and (best is None or d < best[0]):
                best = (d, Snap(kind, q))
        if best is not None:
            return best[1]
        for a, b in self.edges:
            dx, dy = b[0] - a[0], b[1] - a[1]
            L2 = dx * dx + dy * dy
            if L2 < 1e-12:
                continue
            t = min(max(((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L2, 0.0), 1.0)
            q = (a[0] + dx * t, a[1] + dy * t)
            d = math.hypot(q[0] - p[0], q[1] - p[1])
            if d <= radius and (best is None or d < best[0]):
                L = math.sqrt(L2)
                best = (d, Snap("face", q, (dx / L, dy / L)))
        if best is not None:
            return best[1]
        if self.plan is not None:
            s = self.plan.snap(p, radius, kinds={"end", "crossing", "middle", "line"})
            if s.kind != "none":
                along = None
                if isinstance(s.ref, int) and s.kind in ("end", "middle", "line") and len(self.plan.S):
                    x1, y1, x2, y2 = (float(v) for v in self.plan.S[s.ref % len(self.plan.S)][:4])
                    L = math.hypot(x2 - x1, y2 - y1)
                    along = ((x2 - x1) / L, (y2 - y1) / L) if L > 1e-9 else None
                return Snap(s.kind, s.point, along)
        return Snap("none", (_snapped(p[0], GRID), _snapped(p[1], GRID)))


class NoSnap:
    """Ctrl held: the point as clicked."""

    T = None

    @staticmethod
    def snap(p, radius: float) -> Snap:
        return Snap("none", p)


# ------------------------------------------------------------------------------------------------- Draw mezzanine

def _frame_dir(sh, along) -> tuple:
    """The deck's u direction and its stored ``turn`` (None = the room's ridge)."""
    fr = sh.frame
    if along is not None:
        a = math.degrees(math.atan2(along[1], along[0]))
        r = math.degrees(math.atan2(fr.uy, fr.ux))
        off = (a - r) % 90.0
        if min(off, 90.0 - off) > SQUARE_DEG:
            a = (a + 90.0) % 180.0 - 90.0                  # one direction per line: -90 … 90
            t = math.radians(a)
            return (math.cos(t), math.sin(t)), round(a, 3)
    return (fr.ux, fr.uy), None


def _stair_problems(ws, d: dict) -> list:
    """The stair problems 0624a's check gives the mezzanine ``d`` (put into a copy of ``ws``)."""
    w = W.from_data(W.to_data(ws))
    w.mezzanines = [m for m in (w.mezzanines if isinstance(w.mezzanines, list) else [])
                    if not (isinstance(m, dict) and m.get("id") == d["id"])] + [d]
    T = W._Topo(w)
    return [p for p in MZ.check(w, T) if p.code in STAIR_CODES and p.where == ("mezzanine", d["id"])]


def deck_for(ws, d: dict) -> float:
    """``along_wall``'s deck height for the mezzanine ``d``: 3.2 m, lower where the roof or its steel leaves less head
    room over the deck and its stairs (in steps of 5 cm), never below the lowest deck."""
    T = W._Topo(ws)
    P = MZ._Placed(T, MZ.Mezz(d))
    if P.sh is None or P.sh.r.roof == "open":
        return 3.2
    pts = P.corners() + [(P.m.x, P.m.y)] + [q for st in P.m.stairs for q in MZ.stair_outline(P, st)]
    low = MZ._lowest_over(T, P.sh, pts)
    top = math.floor((low - max(MZ.HEAD, MZ.STAIR_HEAD)) * 20.0 + 1e-9) / 20.0
    return max(min(3.2, top), MZ.DECK_RANGE[0])


def first_stair(ws, d: dict, width: float = 1.0) -> list:
    """One stair where it fits: the longest edge not against a wall first, near its start end, running out from the
    deck, then along it; [] when none fits (the mezzanine then says "no stair")."""
    T = W._Topo(ws)
    P = MZ._Placed(T, MZ.Mezz(d))
    edges = sorted((e for e in MZ.EDGES if not P.against[e]),
                   key=lambda e: -(P.hl if e in ("front", "back") else P.hd))
    for e in edges:
        half = P.hl if e in ("front", "back") else P.hd
        if half * 2 < width:
            continue
        ends = (-half + width / 2 + 0.5, half - width / 2 - 0.5, 0.0) if half * 2 > width + 1.0 else (0.0,)
        for run in MZ.RUNS:
            for at in ends:
                st = {"edge": e, "at": _snapped(at, AT_STEP) if abs(at) > 1e-9 else 0.0, "width": width, "run": run}
                if not _stair_problems(ws, dict(d, stairs=[st])):
                    return [st]
    return []


def from_corners(ws, a, b, along=None, mid: str | None = None) -> tuple:
    """The mezzanine two corners ``a`` and ``b`` span (``along``: the direction the first corner caught on). Returns
    (room id, settings for ``add_mezzanine``) or raises ``WorkshopError`` with a sentence."""
    T = W._Topo(ws)
    c = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    sh = MZ._room_of(T, *c)
    if sh is None:
        raise W.WorkshopError("A mezzanine stands in a room: draw it inside the walls of one.")
    (ux, uy), turn = _frame_dir(sh, along)
    dx, dy = b[0] - a[0], b[1] - a[1]
    length, depth = abs(dx * ux + dy * uy), abs(-dx * uy + dy * ux)
    lo = MZ.SIZE_RANGE[0]
    if length < lo or depth < lo:
        raise W.WorkshopError(f"A mezzanine is at least {lo:g} m long and {lo:g} m deep.")
    d = {"id": mid or MZ.new_id(ws), "x": round(c[0], 4), "y": round(c[1], 4), "length": round(length, 4),
         "depth": round(depth, 4), "turn": turn, "deck": 3.2, "stairs": [], "rails": "free"}
    d["stairs"] = first_stair(ws, d)
    d["deck"] = deck_for(ws, d)
    if d["stairs"] and _stair_problems(ws, d):                # the lower deck made a stair that no longer fits
        d["stairs"] = first_stair(ws, d)
    settings = {k: d[k] for k in ("x", "y", "length", "depth", "turn", "deck", "stairs")}
    return sh.r.id, settings


def outline(ws, a, b, along=None) -> tuple:
    """While the second corner moves: the deck's four corners on the floor and its (length, depth) – even where it
    cannot stand (outside a room: the plain x / y frame)."""
    T = W._Topo(ws)
    sh = MZ._room_of(T, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    (ux, uy), _turn = _frame_dir(sh, along) if sh is not None else ((1.0, 0.0), None)
    dx, dy = b[0] - a[0], b[1] - a[1]
    du, dv = dx * ux + dy * uy, -dx * uy + dy * ux
    vx, vy = -uy, ux
    pts = [a, (a[0] + ux * du, a[1] + uy * du), b, (a[0] + vx * dv, a[1] + vy * dv)]
    return pts, (abs(du), abs(dv))


def shapes(ws, skip: str = "", only: str = "", at=None) -> list:
    """The decks and stairs already there as closed outlines (what the tools draw thin under the mouse); ``only`` = one
    mezzanine's, ``at`` = its middle moved there (a deck being dragged)."""
    T = W._Topo(ws)
    out = []
    for m in MZ._read(ws):
        if m.id == skip or (only and m.id != only):
            continue
        if at is not None:
            m = MZ.Mezz(dict(m.d, x=float(at[0]), y=float(at[1])))
        P = MZ._Placed(T, m)
        out.append(P.corners())
        for st in m.stairs:
            out += stair_loops(MZ.stair_outline(P, st))
    return out


def stair_loops(pts: list) -> list:
    """``workshop_mezz.stair_outline``'s points as closed outlines: the flight, and its landing when it has one (task
    0820a: four points per outline, as many as the stair has)."""
    return [[pts[i], pts[i + 1], pts[i + 3], pts[i + 2]] for i in range(0, len(pts) - 3, 4)]


# ------------------------------------------------------------------------------------------------------ Add stair

class StairPlace:
    """A stair the mouse points at: its mezzanine, the stair's settings, its outlines, and ``why`` it cannot stand
    there ("" = it can)."""

    __slots__ = ("mid", "stair", "loops", "why")

    def __init__(self, mid, stair, loops, why):
        self.mid, self.stair, self.loops, self.why = mid, stair, loops, why


def stair_at(ws, p, radius: float, width: float = 1.0, run: str = "out", show=None):
    """The stair on the mezzanine edge nearest ``p`` (within ``radius`` of the edge, or the deck under ``p``), or None."""
    T = W._Topo(ws)
    best = None
    for m in MZ._read(ws):
        P = MZ._Placed(T, m)
        inside = W._point_in(P.corners(), p[0], p[1])
        for e in MZ.EDGES:
            (a0, b0), (a1, b1), _n = P.edge(e)
            A, B = P.p(a0, b0)[:2], P.p(a1, b1)[:2]
            dx, dy = B[0] - A[0], B[1] - A[1]
            L = math.hypot(dx, dy)
            if L < 1e-9:
                continue
            t = min(max(((p[0] - A[0]) * dx + (p[1] - A[1]) * dy) / (L * L), 0.0), 1.0)
            dist = math.hypot(A[0] + dx * t - p[0], A[1] + dy * t - p[1])
            if (dist <= radius or inside) and (best is None or (inside, -dist) > (best[0], -best[1])):
                best = (inside, dist, m, P, e, t, L)
    if best is None:
        return None
    _in, _d, m, P, e, t, L = best
    half = L / 2
    room = max(half - width / 2, 0.0)
    at = min(max(_snapped((t - 0.5) * L, AT_STEP), -room), room)
    st = {"edge": e, "at": round(at, 4), "width": float(width), "run": run}
    d = json.loads(json.dumps(MZ.entry(ws, m.id)))
    d.setdefault("stairs", [])
    if not isinstance(d["stairs"], list):
        d["stairs"] = []
    before = {p.text for p in _stair_problems(ws, d)}
    d["stairs"].append(st)
    new = [p for p in _stair_problems(ws, d) if p.text not in before]
    why = W._cap(new[0].sentence(show)) if new else ""
    m2 = MZ.Mezz(d)
    loops = stair_loops(MZ.stair_outline(MZ._Placed(T, m2), m2.stairs[-1]))
    return StairPlace(m.id, st, loops, why)


# ------------------------------------------------------------------------------------------------- Draw marking

class MarkChain:
    """A marking's points as they are clicked. ``click`` answers "added", "closed", "ended" (the last point clicked
    again – what a double click is – with enough points) or "refused: <why>"."""

    def __init__(self, kind: str = "walkway"):
        self.kind = kind if kind in MK.KINDS else "walkway"
        self.points: list = []
        self.closed = False

    @property
    def needs_closed(self) -> bool:
        return self.kind in ("zone", "hatch")

    def least(self) -> int:
        return 3 if self.needs_closed or self.closed else 2

    def near_first(self, p, radius: float) -> bool:
        return len(self.points) >= 3 and math.dist(self.points[0], p) <= radius

    def click(self, p, radius: float) -> str:
        p = (float(p[0]), float(p[1]))
        if self.near_first(p, radius):
            self.closed = True
            return "closed"
        if self.points and math.dist(self.points[-1], p) <= max(radius, 1e-3):
            return "ended" if self.ready() else "refused: click a point away from the last one"
        self.points.append(p)
        return "added"

    def back(self) -> None:
        if self.points:
            self.points.pop()
        self.closed = False

    def ready(self) -> bool:
        return len(self.points) >= self.least()

    def result(self) -> tuple:
        """(kind, points, settings) for ``maker_workshop.add_marking``."""
        pts = [[round(x, 4), round(y, 4)] for x, y in self.points]
        settings = {"closed": True} if self.closed and not self.needs_closed else {}
        return self.kind, pts, settings

    def preview(self, p=None) -> tuple:
        """(the open polyline to draw, closed?) with the mouse's point at its end."""
        pts = list(self.points) + ([p] if p is not None and not self.closed else [])
        return pts, self.closed


def mark_paths(kind: str, pts: list, closed: bool, width: float = 1.2, line: float = 0.1) -> list:
    """The lines a marking being drawn shows: its middle line, and a walkway's two edges."""
    if len(pts) < 2:
        return [list(pts)]
    ring = closed or kind in ("zone", "hatch")
    if ring and len(pts) >= 3:
        loop = list(pts) + [pts[0]]
    else:
        loop = list(pts)
    out = [loop]
    if kind == "walkway":
        for side in (-1.0, 1.0):
            off = MK._offset_line(list(pts), side * (width + line) / 2, ring and len(pts) >= 3)
            out.append(off + [off[0]] if ring and len(pts) >= 3 else off)
    return out


# ------------------------------------------------------------------------------------------- drag a mezzanine

def deck_at(ws, p) -> str:
    """The id of the mezzanine whose deck holds ``p`` (the smallest, where decks overlap), or ""."""
    T = W._Topo(ws)
    hit = [(m.length * m.depth, m.id) for m in MZ._read(ws)
           if W._point_in(MZ._Placed(T, m).corners(), p[0], p[1])]
    return min(hit)[1] if hit else ""


def dragged(ws, mid: str, grab, p, radius: float, snapper=None) -> tuple:
    """The mezzanine ``mid`` grabbed at ``grab`` with the mouse now at ``p``: (x, y, the corner's snap or None). Moves
    on whole 5 cm; a corner that comes within ``radius`` of a wall face, corner or column catches there."""
    d = MZ.entry(ws, mid)
    m = MZ.Mezz(d)
    dx, dy = _snapped(p[0] - grab[0], GRID), _snapped(p[1] - grab[1], GRID)
    caught = None
    if snapper is not None and snapper.T is not None:
        P = MZ._Placed(snapper.T, m)
        best = None
        for cx, cy in P.corners():
            q = (cx + p[0] - grab[0], cy + p[1] - grab[1])
            s = snapper.snap(q, radius)
            if s.kind in ("face", "face corner", "column", "deck"):
                off = (s.point[0] - q[0], s.point[1] - q[1])
                if best is None or math.hypot(*off) < math.hypot(*best[0]):
                    best = (off, s)
        if best is not None:
            dx, dy = p[0] - grab[0] + best[0][0], p[1] - grab[1] + best[0][1]
            caught = best[1]
    return round(m.x + dx, 4), round(m.y + dy, 4), caught
