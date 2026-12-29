"""The hull of a sea-going cargo ship (task 0890d): a high bow with a closed rail and its anchors in swellings of plate, long flat sides with their marks, a square stern with openings for her ropes.
Containers, bulk, oil, gas and general cargo ships all have it; what differs is chosen: full or slender, the paint line, a name as large as her side."""
import math

import manifold3d as m3
import numpy as np

from .. import fit as F, plain as PL, ship_kit as K, steel_house as S
from ..hull import arrays
from ..model import Model
from ..mooring import Lead
from ..ship_form import One, painted
from ..ship_frame import Field, Hull, Number, Option, form
from . import heavy_hull as H
from .car_hull import _big
from .hulls import ONE, _bitts, _free, _numbers, _strip, _tunnels

E = np.array
G = "Hull"


class Cargo(One):
    """``One`` with a bulb that lies just under the water when she is loaded."""

    def _bulb(self):
        xw = float(self.front(self.draught))
        top = min(.92 * self.draught, .80 * self.depth)
        return xw - .006 * self.length, .54 * top, max(self.bow - xw - .1, .2) + .010 * self.length, .44 * top, min(.085 * self.n.beam, .34 * top)


    def _ends(self, h):
        """A full ship (oil, ore) narrows towards her stern on deck too; a container ship keeps her breadth for the boxes."""
        xa, yr, lr, *rest = super()._ends(h)
        g = float(np.clip((self.n.full - .70) / .10, 0, 1) * np.clip((self.length - 80) / 90, 0, 1))      # (a small one needs the breadth for her house)
        up = np.clip((np.asarray(h, float) - self.draught) / max(self.high - self.draught, 1e-6), 0, 1)
        return (xa, np.where(yr > .1, yr * (1 - .27 * g), yr), lr * (1 + .55 * g * up), *rest)


def growth(v) -> float:
    """How large what grows with a ship is: 1 at 217 m."""
    return float(np.clip((v.length / 217) ** .5, .58, 1.30))


def _stern_places(f, k) -> list:
    """Port side: [(x, y, z of the deck, along towards the bow, out)] where a ring stands on the edge of the after deck: two at the square stern, two on her quarter."""
    m = f.areas()[0]
    x, b = f.stern + .02, f.edge(f.stern + .3)
    out = [(x + .28, q * b, m.z, E([0, -1.0, 0]), E([-1.0, 0, 0])) for q in (.42, .74)]
    for q in (.018, .036):
        x = f.stern + max(q * f.length, 3.6 * k * (1 if q < .03 else 2))
        d = E([1.0, (f.edge(x + .4) - f.edge(x - .4)) / .8, 0])
        d /= np.linalg.norm(d)
        out.append((x, f.edge(x) - .28, m.z, d, E([-d[1], d[0], 0])))
    return out


def _begin(a) -> float:
    """Where the closed rail round the bow begins, as a share of the raised deck: a short one is closed nearly all along, or its openings would run into each other."""
    return float(np.clip(1 - 12.5 / a.length, .04, .40))


def _bow_holes(f, a, k) -> list:
    """``heavy_hull._openings`` with a hand of plate between any two of them."""
    out = H._openings(f, a, k, _begin(a), 3)
    gap = min(np.linalg.norm(q[0] - p[0]) for p, q in zip(out, out[1:]))
    c = min(1.0, (gap - .45) / 1.78)
    return [(o, d, n, w * c, h) for o, d, n, w, h in out]


def _ring(k) -> tuple:
    """A ring's clear breadth, clear height, and how high its middle is over the deck."""
    return .62 * min(k, 1.1), .46 * min(k, 1.1), .52 * min(k, 1.1)


def _own(k, o, d, n) -> tuple:
    """The pair of posts behind a ring: ((x, y), the way they stand)."""
    c = E(o[:2]) - n[:2] * 2.3 * min(k, 1.1) + d[:2] * .5 * k
    return c, d


def fairleads(v) -> list:
    f, k = form(v), growth(v)
    out = []
    for a in f.areas()[1:]:
        if a.id == "fore":
            out += [Lead(tuple(o + d * (.31 if wide > 2 else 0)), tuple(d), tuple(n), .36 if wide > 2 else wide, high) for o, d, n, wide, high in _bow_holes(f, a, k)]
    w, h, up = _ring(k)
    g = _post(k)
    for x, y, z, d, n in _stern_places(f, k):
        c, _d = _own(k, (x, y), d, n)
        out.append(Lead((x, y, z + up), tuple(d), tuple(n), w, h, tuple((c[0] + s * .22 * d[0] * g / .38, c[1] + s * .22 * d[1] * g / .38, z, g, .075 * g / .38) for s in (-1, 1))))
    return out


def _post(k) -> float:
    return round(float(np.clip(.8 * k, .5, .95)), 1)


