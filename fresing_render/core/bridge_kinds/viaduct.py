"""Stone viaduct or aqueduct: round arches one after the other on tapering piers, a second row of arches where it is very high."""

import math

import numpy as np

from .. import bridge_deck as D
from .. import bridge_members as B
from ..bridge_members import X, Y, Z
from ..bridge_plan import Number
from .row import Kind

WATER = True
KIND = Kind("viaduct", "Stone viaduct", "Round arches of stone, one after the other.", 4, 40, share=0.0, around=1.0, bends=True, paint="stone", order=60)
NUMBERS = [
    Number("pier", "Thickness of the piers at the top", lambda p: 0.17 * p.span + 0.3, lambda p: 0.10 * p.span + 0.2, lambda p: 0.6 * p.span + 1.0, "a sixth of the arch (guess)"),
    Number("ring", "Thickness of the arch's ring", lambda p: 0.25 + 0.035 * p.span, lambda p: 0.2 + 0.02 * p.span, lambda p: 0.4 + 0.08 * p.span, "guess"),
    Number("batter", "How much the piers widen downwards, per m", lambda p: 0.022, lambda p: 0.0, lambda p: 0.06, "1 in 45 a side (guess)", ""),
]


def span(p, need, wet):
    h = max(float(p.road(p.mid) - p.low([p.mid])[0]), 3.0)
    return float(np.clip(0.55 * h + 5.0, 6.0, 25.0))


def deck(p):
    p.deck.edge = 0.45
    p.deck.guard = min(p.deck.guard, 0.3)
    if p.deck.water:                                       # the towpath lies beside the water, on one side only
        p.deck.guard, p.deck.foot = 0.0, 0.5 * p.deck.foot


def cover(p):
    """Road down to the arch's crown."""
    return p.v["ring"] + (1.75 if p.deck.water else 0.55)


def _rise(p, room):
    return float(np.clip(room, 0.16 * p.span, 0.5 * p.span))


def depth(p):
    f, t = p.way()
    r = 0.5 * p.span
    q = min(max(t - p.mid, p.mid - f, 0.0), 0.98 * r)
    return cover(p) + r - math.sqrt(r * r - q * q)


def lay(p):
    step = p.span + p.v["pier"]
    n0 = int((p.mid - 0.5 * p.span - 1.0) / step)
    n1 = int((p.L - p.mid - 0.5 * p.span - 1.0) / step)
    c = [p.mid + i * step for i in range(-n0, n1 + 1)]
    keep = []
    for x in c:                                            # an arch only where there is room under the road
        g = float(np.min(p.low([x - 0.3 * p.span, x, x + 0.3 * p.span])))
        if float(p.road(x)) - cover(p) - g > 0.22 * p.span + 0.8 or x == p.mid:
            keep.append(x)
    i = keep.index(p.mid)
    a = b = i
    while a > 0 and keep[a] - keep[a - 1] < 1.01 * step:
        a -= 1
    while b < len(keep) - 1 and keep[b + 1] - keep[b] < 1.01 * step:
        b += 1
    keep = keep[a:b + 1]
    p.supports = [x - 0.5 * step for x in keep] + [keep[-1] + 0.5 * step]
    p.piers = []
    for f, t in p.blocked():
        for x in p.supports:
            if f - 0.5 * p.v["pier"] < x < t + 0.5 * p.v["pier"]:
                return "A pier of the arches would stand in the ships' way or on a road below."
    return ""


