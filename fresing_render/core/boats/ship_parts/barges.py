"""Barges without an engine of their own (task 0892d): the work pontoon that stands on two spuds, the bunker barge with its tanks, pipes and hose crane, and the small floating crane."""
import math

import numpy as np

from .. import boat_kit as K, fit as F, harbour_kit as G, ship_kit
from ..boat_kit import box, by, cyl, light
from ..model import Move
from ..ship_frame import Number
from ...vehicles.kit import revolve, tube
from ._barge import Box, bollard, cabin, hose, lamps as lights, lids, pipe, rails, spud, stakes, tyres, valve
from ._harbour import house, hull, pick, slabs

E = np.array


# --------------------------------------------------------------------------------------------- work pontoon
class Pontoon(Box):
    """Drawn at 30 x 11.2 m."""
    base, area = 30.0, (.55, .84)

    def __init__(self, L, B, D, T):
        super().__init__(L, B, D, T)
        long = 6.05 if L > 24 else 3.0
        self.back = self.X(1.9) + .6
        self.front = self.back + long
        self.w = 1.22
        self.y = self.b - .85 - self.w if self.b > 3.3 else 0.0


def _pontoon(v, g, f, parts, moves, lamps):
    X, z0, b = g.X, g.main, g.b
    pa, pc = g.front + 1.0, X(26.6)
    parts += G.planks(pa, pc, -b + .75, b - .75, z0, holes=((g.x0 + g.area[1] * g.l - 2.3, 99, b - 2.6, 99),) if g.b > 3.3 else ())
    # spuds: aft to starboard, forward to port
    r = .305 * min(1.2, max(.8, g.k ** .5))
    Ls = 14.0 * min(1.25, max(.75, g.k ** .5))
    down = 1.8 if v.spuds == "down" else 0
    for n, x, y, t in (("a", X(1.15), -b + .95, "Spud aft"), ("b", X(28.7), -b + .95 if g.b < 3.3 else b - .95, "Spud forward")):
        spud(parts, moves, f"spud_{n}", x, y, z0, g.T, Ls, r, down, t, water=6.0 * min(1.2, max(.7, g.k ** .5)))
    parts += G.both(K.strip(f.rim(z0 - .14, .005, .995, by(30, 14, 6), 0)[0], .09, .20)) + (tyres(f, z0 - .35, 3.2, .44, .26, .29, .03, .97, (X(22.0) - 2.2, X(22.0) + 2.2)) if v.fender == "tyres" else [])
    for x in (X(3.4), X(15.0), X(26.0)):
        parts += G.both(K.bitts((x, b - .42, z0), 0, 1.15, "gear"))
    parts += rails(f, z0, ((.05, .46), (.54, .84)), 1.0, 1.9, -.12) if v.rails == "yes" else []
    if not light():
        parts += lids([(X(m), s * .82 * b) for m in (6.5, 12.0, 18.0, 23.5) for s in (1, -1)], z0, .30) + K.coil((X(4.6), -.60 * b, z0), .42, 6, .05, "rope", 3) + K.coil((X(27.4), -.45 * b, z0), .40, 6, .05, "rope_new", 5)
        parts += F.ladder((X(9.0), -b - .06, -.55), (X(9.0), -b - .06, z0 + .1), .42)
    # generator and stores beside the cabin
    y = -.38 * b if g.y else -.62 * b
    gx = g.back + 1.6
    if g.b > 3.3:
        parts += [box("GENERATOR", "crate_blue", (2.6, 1.15, 1.35), (gx, y, z0 + .80), .06), box("GENERATOR SKID", "gear", (2.75, 1.2, .14), (gx, y, z0 + .07), .02), cyl("SILENCER", "louvre", (gx - .6, y, z0 + 1.62), (gx + .3, y, z0 + 1.62), .12, by(16, 9, 6)), *[box("SADDLE", "gear", (.05, .20, .10), (gx + d, y, z0 + 1.50), .008) for d in (-.4, .1)], tube("CABLE", "black", F._soft([(gx + 1.2, y + .2, z0 + .5), (gx + 1.75, y + .3, z0 + .03), (gx + 2.0, (y + g.y) / 2, z0 + .03), (min(gx + 1.6, g.front - .4), g.y - g.w - .06, z0 + .03), (min(gx + 1.6, g.front - .4), g.y - g.w - .02, z0 + .75)], .25), .022, 7)]
        parts += [box("LOUVRE", "louvre", (.04, .8, .85), (gx - 1.31, y, z0 + .85), .01), box("GENERATOR DOOR", "crate_blue", (.9, .02, 1.0), (gx - .4, y - .585, z0 + .82), .01), box("GENERATOR DOOR", "crate_blue", (.9, .02, 1.0), (gx + .6, y - .585, z0 + .82), .01)] if not light() else []
    parts += [q for x, d in ((g.x0, -1), (g.x1, 1)) for q in G.tyres(E([(x + d * .05, y_, z0 - .42) for y_ in np.linspace(-b * .62, b * .62, 9)]), E([(d, 0, 0)] * 9), max(1.6, .52 * b), .44, .26, .36, .0)] if v.fender == "tyres" else []
    if v.deck != "clear" and not light():                                                                   # what a gang leaves about: a welding set, gas, a drum, shackles
        w = (X(6.0), -.62 * b if g.b > 3.3 else .0)
        parts += _welder((gx + 2.3, y - .1, z0)) if g.b > 3.3 else []
        parts += _slings((X(26.0) - .9, -.66 * b, z0 + .06)) + [cyl("DRUM", "crate_blue", (X(13.6), .74 * b, z0), (X(13.6), .74 * b, z0 + .88), .29, by(20, 10, 6), bevel=.02)] + G.fire_hose([(X(17.0), -b + .42), (X(16.0), -.70 * b), (X(13.5), -.78 * b), (X(12.6), -.66 * b)], z0)
    if v.deck != "clear":
        z = z0 + .06
        n = pc - pa
        if v.deck == "piles":                                                                              # sheet piles and tubes for a quay
            m = 3 if g.b > 3.3 else 2
            parts += _sheets((pa + .52 * n, -.36 * b, z), min(12.0, .74 * n)) + _tubes((pa + .50 * n, .12 * b, z), min(12.0, .70 * n), .36, m)
            parts += stakes(pa + .52 * n, -.36 * b, z, min(12.0, .74 * n), .66, .92) + stakes(pa + .50 * n, .12 * b, z, min(12.0, .70 * n), 2.02 * .36 * m / 2, .14 + .36 * 3.76)
            parts += K.crate((pa + .9, .62 * b if g.b > 3.3 else .5 * b, z), 1.5, 1.0, .85, "crate_tan", "crate_tan", 4)
        else:                                                                                               # a heap of stone between boards
            parts += _stone((pa + .50 * n, -.05 * b, z), .60 * n, .62 * b)
    if v.people != "none":
        G.people(v, [(((X(21.0), -.72 * b, z0 + .06, 160), (X(10.5), -.7 * b, z0, 20)), "STANDING", 1.81, 0), (((X(25.4), .05 * b, z0 + .06, 175),), "OPERATOR", 1.77, 2)], parts, z0)
    lamps += lights(parts, (X(4.0), b - .06, z0 + 1.15), (g.back - .45, g.y), (g.x0 + .05, z0 + .9), 5.4, z0, away=-1)
    parts += [box("LAMP BOARD", "gear", (.5, .05, .4), (X(4.0), s * (b - .09), z0 + 1.0), .01) for s in (1, -1)] + [box("LAMP BOARD POST", "gear", (.06, .06, 1.0), (X(4.0), s * (b - .12), z0 + .5), .01) for s in (1, -1)]
    parts.append(cyl("STERN LAMP POST", "gear", (g.x0 + .09, 0, z0), (g.x0 + .09, 0, z0 + .95), .035, by(10, 7, 5)))