def _rings(f, k, many) -> list:
    """The rings on the stern's edge, each on its foot, and the posts behind them."""
    w, h, up = _ring(k)
    parts, P = [], []
    out = E(H.rounded([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], .45 * h, 1 if PL.plain() else 5))
    for x, y, z, d, n in _stern_places(f, k):
        c, _d = _own(k, (x, y), d, n)
        for s in (1, -1):
            D, O = E([d[0], s * d[1], 0]), E([x, s * y, z + up])
            parts += [PL.tube("CHOCK", "band", O + out[:, :1] * D + out[:, 1:] * E([0, 0, 1.0]), .10 * min(k, 1.1), 5 if K.light() else 10, closed=True)]
            if not K.light():
                w2 = .5 * w + .10
                V, T = arrays(m3.Manifold.cube([2 * w2, .26, up - h / 2 - .02], True).translate([0, 0, z + (up - h / 2) / 2]))
                R = np.stack([D, np.cross([0, 0, 1.0], D), [0, 0, 1.0]], 1)
                parts.append(K.part("CHOCK FOOT", "band", V @ R.T + [x, s * y, 0], T, 25))
            P.append((c[0], s * c[1], z, math.atan2(s * d[1], d[0])))
    if not K.light():
        many.append(("bitts", {"high": _post(k)}, P))
    return parts


def _rails(f, v, x_shut):
    many = []

    def guard(P):
        return [q for run in _free(P, busy) for q in K.guard(run)]
    k = growth(v)
    rings = []
    for x, y, z, d, _n in _stern_places(f, k):                          # no rail where a ring stands
        for s in (1, -1):
            e = .5 * _ring(k)[0] + .35
            rings.append((x - abs(d[0]) * e - .4, x + abs(d[0]) * e + .4, s * y - abs(d[1]) * e - .4, s * y + abs(d[1]) * e + .4, z, z + 1.2))
    busy = tuple(v.busy) + tuple(rings)
    for x0, x1, s in v.rails:
        n = max(2, int((x1 - x0) / 10) + 2)
        many += guard([(x, s * (f.edge(x) - .22), f.deck(x)) for x in np.linspace(x0, x1, n)])
    m = f.areas()[0]
    y = f.edge(f.stern + .3) - .3
    many += guard([(f.stern + .25, -y, m.z), (f.stern + .25, y, m.z)])
    for a in f.areas()[1:]:
        hi = x_shut + .8 if a.id == "fore" else a.x1 - .1
        xs = np.linspace(a.x0 + .15, hi, max(4, int(a.length / 5)))
        for s in (1, -1):
            many += guard([(x, s * (f.edge(x) - .22), a.z) for x in xs])
        y = f.edge(a.x0 + .2) - .22
        many += guard([(a.x0 + .15, -y, a.z), (a.x0 + .15, y, a.z)])
    return many


def _fore_wall(f, a, k) -> tuple:
    """What stands on the wall at the raised bow's back end: doors into the store, stairs up, vents, a fire point."""
    z0, parts, many = f.areas()[0].z, [], []
    h = a.z - z0
    b = f.edge(a.x0 + .1)
    if h < 1.5 or K.light() or b < 4:
        return parts, many
    for s in (-1, 1):
        if h > 2.3:
            many += [("door", {}, [(a.x0 - .01, s * .34 * b, z0 + .1, math.pi)])]
        parts += F.louvre((a.x0 - .02, s * .16 * b, z0 + .55 * h), 1.1, min(1.0, .5 * h), 180, 6, "upper")
        parts += [PL.tube("DOWN PIPE", "upper", [(a.x0 - .08, s * .52 * b, a.z - .2), (a.x0 - .08, s * .52 * b, z0 + .15)], .06, 6)]
    parts += F.lifebuoy((a.x0, .06 * b, z0 + min(1.45, .6 * h)), (-1, 0, 0)) + S.cabinet((a.x0, -.05 * b, z0 + .5), (.8, .25, .9), 180)
    return parts, many


