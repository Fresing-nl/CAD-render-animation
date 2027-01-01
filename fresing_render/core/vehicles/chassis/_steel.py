"""What a chassis is built from (task 0883e): rails with real holes, bolts, brackets, lofted castings, bellows, brake cylinders, dampers, hoses.

Everything here is a piece with a thickness: a bolt stands on the plate it holds, a hole goes in, a strap lies round its tank. Metres, a
module's own coordinates. ``b`` = the ``Bench`` of the module: ``b.v.close`` / ``b.v.near`` say how much is wanted.
"""
from __future__ import annotations

import math

import numpy as np

from .. import kit
from ..kit import Part, SIDE, auto_smooth, bar, circle, cross, m3, part, plate, prism, revolve, solid, tube

AXES = {"x": np.array([1., 0, 0]), "y": np.array([0, 1., 0]), "z": np.array([0, 0, 1.])}


def turn_to(d) -> np.ndarray:
    """The turn that takes +y to the direction ``d``."""
    d = np.asarray(d, float) / np.linalg.norm(d)
    h = np.array([0, 0, 1.]) if abs(d[2]) < .9 else np.array([1., 0, 0])
    x = np.cross(d, h)
    x /= np.linalg.norm(x)
    return np.stack([x, d, np.cross(x, d)], 1)


def plain() -> bool:
    """Made for Normal: from 5 m the pieces and their steps stay, their round edges and small collars go."""
    return kit.LEVEL[0] == "near"


def fewer(line, tol):
    """The points of an open line that matter: none left out lies further than ``tol`` from what is drawn."""
    P = np.asarray(line, float)
    if len(P) < 3:
        return P
    d = P[-1] - P[0]
    n = float(np.linalg.norm(d))
    q = P - P[0]
    off = np.linalg.norm(q, axis=1) if n < 1e-9 else np.abs(q[:, 0] * d[1] - q[:, 1] * d[0]) / n
    k = int(off.argmax())
    return np.array([P[0], P[-1]]) if off[k] <= tol else np.r_[fewer(P[:k + 1], tol)[:-1], fewer(P[k:], tol)]


def rbox(name, mat, size, at, r=.02, n=2, node="body") -> Part:
    return kit.rbox(name, mat, size, at, 0, 0, node) if plain() else kit.rbox(name, mat, size, at, r, n, node)