def _welder(at):
    """A welding set on wheels with its leads and two gas bottles in a rack."""
    x, y, z = at
    out = [box("WELDER", "red", (.75, .45, .55), (x, y, z + .45), .05), box("WELDER PANEL", "dark", (.02, .34, .30), (x + .38, y, z + .50), .006), tube("WELDER GRIP", "railing", [(x - .36, y - .18, z + .5), (x - .55, y - .18, z + .85), (x - .55, y + .18, z + .85), (x - .36, y + .18, z + .5)], .014, 7)]
    out += [cyl("WELDER WHEEL", "black", (x + d, y + s * .24, z + .13), (x + d, y + s * .29, z + .13), .13, 16) for d in (-.25, .25) for s in (1, -1)] + [box("WELDER FRAME", "gear", (.62, .42, .04), (x, y, z + .17), .008)]
    out += [cyl("GAS BOTTLE", m, (x + 1.0, y + d, z), (x + 1.0, y + d, z + 1.35), .11, by(14, 8, 5), bevel=.03) for d, m in ((0, "grating"), (.27, "crate_blue"))] + [box("GAS RACK", "gear", (.30, .62, .04), (x + 1.0, y + .13, h), .006) for h in (z + .45, z + 1.0)] + [box("GAS RACK", "gear", (.04, .05, 1.1), (x + 1.14, y + d, z + .55), .006) for d in (-.15, .41)]
    return K.boxed(out) + K.coil((x + .1, y - .75, z), .26, 5, .018, "black", 3)


def _sheets(at, L, n=7):
    """A pack of sheet piles."""
    x, y, z = at
    out = [box("BEARER", "timber", (.16, 1.5, .14), (x + d * L * .35, y, z + .07), .01) for d in (1, -1)]
    for k in range(n if not light() else 2):
        S = [(-.62, 0), (-.40, 0), (-.24, .36), (.24, .36), (.40, 0), (.62, 0), (.62, .028), (.42, .028), (.26, .39), (-.26, .39), (-.42, .028), (-.62, .028)]
        P = [(x - L / 2 + .06 * (k % 3), 0, 0), (x + L / 2 - .05 * ((k + 1) % 3), 0, 0)]
        out.append(F.outward(G.kit.bar("SHEET PILE", "rusty", [(p[0], y, z + .15 + .055 * k * (3 if light() else 1)) for p in P], S, (0, 0, 1), angle=30)))
    return K.boxed(out)


def _tubes(at, L, r, n):
    x, y, z = at
    out = [box("BEARER", "timber", (.16, 2.2 * r * n, .14), (x + d * L * .35, y, z + .07), .01) for d in (1, -1)]
    rows = [(k - (n - 1) / 2, 0) for k in range(n)] + [(k - (n - 2) / 2, 1) for k in range(n - 1)]
    for k, (q, h) in enumerate(rows):
        c = (y + q * 2.02 * r, z + .14 + r + h * r * 1.75)
        e = .12 * ((k * 7) % 5 - 2)
        out += [cyl("PILE", "rusty", (x - L / 2 + e, *c), (x + L / 2 + e, *c), r, by(32, 18, 8))] + [cyl("PILE", "dark", (x + d * L / 2 + e, *c), (x + d * (L / 2 + .004) + e, *c), r * .93, by(30, 16, 8)) for d in (1, -1)]
    return K.boxed(out)


def _stone(at, L, W):
    """A heap of stone: lumps on a low mound, boards round it."""
    x, y, z = at
    rnd = np.random.default_rng(7)
    out = [box("BOARD", "timber", (L, .10, .8), (x, y + s * W, z + .4), .01) for s in (1, -1)] + [box("BOARD", "timber", (.10, 2 * W, .8), (x + s * L / 2, y, z + .4), .01) for s in (1, -1)]
    n, m = by(26, 15, 6), by(14, 9, 4)
    u, w = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, m), indexing="ij")
    h = .55 + 1.05 * np.maximum(0, 1 - np.abs(u) ** 2.2) * np.maximum(0, 1 - np.abs(w) ** 2) + rnd.uniform(-.10, .13, u.shape)
    V = np.stack([x + u * (L / 2 - .06), y + w * (W - .06), z + h], -1)
    i = np.arange(n * m).reshape(n, m)
    a, b_, c, d = i[:-1, :-1].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(), i[:-1, 1:].ravel()
    out.append(G.part("STONE", "stone", V.reshape(-1, 3), np.concatenate([np.stack([a, b_, c], 1), np.stack([a, c, d], 1)]), 10))
    if not light():
        for _ in range(by(230, 80, 0)):
            p, q = rnd.uniform(-.96, .96, 2)
            s = rnd.uniform(.12, .30)
            k = .55 + 1.05 * max(0, 1 - abs(p) ** 2.2) * max(0, 1 - abs(q) ** 2)
            out += F.turned([box("STONE", "stone", (s, s * rnd.uniform(.6, 1), s * rnd.uniform(.5, .9)), (0, 0, 0), 0, seg=0)], y=rnd.uniform(-30, 30), z=rnd.uniform(0, 180), t=(x + p * (L / 2 - .2), y + q * (W - .2), z + k + .03))
    return K.boxed(out)


def _site_cabin(v, g, parts, moves, lamps):
    a, c = g.back, g.front
    n = 2 if c - a > 4 else 1
    s = 1 if g.y < 0 else -1                                                                                 # its door looks inboard
    p, mv = cabin(a, c, g.y, g.w, g.main + .12, windows=(1, n, 0, n), door="y+" if s > 0 else "y-", mat="house" if v.colour == "house" else "funnel", roof="house")
    parts += p + [box("CABIN FOOT", "timber", (.22, 2 * g.w, .14), (x, g.y, g.main + .07), .01) for x in (a + .3, (a + c) / 2, c - .3)]
    moves.update(mv)
    if not light():
        parts += K.buoy((a - .02, g.y + s * .55, g.main + 1.55), (-1, 0, 0), .32)
        parts += [box("BENCH", "timber", (1.4, .32, .05), (a + 3.6, g.y + s * (g.w + .35), g.main + .45), .01), *[box("BENCH", "gear", (.05, .28, .43), (a + 3.6 + d, g.y + s * (g.w + .35), g.main + .22), .008) for d in (-.55, .55)]] if n == 2 else []


