"""The hull of a work ship (task 0890e1): full, a flat open deck with a rail, a bow that is raised a few metres with a closed bulwark and a coloured band under its edge, a stripe aft.
Lines and water are ``ship_form.One``'s; plates, anchors, signs and skegs those of the heavy transport ship."""
import math

import manifold3d as m3
import numpy as np

from .. import fit as F, outfit as O, plain as PL, ship_kit as K, steel_house as S
from ..hull import arrays
from ..model import Model
from ..ship_form import One, painted
from ..ship_frame import Field, Hull, Option, form
from .heavy_hull import Heavy, _anchors, _bulwark, _gutter, _rails, _signs, _skegs, decal
from .hulls import ONE, _bitts, _free, _numbers, _strip, _tunnels, tunnel_places

E = np.array


def growth(v) -> float:
    """How large what grows with a ship is: 1 at 217 m, as on the heavy transport ship."""
    return float(np.clip((v.length / 217) ** .5, .55, 1.25))


def _chocks(f, v, k) -> list:
    """Along the low deck: openings in frames for the lines at the edge, beside each pair of bitts, tyres and a strong rubbing bar under it."""
    a, out = f.areas()[0], []
    if K.light():
        return out
    L = np.linspace(a.x0 + .6, a.x1 - .4, 8 if PL.plain() else 40)
    for z, r in ((a.z - .32, .16 * k + .06), (a.z - 1.15, .11 * k + .05)):
        P = [(x, f.side(x, z), z) for x in L]
        out += F.both([PL.tube("RUBBING BAR", "topside", P, r, 8)])
    for x in np.arange(a.x0 + 9, a.x1 - 6, 13.0):
        for s in (1, -1):
            e = f.edge(x)
            if f.side(x, a.z - .7) < .85 * f.edge((a.x0 + a.x1) / 2) or any(b[0] - 1.4 < x < b[1] + 1.4 and b[4] < a.z + 1 and (b[3] > e - 1.2 if s > 0 else b[2] < -e + 1.2) for b in v.busy):
                continue
            out += [PL.tube("CHOCK", "crane", [(x + p, s * (e - .30), a.z + .10 + q) for p, q in ((-.62, 0), (-.72, .28), (-.42, .58), (.42, .58), (.72, .28), (.62, 0))], .10, 9), PL.slab("CHOCK FOOT", "crane", x - .85, x + .85, *sorted((s * (e - .52), s * (e - .10))), a.z, a.z + .10, .02)]
            for g in (4.4, 5.0):                                       # ends of the deck's drains
                w = f.side(x + g, a.z - 1.9)
                out += [PL.cyl("SCUPPER", "topside", (x + g, s * (w - .1), a.z - 1.9), (x + g, s * (w + .10), a.z - 1.93), .11, 12), PL.cyl("SCUPPER INSIDE", "dark", (x + g, s * (w + .09), a.z - 1.928), (x + g, s * (w + .104), a.z - 1.93), .085, 12)]
    return out


def _stripe(f, tree, z0, z1, x0, x1, side, tone="band", slant=1.0):
    """A stripe of colour on her side, its fore end cut on the slant; laid in short pieces so it follows the plates."""
    out = []
    n = max(2, int((x1 - x0) / 1.2))
    X = np.linspace(x0, x1, n + 1)
    at = F.on_side(tree, 0, 0, side)
    for a, b in zip(X, X[1:]):
        q = [(a, z0), (b, z0), (b + (slant * (z1 - z0) if b == X[-1] else 0), z1), (a, z1)]
        # on_side counts s to the right as one looks at her: to port that is aft
        P = [(-side * x, z) for x, z in q]
        out += decal(at, m3.CrossSection([P if side < 0 else P[::-1]]), tone, "STRIPE", .012)
    return out


def _step(f, main, fore, k):
    """The step up to the raised bow: stairs at both sides, doors, a ladder."""
    h = fore.z - main.z
    parts, many = [], []
    if K.light() or not 1.0 < h < 6:
        return parts, many
    b = f.edge(fore.x0 - 1)
    for s in (1, -1):
        parts += S.stairs(fore.x0 - h * .8, s * (b - 1.3), main.z, h, 1, w=.9)
        if h > 2.5:
            many += [("door", {}, [(fore.x0 - .02, s * .34 * b, main.z + .02, math.pi), (fore.x0 - .02, s * .12 * b, main.z + .02, math.pi)])]
            parts += [PL.slab("DOOR LAMP", "white", fore.x0 - .15, fore.x0, s * q * b - .2, s * q * b + .2, main.z + 2.3, main.z + 2.42, 0) for q in (.12, .34)]
    parts.append(PL.slab("WALL EDGE", "band", fore.x0 - .10, fore.x0 + .1, -b + .05, b - .05, fore.z - .18, fore.z + .10, .02))
    return parts, many


