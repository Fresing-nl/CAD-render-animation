"""A yard, a quay or a field laid out for work (task 0860h, round 2). Pure Python and numpy, no Blender.

``area_gen`` sets the bones: halls, fence, gate, and the **loop** a lorry drives – in at the gate, once round the machine's place, out again, with a
second lane where it stands. ``fill`` puts everything else on the plan:

    p["goods"]     [{"good", "seed", "x", "y", "z", "turn", "look"}]            things of ``core/yard_goods``
    p["marks"]     [["poly", look, points] | ["strip", look, points, width] | ["blot", look, x, y, long, wide, turn]]    on the ground
    p["vehicles"]  [{"what", "x", "y", "turn", "seed"}]                          ids of ``VEHICLES``, x and y the vehicle's own point
    p["people"]    [{"pose", "outfit", "look", "x", "y", "turn"}]
    p["ways"]      [[[x, y] …] …]                                                the ways of a lorry's front axle

Free ground is kept in a raster of half metres (``Ground``): what a lorry and its trailer sweep, the doors' ways and the machine's place are taken first,
then come **zones** – a store with aisles, a corner for waste, fuel, the smokers – each where it fits best, then single things along the walls.
No thing is taken twice in the same pose while there is another (``Shelf``).

``busy`` (0 … 100) only changes what is in use – vehicles, people –, never the place itself: its dice are its own.
"""
from __future__ import annotations

import math

import numpy as np

from . import workshop_gen as G
from . import yard_goods as Y

r3 = G.r3
CELL = 0.5
BEND = 12.0                      # m: the radius of the front axle's way
LANE = 4.2                       # m from the loop's middle to the lane beside it
TRACTOR = (1.6, -5.45, 1.28)     # front, rear from the front axle, half the width
PIN, BASE = -3.2, 3.8            # the kingpin from the front axle; the tractor's wheelbase
TRAILER = (1.7, -12.0, 1.28)     # front, rear from the kingpin
TRAIL = 7.7                      # kingpin to the trailer's axles
LORRY = (1.6, -15.25, 1.28)      # both, standing straight

USES = {"yard": (("steel", "Steel"), ("cable", "Cable and pipe"), ("containers", "Containers"), ("building", "Building material"), ("repair", "Repair yard")),
        "quay": (("heavy", "Heavy lift"), ("containers", "Containers"), ("bulk", "Bulk goods")),
        "field": (("site", "Building site"), ("laydown", "Lay-down area"), ("farm", "Farm"))}

POOLS = {
    "steel": "beams_i beams_u tubes_square plates plate_rack rebar mesh_mats grating girder coil pipes offcuts roof_sheets frame pipes_big trestles crate_long tarp_long",
    "cable": "reel_l reel_m reel_s reel_flat duct_coil pipes_plastic pipes_big pipes_concrete manhole spools_pallet crate_long pipes tarp_long reel_m reel_l",
    "containers": "wrapped crate crate_long cartons drums ibc tarp_heap mesh_box pallets_high cartons_half counterweights skid tarp_long wrapped crate cartons crates_two crate_flat "
                  "crate_open drums_loose big_bag spools_pallet motor valve gearbox coil duct_coil insulation plywood tyres",
    "building": "bricks blocks bags timber plywood kerbs pavers insulation roof_sheets scaffold scaffold_deck props_steel formwork big_bag manhole pipes_plastic rebar mesh_mats roof_sheets tarp_heap fence_stack",
    "repair": "frame gearbox bucket wheels motor cylinder skid tyres valve counterweights tyres_heap girder drums_loose crate_open generator tarp_heap trestles mesh_box",
    "heavy": "vessel transformer girder counterweights crate_long frame skid pipes_big tarp_long timber_mats plates reel_l crate tarp_heap",
    "bulk": "big_bag bags log_stack timber coil wrapped tarp_heap road_plates pallets_high coil plates",
    "site": "rebar mesh_mats formwork scaffold scaffold_deck props_steel timber plywood blocks bricks bags pipes_plastic pipes_concrete manhole kerbs road_plates timber_mats trench_box insulation fence_stack mixer",
    "laydown": "pipes_big beams_i reel_l reel_m girder crate_long pipes_concrete timber_mats plates duct_coil tarp_long frame pipes_plastic skid vessel crate",
    "farm": "bales_stack bale_round bales_wrapped logs wood_pile hurdles harrow trough water_tank bale_square bags ibc timber tyres pallets_high big_bag",
}
WALL = {
    "yard": "ladder_leaning pallets_leaning gas_cage cabinet extinguisher bins_small bike hose_coil bench barrow drums_loose cartons_half mesh_box welder tool_chest step_ladder pallets_fallen ibc drum ladder spools_pallet wrapped charger",
    "quay": "rope_coil gas_cage cabinet extinguisher bins_small hose_coil drums_loose pallets_leaning wrapped ladder_leaning tool_chest mesh_box spare_fenders pallets_high welder ibc crate",
    "field": "ladder_leaning pallets_leaning barrow wood_pile drum bins_small hose_coil trestles step_ladder tool_chest bike tyres mixer pallets_fallen ibc",
}
EDGE = {"yard": "pallets_high tarp_heap skip tyres wood_scrap drums_loose pallets_fallen crate jersey fence_stack scrap paper_bales weeds weeds weeds hydrant heap_gravel",
        "quay": "pallets_high tarp_heap spare_fenders rope_coil jersey crate skip barrier_plastic weeds weeds spreader grab",
        "field": "weeds weeds weeds pallets_fallen logs heap_soil heap_gravel tyres drum wood_scrap barrow heap_rubble bales_wrapped"}

# what -> (front, rear, half the width): ``blender/maker_area_use`` has the kinds; a test holds the sizes to the vehicles
VEHICLES = {"lorry_tank": (1.63, -13.13, 1.28), "lorry_flat": LORRY, "lorry_curtain": LORRY, "lorry_box": LORRY, "forklift": (1.7, -2.35, .65), "telehandler": (3.5, -3.9, 1.2), "digger": (3.5, -4.7, 1.5),
            "loader": (3.25, -4.5, 1.3), "scissor": (.3, -1.73, .42), "bus": (2.76, -9.46, 1.28),
            "van": (1.03, -4.97, 1.03), "truck": (1.63, -4.76, 1.26)}


# ------------------------------------------------------------------------------------------------------------- the lorry's way

