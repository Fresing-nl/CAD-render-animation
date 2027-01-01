"""What lies on a trailer, how it is tied down, and which trailer a machine needs (task 0884k; no Blender).

**Tying down.** ``lash(blocks, …)`` works out straps, chains, a net or a cover for anything that can say how it looks from the front: a
``Block`` = from ``d0`` to ``d1`` metres behind the load's front, an outline ``section`` [(y, z)] seen along the trailer and, for chains, the four
``grips`` a chain can take hold of. A strap is a taut string: the convex outline round the load, over the edge of the bed, down to its hook. The
answer is plain numbers (nested tuples), so a trailer that carries the same is the same shape. ``draw(bench, plan)`` = its shapes.
The app's own loads (``trailer_loads/goods.py`` …) and a machine of the user (``blender/vehicle_loads.py``) are tied down by the same code.

**Which trailer.** ``which(length, width, height, tonnes)`` = up to three trailers of different kinds that can carry it, the ordinary ones first,
each with why, the size of the whole transport and what of it is larger than the law allows. **An estimate for the picture, no transport plan.**

Places: d to the rear from the load's front, y to the left, z up from the bed.
"""
from __future__ import annotations

import importlib
import math
from dataclasses import dataclass, field, replace

import numpy as np

HOWS_SEEN = (("auto", "As this load usually is", 8), ("straps", "Straps", 1), ("chains", "Chains", .3), ("net", "Net", .3), ("cover", "Cover", .6), ("none", "Nothing", 0))
EVERY = 1.25                            # metres between two straps
OUT = .008                              # how far a hook stands out of the bed's edge
EDGE_Z = .017                           # a bed's rail stands this much over its floor
HOOK_Z = -.115                          # where the hook holds, under the edge
AIR = .007                              # between the load and a strap: a corner guard fits in
CHAIN_REACH = (.35, 1.7)                # metres a chain runs along the bed, least and most
FLAG = 1.0                              # a load that stands out this far behind the bed gets a board and a flag


@dataclass(frozen=True)
class Block:
    d0: float
    d1: float
    section: tuple                      # ((y, z), …): any points, their convex outline counts
    grips: tuple = ()                   # ((d, y, z), …) of the left side; the right side is ``grips_r`` or its mirror image
    grips_r: tuple = ()


def box(d0, d1, half, high, grips=(), low=0.0) -> Block:
    return Block(d0, d1, ((-half, low), (half, low), (half, high), (-half, high)), tuple(grips))


def hull(P) -> np.ndarray:
    """The convex outline of points (y, z), anticlockwise from its lowest point on the right."""
    P = np.unique(np.round(np.asarray(P, float), 5), axis=0)
    if len(P) < 3:
        return P

    def half(Q):
        out = []
        for p in Q:
            while len(out) > 1 and (out[-1][0] - out[-2][0]) * (p[1] - out[-2][1]) - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0]) <= 1e-9:
                out.pop()
            out.append(p)
        return out[:-1]
    return np.array(half(P) + half(P[::-1]))


def _grown(H, by) -> np.ndarray:
    """An outline a little larger all round: every corner moved out along its two edges' normals."""
    if len(H) < 3:
        return H
    a = np.roll(H, -1, 0) - H
    n = np.stack([a[:, 1], -a[:, 0]], 1) / np.maximum(1e-9, np.linalg.norm(a, axis=1))[:, None]
    m = n + np.roll(n, 1, 0)                                          # (round a sharp corner two points, else one: a guard sits on it)
    k = np.einsum("ij,ij->i", m, m) / 2
    sharp = k < .6
    return np.concatenate([(H + m / k[:, None].clip(.05) * by)[~sharp], (H + n * by)[sharp], (H + np.roll(n, 1, 0) * by)[sharp]])


def _calm(P, least=math.radians(7)) -> np.ndarray:
    """A path without points that hardly turn it (a round load has very many)."""
    out, was = [P[0]], None
    for a, b, c in zip(P, P[1:], P[2:]):
        t = math.atan2(c[1] - b[1], c[0] - b[0])
        was = math.atan2(b[1] - a[1], b[0] - a[0]) if was is None else was
        if b[1] == EDGE_Z or abs((t - was + math.pi) % (2 * math.pi) - math.pi) >= least:
            out.append(b)
            was = t
    return np.array([*out, P[-1]])


