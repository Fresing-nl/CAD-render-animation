"""How the driver of a bus sees behind (task 0888b): cameras, large mirrors on arms that hang forward, mirrors on the side pillars, one of each.

x = 0 the front face, +y the side of the doors, z = 0 the road. ``v.foot`` = where an arm is bolted to this front (``Front.arm``). Nothing here reaches into the
glass or into the way of the first door: a leaf that goes out along the side comes ``WAY`` metres out, as high as ``v.clear`` (``tests/test_bus_open.py``)."""
from __future__ import annotations

from dataclasses import replace

import numpy as np

from ..bus_frame import Field, Mirror, Option
from ..parts import mirror as head
from ._kit import Bench, loft, part, rbox, revolve, tube

WAY = .125


def hanging(v, b) -> list:
    """An arm bolted to the front's upper corner, bent forward and down; the head hangs from it ahead of the screen."""
    x, y, z = v.foot
    mat = "body" if v.shell == "body" else "black"
    x1, y1, z1 = x + .46, v.half + .055, z - .10                        # where the head hangs
    if not b.near:
        return [rbox("MIRROR ARM", "black", (.40, .05, .05), (x + .22, (y + y1) / 2, z + .05), 0, 0), rbox("MIRROR", mat, (.14, .27, .56), (x1, y1, z1 - .30), 0, 0)]
    way = [(x - .03, y, z), (x + .10, y + .015, z + .035), (x + .28, y + .55 * (y1 - y), z + .055), (x1 - .06, y1 - .02, z + .035), (x1, y1, z - .035), (x1, y1, z1 - .06)]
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
    way = [(x, v.half - .02, z), (x + .01, v.half + .07, z + .010), (x + .06, y0 + .06, z + .005), (x + .10, y0 + .115, z - .035), (x + .10, y0 + .12, z - .09)]
    out = [tube("MIRROR ARM", "black", way, .020, v.pick(14, 8, 4), spline=v.pick(6, 3, 0)), rbox("MIRROR FOOT", "black", (.10, .024, .11), (x, v.half + .008, z), .010, v.pick(3, 1, 0)),
           revolve("MIRROR JOINT", "black", [(0, .016), (.028, .014), (.032, .006), (.032, -.05)], 20, "z").moved(t=(x + .10, y0 + .12, z - .055))]
    out += [p.moved(t=(x + .10, y0, z - .36)) for p in head(.58, .24, .15, mat, near=v.close)]
    if brace:
        q = z - .62
        out += [tube("MIRROR ARM", "black", [(x, v.half - .02, q), (x + .01, v.half + .07, q), (x + .07, y0 + .05, q + .03), (x + .10, y0 + .10, q + .06)], .016, v.pick(12, 7, 4), spline=v.pick(6, 3, 0)),
                rbox("MIRROR FOOT", "black", (.08, .024, .08), (x, v.half + .008, q), .010, v.pick(3, 1, 0))]
    return out


def of(doors, driver):
    """What hangs on the side of the doors and on the driver's."""
    def one(kind, v, b, brace):
        return hanging(v, b) if kind == "arm" else pillar(v, b, brace)

    def make(v):
        b = Bench(v)
        b.add(*one(doors, v, b, False), *(p.mirrored() for p in one(driver, v, b, True)))
        return b.done()
    return make


def cameras(v):
    """Two short arms at the upper edge of the front corners, a camera in each looking back along the side."""
    b, z = Bench(v), min(v.edge - .13, v.upper_z + .03 if v.upper_z else 9.0, 3.04)
    if not b.near:
        b.pair([rbox("MIRROR CAMERA", "black", (.15, .32, .09), (-.57, v.half + .145, z), 0, 0)])
        return b.done()
    x, y = -.57, v.half                                                  # behind the joint of the front, on the flat of the side
    rows = [(.004, .150, .050, 0, 0), (.05, .125, .044, .01, .004), (.14, .105, .038, .015, .010), (.21, .130, .044, .010, .012), (.27, .165, .050, 0, .010), (.295, .150, .040, 0, .008), (.302, .10, .022, 0, .006)]
    n = v.pick(20, 12, 6)
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    sq = lambda q: np.sign(q) * np.abs(q) ** .55                                                                              # noqa: E731
    rings = [np.stack([x + dx - long / 2 * sq(np.cos(t)), np.full(n, y + out), z + dz + high * sq(np.sin(t))], 1) for out, long, high, dx, dz in rows]
    last = rings[-1]
    body = [loft("MIRROR CAMERA", "black", rings, 45), part("MIRROR CAMERA", "black", np.concatenate([last, [last.mean(0)]]), np.array([(k, (k + 1) % n, n) for k in range(n)]), 45)]
    eye = [revolve("MIRROR CAMERA EYE", m, [(0, d), (r, d), (r, 0)], 16, "x").moved([[-1, 0, 0], [0, 1, 0], [0, 0, -1]], (x - .080, y + .262, z + .010)) for m, r, d in (("bezel", .020, .006), ("gloss", .013, .010))]
    body = [p if np.einsum("ij,ij->", p.V[p.T[:, 0]] - [x, y + .16, z], np.cross(p.V[p.T[:, 1]] - p.V[p.T[:, 0]], p.V[p.T[:, 2]] - p.V[p.T[:, 0]])) > 0 else replace(p, T=p.T[:, ::-1], N=-p.N) for p in body]
    b.pair([*body, *eye])
    return b.done()


SHELL = (Field("shell", "Their housings", (Option("black", "Black", 4), Option("body", "In the colour of the bus", 1))),)
ASKS = ("half", "edge", "foot", "clear")
MODULES = (Mirror("mirrors", "Large mirrors on arms", of("arm", "arm"), asks=ASKS, fields=SHELL, weight=3), Mirror("pillar", "Mirrors on the side pillars", of("pillar", "pillar"), asks=ASKS, fields=SHELL, weight=1.5),
           Mirror("one_each", "One on an arm, one on the pillar", of("arm", "pillar"), asks=ASKS, fields=SHELL, weight=2), Mirror("cameras", "Cameras", cameras, asks=("half", "edge", "upper_z"), not_for=("old",)))
