"""Old harbour and river tug with one screw (task 0892d): slim, a low aft deck, her sheer up to a high bow with a push knee; white walls with windows in them, a coloured band under the
roof. The wheelhouse rises on a column to look over the barges she pushes, or stands on a taller house with a round funnel behind it."""
import math

import numpy as np

from .. import boat_kit as K, fit as F, harbour_kit as G
from ..boat_kit import box, by, cyl, light
from ..harbour_kit import Drawn, Shape
from ...vehicles.kit import part, revolve, tube
from ._harbour import aerial, house, hull, lifted, pick, risen, roof, slabs
from .tug_pods import C

E = np.array
RISE = 3.3


class Old:
    """Drawn at 14.6 x 4.64 m; ``X(m)`` = metres from her stern then → x now."""
    def __init__(self, L, B, D, T):
        self.L, self.B, self.D, self.T = L, B, D, T
        self.l, self.b = L - .30, B / 2 - .08
        self.x0 = -self.l / 2 - .02
        self.k, self.kb = self.l / 14.26, self.b / 2.24
        self.main = D - T
        self.fore = self.main + .42 * self.k ** .5
        self.step = self.X(9.75)
        self.tail, self.nose = self.main + .66, self.main + 2.05 * self.k ** .6
        self.back, self.front = self.X(5.3), min(self.X(9.55), self.X(5.3) + 5.6)
        self.w = min(1.52 * self.kb, self.b - .62)
        self.floor = self.main + 1.02 + .55 * min(1.0, max(0, self.k - 1.0) / .7)            # the wheelhouse's floor on the trunk

    def X(self, m):
        return self.x0 + m * self.k

    def Y(self, m):
        return m * self.kb

    def top(self, x):
        t = max(0.0, (x - self.X(5.6)) / (-self.x0 - self.X(5.6)))
        return self.tail + (self.nose - self.tail) * t ** 1.7 + .10 * max(0, 1 - (x - self.x0) / (2.5 * self.k)) ** 2

    def shape(self):
        b, T, x0, k = self.b, self.T, self.x0, self.k

        def half(u):
            u = np.asarray(u, float)
            a = .52 + .48 * (1 - np.maximum(0, 1 - u / .33) ** 2.0) ** .5
            t = np.maximum(0, (u - .46) / .54)
            return b * np.where(u < .46, a, np.maximum(0, 1 - t ** 2.7) ** (1 / 1.25))
        keel = C((0, .06, .13, .20, .30, .45, .8, .92, 1), tuple(-T * q for q in (.02, .16, .42, .78, .97, 1, 1, .96, .80)))

        def chine(u):
            u = np.asarray(u, float)
            t = np.maximum(0, (u - .36) / .64)
            return b * np.where(u < .36, .90 * half(u) / b, .90 * np.maximum(0, 1 - t ** 2.1) ** (1 / 1.0)), keel(u) + T * C((0, .13, .3, .6, 1), (.08, .16, .14, .16, .34))(u)
        return Shape(keel, chine, lambda u: (half(u), 0 * np.asarray(u, float) + self.fore), lambda s: x0 + .75 * k * (1 - s) ** 1.2, lambda s: -x0 - .85 * k * (1 - s) ** 1.6, .35, .35)

    def form(self):
        r = min(.62 * self.k ** .8, .36 * self.T)
        y = (0.0,)
        return Drawn(self.shape(), self.D, self.T, ((-99, self.main), (self.step, self.fore)), (self.x0 + .5, self.back - .1), {"prop": tuple((self.X(1.72), q, -self.T + 1.30 * r, r, -.36 * self.T) for q in y)}, None, 1.5, (16, 36, 64))


