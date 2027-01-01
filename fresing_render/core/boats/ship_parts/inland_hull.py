"""The hull of a ship for rivers and canals (task 0890d): long, flat, full to her ends, her gangway a hand's breadth over the water; steel rubbing bars along her edge, an anchor in a pocket on each
bow, chocks for the ropes at both ends, the marks such a ship carries: no load line ring but a bar at three places, scales in decimetres, her number."""
import math
import zlib

import manifold3d as m3
import numpy as np

from .. import fit as F, plain as PL, ship_kit as K, steel_house as S
from ..hull import arrays
from ..model import Model
from ..mooring import Lead
from ..ship_form import One, painted
from ..ship_frame import Hull, form
from . import heavy_hull as H
from .hulls import ONE, _free, _numbers, _strip, _tunnels

E = np.array


def growth(v) -> float:
    return float(np.clip(v.beam / 11.4, .55, 1.35))


def _chocks(f) -> list:
    """[(x, y, z of the deck, along it towards the bow)] port side: rings on the deck's edge near the stern, the rope's bollard inboard."""
    m = f.areas()[0]
    out = []
    for q in (.028, .30, .70):
        x = m.x0 + q * f.length if q < .1 else m.x0 + q * m.length
        d = E([1.0, (f.edge(x + .4) - f.edge(x - .4)) / .8, 0])
        out.append((x, f.edge(x) - .16, f.deck(x), d / np.linalg.norm(d)))
    return out


def _holes(f, a, k) -> list:
    """The openings in the closed rail at the bow, port side: one at the shoulder, one each side of the stem: as ``heavy_hull._openings`` gives them."""
    xs = np.linspace(a.x0 + .3 * a.length, a.x1 - .02, 400)
    L = E([(x, f.edge(x)) for x in xs] + [(a.x1, 0.0)])
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(L, axis=0).T))]
    out = []
    for t in (s[-1] - 1.15 * k, s[-1] - .56 * f.beam / 2 - 1.6 * k, .36 * s[-1]):
        p, q = E([np.interp(t + g, s, L[:, 0]) for g in (-.25, .25)]), E([np.interp(t + g, s, L[:, 1]) for g in (-.25, .25)])
        d = E([p[1] - p[0], q[1] - q[0]])
        d /= np.linalg.norm(d)
        out.append((E([p.mean(), q.mean(), a.z + .42 * k + .06]), E([d[0], d[1], 0]), E([-d[1], d[0], 0]), .62 * k, .34 * k))
    return out


def _anchor_x(f, k, top) -> float:
    return float(f.front(f.draught + .45 * top)) - max(3.5 * k, .032 * f.length)


def _pocket(f, M, k, top, parts):
    """An anchor's place in each bow: a square recess in the plate with a round lip, the anchor home in it, its shank up the pipe."""
    x = _anchor_x(f, k, top)
    w, h = 1.36 * k, min(1.30 * k, .80 * top)
    z = top - .22 * k - h / 2
    y = f.side(x, z)
    if y < 1.2 * k or z - h / 2 < -.25:
        return M
    n = E([-(f.side(x + .5, z) - f.side(x - .5, z)), 1.0, -(f.side(x, z + .3) - f.side(x, z - .3)) / .6])
    n /= np.linalg.norm(n)
    up = E([0, 0, 1.0]) - n * n[2]
    up /= np.linalg.norm(up)
    R = np.stack([np.cross(up, n), n, up], 1)
    if np.linalg.det(R) < 0:
        R[:, 0] *= -1
    O = E([x, y, z])
    cut = m3.CrossSection([H.ccw(H.rounded(E([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]), .16 * k, 2 if K.light() else 5))])
    A = np.stack([R[:, 0], R[:, 2], -R[:, 1], O + R[:, 1] * 1.2], 1)
    if np.linalg.det(A[:, :3]) < 0:
        A = np.stack([-R[:, 0], R[:, 2], -R[:, 1], O + R[:, 1] * 1.2], 1)
    box = cut.extrude(1.2 + .42 * k).transform(A)
    M = M - box - box.mirror([0, 1, 0])
    c = cut.to_polygons()[0]
    rim = [E([a, .0, b]) for a, b in (c[::2] if PL.plain() else c)]
    got = [PL.tube("ANCHOR LIP", "black", rim, .055 * k, 5 if K.light() else 8, closed=True), PL.cyl("ANCHOR PIPE", "black", (0, -.41 * k, .30 * k), (0, -.36 * k, .30 * k), .21 * k, 8 if K.light() else 18)]
    a = [q.moved(t=(0, -.30 * k, .20 * k)) for q in H.anchor(.34 * k)]
    parts += F.both([q.moved(R, O) for q in got + a])
    return M


