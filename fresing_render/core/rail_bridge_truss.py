"""Frames of steel a train drives through (tasks 0904g, 0904i): the shared shape of the lattice bridges, the lift bridge's leaf and the swing bridge's arms. No Blender.

``Plan`` says how a frame looks: how many panels, how high at every node, which way its sloping members run, riveted or welded. ``frames(m, s, a, b, plan, under)`` puts
two of them with the floor between, the ties over the train and a walkway outside. A node stands ``BACK`` m from a span's end: two spans beside each other on a pier
do not touch (task 1024g, W1)."""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from . import rail_bridge_shapes as B
from . import rail_works as RW
from .rail_work_mesh import angle, i_beam, rect, tube, unit

OUT = 0.30                       # m from the free room beside the track to the middle of a frame
BACK = 0.40                      # m from a span's end to its first node
ROOM = 6.35                      # m over the rails that stay free of ties: a train, its bow and a stiff wire
Z = B.Z


@dataclass
class Plan:
    n: int                       # panels, even
    high: np.ndarray             # m from the lower chord to the upper one per node (n + 1); 0 at an end = its end post slopes
    pattern: str = "pratt"       # "pratt" the slopes hang down to the middle | "warren" they go up and down in turn
    riveted: bool = True
    walk: bool = True
    big: float = 0.0             # m of its chords; 0 = from its length
    tops: tuple = field(default=())


def panels(long: float, high: float, most: float = 8.5) -> int:
    n = max(4, 2 * int(round(long / (0.95 * high) / 2)))
    while long / n > most:
        n += 2
    return n


def beside(s) -> float:
    return max(s.foot + 0.25, 3.0) if s.deck == "ballast" else 2.75


def carrying(s, u):
    l, r = s.edges(u)
    return np.stack([l + s.beside + OUT, r - s.beside - OUT], 1)


def node_u(a, b, n):
    return np.linspace(a + BACK, b - BACK, n + 1)


def ties(plan: Plan, zl: float) -> list:
    """[(node, m over the rails of its lowest tie's underside)] where something goes across over the train; ``zl``: the lower chord's middle."""
    out = []
    for i in range(plan.n + 1):
        h = plan.high[i] + zl
        if plan.high[i] <= 0.0 or h < ROOM + 0.25:
            continue
        drop = min(h - ROOM - 0.10, 1.7)
        out.append((i, h - drop - 0.09 if 1 < i < plan.n - 1 and drop > 0.5 else h - 0.15))
    return out


def hangers(s, a, b, plan: Plan) -> list:
    u = node_u(a, b, plan.n)
    return [(float(u[i]), z) for i, z in ties(plan, lower(s))]


def lower(s) -> float:
    """The lower chord's middle, m over the rails' tops."""
    return -s.under() + 0.42


def frames(m, s, a, b, plan: Plan, under=None):
    zl = -(s.under() if under is None else under) + 0.42
    n, high = plan.n, np.asarray(plan.high, float)
    long = b - a
    u3 = np.array([a + BACK, 0.5 * (a + b), b - BACK])
    l, r = s.edges(u3)
    e = s.beside + OUT
    big = plan.big or float(np.clip(long / 130.0, 0.34, 0.66))
    rows = []
    for y, sg in ((l + e, 1.0), (r - e, -1.0)):
        A, C, t, left = B.chord(s, u3[0], u3[2], np.full(3, y.max() if sg > 0 else y.min()))
        f = np.linspace(0.0, 1.0, n + 1)[:, None]
        lo = A + (C - A) * f + Z * zl
        up = lo + Z * high[:, None]
        rows.append((lo, up, t, left * sg))
        _frame(m, lo, up, high > 0.0, t, left * sg, big, plan)
    _floor(m, s, a, b, rows, zl, n, big)
    _over(m, rows, plan, zl, big)
    if plan.walk:
        _outside_walk(m, rows)
    return rows, big


