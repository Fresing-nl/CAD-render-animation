"""Study 0571 prototype: the Workshop maker's geometry, no Blender (would be ``core/workshop.py``).

What the user stores (choices): wall corners (nodes) and walls between them (thickness), openings on walls, room
settings (eaves height, roof kind, floor), columns, a mezzanine, crane runways. Everything else – rooms, wall
footprints with mitred corners, pieces round openings, gables, roofs, frames – is worked out here, every time, so a
project keeps only the choices (CLAUDE.md 6: derived data is rebuilt, never stored).

* Rooms are the faces of the wall graph (``rooms``): a wall between two rooms is ONE wall; drawing a wall across a
  room splits it in two.
* A wall's footprint is a quad whose ends are mitred against the walls it meets (``footprints``); where three or more
  walls meet, a small node polygon fills the middle.
* Openings cut a wall into pieces (full-height piers, a lintel above, a sill below) – no booleans.
* ``build`` gives named parts: ``{name: Part}``. A part is a mesh (V, F, material per face) and a group (``walls``,
  ``roof``, ``frame``, ``floor``, ``openings`` …) so a change rebuilds only the parts it touches (``parts_of_node``).

Units: metres, x / y on the floor, z up.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np


# ----------------------------------------------------------------------------------------------------------------------
# meshes
# ----------------------------------------------------------------------------------------------------------------------

@dataclass
class Part:
    group: str
    V: list = field(default_factory=list)          # (x, y, z)
    F: list = field(default_factory=list)          # tuples of vertex indices
    M: list = field(default_factory=list)          # material key per face

    def face(self, pts, mat: str) -> None:
        i = len(self.V)
        self.V.extend(tuple(map(float, p)) for p in pts)
        self.F.append(tuple(range(i, i + len(pts))))
        self.M.append(mat)

    def add(self, other: "Part") -> None:
        i = len(self.V)
        self.V.extend(other.V)
        self.F.extend(tuple(j + i for j in f) for f in other.F)
        self.M.extend(other.M)

    def tris(self) -> int:
        return sum(len(f) - 2 for f in self.F)


def prism(part: Part, poly, z0: float, z1: float, side, top: str | None = None, bottom: str | None = None) -> None:
    """A vertical prism over a CCW floor polygon. ``side`` = a material key, or a function (edge index, outward normal)
    -> key (walls: in or out)."""
    n = len(poly)
    if n < 3 or z1 - z0 < 1e-6:
        return
    poly = [tuple(map(float, p[:2])) for p in poly]
    if _area(poly) < 0:
        poly = poly[::-1]
    if top:
        part.face([(x, y, z1) for x, y in poly], top)
    if bottom:
        part.face([(x, y, z0) for x, y in poly[::-1]], bottom)
    for i in range(n):
        (ax, ay), (bx, by) = poly[i], poly[(i + 1) % n]
        if math.hypot(bx - ax, by - ay) < 1e-6:
            continue
        nrm = (by - ay, -(bx - ax))
        mat = side(i, nrm) if callable(side) else side
        part.face([(ax, ay, z0), (bx, by, z0), (bx, by, z1), (ax, ay, z1)], mat)


def box(part: Part, c, s, mat, top=True) -> None:
    x, y, z = c
    a, b, h = (v / 2 for v in s)
    prism(part, [(x - a, y - b), (x + a, y - b), (x + a, y + b), (x - a, y + b)], z - h, z + h, mat,
          mat if top else None, mat)


def beam(part: Part, p0, p1, w, h, mat, up=(0, 0, 1)) -> None:
    """A box beam from p0 to p1, ``w`` wide and ``h`` high (h along ``up`` made square to the beam)."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    d = p1 - p0
    L = np.linalg.norm(d)
    if L < 1e-9:
        return
    d /= L
    u = np.asarray(up, float)
    u = u - d * (u @ d)
    if np.linalg.norm(u) < 1e-6:
        u = np.array([1.0, 0, 0]) - d * d[0]
    u /= np.linalg.norm(u)
    s = np.cross(d, u)
    q = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
    a = [p0 + s * x + u * y for x, y in q]
    b = [p1 + s * x + u * y for x, y in q]
    for i in range(4):
        j = (i + 1) % 4
        part.face([a[i], a[j], b[j], b[i]], mat)
    part.face(a[::-1], mat)
    part.face(b, mat)