def fairleads(v) -> list:
    f, k = form(v), growth(v)
    out = []
    for a in f.areas()[1:]:
        if a.id == "fore":
            out += [Lead(tuple(o), tuple(d), tuple(n), wide, high) for o, d, n, wide, high in _holes(f, a, k)]
    x, y, z, d = _chocks(f)[0]
    n = E([-d[1], d[0], 0])
    c = E([x, y, z + .30])
    b = c - n * 1.15 + d * .5
    out.append(Lead(tuple(c), tuple(d), tuple(n), .40, .30, ((b[0], b[1], z, .55, .11),)))
    return out


def _edge(f, x0, x1, n, dy=0.0, dz=0.0) -> list:
    return [(float(x), f.edge(x) + dy, f.deck(x) + dz) for x in np.linspace(x0, x1, n)]


def _bars(f, k) -> list:
    """The steel bars that take the lock's walls: one along the deck's edge from end to end, a second below it at bow and stern."""
    out, n = [], 24 if K.light() else 60 if PL.plain() else 120
    m = f.areas()[0]
    top = f.areas()[-1]
    z = m.z - .10 * k
    r = .085 * k
    xs = np.r_[m.x0 + .012 * f.length * (1 - np.cos(np.linspace(0, math.pi / 2, 10))), np.linspace(m.x0 + .02 * f.length, .40 * f.length, n), f.bow - (f.bow - .40 * f.length) * (1 - np.sin(np.linspace(0, math.pi / 2, 26)))]
    xs = np.unique(np.round(xs, 3))

    def line(z0):
        lo, hi = float(f.back(z0 + f.draught)), float(f.front(z0 + f.draught))
        P = [(x, f.side(x, z0) + .02, z0) for x in xs if lo < x < hi]
        return [(lo, 0.0, z0), *[p for p in P if p[1] > .05], (hi, 0.0, z0)]
    out.append(PL.tube("RUBBING BAR", "black", line(z), r, 5 if K.light() else 8))
    if top.id == "fore" and not K.light():
        out.append(PL.tube("RUBBING BAR", "black", [p for p in line(top.z - .12) if p[0] > top.x0 + .1], r, 8))
    return F.both(out)


def _number(name) -> str:
    """Eight figures as every such ship carries them; the first three belong to no country."""
    q = zlib.crc32(name.encode()) % 100000
    return f"000{q:05d}"