def build(w):
    p, m = w.p, w.m()
    S = p.supports
    s, t, ring = p.span, p.v["pier"], p.v["ring"]
    h = p.deck.half - 0.02                                 # (the parapet stands out a finger)
    cv = cover(p)
    k = 1.44 if p.deck.water else D.FALL * 0.5 * p.deck.road      # (the trough stands on it)
    n = (6, 12, 20)[w.fine]
    big = p.v["batter"]
    base = p.supports[0] + 0.5 * t, p.supports[-1] - 0.5 * t
    spring = {}
    crowns = [0.5 * (a + b) for a, b in zip(S, S[1:])]
    lowest = [float(np.min([w.g(c - 0.5 * s), w.g(c + 0.5 * s)])) for c in crowns]
    for c, g in zip(crowns, lowest):
        top = float(w.z(c)) - cv
        wl = p.water(c)
        spring[c] = _rise(p, top - max(g + 1.0, (wl + 0.4) if wl is not None else -1e9))
    for c in crowns:
        r = spring[c]
        u = np.linspace(-1.0, 1.0, n + 1)
        w_ = np.arcsin(u * 0.9999) if r > 0.45 * s else u * 0
        x = c + 0.5 * s * np.sin(np.linspace(-0.5 * math.pi, 0.5 * math.pi, n + 1))
        R = (0.25 * s * s + r * r) / (2 * r)                # the circle through both feet and the crown
        z0 = float(w.z(c)) - cv
        zb = z0 - R + np.sqrt(np.maximum(R * R - (x - c) ** 2, 0.0))
        zt = w.z(x) - k - 0.09
        B.loft(m, [np.array([(a, -h, b), (a, h, b), (a, h, q), (a, -h, q)]) for a, b, q in zip(x, zb, zt)], "wall")
        del w_
        if w.fine:                                         # the ring's stones stand out a little on both faces
            j = max(9, int(1.9 * s / 0.62)) | 1
            half = math.asin(min(0.5 * s / R, 1.0))
            e = np.linspace(-half, half, j + 1)
            f = 0.5 * (e[1:] + e[:-1])
            C = np.stack([c + (R + 0.5 * ring) * np.sin(f), np.zeros(j), z0 - R + (R + 0.5 * ring) * np.cos(f)], 1)
            T = np.stack([np.cos(f), np.zeros(j), -np.sin(f)], 1)
            N = np.stack([np.sin(f), np.zeros(j), np.cos(f)], 1)
            wide = 0.5 * (e[1] - e[0]) * R - 0.012
            key = np.arange(j) == j // 2                   # the middle one stands up over the others
            long = 0.5 * ring * np.where(key, 1.18, 1.0)[:, None]
            C = C + N * (0.09 * ring * key)[:, None]
            m.boxes(C, T * wide, Y * (h + 0.06), N * long, "ashlar", 0.02 if w.fine > 1 else 0.0)
    # piers: up to the road between two arches, wider towards the ground
    for i, x in enumerate(S):
        near = [q for q in (i - 1, i) if 0 <= q < len(crowns)]
        zs = min(float(w.z(crowns[q])) - cv - spring[crowns[q]] for q in near)
        top = float(np.min(w.z(np.array([x - 0.5 * t, x + 0.5 * t])))) - k - 0.09
        end = i in (0, len(S) - 1)
        g = w.bed(x) - 1.2
        a = 0.5 * t
        zs = max(zs, g + 0.4)
        B.block(m, (x - a, -h, zs), (x + a, h, top), "wall")
        d = big * (zs - g)
        wl = p.water(x)
        cut = 6 if wl is not None else 0
        if cut:                                            # a pointed nose where the water comes from
            q = wl + 2.4
            if q < zs:
                e = big * (zs - q)
                B.loft(m, [B.ring(x, 0, q, a + e, h + e), B.ring(x, 0, zs, a, h)], "wall")
                rows = [(g, d), (q, e)]
            else:
                rows = [(g, d), (zs, 0.0)]
            B.loft(m, [np.array([(x - a - v, -h - v, z), (x, -h - v - 1.5 * a, z), (x + a + v, -h - v, z), (x + a + v, h + v, z), (x, h + v + 1.5 * a, z), (x - a - v, h + v, z)]) for z, v in rows], "wall")
            z, v = rows[-1]                                # their sloping caps, and the wide foot under the water's edge
            for sg in (-1.0, 1.0):
                y = sg * (h + v)
                j = max(2, int(round(1.1 * a / 0.42))) if w.fine else 1
                e = [(z - 0.02, 1.0), (z + 0.22, 1.0), *[(z + 0.24 + 1.1 * a * (i + 1) / j, 1.0 - 0.94 * (i + 1) / j) for i in range(j)]]
                for (z0, f0), (z1, f1) in zip(e, e[1:]):   # course by course
                    o = 0.03 if f1 < f0 else 0.08
                    B.loft(m, [np.array([(x - (a + v) * (0.35 + 0.65 * f) - o, y, zz), (x, y + sg * (1.5 * a * f + o), zz), (x + (a + v) * (0.35 + 0.65 * f) + o, y, zz)]) for zz, f in ((z0, f0), (z1, f1 + 0.02))], "ashlar")
            v = big * max(zs - wl, 0.0) + 0.45
            B.loft(m, [np.array([(x - a - v, -h - v, z), (x, -h - v - 1.5 * a, z), (x + a + v, -h - v, z), (x + a + v, h + v, z), (x, h + v + 1.5 * a, z), (x - a - v, h + v, z)]) for z in (g, wl + 0.35)], "wall")
        else:
            B.loft(m, [B.ring(x, 0, g, a + d, h + d), B.ring(x, 0, zs, a, h)], "wall")
            q = w.g(x) + 0.7
            if q < zs - 2.0:
                v = big * (zs - q) + 0.28
                B.loft(m, [B.ring(x, 0, g, a + v, h + v), B.ring(x, 0, q - 0.12, a + v, h + v), B.ring(x, 0, q, a + v - 0.12, h + v - 0.12)], "ashlar")
        if w.fine:                                         # the band the arch springs from
            B.block(m, (x - a - 0.14, -h - 0.14, zs - 0.28), (x + a + 0.14, h + 0.14, zs + 0.02), "ashlar", 0.03)
        if w.fine > 1 and zs - g > 4.0:                    # big stones at its corners, long and short by turns
            z = np.arange((wl + 2.7 if wl is not None else w.g(x) + 0.8), zs - 0.75, 0.46)
            j = np.arange(len(z))
            v = big * (zs - z)
            for sx in (-1.0, 1.0):
                for sy in (-1.0, 1.0):
                    lx, ly = np.where(j % 2 == 0, 0.46, 0.27) * min(1.0, a) * (1 + 0.16 * np.sin(j * 2.4 + 5 * sx + x)), np.where(j % 2 == 0, 0.27, 0.46) * (1 + 0.16 * np.sin(j * 3.7 + 3 * sy + x))
                    c = np.stack([x + sx * (a + v + 0.03 - lx), sy * (h + v + 0.03 - ly), z + 0.23], 1)
                    m.boxes(c, X * lx[:, None], Y * ly[:, None], Z * 0.222, "ashlar", 0.02)
        w.stands.append(dict(x=float(x), half=h + d, thick=2 * (a + d), top=top, foot=g + 1.2, end=bool(end) or not 2.0 < x < p.L - 2.0))
    _tiers(w, m, S, crowns, lowest, spring, cv, h)
    # solid ends into the bank
    for lo, hi in ((0.0, base[0] - t), (base[1] + t, p.L)):
        if hi - lo > 0.3:
            x = D.xs(w, lo, hi, 6.0)
            gz = np.array([w.g(v) for v in x]) - 1.2
            zt = w.z(x) - k - 0.09
            B.loft(m, [np.array([(a, -h, min(b, q - 0.5)), (a, h, min(b, q - 0.5)), (a, h, q), (a, -h, q)]) for a, b, q in zip(x, gz, zt)], "wall")
            w.stands.append(dict(x=0.5 * (lo + hi), half=h, thick=hi - lo, top=float(zt.min()), foot=float(gz.min()), end=True))
    if p.deck.water:
        D.canal(w, m, 0.0, p.L)
        return
    D.roadway(w, m, 0.0, p.L, rails=False)
    for sg in (1.0, -1.0):                                 # string course, parapet and its flat stones
        y = sg * (h - 0.22)
        D.strip(w, m, 0.0, p.L, D.slab(sg * (h - 0.1), sg * (h + 0.16), -k - 0.30, -k - 0.06), "ashlar")
        D.strip(w, m, 0.0, p.L, D.slab(y - 0.20, y + 0.20, -k - 0.06, -k + 1.0), "wall")
        D.strip(w, m, 0.0, p.L, D.slab(y - 0.28, y + 0.28, -k + 1.0, -k + 1.14), "ashlar")
    D.lamp_posts(w, m, 0.0, p.L, step=28.0)


