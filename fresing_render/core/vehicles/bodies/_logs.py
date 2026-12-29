"""Round timber in a pile, sawn beams and packs of boards (task 0893c; no Blender, knows no truck).

``pile(…)`` lays the logs, seen from the end: every log lies on two others, on the floor or against a stake, none in another, all between the
stakes; the same numbers give the same pile. ``draw(…)`` makes the shapes of a pile that lies along x. Metres; z = 0 is what the pile lies on.
A trailer or a store beside a road takes its pile from here (0884f, 0891e)::

    logs = pile(1.13, 1.8, .20, .35, "spruce", seed=1)                    # half as wide as between the stakes, high, thinnest, thickest
    parts = draw(logs, -5.4, -.4, "near", state="fresh", crook=.3)        # from x to x -> [kit.Part]
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache

import numpy as np

from .. import kit

WOODS = {  # id: (named, bark, look of the wood, how much of the end is heart, how rough its bark is, the bark of its top end)
    "spruce": ("Spruce", "bark_spruce", "spruce", 0.0, .025, ""), "pine": ("Pine", "bark_pine", "pine", .55, .035, "bark_pine_top"),
    "birch": ("Birch", "bark_birch", "birch", 0.0, .018, ""), "beech": ("Beech", "bark_beech", "beech", .38, .015, ""),
    "oak": ("Oak", "bark_oak", "oak", .74, .045, ""), "poles": ("Peeled poles", "peeled", "spruce", 0.0, .008, "")}
MIXED = ("spruce", "pine", "birch", "beech", "oak")
ENDS = {"fresh": lambda w: (f"sap_{w}", f"ring_{w}", f"heart_{w}"), "dry": lambda w: ("sap_dry", "ring_dry", "heart_dry")}
MOST = 700                                # logs in one pile


@dataclass(frozen=True)
class Log:
    y: float
    z: float
    room: float                             # radius of the round space it lies in: it touches the next ones there
    r: float                                # its own radius at the thick end, bark and all
    wood: str
    seed: int
    seen: bool = True                       # not only its ends


def _bend(crook: float) -> float:
    """How much wider than itself the space of a crooked log is."""
    return 1.0 + .015 + .22 * crook


# --------------------------------------------------------------------------------------------- laying them
@lru_cache(64)
def pile(half: float, high: float, thin: float, thick: float, wood: str = "spruce", seed: int = 1, crook: float = .3, crown: float = .10) -> tuple:
    """The logs between two stakes ``2 half`` apart, laid one by one in the lowest place there is, up to ``high`` in the middle and ``crown`` of it less at the
    stakes. ``thin`` … ``thick`` = across the thick end."""
    thin, thick = sorted((thin, thick))
    g = np.random.default_rng([19, int(seed), round(1000 * thin), round(1000 * thick)])
    k = _bend(crook)
    most = min(half, high / 2) / k
    lo, hi = min(thin / 2, most), min(thick / 2, most)
    P = np.empty((0, 3))                                                       # y, z, radius of each round space
    out, missed = [], 0
    last = 0.0
    while missed < 14 and len(out) < MOST:
        r = lo + (hi - lo) * float(g.beta(1.7, 1.9)) * (1 - missed / 14)
        R = r * k
        near = P[P[:, 1] + P[:, 2] >= last - 3.2 * hi * k]
        at = _lowest(near, P, R, half, high, crown)
        if at is None:
            missed += 1
            continue
        missed = max(0, missed - 1)
        P = np.vstack([P, [*at, R]])
        last = float(at[1])
        out.append((float(at[0]), last, R, r, MIXED[int(g.integers(5))] if wood == "mixed" else wood, int(g.integers(1 << 30))))
    seen = _seen(P)
    return tuple(Log(*q, bool(s)) for q, s in zip(out, seen))


def _lowest(P, every, R, half, high, crown):
    """The lowest place for a round thing of radius ``R`` on what lies there: on the floor, on two others, or on one and against a stake (``P`` = those near the top, ``every`` = all)."""
    side = half - R
    C = [np.array([[-side, R], [side, R]])]
    if len(P):
        y, z, r = P.T
        d = r + R
        q = d * d - (R - z) ** 2                                                # on the floor beside one
        ok = q > 0
        w = np.sqrt(q[ok])
        C += [np.stack([y[ok] + s * w, np.full(ok.sum(), R)], 1) for s in (1, -1)]
        for s in (-1, 1):                                                       # against a stake, on one that lies further in
            q = d * d - (s * side - y) ** 2
            ok = (q > 0) & (y * s <= side + 1e-9)
            C.append(np.stack([np.full(ok.sum(), s * side), z[ok] + np.sqrt(q[ok])], 1))
        i, j = np.triu_indices(len(P), 1)                                       # in the hollow between two
        dy, dz = y[j] - y[i], z[j] - z[i]
        e = np.hypot(dy, dz)
        ok = (e < d[i] + d[j]) & (e > 1e-9)
        i, j, dy, dz, e = i[ok], j[ok], dy[ok], dz[ok], e[ok]
        a = (d[i] ** 2 - d[j] ** 2 + e * e) / (2 * e)
        h2 = d[i] ** 2 - a * a
        ok = h2 >= 0
        i, j, dy, dz, e, a, h = i[ok], j[ok], dy[ok], dz[ok], e[ok], a[ok], np.sqrt(h2[ok])
        s = np.where(dy >= 0, 1.0, -1.0)
        Y, Z = y[i] + a * dy / e - s * h * dz / e, z[i] + a * dz / e + s * h * dy / e
        ok = (Y >= np.minimum(y[i], y[j]) - 1e-9) & (Y <= np.maximum(y[i], y[j]) + 1e-9)       # it would roll off otherwise
        C.append(np.stack([Y[ok], Z[ok]], 1))
    C = np.concatenate(C)
    C = C[(np.abs(C[:, 0]) <= side + 1e-9) & (C[:, 1] >= R - 1e-9) & (C[:, 1] + R <= high * (1 - crown * (C[:, 0] / half) ** 2) + 1e-9)]
    C = C[np.argsort(C[:, 1], kind="stable")]
    for a in range(0, len(C), 64):                                              # the lowest ones first
        c = C[a:a + 64]
        free = np.ones(len(c), bool) if not len(every) else (np.hypot(c[:, :1] - every[:, 0], c[:, 1:] - every[:, 1]) >= every[:, 2] + R - 1e-7).all(1)
        if free.any():
            return c[int(free.argmax())]
    return None


def _seen(P) -> np.ndarray:
    """Which logs show more than their ends: from the sides and from above."""
    out = np.zeros(len(P), bool)
    if not len(P):
        return out
    for a in np.radians(np.arange(-10, 191, 10)):
        u = np.array([math.cos(a), math.sin(a)])
        D = P[None, :, :2] - P[:, None, :2]
        along, off = D @ u, np.abs(D @ np.array([-u[1], u[0]]))
        out |= ~((along > 1e-6) & (off < P[None, :, 2] * .92)).any(1)
    return out


def top_of(logs) -> float:
    return max((q.z + q.room for q in logs), default=0.0)


def outline(logs, half, n=9) -> list:
    """The pile's upper edge from the left stake to the right one: [(y, z)]."""
    out = []
    for y in np.linspace(half, -half, n):
        z = [q.z + math.sqrt(q.room ** 2 - (y - q.y) ** 2) for q in logs if abs(y - q.y) < q.room]
        out.append((float(y), max(z, default=.02)))
    return out