def cylinder(part: Part, p0, p1, r, mat, n=12, caps=True) -> None:
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    d = p1 - p0
    L = np.linalg.norm(d)
    d /= L
    a = np.cross(d, [0, 0, 1.0]) if abs(d[2]) < 0.9 else np.cross(d, [1.0, 0, 0])
    a /= np.linalg.norm(a)
    b = np.cross(d, a)
    ring = [a * math.cos(2 * math.pi * k / n) + b * math.sin(2 * math.pi * k / n) for k in range(n)]
    A = [p0 + r * v for v in ring]
    B = [p1 + r * v for v in ring]
    for k in range(n):
        j = (k + 1) % n
        part.face([A[k], A[j], B[j], B[k]], mat)
    if caps:
        part.face(A[::-1], mat)
        part.face(B, mat)


def _area(poly) -> float:
    return 0.5 * sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1]
                     for i in range(len(poly)))


def _clip(poly, d, s0, s1):
    """Keep the part of a convex polygon with s0 <= p·d <= s1."""
    def cut(pts, f):
        out = []
        for i in range(len(pts)):
            a, b = pts[i], pts[(i + 1) % len(pts)]
            fa, fb = f(a), f(b)
            if fa >= 0:
                out.append(a)
            if (fa >= 0) != (fb >= 0):
                t = fa / (fa - fb)
                out.append((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])))
        return out
    p = cut(list(poly), lambda q: q[0] * d[0] + q[1] * d[1] - s0)
    return cut(p, lambda q: s1 - (q[0] * d[0] + q[1] * d[1])) if len(p) >= 3 else []


# ----------------------------------------------------------------------------------------------------------------------
# the plan the user draws
# ----------------------------------------------------------------------------------------------------------------------

@dataclass
class Opening:
    wall: tuple            # (node a, node b)
    at: float              # centre, metres from node a along the wall
    width: float
    height: float
    sill: float = 0.0
    kind: str = "door"     # door, double, roller, sectional, window, gate


@dataclass
class Room:
    nodes: tuple
    eaves: float = 6.0
    roof: str = "flat"     # flat, pitched, sawtooth
    pitch_deg: float = 6.0
    ridge: str = "x"
    roof_lights: bool = False
    floor: str = "concrete"
    name: str = ""


@dataclass
class Plan:
    nodes: dict                                 # id -> (x, y)
    walls: list                                 # (a, b, thickness)
    openings: list = field(default_factory=list)
    rooms: dict = field(default_factory=dict)   # name -> Room (settings; the room's shape comes from the walls)
    columns: list = field(default_factory=list)  # (x, y, size, height)
    mezzanine: dict | None = None
    runways: list = field(default_factory=list)
    walkways: list = field(default_factory=list)

    # -- the graph -------------------------------------------------------------------------------------------------
    def P(self, k) -> np.ndarray:
        return np.asarray(self.nodes[k], float)

    def wall_of(self, a, b):
        for w in self.walls:
            if (w[0], w[1]) in ((a, b), (b, a)):
                return w
        raise KeyError((a, b))

    def incident(self, v) -> list:
        """Walls at node v as (wall, outgoing unit direction, half thickness), counter-clockwise."""
        out = []
        for w in self.walls:
            if v in (w[0], w[1]):
                o = w[1] if w[0] == v else w[0]
                u = self.P(o) - self.P(v)
                out.append((w, u / np.linalg.norm(u), w[2] / 2))
        out.sort(key=lambda r: math.atan2(r[1][1], r[1][0]))
        return out

    def faces(self) -> list:
        """Room outlines = the bounded faces of the wall graph (node ids, counter-clockwise)."""
        nxt = {}
        for v in self.nodes:
            inc = self.incident(v)
            for i, (w, u, _h) in enumerate(inc):
                o = w[1] if w[0] == v else w[0]
                # arriving at v from o, leave along the next wall clockwise (= previous in CCW order)
                nxt[(o, v)] = (v, (inc[i - 1][0][1] if inc[i - 1][0][0] == v else inc[i - 1][0][0]))
        seen, out = set(), []
        for he in nxt:
            if he in seen:
                continue
            loop, h = [], he
            while h not in seen:
                seen.add(h)
                loop.append(h[0])
                h = nxt[h]
            pts = [self.nodes[k] for k in loop]
            if _area(pts) > 1e-6:
                out.append(tuple(loop))
        return out

    def room_of(self, face) -> Room | None:
        for r in self.rooms.values():
            if set(r.nodes) == set(face):
                return r
        return None

    def rooms_beside(self, w) -> list:
        """The rooms on either side of a wall (one for an outer wall, two for a shared one)."""
        out = []
        for f in self.faces():
            n = len(f)
            for i in range(n):
                if {f[i], f[(i + 1) % n]} == {w[0], w[1]}:
                    r = self.room_of(f)
                    if r is not None:
                        out.append((r, f))
        return out

    # -- footprints ------------------------------------------------------------------------------------------------
    def corners(self, v) -> dict:
        """For each wall at node v: (its left corner, its right corner) seen going out of v; + the node polygon."""
        inc = self.incident(v)
        p = self.P(v)
        n = len(inc)
        res, poly = {}, []
        if n == 1:
            w, u, h = inc[0]
            left = np.array([-u[1], u[0]])
            res[_key(w)] = (p + left * h, p - left * h)
            return {"walls": res, "poly": []}
        cs = []
        for i in range(n):
            w1, u1, h1 = inc[i]
            w2, u2, h2 = inc[(i + 1) % n]
            l1 = np.array([-u1[1], u1[0]])
            l2 = np.array([-u2[1], u2[0]])
            a, b = p + l1 * h1, p - l2 * h2           # left of wall 1, right of wall 2
            A = np.column_stack([u1, -u2])
            if abs(np.linalg.det(A)) < 1e-9:
                c = (a + b) / 2
            else:
                t = np.linalg.solve(A, b - a)
                c = a + u1 * t[0]
            cs.append(c)
        for i in range(n):
            res[_key(inc[i][0])] = (cs[i], cs[i - 1])
        return {"walls": res, "poly": cs if n >= 3 else []}

    def footprint(self, w):
        """The wall's floor quad (CCW) and its frame: start, direction d, left normal nl, length."""
        a, b = self.P(w[0]), self.P(w[1])
        d = (b - a) / np.linalg.norm(b - a)
        nl = np.array([-d[1], d[0]])
        la, ra = self.corners(w[0])["walls"][_key(w)]
        lb, rb = self.corners(w[1])["walls"][_key(w)]
        # seen from b the wall goes -d: its left (lb) is our right, its right (rb) our left
        quad = [ra, lb, rb, la]
        return quad, a, d, nl, float(np.linalg.norm(b - a))

    def height(self, w) -> float:
        rs = self.rooms_beside(w)
        return max((r.eaves for r, _f in rs), default=3.0) + (0.5 if len(rs) == 1 and all(
            r.roof == "flat" for r, _f in rs) else 0.0)      # a parapet round a flat roof


