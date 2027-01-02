"""The hulls of the fast boats with one hull (task 0892c): pilot, crew, rescue, survey and patrol boats of 14 to 28 m with an upright sharp bow; a patrol
vessel of 30 to 45 m with a leaning bow; a large crew vessel of 34 to 74 m whose fore part rises to a full deck height over a long working deck.

A hull is a few long lines (``Lines``): the deck's middle, its edge, the chine, the bilge, the keel, each [(f, y, z)] with ``f`` = metres from the transom on
the boat it was measured from. ``Fast`` carries them to another length, beam, depth and draught, answers the frame's questions and gives the solid. What
is fixed to a hull (fender, rails, hatches, bow, marks) is drawn by ``_small``, ``_patrol`` and ``_large``. Houses: ``boat_fast_house.py``.
"""
import math

import numpy as np
from .. import boat_kit as K, fit as F, hull as H, shared as S
from ..boat_kit import box, by, cyl, light
from ..model import Model, Move
from ..ship_form import Area, Form, Water
from ..ship_forms import weigh
from ..ship_frame import Field, Hull, Number, Option, form
from ...vehicles import kit
from ...vehicles.kit import Part, part, tube

E = np.array


class Lines:
    """One measured hull. ``aft`` = its deck's height aft, ``T`` = how deep its body goes; ``turn`` = the radius of the transom's corners."""
    def __init__(self, L, half, aft, T, deck, chine, bilge, keel, side=None, turn=.42, camber=.05):
        self.L, self.half, self.aft, self.T, self.turn, self.camber = L, half, aft, T, turn, camber
        self.rows = [deck, *((side,) if side else ()), chine, bilge, keel]


SMALL = Lines(19.4, 2.30, 1.18, 1.00,
              deck=((0, 2.20, 1.18), (3, 2.28, 1.18), (6, 2.30, 1.21), (10, 2.29, 1.32), (12.4, 2.12, 1.43), (14.4, 1.76, 1.57), (16.2, 1.26, 1.72), (17.8, .70, 1.87), (18.9, .25, 1.98), (19.4, .0, 2.03)),
              side=((0, 2.17, .62), (3, 2.24, .62), (6, 2.26, .66), (10, 2.19, .80), (12.4, 1.96, .94), (14.4, 1.56, 1.09), (16.2, 1.07, 1.26), (17.8, .56, 1.42), (18.9, .18, 1.53), (19.33, .0, 1.58)),
              chine=((0, 2.08, .02), (3, 2.13, .03), (6, 2.13, .09), (10, 1.98, .28), (12.4, 1.70, .46), (14.4, 1.31, .64), (16.2, .86, .82), (17.8, .42, .99), (18.8, .15, 1.09), (19.24, .0, 1.13)),
              bilge=((0, 1.05, -.20), (3, 1.08, -.24), (6, 1.05, -.31), (10, .88, -.40), (13, .62, -.46), (16, .33, -.48), (18.2, .11, -.44), (19.10, .0, -.40)),
              keel=((0, 0, -.42), (3, 0, -.50), (6, 0, -.66), (10, 0, -.88), (14, 0, -.98), (17.8, 0, -1.0), (18.75, 0, -.97), (18.98, 0, -.80)))
PATROL = Lines(42.8, 3.45, 1.80, 2.0,
               deck=((0, 2.95, 1.80), (5, 3.20, 1.80), (14, 3.42, 1.83), (22, 3.40, 1.98), (27, 3.10, 2.26), (31, 2.60, 2.60), (35, 1.90, 2.98), (39, 1.00, 3.40), (41.6, .33, 3.72), (42.8, 0, 3.87)),
               side=((0, 2.90, .95), (5, 3.14, .95), (14, 3.33, .98), (22, 3.24, 1.16), (27, 2.80, 1.46), (31, 2.18, 1.80), (35, 1.43, 2.20), (38.6, .68, 2.60), (40.9, .20, 2.90), (41.9, 0, 3.02)),
               chine=((0, 2.72, .02), (5, 2.95, .02), (14, 3.10, .10), (22, 2.86, .34), (27, 2.30, .66), (31, 1.65, 1.02), (35, .94, 1.44), (38.4, .38, 1.84), (40.2, .10, 2.06), (41.0, 0, 2.16)),
               bilge=((0, 1.45, -.36), (5, 1.60, -.50), (14, 1.78, -.88), (22, 1.52, -1.02), (28, 1.02, -1.02), (33, .52, -.92), (36.6, .18, -.76), (38.9, 0, -.55)),
               keel=((0, 0, -.62), (5, 0, -.92), (10, 0, -1.42), (16, 0, -1.84), (24, 0, -1.98), (32, 0, -2.0), (35.4, 0, -1.93), (37.1, 0, -1.62), (37.9, 0, -1.25)), turn=.35)