def _make(v):
    f, k = form(v), growth(v)
    M = f.solid((v.pick(70, 26, 12), v.pick(170, 60, 30)))
    M, parts = _tunnels(f, v, M)
    if v.stern == "slope":
        M = _skegs(f, v, M)
    whole = arrays(M)
    many, x_shut = [], f.bow
    A = f.areas()
    main, fore = A[0], next((a for a in A if a.id == "fore"), None)
    for b in v.holes:
        M = M - m3.Manifold.cube([b[1] - b[0], b[3] - b[2], b[5] - b[4]]).translate([b[0], b[2], b[4]])
    M, got = _anchors(f, v, M, .62 * k) if fore and fore.z - main.z < 5 else _anchors(f, v, M, k)
    parts += got + _chocks(f, v, k)
    if fore:
        got, more, x_shut = _bulwark(f, fore, k)
        for p in got:
            p.mat = v.trim if p.name == "BULWARK" and v.trim != "none" else p.mat
        parts += got
        many += more
        got, more = _step(f, main, fore, k)
        parts += got
        many += more
    line = 1.0 if main.z > 2.2 else .45 * main.z                       # the paint for under water ends a little over the water
    cut = fore.z - 1.15 * k - .2 if fore else None

    def keys(c, n, K_):
        K_[((np.abs(c[:, 2] - line) < 1e-4) | (cut is not None and np.abs(c[:, 2] - (cut or 0)) < 1e-4)) & (np.abs(n[:, 2]) > .999)] = "cut"
        K_[(K_ == "deck") & (c[:, 2] < main.z - .6)] = "hull"          # (the bulb's back)
        K_[(K_ == "deck") & (c[:, 2] < main.z + .3)] = "laydeck"
        K_[K_ == "house"] = "upper"
    hi = None
    if cut is not None:
        hi, M = M.split_by_plane([0, 0, 1], cut)
    dry, wet = M.split_by_plane([0, 0, 1], line)
    for m, tone in ((wet, "belly"), (dry, "topside"), *(((hi, v.trim if v.trim != "none" else "topside"),) if hi is not None else ())):
        for p in painted(f, m, 28.0, keys):
            if p.mat != "cut":
                p.mat = tone if p.mat == "hull" else p.mat
                parts.append(p)
    many += _rails(f, v, x_shut)
    parts += _gutter(f, v)
    _bitts(f, v, many)
    T = f.draught
    lamps = [F.nav(parts, "stern", "stern", (f.stern + .02, 0, main.z + 1.55), (-1, 0, 0), d=.22, h=.28)]       # (over her name, on a pole at the rail)
    parts.append(PL.tube("LAMP POLE", "upper", [(f.stern + .16, 0, main.z), (f.stern + .16, 0, main.z + 1.6)], .05, 6))
    y = f.edge(f.stern + .3) - .3
    many += [q for run in _free([(f.stern + .25, -y, main.z), (f.stern + .25, y, main.z)], v.busy) for q in K.guard(run)]
    if not K.light():
        q = .72 * f.r
        pts = [(x, f.side(x, -T + q), -T + q) for x in np.linspace(-.32 * f.length, .24 * f.length, 16)]
        w = .42 * k
        parts += F.both([K.part("BILGE KEEL", "shell", *_strip([(x, y - .05, z + .03) for x, y, z in pts], [(x, y + w * .72, z - w * .70) for x, y, z in pts]), 30)])
        r, zt, mouths = tunnel_places(f, v)
        q = .62 * k if fore and fore.z - main.z < 5 else k
        ax, az = f.bow - 14.0 * q, (fore.z if fore else main.z) - 6.6 * q
        shut = lambda x, z: any(math.hypot(x - m, z - zt) < r + .9 for m in mouths) or fore is not None and abs(x - ax) < 3.4 * q and z > az - 2.6 * q   # noqa: E731
        got = _signs(f, v, whole, k, main, fore, cut if fore else None, shut)
        parts += got
        if v.trim != "none":
            tree = F.tree_of(*whole)
            h = min(1.0, .16 * main.z + .2)
            for s in (1, -1):
                x1 = f.stern + .20 * f.length
                parts += _stripe(f, tree, main.z - .75 - h, main.z - .75, f.stern + .035 * f.length, x1, s, v.trim) + _stripe(f, tree, main.z - .75 - h, main.z - .75, x1 + .022 * f.length, x1 + .030 * f.length, s, v.trim) + _stripe(f, tree, main.z - .75 - h, main.z - .75, x1 + .038 * f.length, x1 + .043 * f.length, s, v.trim)
    z = .52 * main.z + .3
    logo = [((-.12 * f.length, s * f.side(-.12 * f.length, z), z), (0, s, 0), .17 * f.length, .50 * main.z) for s in (1, -1)]
    return O.lean(Model(parts, whole, lamps, {}, logo, (), K.gather(many)))


def _form(v):
    return (Heavy if v.bow == "bulb" else One)(_numbers(v))


MODULE = Hull("work", "Work ship's hull", _make, normal=1.3, weight=.0, form=_form, ships=(50, 260), size=lambda v: (v.length, v.beam, v.depth),
              fields=(*ONE.fields, Field("trim", "Band along the bow and stripe aft", (Option("crane", "In the cranes' colour"), Option("band", "In her second colour", .7), Option("none", "None", .5)), True, "Hull")), auto={**ONE.auto, "full": lambda f: .80, "middle": lambda f: .6})
