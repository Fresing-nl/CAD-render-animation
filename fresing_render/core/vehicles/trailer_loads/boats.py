"""Boats on a trailer (task 0884h): a motor yacht, a sailing yacht with its mast laid down, an inflatable, a work boat – and any hull that is given.

x = 0 the bow, z = 0 the lowest point of the keel. What a boat stands on and what holds it: ``boat_fit.py``, ``trailer_bodies/boats.py``.
``given(id, label, points, triangles, tonnes)`` = a hull of somebody else (``core/boats``, or one the user brought) as a load that can be chosen.
"""
from __future__ import annotations

import math
from functools import lru_cache

import manifold3d as m3
import numpy as np

from .. import boat_fit as BF, boat_shapes as S
from ..kit import Part, manifold, part, rbox, solid, vertex_normals
from ..spec import Field, Number, Option
from ..trailer_chassis._kit import Bench, loft, revolve
from ..trailer_frame import SHELF, Load

SUNK = .62                               # how deep a motor yacht's cockpit is
UNDER = "red_hose"                       # the paint below the waterline
HULLS = {"white": "plate_white", "dark": "gloss", "grey": "grey", "trailer": "body"}


# --------------------------------------------------------------------------------------------- the hull
def _hull(s, kind, L, B, colour, drop=0.0, water=.05, stripe=True, node="body", wells=()):
    """The hull, its bottom in the paint against growth, a stripe at the waterline. ``wells`` = where it is open at the top: (from, to, half width, floor below the edge), shares of L."""
    v = s.v
    R = S.sections(kind, L, B, v.pick(64, 40, 12), v.pick(19, 13, 5)) + [0, 0, drop]
    V, T = S.skin(R)
    V = V * [-1, 1, 1]
    T = T[:, ::-1]
    w = drop + water * L
    M = manifold(part("HULL", "plate_white", V, T))
    if M.is_empty() or M.status() != m3.Error.NoError:                # (a skin that is not closed: one colour)
        s.add(part("HULL", HULLS[colour], V, T, 30))
        return R, w
    for a, b, half, deep in wells:                                    # a cockpit, a working deck: sunk into it
        e = min(_at(R, a * L)[1], _at(R, b * L)[1])
        half = _within(R, L, a, b, half, e - deep)
        k = m3.Manifold.cube(((b - a) * L, 2 * half, 2.0)).translate((s.x(b * L), -half, e - deep))
        M = M - k
    top, low = M.split_by_plane((0, 0, 1), w)
    band = None
    if stripe and s.near:
        top, band = top.split_by_plane((0, 0, 1), w + .055)
    s.add(solid("HULL", HULLS[colour], top, 32, node), solid("HULL BOTTOM", UNDER, low, 32, node))
    if band is not None:
        s.add(solid("HULL STRIPE", "gloss" if colour != "dark" else "plate_white", band, 32, node))
    return R, w


def _within(R, L, a, b, half, z):
    """Half the width of a well whose floor is at ``z``, so that the hull keeps its wall all along it."""
    for q in R:
        if a * L - .15 <= q[0][0] <= b * L + .15:
            o = np.argsort(q[:, 2], kind="stable")
            half = min(half, float(np.interp(z, q[o, 2], q[o, 1])) - .05)
    return round(max(half, .15), 3)


def _edge(R, f0=0.0, f1=1.0, off=0.0, up=0.0):
    """Points along the left edge of the deck, bow to stern: (d, y, z)."""
    P = R[:, 0]
    a, b = round(f0 * (len(P) - 1)), round(f1 * (len(P) - 1))
    return [(p[0], p[1] + off, p[2] + up) for p in P[a:b + 1]]


def _at(R, d):
    """(half width, height) of the deck's edge at ``d``."""
    P = R[:, 0]
    return float(np.interp(d, P[:, 0], P[:, 1])), float(np.interp(d, P[:, 0], P[:, 2]))


def _rail(s, pts, high, every=1.1, r=.013, mid=True):
    """A rail along points of the deck's edge, on posts."""
    P = np.array(pts)
    top = P + [0, -.03, high]
    top[0, 2] -= .02
    s.tube("RAIL", "stainless", [tuple(p) for p in top], r, s.v.pick(10, 6, 4), both=True)
    if s.near:
        if mid:
            s.tube("RAIL", "stainless", [tuple(p) for p in P + [0, -.02, high * .52]], r * .6, 5, both=True)
        c = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        for q in np.linspace(.05, c[-1], max(2, round(c[-1] / every) + 1)):
            a, b = ([float(np.interp(q, c, W[:, k])) for k in range(3)] for W in (P, top))
            s.tube("RAIL POST", "stainless", [tuple(a), tuple(b)], r, 6, both=True)


