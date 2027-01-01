"""What stands on and round a railway's bridges and tunnels by itself (task 0904i): cable troughs, downpipes, stairs, fences, plates, a noise wall, places to step aside,
bushes, reeds, ivy, stones, paint others left. No Blender.

``put(m, site, ground, things)`` adds them to the work's own mesh; ``SHARES`` = how often each is there at Few, Usual, Many, in per cent (estimates, task 1024g). The same
work gives the same things every time. Nothing comes nearer to a track than ``CLEAR``, nothing in a road, on a track below or – but reeds and the stones round a
pier – in water."""

from __future__ import annotations

import math
import zlib

import numpy as np

from . import rail_bridge_shapes as B
from . import rail_tunnel_shapes as T
from . import rail_works as RW
from .rail_work_mesh import i_beam, rect, tube, unit

Z = B.Z
CLEAR = 2.35                     # m from a track's middle that stay free (below the formation: nothing passes there)
SHARES = {                       # thing: (few, usual, many) %
    "refuge": (25, 60, 90), "stairs": (25, 65, 90), "trough": (45, 85, 100), "drains": (30, 75, 95), "plates": (35, 75, 95), "fence": (45, 85, 100), "noise": (8, 25, 60),
    "guard": (20, 55, 90), "ivy": (20, 55, 90), "bushes": (30, 75, 100), "stones": (35, 70, 95), "reeds": (40, 80, 100), "marks": (5, 30, 65), "cabinet": (25, 60, 90), "net": (5, 35, 60),
}
MUCH = {"few": 0.4, "usual": 1.0, "many": 2.6}
RAILED = ("concrete", "beams", "concrete_arch", "stayed")           # their edge is a concrete walkway with a railing


