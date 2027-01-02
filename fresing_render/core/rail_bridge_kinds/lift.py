"""A leaf that goes straight up between two towers; drawn lying down, as trains need it."""

import numpy as np

from .. import rail_bridge_shapes as B
from .. import rail_bridge_truss as T
from ..rail_work_mesh import i_beam, rect, tube
from ..rail_work_row import Kind

KIND = Kind("lift", "Lift bridge", "A lattice leaf between two steel towers is hauled straight up for ships, with weights that balance it. It is drawn lowered.", "bridge",
            (("green", "Green"), ("grey", "Grey"), ("blue", "Blue-grey"), ("red", "Dark red"), ("rust", "Bare, rusty")), 44.0, "The leaf that lifts", (34.0, 110.0),
            decks=("timber", "ballast"), least=42.0, most=400.0, years=(1910, 9999), countries=("nl", "us"), for_what=("water",), posts="roof")
WIDER, SET = T.WIDER, T.SET
beside, carrying = T.beside, T.carrying
TOWER = 5.6                      # m a tower stands along the track
Z = B.Z


def beam(s, span):
    return T.BEAM


def _leaf(s):
    long = min(s.span, s.length - 6.0)
    return 0.5 * (s.length - long), 0.5 * (s.length + long)


def supports(s):
    """Its ends, the piers of the fixed parts, the two piers beside the leaf."""
    a, b = _leaf(s)
    k = max(1, int(np.ceil(a / 24.0)))
    return np.concatenate([np.linspace(0.0, a, k + 1), np.linspace(b, s.length, k + 1)])


def plan(s, long):
    h = float(np.clip(long / 7.5, 8.4, 12.0))
    n = T.panels(long, 1.25 * h, 10.0)
    high = np.full(n + 1, h)
    high[[0, -1]] = 0.0
    return T.Plan(n, high, "warren", riveted=True)


def hangers(s, at):
    a, b = _leaf(s)
    a, b = a + B.GAP, b - B.GAP
    return T.hangers(s, a, b, plan(s, b - a))


def tower_high(s):
    a, b = _leaf(s)
    return plan(s, b - a).high.max() + T.lower(s) + float(np.clip(0.42 * (b - a), 12.0, 34.0))


