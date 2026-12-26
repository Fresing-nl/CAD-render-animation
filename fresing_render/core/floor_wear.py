"""Where a workshop floor is used (task 0637) – plain numbers, no Blender.

A used floor is worn where people and trucks go: along the lanes, round the machine's area, from the door to the
machine and most of all in the door itself. ``traffic`` gives that as a number 0 … 1 at a point of the floor;
``blender/floor_looks.py`` writes the same formula as shader nodes (a test compares the two), so the paint is worn
through, the tyre marks run and the lines are scuffed where this function says.

Metres, in the floor's own coordinates: the machine at the origin, the hall's long side along x.
"""

from __future__ import annotations

import math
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


def wear_map(ws, cell: float = MAP_CELL, seed: int = 1, margin: float = MAP_MARGIN, machines=()) -> WearMap | None:
    """The wear map of a workshop (``core/workshop.Workshop``), or None when it has no corners. The same workshop and
    seed give the same map, cell for cell. ``machines`` (task 0725): the outlines of what stands on the floor (the
    machine's footprint, (x, y) points) – a truck lane keeps clear of them: a room's aisle moves beside the machine
    where the room has space for it, and ends before it where not; a lane from a door fades out before it. None or
    empty: the map as before 0725, cell for cell."""
    import numpy as np
    from . import workshop as WS
    if not ws.nodes:
        return None
    xs = [p[0] for p in ws.nodes.values()]
    ys = [p[1] for p in ws.nodes.values()]
    x0, y0 = min(xs) - margin, min(ys) - margin
    w = max(1, int(math.ceil((max(xs) + margin - x0) / cell)))
    h = max(1, int(math.ceil((max(ys) + margin - y0) / cell)))
    gx, gy = np.meshgrid(x0 + (np.arange(w) + 0.5) * cell, y0 + (np.arange(h) + 0.5) * cell)
    rng = np.random.default_rng(int(seed))
    traffic = np.zeros((h, w), np.float64)
    machines = [list(p) for p in (machines or ()) if len(p) >= 3]
    free = clear_of(machines, gx, gy) if machines else None
    best = np.zeros((h, w), np.float64)            # the truck lane that wins a cell: its traffic …
    across = np.full((h, w), ACROSS, np.float64)   # … and the cell's place across it

    def lane(value, side, trucks):
        nonlocal traffic
        if trucks and free is not None:
            value = value * free
        traffic = np.maximum(traffic, value)
        if trucks:
            win = (value > best) & (value > 0.05)
            best[win] = value[win]
            across[win] = side[win]

    try:
        rooms = WS.layout(ws)
        topo = WS._Topo(ws)
    except Exception:                               # settings that cannot be built: no wear (the checks say why)
        return None
    rooms = [r for r in rooms if len(r.outline) >= 3]
    own = {}                                       # each room's own floor: inside it, not inside a room in it
    for info in rooms:
        m = _inside(info.outline, gx, gy)
        for other in rooms:
            if other.inside == info.room.id and other is not info:
                m &= ~_inside(other.outline, gx, gy)
        own[id(info)] = m

    def room_at(x, y):
        hit = [r for r in rooms if own[id(r)][min(max(int((y - y0) / cell), 0), h - 1),
                                              min(max(int((x - x0) / cell), 0), w - 1)]]
        return hit[0] if hit else None
    busy = set()                                    # the rooms a truck door opens into
    # lanes from the doors, into every room the door opens to
    for op in ws.openings:
        k = DOOR_TRAFFIC.get(op.kind)
        if not k:
            continue
        try:
            s = WS.opening_spec(ws, op.id, topo)
        except Exception:
            continue
        cx, cy = s["centre"]
        nx, ny = s["inner"]
        trucks = k >= TRUCKS
        for sign in (1.0, -1.0):                    # a door between two rooms: a lane on both sides
            room = room_at(cx + sign * nx * 0.5, cy + sign * ny * 0.5)
            if room is None:
                continue
            length = 12.0 * k + 3.0
            ax, ay = cx + sign * nx * 0.05, cy + sign * ny * 0.05
            bx, by = cx + sign * nx * length, cy + sign * ny * length
            d, t, side = _segment(gx, gy, ax, ay, bx, by)
            half = max(min(0.5 * s["width"], LANE), 0.6) if trucks else PERSON_LANE
            half = half * (1.0 + 0.5 * t)                                       # spreads as it goes in
            value = _lane_profile(d, half) * k * (1.0 - 0.45 * t)               # the most just inside the door
            # the door itself (its mouth): worn the most, as wide as the door
            mouth = np.exp(-((gx - cx) ** 2 + (gy - cy) ** 2) / max(0.5 * s["width"], 0.6) ** 2) * k
            behind = ((gx - cx) * sign * nx + (gy - cy) * sign * ny) > -0.05
            lane(np.maximum(value, mouth * behind) * own[id(room)], side, trucks)
            if trucks:
                busy.add(id(room))
    # an aisle along the long side of each room a truck comes into, through its middle (the halls' long lanes)
    for info in rooms:
        if id(info) not in busy:
            continue
        ux, uy = info.ridge
        pts = np.asarray(info.outline, float)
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
        d, _t, side = _segment(gx, gy, ax, ay, bx, by)
        lane(_lane_profile(d, half) * AISLE * own[id(info)], side, True)
    # task 0624a: a walkway painted on the floor (``workshop_marks``) is a people lane – worn along its middle, inside
    # the rooms only
    walks = _walkways(ws)
    if walks:
        floor = np.zeros((h, w), bool)
        for info in rooms:
            floor |= own[id(info)]
        for pts, closed, half in walks:
            segs = list(zip(pts, pts[1:] + pts[:1])) if closed else list(zip(pts[:-1], pts[1:]))
            for (ax, ay), (bx, by) in segs:
                d, _t, side = _segment(gx, gy, ax, ay, bx, by)
                lane(_lane_profile(d, half) * WALKWAY * floor, side, False)
    # dust along every wall of every room
    near = np.full((h, w), 1e9)
    for o in (r.outline for r in rooms):
        for i in range(len(o)):
            d, _t, _s = _segment(gx, gy, *o[i - 1], *o[i])
            near = np.minimum(near, d)
    dust = np.exp(-near / DUST_REACH) * (1.0 - 0.8 * np.clip(traffic, 0, 1))
    # spills: clusters near the walls and round the columns, never in a lane's middle
    spill = np.zeros((h, w))
    spots = []
    for info in rooms:
        o = np.asarray(info.outline, float)
        centre = o.mean(axis=0)
        per = sum(math.dist(o[i - 1], o[i]) for i in range(len(o)))
        for _ in range(int(per / 9.0)):
            i = int(rng.integers(len(o)))
            p = o[i - 1] + rng.random() * (o[i] - o[i - 1])
            inward = (centre - p) / max(float(np.linalg.norm(centre - p)), 1e-9)
            spots.append(p + inward * rng.uniform(0.8, 3.0))
        for (x, y, _hgt) in WS.column_points(ws, info.room.id):
            if rng.random() < 0.4:
                spots.append(np.array((x, y)) + rng.normal(0.0, 0.8, 2))
    for p in spots:
        r = rng.uniform(0.3, 1.1)
        spill = np.maximum(spill, np.exp(-((gx - p[0]) ** 2 + (gy - p[1]) ** 2) / r ** 2) * rng.uniform(0.5, 1.0))
    spill *= 1.0 - np.clip(traffic, 0, 1)
    px = np.stack([np.clip(traffic, 0, 1), np.clip(dust, 0, 1), np.clip(spill, 0, 1),
                   np.clip(across / (2.0 * ACROSS) + 0.5, 0, 1)], axis=-1).astype(np.float32)
    return WearMap(px, float(x0), float(y0), float(cell))
