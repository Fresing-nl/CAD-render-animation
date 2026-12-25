"""Simple vehicles that stand in a car park (task 0895c): stand-ins of no make until the kit's own cars, lorries and buses are there.

No Blender. ``shape(kind, near)`` → a ``car_park_shapes.Mesh``: metres, nose at +x, x = 0 the middle of its length, on z = 0. A car's body
is lines drawn from the side (belt, roof) swept over its width, with real wheel arches; ``near`` = seen from a few metres, else a far
one of about a tenth of its faces. The paint is the material "paint": its colour comes from each standing vehicle (``COLOURS``).
"""

from __future__ import annotations

import math
from functools import lru_cache

import numpy as np

from .car_park_shapes import Mesh

# what stands how often: (kind, weight)
MIX = {
    "car": (("hatch", 5), ("saloon", 3), ("estate", 3), ("suv", 4), ("small", 3), ("van", 1)),
    "low": (("hatch", 5), ("saloon", 3), ("estate", 3), ("suv", 4), ("small", 3)),          # under a height bar
    "van": (("van", 7), ("suv", 1), ("estate", 1)),
    "truck": (("semi", 6), ("lorry", 3)),
    "bus": (("bus", 1),),
}
# paint on the road, roughly as often as one sees it (own choice): sRGB
COLOURS = {
    "car": ((0.045, 0.047, 0.05), (0.045, 0.047, 0.05), (0.30, 0.31, 0.33), (0.30, 0.31, 0.33), (0.62, 0.64, 0.66), (0.62, 0.64, 0.66), (0.90, 0.90, 0.88),
            (0.90, 0.90, 0.88), (0.10, 0.17, 0.32), (0.13, 0.30, 0.50), (0.50, 0.06, 0.06), (0.17, 0.26, 0.22), (0.45, 0.38, 0.30)),
    "van": ((0.90, 0.90, 0.88), (0.90, 0.90, 0.88), (0.90, 0.90, 0.88), (0.62, 0.64, 0.66), (0.12, 0.20, 0.38), (0.85, 0.62, 0.08)),
    "truck": ((0.90, 0.90, 0.88), (0.12, 0.25, 0.48), (0.60, 0.08, 0.06), (0.16, 0.36, 0.24), (0.85, 0.45, 0.06), (0.32, 0.33, 0.35)),
    "bus": ((0.90, 0.90, 0.88), (0.14, 0.32, 0.55), (0.62, 0.64, 0.66), (0.60, 0.08, 0.10), (0.85, 0.62, 0.08)),
}
# length, width, height, front axle and rear axle from the nose, wheel radius, sill, then lines from the nose (x from the nose, z):
# the belt (where the glass begins) and the top; the pillars' x: windscreen foot, its top, rear glass top, its foot
CARS = {
    "small": (3.65, 1.66, 1.50, 0.70, 3.10, 0.30, 0.20, ((0, 0.62), (0.25, 0.80), (0.95, 0.97), (3.45, 1.02), (3.65, 0.80)), (0.90, 1.72, 3.10, 3.52)),
    "hatch": (4.28, 1.79, 1.46, 0.86, 3.48, 0.32, 0.20, ((0, 0.60), (0.22, 0.76), (1.20, 0.97), (4.05, 1.04), (4.28, 0.84)), (1.15, 2.05, 3.55, 4.10)),
    "saloon": (4.70, 1.83, 1.44, 0.86, 3.70, 0.33, 0.20, ((0, 0.58), (0.22, 0.75), (1.40, 0.95), (3.80, 1.02), (4.60, 1.03), (4.70, 0.80)), (1.35, 2.25, 3.20, 4.05)),
    "estate": (4.72, 1.83, 1.49, 0.86, 3.70, 0.33, 0.20, ((0, 0.58), (0.22, 0.75), (1.40, 0.95), (4.50, 1.04), (4.72, 0.82)), (1.35, 2.25, 4.15, 4.60)),
    "suv": (4.52, 1.87, 1.68, 0.90, 3.58, 0.37, 0.27, ((0, 0.70), (0.16, 0.92), (1.30, 1.10), (4.30, 1.17), (4.52, 0.95)), (1.25, 2.02, 3.85, 4.33)),
}
BOXES = {"van": (5.95, 2.02, 2.55), "lorry": (9.6, 2.55, 3.80), "semi": (16.4, 2.55, 3.95), "bus": (12.4, 2.55, 3.40)}
SIZES = {**{k: v[:3] for k, v in CARS.items()}, **BOXES}


