"""What moves the site telehandlers' boom (task 0891d, round 2): seen through the opening behind, at the open collars and along the top of what is out.

The cylinder on top pushes section 2 out of section 1. The others follow it by chains, as on the real ones (``tasks/0891/REF-telehandler.md``, "Inside the boom"):

- the **extension pair**: from two studs on a section's roof forward round two wheels in the nose of the next one, and back between the boxes to the heel of the
  one after that. The wheels come out by ``s``, so the box behind them comes out by ``2 s``.
- the **return chain** pulls it in again: from under the first one's roof back round a wheel behind the second one's heel and forward to the third one's.

Two sections need none, three have one such set, four have two, each in lanes of its own. Every chain keeps its length, whatever is out: that is what its lanes
and wheels are worked out for (``cascades``). The hoses run inside, one folded run from box to box: its turn goes half as far as the box (``loop``).

Places are along the boom (x) and up (z) from its pin, everything in; the sections come from ``telehandler_17.sections``."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .. import kit
from ..kit import FRONT, SIDE, Model
from ..machine_arm import Line
from ..machine_frame import Shape
from ._kit import math

WALL, RIM = .011, .013                  # a box's wall; how far the ring at its mouth stands out
LINK, WIDE = .016, .030                 # the chain: how high its plates are, how wide it is
PAD = .001                              # room at each wear pad: 2 mm from side to side in all
LANES, BACK = (.095, .045), (.030, -.030)          # the extension pairs to each side of the middle; the return chains
STAY = .30                              # a return chain holds under its box's roof so far behind the mouth
R_HOSE, R_TURN, HIGH, LANE = .0065, .085, .050, .058                 # the hoses: thick, their turn, the upper run over the boom's middle line, from lane to lane


@dataclass(frozen=True)
class Cascade:
    """One set of chains: it moves section ``of``. ``nose`` / ``heel`` = (x, z, radius to the chain's middle) of its wheels, on the section before."""
    of: int
    lane: float
    back: float
    stud: tuple                         # where the extension chain begins, on section ``of`` - 2 (x, z)
    nose: tuple
    pull: tuple                         # … and where it ends, on ``of``
    hold: tuple                         # the return chain: on ``of`` - 2, its wheel, on ``of``
    heel: tuple
    lug: tuple


def roof(S, k, axis, inner=False) -> float:
    return axis + S[k][2] + S[k][1] - (WALL if inner else 0.0)


def cascades(S, axis) -> list:
    """The chains of a boom with the sections ``S`` = [(half width, half height, how much lower, begins, ends), …]."""
    out = []
    for c in range(1, len(S) - 1):
        a, b = c - 1, c + 1
        low = (roof(S, c, axis, True) + roof(S, b, axis)) / 2                                      # between the boxes
        r = max(.053, (roof(S, a, axis) + RIM + .016 - low) / 2)
        front = S[a][4] if c == 1 else S[a][4] + .025                                              # (section 2 ends in the yoke the cylinder pushes)
        x = front + r + LINK / 2 + (.004 if c == 1 else .031)
        up = (roof(S, a, axis, True) + roof(S, c, axis)) / 2
        down = min(roof(S, b, axis, True) - .014, up - .090)
        q = (up - down) / 2
        h = min(S[c][3] - .020, S[b][3] - q - LINK / 2 - .006)
        out.append(Cascade(b, LANES[c - 1], BACK[c - 1 if len(S) > 3 else 1], (front + (-.015 if c == 1 else .024), low + 2 * r), (x, low + r, r), (S[b][3] + .085, low), (S[a][4] - STAY, up), (h, down + q, q), (S[b][3] + .045, down)))
    return out


def _arc(x, z, r, a, b, n):
    return [(x + r * math.cos(t), z + r * math.sin(t)) for t in np.linspace(math.radians(a), math.radians(b), n)]


def extension(c: Cascade, first=0.0, second=0.0, third=0.0, n=9) -> list:
    """[(x, z), …] of a chain of the pair; ``first`` … = how far the three boxes it touches are out."""
    x, z, r = c.nose
    return [(c.stud[0] + first, c.stud[1])] + _arc(x + second, z, r, 90, -90, n) + [(c.pull[0] + third, c.pull[1])]


def back(c: Cascade, first=0.0, second=0.0, third=0.0, n=9) -> list:
    """The same of the return chain."""
    x, z, r = c.heel
    return [(c.hold[0] + first, c.hold[1])] + _arc(x + second, z, r, 90, 270, n) + [(c.lug[0] + third, c.lug[1])]


def loop(S, axis, k, way, out, n=9) -> list:
    """[(x, z), …] of the folded hoses from section ``k`` to the next one, seen from ``k``, when that is ``out``. The first begins at the block behind the opening."""
    up, down = axis + HIGH, axis + HIGH - 2 * R_TURN
    a, b = (up, down) if k % 2 == 0 else (down, up)                                                  # each begins where the one before ended
    x0, x1 = (.112 if k == 0 else S[k][3] + .045), S[k + 1][3] + .045 + out
    arc = _arc(S[k + 1][3] + .30 + way / 2 + out / 2, axis + HIGH - R_TURN, R_TURN, 90, -90, n)
    return [(x0, a), *(arc if a > b else arc[::-1]), (x1, b)]


def lane(k) -> float:
    """How far to the left the folded hoses from section ``k`` run."""
    return (1 - k) * LANE


def lines(S, axis, names, L, way) -> list:
    """The chains and folded hoses of the machine's boom. ``L(x, y, z)`` = a place from the pin -> the machine's, ``way`` = how far each section slides."""
    out = []

    def chain(c, y, run):
        P = run(c)
        nodes = [c.of - 2] + [c.of - 1] * (len(P) - 2) + [c.of]
        return lambda at, p: [at(names[k], L(x, y, z), names[c.of - 2]) for (x, z), k in zip(P, nodes)]

    def folded(k):
        def path(at, p):
            far = float((at(names[k + 1], L(0), names[k]) - np.asarray(L(0)))[0])
            return [L(x, lane(k), z) for x, z in loop(S, axis, k, way, far)]
        return path
    for i, c in enumerate(cascades(S, axis)):
        for s, t in ((1, "left"), (-1, "right")):
            out.append(Line(f"boom_chain_{i + 1}{t[0]}", f"Chain that pulls section {c.of + 1} out, {t}", names[c.of - 2], chain(c, s * c.lane, extension), "tele17_chain", {"wide": WIDE, "thick": LINK}))
        out.append(Line(f"boom_chain_{i + 1}b", f"Chain that pulls section {c.of + 1} in", names[c.of - 2], chain(c, c.back, back), "tele17_chain", {"wide": .026, "thick": LINK}))
    for k in range(len(S) - 1):
        out.append(Line(f"boom_fold_{k + 1}", f"Folded hoses to section {k + 2}", names[k], folded(k), "tele17_fold", {"r": R_HOSE}))
    return out


# --------------------------------------------------------------------------------------------- the shapes of the lines
def _out(P):
    d = np.gradient(P, axis=0)
    n = np.stack([d[:, 2], 0 * d[:, 0], -d[:, 0]], 1)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)