def rounded(corners, bend: float = BEND, step: float = 1.0) -> np.ndarray:
    """Points of a way with every corner of it driven as a bend of ``bend`` m."""
    P = [np.asarray(p, float) for p in corners]
    out = [P[0]]
    for a, b, c in zip(P[:-2], P[1:-1], P[2:]):
        u, v = (b - a) / math.dist(a, b), (c - b) / math.dist(b, c)
        turn = math.atan2(u[0] * v[1] - u[1] * v[0], u @ v)
        if abs(turn) < 1e-6:
            out.append(b)
            continue
        q = bend * math.tan(abs(turn) / 2)
        s, side = b - u * q, math.copysign(1.0, turn)
        m = s + side * bend * np.array([-u[1], u[0]])
        a0 = math.atan2(s[1] - m[1], s[0] - m[0])
        n = max(3, int(abs(turn) * bend / step))
        out += [m + bend * np.array([math.cos(a0 + turn * k / n), math.sin(a0 + turn * k / n)]) for k in range(n + 1)]
    out.append(P[-1])
    Q = np.array(out)
    d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(Q, axis=0).T))])
    keep = np.concatenate([[True], np.diff(d) > 1e-6])
    Q, d = Q[keep], d[keep]
    s = np.linspace(0, d[-1], max(2, int(d[-1] / step)) + 1)
    return np.stack([np.interp(s, d, Q[:, 0]), np.interp(s, d, Q[:, 1])], 1)


def bodies(way: np.ndarray) -> list:
    """(tractor's outline, trailer's outline) at every point of a way of the front axle: wheels that follow, no slip."""
    way = np.asarray(way, float)
    u = (way[1] - way[0]) / math.dist(way[0], way[1])
    rear, tail = way[0] - u * BASE, way[0] + u * PIN - u * TRAIL
    out = []
    for f in way:
        d = f - rear
        d /= math.hypot(*d)
        rear = f - d * BASE
        pin = f + d * PIN
        e = pin - tail
        e /= math.hypot(*e)
        tail = pin - e * TRAIL
        out.append((_body(f, d, TRACTOR), _body(pin, e, TRAILER)))
    return out


def _body(p, d, size) -> np.ndarray:
    (a, b, w), (x, y), (u, v) = size, p, d
    ax, ay, bx, by, nx, ny = x + u * a, y + v * a, x + u * b, y + v * b, -v * w, u * w
    return np.array([(bx - nx, by - ny), (ax - nx, ay - ny), (ax + nx, ay + ny), (bx + nx, by + ny)])


def outline(what: str, x: float, y: float, turn: float) -> np.ndarray:
    a = math.radians(turn)
    return _body(np.array([x, y]), np.array([math.cos(a), math.sin(a)]), VEHICLES[what])


def quad(x, y, L, B, turn=0.0) -> np.ndarray:
    a = math.radians(turn)
    d = np.array([math.cos(a), math.sin(a)])
    return _body(np.array([x, y], float), d, (L / 2, -L / 2, B / 2))


# ------------------------------------------------------------------------------------------------------------- free ground

class Ground:
    """Half-metre cells: free or taken."""

    def __init__(self, polygon):
        P = np.asarray(polygon, float)
        self.x0, self.y0 = np.floor(P.min(0) - 1)
        nx, ny = np.ceil((P.max(0) + 1 - (self.x0, self.y0)) / CELL).astype(int)
        self.X = self.x0 + (np.arange(nx) + .5) * CELL
        self.Y = self.y0 + (np.arange(ny) + .5) * CELL
        self.free = self._in(P, -0.6, slice(0, ny), slice(0, nx))
        self.road = np.zeros_like(self.free)
        self._sat = None

    def _in(self, P, more, sy, sx):
        """Which cells lie in a convex outline made ``more`` m bigger."""
        x, y = self.X[sx], self.Y[sy][:, None]
        Q = P.tolist()
        if sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(Q, Q[1:] + Q[:1])) < 0:
            Q.reverse()
        ok = None
        for (ax, ay), (bx, by) in zip(Q, Q[1:] + Q[:1]):
            u, v = bx - ax, by - ay
            L = math.sqrt(u * u + v * v)
            if L > 1e-9:
                q = x * (v / L) - y * (u / L) <= more + (ax * v - ay * u) / L
                ok = q if ok is None else np.logical_and(ok, q, out=ok)
        return ok

    def _win(self, P, more):
        X, Y_ = P.T.tolist()
        i0, i1 = int((min(X) - more - self.x0) / CELL), int((max(X) + more - self.x0) / CELL) + 1
        j0, j1 = int((min(Y_) - more - self.y0) / CELL), int((max(Y_) + more - self.y0) / CELL) + 1
        return slice(max(j0, 0), max(j1, 0)), slice(max(i0, 0), max(i1, 0))

    def take(self, P, more: float = 0.0, road: bool = False):
        P = np.asarray(P, float)
        sy, sx = self._win(P, more + CELL)
        q = self._in(P, more, sy, sx)
        self.free[sy, sx] &= ~q
        self.road[sy, sx] = self.road[sy, sx] | q if road else self.road[sy, sx] & ~q       # (nor does anybody drive where a thing stands)
        self._sat = None

    def ok(self, P, more: float = 0.0, what=None) -> bool:
        """Is all of a convex outline free (its corners inside the raster)?"""
        P = np.asarray(P, float)
        if (P.min(0) - more < (self.x0, self.y0)).any() or P[:, 0].max() + more > self.X[-1] or P[:, 1].max() + more > self.Y[-1]:
            return False
        sy, sx = self._win(P, more + CELL)
        q = self._in(P, more + .3, sy, sx)
        return bool(((self.free if what is None else what)[sy, sx] | ~q).all())

    def best(self, L: float, B: float, like, r: G.Rng, jig: float = 3.0):
        """The middle of the free upright rectangle L x B that ``like(x, y)`` (rows of middles -> cost) wants most, or None."""
        n, m = int(math.ceil(L / CELL)), int(math.ceil(B / CELL))
        H, V = self.free.shape
        if n >= V or m >= H:
            return None
        if self._sat is None:
            self._sat = np.pad((~self.free).astype(np.int32).cumsum(0).cumsum(1), ((1, 0), (1, 0)))
        s = self._sat
        bad = s[m:, n:] - s[:-m, n:] - s[m:, :-n] + s[:-m, :-n]
        j, i = np.nonzero(bad == 0)
        if not len(i):
            return None
        x, y = self.x0 + (i + n / 2) * CELL, self.y0 + (j + m / 2) * CELL
        # the more of its edge lies on something, the better: no lost strips between
        s2 = 2
        a, b = np.clip(i - s2, 0, None), np.clip(j - s2, 0, None)
        c, d = np.clip(i + n + s2, None, V), np.clip(j + m + s2, None, H)
        round_ = (s[d, c] - s[b, c] - s[d, a] + s[b, a]) / (2 * s2 * (n + m) + 4 * s2 * s2)
        cost = like(x, y) - 9.0 * round_ + jig * np.array([r.u() for _ in range(17)])[(i * 7 + j * 3) % 17]
        k = int(np.argmin(np.round(cost, 6)))
        return float(x[k]), float(y[k])


# ------------------------------------------------------------------------------------------------------------- what is taken