def _gear(v, g, f, parts, moves, lamps):
    X, Y, z0, z1 = g.X, g.Y, g.main, g.fore
    us = lambda x: float((x - g.x0) / (-2 * g.x0))                                                       # noqa: E731
    step = us(g.step)
    parts += G.bulwark(f, 0, step + .003, z0, g.top, .16, ports=np.arange(X(1.5), g.step - .6, 1.7), transom=True, n=56, stays=.95, deep=.24, capr=.04)
    parts += G.bulwark(f, step - .003, 1, z1, g.top, lambda x: -.10 * max(0, (x - g.step) / (-g.x0 - g.step)), n=46, stays=.85, deep=.24, capr=.04)
    line = lambda x: z0 + (g.top(x) - g.tail) * .52 - .02                                               # noqa: E731
    parts += G.both(K.strip(f.rim(line, .04, 1, by(48, 24, 9), 0)[0], .09, .12, 2.6))
    if not light():                                                                                          # the white line under it
        P, N = f.rim(lambda x: line(x) + .13, step + .012, .93, by(56, 28, 9), .012)
        parts += G.both([K.sheet("WHITE LINE", "mark", P, P + [0, 0, .075], .003, N)])
    P, N = f.rim(z0 - .02, 0, .10, 26, .06, transom=True)
    parts += G.logs(G.whole(P), .15, .9)
    a, b = us(X(3.0)), us(X(11.4))
    P, N = f.rim(lambda x: line(x) - .32, a, b, 60, .06)
    if v.fender == "tyres":
        parts += G.both(G.tyres(P, N, 1.25, .36, .20, .60, .0))
    # the push knee: a post of plate from under the water to over the bulwark, rubber on its face
    xk, top = -g.x0 + .02, g.top(-g.x0) + .12
    wide = .78 * g.k ** .5
    if v.knee == "knee":
        parts += [part("PUSH KNEE", "hull", *G.arrays(G.H.side_prism([(xk - 1.0 * g.k, .12), (xk + .04, .02), (xk + .10, top), (xk - .42, top), (xk - .9 * g.k, z1 + .5)], -wide / 2, wide / 2)), 25)]
        parts += G.pad_block((xk + .09, 0, (top + .12) / 2), (.20, wide, top - .16))
        if not light():
            parts += [box("PUSH KNEE", "hull", (.55, wide + .06, .03), (xk - .15, 0, top + .015), .006)]
    else:
        parts += G.logs([(xk - .02 - .30 * abs(y) ** 1.5, y, g.top(-g.x0) - .22) for y in np.linspace(-1.1, 1.1, 14)], .20, .75)
    # on deck
    e = f.edge
    for x in (X(1.35), X(4.4)):
        parts += G.both(K.bitts((x, e(x) - .48, z0), 12, .85, "gear"))
    parts += G.both(K.bitts((X(11.0), e(X(11.0)) - .55, z1), -22, .8, "gear"))
    hx = g.back - .75
    parts += [cyl("TOW BITT", "gear", (hx, s * .26, z0), (hx, s * .26, z0 + .95), .13, by(20, 11, 7)) for s in (1, -1)] + [cyl("TOW BITT", "gear", (hx, -.62, z0 + .72), (hx, .62, z0 + .72), .10, by(18, 10, 6))] + G.tow_hook((hx - .12, 0, z0 - .18), .8)
    parts += [q for s in (1, -1) for q in G.tow_winch((X(2.55), s * Y(1.28), z0), .24, .17, 1, 90, motor=0)]
    half_ = .56 * g.k ** .5
    x = min(X(3.0), hx - 1.12 - half_ - .05)                                                                                              # the hatch over the engine
    parts += [box("CASING", "house", (2 * half_, 1.35, .42), (x, 0, z0 + .21), .05), box("CASING LID", "band", (2 * half_ + .06, 1.41, .05), (x, 0, z0 + .44), .015)]
    if not light():
        parts += [box("CASING GLASS", "glass", (.40, .4, .012), (x + sx, sy, z0 + .472), .003, seg=0) for sx in (-.27, .27) for sy in (-.3, .3)] + F.vent((X(4.6), Y(1.25), z0), .75, .07, 180) + F.vent((X(4.6), -Y(1.25), z0), .75, .07, 180)
        parts += K.coil((X(1.15), -.55, z0), .27, 6, .042, "rope_new", 3) + K.coil((X(10.6), .55, z1), .27, 5, .036, "rope", 6) + K.manhole((X(1.0), .75, z0), .24, "deck") + K.manhole((X(10.4), -.65, z1), .24, "deck")
        parts += G.fire_hose([(X(3.75), -Y(1.72)), (X(3.2), -Y(1.45)), (X(2.4), -Y(1.75)), (X(1.7), -Y(1.35)), (X(1.0), -Y(1.2))], z0) + [box("TOOL BOX", "red", (.42, .24, .22), (X(4.3), .75, z0 + .11), .02)]
        parts += K.crate((X(4.35), -Y(.45) - .3, z0), .8, .55, .5, "crate_blue", "crate_blue", 90) if g.k > 1.2 else []
    parts += G.anchor_gear((X(11.9), 0, z1), 0, .52) + F.anchor((X(12.7), .42, z1 + .05), 0, 1.2)
    if v.tow == "out":
        a = (hx - .9, 0, z0 + .62)
        parts += [tube("TOW ROPE", "rope_new", [a, (g.x0 + .02, 0, g.top(g.x0) + .06)], .034, by(12, 8, 5))] + G.drop_line((g.x0 + .02, 0, g.top(g.x0) + .06), (g.x0 - 15, 1.4, -.5), .034, .55)
    if v.people != "none":
        G.people(v, [(((X(4.0), Y(1.45), z0, 160), (X(1.9), .7, z0, 160)), "OPERATOR" if v.people == "tow" else "STANDING", 1.78, 1), (((X(11.35), -Y(.75), z1, 15),), "STANDING", 1.84, 0)], parts, z0)