def _line(pts, x):
    p = np.array(pts)
    return np.interp(x, p[:, 0], p[:, 1])


def _wheel(m: Mesh, x: float, y: float, r: float, wide: float, side: float, near: bool) -> None:
    n = 20 if near else 8
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    c, s = np.cos(a), np.sin(a)
    rings = [(r * 0.62, 0.0), (r * 0.94, 0.0), (r, 0.03), (r, wide - 0.03), (r * 0.94, wide)] if near else [(r, 0.0), (r, wide)]
    P = [np.column_stack([x + q * c, np.full(n, y - side * d), r + q * s]) for q, d in rings]
    for p, q in zip(P[:-1], P[1:]):
        m.ring(p, q, "tyre", flip=side > 0, smooth=True)
    if not near:
        m.poly(P[0] if side < 0 else P[0][::-1], "rim")
        return
    in_ = np.column_stack([x + r * 0.58 * c, np.full(n, y - side * 0.05), r + r * 0.58 * s])
    m.ring(P[0], in_, "rim", flip=side < 0, smooth=True)
    m.poly(in_ if side < 0 else in_[::-1], "dark")
    for k in range(5):                                      # spokes
        t = 2 * math.pi * k / 5 + 0.3
        d, e = np.array([math.cos(t), 0, math.sin(t)]), np.array([-math.sin(t), 0, math.cos(t)])
        o = np.array([x, y - side * 0.02, r])
        q = [o + d * 0.04 + e * 0.066, o + d * 0.04 - e * 0.066, o + d * r * 0.62 - e * 0.045, o + d * r * 0.62 + e * 0.045]
        m.poly(q if side > 0 else q[::-1], "rim")
    hub = np.column_stack([x + 0.07 * c, np.full(n, y - side * 0.012), r + 0.07 * s])
    m.poly(hub if side < 0 else hub[::-1], "rim")


