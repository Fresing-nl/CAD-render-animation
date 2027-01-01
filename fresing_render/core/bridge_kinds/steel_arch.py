"""Steel arch: over the road with the road hung in it, or under the road that stands on it."""

import math

import numpy as np

from .. import bridge_close as close
from .. import bridge_deck as D
from .. import bridge_members as B
from .. import bridge_plan as BP
from ..bridge_members import X, Y, Z, i_beam, rect, tube
from ..bridge_plan import Number
from .row import Kind

KIND = Kind("steel_arch", "Steel arch", "An arch of steel over the road, or under it where a valley is deep.", 40, 550, share=0.62, around=1.0, paint="blue", order=30)


def _room(p):
    """m from the road down to where an arch under it could stand."""
    g = max(float(p.low([p.a])[0]), float(p.low([p.b])[0]))
    wl = [o.level for o in p.over if o.kind == "water" and o.b > p.a and o.a < p.b]
    return float(min(p.road(p.a), p.road(p.b))) - max([g, *[v + 0.8 for v in wl]])


def _under(p):
    if "over" in p.edits:
        return not p.edits["over"]
    need = [o.level + (o.high or (BP.clear_of(o)[0] if o.kind == "water" else BP.FREE.get(o.kind, 4.7))) for o in p.over]
    low = min(p.road(p.a), p.road(p.b))
    return _room(p) > 0.13 * p.span + 3.0 and all(low - v > 0.15 * p.span + 3 for v in need)


NUMBERS = [
    Number("rise", "Height of the arch", lambda p: min(p.span / 5.6, _room(p) - 2.6) if _under(p) else p.span / 5.6, lambda p: p.span / 10, lambda p: min(p.span / 3.2, _room(p) - 2.0) if _under(p) else
           p.span / 3.0, "span / 5.6 (guess, near Sydney's)"),
    Number("step", "Distance of the hangers", lambda p: float(np.clip(p.span / 14, 5.0, 14.0)), lambda p: 3.0, lambda p: max(p.span / 6, 4.0), "guess"),
    Number("rib", "Depth of the arch's rib", lambda p: p.span / 75 + 0.4 if not _lattice(p) else p.span / 32, lambda p: p.span / 140 + 0.2, lambda p: p.span / 20, "guess"),
]


def _lattice(p):
    return bool(p.edits.get("lattice", p.span > 280 or p.year < 1940))


def deck(p):
    p.deck.plane = 1.5                                      # the ribs stand between road and footway


def depth(p):
    if _under(p):
        r = p.v["rise"]
        f, t = p.way()
        u = min(max(t - p.mid, p.mid - f, 0.0) / (0.5 * p.span), 1.0)
        return _deckdepth(p) + 0.6 + p.v["rib"] * (1.05 if _lattice(p) else 0.55) * 1.2 + r * u * u + 0.2
    return max(_deckdepth(p), D.FALL * 0.5 * p.deck.road + _tie(p) - 0.35) + 0.1


def _tie(p):
    return min(_deckdepth(p) + 0.25, 2.2)


def _deckdepth(p):
    return float(np.clip(p.deck.half / 7.0, 0.9, 2.6)) + 0.2


def lay(p):
    if _under(p) and p.v["rise"] > _room(p) - 1.9:
        return f"An arch {p.v['rise']:.1f} m high does not fit under the road: there are {_room(p):.1f} m."
    p.supports = [p.a, p.b]
    return BP.sides(p, p.a, p.b)


def _ribs(w, m, line, ys, wide, big):
    """The two arches: ``line(x)`` heights of their middle. Boxes, or a lattice of two chords for a wide or old one."""
    p = w.p
    s = p.span
    riveted = p.year < 1955
    if not _lattice(p):
        n = (10, 28, 48)[w.fine]
        x = p.mid - 0.5 * s * np.cos(np.linspace(0, math.pi, n + 1)) * 1.0
        x = 0.5 * x + 0.5 * np.linspace(p.a, p.b, n + 1)
        for y in ys:
            B.rib(m, np.stack([x, np.full(n + 1, y), line(x)], 1), wide, big, "paint", diaphragms=max(p.v["step"], 6.0) if w.fine else 0.0)
        # Aim inside the actual drawn rib, including the coarse far chords.
        return x, line(x)
    n = max(8, int(round(s / float(np.clip(1.15 * big, 6.0, 18.0)) / 2)) * 2)
    x = np.linspace(p.a, p.b, n + 1)
    u = np.abs(2 * (x - p.mid) / s)
    slope = np.gradient(line(x), x)
    c = np.sqrt(1 + slope * slope)
    h = big * (0.85 + 0.55 * u ** 2)                       # a little deeper towards its feet
    for y in ys:
        mid = np.stack([x, np.full(n + 1, y), line(x)], 1)
        nn = np.stack([-slope / c, np.zeros(n + 1), 1 / c], 1)
        nn[[0, -1]] = 0.0
        nn[0, 2] = nn[-1, 2] = 1.0
        lower = mid - nn * .5 * h[:, None]
        B.lattice(m, lower, mid + nn * .5 * h[:, None], B.web(n, "pratt"), wide, "paint", riveted=riveted)
    return lower[:, 0], lower[:, 2]


