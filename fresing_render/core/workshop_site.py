"""Buildings outdoors (prep 0630 – PROTOTYPE on branch ``prep/0630-buildings-outdoors``, never merged; the design is
``tasks/0630_prep/DESIGN.md``): the workshop's shell (``core/workshop.py``) standing on the terrain
(``core/terrain.py``). No Blender.

- **A building** = one connected group of walls with its rooms (``buildings``). Several buildings live in the ONE
  workshop dict (a hall, an office block, a store across the yard) – every one is drawn, edited, saved and
  rebuilt by the Workshop tab as today. A building's **level** (its floor's top, metres) is a room setting kept in
  ``Room.more["level"]`` in this prototype (the build makes it a real ``Room.level`` field); every room of one
  building has the same level, the machine's building stays at 0.
- **A building on the ground** = a ``"building"`` stamp (``BuildingStamp``): the ground flat ``STEP_DOWN`` under the
  floor round the walls, blending into the terrain, a gravel strip along the walls, no plants; under each door to the
  outside the ground follows its **apron** (a concrete slab drawn as a part of its own, ``apron_part``).
- **A yard** = a drawn outline with a surface (concrete / asphalt / gravel) on a plane that follows the ground within
  a grade (``YardStamp``, ``fit_yard``); concrete and asphalt are a slab part (``yard_part``), gravel is paint only.
  Kept in the workshop dict's ``more["yards"]`` (a list of plain dicts).
- ``site_stamps(ws)`` = the stamps the workshop wants; ``sync(t, ws)`` adds / moves / removes only those that changed.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from . import terrain as T
from . import workshop as W

STEP_DOWN = 0.15          # m: the outside ground lies this far under the floor's top (a threshold, the plinth shows)
MARGIN = 1.0              # m: flat ground beyond the walls' outer faces
SLOPE = 4.0               # m: from there it blends into the terrain
GRAVEL = 0.6              # m: the gravel strip along the walls (slot 1 = gravel in the default slots)
APRON_THICK = 0.15        # m: an apron's slab
APRON_FALL = 0.02         # an apron falls 2 % away from its door (rain runs off)
APRON_SKIRT = 1.5         # m: round an apron the ground blends back over this
# kind -> (extra width each side, depth in front of the door), metres: a lorry / forklift door gets a 6 m apron
APRON = {"roller": (1.0, 6.0), "sectional": (1.0, 6.0), "gate": (0.5, 4.0), "double": (0.5, 2.0),
         "door": (0.4, 1.5)}
YARD_THICK = 0.12         # m: a concrete / asphalt yard's slab
YARD_GRADE = 0.025        # a yard follows the ground at most 2.5 % (it must drain, and a forklift must stand)
DEEP = 6.0                # m: a cut or fill deeper than this is said in a sentence (never refused)
SURFACES = {"concrete": 4, "asphalt": 3, "gravel": 1}     # a yard's surface -> the terrain's default slot of that kind
SLAB_SURFACES = ("concrete", "asphalt")


class SiteError(ValueError):
    """A building or yard setting that cannot be used, in a plain sentence."""


# ----------------------------------------------------------------------------------------------------- small maths

def _dist_seg(X, Y, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    if L2 < 1e-18:
        return np.sqrt((X - ax) ** 2 + (Y - ay) ** 2)
    t = np.clip(((X - ax) * dx + (Y - ay) * dy) / L2, 0.0, 1.0)
    px, py = ax + t * dx - X, ay + t * dy - Y
    return np.sqrt(px * px + py * py)


def _inside(X, Y, poly):
    """Even-odd point in polygon, vectorised (a point on an edge may fall either way)."""
    X = np.asarray(X, float)
    Y = np.asarray(Y, float)
    out = np.zeros(np.broadcast(X, Y).shape, bool)
    n = len(poly)
    for i in range(n):
        (ax, ay), (bx, by) = poly[i], poly[(i + 1) % n]
        if ay == by:
            continue
        hit = ((ay > Y) != (by > Y)) & (X < ax + (Y - ay) * (bx - ax) / (by - ay))
        out ^= hit
    return out


def poly_dist(X, Y, polys):
    """Distance from the points to the nearest polygon; 0 inside one."""
    X = np.asarray(X, float)
    Y = np.asarray(Y, float)
    d = np.full(np.broadcast(X, Y).shape, np.inf)
    inside = np.zeros(d.shape, bool)
    for poly in polys:
        n = len(poly)
        for i in range(n):
            (ax, ay), (bx, by) = poly[i], poly[(i + 1) % n]
            d = np.minimum(d, _dist_seg(X, Y, ax, ay, bx, by))
        inside |= _inside(X, Y, poly)
    return np.where(inside, 0.0, d)


def _area(poly) -> float:
    return 0.5 * sum(poly[i - 1][0] * poly[i][1] - poly[i][0] * poly[i - 1][1] for i in range(len(poly)))


def _bbox(polys, grow: float = 0.0):
    xs = [p[0] for poly in polys for p in poly]
    ys = [p[1] for poly in polys for p in poly]
    return (min(xs) - grow, min(ys) - grow, max(xs) + grow, max(ys) + grow)


# ------------------------------------------------------------------------------------------------------ buildings

def level_of(room) -> float:
    v = room.more.get("level", 0.0) if room is not None else 0.0
    try:
        v = float(v)
    except (TypeError, ValueError):
        return 0.0
    return v if math.isfinite(v) else 0.0


@dataclass
class Door:
    """An opening that leads outside (a door, double, roller, sectional or gate whose one side is in no roofed room)."""
    id: str
    kind: str
    centre: tuple            # on the wall's OUTER face, floor level
    out: tuple               # unit direction away from the building
    width: float
    wall_half: float         # half the wall's thickness


@dataclass
class Building:
    id: str                  # the first of its room ids (sorted) – the stamp's id is "bld <id>"
    name: str
    rooms: list
    walls: list
    polys: list              # the outlines of its rooms that stand in no other room (wall centre lines, ccw)
    level: float
    levels: set              # every level its rooms hold (more than one = a problem)
    wall_half: float         # the thickest outer wall's half thickness
    doors: list = field(default_factory=list)
    area: float = 0.0


def _roofed(info) -> bool:
    return info.room.roof != "open"


def buildings(ws: W.Workshop) -> list:
    """The workshop's buildings: rooms that share a wall are one building; a room standing in another goes with it."""
    infos = W.layout(ws)
    if not infos:
        return []
    by_id = {i.room.id: i for i in infos}
    parent = {i.room.id: i.room.id for i in infos}

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    def join(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[max(ra, rb)] = min(ra, rb)

    owner: dict = {}
    for i in infos:
        for wid in i.walls:
            if wid in owner:
                join(owner[wid], i.room.id)
            else:
                owner[wid] = i.room.id
        if i.inside and i.inside in parent:
            join(i.inside, i.room.id)
    groups: dict = {}
    for i in infos:
        groups.setdefault(find(i.room.id), []).append(i)
    thick = {w.id: w.thickness for w in ws.walls}
    out = []
    for gid, members in sorted(groups.items()):
        walls = sorted({w for m in members for w in m.walls})
        polys = [list(m.outline) for m in members if not m.inside]
        big = max(members, key=lambda m: m.area)
        levels = {level_of(m.room) for m in members}
        lv = level_of(big.room)
        half = max((thick.get(w, 0.3) for w in walls), default=0.3) / 2
        b = Building(gid, big.room.name or gid, sorted(m.room.id for m in members), walls, polys, lv, levels, half,
                     area=sum(_area(p) for p in polys))
        b.doors = _doors(ws, members)
        out.append(b)
    return out


def _doors(ws: W.Workshop, members) -> list:
    roofed = [m.outline for m in W.layout(ws) if _roofed(m)]
    walls = {w for m in members for w in m.walls}
    out = []
    for o in ws.openings:
        if o.wall not in walls or o.kind == "window" or o.sill > 0.05:
            continue
        try:
            sp = W.opening_spec(ws, o.id)
        except W.WorkshopError:
            continue
        (cx, cy), (ax, ay), half = sp["centre"], sp["along"], sp["thickness"] / 2
        nx, ny = -ay, ax
        sides = []
        for sgn in (1.0, -1.0):
            px, py = cx + sgn * nx * (half + 0.3), cy + sgn * ny * (half + 0.3)
            sides.append(any(bool(_inside(px, py, poly)) for poly in roofed))
        if sides[0] == sides[1]:
            continue                                  # both sides in rooms (an inside door), or a wall on its own
        sgn = -1.0 if sides[0] else 1.0               # away from the roofed side
        ux, uy = sgn * nx, sgn * ny
        out.append(Door(o.id, o.kind, (cx + ux * half, cy + uy * half), (ux, uy), o.width, half))
    return out


def problems(ws: W.Workshop) -> list:
    """Sentences (plain metres) for what does not fit outdoors: a building whose rooms stand at different levels."""
    said = []
    for b in buildings(ws):
        if len(b.levels) > 1:
            lv = ", ".join(f"{v:.2f} m" for v in sorted(b.levels))
            said.append(f"\"{b.name}\": its rooms stand at different levels ({lv}) – a building has one floor level. "
                        f"Set them the same.")
    return said


def set_level(ws: W.Workshop, b: Building, level: float) -> None:
    """Every room of the building to ``level`` (the floor's top, metres)."""
    if not (isinstance(level, (int, float)) and math.isfinite(level)) or abs(level) > 1000:
        raise SiteError("A building's level must be a number (metres).")
    for rid in b.rooms:
        r = ws.room(rid)
        if r is not None:
            r.more["level"] = float(level)


# ------------------------------------------------------------------------------------------------------ the aprons

@dataclass
class Apron:
    door: str
    origin: tuple            # the middle of its edge at the wall's outer face
    out: tuple
    half_w: float
    depth: float
    z0: float                # top at the wall
    z1: float                # top at the far edge

    def local(self, X, Y):
        ox, oy = self.origin
        ux, uy = self.out
        s = (X - ox) * ux + (Y - oy) * uy
        t = -(X - ox) * uy + (Y - oy) * ux
        return s, t

    def corners(self) -> list:
        ox, oy = self.origin
        ux, uy = self.out
        vx, vy = -uy, ux
        h, d = self.half_w, self.depth
        return [(ox - vx * h, oy - vy * h), (ox + ux * d - vx * h, oy + uy * d - vy * h),
                (ox + ux * d + vx * h, oy + uy * d + vy * h), (ox + vx * h, oy + vy * h)]

    def as_tuple(self) -> tuple:
        return (self.door, *self.origin, *self.out, self.half_w, self.depth, self.z0, self.z1)


def aprons(b: Building) -> list:
    """An apron in front of every door to the outside: as wide as the door + a margin, a lorry door's 6 m deep, its
    top 2 cm under the floor at the wall, falling 2 % away from it (never below the ground round the building)."""
    out = []
    for d in b.doors:
        side, depth = APRON.get(d.kind, (0.4, 1.5))
        z0 = b.level - 0.02
        z1 = max(z0 - APRON_FALL * depth, b.level - STEP_DOWN)
        out.append(Apron(d.id, d.centre, d.out, d.width / 2 + side, depth, z0, z1))
    return out


def apron_part(a: Apron, name: str) -> W.Part:
    """The apron as a slab: its sloped top (kind ``floor``, choice ``concrete``), its three edges (kind ``slab``)."""
    p = W.Part(name, "floor")
    c = a.corners()                                       # at wall left, far left, far right, at wall right
    zt = [a.z0, a.z1, a.z1, a.z0]
    ccw = c if _area(c) > 0 else c[::-1]
    zz = zt if _area(c) > 0 else zt[::-1]
    ux, uy = a.out
    top = [(x, y, z) for (x, y), z in zip(ccw, zz)]
    p.poly(top, [((x - a.origin[0]) * -uy + (y - a.origin[1]) * ux, (x - a.origin[0]) * ux + (y - a.origin[1]) * uy)
                 for x, y, _z in top], "floor", "concrete")
    n = len(ccw)
    for i in range(n):
        (x0, y0), (x1, y1) = ccw[i], ccw[(i + 1) % n]
        z0, z1 = zz[i], zz[(i + 1) % n]
        # skip the edge against the wall (both points at the wall: s == 0)
        s0 = (x0 - a.origin[0]) * ux + (y0 - a.origin[1]) * uy
        s1 = (x1 - a.origin[0]) * ux + (y1 - a.origin[1]) * uy
        if abs(s0) < 1e-6 and abs(s1) < 1e-6:
            continue
        L = math.sqrt((x1 - x0) ** 2 + (y1 - y0) ** 2)
        p.poly([(x0, y0, z0 - APRON_THICK), (x1, y1, z1 - APRON_THICK), (x1, y1, z1), (x0, y0, z0)],
               [(0.0, z0 - APRON_THICK), (L, z1 - APRON_THICK), (L, z1), (0.0, z0)], "slab", "concrete")
    return p


# ---------------------------------------------------------------------------------------------- the terrain stamps

def _plane_under(a_tuple, X, Y):
    """(apron's top − 1 cm at the points, clamped to the apron's length; weight 1 on the apron, falling to 0 over
    ``APRON_SKIRT`` round it)."""
    _d, ox, oy, ux, uy, hw, depth, z0, z1 = a_tuple
    s = (X - ox) * ux + (Y - oy) * uy
    t = -(X - ox) * uy + (Y - oy) * ux
    sc = np.clip(s, 0.0, depth)
    z = z0 + (z1 - z0) * (sc / depth if depth > 0 else 0.0) - 0.01
    ds = np.maximum(np.maximum(-s, s - depth), 0.0)
    dt = np.maximum(np.abs(t) - hw, 0.0)
    dd = np.sqrt(ds * ds + dt * dt)
    w = T._fall(APRON_SKIRT + 0.3, 0.3, dd)
    return z, w, dd


@T.stamp_kind("building")
@dataclass
class BuildingStamp(T.Stamp):
    """A building on the ground: flat at ``z`` (= its level − ``STEP_DOWN``) over its outlines grown by ``reach``
    (half its wall + ``MARGIN``), blending over ``slope``; under each apron the apron's plane; a gravel strip along the
    walls; no plants on it or its aprons."""
    polys: tuple = ()
    z: float = -STEP_DOWN
    reach: float = 0.15 + MARGIN
    slope: float = SLOPE
    strip: float = 0.15 + GRAVEL       # paint reaches this far from the wall's centre line
    slot: int = 1
    aprons: tuple = ()
    id: str = "bld"
    order = 80                         # after roads and yards, before the machine's pad (90)

    def bounds(self):
        r = max(self.reach + self.slope, self.strip + 0.6)
        x0, y0, x1, y1 = _bbox(self.polys, r)
        for a in self.aprons:
            _d, ox, oy, ux, uy, hw, depth, _z0, _z1 = a
            far = depth + hw + APRON_SKIRT + 0.3
            x0, y0 = min(x0, ox - far), min(y0, oy - far)
            x1, y1 = max(x1, ox + far), max(y1, oy + far)
        return (x0, y0, x1, y1)

    def shape(self, X, Y, H):
        d = poly_dist(X, Y, self.polys)
        k = T._fall(self.reach + self.slope, self.reach, d)
        out = H * (1.0 - k) + self.z * k
        for a in self.aprons:
            z, w, _dd = _plane_under(a, X, Y)
            out = out * (1.0 - w) + np.minimum(z, np.maximum(out, z)) * w
        return out

    def paint(self, X, Y, W_):
        if self.slot < 0:
            return None
        d = poly_dist(X, Y, self.polys)
        w = T.smoothstep(self.strip + 0.4, self.strip, d)
        for a in self.aprons:
            _z, _w, dd = _plane_under(a, X, Y)
            w = w * T.smoothstep(0.0, 0.4, dd)            # the apron's slab covers its own ground
        return T._give(W_, self.slot, w)

    def keep(self, X, Y):
        d = poly_dist(X, Y, self.polys)
        k = T.smoothstep(self.reach, self.reach + 1.0, d)
        for a in self.aprons:
            _z, _w, dd = _plane_under(a, X, Y)
            k = k * T.smoothstep(0.3, 1.3, dd)
        return k

    def check(self):
        if not self.polys or any(len(p) < 3 for p in self.polys):
            raise T.TerrainError("A building needs an outline of at least 3 corners")
        self.polys = tuple(tuple((T._number(x, "A building's corners"), T._number(y, "A building's corners"))
                                 for x, y in p) for p in self.polys)
        T._number(self.z, "A building's ground height")
        if T._number(self.reach, "A building's margin") < 0 or T._number(self.slope, "A building's slope") < 0:
            raise T.TerrainError("A building's margin and slope cannot be below 0")
        self.aprons = tuple(tuple(a) for a in self.aprons)


@T.stamp_kind("yard")
@dataclass
class YardStamp(T.Stamp):
    """A yard: its outline on the plane z = c + gx·x + gy·y (top − 1 cm under a slab, the top itself for gravel),
    blending over ``slope``; painted with its surface's slot; no plants on it."""
    poly: tuple = ()
    plane: tuple = (0.0, 0.0, 0.0)     # (c, gx, gy)
    slot: int = 4
    slab: bool = True
    reach: float = 0.3
    slope: float = 3.0
    id: str = "yard"
    order = 70

    def z(self, X, Y):
        c, gx, gy = self.plane
        return c + gx * X + gy * Y

    def bounds(self):
        return _bbox([self.poly], self.reach + self.slope + 0.6)

    def shape(self, X, Y, H):
        d = poly_dist(X, Y, [self.poly])
        k = T._fall(self.reach + self.slope, self.reach, d)
        return H * (1.0 - k) + (self.z(X, Y) - (0.01 if self.slab else 0.0)) * k

    def paint(self, X, Y, W_):
        d = poly_dist(X, Y, [self.poly])
        w = T.smoothstep(0.5, 0.0, d)
        return T._give(W_, self.slot, w)

    def keep(self, X, Y):
        return T.smoothstep(0.3, 1.3, poly_dist(X, Y, [self.poly]))

    def check(self):
        if len(self.poly) < 3:
            raise T.TerrainError("A yard needs an outline of at least 3 corners")
        self.poly = tuple((T._number(x, "A yard's corners"), T._number(y, "A yard's corners")) for x, y in self.poly)
        self.plane = tuple(T._number(v, "A yard's plane") for v in self.plane)


# -------------------------------------------------------------------------------------------- fitting to the ground

def _ground(t: T.Terrain, X, Y, skip=()):
    """The ground as the user made it plus every stamp but ``skip`` (ids) – what a building is fitted to: never its
    own stamp, or a second Fit would chase its own pad."""
    H = t.height_fine(X, Y) if not skip else None
    if H is not None:
        return H
    keep = [s for s in t.stamps if s.id not in skip]
    rx, ry = t.rect[0], t.rect[1]
    cx = np.clip((np.asarray(X) - rx) / t.step, 0, t.shape[1] - 1.000001)
    cy = np.clip((np.asarray(Y) - ry) / t.step, 0, t.shape[0] - 1.000001)
    i0, j0 = np.floor(cy).astype(int), np.floor(cx).astype(int)
    fy, fx = cy - i0, cx - j0
    B = t.base
    H = (B[i0, j0] * (1 - fx) * (1 - fy) + B[i0, j0 + 1] * fx * (1 - fy) + B[i0 + 1, j0] * (1 - fx) * fy
         + B[i0 + 1, j0 + 1] * fx * fy)
    for s in sorted(keep, key=lambda s: s.order):
        H = s.shape(np.asarray(X, float), np.asarray(Y, float), H)
    return H


def _samples(polys, step: float, grow: float):
    x0, y0, x1, y1 = _bbox(polys, grow)
    xs = np.arange(x0, x1 + step / 2, step)
    ys = np.arange(y0, y1 + step / 2, step)
    X, Y = np.meshgrid(xs, ys)
    inside = poly_dist(X, Y, polys) <= grow
    return X[inside], Y[inside]


@dataclass
class Fit:
    level: float             # the floor's top
    cut: float               # m³ of ground taken away under the building's flat ground
    fill: float              # m³ brought in
    deepest: float           # m: the deepest cut or fill
    words: str               # one line for the page


def fit_level(t: T.Terrain, b: Building, own: str | None = None) -> Fit:
    """The level that needs about as much cut as fill under the building and its margin (the ground's mean there +
    ``STEP_DOWN``) – the Fit to the ground button. ``own``: the building's stamp id, left out of the ground read."""
    reach = b.wall_half + MARGIN
    X, Y = _samples(b.polys, t.step, reach)
    if X.size == 0:
        raise SiteError("This building has no ground under it.")
    G = _ground(t, X, Y, skip=(own,) if own else ())
    zg = float(np.mean(G))
    level = round(zg + STEP_DOWN, 3)
    a = t.step * t.step
    cut = float(np.sum(np.maximum(G - zg, 0.0)) * a)
    fill = float(np.sum(np.maximum(zg - G, 0.0)) * a)
    deep = float(np.max(np.abs(G - zg)))
    words = f"Floor at {level:.2f} m: {cut:.0f} m³ dug away, {fill:.0f} m³ filled in."
    if deep > DEEP:
        words += f" The ground is cut or filled up to {deep:.1f} m deep – a retaining wall would be needed."
    return Fit(level, cut, fill, deep, words)


def fit_yard(t: T.Terrain, poly, grade: float = YARD_GRADE, at=None, own: str | None = None) -> tuple:
    """A yard's plane (c, gx, gy): the best plane through the ground under it, its slope cut back to ``grade``;
    ``at`` = (x, y, z) a point it must pass (the floor of the building it meets, an apron's edge)."""
    X, Y = _samples([poly], t.step, 0.0)
    if X.size < 3:
        X = np.array([p[0] for p in poly], float)
        Y = np.array([p[1] for p in poly], float)
    G = _ground(t, X, Y, skip=(own,) if own else ())
    mx, my = float(X.mean()), float(Y.mean())
    A = np.stack([np.ones_like(X), X - mx, Y - my], 1)
    c, gx, gy = np.linalg.lstsq(A, G, rcond=None)[0]
    g = math.sqrt(gx * gx + gy * gy)
    if g > grade:
        gx, gy = gx * grade / g, gy * grade / g
    if at is not None:
        x, y, z = at
        c = z - gx * (x - mx) - gy * (y - my)
    return (float(c - gx * mx - gy * my), float(gx), float(gy))


# ------------------------------------------------------------------------------------------------------- the yards

def yards(ws: W.Workshop) -> list:
    """The yards kept in the workshop's dict: [{"id", "points", "surface", "plane"}]."""
    ys = ws.more.get("yards", [])
    return [y for y in ys if isinstance(y, dict)] if isinstance(ys, list) else []


def add_yard(ws: W.Workshop, points, surface: str = "concrete", plane=(0.0, 0.0, 0.0)) -> str:
    if surface not in SURFACES:
        raise SiteError(f"A yard's surface is one of {', '.join(SURFACES)}.")
    pts = [(float(x), float(y)) for x, y in points]
    if len(pts) < 3 or abs(_area(pts)) < 1.0:
        raise SiteError("A yard needs at least 3 corners and 1 m² of ground.")
    if _area(pts) < 0:
        pts = pts[::-1]
    have = {y.get("id") for y in yards(ws)}
    n = 1
    while f"y{n}" in have:
        n += 1
    ws.more.setdefault("yards", []).append({"id": f"y{n}", "points": [list(p) for p in pts], "surface": surface,
                                            "plane": list(plane)})
    return f"y{n}"


def yard_part(y: dict, name: str) -> W.Part | None:
    """A concrete / asphalt yard as a slab (top on its plane, edges ``YARD_THICK`` deep); gravel: None (paint)."""
    if y.get("surface") not in SLAB_SURFACES:
        return None
    pts = [tuple(p) for p in y["points"]]
    c, gx, gy = y["plane"]

    def z(x, yy):
        return c + gx * x + gy * yy
    p = W.Part(name, "floor")
    m = y["surface"]
    for tri in W._triangles(pts):
        q = [pts[i] for i in tri] if isinstance(tri[0], int) else list(tri)
        if _area(q) < 0:
            q = q[::-1]
        p.poly([(x, yy, z(x, yy)) for x, yy in q], [(x, yy) for x, yy in q], "floor", m)
    n = len(pts)
    for i in range(n):
        (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % n]
        L = math.sqrt((x1 - x0) ** 2 + (y1 - y0) ** 2)
        z0, z1 = z(x0, y0), z(x1, y1)
        p.poly([(x0, y0, z0 - YARD_THICK), (x1, y1, z1 - YARD_THICK), (x1, y1, z1), (x0, y0, z0)],
               [(0.0, z0 - YARD_THICK), (L, z1 - YARD_THICK), (L, z1), (0.0, z0)], "slab", m)
    return p


# --------------------------------------------------------------------------------------------- what goes on the ground

def building_stamp(b: Building) -> BuildingStamp:
    return BuildingStamp(polys=tuple(tuple(map(tuple, p)) for p in b.polys), z=b.level - STEP_DOWN,
                         reach=b.wall_half + MARGIN, strip=b.wall_half + GRAVEL,
                         aprons=tuple(a.as_tuple() for a in aprons(b)), id=f"bld {b.id}")


def yard_stamp(y: dict) -> YardStamp:
    s = y.get("surface", "concrete")
    return YardStamp(poly=tuple(tuple(p) for p in y["points"]), plane=tuple(y["plane"]), slot=SURFACES.get(s, 4),
                     slab=s in SLAB_SURFACES, id=f"yard {y['id']}")


def site_stamps(ws: W.Workshop) -> dict:
    out = {}
    for b in buildings(ws):
        st = building_stamp(b)
        out[st.id] = st
    for y in yards(ws):
        st = yard_stamp(y)
        out[st.id] = st
    return out


def site_parts(ws: W.Workshop) -> dict:
    """The outdoor parts the workshop's own parts do not have: ``apron <door id>``, ``yard <yard id>``."""
    out = {}
    for b in buildings(ws):
        for a in aprons(b):
            out[f"apron {a.door}"] = apron_part(a, f"apron {a.door}")
    for y in yards(ws):
        p = yard_part(y, f"yard {y['id']}")
        if p is not None:
            out[f"yard {y['id']}"] = p
    return out


def _same(a: T.Stamp, b: T.Stamp) -> bool:
    return a.to_data() == b.to_data()


def sync(t: T.Terrain, ws: W.Workshop) -> dict:
    """Put the workshop's stamps on the terrain: add the new ones, move the changed ones, remove the gone ones –
    nothing else (an unchanged building's ground is not worked out again). Returns {"added", "moved", "removed"}."""
    want = site_stamps(ws)
    have = {s.id: s for s in t.stamps if s.KIND in ("building", "yard")}
    done = {"added": [], "moved": [], "removed": []}
    for sid in sorted(set(have) - set(want)):
        t.remove_stamp(sid)
        done["removed"].append(sid)
    for sid, st in want.items():
        if sid not in have:
            t.add_stamp(st)
            done["added"].append(sid)
        elif not _same(have[sid], st):
            d = st.to_data()
            d.pop("kind", None)
            d.pop("id", None)
            t.move_stamp(sid, **d)
            done["moved"].append(sid)
    return done


# ------------------------------------------------------------------------------------------------ adding a building

RECIPES = {
    # kind: (width, depth, eaves, roof, pitch) – invented sizes that go with each kind
    "shed": (4.0, 3.0, 2.6, "mono", 6.0),
    "store": (12.0, 8.0, 4.5, "pitched", 12.0),
    "hall": (30.0, 20.0, 8.0, "pitched", 8.0),
    "office": (16.0, 10.0, 7.0, "flat", 0.0),
}


def add_building(ws: W.Workshop, kind: str, at=(0.0, 0.0), turn: float = 0.0, level: float = 0.0,
                 name: str = "") -> list:
    """A ready-made building of ``kind`` (``RECIPES``) put into the workshop: its middle at ``at``, turned ``turn``
    degrees, its floor at ``level``; no lamps (an outdoor building is seen from outside). Returns its room ids."""
    if kind not in RECIPES:
        raise SiteError(f"A building is one of {', '.join(RECIPES)}.")
    w, d, eaves, roof, pitch = RECIPES[kind]
    tw = W.rectangle(w, d, eaves, roof, pitch or 10.0, name=name or kind.capitalize())
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    ids = {}
    before = {r.id for r in ws.rooms}
    for k, (x, y) in tw.nodes.items():
        x, y = x - w / 2, y - d / 2
        ids[k] = ws.add_node(at[0] + c * x - s * y, at[1] + s * x + c * y)
    ids = {k: (v.id if hasattr(v, "id") else v) for k, v in ids.items()}
    walls = {}
    for wl in tw.walls:
        walls[wl.id] = ws.add_wall(ids[wl.a], ids[wl.b], wl.thickness, sync=False).id
    ws.sync_rooms()
    new = [r for r in ws.rooms if r.id not in before]
    src = tw.rooms[0]
    for r in new:
        for f in ("name", "eaves", "roof", "pitch", "ridge", "roof_lights", "parapet", "overhang", "columns"):
            setattr(r, f, getattr(src, f))
        r.lamps = "none"
        r.more["level"] = float(level)
    for o in tw.openings:
        ws.add_opening(walls[o.wall], o.at, o.kind, width=o.width, height=o.height, sill=o.sill)
    return [r.id for r in new]


def move_building(ws: W.Workshop, b: Building, dx: float, dy: float, turn: float = 0.0) -> None:
    """Move a building's corners (and the single columns inside it) by (dx, dy), turned ``turn`` degrees about its
    middle; its openings keep their places along their walls."""
    x0, y0, x1, y1 = _bbox(b.polys)
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    nodes = {n for wid in b.walls for w in ws.walls if w.id == wid for n in (w.a, w.b)}
    for k in nodes:
        x, y = ws.nodes[k]
        x, y = x - mx, y - my
        ws.nodes[k] = (mx + dx + c * x - s * y, my + dy + s * x + c * y)
    for col in ws.columns:
        if any(bool(_inside(col.x, col.y, p)) for p in b.polys):
            x, y = col.x - mx, col.y - my
            col.x, col.y = mx + dx + c * x - s * y, my + dy + s * x + c * y


# ------------------------------------------------------------------------------------------- levels on the parts

def part_levels(ws: W.Workshop, names) -> dict:
    """{part name: the level it stands at} – in this prototype a part is shifted as a whole (the Blender side moves
    its object up); the build puts the level into ``core/workshop.parts`` itself (DESIGN §3.2)."""
    lv = {}
    room_level = {r.id: level_of(r) for r in ws.rooms}
    wall_level = {}
    for b in buildings(ws):
        for w in b.walls:
            wall_level[w] = b.level
        for r in b.rooms:
            room_level[r] = b.level
    node_level = {}
    for w in ws.walls:
        for n in (w.a, w.b):
            node_level.setdefault(n, wall_level.get(w.id, 0.0))
    op_wall = {o.id: o.wall for o in ws.openings}
    for name in names:
        head, _, rest = name.partition(" ")
        ident = rest.split(" ")[0]
        if head == "wall":
            lv[name] = wall_level.get(ident, 0.0)
        elif head == "node":
            lv[name] = node_level.get(ident, 0.0)
        elif head in ("floor", "roof", "trim", "columns", "lamps", "flashing") and ident in room_level:
            lv[name] = room_level[ident]
        elif head == "opening":
            lv[name] = wall_level.get(op_wall.get(ident, ""), 0.0)
        elif head == "apron" or head == "yard":
            lv[name] = 0.0                            # built at their own heights
        else:
            lv[name] = 0.0
    return lv