def _house(s, name, mat, rows, corner=.18, n=6, node="body"):
    """A rounded house over rows (d, half width below, half width above, z0, z1), front to rear."""
    rings = []
    for d, y0, y1, z0, z1 in rows:
        c = min(corner, y1 * .6, (z1 - z0) * .7)
        a = np.linspace(0, np.pi / 2, n if s.near else 2)
        arc = np.column_stack([y1 - c + c * np.cos(a), z1 - c + c * np.sin(a)])
        half = np.vstack([[y0, z0], arc])
        ring = np.vstack([half, (half * [-1, 1])[::-1]])
        rings.append(np.column_stack([np.full(len(ring), s.x(d)), ring]))
    return loft(name, mat, rings, angle=32, node=node)


def _glazed(s, p, z0, z1, frames=(), d0=None, d1=None, glass="frit"):
    """A house with a dark band of glass between two heights; ``frames`` = where uprights stand."""
    if not s.near:
        s.add(p)
        return
    M = manifold(p)
    up, low = M.split_by_plane((0, 0, 1), z1)
    mid, low = low.split_by_plane((0, 0, 1), z0)
    keep = []
    if d0 is not None:
        a, mid = mid.split_by_plane((1, 0, 0), s.x(d0))
        mid, b = mid.split_by_plane((1, 0, 0), s.x(d1))
        keep = [a, b]
    s.add(solid("HOUSE", p.mat, up, 32), solid("HOUSE", p.mat, low, 32), solid("HOUSE WINDOW", glass, mid, 32), *(solid("HOUSE", p.mat, q, 32) for q in keep if not q.is_empty()))
    lo, hi = p.V.min(0), p.V.max(0)
    for d in frames:                                                  # uprights: thin slices of the same skin, a little larger
        k = m3.Manifold.cube((.045, 9, 9), True).translate((s.x(d), 0, 0))
        c = (lo + hi) / 2
        fat = M.translate(tuple(-c)).scale((1.0, 1.008, 1.004)).translate(tuple(c))
        q = (fat ^ k).split_by_plane((0, 0, 1), z1 + .005)[1].split_by_plane((0, 0, 1), z0 - .005)[0]
        if not q.is_empty():
            s.add(solid("WINDOW POST", p.mat, q, 32))


def _windows(s, R, places, high, z):
    """Long dark panes in the hull's side: [(from, to)]; ``z`` = their middle below the deck's edge."""
    for a, b in places:
        n = 7
        top, low = [], []
        for d in np.linspace(a, b, n):
            _y, e = _at(R, d)
            f = min(1, 6 * min(d - a, b - d) / (b - a) + .35)
            for q, out in ((z - high / 2 * f, top), (z + high / 2 * f, low)):
                k = int(np.argmin(np.abs(R[:, 0, 0] - d)))
                half = R[k][:(R.shape[1] + 1) // 2]
                y = float(np.interp(e - q, half[::-1, 2], half[::-1, 1]))
                out.append((s.x(d), y + .006, e - q))
        P = np.array(top + low)
        i = np.arange(n - 1)
        T = np.concatenate([np.stack([i, i + 1, n + i + 1], 1), np.stack([i, n + i + 1, n + i], 1)])
        if np.cross(P[T[0, 1]] - P[T[0, 0]], P[T[0, 2]] - P[T[0, 0]])[1] < 0:
            T = T[:, ::-1]
        s.add(Part("HULL WINDOW", "frit", P, T, vertex_normals(P, T)), both=True)


def _wrap(s, R, ridge, mat="plate_white"):
    """Shrunk foil or a cover over everything on deck: from the edge to a ridge [(d, z)]."""
    n = s.v.pick(9, 7, 4)
    rings = []
    ds = np.linspace(.02 * R[-1, 0, 0], R[-1, 0, 0] + .03, s.v.pick(48, 30, 8))
    for d in ds:
        y, z = _at(R, d)
        h = max(.10, float(np.interp(d, *zip(*ridge))) - z)
        a = np.linspace(0, np.pi / 2, n)
        half = np.column_stack([(y + .015) * np.cos(a) ** .55, z - .16 + (h + .16) * np.sin(a) ** 1.15])
        half[0] = [y + .015, z - .20]
        ring = np.vstack([half, (half * [-1, 1])[::-1][1:]])
        rings.append(np.column_stack([np.full(len(ring), s.x(d)), ring]))
    s.add(loft("BOAT COVER", mat, rings, angle=50))
    if s.near:
        for f in np.linspace(.16, .95, 7):
            k = int(f * (len(rings) - 1))
            Q = rings[k] + [0, 0, .004]
            s.tube("COVER BATTEN", "tape", [(-p[0], p[1], p[2]) for p in Q[1:-1]], .012, 4)
        s.tube("COVER EDGE", "tape", [(p[0], p[1] + .018, p[2] - .17) for p in _edge(R)], .010, 4, both=True)


def _outdrives(s, L, z, ys):
    for y in ys:
        s.side_plate("OUTDRIVE", "grey", [(L - .02, z + .50), (L + .28, z + .55), (L + .42, z + .40), (L + .34, z + .10), (L + .46, z + .02), (L + .30, z - .04), (L + .20, z + .16), (L + .02, z + .18)], (y - .07, y + .07), both=False, bevel=.02 if s.near else 0)
        if s.near:
            for k in range(3):
                a = 2 * math.pi * k / 3
                s.add(rbox("PROPELLER", "stainless", (.02, .11, .19), (0, 0, .12), .005, 1).moved(np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]]), (s.x(L + .46), y, z + .10)))
            s.tube("PROPELLER HUB", "stainless", [(L + .36, y, z + .10), (L + .52, y, z + .10)], .045, 12)


