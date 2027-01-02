"""Mudguards in three makes (task 0883e): three plastic pieces, one round piece, sheet metal. Drawn with their axle: x = 0 its middle, z = 0 the road.

Each has a thickness, an edge turned down, stays from the frame and a flap that hangs free behind the wheel.
"""
from __future__ import annotations

import math

import numpy as np

from ..kit import SIDE, bar, plate, tube
from . import _steel as S
from ._steel import rbox

AIR = .058                                                            # between tyre and guard
CURL = [(0, -1.0), (.004, -.985), (.004, -.955), (.012, -.93), (.012, .93), (.004, .955), (.004, .985), (0, 1.0)]


def section(w, t=.004, lip=.032, rib=.010):
    """Across a plastic guard [(out, along the axle)]: both edges turned down, a step along each side."""
    top = [(-lip, -w), (0, -w), (0, -w + .045), (rib, -w + .060), (rib, w - .060), (0, w - .045), (0, w), (-lip, w)]
    low = [(-lip, w - t), (-t, w - t), (-t, w - .043), (rib - t, w - .058), (rib - t, -w + .058), (-t, -w + .043), (-t, -w + t), (-lip, -w + t)]
    return top + low


def path(r, z, top, s, y, a0, a1, n):
    a = np.radians(np.linspace(a0, a1, n))
    return np.stack([r * np.cos(a), np.full(n, s * y), z + np.minimum(r * np.sin(a), top)], 1), np.stack([np.cos(a), 0 * a, np.sin(a)], 1)


def sizes(v) -> tuple:
    """(half its width, y of its middle, the round's radius)."""
    w = (2 * v.tyre_w + .03) / 2 + .015 if v.twin else max(.18, v.tyre_w / 2 + .035)
    y = v.track - (v.tyre_w / 2 + .015 if v.twin else 0)
    return min(w, 1.262 - y), y, v.tyre_r + AIR


def spots(v) -> list:
    """Where the user's own logo goes: on the flap behind the wheel, seen from the rear."""
    if v.steered and not v.twin:
        return []
    from ..spots import Spot
    w, y, r = sizes(v)
    z1, z0 = v.axle_z + .05, .28
    return [Spot("flaps", (-r - .021 - (.02 if v.guards == "metal" else 0.0), s * y, (z0 + z1) / 2), (0.0, -1.0, 0.0), (0.0, 0.0, 1.0), 1.7 * w, .85 * (z1 - z0)) for s in (1, -1)]


def running_radius(v):
    """Allow for bump, steering, the return lip and the stay below it."""
    from .springs import travel
    return v.tyre_r + travel(v)[1] + (.115 if v.steered else .068)


def guard(b, v):
    c, near = b.v.close, b.near
    (w, y, r), z = sizes(v), v.axle_z
    top = max(v.frame_z - z - .025, v.tyre_r + .022)                  # low bodies: flat on top, close over the tyre
    if near and "to_axle" not in v._got:
        r = running_radius(v)
        top = max(top, r)
    steer = v.steered and not v.twin
    if not near:
        for s in (1, -1):
            P, up = path(r, z, top, s, y, 12, 168, 4)
            b.add(bar("MUDGUARD", "black", P, [(0, -w), (0, w), (-.01, w), (-.01, -w)], up, angle=30))
        return
    make = {"three": three, "round": whole, "metal": metal}[v.guards]
    for s in (1, -1):
        make(b, v, s, y, w, r, z, top, c, steer)
        flap(b, s, y, w, r, z, c, v.guards)


def stays(b, s, y, w, at, z0, c, mat="chassis"):
    """Round bars from the rail out under the guard, with their clamps."""
    # The earlier axle had shorter stays rising at the inside lip.
    inner = y - w
    y0, y1 = (inner - .02, inner + .02) if "to_axle" in b.v._got else (.45, .477)
    for x, z in at:
        b.add(tube("MUDGUARD STAY", mat, [(x, s * .425, z0), (x, s * y0, z0), (x, s * y1, z), (x, s * (y + w - .05), z)], .017, 8 if c else 5))
        if c:
            b.add(rbox("MUDGUARD CLAMP", "black", (.05, .035, .030), (x, s * (y - w * .55), z + .010), 0, 0), rbox("MUDGUARD CLAMP", "black", (.05, .035, .030), (x, s * (y + w * .55), z + .010), 0, 0),
                  rbox("MUDGUARD STAY FOOT", "chassis", (.09, .012, .09), (x, s * .431, z0), .004, 1), S.bolts("FRAME BOLT", "chassis", S.pattern(x, z0, .055, .055, s * .437), (0, s, 0), .016, .011))