def _floor(m, s, a, b, rows, zl, n, big=0.66):
    """Cross beams from frame to frame, long beams between them under every track, the wind bracing, and what the rails lie on."""
    (Ll, _Lu, t, _), (Rl, _Ru, _t, _) = rows
    across = unit(Ll[0] - Rl[0])
    fb = s.beam() - 0.10
    ztop = -s.base - (0.18 if s.deck == "ballast" else 0.0) - zl
    o1, o2 = Rl + Z * (ztop - 0.5 * fb), Ll + Z * (ztop - 0.5 * fb)
    m.bars(o1, o2, i_beam(0.34, fb, 0.030, 0.016), Z, "steel")
    for v in np.linspace(-0.4, 0.4, 5):
        c = 0.5 * (o1 + o2) + (o2 - o1) * v
        for sg in (1, -1):
            m.boxes(c + t * sg * 0.085, t * 0.07, across * 0.006, Z * (0.5 * fb - 0.032), "steel")
    u = node_u(a, b, n)
    p, _d, nn = s.at(u)
    _t2, left = B.flat(p, nn)
    for o in s.lane_offsets(u):
        if not np.isfinite(o).any():
            continue
        o = np.where(np.isfinite(o), o, np.nanmean(o))
        for sg in (1.0, -1.0):
            q = p + left * (o + sg * B.girder_half(s))[:, None] + Z * (zl + ztop - 0.30)
            ends = np.vstack([q[:1] - t * (BACK - 0.05), q[-1:] + t * (BACK - 0.05)])            # … and on to the joint
            m.bars(q[:-1] + t * 0.01, q[1:] - t * 0.01, i_beam(0.26, 0.60, 0.022, 0.012), Z, "steel")
            m.bars([ends[0], q[-1] + t * 0.01], [q[0] - t * 0.01, ends[1]], i_beam(0.26, 0.60, 0.022, 0.012), Z, "steel")
            for f in (0.25, 0.5, 0.75):
                c = q[:-1] + (q[1:] - q[:-1]) * f
                m.boxes(np.concatenate([c + left[:-1] * 0.065, c - left[:-1] * 0.065]), t * 0.005, across * 0.055, Z * 0.277, "steel")
    sec = angle(0.13, 0.014)
    low = Z * (ztop - fb - 0.02)
    m.bars(Rl[:-1] + low, Ll[1:] + low, sec, Z, "steel")
    m.bars(Ll[:-1] + low, Rl[1:] + low, sec, Z, "steel")
    for q in (Ll, Rl):                                     # a seat under both ends: the frame stands on its bearings with it (W2)
        for i in (0, -1):
            m.boxes([q[i] + Z * (-0.42 + 0.0175)], t * 0.27, across * 0.17, Z * 0.0175, "steel")
            top = -0.56 * float(big)
            if top > -0.38:
                m.boxes([q[i] + Z * 0.5 * (top - 0.385) + t * d for d in (-0.16, 0.0, 0.16)], t * 0.012, across * 0.14, Z * 0.5 * (top + 0.385), "steel")
    v = B.along(s, a, b, 1.5)
    if s.deck == "timber":
        B.timbers(m, s, v)
    else:
        B._trough(m, s, v, -s.base)


def _over(m, rows, plan, zl, big):
    """What goes across over the train: struts, crosses, sway frames, the portals at both ends."""
    (Ll, Lu, t, _), (Rl, Ru, _t, _) = rows
    across = unit(Ll[0] - Rl[0])
    n, high = plan.n, np.asarray(plan.high, float)
    got = ties(plan, zl)
    on = [i for i, _z in got]
    if on:
        m.bars(Lu[on], Ru[on], i_beam(0.22, 0.30, 0.014, 0.010), Z, "steel")
        pair = [(i, j) for i, j in zip(on, on[1:]) if j == i + 1]
        if pair:
            i, j = np.array(pair).T
            m.bars(Lu[i] + Z * 0.05, Ru[j] + Z * 0.05, i_beam(0.15, 0.15, 0.010, 0.008), Z, "steel")
            m.bars(Ru[i] + Z * 0.05, Lu[j] + Z * 0.05, i_beam(0.15, 0.15, 0.010, 0.008), Z, "steel")
    for i, z in got:
        drop = high[i] + zl - z - 0.09
        if drop > 0.5:
            x, y = Lu[i], Ru[i]
            m.bars([x - Z * drop], [y - Z * drop], i_beam(0.16, 0.18, 0.012, 0.008), Z, "steel")
            k = 2 if np.linalg.norm(x - y) < 8.0 else 4
            w = np.linspace(0.0, 1.0, k + 1)[:, None]
            zig = np.where(np.arange(k + 1)[:, None] % 2 == 0, x - Z * drop + (y - x) * w, x - Z * 0.12 + (y - x) * w)
            m.bars(zig[:-1], zig[1:], angle(0.10, 0.012), Z + across * 0.01, "steel")
    for i, j in ((0, 1), (n, n - 1)):                       # the portal: a frame in the plane of the sloping end posts
        if high[i] > 0.0 or high[j] + zl < ROOM + 0.4:
            continue
        pl, pr = Lu[j] - Ll[i], Ru[j] - Rl[i]
        f = min((ROOM + 0.15 - zl) / high[j], 0.94)
        q1, q2 = Ll[i] + pl * f, Rl[i] + pr * f
        nrm = unit(np.cross(unit(pl), across))
        m.bars([q1], [q2], i_beam(0.24, 0.34, 0.016, 0.010), unit(pl), "steel")
        top1, top2 = Lu[j] - pl * 0.02, Ru[j] - pr * 0.02
        k = max(2, int(round(np.linalg.norm(top1 - top2) / max(1.2 * np.linalg.norm(top1 - q1), 0.8))))
        w = np.linspace(0, 1, 2 * k + 1)[:, None]
        zig = np.where(np.arange(2 * k + 1)[:, None] % 2 == 0, q1 + (q2 - q1) * w, top1 + (top2 - top1) * w)
        m.bars(zig[:-1], zig[1:], angle(0.11, 0.012), nrm, "steel")
        for q, v, sg in ((q1, pl, -1.0), (q2, pr, 1.0)):    # knees, clear of a train's corners
            e_ = unit(v)
            P3 = np.array([q - e_ * 0.10 + across * sg * 0.10, q - e_ * 1.05 + across * sg * 0.12, q - e_ * 0.10 + across * sg * 1.05])
            m.plate(P3, nrm, 0.016, "steel")