class Shelf:
    """Hands out things so that none comes twice in the same pose while there is another one left."""

    def __init__(self, r: G.Rng):
        self.r, self.used, self.worn = r, {}, {}

    def take(self, pool, fits=lambda g: True):
        """(good's id, seed, half turned round, paint) – or None when nothing of ``pool`` fits."""
        rows = [i for i in pool if fits(Y.GOODS[i])]
        if not rows:
            return None
        share = {i: self.used.get(i, 0) / (max(pool.count(i), 1) * Y.GOODS[i].seeds) for i in rows}   # one with many shapes comes more often
        least = min(share.values())
        rows = [i for i in rows if share[i] <= least + 1e-9]
        return self.one(self.r.pick(rows))

    def one(self, i: str):
        n = self.used.get(i, 0)
        self.used[i] = n + 1
        seeds = Y.GOODS[i].seeds
        start = self.worn.setdefault(i, (self.r.below(seeds), self.r.below(len(PAINTS)), self.r.below(2)))
        # A ferry queue can hold sixty cars. Rotate the palette after each set of body shapes.
        offset = n * 3 + (n // seeds if i == "car" else 0)
        look = PAINTS[(start[1] + offset) % len(PAINTS)]
        return i, (start[0] + n) % seeds, bool((n // seeds + start[2]) % 2), look


PAINTS = ("blue", "red", "green", "grey", "orange", "white", "yellow", "teal", "brown")


class Zone:
    """A rectangle with its own middle and direction: x along it, its open side at -y."""

    def __init__(self, site, x, y, q, L, B):
        self.site, self.x, self.y, self.q, self.L, self.B = site, x, y, q, L, B
        self.c, self.s = ((1, 0), (0, 1), (-1, 0), (0, -1))[q % 4]

    def at(self, x, y):
        return self.x + self.c * x - self.s * y, self.y + self.s * x + self.c * y

    def put(self, i, x, y, turn=0.0, z=0.0, seed=0, look="", block=True):
        a, b = self.at(x, y)
        self.site.put(i, a, b, turn + 90 * self.q, z, seed, look, block)

    def poly(self, look, pts):
        self.site.poly(look, [self.at(*p) for p in pts])

    def box(self, look, x0, y0, x1, y1):
        self.poly(look, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)])

    def line(self, look, pts, w=.1):
        self.site.strip(look, [self.at(*p) for p in pts], w)

    def blot(self, look, x, y, a, b, turn=0.0):
        self.site.blot(look, *self.at(x, y), a, b, turn + 90 * self.q)

    def word(self, text, x, y, h, look="white", turn=0.0):
        t = math.radians(turn)
        for g in letters(text):
            self.poly(look, [(x + h * (a * math.cos(t) - b * math.sin(t)), y + h * (a * math.sin(t) + b * math.cos(t))) for a, b in g])

    def corners(self, look="yellow", arm=1.2, w=.1, gap=.12):
        """The four corners of a place painted on the ground."""
        a, b = self.L / 2 - gap, self.B / 2 - gap
        for sx in (-1, 1):
            for sy in (-1, 1):
                self.line(look, [(sx * (a - arm), sy * b), (sx * a, sy * b)], w)
                self.line(look, [(sx * a, sy * (b - w / 2)), (sx * a, sy * (b - arm))], w)


_SEG = {"a": ((0, 1), (.5, 1)), "b": ((.5, 1), (.5, .5)), "c": ((.5, .5), (.5, 0)), "d": ((0, 0), (.5, 0)), "e": ((0, .5), (0, 0)), "f": ((0, 1), (0, .5)), "g": ((0, .5), (.5, .5))}
_LETTER = {**{str(k): v for k, v in enumerate(("abcdef", "bc", "abged", "abgcd", "fgbc", "afgcd", "afgedc", "abc", "abcdefg", "abcdfg"))}, "A": "abcefg", "B": "abcdefg", "C": "adef",
           "E": "adefg", "F": "aefg", "H": "bcefg", "L": "def", "P": "abefg", "S": "afgcd", "O": "abcdef", "U": "bcdef", "T": "a|", "-": "g"}


def letters(text: str, thick: float = .13) -> list:
    """Letters as if sprayed through a stencil, one high, their middle at x = 0: polygons."""
    out, x, t = [], 0.0, thick / 2
    for ch in text:
        for k in _LETTER.get(ch, ""):
            (ax, ay), (bx, by) = ((.25, 1), (.25, 0)) if k == "|" else _SEG[k]
            if ax == bx:
                y0, y1 = min(ay, by) + t * .7, max(ay, by) - t * .7
                out.append([(x + ax - t, y0), (x + ax + t, y0), (x + ax + t, y1), (x + ax - t, y1)])
            else:
                out.append([(x + ax + t * .9, ay - t), (x + bx - t * .9, ay - t), (x + bx - t * .9, ay + t), (x + ax + t * .9, ay + t)])
        x += .78
    m = (x - .28) / 2
    return [[(a - m, b) for a, b in g] for g in out]


# ------------------------------------------------------------------------------------------------------------- the site

class Site:
    loose = False                  # gravel all over: nobody paints lines on it

    def __init__(self, p: dict, polygon, number: int, name: str):
        self.p = p
        for k in ("goods", "marks", "vehicles", "people"):
            p.setdefault(k, [])
        self.g = Ground(polygon)
        self.r = G.Rng(number, name + " work")
        self.shelf = Shelf(G.Rng(number, name + " shelf"))
        self.ways, self.far = [], None

    # -- what goes into the plan
    def put(self, i, x, y, turn=0.0, z=0.0, seed=0, look="", block=True):
        self.p["goods"].append({"good": i, "seed": int(seed), "x": r3(x), "y": r3(y), "z": r3(z), "turn": r3(turn % 360), "look": look})
        if block:
            L, B, _h = Y.GOODS[i].size
            self.g.take(quad(x, y, L, B, turn), .2)

    def try_put(self, i, x, y, turn=0.0, seed=0, look="", more=.15) -> bool:
        L, B, _h = Y.GOODS[i].size
        if not self.g.ok(quad(x, y, L, B, turn), more):
            return False
        self.put(i, x, y, turn, 0.0, seed, look)
        return True

    def poly(self, look, pts):
        self.p["marks"].append(["poly", look, [[r3(a), r3(b)] for a, b in pts]])

    def strip(self, look, pts, w):
        self.p["marks"].append(["strip", look, [[r3(a), r3(b)] for a, b in pts], r3(w)])

    def blot(self, look, x, y, a, b, turn=0.0):
        self.p["marks"].append(["blot", look, r3(x), r3(y), r3(a), r3(b), r3(turn % 360)])

    # -- the lorry's loop
    def drive(self, way, more=.45):
        """What a lorry sweeps on this way is taken, as road."""
        for a, b in bodies(way)[::2]:
            self.g.take(a, more, True)
            self.g.take(b, more, True)
        self.ways.append(way)

    def way_near(self, x, y):
        """(distance, nearest point, direction there) of the lorry's ways."""
        best = None
        for w in self.ways:
            d = np.hypot(w[:, 0] - x, w[:, 1] - y)
            k = int(np.argmin(d))
            if best is None or d[k] < best[0]:
                a, b = w[max(k - 1, 0)], w[min(k + 1, len(w) - 1)]
                best = (float(d[k]), w[k], (b - a) / max(math.hypot(*(b - a)), 1e-9))
        return best

    def zone(self, L, B, like=None, turns=(0, 1), gap=.4, jig=3.0):
        """The best free place for L x B, its open side to the lorry's way; None: no room."""
        got = []
        for q in turns:
            a, b = (L, B) if q % 2 == 0 else (B, L)
            m = self.g.best(a + 2 * gap, b + 2 * gap, like or self.by_way, self.r, jig)
            if m is not None:
                got.append((m, q))
        if not got:
            return None
        (x, y), q = got[0] if len(got) == 1 else got[self.r.below(2)]
        _d, n, _u = self.way_near(x, y)
        toward = n - (x, y)
        z = Zone(self, x, y, q, L, B)
        if toward @ np.array(z.at(0, -1)) - toward @ np.array((x, y)) < 0:
            z = Zone(self, x, y, q + 2, L, B)
        self.g.take(quad(x, y, L, B, 90 * q), gap * .5)
        return z

    def by_way(self, x, y):
        """Near the way of the lorries: stores."""
        if self.far is None:                                # worked out once over the raster
            W = np.concatenate([w[::4] for w in self.ways])
            X, Y_ = self.g.X[::4], self.g.Y[::4]
            self.far = np.sqrt((X[None, :, None] - W[None, None, :, 0]) ** 2 + (Y_[:, None, None] - W[None, None, :, 1]) ** 2).min(2)
        i = np.clip(((x - self.g.x0) / (4 * CELL)).astype(int), 0, self.far.shape[1] - 1)
        j = np.clip(((y - self.g.y0) / (4 * CELL)).astype(int), 0, self.far.shape[0] - 1)
        return self.far[j, i] * .35

    def near(self, px, py, k=.4):
        return lambda x, y: k * np.hypot(x - px, y - py)

    def off(self, px, py, k=.3):
        return lambda x, y: -k * np.hypot(x - px, y - py)


# ------------------------------------------------------------------------------------------------------------- the zones

def rows(z: Zone, pool, thin: float = .12, first: float = .35):
    """Goods in rows across a zone, their long side along it: two rows back to back, then an aisle a forklift turns in."""
    r, y, n = z.site.r, z.B / 2 - first, 0
    while True:
        room = y + z.B / 2 - .2
        if room < .7:
            break
        x, deep = -z.L / 2 + .35 + r.between(0, .5), 0.0
        line = []
        while True:
            left = z.L / 2 - .3 - x
            got = z.site.shelf.take(pool, lambda g: min(g.size[:2]) <= room - .15 and (g.size[0] if g.size[0] >= g.size[1] else g.size[1]) <= left)
            if got is None:
                break
            i, seed, round_, look = got
            L, B, h = Y.GOODS[i].size
            t = 0.0
            if B > L:
                L, B, t = B, L, 90.0
            elif L < 1.6 and r.chance(.3) and L <= room - .15 and B <= left:
                L, B, t = B, L, 90.0
            if B > room - .1:
                break
            x += L / 2
            if r.chance(thin):
                x += L / 2 + .3
                continue
            line.append((i, seed, t + (180 if round_ else 0), look, x, L, B, h))
            deep = max(deep, B)
            x += L / 2 + r.between(.35, .9)
        if not line:
            break
        for i, seed, t, look, x, L, B, h in line:
            j = r.between(-1.6, 1.6)
            yy = y - B / 2 - r.between(0, min(.15, deep - B + .02))
            z.put(i, x, yy, t + j, 0.0, seed, look, False)
            top = Y.GOODS[i].stack
            for k in range(1, top):
                if not r.chance(.45):
                    break
                z.put(i, x + r.between(-.03, .03), yy + r.between(-.02, .02), t + j + r.between(-.8, .8), k * Y.tall(i, seed), seed, look, False)
        n += 1
        y -= deep + (r.between(.5, .9) if n % 2 else r.between(2.7, 3.4))
    return n


def store(z: Zone, pool, name: str, base: str = ""):
    if base:
        z.box(base, -z.L / 2, -z.B / 2, z.L / 2, z.B / 2)
    rows(z, pool)
    r = z.site.r
    if base not in ("gravel", "soil") and (base or not z.site.loose):
        z.corners("yellow" if r.chance(.6) else "white")
        z.word(name, -z.L / 2 + 1.3, -z.B / 2 + .3, .8, "yellow" if r.chance(.5) else "white")
    _dirt(z, 2)


def _dirt(z: Zone, n: int):
    r = z.site.r
    for _ in range(n):
        s = r.between(.8, 2.6)
        z.blot(r.pick(("oil", "damp", "rusty", "damp")), r.between(-.4, .4) * z.L, r.between(-.4, .4) * z.B, s, s * r.between(.5, 1), r.between(0, 180))


def boxes(z: Zone, most: int):
    """Containers side by side or in a row, two and three high, one open as a store."""
    r, n, x = z.site.r, 0, -z.L / 2 + .3
    y = z.B / 2 - 1.45
    pool = ["c20", "c40", "c20", "reefer", "tank20", "c20", "c40"]
    lanes = max(1, int((z.B - .2) / 2.75))
    for lane in range(lanes):
        x, yy = -z.L / 2 + .3 + r.between(0, 1.2), y - lane * 2.75
        while n < most:
            left = z.L / 2 - .2 - x
            got = z.site.shelf.take(pool, lambda g: g.size[0] <= left)
            if got is None:
                break
            i, seed, round_, look = got
            L = Y.GOODS[i].size[0]
            j = r.between(-.7, .7)
            z.put(i, x + L / 2, yy, j + 180 * round_, 0, seed, look, False)
            n += 1
            for k in range(1, 3 if i in ("c20", "c40") else 1):
                if n >= most or not r.chance(.42 if k == 1 else .3):
                    break
                _i, _s, rr, look = z.site.shelf.one(i)
                z.put(i, x + L / 2 + r.between(-.05, .05), yy + r.between(-.04, .04), j + r.between(-.3, .3) + 180 * rr, k * 2.595, 0, look, False)
                n += 1
            x += L + r.between(.4, 1.3)
    for k in range(0 if z.site.loose else int(z.L / 6.5)):
        z.line("white", [(-z.L / 2 + k * 6.5, -z.B / 2 + .1), (-z.L / 2 + k * 6.5, z.B / 2 - .1)], .1)
    return n


def waste(z: Zone):
    r, s = z.site.r, z.site.shelf
    z.box("asphalt_new" if r.chance(.5) else "concrete_old", -z.L / 2, -z.B / 2, z.L / 2, z.B / 2)
    x = -z.L / 2 + .3
    for i in ("skip", r.pick(("rolloff", "skip_lid")), r.pick(("bins", "paper_bales")), r.pick(("scrap", "wood_scrap", "tyres_heap")), "pallets_fallen", "bins_small"):
        L, B, _h = Y.GOODS[i].size
        turn = 0.0
        if L > 3 and z.B > L + .3 and r.chance(.55):
            L, B, turn = B, L, 90.0
        if x + L > z.L / 2 or B > z.B - .1:
            continue
        g, seed, round_, look = s.one(i)
        z.put(g, x + L / 2, z.B / 2 - .15 - B / 2, turn + 180 * round_ + r.between(-3, 3), 0, seed, look, False)
        x += L + r.between(.3, .7)
    _dirt(z, 4)


def fuel(z: Zone):
    r, s = z.site.r, z.site.shelf
    z.box("concrete_new", -z.L / 2, -z.B / 2, z.L / 2, z.B / 2)
    z.line("yellow", [(-z.L / 2 + .15, -z.B / 2 + .15), (z.L / 2 - .15, -z.B / 2 + .15), (z.L / 2 - .15, z.B / 2 - .15), (-z.L / 2 + .15, z.B / 2 - .15), (-z.L / 2 + .15, -z.B / 2 + .15)], .12)
    g, seed, _t, look = s.one("tank_diesel")
    z.put(g, -z.L / 2 + 2.0, z.B / 2 - 1.2, 180.0, 0, seed, look, False)
    if z.L > 6.4:
        g, seed, _t, look = s.one(r.pick(("ibc", "drums", "tank_standing") if z.L > 6.9 else ("ibc", "drums")))
        z.put(g, z.L / 2 - 1.4, z.B / 2 - 1.4, r.between(-3, 3), 0, seed, look, False)
    for x in (-z.L / 2 + .5, -z.L / 2 + 3.75):
        z.put("post", x, z.B / 2 - 2.45, 0, block=False)
    z.put("extinguisher", -z.L / 2 + 4.05, z.B / 2 - .4, 0, block=False)
    for _ in range(4):
        z.blot("oil", r.between(-.3, .3) * z.L, r.between(-.45, .1) * z.B, r.between(.5, 1.7), r.between(.5, 1.3), r.between(0, 180))


def staff(z: Zone):
    """Bicycles, where one smokes, a bench."""
    r, s = z.site.r, z.site.shelf
    z.box("pavers", -z.L / 2, -z.B / 2, z.L / 2, z.B / 2)
    x = -z.L / 2 + .15
    for i in ("bikes", "shelter", "picnic", "board", "bins_small"):
        L, B, _h = Y.GOODS[i].size
        if x + L > z.L / 2 - .05:
            continue
        g, seed, _t, look = s.one(i)
        z.put(g, x + L / 2, z.B / 2 - .1 - B / 2, r.between(-2, 2) if i == "picnic" else 0.0, 0, seed, look, False)
        x += L + .35


def charging(z: Zone):
    n = int(z.L / 2.7)
    z.box("asphalt_new", -z.L / 2, -z.B / 2, z.L / 2, z.B / 2)
    a = -n * 2.7 / 2
    for k in range(n + 1):
        z.line("white", [(a + k * 2.7, z.B / 2 - .9), (a + k * 2.7, -z.B / 2 + .1)], .1)
    for k in range(n):
        g, seed, _t, look = z.site.shelf.one("charger")
        z.put(g, a + (k + .5) * 2.7, z.B / 2 - .4, 0, 0, seed, look, False)
        z.word("E", a + (k + .5) * 2.7, -z.B / 2 + .6, 1.1, "green")


def bays(z: Zone):
    """Loose goods between walls of blocks."""
    r, n = z.site.r, int((z.L - .1) / 5.1)
    for k in range(n):
        g, seed, _t, look = z.site.shelf.take(["bay_sand", "bay_gravel", "bay_empty"])
        z.put(g, -z.L / 2 + .1 + 2.55 + k * 5.12, z.B / 2 - 2.6, 0, 0, seed, look, False)
        z.blot("sandy" if "sand" in g else "damp", -z.L / 2 + 2.65 + k * 5.12, -z.B / 2 + .4, 3.6, 1.8, r.between(-8, 8))


def heaps(z: Zone, pool):
    x, r = -z.L / 2 + .2, z.site.r
    for _ in range(6):
        got = z.site.shelf.take(pool, lambda g: g.size[0] <= z.L / 2 - x and g.size[1] <= z.B)
        if got is None:
            break
        i, seed, round_, look = got
        L, B, _h = Y.GOODS[i].size
        z.put(i, x + L / 2, z.B / 2 - B / 2 - .05, 180 * round_ + r.between(-2, 2), 0, seed, look, False)
        z.blot("sandy", x + L / 2, z.B / 2 - B / 2, L * 1.15, B * 1.2, 0)
        x += L + .5


def crane_store(z: Zone, pool, name: str):
    """A gantry crane on two rails, the goods under it."""
    r = z.site.r
    for s in (-1, 1):
        z.line("concrete_new", [(-z.L / 2, s * 7), (z.L / 2, s * 7)], .5)
        z.line("rail", [(-z.L / 2 + .3, s * 7), (z.L / 2 - .3, s * 7)], .09)
    g, seed, _t, look = z.site.shelf.one("gantry")
    at = r.between(-.3, .3) * z.L
    z.put(g, at, 0, 0, 0, seed, look, False)
    inner = Zone(z.site, *z.at(0, 0), z.q, z.L - .6, 12.6)
    rows(inner, [i for i in pool if Y.GOODS[i].size[2] < 2.4])
    if not z.site.loose:
        z.word(name, -z.L / 2 + 1.6, -z.B / 2 + 1.6, 1.0, "yellow")


def offices(z: Zone):
    """Site offices beside each other, a toilet, the plan."""
    x, s, r = -z.L / 2 + .1, z.site.shelf, z.site.r
    for i in ("cabin_double", "cabin", "wc", "board", "store_open", "bins_small"):
        L, B, _h = Y.GOODS[i].size
        if x + L > z.L / 2 or B > z.B:
            continue
        g, seed, _t, look = s.one(i)
        z.put(g, x + L / 2, z.B / 2 - .1 - B / 2, r.between(-1, 1), 0, seed, look, False)
        x += L + r.between(.4, .9)


# ------------------------------------------------------------------------------------------------------------- ground and paint

def ground(site: Site, base: str, spot, loops, polygon):
    """Never one slab: the way of the lorries in another surface, repairs, sealed cracks, stains, weeds at the edge."""
    r, g = site.r, site.g
    if base == "gravel":
        for w in loops:
            for s in (-1.0, 1.0):
                site.strip("rut", _beside(w, s), .55)
        for _ in range(14):
            w = r.pick(loops)
            x, y = w[r.below(len(w))]
            s = r.between(1.0, 3.6)
            site.blot(r.pick(("puddle", "mud", "mud")), x + r.between(-3, 3), y + r.between(-3, 3), s, s * r.between(.4, .8), r.between(0, 180))
    else:
        other = {"concrete": ("asphalt_old", "asphalt_new", "concrete_old"), "asphalt": ("concrete_old", "concrete_new", "asphalt_new")}[base]
        lane = r.pick(other)
        for w in loops:
            site.strip(lane, w[::2] if len(w) % 2 else np.concatenate([w[::2], w[-1:]]), 7.4)
        lo, hi = np.min(polygon, 0), np.max(polygon, 0)
        for k in range(int((hi[0] - lo[0]) * (hi[1] - lo[1]) / (700 if site.p.get("rules", 1) >= 2 else 260))):               # repairs, their joint of bitumen round them
            L, B = r.pick((1.2, 2.0, 3.5, 6.0, 9.0)), r.pick((.7, 1.2, 2.4, 3.2))
            x, y, t = r.between(lo[0] + 2, hi[0] - 2), r.between(lo[1] + 2, hi[1] - 2), r.pick((0, 90))
            q = quad(x, y, L + .1, B + .1, t)
            if not _inside(polygon, q, 1.5):
                continue
            if "access" in site.p:
                joint = quad(x, y, L+.05, B+.05, t)
                site.strip("bitumen", [*joint, joint[0]], .05)
            else:
                site.poly("bitumen", q)
            site.poly("mend_" + r.pick(("asphalt", "asphalt", "concrete")), quad(x, y, L, B, t))
        for _ in range(int((hi[0] - lo[0]) / 9)):                                   # cracks somebody has sealed
            x, y, a = r.between(lo[0] + 4, hi[0] - 4), r.between(lo[1] + 4, hi[1] - 4), r.between(0, 6.28)
            pts = [(x, y)]
            for _k in range(r.pick((5, 8, 12))):
                a += r.between(-.55, .55)
                x, y = x + math.cos(a) * r.between(.5, 1.1), y + math.sin(a) * r.between(.5, 1.1)
                pts.append((x, y))
            if _inside(polygon, pts, 1.2):
                site.strip("bitumen", pts, .06)
        for w in loops:                                                             # where tyres roll, darkest in the bends
            for s in (-1.0, 1.0):
                site.strip("tyre", _beside(w, s * r.between(.9, 1.1)), .5)
        for _ in range(int((hi[0] - lo[0]) * (hi[1] - lo[1]) / 330)):
            x, y, s = r.between(lo[0] + 2, hi[0] - 2), r.between(lo[1] + 2, hi[1] - 2), r.between(1.0, 4.2)
            if _inside(polygon, [(x, y)], 2.5):
                site.blot(r.pick(("puddle", "damp", "damp", "oil", "damp", "rusty")), x, y, s, s * r.between(.35, .8), r.between(0, 180))
        for _ in range(3 + int((hi[0] - lo[0]) / 14)):
            w = r.pick(loops)
            x, y = w[r.below(len(w))] + np.array([r.pick((-4.4, 4.4)), r.between(-1, 1)])
            q = quad(x, y, .8, .8)
            if _inside(polygon, q, 1.0) and not _meets(spot, q, .3) and all(math.dist((x, y), (h["x"], h["y"])) > 6 for h in site.p["goods"] if h["good"] in ("gully", "cover")):
                site.put(r.pick(("gully", "gully", "cover")), x, y, r.pick((0, 90)), block=False)


def _beside(w, s):
    d = np.gradient(w, axis=0)
    d /= np.hypot(d[:, 0], d[:, 1])[:, None]
    q = w + np.stack([-d[:, 1], d[:, 0]], 1) * s
    return q[::2] if len(q) % 2 else np.concatenate([q[::2], q[-1:]])


def _inside(polygon, q, by) -> bool:
    P = np.asarray(polygon, float)
    Q = np.asarray(q, float)
    for a, b in zip(P, np.roll(P, -1, axis=0)):
        L = math.hypot(*(b - a))
        if ((Q[:, 0] - a[0]) * (b[1] - a[1]) / L - (Q[:, 1] - a[1]) * (b[0] - a[0]) / L > -by).any():
            return False
    return True


def _meets(p, q, off) -> bool:
    P, Q = np.asarray(p, float), np.asarray(q, float)
    return bool((P.min(0) - off < Q.max(0)).all() and (Q.min(0) - off < P.max(0)).all())


def hatched(site: Site, x0, y0, x1, y1, look="yellow", step=1.1, w=.14):
    """A field nobody stands in: its frame and slanted lines."""
    site.strip(look, [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)], w)
    k = x0 - (y1 - y0) + step
    while k < x1 - .05:
        a, b = max(k, x0), min(k + (y1 - y0), x1)
        if b - a > .25:
            site.strip(look, [(a, y0 + (a - k)), (b, y0 + (b - k))], w)
        k += step


