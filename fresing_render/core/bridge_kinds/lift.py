"""Vertical lift bridge: the whole span goes up between two towers; weights as heavy as it go down."""

import numpy as np

from .. import bridge_deck as D
from .. import bridge_members as B
from .. import bridge_plan as BP
from ..bridge_members import X, Y, Z, i_beam, rect, tube
from ..bridge_plan import Number
from . import bascule, truss
from .row import Kind

KIND = Kind("lift", "Lift bridge", "The whole span goes up between two towers, weights go down.", 12, 165, share=0.0, around=1.0, moves=True, paint="green", order=22)


def _up(p):
    o = p.ships
    h = BP.clear_of(o)[0] if o else 8.0
    if o and o.cls in ("RD", "sea", "ocean") or h >= 25:
        return max(h, 30.0)
    return max(h + 2.5, 11.0)


NUMBERS = [
    Number("up", "How far the span goes up", _up, lambda p: 3.0, lambda p: 60.0, "the ships' height and a little (guess)"),
    Number("high", "Height of the span's frame", lambda p: max(p.span / 9.0, 2.2), lambda p: 1.3, lambda p: max(p.span / 4, 3.0), "span / 9 (guess)"),
]
E = 1.7                          # m the span lies on its pier


def _tower(p):
    return float(np.clip(0.05 * p.v.get("up", 14.0) + 0.6 + 0.022 * p.span, 3.0, 7.0))


def room(p):
    return (2.0 + 2 * E + 7.0,) * 2


def span(p, need, wet):
    return max(need * 1.1 + 2.0, 0.85 * wet if wet < 70 else 40.0, 15.0)


def deck(p):
    p.deck.plane = 1.0


def depth(p):
    return truss._dd(p) + 0.1


def lay(p):
    e = 2 * E + _tower(p) + 1.0
    if p.a - e < -0.01 or p.b + e > p.L + 0.01:
        return f"Its towers need {e:.0f} m beside the opening."
    p.supports = [p.a - e, p.a, p.b, p.b + e]
    return BP.sides(p, max(p.supports[0], 0.0), min(p.supports[3], p.L))


