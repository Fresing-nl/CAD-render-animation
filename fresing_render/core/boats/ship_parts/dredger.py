"""Small cutter dredger (task 0892d): a pontoon with a slot at the bow in which her ladder goes down – a long beam with the cutter and the suction pipe –, a yellow frame over it, winches, a
control cabin, the engine house, two spuds at the stern on which she steps forward, and a pipe that floats away behind her with what she digs."""
import math

import numpy as np

from .. import boat_kit as K, fit as F, harbour_kit as G
from ..boat_kit import box, by, cyl, light
from ..model import Move
from ..ship_frame import Number
from ...vehicles.kit import revolve, tube
from ._barge import Box, bollard, cabin, floating_pipe, lids, pipe, rails, spud, tyres, valve
from ._harbour import aerial, house, hull, pick, roof, slabs

E = np.array


class Dredge(Box):
    """Drawn at 16.5 m of hull x 6.0 m."""
    base, corner, rake, bilge, area = 16.5, (.15, .15), ((1.2, .45), (2.2, .55)), .12, (.12, .30)

    def __init__(self, L, B, D, T):
        super().__init__(L, B, D, T)
        self.q = self.k ** .6                                              # how machines grow with her
        self.slot = .80 * self.q
        self.pivot = (self.X(9.9), self.main - .25)
        self.long = 11.0 * self.k
        self.back, self.front = self.X(8.05), self.X(8.05) + 2.35 * min(1.25, self.q)
        self.floor = self.main + 1.15
        self.w = min(1.35 * min(1.2, self.q), self.b - .9)

    def cut(self, form, M, fine):
        return M - G.S.box((self.pivot[0] - .6, self.x1 + 1), (-self.slot, self.slot), (-99, 99))

    def angle(self, dig):
        """The ladder's angle for a digging depth, degrees under level; 0 = up at rest, its head over the water."""
        return -4.0 if dig <= 0 else math.degrees(math.asin(min(.75, (dig + self.pivot[1]) / (self.long + .6 * self.q))))


