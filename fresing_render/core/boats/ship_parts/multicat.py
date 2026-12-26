"""Multicat (task 0892d): a square-ended work boat – one flat deck, planks before a slim deckhouse that stands to port, cranes at the bow, a winch in the middle, two push knees with a
roller between them at the bow, rails with solid ends, tyres hung round."""
import numpy as np

from .. import boat_kit as K, fit as F, harbour_kit as G
from ..boat_kit import box, by, cyl, light
from ..harbour_kit import Drawn
from ...vehicles.kit import tube
from ._harbour import aerial, house, hull, pick, roof, slabs

E = np.array


class Cat:
    """Drawn at 19.05 x 8.0 m; ``X(m)`` = metres from her stern then → x now."""
    def __init__(self, L, B, D, T):
        self.L, self.B, self.D, self.T = L, B, D, T
        self.l, self.b = L - .85, B / 2 - .18
        self.x0 = -L / 2 + .20
        self.x1 = self.x0 + self.l
        self.k, self.kb = self.l / 18.2, self.b / 3.82
        self.main = D - T
        self.wall = self.main + .97
        self.wide = float(np.clip(.42 * B, 1.95, 3.7)) / 2                 # half the house
        self.mid = self.b - .50 - self.wide if self.b > 2.6 else self.b - .30 - self.wide
        long = float(np.clip(3.25 * self.k ** .8, 2.1, 5.2))
        self.back = self.X(6.1)
        self.front = self.back + long
        self.up = self.main + 2.55                                        # the wheelhouse's floor
        self.sill = self.up + .85
        self.bow = self.X(14.0)                                            # from here on solid bulwark
        self.small = L < 14

    def X(self, m):
        return self.x0 + m * self.k

    def Y(self, m):
        return m * self.kb

    def form(self):
        k, T = self.k, self.T
        sh = G.block(self.b, T, self.D, self.x0, self.x1, (.75 * k ** .5, 1.25 * k ** .5), ((5.0 * k, .70), (4.9 * k, .92)), (.05, .25), .30)
        r = min(.60 * k ** .8, .38 * T)

        def notch(f, M, fine):
            """The bow's cut-out for the roller."""
            w = self.Y(1.25)
            return M - G.S.box((self.x1 - .92 * k ** .5, self.x1 + 1), (-w, w), (self.main - 1.02 * k ** .5, 99))
        spots = tuple((self.X(1.55), s * self.Y(2.2), -T + 1.15 * r, r, -.34 * T) for s in (1, -1))
        return Drawn(sh, self.D, T, ((-99, self.main),), (self.X(10.2), min(self.X(15.8) + 1.0, self.x1 - .8)), {"prop": spots}, notch, 1.25)