def _signs(f, v, whole, k) -> list:
    out, T = [], f.draught
    tree = F.tree_of(*whole)
    m = f.areas()[0]
    free = m.z + T
    fore = f.areas()[-1]
    h0 = fore.z if fore.id == "fore" else m.z
    for s in (1, -1):
        b = _anchor_x(f, k, h0) - .76 * k                               # between the anchor's pocket and the end of the raised bow, clear of both
        a = fore.x0 if fore.id == "fore" else b - .08 * f.length
        fits = [h for h in np.array([.52, .46, .40, .34, .28, .22]) * k if H.word(v.name, h)[1] < b - a - .7 * k]
        out += H._name(v.name, [(h, F.on_side(tree, (a + b) / 2, z, s)) for h in fits for z in (h0 - .30 - h, .30)], H.word)
        out += H._name(_number(v.name), [(h, F.on_side(tree, x * f.length, .5 * (m.z - .20 * k) + .03 - h / 2, s)) for h in (.24 * k, .18 * k, .13 * k) for x in (-.36, -.34)], H.word)
        for x in (.36 * f.length, .02 * f.length, -.41 * f.length):          # a scale of decimetres; beside it the bar: no deeper than its foot
            z0, z1 = -T + max(.6, .2 * free), m.z - .20 * k
            b = [H._box2(-.05, z - .05, .05, z + .05) for z in np.arange(math.ceil((z0 + T) * 10) / 10 - T + .05, z1 - .05, .2)]
            if b:
                out += H.decal(lambda q, z, x=x, s=s: F.on_side(tree, x, 0, s)(q, z), m3.CrossSection.batch_boolean(b, m3.OpType.Add), name="DRAUGHT MARKS")
                for d in range(2, int((z1 + T) * 10), 2):
                    z = d / 10 - T
                    if z0 < z < z1 - .12 and (d % 10 == 0 or v.close):
                        out += F.letters(str(d), .10, F.on_side(tree, x - s * .28, z - .05, s), name="DRAUGHT MARKS")
            out += H.decal(F.on_side(tree, x + .9, .03, s), H._box2(-.15, 0, .15, .04), name="LOAD LINE")
        if int(v.tunnels):
            out += H.decal(F.on_side(tree, float(f.front(T)) - .055 * f.length, .35, s), H.thruster_sign(.20 * k), name="SIGN")
    h = min(.26 * k, m.z - .26 * k - .07)                                # her stern is upright only above the water: name and port in one line there
    if h > .09:
        z, w = m.z - .26 * k - h, [H.word(t, h)[1] for t in (v.name, v.port)]
        mid = (w[0] + w[1] + 1.6 * h) / 2
        for t, y in ((v.name, w[0] / 2 - mid), (v.port, mid - w[1] / 2)):
            out += H._name(t, [(h, lambda q, u, y=y: F.on_stern(tree, 0, z)(q + y, u))], H.word, .06, .024)
    return out