def build(w):
    p, m = w.p, w.m()
    s, r = p.span, p.v["rise"]
    under = _under(p)
    d = p.deck
    k = D.FALL * 0.5 * d.road
    lat = _lattice(p)
    big, wide = p.v["rib"], float(np.clip(s / 150.0, 0.55, 1.15))
    yc = d.cable
    dd = _deckdepth(p)
    n = max(4, int(round(s / p.v["step"] / 2)) * 2)
    x = np.linspace(p.a, p.b, n + 1)
    a, b = p.a, p.b
    if under:
        yc = min(0.62 * d.half, d.half - 0.8)
        crown = float(w.z(p.mid)) - dd - 0.6 - 0.5 * big * (1.0 if not lat else 1.0)
        line = lambda q: crown - r * (2 * (np.asarray(q, float) - p.mid) / s) ** 2                  # noqa: E731
        chord_x, chord_z = _ribs(w, m, line, (-yc, yc), wide, big)
        D.floor(w, m, x, yc + 0.3, dd, plate="concrete", ribs=w.fine > 0)
        for sg in (-1.0, 1.0):                             # a beam along the columns' heads
            D.strip(w, m, a, b, D.slab(sg * yc - 0.25, sg * yc + 0.25, -dd - 0.12, -k - 0.30), "paint")
        top = w.z(x) - dd - 0.05
        z = line(x)
        off = 0.5 * big * np.sqrt(1 + (4 * r / s * 2 * (x - p.mid) / s) ** 2) * (0.96 if not lat else 0.98)
        ok = top - z - off > 0.15
        for sg in (-1.0, 1.0):
            P = np.stack([x[ok], np.full(ok.sum(), sg * yc), z[ok] + off[ok] - 0.1], 1)
            Q = P.copy()
            Q[:, 2] = top[ok]
            sec = i_beam(0.62 * wide, 0.8 * wide, 0.05, 0.05) if w.fine else rect(0.6 * wide, 0.8 * wide)
            m.bars(P, Q, sec, X, "paint")
        tall = ok & (top - z - off > 7.0)                  # tall ones hold each other
        if tall.any():
            zm = 0.5 * (top + z + off)[tall]
            m.bars(np.stack([x[tall], np.full(tall.sum(), -yc), zm], 1), np.stack([x[tall], np.full(tall.sum(), yc), zm], 1), rect(0.3 * wide, 0.4 * wide), Z, "paint")
        _braces(w, m, x, line, yc, big, wide, np.ones(n + 1, bool), lat)
        for c, way in ((a, -1.0), (b, 1.0)):
            _shoe(w, m, c, way, yc, float(line(c)), 4 * r / s, big, wide)
    else:
        foot = 0.5 * float(w.z(a) + w.z(b)) - k + 0.1
        base = lambda q: np.interp(q, (a, b), (float(w.z(a)) - k, float(w.z(b)) - k))                  # noqa: E731
        line = lambda q: base(np.asarray(q, float)) + r * (1 - (2 * (np.asarray(q, float) - p.mid) / s) ** 2)     # noqa: E731
        chord_x, chord_z = _ribs(w, m, line, (-yc, yc), wide, big)
        D.floor(w, m, x, yc, dd, plate="steel")
        t = _tie(p)
        for sg in (-1.0, 1.0):                             # the tie between the arch's feet = the edge beam
            D.strip(w, m, a - 0.9, b + 0.9, D.slab(sg * yc - 0.5 * wide, sg * yc + 0.5 * wide, -k - t + 0.35, -k + 0.35), "paint")
            i = np.arange(1, n)
            zt = np.interp(x[i], chord_x, chord_z) - (0 if lat else .48 * big)
            zb = w.z(x[i]) - k + .35
            ok = zt - zb > 0.8
            q = x[i][ok]
            if p.year < 1955:
                P = np.stack([q, np.full(len(q), sg * yc), zb[ok]], 1)
                m.bars(P, P + Z * (zt - zb)[ok][:, None], i_beam(0.30, 0.34, 0.03, 0.02) if w.fine else rect(0.25, 0.25), X, "paint")
            else:
                B.hangers(m, q, sg * yc, zt[ok] + 0.05, zb[ok], 0.045 + 0.00012 * s, "strand")
            if w.fine > 1 and len(q):
                h = min(.32, .40 * t)
                for side in (-1, 1):
                    C = np.stack([q, np.full(len(q), sg * yc + side * .5 * wide), zb[ok] - .5 * t], 1)
                    close.splice(m, C, side * Y, p.year < 1955, h)
                baseplate = np.stack([q, np.full(len(q), sg * yc), zb[ok]], 1)
                m.boxes(baseplate, .31 * X, .23 * Y, .024 * Z, "paint", .009)
                m.bolts(np.vstack([baseplate + i * .24 * X + j * .17 * Y for i in (-1, 1) for j in (-1, 1)]) + .024 * Z, Z, .027, .035)
                P = np.stack([q, np.full(len(q), sg * yc), zt[ok] - 0.18], 1)
                m.boxes(P, X * 0.28, Y * 0.022, Z * 0.26, "paint")
            for c in (a, b):                               # the foot: rib and tie grown together
                way = 1.0 if c < p.mid else -1.0
                z0, zt_ = float(w.z(c)) - k - t + 0.30, float(w.z(c)) - k + 0.35
                f = 4 * r / s                                # the rib's slope there
                e = np.array([(-0.95, z0), (1.5 * big + 1.4, z0), (1.5 * big + 1.4, zt_), (1.05 * big + 0.55, zt_ + 0.30), (0.45 * big + 0.5, zt_ + 0.45 * big * f), (-0.24 * big, zt_ + 0.40 * big), (-0.95, zt_ + 0.10)])
                B.loft(m, [np.stack([c + way * e[:, 0], np.full(len(e), sg * yc + v * (0.5 * wide + 0.05)), e[:, 1]], 1) for v in (-1.0, 1.0)], "paint")
                if w.fine:                                  # its sole, and the plates that stiffen its sides over the bearing
                    B.block(m, (c - 1.15, sg * yc - 0.5 * wide - 0.32, z0 - 0.06), (c + 1.15, sg * yc + 0.5 * wide + 0.32, z0 + 0.05), "paint")
                    for u in (-0.55, 0.0, 0.55):
                        for v in (-1.0, 1.0):
                            B.block(m, (c + u - 0.02, sg * yc + v * (0.5 * wide + 0.04), z0), (c + u + 0.02, sg * yc + v * (0.5 * wide + 0.26), zt_ + 0.12), "paint")
                    B.block(m, (c - 0.75, sg * yc - 0.5 * wide - 0.28, zt_ + 0.10), (c + 0.75, sg * yc + 0.5 * wide + 0.28, zt_ + 0.14), "paint")
        clear = line(x) - 0.55 * big - w.z(x) > 5.6        # bars from rib to rib only over the lorries
        _braces(w, m, x, line, yc, big, wide, clear, lat)
        del foot
        for c in (a, b):
            sole = float(w.z(c)) - k - t + 0.30
            D.footing(w, m, c, 0.0, (-yc, yc), thick=float(np.clip(s / 40, 1.6, 5.0)), half=max(0.62 * d.half, yc + 0.7), sole=sole)
        for c, sg in ((a, 1.0), (b, -1.0)):
            wl = p.water(c + sg)
            if wl is not None and p.ships is not None:
                D.scale_board(w, m, c + sg * (0.5 * float(np.clip(s / 40, 1.6, 5.0)) + 0.2), 0.4 * d.half, sg, wl, 7.0, sg)
    D.roadway(w, m, a + 0.03, b - 0.03, lamps=under)
    D.expansion(w, m, a, s > 90)
    D.expansion(w, m, b, s > 90)
    if not under:
        for sg in (-1.0, 1.0):                             # lamps on the ribs' inner side
            for q in x[2:-2:3]:
                z = float(w.z(q)) + 6.5
                if line(q) - z > 0.5 and p.edits.get("lamps") is not False:
                    B.block(m, (q - 0.14, sg * (yc - 0.5 * wide) - sg * 1.5, z), (q + 0.14, sg * (yc - 0.5 * wide) - sg * 0.9, z + 0.1), "zinc", 0.02)
                    B.block(m, (q - 0.11, sg * (yc - 0.5 * wide) - sg * 1.46, z - 0.012), (q + 0.11, sg * (yc - 0.5 * wide) - sg * 0.94, z), "lamp")
                    m.bars([(q, sg * yc, z + 0.05)], [(q, sg * (yc - 0.5 * wide) - sg * 0.95, z + 0.05)], tube(0.03, 6), Z, "zinc")
                    w.lamps.append((q, sg * (yc - 0.5 * wide - 1.2), z - 0.1))
    D.approaches(w, m, a, b, end=dd + 0.2, step=None)
    if p.ships is not None:
        z = float(w.z(p.mid))
        D.marks(w, m, p.mid, z - dd, z, y=d.half)
    if under:
        for c in (a, b):                                   # the pier that carries both decks stands on the arch's block
            zz = float(w.z(c)) - dd
            D.footing(w, m, c, dd, (-yc, yc), thick=1.4, shape="twin", ground=min(float(line(c)) + 0.5, zz - 3.0))


