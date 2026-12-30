"""The hull of a ship that carries sand (task 0890e2): full, with a bulb, a raised bow, a wale along each side, the opening for its hopper right through its deck and bottom. It is drawn for the
water it lies in when it is full; empty it rises and shows its red paint (``ship_trim.Afloat``)."""
import math
from types import SimpleNamespace

import manifold3d as m3
import numpy as np

from .. import fit as F, plain as PL, ship_kit as K
from ...vehicles.kit import rounded
from ..hull import arrays
from ..mooring import Lead
from ..model import Model
from ..ship_form import painted
from ..ship_frame import Hull, form
from ..ship_trim import Afloat
from . import heavy_hull as H
from .hulls import ONE, _bitts, _numbers, _strip, _tunnels

E = np.array
FULL = .775                                                             # her draught full of sand, as a share of her depth


def full(length) -> float:
    """A small one has less hopper for her size and never lies as deep."""
    return float(np.interp(length, (70, 100), (.66, FULL)))


def growth(v) -> float:
    return float(np.clip((v.length / 192) ** .5, .66, 1.12))


def paint_line(f, v) -> float:
    """How high over the water her paint for under water goes."""
    return max(f.up, 0.0) + .025 * v.depth


def _wales(f, v, k) -> list:
    """Heavy half-round bars along each side: what rubs on quays and barges. None across an opening in the side."""
    a, out = f.areas()[0], []
    holes = [b for b in v.holes]
    r = .17 * k
    for dz, x0, x1 in ((.42 * k, a.x0 + .2, a.x1 + 4), (2.9 * k, a.x0 + .10 * f.length, a.x1 - .03 * f.length)):
        z = a.z - dz
        for s in (1, -1):
            runs = [(x0, x1)]
            for b in holes:
                if b[4] < z < b[5] and max(b[3] * s, b[2] * s) > .45 * f.beam:
                    runs = [q for p, e in runs for q in ((p, min(e, b[0] - .1)), (max(p, b[1] + .1), e)) if q[1] - q[0] > 2]
            for p, e in runs:
                n = max(2, int((e - p) / (30 if K.light() else 9)))
                out.append(PL.tube("WALE", "topside" if dz > 1 else "band", [(x, s * (f.side(x, z) + .02), z) for x in np.linspace(p, e, n)], r, 5 if K.light() else 8))
    return out


CHOCK = (.80, .46)                                                      # the opening of a chock on the edge of her deck: breadth, height


def _inside(v) -> float:
    """From the chock to its bollards: less on a small ship, where the way past the house is narrow."""
    return 1.23 if v.beam > 21 else .85


def _chocks(f, v, k) -> list:
    """Where the ropes at her stern leave her: x of a cast chock on the edge of the main deck, each with its own pair of bollards inside it. Only where nothing else stands."""
    a, out = f.areas()[0], []
    x = a.x0 + 2.2
    while x < a.x0 + (.17 if v.beam > 21 else .36) * f.length and len(out) < 4:
        y = f.edge(x)
        if any(b[0] - 1.2 < x < b[1] + 1.2 and b[4] < a.z + 1 and b[5] > a.z + .05 and (b[3] > y - _inside(v) - .48 or b[2] < _inside(v) + .48 - y) for b in v.busy):
            x += .5
            continue
        out.append(x)
        x += max(3.4, .034 * f.length)
    return out


def fairleads(v) -> list:
    """``mooring.Lead``s, port side: the openings of the rail round her bow, the chocks at her stern."""
    f, k = form(v), growth(v)
    A = f.areas()
    out = [Lead(tuple(o + d * (.31 if wide > 2 else 0)), tuple(d), tuple(n), .36 if wide > 2 else wide, high) for a in A if a.id == "fore" for o, d, n, wide, high in H._openings(f, a, k)]
    return out + [Lead((x, f.edge(x) - .22, A[0].z + .52), (1.0, 0, 0), (0, 1.0, 0), *CHOCK, tuple((x + g, f.edge(x) - .22 - _inside(v), A[0].z, .66, .15) for g in (-.42, .42))) for x in _chocks(f, v, k)]


