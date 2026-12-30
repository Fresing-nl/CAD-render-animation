"""Ropes that run over wheels (task 0890c round 3; no Blender): every rope touches each wheel at its tangent, lies round it, and goes on to the next.

Everything lies in planes across the wheels' axles (y): places are (x, z), a rope's lane is its y. A wheel is ``W(c, r, s, y)``: its middle, the radius of the rope's own middle on it, and ``s`` = +1 when
the rope turns to the right there as one looks along y from -y (x to the right, z up), -1 when it turns to the left.

What moves is made of parts that follow by themselves (``model.FOLLOWS``): ``span`` between two wheels that move apart, ``purchase`` to and fro between two packs of wheels.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from ..vehicles import kit
from . import plain as PL, ship_kit as K
from .model import Move

E = np.array


@dataclass
class W:
    c: tuple
    r: float
    s: int = 1
    y: float = 0.0


def tangent(a: W, b: W) -> tuple:
    """(n, A, B): the straight way from a to b; n = to its left, where a wheel with s = +1 is touched."""
    D = E(b.c, float) - a.c
    L = float(np.linalg.norm(D))
    t = D / L
    g = (a.s * a.r - b.s * b.r) / L
    n = math.sqrt(max(0.0, 1 - g * g)) * E([-t[1], t[0]]) + g * t
    return n, E(a.c) + a.s * a.r * n, E(b.c) + b.s * b.r * n


def bend(n0, n1, s) -> float:
    """How far a rope turns on a wheel between two ways, degrees, 0 to 360."""
    a = math.degrees(math.atan2(n0[1], n0[0]) - math.atan2(n1[1], n1[0])) * s
    return a % 360


def leg(name, a, ya, b, yb, rope, node, mat="wire"):
    return PL.tube(name, mat, [(a[0], ya, a[1]), (b[0], yb, b[1])], rope, 4 if K.light() else 3 if PL.plain() else 6, node, caps=False)


def lay(name, w: W, n, degrees, rope, node, mat="wire") -> list:
    """The rope round a wheel, from the place ``n`` says on through ``degrees`` (forward; less than 0 = back)."""
    if K.light() or abs(degrees) < .5:
        return []
    a0 = math.atan2(w.s * n[1], w.s * n[0])
    m = max(1, math.ceil(abs(degrees) / (50 if PL.plain() else 15)))
    A = a0 - w.s * np.radians(np.linspace(0, degrees, m + 1))
    return [PL.tube(name, mat, [(w.c[0] + w.r * math.cos(a), w.y, w.c[1] + w.r * math.sin(a)) for a in A], rope, 3 if PL.plain() else 6, node, caps=False)]


def run(name, way, rope, node, mat="wire") -> tuple:
    """A rope over wheels that keep their places: (its parts, where it leaves the first, where it comes to the last)."""
    out, was, first = [], None, None
    for a, b in zip(way, way[1:]):
        n, p, q = tangent(a, b)
        if was is not None and a.r > 0:
            d = bend(was, n, a.s)
            out += lay(name, a, was, d if d < 300 else d - 360, rope, node, mat)
        out.append(leg(name, p, a.y, q, b.y, rope, node, mat))
        first = n if first is None else first
        was = n
    return out, first, was


def wheel(name, w: W, half, rope, node, mat="gear", rim=None, hub="winch", pack=False) -> list:
    """A wheel with a groove the rope lies in; ``half`` = half its breadth; ``pack`` = one of many side by side, whose faces nobody sees."""
    x, z = w.c
    rim = rim or w.r + 1.1 * rope
    low = w.r - rope
    if K.light() or PL.plain():
        return [PL.cyl(name, mat, (x, w.y - half, z), (x, w.y + half, z), w.r + (rope if pack else -.3 * rope), 10 if K.light() else 12, node)]
    t = min(.9 * half, 1.35 * rope)
    P = [(.20 * rim, -.6 * half), (.88 * low, -.6 * half), (rim, -half), (rim, -t), (low, 0), (rim, t), (rim, half), (.88 * low, .6 * half), (.20 * rim, .6 * half)]
    if pack:
        P = [P[0], P[2], P[4], P[6], P[8]]
    q = kit.revolve(name, mat, P, 20, "y", 32, node, closed=True)
    return [q.moved(t=(x, w.y, z), node=node), PL.cyl("CRANE AXLE", hub, (x, w.y - 1.25 * half, z), (x, w.y + 1.25 * half, z), .22 * rim, 8, node)]


def socket(name, at, d, y, rope, node, size=1.0) -> list:
    """The end of a rope: a tapered socket along ``d`` (away from the rope) with its pin."""
    if K.light():
        return []
    a, b = E(at, float), E(at, float) + E(d) * 11 * rope * size
    out = [PL.tube(name, "steel", [(a[0], y, a[1]), (b[0], y, b[1])], [1.6 * rope, 3.0 * rope], 8, node)]
    return out + [PL.cyl("CRANE PIN", "winch", (b[0], y - 4.2 * rope, b[1]), (b[0], y + 4.2 * rope, b[1]), 1.7 * rope, 10, node)]


# ------------------------------------------------------------------------------------------------- what moves apart
def at3(w: W) -> tuple:
    return (float(w.c[0]), 0.0, float(w.c[1]))


def ends(moves, key, a: W, b: W, on_a, on_b, title="") -> dict:
    """The five parts a stretch between two middles needs: its pins, what turns with it at either end, and the stretch itself."""
    N = {"a": f"{key}_a", "b": f"{key}_b", "ra": f"{key}_ra", "rb": f"{key}_rb", "way": f"{key}_way"}
    moves[N["a"]] = Move(at3(a), how="fixed", on=on_a, lo=0, hi=0)
    moves[N["b"]] = Move(at3(b), how="fixed", on=on_b, lo=0, hi=0)
    moves[N["ra"]] = Move(at3(a), how="aim", on=on_a, to=N["b"], lo=0, hi=0)
    moves[N["rb"]] = Move(at3(b), how="aim", on=on_b, to=N["a"], lo=0, hi=0)
    moves[N["way"]] = Move(at3(a), how="reach", on=on_a, to=N["b"], lo=0, hi=0)
    return N


def span(name, N, a: W, b: W, rope, back=40.0, on=40.0) -> list:
    """One rope across: the stretch, and on each wheel the rope that turns with it (``back`` degrees before it leaves a, ``on`` degrees after it comes to b)."""
    n, p, q = tangent(a, b)
    return [leg(name, p, a.y, q, b.y, rope, N["way"])] + lay(name, a, n, -back, rope, N["ra"]) + lay(name, b, n, on, rope, N["rb"])


def purchase(name, A, B, ya, yb, rope, nodes, back=60.0, few=0) -> list:
    """To and fro between two packs: from wheel 1 of A to wheel 1 of B, round it, back to wheel 2 of A … and into a socket at A after the last. ``A``, ``B`` = a wheel of each pack (their y does
    not count), ``ya`` = the lanes at A, the socket's last (one more than ``yb``), ``nodes`` = (what turns at A, the stretch, what turns at B). ``back`` = the rope on the first wheel before it leaves."""
    ra, way, rb = nodes
    out = []
    n0, p0, q0 = tangent(A, B)
    n1, p1, q1 = tangent(B, A)
    turn_b, turn_a = bend(n0, n1, B.s), bend(n1, n0, A.s)
    m = len(yb)
    for i in range(m) if not few else np.unique(np.linspace(0, m - 1, few).round().astype(int)):
        a, b = W(A.c, A.r, A.s, ya[i]), W(B.c, B.r, B.s, yb[i])
        if i == 0 and not PL.plain():                                  # (at Normal the wheels of a pack are drawn as broad as the rope on them)
            out += lay(name, a, n0, -back, rope, ra)
        out.append(leg(name, p0, a.y, q0, b.y, rope, way))
        out += lay(name, b, n0, turn_b, rope, rb) if not PL.plain() else []
        out.append(leg(name, p1, b.y, q1, ya[i + 1], rope, way))
        if i < m - 1 and not PL.plain():
            out += lay(name, W(A.c, A.r, A.s, ya[i + 1]), n1, turn_a, rope, ra)
    d = (E(q1) - p1) / np.linalg.norm(E(q1) - p1)
    return out + socket("WIRE SOCKET", q1, d, ya[m], rope, ra)


def coil(name, x, z, y0, y1, r, rope, node) -> list:
    """The rope on a drum: every turn shows close by."""
    if K.light() or PL.plain():
        return [PL.cyl(name, "wire", (x, y0, z), (x, y1, z), r, 12 if K.light() else 16, node)]
    n = max(4, min(16, int((y1 - y0) / (2.1 * rope))))
    p = (y1 - y0) / n
    P = [(.5 * r, y0)] + [q for i in range(n) for q in ((r - .75 * rope, y0 + i * p), (r, y0 + (i + .5) * p))] + [(r - .75 * rope, y1), (.5 * r, y1)]
    q = kit.revolve(name, "wire", P, 18, "y", 60, node, closed=True)
    return [q.moved(t=(x, 0, z), node=node)]
