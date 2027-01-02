"""The hull of a heavy transport ship (task 0890b): a long open deck, a high bow that stands on it like a wall, a stern whose bottom rises in one long slope.

Lines and water are ``ship_form.One``'s; what is drawn here is what makes a side look built: the white band with its bulwark and chocks, anchors in deep
pockets, mooring places cut into the deck's edge, signs, draught figures by the metre, skegs that carry the shafts.
"""
import math

import manifold3d as m3
import numpy as np

from .. import fit as F, plain as PL, ship_kit as K, steel_house as S
from ...vehicles.kit import Part, rounded
from ..cabin import ccw
from ..hull import arrays, side_prism
from ..model import Model
from ..mooring import Lead
from ..ship_form import One, painted
from ..ship_frame import Hull, form
from .hulls import ONE, _bitts, _free, _numbers, _strip, _tunnels

E = np.array
NAME_AT = .22                                                          # where the name of an open one stands, a share of her length before the middle: her side is flat there


class Heavy(One):
    """``One`` with the bulb such a ship has: full and high, its back out of the water whenever she is not deep."""

    def _bulb(self):
        xw = float(self.front(self.draught))
        top = min(.86 * self.depth, 1.28 * self.draught)
        return xw - .006 * self.length, .52 * top, max(self.bow - xw - .2, .3) + .006 * self.length, .48 * top, min(.095 * self.n.beam, .36 * top)


def growth(v) -> float:
    """How large what grows with a ship is: 1 at 217 m."""
    return float(np.clip((v.length / 217) ** .5, .7, 1.25))


# ------------------------------------------------------------------------------------------------- signs on the plates
def decal(tree_place, shape, mat="mark", name="MARK", up=.006):
    """A flat shape (``CrossSection``, metres, seen from outside) painted on the side: ``tree_place(s, t)`` -> (point, normal)."""
    P = shape.to_polygons()
    if not P:
        return []
    T = np.asarray(m3.triangulate([np.asarray(p) for p in P]), int)
    V, N = [], []
    for q in np.concatenate([np.asarray(p) for p in P]):
        at = tree_place(float(q[0]), float(q[1]))
        if at is None:
            return []
        V.append(E(at[0]) + E(at[1]) * up)
        N.append(at[1])
    V, N = E(V, float), E(N, float)
    f = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    bad = np.einsum("ij,ij->i", f, N[T[:, 0]]) < 0
    T[bad] = T[bad][:, ::-1]
    return [Part(name, mat, V, T, N)]


def _box2(x0, z0, x1, z1):
    return m3.CrossSection([[(x0, z0), (x1, z0), (x1, z1), (x0, z1)]])


def thruster_sign(r=.65):
    ring = m3.CrossSection.circle(r, 32) - m3.CrossSection.circle(.80 * r, 32)
    leaf = m3.CrossSection.circle(.30 * r, 14).scale((1.0, .62)).translate((.40 * r, 0))
    return m3.CrossSection.batch_boolean([ring, *[leaf.rotate(45 + 90 * k) for k in range(4)]], m3.OpType.Add)


def bulb_sign(k=1.0):
    """The stem with a bulb in front of it, as it is painted over one."""
    way = [(-.55, .45), (.18, .45), (-.12, -.04), (.22, -.02), (.44, -.09), (.55, -.22), (.44, -.36), (.22, -.45), (-.55, -.45)]
    dots = [m3.CrossSection.circle(.055 * k, 10).translate((x * k, z * k)) for x, z in way]
    return m3.CrossSection.batch_boolean([m3.CrossSection.batch_hull([a, b]) for a, b in zip(dots, dots[1:])], m3.OpType.Add)


def metres(tree, line, z0, z1, side, h, draught, big=1.0, shut=None):
    """Draught figures: a number every metre, a tick every 0.2 m; ``line(z)`` = x of the scale at height z."""
    out = []
    for m in range(int(math.ceil(z0 + draught)), int(z1 + draught) + 1):
        z = m - draught
        if shut is not None and shut(line(z), z):                      # a thruster's mouth, the anchor
            continue
        out += F.letters(str(m), h, F.on_side(tree, line(z) + side * h * 1.35 * big, z, side), name="DRAUGHT MARKS")
        for q in (0, .2, .4, .6, .8):
            if z + q < z1:
                out += decal(F.on_side(tree, line(z + q), z + q, side), _box2(-.22 * (1.6 if not q else 1) * h, -.05, .22 * h, .05), name="DRAUGHT MARKS")
    return out


# ------------------------------------------------------------------------------------------------- the bow
def _plan(f, a, x0):
    """The raised deck's outline from x0 to the stem: a closed polygon [(x, y)]."""
    q = np.linspace(0, 1, 16 if K.light() else 24 if PL.plain() else 60)
    xs = x0 + (a.x1 - .02 - x0) * (1 - (1 - q) ** 2)
    ys = E([f.edge(x) for x in xs])
    keep = np.r_[ys[:-1] > .3, True]
    xs, ys = xs[keep], ys[keep]
    return ccw(np.concatenate([np.stack([xs, ys], 1), np.stack([xs[::-1], -ys[::-1]], 1)]))