def crossing(site: Site, x, y, across: float, along_y: bool, wide: float = 3.0):
    """A crossing for walkers over a lane ``across`` m wide."""
    n = int(across / 1.0)
    for k in range(n):
        o = -across / 2 + (k + .5) * across / n
        site.poly("white", quad(x if along_y else x + o, y + o if along_y else y, wide if along_y else .5, .5 if along_y else wide))


def arrow(site: Site, x, y, turn, size=1.0):
    a = math.radians(turn)
    for g in ([(-1.7, -.09), (.6, -.09), (.6, .09), (-1.7, .09)], [(.5, -.42), (1.8, 0), (.5, .42)]):
        site.poly("white", [(x + size * (u * math.cos(a) - v * math.sin(a)), y + size * (u * math.sin(a) + v * math.cos(a))) for u, v in g])


# ------------------------------------------------------------------------------------------------------------- single things

def along_walls(site: Site, box, pool, n: int, sides=(0, 1, 2, 3)):
    """Things put down or leaning against a hall's walls, off its doors; their back is to the wall."""
    x0, y0 = np.min(box, 0)
    x1, y1 = np.max(box, 0)
    r, done = site.r, 0
    for _k in range(n * 3):
        if done >= n:
            break
        s = r.pick(sides)
        got = site.shelf.take(pool, lambda g: g.size[0] < 4.5)
        i, seed, _round, look = got
        L, B, _h = Y.GOODS[i].size
        a, off = r.between(.06, .94), B / 2 + (.06 if i in ("ladder_leaning", "pallets_leaning", "cabinet", "extinguisher") else r.between(.2, .5))
        x, y, t = ((x0 + a * (x1 - x0), y0 - off, 0.0), (x1 + off, y0 + a * (y1 - y0), 90.0), (x0 + a * (x1 - x0), y1 + off, 180.0), (x0 - off, y0 + a * (y1 - y0), 270.0))[s]
        t += 0.0 if B > 1.0 and L < .6 or i in ("cabinet", "extinguisher") else r.between(-6, 6)
        if site.try_put(i, x, y, t, seed, look, .1):
            done += 1


