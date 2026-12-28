"""The joint of a bus that bends (task 0888c): its bellows of real folds, and the turntable below.

x = 0 is the joint's middle, + towards the front body. The **bellows** is one piece from body to body, straight as drawn; bent, it follows ``bent`` – the arc
that leaves the front body squarely and meets the rear one squarely – so a wall on the inner side is pushed together fold by fold and one on the outer side
pulled out. The **turntable** is in two: what is fixed to the front body (``turntable``) and what turns with the rear one (``turntable_rear``); they slide
over each other and stay apart up to ``bus_frame.BEND`` degrees."""
from __future__ import annotations

import math

import numpy as np

from ..bus_frame import Shape
from ..bus_kit import shoulder
from ._kit import TOP, Bench, bar, part, plate, rbox, revolve, tube

FOLD = .072                                                                          # metres a fold goes in
RIM = .034                                                                           # metres the frame at each end is wide
INNER = .985                                                                         # metres from the middle to the cloth inside
DISC, NEAR_BODY = .655, .720                                                         # the turning plate's radius; nothing fixed to one body reaches nearer to the other than this
SECTOR = 62.0                                                                        # degrees to each side that a body's own plate takes


# --------------------------------------------------------------------------------------------- how it bends
def bent(P, bend, tip=0.0, level=0.0, length=1.45, middle=0.0):
    """Points of the straight bellows where they are when the rear body stands turned by ``bend`` and tipped by ``tip`` (radians) about the joint at height
    ``level``. (The app's moving bus, task 0888f, does the same with nodes; what the tip pushes along the bus goes along the arc's own direction here, so that
    the rear end meets the body also when it is bent and tipped at once.)"""
    P = np.array(P, float)
    x, y, z = P[:, 0].copy(), P[:, 1].copy(), P[:, 2].copy()
    t = (middle + length / 2 - x) / length                                           # 0 at the front body … 1 at the rear one
    d, z = tip * t * (z - level), z - tip * t * (x - middle)
    if abs(bend) < 1e-5:
        return np.stack([x + d, y, z], 1)
    r, f = length / 2 / math.tan(bend / 2), bend * t
    return np.stack([middle + length / 2 - (r + y) * np.sin(f) + d * np.cos(f), y * np.cos(f) - 2 * r * np.sin(f / 2) ** 2 + d * np.sin(f), z], 1)


def bent_way(P, N, *how, **kw):
    """The same for points and the way their faces look -> (points, normals)."""
    e = 1e-4
    J = np.stack([(bent(P + d, *how, **kw) - bent(P - d, *how, **kw)) / (2 * e) for d in np.eye(3) * e], 2)       # (n, out, in)
    M = np.einsum("nij,nj->ni", np.stack([np.cross(J[:, :, 1], J[:, :, 2]), np.cross(J[:, :, 2], J[:, :, 0]), np.cross(J[:, :, 0], J[:, :, 1])], 2), N)
    return bent(P, *how, **kw), M / np.maximum(np.linalg.norm(M, axis=1, keepdims=True), 1e-12)


# --------------------------------------------------------------------------------------------- its line across the bus
def hoop(half, z0, line, r, n):
    """An outline across the bus: (y, z), anticlockwise seen from the front; ``line`` = its upper left corner from the side to the middle; ``r`` = the lower corners'."""
    t = np.radians(np.linspace(-90, 0, n))
    q = np.concatenate([np.stack([half - r + r * np.cos(t), z0 + r + r * np.sin(t)], 1), line])
    return np.concatenate([q, (q * [-1, 1])[::-1][1 if abs(q[-1, 0]) < 1e-6 else 0:]])


def looks(q):
    """The way out at each point of an outline."""
    d = np.roll(q, -1, 0) - np.roll(q, 1, 0)
    return np.stack([d[:, 1], -d[:, 0]], 1) / np.linalg.norm(d, axis=1, keepdims=True)


