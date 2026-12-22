"""Moving a building or a machine by hand: what it catches on, exact numbers, what goes along. Pure Python, no Blender.

From study 0756 (``tasks/0756/MOVE.md``); on ``main`` since task 0797, which drags machines and props over the ground
(``blender/ground_drag.py``) with ``catch`` (faces against edges), ``rect_faces`` and ``typed``. ``Grab`` is the
building's own (task 0630b, the Outdoor tab): one copy of these rules for both.

A building is taken hold of (``Grab``) and follows the mouse as one rigid piece: a shift (dx, dy) and a turn about its
middle – the same pivot as ``workshop_site.move_building``, so the release is ONE call of that. While it follows,
``Grab.place`` works out where it lands:

* **turn** in 15° steps from where it was (``TURN_STEP``), or onto a neighbour's / the road's direction when that is
  within ``TURN_CATCH`` degrees;
* **in line** – an outer wall face continues a neighbour's face or a yard's edge (shift 0 between two parallel lines);
* **a set distance** – facing walls of two buildings a whole number of metres apart (``GAP_STEP``), never closer than
  ``GAP_MIN``;
* **the road** – a face along the road, a whole number of metres from its edge;
* Ctrl held = none of these (``snap=False``).

Snaps are looked for along the building's own two axes independently (the nearest in each, within ``radius``), so a
building can be in line with the hall AND 5 m from the office at once. ``Placed.words`` says which caught; ``guides``
are the lines to draw (a dashed line along the face it caught on).

``typed`` reads exact numbers typed while dragging ("6" = 6 m along the drag, "-6; 0" = a shift, "90°" / "r90" = a
turn), in the user's units (``core/units.read``). ``along`` names what goes with the building and what stays.
``ghost`` = the outline that follows the mouse (outer faces, door marks, aprons) in world metres.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field

from . import workshop as W
from . import workshop_site as S

TURN_STEP = 15.0          # degrees: R / the turn handle in steps of this
TURN_CATCH = 4.0          # degrees: a turn this near a neighbour's or the road's direction takes it
GAP_STEP = 1.0            # m: facing walls catch at whole metres apart …
GAP_MIN = 1.0             # m: … never closer (a closer gap is typed, or Ctrl)
GAP_REACH = 15.0          # m: … and only neighbours this near (further away a whole-metre gap is no help)
ROAD_REACH = 25.0         # m: a road this near the building's middle gives its direction
PARALLEL = math.radians(1.0)


def _norm(a: float) -> float:
    """An angle in degrees to (-180, 180]."""
    a = math.fmod(a, 360.0)
    if a <= -180.0:
        a += 360.0
    elif a > 180.0:
        a -= 360.0
    return a


def _mod90(a: float) -> float:
    """The difference of two directions of rectangles: to (-45, 45]."""
    a = math.fmod(a, 90.0)
    if a <= -45.0:
        a += 90.0
    elif a > 45.0:
        a -= 90.0
    return a


def _faces(poly, half: float) -> list:
    """The outer faces of a ccw outline of wall centre lines: [(a, b, n)] with n the unit normal outwards."""
    out = []
    k = len(poly)
    for i in range(k):
        (ax, ay), (bx, by) = poly[i], poly[(i + 1) % k]
        L = math.hypot(bx - ax, by - ay)
        if L < 1e-6:
            continue
        nx, ny = (by - ay) / L, -(bx - ax) / L          # ccw: the right side is outside
        out.append(((ax + nx * half, ay + ny * half), (bx + nx * half, by + ny * half), (nx, ny)))
    return out


def _angle_of(poly) -> float:
    """The direction (degrees) of an outline's longest side."""
    best, ang = -1.0, 0.0
    for i in range(len(poly)):
        (ax, ay), (bx, by) = poly[i], poly[(i + 1) % len(poly)]
        L = math.hypot(bx - ax, by - ay)
        if L > best:
            best, ang = L, math.degrees(math.atan2(by - ay, bx - ax))
    return ang


@dataclass
class Edge:
    """A straight line something can catch on: a neighbour's outer face, a yard's edge, a road's edge."""
    a: tuple
    b: tuple
    n: tuple                 # unit normal, pointing AWAY from its owner (towards where a building may stand)
    owner: str               # words: "the Hall", "the yard y1", "road 1"
    kind: str                # "wall" | "yard" | "road"