def _outside_walk(m, rows):
    """Outside the left frame: a walkway on brackets from the cross beams."""
    lo, _up, t, out = rows[0]
    n = len(lo)
    f = np.linspace(0, n - 1, 3 * (n - 1) + 1)
    i = np.minimum(f.astype(int), n - 2)
    c = lo[i] + (lo[i + 1] - lo[i]) * (f - i)[:, None] + Z * 0.62
    m.bars(lo + out * 0.2 + Z * 0.45, lo + out * 1.18 + Z * 0.53, i_beam(0.10, 0.16, 0.010, 0.007), Z, "steel")
    m.bars(lo + out * 0.2 + Z * -0.12, lo + out * 1.02 + Z * 0.46, angle(0.08, 0.010), Z, "steel")
    q = c + out * 0.70
    m.bars(q[:-1] + t * 0.005, q[1:] - t * 0.005, rect(0.88, 0.035), Z, "zinc")
    for y in (0.24, 1.16):
        m.bars((c + out * y)[:-1] + Z * 0.03, (c + out * y)[1:] + Z * 0.03, rect(0.008, 0.14), Z, "zinc")
    ch = c + out * 1.19 + Z * -0.055
    m.bars(ch[:-1], ch[1:], rect(0.075, 0.09), Z, "steel")
    o = ch + Z * 0.045
    m.bars(o, o + Z * 1.13, i_beam(0.055, 0.07, 0.007, 0.006), t, "zinc")
    for h, r in ((1.14, 0.024), (0.78, 0.012), (0.42, 0.012)):
        m.bars(o[:-1] + Z * h, o[1:] + Z * h, tube(r, 8 if r > 0.02 else 6), Z, "zinc", smooth=True)


def _box(m, A, C, w, h, up):
    """A closed member: two sides that stand out over its plates, as riveted and welded frames have them."""
    m.bars(A, C, i_beam(w, h, 0.10 * h, 0.72 * w), up, "steel")