class Fast(Form):
    """A hull from ``Lines`` at a length, beam, depth and draught. ``step`` = (x, height): behind it her deck lies lower (the large one)."""
    family = "one"

    def __init__(self, look, length, beam, depth, draught, main=(.02, .80), step=None, sheer=0.0):
        self.look, self.length, self.beam, self.depth, self.draught, self.step = look, length, beam, depth, draught, step
        self.stern, self.bow = -length / 2, length / 2
        self.kx, self.ky = length / look.L, beam / 2 / look.half
        up, down = (depth - draught) / look.aft, draught / look.T
        self.up = lambda z: np.where(np.asarray(z) > 0, np.asarray(z) * up, np.asarray(z) * down)
        rows = [E([(f * self.kx - length / 2, y * self.ky, float(self.up(z))) for f, y, z in r]) for r in look.rows]
        for k, P in enumerate(rows[:3 if len(rows) > 4 else 2]):                                 # ``sheer``: metres her bow stands higher than drawn
            P[:, 2] += sheer * (1, .8, .55)[k] * np.clip(((P[:, 0] + length / 2) / length - .40) / .60, 0, 1) ** 1.8
        deck = rows[0]
        mid = deck * [1, 0, 1] + np.stack([0 * deck[:, 0], 0 * deck[:, 0], look.camber * np.minimum(1, deck[:, 1] / (deck[:, 1].max() * .6))], 1)
        self.lines = [mid, *rows]
        self._x = np.linspace(self.stern - .5, self.bow + .5, 1201)
        self._yz = E([[H.curve(P[:, 0], P[:, k], np.clip(self._x, P[0, 0], P[-1, 0])) for k in (1, 2)] for P in self.lines])
        self.main, self._w = main, {}

    def X(self, f):
        return f * self.kx - self.length / 2

    def at(self, x):
        k = int(np.clip(round((x - self._x[0]) / (self._x[1] - self._x[0])), 0, len(self._x) - 1))
        return self._yz[:, 0, k], self._yz[:, 1, k]

    def rim(self, x) -> float:
        """Half her breadth at the deck's edge."""
        y = float(self.at(x)[0][1])
        r, d = self.look.turn, x - self.stern
        return y - (r - math.sqrt(max(0.0, r * r - (r - d) ** 2)) if 0 <= d < r else r if d < 0 else 0)

    def areas(self) -> tuple:
        L, a, c = self.length, self.stern + self.main[0] * self.length, self.stern + self.main[1] * self.length
        if self.step is None:
            return (Area("main", a, c, min(self.deck(x) for x in np.linspace(a, c, 9)), min(self.edge(x) for x in np.linspace(a, c, 9))),)
        s = self.step[0]
        top = min(self.deck(x) for x in np.linspace(s + .1, self.stern + .93 * L, 9))
        return (Area("main", self.stern + .35, s - .35, self.step[1], min(self.edge(x) for x in np.linspace(self.stern + .4, s - .4, 7))), Area("fore", s + .1, self.stern + .93 * L, top, self.edge(self.stern + .9 * L)))

    def deck(self, x) -> float:
        return self.step[1] if self.step is not None and x < self.step[0] else float(self.at(x)[1][1])

    def edge(self, x) -> float:
        return max(0.0, self.rim(x) - .16)

    def side(self, x, z) -> float:
        y, h = self.at(x)
        return float(np.interp(z, h[:0:-1], y[:0:-1]))

    def under(self, x, y) -> float:
        b, h = self.at(x)
        k = len(b) - 3                                                 # from the chine to the keel
        return float(np.interp(-abs(y), -b[k:], h[k:]))

    def spots(self, what, n) -> tuple:
        n = max(1, n)
        ys = (0.0,) if n == 1 else tuple(np.linspace(1, -1, n) * .44 * self.beam / 2)
        if what in ("jet", "outboard"):
            r = min(.27 * self.draught, .056 * self.beam)
            z = -.02 * self.draught + r * .15
            return tuple((self.stern, y, z, r, self.deck(self.stern + .2)) for y in ys)
        r = min(.40 * self.draught, .078 * self.beam)
        x = self.stern + 3.1 * r + .25
        return tuple((x, y, self.under(x, y) - 1.18 * r, r, self.under(x - .8 * r, y)) for y in ys)

    def corner(self, M):
        r = self.look.turn * (self.ky if self.step else 1)
        y, a = float(self.at(self.stern + .02)[0][1]), np.linspace(math.pi, math.pi / 2, by(12, 7, 3))
        q = [(self.stern + r + r * math.cos(t), y - r + r * math.sin(t)) for t in a]
        s = self.stern + 4 * r
        q += [(s, y + .8), (self.bow + 1, y + 1.5)]
        return M ^ H.prism(q + [(x, -v) for x, v in q[::-1]], -30, 60)

    def solid(self, fine):
        with kit.at_level("close" if fine[1] >= 90 else "near" if fine[1] >= 20 else "light"):
            lines = self.lines if fine[1] >= 20 else [list(dict.fromkeys(tuple(q) for q in (P[0], P[len(P) // 2], P[int(len(P) * .8)], P[-1]))) for P in self.lines]
            M = K.shell(lines, None if fine[1] >= 20 else 4)
            M = self.corner(M) if fine[1] >= 20 else M
            return self.cut(M) if self.step is not None else M

    def cut(self, M):
        x, z = self.step
        return M - S.box((-999, x), (-99, 99), (z, 99))

    def skin(self, M, angle=24.0) -> list:
        return S.hull_parts(M, self.areas()[0].z - .35, angle)

    def water(self, draught=None) -> Water:
        T = round(self.draught if draught is None else draught, 4)
        if T not in self._w:
            self._w[T] = weigh(self.solid((16, 40)), T, T - self.draught)
        return self._w[T]

    def body(self) -> float:
        return .062 * self.length * self.beam * self.depth * (1 + self.length / 160)               # an aluminium boat of 19 x 4.6 x 2.2 m: 14 t of plate, engines and piping


# --------------------------------------------------------------------------------------------- what is fixed to the smaller ones
def port_side(b, dz, f0=0.0, f1=1.0, n=None, out=0.0, wrap=0.0):
    """Points along her side ``dz`` under the deck's edge from share f0 to f1 of her length; ``wrap`` = metres it goes on round the transom's corner."""
    x = b.stern + b.length * np.linspace(f0, f1, n or by(40, 22, 9))
    r = b.look.turn * (b.ky if b.step else 1)
    pts = []
    if wrap:
        a = np.linspace(math.pi, math.pi / 2, by(9, 6, 3))
        y = float(b.at(b.stern + .02)[0][1])
        pts = [(b.stern - out, y - r - wrap, b.deck(b.stern) + dz)] + [(b.stern + r + (r + out) * math.cos(t), y - r + (r + out) * math.sin(t), b.deck(b.stern) + dz) for t in a]
        x = b.stern + np.linspace(r * 1.6, b.length * f1, n or by(40, 22, 9))
    for q in x:
        z = float(b.at(q)[1][1]) + dz if b.step is None or q > b.step[0] else b.step[1] + dz
        pts.append((q, b.side(q, z) + out, z))
    return E(pts)


def swept(name, mat, P, O, S_, end=.5):
    """A body along a line whose section changes: ``S_[k]`` = [(out, up)] at point k; its ends are rounded in."""
    P, O = E(P, float), E(O, float)
    n, m = len(P), len(S_[0])
    S_ = E(S_, float)
    V = P[:, None] + O[:, None] * S_[..., 0:1] + E([0, 0, 1.]) * S_[..., 1:2]
    i, T = np.arange(n - 1), []
    for a in range(m):
        b = (a + 1) % m
        T += [np.stack([i * m + a, i * m + b, (i + 1) * m + b], 1), np.stack([i * m + a, (i + 1) * m + b, (i + 1) * m + a], 1)]
    V = V.reshape(-1, 3)
    tt = np.asarray(kit.m3.triangulate([K.ccw(S_[0])]), int)
    if np.sum(S_[0][:, 0] * np.roll(S_[0][:, 1], -1) - np.roll(S_[0][:, 0], -1) * S_[0][:, 1]) < 0:
        tt = m - 1 - tt
    T += [tt[:, ::-1], tt + (n - 1) * m]
    return F.outward(part(name, mat, V, np.concatenate(T), 38))


def outward_of(P):
    t = np.gradient(E(P, float), axis=0)
    o = np.stack([-t[:, 1], t[:, 0], 0 * t[:, 0]], 1)
    o *= np.where(o[:, 1:2] >= 0, 1, -1)
    return o / np.maximum(np.linalg.norm(o, axis=1, keepdims=True), 1e-9)


def collar(b, parts):
    """The rescue boat's collar: foam in a thick skin all along the deck's edge, broad aft and slim at the bow, in lengths, with grooves."""
    P = port_side(b, -.30, f1=.996, n=by(44, 26, 10), wrap=.28)
    O = outward_of(P)
    O[0] = O[1] = (-1, 0, 0)
    a = np.linspace(math.atan2(O[-1][0], O[-1][1]), math.pi / 2, by(9, 6, 3))[1:]                       # round the stem to the middle, where it meets its other half
    c = E([b.bow - .05, 0, P[-1][2]])
    P = np.concatenate([P[:-1], [c * [1, 0, 1] + [-(.10 * (1 - math.sin(q))), .09 * math.cos(q), 0] for q in a]])
    O = np.concatenate([O[:-1], [(math.sin(q), math.cos(q), 0) for q in a]])
    f = np.clip((P[:, 0] - b.stern) / b.length, 0, 1)
    w, h = np.interp(f, (0, .3, .75, 1), (.50, .50, .42, .20)), np.interp(f, (0, .3, .75, 1), (.80, .80, .66, .46))
    a = np.linspace(-math.pi / 2, math.pi / 2, by(17, 9, 5))
    g = 1 - .035 * (np.arange(len(a)) % 4 == 2) * (not light())
    Sx = [[(-.10, -hh / 2 * .9), *[(ww * abs(math.cos(t)) ** .55 * k, hh / 2 * math.sin(t)) for t, k in zip(a, g)], (-.10, hh / 2 * .9)] for ww, hh in zip(w, h)]
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]                                   # its aft end is round
    for k in np.nonzero(d < .32)[0]:
        q = math.sqrt(max(.03, 1 - (1 - d[k] / .32) ** 2))
        Sx[k] = [(x * q if x > 0 else x, y_ * (.45 + .55 * q)) for x, y_ in Sx[k]]
    parts += F.both([swept("COLLAR", "fender", P, O, Sx)])
    if not light():
        for q in np.linspace(.10, .90, by(8, 5, 0)):                                         # straps over it
            k = int(np.argmin(np.abs(f - q)))
            L = [P[k] + O[k] * (x + .008) + E([0, 0, z * 1.01]) for x, z in Sx[k][1:-1]]
            parts += F.both([tube("COLLAR STRAP", "black", L, .020, by(5, 4, 3), flat=.35)])


def slanted(b, parts, f0, f1, n):
    """Rubbers low on the bow where she lies against a ship: a frame of slanting pieces between the fender and a lower one."""
    x = b.stern + b.length * np.linspace(f0, f1, n + 1)
    top = lambda q: float(b.at(q)[1][1]) - .20                                               # noqa: E731
    low = lambda q: top(q) - .30 * (b.depth - b.draught) - .30                               # noqa: E731
    d = .42
    kw = dict(w=.07, h=.11, piece=9, flats=None)
    P = [(q, b.side(q, low(q)) + .004, low(q)) for q in np.linspace(x[0] - d, x[-1] - d * .6, by(12, 7, 4))]
    parts += F.both(K.strip(P, **kw))
    for q in x:
        t = np.linspace(.06, 1, 4)
        L = [(a, b.side(a, z) + .004, z) for a, z in ((q - d * (1 - u), low(q) + (top(q) - low(q)) * u) for u in t)]
        parts += F.both(K.strip(L, out=(0, 1, 0), **kw))


def landing(b, parts):
    """The step-over bow of a crew boat: a thick foam fender round her bow, ribbed at its nose, with a grating and hoops on it."""
    z = float(b.at(b.X(b.look.L * .95))[1][1]) - .16
    tip, half = b.bow + .50, .235 * b.beam
    q = [(-2.35, 1.46), (-1.8, 1.32), (-1.15, 1.12), (-.58, .86), (-.18, .56), (.0, .24), (.0, 0)]
    c = E([(tip - .42 + x, y * half / 1.15) for x, y in q])
    c[0, 1] = max(c[0, 1], b.side(c[0, 0], z) + .02)
    P = E([(*p, z) for p in np.concatenate([c, (c * [1, -1])[-2::-1]])])
    t = np.linspace(0, 1, by(41, 25, 11))
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    P = np.stack([H.curve(s / s[-1], P[:, k], t) for k in range(3)], 1)
    g = np.gradient(P, axis=0)
    O = np.stack([g[:, 1], -g[:, 0], 0 * g[:, 0]], 1)
    O *= np.where((O * (P - [tip - 2.4, 0, z])).sum(1, keepdims=True) >= 0, 1, -1)
    O /= np.linalg.norm(O, axis=1, keepdims=True)
    a = np.linspace(-math.pi / 2, math.pi / 2, by(13, 8, 5))
    Sx = [[(-.24, -.28), *[(.36 * abs(math.cos(u)) ** .45, .31 * math.sin(u)) for u in a], (-.24, .28)]] * len(P)
    d = np.minimum(s_ := np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))], s_[-1] - s_)          # its ends run out round to her side
    k = np.sqrt(np.clip(1 - (1 - np.clip(d / .45, 0, 1)) ** 2, .02, 1))
    Sx = [[((x + .24) * q - .24, z_ * (.35 + .65 * q)) for x, z_ in S_] for S_, q in zip(Sx, k)]
    parts.append(swept("BOW FENDER", "fender", P, O, Sx))
    if not light():
        for k in range(2, len(P) - 2, 1 if K.close() else 2):                              # ribs that grip
            if d[k] > .5:
                L = [P[k] + O[k] * (x + .006) + E([0, 0, h]) for x, h in Sx[k][2:-2]]
                parts.append(tube("BOW FENDER RIB", "rubber", L, .024, by(6, 4, 3)))
    inner = [(x - .02, y * .90) for x, y in c]
    top = z + .29
    parts += K.grating(E([(x, y) for x, y in inner] + [(x, -y) for x, y in inner[-2::-1]]), top - .03, .045)
    parts.append(part("BOW SHELF", "hull", *H.arrays(H.prism([(x, y) for x, y in inner] + [(x, -y) for x, y in inner[-2::-1]], z - .25, top - .035)), 30))
    x0 = tip - .42
    for s_ in (1, -1):                                                                      # hoops to hold on to, a gate between them
        parts += K.rail([(x0 - .28, s_ * half * .62, top), (x0 - 1.25, s_ * half * .90, top)], 1.08, (.36, .68), .95)
    parts.append(box("STEP OVER", "signal", (.34, half * 1.05, .012), (x0 - .12, 0, top + .004), .003))
    b.nose = top


def brackets(x0, zp, long, ys):
    """Plates under the platform at her stern that carry it."""
    return [part("PLATFORM BRACKET", "hull", *H.arrays(H.side_prism([(x0 + .03, zp - .02), (x0 - long, zp - .02), (x0 - long, zp - .09), (x0 + .03, zp - .40)], y - .012, y + .012)), 25) for y in ys]


def small_deck(b, v, parts, moves):
    """Rails, mooring gear, hatches, what lies about."""
    X, two = (lambda q: b.stern + q * b.length), F.both
    on = lambda x, d=0.0: (x, b.rim(x) - d, b.deck(x))                                       # noqa: E731
    h0, h1 = v.house_from, v.house_to
    z = b.deck(b.stern + .5)
    x0 = b.stern
    # the guard rail aft: along the side and round the corner, open in the middle of the stern
    end = max(x0 + 1.6, min(h0 - .35, X(.42)))
    y0 = b.rim(x0 + .5) - .12
    parts += two(K.rail([(end, on(end, .12)[1], b.deck(end)), (x0 + .34, y0, z), (x0 + .16, y0 - .22, z), (x0 + .16, .78, z)], .98, step=1.05))
    if v.bow != "landing":                                                                 # the bow: a hoop either side, room to step off between them
        for s in (1, -1):
            a, c = X(.958), X(.905)
            parts += K.rail([(a, s * max(.12, b.rim(a) - .10), b.deck(a)), (c, s * (b.rim(c) - .13), b.deck(c))], 1.02, (.36, .68), .9)
        parts.append(box("BOW PLATE", "black", (.30, .22, .05), (b.bow - .20, 0, b.deck(b.bow - .1) + .02), .02))
    # the step at the stern: a grating platform over the jets
    w = b.beam * .60
    zp = max(.34, .36 * z)
    parts += K.grating([(x0 - .92, -w / 2), (x0 - .02, -w / 2), (x0 - .02, w / 2), (x0 - .92, w / 2)], zp, .045)
    parts += [tube("PLATFORM FRAME", "railing", F._soft([(x0 - .01, -w / 2, zp + .01), (x0 - .93, -w / 2, zp + .01), (x0 - .93, w / 2, zp + .01), (x0 - .01, w / 2, zp + .01)], .16), .030, by(9, 6, 4))]
    parts += brackets(x0, zp, .86, (w * .40, -w * .40))
    if not light():
        parts += [tube("LADDER", "steel", [(x0 - .95, y, zp), (x0 - 1.0, y, zp - 1.30)], .018, 7) for y in (-.19, .19)] + [box("LADDER", "steel", (.07, .38, .025), (x0 - .98, 0, zp - q), .006) for q in (.20, .46, .72, .98, 1.24)]
    steps = 2
    parts += [box("STERN STEP", "hull", (.24, .56, .05), (x0 - .10, 0, zp + (z - zp) * (k + 1) / (steps + 1)), .01) for k in range(steps)]
    # mooring
    for q in (.045, .905 if v.bow != "landing" else .80):
        x = X(q)
        parts += two(K.bitts((x, b.rim(x) - .36, b.deck(x)), math.degrees(math.atan2(b.rim(x + .3) - b.rim(x - .3), .6)), .72))
    parts += two(K.fairlead((X(.13), b.rim(X(.13)) - .07, b.deck(X(.13))), 0, .8)) + two(F.cleat(on(X(.52), .10), 0, "black"))
    # hatches
    free = h0 - x0
    if free > 2.2:
        parts += K.manhole((x0 + min(1.0, free * .3), 0, z + b.look.camber * .8), .27, "deck")
    if free > 6.5:
        parts += K.hatch((x0 + free * .30, 0, z + b.look.camber * .8), 1.15, 1.30, .14, 0, "deck")
    if free > 3.8:                                                                           # air for the engines: two casings with louvres, a buoy on each
        for s in (1, -1):
            x, y = x0 + free * .60, s * min(.27 * b.beam, b.rim(x0 + free * .6) - .85)
            parts += casing((x, y, z), s)
    for q in (.875,):
        if X(q) > h1 + .4:
            parts += K.manhole((X(q), 0, b.deck(X(q)) + .03), .28, "deck")
    if light():
        return
    # the anchor and its line on the foredeck
    x = X(.925)
    if v.bow != "landing":
        parts += F.anchor((x, 0, b.deck(x) + .06), 180, .95)
    parts += K.coil((x0 + .62, -b.rim(X(.10)) + .98, z + .01), .22, 5, .026, "rope", 4)
    parts += two(F.vent((x0 + .45, b.rim(x0 + .6) - .30, z), .42, .045, 90, "hull"))
    y1 = min((.78 + y0 - .22) / 2, 1.30)                                                       # a buoy in each half of the stern rail, held by its two lower rows
    parts += two([box("LIFEBUOY CLIP", "railing", (.05, .07, .05), (x0 + .13, y1, z + h), .01) for h in (.36, .68)]) + K.buoy((x0 + .12, y1, z + .55), (-1, 0, 0), .25) + K.buoy((x0 + .12, -y1, z + .55), (-1, 0, 0), .25)
    if free > 3.8:                                                                              # life rafts along the side, aft of the casings
        q = x0 + free * .60 - .55 - .78
        clear = [s for s in (1, -1) if not any(a < q + .75 and c > q - .75 and lo < s * b.rim(q) + (0 if s > 0 else 1.05) and hi > s * b.rim(q) - (1.05 if s > 0 else 0) for a, c, lo, hi, *_z in v.busy)]
        for s in clear[:2 if v.bow == "landing" else 1]:                                        # (not where a crane or a sonar stands)
            parts += K.raft((q, s * (b.rim(q) - .58), z), 0, 1.20, .29, "steel", .14)


def casing(at, s, l=.95, w=.66, h=1.12):
    """An air casing on deck: a box with a slanting top, louvres to the middle and aft, a life buoy on its outside."""
    x, y, z = at
    S_ = [(-l / 2, 0), (l / 2, 0), (l / 2, h * .86), (l / 2 - .16, h), (-l / 2, h)]
    out = [part("CASING", "house", *H.arrays(H.side_prism(S_, -w / 2, w / 2)), 25), box("CASING FOOT", "house", (l + .08, w + .08, .03), (0, 0, .015), .005)]
    if not light():
        out += K.louvre(K.face((-l / 2, w / 2, 0), (0, -1, 0), (0, 0, 1), w, h), .10, .34, w - .20, .58)
        out += K.louvre(K.face((l / 2, -s * w / 2, 0), (-1, 0, 0), (0, 0, 1), l, h) if s < 0 else K.face((-l / 2, -w / 2, 0), (1, 0, 0), (0, 0, 1), l, h), .14, .34, l - .34, .58)
        out += K.buoy((0, s * w / 2, .60), (0, s, 0), .27)
    return [q.moved(t=at) for q in out]


def small_under(b, parts):
    if light():
        return
    for s in (1, -1):                                                                       # a fin under each side, anodes, trim flaps
        y = .62 * b.beam / 2
        x0, x1 = b.stern + .06 * b.length, b.stern + .16 * b.length
        z0, z1 = b.under(x0, y), b.under(x1, y)
        parts.append(part("FIN", "hull", *H.arrays(H.side_prism([(x0 + .25, z0 + .1), (x1, z1 + .1), (x0 + .75, -b.draught * .98), (x0 + .15, -b.draught * .98)], s * y - .022, s * y + .022)), 25))
        parts += [box("ANODE", "anode", (.30, .09, .04), (b.stern + q, s * .30, b.under(b.stern + q, .30) - .015), .01) for q in (.7, 1.3)]
        parts.append(box("TRIM FLAP", "steel", (.34, .55, .018), (b.stern - .16, s * .74 * b.beam / 2, b.under(b.stern, .74 * b.beam / 2) - .02), .006))


def paint(b, v, parts, tree, h=.30):
    """Her name, port and draught figures."""
    if light():
        return
    x = b.stern + (.82 if v.fender == "collar" else {"slanted": .50, "landing": .36}.get(v.bow, .74)) * b.length
    zs = b.at(x)[1]
    lo, hi = float(zs[3]), min(float(zs[2]), float(zs[1]) - (.80 if v.fender == "collar" else .28))          # on one plate: between the knuckle and the line over it
    z, h = (lo + hi) / 2, min(h, .70 * (hi - lo))
    for s in (1, -1):
        rise = (float(b.at(x + .6)[1][3]) - float(b.at(x - .6)[1][3])) / 1.2 if v.fender == "collar" else 0.0      # (under the collar it runs along with her side, or its end goes behind it)
        parts += K.letters(v.name, h, lambda a, c, s=s, rise=rise: F.on_side(tree, x, z - s * a * rise, s)(a, c), "mark", "NAME", bold=.22, off=.012, cell=by(.06, .10, .3))          # (her side is hollow here and there: .004 let it look through the letters)
        parts += F.draught_marks(tree, b.stern + .93 * b.length, -.9 * b.draught, .5, s)
    zs, q = b.deck(b.stern) - .47, .19 if v.fender == "strip" else .165
    parts += K.letters(v.name, .13, F.on_stern(tree, -q * b.beam, zs), "mark", "NAME", bold=.20) + K.letters(v.port, .10, F.on_stern(tree, q * b.beam, zs), "mark", "NAME", bold=.20)


def stripes(b, parts, tree, f=.565, k=1.0):
    """A broad and a narrow slanting stripe on her side, in her second colour."""
    x = b.stern + f * b.length
    hi, lo = b.deck(x) - .30, .16
    for s in (1, -1):
        for a0, a1 in ((0, 1.05 * k), (1.30 * k, 1.55 * k)):
            P = [(a0, lo), (a1, lo), (a1 - .55 * (hi - lo), hi), (a0 - .55 * (hi - lo), hi)]                     # (metres aft of x; both lean forward)
            parts += K.patch(lambda t, z, s=s: F.on_side(tree, x, 0, s)(s * t, z), P, "funnel", .014, cell=by(.07, .11, .3))


def people(b, v, parts, places):
    if v.people == "none":
        return
    for x, y, turn, pose, high, look in places:
        p = (x, y, b.deck(x) + .02)
        if x > b.X(b.look.L * .6) and getattr(b, "nose", None):                                 # on the grating of the bow to step over from
            p = (b.bow - .55, y, b.nose + .015)
        if not any(q[0] - .35 < x < q[1] + .35 and q[2] - .35 < y < q[3] + .35 and q[4] < p[2] + 1.8 and q[5] > p[2] + .1 for q in v.busy) and abs(y) < b.edge(x) - .1:
            parts += K.person(p, turn, pose, "OFFSHORE", high, look)


def tree_of(b, M):
    V, T = H.arrays(M)
    return V, T, F.tree_of(V, T)


def finish(b, v, parts, moves, M):
    V, T = H.arrays(M)
    return Model(K.dressed(K.seen(parts)), (V, T), [], moves)


def _small(v):
    b = form(v)
    with kit.at_level("close" if v.close else "near" if v.near else "light"):
        M = b.solid((60, 110 if v.close else 40 if v.near else 20))
    parts, moves = [], {}
    _V, _T, tree = tree_of(b, M)
    parts += S.hull_parts(M, b.deck(b.stern + .5) - .1, 24)
    if v.fender == "collar":
        collar(b, parts)
    else:
        P = port_side(b, -.125, f1=.9985 if v.bow != "landing" else .87, wrap=.35)
        parts += F.both(K.strip(P, .18, .22))
        if v.bow == "slanted":
            slanted(b, parts, .70, .90, 3)
        if v.bow != "landing" and not light():
            parts.append(tube("STEM RUBBER", "fender", [(b.bow - .02, 0, b.deck(b.bow) - .02), (b.bow - .035, 0, b.deck(b.bow) - .5), (b.bow - .075, 0, .58 * b.deck(b.bow)), (b.bow - .16, 0, .54 * b.deck(b.bow))], [.085, .085, .08, .04], by(12, 8, 5)))
    # a spray rail along the chine
    k = len(b.lines) - 3
    x = b.stern + b.length * np.linspace(.01, .965, by(36, 20, 8))
    C = E([(q, *[float(u) for u in (b.at(q)[0][k], b.at(q)[1][k])]) for q in x])
    parts += F.both([F.outward(kit.bar("SPRAY RAIL", "hull", C, [(-.02, -.02), (.065, -.015), (.065, .0), (-.02, .05)], outward_of(C), angle=30))])
    if v.bow == "landing":
        landing(b, parts)
    small_deck(b, v, parts, moves)
    small_under(b, parts)
    paint(b, v, parts, tree)
    if v.fender == "collar" and not light():                                                     # a net to climb by, rolled up along the rail
        q0, y = b.stern + 1.05, .16
        q1 = q0 + 1.7
        N = [(q, -(b.rim(q) - y - .10), b.deck(q) + .84) for q in np.linspace(q0, q1, 5)]
        parts.append(tube("SCRAMBLE NET", "orange", N, .10, by(14, 9, 5)))
        parts += [tube("SCRAMBLE NET STRAP", "black", [(N[k][0] + .106 * 0, N[k][1] + .104 * math.cos(t), N[k][2] + .104 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, by(16, 10, 6), endpoint=False)], .012, by(5, 4, 3), closed=True) for k in range(1, 4)]
    if v.stripe == "yes" and not light():
        stripes(b, parts, tree)
    people(b, v, parts, ((b.stern + 1.5, .55, 150, "STANDING", 1.78, 1), (b.stern + .885 * b.length, .35, 20, "STANDING", 1.82, 2), (b.stern + 2.6, -.9, 60, "POINTING", 1.72, 0)) if v.people == "work" else ((b.stern + 1.5, .55, 150, "STANDING", 1.78, 1),))
    return finish(b, v, parts, moves, M)


def _small_far(v):
    b = form(v)
    x = b.stern + b.length * np.linspace(0, .985, 5)
    P = E([(q, b.side(q, b.deck(q) - .1), b.deck(q) - .1) for q in x])
    w = .42 if v.fender == "collar" else .13
    return F.both([box("FENDER", "rubber", (float(np.linalg.norm(q - p)), w, w * 1.5), (0, 0, 0), 0).moved(turn_(q - p), (p + q) / 2) for p, q in zip(P[:-1], P[1:])])


def turn_(d):
    u = d / np.linalg.norm(d)
    s = np.cross([0, 0, 1.], u)
    s /= np.linalg.norm(s)
    return np.stack([u, s, np.cross(u, s)], 1)


def _pick(i, label, options, group="Hull"):
    return Field(i, label, tuple(Option(*q) for q in options), True, group)


PEOPLE = _pick("people", "People on deck", (("work", "At their work"), ("one", "One, aft", .5), ("none", "Nobody", .5)))


def _small_extent(v):
    b = form(v)
    out = .52 if v.fender == "collar" else .16
    return b.stern - 1.0, b.bow + (.60 if v.bow == "landing" else .12), b.beam / 2 + out, float(b.at(b.bow - 1)[1][1]) + 1.2, b.draught


ASKS = ("length", "beam", "depth", "draught", "name", "port", "busy", "house_from", "house_to")
MODULES = (
    Hull("fast_upright_bow", "Fast hull with an upright bow", _small, form=lambda v: Fast(SMALL, v.length, v.beam, v.depth, v.draught, sheer=.030 * v.length if v.fender == "collar" else 0.0), ships=(13, 29), weight=0, asks=ASKS, size=lambda v: (v.length, v.beam, v.depth), extent=_small_extent, distant=_small_far,
         limits=(80000, 34000, 3300), fields=(_pick("fender", "Fender", (("strip", "Rubber along the deck's edge"), ("collar", "Thick foam collar"))),
                                              _pick("bow", "Bow", (("plain", "Plain"), ("slanted", "Slanting rubbers on the bow"), ("landing", "Foam bow to step over from"))),
                                              _pick("stripe", "Slanting stripes on her side", (("no", "No"), ("yes", "Yes", .15))), PEOPLE)),
)