@dataclass
class Placed:
    dx: float
    dy: float
    turn: float
    snaps: list = field(default_factory=list)     # words of what caught
    guides: list = field(default_factory=list)    # [((x, y), (x, y))] lines to draw

    @property
    def words(self) -> str:
        return " · ".join(self.snaps)


def _overlap(fa, fb, e, axis, d) -> bool:
    """Do a face and an edge lie side by side (overlap along the face, or within 30 m of each other's ends)?"""
    tx, ty = -axis[1], axis[0]
    f0, f1 = sorted((fa[0] * tx + fa[1] * ty, fb[0] * tx + fb[1] * ty))
    e0, e1 = sorted((e.a[0] * tx + e.a[1] * ty, e.b[0] * tx + e.b[1] * ty))
    return f0 < e1 + 30.0 and e0 < f1 + 30.0


def catch(out: Placed, faces, edges, axes, radius: float) -> Placed:
    """Shift ``out`` onto the nearest catch within ``radius`` metres, along each of ``axes`` (two unit directions) on
    its own: ``faces`` = [(a, b, outward normal)] of the thing as it stands now, ``edges`` = what it may catch on. Its
    words and guide lines go into ``out``."""
    for ax, ay in axes:
        best = None                                # (|shift|, shift, words, guide)
        for fa, fb, fn in faces:
            if abs(fn[0] * ax + fn[1] * ay) < 0.999:          # a face whose normal is along this axis
                continue
            for e in edges:
                if abs(e.n[0] * fn[1] - e.n[1] * fn[0]) > math.sin(PARALLEL):
                    continue                                    # not parallel
                # signed distance from the face's line to the edge's line, measured along the axis
                d = ((e.a[0] - fa[0]) * ax + (e.a[1] - fa[1]) * ay)
                sign = fn[0] * ax + fn[1] * ay                  # +1: the face looks along +axis
                facing = (e.n[0] * fn[0] + e.n[1] * fn[1]) < 0
                if not _overlap(fa, fb, e, (ax, ay), d):
                    continue
                cands = []
                if not facing:
                    cands.append((d, f"in line with {e.owner}"))
                else:
                    gap = d * sign                               # > 0: the edge lies in front of the face
                    if e.kind == "road" and -0.5 < gap <= GAP_REACH:
                        g = max(GAP_MIN, round(gap / GAP_STEP) * GAP_STEP)
                        cands.append((d - g * sign, f"{_m(g)} from {e.owner}"))
                    elif -0.5 < gap <= GAP_REACH:
                        g = max(GAP_MIN, round(gap / GAP_STEP) * GAP_STEP)
                        cands.append((d - g * sign, f"{_m(g)} from {e.owner}"))
                for sh, words in cands:
                    if abs(sh) <= radius and (best is None or abs(sh) < best[0]):
                        best = (abs(sh), sh, words, (e.a, e.b))
        if best is not None:
            out.dx += ax * best[1]
            out.dy += ay * best[1]
            out.snaps.append(best[2])
            out.guides.append(best[3])
    return out


def rect_faces(corners) -> list:
    """The outer faces [(a, b, n)] of a counter-clockwise rectangle (or any closed outline) of world points."""
    return _faces(list(corners), 0.0)