def _house(v, g, parts, moves, lamps):
    X, w, z0, zf = g.X, g.w, g.main, g.floor
    a, c = g.back, g.front
    xa = a + .75                                                                                              # the wheelhouse stands on the trunk from here
    # the trunk: low walls with portholes; its after end is a tall casing beside the way in
    O = K.mirrored([(c, w - .55), (c - .45, w - .06), (c - .55, w), (xa - .02, w)])

    def work(k):
        for i, s in ((G.facing(k, (0, 1)), 1), (G.facing(k, (0, -1)), -1)):
            q = k.wall(0, i)
            n = max(2, int(round(q.w / 1.6)))
            for m in range(n):
                G.porthole(k, i, q.w * (m + .5) / n, (zf - z0) * .62, .13)
            if g.k > 1.35:
                k.bits += K.grab(q, .2, q.w - .2, (zf - z0) * .9)
    p, mv = G.deckhouse(O, z0 - .02, zf - .03, work, edge=.03, rim=v.lift == "up")
    parts += p
    # two casings aft, a door in one, the exhaust on the other
    for s in (1, -1):
        A = [(a, s * .55), (a + .74, s * .55), (a + .74, s * (w + .02)), (a + .16, s * (w + .02)), (a, s * (w - .14))]

        def side(k, s=s):
            i = G.facing(k, (-1, 0))
            if s > 0:
                G.side_door(k, i, k.wall(0, i).w / 2, .14, "door_aft", "Door to the cabin", (.62, .84), .56, 1.55, lamp=False)
            j = G.facing(k, (0, s))
            k.bits += K.buoy(k.wall(0, j).space(E([k.wall(0, j).w / 2, 1.45]), 0), k.wall(0, j).n, .30)
        p, mv = G.deckhouse(A, z0 - .02, zf + 1.05, side, "band" if v.look == "motor" else "house", .06, .03)
        parts += p
        moves.update(mv)
    if v.look == "motor":
        parts += [tube("EXHAUST", "louvre", F._soft([(a + .5, -w + .38, zf + 1.0), (a + .5, -w + .38, zf + 2.5), (a + .18, -w + .38, zf + 2.85)], .18), .10, by(18, 9, 6)), tube("EXHAUST", "dark", [(a + .24, -w + .38, zf + 2.79), (a + .175, -w + .38, zf + 2.856)], .085, by(16, 9, 6))]
        if not light():
            parts += [box("EXHAUST GUARD", "steel", (.02, .02, 1.1), (a + .5 + .15 * math.cos(q), -w + .38 + .15 * math.sin(q), zf + 1.75), .004, seg=0) for q in np.arange(8) * math.pi / 4] + [cyl("EXHAUST GUARD", "steel", (a + .5, -w + .38, zf + 1.75 + d), (a + .5, -w + .38, zf + 1.775 + d), .165, 16) for d in (-.5, 0, .5)]
    else:                                                                                                   # the tall round funnel of a steam tug, with its bands
        h, r = 3.6 * min(1.3, g.k ** .5), .46 * min(1.4, g.k ** .6)
        lean = -.10
        at = (a + .40, 0, z0 + .55)
        parts += [box("FUNNEL FOOT", "house", (1.0, 1.05, zf - z0 + .3), (a + .5, 0, (z0 + zf + .3) / 2), .04)]
        for n, m, z, zz, q in (("FUNNEL", "funnel", 0, .62, 1), ("FUNNEL BAND", "mark", .62, .74, 1.004), ("FUNNEL TOP", "black", .74, 1, 1), ("FUNNEL RIM", "black", .975, 1.0, 1.10), ("FUNNEL RIM", "bronze", .60, .625, 1.03)):
            parts.append(tube(n, m, [E(at) + [lean * h * z, 0, h * z], E(at) + [lean * h * zz, 0, h * zz]], r * q, by(36, 20, 10)))
        parts += [tube("FUNNEL", "dark", [E(at) + [lean * h, 0, h - .02], E(at) + [lean * h, 0, h + .004]], r * .92, by(30, 18, 9)), tube("STEAM PIPE", "bronze", [E(at) + [-r - .05, .1, .2], E(at) + [lean * h - r - .06, .1, h * .95], E(at) + [lean * h - r - .06, .1, h * .95 + .25]], .045, by(10, 7, 5))]
        parts += [tube("FUNNEL STAY", "steel", [E(at) + [lean * h * .8, s * r, h * .8], (a + .3, s * (w - .1), zf + 1.05)], .010, 4) for s in (1, -1)]
    # the wheelhouse
    up = RISE if v.lift == "up" else 0.0
    P, M, L = [], {}, []
    W = w + .02
    half = [(c + .05, W * .52), (c - .45, W), (xa + .35, W)]
    d = 1.0
    p, mv, r, T = G.bridge(half, zf, zf + .98, zf + 1.92, .24, 0.0, .13, "side", door_x=(xa + .35 + c - .45) / 2 - .1, band="house", fascia="hull", over=.20, panes=1.05, posts=.13, desk=1.5, chairs=1, helm=v.helm == "yes", floor=zf)
    P += p
    M.update(mv)
    if not light():
        m = (xa + .35 + c - .45) / 2 - .1
        P += [q for q in G.ribbon(K.mirrored(half), zf + .74, zf + .92, gap=(m - .47, m + .47, -9, 9))]
        for s in (1, -1):                                                                                    # rungs up to its doors
            parts += F.ladder((m, s * (w + .07), z0), (m, s * (w + .07), zf + .02), .42)
    mast = (xa + 1.0, r - .02)
    roof(P, M, L, xa + .2, c + .1, W + .05, r, mast, 2.9 + .8 * min(1, g.k - .95), search=1, radars=1, yards=((.45, 1.0), (.78, 1.25)), floods=2, tow=2, down=v.mast == "down", mat="yellow" if v.look == "motor" else "house", domes=0)
    if v.look != "steam" and g.k < 1.7:
        node = "wheelhouse"
        P, M = lifted(P, M, node, up, "Wheelhouse, up and down", RISE, ((a + c) / 2, 0, zf))
        P += [box("LIFT COLUMN", "house", (1.05, .95, RISE), ((xa + c) / 2 - .2, 0, zf + up - RISE / 2 - .02), .03, node), box("LIFT BEAM", "house", (c - xa - .6, .5, .22), ((xa + c) / 2, 0, zf + up - .10), .02, node)]
        if up:
            parts += [box("LIFT GUIDE", "house", (1.32, 1.22, .95), ((xa + c) / 2 - .2, 0, zf + .45), .03)]
            if not light():
                P += [box("LIFT RAIL", "steel", (.04, .10, RISE - .1), ((xa + c) / 2 - .2 + s * .54, 0, zf + up - RISE / 2), .004, node, 0) for s in (1, -1)] + K.hose([((xa + c) / 2 - .9, .55, zf + up - .1), ((xa + c) / 2 - 1.1, .60, zf + up * .5), ((xa + c) / 2 - .85, .62, zf + .12)], .035)
        L = risen(L, up)
    parts += P
    moves.update(M)
    lamps += L