def _frame(m, lo, up, there, t, out, big, plan):
    """One frame: chords, end posts, uprights, sloping members, plates and bolts where they meet. ``out``: away from the track; ``there``: the upper nodes."""
    n = len(lo) - 1
    welded = not plan.riveted
    ids = np.nonzero(there)[0]
    _box(m, [lo[0] - t * 0.30], [lo[-1] + t * 0.30], big, big * 1.12, out)
    P = up[ids]
    d = unit(P[1:] - P[:-1])
    straight = np.abs(np.diff(P[:, 2])).max() < 1e-6 if len(P) > 1 else True
    if straight:
        _box(m, [P[0] - t * 0.1], [P[-1] + t * 0.1], big, big * 1.12, out)
    else:
        _box(m, P[:-1] - d * 0.04, P[1:] + d * 0.04, big, big * 1.12, out)
    ends = [(lo[0], up[ids[0]]), (lo[-1], up[ids[-1]])]
    _box(m, [e[0] for e in ends], [e[1] for e in ends], big, big * 1.08, out)
    slim = 0.68 * big
    inner = np.array([i for i in range(1, n) if there[i]])
    m.bars(lo[inner], up[inner], i_beam((0.45 if plan.pattern == "warren" else 0.75) * slim, big * 0.92, 0.024, 0.014), out, "steel")
    A, C = [], []
    first, last = (0, n) if there[0] else (1, n - 1)
    for i in range(first, last):
        if plan.pattern == "k_frame":
            j, k = (i, i + 1) if i < n // 2 else (i + 1, i)
            joint = (lo[j] + up[j]) / 2
            A.extend((joint, joint))
            C.extend((lo[k], up[k]))
            continue
        if plan.pattern == "lattice":
            # Diagonals meet at the centre of each bay.
            joint = (lo[i] + lo[i + 1] + up[i] + up[i + 1]) / 4
            A.extend((lo[i], lo[i + 1], up[i], up[i + 1]))
            C.extend([joint] * 4)
            continue
        if plan.pattern == "whipple":
            if i + 2 > last:
                continue
            a, c = (up[i], lo[i + 2]) if i < n // 2 else (lo[i], up[i + 2])
        elif plan.pattern == "howe":
            a, c = (lo[i], up[i + 1]) if i < n // 2 else (up[i], lo[i + 1])
        elif plan.pattern == "warren":
            a, c = (up[i], lo[i + 1]) if i % 2 else (lo[i], up[i + 1])
        else:
            a, c = (up[i], lo[i + 1]) if i < n / 2 else (lo[i], up[i + 1])
        A.append(a)
        C.append(c)
    if A:
        if welded:
            m.bars(A, C, rect(0.92 * big, 0.80 * big), out, "steel")
        else:
            m.bars(A, C, i_beam(slim, big * 0.92, 0.030, 0.016), out, "steel")
    fine = plan.riveted and n <= 20
    for row, nodes, down in ((lo, range(0, n + 1), 1.0), (up, ids, -1.0)):
        for i in nodes:
            w = big * (1.75 if 0 < i < n else 1.45) * (0.85 if welded else 1.0)
            h = big * 2.1 * (0.80 if welded else 1.0)
            c = row[i]
            shape = np.array([(-w, -0.56 * big), (w, -0.56 * big), (w, 0.55 * h), (0.62 * w, h), (-0.62 * w, h), (-w, 0.55 * h)]) * [1, down]
            if i in (0, n) and down > 0:
                sg = 1.0 if i == 0 else -1.0
                shape = np.array([(-0.29 / big * big, -0.56 * big), (w * 1.2, -0.56 * big), (w * 1.2, 0.5 * big), (w, h), (0.35 * big, h), (-0.29, 0.6 * big)]) * [sg, 1]
            elif i in (0, n):
                sg = 1.0 if i == 0 else -1.0
                shape = np.array([(-0.30, 0.56 * big), (w, 0.56 * big), (w, -0.5 * h), (0.5 * w, -h), (-0.30, -h)]) * [sg, 1]
            for side in (1.0, -1.0):
                q = c + out * side * (0.56 * big + 0.011) + t * shape[:, :1] + Z * shape[:, 1:]
                m.plate(q, out, 0.022, "steel")
                if not fine and not welded:
                    continue
                k = (7, 4) if fine else (4, 3)
                gx, gz = np.meshgrid(np.linspace(-0.82, 0.82, k[0]) * w, np.linspace(-0.40, 0.40, k[1]) * big, indexing="ij")
                hx, hz = np.meshgrid(np.linspace(-0.36, 0.36, k[1]) * w, np.linspace(0.72 * big, 0.92 * h, k[1]), indexing="ij")
                x = np.concatenate([gx.ravel(), hx.ravel()])
                z = np.concatenate([gz.ravel(), hz.ravel()]) * down
                if i in (0, n):
                    ok = _inside(np.stack([x, z], 1), shape, 0.05)
                    x, z = x[ok], z[ok]
                if len(x):
                    m.bolts(c + out * side * (0.56 * big + 0.022) + t * x[:, None] + Z * z[:, None], out * side, 0.021, 0.018)


def _inside(p, ring, room=0.0):
    e = np.roll(ring, -1, 0) - ring
    area = float((ring[:, 0] * np.roll(ring[:, 1], -1) - np.roll(ring[:, 0], -1) * ring[:, 1]).sum())
    v = p[:, None] - ring[None]
    c = (e[None, :, 0] * v[..., 1] - e[None, :, 1] * v[..., 0]) / np.linalg.norm(e, axis=1)[None]
    return ((c if area > 0 else -c) > room).all(1)


def ends_of(s, at) -> list:
    """[(a, b)] of its spans, clear of the joints and of the walls behind them."""
    return [B._ends(s, a, b) for a, b in zip(at, at[1:])]


BEAM = 1.35                      # m: a frame's floor
WIDER = 2 * OUT
SET = 0.03 + BACK                # m from an abutment's wall to its bearings
STEP = RW.STEP
