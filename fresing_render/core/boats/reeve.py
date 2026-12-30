"""Ropes that run over wheels (task 0890e3; no Blender): a rope goes from wheel to wheel, meets each one where it touches it, lies round it in its groove and leaves where it stops touching. Metres.

``path`` works in one plane: a to the right, b up, ``lane`` = across it. ``Rope`` says where that plane lies. A stop is (a, b, lane, r, way): a point (r = 0), or a wheel whose groove carries the
rope's middle at r; ``way`` +1 = the rope goes round it against the clock, -1 = with it. A rope that comes up from the left and goes over a wheel turns with the clock."""
from __future__ import annotations

import math

import numpy as np

from . import dredge_gear as D, fit as F, plain as PL, ship_kit as K

E = np.array
C = D.C


def path(stops, step=22.0) -> np.ndarray:
    """The rope's middle: [(a, lane, b)]. It starts and ends where it touches the first and the last wheel."""
    S = [(float(a), float(b), float(y), float(r), int(w)) for a, b, y, r, w in stops]
    legs = []
    for (a0, b0, _y, r0, w0), (a1, b1, _y1, r1, w1) in zip(S, S[1:]):
        L = math.hypot(a1 - a0, b1 - b0)
        u = (r1 * w1 - r0 * w0) / L
        if abs(u) >= 1:
            raise ValueError("two wheels of a rope stand in each other")
        t = math.atan2(b1 - b0, a1 - a0) - math.asin(u)
        n = (-math.sin(t), math.cos(t))
        legs.append((t, (a0 - r0 * w0 * n[0], b0 - r0 * w0 * n[1]), (a1 - r1 * w1 * n[0], b1 - r1 * w1 * n[1])))
    out = [(legs[0][1][0], S[0][2], legs[0][1][1])]
    for i, (a, b, y, r, w) in enumerate(S[1:], 1):
        t, _p, q = legs[i - 1]
        out.append((q[0], y, q[1]))
        if i < len(S) - 1 and r > 0:
            turn = ((legs[i][0] - t) * w) % (2 * math.pi)
            turn = 0.0 if turn > 2 * math.pi - 1e-6 else turn
            n = max(1, math.ceil(math.degrees(turn) / step))
            out += [(a + r * w * math.sin(t + w * turn * k / n), y, b - r * w * math.cos(t + w * turn * k / n)) for k in range(1, n + 1)]
    keep = [0] + [i for i in range(1, len(out)) if math.dist(out[i], out[i - 1]) > 1e-4]
    return E([out[i] for i in keep])


def plane(P, at=(0, 0, 0), a=(1.0, 0, 0), lane=(0, 1.0, 0), b=(0, 0, 1.0)) -> np.ndarray:
    """``path``'s points where that plane lies."""
    P = E(P, float)
    return E(at, float) + P[:, :1] * E(a, float) + P[:, 1:2] * E(lane, float) + P[:, 2:] * E(b, float)


def rope(name, P, r, node="body", mat="steel") -> list:
    if K.light():                                                       # from afar: its long stretches, a corner where a wheel is
        P = E(P, float)
        d = np.linalg.norm(np.diff(P, axis=0), axis=1)
        keep = [0] + [i for i in range(1, len(P) - 1) if max(d[i - 1], d[i]) > .12 * d.sum()] + [len(P) - 1]
        return [D.tube(name, mat, [tuple(q) for q in P[keep]], 1.3 * r, 4, node)]
    return [D.tube(name, mat, [tuple(q) for q in P], r, 6, node)]


def sheave(at, axis, r, rope_r, half, node="body", mat="gear", bright=True) -> list:
    """A wheel with a groove; ``r`` = from its middle to the rope's middle, ``half`` = half its breadth."""
    at, d = E(at, float), E(axis, float) / np.linalg.norm(axis)
    n = 10 if K.light() else 30
    g, o = r - rope_r, r + 1.5 * rope_r + .03 * r
    if K.light():
        return [D.cyl("SHEAVE", mat, at - d * half, at + d * half, o, n, node)]
    e = min(.62 * half, rope_r * 1.3)
    prof = [(0, -half), (o, -half), (o, -.80 * half), (g, -e * .6), (g, e * .6), (o, .80 * half), (o, half), (0, half)]
    w = F.outward(F.revolve("SHEAVE", mat, prof, D.few(n), "z", 28))
    out = [w.moved(turn_to(d), at, node=node)]
    if bright and not PL.plain():                                       # where the rope runs it is polished
        out.append(F.outward(F.revolve("SHEAVE GROOVE", "steel", [(g - .01, -e * .5), (g + .003, -e * .5), (g + .003, e * .5), (g - .01, e * .5)], 30, "z", 30, closed=True)).moved(turn_to(d), at, node=node))
    return out


