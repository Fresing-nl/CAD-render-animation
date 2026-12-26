"""Line boat (task 0892d): the strong little steel boat of the boatmen who take a big ship's lines to the bollards. A round wheelhouse in the middle, a high bow with a thick soft nose,
a towing hook behind the house and hoops of tube over the after deck that keep a rope off the screw; rubber all round. Her lines are those of the old tug, shorter and with one deck."""
import numpy as np

from .. import boat_kit as K, fit as F, harbour_kit as G
from ..boat_kit import box, by, cyl, light
from ..harbour_kit import Drawn
from ...vehicles.kit import part, tube
from ._harbour import aerial, house, hull, pick, roof, slabs
from .tug_old import Old

E = np.array


class Line(Old):
    """Drawn at 10.5 x 3.6 m."""
    def __init__(self, L, B, D, T):
        super().__init__(L, B, D, T)
        self.fore = self.stand = self.main
        self.tail, self.nose = self.main + .52, self.main + 1.02 * (L / 10.5) ** .5
        self.w = min(1.02, self.b - .50)
        self.back, self.front = self.X(6.3), self.X(6.3) + 2.25 * min(1.3, max(.86, L / 10.5))
        self.floor = self.main

    def top(self, x):
        t = max(0.0, (x - self.X(5.0)) / (-self.x0 - self.X(5.0)))
        return self.tail + (self.nose - self.tail) * t ** 1.6

    def form(self):
        r = min(.44 * (self.L / 10.5) ** .8, .36 * self.T)
        return Drawn(self.shape(), self.D, self.T, ((-99, self.main),), (self.x0 + .5, self.back - .1), {"prop": ((self.X(1.72), 0.0, -self.T + 1.30 * r, r, -.36 * self.T),)}, None, 1.45, (16, 36, 60))


