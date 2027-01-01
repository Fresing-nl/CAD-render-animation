"""Suspension bridge: two main cables over two towers, held by anchor blocks; the road hangs in them on upright hangers."""

import math

import numpy as np

from .. import bridge_deck as D
from .. import bridge_members as B
from .. import bridge_plan as BP
from ..bridge_members import X, Y, Z, rect, tube
from ..bridge_plan import Number
from .row import Kind

STEEL = 650e3                    # kN/m2 a cable's wires are pulled with
KIND = Kind("suspension", "Suspension bridge", "The road hangs in two cables that run over two towers.", 120, 2000, share=0.6, around=1.0, paint="light", order=80)
NUMBERS = [
    Number("sag", "How far the cables hang down", lambda p: p.span / 10, lambda p: p.span / 14, lambda p: p.span / 7, "span / 10 (near the Humber's and Great Belt's)"),
    Number("side", "Side spans, as a share of the great one", lambda p: min(0.30, _fits(p)), lambda p: 0.18, lambda p: 0.5, "0.3 (guess)", ""),
    Number("step", "Distance of the hangers", lambda p: float(np.clip(p.span / 80, 6.0, 20.0)), lambda p: 3.0, lambda p: 32.0, "guess"),
    Number("depth", "Depth of the deck", lambda p: (3.0 + p.span / 1100) if _box(p) else float(np.clip(p.span / 170, 2.4, 9.0)), lambda p: max(p.span / 420, 1.2), lambda p: max(p.span / 60, 3.0), "guess (Humber's box: 4.5 m)"),
    Number("least", "The shortest hanger", lambda p: 2.6, lambda p: 1.2, lambda p: 0.05 * p.span + 1.0, "guess"),
]


def _box(p):
    return p.edits.get("lattice", p.year < 1962 or p.country == "JP") is False or not p.edits.get("lattice", p.year < 1962 or p.country == "JP")


def _long(p):
    return float(np.clip(0.035 * p.span, 9.0, 55.0))


def _fits(p):
    return max((min(p.a, p.L - p.b) - _long(p)) / p.span, 0.18)


def room(p):
    return (max(float(p.edits.get("side", 0.18)), 0.18) * p.span + _long(p),) * 2


def span(p, need, wet):
    return min(max(0.62 * wet, 0.55 * p.L if wet < 60 else 0.0), 0.62 * p.L)


def depth(p):
    return p.v["depth"] + (0.75 if not _box(p) else 0.1)


def lay(p):
    q = p.v["side"] * p.span
    e = q + _long(p)
    if p.a - e < -0.01 or p.b + e > p.L + 0.01:
        return f"Its side spans and anchor blocks need {e:.0f} m on both sides."
    if p.v["side"] * p.span > 0.49 * p.span * (p.v["sag"] * 10 / p.span) ** 0 + 0.02 * p.span:
        return "Its side spans are too long for the pull of the cables."
    p.supports = [p.a - q, p.a, p.b, p.b + q]
    return BP.sides(p, max(p.a - e, 0.0), min(p.b + e, p.L))


def cables(p) -> dict:
    """The pull, the radius and the curves of the main cables: {pull kN, r, own, x, z, tops, towers}. ``x``, ``z``: from one anchor block to the other."""
    xe, a, b, xf = p.supports
    load = 10.0 * p.deck.half                              # kN a metre on each cable: deck, road and lorries
    low = float(p.road(p.mid)) + p.v["least"]
    za = low + p.v["sag"]
    r = 0.2
    for _ in range(8):
        area = 0.8 * math.pi * r * r
        own = 78.5 * area
        H = B.pull_for(p.span, p.v["sag"], load, own)
        t = H * math.sqrt(1 + (4 * p.v["sag"] / p.span) ** 2)
        r = math.sqrt(t / STEEL / 0.8 / math.pi)
    r = max(r, 0.06)
    x1, z1 = B.hanging(a, za, b, za, load, own, H, 96)
    out = [(x1, z1)]
    for f, e in ((xe, a), (b, xf)):
        end = f if f < a else e
        z_end = float(p.road(end)) + 1.4 + r
        q = B.hanging(f, z_end, e, za, load, own, H, 40) if f < a else B.hanging(f, za, e, z_end, load, own, H, 40)
        out.append(q)
    return dict(pull=H, r=r, own=own, load=load, top=za, main=out[0], left=out[1], right=out[2])