def _cleats(s, R, ds):
    for d in ds if s.near else ():
        y, z = _at(R, d)
        s.tube("CLEAT", "stainless", [(d - .10, y - .09, z + .045), (d + .10, y - .09, z + .045)], .014, 6, both=True)
        s.box("CLEAT FOOT", "stainless", (d - .03, d + .03), (y - .105, y - .075), (z, z + .04), .003, both=True)


def _low(R, L, look):
    """The floor of a work boat's deck, behind its bulwark."""
    a, b = (.57, .97) if look != "rear" else (.20, .53)
    return min(_at(R, a * L)[1], _at(R, b * L)[1]) - .38


# --------------------------------------------------------------------------------------------- four boats
def motor(v):
    s = Bench(v, zone=0)
    L, B = _long(v, 11.0), _wide(v, "motor")
    a0 = .47 if v.look == "open" else .705
    wells = ((a0, .985, B / 2 * .74, SUNK),) if v.cover != "on" else ()
    R, w = _hull(s, "motor", L, B, v.colour, water=.050, wells=wells)
    e = lambda f: _at(R, f * L)                                       # noqa: E731
    fly = v.look == "fly"
    zd = e(.62)[1]
    top = zd + 1.12
    if v.cover == "on":
        _wrap(s, R, [(0, e(.02)[1] + .05), (.24 * L, e(.24)[1] + .30), (.45 * L, top), (.62 * L, top + .02), (.80 * L, top - .05), (L, zd + .45)])
    else:
        y = B / 2 * .72
        s.add(_house(s, "FOREDECK", "plate_white", [(.10 * L, .10, .06, e(.1)[1] - .10, e(.1)[1] + .02), (.20 * L, e(.2)[0] * .66, e(.2)[0] * .5, e(.2)[1] - .10, e(.2)[1] + .16), (.36 * L, y * .98, y * .84, zd - .1, e(.36)[1] + .26), (.42 * L, y, y * .86, zd - .1, e(.4)[1] + .24)]))
        rows = [(.325 * L, y * .82, y * .74, zd - .05, e(.33)[1] + .24), (.36 * L, y * .92, y * .78, zd - .05, zd + .48), (.445 * L, y, y * .80, zd - .05, top - .09), (.50 * L, y, y * .80, zd - .05, top), (.70 * L, y, y * .80, zd - .05, top + .02)]
        if v.look == "open":
            rows = rows[:3] + [(.455 * L, y, y * .8, zd - .05, top - .08)]
        _glazed(s, _house(s, "HOUSE", "plate_white", rows), e(.36)[1] + .28, top - .15, (.47 * L, .585 * L) if v.look != "open" else ())
        # the open part behind: benches, helm, coamings
        zc = min(e(a0)[1], e(.985)[1]) - SUNK                         # the cockpit's floor
        s.box("COCKPIT FLOOR", "plywood", (a0 * L + .01, .985 * L - .01), (-B * .368, B * .368), (zc, zc + .012), 0, 0)
        for a, b, y0, y1, h in ((L - .85, L - .28, -y * .8, y * .55, .42), (.76 * L, L - .9, -y + .02, -y + .50, .42)):
            s.box("SEAT", "plate_white", (a, b), (y0, y1), (zc, zc + h - .12), .03, 2 if s.near else 0)
            s.box("SEAT CUSHION", "trim", (a + .01, b - .01), (y0 + .01, y1 - .01), (zc + h - .12, zc + h), .035, 3 if s.near else 0)
        s.box("SEAT BACK", "trim", (L - .32, L - .20), (-y * .8, y * .55), (zc + .38, zc + .74), .04, 3 if s.near else 0)
        if v.look == "open":
            s.box("HELM", "plate_white", (.47 * L, .53 * L), (.05, y - .1), (zc, zc + 1.15), .05, 2)
            s.box("SEAT", "trim", (.56 * L, .60 * L), (.15, y - .15), (zc, zc + 1.0), .05, 2)
            arch = [(.80 * L, y + .02, zd), (.77 * L, y * .96, zd + .85), (.755 * L, y * .8, zd + 1.12), (.755 * L, -y * .8, zd + 1.12), (.77 * L, -y * .96, zd + .85), (.80 * L, -y - .02, zd)]
            s.tube("ARCH", "stainless", arch, .040, v.pick(14, 10, 5))
        if fly:
            z = top + .02
            s.box("FLY DECK", "plate_white", (.45 * L, .84 * L), (-y * .92, y * .92), (z - .02, z + .07), .03, 2)
            s.add(_house(s, "FLY FRONT", "plate_white", [(.455 * L, y * .60, y * .50, z + .05, z + .10), (.50 * L, y * .84, y * .80, z + .05, z + .46), (.53 * L, y * .86, y * .83, z + .05, z + .48)]))
            s.side_plate("FLY SIDE", "plate_white", [(.50 * L, z + .06), (.82 * L, z + .06), (.80 * L, z + .30), (.52 * L, z + .46)], (y * .83, y * .87))
            s.add(_house(s, "FLY SCREEN", "smoke", [(.482 * L, y * .66, y * .62, z + .34, z + .40), (.515 * L, y * .74, y * .70, z + .34, z + .70), (.518 * L, y * .74, y * .70, z + .34, z + .705)]))
            for a, y0, y1 in ((.58 * L, .10, y * .70), (.70 * L, -y * .72, y * .72)):
                s.box("SEAT", "trim", (a, a + .5), (y0, y1), (z + .06, z + .42), .06, 3 if s.near else 0)
                s.box("SEAT BACK", "trim", (a + .42, a + .54), (y0, y1), (z + .36, z + .70), .05, 3 if s.near else 0)
            for y0 in (y * .84, -y * .84):
                s.tube("FLY POST", "plate_white", [(.83 * L, y0, zd), (.815 * L, y0, z)], .035, v.pick(12, 8, 5))
        if s.near:
            s.tube("RADAR ARCH", "plate_white", [(.70 * L if fly else .665 * L, .0, top + (.45 if fly else .02)), (.70 * L if fly else .67 * L, 0, top + (.62 if fly else .22))], .05, 12)
            s.add(revolve("RADAR", "plate_white", [(0, 0), (.22, .0), (.24, .05), (.20, .13), (0, .16)], 24, "z").moved(t=(s.x(.70 * L if fly else .67 * L), 0, top + (.60 if fly else .20))))
        _rail(s, _edge(R, .02, .50), .52, 1.0)
    s.tube("RUB RAIL", "stainless", _edge(R, 0, 1, .008, -.035), .018, v.pick(8, 6, 4), both=True)
    if s.near:
        _windows(s, R, ((.24 * L, .33 * L), (.36 * L, .50 * L)) if L > 8.4 else ((.27 * L, .38 * L),), .20, .36)
        _cleats(s, R, (.09 * L, .55 * L, .94 * L))
        s.tube("ANCHOR", "stainless", [(.02, 0, e(0)[1] + .02), (-.08, 0, e(0)[1] - .10), (.10, 0, e(0)[1] - .38)], .022, 8)
    zk = .42 * w
    s.box("BATHING PLATFORM", "plywood", (L - .02, L + .62), (-B * .42, B * .42), (w + .10, w + .15), .02, 1)
    s.box("PLATFORM EDGE", "plate_white", (L - .02, L + .64), (-B * .43, B * .43), (w + .05, w + .105), .02, 1)
    _outdrives(s, L, zk + .02, (-.42, .42) if L > 7.5 else (0,))
    far = [(L * .10, L, B / 2 * .72, w * .7, zd), (L * .33, L * .72, B * .34, zd, top)] if v.cover != "on" else [(L * .1, L, B / 2 * .72, w * .7, zd), (L * .25, L, B * .32, zd, top)]
    return s.ready(far)