def _openings(f, a, k, begin=.40, least=4) -> list:
    """The openings in the closed rail round the bow, port side, from aft to the stem: [(middle on the plate, along it towards the stem, out of it, breadth, height)]."""
    x0 = a.x0 + begin * a.length
    L = E([(x, f.edge(x)) for x in np.linspace(x0 + 2.5, a.x1 - .6, 160)])
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(L, axis=0).T))]
    n = max(least, int(s[-1] / 4.6))
    out = []
    for i in range(n):
        t = (i + .5) / n * s[-1]
        p, q = E([np.interp(t + d, s, L[:, 0]) for d in (-.3, .3)]), E([np.interp(t + d, s, L[:, 1]) for d in (-.3, .3)])
        d = E([p[1] - p[0], q[1] - q[0]])
        d /= np.linalg.norm(d)
        out.append((E([p.mean(), q.mean(), a.z + .56]), E([d[0], d[1], 0]), E([-d[1], d[0], 0]), *((2.5, .46) if i % 3 == 1 else (1.05, .62))))
    return out


def fairleads(v) -> list:
    """Where a rope may leave her: ``mooring.Lead``s, port side. The rail's openings round the bow, the places let into the edge of the cargo deck."""
    f, k = form(v), growth(v)
    out = []
    for a in f.areas()[1:]:
        if a.id == "fore":
            out += [Lead(tuple(o + d * (.31 if wide > 2 else 0)), tuple(d), tuple(n), .36 if wide > 2 else wide, high) for o, d, n, wide, high in _openings(f, a, k)]
    m = f.areas()[0]
    for x, e in _places(f, v, k):
        out.append(Lead((x, e - .22 * k, m.z - .72 * k), (1.0, 0, 0), (0, 1.0, 0), .4 * k - .26 * k, .5 * k, tuple((x + g * k, e - .52 * 1.15 * k, m.z - 1.05 * k, .75 * k, .20 * k) for g in (-.75, .75)), 1.6 * k))
    return out


def _bulwark(f, a, k, h=1.25, holes=None, begin=.40):
    """The closed rail round the bow, ``h`` high from ``begin`` of its deck on, with the openings the lines go through (``holes``: other ones than ``_openings``)."""
    x0, z = a.x0 + begin * a.length, a.z
    tip = float(f.front(z + f.draught)) + .12                          # (a stem that leans back ends short of the hull's foremost point)
    P = m3.CrossSection([_plan(f, a, x0 - 2)])
    keep = m3.CrossSection([[(x0, -99), (min(tip, a.x1 + 9), -99), (min(tip, a.x1 + 9), 99), (x0, 99)]])
    wall = ((P - P.offset(-.10, m3.JoinType.Miter)) ^ keep).extrude(h + .05).translate([0, 0, z - .05])
    cap = ((P.offset(.07, m3.JoinType.Round) - P.offset(-.24, m3.JoinType.Miter)) ^ keep).extrude(.10).translate([0, 0, z + h])
    M = wall + cap
    if tip < a.x1 - .3:                                                # the plate that closes it over such a stem
        e = f.edge(tip - .12)
        M = M + m3.Manifold.cube([.12, 2 * e, h + .05]).translate([tip - .12, -e, z - .05]) + m3.Manifold.cube([.38, 2 * e + .14, .10]).translate([tip - .28, -e - .07, z + h])
    M = M - side_prism([(x0 - .1, z + .30), (x0 - .1, z + h + 1), (x0 + 1.6, z + h + 1)], -99, 99)            # it begins low
    parts, many = [], []
    if not K.light():
        L = E([(x, f.edge(x)) for x in np.linspace(x0 + 2.5, min(tip, a.x1) - .6, 160)])
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(L, axis=0).T))]
        holes = _openings(f, a, k) if holes is None else holes
        for c, d, _n, wide, high in holes:
            out = E(rounded([(-wide / 2, -high / 2), (wide / 2, -high / 2), (wide / 2, high / 2), (-wide / 2, high / 2)], .49 * high, 1 if PL.plain() else 5))
            for sd in (1, -1):
                D, O = E([d[0], sd * d[1], 0]), E([c[0], sd * c[1], c[2]])
                nrm = E([-d[1], sd * d[0], 0])
                A = np.stack([D, [0, 0, 1.0], np.cross(D, [0, 0, 1.0]), O - np.cross(D, [0, 0, 1.0]) * .6], 1)
                M = M - m3.CrossSection([ccw(out)]).extrude(1.2).transform(A)
                parts.append(PL.tube("CHOCK", "brow", O + out[:, :1] * D + out[:, 1:] * E([0, 0, 1.0]) + nrm * .02, .065, 5 if PL.plain() else 8, closed=True))
                if wide > 2:                                           # rollers in the long ones
                    parts += [PL.cyl("CHOCK ROLLER", "steel", O + D * g - nrm * .28 - E([0, 0, .32]), O + D * g - nrm * .28 + E([0, 0, .34]), .13, 10) for g in (-.62, 0, .62)]
        st = np.arange(1.2, s[-1] - .4, 1.25)                          # its stays
        for t in st:
            x, y = float(np.interp(t, s, L[:, 0])), float(np.interp(t, s, L[:, 1]))
            x2, y2 = float(np.interp(t + .2, s, L[:, 0])), float(np.interp(t + .2, s, L[:, 1]))
            if any(math.hypot(x - c[0], y - c[1]) < wide / 2 + .12 for c, _d, _n, wide, _h in holes):              # none across an opening
                continue
            turn = math.atan2(x2 - x, -(y2 - y))
            many += [("rib", {"high": round(h - .05, 1), "tone": "band"}, [(x - math.cos(g) * -.1, sd * y - .1 * sd, z, g) for sd, g in ((1, turn - math.pi), (-1, -(turn - math.pi)))])]
    V, T = arrays(M)
    return [K.part("BULWARK", "brow", V, T, 30), *parts], many, x0