def _car(kind: str, near: bool) -> Mesh:
    L, W, H, fa, ra, R, sill, belt, (w0, w1, r0, r1) = CARS[kind]
    m = Mesh()
    arch = R + 0.055
    xs = {0.0, 0.05, 0.14, L - 0.12, L - 0.04, L, w0, w1, r0, r1}
    xs |= {float(v) for v in np.linspace(0.3, L - 0.3, 22 if near else 5)}
    for a in (fa, ra):
        xs |= {a + arch * math.cos(t) for t in np.linspace(0, math.pi, 13 if near else 5)} | {a - arch - 1e-3, a + arch + 1e-3}
    xs = sorted(xs)
    xs = [x for k, x in enumerate(xs) if k == 0 or x - xs[k - 1] > 5e-4]
    mid = (w1 + r0) / 2
    secs, tags = [], []
    for x in xs:
        end = min(x, L - x)
        plan = 1.0 - 0.13 * max(0.0, 1.0 - end / 0.55) ** 2.2   # rounded towards nose and tail
        w = W / 2 * plan
        zb = float(_line(belt, x))
        roof = H - 0.05 * ((x - mid) / (L / 2)) ** 2 * 1.6
        if x <= w0 or x >= r1:
            top = zb
        elif x < w1:
            top = zb + (roof - zb) * math.sin(math.pi / 2 * (x - w0) / (w1 - w0)) ** 1.05
        elif x > r0:
            top = zb + (roof - zb) * math.sin(math.pi / 2 * (r1 - x) / (r1 - r0)) ** 0.9
        else:
            top = roof
        zs = sill + 0.10 * max(0.0, 1.0 - end / 0.5)
        for a in (fa, ra):
            if abs(x - a) <= arch + 1e-6:
                zs = max(zs, R + math.sqrt(max(arch * arch - (x - a) ** 2, 0.0)))
        up = max(top - zb, 0.0)
        g = w * 0.93 - 0.20 * min(up / 0.45, 1.0)              # the glass leans in
        crown = 0.035 if up < 0.02 else 0.045
        zs = min(zs, zb - 0.12)
        z1 = max(zs + 0.02, 0.36 if near else zs + 0.02)
        z1 = min(z1, zb - 0.09)
        sec = [(w * 0.965, zs), (w * 0.995, z1), (w, (z1 + zb) / 2), (w * 0.985, zb - 0.055), (w * 0.93, zb), (g, zb + up * 0.86 if up > 0.02 else zb + 0.004),
               (g * 0.90, zb + up + 0.004), (g * 0.5, zb + up + crown * 0.75), (0.0, zb + up + crown)]
        secs.append([(L / 2 - x, y, z) for y, z in sec])
        tags.append((x, up))
    S = np.array(secs)
    full = np.concatenate([S, (S * [1, -1, 1])[:, -2::-1]], 1)     # over the roof to the other side
    n, k = full.shape[:2]
    F = full.reshape(-1, 3)
    pillar = 0.055
    for i in range(n - 1):
        xm, up = (xs[i] + xs[i + 1]) / 2, min(tags[i][1], tags[i + 1][1])
        for j in range(k - 1):
            jj = min(j, k - 2 - j)
            mat = "paint"
            if jj == 0 and near:
                mat = "dark"
            side_glass = jj == 4 and up > 0.10 and w0 + 0.30 < xm < r1 - 0.22
            screen = (w0 < xm < w1 - 0.02 or r0 + 0.03 < xm < r1 - 0.02) and jj >= 6
            if side_glass and near:
                post = any(abs(xm - q) < pillar for q in ((w1 + r0) / 2 - 0.05, r0 - 0.05 if r1 - r0 < 0.6 else r0 + 0.1))
                side_glass = not post
            if side_glass or screen:
                mat = "glass"
            m.face([F[q] for q in (i * k + j, (i + 1) * k + j, (i + 1) * k + j + 1, i * k + j + 1)][::-1], mat, True)
    m.poly(full[0], "paint" if not near else "dark")
    m.poly(full[-1][::-1], "paint")
    zu = sill + 0.03
    m.box((0, 0, zu + 0.02), (L - 0.3, W * 0.62, 0.06), "dark")
    for a in (fa, ra):                                          # what one sees through the arches
        m.box((L / 2 - a, 0, R + 0.18), (2 * arch + 0.02, W * 0.66, 0.42), "dark")
        for s in (-1, 1):
            _wheel(m, L / 2 - a, s * (W / 2 - 0.035), R, 0.21, s, near)
    zf, zr = float(_line(belt, 0.12)), float(_line(belt, L - 0.1))
    for s in (-1, 1):
        fx, fy = L / 2 - 0.02, W / 2 * 0.70
        m.slab([(fx + 0.012, s * (fy - 0.20), zf - 0.13), (fx - 0.10, s * (fy + 0.165), zf - 0.09), (fx - 0.10, s * (fy + 0.165), zf + 0.02), (fx + 0.012, s * (fy - 0.20), zf - 0.02)],
               (1, 0.4 * s, 0), 0.02, "lamp")
        m.slab([(-L / 2 - 0.012, s * (fy - 0.10), zr - 0.10), (-L / 2 + 0.10, s * (fy + 0.175), zr - 0.10), (-L / 2 + 0.10, s * (fy + 0.175), zr + 0.05), (-L / 2 - 0.012, s * (fy - 0.10), zr + 0.05)],
               (-1, 0.4 * s, 0), 0.02, "red")
        if near:
            m.box((L / 2 - w0 - 0.42, s * (W / 2 + 0.06), float(_line(belt, w0 + 0.4)) + 0.09), (0.13, 0.20, 0.14), "paint")
            doors = ((w0 + 0.12, ), ((w0 + w1) / 2 + 0.75,), (r0 + 0.02,)) if kind != "small" else ((w0 + 0.12,), (w0 + 1.35,))
            for (d,) in doors:
                if min(abs(d - fa), abs(d - ra)) > arch + 0.03:
                    m.box((L / 2 - d, s * (W / 2 - 0.007), (0.40 + float(_line(belt, d))) / 2), (0.008, 0.022, float(_line(belt, d)) - 0.47), "dark")
            m.box((L / 2 - (w0 + w1) / 2 - 0.55, s * (W / 2 + 0.004), float(_line(belt, w1)) - 0.12), (0.17, 0.03, 0.025), "paint")
    if near:
        m.box((L / 2 + 0.005, 0, zf - 0.30), (0.05, W * 0.62, 0.12), "dark")
        m.box((L / 2 + 0.032, 0, zf - 0.30), (0.012, 0.52, 0.11), "plate")
        m.box((-L / 2 - 0.004, 0, zr - 0.16), (0.02, 0.52, 0.11), "plate")
        m.box((-L / 2 + 0.02, 0, 0.40), (0.06, W * 0.70, 0.13), "dark")
    return m