# --------------------------------------------------------------------------------------------- drawing them
class _Heap:
    """Triangles by look; one part per look at the end."""
    def __init__(self):
        self.got = {}

    def add(self, look, V, T):
        self.got.setdefault(look, []).append((np.asarray(V, float), np.asarray(T, int)))

    def parts(self, name, node="body", angle=50.0) -> list:
        out = []
        for look, some in self.got.items():
            n = np.cumsum([0] + [len(v) for v, _ in some[:-1]])
            V, T = np.concatenate([v for v, _ in some]), np.concatenate([t + k for (_, t), k in zip(some, n)])
            used, T = np.unique(T, return_inverse=True)
            out.append(kit.part(name if not look.startswith("snow") else "SNOW", look, V[used], T.reshape(-1, 3), angle, node))
        return out


def _ring(n):
    a = 2 * math.pi * np.arange(n) / n
    return np.cos(a), np.sin(a)


def _strip(a0, b0, n):
    """Faces between two rings of ``n`` points that begin at ``a0`` and ``b0`` (along +x), looking outwards."""
    i = np.arange(n)
    j = (i + 1) % n
    return np.concatenate([np.stack([a0 + i, a0 + j, b0 + j], 1), np.stack([a0 + i, b0 + j, b0 + i], 1)])


