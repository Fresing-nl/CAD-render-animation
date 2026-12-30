"""Where a workshop floor is used (task 0637) – plain numbers, no Blender.

A used floor is worn where people and trucks go: along the lanes, round the machine's area, from the door to the
machine and most of all in the door itself. ``traffic`` gives that as a number 0 … 1 at a point of the floor;
``blender/floor_looks.py`` writes the same formula as shader nodes (a test compares the two), so the paint is worn
through, the tyre marks run and the lines are scuffed where this function says.

Metres, in the floor's own coordinates: the machine at the origin, the hall's long side along x.
"""

from __future__ import annotations

import math
import zlib
from dataclasses import dataclass

LANE = 1.3            # half the width of a lane: the yellow line lies 2.6 m outside the machine's area
EDGE = (0.35, 1.15)   # a lane is full to 0.35 x LANE from its middle and ends at 1.15 x LANE
PITCH = 7.0           # a floor without a hall round it: a lane every 7 m
JOINT = 6.0           # saw-cut joints of the concrete slab
TRACK = 1.05          # a lift truck's two tyres lie this far apart
AMOUNTS = {"ring": 0.8, "lanes": 0.7, "door": 0.75, "mouth": 1.0, "work": 0.45}

# the three used hall floors (new ids – the clean ones keep theirs) and the used painted lines
USED = {"floor_epoxy": "floor_worn", "floor_epoxy_green": "floor_worn_green", "floor_concrete": "floor_worn_concrete",
        "line_yellow": "line_yellow_worn"}
CLEAN = {v: k for k, v in USED.items()}
FLOOR_CHOICES = ("USED", "CLEAN")


@dataclass(frozen=True)
class Hall:
    """What the wear follows: the hall's half sizes, the machine's area (half sizes) and the door in the end wall
    at -x (its middle along y, its width)."""
    hx: float
    hy: float
    kx: float
    ky: float
    door_y: float = 2.0
    door_w: float = 6.0


