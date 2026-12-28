"""How the driver of a bus sees behind (task 0888b): cameras, large mirrors on arms that hang forward, mirrors on the side pillars, one of each.

x = 0 the front face, +y the driver's side, z = 0 the road. ``v.foot`` = where an arm is bolted to this front (``Front.arm``). Nothing here reaches into the
glass or into the way of the first door: a leaf that goes out along the side comes ``WAY`` metres out, as high as ``v.clear`` (``tests/test_bus_open.py``)."""
from __future__ import annotations

from dataclasses import replace

import numpy as np

from ..bus_frame import Mirror
from ..parts import mirror as head
from ._kit import Bench, loft, part, rbox, revolve, tube

WAY = .125
DEEP_EAR = .735                         # an ear reaches this far ahead of its root: about 360 before the front


def hanging(v, b) -> list:
    """An arm bolted to the front's upper corner, bent forward and down; the head hangs from it ahead of the screen."""
    x, y, z = v.foot
    mat = "body" if v.shell == "body" else "black"
    x1, y1, z1 = max(x + .44, .19), max(v.half + .055, y + .10), z - .10                        # where the head hangs
    if not b.near:
        return [rbox("MIRROR ARM", "black", (x1 - x - .06, .05, .05), ((x + x1) / 2, (y + y1) / 2, z + .05), 0, 0), rbox("MIRROR", mat, (.14, .27, .56), (x1, y1, z1 - .30), 0, 0)]
    way = [(x - .03, y, z), (x + .10, y + .015, z + .035), (x + .60 * (x1 - x), y + .55 * (y1 - y), z + .055), (x1 - .06, y1 - .02, z + .035), (x1, y1, z - .035), (x1, y1, z1 - .06)]
    out = [tube("MIRROR ARM", "black", way, .024, v.pick(14, 8, 4), spline=v.pick(6, 3, 0)),
           revolve("MIRROR FOOT", "black", [(0, .034), (.034, .032), (.044, .020), (.048, 0), (.048, -.05)], 24, "x").moved(t=(x - .004, y, z)),
           revolve("MIRROR JOINT", "black", [(0, .016), (.032, .014), (.036, .006), (.036, -.05)], 20, "z").moved(t=(x1, y1, z1 - .015))]
    out += [p.moved(t=(x1, y1 - .135, z1 - .32)) for p in head(.58, .27, .16, mat, near=v.close)]
    return out


def pillar(v, b, brace) -> list:
    """On the pillar beside the screen: an arm above the door's upper edge, the head hangs outside the way of the door; ``brace`` = a second arm below."""
    x, z = v.foot[0] - .20, min(max(v.clear + .11, 2.10), v.edge - .16)
    mat, y0 = "body" if v.shell == "body" else "black", v.half + WAY + .030
    if not b.near:
        return [rbox("MIRROR ARM", "black", (.06, WAY + .16, .05), (x, v.half + .13, z), 0, 0), rbox("MIRROR", mat, (.13, .24, .56), (x + .10, y0 + .12, z - .34), 0, 0)]
    way = [(x, v.half + .004, z), (x + .01, v.half + .07, z + .010), (x + .06, y0 + .06, z + .005), (x + .10, y0 + .115, z - .035), (x + .10, y0 + .12, z - .09)]
    out = [tube("MIRROR ARM", "black", way, .020, v.pick(14, 8, 4), spline=v.pick(6, 3, 0)), rbox("MIRROR FOOT", "black", (.10, .018, .11), (x, v.half + .011, z), .010, v.pick(3, 1, 0)),
           revolve("MIRROR JOINT", "black", [(0, .016), (.028, .014), (.032, .006), (.032, -.05)], 20, "z").moved(t=(x + .10, y0 + .12, z - .055))]
    out += [p.moved(t=(x + .10, y0, z - .36)) for p in head(.58, .24, .15, mat, near=v.close)]
    if brace:
        q = z - .62
        out += [tube("MIRROR ARM", "black", [(x, v.half + .004, q), (x + .01, v.half + .07, q), (x + .07, y0 + .05, q + .03), (x + .10, y0 + .10, q + .06)], .016, v.pick(12, 7, 4), spline=v.pick(6, 3, 0)),
                rbox("MIRROR FOOT", "black", (.08, .018, .08), (x, v.half + .011, q), .010, v.pick(3, 1, 0))]
    return out