def _braces(w, m, x, line, yc, big, wide, clear, lat):
    p = w.p
    if clear.sum() < 2:
        return
    q = x[clear]
    A, C = np.stack([q, np.full(len(q), -yc), line(q)], 1), np.stack([q, np.full(len(q), yc), line(q)], 1)
    sec = rect(0.42 * wide, 0.55 * wide) if w.fine < 2 or not lat else i_beam(0.45 * wide, 0.5 * wide, 0.03, 0.03)
    old = p.year < 1965
    up = Z
    if lat:
        for e in (0.5, -0.5):
            aa, cc = A + Z * e * big, C + Z * e * big
            m.bars(aa, cc, sec, up, "paint")
            if e > 0 or w.fine > 1:
                B.crosses(m, aa, cc, rect(0.3 * wide, 0.3 * wide), "paint")
        return
    if old or p.span > 150:
        m.bars(A[::2], C[::2], sec, up, "paint")
        B.crosses(m, A[::2], C[::2], rect(0.3 * wide, 0.36 * wide), "paint")
    else:                                                  # today: a few plain tubes
        i = np.unique(np.linspace(0, len(q) - 1, max(2, len(q) // 3)).round().astype(int))
        m.bars(A[i], C[i], tube(0.32 * wide + 0.08, (6, 10, 18)[w.fine]), up, "paint", smooth=True)
        if w.fine:                                         # a collar where each meets its rib
            for P, sg in ((A[i], 1.0), (C[i], -1.0)):
                m.bars(P + Y * sg * (0.5 * wide - 0.05), P + Y * sg * (0.5 * wide + 0.10), tube(0.32 * wide + 0.20, (6, 10, 18)[w.fine]), up, "paint", smooth=True)


def _shoe(w, m, x, way, yc, z, slope, big, wide):
    """The block an arch leans against in the bank or in the water."""
    p = w.p
    g = w.bed(x)
    t = max(1.6 * big, 3.0)
    d = p.deck.half
    lo = min(g, z - 1.2 * big) - 1.5
    y = max(yc + wide + 0.8, 0.62 * d)
    top = z + 0.75 * big + 0.3
    f = 0.62 * big * slope                                  # its face looks at the arch squarely
    prof = np.array([(-0.35 * big, lo), (t + 1.5, lo), (t + 1.5, top), (0.4 * big + f, top), (-0.1 * big - f * 0.2, z - 0.75 * big)])
    B.loft(m, [np.stack([x + way * prof[:, 0], np.full(5, e), prof[:, 1]], 1) for e in (-y, y)], "concrete")
    if w.fine:
        for sg in (-1.0, 1.0):
            m.boxes([(x + way * 0.02 * big, sg * yc, z)], X * (0.18 * big + 0.1), Y * 0.8 * wide, Z * 0.72 * big, "steel")
    w.stands.append(dict(x=float(x + way * 0.4 * t), half=y, thick=t + 1.5, top=top, foot=lo + 1.5))
