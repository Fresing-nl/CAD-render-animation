"""Made-up boats to try the yard with (task 0900a; no Blender): closed hulls for the tests and the pictures, and the plain one a set of numbers gives.
x forward from the middle, y to port, z up from her waterline. ``dressed(name)`` = the same as ``Part``s with a simple deck and house."""
from __future__ import annotations

import math

import numpy as np

from ..vehicles.kit import TOP, part, plate, rbox, rounded, solid, tube, weld


def _close(rings):
    """Rings from one deck edge under the keel to the other, stern to bow -> a closed body with transom and flat deck."""
    R = np.asarray(rings, float)
    n, m = R.shape[:2]
    V, T = R.reshape(-1, 3), []
    for i in range(n - 1):
        for j in range(m):
            a, b, c, d = i * m + j, (i + 1) * m + j, (i + 1) * m + (j + 1) % m, i * m + (j + 1) % m
            T += [(a, b, c), (a, c, d)]
    for i, turn in ((0, 1), (n - 1, -1)):
        for j in range(1, m - 1):
            t = (i * m, i * m + j, i * m + j + 1)
            T.append(t if turn > 0 else t[::-1])
    V, T = weld(V, np.array(T), 1e-6)
    c = np.cross(V[T[:, 1]], V[T[:, 2]])
    if np.einsum("ij,ij->i", V[T[:, 0]], c).sum() < 0:
        T = T[:, ::-1]
    return V, T


def round_hull(length, beam, draught, high, full=4.0, fore=.32, aft=.24, rake=.08, cut=.45, n=61, m=33, stern=.72):
    """A round-bilge hull: ``full`` = how square her middle is (2 = a half circle), ``fore`` / ``aft`` = the share of her length that runs in to bow and
    stern, ``cut`` = how far the keel rises there (share of the draught)."""
    rings = []
    for s in np.linspace(0, 1, n) ** 1.0:
        a = min(1.0, max(0.0, (aft - s) / aft))
        f = min(1.0, max(0.0, (s - 1 + fore) / fore))
        wide = 1 - (1 - stern) * a ** 2
        kz = -draught * (1 - cut * a ** 1.8 * 1.15 - .16 * f ** 4)
        ring = []
        for u in np.linspace(-1, 1, m):                                       # deck edge starboard … keel … deck edge port
            t = abs(u)
            if t < .78:                                                       # under water and up to it: a super-ellipse
                g = t / .78 * math.pi / 2
                y, z = math.sin(g) ** (2 / full), math.cos(g) ** (2 / full)
                z = kz * z
            else:
                y, z = 1.0, high * (t - .78) / .22
            up = min(1.0, max(0.0, (z - kz) / (high - kz)))
            nar = (1 - f ** (1.7 + 1.6 * up)) if f else 1.0                   # the bow: finer low down
            y = y * nar * wide * beam / 2
            x = -length / 2 + length * s
            if f:
                x -= rake * length * (1 - up) * f ** 2
            ring.append((x, math.copysign(max(y, .0), u) if u else 0.0, z + (.35 * high * f ** 2 if z >= 0 else 0) * (z / high if z > 0 else 0)))
        rings.append(ring)
    return _close(rings)


def plain(length, beam, draught):
    big = length > 28
    return round_hull(length, beam, draught, max(.5, draught * .75 + .35), 7.0 if big else 3.2, cut=.30 if big else .4)


def vee(length=6.8, beam=2.45, draught=.42, high=.78, dead=19.0, n=41):
    """A planing motor boat: sharp keel, chine, flared bow."""
    rings, t = [], math.tan(math.radians(dead))
    for s in np.linspace(0, 1, n):
        f = max(0.0, (s - .42) / .58)
        half = beam / 2 * (1 - .06 * (1 - s)) * (1 - f ** 2.6)
        ch = half * (.86 - .22 * f)
        zk = -draught + (draught + high * .62) * f ** 3.4
        zc = min(zk + ch * t * (1 + 1.5 * f), high * .8)
        zs = high + .30 * f ** 1.6
        x = -length / 2 + length * s
        port = [(0.0, zk), (ch * .5, zk + (zc - zk) * .46), (ch, zc), (ch + .035 * min(1, half), zc + .004), ((ch + half) / 2 + .02, (zc + zs) / 2), (half, zs)]
        rings.append([(x, -y, z) for y, z in port[:0:-1]] + [(x, y, z) for y, z in port])
    return _close(rings)