def _signs(f, v, whole, k, main, fore) -> list:
    out, tree, T, L = [], F.tree_of(*whole), f.draught, f.length
    top = fore.z if fore else main.z
    ring = m3.CrossSection.circle(.36, 36) - m3.CrossSection.circle(.30, 36)
    for s in (1, -1):
        h = min(1.5 * k, (.30 if top > 6 else .22) * top)
        z = top - 1.25 * h - .35
        w1 = H.word(v.name, h)[1]
        out += H._name(v.name, [(h * g, F.on_side(tree, f.bow - q * L, z - g * h * .5 + w, s)) for g in (1, .8, .62, .5) for w in (0, -.4) for q in (.115, .125, .135, .15, .165, .18, .20, .22) if q * L - g * w1 / 2 > .030 * L + 4.4 * k], H.word)
        x_f = lambda z: float(f.front(z + T)) - (.026 * L + .30 * max(0.0, z))                                              # noqa: E731
        out += H.metres(tree, x_f, -T + 1, max(1.2, v.boot + 1.0), s, .26 * k, T)
        for x in (-.02 * L, -.455 * L):
            out += H.metres(tree, lambda z, x=x: x, -T + (1 if x > -.4 * L else T - 1.2), max(1.2, v.boot + 1.0), s, .24 * k, T)
        lz = max(.15, v.boot - .25)                                    # the load line: as deep as she may lie
        out += H.decal(F.on_side(tree, .5, lz, s), ring + H._box2(-.62, -.03, .62, .03), name="LOAD LINE")
        out += H.decal(F.on_side(tree, 2.2, lz, s), m3.CrossSection.batch_boolean([H._box2(-.03, -.55, .03, .45), *[H._box2(0, z - .03, .32, z + .03) for z in (-.3, -.1, .1)], H._box2(-.32, .3, 0, .36)], m3.OpType.Add), name="LOAD LINE")
        zs = max(v.boot + 1.6 * k, .35 * main.z)
        if main.z < 6:                                                 # a small one: the marks stand under her name
            zs = max(min(zs, z - .42 * k - .35), v.boot + .45 * k)
        for q in (.080, .098)[:int(v.tunnels)]:
            out += H.decal(F.on_side(tree, float(f.front(T)) - q * L, zs, s), H.thruster_sign(.42 * k), name="SIGN")
        if v.bow == "bulb":
            sign = H.bulb_sign(.8 * k)
            out += H.decal(F.on_side(tree, float(f.front(T)) - .045 * L, zs, s), sign.mirror((1, 0)) if s > 0 else sign, name="SIGN")
        for x in (-.30 * L, .19 * L):                                  # where a tug may push
            if f.side(x, .5 * main.z) > f.beam / 2 - .3 and main.z > 3:
                z = max(v.boot + 1.2, .42 * main.z)
                out += H.decal(F.on_side(tree, x, z + .9, s), H._box2(-.05, -.7, .05, .7) + H._box2(-.45, .62, .45, .74), name="SIGN") + F.letters("TUG", .34, F.on_side(tree, x, z - .35, s), name="SIGN")
        if v.big != "none" and not K.light():                          # her owner's name, as high as her side allows
            room, z = .40 * L * max(.4, f.mid + .12), v.boot + .50 * (main.z - v.boot)
            for g in (.46, .38, .30, .24, .18):
                hh = g * (main.z - v.boot)
                word = "TRAVIX LINE" if v.big == "one" else "ORVIK BULK" if v.big == "two" else "MERROW GAS"
                if H.word(word, hh, .20)[1] < room and all(f.side(q * L, z - hh / 2) > f.beam / 2 - .06 for q in (-.5 * room / L, .5 * room / L)):
                    got = _big(word, hh, 0, s, f.beam / 2, z)
                    for p in got:
                        p.mat = "mark"
                    out += got
                    break
    for g, q in ((g, q) for g in (1.0, .8, .6, .45) for q in (.66 * main.z, .54 * main.z)):
        a, b = F.letters(v.name, .95 * k * g, F.on_stern(tree, 0, q + .2), name="NAME"), F.letters(v.port, .55 * k * g, F.on_stern(tree, 0, q - .85 * k * g), name="NAME")
        if a and b:
            return out + a + b
    h = main.z                                                         # a low stern: two lines as high as it allows
    return out + F.letters(v.name, .30 * h, F.on_stern(tree, 0, .50 * h), name="NAME") + F.letters(v.port, .20 * h, F.on_stern(tree, 0, .20 * h), name="NAME")


def _side_work(f, v, k, main) -> list:
    """Small things in her side: ends of the deck's drains, outlets of the engine room, the mark and the ledge where the pilot climbs."""
    out = []
    if K.light() or main.z < 1.5:
        return out
    for s in (1, -1):
        for x in np.arange(-.40 * f.length, .34 * f.length, 13.7):
            e = f.side(x, main.z - .9)
            if e > .9 * f.beam / 2:
                out += [PL.cyl("SCUPPER", "topside", (x, s * (e - .1), main.z - .9), (x, s * (e + .10), main.z - .93), .11, 12), PL.cyl("SCUPPER INSIDE", "dark", (x, s * (e + .09), main.z - .928), (x, s * (e + .104), main.z - .93), .085, 12)]
        for i, q in enumerate((-.385, -.37, -.352, -.33)):
            x, z = q * f.length, max(.6, v.boot + .7) + .5 * (i % 2)
            e = f.side(x, z)
            if z < main.z - .8:
                out += [PL.cyl("OUTLET", "topside", (x, s * (e - .2), z), (x, s * (e + .05), z), .26 - .04 * i, 16), PL.cyl("OUTLET INSIDE", "dark", (x, s * (e + .04), z), (x, s * (e + .056), z), .20 - .04 * i, 16)]
    return out