def _anchors(f, v, M, k, at=None, swell_by=.70):
    """A pocket in each bow, its lip, the pipe in it and the anchor home in it; ``at`` = (x, z) of its middle, None: where a heavy transport ship has it."""
    if at is not None:
        z = at[1]
    elif f.n.fore:
        z = f.areas()[-1].z - 6.6 * k
    else:                                                              # an open bow: a small pocket close under the deck
        z = .52 * (f.depth - f.draught)
        k = min(k, .40 * (f.depth - f.draught) / 2.15)
    x = f.bow - 14.0 * k if at is None else at[0]
    y = f.side(x, z)
    r = (1.60 if f.n.fore else 2.15) * k
    if y < 1.3 * r or z < 1.1 * r:
        return M, []
    n = E([-(f.side(x + .5, z) - f.side(x - .5, z)), 1.0, -(f.side(x, z + .5) - f.side(x, z - .5))])
    n /= np.linalg.norm(n)
    up = E([0, 0, 1.0]) - n * n[2]
    up /= np.linalg.norm(up)
    R = np.stack([np.cross(up, n), n, up], 1)                          # its own x aft, y out, z up along the plate
    O = E([x, y, z])
    off = 0.0
    s = 16 if K.light() else 24 if PL.plain() else 48
    cup = m3.Manifold.revolve(m3.CrossSection([[(0, -1.5 * k), (.62 * r, -1.5 * k), (.90 * r, -.7 * k), (r, .1), (r, 3.0), (0, 3.0)]]), s)
    turn = np.stack([[1.0, 0, 0], [0, 0, -1.0], [0, 1.0, 0]], 1)       # revolve's z -> y
    A = np.concatenate([R @ turn, O[:, None]], 1)
    if np.linalg.det(A[:, :3]) < 0:
        A[:, 0] *= -1
    cups = cup.transform(A)
    if f.n.fore:                                                       # the bolster: a swelling of plate that holds the anchor clear of the side
        swell = m3.Manifold.revolve(m3.CrossSection([[(0, -1.6 * k), (1.72 * r, -1.6 * k), (1.58 * r, -.2 * k), (1.38 * r, .43 * swell_by * k), (1.14 * r, .886 * swell_by * k), (1.0 * r, swell_by * k), (0, swell_by * k)]]), s).transform(A)
        M = M + swell + swell.mirror([0, 1, 0])
        off = swell_by * k
    M = M - cups - cups.mirror([0, 1, 0])
    a = np.linspace(0, 2 * math.pi, s, endpoint=False)
    rim = [F.outward(PL.tube("ANCHOR LIP", "shell", [(1.02 * r * math.cos(t), off, 1.02 * r * math.sin(t)) for t in a], .10 * k, 5 if K.light() else 10, closed=True)),
           PL.cyl("ANCHOR PIPE", "dark", (0, -1.47 * k, .1 * k), (0, -1.44 * k, .1 * k), .50 * k, 10 if K.light() else 24)]
    if not K.light():
        rim.append(PL.tube("ANCHOR PIPE LIP", "rusty", [(.52 * k * math.cos(t), -1.43 * k, .1 * k + .52 * k * math.sin(t)) for t in a[::2]], .09 * k, 6, closed=True))
    got = [q.moved(R, O) for q in rim] + [q.moved(R, O) for q in anchor(1.02 * k if off else k, off)]
    return M, F.both(got)