def _fin(x0, x1, x2, x3, z0, z1, wide):
    """A keel or rudder blade: root x0 … x1 at z0, tip x2 … x3 at z1."""
    u = np.linspace(0, 1, 13)
    th = wide / 2 * 2.6 * (np.sqrt(u) * .9 - u * .9 + .25 * u * (1 - u)) * 1.0
    prof = [(1 - a, h) for a, h in zip(u, th)] + [(1 - a, -h) for a, h in zip(u[-2:0:-1], th[-2:0:-1])]
    rings = [[((a + (b - a) * p), h, z) for p, h in prof] for a, b, z in ((x0, x1, z0), (x2, x3, z1))]
    return _close(rings)


def hull(name):
    """(points, triangles) of one closed hull: ``motor`` 6.8 m · ``cruiser`` 11 m · ``yacht`` 11.5 m with a fin · ``coaster`` 82 m."""
    if name == "motor":
        return vee()
    if name == "cruiser":
        return vee(11.0, 3.6, .75, 1.35, 15.0)
    if name == "coaster":
        return round_hull(82.0, 13.2, 4.6, 3.6, 9.0, .22, .20, .05, .55, 91, 41)
    if name == "yacht":
        import manifold3d as m3
        V, T = round_hull(11.5, 3.75, .55, 1.15, 2.05, .62, .5, .05, .85, 61, 33, .62)
        M = [m3.Manifold(m3.Mesh(v.astype(np.float32), t.astype(np.uint32))) for v, t in
             ((V, T), _fin(-.55, 1.35, -.35, 1.10, -.40, -1.72, .20), _fin(-4.75, -4.15, -4.65, -4.22, -.02, -1.35, .07))]
        bulb = m3.Manifold.sphere(1.0, 32).scale([.95, .17, .15]).translate([.38, 0, -1.76])
        got = m3.Manifold.batch_boolean([*M, bulb], m3.OpType.Add).to_mesh64()
        return weld(np.asarray(got.vert_properties)[:, :3], np.asarray(got.tri_verts, int), 1e-5)
    raise KeyError(name)


NAMES = ("motor", "cruiser", "yacht", "coaster")


def _paint(name, V, T, bands):
    """The hull cut into paints by height: ``bands`` = [(up to z, material)]."""
    import manifold3d as m3
    M = m3.Manifold(m3.Mesh(V.astype(np.float32), T.astype(np.uint32)))
    out, lo = [], -99.0
    b = 2 * np.abs(V).max()
    for hi, mat in bands:
        S = m3.CrossSection([np.array([(-b, -b), (b, -b), (b, b), (-b, b)])]).extrude(hi - lo).translate([0, 0, lo])
        q = M ^ S
        if not q.is_empty():
            p = solid(f"{name} {mat}", mat, q, 32)
            mid = p.V[p.T].mean(1)
            inside = (np.abs(p.N[p.T][:, 0, 2]) > .999) & ((np.abs(mid[:, 2] - hi) < 1e-4) & (hi < 90) | (np.abs(mid[:, 2] - lo) < 1e-4))
            p.T = p.T[~inside]
            out.append(p)
        lo = hi
    return out