def _up(v, g):
    return RISE if v.lift == "up" and v.look != "steam" and g.k < 1.7 else 0.0


def _rooms(v, g):
    a, c, w, zf, u = g.back, g.front, g.w, g.floor, _up(v, g)
    out = [(a - .05, c + .02, -w - .24, w + .24, g.main, zf + (1.1 if not u else .95)), (a - .05 if v.look != "steam" else a - 1.5, a + 1.1, -w - .1, w + .1, zf, zf + 3.6 + (1.5 if v.look == "steam" else 0)), (a + .6, c + .35, -w - .35, w + .35, zf + u, zf + 2.9 + u), (a + .9, c - .4, -.95, .95, zf + 2.8 + u, zf + 6.4 + .8 * min(1, g.k - .95) + u)]
    out.append(aerial(a + .95, w + .07, zf + 2.0 + u))
    if v.look != "steam" and g.k < 1.7:                                                                    # the well its column goes down in
        out.append((a + 1.2, c - .2, -.7, .7, zf + u - RISE - .1, g.main + .05))
    if u:
        out.append((a + 1.2, c - .6, -.7, .7, zf, zf + u))
    if v.mast == "down":
        out.append((a - 2.0, a + 2.0, -.9, .9, zf + 2.2 + u, zf + 3.4 + u))
    return out


