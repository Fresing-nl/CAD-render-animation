"""The hull of a half-sunk platform (task 0890c): two pontoons deep under the water, tall columns on them, a deck box as high as a house on top.

``Semi`` = her lines on ``ship_forms.Pontoons``: columns flush with the box and flaring into it, the pair under the cranes stouter, pontoons with a ship's bow. What is drawn on them is what one
sees from a boat beside her: draught figures by the metre, ladders with landings, timber fenders, anchor wires that run down to their wheels, anchors on their racks; in the box's side the open
places where the winches stand, a gallery, louvres, doors; under the box its girders, pipes and lamps.
"""
import math
from dataclasses import dataclass, replace

import manifold3d as m3
import numpy as np

from .. import fit as F, plain as PL, ship_kit as K, steel_house as S
from ...vehicles.kit import part, rounded
from ..cabin import ccw
from ..hull import arrays
from ..model import Model
from ..ship_form import RHO, closed, painted
from ..ship_forms import Floats, Pontoons, weigh
from ..ship_frame import Field, Hull, Number, Option, form
from . import offshore_crane as O, semi_dress as D
from .heavy_gear import _laid, drum_winch
from .heavy_hull import _box2, _name, anchor, decal, thruster_sign, word
from .hulls import _free, _guards

E = np.array
G = "Hull"
INSET = .30                                                            # the columns' and pontoons' sides stand this much inside the box's: its edge throws a line of shade
FLARE = .42                                                            # how far a column widens under the box, as a share of the height between pontoon and box


@dataclass(frozen=True)
class Lines(Floats):
    """``run`` = how long a column is along the ship, ``stout`` = how much longer the pair at the stern is, under the cranes; ``wet`` = how high the paint for under water goes, from the bottom."""
    run: float = 20.0
    stout: float = 1.3
    shape: str = "square"
    ends: str = "ship"
    flare: str = "wide"
    wet: float = 24.0