def _log(b: _Heap, q: Log, x0, x1, n, k, rings, state, crook, close, snow):
    """One log: bark with a flare at its foot, bent a little, thinner to its top; cut ends with bark, rings and heart."""
    g = np.random.default_rng([23, q.seed])
    _name, bark, wood, heart, rough, top = WOODS[q.wood]
    slack = q.room - q.r * 1.005
    butt = -1 if g.random() < .7 else 1                                          # its thick end is at the rear
    a, e = x0 + .10 * g.random(), x1 - .10 * g.random()
    t = np.linspace(0, 1, k)
    s = t if butt > 0 else 1 - t                                                # 0 at the top end, 1 at the foot
    small = max(.62, 1 - .0065 * (x1 - x0) / q.r * (.7 + .6 * g.random()))        # 1.3 cm a metre thinner
    R = q.r * (small + (1 - small) * s) * .985
    free = q.room - R * (1 + rough)
    turn = g.random() * 2 * math.pi
    way = -math.pi / 2 + (.5 + 1.5 * crook) * np.sin(2 * math.pi * (.40 + .35 * g.random()) * t + turn)      # it lies down where it is thin, and wanders
    much = np.clip(free, 0, None) * (1 if crook > .05 else .9)
    cy, cz = q.y + much * np.cos(way), q.z + much * np.sin(way)
    c, u = _ring(n)
    f = [g.random(n) - .5 for _ in range(2)]
    phase = g.random(3) * 2 * math.pi
    A = 2 * math.pi * np.arange(n) / n
    lump = .5 * np.cos(A * 2 + phase[0]) + .3 * np.cos(A * 3 + phase[1]) + .4 * f[0]
    V = np.empty((k, n, 3))
    for i in range(k):
        rr = R[i] * (1 + rough * np.clip(lump + (.35 * f[1] * math.cos(5 * t[i] + phase[2])), -1, 1))
        V[i, :, 0], V[i, :, 1], V[i, :, 2] = a + (e - a) * t[i], cy[i] + rr * c, cz[i] + rr * u
    lean = (g.random(4) - .5) * .06                                              # no saw cuts quite square
    V[0, :, 0] += lean[0] * (V[0, :, 1] - cy[0]) + lean[1] * (V[0, :, 2] - cz[0])
    V[-1, :, 0] += lean[2] * (V[-1, :, 1] - cy[-1]) + lean[3] * (V[-1, :, 2] - cz[-1])
    sap, ring, core = ENDS["dry" if state == "dry" else "fresh"](wood)
    if q.seen:
        F = np.concatenate([_strip(i * n, (i + 1) * n, n).reshape(2, n, 3).transpose(1, 0, 2) for i in range(k - 1)]).reshape(k - 1, n, 2, 3)
        look = np.zeros((k - 1, n), int)
        if top and state != "dry":                                                                 # a pine is red above
            look[(s[:-1] + s[1:]) / 2 < .30 + .3 * g.random()] = 2
        if q.wood != "poles":                                                   # bark torn off by the grab
            for _ in range(int(g.integers(0, 3)) + (2 if state == "dry" else 0)):
                i, j = int(g.integers(k - 1)), int(g.integers(n))
                look[i, [j, (j + 1) % n] if n > 9 else [j]] = 1
        for w, m in ((0, bark if state != "dry" or q.wood in ("birch", "poles") else "bark_dry"), (1, "peeled" if state != "dry" else "sap_dry"), (2, top or bark)):
            if (look == w).any():
                b.add(m, V.reshape(-1, 3), F[look == w].reshape(-1, 3))
    elif close:                                                                  # one sees a hand's breadth into the gaps
        for i, m in ((0, .22), (k - 1, -.22)):
            W = V[i].copy()
            W[:, 0] += m
            b.add(bark, np.concatenate([V[i], W] if m > 0 else [W, V[i]]), _strip(0, n, n))
    for i, way_, many in ((0, -1, rings), (k - 1, 1, rings if not close else 1)):       # (the front ends stand at the wall behind the cab)
        _end(b, V[i], np.array([V[i][:, 0].mean(), cy[i], cz[i]]), way_, many, heart, (bark if state != "dry" else "bark_dry", sap, ring, core), g, R[i], state, close, q.wood == "poles")
    if q.seen and close:
        _knots(b, V, (cy, cz), n, k, g, wood if state != "dry" else "", q.wood)
    if snow and q.seen:
        _snow(b, V, cy, cz, R, g, close, q)


