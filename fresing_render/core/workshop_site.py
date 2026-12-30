"""Buildings outdoors (task 0630a; design ``tasks/0630_prep/DESIGN.md``, hand-over ``tasks/0630/SITE-API.md``): the
workshop's shell (``core/workshop.py``) standing on the terrain (``core/terrain.py``). No Blender.

- **A building** = one connected group of walls with its rooms (``buildings``): rooms that share a wall, and a room
  standing in another, are one building. Several buildings live in the ONE workshop dict (a hall, an office block, a
  store across the yard); each is drawn, edited, saved and rebuilt by the Workshop tab as today. Its **level** (its
  floor's top, metres) is the ``Room.level`` of its biggest room; ``core/workshop.py`` builds every part of it at that
  level (``_Topo._levels``). The machine's building has its floor at the machine's feet (``blender/machine_floor.py``).
- **On the ground** a building is a ``"building"`` stamp (``BuildingStamp``, order 80): the ground flat ``STEP_DOWN``
  under the floor round the walls, blending into the terrain, a gravel strip along the walls, no plants; under each
  door to the outside the ground follows its **apron** (a concrete slab, part ``apron <opening id>``).
- **A yard** = a drawn outline with a surface (concrete / asphalt / gravel) on a plane that follows the ground within
  a grade (``YardStamp``, order 70, ``fit_yard``); concrete and asphalt are a slab (part ``yard <yard id>``), gravel is
  paint only. Kept in ``Workshop.yards``.
- ``site_stamps(ws)`` = the stamps the workshop wants; ``sync(t, ws)`` adds / moves / removes only those that changed.
- This module is one of ``workshop.ADDONS``: ``plan`` gives the aprons and yards (``ABSOLUTE``: built at their own
  heights, never lifted again), ``changes(yard=…)`` names a yard's part, ``check`` says mixed levels (code "levels")
  and yards that cannot be drawn. Importing it registers the two stamp kinds (a terrain store that holds them must be
  read after this import – TERRAIN-API §6).

Every stamp's ``shape`` / ``paint`` / ``keep`` uses only + - * / sqrt and clip (TERRAIN-API §3: bit for bit the same
on any processor).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from . import terrain as T
from . import workshop as W

STEP_DOWN = 0.15          # m: the outside ground lies this far under the floor's top (a threshold, the plinth shows)
MARGIN = 1.0              # m: flat ground beyond the walls' outer faces (at least 2 grid steps – R1)
SLOPE = 4.0               # m: from there it blends into the terrain
GRAVEL = 0.6              # m: the gravel strip along the walls (slot 1 = gravel in the default slots)
APRON_THICK = 0.15        # m: an apron's slab
APRON_FALL = 0.02         # an apron falls 2 % away from its door (rain runs off)
APRON_SKIRT = 1.5         # m: round an apron the ground blends back over this
DOCK_SKIRT = 0.8          # m: … beside a loading dock's walls (task 0820a)
APRON_TOP = 0.02          # m: an apron's top lies this far under the floor at the door
# kind -> (extra width each side, depth in front of the door), metres: a lorry / forklift door gets a 6 m apron
APRON = {"roller": (1.0, 6.0), "sectional": (1.0, 6.0), "gate": (0.5, 4.0), "double": (0.5, 2.0),
         "door": (0.4, 1.5)}
YARD_THICK = 0.12         # m: a concrete / asphalt yard's slab
YARD_GRADE = 0.025        # a yard follows the ground at most 2.5 % (it must drain, and a forklift must stand)
YARD_MEET = 0.5           # m: a yard this close to a building's apron or wall meets it (its plane passes the apron)
DEEP = 6.0                # m: a cut or fill deeper than this is said in a sentence (never refused – owner Q6)
SURFACES = {"concrete": 4, "asphalt": 3, "gravel": 1}     # a yard's surface -> the terrain's default slot of that kind
SLAB_SURFACES = ("concrete", "asphalt")
LEVEL_MOST = 1000.0       # m: a level beyond this is a typing slip
ORDER_YARD, ORDER_BUILDING = 70, 80                       # road 30 (0629) < yard < building < the machine's pad 90
ORDER_OVER_PAD = 95                                       # … the building the machine stands in: after the pad

ABSOLUTE = True           # workshop.ADDONS: the aprons and yards stand at their own heights (never lifted)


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
    """Distance from the points to the nearest polygon's edge; 0 inside one."""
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