def turn_to(d) -> np.ndarray:
    """The matrix that lays z along ``d``."""
    d = E(d, float) / np.linalg.norm(d)
    s = E([1.0, 0, 0]) if abs(d[0]) < .9 else E([0, 1.0, 0])
    x = np.cross(s, d)
    x /= np.linalg.norm(x)
    return np.column_stack([x, np.cross(d, x), d])


def socket(at, d, r, node="body", pin=(0, 1.0, 0), wide=2.6) -> list:
    """The end of a rope: a socket along ``d`` (from its eye at ``at`` towards the rope), a pin through its eye. ``r`` = the rope's radius."""
    if K.light():
        return []
    at, d, q = E(at, float), E(d, float) / np.linalg.norm(d), E(pin, float) / np.linalg.norm(pin)
    return [D.cyl("ROPE SOCKET", "steel", at - d * r * 1.6, at + d * r * 9, r * 2.1, 10, node), D.cyl("SOCKET PIN", "steel", at - q * r * wide, at + q * r * wide, r * 1.1, 8, node)]


def hook_block(at, r, half, rope_r, k, node="body") -> tuple:
    """A lower block that hangs: (parts, the height of its hook's inside). ``at`` = the middle of its wheel, the wheel's axis across the ship: two cheeks, the wheel between them, a bar under it, a
    shank through the bar, the hook on the shank."""
    at = E(at, float)
    x, y, z = at
    zb = z - r - .16 * k
    out = sheave(at, (0, 1, 0), r, rope_r, half, node)
    ch = [(x - .55 * r, z + .62 * r), (x + .55 * r, z + .62 * r), (x + 1.16 * r, z), (x + .60 * r, zb), (x - .60 * r, zb), (x - 1.16 * r, z)]
    y1 = half + .012 + .02 * k
    out += [K.side("BLOCK CHEEK", "yellow", ch, y + s * y1 - .010 - .008 * k, y + s * y1 + .010 + .008 * k, node) for s in (-1, 1)]
    out += [D.cyl("BLOCK PIN", "steel", (x, y - y1 - .035, z), (x, y + y1 + .035, z), .055 * k, 12, node), PL.slab("BLOCK BAR", "yellow", x - .55 * r, x + .55 * r, y - y1 - .015, y + y1 + .015, zb - .05 * k, zb + .05 * k, .01, node)]
    h = .13 * k
    zh = zb - .20 * k - h
    out += [D.cyl("HOOK SHANK", "gear", (x, y, zb + .02), (x, y, zh + h - .01), .045 * k, 12, node), D.cyl("HOOK SHANK", "gear", (x, y, zb - .10 * k), (x, y, zb - .04 * k), .085 * k, 12, node)]
    out.append(D.tube("HOOK", "gear", [(x + math.sin(t) * h, y, zh + math.cos(t) * h) for t in np.linspace(0, 1.45 * math.pi, 8 if PL.plain() else 13)], .042 * k, 9, node))
    if not PL.plain():
        out.append(D.tube("HOOK LATCH", "steel", [(x + .03 * k, y, zh + h * .82), (x - h * .92, y, zh + .25 * h)], .013 * k + .004, 5, node))
    return out, zh - h + .042 * k


def shackle(at, d, k, node="body", pin=(0, 1.0, 0)) -> list:
    """A bow shackle: its bow round ``at``, its pin ``.30 k`` along ``d``."""
    if K.light():
        return []
    at, d, q = E(at, float), E(d, float) / np.linalg.norm(d), E(pin, float) / np.linalg.norm(pin)
    w, h = .085 * k, .22 * k
    P = [at + d * h - q * w, *[at + d * (w * (1 - math.sin(t)) - .02 * k) - q * w * math.cos(t) for t in np.linspace(0, math.pi, 7)], at + d * h + q * w]
    return [D.tube("SHACKLE", "steel", [tuple(p) for p in P], .026 * k, 7, node), D.cyl("SHACKLE PIN", "steel", at + d * h - q * w * 1.7, at + d * h + q * w * 1.7, .030 * k, 10, node)]