def _chock_parts(f, v, k) -> list:
    if K.light():
        return []
    z, w, h, out = f.areas()[0].z, CHOCK[0] / 2, CHOCK[1], []
    for x in _chocks(f, v, k):
        y = f.edge(x) - .22
        body = H._box2(-w - .22, 0, w + .22, .98)
        hole = m3.CrossSection([[tuple(q) for q in rounded([(-w, .52 - h / 2), (w, .52 - h / 2), (w, .52 + h / 2), (-w, .52 + h / 2)], .48 * h, 2 if PL.plain() else 6)]])
        V, T = arrays((body - hole).extrude(.30).rotate([90, 0, 0]).translate([x, y + .15, z]))
        out += F.both([K.part("DECK CHOCK", "topside", V, T, 40), *[PL.cyl("BOLLARD", "black", (x + g, y - _inside(v), z), (x + g, y - _inside(v), z + .66), .15, 16) for g in (-.42, .42)],
                       *[PL.cyl("BOLLARD", "black", (x + g, y - _inside(v), z + .62), (x + g, y - _inside(v), z + .70), .19, 16) for g in (-.42, .42)], PL.slab("BOLLARD FOOT", "black", x - .72, x + .72, y - _inside(v) - .25, y - _inside(v) + .25, z, z + .05, 0)])
    return out


def _aft_wall(f, v) -> float:
    """How far along her stern a closed bulwark stands instead of a rail (x of its end)."""
    a = f.areas()[0]
    x1 = a.x0 + .20 * f.length
    edge = [b[0] for b in v.busy if b[4] < a.z + 1 and b[5] > a.z + .05 and max(abs(b[2]), abs(b[3])) > f.edge(min(b[0] + .1, a.x1)) - .5]
    return min([x1, *[x - .5 for x in edge]])


def _aft_bulwark(f, v, k) -> list:
    """Plate with a flat bar on it and stays inside, open at every chock."""
    a, out = f.areas()[0], []
    x0, x1, h = a.x0 + .55, _aft_wall(f, v), 1.10
    if K.light() or x1 - x0 < 4:
        return out
    cuts = [x0, *[q for x in _chocks(f, v, k) if x + .62 < x1 for q in (x - .62, x + .62)], x1]
    for p, e in zip(cuts[::2], cuts[1::2]):
        if e - p < .6:
            continue
        xs = np.linspace(p, e, max(2, int((e - p) / 3) + 1))
        for name, y0, y1, z0, z1 in (("AFT BULWARK", .16, .08, 0, h), ("AFT BULWARK CAP", .27, .02, h, h + .07)):
            P = E([(x, f.edge(x) - d, a.z + z) for x in xs for d, z in ((y0, z0), (y1, z0), (y1, z1), (y0, z1))])
            n = len(xs)
            T = [(0, 1, 2), (0, 2, 3), (4 * n - 4, 4 * n - 2, 4 * n - 3), (4 * n - 4, 4 * n - 1, 4 * n - 2)]
            T += [t for i in range(n - 1) for j in range(4) for t in ((4 * i + j, 4 * i + 4 + j, 4 * i + 4 + (j + 1) % 4), (4 * i + j, 4 * i + 4 + (j + 1) % 4, 4 * i + (j + 1) % 4))]
            out += F.both([F.outward(K.part(name, "topside", P, E(T), 30))])
        if not PL.plain():
            out += F.both([K.plate("BULWARK STAY", "topside", [(x - .02, f.edge(x) - .15), (x + .02, f.edge(x) - .15), (x + .02, f.edge(x) - .42), (x - .02, f.edge(x) - .42)], a.z, a.z + .8) for x in np.arange(p + .4, e - .2, 1.6)])
    return out


