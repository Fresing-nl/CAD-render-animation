"""Mooring boat (task 0892d): an open boat of thick plastic plate with a wide rim, a soft nose to push with, a console with an arch, seats behind each other and engines on her stern; she
brings a ship's lines ashore. Drawn at 10.4 m; the small one has a small console to one side of the middle and no seats."""
import numpy as np

from .. import boat_kit as K, fit as F, harbour_kit as G, shared as S
from ..boat_kit import box, by, cyl, light
from ..harbour_kit import Drawn, Shape
from ...vehicles.kit import tube
from ._harbour import house, hull, pick, slabs
from .tug_pods import C

E = np.array


class Open:
    def __init__(self, L, B, D, T):
        self.L, self.B, self.D, self.T = L, B, D, T
        self.b = B / 2 - .20
        self.x0, self.x1 = -L / 2 + .92, L / 2 - 1.12 * (L / 10.4) ** .6
        self.l = self.x1 - self.x0
        self.k = self.l / 8.4
        self.main = D - T                                                  # the floor she is walked on
        self.rail0, self.rail1 = self.main + .56 + .30 * min(1, L / 10.4), self.main + .74 + .40 * min(1, L / 10.4)
        self.small = L < 8.2
        self.front = self.X(4.55)
        self.back = self.front - .85

    def X(self, m):
        return self.x0 + m * self.k

    def seats(self, n):
        """So many of the ``n`` seats fit between the console and the engines."""
        return 0 if self.small else min(int(n), 2 * max(0, int((self.back - self.x0 - 1.0) / .72)))

    def top(self, x):
        t = (x - self.x0) / self.l
        return self.rail0 + (self.rail1 - self.rail0) * max(0, t) ** 1.8

    def lean(self, x):
        t = min(1, max(0, (x - self.X(4.2)) / (self.x1 - self.X(4.2))))
        return -.10 - .86 * t ** 1.9

    def shape(self):
        b, T = self.b, self.T

        def half(u):
            u = np.asarray(u, float)
            t = np.maximum(0, (u - .34) / .66)
            return b * np.where(u < .34, .955 + .045 * np.sin(np.pi / 2 * np.clip(u / .34, 0, 1)), .06 + .94 * np.maximum(0, 1 - t ** 2.0))
        keel = C((0, .5, .72, .86, 1), tuple(-T * q for q in (.98, 1, .97, .80, .34)))
        return Shape(keel, lambda u: (.90 * half(u), keel(u) + T * C((0, .5, .8, 1), (.50, .55, .85, .95))(u)), lambda u: (half(u), 0 * np.asarray(u, float) + self.main), lambda s: self.x0, lambda s: self.x1 - 1.9 * self.k * (1 - s) ** 1.3, .06, .06, 2)

    def form(self):
        q = 1.0 if not self.small else .82
        return Drawn(self.shape(), self.D, self.T, ((-99, self.main),), (self.X(.9), self.back - .1), {"engine": ((self.x0 - .02, 0, self.main + .42, q, 0),)}, None, 1.35)