def build(w):
    p, m = w.p, w.m()
    xe, a, b, xf = p.supports
    d = p.deck
    k = D.FALL * 0.5 * d.road
    s = p.span
    C = cables(p)
    r = C["r"]
    yc = d.half + 0.40
    dp = p.v["depth"]
    box = _box(p)
    old = p.year < 1962
    x = np.concatenate([C["left"][0][:-1], C["main"][0], C["right"][0][1:]])
    z = np.concatenate([C["left"][1][:-1], C["main"][1], C["right"][1][1:]])
    keep = np.arange(len(x)) if w.fine else np.unique(np.concatenate([np.arange(0, len(x), 4), [40, 136, len(x) - 1]]))
    for sg in (-1.0, 1.0):
        B.cable(m, np.stack([x[keep], np.full(len(keep), sg * yc), z[keep]], 1), r, "cable" if not old else "paint", side=Y)
    # hangers, evenly from the middle of each span
    # Intersect the actual polyline, including the coarser one in the far view.
    zc = lambda q: np.interp(q, x[keep], z[keep])                                                # noqa: E731
    H = []
    for f, e in ((xe, a), (a, b), (b, xf)):
        n = max(2, int(round((e - f) / p.v["step"])))
        q = f + (np.arange(1, n)) * (e - f) / n
        H.append(q)
    H = np.concatenate(H)
    foot = w.z(H) - k - 0.18
    ok = zc(H) - r - foot > 1.0
    H, foot = H[ok], foot[ok]
    if w.fine == 0:
        # Keep the shortest hanger at the crown as well as a readable rhythm.
        stride = 3 if len(H) > 90 else 2
        keep_h = np.arange(len(H)) % stride == np.argmin(abs(H - p.mid)) % stride
        H, foot = H[keep_h], foot[keep_h]
    zh = zc(H)
    slope = (zc(H + 0.5) - zc(H - 0.5))
    rh = float(np.clip(0.018 + 0.0000011 * C["load"] * p.v["step"] * 8, 0.022, 0.05))
    for sg in (-1.0, 1.0):
        pair = (-0.22, 0.22) if w.fine else (0.0,)
        for e in pair:
            B.hangers(m, H + e, sg * yc, zc(H + e) - 0.6 * r, foot, rh if w.fine else 2 * rh, "paint" if old else "strand", fork=w.fine > 1)
        # The shoe overlaps the edge beam, even in silhouette. Both ropes bear
        # on it. The outer lip clears the socket rather than ending at its axis.
        c = np.stack([H, np.full(len(H), sg * (yc - .19)), foot - .05], 1)
        m.boxes(c, X * .38, Y * .39, Z * .10, "steel" if box else "paint")
        if w.fine:
            if w.fine > 1:
                back = c - sg * .21 * Y
                m.boxes(back, .44 * X, .036 * Y, .19 * Z, "steel")
                if old:
                    heads = np.vstack([back + .042 * Y * sg + .14 * Z + X * offset for offset in np.linspace(-.37, .37, 6)])
                    B.rivets(m, heads, Y * sg, .023, "paint")
                # Paired triangular webs below the cantilevered shoe.
                for side in (-1, 1):
                    root = back + side * .25 * X - .07 * Z
                    web = np.stack([root, root - .12 * Z, root + sg * .53 * Y], 1)
                    B._plates(m, np.stack((web - X * .015, web + X * .015), 1), "steel")
            B.clamps(m, H, zh, sg * yc, slope, r, "cable" if not old else "paint")
            tall = zh - foot > 26.0                        # a spacer keeps the two ropes from beating each other in the wind
            if tall.any():
                c = np.stack([H, np.full(len(H), sg * yc), 0.5 * (zh + foot)], 1)[tall]
                m.boxes(c, X * 0.26, Y * 0.05, Z * 0.09, "zinc")
            if w.fine > 1:                                 # hand ropes for who walks up the cable
                for e in (-1, 1):
                    q = np.linspace(xe + 2, xf - 2, 160)
                    q = q[np.abs(q - a) > 4]
                    P = np.stack([q, np.full(len(q), sg * yc + e * r * 0.8), zc(q) + r + 1.05], 1)
                    m.bars(P[:-1], P[1:], tube(0.012, 4), Z, "zinc")
                    c = np.stack([H, np.full(len(H), sg * yc + e * r * 0.8), zh + 0.7 * r], 1)
                    m.bars(c, c + Z * (0.3 * r + 1.05), rect(0.03, 0.03), X, "zinc")
    # the deck
    g = 0.06
    lo, hi = xe + g, xf - g
    if box:
        xx = D.xs(w, lo, hi, (60.0, 20.0, 12.0)[w.fine])
        D.slim_box(w, m, xx, dp, mat="steel")
    else:
        n = int(round((hi - lo) / max(p.v["step"] / 2, 5.0) / 2)) * 2
        nx = np.linspace(lo, hi, n + 1)
        h = dp - k - 0.5
        big = float(np.clip(0.11 * h, 0.28, 0.7))
        fine = m.fine
        m.fine = min(fine, 2 if n < 60 else 1)
        for sg in (-1.0, 1.0):
            y = sg * (d.half - 0.02 - 0.5 * big)
            L_ = np.stack([nx, np.full(n + 1, y), w.z(nx) - k - 0.55 - h], 1)
            U = L_ + Z * h
            B.lattice(m, L_, U, B.web(n, "warren"), big, "paint", riveted=True)
        A = np.stack([nx, np.full(n + 1, -d.half + big), w.z(nx) - k - 0.55 - h], 1)
        B.crosses(m, A, A * (1, -1, 1), rect(0.5 * big, 0.5 * big), "paint")
        m.bars(A, A * (1, -1, 1), rect(0.6 * big, 0.7 * big), Z, "paint")
        D.floor(w, m, nx, d.half - 0.02 - big, 1.5 + k, plate="concrete", ribs=w.fine > 0)
        m.fine = fine
    D.roadway(w, m, lo, hi, lamps=True)
    if s > 700 and p.edits.get("shields", box):
        for t in (a, b):
            D.shields(w, m, t - 30.0, t + 30.0)
    for t in (xe, xf):
        D.expansion(w, m, t, True)
    top = _towers(w, m, C, yc, dp + (0.75 if not box else 0.0), old)
    _anchors(w, m, C, yc, zc)
    D.cradle(w, m, p.mid + 0.21 * s, dp + (0.7 if not box else 0.0))
    if p.ships is not None:
        zz = float(w.z(p.mid))
        D.marks(w, m, p.mid, zz - dp, zz, y=d.half)
    e = _long(p)
    D.approaches(w, m, max(xe - e, 0.0), min(xf + e, p.L), end=1.3)
    for c in (a, b):
        for sg in (-1.0, 1.0):
            w.lamps.append((c, sg * yc, top + 1.5))