def _tiers(w, m, S, crowns, lowest, spring, cv, h):
    """Arches between the piers lower down, where they are very tall."""
    p = w.p
    s = p.span
    n = (6, 12, 20)[w.fine]
    high = max(float(w.z(c)) - cv - spring[c] - g for c, g in zip(crowns, lowest))
    rows = int(high / 30.0)
    if rows < 1:
        return
    ref = max(float(w.z(c)) - cv - spring[c] for c in crowns)
    for j in range(1, rows + 1):
        level = ref - j * high / (rows + 1)
        for c, g in zip(crowns, lowest):
            wl = p.water(c)
            foot = max(g, wl if wl is not None else -1e9)
            if level - foot < 0.62 * s + 1.5 or any(f < c + 0.5 * s and t > c - 0.5 * s for f, t in p.blocked()) and level - foot < 0.62 * s + 9:
                continue
            u = np.linspace(-0.5 * math.pi, 0.5 * math.pi, n + 1)
            x, zb = c + 0.5 * s * np.sin(u), level - 1.1 - 0.5 * s + 0.5 * s * np.cos(u)
            d = 0.62 * h
            B.loft(m, [np.array([(a, -d, b), (a, d, b), (a, d, level), (a, -d, level)]) for a, b in zip(x, zb)], "wall")