def along_edge(site: Site, polygon, pool, n: int, off=(1.0, 2.2)):
    P = [np.asarray(q, float) for q in polygon]
    if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(P, P[1:] + P[:1])) < 0:
        P = P[::-1]
    r, done = site.r, 0
    for _k in range(n * 4):
        if done >= n:
            break
        k = r.below(len(P))
        a, b = P[k], P[(k + 1) % len(P)]
        L0 = math.hypot(*(b - a))
        u = (b - a) / L0
        i, seed, round_, look = site.shelf.take(pool)
        L, B, _h = Y.GOODS[i].size
        d = B / 2 + (.75 if i == "weeds" else r.between(*off))
        q = a + u * r.between(.04, .96) * L0 + np.array([-u[1], u[0]]) * d
        t = math.degrees(math.atan2(u[1], u[0])) + 180 * round_ + r.between(-7, 7)
        if site.try_put(i, float(q[0]), float(q[1]), t, seed, look):
            done += 1


# ------------------------------------------------------------------------------------------------------------- in use

OUTFITS = ("WORKSHOP", "WORKSHOP", "OFFSHORE", "WORKSHOP", "OFFICE")


def in_use(p: dict, g: Ground, number: int, busy: int, kind: str, use: str, stands, loop, posts, doors, rule=None, fleet=()):
    """Vehicles that stand and wait, forklifts at the goods, people. ``stands`` = [(x, y, turn)] a lorry may stand at; ``posts`` = [(x, y, turn)]
    somebody would stand at (a crane, the smokers' shelter); ``doors`` = [(x, y, turn)] before a hall's doors."""
    r = G.Rng(number, kind + " busy")
    b = busy / 100.0
    took = []

    def meets(q, off):
        return any(_near(q, o) < off for o in took)

    def car(what, x, y, turn, road=False, off=.6):
        q = outline(what, x, y, turn)
        if meets(q, off) or not g.ok(q, .1, (g.free | g.road) if road else None):
            return False
        p["vehicles"].append({"what": what, "x": r3(x), "y": r3(y), "turn": r3(turn % 360), "seed": r.below(10000)})
        took.append(q)
        return True

    # every draw is made whatever the slider says, so that more only adds
    if rule:
        # A stock bay was reserved on the grid, so it cannot be used by passing traffic.
        for j, (what, x, y, t) in enumerate(fleet):
            if b > .02 + .7 * j / len(fleet):
                p["vehicles"].append({"what": what, "x": r3(x), "y": r3(y), "turn": t % 360, "seed": number + j})
                took.append(outline(what, x, y, t))
        for j, (x, y, t) in enumerate(stands):
            if b > (.12 if not j else .7):
                car(rule.traffic[0], x, y, t, True, .4)
        passing = rule.traffic[1:] or rule.traffic
        asks = [(passing[j % len(passing)], threshold) for j, threshold in enumerate((.08, .28, .45, .62, .8, .93))]
        if use in ("laid_up", "sports", "solar", "garden", "tanker", "passenger"):
            asks = [(passing[0], .8)]
    else:
        lorry = r.pick(("lorry_flat", "lorry_curtain", "lorry_flat")) if use not in ("containers",) else r.pick(("lorry_box", "lorry_curtain"))
        for k, (x, y, t) in enumerate(stands):
            if b > (.12, .7, .9)[min(k, 2)]:
                car(lorry if k % 2 == 0 else "lorry_curtain", x, y, t, True, .4)
        heavy = {"farm": "telehandler", "site": "digger", "laydown": "telehandler", "building": "loader", "bulk": "loader", "steel": "", "cable": "telehandler", "containers": "", "repair": "scissor", "heavy": "telehandler"}[use]
        asks = [("forklift", .08), (heavy or "forklift", .28), ("forklift", .45), ("forklift", .62), ("telehandler" if use in ("farm", "site", "laydown", "cable") else "forklift", .8), ("forklift", .93)]
    lanes = np.concatenate([w for w in loop])
    ways = np.concatenate([np.gradient(w, axis=0) for w in loop])
    for what, need in asks:
        spots = [(r.below(len(lanes)), r.between(-1, 1), r.between(-25, 25), r.chance(.3), r.chance(.5)) for _ in range(14)]
        if b < need:
            continue
        for k, s, j, side, back in spots:
            (x, y), u = lanes[k], ways[k]
            t = math.degrees(math.atan2(u[1], u[0]))
            o = s * 2.4 + math.copysign(1.0, s)
            a = math.radians(t)
            if car(what, x - math.sin(a) * o, y + math.cos(a) * o, t + (90 * (1 if s > 0 else -1) if side else 180 * back) + j, True):
                break
    # people: at the vehicles, where work is, on the way across
    free = g.free | g.road
    want = 0 if b <= .02 else 1 + int(round(b * 9))
    asks = [(*q, "post") for q in posts] + [(*q, "door") for q in doors]
    for v in p["vehicles"]:
        a = math.radians(v["turn"])
        fr, _re, w = VEHICLES[v["what"]]
        for u, s, t in ((fr - 1.2, -(w + .9), 90), (fr + 1.6, -.6, 180), (-5.0 if fr < 1.65 else -1.0, w + 1.1, -90)):
            asks.append((v["x"] + u * math.cos(a) - s * math.sin(a), v["y"] + u * math.sin(a) + s * math.cos(a), v["turn"] + t, "vehicle"))
    order = sorted(range(len(asks)), key=lambda k: (G.Rng(number, f"{kind} person {k}").u(), k))
    n, poses = 0, ["STANDING", "WALKING", "POINTING", "PANEL", "WALKING", "KNEELING", "STANDING", "WALKING", "OPERATOR", "POINTING"]
    first = r.below(len(poses))
    for k in order:
        if n >= want:
            break
        x, y, t, _what = asks[k]
        q = quad(x, y, .7, .7)
        if meets(q, .15) or not g.ok(q, .0, free):
            continue
        pose = poses[(first + n) % len(poses)]
        p["people"].append({"pose": pose, "outfit": OUTFITS[(first + n) % len(OUTFITS)], "look": (first + n) % 4, "x": r3(x), "y": r3(y), "turn": r3((t + r.between(-30, 30)) % 360)})
        took.append(q)
        n += 1