def _towers(w, m, C, yc, dp, old):
    p = w.p
    s = p.span
    d = p.deck
    r = C["r"]
    zt = C["top"]
    along = float(np.clip(s / 190.0, 1.6, 7.5))            # half sides of a leg at its foot and head
    across = float(np.clip(s / 330.0, 1.0, 4.2)) * (1.25 if old else 1.0)
    along *= 1.2 if old else 1.0
    head = 0.62
    base = zt - 3.4 * r - 0.5 - 0.14 - 0.02
    for x, sg in ((p.a, 1.0), (p.b, -1.0)):
        road = float(w.z(x))
        yl = d.half + 0.6 + 0.92 * across + 0.45           # the leg's middle beside the road
        slope = (yl - yc) / max(base - road, 1.0)
        y_at = lambda z: yc + slope * (base - z)                                                    # noqa: E731,B023
        g = w.bed(x)
        wl = p.water(x)
        up = float(np.clip(s / 130.0, 3.6, 11.0))           # its foot stands well over the waves, and grows with the bridge
        bot = (wl + up if wl is not None else w.g(x) + 1.0)
        yb = y_at(bot)
        D.plinth(w, m, x, yb + across + 0.6, 1.15 * along, high=up, c=float(np.clip(s / 220.0, 2.2, 6.0)))
        for side in (-1.0, 1.0):
            q = np.linspace(bot - 0.4, base, (4, 6, 9)[w.fine] if not old else 6)
            if old:                                        # steel in steps, each a little slimmer
                for i, (z0, z1) in enumerate(zip(q, q[1:])):
                    f = 1.0 - (1 - head) * (i / 4.0)
                    B.loft(m, [B.ring(x, side * y_at(v), v, along * f, across * f, cut=0.22 * across) for v in (z0, z1)], "paint")
                    B.loft(m, [B.ring(x, side * y_at(v), v, along * f + 0.12, across * f + 0.12, cut=0.22 * across) for v in (z1 - 0.5, z1 - 0.1)], "paint")
                    if w.fine:
                        for e in (-0.62, -0.31, 0.0, 0.31, 0.62):   # upright strips of plates
                            for o in (-1.0, 1.0):
                                P0, P1 = (np.array([x + e * along * f, side * y_at(v) + o * across * f, v]) for v in (z0, z1))
                                m.bars([P0], [P1], rect(0.24, 0.16), Y * o, "paint")
            else:
                f = 1.0 - (1 - head) * (q - q[0]) / (q[-1] - q[0])
                B.loft(m, [B.ring(x, side * y_at(v), v, along * e, across * (0.5 + 0.5 * e), cut=0.35 * across) for v, e in zip(q, f)], "cast")
            i = 0 if sg > 0 else -1
            c = C["left"] if sg > 0 else C["right"]
            sl = [(c[1][-1] - c[1][-3]) / (c[0][-1] - c[0][-3]), (C["main"][1][2] - C["main"][1][0]) / (C["main"][0][2] - C["main"][0][0])] if sg > 0 else \
                [(C["main"][1][-1] - C["main"][1][-3]) / (C["main"][0][-1] - C["main"][0][-3]), (c[1][2] - c[1][0]) / (c[0][2] - c[0][0])]
            B.saddle(m, x, side * yc, zt, sl, r, "steel" if not old else "paint")
            del i
            f = along * head * 0.94                          # the house over the saddle
            for o in (-1.0, 1.0) if w.fine else ():
                B.block(m, (x - f, side * yc + o * (r + 0.55), base), (x + f, side * yc + o * (r + 1.05), zt + 1.5 * r + 0.5), "cast" if not old else "paint", 0.05)
            B.loft(m, [B.ring(x, side * yc, zt + 1.5 * r + v, f * e + 0.15 * e, (r + 1.15) * e, cut=0.2) for v, e in ((0.45, 1.0), (0.75, 1.0), (1.05, 0.72))], "cast" if not old else "paint")
            # a house over the saddle, a rail, the red lamp for aeroplanes
            if w.fine:
                P = B.ring(x, side * yc, base - 0.02, along * head + 0.55, across * 0.8 + 0.55)
                B.loft(m, [P - Z * 0.25, P], "concrete" if not old else "paint")
                n = 4
                R = np.concatenate([np.linspace(P[j], P[(j + 1) % 4], n, endpoint=False) for j in range(4)])
                R[:, :2] = x * np.array([1, 0]) + np.array([0, side * yc]) + (R[:, :2] - (x, side * yc)) * 0.95
                m.bars(R, R + Z * 1.05, rect(0.045, 0.045), X, "zinc")
                m.bars(R + Z * 1.05, np.roll(R, -1, 0) + Z * 1.05, rect(0.04, 0.04), Z, "zinc")
                m.bars([(x, side * yc, zt + 1.5 * r + 0.9)], [(x, side * yc, zt + r + 2.3)], tube(0.05, 8), X, "zinc")
                B.loft(m, [B.ring(x, side * yc, zt + r + 2.3 + h, q_, q_, 10) for h, q_ in ((0, 0.18), (0.45, 0.18), (0.6, 0.06))], "redlamp")
        # beams from leg to leg: under the road and over it
        high = base - road
        if old:
            lev = [base - 1.6, *(road + high * f for f in ((0.72, 0.44) if high > 34 else (0.55,)))]
            deepb = float(np.clip(high / 14.0, 1.6, 7.0))
        else:
            lev = [base - 2.2 - 0.02 * high, *((road + 0.46 * high,) if high > 40 else ())]
            deepb = float(np.clip(high / 17.0, 1.8, 7.0))
        lev = [v for v in lev if v - deepb > road + 6.0]
        under = road - dp - 0.55
        mat = "paint" if old else "cast"
        for v in lev:
            f = along * (0.62 if not old else 0.6)
            y = y_at(v) - 0.3 * across
            B.block(m, (x - f, -y, v - deepb), (x + f, y, v), mat, 0.12)
            if old and w.fine:                             # its stepped corners
                for side in (-1.0, 1.0):
                    for i in range(3):
                        e = across * 0.7 + deepb * 0.28 * (3 - i)
                        B.block(m, (x - f * 0.96, side * (y - e), v - deepb - 0.35 * deepb * (i + 1) / 1.0 * 0.5), (x + f * 0.96, side * y, v - deepb + 0.02), mat)
        y = y_at(under) - 0.3 * across
        B.block(m, (x - 0.62 * along, -y, under - deepb), (x + 0.62 * along, y, under), mat, 0.12)
        B.bearings(m, x, (-0.45 * d.half, 0.45 * d.half), under, under + 0.55)
        if old and under - deepb - bot > 8.0:              # crosses under the road
            rows = max(1, int(round((under - deepb - bot) / (1.6 * y))))
            zz = np.linspace(bot + 0.5, under - deepb, rows + 1)
            for z0, z1 in zip(zz, zz[1:]):
                for o in (-1.0, 1.0):
                    m.bars([(x, -o * y_at(z0), z0)], [(x, o * y_at(z1), z1)], rect(1.1 * across, 0.75 * across), X, mat)
        if wl is not None and p.ships is not None and w.fine:
            D.scale_board(w, m, x + sg * (1.15 * along + 0.15 + float(np.clip(s / 220.0, 2.2, 6.0))), 0.0, sg, wl, 3.2, sg)
        B.ladder(m, x - sg * along * 0.98, yb, bot + 0.2, bot + 8.0, (-sg, 0.0), cage=True)
        del g
    return zt