def _make(v):
    f, k = form(v), growth(v)
    M = f.solid((v.pick(60, 26, 12), v.pick(170, 70, 30)))
    whole = arrays(M)
    M, parts = _tunnels(f, v, M, float(f.front(.3 * f.draught)) - .045 * f.length)
    for b in v.holes:
        M = M - m3.Manifold.cube([b[1] - b[0], b[3] - b[2], b[5] - b[4]]).translate([b[0], b[2], b[4]])
    fore = f.areas()[-1] if f.areas()[-1].id == "fore" else None
    many, m = [], f.areas()[0]
    top = fore.z if fore else m.z
    M = _pocket(f, M, k, top, parts)
    lo, wet = M.split_by_plane([0, 0, 1], .06)
    for piece, tone in ((wet, "belly"), (lo, "topside")):
        for p in painted(f, piece, 28.0, lambda c, n, key: key.__setitem__((np.abs(c[:, 2] - .06) < 1e-4) & (np.abs(n[:, 2]) > .999), "cut")):
            if p.mat == "cut" or not len(p.T):
                continue
            p.mat = {"hull": tone, "house": "topside"}.get(p.mat, p.mat)
            parts.append(p)
    parts += _bars(f, k)
    if fore:
        got, ribs, _x = H._bulwark(f, fore, k, .95 * min(k, 1.05), _holes(f, fore, k), .30)
        parts += got
        many += ribs
        y = f.edge(fore.x0 + .1) - .12                                     # a rail from the bulwark back, and across the step but for the stair
        x0 = fore.x0 + .30 * fore.length
        for s in (1, -1):
            many += [q for r in _free([(x, s * (f.edge(x) - .12), f.deck(x)) for x in np.linspace(fore.x0 + .1, x0 + .4, 4)], v.busy) for q in K.guard(r)]
            many += [q for r in _free([(fore.x0 + .1, s * y, fore.z), (fore.x0 + .1, s * 1.1, fore.z)], v.busy) for q in K.guard(r)]
        if not K.light() and fore.z - m.z > .5:
            parts += K.stair((fore.x0 - .8, 0, m.z), (fore.x0 + .05, 0, fore.z), .8)
    # round the stern: a rail on the edge
    a = m.x0 + .32
    e = min(v.house_from - .3, m.x0 + .12 * f.length) if v.house_from else m.x0 + .08 * f.length
    run = [(x, f.edge(x) - .10, m.z) for x in m.x0 + (e - m.x0) * (np.linspace(0, 1, 12) ** 2) + .02 if f.edge(x) > .45]
    c0 = _chocks(f)[0]
    ring = [(x, -y, z) for x, y, z in run[::-1]] + [(x, y, z) for x, y, z in run]
    del a
    many += [g for r in _free(ring, (*v.busy, *((c0[0] - .5, c0[0] + .5, s * c0[1] - .6, s * c0[1] + .6, m.z, m.z + 1) for s in (1, -1)))) for g in K.guard(r)]
    if not K.light():
        for n, (x, y, z, d) in enumerate(_chocks(f)):
            w = E([-d[1], d[0], 0])
            c = E([x, y, z + .30])
            t = np.linspace(0, 2 * math.pi, 16 if not PL.plain() else 8, endpoint=False)
            got = []
            if not n:                                                      # a closed ring on its foot
                got += [PL.tube("CHOCK", "black", [c + d * .26 * math.cos(i) + E([0, 0, .21 * math.sin(i)]) for i in t], .05, 8, closed=True), PL.rbox("CHOCK FOOT", "black", (.55, .16, .12), tuple(c - [0, 0, .25]), .02, 1)]
                b = c - w * 1.15 + d * .5
                got += [PL.cyl("BOLLARD", "black", (b[0], b[1], z), (b[0], b[1], z + .55), .11, 16), PL.cyl("BOLLARD CAP", "black", (b[0], b[1], z + .55), (b[0], b[1], z + .60), .15, 16), PL.rbox("BOLLARD FOOT", "black", (.4, .4, .04), (b[0], b[1], z + .02), .01, 0)]
            else:                                                          # small posts on the edge of the gangway
                got += [PL.cyl("BOLLARD", "black", tuple(c + d * g - [0, 0, .30]), tuple(c + d * g + [0, 0, .08]), .075, 12) for g in (-.22, .22)] + [PL.cyl("BOLLARD PIN", "black", tuple(c + d * g - [0, 0, .06]), tuple(c + d * -g - [0, 0, .06]), .035, 8) for g in (-.34,)]
            parts += F.both(got)
        x0, x1, w = -.30 * f.length, .30 * f.length, min(.22, .02 * f.beam)
        pts = [(x, f.side(x, -f.draught + .7 * f.r), -f.draught + .7 * f.r) for x in np.linspace(x0, x1, 14)]
        parts += F.both([K.part("BILGE KEEL", "belly", *_strip([(x, y - .05, z + .02) for x, y, z in pts], [(x, y + w * .7, z - w * .7) for x, y, z in pts]), 30)])
        parts += _signs(f, v, whole, k)
    lamps = [F.nav(parts, "stern", "stern", (f.stern - .10, 0, m.z - .12), (-1, 0, 0), d=.15, h=.2)]
    logo = [((-.10 * f.length, s * f.beam / 2, .5 * m.z), (0, s, 0), .12 * f.length, .5 * m.z) for s in (1, -1)]
    return PL.trimmed(Model(S._joined(parts), whole, lamps, {}, logo, (), K.gather([q for q in many if q[2]])))


MODULE = Hull("river", "Hull for rivers and canals", _make, weight=.0, fields=ONE.fields, form=lambda v: One(_numbers(v)), fairleads=fairleads, ships=(30, 140), size=lambda v: (v.length, v.beam, v.depth),
              auto={**ONE.auto, "full": lambda f: .90, "middle": lambda f: .74, "tunnels": lambda f: 1})