def _site_rooms(v, g):
    s = 1 if g.y < 0 else -1
    return [(g.back - .15, g.front + .05, g.y - g.w - .08, g.y + g.w + .08, g.main, g.main + 3.4), (g.back + 2.7, g.back + 4.5, *sorted((g.y + s * g.w, g.y + s * (g.w + .62))), g.main, g.main + 1.0)] if g.y else [(g.back - .15, g.front + .65, -g.w - .62, g.w + .08, g.main, g.main + 3.4)]


def _site_far(v, g):
    return slabs(("CABIN", "house" if v.colour == "house" else "funnel", g.back, g.front, (g.y - g.w, g.y + g.w), g.main, g.main + 2.67))


COLOUR = pick("colour", "The cabin is", (("house", "White"), ("funnel", "In the boat's colour", .6)), "House")


# --------------------------------------------------------------------------------------------- bunker barge
class Bunker(Box):
    """Drawn at 63.1 x 16.5 m."""
    base, corner, rake, flare, bilge, area = 63.1, (.5, 2.6), ((3.2, .75), (6.5, .85)), (.05, .30), .35, (.3, .7)

    def __init__(self, L, B, D, T):
        super().__init__(L, B, D, T)
        self.back = self.X(3.4)
        self.front = self.back + 6.05
        self.w, self.y = 1.22, 0.0
        self.mani = self.X(41.0)


def _bunker(v, g, f, parts, moves, lamps):
    X, z0, b = g.X, g.main, g.b
    q = min(1.1, max(.75, g.k ** .5))
    parts += G.both(K.strip(f.rim(z0 - .16, .003, .99, by(44, 20, 8), 0)[0], .10, .22)) + (tyres(f, z0 - .55, 5.4, .58, .34, .49, .02, .985, (X(55.5) - 2.6, X(55.5) + 2.6)))
    # a low coaming that keeps a spill on board
    if not light():
        ring = f.rim(z0, 0, 1, 70, -.55, transom=True, nose=True)[0]
        parts += G.both([K.sheet("COAMING", "deck", ring, ring + [0, 0, .20], .010, np.tile([0, 0, 1.0], (len(ring), 1)))])
    r = .14 * q
    # cargo pipes: two each side of the middle from the manifold forward and one along the middle aft
    x0, x1, m = X(12.0), X(58.5), g.mani
    for s in (1, -1):
        for d in (0.9, 1.6):
            parts += pipe([(m, s * d * q, z0 + .55), (x1, s * d * q, z0 + .55)], r, "red", 4.0) + valve((x1 - .4, s * d * q, z0 + .55), 0, q)
        parts += pipe([(m + .5, s * .9 * q, z0 + .75), (m + .5, s * (b - 1.3), z0 + .75)], r, "red", 3.0) + pipe([(m - .5, s * 1.6 * q, z0 + .75), (m - .5, s * (b - 1.3), z0 + .75)], r, "red", 3.0)
        parts += valve((m + .5, s * (b - 1.8), z0 + .75), 90, q) + valve((m - .5, s * (b - 1.8), z0 + .75), 90, q)
        parts += [box("DRIP TRAY", "gear", (2.4, 1.4, .22), (m, s * (b - 1.5), z0 + .11), .02)]
        for k, x in enumerate(np.linspace(x0 + 2.5, x1 - 5, 4)):                                             # to each tank
            parts += pipe([(x, s * .12, z0 + .42), (x, s * 2.8 * q, z0 + .42), (x, s * 2.8 * q, z0 + .02)], r * .8, "red", 9, .22) + valve((x, s * 1.9 * q, z0 + .42), 90, q * .85)
            parts += _tank_lid((x + 1.6, s * 4.2 * q, z0)) + _vent((x - 1.2, s * (b - 1.6), z0)) + (lids([(x + .4, s * .885 * b)], z0, .30) if abs(x + .4 - m) > 1.7 else [])
    parts += pipe([(x0 - .6, 0, z0 + .42), (m, 0, z0 + .42)], r * 1.2, "red", 4.0) + pipe([(m, -1.75 * q, z0 + .55), (m, 1.75 * q, z0 + .55)], r * 1.25, "red", 9.0)
    parts += [box("PIPE CRADLE", "gear", (.12, 3.9 * q, .32), (x, 0, z0 + .16), .01) for x in np.arange(m + 1.5, x1, 3.4)] + [box("PIPE CRADLE", "gear", (.12, .7, .22), (x, 0, z0 + .11), .01) for x in np.arange(x0 + 1.0, m - 1, 3.4)]
    _hose_crane(v, g, parts, moves, (m + 3.2, 0.0, z0), q)
    # pumps in a skid before the cabin, mooring gear
    for s in (1, -1):
        px = g.front + 2.2
        parts += F.turned([box("PUMP SKID", "gear", (2.2, 1.0, .16), (0, 0, .08), .02), box("PUMP FOOT", "gear", (1.2, .5, .22), (-.25, 0, .26), .02), cyl("PUMP MOTOR", "crate_blue", (-.75, 0, .58), (.15, 0, .58), .30, by(26, 14, 8), bevel=.04), cyl("PUMP", "red", (.30, 0, .52), (.72, 0, .52), .34, by(26, 14, 8), bevel=.05), cyl("PUMP PIPE", "red", (.50, 0, .6), (.50, 0, 1.15), .13, by(16, 9, 6))], t=(px, s * 2.2 * q, z0))
        parts += pipe([(px + .5, s * 2.2 * q, z0 + 1.1), (px + 1.5, s * 2.2 * q, z0 + 1.1), (px + 1.5, s * 2.2 * q, z0 + .42), (max(px + 1.9, x0 - .3), s * 2.2 * q, z0 + .42), (max(px + 1.9, x0 - .3), 0, z0 + .42)], r, "red", 9.0, .28)
        for x in (X(2.2), X(24.0), X(57.6)):
            parts += K.bitts((x, s * (f.edge(x) - 1.02), z0), 0, 1.25, "gear")
        parts += [q_ for x in (X(13.5), X(34.0), X(47.5)) for q_ in bollard((x, s * (b - .32), z0), .9)]
    parts += G.anchor_gear((X(60.3), 0, z0), 0, .95) + rails(f, z0, ((.01, .60), (.69, .95)), 1.05, 2.3, -.12)
    if not light():                                                                                          # walkways, a bridge over the pipes, monitors, plate seams, what lies ready for a spill
        for s in (1, -1):
            parts += [box("WALKWAY", "signal", (X(56.0) - g.front - 1.0, .07, .004), ((X(56.0) + g.front + 1.0) / 2, s * y, z0 + .003), 0, seg=0) for y in (3.0 * q, 3.62 * q)]
            parts += [box("SEAM", "gear", (.02, 2 * b - 1.6, .004), (x, 0, z0 + .002), 0, seg=0) for x in np.arange(X(8.0), X(57.0), 6.05)] if s > 0 else []
        for x in (m - 4.6 * g.k, X(52.5)):
            parts += K.stairs((x, -2.9 * q, z0), (x, -2.1 * q, z0 + .92), .8, 3, "gear", rails=False) + K.stairs((x, 2.9 * q, z0), (x, 2.1 * q, z0 + .92), .8, 3, "gear", rails=False) + [box("BRIDGE", "grating", (.8, 4.2 * q, .04), (x, 0, z0 + .92), .006)] + [r_ for d in (-.42, .42) for r_ in K.rail([(x + d, -2.05 * q, z0 + .94), (x + d, 2.05 * q, z0 + .94)], .95, step=1.4)]
        for x, y in ((X(14.0), .0), (X(56.6), 1.3)):
            parts += [cyl("MONITOR FOOT", "red", (x, y + 1.1, z0), (x, y + 1.1, z0 + 1.3), .11, by(16, 9, 6))] + G.monitor((x, y + 1.1, z0 + 1.3), 20, .8)
        parts += K.crate((g.front + 1.0, -.62 * b, z0), 1.2, .8, .75, "yellow", "yellow", 0) + [cyl("DRUM", c_, (g.front + 1.0 + .66 * i, .60 * b, z0), (g.front + 1.0 + .66 * i, .60 * b, z0 + .88), .29, by(20, 10, 6), bevel=.02) for i, c_ in enumerate(("crate_blue", "crate_blue", "red"))]
        for x in (X(8.0), X(30.5), X(52.0)):
            parts += K.hydrant((x, .55 * b, z0), 0) + K.cabinet((x + .7, .55 * b, z0 + .55), (1, 0, 0))
        parts += K.coil((X(56.0), -.5 * b, z0), .45, 6, .055, "rope", 3) + K.coil((X(4.0), .7 * b, z0), .45, 6, .055, "rope_new", 5)
        for s in (1, -1):
            parts += _sign((X(28.0), s * (b - .62), z0 + .35), s)
    if v.people != "none":
        G.people(v, [(((m - 1.6, .5 * b, z0, 90), (m - 3, .6 * b, z0, 90)), "OPERATOR", 1.80, 0), (((X(20.0), -.5 * b, z0, 10),), "WALKING", 1.77, 2), (((X(54.0), .35 * b, z0, -30),), "STANDING", 1.83, 1)], parts, z0)
    lamps += lights(parts, (X(8.0), b - .14, z0 + 1.25), (X(58.2), 0), (g.x0 + .05, z0 + .9), 5.0, z0)
    parts += [box("LAMP BOARD", "gear", (.5, .05, .4), (X(8.0), s * (b - .17), z0 + 1.1), .01) for s in (1, -1)] + [box("LAMP BOARD POST", "gear", (.06, .06, 1.1), (X(8.0), s * (b - .20), z0 + .55), .01) for s in (1, -1)] + [cyl("STERN LAMP POST", "gear", (g.x0 + .09, 0, z0), (g.x0 + .09, 0, z0 + .95), .035, by(10, 7, 5))]