def _near(p, q) -> float:
    """How far two convex outlines are apart (below 0: they meet)."""
    best = -math.inf
    for one, two in ((p, q), (q, p)):
        one, two = np.asarray(one, float), np.asarray(two, float)
        if np.sum(one[:, 0] * np.roll(one[:, 1], -1) - np.roll(one[:, 0], -1) * one[:, 1]) < 0:
            one = one[::-1]
        e = np.roll(one, -1, axis=0) - one
        keep = np.abs(e).sum(1) > 1e-9
        one, e = one[keep], e[keep]
        n = np.stack([e[:, 1], -e[:, 0]], 1) / np.hypot(e[:, 0], e[:, 1])[:, None]
        best = max(best, float((np.einsum("ij,kj->ik", n, two) - np.einsum("ij,ij->i", n, one)[:, None]).min(1).max()))
    return best


# ------------------------------------------------------------------------------------------------------------- the whole place

for _d in (POOLS, WALL, EDGE):
    for _k in _d:
        _d[_k] = tuple(_d[_k].split())

# what a place has besides its halls, the most wanted first: (what, long, deep) per size
def _wants(kind: str, use: str, size: str, r: G.Rng) -> list:
    k = {"S": 0, "M": 1, "L": 2}[size]
    st = [(12, 7), (15, 8.5), (20, 11)][k]
    out = []
    if use == "containers":
        out += [("boxes", (13, 19.5, 26)[k], 5.7), ("boxes", (13, 19.5, 26)[k], (2.9, 5.7, 8.4)[k]), ("store", *st)]
    elif use in ("steel", "cable") and k:
        out += [("crane", (0, 18, 27)[k], 15.4), ("store", *st)]
    elif use in ("building", "site", "bulk"):
        out += [("bays", (10.4, 15.5, 20.7)[k], 6.2), ("store", *st)]
    else:
        out += [("store", *st)]
    if use == "bulk":
        out.insert(0, ("heaps", (15, 20, 30)[k], 9.2))
    if kind == "field" and use == "farm":
        out.append(("heaps", 15, 6.2))
    elif use == "site":
        out.insert(0, ("offices", (13.5, 16.5, 23)[k], 4.0))
    out.append(("waste", (8.6, 11, 15)[k], 4.6))
    if kind == "field":
        out += [("store", *st)] * 2 + [("heaps", 14, 5.8)] + [("store", st[0] * .8, st[1])] * (k + 1) + [("heaps", 10, 5.0), ("store", st[0] * .7, st[1] * .8), ("store", 9, 6)]
        return out
    if kind == "quay":
        out += [("store", st[0] * .8, st[1])] * (k + 1)
    out += [("staff", (8.0, 10.2, 12.8)[k], 2.6), ("fuel", (5.0, 7.2, 7.2)[k], 5.2), ("store", *st)]
    if k:
        out += [("charging", (0, 8.1, 13.5)[k], 5.4), ("boxes", 13, 2.9), ("store", st[0] * .8, st[1]), ("store", st[0] * .7, st[1] * .8), ("store", st[0] * .7, st[1] * .8)]
    if k == 0:
        out += [("store", 13, 7), ("boxes", 13, 2.9), ("store", 11, 7), ("store", 12, 6), ("store", 9, 5.5)]
    if k == 1:
        out += [("heaps", 10, 5.0), ("store", 14, 7), ("store", 12, 6), ("store", 10, 7)]
    if k == 2:
        out += [("store", 16, 8), ("offices", 14, 4.0), ("store", 12, 7), ("boxes", 13, 5.7), ("store", 14, 8), ("store", 12, 7)]
    return out