def outline(v, off=0.0, n=None):
    top = v.roof_z + v.fairing
    q = hoop(v.half, v.skirt + .035, shoulder(v.half, top, n=n or v.pick(9, 5, 3), inner=0.0), .10, v.pick(5, 3, 2))
    return q - looks(q) * off


def inside(v, off=0.0):
    z1, r = v.floor_z + v.ceiling - .10, .24
    t = np.radians(np.linspace(0, 90, v.pick(6, 3, 2)))
    q = hoop(INNER, v.floor_z - .012, np.concatenate([np.stack([INNER - r + r * np.cos(t), z1 - r + r * np.sin(t)], 1), [(0, z1 + .012)]]), .05, v.pick(3, 2, 2))
    return q - looks(q) * off


# --------------------------------------------------------------------------------------------- the folds
def rows_of(L, folds, close):
    """Along the bus from front to rear: (x, how deep, is this strip – from here to the next – a rib). One half; the other is its mirror image."""
    a, b = L / 2 - RIM, .026
    p = (a - b) / folds
    out = []
    for k in range(folds):                                                           # a valley, then the rib on its rear crest; the middle ring closes the last one
        x = a - p * k
        out += [(x, .004, False), (x - .24 * p, .74 * FOLD, False), (x - .46 * p, FOLD, False), (x - .68 * p, .74 * FOLD, False)] if close else [(x, .004, False), (x - .46 * p, FOLD, False)]
        if k < folds - 1:
            out += [(x - p + .0085, .004, True), (x - p + .0055, -.0035, True), (x - p - .0000, -.0035, True)] if close else [(x - p + .012, 0.0, True)]
    return out, b


def folded(b, name, mats, line, rows, edge, turned=False, angle=60):
    """The cloth with its ribs: ``line(off)`` = the outline as much further in, ``rows`` of one half, ``edge`` = half the middle ring's width."""
    xs = [r[0] for r in rows] + [edge]
    ds = [r[1] for r in rows] + [.004]
    rib = [r[2] for r in rows]
    n = len(line(0.0))
    R = [np.column_stack([np.full(n, x), line(d)]) for x, d in zip(xs, ds)]
    i = np.arange(n)
    j = (i + 1) % n
    for mat, want in ((mats[0], False), (mats[1], True)):
        V, T, m = [], [], 0
        for k, is_rib in enumerate(rib):
            if is_rib is not want:
                continue
            V += [R[k], R[k + 1]]
            T += [np.stack([m + i, m + j, m + n + j], 1), np.stack([m + i, m + n + j, m + n + i], 1)]
            m += 2 * n
        if not V:
            continue
        V, T = np.concatenate(V), np.concatenate(T)
        key = np.round(V / 1e-5).astype(np.int64)                                  # one skin: neighbouring strips share their points
        _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
        V, T = V[first], inv.reshape(-1)[T]
        f = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
        c = V[T].mean(1) - [0, 0, V[:, 2].mean()]
        c[:, 0] = 0
        if (np.einsum("ij,ij->i", f, c).sum() < 0) is not turned:
            T = T[:, ::-1]
        for s in (1, -1):
            b.add(part(name + (" RIB" if want else ""), mat, V * [s, 1, 1], T if s > 0 else T[:, ::-1], angle))


def collar(b, name, mat, x0, x1, outer, inner):
    """A flat frame across the bus, a hole in it: from x0 back to x1."""
    from ..kit import FRONT, m3, prism
    from ..van_kit import solid
    M = m3.CrossSection([np.asarray(outer, float)], m3.FillRule.NonZero) - m3.CrossSection([np.asarray(inner, float)], m3.FillRule.NonZero)
    b.add(solid(name, mat, prism(M, FRONT, x1, x0), 40))