class Grab:
    """A building taken hold of in ``ws`` (``ws`` is not changed). ``roads`` = [(name, [(x, y), …], width)] centre
    lines of the terrain's roads (0629: ``R.Road.points`` / its dense line), optional."""

    def __init__(self, ws: W.Workshop, b: S.Building, roads=()):
        self.ws = ws
        self.b = b
        self.middle = b.middle
        self.faces = [f for p in b.polys for f in _faces(p, b.wall_half)]
        self.angle = _angle_of(b.polys[0]) if b.polys else 0.0
        self.edges: list = []
        for o in S.buildings(ws):
            if o.id == b.id:
                continue
            for p in o.polys:
                for a, bb, n in _faces(p, o.wall_half):
                    self.edges.append(Edge(a, bb, n, f"the {o.name}", "wall"))
        for y in S.yards(ws):
            pts = [tuple(map(float, q)) for q in y.get("points", ())]
            for i in range(len(pts)):
                a, bb = pts[i], pts[(i + 1) % len(pts)]
                L = math.hypot(bb[0] - a[0], bb[1] - a[1])
                if L > 1e-6:
                    self.edges.append(Edge(a, bb, ((bb[1] - a[1]) / L, -(bb[0] - a[0]) / L), f"the yard {y['id']}",
                                           "yard"))
        self.roads = []
        for name, pts, width in roads:
            pts = [tuple(map(float, q)) for q in pts]
            self.roads.append((name, pts, float(width)))

    # ------------------------------------------------------------------ the transform (about the building's middle)

    def mover(self, dx: float, dy: float, turn: float):
        mx, my = self.middle
        c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))

        def f(x, y):
            x, y = x - mx, y - my
            return mx + dx + c * x - s * y, my + dy + s * x + c * y
        return f

    def _moved_faces(self, dx, dy, turn):
        f = self.mover(dx, dy, turn)
        c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        return [(f(*a), f(*b), (c * n[0] - s * n[1], s * n[0] + c * n[1])) for a, b, n in self.faces]

    # --------------------------------------------------------------------------------------------- the road

    def _road_near(self, x, y):
        """(name, direction degrees, edge Edge) of the nearest road within ROAD_REACH of (x, y), or None."""
        best = None
        for name, pts, width in self.roads:
            for (ax, ay), (bx, by) in zip(pts[:-1], pts[1:]):
                L = math.hypot(bx - ax, by - ay)
                if L < 1e-6:
                    continue
                ux, uy = (bx - ax) / L, (by - ay) / L
                t = max(0.0, min(L, (x - ax) * ux + (y - ay) * uy))
                px, py = ax + ux * t, ay + uy * t
                d = math.hypot(x - px, y - py)
                if d <= ROAD_REACH and (best is None or d < best[0]):
                    side = 1.0 if (x - px) * -uy + (y - py) * ux >= 0 else -1.0      # left of the road = +
                    nx, ny = -uy * side, ux * side
                    h = width / 2
                    e = Edge((px - ux * 30 + nx * h, py - uy * 30 + ny * h), (px + ux * 30 + nx * h, py + uy * 30 + ny * h),
                             (nx, ny), name, "road")
                    best = (d, name, math.degrees(math.atan2(uy, ux)), e)
        return None if best is None else best[1:]

    # ---------------------------------------------------------------------------------------------- placing

    def snap_turn(self, turn: float, at=None, snap: bool = True) -> tuple:
        """(turn, words): ``turn`` rounded to 15° steps – or onto a neighbour's / the road's direction within
        TURN_CATCH."""
        if not snap:
            return turn, ""
        want = self.angle + turn
        dirs = []
        for e in self.edges:
            if e.kind == "wall":
                dirs.append((math.degrees(math.atan2(e.b[1] - e.a[1], e.b[0] - e.a[0])), f"square to {e.owner}"))
        if at is not None:
            r = self._road_near(*at)
            if r is not None:
                dirs.append((r[1], f"along {r[0]}"))
        best = None
        for d, words in dirs:
            off = _mod90(d - want)
            if abs(off) <= TURN_CATCH and (best is None or abs(off) < abs(best[0])):
                best = (off, words)
        if best is not None:
            return turn + best[0], (best[1] if abs(turn) > 1e-9 or abs(best[0]) > 1e-9 else "")
        return round(turn / TURN_STEP) * TURN_STEP, ""

    def place(self, dx: float, dy: float, turn: float = 0.0, radius: float = 0.5, snap: bool = True) -> Placed:
        """Where the building lands for a drag of (dx, dy) and a turn (degrees). ``radius`` = metres a snap reaches
        (the app passes SNAP_PX pixels in metres, so it is the same on the screen at every zoom)."""
        for v in (dx, dy, turn, radius):
            if not (isinstance(v, (int, float)) and math.isfinite(v)):
                raise S.SiteError("A move is numbers: metres and degrees.")
        mx, my = self.middle
        turn, tw = self.snap_turn(turn, (mx + dx, my + dy), snap)
        out = Placed(dx, dy, turn, [tw] if tw else [])
        if not snap:
            return out
        edges = list(self.edges)
        r = self._road_near(mx + dx, my + dy)
        if r is not None:
            edges.append(r[2])
        c, s = math.cos(math.radians(self.angle + turn)), math.sin(math.radians(self.angle + turn))
        axes = ((c, s), (-s, c))                       # the building's own two directions, after the turn
        faces = self._moved_faces(dx, dy, turn)
        catch(out, faces, edges, axes, radius)
        return out

    # ------------------------------------------------------------------------------------------- what is drawn

    def ghost(self, p: Placed) -> list:
        """Closed outlines in world metres: the outer faces, each outside door as a short bar out, each apron."""
        f = self.mover(p.dx, p.dy, p.turn)
        lines = []
        for poly in self.b.polys:
            lines.append([f(a[0], a[1]) for a, _b, _n in _faces(poly, self.b.wall_half)])
        for a in S.aprons(self.b):
            lines.append([f(x, y) for x, y in a.corners()])
        return lines

    def apply(self, ws: W.Workshop, p: Placed) -> None:
        """The release: the building put where ``p`` says (one ``move_building``)."""
        b = next((x for x in S.buildings(ws) if x.id == self.b.id), None)
        if b is None:
            raise S.SiteError("The building is no longer there.")
        S.move_building(ws, b, p.dx, p.dy, p.turn)