def smooth(v: float, e0: float, e1: float) -> float:
    """0 below e0, 1 above e1, a smooth step between (e0 < e1)."""
    if e1 <= e0:
        return 1.0 if v >= e1 else 0.0
    t = min(1.0, max(0.0, (v - e0) / (e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


def _lane(d: float) -> float:
    return 1.0 - smooth(abs(d), EDGE[0] * LANE, EDGE[1] * LANE)


def parts(x: float, y: float, hall: Hall) -> dict:
    """The traffic of each kind at (x, y): ring (the way round the machine's area), lanes (the two lanes along the
    hall), door (from the door to that way), mouth (the door itself), work (round the machine)."""
    ax, ay = abs(x) - (hall.kx + LANE), abs(y) - (hall.ky + LANE)
    d_ring = math.hypot(max(ax, 0.0), max(ay, 0.0)) + min(max(ax, ay), 0.0)
    inside_hall = 1.0 if abs(x) <= hall.hx and abs(y) <= hall.hy else 0.0
    return {
        "ring": _lane(d_ring) * AMOUNTS["ring"],
        "lanes": _lane(ay) * AMOUNTS["lanes"],
        "door": (1.0 - smooth(abs(y - hall.door_y), 0.25 * hall.door_w, 0.6 * hall.door_w))
        * smooth(-x, hall.kx, hall.kx + LANE) * AMOUNTS["door"],
        "mouth": (1.0 - smooth(math.hypot(x + hall.hx, y - hall.door_y), 0.3 * hall.door_w, 1.2 * hall.door_w))
        * AMOUNTS["mouth"] * inside_hall,
        "work": (1.0 - smooth(max(abs(x) - hall.kx, abs(y) - hall.ky), -1.2, 0.2)) * AMOUNTS["work"],
    }


def traffic(x: float, y: float, hall: Hall | None = None, angle: float = 0.0, pitch: float = PITCH) -> float:
    """How much goes over the floor at (x, y): 0 = nothing, 1 = everything. With a ``hall`` the lanes follow it;
    without one there is a lane every ``pitch`` metres, running at ``angle`` (radians from x)."""
    if hall is not None:
        return max(parts(x, y, hall).values())
    across = -x * math.sin(angle) + y * math.cos(angle)
    d = (across / pitch - math.floor(across / pitch) - 0.5) * pitch
    return _lane(d) * AMOUNTS["lanes"]


def stains(x: float, y: float, hall: Hall | None = None) -> float:
    """How likely a stain is at (x, y), 0 … 1: most where machines and benches stand (along the long walls) and round
    the machine, little in the open floor. Without a hall: the same everywhere."""
    if hall is None:
        return 0.3
    wall = 1.0 - smooth(hall.hy - abs(y), 2.0, 5.0)
    work = 1.0 - smooth(max(abs(x) - hall.kx, abs(y) - hall.ky), -0.5, 1.0)
    return max(0.12, 0.85 * wall, 0.6 * work)


def hall_of(lay) -> Hall | None:
    """The hall of a layout (``core/surroundings.Layout``), or None when it is no hall."""
    if getattr(lay, "hall", None) is None:
        return None
    hx, hy, hh = lay.hall
    kx, ky, _ = lay.keepout
    return Hall(float(hx), float(hy), float(kx), float(ky), 2.0, float(min(6.0, hy)))


# ----------------------------------------------------------------------------------------------------------------------
# task 0621e: the wear map of a maker workshop (``core/workshop.py``) – where ITS doors and rooms put the traffic
# ----------------------------------------------------------------------------------------------------------------------
#
# A hall of the one-click backgrounds has one door and one machine area: ``traffic`` above is a formula. A workshop of
# the maker has any number of rooms and doors, so its floor reads a small map instead – four numbers per cell of
# ``MAP_CELL`` metres, made again from the settings at every build (derived data, never saved as a setting):
#
# - traffic: lanes from every door a truck or a person comes through (none from a window), straight into the room,
#   the most just inside the door, and an aisle along each room's long side that joins them (0 … 1, as ``traffic``);
#   a walkway painted on the floor is a people lane too (task 0624a);
# - dust: along every wall of every room (a room inside a room too), less where the traffic goes;
# - spill: where a stain is likely – near the walls between the doors and round the columns, never in a lane;
# - across: metres from the middle of the nearest truck lane (``ACROSS``: 0.5 = on it; 1 = no truck lane here) – the
#   tyre marks run along it.
#
# ``blender/floor_looks.py`` reads it as a picture (``map_nodes``) and breaks its soft edges up with the floor's noise.

MAP_CELL = 0.25                     # metres a cell
MAP_MARGIN = 1.0                    # metres round the walls' corners
ACROSS = 2.5                        # the across channel holds -ACROSS … +ACROSS metres
DOOR_TRAFFIC = {"roller": 1.0, "sectional": 1.0, "gate": 1.0, "double": 0.55, "door": 0.3}   # none for a window
TRUCKS = 0.5                        # doors at least this busy bring trucks (tyre marks): roller, sectional, gate, double
AISLE = 0.7                         # an aisle along a room's long side (the halls' long lanes: AMOUNTS["lanes"])
PERSON_LANE = 0.6                   # half the width of a lane from a personnel door (m)
WALKWAY = 0.55                      # task 0624a: the traffic along a painted walkway (people, no trucks)
DUST_REACH = 0.45                   # metres from a wall where the dust has fallen to 1/e
KEEP_CLEAR = 1.0                    # task 0725: no truck drives closer than this to the machine's footprint (m) …
KEEP_RAMP = 1.0                     # … and its lane fades out over this much more


@dataclass
class WearMap:
    """``px``: (h, w, 4) float32 – traffic, dust, spill, across (each 0 … 1); row 0 = the cells at ``y0``. The cell
    (i, j) has its middle at (x0 + (j + 0.5) cell, y0 + (i + 0.5) cell)."""
    px: "object"
    x0: float
    y0: float
    cell: float

    @property
    def size(self) -> tuple:
        h, w = self.px.shape[:2]
        return (w * self.cell, h * self.cell)

    def at(self, x: float, y: float) -> tuple:
        """The four numbers at (x, y), read between the cells' middles as a picture is (linear, the edge kept)."""
        import numpy as np
        h, w = self.px.shape[:2]
        fx = min(max((x - self.x0) / self.cell - 0.5, 0.0), w - 1.0)
        fy = min(max((y - self.y0) / self.cell - 0.5, 0.0), h - 1.0)
        j0, i0 = int(fx), int(fy)
        j1, i1 = min(j0 + 1, w - 1), min(i0 + 1, h - 1)
        tx, ty = fx - j0, fy - i0
        p = self.px
        v = (p[i0, j0] * (1 - tx) + p[i0, j1] * tx) * (1 - ty) + (p[i1, j0] * (1 - tx) + p[i1, j1] * tx) * ty
        return tuple(float(c) for c in np.asarray(v))

    def across_m(self, x: float, y: float) -> float:
        """Metres from the middle of the nearest truck lane at (x, y) (±ACROSS where there is none)."""
        return (self.at(x, y)[3] - 0.5) * 2.0 * ACROSS


def _lane_profile(d, half: float):
    """1 in the middle of a lane of half width ``half`` … 0 at its edge – the halls' lane edge (``EDGE``)."""
    import numpy as np
    a = np.abs(d)
    e0, e1 = EDGE[0] * half, EDGE[1] * half
    t = np.clip((a - e0) / (e1 - e0), 0.0, 1.0)
    return 1.0 - t * t * (3.0 - 2.0 * t)


def _segment(gx, gy, ax, ay, bx, by):
    """(distance from the segment a–b, 0 … 1 along it, the signed distance across its line: left = plus)."""
    import numpy as np
    dx, dy = bx - ax, by - ay
    L2 = max(dx * dx + dy * dy, 1e-12)
    t = np.clip(((gx - ax) * dx + (gy - ay) * dy) / L2, 0.0, 1.0)
    d = np.hypot(gx - (ax + t * dx), gy - (ay + t * dy))
    side = ((gx - ax) * -dy + (gy - ay) * dx) / math.sqrt(L2)
    return d, t, side


def _inside(poly, gx, gy):
    """True where the points (arrays) lie inside the polygon (even-odd rule)."""
    import numpy as np
    out = np.zeros(np.shape(gx), bool)
    for i in range(len(poly)):
        (x1, y1), (x2, y2) = poly[i - 1], poly[i]
        if y1 == y2:
            continue
        cross = ((y1 > gy) != (y2 > gy)) & (gx < x1 + (gy - y1) * (x2 - x1) / (y2 - y1))
        out ^= cross
    return out


def _walkways(ws) -> list:
    """[(points, closed, half its width)] of the workshop's walkway markings (``core/workshop_marks``)."""
    from . import workshop_marks as MK
    return [(list(m.points), m.closed, m.width / 2.0) for m in MK._read(ws) if m.kind == "walkway"]


def _poly_distance(poly, gx, gy):
    """Metres from the polygon's outline at the points (arrays); 0 inside it."""
    import numpy as np
    d = np.full(np.shape(gx), 1e9)
    for i in range(len(poly)):
        di, _t, _s = _segment(gx, gy, *poly[i - 1], *poly[i])
        d = np.minimum(d, di)
    return np.where(_inside(poly, gx, gy), 0.0, d)


def clear_of(machines, gx, gy):
    """Task 0725 (0666 B 0621e-2): 1 where a truck may drive … 0 on the machines' footprints (``machines`` = their
    outlines, (x, y) points) and within ``KEEP_CLEAR`` of them, a soft edge of ``KEEP_RAMP`` between."""
    import numpy as np
    free = np.ones(np.shape(gx))
    for poly in machines or ():
        if len(poly) < 3:
            continue
        d = _poly_distance(poly, gx, gy)
        t = np.clip((d - KEEP_CLEAR) / KEEP_RAMP, 0.0, 1.0)
        free = np.minimum(free, t * t * (3.0 - 2.0 * t))
    return free


def _aisle_clear(machines, ax, ay, bx, by, half) -> bool:
    """True when an aisle a–b of half width ``half`` passes every machine with ``KEEP_CLEAR`` to spare."""
    import numpy as np
    n = max(2, int(math.hypot(bx - ax, by - ay) / 0.25) + 1)
    t = np.linspace(0.0, 1.0, n)
    px, py = ax + (bx - ax) * t, ay + (by - ay) * t
    for poly in machines:
        if len(poly) >= 3 and float(_poly_distance(poly, px, py).min()) < half + KEEP_CLEAR:
            return False
    return True


MANY = 8                            # task 0820c: from this many buildings on each room's stains are its own …
GRID = 16.0                         # … and the map's corner lies on a grid (m), so a building that moves shifts no other's
DUST_FAR = 5.5                      # metres: no dust worth a number (1/255) beyond this from a wall
STAIN_FAR = 4.0                     # … and no stain beyond this from its middle


def map_box(ws, margin: float = MAP_MARGIN, many: bool = False) -> tuple | None:
    """(x0, y0, x1, y1) a workshop's wear map covers, None without corners."""
    if not ws.nodes:
        return None
    xs = [p[0] for p in ws.nodes.values()]
    ys = [p[1] for p in ws.nodes.values()]
    box = (min(xs) - margin, min(ys) - margin, max(xs) + margin, max(ys) + margin)
    if many:
        box = (math.floor(box[0] / GRID) * GRID, math.floor(box[1] / GRID) * GRID,
               math.ceil(box[2] / GRID) * GRID, math.ceil(box[3] / GRID) * GRID)
    return box


def wear_map(ws, cell: float = MAP_CELL, seed: int = 1, margin: float = MAP_MARGIN, machines=(), box=None, region=None,
             many: bool = False) -> WearMap | None:
    """The wear map of a workshop (``core/workshop.Workshop``), or None when it has no corners. The same workshop and
    seed give the same map, cell for cell. ``machines`` (task 0725): the outlines of what stands on the floor (the
    machine's footprint, (x, y) points) – a truck lane keeps clear of them: a room's aisle moves beside the machine
    where the room has space for it, and ends before it where not; a lane from a door fades out before it. None or
    empty: the map as before 0725, cell for cell.

    Task 0820c: every lane, wall and stain is worked out where it reaches only (a site of 20 halls took 11 s at every
    change). ``many`` (a site of ``MANY`` buildings or more): each room's stains come from its own id. ``box``: what the
    whole map covers (``map_box``), ``region`` = (i0, i1, j0, j1): only these rows and columns of it are worked out – ``ws``
    then needs the rooms near them only."""
    import numpy as np
    from . import workshop as WS
    box = box or map_box(ws, margin, many)
    if box is None:
        return None
    x0, y0 = box[:2]
    w = max(1, int(math.ceil((box[2] - x0) / cell)))
    h = max(1, int(math.ceil((box[3] - y0) / cell)))
    i0, i1, j0, j1 = region or (0, h, 0, w)
    w, h = j1 - j0, i1 - i0
    cx_ = x0 + (np.arange(j0, j1) + 0.5) * cell
    cy_ = y0 + (np.arange(i0, i1) + 0.5) * cell
    gx, gy = np.meshgrid(cx_, cy_)

    def window(a, b, c, d) -> tuple:
        """The cells whose middles lie in the box a … c, b … d."""
        return (slice(int(np.searchsorted(cy_, b - 1e-9)), int(np.searchsorted(cy_, d + 1e-9))),
                slice(int(np.searchsorted(cx_, a - 1e-9)), int(np.searchsorted(cx_, c + 1e-9))))

    def empty(at) -> bool:
        return at[0].start >= at[0].stop or at[1].start >= at[1].stop
    traffic = np.zeros((h, w), np.float64)
    machines = [list(p) for p in (machines or ()) if len(p) >= 3]
    best = np.zeros((h, w), np.float64)            # the truck lane that wins a cell: its traffic …
    across = np.full((h, w), ACROSS, np.float64)   # … and the cell's place across it
    free = {}

    def lane(at, value, side, trucks):
        if trucks and machines:
            key = (at[0].start, at[0].stop, at[1].start, at[1].stop)
            if key not in free:
                free[key] = clear_of(machines, gx[at], gy[at])
            value = value * free[key]
        traffic[at] = np.maximum(traffic[at], value)
        if trucks:
            b, a = best[at], across[at]
            win = (value > b) & (value > 0.05)
            b[win] = value[win]
            a[win] = side[win]

    try:
        topo = WS._Topo(ws)
        shapes = [sh for sh in topo.shapes if len(sh.poly) >= 3]
    except Exception:                               # settings that cannot be built: no wear (the checks say why)
        return None
    own = {}                                       # each room's own floor: inside it, not inside a room in it
    for sh in shapes:
        at = window(*sh.box)
        if empty(at):
            continue
        m = _inside(sh.poly, gx[at], gy[at])
        for other in shapes:
            if other.inside is not None and other.inside.r.id == sh.r.id and other is not sh:
                m &= ~_inside(other.poly, gx[at], gy[at])
        own[id(sh)] = (at, m)

    def in_own(sh, x, y) -> bool:
        """The floor's cell at (x, y) is the room's own (the cell of the whole map, also outside ``region``)."""
        a, b, c, d = sh.box
        if not (a - cell <= x <= c + cell and b - cell <= y <= d + cell):
            return False
        cxx = x0 + (min(max(int((x - x0) / cell), 0), whole[1] - 1) + 0.5) * cell
        cyy = y0 + (min(max(int((y - y0) / cell), 0), whole[0] - 1) + 0.5) * cell
        px, py = np.array([cxx]), np.array([cyy])
        return bool(_inside(sh.poly, px, py)[0]) and not any(
            _inside(o.poly, px, py)[0] for o in shapes if o.inside is not None and o.inside.r.id == sh.r.id and o is not sh)
    whole = (max(1, int(math.ceil((box[3] - y0) / cell))), max(1, int(math.ceil((box[2] - x0) / cell))))
    busy = set()                                    # the rooms a truck door opens into
    # lanes from the doors, into every room the door opens to
    for op in ws.openings:
        k = DOOR_TRAFFIC.get(op.kind) if isinstance(op.kind, str) else None
        if not k:
            continue
        try:
            s = WS.opening_spec(topo.ws, op.id, topo, op)
        except Exception:
            continue
        cx, cy = s["centre"]
        nx, ny = s["inner"]
        trucks = k >= TRUCKS
        beside = topo.rooms_at(op.wall)
        for sign in (1.0, -1.0):                    # a door between two rooms: a lane on both sides
            px, py = cx + sign * nx * 0.5, cy + sign * ny * 0.5
            room = next((sh for sh in beside + shapes if in_own(sh, px, py)), None)
            if room is None:
                continue
            if trucks:
                busy.add(id(room))
            if id(room) not in own:
                continue
            at, mine = own[id(room)]
            X, Y = gx[at], gy[at]
            length = 12.0 * k + 3.0
            ax, ay = cx + sign * nx * 0.05, cy + sign * ny * 0.05
            bx, by = cx + sign * nx * length, cy + sign * ny * length
            d, t, side = _segment(X, Y, ax, ay, bx, by)
            half = max(min(0.5 * s["width"], LANE), 0.6) if trucks else PERSON_LANE
            half = half * (1.0 + 0.5 * t)                                       # spreads as it goes in
            value = _lane_profile(d, half) * k * (1.0 - 0.45 * t)               # the most just inside the door
            # the door itself (its mouth): worn the most, as wide as the door
            mouth = np.exp(-((X - cx) ** 2 + (Y - cy) ** 2) / max(0.5 * s["width"], 0.6) ** 2) * k
            behind = ((X - cx) * sign * nx + (Y - cy) * sign * ny) > -0.05
            lane(at, np.maximum(value, mouth * behind) * mine, side, trucks)
    # an aisle along the long side of each room a truck comes into, through its middle (the halls' long lanes)
    for sh in shapes:
        if id(sh) not in busy or id(sh) not in own:
            continue
        at, mine = own[id(sh)]
        ux, uy = sh.frame.ux, sh.frame.uy
        pts = np.asarray(sh.poly, float)
        a_ = pts @ np.array([ux, uy])
        c_ = pts @ np.array([-uy, ux])
        long_ = np.ptp(a_)
        short = np.ptp(c_)
        if short > long_:                          # the aisle runs along the longer side
            ux, uy = -uy, ux
            a_, c_ = c_ * -1.0, a_
            long_, short = short, long_
        if long_ < 4.0 or short < 3.0:
            continue
        mid_c = 0.5 * (c_.min() + c_.max())
        s0, s1 = a_.min() + 1.5, a_.max() - 1.5
        half = min(LANE, 0.2 * short)
        if machines:                               # task 0725: beside the machine where the room has the space
            lo, hi = c_.min() + half + 0.5, c_.max() - half - 0.5
            for off in sorted(np.arange(lo - mid_c, hi - mid_c + 1e-9, 0.25), key=abs):
                c = mid_c + off
                if _aisle_clear(machines, s0 * ux - c * uy, s0 * uy + c * ux, s1 * ux - c * uy, s1 * uy + c * ux, half):
                    mid_c = c
                    break
        ax, ay = s0 * ux - mid_c * uy, s0 * uy + mid_c * ux
        bx, by = s1 * ux - mid_c * uy, s1 * uy + mid_c * ux
        d, _t, side = _segment(gx[at], gy[at], ax, ay, bx, by)
        lane(at, _lane_profile(d, half) * AISLE * mine, side, True)
    # task 0624a: a walkway painted on the floor (``workshop_marks``) is a people lane – worn along its middle, inside
    # the rooms only
    walks = _walkways(ws)
    if walks:
        floor = np.zeros((h, w), bool)
        for at, mine in own.values():
            floor[at] |= mine
        for pts, closed, half in walks:
            segs = list(zip(pts, pts[1:] + pts[:1])) if closed else list(zip(pts[:-1], pts[1:]))
            for (ax, ay), (bx, by) in segs:
                r = half * EDGE[1] + cell
                at = window(min(ax, bx) - r, min(ay, by) - r, max(ax, bx) + r, max(ay, by) + r)
                if empty(at):
                    continue
                d, _t, side = _segment(gx[at], gy[at], ax, ay, bx, by)
                lane(at, _lane_profile(d, half) * WALKWAY * floor[at], side, False)
    # dust along every wall of every room
    near = np.full((h, w), 1e9)
    for o in (sh.poly for sh in shapes):
        for i in range(len(o)):
            (ax, ay), (bx, by) = o[i - 1], o[i]
            at = window(min(ax, bx) - DUST_FAR, min(ay, by) - DUST_FAR, max(ax, bx) + DUST_FAR, max(ay, by) + DUST_FAR)
            if empty(at):
                continue
            d, _t, _s = _segment(gx[at], gy[at], ax, ay, bx, by)
            near[at] = np.minimum(near[at], d)
    dust = np.exp(-near / DUST_REACH) * (1.0 - 0.8 * np.clip(traffic, 0, 1))
    # spills: clusters near the walls and round the columns, never in a lane's middle
    spill = np.zeros((h, w))
    rng = np.random.default_rng(int(seed))
    spots = []

    def stains(rng) -> None:
        for p in spots:
            r = rng.uniform(0.3, 1.1)
            k = rng.uniform(0.5, 1.0)
            at = window(p[0] - STAIN_FAR, p[1] - STAIN_FAR, p[0] + STAIN_FAR, p[1] + STAIN_FAR)
            if not empty(at):
                spill[at] = np.maximum(spill[at], np.exp(-((gx[at] - p[0]) ** 2 + (gy[at] - p[1]) ** 2) / r ** 2) * k)
        spots.clear()
    for sh in shapes:
        if many:
            rng = np.random.default_rng([int(seed), zlib.crc32(str(sh.r.id).encode())])
        o = np.asarray(sh.poly, float)
        centre = o.mean(axis=0)
        per = sum(math.dist(o[i - 1], o[i]) for i in range(len(o)))
        for _ in range(int(per / 9.0)):
            i = int(rng.integers(len(o)))
            p = o[i - 1] + rng.random() * (o[i] - o[i - 1])
            inward = (centre - p) / max(float(np.linalg.norm(centre - p)), 1e-9)
            spots.append(p + inward * rng.uniform(0.8, 3.0))
        for (x, y, _hgt) in WS._column_points(topo, sh) + WS._corner_columns(topo, sh):
            if rng.random() < 0.4:
                spots.append(np.array((x, y)) + rng.normal(0.0, 0.8, 2))
        if many:
            stains(rng)
    stains(rng)
    spill *= 1.0 - np.clip(traffic, 0, 1)
    px = np.stack([np.clip(traffic, 0, 1), np.clip(dust, 0, 1), np.clip(spill, 0, 1),
                   np.clip(across / (2.0 * ACROSS) + 0.5, 0, 1)], axis=-1).astype(np.float32)
    return WearMap(px, float(x0 + j0 * cell), float(y0 + i0 * cell), float(cell))