def anchor(k, out_by=0.0):
    """A stockless anchor, 3.6 m over its flukes at k = 1, its shank going into the plate (-y), its flukes up beside it; ``out_by`` = further out."""
    d = E([0, -.94, .34])
    out = [PL.tube("ANCHOR SHANK", "rusty", [E([0, .55 * k, -.60 * k]), E([0, .55 * k, -.60 * k]) + d * 2.3 * k], .17 * k, 6 if K.light() else 12)]
    crown = m3.Manifold.hull(m3.Manifold.batch_boolean([m3.Manifold.cylinder(2.7 * k, .27 * k, .27 * k, 8 if K.light() else 18).rotate([0, 90, 0]).translate([-1.35 * k, .55 * k, -1.02 * k]),
                                                        m3.Manifold.cylinder(1.1 * k, .40 * k, .40 * k, 8 if K.light() else 18).rotate([0, 90, 0]).translate([-.55 * k, .55 * k, -.88 * k])], m3.OpType.Add))
    V, T = arrays(crown)
    out.append(K.part("ANCHOR CROWN", "rusty", V, T, 35))
    for s in (-1, 1):                                                  # a fluke: broad at the crown, a palm that ends in a point, thick along its middle
        P = E([(.30, -.95, .16), (1.28, -.95, .16), (1.12, .30, .13), (.66, 1.32, .05), (.40, .30, .13)]) * k
        W = np.concatenate([np.stack([s * P[:, 0], .52 * k + P[:, 2] + .10 * k * (P[:, 1] / k + .95), P[:, 1]], 1), np.stack([s * P[:, 0], .52 * k - P[:, 2] + .10 * k * (P[:, 1] / k + .95), P[:, 1]], 1)])
        rib = E([[s * .80 * k, .52 * k + .34 * k, -.80 * k], [s * .72 * k, .74 * k + .10 * k, .75 * k]])
        V, T = arrays(m3.Manifold.hull_points([tuple(p) for p in np.concatenate([W, rib])]))
        out.append(K.part("ANCHOR FLUKE", "rusty", V, T, 25))
    if out_by:
        for p in out:
            p.V = p.V + E([0, .78 * out_by, 0])
    return out


# ------------------------------------------------------------------------------------------------- the stern
def _skegs(f, v, M):
    """A thin keel down the middle under the slope, and a bossing that carries each shaft."""
    T, L = f.draught, f.length
    x0 = f.stern + .045 * L
    x1 = f.stern + max(.12 * L, f.rake_a + .02 * L)
    w = .011 * L
    top = lambda x: f.under(x, 0) + T                                   # noqa: E731
    pts = [(x, 0.0) for x in (x0 + .012 * L, x1)] + [(x, top(min(x, x1)) + .6) for x in np.linspace(x1, x0, 8)]
    keel = m3.CrossSection([ccw(E(pts))]).extrude(2 * w).rotate([90, 0, 0]).translate([0, w, -T])
    thin = m3.CrossSection([ccw(E([(x0 - .1, -.12 * w), (x0 - .1, .12 * w), (x0 + .5 * (x1 - x0), w), (x1 + 1, w), (x1 + 1, -w), (x0 + .5 * (x1 - x0), -w)]))]).extrude(3 * f.high).translate([0, 0, -T - 1])
    return M + (keel ^ thin)


# ------------------------------------------------------------------------------------------------- the deck's edge
def _places(f, v, k) -> list:
    """The mooring places along the cargo deck's edge: [(x, half her breadth there)]."""
    a = f.areas()[0]
    n = max(2, round(a.length / 30))
    l, d, got = 5.6 * k, 1.15 * k, []
    for i in range(n):
        x = a.x0 + (i + .5) / n * a.length + (.12 * a.length / n if i % 2 else 0)
        if not f.n.fore and abs(x - NAME_AT * f.length) < l / 2 + .04 * f.length:                    # her name is there
            continue
        e = min(f.edge(x - l / 2), f.edge(x + l / 2))
        if max(f.edge(x - l / 2), f.edge(x + l / 2)) - e > .4 or any(b[0] - .3 < x + l / 2 and b[1] + .3 > x - l / 2 and max(abs(b[2]), abs(b[3])) > e - d - .2 and b[4] < a.z + 1 for b in v.busy):
            continue
        got.append((x, e))
    return got


def _notches(f, v, M, k, many):
    """Mooring places let into the edge of the cargo deck: whatever slides over it meets nothing. More of them on a longer ship."""
    a = f.areas()[0]
    l, d, h = 5.6 * k, 1.15 * k, 1.05 * k
    parts = []
    for x, e in _places(f, v, k):
        out = [(x - l / 2, a.z - .0), (x - l / 2 + .7 * k, a.z - h), (x + l / 2 - .7 * k, a.z - h), (x + l / 2, a.z), (x + l / 2, a.z + 2), (x - l / 2, a.z + 2)]
        for s in (1, -1):
            M = M - side_prism(out, *sorted((s * (e - d), s * (e + 3))))
            if K.light():
                continue
            y = s * (e - .52 * d)
            many.append(("side_bollard", {"size": round(k * 10) / 10}, [(x + g * k, y, a.z - h, 0.0) for g in (-1.45, -.75, .75, 1.45)]))
            parts += [PL.cyl("SIDE ROLLER", "steel", (x + g * k, s * (e - .22 * k), a.z - h), (x + g * k, s * (e - .22 * k), a.z - .45 * k), .13 * k, 10) for g in (-.2, .2)]
    return M, parts