def lay_out(p: dict, site: Site, use: str, size: str, polygon, boxes_, doors, spot, base: str, asked_boxes, left) -> list:
    """Zones, things along walls and fence, the ground's paint. Returns where people stand: [(x, y, turn)]."""
    kind, r, g = p["kind"], site.r, site.g
    posts, n, letter = [], 0, 0
    most = asked_boxes if asked_boxes is not None else 99
    door = doors[0] if doors else (0, 0, 0)
    wants = _wants(kind, use, size, r)
    if asked_boxes and not any(w[0] == "boxes" for w in wants):
        wants.insert(1, ("boxes", 13, 5.7))
    if asked_boxes and asked_boxes > 6:
        wants = [w for w in wants if w[0] != "boxes"]
        wants[:0] = [("boxes", 13, 5.7)] * math.ceil(asked_boxes / 5)
    got_boxes = 0
    small = [w for w in wants if w[0] in ("staff", "waste", "fuel", "offices")]
    for what, L, B in [w for w in wants if w not in small[1:2]] + small[1:2]:
        if what == "boxes" and got_boxes >= most:
            continue
        like = {"staff": site.near(door[0], door[1], .5), "waste": site.off(0, 0, .25), "fuel": site.by_way, "offices": site.by_way}.get(what, site.by_way)
        for f in (1.0, .8, .62):
            if f < 1 and what in ("crane", "staff", "fuel", "bays", "heaps", "offices") and L * f < 9:
                break
            z = site.zone(L * f, B, like, (0, 1) if B < 14 else (0, 1), jig=5.0)
            if z is not None:
                break
        else:
            z = None
        if z is None:
            continue
        if what == "store":
            letter += 1
            base_ = r.pick(("", "gravel", "concrete_old", "")) if base != "gravel" else r.pick(("", "", "gravel_new"))
            store(z, POOLS[use], "ABCDEFGH"[letter - 1 if letter < 7 else 6].replace("D", "L").replace("G", "U") + str(r.pick((1, 2, 3, 4))), base_)
        elif what == "boxes":
            got_boxes += boxes(z, most - got_boxes)
        elif what == "crane":
            crane_store(z, POOLS[use], "A" + str(r.pick((1, 2, 5))))
        elif what == "waste":
            waste(z)
        elif what == "fuel":
            fuel(z)
        elif what == "staff":
            staff(z)
            posts.append((*z.at(-.5, -z.B / 2 - .8), 90 * z.q + 60))
        elif what == "charging":
            charging(z)
        elif what == "bays":
            bays(z)
        elif what == "heaps":
            heaps(z, {"bulk": ("heap_bulk", "hopper", "heap_bulk", "heap_gravel"), "farm": ("heap_soil", "bales_stack", "bales_wrapped", "heap_gravel", "bales_stack"),
                      "site": ("heap_soil", "heap_gravel", "heap_rubble", "heap_soil"),
                      "laydown": ("heap_gravel", "heap_soil", "logs", "heap_gravel")}.get(use, ("heap_gravel", "heap_soil", "heap_rubble")))
        elif what == "offices":
            offices(z)
        if what in ("store", "crane", "boxes", "fuel"):
            posts.append((*z.at(r.between(-.3, .3) * z.L, -z.B / 2 - 1.0), 90 * z.q + 90))
    if asked_boxes and got_boxes < asked_boxes:
        left.append(("containers", asked_boxes - got_boxes, asked_boxes))
    k = {"S": 1, "M": 2, "L": 3}[size]
    for q in boxes_:
        along_walls(site, q, WALL[kind], 5 + 3 * k)
    along_edge(site, polygon, EDGE[kind], 8 + 7 * k)
    ground(site, base, spot, site.ways, polygon)
    return posts