def dressed(name):
    """A simple whole boat for a picture."""
    V, T = hull(name)
    top = V[:, 2].max()
    out = []
    if name in ("motor", "cruiser"):
        k = 1.0 if name == "motor" else 1.5
        L, B, H = np.ptp(V[:, 0]), np.ptp(V[:, 1]), .78 if name == "motor" else 1.35
        out += _paint("HULL", V, T, [(.02, "antifoul"), (.09, "gel_white"), (H * .62, "gel_navy" if name == "cruiser" else "gel_white"), (99, "gel_white")])
        house = lambda P: np.stack([P[:, 0] - (P[:, 2] > 0) * .55 * k * (P[:, 0] > 0), P[:, 1] * (1 - .12 * (P[:, 2] > 0)), P[:, 2]], 1)      # noqa: E731
        out += [rbox("CUDDY", "gel_white", (L * .34, B * .62, .52 * k), (L * .08, 0, H + .24 * k), .09 * k, 3, taper=house),
                rbox("SCREEN", "glass", (L * .20, B * .56, .30 * k), (L * .035, 0, H + .55 * k), .05 * k, 2, taper=house),
                rbox("COCKPIT", "teak", (L * .32, B * .66, .02), (-L * .27, 0, H + .012), .004, 1), rbox("SEAT", "carpet", (.5 * k, B * .6, .34 * k), (-L * .40, 0, H + .17 * k), .05, 2)]
        if name == "motor":
            out += [rbox("OUTBOARD", "black", (.52, .36, .62), (-L / 2 - .30, 0, H + .32), .10, 3), rbox("LEG", "black", (.24, .13, 1.05), (-L / 2 - .24, 0, H - .42), .04, 2)]
        else:
            out += [rbox("FLY", "gel_white", (L * .22, B * .5, .10), (0, 0, H + .95 * k), .04, 2)]
            out += [tube("ROOF POST", "gel_white", [(x * L, s * B * .21, H + .36 * k), (x * L * .92, s * B * .21, H + .93 * k)], .05, 10) for x in (-.09, .08) for s in (1, -1)]
        rail = [(L * (.10 + .36 * t), s * B * .43 * (1 - t ** 3.2), H + .42 * k + .25 * t) for s in (1, -1) for t in np.linspace(0, 1, 9)]
        out += [tube("PULPIT", "steel", rail[:9] + rail[:8:-1], .014 * k, 8)]
        out += [tube("STANCHION", "steel", [p, (p[0], p[1] * .98, H + .1)], .011 * k, 6) for p in rail[::3]]
    elif name == "yacht":
        out += _paint("HULL", V, T, [(.02, "antifoul_blue"), (.08, "gel_navy"), (99, "gel_white")])
        out += [rbox("COACH ROOF", "gel_white", (4.6, 1.9, .42), (.75, 0, 1.28), .14, 3), rbox("ROOF WINDOW", "glass", (3.2, 1.915, .13), (.65, 0, 1.36), .03, 2), rbox("COCKPIT", "teak", (2.6, 1.5, .04), (-3.3, 0, 1.17), .01, 1),
                tube("MAST", "alu", [(1.0, 0, 1.2), (1.0, 0, 9), (1.0, 0, 16.4)], .085, 14), tube("BOOM", "alu", [(.9, 0, 2.5), (-3.9, 0, 2.6)], .065, 10), rbox("SAIL COVER", "gel_navy", (4.4, .26, .32), (-1.6, 0, 2.76), .11, 3),
                *(tube("SPREADER", "alu", [(1.0, -.75, z), (.98, .75, z)], .022, 6) for z in (6.4, 11.4))]
        for a, b in (((5.6, 0, 1.55), (1.0, 0, 16.2)), ((-5.6, 0, 1.2), (1.0, 0, 16.3)), *(((.7, s * 1.6, 1.2), (1.0, s * .75, 6.4)) for s in (1, -1)), *(((1.0, s * .75, 6.4), (1.0, s * .75, 11.4)) for s in (1, -1)),
                     *(((1.0, s * .75, 11.4), (1.0, 0, 16.2)) for s in (1, -1))):
            out.append(tube("STAY", "steel", [a, b], .007, 5))
        out += [tube("LIFE LINE", "steel", [(x, s * 1.78 * math.sqrt(max(0, 1 - (abs(x + .6) / 6.3) ** 3)), 1.78) for x in np.linspace(-5.2, 4.8, 12)], .006, 5) for s in (1, -1)]
    else:
        out += _paint("HULL", V, T, [(-.5, "antifoul"), (.25, "black"), (99, "gel_navy")])
        out += [rbox("HATCH COAMING", "red", (48, 9.6, 1.6), (4, 0, 4.4), .06, 1), rbox("HOUSE", "gel_white", (10, 11.4, 9.0), (-32, 0, 7.9), .12, 2), rbox("BRIDGE", "glass", (8.4, 11.45, .9), (-31.1, 0, 11.4), .04, 1),
                rbox("FUNNEL", "gel_navy", (3, 3, 4), (-35.0, 0, 13.6), .5, 3)]
        out += [rbox("HATCH LID", "red", (7.7, 9.9, .35), (-16 + 8 * k, 0, 5.3), .05, 1) for k in range(6)]
    assert top > 0
    return out


__all__ = ["NAMES", "TOP", "dressed", "hull", "part", "plain", "plate", "round_hull", "rounded", "vee"]