def turned(name, mat, prof, p0, p1, n=16, angle=30.0, node="body") -> Part:
    """``prof`` = [(radius, metres from p0 towards p1)] turned round that line."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    if plain():
        prof, n = fewer(prof, .009), min(n, 8)
    return revolve(name, mat, prof, n, "y", angle, node).moved(turn_to(p1 - p0), p0)


def drawn(p) -> float:
    return float(np.linalg.norm(p))


# --------------------------------------------------------------------------------------------- bolts
def _hexagon(af, h):
    a = np.radians(np.arange(6) * 60)
    c = np.stack([np.cos(a), np.sin(a)], 1)
    r = af / math.sqrt(3)
    rows = [np.c_[c * r * 1.42, np.zeros(6)], np.c_[c * r, np.full(6, h * .28)], np.c_[c * r * .93, np.full(6, h)]]
    V, i, j, T = np.concatenate(rows), np.arange(6), (np.arange(6) + 1) % 6, []
    for q in range(2):
        T += [np.stack([6 * q + i, 6 * q + j, 6 * q + 6 + j], 1), np.stack([6 * q + i, 6 * q + 6 + j, 6 * q + 6 + i], 1)]
    T.append(np.array([[12, 12 + k, 13 + k] for k in range(1, 5)]))
    return V[:, [0, 2, 1]] * [1, 1, -1], np.concatenate(T)                        # stands along +y


def bolts(name, mat, at, look, af=.024, h=.016, node="body") -> Part:
    """Flange bolts at the points ``at``, their heads towards ``look``."""
    V, T = _hexagon(af, h)
    V = V @ turn_to(look).T
    at = np.asarray(at, float).reshape(-1, 3)
    P = (at[:, None] + V[None]).reshape(-1, 3)
    F = (T[None] + (np.arange(len(at)) * len(V))[:, None, None]).reshape(-1, 3)
    return part(name, mat, P, F, 25, node)


def pattern(x, z, dx, dz, y):
    """The four corners of a bolted plate on an upright face."""
    return [(x + sx * dx / 2, y, z + sz * dz / 2) for sx in (1, -1) for sz in (1, -1)]


# --------------------------------------------------------------------------------------------- castings and tanks: rings joined
def ring(hx, hz, p=4.0, n=20, cx=0.0, cz=0.0, a0=0.0):
    """A round-cornered ring (superellipse); ``p`` 2 = an ellipse, 4 = a tank, 8 = nearly a box."""
    a = np.linspace(0, 2 * math.pi, n, endpoint=False) + a0
    c, s = np.cos(a), np.sin(a)
    return np.stack([cx + hx * np.sign(c) * np.abs(c) ** (2 / p), cz + hz * np.sign(s) * np.abs(s) ** (2 / p)], 1)


def loft(name, mat, sections, axis="x", angle=35, node="body", caps=True) -> Part:
    """Rings [(place along the axis, (n, 2) points)] joined into one skin. Along x the ring is (y, z), along y (x, z), along z (x, y)."""
    n, V = len(sections[0][1]), []
    for w, r in sections:
        r, w = np.asarray(r, float), np.full(n, float(w))
        V.append(np.stack({"x": (w, r[:, 0], r[:, 1]), "y": (r[:, 0], w, r[:, 1]), "z": (r[:, 0], r[:, 1], w)}[axis], 1))
    k, i, j, T = len(V), np.arange(n), (np.arange(n) + 1) % n, []
    for q in range(k - 1):
        T += [np.stack([q * n + i, q * n + j, q * n + n + j], 1), np.stack([q * n + i, q * n + n + j, q * n + n + i], 1)]
    if caps:
        fan = np.stack([0 * i[1:-1], i[1:-1], i[2:]], 1)
        for q in (0, k - 1):
            f, r = fan, np.asarray(sections[q][1], float)
            a, e = r[f[:, 1]] - r[f[:, 0]], r[f[:, 2]] - r[f[:, 0]]
            way = a[:, 0] * e[:, 1] - a[:, 1] * e[:, 0]
            if way.min() < -1e-9 < 1e-9 < way.max():                  # an outline that goes inwards somewhere: a fan would cover what is outside it
                f = np.asarray(m3.triangulate([r if way.sum() > 0 else r[::-1]]))
                f = f if way.sum() > 0 else n - 1 - f[:, ::-1]
            T.append((f[:, ::-1] if q == 0 else f) + q * n)
    V, T = np.concatenate(V), np.concatenate(T)
    c = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    if np.einsum("ij,ij->", V[T].mean(1) - V.mean(0), c) < 0:
        T = T[:, ::-1]
    return part(name, mat, V, T, angle, node)


# --------------------------------------------------------------------------------------------- plates
def bracket(name, mat, outline, y0, y1, holes=(), node="body", bevel=.0015) -> Part:
    """An upright plate lengthwise: its outline in x, z, its thickness from y0 to y1; ``holes`` = [(x, z, r)] or outlines."""
    if plain():
        bevel, outline = 0, np.r_[fewer(outline, .006)[:-1], np.asarray(outline)[-1:]]
    hs = [circle(*h, 10) if len(h) == 3 and np.isscalar(h[0]) else np.asarray(h, float) for h in holes]
    return plate(name, mat, np.asarray(outline, float), SIDE, y0, y1, bevel, node, hs)


def cee(depth=.08, h=.27, t=.008, r=.012, n=3):
    """A pressed channel [(out, up)]: its back at out = 0, the flanges reach to −depth; up 0 … −h."""
    a = np.radians(np.linspace(0, 90, n))
    q = [(-r + r * math.sin(x), -r + r * math.cos(x)) for x in a]          # the bend, outside: from the flange round to the back
    k = [(-r + (r - t) * math.sin(x), -r + (r - t) * math.cos(x)) for x in a]
    top = [(-depth, 0.0), *q]
    low = [(x, -h - z) for x, z in q[::-1]] + [(-depth, -h), (-depth, -h + t)]
    inn = [(x, -h - z) for x, z in k] + k[::-1] + [(-depth, -t)]
    return top + low + inn


def channel(name, mat, x0, x1, y, side, h=.27, depth=.08, t=.008, holes=(), n=3, z=0.0) -> list:
    """A frame rail along x: its outside at ``y`` on ``side`` (1 left), its upper edge at ``z``. ``holes`` = [(x, z, r)] go through its web."""
    P = np.array([(x0, y, z), (x1, y, z)] if (x0 > x1) == (side > 0) else [(x1, y, z), (x0, y, z)], float)
    if not len(holes):
        return [bar(name, mat, P, cee(depth, h, t, n=n), [0, float(side), 0], angle=30)]
    r = .012
    full = np.asarray(cee(depth, h, t, r, n))
    up = full[full[:, 1] > -h / 2]
    out = []
    for m in (1, -1):                                                 # the two flanges with their bends, then the web between them with the holes
        s = np.array([(a, c if m > 0 else -h - c) for a, c in up])
        out.append(bar(name, mat, P, s if m > 0 else s[::-1], [0, float(side), 0], angle=30))
    w = sorted((y, y - side * t))
    cs = cross([(min(x0, x1), z - h + r), (max(x0, x1), z - h + r), (max(x0, x1), z - r), (min(x0, x1), z - r)])
    cut = [cross(circle(*q, 6 if q[2] < .015 else 12)) for q in holes]
    cs = cs - m3.CrossSection.batch_boolean(cut, m3.OpType.Add)
    out.append(solid(name, mat, prism(cs, SIDE, *w), 30))
    return out


# --------------------------------------------------------------------------------------------- what hangs in the frame
def strap(name, mat, sec, x, w, t=.004, axis="x") -> Part:
    """A band round a tank: the ring ``sec`` a little larger, ``w`` wide."""
    c = np.asarray(sec, float)
    m = c.mean(0)
    d = c - m
    o = c + d / np.linalg.norm(d, axis=1, keepdims=True) * t
    return loft(name, mat, [(x - w / 2, c), (x - w / 2, o), (x + w / 2, o), (x + w / 2, c)], axis, 30, caps=False)


def bellows(z0, z1, at, r=.14, n=22, near=True, node="body", high="", stroke=()) -> list:
    """An air spring between ``z0`` (its piston's foot) and ``z1`` (the plate under the frame). ``high`` = what its bag and plate move with
    when that is not ``node``: the piston then reaches up into the bag, so it can go in and out of it."""
    h, x, y = z1 - z0, at[0], at[1]
    p = .36 * h
    prof = [(0, h), (r * .80, h), (r * .82, h - .008), (r * .90, h - .012), (r * .99, h - .035), (r, h * .72), (r * 1.01, h * .52), (r * .985, h * .40), (r * .92, h * .325), (r * .80, h * .30), (r * .70, h * .33), (r * .66, h * .38)]
    foot = [(r * .655, h * .42), (r * .67, p * .8), (r * .72, .02), (r * .74, .006), (r * .74, 0), (0, 0)]
    if high:
        # Leave room for the piston under the upper plate even at bump.
        # Roll the inner lip down far enough to retain it at rebound.
        reach = min(h*.8, h-stroke[1]-.012) if stroke else h*.8
        if stroke:
            lip = min(h*.30, reach-stroke[0]-.008)
            prof[-3:] = [(r*.92, lip+.009), (r*.80, lip), (r*.67, lip+.008)]
        foot = [(0, reach), (r*.60, reach), (r*.64, reach-.006), *foot[1:]]
    if plain():
        prof, foot, n = fewer(prof, .008), fewer(foot, .010), min(n, 10)
    top = high or node
    out = [revolve("AIR SPRING", "rubber", prof, n, "z", 32, top), revolve("AIR SPRING FOOT", "black", foot, n, "z", 32, node)]
    if near:
        out.append(revolve("AIR SPRING PLATE", "chassis", [(0, h + .010), (r * .86, h + .010), (r * .88, h + .006), (r * .88, h), (0, h)], n, "z", 32, top))
    return [q.moved(t=(x, y, z0)) for q in out]


def brake_cylinder(p0, look, spring=True, node="body", close=True, n=18, k=1.0) -> list:
    """A brake cylinder from its flange at ``p0`` towards ``look``; ``spring`` = with the parking brake's larger end."""
    p0, d = np.asarray(p0, float), np.asarray(look, float) / np.linalg.norm(look)
    a = [(0, 0), (.055, 0), (.074, .012), (.078, .03), (.078, .055), (.086, .058), (.086, .070), (.077, .074)]
    a += [(.077, .092), (.070, .100), (.074, .106), (.088, .112), (.090, .13), (.090, .185), (.097, .188), (.097, .200), (.088, .204), (.086, .24), (.070, .262), (.030, .270), (0, .270)] if spring else [(.070, .098), (.030, .106), (0, .106)]
    out = [turned("BRAKE CYLINDER", "black", [(r * k, w * k) for r, w in a], p0, p0 + d, n, 28, node)]
    if close:
        R, e = turn_to(d), (.194 if spring else .064) * k
        rr = (.099 if spring else .088) * k
        out.append(rbox("BRAKE CYLINDER CLAMP", "steel", (.030, .020, .018), (0, 0, 0), .003, 1, node).moved(R, p0 + d * e + R[:, 0] * rr))
        out.append(bolts("BRAKE CYLINDER BOLT", "steel", [p0 + R @ np.array([.045, 0.0, .0]) * k, p0 + R @ np.array([-.045, 0, 0]) * k], -d, .024, .014, node))
    return out


def eye(name, mat, at, r=.032, w=.06, axis="y", inner=.013, node="body", n=14) -> list:
    """The eye at the end of a rod: a ring, its rubber and the pin's head."""
    d = AXES[axis]
    at = np.asarray(at, float)
    ring_ = turned(name, mat, [(r * .74, w * .02), (r, w * .02), (r, w * .98), (r * .74, w * .98)], at - d * w / 2, at + d * w / 2, n, 30, node)
    core = turned(name + " PIN", "rubber", [(0, 0), (r * .75, 0), (r * .75, w), (0, w)], at - d * w / 2, at + d * w / 2, n, 30, node)
    return [ring_, core]


def damper(p0, p1, r=.034, nodes=("body", "body"), n=14, close=True, axis="y", rebound=0.) -> list:
    """A shock absorber: ``p0`` its lower eye, ``p1`` its upper one; the cover hangs over the tube."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    L = drawn(p1 - p0)
    low = turned("DAMPER", "chassis", [(0, .02), (.012, .02), (r * .8, .035), (r, .05), (r, L * .60), (0, L * .60)], p0, p1, n, 30, nodes[0])
    top = turned("DAMPER COVER", "black", [(r * 1.12, L * .42), (r * 1.22, L * .42), (r * 1.22, L - .055), (r * .9, L - .040), (.012, L - .034), (.012, L - .02), (0, L - .02)], p0, p1, n, 30, nodes[1])
    out = [low, top]
    if rebound:
        # A polished rod inside the dust cover. At full droop there must
        # still be a bearing length in the bottom cylinder.
        rod = min(.40*L, .60*L-rebound-.035)
        out.append(turned("DAMPER ROD", "steel", [(0, rod), (.011, rod), (.011, L-.044), (0, L-.044)],
                          p0, p1, n, 30, nodes[1]))
    if close:
        out += eye("DAMPER EYE", "chassis", p0, .028, .055, axis, node=nodes[0]) + eye("DAMPER EYE", "chassis", p1, .028, .055, axis, node=nodes[1])
    return out


def rod(name, mat, p0, p1, r=.026, node="body", n=12, ends=.040, axis="y", close=True) -> list:
    """A link of an axle: a tube with a rubber-bushed eye at each end."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    L = drawn(p1 - p0)
    out = [turned(name, mat, [(0, ends * .7), (r * 1.25, ends * .7), (r * 1.25, ends + .04), (r, ends + .06), (r, L - ends - .06), (r * 1.25, L - ends - .04), (r * 1.25, L - ends * .7), (0, L - ends * .7)], p0, p1, n, 30, node)]
    if close:
        out += eye(name + " EYE", mat, p0, ends, .075, axis, node=node) + eye(name + " EYE", mat, p1, ends, .075, axis, node=node)
    return out


def hose(name, mat, pts, r=.008, n=6, spline=4, node="body") -> Part:
    return tube(name, mat, pts, r, n, node, spline=spline)


def coil(name, mat, p0, p1, r, wire, turns, n=5, per=10, node="body") -> Part:
    """A coil spring from ``p0`` to ``p1``."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    R, t = turn_to(p1 - p0), np.linspace(0, 1, int(turns * per) + 1)
    a = 2 * math.pi * turns * t
    return tube(name, mat, p0 + (R @ np.stack([r * np.cos(a), t * drawn(p1 - p0), r * np.sin(a)])).T, wire, n, node)


def leaf(x0, x1, z0, z1, rise, y, w=.09, thick=(.030, .014), eyes=(True, True), node="body", n=9, name="LEAF SPRING") -> list:
    """A parabolic leaf from (x0, z0) to (x1, z1), ``rise`` m lower (−) or higher in its middle, thick there and thin at its ends."""
    t = np.linspace(0, 1, n)
    s = 4 * t * (1 - t)
    x, z = x0 + (x1 - x0) * t, z0 + (z1 - z0) * t + rise * s
    th = thick[1] + (thick[0] - thick[1]) * np.sqrt(np.clip(s, 0, 1))
    o = np.r_[np.c_[x, z + th / 2], np.c_[x, z - th / 2][::-1]]
    out = [plate(name, "chassis", o, SIDE, y - w / 2, y + w / 2, .002, node)]
    for on, px, pz in ((eyes[0], x0, z0), (eyes[1], x1, z1)):
        if on:
            out += eye(name + " EYE", "chassis", (px, y, pz), .034, w, node=node)
    return out


def u_bolts(x, y, z0, z1, wide=.12, gauge=.10, r=.011, node="body", close=True) -> list:
    """Two U-bolts round a beam at ``x``: legs from ``z0`` up to ``z1`` with nuts below."""
    out = []
    for q in (-gauge / 2, gauge / 2):
        k = np.radians(np.linspace(180, 0, 7 if close else 2))
        top = [(x + q, y + wide / 2 * math.cos(a), z1 - .02 + .03 * math.sin(a)) for a in k]
        out.append(tube("U-BOLT", "chassis", [(x + q, y - wide / 2, z0), *top, (x + q, y + wide / 2, z0)], r, 6 if close else 4, node))
    if close:
        out.append(bolts("U-BOLT NUT", "steel", [(x + s * gauge / 2, y + t * wide / 2, z0 + .012) for s in (1, -1) for t in (1, -1)], (0, 0, -1), .032, .026, node))
    return out


def shaft(p0, p1, r=.055, n=16, close=True, node="body", socket="") -> list:
    """A propeller shaft with a universal joint at each end."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    L, out = drawn(p1 - p0), []
    # Two overlapping halves slide in one another. Each carries its own joint
    # so both flange centres can follow the suspension without stretching steel.
    if socket:
        middle = L * .5
        out.append(turned("PROPSHAFT", "chassis", [(0, .10), (r * .62, .10), (r, .16), (r, middle + .055), (r * .78, middle + .07), (r * .72, middle + .07)], p0, p1, n, 30, node))
        out.append(turned("PROPSHAFT", "chassis", [(0, .10), (r * .62, .10), (r * .70, .15), (r * .70, middle + .07), (0, middle + .07)], p1, p0, n, 30, socket))
    else:
        out.append(turned("PROPSHAFT", "chassis", [(0, .10), (r * .62, .10), (r * .75, .13), (r, .17), (r, L - .30), (r * .82, L - .27), (r * .70, L - .25), (r * .70, L - .15), (r * .62, L - .10), (0, L - .10)], p0, p1, n, 30, node))
    for a, b, node in ((p0, p1, node), (p1, p0, socket or node)):
        if not close:
            out.append(turned("PROPSHAFT JOINT", "castiron", [(0, 0), (.075, 0), (.075, .02), (.045, .05), (.045, .11)], a, b, 8, 30, node))
            continue
        d = (b - a) / L
        R = turn_to(d)
        out.append(turned("PROPSHAFT FLANGE", "castiron", [(0, 0), (.080, 0), (.080, .014), (.058, .022), (0, .022)], a, b, 20, 30, node))
        for s in (1, -1):                                             # the two forks and the cross between them
            out.append(rbox("PROPSHAFT FORK", "castiron", (.022, .062, .048), (s * .045, .045, 0), 0, 0, node).moved(R, a))
            out.append(rbox("PROPSHAFT FORK", "castiron", (.048, .062, .022), (0, .085, s * .045), 0, 0, node).moved(R, a))
        out.append(tube("PROPSHAFT CROSS", "steel", [(-.058, .064, 0), (.058, .064, 0)], .016, 8, node).moved(R, a))
        out.append(tube("PROPSHAFT CROSS", "steel", [(0, .064, -.058), (0, .064, .058)], .016, 8, node).moved(R, a))
        out.append(bolts("PROPSHAFT BOLT", "steel", [a + R @ np.array([.068 * math.cos(t), .014, .068 * math.sin(t)]) for t in np.radians(np.arange(6) * 60 + 30)], d, .016, .012, node))
    return out


def clips(name, x, y, z, side, w=.05, h=.05) -> Part:
    """A clamp that holds the pipes on the rail."""
    return rbox(name, "black", (.022, w, h), (x, y, z), .004, 1)


def tread(name, mat, x0, x1, y0, y1, z, step=.045, node="body") -> Part:
    """The pattern of tread plate: raised lozenges, every other one across, 2 mm high."""
    X, Y = np.meshgrid(np.arange(min(x0, x1) + step * .6, max(x0, x1) - step * .4, step), np.arange(min(y0, y1) + step * .6, max(y0, y1) - step * .4, step))
    a = np.radians(np.where((np.add(*np.indices(X.shape)) % 2).ravel(), 45, -45))
    m, o = np.stack([X.ravel(), Y.ravel()], 1), 0 * a
    e, f = np.stack([np.cos(a), np.sin(a)], 1) * step * .36, np.stack([-np.sin(a), np.cos(a)], 1) * step * .09
    rows = [np.c_[m + e, o + z], np.c_[m + f, o + z], np.c_[m - e, o + z], np.c_[m - f, o + z], np.c_[m, o + z + .0022]]
    V = np.stack(rows, 1).reshape(-1, 3)
    T = np.array([[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4]])[None] + 5 * np.arange(len(m))[:, None, None]
    return part(name, mat, V, T.reshape(-1, 3), 60, node)


def arms(b, xs, under, reach, z0=-.03, mat="chassis", w=.055) -> None:
    """Angle brackets from the rail's outside: down it, then out under a tank or a box to y = ``reach``."""
    c = b.v.close
    for x in xs:
        o = [(.427, z0), (.475, z0), (.505, under + .10), (.56, under), (reach, under), (reach, under - .028), (.55, under - .060), (.427, under - .060)]
        f = np.array([[0., 0, 1], [1, 0, 0], [0, 1, 0]])
        b.add(plate("TANK BRACKET", mat, o, f, x - .004, x + .004), rbox("TANK BRACKET", mat, (w, reach - .53, .006), (x, (reach + .53) / 2, under - .003), 0, 0), rbox("TANK BRACKET", mat, (w + .02, .010, .24), (x, .431, z0 - .11), .002, 1 if c else 0))
        if c:
            b.add(bolts("FRAME BOLT", mat, [(x + s * .026, .436, z) for s in (1, -1) for z in (z0 - .04, z0 - .19)], (0, 1, 0), .022, .014))


def lipped(b, name, mat, x0, x1, y, z0, z1, gap=.004, thick=.010, seam="dark", r=.02) -> None:
    """A door or lid set on a box's outer face: it stands out ``thick`` and a dark joint runs round it."""
    o = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    from ..kit import rounded
    if b.v.close:
        g = [(min(x0, x1) - gap, z0 - gap), (max(x0, x1) + gap, z0 - gap), (max(x0, x1) + gap, z1 + gap), (min(x0, x1) - gap, z1 + gap)]
        b.add(plate(name + " JOINT", seam, rounded(g, r + gap, 2), SIDE, y, y + .0015))
    b.add(plate(name, mat, rounded(o, r, 3 if b.v.close else 1), SIDE, y, y + thick, .0025 if b.v.close else 0))


def latch(b, x, y, z, mat="stainless") -> None:
    """A toggle latch: its keeper, the strap, the lever that stands out."""
    b.add(rbox("CATCH", mat, (.050, .010, .034), (x, y + .005, z + .036), .003, 1), rbox("CATCH", mat, (.034, .008, .085), (x, y + .015, z), .003, 1), rbox("CATCH", mat, (.040, .018, .022), (x, y + .018, z - .044), .005, 1))
