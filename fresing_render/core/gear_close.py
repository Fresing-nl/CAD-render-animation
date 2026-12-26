"""The lifting gear from very near (task 0918): what ``gear_hardware`` gives for ``lv=CLOSE`` – plain Python + NumPy.

The same piece as its Normal form – size, place, named points –, with what a forging shows at arm's length: the line where the
two dies met, letters forged proud of the bow, a bolt with a real thread, a nut with its corners turned off, a split pin of
half-round wire, bent by hand. ≤ 40,000 triangles. Sizes from ``gear_hardware`` (tasks/0825/SIZES.md)."""

from __future__ import annotations

import math
import zlib

import numpy as np

from . import close_kit as CK
from . import gear_hardware as HW
from . import lifting_shapes as SH


def _around(n: int, seam: float = 0.05) -> np.ndarray:
    """Angles round a forged bar: even, with a few more where the dies met (0 and 180°)."""
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    more = [q + s for q in (0.0, math.pi) for s in (-2 * seam, -seam, -0.45 * seam, 0.45 * seam, seam, 2 * seam)]
    return np.unique(np.round(np.concatenate([a, np.array(more) % (2 * math.pi)]), 6))


def _bend_letters(text: str, high: float, r: float, on) -> list:
    """Letters as round strokes on a surface: ``on(u, v)`` → its points (n, 3) at ``u`` along and ``v`` across."""
    out = []
    for p in CK.stroke_letters(text, high, r):
        q = np.vstack([a + (b - a) * t for a, b in zip(p, p[1:]) for t in (0.0, 0.34, 0.67)] + [p[-1:]])
        out.append(CK.tube(on(q[:, 0], q[:, 1]), r, 6))
    return out