def build(m, s, at, under, ground):
    a, b = _leaf(s)
    p = plan(s, b - a)
    rows, big = T.frames(m, s, a + B.GAP, b - B.GAP, p)
    parts = [(x, y) for x, y in zip(at, at[1:]) if abs(x - a) > 1e-6]
    h = 1.6
    for x, y in parts:                                     # the fixed parts: beams under the track, as deep as the leaf's floor
        _fixed(m, s, *B._ends(s, x, y), min(h, under - s.base - (0.18 if s.deck == "ballast" else 0.0)), under)
    high = tower_high(s)
    for u, way, end in ((a, -1.0, 0), (b, 1.0, -1)):
        o, t, left = B.place(s, u)
        e, w = float(np.max(carrying(s, np.array([u])))), float(np.min(carrying(s, np.array([u]))))
        z = float(o[2])
        c, half = 0.5 * (e + w), 0.5 * (e - w) + 0.10
        # the tower's four legs: the two at the leaf upright, the others lean in
        front, back = way * 0.55, way * (0.55 + min(TOWER, max(a - 1.0, 3.0)))
        foot = z - under - B.SHELF
        zt = z + high
        near, far = [], []
        for sg in (1.0, -1.0):
            y = c + sg * half
            A0, A1 = o * [1, 1, 0] + left * y + t * front + Z * foot, o * [1, 1, 0] + left * y + t * front + Z * zt
            C0, C1 = o * [1, 1, 0] + left * y + t * back + Z * foot, o * [1, 1, 0] + left * y + t * (front + way * 2.1) + Z * zt
            for P, Q, W in ((A0, A1, 0.42), (C0, C1, 0.36)):
                m.bars([P], [Q], i_beam(W, W, 0.10 * W, 0.70 * W), left, "steel")
            near.append((A0, A1))
            far.append((C0, C1))
            k = max(4, int(round((zt - z) / 4.2)))
            f = np.concatenate([[(z + 1.2 - foot) / (zt - foot)], np.linspace((z + 1.2 - foot) / (zt - foot), 1.0, k + 1)[1:]])[:, None]
            P, Q = A0 + (A1 - A0) * f, C0 + (C1 - C0) * f
            m.bars(P, Q, i_beam(0.20, 0.22, 0.014, 0.010), Z, "steel")
            zig = np.where(np.arange(len(f))[:, None] % 2 == 0, P, Q)
            m.bars(zig[:-1], zig[1:], i_beam(0.18, 0.18, 0.014, 0.010), left, "steel")
        for pair, start in ((near, T.ROOM + 0.9), (far, T.ROOM + 0.9)):   # across the track, over the trains
            (P0, P1), (Q0, Q1) = pair
            k = max(2, int(round((zt - z - start) / 4.8)))
            f = np.linspace((z + start - foot) / (zt - foot), 1.0, k + 1)[:, None]
            P, Q = P0 + (P1 - P0) * f, Q0 + (Q1 - Q0) * f
            m.bars(P, Q, i_beam(0.22, 0.30, 0.016, 0.010), Z, "steel")
            m.bars(P[:-1], Q[1:], i_beam(0.15, 0.15, 0.012, 0.008), t, "steel")
            m.bars(Q[:-1], P[1:], i_beam(0.15, 0.15, 0.012, 0.008), t, "steel")
        # the wheels on top, the ropes, the weight
        mid = o * [1, 1, 0] + t * (front + way * 1.15) + Z * (zt + 0.25)
        B.block(m, mid + left * c, t, left, 1.55, half + 0.55, zt + 0.10, zt + 0.28, "steel", 0.0)
        r0 = 1.10
        for sg in (1.0, -1.0):
            y = c + sg * (half - 0.05)
            hub = o * [1, 1, 0] + left * y + t * (way * 0.55 + way * 0.55) + Z * (zt + 0.40 + r0)
            for d in (-0.22, 0.22):
                _wheel(m, hub + left * d, left, t, r0, 0.10)
            m.bars([hub - left * 0.55], [hub + left * 0.55], tube(0.12, 12), Z, "steel", smooth=True)
            for d in (-0.45, 0.45):
                B.block(m, hub + left * d, t, left, 0.30, 0.09, zt + 0.26, zt + 0.55 + r0, "steel", 0.02)
            lift = o * [1, 1, 0] + left * y + t * (way * 0.0)
            for d in (-0.26, -0.18, 0.18, 0.26):           # ropes: up from the leaf, down to the weight
                q = lift + left * d
                top = q + Z * (zt + 0.40 + r0)
                m.bars([q + t * way * 0.0 + Z * (z + p.high.max() + T.lower(s) + 0.45)], [top], tube(0.022, 6), t, "rubber", smooth=True)
                q2 = q + t * way * 2 * r0
                m.bars([q2 + Z * (zt - 3.4)], [q2 + Z * (zt + 0.40 + r0)], tube(0.022, 6), t, "rubber", smooth=True)
            sg_end = rows[0 if sg > 0 else 1][1][1 if end == 0 else -2]             # a beam on the leaf the ropes hold
            q = lift + Z * (z + p.high.max() + T.lower(s) + 0.40)
            m.bars([q - t * way * 0.30], [np.array([sg_end[0], sg_end[1], q[2]])], i_beam(0.34, 0.40, 0.03, 0.02), Z, "steel")
        B.block(m, o * [1, 1, 0] + left * c + t * way * 2 * r0, t, left, 0.55, half - 0.40, zt - 6.4, zt - 3.3, "concrete", 0.05)
        # guides on the leaf's side, a ladder, railings on top
        for sg in (1.0, -1.0):
            q = o * [1, 1, 0] + left * (c + sg * half) + t * way * 0.30
            m.bars([q + Z * (z + 0.2)], [q + Z * (zt - 0.3)], rect(0.06, 0.10), left, "rail")
        q = o * [1, 1, 0] + left * (c + half + 0.32) + t * (way * 0.55)
        hz = np.arange(z - 0.2, zt + 0.9, 0.30)
        m.bars(q + t * -0.2 + Z * hz[:, None], q + t * 0.2 + Z * hz[:, None], tube(0.011, 6), Z, "zinc")
        for d in (-0.2, 0.2):
            m.bars([q + t * d + Z * hz[0]], [q + t * d + Z * (hz[-1] + 0.3)], rect(0.012, 0.055), left, "zinc")
        deck = mid + left * c
        cs = [(1.5, half + 0.5), (-1.5, half + 0.5), (-1.5, -half - 0.5), (1.5, -half - 0.5)]
        P = np.array([deck * [1, 1, 0] + t * x_ + left * y_ + Z * (zt + 0.28) for x_, y_ in cs])
        m.bars(P, P + Z * 1.08, rect(0.05, 0.05), t, "zinc")
        for hh in (0.55, 1.08):
            m.bars(P + Z * hh, np.roll(P, -1, 0) + Z * hh, tube(0.02, 6), Z, "zinc")
    # the house with its motor on the leaf
    mid_l, mid_r = (0.5 * (r[1][len(r[1]) // 2 - 1] + r[1][len(r[1]) // 2]) for r in rows)
    c = 0.5 * (mid_l + mid_r)
    across = (mid_l - mid_r) / np.linalg.norm(mid_l - mid_r)
    t = rows[0][2]
    wide = float(np.linalg.norm(mid_l - mid_r))
    for d in (-1.6, 1.6):
        m.bars([mid_r + t * d + Z * 0.5 * big], [mid_l + t * d + Z * 0.5 * big], i_beam(0.24, 0.30, 0.018, 0.012), Z, "steel")
    zf = 0.5 * big + 0.15
    m.boxes([c + Z * (zf + 0.04)], t * 2.0, across * (0.5 * wide), Z * 0.05, "steel")
    m.boxes([c + Z * (zf + 1.35)], t * 1.7, across * (0.5 * wide - 0.75), Z * 1.26, "paint", 0.02)
    m.boxes([c + Z * (zf + 2.66)], t * 1.95, across * (0.5 * wide - 0.50), Z * 0.05, "zinc", 0.01)
    for sg in (1.0, -1.0):
        m.boxes([c + t * sg * 1.705 + Z * (zf + 1.65)], t * 0.012, across * 0.55, Z * 0.42, "dark")


def _wheel(m, c, axis, t, r, wide):
    """A grooved rim, spokes and a hub."""
    w = np.linspace(0, 2 * np.pi, 25)[:-1]
    prof = np.array([(-wide, -0.10), (wide, -0.10), (wide, 0.05), (0.5 * wide, 0.0), (-0.5 * wide, 0.0), (-wide, 0.05)])
    d = np.cos(w)[:, None] * t + np.sin(w)[:, None] * Z
    V = c + axis * prof[None, :, :1] + d[:, None] * (r + prof[None, :, 1:])
    n, k = len(w), len(prof)
    i, j = np.meshgrid(np.arange(n), np.arange(k), indexing="ij")
    i, j = i.ravel(), j.ravel()
    F = np.stack([i * k + j, i * k + (j + 1) % k, ((i + 1) % n) * k + (j + 1) % k, ((i + 1) % n) * k + j], 1)
    m.add(V.reshape(-1, 3), [F], "steel")
    for a in np.arange(8) * np.pi / 4:
        e = np.cos(a) * t + np.sin(a) * Z
        m.bars([c + e * 0.10], [c + e * (r - 0.08)], rect(0.07, 0.10), axis, "steel")


def _fixed(m, s, a, b, h, under):
    B.span_girders(m, s, a, b, h, -under + h, walks=True)