def _gear(v, g, f, parts, moves, lamps):
    X, z0 = g.X, g.main
    us = lambda x: float((x - g.x0) / (-2 * g.x0))                                                       # noqa: E731
    parts += G.bulwark(f, 0, 1, z0, g.top, lambda x: -.16 * max(0, (x - X(8)) / (-g.x0 - X(8))), ports=np.arange(X(1.4), X(10), 1.75), transom=True, n=84, stays=.8, deep=.18, capr=.032)
    P, N = f.rim(z0 - .03, 0, 1, 90, .10, transom=True)
    parts += G.logs(G.whole(P), .13, .8)
    P, N = f.rim(lambda x: g.top(x) - .10, us(X(8.6)), 1, 40, .06)
    P = G.whole(P)
    parts += G.logs(P, .12, .6)
    # the soft nose: upright blocks under the log
    P, N = f.rim(lambda x: z0 + (g.top(x) - z0) * .42, us(X(12.6)), 1, 30, .02)
    N = np.concatenate([N, (N[:-1] * [1, -1, 1])[::-1]])
    parts += G.blocks(G.whole(P), N, .17, .62 * (g.nose - g.main), .24)
    if v.fender == "tyres":
        P, N = f.rim(z0 - .16, us(X(3.0)), us(X(8.2)), 60, .20)
        parts += G.both(G.tyres(P, N, 1.05, .28, .17, .50, .10))
    # bitts, hook, hatch, hoops
    e = f.edge
    parts += [cyl("BOW BITT", "gear", (X(12.0), 0, z0), (X(12.0), 0, z0 + .78), .095, by(20, 11, 7)), cyl("BOW BITT", "gear", (X(12.0), -.34, z0 + .60), (X(12.0), .34, z0 + .60), .055, by(16, 9, 5))]
    hx = X(5.15)
    parts += [cyl("TOW BITT", "gear", (hx, s * .22, z0), (hx, s * .22, z0 + .82), .085, by(18, 10, 6)) for s in (1, -1)] + [cyl("TOW BITT", "gear", (hx, -.46, z0 + .62), (hx, .46, z0 + .62), .065, by(16, 9, 5))] + G.tow_hook((hx - .08, 0, z0 - .22), .62)
    parts += G.both(K.bitts((X(1.5), e(X(1.5)) - .32, z0), 14, .55, "gear"))
    if v.hoops == "yes":
        for x, h in ((X(3.9), 1.45), (X(1.9), 1.15)):
            y = e(x) - .06
            parts.append(tube("ROPE HOOP", "yellow", F._soft([(x, -y, g.top(x) - .03), (x, -y * .86, z0 + h), (x, y * .86, z0 + h), (x, y, g.top(x) - .03)], .35), .034, by(14, 9, 5)))
        parts += [tube("ROPE HOOP", "yellow", F._soft([(g.back + .16, s * (g.w - .34), z0 + 1.99), (X(3.9), s * .42, z0 + 1.45), (X(1.9), s * .34, z0 + 1.15), (g.x0 + .06, s * .30, g.top(g.x0))], .3), .028, by(14, 9, 5)) for s in (1, -1)]    # from the roof, clear of the door
    parts += [box("CASING", "deck", (.95 * g.k ** .5, .95, .30), (X(3.05), 0, z0 + .15), .04), box("CASING LID", "house", (1.0 * g.k ** .5, 1.0, .04), (X(3.05), 0, z0 + .32), .012)]
    if not light():
        parts += K.coil((X(11.0), -.42, z0), .26, 6, .040, "rope", 4) + K.coil((X(4.35), .80 * g.kb, z0), .27, 6, .038, "rope_new", 7) + K.manhole((X(11.1), .40, z0), .20, "deck")
        parts += F.vent((X(4.4), -e(X(4.4)) + .32, z0), .62, .06, 180) + [box("TOOL BOX", "red", (.40, .24, .22), (X(4.0), -.72 * g.kb, z0 + .11), .02)]
        parts += [tube("BOAT HOOK", "timber", [(X(6.6), -g.b + .12, z0 + .30), (X(10.2), -g.b + .26, z0 + .34)], .018, 6)] + [box("HOOK CLIP", "steel", (.04, .14, .03), (x, -g.b + y, z0 + .30 + (x - X(6.6)) / (X(10.2) - X(6.6)) * .04), .006) for x, y in ((X(7.2), .08), (X(9.4), .16))]
    if v.line == "out":                                                                                      # two of a ship's lines on board, their eyes on the bitt
        a = [(X(12.0), .04, z0 + .66), (-g.x0 - .02, .12, g.nose + .10)]
        parts += [tube("MOORING LINE", "rope_new", a, .042, by(12, 8, 5))] + G.drop_line(a[-1], (-g.x0 + 12, 3.0, -.5), .042, .6)
        b = [(hx, -.10, z0 + .72), (hx - .30, -.13, z0 + .96), (X(3.9) + .12, -.2, z0 + 1.50), (X(3.9), -.2, z0 + 1.53), (X(3.9) - .15, -.2, z0 + 1.50), (X(1.9), -.24, z0 + 1.22), (g.x0 - .02, -.26, g.tail + .09)]
        parts += [tube("MOORING LINE", "rope_new", b, .042, by(12, 8, 5))] + G.drop_line(b[-1], (g.x0 - 12, -2.4, -.5), .042, .5)
    if v.people != "none":
        G.people(v, [(((X(10.9), .15, z0, 15),), "OPERATOR", 1.79, 1), (((X(4.35), -.10 - .5 * g.kb, z0, 190),), "STANDING", 1.83, 2)][:2 if g.L > 9.2 else 1], parts, z0)