def _tank_lid(at):
    """A tank's round hatch on its coaming, a screw lid and a sight glass beside it."""
    x, y, z = at
    out = [cyl("TANK HATCH", "deck", (x, y, z), (x, y, z + .48), .42, by(28, 15, 8)), cyl("TANK LID", "house", (x, y, z + .48), (x, y, z + .58), .48, by(28, 15, 8), bevel=.03)]
    if not light():
        out += [tube("LID WHEEL", "red", [(x + .13 * math.cos(q), y + .13 * math.sin(q), z + .70) for q in np.linspace(0, 6.283, by(16, 10, 6), endpoint=False)], .016, by(7, 5, 4), closed=True), cyl("LID SCREW", "steel", (x, y, z + .58), (x, y, z + .73), .025, 8), box("LID WHEEL", "red", (.26, .03, .02), (x, y, z + .70), .003, seg=0), box("LID WHEEL", "red", (.03, .26, .02), (x, y, z + .70), .003, seg=0)]
    return K.boxed(out)


def _vent(at):
    """A tank's air pipe with its flame screen."""
    x, y, z = at
    return [cyl("AIR PIPE", "house", (x, y, z), (x, y, z + 1.9), .07, by(14, 9, 5)), cyl("AIR PIPE HEAD", "red", (x, y, z + 1.85), (x, y, z + 2.12), .15, by(18, 10, 6), bevel=.04)]


def _sign(at, s):
    x, y, z = at
    f = K.face((x + (1.6 if s > 0 else -1.6), y, z), (-s, 0, 0), (0, 0, 1), 3.2, .6)
    return [box("SIGN", "white", (3.3, .03, .62), (x, y - s * .02, z + .28), .005)] + K.letters("NO SMOKING", .30, lambda a, t: (f.space(E([1.6 + a, .28 + t]), .003), f.n), "red", "SIGN") + [box("SIGN POST", "gear", (.05, .05, .4), (x + d, y - s * .06, z - .15), .005) for d in (-1.3, 1.3)]


