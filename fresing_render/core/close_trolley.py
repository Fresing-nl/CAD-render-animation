"""The workshop's tool trolley from very near (task 0918) – plain Python + NumPy, no Blender. ``blender/close_props`` makes
it for a picture; ``props_detail.tool_trolley_detailed`` is its Normal form: same size, place and parts.

A cabinet of folded and welded sheet: a pressed field in each side, a little uneven as thin sheet is; six drawers of folded
fronts that never hang quite alike, grips on cast brackets, a cylinder lock, label holders; a ribbed mat in a rim; castors with
pressed forks, a ball race, axle bolts and a brake on the two in front. ≤ 120,000 triangles. No maker's: the features are
those several makers share (sources: the report of task 0918)."""

from __future__ import annotations

import math

import numpy as np

from . import close_kit as CK
from . import gear_hardware as HW
from . import lifting_shapes as SH
from .props_detail import rounded_path

RED, GREY, STEEL, ZINC, RUBBER, TYRE, DARK, PAPER = range(8)
LOOKS = ("red", "grey", "steel", "zinc", "rubber", "tyre", "dark", "paper")
W, D, H0, HC = 0.68, 0.46, 0.13, 0.82
DRAWERS = (0.075, 0.075, 0.1, 0.1, 0.15, 0.2)