def _gear(v, g, f, parts, moves, lamps):
    us = lambda x: float((x - g.x0) / g.l)                                                               # noqa: E731
    z0 = g.main
    P, N = f.rim(z0 - .01, 0, 1, by(70, 40, 12), 0, nose=True)
    top, lean = E([g.top(x) for x in P[:, 0]]), E([g.lean(x) for x in P[:, 0]])
    h = top - P[:, 2]
    Q = P - N * (h * lean)[:, None] + G.UP * h[:, None]
    hollow = .17                                                                                             # the wall is a hollow box, its inside upright
    I0, I1 = P - N * .15, Q - N * hollow - G.UP * .04
    parts += G.both([K.sheet("BULWARK", "hull", P, Q, .010, -N)])
    deep = P[:, 1] > .24
    parts += G.both([K.sheet("LINER", "louvre", I0[deep], I1[deep], .008, N[deep])]) if not light() else []
    # the wide rim, black, and the band of colour under it
    parts += G.both(K.boxed([_band("RIM", "rubber", Q, N, ((.055, -.075), (.055, .035), (.02, .055), (-hollow - .03, .055), (-hollow - .05, .02), (-hollow - .05, -.03), (-.03, -.075)))]))
    if not light():
        J = P + (Q - P) * ((h - .20) / h)[:, None]
        J2 = P + (Q - P) * ((h - .09) / h)[:, None]
        parts += G.both([K.sheet("BAND", "funnel", J + N * .003, J2 + N * .003, .003, N)])
        M = P + (Q - P) * .30
        parts += G.both(K.strip(M + N * .0, .05, .08, 3.0, "rubber"))
    # her stern: a well for the engines between two boxes
    e = f.edge(g.x0 + .1)
    tz = g.top(g.x0)
    parts += [box("STERN", "hull", (.09, 2 * e - .02, .44), (g.x0 + .045, 0, z0 + .21), .02)] + [box("STERN BOX", "hull", (.42 * min(1, g.k + .1), e * .40, tz - z0 - .03), (g.x0 + .21 * min(1, g.k + .1), s * e * .79, (tz + z0) / 2 - .02), .03) for s in (1, -1)]
    if not light():
        parts += [box("STERN BOX LID", "grit", (.36, e * .36, .015), (g.x0 + .21, s * e * .79, tz - .02), .004) for s in (1, -1)]
    # soft nose, frame at the bow, bow deck
    nx = Q[-1, 0]
    nz = g.top(g.x1)
    parts += F.turned(G.pad_block((0, 0, 0), (.16, .46 * g.k ** .5, .52)), y=0, t=(nx + .01, 0, nz - .20))
    fd = f.rim(z0 + .02, us(g.X(7.35)), 1, 16, -.10, nose=True)[0]
    ring = [(x, y) for x, y, _z in fd] + [(x, -y) for x, y, _z in fd[::-1]]
    try:
        parts += [G.slab("BOW DECK", "grit", ring, nz - .42, nz - .37)]
    except Exception:
        pass
    if v.frame == "yes":
        a, c = g.X(7.5), g.X(8.75)
        for s in (1, -1):
            y0, y1 = f.edge(a) * .93, .30
            parts += [tube("BOW FRAME", "railing", F._soft([(a, s * y0, nz - .42), (a + .05, s * (y0 - .02), nz + .72), (c + .10, s * (y1 + .04), nz + .72), (c + .22, s * y1, nz - .38)], .16), .021, by(12, 8, 5)),
                      tube("BOW FRAME", "railing", [(a + .02, s * y0, nz + .34), (c + .17, s * y1, nz + .34)], .017, by(10, 6, 4))]
    # cleats, floor, what lies about
    A, _ = G.along(Q[(Q[:, 0] > g.X(.4)) & (Q[:, 0] < g.X(8.0))], 1.9)
    if not light():
        for q in A:
            i = int(np.argmin(np.linalg.norm(Q - q, axis=1)))
            t = np.cross(G.UP, N[i])
            at = q - N[i] * .07 + G.UP * .085
            parts += G.both([tube("CLEAT", "steel", [at - t * .13 + G.UP * .012, at - t * .05, at + t * .05, at + t * .13 + G.UP * .012], .015, 6), cyl("CLEAT FOOT", "steel", at - G.UP * .04, at, .022, 8)])
        m = [(x, max(.12, float(f.edge(x)) - .27)) for x in np.linspace(g.X(.9), g.X(6.9), 14)]
        parts += [G.slab("FLOOR MAT", "grit", [(x, -y) for x, y in m] + [(x, y) for x, y in m[::-1]], z0 + .001, z0 + .012)]
        parts += K.coil((g.X(6.3), -.25 * g.k, z0 + .02), .30, 6, .038, "rope", 4) + K.coil((g.X(1.55), .45 * g.k, z0 + .02), .30, 6, .038, "rope_new", 7)
        parts += [box("BAG", "crate_blue", (.55, .32, .28), (g.X(6.7), .4 * g.k, z0 + .15), .06), box("ANCHOR BOX", "crate", (.45, .35, .28), (g.X(7.0), -.1, z0 + .15), .03)]
    hx = g.X(1.35)                                                                                           # the towing post before the engines
    if v.post == "yes":
        parts += [cyl("TOW POST", "gear", (hx, 0, z0), (hx, 0, z0 + .85), .075, by(18, 10, 6)), cyl("TOW POST", "gear", (hx, -.30, z0 + .68), (hx, .30, z0 + .68), .045, by(14, 8, 5)), tube("TOW POST STAY", "gear", [(hx, 0, z0 + .60), (hx + .55, 0, z0 + .02)], .035, by(10, 7, 4))]
    if v.line == "out":                                                                                      # a ship's line, from the nose up to a ship ahead
        a = [(g.X(6.2), .10, z0 + .14), (g.X(7.5), .05, nz + .05), (nx + .05, 0, nz + .10)]
        parts += [tube("MOORING LINE", "rope_new", a, .042, by(12, 8, 5))] + G.drop_line(a[-1], (nx + 13, -1.5, -.5), .042, .5)
    if v.people != "none":
        G.people(v, [(((g.X(6.6), .25 * g.k, z0 + .012, 25), (g.X(6.4), -.5 * g.k, z0 + .012, 25)), "OPERATOR", 1.80, 1)], parts, z0)