def _end(b, O, mid, way, rings, heart, looks, g, r, state, close, bare):
    """A cut end: the bark's edge, light wood, dark rings round a pith that never sits in the middle, the heart, cracks when it is dry."""
    n = len(O)
    bark, sap, ring, core = looks
    if rings < 0:                                                               # many thin logs from further away: the light wood alone
        i = np.arange(1, n - 1)
        T = np.stack([np.zeros(n - 2, int), i, i + 1], 1)
        b.add(sap, O, T if way > 0 else T[:, ::-1])
        return
    pith = mid + np.array([0, *((g.random(2) - .5) * .30 * r)])
    at = lambda s: pith * (1 - s) + O * s                                          # noqa: E731
    zones = [(1.0, .94, bark)] if not bare else [(1.0, .97, sap)]
    x = zones[0][1]
    if rings:
        for s in np.sort(.16 + .74 * (np.arange(rings) + .15 + .7 * g.random(rings)) / rings)[::-1]:
            wide = .012 + .022 * float(g.random())
            if heart and x > heart >= s:
                zones += [(x, heart, sap)]
                x = heart
            if s + wide < x - .004:
                zones += [(x, s + wide, core if heart and x <= heart else sap), (s + wide, s, ring)]
                x = s
    if heart and x > heart:
        zones.append((x, heart, sap))
        x = heart
    zones.append((x, 0.0, core if heart and x <= heart else sap))
    for s0, s1, look in zones:
        if s1 <= 0:
            V = np.concatenate([at(s0), pith[None]])
            i = np.arange(n)
            T = np.stack([i, (i + 1) % n, np.full(n, n)], 1)
        else:
            V = np.concatenate([at(s0), at(s1)])
            T = _strip(0, n, n)
        b.add(look, V, T if way > 0 else T[:, ::-1])
    if close and state == "dry":
        for _ in range(3):
            a = g.random() * 2 * math.pi
            u, w = np.array([0, math.cos(a), math.sin(a)]), np.array([0, -math.sin(a), math.cos(a)])
            o = pith + [way * .0025, 0, 0]
            V = np.array([o, o + u * r * .55 - w * r * .014, o + u * r * (.70 + .15 * g.random()), o + u * r * .55 + w * r * .014])
            T = np.array([[0, 1, 2], [0, 2, 3]])
            b.add("ring_dry", V, T if way > 0 else T[:, ::-1])