def _straight(P):
    """The points with one more at each end of a long run, so that it stays flat."""
    out = [P[0]]
    for a, b in zip(P[:-1], P[1:]):
        d = np.linalg.norm(b - a)
        if d < 1e-4:
            continue
        if d > .12:
            out += [a + (b - a) * .004 / d, b - (b - a) * .004 / d]
        out.append(b)
    return np.array(out)


def chain(v) -> Model:
    """A leaf chain: its rows of plates, and their pins where it lies open on the boom."""
    if v.level == "light":
        return Model([])
    P, w, t = _straight(np.array(v.points, float)), v.wide / 2, v.thick / 2
    band = lambda a, b, u=t: kit.bar("CHAIN", "grease", P, [(-u, a), (u, a), (u, b), (-u, b)], _out(P))                                  # noqa: E731
    if v.level != "close":
        return Model([band(-w, w)])
    out = [band(-w, -w * .42), band(-w * .36, w * .36, t * .80), band(w * .42, w)]
    a, b = np.array(v.points[0], float), np.array(v.points[1], float)
    n = min(int(np.linalg.norm(b - a) / .0381), 100) if v.wide > .028 else 0                           # (the return chain runs inside)
    return Model(out + [kit.tube("CHAIN PIN", "worn", [q - [0, w * 1.10, 0], q + [0, w * 1.10, 0]], t * .36, 4) for q in (a + (b - a) * (i + .5) / max(n, 1) for i in range(n))])