def _ladder(v, g, parts, moves):
    x, z = g.pivot
    q, L, a = g.q, g.long, math.radians(g.angle(v.dig))
    P = []
    w, h = .62 * q, .55 * q
    # two long girders with braces, the suction pipe between them, the cutter's shaft on top
    for s in (1, -1):
        P.append(box("LADDER", "yellow", (L - 1.0 * q, .13 * q, h), (L / 2 - .3 * q, s * w, 0), .015))
    n = max(4, int(L / 1.5))
    for k in range(n + 1):
        t = -.6 * q + (L - .9 * q) * k / n
        P.append(box("LADDER CROSS", "yellow", (.16 * q, 2 * w, .16 * q), (t + .3 * q, 0, h * .32), .01))
        if k < n and not light():
            u = -.6 * q + (L - .9 * q) * (k + 1) / n
            P.append(tube("LADDER BRACE", "yellow", [(t + .3 * q, w * (1 if k % 2 else -1), h * .34), (u + .3 * q, w * (-1 if k % 2 else 1), h * .34)], .045 * q, 7))
    P += [cyl("SUCTION PIPE", "crate_blue", (-.2, 0, -.12 * q), (L - .3 * q, 0, -.12 * q), .20 * q, by(24, 14, 7)), cyl("SHAFT", "steel", (L * .45, 0, h * .32 + .20 * q), (L - .2 * q, 0, h * .32 - .02), .075 * q, by(14, 9, 6)), cyl("CUTTER MOTOR", "gear", (L * .36, 0, h * .32 + .26 * q), (L * .47, 0, h * .32 + .22 * q), .25 * q, by(24, 13, 7), bevel=.03),
          cyl("LADDER PIN", "steel", (0, -g.slot - .05, 0), (0, g.slot + .05, 0), .13 * q, by(20, 11, 7))]
    P += [box("LADDER HEAD", "yellow", (.75 * q, 2 * w + .1, .75 * q), (L - .55 * q, 0, .02), .05), cyl("LADDER SHEAVE", "gear", (L - 1.7 * q, -.12, h * .5 + .28 * q), (L - 1.7 * q, .12, h * .5 + .28 * q), .24 * q, by(26, 14, 8)), box("SHEAVE CHEEK", "yellow", (.30 * q, .34, .36 * q), (L - 1.7 * q, 0, h * .42 + .1), .02)]
    c = _cutter(q)
    R = E([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
    at = E([x, 0, z])
    head = at + R @ E([L - .15 * q, 0, .02])
    parts += [p.moved(R, at) for p in P] + [p.moved(R, head, node="cutter") for p in c]
    moves["cutter"] = Move(tuple(head), tuple(R @ E([1., 0, 0])), free=True, title="Cutter")
    return at + R @ E([L - 1.7 * q, 0, h * .5 + .28 * q + .24 * q]), at + R @ E([L - .9 * q, 0, 0])


def _cutter(q):
    """The cutter head: a hub, a ring at its foot and six curved arms with teeth."""
    out = [F.outward(revolve("CUTTER HUB", "gear", [(0, .95 * q), (.12 * q, .92 * q), (.22 * q, .70 * q), (.20 * q, .1), (.18 * q, -.1), (0, -.1)], by(24, 14, 7), "x", 32)),
           F.outward(revolve("CUTTER RING", "gear", [(.46 * q, -.10 * q), (.60 * q, -.10 * q), (.60 * q, .10 * q), (.46 * q, .10 * q)], by(36, 20, 9), "x", 32, closed=True))]
    if light():
        return out
    for k in range(6):
        P = []
        for t in np.linspace(0, 1, by(9, 6, 4)):
            r, x, a = q * (.53 * (1 - t ** 2.2) + .16), q * .92 * t, k * math.pi / 3 + 1.0 * t
            P.append((x, r * math.cos(a), r * math.sin(a)))
        out.append(tube("CUTTER ARM", "gear", P, [.085 * q] * (len(P) - 1) + [.06 * q], by(9, 6, 4)))
        for (x, y, z) in P[1:-1:by(1, 2, 2)]:
            n = E([.45, y, z]) / np.linalg.norm([.45, y, z])
            out.append(cyl("CUTTER TOOTH", "steel", E([x, y, z]) + n * .04 * q, E([x, y, z]) + n * .22 * q, .045 * q, 6, r2=.012))
    return K.boxed(out)


def _gear(v, g, f, parts, moves, lamps):
    X, z0, b, q = g.X, g.main, g.b, g.q
    sx, sy = g.pivot[0] - .6, g.slot
    # frame over the bow: two legs each side, leaning forward, a head beam with the sheave, stays aft
    fx, fz = X(15.2) + 1.2 * q, z0 + 3.7 * q
    for s in (1, -1):
        y0, y1 = s * (sy + .55 * q), s * .42 * q
        parts += [tube("FRAME LEG", "yellow", [(X(15.2), y0, z0), (fx, y1, fz)], .135 * q, by(18, 10, 6)), box("FRAME FOOT", "yellow", (.55 * q, .40 * q, .10), (X(15.2), y0, z0 + .05), .01), tube("FRAME STAY", "yellow", [(X(11.3), y0, z0 + .1), (fx - .05, y1, fz - .08)], .055 * q, by(12, 8, 5))]
        if not light():
            m = .55
            parts.append(tube("FRAME BRACE", "yellow", [(X(15.2) + (fx - X(15.2)) * m, y0 + (y1 - y0) * m, z0 + (fz - z0) * m), (X(15.2) + (fx - X(15.2)) * m, 0, z0 + (fz - z0) * m)], .055 * q, by(10, 7, 4)))
    parts += [cyl("FRAME HEAD", "yellow", (fx, -.62 * q, fz), (fx, .62 * q, fz), .15 * q, by(20, 11, 6)), cyl("FRAME SHEAVE", "gear", (fx + .10, -.10, fz - .42 * q), (fx + .10, .10, fz - .42 * q), .24 * q, by(26, 14, 8)), box("SHEAVE CHEEK", "yellow", (.16, .30, .50 * q), (fx + .10, 0, fz - .30 * q), .02)]
    hang, side = _ladder(v, g, parts, moves)
    wx = g.front + .85 * q
    parts += [tube("LADDER WIRE", "gear", [(wx, y, z0 + .8 * q), (fx + .10 - .22 * q, y, fz - .34 * q)], .014, 4) for y in (0.0,)] + [tube("LADDER WIRE", "gear", [(fx + .10 + s * .20 * q, .05 * s, fz - .50 * q), tuple(hang + E([s * .16 * q, .05 * s, -.10]))], .014, 4) for s in (1, -1)]
    # winches in a row before the cabin: the ladder's in the middle, the swing winches beside it
    parts += G.tow_winch((wx, 0, z0), .40 * q, .22, 1, 180, motor=0) if sx - wx > .55 else []
    for s in (1, -1):
        y = s * (sy + .90 * q)
        parts += G.tow_winch((wx + .1, y, z0), .36 * q, .22, 1, 180, motor=0)
        end = side + E([0, s * .80 * q, .10])
        parts += [cyl("SWING SHEAVE", "gear", end - E([0, 0, .07]), end + E([0, 0, .07]), .20 * q, by(24, 13, 7)), box("SHEAVE CHEEK", "yellow", (.16 * q, .34 * q, .22), tuple(end - E([0, s * .12 * q, 0])), .015)]
        end = end + E([-.05, s * .20 * q, 0])
        parts += [cyl("FAIRLEAD", "yellow", (X(16.0), s * (sy + .95 * q), z0), (X(16.0), s * (sy + .95 * q), z0 + .55), .08, by(16, 9, 6))]
        parts += [tube("SWING WIRE", "gear", [(wx + .3, y, z0 + .65 * q), (X(16.0), s * (sy + .95 * q + .08), z0 + .35), tuple(end), tuple(end + E([1.5, s * 9.0, -.6 if v.dig > 0 else -(end[2] + .6)]))], .012, 4)] if v.dig > 0 else [tube("SWING WIRE", "gear", [(wx + .3, y, z0 + .65 * q), (X(16.0), s * (sy + .95 * q + .08), z0 + .35), tuple(end)], .012, 4)]
    # engine house aft of the cabin
    a, c = X(2.9), g.back - .25
    h = 1.75 * min(1.25, q)
    w = min(1.5 * q, b - .9)
    O = [(c, -w), (c, w), (a, w), (a, -w)]

    def work(k):
        for s in (1, -1):
            i = G.facing(k, (0, s))
            u = k.wall(0, i)
            n = max(2, int(u.w / 1.25))
            for m in range(n):
                k.bits += K.louvre(u, u.w * (m + .13) / n, h * .22, u.w / n * .74, h * .60)
    p, _mv = G.deckhouse(O, z0, z0 + h, work, mat="funnel", roof="funnel", edge=.05, rim=False)
    parts += p + [*[box("SADDLE", "gear", (.07, .34 * q, .14 * q), (a + .8 + d, .5 * w, z0 + h + .04 * q), .008) for d in (.25, 2.0 * q - 1.05)], cyl("SILENCER", "louvre", (a + .8, .5 * w, z0 + h + .21 * q), (a + 2.0 * q, .5 * w, z0 + h + .21 * q), .22 * q, by(22, 12, 7), bevel=.05), tube("EXHAUST", "louvre", F._soft([(a + .85, .5 * w, z0 + h + .21 * q), (a + .85, .5 * w, z0 + h + 1.2), (a + .60, .5 * w, z0 + h + 1.45)], .15), .085, by(14, 9, 6))]
    # the pump stands in the engine house: its pipe comes in from the ladder and leaves over the stern
    r = .175 * q
    y = 0.0                                                                                                  # (the only way free of the spuds, their winches and the stairs)
    zq = z0 + .42
    ys = -.70 * q
    parts += pipe([(g.pivot[0] - .5, -.35 * sy, z0 + .36), (g.pivot[0] - .95, ys, z0 + .36), (c - .03, ys, z0 + .36)], r, "crate_blue", 2.2, .4) + pipe([(a + .04, y, zq), (g.x0 - .25, y, zq)], r, "crate_blue", 1.6) + valve((X(1.9), y, zq + .2), 90, .9, "crate_blue")
    parts += [box("PIPE CRADLE", "gear", (.12, .5 * q, .30), (x, y, z0 + .15), .01) for x in (X(.5), X(2.4))] + [box("PIPE CRADLE", "gear", (.12, .4 * q, .26), (g.back + .5, ys, z0 + .13), .01)]
    end = (g.x0 - .25, y, zq)
    if v.line == "out":
        parts += [tube("PIPE BEND", "rubber", F._soft([end, (g.x0 - 1.0, y, zq), (g.x0 - 2.0, y - .1, .12)], .5), r * 1.12, by(18, 11, 6))] + floating_pipe((g.x0 - 1.9, y - .1, .12), [(g.x0 - 8, y + 1.0, .06), (g.x0 - 16, y - 2.5, .06), (g.x0 - 25, y + .5, .06)], r)
    else:
        parts += [F.outward(revolve("BALL JOINT", "gear", [(r * 1.5, .02), (r * 1.75, -.10 * q), (r * 1.6, -.24 * q), (r * 1.15, -.34 * q), (r * .92, -.34 * q), (r * .92, .02)], by(26, 14, 7), "x", 30, closed=True)).moved(t=end), cyl("PIPE", "dark", (end[0] - .30 * q, y, zq), (end[0] - .02, y, zq), r * .93, by(22, 12, 6))]
    # spuds outside the stern, their lifting rams
    Ls = 10.5 * q + 1.5
    for n, s in (("p", 1), ("s", -1)):
        ys = s * .52 * b
        down = {"up": 0, "one": 1.6 if s > 0 else 0, "both": 1.6}[v.spuds]
        spud(parts, moves, f"spud_{n}", X(.55), ys, z0, g.T, Ls, .23 * q, down, f"Spud, {'port' if s > 0 else 'starboard'}", water=max(1.0, v.dig if v.dig > 0 else 4.0))
    parts += rails(f, z0, ((.03, .90),), 1.0, 1.55, -.10)
    parts += tyres(f, z0 - .30, 2.4, .36, .22, .34, .08, .80) if v.fender == "tyres" else []
    parts += G.both(K.strip(f.rim(z0 - .10, .01, .99, by(30, 14, 6), 0)[0], .07, .14))
    parts += G.both(bollard((X(13.9), b - .45, z0), .8) + bollard((X(6.0), b - .42, z0), .7))
    if not light():
        parts += lids([(X(12.0), .78 * b), (X(12.0), -.78 * b), (X(2.2), .78 * b), (X(5.0), .80 * b)], z0, .25) + K.crate((X(13.0), .74 * b, z0), .9, .6, .55, "crate_blue", "crate_blue", 0) + K.coil((X(12.9), -.74 * b, z0), .27, 6, .04, "rope_new", 3)
    if v.people != "none":
        G.people(v, [(((X(7.0), .82 * b, z0, 10), (X(12.6), .7 * b, z0, 10)), "STANDING", 1.80, 0)], parts, z0)


def _house(v, g, parts, moves, lamps):
    a, c, w, z0, zf = g.back, g.front, g.w, g.main, g.floor
    # a frame of legs, the cabin on it, big panes that lean out forward
    parts += [box("CABIN LEG", "house", (.14, .14, zf - z0), (x, s * (w - .1), (zf + z0) / 2), .015) for x in (a + .12, c - .12) for s in (1, -1)] + [box("CABIN FLOOR BEAM", "house", (c - a, 2 * w, .16), ((a + c) / 2, 0, zf - .08), .02)]
    p, mv, r, T = G.bridge([(c, w - .02), (c - .05, w), (a + .05, w), (a, w - .05)], zf, zf + .72, zf + 1.95, .10, 0.0, .20, "aft", door_y=.35, panes=1.6, over=.22, fascia="funnel", helm=v.helm == "yes", chairs=1, floor=zf, desk=1.4)
    parts += p
    moves.update(mv)
    y = w + .42                                                                                             # the way up at port, a landing round the after side
    parts += [box("LANDING", "grating", (1.05, 2 * w + .80, .04), (a - .54, .40, zf - .03), .006)] + K.stairs((a + 1.45, y, z0), (a - .02, y, zf), .60, 6, "house")
    parts += K.rail([(a - .02, -w, zf), (a - 1.04, -w, zf), (a - 1.04, w + .78, zf), (a - .04, w + .78, zf)], 1.0, step=1.0)
    roof(parts, moves, lamps, a + .15, c - .10, w - .15, r, (a + .45, r - .02), 2.3, side=a + 1.1, search=1, radars=1, yards=((.5, 1.2), (.84, 1.6)), floods=3, tow=0, whips=1, down=v.mast == "down", domes=0, work=True)


def _rooms(v, g):
    a, c, w, z0, zf = g.back, g.front, g.w, g.main, g.floor
    r = zf + 2.1
    return [aerial(a + .15, w - .15, r), (a - .1, c + .35, -w - .25, w + .25, r - .1, r + .85), (a - 1.1, c, -w - .1, w + .8, z0, zf), (a - 1.1, c + .3, -w - .25, w + .8, zf, r), (a, a + 1.6, -.95, .95, r, r + 3.1) if v.mast != "down" else (a - 2.2, a + 1.8, -1, 1, r - .5, r + 1.4)]


def _house_far(v, g):
    a, c, w, z0, zf = g.back, g.front, g.w, g.main, g.floor
    return slabs(("HOUSE", "house", a, c, w, zf - .2, zf + .72), ("GLASS BAND", "frame", a + .02, c + .1, w + .05, zf + .72, zf + 1.95), ("ROOF", "funnel", a - .1, c + .3, w + .2, zf + 1.95, zf + 2.1), ("MAST", "house", a + .4, a + .5, .05, zf + 2.1, zf + 4.3))


def _far(v, g):
    a, q = math.radians(g.angle(v.dig)), g.q
    x, z = g.pivot
    L = box("LADDER", "yellow", (g.long, 1.3 * q, .6 * q), (g.long / 2, 0, 0), 0, seg=0)
    R = E([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
    return [L.moved(R, (x, 0, z))] + slabs(("ENGINE HOUSE", "funnel", g.X(2.9), g.back - .25, min(1.5 * q, g.b - .9), g.main, g.main + 1.75 * q), *(("SPUD", "gear", g.X(.35), g.X(.75), (s * .52 * g.b - .2, s * .52 * g.b + .2), -g.T, 9.5 * q) for s in (1, -1)), ("FRAME", "yellow", g.X(15.2) + .7 * q, g.X(15.2) + 1.2 * q, .5, g.main, g.main + 3.7 * q))


def _extent(g, f):
    return g.x0 - .4, g.pivot[0] + g.long + 1.1 * g.q, g.b + .30, 10.6 * g.q + 1.5, g.T + .2


def INDOORS(v):
    g = Dredge(v.length, v.beam, v.depth, v.draught)
    return [(d, y, g.floor + 1.8 - g.main, 60) for d in (-.4, .5) for y in (-.5, .5)]


SHIPS = (14, 32)
MODULES = (
    hull("dredger_hull", "Pontoon with a cutter ladder and two spuds", Dredge, _gear, _extent, ships=SHIPS, far=_far, name=lambda g: (g.X(15.0), g.main - .47), stern=lambda g: (0, g.main - .52), size=.24, port=.10, limits=(125000, 52000, 5400),
         fields=(Number("dig", "Digs at a depth of (0 = the ladder is up)", 0, 14, .5, "m", True, "Hull"), pick("spuds", "Spuds", (("up", "Both up"), ("one", "She stands on one", 0), ("both", "She stands on both", 0))), pick("line", "Floating pipe", (("off", "Taken off"), ("out", "Behind her", 0))),
                 pick("fender", "Along the side", (("tyres", "Strip and tyres"), ("strip", "Strip", .8))), pick("people", "People on deck", (("crew", "At their work"), ("none", "Nobody", .5)))), auto={"dig": lambda f: 0.0}),
    house("dredger_cabin", "Control cabin on legs", Dredge, _house, lambda g: (g.back, g.front), _rooms, lambda g: 3.2, lambda g: (g.front, g.floor + 1.2), ships=SHIPS, far=_house_far, limits=(70000, 30000, 2900),
          fields=(pick("mast", "Mast", (("up", "Upright"), ("down", "Laid down aft", .2)), "House"), pick("helm", "Someone at the controls", (("yes", "Yes"), ("no", "No", .5)), "House"))),
)
