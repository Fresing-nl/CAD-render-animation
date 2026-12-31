"""Moving a whole building by hand (task 0630b, from study 0756's prototype; the design is ``tasks/0756/MOVE.md``).
Pure Python, no Blender.

A building is taken hold of (``Grab``) and follows the mouse as one rigid piece: a shift (dx, dy) and a turn about its
middle – the same pivot as ``workshop_site.move_building``, so the release is ONE call of that. While it follows,
``Grab.place`` works out where it lands:

* **turn** in 15° steps from where it was (``TURN_STEP``), or onto a neighbour's / the road's direction when that is
  within ``TURN_CATCH`` degrees; a building that is only moved never turns by itself;
* **in line** – an outer wall face continues a neighbour's face or a yard's edge (shift 0 between two parallel lines);
* **a set distance** – facing walls of two buildings a whole number of metres apart (``GAP_STEP``), never closer than
  ``GAP_MIN``;
* **the road** – a face along the road, a whole number of metres from its edge;
* Ctrl held = none of these (``snap=False``).

Snaps are looked for along the building's own two axes independently (the nearest in each, within ``radius``), so a
building can be in line with the hall AND 5 m from the office at once. ``Placed.words`` says which caught; ``guides``
are the lines to draw (a dashed line along the face it caught on).

``typed`` reads exact numbers typed while dragging ("6" = 6 m along the drag, "-6; 0" = a shift, "r90" = a turn), in
the user's units (``core/units.read``). ``form`` = the light form that follows the mouse (its outer faces up to the
eaves, its doors, its aprons) once, at the building's own place – the view moves it with one matrix. ``overlaps`` /
``off_ground`` say when a place is no good (drawn red, put down all the same: a user may park a building there),
``stands_on`` what it stands on in words ("The Store stands on road 1.").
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
        self.others: list = []                         # (name, [outer outlines]) of the other buildings
        for o in S.buildings(ws):
            if o.id == b.id:
                continue
            self.others.append((o.name, [outline(p, o.wall_half) for p in o.polys]))
            for p in o.polys:
                for a, bb, n in _faces(p, o.wall_half):
                    self.edges.append(Edge(a, bb, n, f"the {o.name}", "wall"))
        for y in S.yards(ws):
            pts = [tuple(map(float, q)) for q in y.get("points", ())]
            for i in range(len(pts)):
                a, bb = pts[i], pts[(i + 1) % len(pts)]
                L = math.hypot(bb[0] - a[0], bb[1] - a[1])
                if L > 1e-6:
                    self.edges.append(Edge(a, bb, ((bb[1] - a[1]) / L, -(bb[0] - a[0]) / L), f"yard {y['id'][1:] if y['id'][1:].isdigit() else y['id']}",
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
        turn, tw = self.snap_turn(turn, (mx + dx, my + dy), snap and abs(turn) > 1e-9)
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
                    if not self._overlap(fa, fb, e, (ax, ay), d):
                        continue
                    cands = []
                    if not facing:
                        cands.append((d, f"in line with {e.owner}"))
                    else:
                        gap = d * sign                               # > 0: the edge lies in front of the face
                        if -0.5 < gap <= GAP_REACH:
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

    @staticmethod
    def _overlap(fa, fb, e, axis, d) -> bool:
        """Do a face and an edge lie side by side (overlap along the face, or within 30 m of each other's ends)?"""
        tx, ty = -axis[1], axis[0]
        f0, f1 = sorted((fa[0] * tx + fa[1] * ty, fb[0] * tx + fb[1] * ty))
        e0, e1 = sorted((e.a[0] * tx + e.a[1] * ty, e.b[0] * tx + e.b[1] * ty))
        return f0 < e1 + 30.0 and e0 < f1 + 30.0

    # ------------------------------------------------------------------------------------------- where it lands

    def rings(self, p: Placed) -> list:
        """The outer outlines where ``p`` puts them."""
        f = self.mover(p.dx, p.dy, p.turn)
        return [[f(x, y) for x, y in outline(poly, self.b.wall_half)] for poly in self.b.polys]

    def overlaps(self, p: Placed) -> list:
        """The names of the buildings it would stand on ([] = none)."""
        mine = self.rings(p)
        return [n for n, others in self.others if any(meet(r, o) for r in mine for o in others)]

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


# ---------------------------------------------------------------------------------------- what is drawn, what is hit

@dataclass
class Form:
    """The light form of a building at its own place (world metres): ``walls`` = quads (4 points) from the ground to
    the eaves, ``tops`` = triangles at the eaves, ``doors`` = quads a hand's breadth in front of the walls, ``lines`` =
    pairs of points (edges, aprons, the cross at its middle)."""
    walls: list
    tops: list
    doors: list
    lines: list
    height: float


FOOT = 0.4                # m: the form reaches this far under the floor (the ground may lie lower on one side)


def form(ws: W.Workshop, b: S.Building) -> Form:
    frames = W.room_frames(ws)
    out = Form([], [], [], [], 0.0)
    lo = b.level - FOOT
    rooms = [frames[r] for r in b.rooms if r in frames and frames[r].inside not in b.rooms]
    for rf in rooms:
        ring = outline(rf.outline, b.wall_half)
        hi = b.level + max(float(rf.eaves), 0.5)
        out.height = max(out.height, hi - b.level)
        for p, q in zip(ring, ring[1:] + ring[:1]):
            out.walls.append(((*p, lo), (*q, lo), (*q, hi), (*p, hi)))
            out.lines += [((*p, lo), (*q, lo)), ((*p, hi), (*q, hi)), ((*p, lo), (*p, hi))]
        for t in W._triangles(ring):
            out.tops.append(tuple((x, y, hi) for x, y in t))
    heights = {o.id: float(o.height) for o in ws.openings}
    for d in b.doors:
        (cx, cy), (ux, uy) = d.centre, d.out
        cx, cy = cx + ux * 0.1, cy + uy * 0.1
        h, top = d.width / 2.0, b.level + heights.get(d.id, 2.1)
        p, q = (cx + uy * h, cy - ux * h), (cx - uy * h, cy + ux * h)
        out.doors.append(((*p, b.level), (*q, b.level), (*q, top), (*p, top)))
    for a in S.aprons(b):
        c = a.corners()
        z = (a.z0, a.z1, a.z1, a.z0)
        pts = [(x, y, zz + 0.05) for (x, y), zz in zip(c, z)]
        out.lines += list(zip(pts, pts[1:] + pts[:1]))
    mx, my = b.middle
    z = b.level + 0.05
    out.lines += [((mx - 1.0, my, z), (mx + 1.0, my, z)), ((mx, my - 1.0, z), (mx, my + 1.0, z))]
    return out


def outline(poly, half: float) -> list:
    """The outer faces' outline of a ring of wall centre lines (counter-clockwise, its corners mitred)."""
    ring = [tuple(p) for p in (poly if S._area(poly) > 0 else list(poly)[::-1])]
    return [tuple(p) for p in (W._offset(ring, [half] * len(ring))[0] if half > 0 else ring)]


def _cut(a, b, c, d) -> bool:
    """Do the segments a-b and c-d cross?"""
    def side(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    return side(a, b, c) * side(a, b, d) < -1e-12 and side(c, d, a) * side(c, d, b) < -1e-12


def meet(p, q) -> bool:
    """Do two outlines lie on each other (their edges cross, or one stands in the other)? Side by side is no."""
    if max(x for x, _ in p) <= min(x for x, _ in q) or max(x for x, _ in q) <= min(x for x, _ in p) \
            or max(y for _, y in p) <= min(y for _, y in q) or max(y for _, y in q) <= min(y for _, y in p):
        return False
    pe, qe = list(zip(p, p[1:] + p[:1])), list(zip(q, q[1:] + q[:1]))
    if any(_cut(a, b, c, d) for a, b in pe for c, d in qe):
        return True

    def mid(r):
        t = W._triangles(r)
        return [(sum(x for x, _ in k) / 3.0, sum(y for _, y in k) / 3.0) for k in t]
    return any(W._point_in(q, *m) for m in mid(p)) or any(W._point_in(p, *m) for m in mid(q))


def building_at(ws: W.Workshop, x: float, y: float, grow: float = 0.05):
    """The building whose outer faces hold the floor point, or None."""
    for b in S.buildings(ws):
        for poly in b.polys:
            if W._point_in(outline(poly, b.wall_half + grow), x, y):
                return b
    return None


def ray_building(forms: list, origin, direction):
    """The nearest building a view ray meets: ``forms`` = [(b, Form)] → (b, distance along the ray) or None – so a tall
    hall is taken hold of by its walls and roof, not only by its floor behind them."""
    import numpy as np
    o, d = np.asarray(origin, float), np.asarray(direction, float)
    best = None
    for b, f in forms:
        tris = [t for q in f.walls for t in ((q[0], q[1], q[2]), (q[0], q[2], q[3]))] + list(f.tops)
        if not tris:
            continue
        A = np.asarray(tris, float)
        e1, e2 = A[:, 1] - A[:, 0], A[:, 2] - A[:, 0]
        h = np.cross(d, e2)
        det = np.einsum("ij,ij->i", e1, h)
        ok = np.abs(det) > 1e-12
        inv = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
        s = o - A[:, 0]
        u = np.einsum("ij,ij->i", s, h) * inv
        q = np.cross(s, e1)
        v = (q @ d) * inv
        t = np.einsum("ij,ij->i", e2, q) * inv
        hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-6)
        if hit.any():
            k = float(t[hit].min())
            if best is None or k < best[1]:
                best = (b, k)
    return best


def stands_on(t, ws: W.Workshop, b: S.Building) -> str:
    """What the building stands on that is no ground for a building, in one sentence ("" = nothing): roads, ponds,
    lakes, rivers, past the terrain's edge. Never refused."""
    if t is None:
        return ""
    import numpy as np
    rings = [outline(p, b.wall_half) for p in b.polys]
    roads, water, tracks = [], [], []
    X, Y = S._samples(b.polys, max(t.step, 0.5), b.wall_half)
    for st in t.stamps:
        if st.KIND == "road":
            try:
                pts = [tuple(p[:2]) for p in st.points]
                h = float(st.width) / 2.0
            except (TypeError, ValueError):
                continue
            d = np.full(X.shape, np.inf)
            for (ax, ay), (bx, by) in zip(pts[:-1], pts[1:]):
                d = np.minimum(d, S._dist_seg(X, Y, ax, ay, bx, by))
            if bool((d <= h).any()):
                roads.append(st.id)
        elif st.KIND == "rails":                           # task 0904c
            from . import rail_ways
            tracks = [k.track.name or k.id for k in rail_ways.at(st, X, Y)]
        elif st.KIND == "pond":
            if any(meet(r, [tuple(p) for p in st.outline]) for r in rings):
                water.append(st.id)
        elif st.KIND in ("lake", "river"):
            if st.KIND == "river":
                pts = [tuple(p[:2]) for p in st.points]
                d = np.full(X.shape, np.inf)
                for (ax, ay), (bx, by) in zip(pts[:-1], pts[1:]):
                    d = np.minimum(d, S._dist_seg(X, Y, ax, ay, bx, by))
                if bool((d <= float(st.width) / 2.0).any()):
                    water.append(st.id)
            else:
                G = t._bilinear(t.base, X, Y)
                x, y = st.seed
                near = float(np.min(np.hypot(X - x, Y - y))) < 60.0
                if near and bool((G < float(st.level)).any()) and _same_hollow(t, st, X, Y, G):
                    water.append(st.id)
    out = []
    if roads:
        out.append("on " + " and ".join(roads))
    if tracks:
        out.append("on " + " and ".join(tracks))
    if water:
        out.append("in " + " and ".join(water))
    if off_ground(t, rings):
        out.append("partly off the terrain")
    return f"The {b.name} stands " + ", ".join(out) + "." if out else ""


def _same_hollow(t, lake, X, Y, G) -> bool:
    """Is one of the points under the lake's level joined to its seed by ground under that level (a straight look)?"""
    import numpy as np
    low = np.flatnonzero(G < float(lake.level))
    for i in low[:: max(1, len(low) // 12)]:
        k = np.linspace(0.0, 1.0, 40)
        g = t._bilinear(t.base, lake.seed[0] + (X[i] - lake.seed[0]) * k, lake.seed[1] + (Y[i] - lake.seed[1]) * k)
        if bool((g < float(lake.level)).all()):
            return True
    return False


def off_ground(t, rings) -> bool:
    x0, y0, x1, y1 = t.rect
    return any(not (x0 <= x <= x1 and y0 <= y <= y1) for r in rings for x, y in r)