def sail(v):
    s = Bench(v)
    L, B = _long(v, 11.0), _wide(v, "sail")
    drop = S.draught(L)
    R, w = _hull(s, "sail", L, B, v.colour, drop, .043, wells=((.67, .965, B / 2 * .32, .42),) if v.cover != "on" else ())
    for name, rings in (("FIN", S.fin_rings(L, v.pick(24, 16, 6))), ("BULB", S.bulb_rings(L, v.pick(20, 14, 6), v.pick(13, 9, 5)))):
        V, T = S.closed(rings)
        s.add(part(name, UNDER, V * [-1, 1, 1], T[:, ::-1], 35))
        q = s.m.parts[-1]
        if np.einsum("ij,ij->i", q.V[q.T[:, 0]] - q.V.mean(0), np.cross(q.V[q.T[:, 1]] - q.V[q.T[:, 0]], q.V[q.T[:, 2]] - q.V[q.T[:, 0]])).sum() < 0:
            q.T, q.N = q.T[:, ::-1], -q.N
    e = lambda f: _at(R, f * L)                                       # noqa: E731
    # the rudder
    z1 = drop + .030 * L
    s.side_plate("RUDDER", UNDER, [(.875 * L, z1 + .06), (.945 * L, z1 + .10), (.935 * L, .34 * drop), (.885 * L, .34 * drop)], (-.035, .035), both=False, bevel=.018 if s.near else 0)
    zd = e(.5)[1]
    if v.cover == "on":
        _wrap(s, R, [(0, e(.02)[1] + .05), (.25 * L, zd + .32), (.5 * L, zd + .56), (.75 * L, zd + .52), (L, zd + .36)])
    else:
        y = B / 2 * .56
        p = _house(s, "HOUSE", "plate_white", [(.27 * L, y * .42, y * .34, zd - .10, zd + .03), (.33 * L, y * .72, y * .62, zd - .10, zd + .20), (.44 * L, y * .98, y * .84, zd - .10, zd + .33), (.60 * L, y, y * .86, zd - .10, zd + .40), (.655 * L, y, y * .86, zd - .10, zd + .40)], .10)
        _glazed(s, p, zd + .13, zd + .25, (.45 * L, .53 * L), .38 * L, .625 * L)
        s.box("COCKPIT FLOOR", "plywood", (.675 * L, .96 * L), (-B * .158, B * .158), (min(e(.67)[1], e(.965)[1]) - .42, min(e(.67)[1], e(.965)[1]) - .408), 0, 0)
        for sg in (1, -1):
            s.box("COAMING", "plate_white", (.655 * L, .92 * L), sorted((sg * y * .62, sg * y * .98)), (zd - .02, zd + .30), .06, 3 if s.near else 0)
        s.box("SPRAY HOOD", "gloss", (.61 * L, .68 * L), (-y * .80, y * .80), (zd + .38, zd + .74), .14, 4 if s.near else 0)
        if s.near:
            for sg in (1, -1):
                s.add(revolve("STEERING WHEEL", "stainless", [(.40, -.012), (.425, -.012), (.425, .012), (.40, .012)], 28, "x", closed=True).moved(t=(s.x(.855 * L), sg * y * .36, zd + .62)))
                s.box("WHEEL STAND", "plate_white", (.835 * L, .85 * L), sorted((sg * y * .36 - .08, sg * y * .36 + .08)), (zd - .36, zd + .78), .02)
                for q in (.62 * L, .72 * L):
                    s.add(revolve("WINCH", "chrome", [(0, 0), (.07, 0), (.05, .06), (.065, .13), (0, .13)], 18, "z").moved(t=(s.x(q), sg * y * .80, zd + (.30 if q > .655 * L else .40))))
            for q in (.30, .37, .52):
                s.box("HATCH", "frit", (q * L, q * L + .42), (-.21, .21), (np.interp(q, [.27, .33, .44, .60], [zd + .03, zd + .20, zd + .33, zd + .40]) - .01, np.interp(q, [.27, .33, .44, .60], [zd + .03, zd + .20, zd + .33, zd + .40]) + .025), .02)
        _rail(s, _edge(R, .01, .13), .55, .8)
        _rail(s, _edge(R, .88, 1.0), .55, .6)
        if s.near:                                                    # the wires between the two, on posts
            _rail(s, _edge(R, .13, .88), .55, 1.9, .005)
    # the mast laid on deck on two trestles, its boom beside it
    zt = zd + (.98 if v.cover != "on" else .72)
    if v.mast == "deck":
        m0, m1 = -.02, L + .90
        sec = np.linspace(0, 2 * np.pi, v.pick(20, 12, 6), endpoint=False)
        s.add(loft("MAST", "alu", [np.column_stack([np.full(len(sec), s.x(d)), .055 * np.cos(sec), zt + .085 * np.sin(sec)]) for d in (m0, m1)]))
        for d, b in ((.12 * L, e(.12)[1]), (.93 * L, zd)) + (((.50 * L, zd + .30),) if s.near else ()):
            for sg in (1, -1):
                s.tube("MAST TRESTLE", "wood", [(d - .02, sg * .34, b), (d, sg * .05, zt - .09)], .028, 6)
            s.box("MAST PAD", "rubber", (d - .06, d + .06), (-.10, .10), (zt - .115, zt - .082), .006)
        if s.near:
            for q in (.36 * L, .60 * L):                              # the spreaders, folded along it
                s.tube("SPREADER", "alu", [(q, .055, zt), (q + .85, .13, zt + .02)], .016, 6, both=True)
            for k in range(6):
                a = k * 1.05
                s.tube("RIGGING", "steel", [(m0 + .1, .07 * math.cos(a), zt + .10 * math.sin(a)), (m1 - .1, .07 * math.cos(a), zt + .10 * math.sin(a))], .005, 4)
            for d in np.arange(.8, L, 1.4):
                s.box("MAST TIE", "tape", (d - .02, d + .02), (-.082, .082), (zt - .11, zt + .11), .02, 1)
            s.box("RED FLAG", "red_hose", (m1 - .02, m1 + .0), (-.15, .15), (zt - .42, zt - .10), 0, 0)
    s.tube("RUB RAIL", "black", _edge(R, 0, 1, .004, -.05), .012, v.pick(8, 6, 4), both=True)
    if s.near:
        _windows(s, R, ((.36 * L, .43 * L), (.52 * L, .60 * L)), .13, .34)
        _cleats(s, R, (.07 * L, .5 * L, .95 * L))
    fr = S.fin(L)[0][0]
    return s.ready([(L * .08, L, B / 2 * .66, drop + .02 * L, zd), (L * .30, L * .66, B * .26, zd, zd + .4), (fr[1], fr[2], .06, 0, drop)])