def _gear(v, g, f, parts, moves, lamps):
    X, Y, z0 = g.X, g.Y, g.main
    us = lambda x: float((x - g.x0) / (g.x1 - g.x0))                                                     # noqa: E731
    e = f.edge
    wy = Y(1.25)
    # solid bulwark round the stern's corners and the bow, pipe rails with a gate between
    parts += G.bulwark(f, us(g.bow), 1, z0, g.wall, 0, n=34, stays=.9, deep=.24, capr=.04)
    aft = X(2.0)
    parts += G.bulwark(f, 0, us(aft), z0, g.wall, 0, ports=(), transom=True, n=30, stays=.9, deep=.24, capr=.04)
    for s in (1, -1):
        y = s * (g.b - .07)
        n = max(2, int(round((g.bow - aft) / 3.2)))
        q = np.linspace(aft, g.bow, n + 1)
        for k, (a, c) in enumerate(zip(q, q[1:])):
            if v.gate == "open" and s < 0 and k == n - 1:                                                  # the gate: chains across it
                parts += [G.chain((a, y, z0 + h), (c, y, z0 + h), .016, "steel", .10) for h in (.5, .92)]
            else:
                parts += K.rail([(a + .04, y, z0), (c - .04, y, z0)], .95, (.33, .66), 1.2, .026)
    # the knees and the roller between them
    kz0, kz1, kw = -.74 * g.T, g.wall + .12, .34 * max(.75, g.kb ** .5)
    ky = wy + kw / 2 + .10 + .35 * g.kb
    xk = g.x1
    for s in (1, -1):
        S = [(xk - 1.9 * g.k ** .5, z0 - .02), (xk - 2.3 * g.k ** .5, kz0), (xk + .06, kz0 - .04), (xk + .28, z0 * .4), (xk + .28, kz1), (xk - .10, kz1), (xk - .55, z0 + .55), (xk - .9, z0 - .02)]
        parts += [G.part("PUSH KNEE", "hull", *G.arrays(G.H.side_prism(S, s * ky - kw / 2, s * ky + kw / 2)), 25)]
        parts += F.turned(G.pad_block((0, 0, 0), (.15, kw + .06, kz1 - z0 * .4 - .05)), t=(xk + .27, s * ky, (kz1 + z0 * .4) / 2))
        if not light():
            parts += [cyl("KNEE HOLE", "dark", (xk - .28, s * ky - kw / 2 - .004, z), (xk - .28, s * ky + kw / 2 + .004, z), .075, 14) for z in np.arange(-.5 * g.T, z0 - .05, .34)]
    rr = .36 * g.k ** .4
    xr = g.x1 - .42 * g.k ** .5
    parts += [cyl("BOW ROLLER", "gear", (xr, -wy + .08, z0 - .30), (xr, wy - .08, z0 - .30), rr, by(36, 20, 9))] + [cyl("ROLLER BEARING", "gear", (xr, s * (wy - .07), z0 - .30), (xr, s * (wy + .05), z0 - .30), rr * .62, by(24, 13, 7)) for s in (1, -1)] + [cyl("BOW ROLLER RIM", "steel", (xr, s * (wy - .13), z0 - .30), (xr, s * (wy - .08), z0 - .30), rr + .05, by(36, 20, 9)) for s in (1, -1)] + [cyl("ROLLER PIN", "steel", (xr, s * (wy - .1), z0 - .30), (xr, s * (wy + .14), z0 - .30), rr * .35, by(16, 9, 6)) for s in (1, -1)]
    # rubber
    parts += G.both(K.strip(f.rim(z0 - .10, 0, us(X(17.1)), by(50, 24, 8), 0, transom=True)[0], .10, .20))
    if v.fender == "tyres":
        P, N = f.rim(z0 - .36, us(X(1.6)), us(X(16.6)), 90, .10)
        parts += G.both(G.tyres(P, N, 1.32, .36, .20, .34, .0))
        parts += G.both(G.tyres(np.array([(g.x0 - .03, .10, z0 - .20), (g.x0 - .03, g.b - .15, z0 - .20)]), np.array([(-1.0, 0, 0)] * 2), 1.15, .36, .20, .32, .0))
    # deck: planks, bitts, winch, hatches
    pa, pc = g.front + .85, X(16.2) if not g.small else X(15.6)
    parts += G.planks(pa, pc, -g.b + .52, g.b - .52, z0, holes=((X(15.8) - 1.05, 99, g.b - 2.1, 99), *(((X(15.8) - 1.05, 99, -99, 2.1 - g.b),) if g.L > 23 else ())))
    for x in (X(1.05), X(15.2 if g.small else 17.0)):
        parts += G.both(K.bitts((x, e(x) - .50, z0), 0, .85 * max(.8, g.k ** .4), "gear"))
    ym = (g.mid - g.wide - g.b) / 2                                                                      # the free lane beside the house
    wx = g.back + .55
    wr = .46 if g.small else .72 * g.k ** .4
    if not g.small:
        parts += G.tow_winch((wx + .42, ym + .30, z0), wr, .27, 2 if g.L > 23 else 1, 180)
        parts += [box("ENGINE HATCH", "deck", (2.5 * g.k, 1.25, .92), (g.back + 2.15 + 1.25 * g.k, -g.b + 1.02, z0 + .46), .05), box("ENGINE HATCH LID", "house", (2.35 * g.k, 1.15, .05), (g.back + 2.15 + 1.25 * g.k, -g.b + 1.02, z0 + .945), .015)]
    else:
        parts += G.tow_winch((wx, ym, z0), wr, .22, 1, 180, motor=0)
    hx = X(4.5)
    parts += G.h_bitt((hx, 0, z0), .95 * max(.8, g.k ** .4), .80 * max(.7, g.k ** .3), .13)
    if v.hook == "yes":
        parts += G.tow_hook((hx - .15, 0, z0 - .12), .8)
    if not light():
        parts += K.coil((X(2.6), -Y(1.7), z0), .36, 6, .045, "rope_new", 3) + K.manhole((X(3.2), Y(1.6), z0), .27, "deck") + K.manhole((X(1.7), -Y(.6), z0), .27, "deck") + F.vent((X(2.0), g.b - .55, z0), .85, .09, 180) + F.vent((X(2.0), .55 - g.b, z0), .85, .09, 180)
        parts += [box("LOCKER", "crate", (.62, 1.0, .62), (X(.95), Y(1.4), z0 + .31), .03)] + K.crate((X(3.3), -g.b + 1.0, z0), 1.0, .8, .62, "crate_blue", "crate_blue", 0)
        parts += G.fire_hose([(X(5.5), -g.b + .45), (X(4.6), -Y(2.0)), (X(4.0), -Y(1.3)), (X(3.1), -Y(1.55)), (X(2.3), -Y(1.1))], z0) + [box("TOOL BOX", "red", (.5, .28, .26), (pa - .35, -Y(.4), z0 + .13), .02)]
        parts += G.capstan((X(17.0), 0, z0), .55) if not g.small else []
    if v.deck == "gear":                                                                                    # what a day's work brings on deck
        z = z0 + .06
        a = pa + .6
        if g.small:
            parts += K.crate((a + .6, -Y(1.5), z), 1.1, .8, .65, "crate_tan", "crate_tan", 0) + K.coil((a + .3, Y(.2), z), .3, 6, .04, "rope", 4)
        else:
            parts += _pipes((a + 2.0 * g.k + .25, -Y(1.9), z), 4.2 * g.k) + _pump((a + 1.0, Y(1.1), z)) + K.crate((a + 3.2 * g.k, Y(.4), z), 1.6, 1.0, .85, "crate_tan", "crate_tan", 6)
            parts += [G.chain((a + .3, -Y(.2), z + .04), (a + 2.6, -Y(.5), z + .04), .030, "gear")] + F.anchor((X(15.1), -Y(.4), z), 25, 1.6)
    if v.tow == "out":
        a = [(hx, .12, z0 + .75), (g.x0 - .02, 0, g.wall + .06)]
        parts += [tube("TOW ROPE", "rope_new", a, .040, by(12, 8, 5))] + G.drop_line(a[-1], (g.x0 - 14, 1.0, -.6), .040, .6)
    if v.people != "none":
        G.people(v, [(((X(3.6), Y(.6), z0, 200),), "STANDING", 1.80, 0), (((pc - 1.1, -Y(.9) if not g.small else Y(.3), z0 + .06, 175),), "OPERATOR", 1.76, 1), (((pa + .2, Y(.1) if not g.small else -Y(.5), z0 + .06, 20),), "WALKING", 1.83, 2)][:2 if g.small else 3], parts, z0)