def _outlets(f, v, k) -> list:
    """Ends of pipes in her side, each with a lip and a streak-guard under it; small doors for hoses."""
    if K.light() or PL.plain():
        return []
    a, out = f.areas()[0], []
    line = paint_line(f, v)
    for x, z, r in ((-.40, .9, .22), (-.385, .9, .14), (-.37, 1.2, .28), (-.33, .8, .16), (-.30, .8, .16), (-.12, 1.0, .20), (.02, 1.0, .20), (.15, 1.0, .20), (.27, .9, .26), (.29, .9, .16)):
        for s in (1, -1):
            x_, z_ = x * f.length, line + z * k
            y = f.side(x_, z_)
            if z_ > a.z - 1.0 or any(b[0] - 2.2 < x_ < b[1] + 2.2 and max(b[3] * s, b[2] * s) > .45 * f.beam for b in v.holes):
                continue
            q = r * k
            out += [PL.cyl("OUTLET", "topside", (x_, s * (y - .3), z_), (x_, s * (y + .10), z_ - .02), q * 1.2, 20), PL.cyl("OUTLET INSIDE", "dark", (x_, s * (y + .05), z_), (x_, s * (y + .105), z_ - .02), q, 20)]
    return out


def _make(v):
    f, k = form(v), growth(v)
    M = f.solid((v.pick(76, 22, 12), v.pick(190, 50, 30)))
    M, parts = _tunnels(f, v, M)
    whole = arrays(M)
    many, x_shut = [], f.bow
    A = f.areas()
    main, fore = A[0], next((a for a in A if a.id == "fore"), None)
    for b in v.holes:
        M = M - m3.Manifold.cube([b[1] - b[0], b[3] - b[2], b[5] - b[4]]).translate([b[0], b[2], b[4]])
    if fore:
        ka = .82 * k
        M, got = H._anchors(f, v, M, ka, at=(f.bow - .064 * f.length, max(main.z - 1.15 * k, fore.z - 2.75 * k)))
        parts += got
        got, more, x_shut = H._bulwark(f, fore, k)
        for p in got:
            p.mat = "topside" if p.name == "BULWARK" else p.mat
        parts += got
        many += more
    line = paint_line(f, v)

    def keys(c, n, K_):
        K_[(np.abs(c[:, 2] - line) < 1e-4) & (np.abs(n[:, 2]) > .999)] = "cut"
        K_[(K_ == "deck") & (c[:, 2] < main.z - .6)] = "hull"
        K_[K_ == "deck"] = "laydeck"
        K_[K_ == "house"] = "upper"
    hi, lo = M.split_by_plane([0, 0, 1], line)
    for m, tone in ((lo, "belly"), (hi, "topside")):
        for p in painted(f, m, 28.0, keys):
            if p.mat != "cut":
                p.mat = tone if p.mat == "hull" else p.mat
                parts.append(p)
    open_ = [(x - 1.0, x + 1.0, s * (f.edge(x) - .25) - .3, s * (f.edge(x) - .25) + .3, main.z, main.z + 1.2) for x in _chocks(f, v, k) for s in (1, -1)]
    if not K.light() and _aft_wall(f, v) - main.x0 > 4.55:
        open_ += [(main.x0 + .5, _aft_wall(f, v), s * 1.5 if s > 0 else -99, 99 if s > 0 else -1.5, main.z, main.z + 1.2) for s in (1, -1)]
        parts += _aft_bulwark(f, v, k)
    many += H._rails(f, SimpleNamespace(rails=v.rails, busy=[*v.busy, *open_]), x_shut)
    parts += _chock_parts(f, v, k)
    parts += H._gutter(f, v)
    parts += _wales(f, v, k) + _outlets(f, v, k)
    _bitts(f, v, many)
    T = f.draught
    lamps = [F.nav(parts, "stern", "stern", (f.stern - .12, 0, main.z + .42), (-1, 0, 0), d=.22, h=.28)]      # (over her name, on a post of its own)
    parts.append(PL.rbox("LAMP POST", "topside", (.20, .34, .80), (f.stern + .12, 0, main.z + .38), .02, 1))
    if not K.light():
        pts = [(x, f.side(x, -T + .72 * f.r), -T + .72 * f.r) for x in np.linspace(-.30 * f.length, .22 * f.length, 16)]
        w = .42 * k
        parts += F.both([K.part("BILGE KEEL", "belly", *_strip([(x, y - .05, z + .03) for x, y, z in pts], [(x, y + w * .72, z - w * .70) for x, y, z in pts]), 30)])
        parts += _signs(f, v, whole, k, main, fore, line)
    x = -.02 * f.length
    y, z = f.edge(x), (line + main.z) / 2
    logo = [((x, s * y, z), (0, s, 0), .13 * f.length, .55 * (main.z - line)) for s in (1, -1)]
    return PL.trimmed(Model(parts, whole, lamps, {}, logo, (), K.gather(many)))