@lru_cache(2)
def _helm(level):
    from ...boats import spec as boats
    d = boats.design("rib_console")
    m = d.make(boats.new(d.kind, design="rib_console"), level)
    return tuple(p for p in m.parts if p.name.startswith(("HOUSE", "JOCKEY", "WHEEL", "THROTTLE", "WINDSCREEN", "SCREEN")))


def rib(v):
    s = Bench(v)
    L, B = _long(v, 8.0), _wide(v, "rib")
    R, w = _hull(s, "rib", L, B - .82, v.colour, water=.040, stripe=False, wells=((.20, .97, (B - .82) / 2 * .80, .30),))
    look = {"orange": "orange_plate", "black": "rubber", "grey": "grey"}[v.tube]
    n = v.pick(22, 14, 6)
    r = .27
    pts = [(-.12, 0.0, _at(R, 0)[1] + .10), *((d, y + .14, z + .08) for d, y, z in _edge(R, .10, 1.0))]
    pts += [(pts[-1][0] + .30, pts[-1][1], pts[-1][2])]
    s.tube("AIR TUBE", look, pts, r, n, both=True)
    if s.near:
        s.add(revolve("TUBE END", look, [(0, 0), (.05, .0), (r * .7, .10), (r, .32), (r, .33), (0, .33)], n, "x").moved(np.diag([1, 1, 1]), (s.x(pts[-1][0]) - .30, pts[-1][1], pts[-1][2])), both=True)
        for q in np.linspace(.12, .95, 7):
            y, z = _at(R, q * L)
            s.tube("TUBE BAND", "black", [(q * L - .015, y + .14, z + .08), (q * L + .015, y + .14, z + .08)], r + .006, n, both=True)
        s.tube("GRAB LINE", "black", [(d, y + .14 + math.sqrt((r + .012) ** 2 - (.03 if k % 2 else .08) ** 2), z + (.11 if k % 2 else .16)) for k, (d, y, z) in enumerate(_edge(R, .15, .97))], .010, 5, both=True)
    zd = min(_at(R, .20 * L)[1], _at(R, .97 * L)[1]) - .30
    s.box("DECK", "grey", (.201 * L, .969 * L), (-(B - .82) * .398, (B - .82) * .398), (zd, zd + .008), 0, 0) if s.near else None
    # Keep the hull the bunks were fitted to. Set the library helm on its sole.
    for q in _helm("near" if s.near else "light"):
        p = q.moved(t=(-.45 * L, 0, zd + .008 - .26), node="body")
        p.mat = {"house": "plate_white", "white": "plate_white", "seat": "black", "rail": "stainless",
                 "screen": "dark", "clear": "smoke"}.get(p.mat, p.mat)
        p.lamp = ""
        s.add(p)
    a = .86 * L
    s.tube("ARCH", "stainless", [(a - .1, .62, zd), (a, .60, zd + 1.25), (a + .05, .45, zd + 1.42), (a + .05, -.45, zd + 1.42), (a, -.60, zd + 1.25), (a - .1, -.62, zd)], .030, v.pick(14, 8, 5))
    if s.near:
        s.add(revolve("RADAR", "plate_white", [(0, 0), (.20, .0), (.22, .05), (.18, .13), (0, .16)], 24, "z").moved(t=(s.x(a + .05), 0, zd + 1.45)))
        s.tube("LAMP MAST", "stainless", [(a + .05, .32, zd + 1.42), (a + .05, .32, zd + 1.95)], .014, 8)
    if v.engines == "outboard":
        for y in (-.36, .36) if L > 6.8 else (0,):
            s.box("ENGINE COWL", "gloss", (L + .02, L + .52), (y - .18, y + .18), (zd + .46, zd + .98), .10, 4 if s.near else 0)
            s.side_plate("ENGINE LEG", "gloss", [(L - .02, zd + .50), (L + .40, zd + .50), (L + .50, zd - .06), (L + .70, zd - .14), (L + .68, zd - .24), (L + .40, zd - .26), (L + .20, zd + .10), (L - .02, zd + .16)], (y - .05, y + .05), both=False, bevel=.015 if s.near else 0)
    else:
        _outdrives(s, L, w * .5, (0,))
    return s.ready([(0.3, L + .3, B / 2 * .86, zd - .2, zd + .35), (.4 * L, .8 * L, .34, zd, zd + 1.0)])