def _boxy(kind: str, near: bool) -> Mesh:
    L, W, H = BOXES[kind]
    m = Mesh()
    f = L / 2

    def body(prof, w, mat, lean=0.0, from_z=1.0, round_=0.0):
        """A side view (x, z) as wide as ``w``, its upper part leaning in."""
        a = np.array([(x, w / 2 - lean * max(0.0, (z - from_z) / max(H - from_z, 0.1)), z) for x, z in prof])
        b = a * [1, -1, 1]
        m.poly(a[::-1], mat), m.poly(b, mat)
        for i in range(len(a)):
            j = (i + 1) % len(a)
            m.face([a[i], a[j], b[j], b[i]], mat, False)
    y = W / 2

    def pane(q, n, mat="glass"):
        m.slab(q, n, 0.012, mat)
    if kind == "van":
        R = 0.35
        body([(-f, 0.42), (-f, 2.38), (-f + 0.10, H), (f - 1.75, H), (f - 1.15, H - 0.12), (f - 0.52, 1.36), (f - 0.12, 1.10), (f, 0.80), (f - 0.02, 0.36), (f - 0.1, 0.30), (-f + 0.05, 0.30)],
             W, "paint", 0.10, 1.2)
        pane([(f - 0.55, -y + 0.16, 1.40), (f - 0.55, y - 0.16, 1.40), (f - 1.13, y - 0.24, 2.36), (f - 1.13, -y + 0.24, 2.36)], (1, 0, 0.6))
        for s in (-1, 1):
            pane([(f - 1.95, s * (y - 0.017), 1.42), (f - 0.82, s * (y - 0.017), 1.42), (f - 1.28, s * (y - 0.075), 2.16), (f - 1.95, s * (y - 0.075), 2.16)], (0, s, 0))
            m.box((f - 0.04, s * 0.78, 0.86), (0.12, 0.30, 0.20), "lamp")
            m.box((-f, s * 0.92, 1.05), (0.04, 0.13, 0.50), "red")
            if near:
                m.box((f - 0.95, s * (y + 0.12), 1.52), (0.10, 0.20, 0.30), "dark")
                for x in (f - 2.05, f - 3.25):
                    m.box((x, s * (y - 0.022), 1.30), (0.01, 0.06, 1.75), "dark")
                m.box((-0.6, s * (y + 0.004), 0.62), (L - 2.9, 0.03, 0.09), "dark")
            for x in (f - 1.0, -f + 1.25):
                m.disc((x, s * (y + 0.003), R), 0.42, s, "dark", 20 if near else 8)
                _wheel(m, x, s * (y + 0.02), R, 0.22, s, near)
        m.box((f, 0, 0.45), (0.10, W * 0.94, 0.26), "dark"), m.box((-f, 0, 0.42), (0.10, W * 0.94, 0.18), "dark")
        m.box((f + 0.055, 0, 0.45), (0.01, 0.52, 0.11), "plate"), m.box((-f - 0.03, 0.3, 1.0), (0.02, 0.52, 0.11), "plate")
        return m
    if kind == "bus":
        R = 0.48
        body([(-f, 0.45), (-f, H - 0.12), (-f + 0.12, H), (f - 0.25, H), (f - 0.06, H - 0.18), (f, 1.2), (f - 0.02, 0.38), (-f + 0.05, 0.38)], W, "paint", 0.05, 1.2)
        pane([(f + 0.0, -y + 0.09, 1.05), (f + 0.0, y - 0.09, 1.05), (f - 0.055, y - 0.13, H - 0.42), (f - 0.055, -y + 0.13, H - 0.42)], (1, 0, 0))
        n = 7
        for s in (-1, 1):
            for k in range(n):
                a = -f + 0.35 + k * (L - 1.0) / n
                pane([(a, s * (y - 0.018), 1.38), (a + (L - 1.0) / n - 0.05, s * (y - 0.018), 1.38), (a + (L - 1.0) / n - 0.05, s * (y - 0.040), H - 0.62), (a, s * (y - 0.040), H - 0.62)], (0, s, 0))
            m.box((f - 0.05, s * 0.98, 0.72), (0.12, 0.34, 0.20), "lamp"), m.box((-f, s * 1.10, 1.0), (0.04, 0.14, 0.55), "red")
            if near:
                m.box((f + 0.18, s * (y + 0.06), 2.35), (0.16, 0.14, 0.42), "dark")
                for k in range(4):                          # luggage flaps
                    m.box((-f + 3.6 + k * 1.35, s * (y - 0.002), 0.85), (0.012, 0.012, 0.74), "dark")
            for x in (f - 2.75, -f + 3.3):
                m.disc((x, s * (y + 0.004), R), 0.58, s, "dark", 20 if near else 8)
                _wheel(m, x, s * (y + 0.01), R, 0.30, s, near)
        pane([(f - 2.05, -(y - 0.0), 0.50), (f - 0.75, -(y - 0.0), 0.50), (f - 0.75, -(y - 0.035), 2.75), (f - 2.05, -(y - 0.035), 2.75)], (0, -1, 0))
        m.box((-0.5, 0, H + 0.08), (3.0, 1.7, 0.18), "panel")
        m.box((-f - 0.01, 0, 1.55), (0.03, 1.5, 0.8), "dark"), m.box((f + 0.005, 0, 0.5), (0.02, 0.52, 0.11), "plate")
        return m
    # a cab, and what it carries
    R = 0.50
    cab = 2.25
    body([(f - cab, 0.95), (f - cab, 3.42), (f - cab + 0.15, 3.66), (f - 0.75, 3.62), (f - 0.42, 3.22), (f - 0.06, 1.75), (f, 1.45), (f, 0.45), (f - 0.12, 0.36), (f - 0.75, 0.36), (f - 0.80, 0.95)],
         W - 0.05, "paint", 0.06, 1.6)
    pane([(f - 0.055, -1.10, 1.80), (f - 0.055, 1.10, 1.80), (f - 0.36, 1.06, 2.98), (f - 0.36, -1.06, 2.98)], (1, 0, 0.25))
    for s in (-1, 1):
        pane([(f - 1.35, s * (y - 0.028), 1.75), (f - 0.32, s * (y - 0.028), 1.75), (f - 0.52, s * (y - 0.052), 2.68), (f - 1.35, s * (y - 0.052), 2.68)], (0, s, 0))
        m.box((f, s * 0.95, 0.72), (0.06, 0.42, 0.22), "lamp")
        if near:
            m.box((f - 0.18, s * (y + 0.12), 2.35), (0.12, 0.22, 0.60), "dark")
            m.box((f - 1.42, s * (y - 0.024), 1.95), (0.012, 0.02, 1.9), "dark"), m.box((f - 0.62, s * (y - 0.1), 0.62), (0.4, 0.16, 0.08), "dark")
    m.box((f + 0.005, 0, 1.15), (0.04, 1.7, 0.50), "dark"), m.box((f + 0.02, 0, 0.55), (0.06, W - 0.5, 0.22), "dark"), m.box((f + 0.055, 0, 0.55), (0.012, 0.52, 0.11), "plate")
    back = -f
    front = f - cab - (0.18 if kind == "lorry" else 0.55)
    z0 = 1.05 if kind == "lorry" else 1.12
    m.box(((front + back) / 2, 0, (z0 + H) / 2), (front - back, W, H - z0), "panel")
    m.box(((f - 1 + back) / 2, 0, 0.88), (f - 1 - back - 0.2, 0.86, 0.26), "dark")
    axles = (f - 1.40, back + 2.35, back + 3.65) if kind == "lorry" else (f - 1.40, f - 5.15, back + 2.0, back + 3.31, back + 4.62)
    for x in axles:
        for s in (-1, 1):
            _wheel(m, x, s * (y - 0.03), R, 0.32, s, near)
            if near and x != axles[0]:
                m.box((x, s * (y - 0.2), 1.03), (1.05, 0.36, 0.03), "dark")
    for s in (-1, 1):
        m.box((back - 0.01, s * 1.02, 0.95), (0.04, 0.40, 0.16), "red")
        if near:
            a, b = (axles[1 if kind == "semi" else 0] - 0.8, axles[-1] + 0.7)
            for z in (0.55, 0.85):                         # the side guard
                m.box(((a + b) / 2, s * (y - 0.06), z), (abs(a - b), 0.04, 0.10), "rim")
            m.box(((front + back) / 2, s * (y - 0.004), z0 + 0.07), (front - back, 0.02, 0.12), "rim")
            m.box((back - 0.006, s * 0.02, (z0 + H) / 2), (0.015, 0.02, H - z0 - 0.2), "dark")
            for z in (z0 + 0.3, H - 0.4):
                m.box((back - 0.02, s * 0.6, z), (0.03, 0.9, 0.05), "rim")
    m.box((back + 0.05, 0, 0.55), (0.10, W - 0.2, 0.13), "dark")
    m.box((back - 0.01, 0, 0.72), (0.02, 0.52, 0.11), "plate")
    if kind == "semi" and near:                            # legs and tanks
        for s in (-1, 1):
            m.box((f - 6.6, s * 0.75, 0.68), (0.14, 0.14, 0.80), "rim")
            m.box((f - 3.3, s * 0.95, 0.72), (1.15, 0.50, 0.58), "rim")
    return m


@lru_cache(maxsize=None)
def shape(kind: str, near: bool = True) -> Mesh:
    return _car(kind, near) if kind in CARS else _boxy(kind, near)


def pick(use: str, r: float) -> tuple:
    """(kind, sRGB) of a vehicle from its number 0 … 1."""
    rows = MIX[use]
    total = sum(w for _k, w in rows)
    x, k = r * total, 0
    while k < len(rows) - 1 and x >= rows[k][1]:
        x -= rows[k][1]
        k += 1
    kind = rows[k][0]
    colours = COLOURS["van" if kind == "van" else use if use in ("truck", "bus") else "car"]
    return kind, colours[int((r * 7919.0) % 1.0 * len(colours)) % len(colours)]