def _house(v, g, parts, moves, lamps):
    a, c, w, z0 = g.back, g.front, g.w, g.main
    half = [(c, w * .42), (c - .30, w * .84), (c - .72, w), (a + .28, w), (a, w - .26)]
    sill = z0 + 1.06
    p, mv, r, T = G.bridge(half, z0, sill, sill + .86, .10, .02, .05, "aft", panes=.85, over=.09, fascia="hull", posts=.075, helm=v.helm == "yes", chairs=1, desk=.9, floor=z0)
    parts += p
    moves.update(mv)
    if not light():
        parts += G.ribbon(K.mirrored(half), z0 + .02, z0 + .30, gap=(a - .3, a + .2, -.47, .47))
        parts += K.buoy((a + 1.1, w + .03, z0 + .62), (0, 1, 0), .29) + F.vent((c + .30, -.55 * w, z0), .55, .06, 0)
    parts += [tube("EXHAUST", "louvre", F._soft([(a - .14, w - .20, z0), (a - .14, w - .20, r + .55), (a - .36, w - .20, r + .85)], .18), .065, by(16, 9, 6))]
    roof(parts, moves, lamps, a + .12, c - .22, w - .10, r, (a + .55, r - .02), 2.15, side=a + 1.2, search=1, radars=1, yards=((.62, .9),), floods=2, tow=1, whips=1, down=v.mast == "down", domes=0)


def _rooms(v, g):
    a, c, w, z = g.back, g.front, g.w, g.main
    r = z + 2.1
    return [aerial(a + .12, w - .10, r - .1), (c, c + .55, -w, 0, z, z + .8), (a - .3, c + .15, -w - .3, w + .3, r - .3, r + .8), (a - .45, c + .06, -w - .14, w + .14, z, r), (a - .42, a, w - .35, w, z, r + .95), (a + .1, c - .1, -.7, .7, r, r + 2.4) if v.mast != "down" else (a - 1.6, c - .1, -.8, .8, r - .3, r + 1.4)]


def _house_far(v, g):
    a, c, w, z = g.back, g.front, g.w, g.main
    return slabs(("HOUSE", "house", a, c, w, z, z + 1.06), ("GLASS BAND", "frame", a + .05, c - .05, w, z + 1.06, z + 1.95), ("ROOF", "hull", a - .05, c + .05, w + .08, z + 1.95, z + 2.08), ("MAST", "house", a + .5, a + .62, .06, z + 2.08, z + 3.8))


def INDOORS(v):
    return [(d, 0, 1.8, 40) for d in (-.4, .5)]


SHIPS = (7.5, 14)
MODULES = (
    hull("line_boat_hull", "Steel boat with a soft nose and hoops", Line, _gear, lambda g, f: (g.x0 - .26, -g.x0 + .34, g.b + .26, g.nose + .35, g.T + .02), ships=SHIPS, far=lambda v, g: slabs(("NOSE", "fender", -g.x0 - .3, -g.x0 + .2, .7, g.main, g.nose)),
         name=lambda g: (g.X(9.6), g.main + .19), stern=lambda g: (0, g.main + .13), size=.16, port=.09, limits=(90000, 36000, 4200),
         fields=(pick("fender", "Along the side", (("tyres", "Rubber and tyres"), ("log", "Rubber only", .8))), pick("hoops", "Hoops over the after deck", (("yes", "Yes"), ("no", "No", .3))), pick("line", "A ship's lines", (("in", "None on board"), ("out", "One ahead, one astern", 0))),
                 pick("people", "People on deck", (("crew", "At their work"), ("none", "Nobody", .5))))),
    house("line_boat_house", "Round wheelhouse in the middle", Line, _house, lambda g: (g.back, g.front), _rooms, lambda g: .9 * g.k, lambda g: (g.front - .3, g.main + 1.55), ships=SHIPS, far=_house_far, limits=(70000, 30000, 3000),
          fields=(pick("mast", "Mast", (("up", "Upright"), ("down", "Laid down aft", .1)), "House"), pick("helm", "Someone at the wheel", (("yes", "Yes"), ("no", "No", .4)), "House"))),
)