def _side_work(f, v, k) -> list:
    """What hangs on her low side between the mooring places: a platform folded up against the plates, a strong point for tugs, pipe ends."""
    a, parts = f.areas()[0], []
    if K.light() or a.z < 2:
        return parts
    n = max(2, round(a.length / 30))
    for i in range(n - 1):
        x = a.x0 + (i + 1.05) / n * a.length
        for s in (1, -1):
            e = f.side(x, a.z - .7)
            if e < .8 * f.edge((a.x0 + a.x1) / 2):
                continue
            if not f.n.fore and abs(x - NAME_AT * f.length) < .06 * f.length:            # her name is there
                continue
            y = lambda d, s=s, e=e: sorted((s * (e - .05), s * (e + d)))           # noqa: E731
            if i % 2:
                parts += [PL.slab("STRONG POINT", "yellow", x - 1.1, x + 1.1, *y(.16), a.z - 1.7, a.z - .1, .03), *[PL.slab("STRONG POINT", "yellow", x + g - .06, x + g + .06, *y(.80), a.z - 1.35, a.z - .35, .02) for g in (-.62, .62)], PL.cyl("STRONG POINT ROLLER", "steel", (x - .56, s * (e + .48), a.z - .85), (x + .56, s * (e + .48), a.z - .85), .24, 18)]
            else:
                parts += [PL.slab("SIDE PLATFORM", "gear", x - 2.2, x + 2.2, *y(.12), a.z - 1.45, a.z - 1.35, .01), PL.slab("SIDE PLATFORM", "gear", x - 2.2, x + 2.2, *y(.12), a.z - .32, a.z - .22, .01)]
                parts += [PL.slab("SIDE PLATFORM BAR", "gear", x + g - .02, x + g + .02, *y(.10), a.z - 1.4, a.z - .3, 0) for g in np.linspace(-2.15, 2.15, 4 if PL.plain() else 15)] + [PL.cyl("SIDE PLATFORM HINGE", "steel", (x + g - .2, s * (e + .14), a.z - 1.42), (x + g + .2, s * (e + .14), a.z - 1.42), .06, 8) for g in (-1.5, 0, 1.5)]
            for g in (3.4, 4.1, 7.2):                                  # ends of the deck's drains, a lip under each
                z = a.z - (1.9 if g < 7 else 1.1)
                w = f.side(x + g, z)
                parts += [PL.cyl("SCUPPER", "topside" if z > 1 else "belly", (x + g, s * (w - .1), z), (x + g, s * (w + .10), z - .03), .11, 12), PL.cyl("SCUPPER INSIDE", "dark", (x + g, s * (w + .09), z - .028), (x + g, s * (w + .104), z - .03), .085, 12)]
    return parts


def _rails(f, v, x_shut):
    many = []

    def guard(P):
        return [q for run in _free(P, v.busy) for q in K.guard(run)]
    for x0, x1, s in v.rails:
        n = max(2, int((x1 - x0) / 10) + 2)
        many += guard([(x, s * (f.edge(x) - .22), f.deck(x)) for x in np.linspace(x0, x1, n)])
    for a in f.areas()[1:]:
        hi = x_shut + .8 if a.id == "fore" else a.x1 - .1
        xs = np.linspace(a.x0 + .15, hi, max(4, int(a.length / 5)))
        for s in (1, -1):
            many += guard([(x, s * (f.edge(x) - .22), a.z) for x in xs])
        y = f.edge(a.x0 + .2) - .22
        many += guard([(a.x0 + .15, -y, a.z), (a.x0 + .15, y, a.z)])
    return many


def _gutter(f, v):
    """The bar along the edge that keeps oil on board, open now and then for the rain."""
    a, out = f.areas()[0], []
    if K.light():
        return out
    for s in (-1, 1):
        for x in np.arange(a.x0 + 1, a.x1 - 6, 6.4):
            P = [(q, s * (f.edge(q) - .62), a.z) for q in (x, x + 3.0, x + 6.0)]
            for run in _free(P, v.busy):
                R = E(run)
                if len(R) > 1:
                    out.append(K.part("GUTTER BAR", "laydeck", *_strip(R, R + [0, 0, .16], .03), 30))
    return out


