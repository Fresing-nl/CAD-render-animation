"""Wheels of the kit: tyre with tread, steel rim, hub, brake disc. Axle along y, outside +y, centre at the origin."""
from __future__ import annotations

import math

import numpy as np

from .kit import *  # noqa: F401,F403


def tyre(R, w, rim, n=72, near=True, truck=False, block=0.007):
    """``R`` outside radius, ``w`` width, ``rim`` bead radius. Bulged side walls, round shoulders, grooves, shoulder blocks."""
    h = R - rim
    b = w / 2
    side = [(rim - .004, b * .74), (rim + .012, b * .86), (rim + .16 * h, b * .93), (rim + .24 * h, b * .965), (rim + .45 * h, b * 1.0),
            (rim + .66 * h, b * .985), (rim + .80 * h, b * .945)]
    sh = [(R - .085 * h, b * .895), (R - .025 * h, b * .84)]
    tw = b * .80
    if near:
        g, d = (.010, .013) if truck else (.0085, .008)
        ys = [tw * .56, tw * .16] if not truck else [tw * .60, tw * .20]
        tread = []
        for y in ys:
            tread += [(R - .001, y + g / 2 + .001), (R - d, y + g / 2 - .001), (R - d, y - g / 2 + .001), (R - .001, y - g / 2 - .001)]
    else:
        tread = []
    half_ = side + sh + tread
    prof = half_ + [(r, -y) for r, y in half_[::-1]]
    P = np.array(prof)
    k = len(P)
    if not near:
        return revolve("TYRE", "rubber", [(r, -y) for r, y in prof][::1], n, angle=50)
    # rows of points; shoulder rows get blocks: every other pair of segments pressed in
    a = np.arange(n) * 2 * math.pi / n
    V = np.empty((k, n, 3))
    ns = len(side)
    for q, (r, y) in enumerate(P):
        rr = np.full(n, r)
        if q in (ns - 1, ns, ns + 1, k - ns - 2, k - ns - 1, k - ns):
            rr = np.where(np.arange(n) % 4 == 0, r - block * (1.0 if q not in (ns - 1, k - ns) else .35), r)
        V[q] = np.stack([rr * np.cos(a), np.full(n, y), rr * np.sin(a)], 1)
    i = np.arange(n)
    j = (i + 1) % n
    T = []
    for q in range(k - 1):
        a0, b0 = q * n, (q + 1) * n
        T += [np.stack([a0 + i, b0 + j, b0 + i], 1), np.stack([a0 + i, a0 + j, b0 + j], 1)]
    T = np.concatenate(T)
    V = V.reshape(-1, 3)
    c = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    m = V[T].mean(1) * [1, 0, 1]
    if np.einsum("ij,ij->", m, c) < 0:
        T = T[:, ::-1]
    return part("TYRE", "rubber", V, T, 40)


def ring_of(p, count, r, phase=0.0, name=None):
    out = []
    for q in range(count):
        a = phase + 2 * math.pi * q / count
        c, s = math.cos(a), math.sin(a)
        out.append(p.moved([[c, 0, -s], [0, 1, 0], [s, 0, c]], (r * c, 0, r * s)))
    return join(out, name)


def nut(af, h, mat="steel"):
    a = np.radians(np.arange(0, 360, 60) + 30)
    o = np.stack([af / math.sqrt(3) * np.cos(a), af / math.sqrt(3) * np.sin(a)], 1)
    return plate("NUT", mat, o, SIDE, 0, h, 0)