def _hose_crane(v, g, parts, moves, at, q):
    """A post with a jib that turns, a hose in a saddle: at rest it lies along the deck, at work it hangs over the side to a ship."""
    x, y, z = at
    h, L = 5.2 * q, min(9.5, g.b + 2.0)
    a = math.radians({"rest": 180.0, "port": 82.0, "starboard": -82.0}[v.hose])
    P = [cyl("HOSE CRANE", "crane", (0, 0, h * .62), (0, 0, h), .24 * q, by(26, 14, 7)), box("HOSE JIB", "crane", (L, .26 * q, .34 * q), (L / 2 - .4, 0, h + .10), .03), tube("HOSE JIB STAY", "crane", [(0, 0, h + 1.25 * q), (L * .72, 0, h + .27 * q)], .045, by(10, 7, 4)), cyl("HOSE CRANE HEAD", "crane", (0, 0, h), (0, 0, h + 1.35 * q), .13 * q, by(18, 10, 6)),
         box("HOSE WINCH", "gear", (.34, .40, .26), (.75, 0, h + .27 * q + .10), .02), cyl("HOSE WINCH", "gear", (.75, -.28, h + .27 * q + .26), (.75, .28, h + .27 * q + .26), .18, by(20, 11, 6))]
    R = E([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
    s = 1 if v.hose != "starboard" else -1
    P += [cyl("HOSE SADDLE", "crane", (L - .6, -.16, h - 1.25), (L - .6, .16, h - 1.25), .55 * q, by(30, 16, 8)), tube("HOSE WIRE", "gear", [(L - .6, 0, h - .05), (L - .6, 0, h - .7)], .014, 4)] if v.hose != "rest" else [tube("HOSE WIRE", "gear", [(L - .6, 0, h - .05), (L - .6, 0, h - 1.0)], .014, 4), cyl("HOOK", "signal", (L - .6, 0, h - 1.3), (L - .6, 0, h - 1.0), .10, by(14, 8, 5))]
    node = "hose_jib"
    parts += [cyl("HOSE CRANE POST", "crane", (x, y, z), (x, y, z + h * .64), .30 * q, by(28, 15, 8)), cyl("POST FOOT", "crane", (x, y, z), (x, y, z + .06), .62 * q, by(28, 15, 8))] + ([tube("POST RIB", "crane", [(x + .28 * q * math.cos(t), y + .28 * q * math.sin(t), z + .7), (x + .60 * q * math.cos(t), y + .60 * q * math.sin(t), z + .06)], .035, 5) for t in np.arange(8) * math.pi / 4] if not light() else [])
    parts += [p.moved(R, (x, y, z), node=node) for p in P]
    moves[node] = Move((x, y, z), (0, 0, 1), "turn", -180 - (math.degrees(a) if a < 3 else 0), 180 - (math.degrees(a) if a < 3 else 180), title="Hose crane")
    x = g.mani
    if v.hose == "rest":                                                                                     # the hose lies in long bends on deck
        S = [(x - .5, s * (g.b - 2.0), z + .75), (x - 1.6, s * (g.b - 2.1), z + .16), (x - 6.0, s * (g.b - 2.35), z + .11), (x - 12.0 * g.k, s * (g.b - 2.15), z + .11), (x - 12.8 * g.k, s * (g.b - 2.55), z + .11), (x - 11.5 * g.k, s * (g.b - 2.95), z + .11), (x - 4.0, s * (g.b - 2.80), z + .11)]
        parts += [tube("HOSE", "rubber", F._soft(S, .8), .10, by(16, 10, 6))]
    else:
        top = E(at) + R @ E([L - .6, 0, h - .68])
        a_, b_ = E([x + .5, s * (g.b - 1.2), z + .75]), E([x + 1.6, s * (g.b + 6.5), z + 3.6])
        n = by(26, 16, 8)

        def sag(p, q_, d):
            t = np.linspace(0, 1, n)[:, None]
            return p + (q_ - p) * t - E([0, 0, 1.]) * d * 4 * t * (1 - t)
        w1 = sag(a_, top + E([0, -s * .5, -.1]), .55)
        w2 = sag(top + E([0, s * .5, -.1]), b_, 1.3)
        parts += [tube("HOSE", "rubber", np.concatenate([w1, [top + E([0, 0, .10])], w2]), .10, by(16, 10, 6)), cyl("FLANGE", "steel", b_, b_ + E([0, s * .10, .04]), .19, by(20, 11, 6))]


def _pump_cabin(v, g, parts, moves, lamps):
    a, c = g.back, g.front
    p, mv = cabin(a, c, 0.0, g.w, g.main + .04, windows=(1, 2, 0, 2), door="y-", mat="house" if v.colour == "house" else "funnel", roof="house")
    parts += p
    moves.update(mv)
    if not light():
        parts += K.buoy((a - .02, .5, g.main + 1.6), (-1, 0, 0), .33) + [box("LOCKER", "red", (.55, 1.0, 1.1), (c + .32, -.4, g.main + .56), .02)]


# --------------------------------------------------------------------------------------------- floating crane
class Floating(Box):
    """Drawn at 30 x 11.4 m."""
    base, corner, rake, area = 30.0, (.3, .3), ((3.6, .62), (3.6, .62)), (.40, .80)

    def __init__(self, L, B, D, T):
        super().__init__(L, B, D, T)
        self.q = min(1.35, max(.80, self.k ** .7))
        self.at = self.X(9.2)                                              # the crane's middle
        self.pin = (1.55 * self.q, 2.35 * self.q)                          # its boom's pin: before the middle, over the deck
        self.boom = .80 * L
        self.back = self.x0 + .75
        self.front = self.back + 3.0
        self.w, self.y = 1.22, -(self.b - 1.75) if self.b > 4.2 else 0.0


def _crane(v, g, parts, moves):
    """A revolving crane: a tub, the ring, bed with machine house, cab, counterweight and A-frame, a lattice boom held by ropes, block and hook. Drawn in the pose asked for."""
    q, z0 = g.q, g.main
    c = E([g.at, 0, z0])
    a, t = math.radians(v.up), math.radians(v.turn)
    parts += [cyl("CRANE TUB", "gear", (c[0], 0, z0), (c[0], 0, z0 + 1.05 * q), 1.55 * q, by(48, 24, 10), r2=1.40 * q), cyl("SLEW RING", "steel", (c[0], 0, z0 + 1.05 * q), (c[0], 0, z0 + 1.28 * q), 1.48 * q, by(48, 24, 10)), cyl("CRANE FOOT", "gear", (c[0], 0, z0), (c[0], 0, z0 + .05), 2.0 * q, by(48, 24, 10))]
    if not light():
        parts += [box("TUB RIB", "gear", (.45 * q, .04, .8 * q), (0, 0, 0), .005, seg=0).moved(E([[math.cos(w), -math.sin(w), 0], [math.sin(w), math.cos(w), 0], [0, 0, 1]]), c + E([1.68 * q * math.cos(w), 1.68 * q * math.sin(w), .42 * q])) for w in np.arange(12) * math.pi / 6]
    h = 1.28 * q
    P, w = [], 1.45 * q
    P += [box("CRANE BED", "crane", (5.6 * q, 2.5 * q, .42 * q), (-.75 * q, 0, h + .21 * q), .03), box("COUNTERWEIGHT", "gear", (.95 * q, 2.9 * q, 1.5 * q), (-3.65 * q, 0, h + .80 * q), .08)]
    m0, m1, top = -3.05 * q, .55 * q, h + 2.55 * q
    O = [(m1, -w), (m1, w), (m0, w), (m0, -w)]

    def work(k):
        for s in (1, -1):
            i = G.facing(k, (0, s))
            u = k.wall(0, i)
            n = max(1, int(u.w / 1.1))
            for j in range(n):
                k.bits += K.louvre(u, u.w * (j + .14) / n, .45 * q, u.w / n * .72, 1.3 * q, "crane" if j % 2 else "louvre")
    got, _mv = G.deckhouse(O, h + .42 * q, top, work, mat="crane", roof="crane", edge=.04, rim=False)
    P += got
    # the cab hangs outside the bed at starboard, its panes lean in below; a landing with a rail and a ladder behind it
    cw, cy = max(.58, .60 * q), -w - .12 - max(.58, .60 * q)
    ca, cb = -.75 * q, max(1.15 * q, -.75 * q + 2.05)
    p, mv, _r, _T = G.bridge([(cb, cw - .06), (cb - .10, cw), (ca + .06, cw), (ca, cw - .06)], h + .30 * q, h + .80 * q, h + .30 * q + 2.05, .06, .0, .06, "aft", panes=1.4 * q, over=.03, mat="crane", fascia="crane", helm=v.helm == "yes", chairs=1, desk=.7, floor=h + .30 * q, wipers=False, title="Door of the crane's cab")
    P += [e.moved(t=(0, cy, 0), node=e.node) for e in p]
    cab = mv
    fz = h + .30 * q
    P += [box("CAB BEAM", "crane", (.18 * q, 2 * cw + .5, .20 * q), (u, cy + .25, fz - .10 * q), .02) for u in (ca + .15, cb - .25)] + [box("CAB LANDING", "grating", (.95, 2 * cw, .04), (ca - .50, cy, fz - .03), .006), box("CAB BEAM", "crane", (.10, 2 * cw + .4, .12), (ca - .90, cy + .2, fz - .10), .01)]
    P += K.rail([(ca - .96, cy + cw - .04, fz), (ca - .96, cy - cw + .04, fz), (ca - .06, cy - cw + .04, fz)], 1.0, step=.9) + F.ladder((ca - .28, cy + cw + .02 - 2 * cw - .03, .30), (ca - .28, cy - cw - .01, fz + .95), .40)
    # A-frame
    af = E([-1.35 * q, 0, h + 4.3 * q])
    for s in (1, -1):
        P += [tube("A FRAME", "crane", [(.35 * q, s * 1.0 * q, h + .4 * q), (af[0], s * .75 * q, af[2])], .095 * q, by(14, 9, 5)), tube("A FRAME", "crane", [(-2.95 * q, s * 1.0 * q, h + .4 * q), (af[0], s * .75 * q, af[2])], .070 * q, by(12, 8, 5))]
    P += [cyl("A FRAME HEAD", "gear", (af[0], -.85 * q, af[2]), (af[0], .85 * q, af[2]), .15 * q, by(20, 11, 6))]
    # boom
    pin = E([g.pin[0], 0, g.pin[1]])
    d = E([math.cos(a), 0, math.sin(a)])
    n_ = E([-math.sin(a), 0, math.cos(a)])
    L = g.boom
    tipw, mid = .45 * q, 1.25 * q
    foot = pin + d * 3.0 * q
    head = pin + d * (L - 2.2 * q)
    r = .052 * q
    P += ship_kit.lattice("BOOM", "crane", tuple(pin), tuple(foot), (1.7 * q, .30 * q), (mid, mid), 2, r, up=tuple(n_)) + ship_kit.lattice("BOOM", "crane", tuple(foot), tuple(head), (mid, mid), (mid, mid), max(4, int((L - 5) / (1.35 * q))) if not light() else 3, r, up=tuple(n_)) + ship_kit.lattice("BOOM", "crane", tuple(head), tuple(pin + d * L), (mid, mid), (tipw, tipw), 2, r, up=tuple(n_))
    tip = pin + d * L
    side = .30 * q
    P += [cyl("BOOM PIN", "gear", tuple(pin + E([0, -.95 * q, 0])), tuple(pin + E([0, .95 * q, 0])), .10 * q, by(16, 9, 6)), cyl("BOOM SHEAVE", "gear", tuple(tip + E([0, -.22 * q, 0])), tuple(tip + E([0, .22 * q, 0])), side, by(28, 15, 8)), box("BOOM HEAD", "crane", (.55 * q, .62 * q, .16 * q), (0, 0, 0), .02).moved(np.stack([d, E([0, 1., 0]), n_], 1), tuple(tip - d * .25 * q + n_ * .15 * q))]
    # ropes: the pendants from the A-frame to the boom's head, the hoist rope over it
    P += [tube("PENDANT", "gear", [(af[0], s * .5 * q, af[2] + .1), tuple(head + n_ * mid * .52 + E([0, s * mid * .42, 0]))], .024 * q, 5) for s in (1, -1)] + [tube("LUFFING WIRE", "gear", [(af[0] - .1, y * q, af[2] - .1), (-2.6 * q, y * q, top - .1)], .012, 4) for y in (-.3, -.1, .1, .3)]
    roll = head + n_ * (mid * .5 + .30 * q)                                                                 # the hoist rope: over the A-frame, a roller on the boom, the sheave at its head
    P += [tube("HOIST ROPE", "gear", [(-1.9 * q, 0, top - .1), (af[0] - .1, 0, af[2] + .24 * q), (af[0] + .1, 0, af[2] + .24 * q), tuple(roll + n_ * .14 * q), tuple(tip + n_ * side)], .014, 4), cyl("ROPE ROLLER", "gear", tuple(roll - E([0, .22 * q, 0])), tuple(roll + E([0, .22 * q, 0])), .14 * q, by(18, 10, 6)), cyl("ROPE SHEAVE", "gear", (af[0], -.07, af[2]), (af[0], .07, af[2]), .24 * q, by(26, 14, 8))]
    P += [tube("ROLLER STAND", "crane", [tuple(roll + E([0, y * q, 0])), tuple(head + n_ * mid * .5 + d * e_ * q + E([0, y * q, 0]))], .035 * q, 6) for y in (-.24, .24) for e_ in (-.3, .3)]
    hang = tip + E([side * .9, 0, 0]) if v.up > 20 else tip + E([side, 0, 0])
    drop = max(1.6 * q, tip[2] - v.hook) if v.load != "none" else (3.2 * q if v.up > 20 else 1.55 * q)
    hook = hang - E([0, 0, drop])
    P += [tube("HOIST ROPE", "gear", [tuple(hang + E([0, y, 0])), tuple(hook + E([0, y, .75 * q]))], .014, 4) for y in (-.09, .09)]
    P += [box("HOOK BLOCK", "signal", (.42 * q, .34 * q, .62 * q), tuple(hook + E([0, 0, .52 * q])), .05), cyl("HOOK SHEAVE", "gear", tuple(hook + E([0, -.10, .62 * q])), tuple(hook + E([0, .10, .62 * q])), .24 * q, by(24, 13, 7)), tube("HOOK", "gear", [tuple(hook + E([x, 0, y]) * q) for x, y in ((0, .22), (0, .06), (.13, -.03), (.14, -.17), (.02, -.26), (-.11, -.20), (-.13, -.08))], [.05 * q] * 4 + [.055 * q, .045 * q, .02 * q], by(12, 8, 5))]
    if v.load != "none":
        low = hook - E([0, 0, .22 * q])
        P += _load(v.load, low, q)
    R = E([[math.cos(t), -math.sin(t), 0], [math.sin(t), math.cos(t), 0], [0, 0, 1]])
    parts += [p.moved(R, tuple(c), node="crane" if p.node == "body" else p.node) for p in P]
    moves["crane"] = Move(tuple(c), (0, 0, 1), "turn", -180, 180, title="Crane, round")
    from dataclasses import replace
    for k, o in cab.items():                                                                                 # the cab's door goes round with her
        moves[k] = replace(o, at=tuple(R @ (E(o.at) + [0, cy, 0]) + c), axis=tuple(R @ E(o.axis)), on="crane" if o.on == "body" else o.on)


def _load(kind, at, q):
    x, y, z = at
    if kind == "block":                                                                                     # a concrete quay block in four slings
        s, h = 1.15 * q, 2.4 * q
        out = [box("BLOCK", "concrete", (2 * s, 1.6 * s, 1.3 * s), (x, y, z - h - .65 * s), .04)]
        return out + [tube("SLING", "gear", [(x, y, z), (x + a * s * .8, y + b * s * .62, z - h)], .018, 5) for a in (1, -1) for b in (1, -1)] + [cyl("LIFTING EYE", "steel", (x + a * s * .8, y + b * s * .62, z - h), (x + a * s * .8, y + b * s * .62, z - h + .07), .05, 8) for a in (1, -1) for b in (1, -1)]
    L, r = 9.0 * q, .28 * q                                                                                 # a tube pile, upright
    return [cyl("PILE", "rusty", (x, y, z - .8 * q - L), (x, y, z - .8 * q), r, by(30, 16, 8)), cyl("PILE", "dark", (x, y, z - .8 * q), (x, y, z - .8 * q + .004), r * .92, by(28, 15, 8))] + [tube("SLING", "gear", [(x, y, z), (x, y + s * r, z - 1.1 * q)], .018, 5) for s in (1, -1)]


def _floating(v, g, f, parts, moves, lamps):
    X, z0, b, q = g.X, g.main, g.b, g.q
    _crane(v, g, parts, moves)
    pa, pc = g.at + 4.6 * q, X(26.0)
    parts += G.planks(pa, pc, -b + .9, b - .9, z0)
    parts += G.both(K.strip(f.rim(z0 - .14, .005, .995, by(30, 14, 6), 0)[0], .09, .20)) + (tyres(f, z0 - .35, 3.0, .44, .26, .29, .03, .97, (X(22.0) - 2.2, X(22.0) + 2.2)) if v.fender == "tyres" else [])
    for x in (X(1.5), X(28.4)):                                                                              # four winches with their anchor wires
        for s in (1, -1):
            d = -1 if x < 0 else 1
            if x > 0 or s > 0 or not g.y:
                parts += G.tow_winch((x - d * 1.7, s * (b - 1.6), z0), .42 * q, .24, 1, 90 - d * 90, motor=0) if x > 0 or (s > 0 and g.y) else []
            if x < 0 and s < 0 and g.y:                                                                     # (the cabin stands there)
                continue
            parts += G.roller((x + d * .45, s * (b - .85), z0 + .13), (x + d * .45, s * (b - .30), z0 + .13), .10)
            if v.anchors == "out":
                parts += [tube("ANCHOR WIRE", "gear", [(x - d * 1.4, s * (b - 1.6), z0 + .7), (x + d * .45, s * (b - .58), z0 + .33), (x + d * 11, s * (b + 8.0), -.8)], .018, 5)]
    for x in (X(6.0), X(15.0), X(24.0)):
        parts += G.both(K.bitts((x, b - .42, z0), 0, 1.1, "gear"))
    # the cradle in which the boom lies
    L = g.boom
    xk = min(g.at + g.pin[0] + .80 * L, g.x1 - .9)
    zk = z0 + g.pin[1] + (xk - g.at - g.pin[0]) * math.sin(math.radians(4.0)) - .625 * q - .16
    parts += [q_ for s in (1, -1) for q_ in (tube("BOOM CRADLE", "yellow", [(xk, s * 1.05 * q, z0), (xk, s * .75 * q, zk)], .08, by(12, 8, 5)), tube("BOOM CRADLE", "yellow", [(xk - .9, s * 1.05 * q, z0), (xk, s * .78 * q, zk - .3)], .05, by(10, 7, 4)))] + [box("BOOM CRADLE", "yellow", (.22, 1.7 * q, .14), (xk, 0, zk), .02), box("CRADLE WOOD", "timber", (.24, 1.5 * q, .08), (xk, 0, zk + .10), .01)]
    parts += rails(f, z0, ((.06, .47), (.53, .94)), 1.0, 1.9, -.12)
    if v.deck == "load":
        z = z0 + .06
        n = pc - pa
        parts += [box("BLOCK", "concrete", (2.1 * q, 1.7 * q, 1.4 * q), (pa + .30 * n, s * .50 * b, z + .70 * q + (.10)), .04) for s in (1, -1)] + [box("BEARER", "timber", (.16, 1.7 * q, .10), (pa + .30 * n + d, s * .50 * b, z + .05), .01) for s in (1, -1) for d in (-.6 * q, .6 * q)]
        parts += K.crate((pa + .72 * n, -.55 * b, z), 1.6, 1.1, .9, "crate_tan", "crate_tan", 5) + _slings((pa + .70 * n, .50 * b, z)) + [q_ for s in (1, -1) for a_ in (-.6 * q, .6 * q) for q_ in (tube("LIFTING EYE", "steel", [(pa + .30 * n + a_, s * .50 * b - .09, z + 1.49 * q), (pa + .30 * n + a_, s * .50 * b - .07, z + 1.64 * q), (pa + .30 * n + a_, s * .50 * b + .07, z + 1.64 * q), (pa + .30 * n + a_, s * .50 * b + .09, z + 1.49 * q)], .016, 6), *K.boxed([G.chain((pa + .30 * n + a_ * .6, s * .50 * b - 1.35 * q, z + .02), (pa + .30 * n + a_ * .6, s * .50 * b - .85 * q, z + 1.52 * q), .013, "steel"), G.chain((pa + .30 * n + a_ * .6, s * .50 * b - .85 * q, z + 1.52 * q), (pa + .30 * n + a_ * .6, s * .50 * b + .85 * q, z + 1.52 * q), .013, "steel"), G.chain((pa + .30 * n + a_ * .6, s * .50 * b + .85 * q, z + 1.52 * q), (pa + .30 * n + a_ * .6, s * .50 * b + 1.35 * q, z + .02), .013, "steel")]))]
        parts += [q_ for s in (1, -1) for q_ in _mark((pa + .30 * n, s * .50 * b, z + .10), 2.1 * q, 1.7 * q, ("B1", "B2")[s < 0])] if not light() else []
    if not light():
        parts += lids([(X(m), s * .82 * b) for m in (4.5, 13.0, 21.0) for s in (1, -1)], z0, .30) + K.coil((X(26.9), .30 * b, z0), .42, 6, .05, "rope", 3) + F.ladder((X(12.0), -b - .06, -.55), (X(12.0), -b - .06, z0 + .1), .42)
    if v.people != "none":
        G.people(v, [(((pa + .55 * (pc - pa), .05 * b, z0 + .06, 150),), "OPERATOR", 1.81, 0), (((X(4.6), .55 * b, z0, 20), (X(27.0), -.5 * b, z0, 180)), "STANDING", 1.77, 1)], parts, z0)
    lamps += lights(parts, (X(5.0), b - .06, z0 + 1.15), (g.front + .40, g.y), (g.x0 + .05, z0 + .9), 4.6, z0)
    parts += [box("LAMP BOARD", "gear", (.5, .05, .4), (X(5.0), s * (b - .09), z0 + 1.0), .01) for s in (1, -1)] + [box("LAMP BOARD POST", "gear", (.06, .06, 1.0), (X(5.0), s * (b - .12), z0 + .5), .01) for s in (1, -1)] + [cyl("STERN LAMP POST", "gear", (g.x0 + .09, 0, z0), (g.x0 + .09, 0, z0 + .95), .035, by(10, 7, 5))]


def _mark(at, l, b, text):
    """The number painted on a block, both sides."""
    x, y, z = at
    out = []
    for s in (1, -1):
        f = K.face((x + s * l / 2, y + s * (b / 2 + .001), z), (-s, 0, 0), (0, 0, 1), l, 1.2)
        out += K.letters(text, .34, lambda a, t, f=f: (f.space(E([l / 2 + a, .45 + t]), .003), f.n), "signal", "BLOCK MARK")
    return out


def _slings(at):
    x, y, z = at
    return K.coil((x, y, z), .45, 5, .028, "steel", 3) + K.coil((x + .8, y - .2, z), .38, 5, .026, "steel", 6) + [box("SHACKLES", "crate", (.6, .5, .4), (x + .1, y - 1.1, z + .2), .02)]


def _floating_extent(g, f):
    return g.x0 - .4, max(g.x1 + .4, g.at + g.pin[0] + g.boom + .4 * g.q), g.b + .36, g.main + 1.28 * g.q + 4.6 * g.q, g.T + .02


def _floating_far(v, g):
    q, z = g.q, g.main
    a, t = math.radians(v.up), math.radians(v.turn)
    R = E([[math.cos(t), -math.sin(t), 0], [math.sin(t), math.cos(t), 0], [0, 0, 1]])
    B = E([[math.cos(a), 0, -math.sin(a)], [0, 1, 0], [math.sin(a), 0, math.cos(a)]])
    P = slabs(("CRANE HOUSE", "crane", -4.1 * q, .6 * q, 1.4 * q, 1.0 * q, 3.8 * q)) + [box("BOOM", "crane", (g.boom, .7 * q, .7 * q), (g.boom / 2, 0, 0), 0, seg=0).moved(B, (g.pin[0], 0, g.pin[1]))]
    return [p.moved(R, (g.at, 0, z)) for p in P] + slabs(("CRANE TUB", "gear", g.at - 1.4 * q, g.at + 1.4 * q, 1.4 * q, z, z + 1.2 * q))


FENDER = pick("fender", "Along the side", (("tyres", "Strip and tyres"), ("strip", "Strip", .8)))
PEOPLE = pick("people", "People on deck", (("crew", "At their work"), ("none", "Nobody", .5)))
END = dict(limits=(140000, 56000, 6200))
MODULES = (
    hull("pontoon_hull", "Work pontoon with two spuds", Pontoon, _pontoon, lambda g, f: (g.x0 - .36, g.x1 + .36, g.b + .36, 15.2 * min(1.25, max(.75, g.k ** .5)), g.T + .12), ships=(14, 48), name=lambda g: (g.X(22.0), g.main - .74), stern=None, size=.42, **END,
         far=lambda v, g: slabs(("SPUD", "gear", g.X(.85), g.X(1.45), (-g.b + .65, -g.b + 1.25), -g.T, 12 * g.k ** .5), ("SPUD", "gear", g.X(28.4), g.X(29.0), (g.b - 1.25, g.b - .65), -g.T, 12 * g.k ** .5), ("PLANKS", "timber", g.front + 1.0, g.X(26.6), g.b - .75, g.main, g.main + .06), *((("LOAD", "gear", g.X(12), g.X(24), .5 * g.b, g.main, g.main + .9),) if v.deck != "clear" else ())),
         fields=(pick("spuds", "The spuds", (("up", "Up"), ("down", "Down, she stands fast", .0))), pick("deck", "On the planks", (("piles", "Sheet piles and tubes"), ("stone", "A heap of stone", .7), ("clear", "Nothing", .7))), pick("rails", "Rails", (("yes", "Yes"), ("no", "No", .4))), FENDER, PEOPLE)),
    house("site_cabin", "Site cabin", Pontoon, _site_cabin, lambda g: (g.back, g.front), _site_rooms, lambda g: 2.6, lambda g: (g.front, g.main + 1.7), ships=(14, 48), far=_site_far, limits=(45000, 18000, 1500), fields=(COLOUR,)),
    hull("bunker_hull", "Tank barge with pipes and a hose crane", Bunker, _bunker, lambda g, f: (g.x0 - .40, g.x1 + .40, g.b + .46, g.main + 7.4 * min(1.1, max(.75, g.k ** .5)), g.T + .02), ships=(38, 90), name=lambda g: (g.X(55.5), g.main - .92), stern=lambda g: (0, g.main - 1.12), size=.55, port=.24, **END,
         far=lambda v, g: slabs(("PIPES", "red", g.X(12), g.X(58), .9, g.main + .3, g.main + .6), ("HOSE CRANE", "crane", g.mani - .3, g.mani + .3, .3, g.main, g.main + 6)), fields=(pick("hose", "The hose crane", (("rest", "At rest along the deck"), ("port", "Over port, to a ship", 0), ("starboard", "Over starboard, to a ship", 0))), PEOPLE)),
    house("pump_cabin", "Cabin for the pumps", Bunker, _pump_cabin, lambda g: (g.back, g.front), _site_rooms, lambda g: 3.4, lambda g: (g.front, g.main + 1.7), ships=(38, 90), far=_site_far, limits=(45000, 18000, 1500), fields=(COLOUR,)),
    hull("floating_crane_hull", "Pontoon with a revolving crane", Floating, _floating, _floating_extent, ships=(18, 48), far=_floating_far, name=lambda g: (g.X(22.0), g.main - .74), stern=None, size=.42, **END,
         fields=(Number("up", "The boom stands at", 4, 78, 1, "°", True, "Cranes"), Number("turn", "Turned from the bow to port", -180, 180, 1, "°", True, "Cranes"), pick("load", "On the hook", (("none", "Nothing"), ("block", "A concrete block", 0), ("pile", "A tube pile", 0)), "Cranes"), Number("hook", "The hook's height over the deck", 2, 40, .5, "m", True, "Cranes"),
                 pick("helm", "Someone in the crane", (("yes", "Yes"), ("no", "No", .5)), "Cranes"), pick("anchors", "Anchor wires", (("in", "On the winches"), ("out", "Out to all sides", 0))), pick("deck", "On the planks", (("load", "Blocks, boxes, slings"), ("clear", "Nothing", .8))), FENDER, PEOPLE),
         auto={"up": lambda f: 4.0, "turn": lambda f: 0.0, "hook": lambda f: 6.0}),
    house("crane_cabin", "Cabin for the crew", Floating, _site_cabin, lambda g: (g.back, g.front), _site_rooms, lambda g: 1.6, lambda g: (g.front, g.main + 1.7), ships=(18, 48), far=_site_far, limits=(45000, 18000, 1500), fields=(COLOUR,)),
)