def _pipes(at, L):
    """Three steel pipes on bearers."""
    x, y, z = at
    out = [box("BEARER", "timber", (.14, 1.5, .12), (x + s * L * .36, y, z + .06), .01) for s in (1, -1)]
    for q, h in ((-.42, 0), (0, 0), (.42, 0), (-.21, .36), (.21, .36)):
        out += [box("BEARER", "timber", (.12, .46, .13), (x + d * L * .36, y + q, z + .065), .008) for d in (1, -1)] if not h else []
        out += [cyl("PIPE", "steel" if h else "rubber", (x - L / 2, y + q, z + .33 + h), (x + L / 2, y + q, z + .33 + h), .205, by(24, 14, 7))]
        out += [cyl("PIPE", "dark", (x + s * L / 2, y + q, z + .33 + h), (x + s * (L / 2 + .004), y + q, z + .33 + h), .180, by(22, 12, 7)) for s in (1, -1)]
    return K.boxed(out)


def _pump(at):
    """A pump set in its frame."""
    out = [box("PUMP SKID", "gear", (1.9, 1.0, .14), (0, 0, .07), .02), box("PUMP HOOD", "crate_blue", (1.15, .85, .95), (-.32, 0, .62), .06), cyl("PUMP", "red", (.42, 0, .45), (.80, 0, .45), .30, by(26, 14, 8)), cyl("PUMP PIPE", "red", (.62, 0, .45), (.62, 0, 1.12), .12, by(16, 9, 6)), cyl("PUMP FLANGE", "red", (.62, 0, 1.08), (.62, 0, 1.13), .20, by(18, 10, 6))]
    if not light():
        out += [tube("PUMP FRAME", "yellow", [(sx * .92, s * .47, .1), (sx * .92, s * .47, 1.35), (sx * .92, -s * .47, 1.35), (sx * .92, -s * .47, .1)], .028, by(8, 6, 4)) for sx, s in ((1, 1), (-1, 1))] + [box("PUMP PANEL", "dark", (.02, .4, .3), (-.90, .1, .75), .005), tube("EXHAUST", "steel", [(-.5, .2, 1.05), (-.5, .2, 1.45), (-.62, .2, 1.52)], .035, 8)]
    return K.boxed(F.turned(out, t=at))