def fold(v) -> Model:
    """Three hoses side by side in their folded run, the turn on a smooth liner."""
    if v.level == "light":
        return Model([])
    P, r = np.array(v.points, float), v.r
    if v.level != "close":
        P = _straight(P[[0, *range(1, len(P) - 1, 2), len(P) - 1]])
        return Model([kit.bar("HOSE", "hose", P, [(-r, -.021), (r, -.021), (r, .021), (-r, .021)], _out(P))])
    Q = P[1:-1]
    P = _straight(P)
    out = [kit.tube("HOSE", "hose", P + [0, y, 0], r, 5) for y in (-.0145, 0, .0145)]
    c = (Q[0] + Q[-1]) / 2
    n = (Q - c) / np.linalg.norm(Q - c, axis=1, keepdims=True)
    out.append(kit.bar("HOSE LINER", "zinc", Q - n * (r + .0015), [(-.001, -.026), (.001, -.026), (.001, .026), (-.001, .026)], n))
    for a, b in ((P[0], P[1]), (P[-1], P[-2])):                                                       # the double clamps at both ends
        d = (b - a) / np.linalg.norm(b - a)
        out.append(kit.rbox("FITTING CLAMP", "black", (.022, .052, .024), a + d * .030, 0, 0))
        out += [kit.tube("HOSE END", "zinc", [a + [0, y, 0] - d * .004, a + [0, y, 0] + d * .016], r * 1.35, 6) for y in (-.0145, 0, .0145)]
    return Model(out)


# --------------------------------------------------------------------------------------------- what sits on the boxes
def slots(S, axis, k) -> list:
    """[(from, to, middle across, half its width)] cut out of section ``k``'s roof for its wheels, open at the box's end."""
    out = []
    for c in cascades(S, axis):
        if c.of - 1 == k:
            (x, _z, r), (h, _w, q) = c.nose, c.heel
            out += [(x - r - LINK / 2 - .004, S[k][4], s * c.lane, WIDE / 2 + .004) for s in (1, -1)]
            if h + q + LINK / 2 > S[k][3]:
                out.append((S[k][3], h + q + LINK / 2 + .004, c.back, .018))
    return out


def _wheel(T, x, y, z, r, w, n):
    g, f = r - LINK / 2, r + LINK / 2 - .002
    p = T.revolve("CHAIN WHEEL", "castiron", [(0, -w - .003), (f, -w - .003), (f, -w), (g, -w), (g, w), (f, w), (f, w + .003), (0, w + .003)], n, "y")
    return p.moved(t=(x, y, z))