def _m(v: float) -> str:
    try:
        from . import units
        return units.show(v, "distance")
    except Exception:  # noqa: BLE001
        return f"{v:g} m"


_TURN = re.compile(r"^\s*(?:r|turn)\s*(-?\d+(?:[.,]\d+)?)\s*°?\s*$|^\s*(-?\d+(?:[.,]\d+)?)\s*°\s*$", re.I)


def typed(text: str, drag=(1.0, 0.0)) -> tuple:
    """Exact numbers typed while dragging → ("shift", dx, dy) | ("turn", degrees). "6" = 6 m along the drag's
    direction, "-6; 0" = a shift (x, y) – only ";" splits, "90°" / "r90" = a turn; lengths in the user's units
    (``units.read``). Raises ``SiteError`` in words."""
    from . import units
    t = str(text).strip()
    m = _TURN.match(t)
    if m:
        return ("turn", float((m.group(1) or m.group(2)).replace(",", ".")))
    parts = [q for q in re.split(r"\s*;\s*", t) if q]     # only ";" splits: "1 m 20 cm", "1 500" stay one length
    try:
        vals = [units.read(q, "distance") for q in parts]
    except Exception as e:  # noqa: BLE001
        raise S.SiteError(f"Type a distance (6), a shift (-6; 0) or a turn (90°): {e}") from None
    if not all(math.isfinite(v) for v in vals) or not all(math.isfinite(v) for v in drag):
        raise S.SiteError("Type a distance (6), a shift (-6; 0) or a turn (90°).")
    if len(vals) == 1:
        L = math.hypot(*drag)
        ux, uy = (drag[0] / L, drag[1] / L) if L > 1e-9 else (1.0, 0.0)
        return ("shift", vals[0] * ux, vals[0] * uy)
    if len(vals) == 2:
        return ("shift", vals[0], vals[1])
    raise S.SiteError("Type a distance (6), a shift (-6; 0) or a turn (90°).")


# ---------------------------------------------------------------------------------------- what goes along

ALONG = (
    # (thing, what happens, when)
    ("walls, roof, floor, doors, windows, columns, steel, mezzanines, floor markings, lamps", "go along", "follow the mouse"),
    ("aprons at its doors", "go along", "follow the mouse (outline), made again at the release"),
    ("cranes on its runways", "go along", "at the release"),
    ("the ground under it", "is fitted again (cut ≈ fill)", "at the release"),
    ("the ground where it stood", "comes back as the user made it", "at the release"),
    ("plants where it stood", "come back; plants under the new place give way", "at the release"),
    ("a road ending at one of its aprons", "its last point follows the apron", "at the release"),
    ("yards", "stay; one that met an apron is fitted again", "at the release"),
    ("water", "stays", "–"),
    ("other buildings", "stay", "–"),
)


def along(ws: W.Workshop, b: S.Building, machine_inside: bool = False) -> list:
    """[(thing, what happens, when)] for this building, as the help line and the guide say it."""
    rows = list(ALONG)
    doors = len(b.doors)
    rows[1] = (f"{doors} apron{'s' if doors != 1 else ''} at its doors", rows[1][1], rows[1][2]) if doors else rows[1]
    if machine_inside:
        rows.insert(0, ("the machine", "goes along (its floor stays at 0 m: the ground is fitted to it, not it to the "
                                       "ground)", "follows the mouse"))
    return rows