def _knots(b, V, mid, n, k, g, wood, kind):
    """Branches cut off flat; a birch's dark lines."""
    cy, cz = mid
    marks = kind == "birch"
    for _ in range(34 if marks else 3 if kind != "beech" else 1):
        i, j = int(g.integers(1, k - 1)), int(g.integers(n))
        f, h = g.random(), g.random()
        p = (V[i, j] * (1 - f) + V[i, (j + 1) % n] * f) * (1 - h) + (V[i - 1, j] * (1 - f) + V[i - 1, (j + 1) % n] * f) * h
        m = np.array([p[0], cy[i] * (1 - h) + cy[i - 1] * h, cz[i] * (1 - h) + cz[i - 1] * h])
        o = (p - m) / np.linalg.norm(p - m)
        u, w = np.array([1.0, 0, 0]), np.cross(o, [1.0, 0, 0])
        if marks:
            long, high = .025 + .085 * g.random() ** 2, .005 + .016 * g.random() ** 2
            c = p + o * .003
            P = np.array([c - w * long - o * long * long * 3, c - u * high, c + w * long - o * long * long * 3, c + u * high])
            b.add("birch_mark", P, np.array([[0, 1, 2], [0, 2, 3]])[:, ::-1] if np.cross(P[1] - P[0], P[2] - P[0]) @ o < 0 else np.array([[0, 1, 2], [0, 2, 3]]))
            continue
        r, m = .014 + .016 * g.random(), 7
        a = 2 * math.pi * np.arange(m) / m
        foot = p - o * .012 + r * 1.35 * (np.cos(a)[:, None] * u * 1.3 + np.sin(a)[:, None] * w)
        head = p + o * .007 + r * (np.cos(a)[:, None] * u * 1.15 + np.sin(a)[:, None] * w)
        P, T = np.concatenate([foot, head]), _strip(0, m, m)
        if np.einsum("ij,ij->i", np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]), P[T].mean(1) - p).sum() < 0:
            T = T[:, ::-1]
        b.add(WOODS[kind][1] if wood else "bark_dry", P, T)
        F = np.stack([np.zeros(m - 2, int), np.arange(1, m - 1), np.arange(2, m)], 1)
        if np.cross(head[1] - head[0], head[2] - head[0]) @ o < 0:
            F = F[:, ::-1]
        b.add(f"ring_{wood}" if wood else "ring_dry", head, F)


def _snow(b, V, cy, cz, R, g, close, q):
    """What lies on a log after a night: thickest on top, gone where it is steep."""
    m = 7 if close else 4
    a = np.linspace(math.radians(38 + 10 * g.random()), math.radians(142 - 10 * g.random()), m)
    thick = (.030 + .018 * g.random()) * np.sin(np.linspace(0, math.pi, m)) ** .6
    rows = []
    for i in range(len(cy)):
        r = R[i] * 1.03
        h = thick * (.35 if i in (0, len(cy) - 1) else 1.0) * (.8 + .4 * g.random())
        rows.append(np.stack([np.full(m, V[i, :, 0].mean()), cy[i] + (r + h) * np.cos(a), cz[i] + (r + h) * np.sin(a)], 1))
    P = np.concatenate(rows)
    i = (np.arange(len(cy) - 1)[:, None] * m + np.arange(m - 1)[None]).ravel()
    b.add("snow", P, np.concatenate([np.stack([i, i + 1, i + m + 1], 1), np.stack([i, i + m + 1, i + m], 1)]))


def draw(logs, x0, x1, level="near", state="fresh", crook=.3, half=0.0, z=0.0, share=1.0, node="body") -> list:
    """The logs from ``x0`` to ``x1`` lying on ``z`` -> [kit.Part]. ``state``: fresh, dry, snow. ``share`` = the part of the triangles this pile may take
    (two piles: .5 each)."""
    b, N = _Heap(), max(1, len(logs))
    if not logs:
        return []
    close, near = level == "close", level != "light"
    if not near:                                                                # traffic: one body with the pile's own upper edge
        half = half or max(abs(q.y) + q.room for q in logs)
        o = [(half, 0.0), *outline(logs, half, 7), (-half, 0.0)]
        wood = WOODS[logs[0].wood]
        n = len(o)
        V = np.array([(x, y, h) for x in (x0 + .05, x1 - .05) for y, h in o])
        b.add(wood[1] if state != "dry" else "bark_dry", V, _strip(0, n, n))
        if state == "snow":
            up = [(y, h + .02) for y, h in o[1:-1]]
            m = len(up)
            W, i = np.array([(x, y, h) for x in (x0 + .05, x1 - .05) for y, h in up]), np.arange(m - 1)
            b.add("snow", W, np.concatenate([np.stack([i, i + 1, i + m + 1], 1), np.stack([i, i + m + 1, i + m], 1)]))
        mid = (0.0, .4 * max(h for _y, h in o))
        for x, way in ((x0 + .045, -1), (x1 - .045, 1)):
            P = np.array([(x, y, h) for y, h in o] + [(x, *mid)])
            i = np.arange(n)
            T = np.stack([i, (i + 1) % n, np.full(n, n)], 1)
            b.add(ENDS["dry" if state == "dry" else "fresh"](wood[2])[0], P, T if way > 0 else T[:, ::-1])
        parts = b.parts("LOG", node, 30.0)
        return [p.moved(t=(0, 0, z)) for p in parts] if z else parts
    seen = max(1, sum(q.seen for q in logs))
    if close:
        room = 42000 * share
        few = int(np.clip(room * .40 / (N * 8), 6, 14))                          # corners of a log that shows its ends only
        n = int(np.clip(min(room * .45 / (seen * 2 * 9), few + 6), 7, 18))
        k = int(np.clip(room * .40 / (seen * 2 * n), 4, 11))
        rings = int(np.clip((room * .5 / N - 6 * few) / (3 * few), 0, 7))
    else:
        room = 4300 * share
        n = int(np.clip(room * .55 / (seen * 4), 5, 9))
        few = max(5, n - 1)
        k, rings = 3 if room * .5 > seen * 4 * n else 2, 0 if N * 30 < room else -1
    for q in logs:
        _log(b, q, x0, x1, n if q.seen else few, k, rings, state, crook, close, state == "snow")
    parts = b.parts("LOG", node)
    return [p.moved(t=(0, 0, z)) for p in parts] if z else parts