def _s(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def _slab(x, y, z, w, d, h) -> SH.Mesh:
    """A small box standing on z, its edges sharp: where nobody sees them round."""
    o = np.array([(-1, -1), (1, -1), (1, 1), (-1, 1)]) * [w / 2, d / 2] + [x, y]
    return HW.loft([np.column_stack([o, np.full(4, q)]) for q in (z, z + h)])


def _put(x, y, z, u, v):
    """4 x 4: a sheet's x along ``u``, its y along ``v``, its z out of it, at (x, y, z)."""
    u, v = np.asarray(u, float), np.asarray(v, float)
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = u, v, np.cross(u, v), (x, y, z)
    return M


def _cap_screw(K, at, axis, d: float) -> None:
    """A round-head screw with its six-sided hole."""
    M = HW.along(axis, at)
    n = 36
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    hexa = 0.29 * d / np.cos((a + math.pi / 6) % (math.pi / 3) - math.pi / 6)
    ring = lambda r, z: np.stack([r * np.cos(a), r * np.sin(a), np.full(n, z)], 1)      # noqa: E731
    rows = [ring(np.full(n, d * (0.42 + 0.5 * math.cos(q))), 0.42 * d * math.sin(q)) for q in np.linspace(0, 1.25, 6)]
    top = 0.42 * d * math.sin(1.25)
    rows += [ring(hexa * 1.12, top), ring(hexa, top - 0.05 * d), ring(hexa, 0.10 * d)]
    K.add(HW.loft(rows, False, [(0, 0, 0), (0, 0, 0.08 * d)]), ZINC, M, 35.0)


def _body(K, rng) -> None:
    top = H0 + HC
    wave = rng.uniform(0, 6.28, 8)

    def uneven(u, v, k):                                             # thin sheet: ± 0.35 mm over a hand's width
        return 0.00018 * (np.sin(9.0 * u + wave[k]) + np.sin(7.0 * v + 5.0 * u + wave[k + 1]))

    def field(u, v, hw, hh, deep):                                   # the pressed field: 5 mm deep, a rounded corner
        r = 0.03
        q = np.hypot(np.maximum(np.abs(u) - hw + r, 0), np.maximum(np.abs(v) - hh + r, 0)) - r
        return -deep * _s(0.5 - q / 0.008)

    hz = HC / 2
    for sx, k in ((1, 0), (-1, 2)):
        us, vs = CK.rows_of(-D / 2 + 0.012, D / 2 - 0.012, (-D / 2 + 0.05, D / 2 - 0.05), 0.022, 0.0035), \
            CK.rows_of(-hz + 0.0135, hz - 0.0135, (-hz + 0.055, hz - 0.055), 0.03, 0.0035)
        m = CK.sheet(us, vs, lambda u, v: field(u, v, D / 2 - 0.05, hz - 0.055, 0.0045) + uneven(u, v, k), 0.006)
        K.add(m, RED, _put(sx * W / 2, 0, H0 + hz, (0, sx, 0), (0, 0, 1)), 50.0)
    us, vs = CK.rows_of(-W / 2 + 0.012, W / 2 - 0.012, (), 0.03), CK.rows_of(-hz + 0.0135, hz - 0.0135, (), 0.03)
    K.add(CK.sheet(us, vs, lambda u, v: uneven(u, v, 4), 0.004), RED, _put(0, D / 2, H0 + hz, (-1, 0, 0), (0, 0, 1)), 50.0)
    # the four posts: folded, 12 mm round, and the frames above and below
    a = np.linspace(0, math.pi / 2, 9)
    for sx in (-1, 1):
        for sy in (-1, 1):
            arc = np.stack([0.012 * np.cos(a), 0.012 * np.sin(a)], 1)
            shape = np.vstack([[(0.012, -0.004), (0.012, -0.0015)], arc, [(-0.0015, 0.012), (-0.02 if sy < 0 else -0.004, 0.012),
                                                                       (-0.02 if sy < 0 else -0.004, 0.0105), (-0.002, 0.0)]])
            o = shape * [sx, sy] + [sx * (W / 2 - 0.012), sy * (D / 2 - 0.012)]
            z = np.array([H0 + 0.0147, *np.linspace(H0 + 0.08, top - 0.08, 8), top - 0.0147])
            K.add(HW.loft([np.column_stack([o, np.full(len(o), q)]) for q in z]), RED, sharp=40.0)
    K.add(CK.rbox(0, 0, top - 0.0145, W, D, 0.0145, 0.0035, 5, 0.012), RED)
    K.add(CK.rbox(0, 0, H0, W, D, 0.0145, 0.0035, 5, 0.012), RED)
    # the front: a rail over the drawers, and the dark behind their gaps
    y = -D / 2
    K.add(CK.rbox(0, y + 0.0116, top - 0.043, W - 0.0235, 0.022, 0.030, 0.0016, 3), RED)
    low = top - 0.04 - sum(DRAWERS)
    K.add(CK.rbox(0, y + 0.0116, H0 + 0.013, W - 0.0235, 0.022, low - H0 - 0.013, 0.0016, 3), RED)
    for sx in (-1, 1):
        K.add(CK.rbox(sx * (W / 2 - 0.021), y + 0.0122, low - 0.001, 0.0185, 0.0224, top - 0.042 - low, 0.0012, 3), RED)
    K.add(CK.rbox(0, y + 0.03, low, W - 0.05, 0.012, top - 0.04 - low, 0.001, 2), DARK)
    # the spot welds that hold the back fold of each side
    for sx in (-1, 1):
        for z in np.linspace(H0 + 0.04, top - 0.04, 13):
            for yy in (-D / 2 + 0.026, D / 2 - 0.026):
                K.add(HW.turned([(0, 0.00002), (0.0034, 0.00002), (0.003, 0.00022), (0.0022, 0.0001), (0, 0.00006)], 14,
                                M=HW.along((sx, 0, 0), (sx * W / 2, yy + rng.uniform(-0.001, 0.001), z))), RED, sharp=60.0)


def _drawers(K, rng) -> None:
    z = H0 + HC - 0.04
    w = W - 0.06
    for i, dh in enumerate(DRAWERS):
        z -= dh
        h = dh - 0.008
        dx, dz, dy = rng.uniform(-0.0006, 0.0006), rng.uniform(-0.0005, 0.0005), rng.uniform(-0.0012, 0.0004)
        tilt = rng.uniform(-0.0012, 0.0012)
        M = SH.rot((0, 1, 0), tilt, (dx, -D / 2 - 0.010 + dy, z + 0.004 + dz + h / 2))
        # the front: a folded sheet, 2.2 mm round at its folds, its lower edge turned in for the hand
        hw, hh = w / 2, h / 2
        us, vs = CK.rows_of(-hw, hw, (), 0.03), CK.rows_of(-hh, hh, (), 0.02)
        fold = 0.0022

        def front(u, v):
            q = np.maximum(np.maximum(np.abs(u) - hw + fold, 0), np.maximum(np.abs(v) - hh + fold, 0))
            return -(fold - np.sqrt(np.maximum(fold**2 - np.minimum(q, fold) ** 2, 0))) + 0.00012 * np.sin(11 * u + i) * np.cos(20 * v)
        us = np.unique(np.concatenate([us[(np.abs(us) < hw - 2.2 * fold)], *[s * (hw - fold * np.array([0, .08, .3, .62, 1, 1.8])) for s in (-1, 1)]]))
        vs = np.unique(np.concatenate([vs[(np.abs(vs) < hh - 2.2 * fold)], *[s * (hh - fold * np.array([0, .08, .3, .62, 1, 1.8])) for s in (-1, 1)]]))
        K.add(CK.sheet(us, vs, front, 0.010), GREY, M @ _put(0, 0, 0, (1, 0, 0), (0, 0, 1)), 45.0)
        # the grip: a round bar on two cast brackets
        g = z + dh - 0.025 + dz
        yb = -D / 2 - 0.03 + dy
        K.add(CK.tube(np.stack([np.linspace(-0.2, 0.2, 9) + dx, np.full(9, yb), np.full(9, g)], 1), 0.007, 28), STEEL)
        for sx in (-1, 1):
            K.add(CK.turned([(0, -0.0012), (0.0076, -0.0012), (0.0076, 0.0045), (0, 0.0045)], 24,
                            HW.along((sx, 0, 0), (sx * 0.2 + dx, yb, g)), 0.0011), DARK)           # the end caps
            x = sx * 0.188 + dx
            a = np.linspace(0, 2 * math.pi, 28, endpoint=False)
            rows = []
            for t, rx, rz, drop in ((0.0, 0.011, 0.0105, 0.004), (0.10, 0.011, 0.0105, 0.004), (0.18, 0.0095, 0.0092, 0.0036),
                                    (0.45, 0.0062, 0.0066, 0.0018), (0.75, 0.006, 0.0064, 0.0004), (1.0, 0.0074, 0.0076, 0.0)):
                yy = -D / 2 - 0.0092 + dy + (yb + D / 2 + 0.0092 - dy) * t
                rows.append(np.stack([x + rx * np.cos(a), np.full(28, yy), g - drop + rz * np.sin(a)], 1))
            K.add(HW.loft(rows), STEEL, sharp=50.0)
        # a label holder on every drawer: a clear frame's rim and the paper in it
        lx, lz, lw, lh = 0.258 + dx, g - 0.004, 0.066, 0.021
        yy = -D / 2 - 0.0100 + dy
        for (cx, cz, bw, bh) in ((0, lh / 2, lw, 0.0022), (0, -lh / 2, lw, 0.0022), (-lw / 2, 0, 0.0022, lh - 0.0022),
                                 (lw / 2, 0, 0.0022, lh - 0.0022)):
            K.add(_slab(lx + cx, yy, lz + cz - bh / 2, bw, 0.0034, bh), DARK)
        K.add(CK.rbox(lx, yy + 0.0002, lz - lh / 2 + 0.001, lw - 0.002, 0.0008, lh - 0.002, 0.0002, 2), PAPER)


def _top(K) -> None:
    z, w, d = H0 + HC, W - 0.02, D - 0.02
    # ribs along the depth, 6 mm apart, in a rim
    us = CK.rows_of(-w / 2, w / 2, (-w / 2 + 0.012, w / 2 - 0.012), 1.0, 0.0012)
    ribs = np.arange(-104, 105) * 0.003                          # a crest, a root, a crest …
    us = np.unique(np.concatenate([us, ribs]))
    vs = CK.rows_of(-d / 2, d / 2, (-d / 2 + 0.012, d / 2 - 0.012), 0.3, 0.0012)

    def mat(u, v):
        inside = _s((w / 2 - 0.012 - np.abs(u)) / 0.002 + 0.5) * _s((d / 2 - 0.012 - np.abs(v)) / 0.002 + 0.5)
        rib = 0.5 + 0.5 * np.cos(2 * math.pi * u / 0.006)
        edge = np.maximum(np.maximum(np.abs(u) - w / 2 + 0.002, 0), np.maximum(np.abs(v) - d / 2 + 0.002, 0))
        return 0.012 - inside * (0.0045 - 0.0016 * rib) - edge * 0.7
    K.add(CK.sheet(us, vs, mat, 0.004), RUBBER, SH._at(0, 0, z), 50.0)


def _lock(K) -> None:
    M = HW.along((0, -1, 0), (0.0, -D / 2, H0 + HC - 0.025))
    K.add(CK.turned([(0, 0), (0.0125, 0), (0.0125, 0.0022), (0.0098, 0.0035), (0.0098, 0.0095), (0.0085, 0.0100), (0.0085, 0.0088), (0, 0.0088)], 56,
                    M, 0.0004), ZINC)
    K.add(CK.turned([(0, 0.0086), (0.0062, 0.0086), (0.0062, 0.0098), (0, 0.0098)], 40, M, 0.0003), STEEL)
    K.add(CK.rbox(0, 0, 0.0093, 0.0013, 0.0082, 0.0007, 0.0002, 2), DARK, M)


def _push_handle(K) -> None:
    z = H0 + HC - 0.1
    way = rounded_path([(W / 2 + 0.004, -0.15, z), (W / 2 + 0.08, -0.15, z), (W / 2 + 0.08, 0.15, z), (W / 2 + 0.004, 0.15, z)], 0.03, 12)
    P = [np.asarray(p, float) for p in way]
    out = [P[0]]
    for a, b in zip(P, P[1:]):
        k = max(1, int(np.linalg.norm(b - a) / 0.02))
        out += [a + (b - a) * t for t in np.linspace(0, 1, k + 1)[1:]]
    K.add(CK.tube(out, 0.012, 36, round_ends=False), STEEL)
    for y in (-0.15, 0.15):
        K.add(CK.turned([(0, -0.001), (0.027, -0.001), (0.027, 0.004), (0.017, 0.0075), (0.0145, 0.015), (0, 0.015)], 40,
                        HW.along((1, 0, 0), (W / 2, y, z)), 0.0012), STEEL)
        for s in (-1, 1):
            _cap_screw(K, (W / 2 + 0.0038, y + s * 0.0205, z), (1, 0, 0), 0.0052)


def _castor(K, x: float, y: float, turn: float, brake: bool) -> None:
    """One castor, its axle at z 0.05, its wheel 0.1 m: ``turn`` round its own upright axis by nothing seen from far."""
    T = SH.rot((0, 0, 1), turn, (x, y, 0.0))
    ax = T @ HW.along((1, 0, 0), (0, 0, 0.05))
    h = 0.022
    # the tyre with its flattened tread and two grooves, the rim and its hub
    tyre = [(0.036, -h + 0.003), (0.0375, -h + 0.0012), (0.043, -h + 0.001), (0.0472, -h + 0.0045), (0.0492, -h + 0.0095)]
    for g in (-0.006, 0.006):
        tyre += [(0.0499, g - 0.0018), (0.0486, g - 0.0008), (0.0486, g + 0.0008), (0.0499, g + 0.0018)]
    tyre += [(r, -q) for r, q in tyre[4::-1]]
    a = np.linspace(0, 2 * math.pi, 48, endpoint=False)
    rows = [np.stack([r * np.cos(a), r * np.sin(a), np.full(48, q)], 1) for r, q in [*tyre, (0.0355, h - 0.004), (0.0355, -h + 0.004)]]
    K.add(HW.loft(rows, True), TYRE, ax, 45.0)
    K.add(CK.turned([(0, -0.0135), (0.0355, -0.0135), (0.0355, -0.0165), (0.0365, -0.0165), (0.0365, 0.0165), (0.0355, 0.0165), (0.0355, 0.0135),
                     (0, 0.0135)], 32, ax, 0.0005), GREY)
    for s in (-1, 1):
        K.add(CK.turned([(0, 0.013), (0.0145, 0.013), (0.0128, 0.0185), (0.0085, 0.0215), (0, 0.0215)], 24,
                        ax @ np.diag([1, s, s, 1.0]), 0.0008), GREY)
        for q in range(6):
            t = q * math.pi / 3 + 0.2
            K.add(_slab(0.0238, 0, 0.0130, 0.0215, 0.0034, 0.0032), GREY,
                  ax @ np.diag([1, s, s, 1.0]) @ SH.rot((0, 0, 1), t))
    # the fork: two pressed cheeks that widen upwards, the crown over the wheel
    zc = H0 - 0.022
    prof = [(0.0135, 0.036), (0.0125, 0.044), (0.0125, 0.056), (0.0165, 0.070), (0.0230, 0.088), (0.0255, 0.1), (0.0255, zc - 0.006)]
    P = CK.spline(prof, 4)
    for s in (-1, 1):
        xs = s * (0.0268 - 0.0015 * _s((P[:, 1] - 0.07) / 0.03))
        rows = []
        for (hw, z), xx in zip(P, xs):
            t = 0.0013
            c = np.array([(-hw, -t), (-hw + 0.0015, -t), (0, -t), (hw - 0.0015, -t), (hw, -t), (hw, t), (hw - 0.0015, t), (0, t), (-hw + 0.0015, t),
                          (-hw, t)])
            lip = np.where(np.abs(c[:, 0]) > hw - 0.0007, 0.0022, 0.0) * s      # its edges pressed over
            rows.append(np.stack([xx + c[:, 1] - lip, c[:, 0], np.full(10, z)], 1))
        K.add(HW.loft(rows), ZINC, T, 45.0)
        K.add(CK.nut(0.0130, 0.0062, n=36), ZINC, T @ HW.along((s, 0, 0), (s * 0.0282, 0, 0.05)), 24.0)
        K.add(CK.screw_thread(0.0076, 0.0032, 0.0016, 16, T @ HW.along((s, 0, 0), (s * 0.0343, 0, 0.05))), ZINC, sharp=28.0)
        K.add(CK.turned([(0, 0), (0.0088, 0), (0.0088, 0.0014), (0, 0.0014)], 20, T @ HW.along((s, 0, 0), (s * 0.0268, 0, 0.05)), 0.0003), ZINC)
    K.add(CK.rbox(0, 0, zc - 0.0075, 0.0555, 0.0515, 0.0038, 0.0014, 3, 0.008), ZINC, T)
    K.add(CK.turned([(0, zc - 0.004), (0.0235, zc - 0.004), (0.0262, zc - 0.0005), (0.0262, zc + 0.0035), (0.0225, zc + 0.0045), (0.0225, zc + 0.0070),
                     (0.0282, zc + 0.0082), (0.0282, zc + 0.0128), (0.022, zc + 0.0175), (0, zc + 0.0175)], 32, T, 0.0004), ZINC)
    K.add(CK.rbox(x, y, H0 - 0.0045, 0.07, 0.07, 0.0045, 0.0009, 3, 0.007), ZINC)
    for sx in (-1, 1):
        for sy in (-1, 1):
            K.add(HW.hexagon(0.0100, 0.0052), ZINC, HW.along((0, 0, -1), (x + sx * 0.0265, y + sy * 0.0265, H0 - 0.0045)), 24.0)
    if brake:                                                     # a pressed pedal over the wheel, outwards
        way = CK.spline([(0, 0.012), (0.016, 0.0125), (0.032, 0.007), (0.047, 0.0045), (0.056, 0.0065)], 6)
        us = np.array([-0.0135, -0.0129, -0.0118, -0.006, 0.006, 0.0118, 0.0129, 0.0135])
        rows = []
        for q, zz in way:
            lift = 0.0018 * (np.abs(us) / 0.0135) ** 6
            top = np.stack([us, np.full(8, -0.0205 - q), 0.082 + zz + 0.0011 - lift], 1)
            rows.append(np.vstack([top, (top - [0, 0, 0.0022])[::-1]]))
        K.add(HW.loft(rows), GREY, T, 45.0)
        for q in (0.034, 0.039, 0.044, 0.049):
            K.add(CK.tube([(-0.009, -0.0205 - q, 0.0895 + 0.0002 * (q > 0.045)), (0, -0.0205 - q, 0.0895), (0.009, -0.0205 - q, 0.0895)], 0.0009, 6), GREY, T, 60.0)


def trolley() -> SH.Mesh:
    rng = np.random.default_rng(918)
    K = CK.Kit()
    _body(K, rng)
    _drawers(K, rng)
    _top(K)
    _lock(K)
    _push_handle(K)
    for x in (-W / 2 + 0.07, W / 2 - 0.07):
        for y in (-D / 2 + 0.07, D / 2 - 0.07):
            _castor(K, x, y, 0.0, y < 0)
    return K.mesh()