def _wall(f, a, M, k):
    """The wall at the end of the cargo deck: nooks with doors in them, buffers for what slides forward, a ladder, lamps."""
    z0, parts, many = f.areas()[0].z, [], []
    h = a.z - z0
    if h < 4 or K.light():
        return M, parts, many
    b = f.edge(a.x0 + .1)
    for y in (-.62 * b, .62 * b):
        M = M - m3.Manifold.cube([1.5, 1.9, 2.5]).translate([a.x0 - .4, y - .95, z0 + .12])
        many += [("door", {}, [(a.x0 + 1.08, y, z0 + .10, math.pi)])]
        parts += [PL.slab("NOOK EDGE", "upper", a.x0 - .06, a.x0 + .1, y + s * 1.0 - .06, y + s * 1.0 + .06, z0, z0 + 2.72, .01) for s in (-1, 1)] + [PL.slab("NOOK EDGE", "upper", a.x0 - .30, a.x0 + .1, y - 1.06, y + 1.06, z0 + 2.62, z0 + 2.72, .01)]
        parts += F.both([]) + [PL.rbox("FIRE POINT", "red", (.35, .8, .95), (a.x0 - .18, y + 1.9, z0 + 1.5), .03, 1)]
    M = M - m3.Manifold.cube([2.2, 5.0, 4.2]).translate([a.x0 - .4, -2.5, z0 + .12])                          # the way into the store, behind its big door
    parts += [PL.slab("STORE DOOR", "upper", a.x0 + 1.1, a.x0 + 1.25, -2.5, 2.5, z0 + .12, z0 + 4.32, .02)] + [PL.slab("STORE DOOR RIB", "upper", a.x0 + .98, a.x0 + 1.12, -2.45, 2.45, z0 + q, z0 + q + .12, .01) for q in np.arange(.6, 4.2, .62)]
    parts += [PL.slab("STORE FRAME", "yellow", a.x0 - .08, a.x0 + .12, s * 2.62 - .12, s * 2.62 + .12, z0, z0 + 4.5, .01) for s in (-1, 1)] + [PL.slab("STORE FRAME", "yellow", a.x0 - .08, a.x0 + .12, -2.74, 2.74, z0 + 4.34, z0 + 4.56, .01)]
    for y0, y1 in ((-.94 * b, -.72 * b), (-.52 * b, -.16 * b), (.16 * b, .52 * b), (.72 * b, .94 * b)):                                              # buffers
        for q in (1.0, 2.1):
            parts.append(PL.tube("BUFFER", "casing", [(a.x0 - .02, y0, z0 + q), (a.x0 - .32, y0 + .25, z0 + q), (a.x0 - .32, y1 - .25, z0 + q), (a.x0 - .02, y1, z0 + q)], .13, 10))
        parts += [PL.slab("BUFFER STAY", "casing", a.x0 - .30, a.x0 + .05, y - .02, y + .02, z0 + .82, z0 + 2.28, 0) for y in np.linspace(y0 + .4, y1 - .4, 4)]
    many += [("hoop", {}, [(a.x0 - .01, .36 * b * s, z0 + 2.6 + 3 * i, math.pi) for i in range(int((h - 2.6) / 3) + 0) for s in (1,)])]
    for y in np.linspace(-.8 * b, .8 * b, 5):                          # a gutter with its down pipe
        parts.append(PL.tube("DOWN PIPE", "upper", [(a.x0 - .08, y + 1.3, a.z - .3), (a.x0 - .08, y + 1.3, z0 + .4), (a.x0 - .25, y + 1.3, z0 + .15)], .06, 6))
    parts.append(PL.slab("WALL EDGE", "upper", a.x0 - .10, a.x0 + .1, -b + .05, b - .05, a.z - .16, a.z + .10, .02))
    return M, parts, many