def work(v):
    s = Bench(v)
    L, B = _long(v, 9.0), _wide(v, "work")
    R, w = _hull(s, "work", L, B, v.colour, water=.055, wells=((.57, .97, B / 2 * .84, .38),) if v.look != "rear" else ((.20, .53, B / 2 * .72, .38),))
    e = lambda f: _at(R, f * L)                                       # noqa: E731
    zd = e(.65)[1] - .30
    s.tube("FENDER", "rubber", _edge(R, 0, 1, .03, -.06), .095, v.pick(16, 10, 5), both=True)
    s.tube("FENDER", "rubber", _edge(R, .30, 1, .03, -.42), .060, v.pick(12, 8, 5), both=True)
    s.box("BOW FENDER", "rubber", (-.10, .10), (-.26, .26), (e(0)[1] - .50, e(0)[1] + .0), .08, 3 if s.near else 0)
    y = B / 2 * .66
    z0, z1 = e(.3)[1] - .05, e(.3)[1] + 1.55
    d0, d1 = .23 * L, .55 * L
    if v.look == "rear":
        d0, d1 = .55 * L, .85 * L
        z0, z1 = zd, zd + 2.05
    p = _house(s, "HOUSE", "plate_white", [(d0, y * .86, y * .80, z0, z1 - .85), (d0 + .12, y, y * .90, z0, z1 - .04), (d0 + .30, y, y * .90, z0, z1), (d1, y, y * .90, z0, z1)], .10)
    _glazed(s, p, z1 - .84, z1 - .20, (d0 + .20, (d0 + d1) / 2, d1 - .12))
    s.box("HOUSE ROOF", "plate_white", (d0 - .05, d1 + .10), (-y * .98, y * .98), (z1 - .02, z1 + .05), .02, 1)
    f0, f1, k, f = (.57, .97, .84, _low(R, L, v.look)) if v.look != "rear" else (.20, .53, .72, _low(R, L, v.look))
    k = _within(R, L, f0, f1, B / 2 * k, f) - .003
    s.box("DECK", "grey", (f0 * L + .01, f1 * L - .01), (-k, k), (f, f + .008), 0, 0)
    m = (d0 + d1) / 2
    s.tube("MAST", "plate_white", [(m, 0, z1), (m + .10, 0, z1 + .85)], .04, v.pick(14, 8, 5))
    if s.near:
        s.add(revolve("RADAR", "plate_white", [(0, 0), (.24, .0), (.26, .05), (.22, .13), (0, .16)], 24, "z").moved(t=(s.x(m - .35), 0, z1 + .05)))
        for q, b in ((m + .09, "lens_white"), (m + .06, "lens_red")):
            s.tube("MAST LAMP", b, [(q, 0, z1 + (.86 if b == "lens_white" else .5)), (q, 0, z1 + (.96 if b == "lens_white" else .58))], .045, 12)
        s.box("DOOR", "grey", (d1 - .001, d1 + .02), (-.36, .30), (z0 + .02, z1 - .15), .03) if v.look != "rear" else None
        s.box("DOOR WINDOW", "frit", (d1 + .018, d1 + .024), (-.25, .19), (z1 - .85, z1 - .30), .05) if v.look != "rear" else None
        for q in np.linspace(.35, .92, 5):                            # tyres along the side
            yy, zz = e(q)
            s.add(revolve("TYRE FENDER", "rubber", [(.13, -.06), (.20, -.075), (.26, -.05), (.26, .05), (.20, .075), (.13, .06)], 22, "y", closed=True).moved(t=(s.x(q * L), yy + .20, zz - .30)), both=True)
        _cleats(s, R, (.10 * L, .95 * L))
    _rail(s, _edge(R, .60 if v.look != "rear" else .06, .99 if v.look != "rear" else .5), .85, 1.2, .021)
    if v.look != "rear":                                              # a small crane on the working deck
        a, zc = .74 * L, _low(R, L, v.look)
        s.tube("DECK CRANE", "yellow_hose", [(a, -.5, zc), (a, -.5, zc + 1.30)], .085, v.pick(18, 12, 6))
        s.box("DECK CRANE", "yellow_hose", (a - .08, a + 1.35), (-.58, -.42), (zc + 1.10, zc + 1.26), .02)
        s.tube("CRANE RAM", "chrome", [(a + .06, -.5, zc + .55), (a + .75, -.5, zc + 1.12)], .035, v.pick(12, 8, 4))
    s.box("STERN ROLLER", "steel", (L - .12, L + .02), (-.45, .45), (e(1)[1] - .02, e(1)[1] + .10), .03, 1)
    s.side_plate("RUDDER", UNDER, [(L - .08, w * .95), (L + .14, w * .95), (L + .14, .10), (L - .08, .14)], (-.03, .03), both=False)
    return s.ready([(.05 * L, L, B / 2 * .84, w * .5, e(.6)[1]), (d0, d1, y, z0, z1)])