def steel_van(rim, w, near=True):
    """A 16-inch style pressed steel wheel with ten oval holes and a hub cap."""
    b = w / 2 * .80
    n = 32 if near else 12
    barrel = [(rim + .010, b), (rim + .004, b + .003), (rim - .012, b - .012), (rim - .020, b - .034), (rim - .045, b - .055), (rim - .045, -b)]
    out = [revolve("RIM", "rim", barrel, n, angle=45)]
    face = [(rim - .036, b - .052), (rim - .052, b - .040), (rim - .078, b - .028), (rim - .098, b - .036), (.074, b - .062), (.060, b - .062),
            (.060, b - .068), (.074, b - .068), (rim - .098, b - .043), (rim - .078, b - .035), (rim - .056, b - .047), (rim - .042, b - .060)]
    f = revolve("RIM", "rim", face, n, closed=True, angle=50)
    if near:
        M = manifold(f)
        holes = []
        rr = rim - .066
        for q in range(10):
            a = 2 * math.pi * q / 10
            o = rounded([(rr - .011, -.024), (rr + .011, -.027), (rr + .011, .027), (rr - .011, .024)], .010, 2)
            c, s = math.cos(a), math.sin(a)
            holes.append(o @ np.array([[c, s], [-s, c]]))
        for h in holes:
            M = M - prism(cross(h), SIDE, b - .15, b + .05)
        f = solid("RIM", "rim", M, 40)
    out.append(f)
    out.append(revolve("HUB CAP", "black", [(0, b - .012), (.040, b - .014), (.062, b - .022), (.072, b - .040), (.074, b - .064)], 24 if near else 10))
    if near:
        out.append(ring_of(nut(.019, .016).moved(t=(0, b - .060, 0)), 5, .087, name="WHEEL BOLTS"))
        out.append(revolve("BRAKE DISC", "disc", [(.06, b - .085), (.145, b - .085), (.147, b - .087), (.147, b - .108), (.145, b - .110), (.06, b - .110)], 28, closed=True))
        out.append(rbox("CALIPER", "castiron", (.075, .075, .15), (-.115, b - .098, 0.03), .012, 1))
    else:
        out.append(revolve("WHEEL BACK", "dark", [(0, b - .1), (rim - .04, b - .1)], n))
    return out


def steel_truck(rim, w, near=True, rear=False, n=0, hole=.022, nuts="steel"):
    """A 22.5-inch steel wheel: front with the dish out, rear (twin) with the dish deep inside."""
    b = w / 2 * .82
    n = n or (32 if near else 12)
    barrel = [(rim + .016, b - .002), (rim + .006, b + .003), (rim - .010, b - .012), (rim - .026, b - .045), (rim - .040, b - .075), (rim - .040, -b)]
    out = [revolve("RIM", "rim", barrel, n, angle=45)]
    if rear:                                    # dish going in
        d0, d1 = b - .085, b - .165
        face = [(rim - .034, d0), (rim - .055, d0 - .012), (rim - .085, d0 - .045), (.185, d1), (.10, d1), (.10, d1 - .012), (.187, d1 - .012), (rim - .092, d0 - .056), (rim - .060, d0 - .026), (rim - .040, d0 - .014)]
        hub = [(0, d1 + .115), (.060, d1 + .112), (.070, d1 + .104), (.074, d1 + .06), (.100, d1 + .045), (.108, d1 + .01), (.112, d1 - .01)]
        ny = d1
    else:                                       # dish coming out
        d0, d1 = b - .085, b - .012
        face = [(rim - .034, d0), (rim - .050, d0 + .020), (rim - .080, d1 - .014), (.190, d1), (.105, d1), (.105, d1 - .012), (.187, d1 - .012), (rim - .086, d1 - .028), (rim - .058, d0 + .008), (rim - .040, d0 - .012)]
        hub = [(0, d1 + .052), (.055, d1 + .050), (.070, d1 + .040), (.078, d1 + .012), (.100, d1 + .006), (.110, d1 - .012)]
        ny = d1
    f = revolve("RIM", "rim", face, n, closed=True, angle=50)
    if near:
        M = manifold(f)
        rr = rim - .068
        for q in range(10):
            a = 2 * math.pi * (q + .5) / 10
            M = M - prism(cross(circle(rr * math.cos(a), rr * math.sin(a), hole, 10 if n < 40 else 20)), SIDE, -.3, .3)
        f = solid("RIM", "rim", M, 40)
    out.append(f)
    out.append(revolve("HUB", "castiron" if rear else "rim", hub, max(n, 32) if near else 10))
    if near:
        out.append(ring_of(nut(.030, .026, nuts).moved(t=(0, ny, 0)), 10, .1675, name="WHEEL NUTS"))
        out.append(revolve("BRAKE DRUM", "castiron", [(.10, ny - .05), (.20, ny - .05), (.205, ny - .055), (.205, -b)], 24))
    else:
        out.append(revolve("WHEEL BACK", "dark", [(0, ny - .05), (rim - .05, ny - .05)], n))
    return out


def fender_liner(x, z, r, y0, y1, a0=-12, a1=192, n=28, mat="dark"):
    """The dark shell in a wheel arch."""
    a = np.radians(np.linspace(a0, a1, n))
    o = np.concatenate([np.stack([x + r * np.cos(a), z + r * np.sin(a)], 1), np.stack([x + (r + .012) * np.cos(a[::-1]), z + (r + .012) * np.sin(a[::-1])], 1)])
    return plate("WHEEL HOUSE", mat, o, SIDE, y0, y1)