# --------------------------------------------------------------------------------------------- sawn
def beams(x0, x1, half, high, wide, level="near", state="fresh", seed=1, node="body") -> tuple:
    """Square beams ``wide`` across in layers with sticks between -> ([kit.Part], how high)."""
    g, b = np.random.default_rng([29, int(seed)]), _Heap()
    n, stick = max(1, int(2 * half / (wide + .012))), .04
    layers = max(1, int((high + .001) / (wide + stick)))
    look, end = ("sawn", "sap_spruce") if state != "dry" else ("sawn_dry", "sap_dry")
    if level == "light":
        _box(b, look, x0, x1, -half, half, 0, layers * (wide + stick), end)
        return b.parts("SAWN BEAM", node, 20.0), layers * (wide + stick)
    step = 2 * half / n
    for q in range(layers):
        z = q * (wide + stick) + stick
        for x in np.linspace(x0 + .6, x1 - .6, 4 if level == "close" else 3):
            _box(b, look, x - .03, x + .03, -half + .02, half - .02, z - stick, z)
        for i in range(n):
            y = -half + step * (i + .5) + .004 * (g.random() - .5)
            a, e = x0 + .10 * g.random(), x1 - .12 * g.random()
            w = wide * (.99 + .01 * g.random()) / 2
            _box(b, look, a, e, y - w, y + w, z, z + 2 * w, end, .008 if level == "close" else 0)
            if level == "close" and i % 2 == q % 2:                                  # the heart shows in the end
                for x, way in ((e + .001, 1), (a - .001, -1)):
                    c = np.array([x, y + .3 * w * (g.random() - .5), z + w * (.7 + .5 * g.random())])
                    for r, m in ((.75, "ring_spruce"), (.66, end), (.42, "ring_spruce"), (.33, end)):
                        _disc(b, m if state != "dry" else "ring_dry" if m.startswith("ring") else end, c + [way * (.0008 * (1 - r)), 0, 0], w * r, 12, way)
    if state == "snow":
        _blanket(b, x0 + .05, x1 - .05, half, layers * (wide + stick), g)
    return b.parts("SAWN BEAM", node, 20.0), layers * (wide + stick) + (.05 if state == "snow" else 0)


