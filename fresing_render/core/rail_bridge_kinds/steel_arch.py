"""Two steel arches over the track with the deck hung from them."""

import numpy as np

from .. import rail_bridge_shapes as B
from .. import rail_bridge_truss as T
from ..rail_work_mesh import i_beam, rect, tube, unit
from ..rail_work_row import Kind

KIND = Kind("steel_arch", "Steel arch over the track", "Two steel arches stand over the train and the deck hangs from them on thin rods: one wide opening without a pier.", "bridge",
            (("grey", "Grey"), ("green", "Green"), ("blue", "Blue-grey"), ("red", "Dark red"), ("rust", "Bare, rusty")), 110.0, "Between piers", (50.0, 310.0),
            decks=("ballast", "timber"), least=40.0, years=(1910, 9999), countries=("nl", "us", "au"), for_what=("water",), posts="roof")
WIDER, SET = T.WIDER, T.SET
beside, carrying = T.beside, T.carrying
Z = B.Z


def beam(s, span):
    return T.BEAM


def _shape(long):
    """(panels, the arch's middle over the deck's edge beam per node)."""
    n = max(8, 2 * int(round(long / 5.4 / 2)))
    x = np.linspace(-1.0, 1.0, n + 1)
    return n, float(np.clip(long / 6.2, 9.0, 52.0)) * (1.0 - x * x)


def _plan(long):
    n, high = _shape(long)
    return T.Plan(n, high, "warren", riveted=False)


def _beams(plan, zl):
    """The nodes with a beam between the rods for an overhead line."""
    return [i for i in range(2, plan.n, 2) if plan.high[i] + zl > T.ROOM + 0.9]


def _tied(plan, zl):
    """The nodes where the arches are joined over the train: every other one that is high enough."""
    big = 0.55
    return [i for i in range(0, plan.n + 1, 2) if plan.high[i] + zl - 0.5 * big - 0.20 > T.ROOM]


def hangers(s, at):
    out = []
    for a, b in T.ends_of(s, at):
        p = _plan(b - a)
        u = T.node_u(a, b, p.n)
        out += [(float(u[i]), T.ROOM + 0.25) for i in _beams(p, T.lower(s))]
    return out


def build(m, s, at, under, ground):
    zl = T.lower(s)
    for a, b in T.ends_of(s, at):
        long = b - a
        p = _plan(long)
        n, high = p.n, p.high
        big = float(np.clip(long / 110.0, 0.62, 1.9))
        u3 = np.array([a + T.BACK, 0.5 * (a + b), b - T.BACK])
        l, r = s.edges(u3)
        e = s.beside + T.OUT
        rows = []
        for y, sg in ((l + e, 1.0), (r - e, -1.0)):
            A, C, t, left = B.chord(s, u3[0], u3[2], np.full(3, y.max() if sg > 0 else y.min()))
            f = np.linspace(0.0, 1.0, n + 1)[:, None]
            lo = A + (C - A) * f + Z * zl
            rows.append((lo, lo + Z * high[:, None], t, left * sg))
            # the edge beam that ties the arch's feet
            hb = 1.05
            m.bars([lo[0] + Z * (0.5 * hb - 0.40)], [lo[-1] + Z * (0.5 * hb - 0.40)], rect(0.46, hb), Z, "steel")
            # the arch: a box bent round
            k = 4 * n
            x = np.linspace(-1.0, 1.0, k + 1)
            rib = A + (C - A) * (0.5 + 0.5 * x)[:, None] + Z * (zl + high.max() * (1 - x * x))[:, None]
            _rib(m, rib, left, 0.50, big)
            lift = high > 0.5 * big + 1.4
            q = rows[-1][1][lift] - Z * (0.5 * big - 0.02)
            w = lo[lift] + Z * (hb - 0.42)
            m.bars(w, q, tube(0.042 if long < 150 else 0.055, 8), t, "zinc", smooth=True)
            for o, d in ((w, 1.0), (q, -1.0)):             # forks at both ends of the rods
                m.bars(o - Z * 0.02 * d, o + Z * 0.42 * d, rect(0.03, 0.22), t, "steel")
                m.bars(o + Z * 0.28 * d, o + Z * 0.55 * d, tube(0.075 if long < 150 else 0.095, 8), t, "steel")
        T._floor(m, s, a, b, rows, zl, n)
        (Ll, Lu, t, _o), (Rl, Ru, _t, _o2) = rows
        on = _tied(p, zl)
        if on:
            m.bars(Lu[on], Ru[on], tube(0.21, 12), Z, "steel", smooth=True)
            i, j = np.array(on[:-1], int), np.array(on[1:], int)
            m.bars(Lu[i], Ru[j], tube(0.11, 10), Z, "steel", smooth=True)
            m.bars(Ru[i], Lu[j], tube(0.11, 10), Z, "steel", smooth=True)
        keep = _beams(p, zl)
        if keep:
            zz = Z * (T.ROOM + 0.25 + 0.09 - zl)
            for q in (Ll, Rl):                             # frames that stand on the deck's edges
                m.bars(q[keep] + Z * 0.62, q[keep] + zz + Z * 0.09, i_beam(0.24, 0.24, 0.016, 0.010), t, "steel")
                m.boxes(q[keep] + Z * 0.64, t * 0.19, np.cross(Z, t) * 0.19, Z * 0.015, "steel")
            m.bars(Ll[keep] + zz, Rl[keep] + zz, i_beam(0.20, 0.18, 0.016, 0.010), Z, "steel")
            for q, o in ((Ll, -1.0), (Rl, 1.0)):
                d = unit(Ll[0] - Rl[0]) * o
                m.bars(q[keep] + zz - Z * 0.95, q[keep] + zz + d * 0.95, i_beam(0.12, 0.12, 0.012, 0.008), t, "steel")
        T._outside_walk(m, rows)


def _rib(m, P, left, w, h):
    """A box ``w`` x ``h`` along the points ``P`` in an upright plane."""
    d = np.gradient(P, axis=0)
    d = unit(d)
    up = np.cross(d, left)
    up = np.where(up[:, 2:] < 0, -up, up)
    V = np.stack([P + left * a * 0.5 * w + up * b * 0.5 * h for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], 1)
    n = len(P)
    i, j = np.meshgrid(np.arange(n - 1), np.arange(4), indexing="ij")
    i, j = i.ravel(), j.ravel()
    side = np.stack([i * 4 + j, i * 4 + (j + 1) % 4, (i + 1) * 4 + (j + 1) % 4, (i + 1) * 4 + j], 1)
    x = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    at = np.stack([np.repeat(x, 4), np.tile([0.0, w, w + h, 2 * w + h], n), np.full(4 * n, 0.4)], 1)
    m.add(V.reshape(-1, 3), [side, np.array([[0, 1, 2, 3]]), np.array([[3, 2, 1, 0]]) + 4 * (n - 1)], "steel", at, np.tile([h, h, 0.0, 0.0], n))