def ear(v, b) -> list:
    """A coach's: a flat root on the roof's edge over the first door, from it an arm that reaches ahead and bends down, the head hangs before the pane."""
    x, y, z = v.foot
    mat = "body" if v.shell == "body" else "black"
    x1, y1 = x + DEEP_EAR, v.half + .065                               # where the head hangs
    if not b.near:
        return [rbox("MIRROR ARM", mat, (x1 - x + .10, .06, .10), ((x + x1) / 2, (y + y1) / 2, z + .06), 0, 0), rbox("MIRROR", mat, (.15, .24, .62), (x1 + .01, y1, z - .36), 0, 0)]
    # (x, y, z, how thick, how high): a flat wing on the roof's edge, and the arm from its front to the slim end over the head
    root = [(x - .62, y + .001, z + .078, .003, .008), (x - .54, y + .006, z + .074, .008, .030), (x - .36, y + .015, z + .062, .017, .064), (x - .14, y + .024, z + .044, .026, .094), (x + .04, y + .030, z + .040, .031, .104),
            (x + .12, y + .030, z + .050, .029, .090), (x + .145, y + .030, z + .060, .018, .068)]
    rows = [(x + .06, y + .030, z + .080, .024, .050), (x + .18, y + .036, z + .086, .029, .055), (x + .34, y + .048, z + .092, .030, .056), (x1 - .09, y1 - .010, z + .078, .031, .050), (x1 - .02, y1, z + .026, .033, .046),
            (x1 + .004, y1, z - .055, .034, .042)]
    a = np.linspace(0, 2 * np.pi, v.pick(16, 9, 5), endpoint=False)
    sq = lambda q: np.sign(q) * np.abs(q) ** .8                                                                               # noqa: E731

    def drawn(name, look, rows):
        Q, k = np.array(rows, float), v.pick(5, 2, 1)
        R = np.concatenate([[2 * Q[0] - Q[1]], Q, [2 * Q[-1] - Q[-2]]])
        t = np.linspace(0, 1, k, endpoint=False)[:, None]              # a soft line through them (Catmull-Rom)
        way = [.5 * (2 * b_ + (c - a_) * t + (2 * a_ - 5 * b_ + 4 * c - d) * t ** 2 + (3 * b_ - a_ - 3 * c + d) * t ** 3) for a_, b_, c, d in zip(R, R[1:], R[2:], R[3:])]
        P = np.concatenate([*way, Q[-1:]])
        go = np.gradient(P[:, :3], axis=0)
        go /= np.linalg.norm(go, axis=1, keepdims=True)
        rings = []
        for q, g in zip(P, go):
            side = np.array([0, 1.0, 0]) - g * g[1]
            side /= np.linalg.norm(side)
            rings.append(q[:3] + np.outer(sq(np.cos(a)) * q[3], side) + np.outer(sq(np.sin(a)) * q[4], np.cross(g, side)))
        return loft(name, look, rings, 50)
    out = [drawn("MIRROR ROOT", mat, root), drawn("MIRROR ARM", "black", rows)]
    out = [p if np.einsum("ij,ij->", p.V[p.T[:, 0]] - p.V.mean(0), np.cross(p.V[p.T[:, 1]] - p.V[p.T[:, 0]], p.V[p.T[:, 2]] - p.V[p.T[:, 0]])) > 0 else replace(p, T=p.T[:, ::-1], N=-p.N) for p in out]
    out.append(revolve("MIRROR JOINT", "black", [(0, .02), (.036, .018), (.040, .006), (.040, -.05)], 20, "z").moved(t=(x1 + .004, y1, z - .075)))
    out += [p.moved(t=(x1, y1 - .120, z - .400)) for p in head(.64, .24, .17, mat, near=v.close)]
    return out


def of(driver, doors):
    """What hangs on the driver's side and on the side of the doors."""
    def one(kind, v, b, brace):
        return hanging(v, b) if kind == "arm" else ear(v, b) if kind == "ear" else pillar(v, b, brace)

    def make(v):
        b = Bench(v)
        b.add(*one(driver, v, b, True), *(p.mirrored() for p in one(doors, v, b, False)))
        return b.done()
    return make


def cameras(v):
    """Two short arms at the upper edge of the front corners, a camera in each looking back along the side."""
    b, z = Bench(v), min(v.edge - .13, v.upper_z + .03 if v.upper_z else 9.0, 3.04)
    mat = "body" if v.shell == "body" else "black"
    if not b.near:
        b.pair([rbox("MIRROR CAMERA", mat, (.15, .32, .09), (-.57, v.half + .145, z), 0, 0)])
        return b.done()
    x, y = -.57, v.half                                                  # behind the joint of the front, on the flat of the side
    rows = [(.004, .150, .050, 0, 0), (.05, .125, .044, .01, .004), (.14, .105, .038, .015, .010), (.21, .130, .044, .010, .012), (.27, .165, .050, 0, .010), (.295, .150, .040, 0, .008), (.302, .10, .022, 0, .006)]
    n = v.pick(20, 12, 6)
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    sq = lambda q: np.sign(q) * np.abs(q) ** .55                                                                              # noqa: E731
    rings = [np.stack([x + dx - long / 2 * sq(np.cos(t)), np.full(n, y + out), z + dz + high * sq(np.sin(t))], 1) for out, long, high, dx, dz in rows]
    last = rings[-1]
    body = [loft("MIRROR CAMERA", mat, rings, 45), part("MIRROR CAMERA", mat, np.concatenate([last, [last.mean(0)]]), np.array([(k, (k + 1) % n, n) for k in range(n)]), 45)]
    eye = [revolve("MIRROR CAMERA EYE", m, [(0, d), (r, d), (r, 0)], 16, "x").moved([[-1, 0, 0], [0, 1, 0], [0, 0, -1]], (x - .080, y + .262, z + .010)) for m, r, d in (("bezel", .020, .006), ("gloss", .013, .010))]
    body = [p if np.einsum("ij,ij->", p.V[p.T[:, 0]] - [x, y + .16, z], np.cross(p.V[p.T[:, 1]] - p.V[p.T[:, 0]], p.V[p.T[:, 2]] - p.V[p.T[:, 0]])) > 0 else replace(p, T=p.T[:, ::-1], N=-p.N) for p in body]
    b.pair([*body, *eye])
    return b.done()


ASKS = ("half", "edge", "foot", "clear", "shell")
MODULES = (Mirror("ears", "Hanging from the roof's edge", of("ear", "ear"), asks=ASKS, fits=("coach",), not_for=("old", "double"), weight=6), Mirror("mirrors", "Large mirrors on arms", of("arm", "arm"), asks=ASKS, weight=3), Mirror("pillar", "Mirrors on the side pillars", of("pillar", "pillar"), asks=ASKS, weight=1.5),
           Mirror("one_each", "One on an arm, one on the pillar", of("pillar", "arm"), asks=ASKS, weight=2), Mirror("cameras", "Cameras", cameras, asks=("half", "edge", "upper_z", "shell"), not_for=("old",)))