def _signs(f, v, whole, k, main, fore, line):
    out, tree, T = [], F.tree_of(*whole), f.draught
    top = (fore or main).z
    h = min(1.55 * k, .60 * (top - main.z)) if fore else 1.55 * k
    low = main.z + .45 * (top - main.z - h) if fore else top - 1.35 * h - .5
    for s in (1, -1):
        x0 = fore.x0 + .30 * fore.length if fore else .30 * f.length
        for p in H._name(v.name, [(h * g, F.on_side(tree, x0 + q * f.length, low + .5 * h * (1 - g), s)) for g in (1, .8, .6) for q in (0, .02, -.02)]):
            p.V = p.V + np.asarray(p.N) * (.012 if v.length < 100 else .003)                   # (her side is rounder here than under a letter's flat pieces)
            out.append(p)
        x_f = lambda z: float(f.front(z + T)) - (.024 * f.length + .10 * max(0.0, z))                 # noqa: E731
        out += H.metres(tree, x_f, -T + 1, main.z - 1.0, s, .26 * k, T)
        for x in (-.02 * f.length, -.44 * f.length):
            out += H.metres(tree, lambda z, x=x: x, -T + 1 if x > -.3 * f.length else -.3 * T, main.z - .7, s, .24 * k, T)
        z = max(.15, line - .1)
        out += H.decal(F.on_side(tree, 1.0, z, s), (m3.CrossSection.circle(.36, 36) - m3.CrossSection.circle(.30, 36)) + H._box2(-.62, -.03, .62, .03), name="LOAD LINE")
        # (a dredger has a second one, higher: she may lie deeper where she digs)
        out += H.decal(F.on_side(tree, 2.7, z, s), m3.CrossSection.batch_boolean([H._box2(-.03, -.55, .03, .95), *[H._box2(0, q - .03, .32, q + .03) for q in (-.3, -.1, .1, .75, .92)], H._box2(-.32, .3, 0, .36)], m3.OpType.Add), name="LOAD LINE")
        z = line + 1.5 * k
        for q in (.085, .108)[:int(v.tunnels)]:
            out += H.decal(F.on_side(tree, float(f.front(T)) - q * f.length, z, s), H.thruster_sign(.42 * k), name="SIGN")
        if v.bow == "bulb":
            sign = H.bulb_sign(.8 * k)
            out += H.decal(F.on_side(tree, float(f.front(T)) - .046 * f.length, z, s), sign.mirror((1, 0)) if s > 0 else sign, name="SIGN")
        for x in (-.36, -.18, .10):                                    # where a tug may push
            c = F.on_side(tree, x * f.length, main.z - 1.7 * k, s)
            out += H.decal(c, H._box2(-.07, -.42 * k, .07, .42 * k) + m3.CrossSection([[(-.30 * k, -.42 * k), (0, -.80 * k), (.30 * k, -.42 * k)]]), name="TUG MARK") + F.letters("TUG", .30 * k, F.on_side(tree, x * f.length, main.z - 1.15 * k, s), name="TUG MARK")
    for g in (1.0, .8, .6, .45):
        q = (main.z + line) / 2
        a, b = F.letters(v.name, .85 * k * g, F.on_stern(tree, 0, q + .25), name="NAME"), F.letters(v.port, .5 * k * g, F.on_stern(tree, 0, q - .80 * k * g), name="NAME")
        if a and b:
            out += a + b
            break
    return out


MODULE = Hull("dredger", "Dredger's hull", _make, fairleads=fairleads, normal=.97, weight=.0, gives=("sand_hull",), fields=ONE.fields, form=lambda v: Afloat(_numbers(v), max(full(v.length) * v.depth, v.draught)), ships=(60, 240), size=lambda v: (v.length, v.beam, v.depth),
              auto={**ONE.auto, "full": lambda f: .82, "middle": lambda f: .45})