def _house_far(v, g):
    a, c, w, zf, u = g.back, g.front, g.w, g.floor, _up(v, g)
    return slabs(("HOUSE", "house", a, c, w, g.main, zf), ("HOUSE", "house", a + .75, c, w, zf + u, zf + .98 + u), ("GLASS BAND", "frame", a + .8, c, w - .02, zf + .98 + u, zf + 1.95 + u), ("ROOF", "band", a + .6, c + .2, w + .2, zf + 1.95 + u, zf + 2.2 + u), ("MAST", "house", a + 1.7, a + 1.85, .08, zf + 2.2 + u, zf + 5 + u),
                 *((("FUNNEL", "funnel", a - .1, a + .8, .45, zf, zf + 3.0),) if v.look == "steam" else ()))


def INDOORS(v):
    g = Old(v.length, v.beam, v.depth, v.draught)
    return [(d, y, g.floor + 1.75 + _up(v, g) - g.main, 40) for d in (-.6, 1.0) for y in (.4, -.4)]


SHIPS = (12, 27)
MODULES = (
    hull("tug_old_hull", "Slim tug hull with a high bow", Old, _gear, lambda g, f: (g.x0 - .24, -g.x0 + .42, g.b + .32, g.nose + .75, g.T + .02), ships=SHIPS, far=lambda v, g: slabs(("PUSH KNEE", "fender", -g.x0 - .5, -g.x0 + .3, .4, .2, g.nose + .1)),
         name=lambda g: (g.X(12.3), g.fore + .62), stern=lambda g: (0, g.main + .16), size=.24, port=.11, limits=(100000, 40000, 4600),
         fields=(pick("knee", "At the bow", (("knee", "Push knee"), ("log", "A log of rubber", .6))), pick("fender", "Along the side", (("tyres", "Tyres on chains"), ("none", "Nothing", .3))), pick("tow", "Towing rope", (("in", "On deck"), ("out", "Out over the stern", 0))),
                 pick("people", "People on deck", (("crew", "At their work"), ("tow", "At a tow", 0), ("none", "Nobody", .5))))),
    house("tug_old_house", "White wheelhouse with windows in its walls", Old, _house, lambda g: (g.back, g.front), _rooms, lambda g: 5.5 * g.k * g.kb, lambda g: (g.front - .1, g.floor + 1.45), ships=SHIPS, far=_house_far, limits=(80000, 34000, 3000),
          fields=(pick("look", "She has", (("motor", "A motor, a thin exhaust"), ("steam", "A tall round funnel", .5)), "House"), pick("lift", "The wheelhouse is", (("down", "Down"), ("up", "Up, to look over barges", .15)), "House"),
                  pick("mast", "Mast", (("up", "Upright"), ("down", "Laid down aft", .1)), "House"), pick("helm", "Someone at the wheel", (("yes", "Yes"), ("no", "No", .5)), "House"))),
)