def _band(name, mat, P, N, S):
    """A closed profile (outward, up) drawn along ``P``."""
    return F.outward(G.kit.bar(name, mat, P, list(S), N, angle=32))


def _console(v, g, parts, moves, lamps):
    z0, a, c = g.main, g.back, g.front
    w = .36 if g.small else .62
    y0 = .28 if g.small and g.b > .9 else 0.0
    h = .92
    P, L = [], []
    S_ = [(c, z0), (a + .28, z0), (a + .16, z0 + .10), (a + .16, z0 + .70), (a + .02, z0 + .84), (a + .24, z0 + h + .12), (c - .22, z0 + h + .16), (c - .05, z0 + h * .75)]
    P += [G.part("CONSOLE", "black", *G.arrays(G.H.side_prism(S_, -w, w)), 25)]
    if not light():
        P += [box("CONSOLE SCREEN", "screen", (.015, w * (.62 if g.small else .48), .20), (a + .125, w * .28, z0 + .985), .004, seg=0), box("CONSOLE KEYS", "louvre", (.012, .22, .12), (a + .11, -w * .45, z0 + .965), .003, seg=0), box("CONSOLE DOOR", "grit", (.012, w * 1.3, .42), (c - .015, 0, z0 + .38), .01)]
        P += F.turned([tube("WHEEL", "rubber", [(0, .17 * np.cos(q), .17 * np.sin(q)) for q in np.linspace(0, 2 * np.pi, by(22, 14, 8), endpoint=False)], .014, by(9, 6, 4), closed=True), *[tube("WHEEL SPOKE", "steel", [(0, 0, 0), (0, .16 * np.cos(q), .16 * np.sin(q))], .009, 5) for q in (.5, 2.6, 4.7)], cyl("WHEEL HUB", "black", (-.01, 0, 0), (.10, 0, -.03), .035, 10)], y=-28, t=(a - .02, -w * .30, z0 + .93))
        P += [tube("THROTTLE", "chrome", [(a + .20, -w + .08, z0 + .98), (a + .06, -w + .08, z0 + 1.14)], .014, 6)]
    # screen of glass
    P += [G.part("WINDSCREEN", "clear", *G.arrays(G.H.side_prism([(c - .24, z0 + h + .15), (c - .225, z0 + h + .15), (a + .245, z0 + h + .62), (a + .23, z0 + h + .62)], -w + .03, w - .03)), 25)]
    P += [tube("WINDSCREEN FRAME", "railing", [(c - .23, -w + .02, z0 + h + .10), (a + .235, -w + .02, z0 + h + .63), (a + .235, w - .02, z0 + h + .63), (c - .23, w - .02, z0 + h + .10)], .018, by(10, 7, 4))]
    # the arch over it: radar, lamps, horn, whips
    top = z0 + 2.22 if v.arch == "yes" else z0 + h + .66
    W = w + .06
    if v.arch == "yes":
        for s in (1, -1):
            P += [tube("ARCH", "black", F._soft([(c - .12, s * W, z0 + .25), (c - .30, s * W, z0 + 1.35), (a - .30, s * (W - .05), top - .02), (a - .42, s * (W - .16), top + .06)], .12), .040, by(14, 9, 5)), tube("ARCH", "black", [(a + .30, s * W, z0 + .85), (a - .12, s * (W - .03), top - .22)], .030, by(12, 8, 5))]
        P += [box("ARCH SHELF", "black", (.46, 2 * W - .10, .05), (a - .34, 0, top + .04), .02)]
        P += [cyl("RADAR DOME", "white", (a - .32, 0, top + .07), (a - .32, 0, top + .26), .24, by(30, 18, 9), bevel=.05)]
        P += K.whip((a - .42, W - .15, top + .05), 1.9, (-.35, 0), .010) + K.whip((a - .42, .15 - W, top + .05), 1.6, (-.30, 0), .010)
        mast = (a - .50, 0, top + .06)
        P += [tube("LAMP POST", "black", [mast, (a - .56, 0, top + .62)], .020, by(8, 6, 4))]
        L += S.lights(P, (a - .20, W + .03, top - .10), (a - .50, 0, top + .48), (a - .62, 0, top + .30), (a - .56, 0, top + .66))
        for s in (1, -1):
            L.append(K.flood(P, f"flood.{'ps'[s < 0]}.0", (a - .08, s * W * .6, top + .14), (1, .1 * s, -.35), .16, .11))
    else:
        L += S.lights(P, (c - .05, w + .03, z0 + .80), (a + .10, 0, top + .55), (a + .02, 0, top + .30), (a + .10, 0, top + .72))
        P += [tube("LAMP POST", "black", [(a + .10, 0, z0 + h), (a + .10, 0, top + .70)], .018, by(8, 6, 4))]
    # seats behind it, or a leaning post
    n = g.seats(v.seats)
    if g.small or n == 0:
        P += [box("LEANING SEAT", "seat", (.30, w * 1.1, .10), (a - .78, 0, z0 + .82), .04), box("LEANING SEAT FOOT", "black", (.24, w * .8, .76), (a - .78, 0, z0 + .39), .03)]
    else:
        for k in range(n):
            x, y = a - .85 - .72 * (k // 2), (.34 if k % 2 else -.34)
            P += _saddle((x, y, z0))
    if v.helm == "yes" and not light():
        y = -w * .30 if g.small or n == 0 else -.34
        P += K.person((a - .42, y, z0 + .012), 0, "OPERATOR", "OFFSHORE", 1.80, 2)
    parts += [q.moved(t=(0, y0, 0), node=q.node) for q in P]
    from dataclasses import replace
    lamps += [replace(q, at=(q.at[0], q.at[1] + y0, q.at[2])) for q in L]


def _saddle(at):
    """A sprung seat to sit astride, a grip for the one behind."""
    if light():
        return [box("SEAT", "seat", (.55, .32, .80), (at[0], at[1], at[2] + .4), 0, seg=0)]
    return F.turned([box("SEAT FOOT", "black", (.46, .22, .52), (0, 0, .27), .03), box("SEAT", "seat", (.58, .30, .15), (0, 0, .62), .06), F.turned([box("SEAT BACK", "seat", (.10, .34, .34), (0, 0, .17), .045)], y=-10, t=(-.27, 0, .66))[0], tube("SEAT GRIP", "steel", [(-.33, -.13, .92), (-.42, -.13, 1.02), (-.42, .13, 1.02), (-.33, .13, .92)], .013, by(8, 6, 4))], t=at)


def _rooms(v, g):
    a, c, z = g.back, g.front, g.main
    w = .7 if not g.small else .75
    out = [(a, c, -w, w, z, z + 1.6)]
    n = g.seats(v.seats)
    out.append((a - .85 - .72 * max(0, (n - 1) // 2) - .45, a, -.62, .75, z, z + 1.1))
    if v.arch == "yes":
        out.append((a - .66, c, -.75, .95, z + 1.2, z + 3.0))
    top = z + (2.22 if v.arch == "yes" else 1.58)
    out.append((a - 1.05, a - .3, -w - .15, w + .15, top - .1, top + 2.2))
    return out


def _far(v, g):
    a, c, z = g.back, g.front, g.main
    return slabs(("CONSOLE", "black", a, c, .5, z, z + 1.0), ("CONSOLE GLASS", "glass", a + .2, c - .2, .5, z + 1.0, z + 1.5), *((("ARCH", "black", a - .5, a, .55, z + 2.1, z + 2.35),) if v.arch == "yes" else ()))


def _far_hull(v, g):
    e = g.b
    return slabs(("SIDE", "hull", g.x0, g.X(6.2), (e - .12, e + .06), g.main, g.rail0 + .1), ("SIDE", "hull", g.x0, g.X(6.2), (-e - .06, .12 - e), g.main, g.rail0 + .1), ("SIDE", "hull", g.X(6.2), g.x1 + .3, .5 * e, g.main, g.rail1 - .3))


SHIPS = (6, 11.5)
MODULES = (
    hull("mooring_hull", "Open plastic boat with a wide rim", Open, _gear, lambda g, f: (g.x0 - .02, g.L / 2 + .02, g.b + .22, g.rail1 + .80, g.T + .01), ships=SHIPS, far=_far_hull,
         name=lambda g: (g.X(5.4), g.main + .50), stern=None, size=.20, port=.09, limits=(70000, 30000, 4000),
         fields=(pick("frame", "Frame at the bow", (("yes", "Yes"), ("no", "No", .6))), pick("post", "Towing post", (("yes", "Yes"), ("no", "No", .5))), pick("line", "A ship's line", (("in", "Coiled on board"), ("out", "Out over the bow", 0))), pick("people", "Someone at the bow", (("crew", "Yes"), ("none", "No", .5))))),
    house("mooring_console", "Console with seats", Open, _console, lambda g: (g.back, g.front), _rooms, lambda g: .25 * g.k, lambda g: (g.back, g.main + 1.55), ships=SHIPS, far=_far, limits=(60000, 26000, 2400), wide=lambda g: 1.3,
          fields=(pick("arch", "Arch with radar", (("yes", "Yes"), ("no", "No", .4)), "House"), pick("seats", "Seats", (("6", "Six"), ("4", "Four"), ("2", "Two"), ("0", "One to lean on")), "House"), pick("helm", "Someone at the wheel", (("yes", "Yes"), ("no", "No", .3)), "House"))),
)