def on_box(T, S, axis, k) -> list:
    """What the chains and hoses need on section ``k``: studs, wheels between their cheeks, bridges, clamps, stops."""
    if T.light() or len(S) < 3:
        return []
    ps, close, w0 = [], T.close(), WIDE / 2
    box = lambda name, mat, size, at: T.rbox(name, mat, size, at, 0, 0)                              # noqa: E731
    for c in cascades(S, axis):
        a, b, top = c.of - 2, c.of - 1, roof(S, k, axis)
        if k == a:                                                                                  # the pair's studs: through a block on the roof; on section 2 the yoke is the block
            x, z = c.stud
            e, h = (x - .078, .020) if a == 0 else (S[a][4] + .025, .040)
            for s in (1, -1):
                y = s * c.lane
                if a == 0:
                    ps.append(T.slab("CHAIN STUD BLOCK", "blackpaint", [(y - .026, top - .001), (y + .026, top - .001), (y + .020, z + .020), (y - .020, z + .020)], FRONT, e - h, e, 0))
                ps.append(T.tube("CHAIN STUD", "zinc", [(e - h - .050, y, z), (x - .014, y, z)], .010, 10 if close else 5))
                if close:
                    ps += [T.tube("CHAIN NUT", "zinc", [(e - h - q - .015, y, z), (e - h - q, y, z)], .0165, 6) for q in (.001, .019)]
                    ps.append(box("CHAIN CLEVIS", "forged", (.034, .026, .015), (x - .006, y, z)))
            ps.append(box("CHAIN LUG", "blackpaint", (.050, .034, .018), (c.hold[0] + .018, c.back, roof(S, k, axis, True) - .0095)))
        if k == b:                                                                                  # the pair's wheels on one shaft, the return's behind the heel
            (x, z, r), (h, hz, q) = c.nose, c.heel
            for s in (1, -1):
                ps.append(_wheel(T, x, s * c.lane, z, r, w0 + .001, 15 if close else 10))
                for d in (-1, 1):
                    y = s * c.lane + d * (w0 + .0075)
                    ps.append(T.slab("WHEEL CHEEK", "blackpaint", [(x - r - .030, top - .014), (S[k][4] - .002, top - .014), (x + .024, z), (x + .012, z + .024), (x - .012, z + .024)], SIDE, y - .003, y + .003, 0))
            y = c.lane + w0 + .020
            ps += [T.tube("WHEEL SHAFT", "zinc", [(x, -y, z), (x, y, z)], .0125, 12 if close else 6), _wheel(T, h, c.back, hz, q, .0135, 12 if close else 8)]
            for d in (-1, 1):
                y, e = c.back + d * .0215, top - WALL
                ps.append(T.slab("WHEEL CHEEK", "blackpaint", [(h - .020, hz - .016), (h + .016, hz - .016), (S[k][3] + .055, e - .012), (S[k][3] + .055, e + .001), (h + .010, e + .001), (h - .020, hz + .022)], SIDE, y - .0025, y + .0025, 0))
            ps.append(T.tube("WHEEL SHAFT", "zinc", [(h, c.back - .028, hz), (h, c.back + .028, hz)], .010, 10 if close else 5))
        if k == c.of:                                                                               # the bridge on its heel the pair pulls at, the return's lug under its roof
            x, z = c.pull
            ps.append(box("CHAIN BRIDGE", "blackpaint", (.052, 2 * c.lane + .044, max(z - LINK / 2 - top - .0005, .003)), (x - .012, 0, (top + z - LINK / 2 - .0005) / 2)))
            ps += [box("CHAIN CLEVIS", "forged", (.030, WIDE + .008, LINK + .001), (x - .014, s * c.lane, z)) for s in (1, -1)]
            (x, z), inside = c.lug, roof(S, k, axis, True)
            ps.append(box("CHAIN LUG", "blackpaint", (.016, .036, inside - z + .014), (x + .020, c.back, (inside + z - .014) / 2)))
            if close:
                ps.append(T.tube("CHAIN STUD", "zinc", [(x, c.back, z), (x + .066, c.back, z)], .008, 8))
                ps += [T.tube("CHAIN NUT", "zinc", [(x + .029 + q, c.back, z), (x + .041 + q, c.back, z)], .0145, 6) for q in (0, .014)]
    if k and close:
        ps += clamps(T, S, axis, k) + shoes(T, S, axis, k)
    return ps


def clamps(T, S, axis, k) -> list:
    """The plate at section ``k``'s heel where one folded run ends and the next begins, with the bends that join them."""
    n, x, low = len(S), S[k][3] + .045, k % 2 == 1                                                   # ``low``: which of the two runs meets here
    z = axis + HIGH - (2 * R_TURN if low else 0)
    ys = [lane(k - 1)] + ([lane(k)] if k < n - 1 else [])
    y0, y1 = min(ys) - .026, max(ys) + .026
    edge = axis + S[k][2] - S[k][1] + WALL if low else roof(S, k, axis, True)
    q0 = (-.0145, 0, .0145)
    z0, z1 = sorted((z + (.014 if low else -.014), edge))
    flat = kit.cross([(y0, z0), (y1, z0), (y1, z1), (y0, z1)])
    for c in cascades(S, axis):                                                                      # a window where a return chain goes through
        if c.of - 1 <= k <= c.of:
            r = c.lug[1]
            flat = flat - kit.cross([(c.back - .018, r - .014), (c.back + .018, r - .014), (c.back + .018, r + .014), (c.back - .018, r + .014)])
    q = sorted(flat.to_polygons(), key=lambda q: -np.ptp(q, axis=0).prod())
    ps = [T.slab("FITTING PLATE", "zinc", np.asarray(q[0]), FRONT, x - .007, x - .001, 0, holes=[np.asarray(h) for h in q[1:]])]
    if k < n - 1:                                                                                    # over to the next lane
        return ps + [T.tube("HOSE", "hose", [(x - .008, ys[0] + q, z), (x - .026 - .012 * i, ys[0] + q, z), (x - .026 - .012 * i, ys[1] + q, z), (x - .008, ys[1] + q, z)], .0055, 5) for i, q in enumerate(q0)]
    e, f = axis + S[k][2] + S[k][1] - WALL - .012, z - (.018 if low else 0)                           # and on: up between two lanes, then under the last one's roof to the couplings on the head
    out = []
    for i, q in enumerate(q0):
        u = x - .022 - .014 * i
        out.append(T.tube("PIPE", "zinc", [(x - .008, ys[0] + q, z), (u, ys[0] + q, z), *([(u, ys[0] + q, f)] if low else []), (u, .029, f), (u, .029, e), (u, .060 + q * .83, e + .001), (S[k][4] - .30, .060 + q * .83, e)], .0055, 5))
    return ps + out