def bellows(v):
    """Folds of cloth from body to body, a light rib on every fold, a stronger ring in the middle; a frame at both ends closes the bodies; inside the same."""
    b, L = Bench(v), v.length
    folds = v.pick(9, 6, 2)
    rows, e = rows_of(L, folds, v.close)
    line = lambda off: outline(v, .014 + off)                                                                                  # noqa: E731
    folded(b, "BELLOWS", ("rubber", "trim"), line, rows, e)
    if b.near:
        wall = lambda off: inside(v, -.80 * off)                                                                               # noqa: E731
        thin = [r for r in rows] if v.close else rows
        folded(b, "BELLOWS INSIDE", ("grey", "alu"), wall, thin, e, True)
        collar(b, "BELLOWS RING", "alu", e, -e, outline(v, .006), outline(v, .10))
        collar(b, "BELLOWS RING INSIDE", "alu", e, -e, inside(v, -.085), inside(v, .012))
        for s in (1, -1):
            a, c = sorted((s * L / 2, s * (L / 2 - RIM)), reverse=True)
            collar(b, "BELLOWS FRAME", "black", a, c, outline(v, .010), inside(v, .006))
    else:
        q = outline(v, .012)
        for s in (1, -1):                                                            # from far: the end shut
            V = np.column_stack([np.full(len(q), s * (L / 2 - RIM)), q])
            c = np.concatenate([V, [V.mean(0)]])
            i = np.arange(len(q))
            T = np.stack([i, (i + 1) % len(q), np.full(len(q), len(q))], 1)
            b.add(part("BELLOWS FRAME", "black", c, T if s > 0 else T[:, ::-1], 40))
    b.boxes = [((L, 2 * v.half - .14, v.roof_z - v.skirt - .2), (0, 0, (v.roof_z + v.skirt) / 2))]
    return b.done()


# --------------------------------------------------------------------------------------------- the turntable
def under_plate(n, bend):
    """What the front body holds out under the turning plate: as wide as it can be without touching the rear body at any bend -> [(x, y)]."""
    out = []
    for a in np.linspace(-180, 180, n, endpoint=False):
        q = abs(a)
        r = NEAR_BODY if q >= 180 - bend else min(1.02, NEAR_BODY / max(math.cos(math.radians(180 - bend - q)), .05))
        r = min(r, NEAR_BODY / max(math.cos(math.radians(q)), .05))                  # … and not into its own body
        r = min(r, .965 / max(abs(math.sin(math.radians(a))), .05))
        out.append((r * math.cos(math.radians(a)), r * math.sin(math.radians(a))))
    return out


def lap(sign, n):
    """A body's own plate round the turning one: the ring's sector filled up to the body's floor -> [(x, y)]; ``sign`` 1 the front body's."""
    t = np.radians(np.linspace(-SECTOR, SECTOR, n))
    r = DISC + .012
    ring = [(r * math.cos(a), r * math.sin(a)) for a in t]
    y = .955
    far = [(NEAR_BODY, y), (y / math.tan(math.radians(SECTOR)), y)]
    q = [*ring, *far[::-1], (NEAR_BODY, -y), (far[1][0], -y)]
    return [(sign * x, sign * y_) for x, y_ in q]