def over(section, wide, air=AIR, hook=HOOK_Z) -> np.ndarray:
    """A strap's way over this outline: from the hook on the left, over the bed's edge and the load, to the hook on the right [(y, z)]."""
    y = wide / 2 + OUT
    S = _grown(hull(section), air) if len(section) > 2 else np.asarray(section, float).reshape(-1, 2)
    H = hull(np.concatenate([S[S[:, 1] > EDGE_Z] if len(S) else S, [(y, EDGE_Z), (-y, EDGE_Z), (y, hook), (-y, hook)]]))
    i = int(np.argmin(np.linalg.norm(H - (y, hook), axis=1)))
    H = np.roll(H, -i, 0)
    j = int(np.argmin(np.linalg.norm(H - (-y, hook), axis=1)))
    return _calm(H[:j + 1])


def _at(blocks, d) -> tuple:
    """The outline at d; between two blocks the nearer one's."""
    return min(blocks, key=lambda b: max(b.d0 - d, d - b.d1, 0.0)).section


def _free(d, busy, room, lo, hi) -> float:
    """The place nearest to d that is not taken by a stake or a post."""
    for step in (0.0, *(s * k * .02 for k in range(1, 16) for s in (1, -1))):
        if lo <= d + step <= hi and all(abs(d + step - b) > room for b in busy):
            return d + step
    return d


def places(blocks, every=EVERY) -> list:
    """Where straps go: over the middle of a piece, not over the gap between two."""
    spots = []
    for b in blocks:
        n = max(1, round((b.d1 - b.d0) / every))
        spots += [b.d0 + (b.d1 - b.d0) * (k + .5) / n for k in range(n)]
    lo, hi = min(b.d0 for b in blocks), max(b.d1 for b in blocks)
    want = max(1 if hi - lo < .9 else 2, math.ceil((hi - lo) / every - .25))
    if len(spots) <= want:
        return sorted(spots)
    spots = sorted(spots)
    return [spots[round(k)] for k in np.linspace(0, len(spots) - 1, want)]


def room_for_chains(blocks, wide, bed, rings=(), **_more) -> bool:
    """Can a chain go from each corner to a ring beside the load? (Else straps over it do less harm.)"""
    return chains(blocks, wide, bed, rings, 1.0)[1]


def chains(blocks, wide, bed, rings, tonnes) -> tuple:
    """(chains as paths [(d, y, z)], were there places for them): at each end of the load one a side, running away from it to a ring; more for a heavy one."""
    left = [g for b in blocks for g in b.grips]
    right = [g for b in blocks for g in (b.grips_r or tuple((d, -y, z) for d, y, z in b.grips))]
    if len(left) < 2 or len(right) < 2:
        return [], False
    out, y = [], wide / 2 + OUT
    lo, hi = CHAIN_REACH
    for row, side in ((sorted(left), 1), (sorted(right), -1)):
        for g, way in ((row[0], -1), (row[-1], 1)):
            free = (g[0] - bed[0] if way < 0 else bed[1] - g[0]) - .06
            if free < lo:
                return [], False
            want = min(hi, free, max(lo, 1.1 * max(g[2], .4)))
            spots = [r for r in rings if lo <= way * (r - g[0]) <= min(free, hi)]
            d = min(spots, key=lambda r: abs(way * (r - g[0]) - want)) if spots else g[0] + way * want
            out.append(_string(g, (d, side * y, HOOK_Z)))
    return out, True