def _key(w) -> tuple:
    return (w[0], w[1])


# ----------------------------------------------------------------------------------------------------------------------
# building it
# ----------------------------------------------------------------------------------------------------------------------

DADO = 1.2           # concrete plinth / dado at the foot of every wall


def _inside_any(polys, p) -> bool:
    for poly in polys:
        if _point_in(poly, p):
            return True
    return False


def _point_in(poly, p) -> bool:
    x, y = p
    c = False
    n = len(poly)
    for i in range(n):
        (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            c = not c
    return c


def wall_part(plan: Plan, w) -> Part:
    """One wall: piers, lintels and sills round its openings; inside faces wall_panel, outside wall_panel_out, a
    concrete dado below DADO; mitred ends."""
    part = Part("walls")
    quad, a, d, nl, L = plan.footprint(w)
    H = plan.height(w)
    polys = [[plan.nodes[k] for k in f] for _r, f in plan.rooms_beside(w)]
    s_a = float(a @ d)

    def side_mat(upper):
        def f(i, nrm, poly):
            p0, p1 = np.array(poly[i]), np.array(poly[(i + 1) % len(poly)])
            mid = (p0 + p1) / 2 + np.array(nrm) / np.linalg.norm(nrm) * 0.05
            inside = _inside_any(polys, tuple(mid))
            along = abs(float(np.dot((p1 - p0) / max(np.linalg.norm(p1 - p0), 1e-9), d))) > 0.7
            if not along:
                return "wall_dado" if not upper else "wall_panel_out"      # jambs and mitred ends
            if not upper:
                return "wall_dado" if inside else "concrete"
            return "wall_panel" if inside else "wall_panel_out"
        return f

    for poly, z0, z1 in pieces(plan, w):
        for zz0, zz1, upper in ((z0, min(z1, DADO), False), (max(z0, DADO), z1, True)):
            if zz1 - zz0 > 1e-6:
                fn = side_mat(upper)
                prism(part, poly, zz0, zz1, lambda i, nrm, poly=poly, fn=fn: fn(i, nrm, poly),
                      "wall_panel_out" if abs(zz1 - z1) < 1e-6 else None,
                      ("concrete" if zz0 < 1e-6 else "wall_panel_out") if abs(zz0 - z0) < 1e-6 else None)
    return part


def pieces(plan: Plan, w) -> list:
    """The wall cut round its openings: (floor polygon CCW, z0, z1) – piers full height, lintels, sills."""
    quad, a, d, nl, L = plan.footprint(w)
    H = plan.height(w)
    s_a = float(a @ d)
    ops = sorted((o for o in plan.openings if set(o.wall) == {w[0], w[1]}),
                 key=lambda o: o.at if o.wall[0] == w[0] else L - o.at)
    rows = []
    s = -1e9
    for o in ops:
        c = s_a + (o.at if o.wall[0] == w[0] else L - o.at)
        s0, s1, z0, z1 = c - o.width / 2, c + o.width / 2, o.sill, o.sill + o.height
        rows.append((s, s0, 0.0, H))
        if z0 > 0:
            rows.append((s0, s1, 0.0, z0))
        if z1 < H:
            rows.append((s0, s1, z1, H))
        s = s1
    rows.append((s, 1e9, 0.0, H))
    out = []
    for s0, s1, z0, z1 in rows:
        poly = _clip(quad, d, s0, s1)
        if len(poly) < 3:
            continue
        if _area(poly) < 0:
            poly = poly[::-1]
        out.append(([tuple(map(float, p)) for p in poly], z0, z1))
    return out


def node_part(plan: Plan, v) -> Part | None:
    poly = plan.corners(v)["poly"]
    if len(poly) < 3:
        return None
    walls = [r[0] for r in plan.incident(v)]
    H = max(plan.height(w) for w in walls)
    part = Part("walls")
    prism(part, [tuple(p) for p in poly], 0.0, H, "wall_panel", "wall_panel_out", None)
    return part


def room_rect(plan: Plan, room: Room):
    pts = np.array([plan.nodes[k] for k in room.nodes], float)
    return pts[:, 0].min(), pts[:, 0].max(), pts[:, 1].min(), pts[:, 1].max()


def _edge_kind(plan: Plan, room: Room, x0, x1, y0, y1, side):
    """'outer' / 'taller' (a shared wall with a lower room next door) / 'lower' for one side of a rectangular room."""
    mid = {"x0": (x0, (y0 + y1) / 2), "x1": (x1, (y0 + y1) / 2), "y0": ((x0 + x1) / 2, y0),
           "y1": ((x0 + x1) / 2, y1)}[side]
    for w in plan.walls:
        a, b = plan.P(w[0]), plan.P(w[1])
        ab = b - a
        t = np.clip(np.dot(np.array(mid) - a, ab) / np.dot(ab, ab), 0, 1)
        if np.linalg.norm(a + t * ab - np.array(mid)) < 1e-3:
            rs = plan.rooms_beside(w)
            if len(rs) == 1:
                return "outer", w[2]
            other = [r for r, _f in rs if r is not room]
            return ("taller" if other and other[0].eaves < room.eaves else "lower"), w[2]
    return "outer", 0.3


def roof_part(plan: Plan, room: Room, frames_x=None) -> tuple[Part, Part]:
    """The roof of a rectangular room (flat / pitched / saw-tooth) and its steel (rafters, purlins)."""
    x0, x1, y0, y1 = room_rect(plan, room)
    ext = {}
    for side in ("x0", "x1", "y0", "y1"):
        kind, t = _edge_kind(plan, room, x0, x1, y0, y1, side)
        ext[side] = {"outer": t / 2 + 0.35, "taller": t / 2, "lower": -t / 2}[kind]
    rx0, rx1, ry0, ry1 = x0 - ext["x0"], x1 + ext["x1"], y0 - ext["y0"], y1 + ext["y1"]
    roof, steel = Part("roof"), Part("frame")
    z = room.eaves
    th = 0.15
    if room.roof == "flat":
        ix0, ix1, iy0, iy1 = x0 + 0.15, x1 - 0.15, y0 + 0.15, y1 - 0.15
        prism(roof, [(ix0, iy0), (ix1, iy0), (ix1, iy1), (ix0, iy1)], z, z + th, "roof", "roof", "wall_panel")
        for yy in np.arange(y0 + 1.5, y1 - 0.5, 1.8):
            beam(steel, (ix0, yy, z - 0.15), (ix1, yy, z - 0.15), 0.12, 0.3, "steel_column")
        return roof, steel
    if room.roof == "pitched":
        tp = math.tan(math.radians(room.pitch_deg))
        ym = (y0 + y1) / 2
        zr = z + (ym - ry0) * tp
        # slopes as strips along x: panels and roof lights (material per strip)
        for sgn, ya in ((-1, ry0), (1, ry1)):
            span = abs(ym - ya)
            bands = [(0.0, 0.28, "roof"), (0.28, 0.42, "skylight"), (0.42, 0.62, "roof"), (0.62, 0.76, "skylight"),
                     (0.76, 1.0, "roof")] if room.roof_lights else [(0.0, 1.0, "roof")]
            for u0, u1, mat in bands:
                ya0, ya1 = ya + (ym - ya) * u0, ya + (ym - ya) * u1
                za0, za1 = z + abs(ya0 - ya) * tp, z + abs(ya1 - ya) * tp
                pts = [(rx0, ya0, za0 + th), (rx1, ya0, za0 + th), (rx1, ya1, za1 + th), (rx0, ya1, za1 + th)]
                bot = [(p[0], p[1], p[2] - th) for p in pts]
                if sgn < 0:
                    roof.face(pts, mat)
                    roof.face(bot[::-1], "wall_panel" if mat == "roof" else mat)
                else:
                    roof.face(pts[::-1], mat)
                    roof.face(bot, "wall_panel" if mat == "roof" else mat)
            # eave edge
            ze = z
            roof.face([(rx0, ya, ze), (rx1, ya, ze), (rx1, ya, ze + th), (rx0, ya, ze + th)][::(1 if sgn < 0 else -1)],
                      "roof")
        for xx in (rx0, rx1):          # verge edges
            pts = [(xx, ry0, z), (xx, ry0, z + th), (xx, ym, zr + th), (xx, ry1, z + th), (xx, ry1, z), (xx, ym, zr)]
            roof.face(pts if xx == rx1 else pts[::-1], "roof")
        # gables (the walls across the ridge, above the eaves)
        for xx, side in ((x0, "x0"), (x1, "x1")):
            kind, t = _edge_kind(plan, room, x0, x1, y0, y1, side)
            g = Part("walls")
            prof = [(y0 - t / 2, z), (y1 + t / 2, z), (ym, zr - 0.02)]
            A = [(xx - t / 2, y, zz) for y, zz in prof]
            B = [(xx + t / 2, y, zz) for y, zz in prof]
            g.face(A, "wall_panel_out" if side == "x0" else "wall_panel")
            g.face(B[::-1], "wall_panel" if side == "x0" else "wall_panel_out")
            for i in range(3):
                j = (i + 1) % 3
                g.face([A[i], B[i], B[j], A[j]], "wall_panel_out")
            roof.add(g)
        # steel: a rafter pair per frame line, purlins every ~2 m
        for xx in (frames_x or []):
            for ya in (y0 + 0.45, y1 - 0.45):
                za = z + abs(ya - ry0 if ya < ym else ry1 - ya) * tp - 0.35
                beam(steel, (xx, ya, za), (xx, ym, zr - 0.35), 0.2, 0.5, "steel_column")
            beam(steel, (xx, y0 + 0.45, z - 0.45), (xx, y1 - 0.45, z - 0.45), 0.08, 0.08, "steel_column")   # tie
        for k in range(1, 6):
            for sgn in (-1, 1):
                yy = ym + sgn * (ym - ry0) * k / 6
                zz = zr - abs(yy - ym) * tp - 0.12
                beam(steel, (x0 + 0.2, yy, zz), (x1 - 0.2, yy, zz), 0.08, 0.2, "galvanized")
        return roof, steel
    if room.roof == "sawtooth":
        pitch = 6.25
        h = 2.0
        xs = np.linspace(rx0, rx1, max(1, round((rx1 - rx0) / pitch)) + 1)    # whole teeth over the room
        for k in range(len(xs) - 1):
            a, b = xs[k], xs[k + 1]
            glazing = [(a, ry0, z), (a, ry1, z), (a, ry1, z + h), (a, ry0, z + h)][::-1]       # faces -x
            roof.face(glazing, "wall_panel_out" if k == 0 else "skylight")   # the first tooth's riser is the gable
            roof.face([(a, ry0, z + h), (a, ry1, z + h), (b, ry1, z), (b, ry0, z)][::-1], "roof_saw")   # seen from above (the app's "roof" hid it here)
            roof.face([(a, ry1, z + h), (a, ry0, z + h), (b, ry0, z), (b, ry1, z)][::-1], "wall_panel")
            for yy in (ry0, ry1):
                tri = [(a, yy, z), (b, yy, z), (a, yy, z + h)]
                roof.face(tri if yy == ry0 else tri[::-1], "wall_panel_out")
            beam(steel, (a + 0.1, y0 + 0.3, z + h - 0.3), (a + 0.1, y1 - 0.3, z + h - 0.3), 0.15, 0.3, "steel_column")
        return roof, steel
    raise ValueError(room.roof)


def floor_part(plan: Plan, room: Room) -> Part:
    part = Part("floor")
    pts = [plan.nodes[k] for k in room.nodes]
    if _area(pts) < 0:
        pts = pts[::-1]
    prism(part, pts, -0.2, 0.0, "concrete", "floor_epoxy" if room.floor == "epoxy" else "floor_concrete", None)
    return part


def walkway_part(lines, width=1.2, edge=0.1) -> Part:
    part = Part("floor")
    for line in lines:
        for (ax, ay), (bx, by) in zip(line[:-1], line[1:]):
            d = np.array([bx - ax, by - ay])
            L = np.linalg.norm(d)
            d /= L
            n = np.array([-d[1], d[0]])
            for off in (-width / 2, width / 2 - edge):
                p0 = np.array([ax, ay]) + n * off - d * (width / 2)
                p1 = np.array([bx, by]) + n * off + d * (width / 2)
                q = [p0, p1, p1 + n * edge, p0 + n * edge]
                part.face([(x, y, 0.003) for x, y in q], "line_yellow")
    return part


def columns_part(cols) -> Part:
    part = Part("frame")
    for x, y, s, h in cols:
        # an H section: two flanges + web
        f = 0.02
        box(part, (x, y - s / 2 + f / 2, h / 2), (s, f, h), "steel_column")
        box(part, (x, y + s / 2 - f / 2, h / 2), (s, f, h), "steel_column")
        box(part, (x, y, h / 2), (0.012, s, h), "steel_column")
        box(part, (x, y, 0.015), (s + 0.2, s + 0.2, 0.03), "galvanized")        # base plate
    return part


def mezzanine_part(m) -> Part:
    part = Part("mezzanine")
    x0, x1, y0, y1, z = m["x0"], m["x1"], m["y0"], m["y1"], m["deck"]
    prism(part, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z - 0.25, z, "steel_column", "floor_epoxy", "galvanized")
    beam(part, (x0, y0 + 0.1, z - 0.4), (x1, y0 + 0.1, z - 0.4), 0.2, 0.3, "rail_yellow")
    n = max(2, int(round((x1 - x0) / 4.5)) + 1)
    for x in np.linspace(x0 + 0.15, x1 - 0.15, n):
        box(part, (x, y0 + 0.15, (z - 0.25) / 2), (0.2, 0.2, z - 0.25), "rail_yellow")
    st = m["stairs"]
    rise, run = 0.178, 0.25
    k = int(round(z / rise))
    sx, sy, w = st["x0"], st["y"], st["width"]
    for i in range(k):
        box(part, (sx + (i + 0.5) * run, sy + w / 2, (i + 1) * rise - 0.02), (run + 0.03, w, 0.04), "galvanized")
    L = k * run
    for yy in (sy + 0.03, sy + w - 0.03):
        beam(part, (sx, yy, 0.12), (sx + L, yy, z - 0.1), 0.02, 0.25, "rail_yellow")
        for i in range(0, k + 1, 4):
            box(part, (sx + i * run, yy, i * rise + 0.55), (0.04, 0.04, 1.1), "rail_yellow")
        beam(part, (sx, yy, 1.0), (sx + L, yy, z + 1.0), 0.045, 0.045, "rail_yellow")
    # landing
    box(part, (sx + L + 0.5, sy + w / 2, z - 0.125), (1.0, w, 0.25), "galvanized")
    # handrail round the open edge (not at the landing)
    gap0, gap1 = sx + L, sx + L + 1.0
    for a, b in ((x0, gap0), (gap1, x1)):
        if b - a < 0.2:
            continue
        for zz, hh in ((z + 1.1, 0.05), (z + 0.55, 0.035)):
            beam(part, (a, y0 + 0.03, zz), (b, y0 + 0.03, zz), hh, hh, "rail_yellow")
        box(part, ((a + b) / 2, y0 + 0.03, z + 0.075), (b - a, 0.01, 0.15), "rail_yellow")
        for x in np.arange(a, b + 1e-6, 1.5):
            box(part, (x, y0 + 0.03, z + 0.55), (0.045, 0.045, 1.1), "rail_yellow")
    # office walls on the deck (glass front)
    box(part, ((x0 + x1) / 2, y0 + 1.2, z + 1.4), (x1 - x0 - 0.4, 0.06, 2.8), "window")
    return part


def opening_parts(plan: Plan, o: Opening) -> dict:
    """Frames, glass, door leaves of one opening. Moving pieces are their own parts (they get joints)."""
    w = plan.wall_of(*o.wall)
    a, b = plan.P(o.wall[0]), plan.P(o.wall[1])
    d = (b - a) / np.linalg.norm(b - a)
    n = np.array([-d[1], d[0]])
    c = a + d * o.at
    t = w[2]
    out = {}

    def at(s, off, z):
        p = c + d * s + n * off
        return (p[0], p[1], z)
    frame = Part("openings")
    if o.kind == "window":
        for s0, s1, z0, z1 in ((-o.width / 2, o.width / 2, o.sill, o.sill + 0.06),
                               (-o.width / 2, o.width / 2, o.sill + o.height - 0.06, o.sill + o.height),
                               (-o.width / 2, -o.width / 2 + 0.06, o.sill, o.sill + o.height),
                               (o.width / 2 - 0.06, o.width / 2, o.sill, o.sill + o.height),
                               (-0.03, 0.03, o.sill, o.sill + o.height)):
            beam(frame, at((s0 + s1) / 2, 0, z0), at((s0 + s1) / 2, 0, z1), 0.06, max(s1 - s0, 0.01), "door",
                 up=(d[0], d[1], 0))
        g = Part("openings")
        g.face([at(-o.width / 2, 0, o.sill), at(o.width / 2, 0, o.sill), at(o.width / 2, 0, o.sill + o.height),
                at(-o.width / 2, 0, o.sill + o.height)], "window")
        frame.add(g)
        out["frame"] = frame
        return out
    # door frame (jambs + head) on the room side
    for s in (-o.width / 2 - 0.04, o.width / 2 + 0.04):
        beam(frame, at(s, 0, 0), at(s, 0, o.height + 0.08), 0.08, t + 0.04, "door_frame", up=(n[0], n[1], 0))
    beam(frame, at(-o.width / 2 - 0.08, 0, o.height + 0.04), at(o.width / 2 + 0.08, 0, o.height + 0.04), t + 0.04,
         0.08, "door_frame")
    out["frame"] = frame
    if o.kind in ("roller", "gate"):
        # hood above the opening on the inside, guides on both sides; the curtain is drawn by Geometry Nodes in Blender
        side = _inner_side(plan, w, c, n)
        hood = Part("openings")
        beam(hood, at(-o.width / 2 - 0.15, side * (t / 2 + 0.3), o.height + 0.35),
             at(o.width / 2 + 0.15, side * (t / 2 + 0.3), o.height + 0.35), 0.6, 0.6, "galvanized")
        for s in (-o.width / 2 - 0.05, o.width / 2 + 0.05):
            beam(hood, at(s, side * (t / 2 + 0.06), 0), at(s, side * (t / 2 + 0.06), o.height + 0.1), 0.1, 0.12,
                 "galvanized")
        out["hood"] = hood
        out["curtain"] = {"origin": at(-o.width / 2, side * (t / 2 + 0.06), 0), "along": tuple(d), "width": o.width,
                          "height": o.height, "normal": tuple(n * side)}
        bar = Part("door")
        beam(bar, at(-o.width / 2, side * (t / 2 + 0.06), 0.05), at(o.width / 2, side * (t / 2 + 0.06), 0.05), 0.08,
             0.1, "rubber")
        out["bar"] = bar
    elif o.kind == "sectional":
        side = _inner_side(plan, w, c, n)
        leaf = Part("door")
        k = 6
        for i in range(k):
            z0 = o.height * i / k
            beam(leaf, at(0, side * (t / 2 + 0.05), z0 + 0.005), at(0, side * (t / 2 + 0.05), z0 + o.height / k - 0.005),
                 0.05, o.width, "door", up=(d[0], d[1], 0))
        out["leaf"] = leaf
        tr = Part("openings")
        for s in (-o.width / 2 - 0.05, o.width / 2 + 0.05):
            beam(tr, at(s, side * (t / 2 + 0.1), 0), at(s, side * (t / 2 + 0.1), o.height + 0.3), 0.06, 0.08,
                 "galvanized")
            beam(tr, at(s, side * (t / 2 + 0.1), o.height + 0.3), at(s, side * (t / 2 + 0.1 + o.height), o.height + 0.3),
                 0.06, 0.08, "galvanized")
        out["tracks"] = tr
    elif o.kind in ("door", "double"):
        side = _inner_side(plan, w, c, n)
        leaves = [(-o.width / 2, o.width)] if o.kind == "door" else [(-o.width / 2, o.width / 2),
                                                                     (o.width / 2, -o.width / 2)]
        for i, (s0, lw) in enumerate(leaves):
            leaf = Part("door")
            beam(leaf, at(s0 + lw / 2, side * (t / 2 - 0.03), 0.0), at(s0 + lw / 2, side * (t / 2 - 0.03), o.height),
                 0.045, abs(lw) - 0.01, "door", up=(d[0], d[1], 0))
            beam(leaf, at(s0 + lw * 0.85, side * (t / 2 + 0.03), 1.05), at(s0 + lw * 0.85 - 0.12 * np.sign(lw),
                 side * (t / 2 + 0.03), 1.05), 0.025, 0.025, "galvanized")
            out[f"leaf{i}"] = leaf
            out[f"hinge{i}"] = at(s0, side * (t / 2 - 0.03), 0.0)
    return out


def _inner_side(plan: Plan, w, c, n) -> int:
    """+1 when the wall's left normal points into a room (the inside), else -1 – for a shared wall the taller room."""
    rs = plan.rooms_beside(w)
    best = None
    for r, f in rs:
        poly = [plan.nodes[k] for k in f]
        if _point_in(poly, tuple(c + n * 0.5)):
            best = (r.eaves, 1) if best is None or r.eaves > best[0] else best
        elif _point_in(poly, tuple(c - n * 0.5)):
            best = (r.eaves, -1) if best is None or r.eaves > best[0] else best
    return best[1] if best else 1


def build(plan: Plan, frames_x=None, specs: dict | None = None) -> dict:
    """Every part of the workshop: {name: Part} – walls one part each (so a changed wall rebuilds alone). ``specs``
    receives what is not a mesh (a roller curtain's frame, a door leaf's hinge point)."""
    parts = {}
    for i, w in enumerate(plan.walls):
        parts[f"wall {w[0]}{w[1]}"] = wall_part(plan, w)
    for v in plan.nodes:
        p = node_part(plan, v)
        if p is not None:
            parts[f"node {v}"] = p
    for name, room in plan.rooms.items():
        parts[f"floor {name}"] = floor_part(plan, room)
        r, s = roof_part(plan, room, frames_x if room.roof == "pitched" else None)
        parts[f"roof {name}"] = r
        if s.F:
            parts[f"steel {name}"] = s
    if plan.columns:
        parts["columns"] = columns_part(plan.columns)
    if plan.mezzanine:
        parts["mezzanine"] = mezzanine_part(plan.mezzanine)
    if plan.walkways:
        parts["walkways"] = walkway_part(plan.walkways)
    for i, o in enumerate(plan.openings):
        for k, v in opening_parts(plan, o).items():
            if isinstance(v, Part):
                parts[f"opening {i} {k}"] = v
            elif specs is not None:
                specs[f"opening {i} {k}"] = v
    return parts


def parts_of_node(plan: Plan, v) -> set:
    """The parts a moved corner changes: its walls, the walls at their other ends (mitres), the node polygons, the
    floors / roofs of the rooms round it and the openings on those walls."""
    walls = [r[0] for r in plan.incident(v)]
    nodes = {v} | {w[0] for w in walls} | {w[1] for w in walls}
    walls2 = {_key(r[0]) for n in nodes for r in plan.incident(n)}
    out = {f"wall {a}{b}" for a, b in walls2} | {f"node {n}" for n in nodes}
    for name, room in plan.rooms.items():
        if v in room.nodes:
            out |= {f"floor {name}", f"roof {name}", f"steel {name}"}
    for i, o in enumerate(plan.openings):
        if tuple(o.wall) in walls2 or tuple(o.wall[::-1]) in walls2:
            out |= {k for k in (f"opening {i} frame", f"opening {i} hood", f"opening {i} bar", f"opening {i} leaf",
                                f"opening {i} leaf0", f"opening {i} leaf1", f"opening {i} tracks")}
    return out


def from_layout(L) -> Plan:
    """The prototype's invented workshop (layout.py) as a Plan – what tracing gives."""
    plan = Plan(dict(L.NODES), list(L.WALLS))
    plan.openings = [Opening((a, b), at, wd, h, sill, kind) for a, b, at, wd, h, sill, kind in L.OPENINGS]
    for name, r in L.ROOMS.items():
        plan.rooms[name] = Room(tuple(r["nodes"]), r["eaves"], r["roof"], r.get("pitch_deg", 6.0), r.get("ridge", "x"),
                                r.get("roof_lights", False), r.get("floor", "concrete"), name)
    plan.columns = [(x, y, L.COLUMN, L.ROOMS["Hall"]["eaves"]) for x in L.RUNWAY_X for y in L.COL_Y]
    plan.mezzanine = L.MEZZANINE
    plan.walkways = L.WALKWAYS
    return plan