def turntable(v):
    """Fixed to the front body: the turning plate's floor, the plate round it, the bearing below in its frame, a rail to hold on to."""
    from ..bus_frame import BEND
    b, z = Bench(v), v.floor_z
    k = v.pick(56, 24, 8)
    b.add(revolve("TURNTABLE FLOOR", "alu", [(0, .0045), (DISC - .012, .0045), (DISC, .001), (DISC, -.014)], k, "z").moved(t=(0, 0, z)))
    if not b.near:
        return b.done()
    b.add(plate("TURNTABLE UNDER PLATE", "dark", under_plate(72 if v.close else 36, BEND), TOP, z - .034, z - .022), plate("TURNTABLE PLATE", "grey", lap(1, v.pick(24, 10, 4)), TOP, z - .016, z))
    if v.close:
        for r in (.31, DISC - .055):                                                 # grooves turned into it, a row of screws
            b.add(revolve("TURNTABLE GROOVE", "dark", [(r - .003, .0049), (r + .003, .0049)], k, "z").moved(t=(0, 0, z)))
        for y in np.arange(-.56, .57, .08):                                          # ribs across it: nobody slips
            w = math.sqrt(max((DISC - .075) ** 2 - y * y, 0))
            b.add(rbox("TURNTABLE RIB", "alu", (2 * w, .010, .003), (0, y, z + .0055), 0, 0))
        for a in np.radians(np.arange(0, 360, 30)):
            b.add(revolve("TURNTABLE SCREW", "castiron", [(0, .0075), (.008, .007), (.010, .0045)], 10, "z").moved(t=((DISC - .032) * math.cos(a), (DISC - .032) * math.sin(a), z)))
    b.add(revolve("TURNTABLE BEARING", "castiron", [(.30, -.045), (.47, -.045), (.49, -.055), (.49, -.105), (.30, -.105), (.30, -.045)], k, "z").moved(t=(0, 0, z)))
    for y in (.44, -.44):                                                            # the frame's two arms to the bearing, a damper beside each
        b.add(rbox("JOINT FRAME", "chassis", (.62, .11, .13), (.56, y, z - .115), .008 if v.close else 0, 1 if v.close else 0))
        b.add(tube("JOINT DAMPER", "castiron", [(.86, y * 1.62, z - .12), (.40, y * 1.50, z - .12)], .034, 14 if v.close else 7), tube("JOINT DAMPER ROD", "chrome", [(.41, y * 1.50, z - .12), (.12, y * 1.22, z - .12)], .016, 10 if v.close else 6))
    b.add(rbox("JOINT FRAME", "chassis", (.10, 1.30, .13), (.84, 0, z - .115), .008 if v.close else 0, 1 if v.close else 0))
    rails(b, v, 1)
    return b.done()


def turntable_rear(v):
    """What turns with the rear body: the plate round the turning one on its side, the arm it is drawn by."""
    b, z = Bench(v), v.floor_z
    if not b.near:
        return b.done()
    b.add(plate("TURNTABLE PLATE", "grey", lap(-1, v.pick(24, 10, 4)), TOP, z - .016, z))
    b.add(rbox("JOINT FRAME", "chassis", (.66, .50, .10), (-.56, 0, z - .165), .008 if v.close else 0, 1 if v.close else 0), rbox("JOINT FRAME", "chassis", (.10, 1.20, .12), (-.85, 0, z - .125), .008 if v.close else 0, 1 if v.close else 0))
    rails(b, v, -1)
    return b.done()


def rails(b, v, s):
    """Yellow rails beside the folds, held by the body's own end: a post from floor to ceiling and a bar at the hip."""
    z, n = v.floor_z, v.pick(12, 6, 4)
    for y in (.86, -.86):
        b.add(tube("GRAB POLE", "yellow_hose", [(s * .655, y, z), (s * .655, y, z + v.ceiling - .13)], .0165, n))
        b.add(bar("GRAB BAR", "yellow_hose", [(s * .655, y, z + .92), (s * .42, y, z + .92), (s * .38, y, z + .88), (s * .38, y, z + .66), (s * .42, y, z + .62), (s * .655, y, z + .62)],
                  [(.0145 * math.cos(a), .0145 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 8 if v.close else 5, endpoint=False)], [0, 1.0, 0]))


MODULES = (Shape("bellows", "Bellows", bellows, asks=("length", "half", "skirt", "roof_z", "fairing", "floor_z", "ceiling")), Shape("turntable", "Turntable", turntable, asks=("length", "floor_z", "ceiling")),
           Shape("turntable_rear", "The turntable's rear half", turntable_rear, asks=("length", "floor_z", "ceiling")))