def three(b, v, s, y, w, r, z, top, c, steer):
    """Front, top and rear piece with a gap between them; the top one lies a little higher."""
    n = 9 if c else 4
    sec = section(w) if c else [(-.03, -w), (.004, -w), (.004, w), (-.03, w), (-.006, w - .012), (-.006, -w + .012)]
    for k, (a0, a1) in enumerate(((14, 57), (60, 120), (123, 172))):
        P, up = path(r + (.012 if k == 1 else 0), z, top + (.012 if k == 1 else 0), s, y, a0, a1, n + (3 if k == 1 and c else 0))
        b.add(bar("MUDGUARD", "black", P, sec, up, angle=30))
        if c:                                                         # raised ribs across each end
            for q in ((1, 2) if k == 1 else (1,)):
                i = 0 if q == 2 else -1
                m, o = P[i] + (P[1 if i == 0 else -2] - P[i]) * .35, up[i]
                b.add(bar("MUDGUARD RIB", "black", [m - [0, w - .07, 0], m + [0, w - .07, 0]], [(.004, -.012), (.017, -.008), (.017, .008), (.004, .012)], o, angle=30))
    h = z + min(r * math.sin(math.radians(56)), top) - .035
    x = r * math.cos(math.radians(56))
    stays(b, s, y, w, ((x, h), (-x, h)), v.frame_z - .19, c)


def whole(b, v, s, y, w, r, z, top, c, steer):
    """One half-round piece with ribs along it."""
    P, up = path(r, z, top, s, y, 8, 172, 30 if c else 9)
    b.add(bar("MUDGUARD", "black", P, section(w, lip=.022, rib=.006) if c else [(-.022, -w), (0, -w), (0, w), (-.022, w), (-.022, w - .005), (-.005, w - .005), (-.005, -w + .005), (-.022, -w + .005)], up, angle=30))
    if c:
        for q in (-.45, 0.0, .45):
            b.add(bar("MUDGUARD RIB", "black", P + [0, s * q * w, 0], [(.004, -.018), (.014, -.012), (.014, .012), (.004, .018)], up, angle=30))
    a = math.radians(40)
    stays(b, s, y, w, ((r * math.cos(a), z + r * math.sin(a) - .03), (-r * math.cos(a), z + r * math.sin(a) - .03)), v.frame_z - .20, c)


def metal(b, v, s, y, w, r, z, top, c, steer):
    """Sheet metal folded: a flat top and slanting ends, a tread pattern to stand on, a folded edge outside."""
    h = z + top
    k = r - .028
    P = np.array([(k + .02, s * y, z + .10), (k * .80, s * y, z + v.tyre_r * .66), (k * .50, s * y, h), (-k * .50, s * y, h), (-k * .80, s * y, z + v.tyre_r * .66), (-k - .02, s * y, z + .10)])
    d = np.gradient(P, axis=0)
    up = np.stack([-d[:, 2], 0 * d[:, 0], d[:, 0]], 1) * -1
    out = 1 if s > 0 else -1
    b.add(bar("MUDGUARD", "alu", P, [(-.035, out * w), (0, out * w), (0, -out * w), (-.012, -out * w), (-.012, -out * (w - .003)), (-.003, -out * (w - .003)), (-.003, out * (w - .003)), (-.035, out * (w - .003))], up, angle=20))
    if c:
        X, Y = np.meshgrid(np.arange(-k * .50 + .03, k * .50 - .02, .045), np.arange(-w + .04, w - .03, .045))
        V, T = [], []
        for i, (x, q) in enumerate(zip(X.ravel(), Y.ravel())):        # the tread pattern: raised lozenges, every other one across
            t = math.radians(45 if (i % X.shape[1] + i // X.shape[1]) % 2 else -45)
            e, f = np.array([math.cos(t), math.sin(t)]) * .015, np.array([-math.sin(t), math.cos(t)]) * .004
            m = np.array([x, s * y + q])
            V += [(*(m + e), h), (*(m + f), h), (*(m - e), h), (*(m - f), h), (*m, h + .0022)]
            T += [(5 * i + a, 5 * i + (a + 1) % 4, 5 * i + 4) for a in range(4)]
        from ..kit import part
        b.add(part("MUDGUARD TREAD", "alu", np.array(V), np.array(T), 60))
        b.add(S.bolts("MUDGUARD BOLT", "steel", [(q * k * .46, s * (y + e * w * .6), h) for q in (-1, 1) for e in (-1, 1)], (0, 0, 1), .014, .007))
    stays(b, s, y, w, ((k * .47, h - .03), (-k * .47, h - .03)), v.frame_z - .19, c)


def flap(b, s, y, w, r, z, c, make):
    """The spray flap behind the wheel: 5 mm of rubber hanging from the guard's end, with ribs down it."""
    x, z1, z0 = -r - .012, z + .10, .24
    if make == "metal":
        x -= .02
    b.add(rbox("MUD FLAP", "rubber", (.006, 2 * w - .03, z1 - z0), (x, s * y, (z1 + z0) / 2), 0, 0))
    if c:
        b.add(rbox("MUD FLAP HOLDER", "steel", (.006, 2 * w - .05, .035), (x - .006, s * y, z1 - .025), .002, 1), S.bolts("MUD FLAP BOLT", "steel", [(x - .009, s * y + q * w, z1 - .025) for q in (-.8, 0, .8)], (-1, 0, 0), .014, .008),
              *[rbox("MUD FLAP RIB", "rubber", (.005, .014, z1 - z0 - .07), (x - .005, s * y + q, (z1 + z0) / 2 - .03), 0, 0) for q in np.arange(-w + .05, w - .03, .055)])


__all__ = ["guard"]
_ = plate, SIDE