# ------------------------------------------------------------------------------------------------- the whole
def _make(v):
    f = form(v)
    k = growth(v)
    M = f.solid((v.pick(76, 26, 12), v.pick(190, 60, 30)))
    M, parts = _tunnels(f, v, M)
    if v.stern == "slope":
        M = _skegs(f, v, M)
    whole = arrays(M)
    many, x_shut = [], f.bow
    A = f.areas()
    main, fore = A[0], next((a for a in A if a.id == "fore"), None)
    for b in v.holes:
        M = M - m3.Manifold.cube([b[1] - b[0], b[3] - b[2], b[5] - b[4]]).translate([b[0], b[2], b[4]])
    M, got = _anchors(f, v, M, k)
    parts += got
    M, got = _notches(f, v, M, k, many)
    parts += got + _side_work(f, v, k)
    if fore:
        M, got, more = _wall(f, fore, M, k)
        parts += got
        many += more
        got, more, x_shut = _bulwark(f, fore, k)
        parts += got
        many += more
    # the paint: a white band under the raised deck, plates below it
    line = main.z - max(1.0, .30 * main.z)                             # the paint for under water goes nearly to her deck: she is loaded with it under
    cut = fore.z - 2.3 * k if fore and fore.z - main.z > 5 else None

    def keys(c, n, K_):
        if cut is not None:
            K_[((np.abs(c[:, 2] - cut) < 1e-4) | (np.abs(c[:, 2] - line) < 1e-4)) & (np.abs(n[:, 2]) > .999)] = "cut"
        K_[(K_ == "deck") & (c[:, 2] < main.z - .6)] = "hull"              # (the bulb's back)
        K_[(K_ == "deck") & (c[:, 2] < main.z + .3)] = "laydeck"
        K_[K_ == "house"] = "upper"
        e = E([f.side(x, z) for x, z in c[:, ::2]])
        K_[(K_ == "hull") & (c[:, 2] > main.z - 1.2 * k) & (c[:, 2] < main.z + .01) & (np.abs(n[:, 2]) < .3) & (np.abs(c[:, 1]) < e - .3) & (np.abs(c[:, 1]) > e - 1.3 * k) & (c[:, 0] > f.stern + 1)] = "band"
    if cut is not None and hasattr(M, "split_by_plane"):
        hi, lo = M.split_by_plane([0, 0, 1], cut)
        lo, wet = lo.split_by_plane([0, 0, 1], line)
        for m, tone in ((wet, "belly"), (lo, "topside"), (hi, "brow")):
            for p in painted(f, m, 28.0, keys):
                if p.mat != "cut":
                    p.mat = tone if p.mat == "hull" else p.mat
                    parts.append(p)
    else:
        for p in painted(f, M, 28.0, keys):
            p.mat = "belly" if p.mat == "hull" and p.V[:, 2].max() < line + .01 else "shell" if p.mat == "hull" else p.mat
            parts.append(p)
    many += _rails(f, v, x_shut)
    parts += _gutter(f, v)
    _bitts(f, v, many)
    T = f.draught
    lamps = [F.nav(parts, "stern", "stern", (f.stern - .12, 0, main.z - .6), (-1, 0, 0), d=.22, h=.28)]
    if not K.light():
        x0, x1 = -.32 * f.length, .24 * f.length
        q = .72 * f.r
        pts = [(x, f.side(x, -T + q), -T + q) for x in np.linspace(x0, x1, 16)]
        w = .42 * k
        parts += F.both([K.part("BILGE KEEL", "shell", *_strip([(x, y - .05, z + .03) for x, y, z in pts], [(x, y + w * .72, z - w * .70) for x, y, z in pts]), 30)])
        parts += _signs(f, v, whole, k, main, fore, cut)
    y = f.edge(-.05 * f.length)
    logo = [((-.08 * f.length, s * y, main.z * .55), (0, s, 0), .12 * f.length, .4 * main.z) for s in (1, -1)] if not fore else \
        [((fore.x0 + .27 * fore.length, s * f.side(fore.x0 + .27 * fore.length, main.z + .55 * (cut - main.z)), main.z + .55 * (cut - main.z)), (0, s, 0), .30 * fore.length, .16 * (fore.z - main.z)) for s in (1, -1)] if cut else []
    return PL.trimmed(Model(parts, whole, lamps, {}, logo, (), K.gather(many)))


def lettering(text, h, bold=.165):
    """A word in block letters with mitred corners: a ``CrossSection`` about its own middle, and its width."""
    lines, w = F.strokes(text, h)
    t, out = h * bold / 2, []
    for P in lines:
        P = E(P) - [w / 2, 0]
        ring = np.allclose(P[0], P[-1])
        d = np.diff(P, axis=0)
        u = d / np.linalg.norm(d, axis=1)[:, None]
        n = np.stack([-u[:, 1], u[:, 0]], -1)
        for k in range(len(d)):
            # an end at the foot or the top runs on to the letter's edge (a slanting one further: cut level below); one against another stroke stops there
            more = [t * (1.0 if min(abs(u[k])) < .05 else 1.6) * (at and not ring and min(z, h - z) < .01 * h) for at, z in ((k == 0, P[k][1]), (k == len(d) - 1, P[k + 1][1]))]
            a, e = P[k] - u[k] * more[0], P[k + 1] + u[k] * more[1]
            out.append(m3.CrossSection([[tuple(q) for q in (a - n[k] * t, e - n[k] * t, e + n[k] * t, a + n[k] * t)]]))
            i = (k + 1) % len(d)                                        # the corner to the next stroke: out to where their edges meet
            if (i or ring) and abs(turn := float(u[k][0] * u[i][1] - u[k][1] * u[i][0])) > 1e-3:
                s = -np.sign(turn)
                m = n[k] + n[i]
                m = m / max(1e-6, float(m @ m)) * 2
                m *= min(1.0, 4.0 / np.linalg.norm(m))
                c = [P[k + 1], P[k + 1] + s * n[k] * t, P[k + 1] + s * m * t, P[k + 1] + s * n[i] * t]
                out.append(m3.CrossSection([[tuple(q) for q in (c if s < 0 else c[::-1])]]))
    return m3.CrossSection.batch_boolean(out, m3.OpType.Add) ^ _box2(-w - h, -t, w + h, h + t), w + 2 * t


_OPEN = {"LV", "LT", "LY", "AV", "VA", "AT", "TA", "AY", "YA"}