class _Put:
    def __init__(self, m, s, ground, things):
        self.m, self.s, self.ground, self.things = m, s, ground, things
        self.level = {"few": 0, "usual": 1, "many": 2}[s.stuff]
        self.much = MUCH[s.stuff]
        self.seed = sum(ord(c) * (i + 3) for i, c in enumerate(s.id)) + int(round(s.a * 7.0)) + int(round(s.length))
        self.care = s.work.care
        self.rows = [(q.xy, 3.0 if q.what == "road" else 3.2, q.what) for q in things if q.what != "water" and len(q.xy)]
        self.wet = [q for q in things if q.what == "water" and len(q.xy)]
        self.tracks = list(s.w.tracks.values())

    def rng(self, what, i=0):
        return np.random.default_rng([self.seed, zlib.crc32(what.encode()), i])

    def there(self, what, i=0) -> bool:
        """Drawn once per work and spread evenly over its places: 65 in 100 is two in three of its corners, never none by bad luck."""
        return (self.rng(what).random() + 0.6180340 * i) % 1.0 * 100.0 < SHARES[what][self.level]

    def free(self, P, tracks=2.6, water=True) -> np.ndarray:
        """Where nothing else is: (n, 2) places no road, no track and – ``water`` – no water covers."""
        P = np.asarray(P, float).reshape(-1, 2)
        ok = np.ones(len(P), bool)
        for xy, r, _w in self.rows:
            for part in np.array_split(xy, max(1, len(xy) // 2000)):
                ok &= (((P[:, None] - part[None]) ** 2).sum(-1) > r * r).all(1)
        for t in self.tracks:
            _m, o, past = t.line.locate(P[:, 0], P[:, 1], far=8.0)
            ok &= ~((past <= 0.0) & (np.abs(o) < tracks))
        if water and self.wet:
            z = max(float(np.median(q.z)) for q in self.wet)
            ok &= self.h(P) > z + 0.05
        return ok

    def h(self, P):
        P = np.asarray(P, float).reshape(-1, 2)
        return np.asarray(self.ground(P[:, 0], P[:, 1]), float)


def put(m, s, ground, things=()) -> None:
    q = _Put(m, s, ground, list(things))
    if s.kind.group == "bridge":
        _bridge(q)
    elif s.kind.id == "tunnel":
        for i in (0, 1):
            _mouth(q, T.End(s, i, ground))


# --------------------------------------------------------------------------------------------------------------------
# plants and stones

def bush(m, o, r, rng, dry=0.0):
    """A bush of single leaves on ``o``: round heaps of them over a few stems."""
    n = int(330 + 620 * r * r)
    k = rng.integers(3, 6)
    c = np.column_stack([rng.uniform(-0.55, 0.55, k) * r, rng.uniform(-0.55, 0.55, k) * r, rng.uniform(0.35, 0.95, k) * r])
    j = rng.integers(0, k, n)
    d = unit(rng.normal(size=(n, 3)))
    P = c[j] + d * (r * rng.uniform(0.30, 0.62, n) * rng.uniform(0.75, 1.0, n))[:, None]
    P[:, 2] = np.maximum(P[:, 2], 0.03)
    _leaves(m, o + P, unit(d + rng.normal(size=(n, 3)) * 0.55), rng.uniform(0.030, 0.060, n) * (0.75 + 0.35 * r), rng, dry)
    a = rng.uniform(0, 2 * math.pi, 5)
    top = o + np.column_stack([np.cos(a) * 0.4 * r, np.sin(a) * 0.4 * r, np.full(5, 0.8 * r)])
    m.bars(np.tile(o - Z * 0.15, (5, 1)), top, tube(0.012 + 0.010 * r, 6), (1.0, 0.0, 0.0), "timber")


def _leaves(m, P, N, size, rng, dry=0.0):
    """Leaves: flat diamonds at ``P`` (n, 3) that look along ``N``."""
    n = len(P)
    if not n:
        return
    a = unit(np.cross(N, rng.normal(size=(n, 3))))
    b = np.cross(N, a)
    w = size[:, None]
    V = np.stack([P - a * w, P - b * w * 0.62 + N * w * 0.12, P + a * w * 1.15, P + b * w * 0.62 + N * w * 0.12], 1)
    i = np.arange(n)[:, None] * 4
    own = np.clip(rng.random(n) * 0.75 + dry * 0.5, 0.0, 0.99)
    at = np.column_stack([np.zeros(4 * n), np.zeros(4 * n), np.repeat(own, 4)])
    m.add(V.reshape(-1, 3), [np.concatenate([i, i + 1, i + 2, i + 3], 1)], "leaf", at, np.zeros(4 * n), closed=False)


def reeds(m, o, r, rng, high=1.7):
    """A clump of reeds: bent blades, some with a brown head."""
    n = int(46 * r + 14)
    a, d = rng.uniform(0, 2 * math.pi, n), np.sqrt(rng.random(n)) * r * 0.55
    foot = o + np.column_stack([np.cos(a) * d, np.sin(a) * d, np.full(n, -0.45)])
    lean = np.column_stack([np.cos(a), np.sin(a), np.zeros(n)]) * rng.uniform(0.05, 0.30, n)[:, None]
    h = rng.uniform(0.6, 1.0, n) * high + 0.45
    q = rng.uniform(0, math.pi, n)
    w = np.column_stack([np.cos(q), np.sin(q), np.zeros(n)]) * rng.uniform(0.007, 0.014, n)[:, None]
    mid, tip = foot + Z * (0.62 * h)[:, None] + lean * 0.35, foot + Z * h[:, None] + lean * 1.4
    V = np.stack([foot - w, foot + w, mid + w * 0.9, mid - w * 0.9, tip], 1).reshape(-1, 3)
    i = np.arange(n) * 5
    own = np.clip(0.30 + 0.65 * rng.random(n), 0, 0.99)
    m.add(V, [np.stack([i, i + 1, i + 2, i + 3], 1), np.stack([i + 3, i + 2, i + 4], 1)], "leaf", np.column_stack([np.zeros((5 * n, 2)), np.repeat(own, 5)]), np.zeros(5 * n), closed=False)
    k = rng.random(n) < 0.22
    m.bars(tip[k] - Z * 0.22, tip[k] + Z * 0.02, tube(0.014, 6), (1.0, 0.0, 0.0), "timber")


def stones(m, P, size, rng):
    """Single stones, half sunk, at ``P`` (n, 3)."""
    for o, r in zip(P, size):
        q = np.linalg.qr(rng.normal(size=(3, 3)))[0]
        m.boxes([o + Z * 0.25 * r], q[0] * r, q[1] * r * rng.uniform(0.65, 0.95), q[2] * r * rng.uniform(0.45, 0.8), "rock", 0.42 * r)


def ivy(m, o, along, up, normal, wide, high, rng, hang=False):
    """Leaves on a wall: from its foot at ``o`` upwards, or hanging down from it; thick at its beginning, thinner on."""
    n = int(420 * wide * high ** 0.7)
    v = rng.beta(1.0, 2.0, n)
    x = rng.normal(size=n) * 0.42 * (1.0 - 0.55 * v)
    runs = np.sin(x * 9.0 + rng.random() * 6.0) * 0.28 + 0.72                                    # in strands, some longer
    P = o + along * (x * wide)[:, None] + up * ((-1.0 if hang else 1.0) * v * runs * high)[:, None] + normal * rng.uniform(0.02, 0.13, n)[:, None]
    _leaves(m, P, unit(normal + rng.normal(size=(n, 3)) * 0.38), rng.uniform(0.035, 0.060, n), rng, 0.05)


def marks(m, o, along, normal, wide, high, rng):
    """Paint others left on a wall: one flat patch in front of it; its look draws shapes that mean nothing."""
    a, u, d = along * 0.5 * wide, Z * high, normal * 0.006
    V = np.array([o - a + d, o + a + d, o + a + u + d, o - a + u + d])
    own = rng.random() * 0.98
    x0 = rng.uniform(0, 40)
    k = 0.85 / high
    at = np.array([(x0, 0.0, own), (x0 + wide * k, 0.0, own), (x0 + wide * k, 0.85, own), (x0, 0.85, own)])
    turn = float(np.cross(V[1] - V[0], V[2] - V[0]) @ normal) < 0
    m.add(V, [np.array([[3, 2, 1, 0] if turn else [0, 1, 2, 3]])], "marks", at, np.zeros(4), closed=False)


def plate(m, o, along, normal, wide, high, colour, post=0.0, stripes=False):
    """A small painted plate, on a post when ``post`` m high. ``colour``: 0 yellow, 1 black, 2 blue, 3 white, 4 red, 5 green."""
    def one(c, w, h, d, k):
        V = np.array([c + along * w * a + Z * h * b + normal * d for a, b in ((-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5))])
        t = float(np.cross(V[1] - V[0], V[2] - V[0]) @ normal) < 0
        m.add(V, [np.array([[3, 2, 1, 0] if t else [0, 1, 2, 3]])], "sign", np.tile([0.0, 0.0, 0.1 * k], (4, 1)), np.zeros(4), closed=False)
    c = o + Z * post
    m.boxes([c], along * 0.5 * wide, normal * 0.010, Z * 0.5 * high, "zinc")
    one(c, wide - 0.012, high - 0.012, 0.0125, colour)
    if stripes:
        for i in range(1, 4):
            one(c + Z * high * (0.5 - i / 4.0), wide * 0.82, high * 0.045, 0.0140, 1 if colour != 1 else 3)
    if post:
        m.bars([o - Z * 0.4 - normal * 0.045], [c + Z * 0.5 * high - normal * 0.045], tube(0.030, 8), along, "zinc", smooth=True)


def mesh_fence(m, P, ground, rng, high=1.65):
    """A fence of concrete posts and wires along (n, 2) places, following the ground."""
    P = np.asarray(P, float)
    d = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    v = np.arange(0.0, d[-1] + 0.01, 2.5)
    x = np.column_stack([np.interp(v, d, P[:, i]) for i in (0, 1)])
    o = np.column_stack([x, np.asarray(ground(x[:, 0], x[:, 1]), float)])
    if len(o) < 2:
        return
    lean = rng.normal(size=(len(o), 3)) * [0.03, 0.03, 0.0]
    m.boxes(o + Z * (0.5 * high - 0.2) + lean * 0.5, (0.05, 0, 0), (0, 0.05, 0), Z * (0.5 * high + 0.2) + lean * 0.5, "concrete", 0.008)
    for h in np.linspace(0.12, high - 0.06, 7):
        m.bars(o[:-1] + lean[:-1] * h / high + Z * h, o[1:] + lean[1:] * h / high + Z * h, tube(0.0032, 6), Z, "zinc")
    k = np.arange(0, len(o) - 1)
    f = np.linspace(0.0, 1.0, 13)[1:-1]
    a = (o[k][:, None] * (1 - f[None, :, None]) + o[k + 1][:, None] * f[None, :, None]).reshape(-1, 3)
    m.bars(a + Z * 0.12, a + Z * (high - 0.06), tube(0.0022, 6), (1.0, 0.0, 0.0), "zinc")


# --------------------------------------------------------------------------------------------------------------------
# bridges

def _bridge(q):
    m, s = q.m, q.s
    k = s.kind.id
    masonry = getattr(s.make, "STEEP", False)
    if k in RAILED:
        _railed_deck(q)
    if k in ("girder", "trestle"):
        _refuges(q)
    if q.there("drains") and k in ("concrete", "beams"):
        _downpipes(q)
    for i, (u, way) in enumerate(((0.0, -1.0), (s.length, 1.0))):
        if k == "culvert":
            if i == 0:
                _culvert(q)
            continue
        for sg in (1.0, -1.0):
            j = 2 * i + (sg > 0)
            _corner(q, u, way, sg, j, masonry)
        _end_wall(q, u, way, i, masonry)
    _piers(q)
    if q.wet:
        _shore(q)


def _railed_deck(q):
    m, s = q.m, q.s
    a, b = B._ends(s, 0.0, s.length)
    u = B.along(s, a, b, 2.0)
    p, _d, n = s.at(u)
    E, W = B.deck_edges(s, u)
    if q.there("trough"):                                    # lids over a duct along the walkway, some lying askew
        for e, sg in ((E, 1.0), (W, -1.0))[: 2 if q.level == 2 else 1]:
            v = np.arange(a + 0.6, b - 0.6, 1.0)
            c, _x, nn = s.at(v)
            t, left = B.flat(c, nn)
            y = np.interp(v, u, e) - sg * (RW.WAY - 0.19)
            r = q.rng("trough")
            j = r.normal(size=(len(v), 2)) * [0.004, 0.006]
            m.boxes(c + left * y[:, None] + Z * (-0.46 + 0.075), t * 0.4995, left * 0.15, Z * 0.075, "concrete")
            m.boxes(c + left * (y + j[:, 0])[:, None] + Z * (-0.46 + 0.170 + j[:, 1:]), t * 0.488, left * 0.165, Z * 0.022, "concrete", 0.006)
    roads = [x for x in RW.crossed(s, q.things) if x[3] in ("road", "track")]
    if q.there("noise"):                                     # a wall against the noise along one side
        sg = 1.0 if q.rng("noise", 1).random() < 0.5 else -1.0
        e = E if sg > 0 else W
        v = np.linspace(a + 0.15, b - 0.15, max(2, int(round((b - a) / 3.0))) + 1)
        c, _x, nn = s.at(v)
        t, left = B.flat(c, nn)
        y = np.interp(v, u, e) + sg * 0.05
        o = c + left * y[:, None] + Z * -0.62
        m.bars(o, o + Z * 2.75, i_beam(0.12, 0.12, 0.010, 0.007), left, "steel")
        for h in (0.42, 0.92, 1.42, 1.92, 2.42):
            m.bars(o[:-1] + t[:-1] * 0.012 + Z * (h + 0.0), o[1:] - t[1:] * 0.012 + Z * (h + 0.0), rect(0.075, 0.492), Z, "zinc")
            m.bars(o[:-1] + t[:-1] * 0.06 + Z * h - left[:-1] * sg * 0.045, o[1:] - t[1:] * 0.06 + Z * h - left[1:] * sg * 0.045, rect(0.016, 0.36), Z, "concrete")
    elif roads and q.there("guard"):                         # a net on the railing over what passes below
        for x0, x1, _z, _w, _f in roads:
            v = np.linspace(max(x0 - 2.0, a + 0.2), min(x1 + 2.0, b - 0.2), max(2, int((x1 - x0 + 4.0) / 2.0)) + 1)
            c, _x, nn = s.at(v)
            t, left = B.flat(c, nn)
            for e, sg in ((E, 1.0), (W, -1.0)):
                y = np.interp(v, u, e) - sg * 0.045
                o = c + left * y[:, None] + Z * -0.34
                m.bars(o, o + Z * 2.05, rect(0.045, 0.045), t, "zinc")
                for h in np.arange(0.10, 2.08, 0.10):
                    m.bars(o[:-1] + Z * h, o[1:] + Z * h, tube(0.0022, 6), Z, "zinc")
                w = np.linspace(v[0], v[-1], int((v[-1] - v[0]) / 0.10) + 1)
                g = np.stack([np.interp(w, v, o[:, i]) for i in range(3)], 1)
                m.bars(g + Z * 0.08, g + Z * 2.02, tube(0.0022, 6), t[0], "zinc")


def _refuges(q):
    """Small platforms outside the walkway to step aside on; on an old trestle one of them holds a barrel of water."""
    m, s = q.m, q.s
    if not q.there("refuge"):
        return
    out = 1.62 + 0.62 + 0.045 if s.kind.id == "trestle" else (1.48 if s.deck == "timber" else s.foot + 0.20) + 0.845
    if s.kind.id == "trestle" and s.deck != "timber":
        return
    zg = (-0.20 if s.deck == "timber" else -0.30) - 0.02
    v = np.arange(12.0, s.length - 8.0, 26.0 / min(q.much, 1.5))
    for i, u in enumerate(v):
        sg = 1.0 if i % 2 else -1.0
        o, t, left = B.place(s, u)
        l, r = (float(x[0]) for x in s.edges(np.array([u])))
        c = o + left * ((l if sg > 0 else r) + sg * (out + 0.52)) + Z * zg
        d = left * sg
        m.boxes([c + Z * -0.02], t * 0.75, d * 0.44, Z * 0.016, "zinc")
        for x in (-0.6, 0.6):
            m.bars([c + t * x - d * 0.55 + Z * -0.10], [c + t * x + d * 0.44 + Z * -0.10], i_beam(0.08, 0.12, 0.009, 0.006), Z, "steel")
            m.bars([c + t * x - d * 0.55 + Z * -0.75], [c + t * x + d * 0.30 + Z * -0.16], rect(0.07, 0.07), t, "steel")
        P = np.array([c - t * 0.73 - d * 0.42, c - t * 0.73 + d * 0.42, c + t * 0.73 + d * 0.42, c + t * 0.73 - d * 0.42])
        m.bars(P - Z * 0.02, P + Z * 1.08, rect(0.05, 0.05), t, "zinc")
        for h in (0.55, 1.08):
            m.bars(P[:-1] + Z * h, P[1:] + Z * h, tube(0.018, 6), Z, "zinc", smooth=True)
        if s.kind.id == "trestle":
            w = np.linspace(0, 2 * math.pi, 17)[:-1]
            ring = lambda x: np.stack([x * np.cos(w), x * np.sin(w)], 1)      # noqa: E731
            z = float(c[2])
            B._column(m, c, t, left, [(ring(0.27), z), (ring(0.33), z + 0.43), (ring(0.27), z + 0.86)], "timber")
            for h, x in ((0.16, 0.303), (0.70, 0.303)):
                B._column(m, c, t, left, [(ring(x), z + h - 0.025), (ring(x), z + h + 0.025)], "rail")


def _downpipes(q):
    """A gutter pipe from the deck down a pier's side, on brackets, into a small basin."""
    m, s = q.m, q.s
    at = m.info["at"][1:-1]
    for i, u in enumerate(at):
        if i % (3 if q.level == 0 else 2 if q.level == 1 else 1):
            continue
        o, t, left = B.place(s, float(u))
        ys = B.carrying(s, float(u))[0]
        E = float(B.deck_edges(s, np.array([float(u)]))[0][0])
        half = float(np.nanmax(ys)) + 0.62
        z = float(o[2])
        y = half + (0.18 if s.kind.id == "concrete" else 0.30)
        top, low = z - m.info["under"] - 0.05, float(q.h([(o + left * (y + 0.1))[:2]])[0])
        if top - low < 1.6:
            continue
        d = t * 0.16
        a = o + left * min(E - 0.35, y + 1.2) + d + Z * (-s.base - 0.42)
        P = [a, a - Z * 0.45, np.array([*(o + left * y + d)[:2], top - 0.45]), np.array([*(o + left * y + d)[:2], low + 0.12])]
        m.bars(P[:-1], P[1:], tube(0.080, 10), t, "zinc", smooth=True)
        h = np.arange(low + 0.7, top - 0.6, 1.8)
        m.bars(P[3] * [1, 1, 0] - left * 0.12 + Z * h[:, None], P[3] * [1, 1, 0] + left * 0.10 + Z * h[:, None], rect(0.20, 0.045), Z, "zinc")
        B.block(m, P[3] + left * 0.25, t, left, 0.32, 0.45, low - 0.3, low + 0.07, "concrete", 0.02)


def _corner(q, u, way, sg, j, masonry):
    """Where a dam ends at a bridge: stairs, a fence, bushes on the slope, stones at its foot."""
    m, s = q.m, q.s
    r = q.rng("corner", j)
    o, t, left = B.place(s, u)
    l, rr = (float(v[0]) for v in s.edges(np.array([u])))
    y0 = l if sg > 0 else rr
    out, back = left * sg, t * way                            # away from the track, away from the bridge
    base = o + left * y0
    f = float(o[2]) - s.sec.down
    far = float(q.h([(base + out * 14.0 + back * 3.0)[:2]])[0])
    high = f - far
    if j in (0, 3) and q.there("stairs", j) and high > 1.5:
        P = [(base + out * d + back * 2.6)[:2] for d in np.linspace(s.half, s.half + 1.5 * high, 6)]
        if q.free(P).all():
            T._stairs(m, s, 1.0 if sg > 0 else -1.0, u + way * 2.6, q.ground, DISH)
            g = base + out * (s.half + 0.15) + back * 2.6 + Z * (-s.sec.down)                      # a gate at its top
            plate(m, g + back * 0.85, back, out, 0.34, 0.24, 0, 1.25, stripes=True)
            m.bars([g + back * 0.62, g - back * 0.62], [g + back * 0.62 + Z * 1.15, g - back * 0.62 + Z * 1.15], rect(0.06, 0.06), t, "zinc")
            for h in (0.45, 1.05):
                m.bars([g + back * 0.58 + Z * h], [g + back * 0.58 + out * 1.0 + Z * h], tube(0.02, 8), Z, "zinc", smooth=True)
    if q.there("fence", j) and high > 1.0:
        d = s.half + RW.SLOPE * high + 1.6
        x = np.linspace(1.0, 13.0 + 6.0 * r.random(), 12)
        P = (base + out * d)[:2] + back[:2] * x[:, None]
        ok = q.free(P)
        k = len(P) if ok.all() else int(ok.argmin())
        if k > 3:
            mesh_fence(m, P[:k], q.ground, r)
    if q.there("bushes", j):
        n = max(1, int(round(r.uniform(3, 6) * q.much)))
        x, y, wide = r.uniform(0.6, 15.0, 48), s.half + 1.6 + r.random(48) * max(RW.SLOPE * abs(high) + 1.5, 3.0), r.uniform(0.45, 1.25, 48)       # (always as many drawn: More only adds)
        P = base[:2] + out[:2] * y[:, None] + back[:2] * x[:, None]
        for i in np.flatnonzero(q.free(P, 4.2))[:n]:
            bush(m, np.array([*P[i], float(q.h([P[i]])[0])]), wide[i], q.rng("bush", 100 * j + int(i)), 0.25 * r.random())
    if q.there("stones", j) and high > 0.8:
        n = int(26 * q.much)
        x, y = -r.uniform(0.2, 4.5, n), r.uniform(-1.5, max(RW.SLOPE * high * 0.55, 2.0), n)       # on the slope under the bridge's edge
        P = base[:2] + out[:2] * (s.beside * 0.7 + y)[:, None] + back[:2] * x[:, None]
        P = P[q.free(P)]
        z = q.h(P)
        ok = z < f - 0.4 if not RW.upright(s.kind.id) else np.zeros(len(z), bool)
        stones(m, np.column_stack([P, z])[ok], r.uniform(0.09, 0.26, int(ok.sum())), r)


DISH = np.array([(-0.30, -0.25), (-0.30, 0.11), (-0.25, 0.13), (-0.15, 0.05), (-0.05, 0.025), (0.05, 0.025), (0.15, 0.05), (0.25, 0.13), (0.30, 0.11), (0.30, -0.25)])


def _end_wall(q, u, way, i, masonry):
    """On the wall a bridge ends at: a number, ivy, paint."""
    m, s = q.m, q.s
    if s.kind.id == "trestle":
        return
    o, t, left = B.place(s, u)
    look = t * -way
    E, W = (float(v[0]) for v in B.deck_edges(s, np.array([u])))
    z = float(o[2])
    r = q.rng("end", i)
    if masonry:                                              # a plate on the spandrel, ivy on the wings
        c = o + look * 1.0
        if q.there("plates", i):
            plate(m, c + left * (E + 0.012) + Z * (-s.base - 0.62), t, left, 0.42, 0.28, 3 if i else 2)
        if q.there("ivy", i) and q.care != "fresh":
            y, sg = (E, 1.0) if i else (W, -1.0)
            ivy(m, o + look * 0.9 + left * (y + sg * 0.03) + Z * -0.9, t, Z, left * sg, r.uniform(0.9, 1.6), r.uniform(1.2, 2.4), r, hang=True)
        return
    front = RW.rest(s.step) + 0.62 if s.kind.id != "culvert" else 0.0
    shelf = z - (s.make.end_under(s) if hasattr(s.make, "end_under") else s.under()) - B.SHELF - 0.36
    low = float(np.median(q.h(np.array([(o + look * (front + 0.35) + left * v)[:2] for v in np.linspace(W + 0.5, E - 0.5, 5)]))))
    face_ = shelf - low
    if face_ > 0.55 and not s.work.clean and q.there("marks", i) and q.care != "fresh":
        for v in r.uniform(W + 1.4, E - 1.4, 1 if q.level < 2 else 2):
            marks(m, np.array([*(o + look * front + left * v)[:2], low + 0.08]), left, look, min(r.uniform(1.8, 3.4), E - W - 0.8), min(face_ - 0.12, r.uniform(0.9, 1.7)), r)
    if face_ > 0.4 and q.there("plates", i):
        plate(m, np.array([*(o + look * (front + 0.012) + left * (E - 0.55))[:2], shelf - 0.20]), left, look, 0.40, 0.26, 3)


def _piers(q):
    """On and round the piers: paint, bushes, a height board over a road, stones where water runs."""
    m, s = q.m, q.s
    if s.kind.id in ("trestle", "culvert"):
        return
    at = [float(u) for u in m.info["at"][1:-1]]
    wet = float(np.median(np.concatenate([w.z for w in q.wet]))) if q.wet else None
    under = m.info["under"]
    for i, u in enumerate(at):
        r = q.rng("pier", i)
        o, t, left = B.place(s, u)
        E, W = (float(v[0]) for v in B.deck_edges(s, np.array([u])))
        ys = B.carrying(s, u)[0]
        y1, y0 = float(np.nanmax(ys)) + 0.62, float(np.nanmin(ys)) - 0.62
        g = q.h(np.array([(o + left * v)[:2] for v in np.linspace(y0, y1, 5)]))
        z = float(o[2]) - under - B.SHELF
        high = z - float(np.mean(g))
        if wet is not None and float(g.min()) < wet - 0.1:    # it stands in water: a dark wet band and stones round it
            if q.there("stones", 10 + i):
                n = int(34 * q.much)
                w = r.uniform(0, 2 * math.pi, n)
                d = r.uniform(1.05, 1.7, n)
                half = 0.5 * (y1 - y0) + 0.9
                P = (o + left * 0.5 * (y0 + y1))[:2] + left[:2] * (np.cos(w) * d * half)[:, None] + t[:2] * (np.sin(w) * d * 2.0)[:, None]
                zz = np.maximum(q.h(P), wet - 0.30)
                stones(m, np.column_stack([P, zz]), r.uniform(0.18, 0.42, n), r)
            continue
        plain = s.kind.id in ("concrete", "stayed", "concrete_arch")
        if plain and high > 2.4 and not s.work.clean and q.care != "fresh" and q.there("marks", 10 + i):
            thick = float(np.clip(0.75 + 0.075 * high, 1.05, 2.4))
            sd = 1.0 if r.random() < 0.5 else -1.0
            low = float(g.max()) + 0.12
            if s.kind.id == "concrete":
                w_ = min(y1 - y0 - thick - 0.6, r.uniform(1.6, 2.6))
                if w_ > 0.9:
                    marks(m, np.array([*(o + left * 0.5 * (y0 + y1) + t * sd * (0.5 * thick + 0.052))[:2], low]), left, t * sd, w_, r.uniform(0.9, 1.5), r)
        if high > 2.0 and q.there("bushes", 20 + i):
            for sd in (1.0, -1.0)[: 1 + (q.level > 0)]:
                for _k in range((1, 2, 4)[q.level]):
                    d = r.uniform(0.7, 1.2 + 0.7 * q.level)
                    c = (o + left * ((y1 + d) if sd > 0 else (y0 - d)) + t * r.uniform(-1.6, 1.6))[:2]
                    if q.free([c], 3.4)[0]:
                        bush(m, np.array([*c, float(q.h([c])[0])]), r.uniform(0.35, 0.8 + 0.2 * q.level), r, 0.2)
    roads = [x for x in RW.crossed(s, q.things) if x[3] == "road"]
    for k, (x0, x1, zr, _w, _f) in enumerate(roads):          # how high a car may be, on both faces of the bridge
        if not q.there("plates", 30 + k):
            continue
        at_ = 0.5 * (x0 + x1)
        o, t, left = B.place(s, at_)
        E, W = (float(v[0]) for v in B.deck_edges(s, np.array([at_])))
        for y, sg in ((E, 1.0), (W, -1.0)):
            hz = float(o[2]) - float(RW.soffit(s, np.array([at_]), m.info["at"])[0]) + (0.42 if s.kind.id in ("half_through",) else 0.75 if getattr(s.make, "STEEP", False) else 0.0)
            if s.kind.id == "half_through":
                yy = (float(s.edges(np.array([at_]))[0 if sg > 0 else 1][0]) + sg * (s.beside + 0.26 + 0.14))
            elif s.kind.id in ("beams",):
                yy, hz = y + sg * 0.01, float(o[2]) - s.base - 0.17
            elif getattr(s.make, "STEEP", False):
                yy = y + sg * 0.09
            else:
                continue
            c = np.array([*(o + left * yy)[:2], hz])
            _height_board(m, c, t, left * sg, 5.4 if not getattr(s.make, "STEEP", False) else 2.6)


def _height_board(m, c, along, normal, wide):
    """One long yellow board with black slanting bars, a white plate for the height on its middle."""
    m.boxes([c], along * 0.5 * wide, normal * 0.012, Z * 0.13, "zinc")
    c = c + normal * 0.0115
    _flat_plate(m, c, along, normal, wide - 0.02, 0.24, 0)
    k = max(1, int(wide / 0.62))
    for i in range(k):
        v = (i - 0.5 * (k - 1)) * (wide - 0.35) / k
        if abs(v) > 0.40:
            _flat_plate(m, c + along * v + normal * 0.002, along, normal, 0.24, 0.24, 1, slant=0.22 if v > 0 else -0.22)
    plate(m, c + normal * 0.012, along, normal, 0.62, 0.40, 3)


def _flat_plate(m, c, along, normal, w, h, k, slant=0.0):
    V = np.array([c + along * (w * a + slant * b) + Z * h * b + normal * 0.004 for a, b in ((-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5))])
    t = float(np.cross(V[1] - V[0], V[2] - V[0]) @ normal) < 0
    m.add(V, [np.array([[3, 2, 1, 0] if t else [0, 1, 2, 3]])], "sign", np.tile([0.0, 0.0, 0.1 * k], (4, 1)), np.zeros(4), closed=False)


def _shore(q):
    """Reeds where the ground meets the water beside the bridge."""
    m, s = q.m, q.s
    if not q.there("reeds"):
        return
    z = float(np.median(np.concatenate([w.z for w in q.wet])))
    r = q.rng("reeds")
    n = 1500
    u, y = r.uniform(0.0, s.length, n), r.uniform(-16.0, 16.0, n)
    p, _d, nn = s.at(u)
    l, rr = s.edges(u)
    y = np.where(y > 0, l + s.beside + 1.0 + y, rr - s.beside - 1.0 + y)
    P = p[:, :2] + nn * y[:, None]
    h = q.h(P)
    ok = (h > z - 0.40) & (h < z - 0.02)
    P = P[ok]
    P = P[q.free(P, 4.0, water=False)][: int(16 * q.much)] if len(P) else P
    for c in P:
        reeds(m, np.array([*c, z]), r.uniform(0.6, 1.3), r, r.uniform(1.2, 1.9))


def _culvert(q):
    """At a culvert's mouths: stones in the brook's way out, bushes, a post that says where it is."""
    m, s = q.m, q.s
    e = s.make.out_to(s)
    o, t, left = B.place(s, 0.5 * s.length)
    l, r_ = (float(v[0]) for v in s.edges(np.array([0.5 * s.length])))
    for i, (y, sg) in enumerate(((l + e, 1.0), (r_ - e, -1.0))):
        r = q.rng("culvert", i)
        if q.there("stones", i):
            n = int(24 * q.much)
            P = o[:2] + left[:2] * (y + sg * r.uniform(2.2, 6.0, n))[:, None] + t[:2] * (r.uniform(-1.0, 1.0, n) * 0.55 * s.length)[:, None]
            stones(m, np.column_stack([P, q.h(P)]), r.uniform(0.08, 0.26, n), r)
        if q.there("bushes", i):
            for x in (1.0, -1.0):
                c = (o + left * (y + sg * r.uniform(1.0, 4.0)) + t * x * (0.5 * s.length + r.uniform(1.2, 2.6)))[:2]
                if q.free([c], 4.0)[0]:
                    bush(m, np.array([*c, float(q.h([c])[0])]), r.uniform(0.45, 0.95), r, 0.2)
        if q.there("plates", i):
            c = o + t * (0.5 * s.length + 0.7) + left * (y - sg * (e - s.half + 0.35))
            plate(m, np.array([*c[:2], float(q.h([c[:2]])[0])]), t, left * sg, 0.20, 0.26, 3, 0.85, stripes=True)


# --------------------------------------------------------------------------------------------------------------------
# tunnels

def _mouth(q, e):
    m, s = q.m, q.s
    r = q.rng("mouth", e.i)
    fr = 0.5 * e.th
    flanked = e.front > 2.0 and e.kind not in ("hood",)
    side = s.beside + (e.th if flanked else 0.0)
    d0 = fr + 0.02
    # a plate with its number and one with the way out beside the opening
    if q.there("plates", e.i) and e.kind not in ("rock", "gallery"):
        y = e.E + (0.62 if e.kind != "stone" else 1.55)
        if e.kind in ("wings", "cover", "ramp", "hood"):
            y = 0.5 * (e.E + e.W)
            c = e.put(y - 1.4, s.crown + (0.90 if e.kind != "hood" else 0.95), d0 + (0.33 if e.kind == "cover" else 0.24 if e.kind == "ramp" else 0.0))
        else:
            c = e.put(y, 2.6, d0 + (0.17 if e.kind == "stone" else 0.15 if e.kind == "brick" else 0.02))
        plate(m, c, e.left, e.t, 0.46, 0.30, 3 if not e.i else 2)
    # a cabinet and a telephone on a post, a cable trough beside the track up to the mouth
    if q.there("cabinet", e.i):
        d = max(e.front, fr) + 2.6
        sg = 1.0 if r.random() < 0.5 else -1.0
        u = e.along(d)
        p, _d, n = s.at(np.array([u]))
        t, left = B.flat(p, n)
        l, rr = (float(v[0]) for v in s.edges(np.array([u])))
        y = (l + max(s.half, 3.0) + 0.55) if sg > 0 else (rr - max(s.half, 3.0) - 0.55)
        c = p[0] + left[0] * y
        if q.free([c[:2]], 2.7)[0]:
            z = float(q.h([c[:2]])[0])
            z = max(z, float(p[0, 2]) - s.sec.down)
            B.block(m, c, t[0], left[0], 0.42, 0.28, z - 0.5, z + 0.18, "concrete", 0.02)
            m.boxes([np.array([*c[:2], z + 0.18 + 0.56])], t[0] * 0.36, left[0] * 0.22, Z * 0.56, "zinc", 0.012)
            m.boxes([np.array([*c[:2], z + 1.33])], t[0] * 0.40, left[0] * 0.27, Z * 0.025, "zinc", 0.01)
            m.boxes([np.array([*(c - left[0] * sg * 0.225)[:2], z + 0.98])], t[0] * 0.05, left[0] * 0.006, Z * 0.05, "sign")
            k = c + t[0] * e.way * 1.3
            plate(m, np.array([*k[:2], z]), t[0], -left[0] * sg, 0.26, 0.34, 0, 1.55, stripes=True)
    if q.there("trough", e.i) and e.kind not in ("rock",):
        a, b = max(e.front, fr) + 0.2, max(e.front, fr) + 16.0
        v = np.arange(a, b, 1.0)
        u = e.along(v)
        ok = (u > -30.0) & (u < s.length + 30.0)
        p, _d, n = s.at(u[ok])
        t, left = B.flat(p, n)
        l, _rr = s.edges(u[ok])
        y = l + 2.66                                          # (inside the row of an overhead line's posts)
        o = p + left * y[:, None] + Z * (-s.sec.down)
        if q.free(o[:, :2], CLEAR).all():
            j = r.normal(size=len(o)) * 0.006
            m.boxes(o + Z * 0.02, t * 0.499, left * 0.17, Z * 0.09, "concrete")
            m.boxes(o + left * j[:, None] + Z * 0.132, t * 0.488, left * 0.185, Z * 0.024, "concrete", 0.006)
    # ivy on old walls, hanging from the edge or climbing beside the opening
    if q.there("ivy", e.i) and q.care != "fresh" and e.kind in ("stone", "brick", "rock", "wings"):
        for k in range(1 + (q.level > 0) + (q.level > 1)):
            sg = 1.0 if (k + e.i) % 2 else -1.0
            y = (e.E if sg > 0 else e.W) + sg * r.uniform(1.0, 2.4)
            lift = 0.10 if e.kind != "rock" else 0.55
            ivy(m, e.put(y, e.T - 0.35 - max(abs(y - (e.E if sg > 0 else e.W)) - s.wall - RW.PORTAL, 0.0) / RW.SHOULDER, fr + lift), e.left, Z, e.t, r.uniform(0.8, 1.7), r.uniform(1.4, 3.2), r, hang=True)
    # paint others left, where one can stand
    if not s.work.clean and q.care != "fresh" and q.there("marks", e.i) and flanked and e.kind in ("wings", "ramp", "cover"):
        sg = 1.0 if r.random() < 0.5 else -1.0
        for d in ((0.45 * e.front,) if e.kind != "ramp" else (0.25 * e.front, 0.5 * e.front, 0.7 * e.front)[: 1 + q.level]):
            u = e.along(d)
            p, _d, n = s.at(np.array([u]))
            t, left = B.flat(p, n)
            l, rr = (float(v[0]) for v in s.edges(np.array([u])))
            top = float(T.side_top(e, np.array([d]), sg, s.crown)[0])
            h = min(top - e.f - 0.4, r.uniform(1.0, 1.7))
            if h > 0.6:
                marks(m, p[0] + left[0] * ((l + s.beside - 0.004) if sg > 0 else (rr - s.beside + 0.004)) + Z * (e.f + 0.12), t[0], -left[0] * sg, r.uniform(1.8, 2.9), h, r)
            sg = -sg
    # green over the mouth and on the slopes beside the track
    if q.there("bushes", e.i):
        n = max(2, int(round(r.uniform(5, 9) * q.much)))
        y = r.uniform(e.W - 6.0, e.E + 6.0, n)
        P = np.array([e.put(a, 0.0, -b)[:2] for a, b in zip(y, r.uniform(1.0, 6.0, n))])
        for c in P:
            z = float(q.h([c])[0])
            if z > e.o[2] + s.crown + 0.8:
                bush(m, np.array([*c, z]), r.uniform(0.45, 1.3), r, 0.25 * r.random())
        x = r.uniform(max(e.front, 1.0) * 0.6 + 1.0, e.front + 15.0, n)
        side_ = np.where(r.random(n) < 0.5, 1.0, -1.0)
        p, _d, nn = s.at(e.along(x))
        l, rr = s.edges(e.along(x))
        y = np.where(side_ > 0, l + side + 1.6, rr - side - 1.6) + side_ * r.uniform(0.0, 6.0, n)
        P = p[:, :2] + nn * y[:, None]
        ok = q.free(P, 4.3)
        for c in P[ok]:
            bush(m, np.array([*c, float(q.h([c])[0])]), r.uniform(0.4, 1.1), r, 0.25 * r.random())
    if q.there("net", e.i) and e.kind in ("rock", "gallery", "stone"):
        _catch_net(q, e, r)
    if q.there("stones", e.i) and e.kind not in ("ramp", "gallery"):
        n = int(22 * q.much)
        x, side_ = r.uniform(max(e.front, fr) + 0.4, e.front + 14.0, n), np.where(r.random(n) < 0.5, 1.0, -1.0)
        p, _d, nn = s.at(e.along(x))
        l, rr = s.edges(e.along(x))
        y = np.where(side_ > 0, l + s.half, rr - s.half) + side_ * r.uniform(0.1, 1.4, n)
        P = p[:, :2] + nn * y[:, None]
        P = P[q.free(P, 3.45)]
        stones(m, np.column_stack([P, q.h(P)]), r.uniform(0.05, 0.19, len(P)), r)


def _catch_net(q, e, r):
    """Steel posts with a net across the slope over the mouth: it catches stones that come down."""
    m = q.m
    y = np.arange(e.W - 5.0, e.E + 5.01, 3.6)
    P = np.array([e.put(v, 0.0, -1.6)[:2] for v in y])
    z = q.h(P)
    ok = z > e.o[2] + e.T + 0.2
    if ok.sum() < 3:
        return
    o = np.column_stack([P, z])[ok]
    top = o + e.t * 0.55 + Z * 1.75
    m.bars(o - Z * 0.5 - e.t * 0.14, top, i_beam(0.10, 0.12, 0.010, 0.007), e.left, "zinc")
    m.bars(top, o - e.t * 2.4 + Z * (q.h((o - e.t * 2.4)[:, :2]) - o[:, 2])[:, None], tube(0.012, 6), Z, "zinc")
    f = np.linspace(0.06, 1.0, 14)
    for w in f:
        x = o + (top - o) * w
        m.bars(x[:-1], x[1:], tube(0.0035 if w < 1.0 else 0.010, 6), Z, "zinc")
    k = np.linspace(0.0, len(o) - 1.0, int(np.linalg.norm(o[-1] - o[0]) / 0.14))
    a, b = (np.stack([np.interp(k, np.arange(len(o)), v[:, i]) for i in range(3)], 1) for v in (o, top))
    m.bars(a + Z * 0.05, b, tube(0.0035, 6), e.left, "zinc")