def _anchors(w, m, C, yc, zc):
    """The blocks that hold the cables, the road goes over them."""
    p = w.p
    d = p.deck
    r = C["r"]
    k = D.FALL * 0.5 * d.road
    long = _long(p)
    for x, way in ((p.supports[0], -1.0), (p.supports[-1], 1.0)):
        z = float(w.z(x))
        xs_ = x + way * np.array([0.0, long])
        zt = w.z(xs_) - k - 0.35
        g = min(w.bed(x), w.bed(x + way * long)) - 2.0
        y = yc + 1.9 * r + 1.7
        e = 0.04 * long
        prof = np.array([(-e, g), (-e, zt[0] - 0.55 * (zt[0] - g)), (0.12, zt[0]), (long - 0.12, zt[1]), (long + 0.10 * long, g)])
        B.loft(m, [np.stack([x + way * prof[:, 0], np.full(5, v), prof[:, 1]], 1) for v in (-y, y)], "concrete")
        D.roadway(w, m, min(xs_) + 0.06, max(xs_) - 0.06, lamps=True)
        c0 = float(zc(x))
        sl = float((zc(x - way * 3.0) - zc(x - way * 0.5)) / 2.5)
        for sg in (-1.0, 1.0):                             # the house in which the cable spreads into its strands
            y0, y1 = sg * (d.half + 0.05), sg * y
            h = c0 + 2.2 * r + 1.6
            q = np.array([(-0.3, zt[0] - 0.4), (-0.3 - 0.8, c0 - 1.5 * r - 0.6), (0.5, h), (0.35 * long, h + 0.2), (0.62 * long, float(zt[1]) + 0.6), (0.62 * long, float(zt[1]) - 0.4)])
            q[1, 1] = max(q[1, 1], zt[0] - 0.2)
            B.loft(m, [np.stack([x + way * q[:, 0], np.full(6, v), q[:, 1]], 1) for v in (y0, y1)], "concrete")
            c = np.array([x - way * 0.25, sg * yc, float(zc(x - way * 0.25))])
            t = B.unit(np.array([-way, 0.0, sl]))
            n = (6, 12, 22)[w.fine]
            m.bars([c - t * 1.2], [c + t * 1.0], tube(1.45 * r + 0.08, n), Z, "steel", smooth=True)
            m.bars([c + t * 1.0], [c + t * 1.18], tube(1.8 * r + 0.12, n), Z, "steel", smooth=True)
            if w.fine:
                B.block(m, (x + way * 0.30 * long, sg * y, float(zt[1])), (x + way * (0.30 * long + 1.0), sg * (y + 0.05), float(zt[1]) + 2.0), "dark")
        w.stands.append(dict(x=float(x + way * 0.52 * long), half=y, thick=1.1 * long + 2 * e, top=float(zt[0]), foot=g + 2.0))