def word(text, h, bold=.165, gap=.15, r=.05):
    """The same with every letter as far from the next (none grow together, however broad) and its corners round, as a painter lays them out."""
    out, x, n, last = m3.CrossSection(), 0.0, 8 if PL.plain() else 20, ""
    for ch in text:
        c, _w = lettering(ch, h, bold)
        if c.is_empty():
            x, last = x + .42 * h, ""
            continue
        c = c.offset(-r * h, m3.JoinType.Miter).offset(2 * r * h, m3.JoinType.Round, circular_segments=n).offset(-r * h, m3.JoinType.Round, circular_segments=n)
        a, _b, e, _d = c.bounds()
        if last + ch in _OPEN:                                         # an L before a V: the white between them is as wide as a letter
            x -= .13 * h
        out, x, last = out + c.translate((x - a, 0)), x + e - a + gap * h, ch
    w = x - gap * h
    return out.translate((-w / 2, 0)), w


def _name(text, ways, lay=lettering, cell=.45, up=.014):
    """Her name in block letters, the first way that has plating under all of it; cut into cells, so it follows the curved side."""
    for h, at in ways:
        shape, w = lay(text, h)
        out, step = [], .8 if PL.plain() else cell
        for i in range(int(math.ceil(w / step))):
            for j in range(-1, int(math.ceil(h / step)) + 1):
                q = shape ^ _box2(-w / 2 + i * step, j * step, -w / 2 + (i + 1) * step, (j + 1) * step)
                if q.area() < 1e-5:
                    continue
                got = decal(at, q, name="NAME", up=.045 if PL.plain() else up)
                if not got:
                    break
                out += got
            else:
                continue
            break
        else:
            return S._joined(out)
    return []


def _signs(f, v, whole, k, main, fore, cut, shut=None):
    out, tree, T = [], F.tree_of(*whole), f.draught
    h = 1.9 * k
    for s in (1, -1):
        if fore and cut:
            z = cut - 1.6 * k
            out += _name(v.name, [(h * g, F.on_side(tree, fore.x0 + q * fore.length, z - .5 * h * g, s)) for g in (1, .8, .6) for q in (.26, .30, .22)])
        else:
            out += _name(v.name, [(.55 * main.z * g, F.on_side(tree, NAME_AT * f.length, .60 * main.z, s)) for g in (1, .75, .5)])
        x_f = lambda z: float(f.front(z + T)) - (.030 * f.length + .10 * max(0.0, z))                 # noqa: E731
        top = min((cut or main.z) - 1.2, 14.0) if fore else main.z - .4
        out += metres(tree, x_f, -T + 1, top, s, .28 * k, T, shut=shut)
        for x in (-.02 * f.length, -.462 * f.length):
            out += metres(tree, lambda z, x=x: x, -T + (1 if x > -.4 * f.length else T - 1.2), main.z - .35, s, .24 * k, T)
        # the load line at half her length: ring, bar, ladder
        out += decal(F.on_side(tree, .5, .15, s), (m3.CrossSection.circle(.36, 36) - m3.CrossSection.circle(.30, 36)) + _box2(-.62, -.03, .62, .03), name="LOAD LINE")
        out += decal(F.on_side(tree, 2.2, .15, s), m3.CrossSection.batch_boolean([_box2(-.03, -.55, .03, .45), *[_box2(0, z - .03, .32, z + .03) for z in (-.3, -.1, .1)], _box2(-.32, .3, 0, .36)], m3.OpType.Add), name="LOAD LINE")
        z = 2.4 if fore else .55 * main.z
        for q in (.080, .098)[:int(v.tunnels)]:
            out += decal(F.on_side(tree, float(f.front(T)) - q * f.length, z, s), thruster_sign(.42 * k), name="SIGN")
        if v.bow == "bulb":
            sign = bulb_sign(.8 * k)
            out += decal(F.on_side(tree, float(f.front(T)) - .040 * f.length, z, s), sign.mirror((1, 0)) if s > 0 else sign, name="SIGN")
        if v.close:                                                    # frame numbers and tank bounds, small, along the deck's edge and over the boot-top
            for x in np.arange(math.ceil((f.stern + 6) / 9.6) * 9.6, f.bow - 16, 9.6):
                fr = int(round((x - f.stern) / .8))
                out += decal(F.on_side(tree, x, main.z - 1.05, s), _box2(-.02, -.18, .02, .18) + _box2(-.14, .16, .14, .20), name="FRAME MARK")
                out += F.letters(f"{fr}", .17, F.on_side(tree, x - s * .42, main.z - 1.02, s), name="FRAME MARK")
    for g, q in ((g, q) for g in (1.0, .8, .6) for q in (.62 * main.z, .5 * main.z)):
        a, b = F.letters(v.name, .9 * k * g, F.on_stern(tree, 0, q + .2), name="NAME"), F.letters(v.port, .5 * k * g, F.on_stern(tree, 0, q - .85 * k * g), name="NAME")
        if a and b:
            out += a + b
            break
    return out


MODULE = Hull("heavy", "Heavy transport hull", _make, version=2, normal=1.3, weight=.0, fields=ONE.fields, form=lambda v: Heavy(_numbers(v)), fairleads=fairleads, ships=(130, 300), size=lambda v: (v.length, v.beam, v.depth),
              auto={**ONE.auto, "full": lambda f: .74, "middle": lambda f: .45})