def shackle(pin: float, jaw: float, inside: float, bar_d: float, style: str = "bow", pin_kind: str = "safety") -> SH.Mesh:
    """``gear_hardware.shackle`` from very near."""
    K = CK.Kit(0.09 * bar_d)
    b, eye = bar_d / 2, HW.EYE * pin
    P = CK.spline(HW._bow_way(jaw, inside, bar_d, style, eye, HW.NEAR, HW.bow_radius(pin, jaw, inside, bar_d) + b), 5)
    s = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    z = np.minimum(s, s[-1] - s) + P[0, 1]
    q, end = 0.45 * eye, max(2.3 * eye, 1.2 * eye + b)
    f = np.clip((z - q) / (end - q), 0, 1)
    w0, g0 = math.sqrt(eye * eye - q * q), -q / math.sqrt(eye * eye - q * q) * (end - q)
    wide = np.where(z < q, np.sqrt(np.maximum(eye * eye - np.minimum(z, q) ** 2, 0.0)),
                    (2 * f**3 - 3 * f**2 + 1) * w0 + (f**3 - 2 * f**2 + f) * g0 + (3 * f**2 - 2 * f**3) * b)
    deep = b * np.interp(z, [-eye, -0.97 * eye, -0.9 * eye], [0.80, 0.90, 1.0])
    e = 2.0 + 3.0 * (1 - HW._ease((z - 0.3 * eye) / (end - 0.3 * eye)))
    a = _around(40)
    p = 2.0 / e[:, None]
    c, d = np.cos(a)[None], np.sin(a)[None]
    c, d = np.where(np.abs(c) < 1e-9, 0.0, c), np.where(np.abs(d) < 1e-9, 0.0, d)
    c, d = np.sign(c) * np.abs(c) ** p, np.sign(d) * np.abs(d) ** p
    off = np.minimum(np.abs((a + math.pi / 2) % math.pi - math.pi / 2), 1.0)
    rng = np.random.default_rng(zlib.crc32(f"{pin:.4f} {jaw:.4f}".encode()))
    seam = np.exp(-(off / 0.045) ** 2)[None] * (0.022 + 0.009 * np.sin(s / bar_d * 2.1 + rng.uniform(0, 6)))[:, None]
    lump = 1.0 + 0.004 * np.sin(s / bar_d * 1.7 + 1.0)[:, None] * np.cos(2 * a)[None]          # (no die is quite even)
    t = np.gradient(P, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None]
    left = np.stack([-t[:, 1], t[:, 0]], 1)
    D = deep[:, None] * (c * lump + np.sign(c) * seam)
    R = np.stack([P[:, :1] + left[:, :1] * D, wide[:, None] * d * lump, P[:, 1:] + left[:, 1:] * D], 2)
    body = K.add(HW.loft(R, False, [(P[0, 0], 0.0, P[0, 1] - 0.01 * eye), (P[-1, 0], 0.0, P[-1, 1] - 0.01 * eye)]), HW.BODY, sharp=60.0)
    # the crown's inside, where the sling hangs, is rubbed bright
    rub = np.exp(-((s - s[-1] / 2) / (0.9 * bar_d)) ** 4)[:, None] * np.clip((P[:, 1:] - R[..., 2]) / b * 2.2 - 0.9, 0, 1)
    body.attrs["wear"][:rub.size] = np.maximum(body.attrs["wear"][:rub.size], 1.6 * rub.reshape(-1))

    # the size, forged on the bow's one side, a lot's mark on the other (no load: the piece does not know it)
    mid = s[-1] / 2
    high = 0.46 * bar_d
    for side, text in ((-1, f"{bar_d * 1000:.0f} MM"), (1, f"{'HKLMPR'[int(rng.integers(6))]}{int(rng.integers(12, 98))} {int(rng.integers(1, 9))}")):
        def on(u, v, side=side):
            at = mid - side * u
            x = np.stack([np.interp(at, s, P[:, 0]), np.interp(at, s, P[:, 1])], 1)
            n = np.stack([np.interp(at, s, left[:, 0]), np.interp(at, s, left[:, 1])], 1)
            ang, r = v / b, b * 1.004
            return np.stack([x[:, 0] + n[:, 0] * r * np.sin(ang), side * r * np.cos(ang), x[:, 1] + n[:, 1] * r * np.sin(ang)], 1)
        far = 0.5 * math.pi * (P[len(P) // 2, 1] * 0.5)
        n = len(text)
        h = min(high, 1.7 * far / (0.95 * n))
        for m in _bend_letters(text, h, 0.085 * h, on):
            K.add(m, HW.BODY, sharp=70.0).attrs["wear"] *= 0.35       # (their paint holds: a sling never lies on them)

    face, r = jaw / 2 + bar_d, pin / 2
    gap = min(0.02 * pin, 0.0003)
    ax = HW.along((1, 0, 0))
    small = 0.03 * pin
    if pin_kind == "safety":
        nut, tip = 0.66 * pin, face + 1.22 * pin
        shank = face + gap + 0.94 * nut
        K.add(CK.turned([(0, -face - gap), (r, -face - gap), (r, shank), (0, shank)], 56, ax, 0.2 * small), HW.FITTING)
        K.add(CK.screw_thread(pin * 0.985, tip - shank + 0.002 * pin, max(0.11 * pin, 0.0012), 44,
                              HW.along((1, 0, 0), (shank - 0.002 * pin, 0, 0))), HW.FITTING, sharp=28.0)
        K.add(CK.nut(1.55 * pin, 0.55 * pin, n=72, both=False), HW.FITTING, HW.along((-1, 0, 0), (-face - gap, 0, 0)), 24.0)
        for m in _bend_letters("8.8", 0.42 * pin, 0.022 * pin,
                               lambda u, v: np.stack([np.full(len(u), -face - gap - 0.55 * pin), -u, v], 1)):
            K.add(m, HW.FITTING, sharp=70.0)
        turn = SH.rot((1, 0, 0), float(rng.uniform(-0.4, 0.4)))
        K.add(CK.nut(1.55 * pin, nut, pin * 0.97, n=72), HW.FITTING, turn @ HW.along((1, 0, 0), (face + gap, 0, 0)), 24.0)
        x = face + gap + nut + 0.24 * pin                         # the split pin: an eye, and two legs bent round the bolt
        w = 0.075 * pin
        v = np.linspace(-0.40 * math.pi, 1.40 * math.pi, 15)
        ring = np.stack([np.zeros(15), 0.135 * pin * np.cos(v), r + 0.205 * pin + 0.135 * pin * np.sin(v)], 1)
        K.add(CK.tube(np.vstack([[(0, 0.04 * pin, 0)], ring, [(0, -0.04 * pin, 0)]]), w * 0.62, 8), HW.FITTING, turn @ SH._at(x, 0, 0), 60.0)
        for side, (one, two) in ((-1, (0.30, 0.52)), (1, (0.22, 0.40))):
            leg = CK.spline([(0, side * 0.045 * pin, 0), (0, side * 0.045 * pin, -0.97 * r), (0, side * 0.12 * pin, -r - 0.09 * pin),
                             (0, side * one * pin, -r - 0.10 * pin), (0, side * two * pin, -r + 0.02 * pin)], 5)
            K.add(CK.tube(leg, w * 0.55, 8), HW.FITTING, turn @ SH._at(x, 0, 0), 60.0)
    else:
        tip = face + 0.14 * pin
        K.add(CK.turned([(0, -face - gap), (r, -face - gap), (r, face - 0.9 * bar_d), (0, face - 0.9 * bar_d)], 56, ax), HW.FITTING)
        K.add(CK.screw_thread(pin * 0.985, tip - face + 0.9 * bar_d, max(0.11 * pin, 0.0012, (tip - face + 0.9 * bar_d) / 16.0), 44,
                              HW.along((1, 0, 0), (face - 0.9 * bar_d, 0, 0))), HW.FITTING, sharp=28.0)
        c = 0.22 * pin
        K.add(CK.turned([(0, 0), (0.80 * pin, 0), (0.80 * pin, 0.7 * c), (0.72 * pin, c), (0, c)], 64, HW.along((-1, 0, 0), (-face - gap, 0, 0)),
                        small), HW.FITTING)
        k = np.linspace(0, 2 * math.pi, 72, endpoint=False)
        lug = np.stack([np.cos(k), np.sin(k)], 1) * 0.60 * pin
        lug[:, 0] = np.where(lug[:, 0] > 0, lug[:, 0] * 1.25, lug[:, 0])
        rows, t0, bore = [], 0.21 * pin, 0.27 * pin               # a forged lug: thick at its hole, round at its rim
        for g, y in ((1.0, 0.0), (0.985, 0.35), (0.93, 0.68), (0.84, 0.86), (0.66, 0.97), (0.52, 1.0)):
            rows.append((lug * g, -t0 * y))
        rows = [(o, -y) for o, y in rows[:0:-1]] + rows
        u = lug / np.linalg.norm(lug, axis=1)[:, None]
        rows += [(u * bore * 1.05, -t0 * 0.98), (u * bore, -t0 * 0.8), (u * bore, t0 * 0.8), (u * bore * 1.05, t0 * 0.98)]
        K.add(HW.loft([np.stack([o[:, 0], np.full(72, y), o[:, 1]], 1) for o, y in rows], True), HW.FITTING,
              SH._at(-face - gap - c - 0.62 * pin, 0, 0), 50.0)
    m = K.mesh()
    m.points = {"pin": np.zeros(3), "crown": np.array([0.0, 0.0, inside])}
    return m