def _make(v):
    f = form(v)
    k = growth(v)
    M = f.solid((v.pick(76, 26, 12), v.pick(190, 60, 30)))
    M, parts = _tunnels(f, v, M)
    whole = arrays(M)
    many, x_shut = [], f.bow
    A = f.areas()
    main, fore = A[0], next((a for a in A if a.id == "fore"), None)
    for b in v.holes:
        M = M - m3.Manifold.cube([b[1] - b[0], b[3] - b[2], b[5] - b[4]]).translate([b[0], b[2], b[4]])
    if fore:
        ka = min(k, .27 * (fore.z - v.boot) / 2.1)
        z = v.boot + .60 * (fore.z - v.boot)
        M, got = H._anchors(f, v, M, ka, at=(float(f.front(z + f.draught)) - max(.030 * f.length, 4.2 * ka), z))
        parts += got
        got, more, x_shut = H._bulwark(f, fore, k, holes=_bow_holes(f, fore, k), begin=_begin(fore))
        parts += got
        many += more
        got, more = _fore_wall(f, fore, k)
        parts += got
        many += more
    # the paint: red-brown up to where she lies when she is full, her colour over it
    line = float(np.clip(v.boot, .12, main.z - .8))

    def keys(c, n, K_):
        K_[(np.abs(c[:, 2] - line) < 1e-4) & (np.abs(n[:, 2]) > .999)] = "cut"
        K_[(K_ == "deck") & (c[:, 2] < main.z - .6)] = "hull"
        K_[K_ == "house"] = "upper"
        if v.holes:                                                    # (what one sees of the hold's walls through its hatch)
            K_[(K_ == "hull") & (np.abs(c[:, 1]) < .96 * E([f.side(x, z) for x, z in c[:, ::2]]) - .3) & (c[:, 0] > f.stern + 4) & (c[:, 0] < .42 * f.length) & (c[:, 2] > -f.draught + .5)] = "gear"
    hi, lo = M.split_by_plane([0, 0, 1], line)
    for m, tone in ((lo, "belly"), (hi, "topside")):
        for p in painted(f, m, 28.0, keys):
            if p.mat != "cut":
                p.mat = tone if p.mat == "hull" else p.mat
                parts.append(p)
    many += _rails(f, v, x_shut)
    parts += _rings(f, k, many)
    _bitts(f, v, many)
    parts += _side_work(f, v, k, main)
    T = f.draught
    lamps = [F.nav(parts, "stern", "stern", (f.stern - .12, 0, main.z - .5), (-1, 0, 0), d=.22, h=.28)]
    if not K.light():
        x0, x1 = -.5 * max(.25, f.mid) * f.length, .5 * max(.25, f.mid) * f.length
        q = .72 * f.r
        pts = [(x, f.side(x, -T + q), -T + q) for x in np.linspace(x0, x1, 16)]
        w = .42 * k
        parts += F.both([K.part("BILGE KEEL", "belly", *_strip([(x, y - .05, z + .03) for x, y, z in pts], [(x, y + w * .72, z - w * .70) for x, y, z in pts]), 30)])
        parts += _signs(f, v, whole, k, main, fore)
    logo = [((.0, s * f.beam / 2, .55 * main.z), (0, s, 0), .12 * f.length, .4 * main.z) for s in (1, -1)]
    return PL.trimmed(Model(S._joined(parts), whole, lamps, {}, logo, (), K.gather(many)))


BOOT = Number("boot", "Red paint shows above the water", .1, 16, .05, "m", True, G)
BIG = Field("big", "Large name on her side", (Option("none", "None"), Option("one", "Travix Line"), Option("two", "Orvik Bulk"), Option("three", "Merrow Gas")), True, G)


def _boot(f) -> float:
    """Loaded: a hand of red. Empty she lies high and shows a broad band of it (a full ship floats at about .66 of her depth, a slender one at .58)."""
    full = f["depth"] * (.70 if f["beam"] < .62 * f["length"] ** .72 else .60)
    return round(float(np.clip(full - f["draught"], .4, .5 * f["depth"])), 2)


MODULE = Hull("cargo", "Cargo ship's hull", _make, normal=1.4, fine=1.2, weight=.0, fields=(*ONE.fields, BOOT, BIG), form=lambda v: Cargo(_numbers(v)), fairleads=fairleads, ships=(60, 420), size=lambda v: (v.length, v.beam, v.depth), auto={**ONE.auto, "boot": _boot, "tunnels": lambda f: 1})