def _house(v, g, parts, moves, lamps):
    a, c, w, ym, z0, up, sill = g.back, g.front, g.wide, g.mid, g.main, g.up, g.sill
    O = [(c, -w + .06), (c, w - .06), (c - .06, w), (a + .06, w), (a, w - .06), (a, -w + .06), (a + .06, -w), (c - .06, -w)]
    P, M, L = [], {}, []

    def work(k):
        i = G.facing(k, (-1, 0))
        G.side_door(k, i, k.wall(0, i).w / 2 - .25 * w, .20, "door_aft", "Door aft", (.60, .84), .62, 1.75)
        i = G.facing(k, (0, 1))
        q = k.wall(0, i)
        if q.w > 2.4:
            G.square(k, i, q.w * .30, 1.62, .46, .56)
        k.bits += K.buoy(q.space(E([q.w * .68, 1.55]), 0), q.n, .32)
        i = G.facing(k, (0, -1))
        q = k.wall(0, i)
        k.bits += K.wall_box(q, q.w * .25, 1.2, .40, .55, .18, "louvre", "signal", 2.2) + K.extinguisher(q, q.w * .55, .85) + (K.hose_reel(q, q.w * .8, 1.1) if q.w > 2.4 else [])
        i = G.facing(k, (1, 0))
        q = k.wall(0, i)
        G.square(k, i, q.w * .5, 1.60, .46, .56)
        k.bits += K.wall_box(q, q.w * .5, .55, .8, .7, .30, "house")
    p, mv = G.deckhouse(O, z0 - .02, up, work, edge=.05, rim=False)
    P += p
    M.update(mv)
    # the wheelhouse on it, broader forward
    W = w + .06
    half = [(c + .30, W * .52), (c - .30, W), (a + .02, W)]
    p, mv, r, T = G.bridge(half, up, sill, sill + 1.50, .07, .02, .16, "aft", door_y=-.15 * w, sky=.36, panes=1.5, over=.06, helm=v.helm == "yes", chairs=1, floor=up)
    P += p
    M.update(mv)
    # exhausts in a guard at the after port corner, the stair up to the wheelhouse's door
    n = 1 if g.small else 2
    xq, yq = a - .30, w - .32
    P += [box("EXHAUST CASING", "house", (.52, .30 * n + .1, up - z0 + .5), (xq, yq - .15 * (n - 1), z0 + (up - z0 + .5) / 2), .03)]
    for k in range(n):
        y = yq - .30 * k
        P += [tube("EXHAUST", "louvre", F._soft([(xq, y, up + .4), (xq, y, sill + 1.55), (xq - .28, y, sill + 2.0)], .22), .095, by(16, 9, 6)), tube("EXHAUST", "dark", [(xq - .22, y, sill + 1.90), (xq - .285, y, sill + 2.007)], .082, by(14, 8, 6))]
    if not light():
        P += [box("EXHAUST GUARD", "steel", (.46, .30 * n + .06, .02), (xq, yq - .15 * (n - 1), up + .62 + .10 * k), .004, seg=0) for k in range(9)]
        P += K.cooler((a - .28, -w + .5, up + .30), 180, .8, .62, .34) if g.small else []
    y = -.15 * w - (.05 if g.small else .15)
    P += [box("LANDING", "deck", (.80, w * 1.05, .05), (a - .42, -w * .42, up - .02), .01)]
    P += K.stairs((a - .85 - (up - z0) * .62, y, z0), (a - .82, y, up), .62, 9, "house")
    P += K.rail([(a - .06, -w + .08, up), (a - .80, -w + .08, up), (a - .80, y - .36, up)], 1.0, step=.9)
    roof(P, M, L, a + .35, c - .15, W - .22, r, (a + .75, r - .02), 3.7 * min(1.5, max(.8, g.k)), side=a + .8 * (c - a), search=1 if g.small else 2, radars=1, yards=((.5, 1.3), (.82, 1.7)), floods=3, tow=2, down=v.mast == "down", domes=0 if g.small else 1, work=True)
    parts += [q.moved(t=(0, ym, 0), node=q.node) for q in P]
    from dataclasses import replace
    moves.update({n: replace(m, at=(m.at[0], m.at[1] + ym, m.at[2])) for n, m in M.items()})
    lamps += [replace(q, at=(q.at[0], q.at[1] + ym, q.at[2])) for q in L]