def packs(x0, x1, half, high, level="near", state="fresh", seed=1, node="body") -> tuple:
    """Packs of boards 1.05 m wide side by side, on bearers, strapped, their ends dipped -> ([kit.Part], how high)."""
    g, b = np.random.default_rng([31, int(seed)]), _Heap()
    look, end = ("sawn", "sap_spruce") if state != "dry" else ("sawn_dry", "sap_dry")
    across = max(1, int(2 * half / 1.02))
    wide, tall = min(1.12, 2 * half / across - .03), .90
    ups = max(1, round(high / (tall + .10)))
    tall = min(tall, high / ups - .10)
    thick = tall / max(3, round(tall / .063))
    m = 7
    for q in range(ups):
        z = q * (tall + .10) + .09
        for i in range(across):
            y = -half + 2 * half * (i + .5) / across
            for x in np.linspace(x0 + .5, x1 - .5, 4):
                _box(b, look, x - .045, x + .045, y - wide / 2 + .02, y + wide / 2 - .02, z - .09, z)
            if level == "light":
                _box(b, look, x0, x1, y - wide / 2, y + wide / 2, z, z + tall, end)
                continue
            for r in range(round(tall / thick)):
                z0 = z + r * thick
                if level != "close":                                                  # a layer in one
                    a, e = x0 + .05 * g.random(), x1 - .06 * g.random()
                    _box(b, look, a, e, y - wide / 2 + .006 * g.random(), y + wide / 2 - .006 * g.random(), z0, z0 + thick - .010, end)
                    continue
                if r in (0, round(tall / thick) - 1):
                    who = range(m)
                else:
                    who = (0, m - 1)
                    _box(b, "dark", x0 + .3, x1 - .3, y - wide / 2 + .10, y + wide / 2 - .10, z0, z0 + thick - .006)
                for c in range(m):
                    a, e = x0 + .06 * g.random(), x1 - .08 * g.random()
                    y0, y1 = y - wide / 2 + wide * c / m + .002, y - wide / 2 + wide * (c + 1) / m - .003
                    if c in who:
                        _box(b, look, a, e, y0, y1, z0, z0 + thick - .005, end)
                    else:                                                             # only what one sees at its ends
                        _box(b, look, a, x0 + .35, y0, y1, z0, z0 + thick - .005, end), _box(b, look, x1 - .35, e, y0, y1, z0, z0 + thick - .005, end)
            for x in np.linspace(x0 + .8, x1 - .8, 3):
                t = .004
                _box(b, "black", x - .010, x + .010, y - wide / 2 - t, y + wide / 2 + t, z - t, z + tall + t - .005)
    H = ups * (tall + .10)
    if state == "snow":
        _blanket(b, x0 + .05, x1 - .05, half - .02, H - .01, g)
        H += .05
    return b.parts("BOARD PACK", node, 20.0), H


def _box(b, look, x0, x1, y0, y1, z0, z1, end="", r=0.0):
    """A plain box, its two ends in another look; ``r`` = its four long edges are bevelled."""
    if r:
        o = [(y0 + r, z0), (y1 - r, z0), (y1, z0 + r), (y1, z1 - r), (y1 - r, z1), (y0 + r, z1), (y0, z1 - r), (y0, z0 + r)]
    else:
        o = [(y0, z0), (y1, z0), (y1, z1), (y0, z1)]
    n = len(o)
    V = np.array([(x, y, z) for x in (x0, x1) for y, z in o])
    b.add(look, V, _strip(0, n, n))
    F = np.stack([np.zeros(n - 2, int), np.arange(1, n - 1), np.arange(2, n)], 1)
    b.add(end or look, V[n:], F), b.add(end or look, V[:n], F[:, ::-1])


def _disc(b, look, c, r, n, way):
    a = 2 * math.pi * np.arange(n) / n
    V = np.stack([np.full(n, c[0]), c[1] + r * np.cos(a), c[2] + r * np.sin(a)], 1)
    F = np.stack([np.zeros(n - 2, int), np.arange(1, n - 1), np.arange(2, n)], 1)
    b.add(look, V, F if way > 0 else F[:, ::-1])


def _blanket(b, x0, x1, half, z, g):
    """Snow on a flat load."""
    nx, ny = max(3, int((x1 - x0) / .45)), 7
    X, Y = np.meshgrid(np.linspace(x0, x1, nx), np.linspace(half, -half, ny), indexing="ij")
    Z = z + .045 * (1 - np.abs(Y / half) ** 6) * (1 - np.abs(2 * (X - x0) / (x1 - x0) - 1) ** 12) + .012 * g.random(X.shape)
    Z[0], Z[-1], Z[:, 0], Z[:, -1] = z - .01, z - .01, z - .01, z - .01
    i = (np.arange(nx - 1)[:, None] * ny + np.arange(ny - 1)[None]).ravel()
    b.add("snow", np.stack([X, Y, Z], 2).reshape(-1, 3), np.concatenate([np.stack([i, i + ny + 1, i + ny], 1), np.stack([i, i + 1, i + ny + 1], 1)])[:, ::-1])