# --------------------------------------------------------------------------------------------- the list
_BEAM = {"motor": lambda L: .205 * L + 1.02, "sail": lambda L: .21 * L + 1.25, "rib": lambda L: .15 * L + 1.45, "work": lambda L: .19 * L + 1.45}


def _long(v, usual):
    return float(_got(v, "length") or usual)


def _wide(v, kind):
    L = _long(v, USUAL[kind])
    return float(_got(v, "width") or round(_BEAM[kind](L) * 20) / 20)


def _got(v, name):
    return v.get(name) if isinstance(v, dict) else getattr(v, name)


USUAL = {"motor": 11.0, "sail": 11.0, "rib": 8.0, "work": 9.0}
_DECK = {"motor": lambda v, L: (.12 * L + 1.42 + (.72 if v.look == "fly" and v.cover == "off" else 0)), "sail": lambda v, L: S.draught(L) + .151 * L + (1.10 if v.mast == "deck" else .75),
         "rib": lambda v, L: .075 * L + 2.38, "work": lambda v, L: .12 * L + .55 + (2.42 if v.look == "wheelhouse" else 2.6)}
_SIDES = {"work": .56}                    # its tyres, both sides
_BEHIND = {"motor": .64, "sail": .90, "rib": .74, "work": .16}
_MASS = {"motor": lambda L, B: .0170 * L * L * B, "sail": lambda L, B: .0135 * L * L * B, "rib": lambda L, B: .0095 * L * L * B, "work": lambda L, B: .022 * L * L * B}
_COLOUR = Field("colour", "Hull", (Option("white", "White", 3), Option("dark", "Dark", 1), Option("grey", "Grey", 1), Option("trailer", "As the trailer", 1)))
_COVER = Field("cover", "Cover", (Option("off", "None", 2), Option("on", "Wrapped for the road", 1)))
_NEEDS = (("keel", "A boat stands on its keel: it needs a frame that carries it, with arms or bunks"), ("holds", "A boat does not stand by itself: it needs arms with pads or bunks"))