class Semi(Pontoons):
    def __init__(self, n: Lines):
        super().__init__(n)
        k = n.columns // 2
        self.runs = tuple(n.run * (n.stout if i == 0 else 1.0) for i in range(k))
        b, c = n.box / 2 - .8, n.length / 2 - .50 * n.wide
        lo, hi = max(-b, -c), min(b, c)                                # the columns' ends stay under the box and on the straight part of the pontoons
        gap = (hi - lo - sum(self.runs)) / max(1, k - 1)
        self.xs = tuple(lo + sum(self.runs[:i]) + i * gap + self.runs[i] / 2 for i in range(k))
        self.air, self.yc = gap, n.beam / 2 - INSET - n.across / 2
        self.y0 = n.beam / 2 - INSET - n.wide / 2
        self.hangs_by = n.high                                         # what the thrusters' size is judged by
        self.why = (*(q for q in self.why if "columns" not in q[1]), *self._more())

    def _more(self):
        n = self.n
        if self.air < 5:
            yield (f"Between the columns {self.air:.1f} m are left; it needs 5 m" if self.air > 0 else "The columns stand into one another: they are too long for this deck box"), ("columns", "run", "stout", "box")
        if not n.high + 2 <= n.wet <= self.low:
            yield f"The paint for under water ends {n.wet:.1f} m above the bottom; on the columns it is {n.high + 2:.1f} to {self.low:.1f} m", ("wet", "high", "thick")

    def wide_at(self, h):
        """How much a column is wider to each end at ``h`` m above the bottom: it flares into the box."""
        n = self.n
        t = self._tall()
        return 0.0 if n.flare == "none" or h < self.low - t else .30 * self._most() * ((h - self.low + t) / t) ** 2

    def _tall(self):
        return min(7.5, FLARE * (self.low - self.n.high))

    def _most(self):
        return min(self.n.run, 1.1 * self.air)

    def side(self, x, z) -> float:
        h, n = z + self.draught, self.n
        if h > self.low - 1e-6:
            return self.beam / 2 if abs(x) < n.box / 2 else 0.0
        if h < n.high:
            return self.beam / 2 - INSET if abs(x) < n.length / 2 else 0.0
        return self.beam / 2 - INSET if any(abs(x - q) < r / 2 - .2 * n.across for q, r in zip(self.xs, self.runs)) else 0.0

    def spots(self, what, n) -> tuple:
        r = min(2.0, .068 * self.n.wide + .1)
        k = max(1, (n + 1) // 2)
        ends = self.n.length / 2 - .62 * self.n.wide
        xs = np.linspace(-1, 1, k) * ends if k > 1 else (-ends,)
        if k == 4:                                                     # two and two at the ends, side by side: room to turn
            xs = (-ends, -ends + .55 * self.n.wide, ends - .55 * self.n.wide, ends)
        return tuple((float(x), s * self.y0, -self.draught - 1.25 * r, r, -self.draught) for x in xs for s in (-1, 1))[:max(2, n)]

    def _pontoon(self, fine):
        G_, n = super()._pontoon(fine), self.n
        if n.ends == "ship":                                           # a stem that leans, long fine waterlines behind it; the stern stays blunt
            X, H_ = G_[..., 0], G_[..., 2]
            e = .5 * n.wide
            q = np.clip((X - (n.length / 2 - e)) / e, 0, 1)
            G_[..., 0] = np.where(q > 0, n.length / 2 - 2.0 * e + 2.0 * e * q, X)
            G_[..., 0] -= .55 * e * q * (1 - np.clip(H_ / n.high, 0, 1)) ** 1.6
            c = G_[..., 0] > n.length / 2 - 2.0 * e
        return G_

    def columns(self, seg):
        """[(x, side, the solid)] of her columns, in heights above the bottom."""
        n, out = self.n, []
        t = self._tall()
        for x, run in zip(self.xs, self.runs):
            a, b = run / 2, n.across / 2
            if n.shape == "round":
                q = min(a, b)
                line = [(math.copysign(max(0, a - q), math.cos(u)) + q * math.cos(u), math.copysign(max(0, b - q), math.sin(u)) + q * math.sin(u)) for u in (np.arange(8 * seg) + .5) * math.pi / (4 * seg)]
            else:
                line = rounded([(-a, -b), (a, -b), (a, b), (-a, b)], .16 * min(run, n.across), seg)
            C = m3.CrossSection([ccw(line)]).extrude(self.low - n.high + 1.2).translate([0, 0, n.high - .6])
            if n.flare != "none":
                P = ccw(line)
                more = .30 * self._most()
                m = 3 if seg < 3 else 6
                layers = []
                for i in range(m + 1):
                    u = i / m
                    s = (a + more * u ** 2) / a
                    layers.append(np.column_stack([P[:, 0] * s, P[:, 1], np.full(len(P), self.low - t + (t + .6 * (i == m)) * u)]))
                C = m3.Manifold.batch_boolean([C, *[m3.Manifold.hull_points(np.concatenate(q).tolist()) for q in zip(layers, layers[1:])]], m3.OpType.Add)
            end = n.box / 2 - .05                                       # what flares out past the box's end is cut off flush with it
            C = C ^ m3.Manifold.cube([2 * end, 4 * b, 2 * n.depth]).translate([-end - x, -2 * b, 0])
            out += [(x, s, C) for s in (-1, 1)]
        return out

    def braces(self):
        """[(from, to, radius)] of the tubes between the two sides, heights above the bottom."""
        n = self.n
        r = max(.6, .055 * n.across)
        z = n.high + 1.9 * r
        X = self.xs if n.braces in ("tubes", "slanting") else (self.xs[0], self.xs[-1]) if n.braces == "ends" else ()
        out = [((x + d, -self.yc, z), (x + d, self.yc, z), r) for x, run in zip(self.xs, self.runs) if x in X for d in ((-.24 * run, .24 * run) if n.stout > 1.05 and x == self.xs[0] else (0.0,))]
        if n.braces == "slanting":
            w = self.yc - n.across / 2 + .8
            out += [((x, s * w, n.high + 3.2 * r), (x, s * .24 * w, self.low + .4), .8 * r) for x in self.xs for s in (-1, 1)]
        return out

    def solid(self, fine):
        n, T = self.n, self.draught
        G_ = self._pontoon(fine)
        M = [closed(G_, 0, self.y0), closed(G_, 0, -self.y0)]
        M += [C.translate([x, s * self.yc, 0]) for x, s, C in self.columns(max(2, fine[0] // 8))]
        for a, b, r in self.braces():
            a, b = E(a, float), E(b, float)
            L = float(np.linalg.norm(b - a))
            M.append(m3.Manifold.cylinder(L, r, r, max(8, fine[0] // 2)).rotate([-math.degrees(math.acos((b - a)[2] / L)), 0, 0] if b[1] > a[1] else [math.degrees(math.acos((b - a)[2] / L)), 0, 0]).translate(a.tolist()))
        b, w = n.box / 2, n.beam / 2
        plan = [(-b, -w), (b, -w), (b, w), (-b, w)]
        under = m3.CrossSection([ccw(rounded(plan, 1.2, 3))])
        M.append(under.extrude(n.thick).translate([0, 0, self.low]))
        return m3.Manifold.batch_boolean(M, m3.OpType.Add).translate([0, 0, -T])

    def _water(self, draught=None):
        T = self.draught if draught is None else draught
        w = weigh(self.solid((16, 40)), T, T - self.draught)
        return replace(w, block=w.weight / RHO / (w.lwl * w.bwl * T))

    def body(self) -> float:
        n = self.n
        return .20 * (2 * n.length * n.wide * n.high) + .16 * 2 * sum(self.runs) * n.across * (self.low - n.high) + .17 * n.box * n.beam * n.thick


# ------------------------------------------------------------------------------------------------- where things are in the box's side
def bays(f) -> list:
    """The open places in the box's side: [(x, breadth, what stands in it)], the same to port and to starboard; over the gaps between the columns and beside them."""
    n = f.n
    step = max(11.0, n.box / max(4, round(n.box / 15.0)))
    X = np.arange(-n.box / 2 + .62 * step, n.box / 2 - .4 * step, step)
    return [(float(x), 6.4 if i % 3 != 1 else 4.4, ("winch", "store", "fans")[i % 3]) for i, x in enumerate(X)]


def _levels(f):
    """(the gallery's floor, the open places' floor, their height), from the water."""
    n, z = f.n, f.low - f.draught
    floor = z + max(.8, n.thick - 5.6)
    return z + 1.0, floor, min(3.3, n.thick - 1.6 - (floor - z))


# ------------------------------------------------------------------------------------------------- pieces
def _bays(f, M, parts, many):
    """Deep places cut into the side: a floor, a dark back wall with its door, a winch or stores in it, a rail before it, a lamp under its ceiling."""
    _g, z, h = _levels(f)
    w, deep = f.beam / 2, 4.2
    cut = []
    for x, wide, what in bays(f):
        for s in (-1, 1):
            cut.append(m3.CrossSection([ccw(rounded([(-wide / 2, 0), (wide / 2, 0), (wide / 2, h), (-wide / 2, h)], .5, 1 if PL.plain() else 3))]).extrude(deep + 1).rotate([90, 0, 0]).translate([x, (w + 1) if s > 0 else -(w - deep), z]))
            y = s * (w - deep)
            many += K.guard([(x - wide / 2 + .1, s * (w - .14), z), (x + wide / 2 - .1, s * (w - .14), z)])
            if K.light():
                continue
            many += K.door((x - wide / 2 + 1.0, y + s * .02, z + .03), s * math.pi / 2)
            parts += [PL.slab("BAY LAMP", "tube_light", x - .7, x + .7, *sorted((y + s * 1.9, y + s * 2.1)), z + h - .12, z + h + .02, 0), PL.slab("BAY EDGE", "upper", x - wide / 2 - .16, x + wide / 2 + .16, *sorted((s * (w - .02), s * (w + .07))), z - .16, z - .02, .01)]
            for d in () if PL.plain() else (-2.6, -1.3, 1.3, 2.6):                           # the deck's own frames show under its ceiling, each with a knee at the back wall
                if abs(d) < wide / 2 - .3:
                    parts.append(PL.slab("BAY WEB", "upper", x + d - .02, x + d + .02, *sorted((y - s * .01, s * (w - .35))), z + h - .30, z + h + .02, 0))
                    parts.append(PL.slab("BAY WEB", "upper", x + d - .11, x + d + .11, *sorted((y - s * .01, s * (w - .35))), z + h - .33, z + h - .30, 0))
                    parts.append(O._beam("BAY KNEE", (x + d, y - s * .02, z + h - .95), (x + d, y + s * .62, z + h - .31), .10, .03, "body", "upper", (0, 0, 1.0)))
            wall, b = s * math.pi / 2, y + s * .02                     # what hangs on its back wall and stands in the corners
            many += [("hung_hose", {"tone": "red" if what == "fans" else "yellow"}, [(x - wide / 2 + 2.1, b, z + 1.75, wall)]), ("sign_boards", {}, [(x + wide / 2 - 1.2, b, z + 1.5, wall)])]
            if what == "store":
                many += [("drums", {"tone": "box"}, [(x - wide / 2 + 1.2, y + s * 2.6, z, 0.0)]), ("rope_coil", {"tone": "rope"}, [(x + .5, y + s * 2.7, z, 0.0)])]
            elif what == "fans" and s > 0 or what == "winch" and s < 0:
                D.somebody(int(abs(x) * 7) % 23, x + wide / 2 - 1.0, s * (w - .8), z, wall, many)
            if what == "winch":
                reels = []
                parts += drum_winch((x + .3, y + s * 1.3 - (.0 if s > 0 else 0) , z), .82, 1, 0, 90 * s if False else 90, reels)
                many += [("rope_drum", {"size": .85}, [(x + .3 - .62, y + s * 1.3, z + .82, math.pi / 2)])]
                parts += [PL.cyl("SIDE ROLLER", "gear", (x + d, s * (w - .25), z - .02), (x + d, s * (w - .25), z + 1.3), .16, 14) for d in (-1.1, -.5)]
            elif what == "store":
                parts += [PL.rbox("DECK BOX", "yellow", (1.5, 1.0, 1.1), (x + .9, y + s * 1.0, z + .55), .04, 1)] + [PL.cyl("GAS BOTTLE", "red", (x - .5 - .3 * i, y + s * .4, z), (x - .5 - .3 * i, y + s * .4, z + 1.5), .12, 12) for i in range(3)]
            else:
                parts += [PL.rbox("PUMP BED", "gear", (2.6, 1.3, .2), (x + .8, y + s * 1.3, z + .1), .02, 1), PL.cyl("PUMP", "winch", (x, y + s * 1.3, z + .8), (x + 1.7, y + s * 1.3, z + .8), .48, 20, bevel=.05), PL.cyl("PUMP", "band", (x + 1.7, y + s * 1.3, z + .8), (x + 2.1, y + s * 1.3, z + .8), .34, 20)]
                parts += [PL.tube("PUMP PIPE", "red", F._soft([E((x + .1, y + s * 1.3, z + .8)), E((x - .9, y + s * 1.3, z + .8)), E((x - .9, y + s * 1.3, z + h + .02))], .3), .14, 10)]
    return M - m3.Manifold.batch_boolean(cut, m3.OpType.Add) if cut else M


def _rungs(x, y, z0, z1, turn) -> list:
    """The places of a ladder's pieces of three metres from z0 up to z1; the last one ends exactly there."""
    return [(x, y, float(z), turn) for z in (*np.arange(z0, z1 - 3.0, 3.0), max(z0, z1 - 3.0))]


def _caged(P) -> list:
    """A ladder of such pieces, with hoops round it from the second piece on: nobody climbs higher than three metres without."""
    return [("hoop", {}, P), ("ladder_cage", {}, [q for q in P if q[2] > P[0][2] + 2.0])]


def _wires(f, v) -> list:
    """[y, …] of the anchor wires at each end: they run down the middle of the corner columns."""
    k, m = float(np.clip((f.n.length / 200) ** .5, .7, 1.15)), int(v.anchors)
    return [s * (f.yc + (j - (m - 1) / 2) * 5.4 * k) for s in (-1, 1) for j in range(m)]


def _named(f) -> list:
    """[(x, metres free), …]: where her name stands on her sides, near both ends."""
    B = bays(f)
    ends = [(p[0] + p[1] / 2, q[0] - q[1] / 2) for p, q in ((B[-2], B[-1]), (B[0], B[1]))]
    return [((a + 1.7 + b - .6) / 2, b - a - 2.3) for a, b in ends]     # (clear of the ladder that stands a metre beside each open place)


def _box_side(f, v, parts, many):
    """What hangs on the box: a gallery along both sides, louvres, pipes, trays, boxes, lamps, ladders down from the deck."""
    if K.light():
        return
    g, z, _h = _levels(f)
    n, w, top = f.n, f.beam / 2, f.n.depth - f.draught
    b = n.box / 2
    d = 1.25
    B = bays(f)
    for s in (-1, 1):
        x0, x1 = -b + 3.0, b - 3.0
        parts += S.deck_plate([(x0, s * (w - .02)), (x1, s * (w - .02)), (x1, s * (w + d)), (x0, s * (w + d))], g, .10, "gear", "yellow", .04)
        many += K.guard([(x0 + .06, s * (w + .1), g), (x0 + .06, s * (w + d - .06), g), (x1 - .06, s * (w + d - .06), g), (x1 - .06, s * (w + .1), g)])
        q = np.arange(x0 + .5, x1, 3.2)
        V = E([[x + a, s * y, h] for x in q for a in (-.03, .03) for y, h in ((w - .02, g - .1), (w + d - .1, g - .1), (w + d - .1, g - .2), (w - .02, g - .95))])
        T = []
        for i in range(len(q)):
            o = 8 * i
            T += [(o, o + 1, o + 2), (o, o + 2, o + 3), (o + 4, o + 6, o + 5), (o + 4, o + 7, o + 6)] + [t for a in range(4) for t in ((o + a, o + 4 + a, o + 4 + (a + 1) % 4), (o + a, o + 4 + (a + 1) % 4, o + (a + 1) % 4))]
        parts.append(K.part("GALLERY BRACKET", "topside", V, E(T) if s < 0 else E(T)[:, ::-1], 20))
        for i, (x, wide, _what) in enumerate(B):                       # from the gallery up into the open places, by turns a stair and a ladder
            y = s * (w + .32)
            xl = x + wide / 2 + 1.0                                    # (none where something stands over it on the deck's edge)
            if not any(b[0] - .6 < xl < b[1] + .6 and b[2] - .5 < s * w < b[3] + .5 and b[4] < top + 1 and b[5] > top for b in v.busy):
                many += _caged(_rungs(xl, s * w, g + .02, top, s * math.pi / 2))
            if i % 2:
                many += K.door((x - wide / 2 - 1.5, s * (w + .02), g + .03), s * math.pi / 2)
            x2 = x + wide / 2 + 3.2
            if x2 < b - 4 and i % 2 == 0:
                parts += F.louvre((x2, s * (w + .02), z + .3), 2.2, 1.9, 90 * s, 9, "topside")
            if i % 3 == 0:
                parts += S.cabinet((x, s * w, g + .7), (.8, .28, 1.1), 90 * s, "red") + F.lifebuoy((x + 1.4, s * w, g + 1.2), (0, s, 0))
            if i % 2 == 0:
                parts += [PL.cyl("GALLERY LAMP", "white", (x + 2.6, s * (w - .02), g + 2.35), (x + 2.6, s * (w + .16), g + 2.35), .12, 12)]
            del y
        for k, (mat, r) in enumerate((("red", .11), ("upper", .16), ("gear", .09))):
            h = g - .42 - .0 * k
            parts.append(PL.tube("SIDE PIPE", mat, F._soft([E((q, s * u, h)) for q, u in ((x0 + .3 + .3 * k, w - .02), (x0 + .3 + .3 * k, w + .22 + .34 * k), (x1 - .3 - .3 * k, w + .22 + .34 * k), (x1 - .3 - .3 * k, w - .02))], .15), r, 10))
        for x in np.linspace(-b + 6, b - 6, max(5, round(n.box / 14))):  # rain from the deck; a rubbing bar where the deck begins
            if not any(abs(x - q[0]) < q[1] / 2 + .4 for q in (*B, *_named(f), *((q[0] + q[1] / 2 + 3.2, 2.2) for q in B[::2]))):
                parts.append(PL.tube("DOWN PIPE", "topside", [(x, s * (w - .02), top - .4), (x, s * (w + .06), top - .6), (x, s * (w + .06), g + .1)], .07, 7))
        parts.append(PL.slab("DECK EDGE BAR", "yellow", -b + 1.2, b - 1.2, *sorted((s * (w - .02), s * (w + .10))), top - .34, top - .16, .02))
        timbers = [(k - .32 * run, k + .5 * run) for k, run in zip(f.xs, f.runs)] if v.fenders == "timber" and n.shape == "square" else []
        timbers += [(b[0] - .4, b[1] + .4) for b in v.busy if max(s * b[2], s * b[3]) > w + .2]      # nor under a boat or an arm that goes out over the side there
        hung = []
        for t in (-.42, .30) if s > 0 else (-.20, .42):                # hoses that hang ready for a supply ship: over the edge, past the gallery, a loop above the water, their ends tied up again
            x = t * n.box
            x = next((q for q in x + E([0, 2.5, -2.5, 5, -5, 7.5, -7.5, 10, -10, 13, -13, *(e * g for e in np.arange(.5, .5 * n.box, .5) for g in (1, -1))]) if all(abs(q - o) > 4.0 for o in hung) and x0 + 1.0 < q < x1 - 2.4 and not any(a < q + 1.1 and b > q for a, b in timbers) and not any(abs(q - k[0]) < k[1] / 2 + 1.4 for k in (*B, *_named(f))) and not any(abs(q - k) < 1.6 for k in _climbs(f))), None)
            if x is None:
                continue
            hung.append(x)
            y, low = w + d + .18, max(2.5, n.wet - f.draught + 3.0)
            for i, (mat, r) in enumerate((("rubber", .10), ("orange", .075), ("rubber", .08))[:1 if PL.plain() else 3]):
                q, e = x + .32 * i, low + .9 * i
                parts.append(PL.tube("SUPPLY HOSE", mat, [(q, s * (w - .62), top + .02), (q, s * (w - .5), top + .30), (q, s * (w + .35), top + .45), (q, s * y, top - 1.2), (q, s * (y + .05), .5 * (top + e)), (q + .1, s * (y + .05), e + .8), (q + .6, s * (y + .06), e), (q + 1.1, s * (y + .05), e + .9), (q + 1.0, s * (y + .02), g - 1.0), (q + 1.0, s * (w + d - .08), g - .10)], r, *((4,) if PL.plain() else (7,)), spline=1 if PL.plain() else 3))
            parts.append(PL.slab("HOSE SADDLE", "yellow", x - .3, x + 1.0, *sorted((s * (w - .1), s * (w + .30))), top - .02, top + .30, .04))
        shut = [(p[0] - p[1] / 2 - 2.4, p[0] + p[1] / 2 + 2.2) for p in B] + [(p - .7, p + .7) for p in _climbs(f)]
        D.gallery(np.arange(x0 + 2.0, x1 - 2, 3.4), s * (w + .03), s, g, many, shut)
    wires = _wires(f, v)
    for e in (-1, 1):                                                  # the two short walls: bar, louvres, pipes; where the anchor wires come out: a frame round a dark opening, a wheel in it
        for y in wires:
            q = e * b
            parts += [PL.slab("WIRE PORT", "dark", *sorted((q - e * .02, q + e * .03)), y - .30, y + .30, top - 2.5, top - .75, 0), PL.cyl("WIRE WHEEL", "gear", (q + e * .02, y - .09, top - 1.7), (q + e * .02, y + .09, top - 1.7), .55, 20)]
            parts += [PL.slab("WIRE PORT FRAME", "gear", *sorted((q - e * .02, q + e * .72)), y + d - .05, y + d + .05, top - 2.4, top - .85, 0) for d in (-.34, .34)] + [PL.slab("WIRE PORT FRAME", "gear", *sorted((q - e * .02, q + e * .72)), y - .39, y + .39, top - .85, top - .75, 0)]
        x = e * b
        parts.append(PL.slab("DECK EDGE BAR", "yellow", *sorted((x - e * .02, x + e * .10)), -w + 1.2, w - 1.2, top - .34, top - .16, .02))
        for i, y in enumerate(np.linspace(-.84 * w, .84 * w, max(6, round(w / 5.5)))):
            if (abs(y) > .2 * w or e > 0) and all(abs(y - q) > 1.9 for q in wires):
                parts += F.louvre((x + e * .02, y, z + .4), 2.4, 1.7, 0 if e > 0 else 180, 9, "topside")
        for y in (-.62 * w, .60 * w, *((.1 * w,) if e > 0 else ())):     # (her name stands in the middle of the stern)
            parts.append(PL.tube("DOWN PIPE", "topside", [(x - e * .02, y, top - .4), (x + e * .06, y, top - .6), (x + e * .06, y, g - .6)], .07, 7))


def _clear(x0, x1, y0, y1, holes) -> list:
    """The rectangle without the openings: what is left of it, in rectangles."""
    out = [(x0, x1, y0, y1)]
    for a, b, c, d in holes:
        rest = []
        for x0, x1, y0, y1 in out:
            if a >= x1 or b <= x0 or c >= y1 or d <= y0:
                rest.append((x0, x1, y0, y1))
                continue
            u, w = max(x0, a), min(x1, b)
            rest += [q for q in ((x0, u, y0, y1), (w, x1, y0, y1), (u, w, y0, max(y0, c)), (u, w, min(y1, d), y1)) if q[1] - q[0] > 1e-6 and q[3] - q[2] > 1e-6]
        out = rest
    return out


def _under(f, parts, holes=()):
    """The underside of the box: light paint, girders along and across, pipes, a rail for the trolley, lamps; nothing before an opening in it."""
    if K.light():
        return
    n, z = f.n, f.low - f.draught
    b, w = n.box / 2, n.beam / 2
    cut = [(q[0] - .02, q[1] + .02, q[2] - .02, q[3] + .02) for q in holes if q[4] < z < q[5]]

    def bar(name, mat, x0, x1, y0, y1, z0, z1):
        return [PL.slab(name, mat, *q, z0, z1, 0) for q in _clear(x0, x1, y0, y1, cut)]
    parts += bar("BOX BOTTOM", "upper", -b + .35, b - .35, -w + .35, w - .35, z - .03, z + .05)
    for y in np.linspace(-w + 3, w - 3, max(5, round(n.beam / 8))):
        parts += bar("BOX GIRDER", "upper", -b + .6, b - .6, y - .12, y + .12, z - .75, z + .05)
    for x in np.linspace(-b + 2, b - 2, max(9, round(n.box / (6.4 if PL.plain() else 3.2)))):
        parts += bar("BOX RIB", "upper", x - .06, x + .06, -w + .8, w - .8, z - .40, z + .05)
    for q in cut:
        parts += [PL.slab("OPENING EDGE", "yellow", *r, z - .80, z + .05, 0) for r in ((q[0] - .15, q[0], q[2] - .15, q[3] + .15), (q[1], q[1] + .15, q[2] - .15, q[3] + .15), (q[0], q[1], q[2] - .15, q[2]), (q[0], q[1], q[3], q[3] + .15))]
    y = f.yc - n.across / 2 - 2.2
    for s in (-1, 1):
        parts += [PL.tube("UNDER PIPE", mat, F._soft([E((q, s * (y - d), u)) for q, u in ((-b + 4, z + .02), (-b + 4, z - 1.05), (b - 4, z - 1.05), (b - 4, z + .02))], .3), r, 10) for mat, r, d in (("red", .15, 0), ("upper", .24, .8), ("gear", .12, 1.4), ("upper", .16, 1.9))]
        parts.append(PL.slab("TROLLEY RAIL", "yellow", -b + 6, b - 6, s * .28 * w - .12, s * .28 * w + .12, z - 1.15, z - .70, 0))
        if not PL.plain():                                             # hangers it is bolted to, under every rib
            parts += [PL.slab("TROLLEY HANGER", "topside", x - .14, x + .14, s * .28 * w - .10, s * .28 * w + .10, z - .72, z + .02, 0) for x in np.linspace(-b + 6.5, b - 6.5, max(3, round((2 * b - 13) / 4)))]
    parts += [PL.slab("UNDER LAMP", "tube_light", x - .8, x + .8, s * .45 * w - .12, s * .45 * w + .12, z - .90, z + (.02 if not PL.plain() else -.78), 0) for x in np.linspace(-b + 9, b - 9, max(4, round(n.box / 22))) for s in (-1, 1)]


def _figures(f, tree, x, s, ink):
    """Draught figures up a corner column: a number every metre, ticks between. ``ink(z)`` = their colour there."""
    out, T, h = [], f.draught, .42
    for m in range(int(math.ceil(f.n.high + 1)), int(f.low) - 1):
        z = m - T
        if m % 2 and PL.plain():                                       # (at Normal every second metre)
            continue
        out += F.letters(str(m), h, F.on_side(tree, x + s * 1.35 * h, z, s), ink(z), "DRAUGHT MARKS", step=2.0)
        for q in (0, .5) if PL.plain() else (0, .2, .4, .6, .8):
            out += decal(F.on_side(tree, x, z + q, s), _box2(-.22 * (1.7 if not q else 1) * h, -.05, .22 * h, .05), ink(z + q), "DRAUGHT MARKS")
    return out


def _columns(f, v, tree, parts, many):
    """On the columns: figures, ladders with landings, fenders of timber where supply ships come, doors, signs, anchor wires and anchors."""
    n, T, light = f.n, f.draught, K.light()
    z0, z1, w = n.high - T, f.low - T, f.beam / 2 - INSET
    ink = lambda z: "black" if z > n.wet - T else "mark"                   # noqa: E731
    last = len(f.xs) - 1
    for i, (x, run) in enumerate(zip(f.xs, f.runs)):
        flat = run / 2 - .17 * min(run, n.across)
        for s in (-1, 1):
            if light:
                continue
            end = i in (0, last)
            e = -1 if i == 0 else 1
            if end and n.shape == "square":
                parts += _figures(f, tree, x + e * (flat - .9), s, ink)
            # a ladder with landings, outboard
            xl = x - .62 * flat
            many += _caged(_rungs(xl, s * w, z0 + .3, _levels(f)[0], s * math.pi / 2))
            g = _levels(f)[0]                                          # it comes up through a hatch in the gallery, whose lid leans against the wall
            parts += [PL.slab("LADDER HATCH", "dark", xl - .42, xl + .42, *sorted((s * (w + .02), s * (w + .82))), z, z + .02, 0) for z in (g + .005, g - .13)] + [PL.slab("LADDER HATCH LID", "yellow", xl - .45, xl + .45, *sorted((s * (w - .02), s * (w + .05))), g + .02, g + .88, 0)]
            for z in np.arange(z0 + 9.3, z1 - 3, 9.0):
                parts += S.deck_plate([(xl + .45, s * (w - .02)), (xl + 2.3, s * (w - .02)), (xl + 2.3, s * (w + 1.0)), (xl + .45, s * (w + 1.0))], z, .08, "gear", "yellow", .03)
                many += K.guard([(xl + .5, s * (w + .95), z), (xl + 2.25, s * (w + .95), z)])
                if not PL.plain():
                    parts += [PL.tube("LANDING STAY", "yellow", [(xl + q, s * w, z - .9), (xl + q, s * (w + .9), z - .08)], .045, 6) for q in (.6, 2.15)]
            if z1 - z0 > 14:
                many += K.door((xl + 1.5, s * (w + .02), z0 + 9.3 + .03 + 9 * int((z1 - 4 - z0 - 9.3) / 9)), s * math.pi / 2)
            # fenders: upright timbers on two bars
            if v.fenders == "timber" and n.shape == "square":
                za, zb = min(n.wet - 1.5, f.low - 9.5) - T, min(n.wet + 5.5, f.low - 2.5) - T
                xa, xb = max(x - .28 * flat, xl + 3.0), x + flat - (2.6 if end and e > 0 else .6)
                if i == 0:
                    xa, xb = max(xl + 3.0, x - .1 * flat), x + flat - .8
                parts += [PL.slab("FENDER BAR", "gear", xa, xb, *sorted((s * (w - .02), s * (w + .34))), z - .17, z + .17, 0) for z in (za + .9, (za + zb) / 2, zb - .9)]
                m = max(4, round((xb - xa) / (1.3 if PL.plain() else .85)))
                parts += [PL.slab("FENDER TIMBER", "timber", q - .20, q + .20, *sorted((s * (w + .32), s * (w + .72))), za, zb, 0) for q in np.linspace(xa + .3, xb - .3, m)]
    if light or not int(v.anchors):
        return
    # the anchor wires: from the deck's corner down the short side of the corner column to a wheel near the bottom; the anchors hang on their racks
    k, m = float(np.clip((f.n.length / 200) ** .5, .7, 1.15)), int(v.anchors)
    for i, e in ((0, -1), (last, 1)):
        x = f.xs[i] + e * f.runs[i] / 2
        for w_ in (_wires(f, v)[:m], _wires(f, v)[m:]):
            for y in w_:
                zf = z0 + 2.6
                zb = max(z0 + 6.6, min(14.0, n.wet - 4) - T + 3.0)
                # down over the port's own wheel, round the one at her foot – it lies along the wall – and up to the anchor on its rack beside the wire
                g, r, xw, rope = (1 if y > 0 else -1), .80, x + e * .32, .075
                ya, zc = y + 2 * g * (r + rope), zf + .35
                zs = zb - .45
                top = f.n.depth - T - 1.7
                # under the box's edge it bends inward over a second wheel, so that it touches nothing on its way down
                far = n.box / 2 + .02 + .55 + rope
                lip, bow = (e * (far - .40 - rope), z1 - .62), 0.0
                for _ in range(4):                                     # how far it lies round that wheel: until it points at the lower one
                    q = (lip[0] + e * (.40 + rope) * math.cos(bow), lip[1] - (.40 + rope) * math.sin(bow))
                    bow = math.atan2(e * (q[0] - xw), q[1] - zc - .6)
                over = [(lip[0] + e * (.40 + rope) * math.cos(a), y, lip[1] - (.40 + rope) * math.sin(a)) for a in (np.linspace(0, bow, 3) if bow > .05 else ())]
                parts += [PL.tube("ANCHOR WIRE", "wire", [*[(e * n.box / 2 + e * (.02 + (.55 + rope) * math.sin(a)), y, top + (.55 + rope) * math.cos(a)) for a in np.linspace(-.3, 1.45, 3 if PL.plain() else 6)], *over, (xw, y, zc + .6)], rope, 6)]
                parts += [PL.cyl("ANCHOR SHEAVE", "gear", (lip[0], y - .13, lip[1]), (lip[0], y + .13, lip[1]), .40, 20), PL.cyl("ANCHOR SHEAVE PIN", "winch", (lip[0], y - .30, lip[1]), (lip[0], y + .30, lip[1]), .11, 10)]
                parts += [PL.slab("ANCHOR SHEAVE FRAME", "rusty", lip[0] - .16, lip[0] + .16, y + q - .04, y + q + .04, lip[1] - .22, z1 + .02, 0) for q in (-.24, .24)]
                parts += [PL.tube("ANCHOR WIRE", "wire", [(xw, y, zc + .62), *[(xw, y + g * (r + rope) * (1 - math.cos(a)), zc - (r + rope) * math.sin(a)) for a in np.linspace(0, math.pi, 5 if PL.plain() else 9)], (xw, ya, zs - .25)], rope, 6)]
                parts += [PL.cyl("ANCHOR SHEAVE", "gear", (xw - .13, y + g * (r + rope), zc), (xw + .13, y + g * (r + rope), zc), r, 20), PL.cyl("ANCHOR SHEAVE PIN", "winch", (x - e * .1, y + g * (r + rope), zc), (xw + e * .32, y + g * (r + rope), zc), .16, 12)]
                ym = y + g * (r + rope)
                parts += [PL.slab("ANCHOR SHEAVE FRAME", "rusty", *sorted((xw + e * .20, xw + e * .27)), ym - .32, ym + .32, zc - 1.15, zc + 1.15, 0)] + [PL.slab("ANCHOR SHEAVE FRAME", "rusty", *sorted((x - e * .1, xw + e * .27)), ym - .32, ym + .32, *sorted((zc + q * 1.05, zc + q * 1.15)), 0) for q in (-1, 1)]
                parts += [PL.tube("ANCHOR SHACKLE", "rusty", [(xw, ya, zs - .32), (xw, ya, zs + .05)], .13, 8)]
                # the rack: two bars out from the column, the anchor lies on them
                parts += [PL.tube("ANCHOR RACK", "yellow", [(x - e * .2, ya + q, zb - 3.4), (x + e * (.3 + 2.0 * k), ya + q, zb - 3.4), (x + e * (.3 + 1.2 * k), ya + q, zb + 1.6), (x - e * .2, ya + q, zb + 1.6)], .16, 8) for q in (-1.25 * k, 1.25 * k)] + [PL.tube("ANCHOR RACK", "yellow", [(x + e * (.3 + 2.0 * k), ya - 1.25 * k, zb - 3.4), (x + e * (.3 + 2.0 * k), ya + 1.25 * k, zb - 3.4)], .16, 8)]
                parts += F.turned(_laid(anchor(.82 * k), .82 * k, 20.0), z=-90 * e, t=(x + e * (.3 + 1.35 * k), ya, zb - .6))


def _climbs(f) -> list:
    """Where along the ship the ladders on her columns are."""
    return [x - .62 * (run / 2 - .17 * min(run, f.n.across)) for x, run in zip(f.xs, f.runs)]


def _side_things(f, v, many):
    """Great fenders full of air, hung before the timber ones at every other column between the corners."""
    n, T, w = f.n, f.draught, f.beam / 2 - INSET
    if K.light() or n.shape != "square":
        return
    for i, (x, run) in enumerate(zip(f.xs, f.runs)):
        flat = run / 2 - .17 * min(run, n.across)
        if v.fenders == "timber" and 0 < i < len(f.xs) - 1 and i % 2 == 0:
            size = round(min(3.4, .30 * run), 1)
            z = n.wet - T + 1.2
            many += [("air_fender", {"size": size, "hangs": round(min(20.0, _levels(f)[0] - z - .3), 1)}, [(x + .25 * flat, s * (w + .74), z, s * math.pi / 2)]) for s in (-1, 1)]


def _names(f, v, tree, parts):
    n, T = f.n, f.draught
    g, z, _h = _levels(f)
    top = n.depth - T
    if K.light():
        return
    h = min(2.6, .30 * n.thick)
    for s in (-1, 1):                                                  # her name near both ends, between two open places, over the gallery
        for x, room in _named(f):
            parts += _name(v.name, [(h * k, F.on_side(tree, x, top - 1.0 - h * k, s)) for k in (1, .8, .6, .45, .32) if word(v.name, h * k)[1] < room][:1], word)
    for h_, text, up in ((2.4, v.name, 2.9), (1.2, v.port, 4.6)):
        q = min(2.05, h_ * min(1.25, n.thick / 9))
        parts += _name(text, [(q * k, F.on_stern(tree, 0, top - up * min(1.25, n.thick / 9) - .4)) for k in (1, .8, .6)], word)
    for x in (f.xs[0], f.xs[-1]):                                      # thrusters under here: the sign over the paint line
        for s in (-1, 1):
            parts += decal(F.on_side(tree, x + (.5 if x > 0 else .3) * n.run * .5, n.wet - T + 7.0 if n.wet + 9 < f.low else n.wet - T - 2.0, s), thruster_sign(.9), "black" if n.wet + 9 < f.low else "mark", "SIGN")
    del g, z


def _deck_gear(f, v, many):
    """Bollards at the deck's edge, by twos and threes."""
    a = f.areas()[0]
    P = []
    for x in np.linspace(a.x0 + 12, a.x1 - 12, max(4, round(a.length / 26))):
        for s in (-1, 1):
            y = s * (a.half - 1.5)
            if not any(b[0] - 1.6 < x < b[1] + 1.6 and b[2] - .8 < y < b[3] + .8 and b[4] < a.z + 1 and b[5] > a.z + .05 for b in v.busy):
                P.append((float(x), float(y), a.z, 0.0))
    many.append(("bitts", {"high": .9}, P))
    D.deck(a, v, many, [(x, y, 1.5) for x, y, _z, _t in P])


# ------------------------------------------------------------------------------------------------- the whole
def _make(v):
    f = form(v)
    n, T = f.n, f.draught
    M = f.solid((v.pick(40, 20, 10), v.pick(110, 60, 30)))
    whole = arrays(M)
    parts, many = [], []
    for b in v.holes:
        M = M - m3.Manifold.cube([b[1] - b[0], b[3] - b[2], b[5] - b[4]]).translate([b[0], b[2], b[4]])
    if not K.light():
        M = _bays(f, M, parts, many)
    line, low, w = n.wet - T, f.low - T, f.beam / 2
    _g, zb, hb = _levels(f)

    def keys(c, nn, K_):
        K_[(np.abs(c[:, 2] - line) < 1e-4) & (np.abs(nn[:, 2]) > .999)] = "cut"
        K_[(K_ == "deck") & (c[:, 2] < n.depth - T - .3)] = "hull"
        K_[K_ == "deck"] = "laydeck"
        K_[(K_ == "hull") & (c[:, 2] > low - .02)] = "box"
        inside = (np.abs(c[:, 1]) < w - .02) & (np.abs(c[:, 0]) < n.box / 2 - .5) & (c[:, 2] > zb - .02) & (c[:, 2] < zb + hb + .02) & ~((nn[:, 1] * np.sign(c[:, 1]) > .3) & (np.abs(c[:, 1]) > w - .8))        # (the round corner is outside)
        K_[(K_ == "box") & inside & (nn[:, 2] > .9)] = "gear"
        K_[(K_ == "box") & inside] = "upper"
    wet = "leg_wet"
    dry = {"hull": "deckbox", "house": "leg"}[v.paint]
    hi, lo = M.split_by_plane([0, 0, 1], line)
    for m, tone in ((lo, wet), (hi, dry)):                              # (never cut at the box's underside: that leaves the columns' ends inside her; no side of a column lies in one plane with the box's: ``INSET``)
        for p in painted(f, m, 32.0, keys):
            if p.mat == "cut":
                continue
            p.mat = tone if p.mat in ("hull", "house") else "deckbox" if p.mat == "box" else p.mat
            parts.append(p)
    got, main = _guards(f, v)
    many += got
    for x in (main.x0 + .25, main.x1 - .25):
        many += [q for run in _free([(x, -main.half + .3, main.z), (x, main.half - .3, main.z)], v.busy) for q in K.guard(run)]
    tree = F.tree_of(*whole)
    _box_side(f, v, parts, many)
    _under(f, parts, v.holes)
    _columns(f, v, tree, parts, many)
    _side_things(f, v, many)
    _names(f, v, tree, parts)
    if not K.light():
        _deck_gear(f, v, many)
    lamps = [F.nav(parts, "stern", "stern", (main.x0 - .25, 0, main.z - .5), (-1, 0, 0), d=.24, h=.3)]
    for i, (x, y) in enumerate(((x, y) for x in (-n.box / 2 + .5, n.box / 2 - .5) for y in (-w + .5, w - .5))):       # a white light at each corner, as a rig has them
        lamps.append(F.nav(parts, f"corner.{i}", "round_white", (x, y, main.z + 1.75), d=.2, h=.25))
        parts.append(PL.cyl("LAMP POLE", "yellow", (x, y, main.z), (x, y, main.z + 1.6), .05, 8))
    logo = [((0.0, s * (w + .02), low + .5 * n.thick), (0, s, 0), .12 * n.box, .34 * n.thick) for s in (1, -1)]
    return PL.trimmed(Model(PL.finer(S._joined(parts), {"LIFEBUOY": .5}), whole, lamps, {}, logo, (), K.gather([q for q in many if q[2]])))


def _floats(v):
    return Semi(Lines(v.length, v.beam, v.depth, v.draught, v.wide, v.high, int(v.columns), v.across, v.box, v.thick, v.braces, v.run, v.stout, v.shape, v.ends, v.flare, float(np.clip(v.wet, v.high + 2.0, max(v.high + 2.0, v.depth - v.thick)))))


def _extent(v):
    f = form(v)
    e = 2.6 + (3.0 if int(v.anchors) else 0)
    return min(f.stern, -f.n.box / 2 - 1.0) - (e if -f.xs[0] + f.runs[0] / 2 + e > f.n.length / 2 else 0), max(f.bow, f.n.box / 2 + 1.0), f.beam / 2 + 1.4, f.depth, f.n.depth


MODULE = Hull("semi", "Pontoons, columns and a deck box", _make, normal=2.0, fine=1.5, weight=0, family="pontoons", form=_floats, ships=(60, 230), size=lambda v: (v.length, v.beam, v.depth), fields=(
    Field("columns", "Columns", tuple(Option(str(q), f"{q} columns") for q in (8, 6, 4)), True, G), Field("shape", "Shape of the columns", (Option("square", "Square with round corners"), Option("round", "Round")), True, G),
    Number("across", "Columns, breadth", 6, 32, .1, "m", True, G), Number("run", "Columns, length along the ship", 6, 45, .1, "m", True, G), Number("stout", "Columns at the stern, times as long", .8, 2, .01, "", True, G),
    Field("flare", "Columns at the top", (Option("wide", "Widen into the box"), Option("none", "Straight")), True, G),
    Number("wide", "Pontoons, breadth", 8, 40, .1, "m", True, G), Number("high", "Pontoons, height", 4, 20, .1, "m", True, G), Field("ends", "Bows of the pontoons", (Option("ship", "Like a ship's"), Option("round", "Round")), True, G),
    Number("box", "Deck box, length", 60, 215, .5, "m", True, G), Number("thick", "Deck box, height", 5, 20, .1, "m", True, G),
    Field("braces", "Tubes between the sides", (Option("tubes", "At every pair of columns"), Option("ends", "At the ends only"), Option("slanting", "At every pair, and slanting up to the box"), Option("none", "None")), True, G),
    Number("wet", "Paint for under water, up to", 6, 45, .1, "m", True, G), Field("paint", "Columns painted", (Option("house", "Like the house"), Option("hull", "Like the hull")), True, G),
    Field("fenders", "Fenders on the columns", (Option("timber", "Timber"), Option("none", "None")), True, G), Number("anchors", "Anchors at each corner", 0, 3, 1, "", True, G)),
    auto={"across": lambda f: .25 * f["beam"], "run": lambda f: .115 * f["length"], "stout": lambda f: 1.3, "wide": lambda f: .32 * f["beam"], "high": lambda f: .235 * f["depth"], "box": lambda f: .92 * f["length"],
          "thick": lambda f: .20 * f["depth"], "wet": lambda f: .50 * f["depth"], "anchors": lambda f: 3})