def shoes(T, S, axis, k) -> list:
    """Behind: the pads that hold the heel in its box from inside, and the stops that keep it there."""
    (w, h, off, s0, _e), (W, H, o, _s, _f) = S[k], S[k - 1]
    m, top, low = axis + off, roof(S, k - 1, axis, True), axis + o - H + WALL
    gap = lambda a, b: max(b - a - PAD, .003)                                                        # noqa: E731
    x, ps = s0 + .050, []
    for s in (1, -1):
        g = gap(w, W - WALL)
        ps.append(T.rbox("HEEL SHOE", "black", (.070, g, .045), (x, s * (w + g / 2), m - .06), 0, 0))
        g = gap(low, m - h)
        ps.append(T.rbox("HEEL SHOE", "black", (.070, .045, g), (x, s * .040, m - h - g / 2), 0, 0))
        g = gap(m + h, top)
        ps.append(T.rbox("HEEL SHOE", "black", (.030, .022, g), (s0 + .018, s * (w - .042), m + h + g / 2), 0, 0))
        ps.append(T.rbox("HEEL STOP", "steel", (.012, .008, .050), (s0 + .105, s * (w + .004), m + .03), 0, 0))
    return ps


def behind(T, S, axis) -> list:
    """What one sees first through the opening behind: the block all hoses go through, its bracket, its three ferrules, its hoses down from the roof."""
    if T.light():
        return []
    y, z = lane(0), axis + .055
    ps = [T.rbox("MANIFOLD", "zinc", (.060, .200, .100), (.012, 0, z), .003, 1), T.rbox("MANIFOLD BRACKET", "blackpaint", (.050, 2 * (S[0][0] - WALL), .010), (.012, 0, z - .055), 0, 0)]
    if T.close():
        ps += [T.tube("FERRULE", "zinc", [(.040, y + q, axis + HIGH), (.112, y + q, axis + HIGH)], .0085, 6) for q in (-.0145, 0, .0145)]
        ps += [q for u in (-.080, -.030) for q in T.bolt((-.018, u, z - .030), (-1, 0, 0), .010)]
        r = axis + S[0][1]
        for i, q in enumerate((-.012, -.046, -.080) if len(S) > 3 else (.012, .046, .080)):                                                   # each comes down through the roof, in front of the pin's tube
            ps.append(T.tube("SUPPLY HOSE", "hose", [(.29 + .06 * i, .165, r + .050), (.17, .110 - .02 * i, r + .034), (.128, q, r + .012), (.120, q, axis + .170), (.070, q, axis + .138), (.024, q, axis + .126)], .0095, 7, spline=2))
            ps.append(T.tube("FERRULE", "zinc", [(.018, q, axis + .104), (.022, q, axis + .128)], .0135, 6))
    return ps


def standing(S, axis, out, way, level) -> list:
    """The chains and hoses as parts where they stand when each section is ``out`` from the one before it (for the machine drawn in one piece)."""
    from types import SimpleNamespace as V
    ps = []
    for c in cascades(S, axis):
        a = (c.of - 2) * out
        for run, y, w in ((extension, c.lane, WIDE), (extension, -c.lane, WIDE), (back, c.back, .026)):
            ps += chain(V(level=level, points=[(x, y, z) for x, z in run(c, a, a + out, a + 2 * out)], wide=w, thick=LINK)).parts
    for k in range(len(S) - 1):
        ps += fold(V(level=level, points=[(x + k * out, lane(k), z) for x, z in loop(S, axis, k, way, out)], r=R_HOSE)).parts
    return ps


MODULES = (Shape("tele17_chain", "Chain in the boom", chain, budget=(2600, 160, 0), asks=("points", "wide", "thick")), Shape("tele17_fold", "Folded hoses in the boom", fold, budget=(1100, 160, 0), asks=("points", "r")))