def _boat(kind, label, make, lengths, widths, looks, weight, gives=()):
    return Load(f"boat_{kind}", label, make, weight=weight, on="keel", fields=(Number("length", "Length of the boat", *lengths, .1), Number("width", "Width of the boat", *widths, .05), *looks, _COLOUR),
                hull=lambda own: (kind, float(own.get("length") or USUAL[kind]), _hull_beam(kind, _wide(own, kind))), size=lambda v: (round(_long(v, USUAL[kind]) + _BEHIND[kind], 4), _wide(v, kind) + _SIDES.get(kind, 0.0), _DECK[kind](v, _long(v, USUAL[kind]))), mass=lambda v: round(_MASS[kind](_long(v, USUAL[kind]), _wide(v, kind)) * 2) / 2, needs=_NEEDS, gives=gives)


def _hull_beam(kind, B):
    return round(B - .82, 3) if kind == "rib" else round(B, 3)


def given(i: str, label: str, points, triangles, tonnes: float, make=None) -> Load:
    """Any hull as a load that can be chosen: ``points`` (n, 3) with the bow at the lowest x and z up, ``triangles``. The keel's blocks, arms and bunks fit
    themselves to it. ``make(v)`` draws the whole boat; without it the hull alone is drawn. Metres and tonnes; the same ``i`` again takes its place."""
    P = np.asarray(points, float)
    BF.SHAPES[i] = lambda *_size: (P, triangles)
    BF.hull.cache_clear(), BF.held.cache_clear(), BF.keel_at.cache_clear(), BF.lowest.cache_clear(), BF.forward.cache_clear()
    h = BF.hull((i,))

    def bare(v):
        s = Bench(v)
        s.add(part("HULL", "plate_white", h.P * [-1, 1, 1], h.T[:, ::-1], 35))
        return s.ready([(.1 * h.long, h.long, h.half * .8, .2 * h.high, h.high)])
    if SHELF.get("load", i) is not None:
        SHELF.drop("load", i)
    fin = h.stands()[1] - h.stands()[0] < .5 * h.long
    return SHELF.add(Load(i, label, make or bare, weight=0, on="keel", hull=lambda own: (i,), size=lambda v: (h.long, 2 * h.half, h.high), mass=tonnes, needs=_NEEDS, gives=("fin",) if fin else ()))


MODULES = (
    _boat("motor", "Motor yacht", motor, (6.0, 18.0), (2.2, 5.0), (Field("look", "What it is", (Option("cabin", "With a cabin", 3), Option("open", "Open, for sport", 2), Option("fly", "With a flying bridge", 1))), _COVER), 1),
    _boat("sail", "Sailing yacht", sail, (7.0, 18.0), (2.4, 5.0), (Field("mast", "Mast", (Option("deck", "Laid on deck", 3), Option("off", "Goes by itself", 1))), _COVER), 1, ("fin",)),
    _boat("rib", "Inflatable with a hard bottom", rib, (5.0, 11.0), (2.2, 3.5), (Field("tube", "Tubes", (Option("orange", "Orange", 2), Option("black", "Black", 1), Option("grey", "Grey", 2))),
          Field("engines", "Engines", (Option("outboard", "Outboard", 2), Option("inboard", "Inboard", 1)))), .8),
    _boat("work", "Work boat", work, (6.5, 13.0), (2.5, 4.6), (Field("look", "House", (Option("wheelhouse", "At the front", 2), Option("rear", "At the rear", 1))),), .6),
)