def _finite(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


# ------------------------------------------------------------------------------------------------------ buildings

@dataclass
class Door:
    """An opening that leads outside: a door, double, roller, sectional or gate (sill at most 5 cm) whose one side is
    in no roofed room (a door into a walled yard counts as outside)."""
    id: str
    kind: str
    centre: tuple            # on the wall's OUTER face, at its middle (x, y)
    out: tuple               # unit direction away from the building
    width: float
    wall_half: float         # half the wall's thickness


@dataclass
class Building:
    id: str                  # the first of its room ids (sorted) – its stamp's id is "bld <id>"
    name: str                # its biggest room's name (or id)
    rooms: list              # room ids
    walls: list              # wall ids (round its rooms and inside them)
    polys: list              # the outlines of its rooms that stand in no other room (wall centre lines, ccw)
    level: float             # its floor's top (its biggest room's level)
    levels: set              # every level its rooms hold (more than one = check code "levels")
    wall_half: float         # the thickest wall's half thickness
    doors: list = field(default_factory=list)
    area: float = 0.0
    docks: list = field(default_factory=list)        # task 0820a: ``workshop_outside.aprons`` of its walls
    no_apron: set = field(default_factory=set)       # … the doors without a slab of their own (docks, over a yard)
    narrow: dict = field(default_factory=dict)       # … a slab's half width where a ramp lies beside it

    @property
    def stamp_id(self) -> str:
        return f"bld {self.id}"

    @property
    def middle(self) -> tuple:
        x0, y0, x1, y1 = _bbox(self.polys)
        return ((x0 + x1) / 2, (y0 + y1) / 2)


def _buildings(T_: W._Topo) -> list:
    out = []
    docks = any(isinstance(o.more, dict) and o.more.get("dock") for o in T_.openings)              # task 0820a
    for key in sorted(T_.buildings):
        members = T_.buildings[key]
        walls = []
        for sh in members:
            for wid in T_.loop_walls(sh):
                if wid not in walls:
                    walls.append(wid)
            for j, _f in sh.spurs:
                wid = T_.segs[j].wall.id
                if wid not in walls:
                    walls.append(wid)
        polys = [list(sh.poly) for sh in members if sh.inside is None or id(sh.inside) not in
                 {id(m) for m in members}]
        big = max(members, key=lambda sh: (sh.area, -members.index(sh)))
        levels = {float(sh.r.level) for sh in members}
        half = max((T_.walls[w].thickness for w in walls if w in T_.walls), default=0.3) / 2
        b = Building(key, big.r.name if isinstance(big.r.name, str) and big.r.name else key,
                     sorted(sh.r.id for sh in members), sorted(walls), polys, T_.blevel[key], levels, half,
                     area=sum(_area(p) for p in polys))
        b.doors = _doors(T_, set(walls))
        if docks:
            from . import workshop_outside as O
            b.docks = O.aprons(T_, set(walls))
            mine = {o.id: o for o in T_.openings}
            b.no_apron = {P.o.id for P in O._docks(T_)} | {d.id for d in b.doors if O.no_apron(T_, mine[d.id])}
            b.narrow = {d.id: O.clear_beside(T_, mine[d.id], math.inf) for d in b.doors if d.id not in b.no_apron}
        out.append(b)
    return out


def buildings(ws: W.Workshop) -> list:
    """The workshop's buildings (``Building``), sorted by id."""
    return _buildings(W._Topo(ws))


def building_of(ws: W.Workshop, rid: str) -> Building | None:
    """The building a room belongs to (None: no built room has that id)."""
    return next((b for b in buildings(ws) if rid in b.rooms), None)


def _openings_in(T_: W._Topo, walls: set) -> list:
    """The openings of these walls, in the workshop's order (task 0820c: each of 200 buildings read the whole site's)."""
    by = T_.__dict__.get("_by_wall")
    if by is None:
        by = T_.__dict__["_by_wall"] = {}
        for i, o in enumerate(T_.openings):
            by.setdefault(o.wall, []).append((i, o))
    return [o for _i, o in sorted((x for w in walls for x in by.get(w, ())), key=lambda x: x[0])]


def _doors(T_: W._Topo, walls: set) -> list:
    out = []
    for o in _openings_in(T_, walls):
        if o.kind not in W.OPENINGS or o.kind == "window" or o.sill > 0.05:
            continue
        mine = T_.of_wall.get(o.wall, ())
        if len(mine) != 1:                            # a curved wall takes no opening (opening_spec refuses it)
            continue
        s = T_.segs[mine[0]]
        left, right = T_.cover((s.j, True)), T_.cover((s.j, False))
        if (left is None) == (right is None):
            continue                                  # both sides in rooms (an inside door), or a wall on its own
        nx, ny = -s.dy, s.dx                          # the wall's left
        ux, uy = (nx, ny) if left is None else (-nx, -ny)
        half = s.wall.thickness / 2
        cx, cy = s.ax + s.dx * o.at, s.ay + s.dy * o.at
        out.append(Door(o.id, o.kind, (cx + ux * half, cy + uy * half), (ux, uy), o.width, half))
    return out


def _level_number(level) -> float:
    if not _finite(level) or abs(level) > LEVEL_MOST:
        raise SiteError(f"A building's floor level must be a number of metres, -{LEVEL_MOST:.0f} to "
                        f"{LEVEL_MOST:.0f}.")
    return float(level)


def set_level(ws: W.Workshop, b: Building, level: float) -> None:
    """Every room of the building to ``level`` (the floor's top, metres). The Blender side follows with
    ``workshop.changes(ws, level=<one of its room ids>)``."""
    lv = _level_number(level)
    for rid in b.rooms:
        try:
            ws.room(rid).level = lv
        except W.WorkshopError:
            continue                                  # a face with no room of its own yet (sync_rooms makes it)


def main_building(ws: W.Workshop) -> Building | None:
    """The biggest building under a roof (task 0834c: the one a machine goes in), else the biggest one, or None."""
    try:
        bs = buildings(ws)
        roofed = {r.id for r in ws.rooms if r.roof != "open"}
    except (W.WorkshopError, ValueError, KeyError, ZeroDivisionError):
        return None
    return max([b for b in bs if any(r in roofed for r in b.rooms)] or bs, key=lambda b: b.area, default=None)


def lift(ws: W.Workshop, dz: float) -> None:
    """The whole site ``dz`` metres up (down below 0): every room's floor and every yard's plane (task 0834c)."""
    for r in ws.rooms:
        r.level = _level_number(round(float(r.level) + dz, 6)) if _finite(r.level) else r.level
    for y in yards(ws):
        c, gx, gy = y.get("plane", (0.0, 0.0, 0.0))
        y["plane"] = [round(float(c) + dz, 6), gx, gy]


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
    back: float = 0.0        # task 0820a: a loading dock – the ground is lowered this far in behind the wall's face too

    def local(self, X, Y):
        """(s, t): metres out from the wall, and sideways from the middle."""
        ox, oy = self.origin
        ux, uy = self.out
        return (X - ox) * ux + (Y - oy) * uy, -(X - ox) * uy + (Y - oy) * ux

    def corners(self) -> list:
        """At the wall left, far left, far right, at the wall right."""
        ox, oy = self.origin
        ux, uy = self.out
        vx, vy = -uy, ux
        h, d = self.half_w, self.depth
        return [(ox - vx * h, oy - vy * h), (ox + ux * d - vx * h, oy + uy * d - vy * h),
                (ox + ux * d + vx * h, oy + uy * d + vy * h), (ox + vx * h, oy + vy * h)]

    @property
    def far(self) -> tuple:
        """The middle of its far edge (x, y, z) – where a road to the door starts (0629)."""
        ox, oy = self.origin
        ux, uy = self.out
        return (ox + ux * self.depth, oy + uy * self.depth, self.z1)

    def as_tuple(self) -> tuple:
        out = (self.door, *self.origin, *self.out, self.half_w, self.depth, self.z0, self.z1)
        return out + (self.back,) if self.back else out


def aprons(b: Building) -> list:
    """An apron in front of every door to the outside: as wide as the door + a margin (``APRON``), a lorry door's 6 m
    deep, its top ``APRON_TOP`` under the floor at the wall, falling 2 % away (never below the ground round it)."""
    out = []
    for d in b.doors:
        if d.id in b.no_apron:
            continue
        side, depth = APRON.get(d.kind, (0.4, 1.5))
        z0 = b.level - APRON_TOP
        z1 = max(z0 - APRON_FALL * depth, b.level - STEP_DOWN)
        out.append(Apron(d.id, d.centre, d.out, min(d.width / 2 + side, b.narrow.get(d.id, math.inf)), depth, z0, z1))
    # task 0820a: the loading docks' – last, so a slab beside a ramp does not lift the ground in it again
    out += [Apron(d, xy, way, hw, deep, b.level - z0, b.level - z1, back) for d, xy, way, hw, deep, z0, z1, back in b.docks]
    return out


def apron_part(a: Apron, name: str) -> W.Part:
    """The apron as a slab: its sloped top (kind ``floor``, choice ``concrete``), its three free edges (``slab``)."""
    p = W.Part(name, "floor")
    c = a.corners()
    zt = [a.z0, a.z1, a.z1, a.z0]
    fall = min(APRON_FALL * a.depth, STEP_DOWN - APRON_TOP) if not a.back else a.z0 - a.z1
    zr = [0.0, -fall, -fall, 0.0]                     # the edges' v from the top at the wall: the same at any level
    if _area(c) < 0:
        c, zt, zr = c[::-1], zt[::-1], zr[::-1]
    ux, uy = a.out
    top = [(x, y, z) for (x, y), z in zip(c, zt)]
    along = math.sqrt(1.0 + ((a.z0 - a.z1) / a.depth) ** 2) if a.depth > 0 else 1.0     # UVs in metres on the slope
    p.poly(top, [((x - a.origin[0]) * -uy + (y - a.origin[1]) * ux,
                  ((x - a.origin[0]) * ux + (y - a.origin[1]) * uy) * along) for x, y, _z in top], "floor", "concrete")
    for i in range(4):
        (x0, y0), (x1, y1) = c[i], c[(i + 1) % 4]
        z0, z1 = zt[i], zt[(i + 1) % 4]
        r0, r1 = zr[i], zr[(i + 1) % 4]
        s0 = (x0 - a.origin[0]) * ux + (y0 - a.origin[1]) * uy
        s1 = (x1 - a.origin[0]) * ux + (y1 - a.origin[1]) * uy
        if abs(s0) < 1e-6 and abs(s1) < 1e-6:
            continue                                  # the edge against the wall
        L = math.sqrt((x1 - x0) ** 2 + (y1 - y0) ** 2)
        p.poly([(x0, y0, z0 - APRON_THICK), (x1, y1, z1 - APRON_THICK), (x1, y1, z1), (x0, y0, z0)],
               [(0.0, r0 - APRON_THICK), (L, r1 - APRON_THICK), (L, r1), (0.0, r0)],
               "slab", "concrete")
    return p


# ---------------------------------------------------------------------------------------------- the terrain stamps

def _under_apron(a_tuple, X, Y):
    """(the apron's top − 1 cm at the points, its length clamped; weight 1 on the apron falling to 0 over
    ``APRON_SKIRT`` round it; the distance from the apron)."""
    _d, ox, oy, ux, uy, hw, depth, z0, z1 = a_tuple[:9]
    back = a_tuple[9] if len(a_tuple) > 9 else 0.0     # task 0820a: a loading dock
    skirt = DOCK_SKIRT if back else APRON_SKIRT + 0.3
    s = (X - ox) * ux + (Y - oy) * uy
    t = -(X - ox) * uy + (Y - oy) * ux
    sc = np.clip(s, 0.0, depth)
    z = z0 + (z1 - z0) * (sc / depth if depth > 0 else 0.0) - 0.01
    ds = np.maximum(np.maximum(-s, s - depth), 0.0)
    dt = np.maximum(np.abs(t) - hw, 0.0)
    dd = np.sqrt(ds * ds + dt * dt)
    w = T._fall(skirt, 0.3, dd)
    if back:                                          # … lowered under the floor's edge too: nothing shows at its face
        w = np.where(np.abs(t) <= hw, np.where(s >= -back, 1.0, 0.0), w) * (s <= depth) + w * (s > depth)
    w = np.where(s < -back, 0.0, w)                     # never behind the wall's outer face: inside stays at the level (R1)
    return z, w, dd


@T.stamp_kind("building")
@dataclass
class BuildingStamp(T.Stamp):
    """A building on the ground: flat at ``z`` (= its level − ``STEP_DOWN``) over its outlines grown by ``reach``
    (half its wall + the margin), blending over ``slope``; under each apron the apron's plane; a gravel strip along the
    walls; no plants on it, on its margin or its aprons."""
    polys: tuple = ()
    z: float = -STEP_DOWN
    reach: float = 0.15 + MARGIN
    slope: float = SLOPE
    strip: float = 0.15 + GRAVEL       # paint reaches this far from the wall's centre line
    slot: int = 1
    aprons: tuple = ()
    id: str = "bld"
    over_pad: bool = False             # task 0630b: the machine stands inside: applied after its pad, so the ground
    #                                    stays under the floor (the pad's top is the floor's own height)
    yards: tuple = ()                  # task 0630b: ((outline, plane), …) of the paved yards near it: their slabs lie on
    #                                    top, this building's flat ground never comes through them

    stands: tuple = ()                 # task 0834c: the rects of machines beside it on the pad: the pad's ground stays

    keep_near = True

    @property
    def tight(self) -> bool:
        return not self.yards              # (a yard beside it is kept under its slab as far as the yard goes)

    @property
    def order(self) -> int:
        """After roads and yards, before the machine's pad (90) – the building the machine stands in after it."""
        return ORDER_OVER_PAD if self.over_pad else ORDER_BUILDING

    def bounds(self):
        r = max(self.reach + self.slope, self.strip + 0.6, self.reach + 1.0)
        x0, y0, x1, y1 = _bbox(self.polys, r)
        for a in self.aprons:
            _d, ox, oy, _ux, _uy, hw, depth, _z0, _z1 = a[:9]
            far = depth + hw + APRON_SKIRT + 1.3
            x0, y0 = min(x0, ox - far), min(y0, oy - far)
            x1, y1 = max(x1, ox + far), max(y1, oy + far)
        return (x0, y0, x1, y1)

    def _away(self, X, Y) -> bool:
        """No point lies in its box (task 0863c: a street's ribbon asked each of a town's 300 houses for every point)."""
        if not np.size(X) or not self.polys:
            return False
        key = (self.polys, self.reach, self.slope, self.strip, self.aprons)
        kept = self.__dict__.get("_box")
        if kept is None or kept[0] != key:
            kept = self.__dict__["_box"] = (key, self.bounds())
        x0, y0, x1, y1 = kept[1]
        return bool(np.max(X) < x0 or np.min(X) > x1 or np.max(Y) < y0 or np.min(Y) > y1)

    def shape(self, X, Y, H):
        if self._away(X, Y):
            return H
        d = poly_dist(X, Y, self.polys)
        k = T._fall(self.reach + self.slope, self.reach, d)
        out = H * (1.0 - k) + self.z * k
        for a in self.aprons:
            z, w, _dd = _under_apron(a, X, Y)
            out = out * (1.0 - w) + np.minimum(z, np.maximum(out, z)) * w
        for poly, (c, gx, gy) in self.yards:
            over = out - (c + gx * X + gy * Y - 0.01)
            w = T._fall(1.0, 0.5, poly_dist(X, Y, [poly])) * T.smoothstep(self.strip - GRAVEL, self.strip - GRAVEL + 0.3,
                                                                         d)       # never inside its own walls
            out = out - np.maximum(over, 0.0) * w
        for r in self.stands:                                      # (never inside its own walls)
            w = T._fall(1.3, 0.3, T._rect_dist(X, Y, r)) * T.smoothstep(self.strip - GRAVEL, self.strip - GRAVEL + 0.3, d)
            out = out * (1.0 - w) + H * w
        return out

    def paint(self, X, Y, W_):
        if self.slot < 0:
            return None
        d = poly_dist(X, Y, self.polys)
        w = T.smoothstep(self.strip + 0.4, self.strip, d)
        slab = np.zeros(np.shape(w))
        for a in self.aprons:
            _z, _w, dd = _under_apron(a, X, Y)
            slab = np.maximum(slab, T.smoothstep(0.45, 0.1, dd))   # (wider: a jagged rim shows)
        # the ground under an apron's slab is concrete too (task 0630b): grass and gravel let blades grow through it
        return T._give(T._give(W_, self.slot, w), SURFACES["concrete"], slab)

    def keep(self, X, Y, reach: float = 0.0):
        d = poly_dist(X, Y, self.polys)
        k = T.smoothstep(self.reach + reach, self.reach + reach + 1.0, d)
        for a in self.aprons:
            _z, _w, dd = _under_apron(a, X, Y)
            k = k * T.smoothstep(0.3 + reach, 1.3 + reach, dd)
        return k

    def check(self):
        if not self.polys or any(len(p) < 3 for p in self.polys):
            raise T.TerrainError("A building needs an outline of at least 3 corners")
        self.polys = tuple(tuple((T._number(x, "A building's corners"), T._number(y, "A building's corners"))
                                 for x, y in p) for p in self.polys)
        self.z = T._number(self.z, "A building's ground height")
        for k, what in (("reach", "margin"), ("slope", "slope"), ("strip", "gravel strip")):
            if T._number(getattr(self, k), f"A building's {what}") < 0:
                raise T.TerrainError(f"A building's {what} cannot be below 0")
        self.slot = int(T._number(self.slot, "A building's paint"))
        self.over_pad = bool(self.over_pad)
        self.stands = tuple(tuple(T._number(v, "A machine's place") for v in r) for r in self.stands)
        if any(len(r) != 4 for r in self.stands):
            raise T.TerrainError("A machine beside a building needs a rectangle: x0, y0, x1, y1")
        ys = []
        for y in self.yards:
            if len(y) != 2 or len(y[0]) < 3 or len(y[1]) != 3:
                raise T.TerrainError("A yard beside a building needs an outline and a plane")
            ys.append((tuple((T._number(a, "A yard's corners"), T._number(b, "A yard's corners")) for a, b in y[0]),
                       tuple(T._number(v, "A yard's plane") for v in y[1])))
        self.yards = tuple(ys)
        aps = []
        for a in self.aprons:
            if len(a) not in (9, 10):
                raise T.TerrainError("A building's apron needs 9 settings")
            nums = tuple(T._number(v, "An apron's place") for v in a[1:])
            if nums[5] < 0 or nums[4] < 0:
                raise T.TerrainError("An apron's width and depth cannot be below 0")
            aps.append((str(a[0]),) + nums)
        self.aprons = tuple(aps)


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
    order = ORDER_YARD
    keep_near = True

    def z(self, X, Y):
        c, gx, gy = self.plane
        return c + gx * X + gy * Y

    def bounds(self):
        return _bbox([self.poly], self.reach + self.slope + 1.3)

    def shape(self, X, Y, H):
        d = poly_dist(X, Y, [self.poly])
        k = T._fall(self.reach + self.slope, self.reach, d)
        return H * (1.0 - k) + (self.z(X, Y) - (0.01 if self.slab else 0.0)) * k

    def paint(self, X, Y, W_):
        if self.slot < 0:
            return None
        d = poly_dist(X, Y, [self.poly])
        return T._give(W_, self.slot, T.smoothstep(0.5, 0.0, d))

    def keep(self, X, Y, reach: float = 0.0):
        return T.smoothstep(0.3 + reach, 1.3 + reach, poly_dist(X, Y, [self.poly]))

    def check(self):
        if len(self.poly) < 3:
            raise T.TerrainError("A yard needs an outline of at least 3 corners")
        self.poly = tuple((T._number(x, "A yard's corners"), T._number(y, "A yard's corners")) for x, y in self.poly)
        if len(self.plane) != 3:
            raise T.TerrainError("A yard's plane is three numbers")
        self.plane = tuple(T._number(v, "A yard's plane") for v in self.plane)
        if not isinstance(self.slab, bool):
            raise T.TerrainError("A yard's slab is yes or no")
        self.slot = int(T._number(self.slot, "A yard's paint"))
        for k in ("reach", "slope"):
            if T._number(getattr(self, k), "A yard's edge") < 0:
                raise T.TerrainError("A yard's edge cannot be below 0")


# -------------------------------------------------------------------------------------------- fitting to the ground

def _ground(t: T.Terrain, X, Y, skip=()):
    """The ground as the user made it plus every stamp but ``skip`` (ids) at the points – what a building or yard is
    fitted to: never its own stamp, or a second Fit would chase its own pad (R4)."""
    X = np.asarray(X, float)
    Y = np.asarray(Y, float)
    H = t._bilinear(t.base, X, Y).astype(np.float64)
    for s in sorted(t.stamps, key=lambda s: s.order):
        if s.id not in skip:
            H = s.shape(X, Y, H)
    return H


def _samples(polys, step: float, grow: float):
    """Points every ``step`` over the outlines grown by ``grow`` (at least the corners when the step is coarse)."""
    x0, y0, x1, y1 = _bbox(polys, grow)
    xs = np.arange(x0, x1 + step / 2, step)
    ys = np.arange(y0, y1 + step / 2, step)
    X, Y = np.meshgrid(xs, ys)
    inside = poly_dist(X, Y, polys) <= grow
    X, Y = X[inside], Y[inside]
    if X.size < 4:
        X = np.concatenate([X, [p[0] for poly in polys for p in poly]])
        Y = np.concatenate([Y, [p[1] for poly in polys for p in poly]])
    return X, Y


@dataclass
class Fit:
    level: float             # the floor's top
    cut: float               # m³ of ground taken away under the building's flat ground
    fill: float              # m³ brought in
    deepest: float           # m: the deepest cut or fill
    words: str               # one line for the page


def fit_level(t: T.Terrain, b: Building, own: str | None = None) -> Fit:
    """The level that needs about as much cut as fill under the building and its margin (the ground's mean there +
    ``STEP_DOWN``) – the Fit to the ground button. ``own``: the building's stamp id, left out of the ground read (its
    own flat ground would be read back – R4). A cut or fill deeper than ``DEEP`` is said, never refused."""
    if not b.polys:
        raise SiteError("This building has no outline.")
    reach = b.wall_half + max(MARGIN, 2 * t.step)
    X, Y = _samples(b.polys, t.step, reach)
    G = _ground(t, X, Y, skip=(own,) if isinstance(own, str) and own else (own or ()))
    if not np.all(np.isfinite(G)):
        raise SiteError("The ground under this building cannot be read.")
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


def meets(ws: W.Workshop, poly) -> tuple | None:
    """Where a yard outline meets a building: the far edge of the nearest apron within ``YARD_MEET`` (x, y, z), else
    the nearest wall's outer ground (level − ``STEP_DOWN``) within it; None when it meets none."""
    best = None
    X = np.array([p[0] for p in poly], float)
    Y = np.array([p[1] for p in poly], float)
    for b in buildings(ws):
        for a in aprons(b):
            fx, fy, fz = a.far
            d = float(poly_dist(np.array([fx]), np.array([fy]), [poly])[0])
            if d <= YARD_MEET and (best is None or d < best[0]):
                best = (d, (fx, fy, fz))
        if best is None:
            d = poly_dist(X, Y, b.polys) - b.wall_half
            i = int(np.argmin(d))
            if d[i] <= YARD_MEET:
                best = (float(d[i]) + 1.0, (float(X[i]), float(Y[i]), b.level - STEP_DOWN))
    return best[1] if best is not None else None


def fit_yard(t: T.Terrain, poly, grade: float = YARD_GRADE, at=None, own: str | None = None, ws=None) -> tuple:
    """A yard's plane (c, gx, gy): the best plane through the ground under it, its slope cut back to ``grade``;
    ``at`` = (x, y, z) a point it must pass (given, or with ``ws`` where it ``meets`` a building: its apron's far edge
    – a yard runs into the apron without a step). ``own``: the yard's stamp id (or several ids), left out of the ground
    read."""
    try:
        poly = [(float(x), float(y)) for x, y in poly]
    except (TypeError, ValueError):
        raise SiteError("A yard needs at least 3 corners, each two numbers.") from None
    if len(poly) < 3 or not all(_finite(v) for p in poly for v in p):
        raise SiteError("A yard needs at least 3 corners, each two numbers.")
    if not _finite(grade) or grade < 0:
        raise SiteError("A yard's slope must be a number, 0 or more.")
    if at is None and ws is not None:
        at = meets(ws, poly)
    X, Y = _samples([poly], t.step, 0.0)
    G = _ground(t, X, Y, skip=(own,) if isinstance(own, str) and own else (own or ()))
    mx, my = float(X.mean()), float(Y.mean())
    A = np.stack([np.ones_like(X), X - mx, Y - my], 1)
    c, gx, gy = np.linalg.lstsq(A, G, rcond=None)[0]
    g = math.sqrt(gx * gx + gy * gy)
    if g > grade:
        gx, gy = (gx * grade / g, gy * grade / g) if g > 0 else (0.0, 0.0)
    if at is not None:
        try:
            x, y, z = (float(v) for v in at)
        except (TypeError, ValueError):
            raise SiteError("A yard's meeting point is three numbers (x, y, z).") from None
        if not all(_finite(v) for v in (x, y, z)):
            raise SiteError("A yard's meeting point is three numbers (x, y, z).")
        c = z - gx * (x - mx) - gy * (y - my)
    return (float(c - gx * mx - gy * my), float(gx), float(gy))


# ------------------------------------------------------------------------------------------------------- the yards

def yards(ws: W.Workshop) -> list:
    """The yards (plain dicts) that can be drawn: an id, at least 3 corners, a surface of ``W.YARD_SURFACES``."""
    out = []
    for y in ws.yards if isinstance(getattr(ws, "yards", None), list) else []:
        if _yard_ok(y):
            out.append(y)
    return out


def _yard_ok(y) -> bool:
    try:
        return (isinstance(y, dict) and isinstance(y.get("id"), str) and y["id"] != ""
                and y.get("surface", "concrete") in W.YARD_SURFACES and len(y["points"]) >= 3
                and all(len(p) == 2 and _finite(p[0]) and _finite(p[1]) for p in y["points"])
                and abs(_area(y["points"])) >= 1.0
                and len(y.get("plane", (0.0, 0.0, 0.0))) == 3 and all(_finite(v) for v in y.get("plane", (0, 0, 0))))
    except (TypeError, KeyError, IndexError):
        return False


def add_yard(ws: W.Workshop, points, surface: str = "concrete", plane=(0.0, 0.0, 0.0)) -> str:
    """A new yard (its id: "y1", "y2" …). Refused in words: fewer than 3 corners, under 1 m², a surface that is not
    one of ``W.YARD_SURFACES``, a corner or plane that is not numbers."""
    if surface not in W.YARD_SURFACES:
        raise SiteError(f"A yard's surface is one of {', '.join(W.YARD_SURFACES)}.")
    try:
        pts = [(float(x), float(y)) for x, y in points]
        plane = [float(v) for v in plane]
    except (TypeError, ValueError):
        raise SiteError("A yard's corners and plane are numbers.") from None
    if not all(math.isfinite(v) for p in pts for v in p) or len(plane) != 3 or not all(map(math.isfinite, plane)):
        raise SiteError("A yard's corners and plane are numbers.")
    if len(pts) < 3 or abs(_area(pts)) < 1.0:
        raise SiteError("A yard needs at least 3 corners and 1 m² of ground.")
    if _area(pts) < 0:
        pts = pts[::-1]
    have = {y.get("id") for y in ws.yards if isinstance(y, dict)}
    n = 1
    while f"y{n}" in have:
        n += 1
    ws.yards.append({"id": f"y{n}", "points": [list(p) for p in pts], "surface": surface, "plane": plane})
    return f"y{n}"


def yard(ws: W.Workshop, yid: str) -> dict:
    for y in ws.yards:
        if isinstance(y, dict) and y.get("id") == yid:
            return y
    raise SiteError(f"There is no yard \"{yid}\".")


def set_yard(ws: W.Workshop, yid: str, surface: str | None = None, plane=None, points=None) -> None:
    """Change a yard's surface, plane or corners (all checked first: nothing changes when one is refused)."""
    y = yard(ws, yid)
    probe = W.Workshop()
    add_yard(probe, points if points is not None else y["points"], surface or y.get("surface", "concrete"),
             plane if plane is not None else y.get("plane", (0.0, 0.0, 0.0)))
    y.update(points=probe.yards[0]["points"], surface=probe.yards[0]["surface"], plane=probe.yards[0]["plane"])


def remove_yard(ws: W.Workshop, yid: str) -> None:
    y = yard(ws, yid)
    ws.yards.remove(y)


def _holes_in(ws_buildings, pts) -> list:
    """The building outlines (grown by half their wall) that stand wholly inside a yard: its slab goes round them."""
    out = []
    for b in ws_buildings:
        for poly in b.polys:
            ring = poly if _area(poly) > 0 else poly[::-1]
            grown = W._offset(ring, [b.wall_half] * len(ring))[0] if b.wall_half > 0 else ring
            if all(W._point_in(pts, x, y) for x, y in grown):
                out.append(list(grown))
    return out


def yard_part(y: dict, name: str, holes=()) -> W.Part | None:
    """A concrete / asphalt yard as a slab (top on its plane, edges ``YARD_THICK`` deep, round the buildings standing
    wholly in it); gravel: None (paint only)."""
    if y.get("surface", "concrete") not in SLAB_SURFACES:
        return None
    pts = [tuple(p) for p in y["points"]]
    if _area(pts) < 0:
        pts = pts[::-1]
    c, gx, gy = y.get("plane", (0.0, 0.0, 0.0))

    def z(x, yy):
        return c + gx * x + gy * yy
    n1 = math.sqrt(1.0 + gx * gx)                     # UVs in metres on the plane: e1 along x up its slope, e2 across
    e1 = (1.0 / n1, 0.0, gx / n1)
    nz = (-gx, -gy, 1.0)
    e2 = (nz[1] * e1[2] - nz[2] * e1[1], nz[2] * e1[0] - nz[0] * e1[2], nz[0] * e1[1] - nz[1] * e1[0])
    k = math.sqrt(sum(v * v for v in e2))
    e2 = tuple(v / k for v in e2)

    def uv(x, yy):
        zz = z(x, yy) - c
        return (x * e1[0] + yy * e1[1] + zz * e1[2], x * e2[0] + yy * e2[1] + zz * e2[2])
    p = W.Part(name, "floor")
    m = y.get("surface", "concrete")
    outline = W._with_holes(pts, holes) if holes else pts
    for q in W._triangles(outline):
        if _area(q) < 0:
            q = q[::-1]
        p.poly([(x, yy, z(x, yy)) for x, yy in q], [uv(x, yy) for x, yy in q], "floor", m)
    for ring in [pts] + [list(h)[::-1] if _area(h) > 0 else list(h) for h in holes]:
        n = len(ring)
        for i in range(n):
            (x0, y0), (x1, y1) = ring[i], ring[(i + 1) % n]
            L = math.sqrt((x1 - x0) ** 2 + (y1 - y0) ** 2)
            if L < 1e-9:
                continue
            z0, z1 = z(x0, y0), z(x1, y1)
            p.poly([(x0, y0, z0 - YARD_THICK), (x1, y1, z1 - YARD_THICK), (x1, y1, z1), (x0, y0, z0)],
                   [(0.0, z0 - YARD_THICK), (L, z1 - YARD_THICK), (L, z1), (0.0, z0)], "slab", m)
    return p


# -------------------------------------------------------------------------------------- what workshop.py asks (ADDONS)

def plan(T_, detail: str) -> dict:
    """The aprons (``apron <opening id>``) and the yards' slabs (``yard <yard id>``), at their own heights."""
    out = {}
    bs = _buildings(T_)
    for b in bs:
        for a in aprons(b):
            out[f"apron {a.door}"] = lambda a=a: apron_part(a, f"apron {a.door}")
    for y in yards(T_.ws):
        if y.get("surface", "concrete") in SLAB_SURFACES:
            out[f"yard {y['id']}"] = (lambda y=y: yard_part(y, f"yard {y['id']}",
                                                            _holes_in(bs, [tuple(p) for p in y["points"]])))
    return out


def changes(T_, rooms: set, yard=None, **_items) -> set:
    """A yard's part when ``yard`` names it (an opening's apron goes with its frame in ``workshop.changes``)."""
    return {f"yard {yard}"} if yard is not None else set()


def check(ws, T_) -> list:
    """Code "levels": a building whose rooms stand at different levels; "level": a level beyond ``LEVEL_MOST``;
    "yard": a yard that cannot be drawn (it is left out)."""
    out = []
    for b in _buildings(T_):
        if len(b.levels) > 1:
            lv = ", ".join(f"{v:.2f} m" for v in sorted(b.levels))
            out.append(W.Problem("levels", f"\"{W._q(b.name)}\": its rooms stand at different levels ({lv}) – a "
                                           f"building has one floor level, so it is built at {b.level:.2f} m. Set "
                                           f"them the same.", ("room", b.rooms[0]), stops=False))
        if abs(b.level) > LEVEL_MOST:
            out.append(W.Problem("levels", f"\"{W._q(b.name)}\" stands at {{level}} – a floor level is "
                                           f"{LEVEL_MOST:.0f} m at most.", ("room", b.rooms[0]),
                                 {"level": (b.level, "distance")}))
    raw = getattr(ws, "yards", [])
    if not isinstance(raw, list):
        return out + [W.Problem("yard", "The yards cannot be read: they are not a list.", ("workshop", ""))]
    ids = [y.get("id") for y in raw if isinstance(y, dict)]
    for y in raw:
        yid = y.get("id", "") if isinstance(y, dict) and isinstance(y.get("id", ""), str) else ""
        name = f"The yard \"{W._q(yid)}\"" if yid else "A yard without a name"
        if not _yard_ok(y):
            out.append(W.Problem("yard", f"{name} cannot be drawn: it needs a name, at least 3 corners round 1 m² or "
                                         f"more, and a surface ({', '.join(W.YARD_SURFACES)}). It is left out.",
                                 ("yard", yid), stops=False))
        elif ids.count(yid) > 1:
            out.append(W.Problem("yard", f"Two yards are called \"{W._q(yid)}\". Remove one.", ("yard", yid),
                                 stops=False))
    return out


# --------------------------------------------------------------------------------------------- what goes on the ground

def building_stamp(b: Building, step: float = 0.5, over_pad: bool = False) -> BuildingStamp:
    """The building's stamp; its flat margin is at least 2 grid steps (R1: no grid cell between a flat and a blended
    point lies under a wall)."""
    margin = max(MARGIN, 2 * step)
    return BuildingStamp(polys=tuple(tuple(map(tuple, p)) for p in b.polys), z=b.level - STEP_DOWN,
                         reach=b.wall_half + margin, strip=b.wall_half + GRAVEL,
                         aprons=tuple(a.as_tuple() for a in aprons(b)), id=b.stamp_id, over_pad=over_pad)


def yard_stamp(y: dict) -> YardStamp:
    s = y.get("surface", "concrete")
    return YardStamp(poly=tuple(tuple(p) for p in y["points"]), plane=tuple(y.get("plane", (0.0, 0.0, 0.0))),
                     slot=SURFACES.get(s, 4), slab=s in SLAB_SURFACES, id=f"yard {y['id']}")


def site_stamps(ws: W.Workshop, step: float = 0.5, machine=(), pad=None, stands=(), known=None) -> dict:
    """{stamp id: stamp} – one ``BuildingStamp`` per building (``bld <id>``), one ``YardStamp`` per yard
    (``yard <id>``). ``machine``: the ids of the buildings the machine stands in (``over_pad``). Task 0834c: a building
    the ``pad`` (the terrain's stamp) reaches lies over it too – the ground is its own under its floor –, but for the
    places of the machines that stand on that pad (``stands``: rects). ``known``: the workshop's ``buildings``, when the
    caller has them."""
    out = {}
    paved = [(tuple(tuple(map(float, p)) for p in y["points"]), tuple(map(float, y.get("plane", (0.0, 0.0, 0.0)))))
             for y in yards(ws) if y.get("surface", "concrete") in SLAB_SURFACES]
    for b in buildings(ws) if known is None else known:
        if b.polys:
            st = building_stamp(b, step, b.id in machine)
            x0, y0, x1, y1 = st.bounds()
            if pad is not None and not st.over_pad:
                a0, b0, a1, b1 = pad.bounds()
                st.over_pad = a0 < x1 and a1 > x0 and b0 < y1 and b1 > y0
            if st.over_pad:
                st.stands = tuple(tuple(round(v, 4) for v in q) for q in stands
                                  if q[0] < x1 and q[2] > x0 and q[1] < y1 and q[3] > y0)
            st.yards = tuple((p, z) for p, z in paved if min(q[0] for q in p) < x1 and max(q[0] for q in p) > x0
                             and min(q[1] for q in p) < y1 and max(q[1] for q in p) > y0)
            out[st.id] = st
    for y in yards(ws):
        st = yard_stamp(y)
        out.setdefault(st.id, st)
    for st in out.values():
        T._checked(st)
    return out


def sync(t: T.Terrain, ws: W.Workshop, machine=(), stands=(), known=None) -> dict:
    """Put the workshop's stamps on the terrain: add the new ones, move the changed ones, remove the gone ones –
    nothing else (an unchanged building's ground is not worked out again). Returns {"added", "moved", "removed"}."""
    want = site_stamps(ws, t.step, machine, next((s for s in t.stamps if s.KIND == "pad"), None), stands, known)
    have = {s.id: s for s in t.stamps if s.KIND in ("building", "yard")}
    done = {"added": [], "moved": [], "removed": []}
    for sid in sorted(set(have) - set(want)):
        t.remove_stamp(sid)
        done["removed"].append(sid)
    for sid, st in want.items():
        if sid in have and have[sid].KIND != st.KIND:
            t.remove_stamp(sid)
            del have[sid]
        if sid not in have:
            t.add_stamp(st)
            done["added"].append(sid)
        elif have[sid].to_data() != st.to_data():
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
RECIPE_WORDS = {"shed": "Shed", "store": "Store", "hall": "Hall", "office": "Office"}


def _office_openings(ws: W.Workshop) -> None:
    """Task 0630b: an office has an entrance (a double door) and a row of windows on each of its two storeys."""
    for wl in ws.walls:
        (x0, y0), (x1, y1) = ws.nodes[wl.a], ws.nodes[wl.b]
        long = math.hypot(x1 - x0, y1 - y0)
        n = max(1, int(round((long - 1.0) / 3.0)))
        for k in range(n):
            at = long * (k + 0.5) / n
            for sill in (0.9, 4.1):
                if wl.id == "wAB" and sill < 2.0 and k == n // 2:
                    ws.add_opening(wl.id, at, "double", width=1.8, height=2.4)
                else:
                    ws.add_opening(wl.id, at, "window", width=1.8, height=1.5, sill=sill)


def add_building(ws: W.Workshop, kind: str, at=(0.0, 0.0), turn: float = 0.0, level: float = 0.0,
                 name: str = "") -> list:
    """A ready-made building of ``kind`` (``RECIPES``) put into the workshop: its middle at ``at``, turned ``turn``
    degrees, its floor at ``level``; no lamps (an outdoor building is seen from outside – F8). Returns its room ids."""
    if not isinstance(kind, str) or kind not in RECIPES:
        raise SiteError(f"A building is one of {', '.join(RECIPES)}.")
    lv = _level_number(level)
    try:
        ax, ay, turn = float(at[0]), float(at[1]), float(turn)
    except (TypeError, ValueError, IndexError):
        raise SiteError("A building's place and turn are numbers.") from None
    if not all(math.isfinite(v) and abs(v) <= W.LIMIT for v in (ax, ay, turn)):
        raise SiteError("A building's place and turn are numbers.")
    w, d, eaves, roof, pitch = RECIPES[kind]
    tw = W.rectangle(w, d, eaves, roof, pitch or 10.0, name=name or RECIPE_WORDS[kind], doors=kind != "office")
    if kind == "office":
        _office_openings(tw)
    rad = turn * math.pi / 180.0
    c, s = math.cos(rad), math.sin(rad)
    before = {r.id for r in ws.rooms}
    ids = {}
    for k, (x, y) in tw.nodes.items():
        x, y = x - w / 2, y - d / 2
        ids[k] = ws.add_node(ax + c * x - s * y, ay + s * x + c * y)
    walls = {}
    for wl in tw.walls:
        walls[wl.id] = ws.add_wall(ids[wl.a], ids[wl.b], wl.thickness, sync=False).id
    ws.sync_rooms()
    new = [r for r in ws.rooms if r.id not in before]
    src = tw.rooms[0]
    for r in new:
        for f in ("name", "eaves", "roof", "pitch", "ridge", "roof_lights", "parapet", "overhang", "columns",
                  "column_bay", "column_section"):
            setattr(r, f, getattr(src, f))
        r.lamps = "none"
        r.level = lv
    for r in new:
        try:
            from . import workshop_steel
            r.steel = workshop_steel.default_steel(ws, r.id)
        except (W.WorkshopError, KeyError):
            pass
    for o in tw.openings:
        ws.add_opening(walls[o.wall], o.at, o.kind, width=o.width, height=o.height, sill=o.sill)
    return [r.id for r in new]


def _turned(mx, my, dx, dy, c, s):
    def f(x, y):
        x, y = x - mx, y - my
        return mx + dx + c * x - s * y, my + dy + s * x + c * y
    return f


def _across(ws, rooms) -> dict:
    """The way each uneven room's roof is measured across: {room id: (x, y)}."""
    T_ = W._Topo(ws)
    return {r.id: (T_.shape_of[r.id].frame.vx, T_.shape_of[r.id].frame.vy) for r in rooms
            if r.roof == "uneven" and r.id in T_.shape_of}


def move_building(ws: W.Workshop, b: Building, dx: float, dy: float, turn: float = 0.0) -> None:
    """Move a building's corners by (dx, dy), turned ``turn`` degrees about its middle – and what stands in it: its
    single columns, mezzanines and floor markings. Its openings keep their places along their walls."""
    if not all(_finite(v) and abs(v) <= W.LIMIT for v in (dx, dy, turn)):
        raise SiteError("A move is numbers: metres and degrees.")
    mx, my = b.middle
    rad = float(turn) * math.pi / 180.0
    f = _turned(mx, my, float(dx), float(dy), math.cos(rad), math.sin(rad))

    def holds(x, y):
        return any(W._point_in(p, x, y) for p in b.polys)
    walls = set(b.walls)
    nodes = {n for w in ws.walls if w.id in walls for n in (w.a, w.b)}
    mine = [r for r in ws.rooms if r.id in b.rooms]
    was = _across(ws, mine) if any(r.roof == "uneven" for r in mine) else {}
    for k in nodes:
        if k in ws.nodes:
            ws.nodes[k] = f(*ws.nodes[k])
    for r in mine:                                    # task 0820a: a ridge set in degrees turns with its building
        if _finite(r.ridge):
            r.ridge = r.ridge + float(turn)
    for r, (vx, vy) in was.items():                   # … and an uneven roof keeps its steep side (the frame's own
        now = _across(ws, mine).get(r)                # direction swaps when "long" or "short" turns past a half)
        if now is not None and (vx * math.cos(rad) - vy * math.sin(rad)) * now[0] + \
                (vx * math.sin(rad) + vy * math.cos(rad)) * now[1] < -0.5:
            room = next(q for q in mine if q.id == r)
            room.saw_flip = not room.saw_flip
    for col in ws.columns:
        if _finite(col.x) and _finite(col.y) and holds(col.x, col.y):
            col.x, col.y = f(col.x, col.y)
            if _finite(col.turn):
                col.turn = col.turn + float(turn)
    for m in ws.mezzanines if isinstance(ws.mezzanines, list) else []:
        if isinstance(m, dict) and _finite(m.get("x")) and _finite(m.get("y")) and holds(m["x"], m["y"]):
            m["x"], m["y"] = f(m["x"], m["y"])
            if _finite(m.get("turn")):
                m["turn"] = m["turn"] + float(turn)
    for mk in ws.markings if isinstance(ws.markings, list) else []:
        pts = mk.get("points") if isinstance(mk, dict) else None
        if isinstance(pts, list) and pts and all(isinstance(p, (list, tuple)) and len(p) == 2 and _finite(p[0])
                                                 and _finite(p[1]) for p in pts) and all(holds(*p) for p in pts):
            mk["points"] = [list(f(*p)) for p in pts]
    from . import workshop_stands as STANDS              # task 0626b: jib and gantry cranes standing in it
    for e in ws.cranes if isinstance(ws.cranes, list) else []:
        if STANDS.has_place(e) and holds(*STANDS.middle(e)):
            STANDS.move(e, f, float(turn))


def remove_building(ws: W.Workshop, b: Building) -> None:
    """Take a building out of the workshop: its walls, rooms, openings, corners no other wall uses, and its single
    columns, mezzanines and markings."""
    def holds(x, y):
        return any(W._point_in(p, x, y) for p in b.polys)
    walls = set(b.walls)
    ends = {n for w in ws.walls if w.id in walls for n in (w.a, w.b)}
    ws.openings = [o for o in ws.openings if o.wall not in walls]
    ws.walls = [w for w in ws.walls if w.id not in walls]
    used = {n for w in ws.walls for n in (w.a, w.b)}
    for k in ends - used:
        ws.nodes.pop(k, None)
    ws.columns = [c for c in ws.columns if not (_finite(c.x) and _finite(c.y) and holds(c.x, c.y))]
    if isinstance(ws.mezzanines, list):
        ws.mezzanines = [m for m in ws.mezzanines if not (isinstance(m, dict) and _finite(m.get("x"))
                                                          and _finite(m.get("y")) and holds(m["x"], m["y"]))]
    if isinstance(ws.markings, list):
        ws.markings = [m for m in ws.markings
                       if not (isinstance(m, dict) and isinstance(m.get("points"), list) and m["points"]
                               and all(isinstance(p, (list, tuple)) and len(p) == 2 and _finite(p[0])
                                       and _finite(p[1]) and holds(*p) for p in m["points"]))]
    if isinstance(ws.cranes, list) and ws.cranes:        # task 0626b: jib and gantry cranes in it or on its walls
        from . import workshop_stands as STANDS
        ws.cranes = [e for e in ws.cranes if not (STANDS.is_stand(e) and (       # (0831b: or hung from its roof)
            e.get("wall") in walls or (STANDS.SMALL.hung(e) and e.get("room") in b.rooms) or (STANDS.has_place(e) and holds(*STANDS.middle(e)))))]
    ws.sync_rooms()