def _rooms(v, g):
    a, c, w, y, up, s = g.back, g.front, g.wide, g.mid, g.up, g.sill
    r, h = s + 1.95, 3.7 * min(1.5, max(.8, g.k))
    out = [(a, c + .3, y - w - .1, y + w + .1, g.main, up), (a - .1, c + .5, y - w - .3, y + w + .3, up, r), (a - .7, a, y + w - 1.1, y + w, g.main, s + 2.1), (a - .85 - (up - g.main) * .62, a, y - w, y + .3, g.main, up + 1)]
    q = aerial(a + .35, w - .16, r)
    out += [(q[0], q[1], q[2] + y, q[3] + y, *q[4:]), (a - .1, c + .5, y - w - .3, y + w + .3, r - .1, r + .85)]
    out.append((a + .1, a + 2.0, y - .95, y + .95, r, r + h + .8) if v.mast != "down" else (a - h - .3, a + 2.0, y - 1.0, y + 1.0, r - .7, r + 1.4))
    return out


def _house_far(v, g):
    a, c, w, y, up, s = g.back, g.front, g.wide, g.mid, g.up, g.sill
    q = (y - w, y + w)
    return slabs(("HOUSE", "house", a, c, q, g.main, s), ("GLASS BAND", "frame", a, c + .3, q, s, s + 1.8), ("ROOF", "house", a + .1, c, q, s + 1.8, s + 1.95), ("MAST", "house", a + .7, a + .82, (y - .06, y + .06), s + 1.9, s + 1.9 + 3.7 * min(1.5, max(.8, g.k))), ("EXHAUST", "louvre", a - .5, a - .1, (y + w - .9, y + w - .1), g.main, s + 2))


def INDOORS(v):
    g = Cat(v.length, v.beam, v.depth, v.draught)
    return [(d, g.mid + y, g.sill + 1.25 - g.main, 70) for d in (-.6, .8) for y in (-.5, .5)]


SHIPS = (9.5, 32)
MODULES = (
    hull("multicat_hull", "Square work boat, push knees and a bow roller", Cat, _gear, lambda g, f: (g.x0 - .36, g.x1 + .50, g.b + .34, g.wall + .30, g.T + .02), ships=SHIPS,
         far=lambda v, g: slabs(("BULWARK", "hull", g.bow, g.x1 - .3, (g.b - .12, g.b), g.main, g.wall), ("BULWARK", "hull", g.bow, g.x1 - .3, (-g.b, .12 - g.b), g.main, g.wall), ("PUSH KNEE", "fender", g.x1 - .1, g.x1 + .4, (g.Y(1.6), g.Y(2.0)), 0, g.wall), ("PUSH KNEE", "fender", g.x1 - .1, g.x1 + .4, (-g.Y(2.0), -g.Y(1.6)), 0, g.wall)),
         name=lambda g: (g.X(15.5), g.main + .36), stern=lambda g: (0, g.main + .16), size=.30, port=.13, limits=(110000, 44000, 5000),
         fields=(pick("fender", "Along the side", (("tyres", "Tyres all round"), ("strip", "Rubber strip", .4))), pick("deck", "On the planks", (("gear", "Pipes, a pump, boxes, an anchor"), ("clear", "Nothing", .8))), pick("gate", "The rail to starboard", (("closed", "All round"), ("open", "A gate with chains", .5))),
                 pick("hook", "Towing hook", (("yes", "Yes"), ("no", "No", .5))), pick("tow", "Towing rope", (("in", "On deck"), ("out", "Out over the stern", 0))), pick("people", "People on deck", (("crew", "At their work"), ("none", "Nobody", .5))))),
    house("multicat_house", "Slim deckhouse to port, wheelhouse on top", Cat, _house, lambda g: (g.back, g.front), _rooms, lambda g: 6.5 * g.k ** 1.5, lambda g: (g.front, g.sill + .8), ships=SHIPS, far=_house_far, limits=(90000, 36000, 3600),
          fields=(pick("mast", "Mast", (("up", "Upright"), ("down", "Laid down aft", .1)), "House"), pick("helm", "Someone at the wheel", (("yes", "Yes"), ("no", "No", .5)), "House"))),
)