def build(w):
    p, m = w.p, w.m()
    d = p.deck
    k = D.FALL * 0.5 * d.road
    s, up = p.span, p.v["up"]
    H = p.v["high"]
    dd = truss._dd(p)
    old = p.year < 1965
    lo, hi = p.a - E, p.b + E
    leaf = w.m("span")
    curved = s > 50 and H > 6.4

    def h(x):
        u = np.abs(2 * (np.asarray(x, float) - p.mid) / (hi - lo))
        return H * (1 - 0.30 * u ** 2) if curved else np.full(np.shape(x), H)
    truss._part(w, leaf, lo + 0.55, hi - 0.55, h, 0.9)
    D.roadway(w, leaf, lo + 0.05, hi - 0.05, lamps=False)
    w.move("span", "SLIDE", (p.mid, 0, float(w.z(p.mid))), Z, [(0, 0), (20, 0), (100, up)], words="Span")
    tw = _tower(p)
    yo = d.half + 0.95                                     # the towers stand beside the span
    frame = float(w.z(p.mid)) - k + H
    shaft = 0.45 if old else 0.0
    cw = float(np.clip(0.055 * s + 1.2, 2.2, 5.5))         # the weight's height
    road = max(float(w.z(lo)), float(w.z(hi)))
    top = max(frame + up + 2.2, road + 5.6 + cw + up + 1.2)
    r = float(np.clip(0.03 * s, 0.9, 2.2))
    for i, (x, way) in enumerate(((lo, 1.0), (hi, -1.0)), 1):
        c = x - way * (0.35 + 0.5 * tw)                    # the tower's middle
        z = float(w.z(x))
        g = w.bed(x) - 1.2
        seat = z - dd - 0.35
        o = yo + 1.3
        wl = p.water(x + way * 3)
        a0, a1 = sorted((p.a if way > 0 else p.b, c - way * (0.5 * tw + 0.9)))
        f = (3, 6, 10)[w.fine]
        half = 0.5 * (a1 - a0)
        B.loft(m, [B.nosed(a0 + half, 0, q, half, o + e, f) if wl is not None else B.ring(a0 + half, 0, q, half, o + 0.4, cut=0.3) for q, e in ((g, 1.2), (seat, 1.2))], "concrete")
        B.block(m, (x - way * 0.06, -o + 0.4, seat - 0.02), (c - way * (0.5 * tw + 0.8), o - 0.4, z - k - 0.10), "concrete", 0.05)
        for sg in (-1.0, 1.0):
            B.block(m, (x + way * 0.35, sg * d.cable - 0.4, seat - 0.02), (x + way * 1.25, sg * d.cable + 0.4, seat + 0.3), "zinc")
        w.stands.append(dict(x=a0 + half, half=o + 1.2, thick=2 * half, top=seat, foot=g + 1.2))
        r0, r1 = sorted((x - way * 0.08, c - way * (0.5 * tw + 0.8)))
        D.roadway(w, m, r0, r1, lamps=False, rails=False)
        base = z - k + 0.02
        yl = yo + 0.35
        if old:
            _lattice_tower(w, m, c, way, tw, yl, base, top)
        else:
            for sg in (-1.0, 1.0):
                q = np.linspace(base, top + 0.4, 5)
                B.loft(m, [B.ring(c, sg * (yl + 0.25), v, 0.5 * tw * (1.0 - 0.10 * t), 0.75, cut=0.35) for t, v in zip(np.linspace(0, 1, 5), q)], "white")
        # the head with its wheels
        B.block(m, (c - 0.5 * tw - 0.3, -yl - 0.9, top), (c + 0.5 * tw + 0.3, yl + 0.9, top + 0.55), "paint" if old else "white", 0.05)
        if old:                                            # the deep beams that carry the wheels, front and back
            for u in (-1.0, 1.0):
                x_ = c + u * (0.5 * tw + 0.17)
                m.bars([(x_, -yl - 0.5, top - 0.60)], [(x_, yl + 0.5, top - 0.60)], i_beam(0.30, 1.2, 0.05, 0.03) if w.fine else rect(0.2, 1.2), Z, "paint")
                if w.fine:
                    v = np.linspace(-yl, yl, 2 * max(3, int(yl)) + 1)
                    m.boxes(np.stack([np.full(len(v), x_), v, np.full(len(v), top - 0.60)], 1), X * 0.13, Y * 0.012, Z * 0.55, "paint")
            yh = 0.8 * d.half if d.cable <= 2.6 else d.cable   # the winches' room between the wheels, a rail round the platform
            if p.edits.get("house") is not False and yh - 0.85 > 1.2:
                B.house(m, c, 0.0, top + 0.55, 0.5 * tw - 0.05, min(yh - 0.85, 3.4), 2.5, "paint", False, look=(-way, 0.0))
            if w.fine:
                R = np.array([(c + a_ * (0.5 * tw + 0.22), b_ * (yl + 0.82), top + 0.55) for a_, b_ in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
                for h_ in (0.55, 1.05):
                    m.bars(R + Z * h_, np.roll(R, -1, 0) + Z * h_, rect(0.045, 0.045), Z, "zinc")
                V = np.concatenate([np.linspace(R[j], R[(j + 1) % 4], 5, endpoint=False) for j in range(4)])
                m.bars(V, V + Z * 1.05, rect(0.045, 0.045), X, "zinc")
        zs = top + 0.55 + 1.05 * r + 0.25
        ys = np.array([-1.0, 1.0]) * (d.cable if d.cable > 2.6 else 0.8 * d.half)
        xf = x + way * 0.62                                # where the ropes go down to the span
        xs_ = xf - way * r
        for y in ys:
            B.wheel(m, (xs_, y, zs), Y, r, 0.42, 8, "steel", grooves=4)
            for e in (-0.48, 0.48):
                B.loft(m, [B.ring(xs_, y + e, top + 0.5, 0.75 * r, 0.12), B.ring(xs_, y + e, zs + 0.2, 0.2 * r + 0.1, 0.12)], "paint")
        if not old:                                        # a hood over them
            B.block(m, (c - 0.5 * tw - 0.2, -yl - 0.8, zs + r + 0.5), (c + 0.5 * tw + 0.5 * 0, yl + 0.8, zs + r + 0.7), "zinc", 0.03)
            for u in (-0.42, 0.42):
                for sg in (-1, 1):
                    m.bars([(c + u * tw, sg * (yl + 0.6), top + 0.5)], [(c + u * tw, sg * (yl + 0.6), zs + r + 0.52)], rect(0.16, 0.16), X, "zinc")
        name = f"weight {i}"
        q = w.m(name)
        xw = xf - way * 2 * r
        zt = zs - 1.4 - 0.2 * r - 0.9                       # its top when the span is down
        zt = min(zt, top - 0.35)
        t = float(np.clip(0.30 * tw, 0.55, 1.4))
        xc = float(np.clip(xw, c - 0.5 * tw + t + 0.25, c + 0.5 * tw - t - 0.25))
        B.block(q, (xc - t, -yo + 0.75, zt - cw), (xc + t, yo - 0.75, zt), "red" if old else "concrete", 0.08)
        for y in ys:
            B.block(q, (xc - 0.2, y - 0.3, zt), (xc + 0.2, y + 0.3, zt + 0.18), "steel")
        if w.fine == 2:
            # Cast ballast slabs clamped between vertical straps. Keep the
            # ferrules on the weight, off the stretching part of each rope.
            for sg in (-1, 1):
                face = np.array([xc + sg * t, 0, zt])
                seams = face - np.arange(.38, cw - .12, .38)[:, None] * Z
                q.boxes(seams, .009 * X, (yo - .85) * Y, .012 * Z, "dark")
                ties = face + ys[:, None] * Y - .5 * cw * Z
                q.boxes(ties, .032 * X, .11 * Y, .49 * cw * Z, "steel")
                q.bolts(np.vstack([ties + Z * v * cw for v in (-.43, 0, .43)]) + .032 * sg * X, sg * X, .041, .03, "zinc")
                shoe = np.array([xc, sg * (yo - .75), zt])
                q.boxes([shoe - Z * h for h in (.24, cw - .24)], .24 * X, .086 * Y, .145 * Z, "rail")
                guide = shoe + sg * .162 * Y
                m.bars([guide - (cw + up + .2) * Z], [guide + .16 * Z], i_beam(.2, .12, .016, .012), Y, "zinc")
                for h in (.3, cw + up - .3):
                    m.boxes([guide - h * Z + sg * .50 * Y], .12 * X, .46 * Y, .065 * Z, "steel")
            ends = np.array([(xc, y + off, zt + .17) for y in ys for off in np.linspace(-.19, .19, 6)])
            q.bars(ends, ends + .19 * Z, tube(.037, 8), X, "zinc")
        w.move(name, "SLIDE", (xc, 0, zt), -Z, [(0, 0), (20, 0), (100, up)], words="Counterweight")
        zf = z - k + 1.75                                   # the ropes take the span at its bearings: a lug beside the end's sloping member
        for y in ys:
            B.block(leaf, (xf - 0.30, y - 0.34, z - k - 0.75), (xf + 0.30, y + 0.34, z - k + 0.55), "paint", 0.03)
            for e in (-0.22, 0.22):
                B.block(leaf, (xf - 0.24, y + e - 0.035, z - k + 0.5), (xf + 0.24, y + e + 0.035, zf + 0.12), "paint")
            B.block(leaf, (xf - 0.14, y - 0.30, zf - 0.16), (xf + 0.14, y + 0.30, zf + 0.06), "steel", 0.02)
        for part, xr, foot, sign in ((f"ropes {i}", xf, zf, -1.0), (f"ropes {i} back", xc, zt + 0.16, 1.0)):
            q = w.m(part)
            long = zs - foot
            e = np.linspace(-0.19, 0.19, 6 if w.fine else 1)
            P = np.array([(xr, y + v, foot) for y in ys for v in e])
            q.bars(P, P + Z * long, tube(0.03 if w.fine else 0.10, (4, 6, 8)[w.fine]), X, "strand", smooth=True)
            w.move(part, "STRETCH", (xr, 0, zs), Z, words="Ropes", by="span", per=sign / long)
        if w.fine:
            D.ship_lights(w, m, a1 - 0.6 if way > 0 else a0 + 0.6, -(o - 0.2), z - k, -1.0)
    # the machine house: on the span of an old one, a room beside the road of a new one
    if p.edits.get("house") is not False:
        if old and H > 5.5:
            zf = float(w.z(p.mid)) - k + H + 0.35
            B.block(leaf, (p.mid - 3.4, -d.cable + 0.2, zf - 0.3), (p.mid + 3.4, d.cable - 0.2, zf), "paint")
            B.house(leaf, p.mid, 0.0, zf, 2.8, min(d.cable - 0.6, 2.6), 2.7, "paint", False, look=(0.0, 1.0))
        else:
            bascule._house(w, m, lo - 0.35 - 0.5 * tw, 1.0, yo + 1.0 + 0.6, float(w.z(lo)) - k, 1)
    a, b = lo - 0.35 - tw - 0.8, hi + 0.35 + tw + 0.8
    D.approaches(w, m, a if a > 0.8 else 0.0, b if b < p.L - 0.8 else p.L, end=dd)
    D.gates(w, a - 2.5 if a > 5 else a + 0.4, b + 2.5 if b < p.L - 5 else b - 0.4)
    bascule._guides(w, m)
    del shaft


def _lattice_tower(w, m, c, way, tw, yl, base, top):
    """Four legs of steel with crosses, the back pair leaning against the span's pull."""
    p = w.p
    lean = 0.16 * (top - base)
    n = max(3, int(round((top - base) / 5.5)))
    z = np.linspace(base, top, n + 1)
    big = 0.52
    for sg in (-1.0, 1.0):
        F = np.stack([np.full(n + 1, c + way * 0.5 * tw - way * 0.26), np.full(n + 1, sg * yl), z], 1)
        K = np.stack([c - way * 0.5 * tw + way * 0.26 + np.zeros(n + 1), np.full(n + 1, sg * yl), z], 1)
        sec = i_beam(big, big, 0.05, 0.05) if w.fine else rect(big, big)
        for P in (F, K):
            m.bars(P[:-1], P[1:], sec, X, "paint")
        thin = rect(0.16, 0.20)
        m.bars(F[1:], K[1:], thin, Z, "paint")
        m.bars(0.5 * (F[1:] + F[:-1]), 0.5 * (K[1:] + K[:-1]), rect(0.10, 0.12), Z, "paint")
        B.crosses(m, F, K, rect(0.13, 0.16), "paint")
        if w.fine > 1:
            for P in (F, K):
                q = P[1:-1]
                for e in (-1, 1):
                    m.boxes(q + Y * 0.275 * e, X * 0.55, Y * 0.014, Z * 0.42, "paint")
                    v = np.array([(dx, 0.289 * e, dz) for dx in (-0.42, -0.2, 0.2, 0.42) for dz in (-0.3, 0.0, 0.3)])
                    B.rivets(m, (q[:, None] + v[None]).reshape(-1, 3), Y * e, 0.026, "paint")
    for x in (c + way * (0.5 * tw - 0.26), c - way * (0.5 * tw - 0.26)):       # across the road above the lorries
        hi = z[z > base + 6.2]
        if len(hi) > 1:
            A = np.stack([np.full(len(hi), x), np.full(len(hi), -yl), hi], 1)
            if x == c - way * (0.5 * tw - 0.26):
                m.bars(A, A * (1, -1, 1), rect(0.18, 0.24), Z, "paint")
                B.crosses(m, A, A * (1, -1, 1), rect(0.14, 0.18), "paint")
            else:
                m.bars(A[-1:], A[-1:] * (1, -1, 1), rect(0.18, 0.24), Z, "paint")
    B.ladder(m, c - way * (0.5 * tw), yl, base + 0.1, top + 1.0, (-way, 0.0), cage=True)
    del lean, p


def _unused():
    return X