def _string(a, b) -> tuple:
    """From a grip to a ring: over the bed's edge when that is in the way."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    s = math.copysign(1, b[1])
    t = (a[2] - EDGE_Z) / (a[2] - b[2]) if a[2] > EDGE_Z else 0.0
    if s * a[1] < s * b[1] and t > 0:                                 # (a load wider than the bed: the chain runs down its outside)
        return tuple(a), (a[0] + (b[0] - a[0]) * t, b[1], EDGE_Z), tuple(b)
    return tuple(a), tuple(b)


def lash(blocks, how="straps", wide=2.55, bed=(-1.0, 14.0), rings=(), busy=(), gaps=(), tonnes=1.0, every=EVERY, behind=0.0, wider=False, section=None, whole=None) -> tuple:
    """The plan: ((what, points), …). ``bed`` = from where to where the bed reaches, ``rings`` = where its rings are, ``busy`` = where something stands at its
    edge (d, all from the load's front), ``gaps`` = where there is no bed; ``behind`` = metres the load stands out behind the bed; ``section(d)`` = its outline there, when the blocks' is too rough;
    ``whole`` = the load's (length, width, height), for a net or a cover over all of it."""
    blocks = sorted(blocks, key=lambda b: b.d0)
    if not blocks:
        return ()
    out = []
    d0, d1 = blocks[0].d0, max(b.d1 for b in blocks)
    lo, hi = max(d0, bed[0]) + .03, min(d1, bed[1]) - .03
    at = section or (lambda d: _at(blocks, d))

    def string(d, what, extra=()):
        for a, b in gaps:                                             # (nothing to hook into between the halves of a bed)
            if a - .10 < d < b + .10:
                d = a - .12 if d - a < b - d else b + .12
        d = _free(min(hi, max(lo, d)), busy, .075, lo, hi)
        near = [r for r in rings if abs(r - d) < .16 and lo <= r <= hi and all(abs(r - b) > .075 for b in busy)]
        d = min(near, key=lambda r: abs(r - d)) if near else d
        if any(w == what and abs(P[0][0] - d) < .12 and len(P) > 3 for w, P in out if w in ("strap", "chain")):
            return
        S = np.concatenate([np.asarray(at(d), float).reshape(-1, 2), np.asarray(extra, float).reshape(-1, 2)])
        out.append((what, tuple((round(d, 4), round(float(y), 4), round(float(z), 4)) for y, z in over(S, wide))))

    if how == "chains":
        got, there = chains(blocks, wide, bed, rings, tonnes)
        out += [("chain", tuple(tuple(round(float(c), 4) for c in p) for p in path)) for path in got]
        n = max(0, math.ceil((tonnes - 12) / 12)) if there else max(2, math.ceil(tonnes / 8))
        for k in range(min(n, 6, max(2, int((d1 - d0) / .5)))):
            string(d0 + (d1 - d0) * (k + 1) / (n + 1) if there else d0 + (d1 - d0) * (k + .5) / n, "chain")
    elif how in ("net", "cover"):
        out.append((how, _skin(blocks, whole)))
        S = _merged(blocks, whole)
        n = max(2, math.ceil((d1 - d0) / (2.4 if how == "net" else 1.6)))
        for k in range(n):
            string(d0 + (d1 - d0) * (k + .5) / n, "strap", _grown(hull(S), .048))
    elif how == "straps":
        for d in places(blocks, every):
            string(d, "strap")
    if behind > FLAG - 1e-6:
        S = np.asarray(blocks[-1].section, float)
        out.append(("behind", ((round(d1, 4), 0.0, round(float(S[:, 1].min() * .4 + S[:, 1].max() * .6), 4)),)))
    if wider:
        y = max(float(np.abs(np.asarray(b.section, float)[:, 0]).max()) for b in blocks)
        out.append(("wide", tuple((round(d, 4), round(y, 4), .45) for d in (max(bed[0] + .02, d0 - .10), min(bed[1] - .02, d1 + .10)))))
    return tuple(out)


def _merged(blocks, whole=None) -> np.ndarray:
    S = np.concatenate([np.asarray(b.section, float).reshape(-1, 2) for b in blocks])
    if whole:
        top = S[:, 1].max()
        S = np.concatenate([S, S[S[:, 1] > top - .13] * (1, 0) + (0, max(top, whole[2])), [(q * whole[1] / 2, .06) for q in (-1, 1)]])
    return S


def _skin(blocks, whole=None) -> tuple:
    """A net's or a cover's outline [(y, z)] over the whole load, first (from, to) along the trailer."""
    S = _merged(blocks, whole)
    H = _grown(hull(np.concatenate([S, S * (1, 0) + (0, .06)])), .035)
    H = hull(np.maximum(H, (-99, .06)))
    d0, d1 = (0.0, whole[0]) if whole else (blocks[0].d0, max(b.d1 for b in blocks))
    return (round(d0 - .025, 4), round(d1 + .025, 4)), *((round(float(y), 4), round(float(z), 4)) for y, z in _calm(np.concatenate([H, H[:1]]))[:-1])


# --------------------------------------------------------------------------------------------- the shapes
def draw(s, plan) -> None:
    """Draw a plan on a ``trailer_chassis._kit.Bench``."""
    for what, pts in plan:
        {"strap": _strap, "chain": _chain, "net": _net, "cover": _cover, "behind": _behind, "wide": _wide}[what](s, pts)


def _corners(P) -> list:
    """Where a string over the load turns by more than 40 degrees: [(point, direction in, direction out)]."""
    out = []
    for a, b, c in zip(P, P[1:], P[2:]):
        u, w = b - a, c - b
        u, w = u / np.linalg.norm(u), w / np.linalg.norm(w)
        if u @ w < math.cos(math.radians(40)) and b[2] > EDGE_Z + .06:
            out.append((b, u, w))
    return out


def _guard(s, b, u, w, mat="black") -> None:
    """An angle of plastic under a strap, on the load's edge."""
    from .kit import part
    half, long, t = .075, .085, AIR - .0015
    n1, n2 = np.array([0, u[2], -u[1]]), np.array([0, w[2], -w[1]])   # out of the load (the string runs over it from the left to the right)
    n1, n2 = n1 if n1 @ (u - w) > 0 else -n1, n2 if n2 @ (w - u) < 0 else -n2
    inner = [b - u * long - n1 * t, None, b + w * long - n2 * t]
    k = np.linalg.lstsq(np.stack([u, -w], 1), (inner[2] - inner[0]), rcond=None)[0][0]
    inner[1] = inner[0] + u * k
    outer = [b - u * long, b, b + w * long]
    o = np.array([*outer, *inner[::-1]])
    x = s.x(b[0])
    V = np.concatenate([np.c_[np.full(6, x - half), o[:, 1:]], np.c_[np.full(6, x + half), o[:, 1:]]])
    cap = [(0, 1, 4), (0, 4, 5), (1, 2, 3), (1, 3, 4)]
    T = [t3 for q in cap for t3 in (q, tuple(6 + i for i in q[::-1]))]
    for i in range(6):
        j = (i + 1) % 6
        T += [(j, i, 6 + i), (j, 6 + i, 6 + j)]
    T = np.array(T)
    c = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    if np.einsum("ij,ij->i", V[T[:, 0]] - V.mean(0), c).sum() < 0:
        T = T[:, ::-1]
    s.add(part("CORNER GUARD", mat, V, T, 30))


def _straight(P, low=.12) -> tuple:
    """The place of a ratchet: on the longest straight piece at the left, where a hand reaches it, else on top: (middle, direction, how long the piece is)."""
    size = lambda i: np.linalg.norm(P[i + 1] - P[i])                  # noqa: E731
    steep = [i for i in range(len(P) // 2) if P[i + 1][2] - P[i][2] > .5 * size(i) and size(i) > .40]
    best = max(steep or range(len(P) - 1), key=size)
    a, b = P[best], P[best + 1]
    n = np.linalg.norm(b - a)
    k = min(max(low + .15, .42 * n), .75, max(.5 * n, n - .22))
    return a + (b - a) * k / n, (b - a) / n, n


def _frame(up, s_y) -> np.ndarray:
    """Axes for a thing on a string: x along the trailer, z along the string, y out."""
    z = up / np.linalg.norm(up)
    x = np.array([1.0, 0, 0]) - z * z[0]
    x /= np.linalg.norm(x)
    y = np.cross(z, x)
    if y[1] * s_y < 0:
        x, y = -x, -y
    return np.stack([x, y, z], 1)


def _put(s, parts, at, R) -> None:
    c = np.array([s.x(at[0]), at[1], at[2]])
    s.add(*[p.moved(R=R, t=c) for p in parts])


def _hook(s, p, side) -> None:
    # Hook on a removable rail cleat. The shoulder sits on the face of the
    # edge beam. The retaining toe wraps behind the pin between its cheeks.
    d, y, z = p
    if not s.near:
        s.box("STRAP ANCHOR", "steel", (d - .035, d + .035), (y - side * .025, y + side * .008), (z - .01, z + .03), 0)
        return
    s.box("ANCHOR PLATE", "galv", (d - .046, d + .046), (y - side * .013, y - side * .006), (z - .021, z + .047), .002)
    for k in (-1, 1):
        s.box("ANCHOR CHEEK", "galv", (d + k * .029, d + k * .038), (y - side * .007, y + side * .020), (z - .020, z + .012), .002)
    s.tube("ANCHOR PIN", "steel", [(d + x, y + side * .008, z - .007) for x in (-.041, .041)], .007, 10 if s.close else 6)
    s.box("STRAP HOOK", "steel", (d - .024, d + .024), (y - side * .004, y), (z - .018, z + .035), .002)
    s.box("HOOK TOE", "steel", (d - .024, d + .024), (y - side * .004, y + side * .021), (z - .019, z - .014), .001)
    s.box("HOOK RETURN", "steel", (d - .024, d + .024), (y + side * .015, y + side * .021), (z - .014, z + .002), .001)


def _strap(s, pts) -> None:
    from .kit import bar, rbox, revolve
    P = np.array(pts, float)
    Q = np.array([(s.x(d), y, z) for d, y, z in P])
    t = np.gradient(Q, axis=0)
    out = np.cross(np.array([1.0, 0, 0]), t)
    out = out if out[len(out) // 2][2] > 0 else -out
    sec = [(0, -.025), (.003, -.025), (.003, .025), (0, .025)]
    s.add(bar("STRAP", "strap", Q, sec, out, angle=20))
    for q, side in ((P[0], math.copysign(1, P[0][1])), (P[-1], math.copysign(1, P[-1][1]))):
        _hook(s, q, side)
    if not s.near:
        return
    for b, u, w in _corners(P):
        _guard(s, b, u, w, "orange_plate")
    at, up, n = _straight(P)
    if n < .40:
        return
    side = math.copysign(1, P[0][1])
    R = _frame(np.array([0, up[1], up[2]]), side)
    parts = [rbox("RATCHET", "galv", (.062, .030, .15), (0, .019, 0), .004, 0), rbox("RATCHET HANDLE", "black", (.050, .014, .11), (0, .042, .045), .004, 0)]
    if s.v.close:
        parts += [revolve("RATCHET SPOOL", "steel", [(0, -.042), (.013, -.042), (.013, .042), (0, .042)], 10, "x", 30).moved(t=(0, .034, -.045)),
                  rbox("RATCHET PLATE", "steel", (.004, .040, .16), (.034, .022, .0), .001, 0), rbox("RATCHET PLATE", "steel", (.004, .040, .16), (-.034, .022, .0), .001, 0),
                  rbox("STRAP END", "strap", (.050, .003, .34), (0, .006, -.24), 0, 0)]
    _put(s, parts, at, R)


def _links(s, a, b, wire=.0050, pitch=.031) -> None:
    """A chain from a to b (in the shape's coordinates): links, each turned a quarter from the one before; from further away a cross of two bands."""
    from .kit import bar, join, tube
    v = b - a
    n = float(np.linalg.norm(v))
    if not s.near:
        s.add(tube("CHAIN", "steel", [a, b], .010, 3))
        return
    R = _frame(v, 1)
    if not s.v.close:
        for q in (0, 1):
            w = R[:, q]
            s.add(bar("CHAIN", "steel", [a, b], [(-.0135, -.004), (.0135, -.004), (.0135, .004), (-.0135, .004)], w))
        return
    count = max(1, round(n / pitch))
    half, wide = n / count / 2 + wire * .9, .0105
    ring = [(wide, half - wide), (0, half), (-wide, half - wide), (-wide, wide - half), (0, -half), (wide, wide - half)]
    out = []
    for k in range(count):
        c = a + v * (k + .5) / count
        u = R[:, k % 2]
        out.append(tube("CHAIN", "steel", [c + u * p + R[:, 2] * q for p, q in ring], wire, 4, closed=True))
    s.add(join(out, "CHAIN"))


def _chain(s, pts) -> None:
    from .kit import revolve, rbox
    P = np.array(pts, float)
    Q = np.array([(s.x(d), y, z) for d, y, z in P])
    for a, b in zip(Q, Q[1:]):
        if np.linalg.norm(b - a) > .02:
            _links(s, a, b)
    if not s.near:
        return
    _hook(s, P[-1], math.copysign(1, P[-1][1]))
    if len(P) > 3:
        _hook(s, P[0], math.copysign(1, P[0][1]))
        for b, u, w in _corners(P):
            _guard(s, b, u, w)
    # the tensioner: a sleeve between two threads, its handle
    a, b, = (Q[0], Q[1]) if len(P) > 3 else (Q[-2], Q[0]) if len(P) > 2 else (Q[-1], Q[0])
    n = np.linalg.norm(b - a)
    if n < .55:
        return
    k = min(.5 * n, .55)
    R = _frame(b - a, math.copysign(1, a[1]))
    n8 = 10 if s.v.close else 6
    parts = [revolve("CHAIN TENSIONER", "orange_plate", [(0, -.13), (.021, -.13), (.021, .13), (0, .13)], n8, "z", 30), revolve("TENSIONER THREAD", "steel", [(0, -.22), (.0115, -.22), (.0115, .22), (0, .22)], n8, "z", 30),
             rbox("TENSIONER HANDLE", "black", (.018, .030, .24), (0, .034, .07), .004, 0)]
    c = a + (b - a) * k / n
    s.add(*[p.moved(R=R, t=c) for p in parts])


def _ring_points(outline, step) -> np.ndarray:
    """An outline without its bottom, from one side over the top to the other, a point about every ``step``."""
    P = np.asarray(outline, float)
    low = P[:, 1].min() + .02
    i = max((k for k in range(len(P)) if P[k][1] <= low), key=lambda k: P[k][0])
    P = np.roll(P, -i, 0)
    P = np.concatenate([P[:1], P[1:]])
    j = min((k for k in range(1, len(P)) if P[k][1] <= low), key=lambda k: P[k][0], default=len(P) - 1)
    P = P[:j + 1]
    out = [P[0]]
    for a, b in zip(P, P[1:]):
        n = max(1, round(float(np.linalg.norm(b - a)) / step))
        out += [a + (b - a) * k / n for k in range(1, n + 1)]
    return np.array(out)


def _net(s, pts) -> None:
    from .kit import bar
    (d0, d1), outline = pts[0], pts[1:]
    step = s.v.pick(.20, .30, .80)
    R = _ring_points(outline, step)
    n = max(2, round((d1 - d0) / step))
    ds = np.linspace(d0, d1, n + 1)
    r = .006
    sec = [(-r, -r), (r, -r), (r, r), (-r, r)] if s.near else [(-r, -r), (r, 0), (-r, r)]
    mid = R.mean(0)
    for d in ds:
        s.add(bar("LOAD NET", "black", [(s.x(d), y, z) for y, z in R], sec, [(0, y - mid[0], z - mid[1] + .3) for y, z in R]))
    for y, z in R:
        s.add(bar("LOAD NET", "black", [(s.x(d0), y, z), (s.x(d1), y, z)], sec, (0, y - mid[0], z - mid[1] + .3)))
    low = R[:, 1].min()
    for d in (d0, d1):                                                # the ends hang down over the load's front and back
        for y, top in _tops(R, step):
            s.add(bar("LOAD NET", "black", [(s.x(d), y, low), (s.x(d), y, top)], sec, (1.0, 0, 0)))
        for z in np.arange(low, R[:, 1].max(), step)[:-1]:
            w = _half_at(R, z)
            s.add(bar("LOAD NET", "black", [(s.x(d), -w, z), (s.x(d), w, z)], sec, (1.0, 0, 0)))


def _half_at(R, z) -> float:
    a = R[R[:, 0] > 0]
    a = a[np.argsort(a[:, 1])]
    return float(np.interp(z, a[:, 1], a[:, 0]))


def _tops(R, step) -> list:
    """[(y, the outline's height there)] across the load."""
    a = R[np.argsort(R[:, 0], kind="stable")]
    lo, hi = a[0][0], a[-1][0]
    ys = np.linspace(lo, hi, max(2, round((hi - lo) / step)) + 1)[1:-1]
    top = lambda y: max(float(p[1] + (q[1] - p[1]) * (y - p[0]) / (q[0] - p[0])) for p, q in zip(R, R[1:]) if abs(q[0] - p[0]) > 1e-6 and min(p[0], q[0]) - 1e-6 <= y <= max(p[0], q[0]) + 1e-6)     # noqa: E731
    return [(float(y), top(y)) for y in ys]


def _cover(s, pts) -> None:
    """A cloth over the load: small folds that grow towards its hem."""
    from .trailer_parts import loft
    (d0, d1), outline = pts[0], pts[1:]
    R = _ring_points(outline, s.v.pick(.12, .22, 3.0))
    low, top = R[:, 1].min(), R[:, 1].max()
    n = max(1, round((d1 - d0) / s.v.pick(.11, .22, 30.0)))
    mid = np.array([0, (low + top) / 2])
    rings = []
    for k, d in enumerate(np.linspace(d0, d1, n + 1)):
        out = R - mid
        out = out / np.maximum(.2, np.linalg.norm(out, axis=1))[:, None]
        hem = 1 - (R[:, 1] - low) / max(.1, top - low)
        fold = (.5 + .5 * np.sin(k * 2.3 + R[:, 0] * 1.7)) * (.004 + .020 * hem ** 1.5) if s.near else 0 * hem
        P = R + out * fold[:, None]
        rings.append(np.c_[np.full(len(P), s.x(d)), P])
    p = loft("LOAD COVER", "sheet", rings, angle=60)
    Z = p.V[p.T][:, :, 2].max(1)
    y = p.V[p.T][:, :, 1]
    s.add(replace(p, T=p.T[~((Z < low + .04) & (y.max(1) - y.min(1) > .5 * np.ptp(R[:, 0])))]))      # (it has no floor)


def _board(s, d, y, z, look) -> None:
    from .kit import FRONT, plate
    s.box("LOAD BOARD", "plate_white", (d - .006, d + .006), (y - .15, y + .15), (z - .15, z + .15), .003, 0)
    for k in (-1, 0, 1):
        o = np.clip(np.array([[-.15 + .15 * k - .075, -.15], [-.15 + .15 * k, -.15], [.15 + .15 * k, .15], [.075 + .15 * k, .15]]), -.146, .146) * [math.copysign(1, y) or 1, 1] + [y, z]
        if abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(o, np.roll(o, -1, 0)))) > 1e-4:
            s.add(plate("LOAD BOARD STRIPE", "lens_red", o, FRONT, s.x(d + .009), s.x(d - .009)))


def _behind(s, pts) -> None:
    """The end of a load that stands out: a board and a flag."""
    (d, _y, z), = pts
    s.box("LOAD BOARD ARM", "steel", (d + .001, d + .02), (-.02, .02), (z - .30, z + .10), .002, 0)
    _board(s, d + .03, 0.0, z, -1)
    if s.near:
        s.tube("LOAD FLAG LINE", "black", [(d + .02, .24, z + .14), (d + .02, .24, z - .02)], .004, 5)
        s.box("LOAD FLAG", "flag", (d + .018, d + .022), (.20, .55), (z - .36, z - .01), 0, 0)


def _wide(s, pts) -> None:
    """A load wider than the bed: a board at each corner, on an arm from the bed."""
    for k, (d, y, z) in enumerate(pts):
        for side in (1, -1):
            _board(s, d, side * (y - .13), z, -1 if k else 1)
            s.box("LOAD BOARD ARM", "galv", (d - .02, d + .02) if k == 0 else (d - .02, d + .02), (side * (y - .13) - .02, side * (y - .13) + .02), (z - .16, z - .12), .002, 0)
            s.box("LOAD BOARD ARM", "galv", (d - .02, d + .02), (side * .9, side * (y - .11)), (z - .20, z - .16), .002, 0)
            s.box("LOAD BOARD ARM", "galv", (d - .02, d + .02), (side * .9 - .02, side * .9 + .02), (.001, z - .16), .002, 0)


# --------------------------------------------------------------------------------------------- which trailer
STARTS = (("trailer_car_flat", "behind a car or a van"), ("trailer_turning_flat", "behind a truck, short and easy to load"), ("semi_flat_long", "the ordinary flat bed: easy to find, loaded from the side with a crane or a forklift"),
          ("semi_low_ramps", "a low bed with ramps: a machine drives on by itself"), ("semi_long_flat", "its bed pulls out for a long load"), ("semi_low_deep", "the lowest bed: a tall machine stays under bridges"),
          ("semi_heavy_flat", "many steered axles for a heavy load"), ("semi_heavy_bridge", "heavy modules with a deep bed between them"))

PLAIN = {"semi_long_flat": 2.5, "semi_low_ramps": 1.0, "semi_low_deep": 3.0, "semi_heavy_flat": 5.0, "semi_heavy_bridge": 7.0}       # how much rarer (and dearer) than a flat bed


@dataclass
class Offer:
    """A trailer that can carry it."""
    spec: dict                          # the trailer, its load "own" on it
    title: str
    why: list                           # sentences
    size: tuple                         # the whole transport: length, width, height
    gross: float                        # tonnes
    over: list                          # what is larger than the law allows, in sentences
    truck: dict = field(default=None)   # with the trailer behind it; None = no truck in the app pulls it
    score: float = 0.0

    @property
    def permit(self) -> bool:
        return bool(self.over)


def own(length, width, height, tonnes) -> dict:
    """The choices for a load that is the user's own: rounded up, so that it fits."""
    up = lambda x, step: round(math.ceil(x / step - 1e-6) * step, 4)      # noqa: E731
    return {"load": "own", "load_length": up(length, .05), "load_width": up(width, .05), "load_height": up(height, .05), "load_tonnes": max(.1, up(tonnes, .1))}


NOTE = "An estimate for the picture, not a transport plan."


def _longer(V, base, need) -> list:
    """What this trailer can do for a load longer than its bed: nothing, a longer bed, pulled out."""
    lay = V.design_of(base).frame.layout(base)
    more = need + .15 - lay.bearing.length
    out = [{}]
    if more > .15:
        for i, now in (("bed", lay.bed), ("length", lay.whole), ("pull", lay.pull)):
            f = V.field_of(base, i)
            if f is not None:
                step = .5 if i == "pull" else .05
                v = min(f.hi, math.ceil((now + more) / step) * step)
                if v > now + .01:
                    out.insert(0, {i: round(v, 3)})
        out.append({**out[0], "front_things": []})                    # (last: without the board at the front)
    return out


def _try(V, design, choices):
    """The trailer with this load as the start has it, else longer, else with a permit; None = it cannot. It stays the trailer it is."""
    base = V.new(V.design(design).kind, design=design)
    names = {f.id for f in V.fields(base)}
    longer = _longer(V, base, choices["load_length"])
    for permit in ("no", "yes"):
        for more in longer:
            for wide in ({}, {"widen": .5}) if permit == "yes" and choices["load_width"] > 3.2 and "widen" in names else ({},):
                try:
                    got = V.change(base, permit=permit, **more, **wide, **choices)
                except ValueError:
                    continue
                if all(got.get(n) == base.get(n) for n in ("frame", "body", "coupling")) and got["load"] == "own" and not V.problems(got):
                    return on_the_road(V, got, {"ramps": "up"})
    return None


def on_the_road(V, sp, wish) -> dict:
    """The trailer ready to drive: its ramps up, behind a truck its legs too – as far as it can."""
    for k, v in wish.items():
        if k in sp and sp[k] != v:
            try:
                got = V.change(sp, **{k: v})
            except ValueError:
                continue
            if not V.problems(got) and all(got.get(n) == sp.get(n) for n in sp if n not in (k, "permit")):
                sp = got
    return sp


def which(length, width, height, tonnes, most=3) -> list:
    """Up to ``most`` trailers for a load of this size, each of another kind, the best first; [] = nothing in the app carries it."""
    V, SP = importlib.import_module(__package__), importlib.import_module(__package__ + ".spec")
    choices, out = own(length, width, height, tonnes), []
    for design, why in STARTS:
        if V.design(design) is None:
            continue
        try:
            t = _try(V, design, choices)
        except ValueError:                                            # (larger than any load can be said)
            t = None
        if t is None:
            continue
        lay = V.design_of(t).frame.layout(t)
        truck = pulled(V, t)
        out.append(_offer(V, SP, lay, t, truck, why, design, choices))
    out.sort(key=lambda o: o.score)
    return out[:most]


def _offer(V, SP, lay, t, truck, why, design, choices):
    L = SP.LEGAL
    s = lay.size()
    row = [(v, V.design_of(v).size(v), x) for v, x in SP.train(truck)] if truck else [(t, s, 0.0)]
    long = max(x + z.front for _v, z, x in row) - min(x + z.rear for _v, z, x in row)
    wide, high = max(z.width for _v, z, _x in row), max(z.height for _v, z, _x in row)
    gross = sum(V.design_of(v).frame.layout(v).gross() for v, _z, _x in row if V.design_of(v).frame is not None)
    n, free = choices["load_length"], lay.lies_on().length
    over = []
    if wide > L["width"] + 1e-4:
        over.append(f"{wide:.2f} m wide (limit {L['width']:.2f} m)")
    if high > L["height"] + 1e-4:
        over.append(f"{high:.2f} m high (limit {L['height']:.2f} m)")
    legal = L["articulated"] if lay.semi else L["road_train"]
    if truck and long > legal + 1e-4:
        over.append(f"{long:.1f} m long (limit {legal:.2f} m)")
    lines = f"{lay.n + lay.nf} axles" if lay.n + lay.nf > 1 else "one axle"
    if gross > 40.05:
        over.append(f"{gross:.0f} t altogether (usual limit 40 t)")
    if lay.permit and not over:
        over.append(f"such a trailer needs one by itself ({lines})")
    told = [why[0].upper() + why[1:], f"The bed is {free:.1f} m long, {lay.lies_on().z:.2f} m above the road; the load needs {n:.1f} m",
            f"{lines} can carry {lay.most:.0f} t here, the load weighs {choices['load_tonnes']:.1f} t".capitalize()]
    if lay.pull:
        told.append(f"Pulled out by {lay.pull:.1f} m")
    if lay.behind > .05:
        told.append(f"The load stands out {lay.behind:.1f} m behind the bed")
    if truck is None and lay.semi:
        told.append("No truck in the app can pull it: the size is the trailer's alone")
    # the plainest that does it: under bridges first, then the least that is out of the ordinary, then the least spare room and tonnes
    bad = (5 + 15 * (high - L["height"]) if high > L["height"] + 1e-4 else 0) + (2 + .5 * (long - legal) if truck and long > legal + 1e-4 else 0) + (3 if lay.permit else 0)
    score = bad + .35 * (free - n) + .06 * max(0, lay.most - choices["load_tonnes"]) + 2.5 * lay.behind + 6 * max(0.0, choices["load_width"] - lay.width - 1.0) + (2 if truck is None and lay.semi else 0) + PLAIN.get(design, 0)
    return Offer(t, V.title({**t, "load": "none"}), told, (round(long, 2), round(wide, 2), round(high, 2)), round(gross, 1), over, truck, score)


def pulled(V, t) -> dict | None:
    """A truck of the app with this trailer behind it: the first that can."""
    how = V.spec.trait(t, "hitch")[0]
    if how == "ball":
        return None
    heavy = V.design_of(t).frame.layout(t).gross()
    pulls = {"4x2": 44, "6x2_pusher": 60, "6x4": 90}                  # tonnes with its trailer that such a tractor is used for, about
    tries = [{"axles": a} for a in ("4x2", "6x4", "6x2_pusher")] if how == "fifth_wheel" else [{"body": "flat", "rear": ["drawbar"]}, {"body": "flat", "axles": "6x2", "rear": ["drawbar"]}]
    for more in tries:
        for low in ({}, {"height": "low"}, {"permit": "yes"}, {"permit": "yes", "height": "low"}):
            try:
                truck = V.new("truck")
                names = {f.id: f for f in V.fields(truck)}
                use = {n: v for n, v in {**more, **low}.items() if n in names and names[n].takes(v)}
                got = V.change(V.change(truck, **use) if use else truck, trailer=t)
            except ValueError:
                continue
            if got.get("trailer") == t and (how != "fifth_wheel" or heavy + 8 <= pulls.get(got["axles"], 90)) and not V.problems(got):
                return got
    return None
