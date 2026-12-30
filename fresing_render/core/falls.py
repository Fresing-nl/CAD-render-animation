"""Falling water (task 0850a): the waterfall, the weir and the rapid where a river drops. No Blender. The hand-over note
is ``tasks/0850/FALLS-API.md``.

``core/water.py`` lists where a river's water falls steeply (``water.Fall``). The user picks per place what stands there
(``Choice``: kind, how much water, stones, mist, gate, a number for the rocks, Simple / Detailed) – **only that is
saved**. ``match`` finds each choice's place again after the river, its levels or the ground changed. ``build`` works
everything else out: rocks or concrete, the water's surface, the drops.

**No simulation.** Every drop is a thrown body: where and how fast it leaves, when it lands, what splashes off – worked
out once in NumPy. ``blender/maker_falls.py`` plays them from the time alone with nodes. Each point has a period of its
own, and a slow field of place and time (``gate`` in the nodes) lets it through or not: ropes and holes that change and
never repeat. The unbroken water is a surface that reads the same field, so its holes are the drops' holes.

**The fall's own frame:** x downstream, y across (left +), z up; the origin on the river's middle line at the drop, at
the height of the **lower** water. Metres, seconds. The same ``seed`` gives the same rocks.
"""

from __future__ import annotations

import dataclasses
import json
import math
from dataclasses import dataclass, field

import numpy as np

G = 9.81
KINDS = ("waterfall", "weir", "rapid")
DETAILS = ("simple", "full")
LOW = 0.8                # m: a drop lower than this is a rapid, never a small waterfall
HEIGHT = (0.3, 10.0)     # m: made for these drops …
WIDTH = (1.0, 30.0)      # m: … and rivers this wide; outside, the nearest is drawn and ``words`` says so
NEAR = 4.0               # a choice finds its place again within this many river widths (at least 15 m)
VERSION = 2              # raise it when a shape changes: every fall is worked out again
STEEP = 0.9              # a high weir's slope: 1 up to this many along (a low one 1 : 1.5)
SLOPE = 30.0             # m: at most this much of a long slope is drawn as white water
UP_SHARE, DOWN_SHARE = 0.38, 0.62      # two drops share the river between them: this much of it belongs to the lower / upper one
OVER = 0.5               # m: the water's mesh reaches this far past the river's width, under its banks
BAY = 6.0                # m: a wide weir with a gate gets a pier at least this often


class FallError(ValueError):
    """A refusal in plain words."""


# ------------------------------------------------------------------------------------------------------ the choices

@dataclass
class Choice:
    """What the user picked for one place. ``river`` + ``row`` (the river's first point, each of its drops, its last point,
    when the fall was last seen: world x, y in m) + ``k`` (which of those drops it is) find the place again; the rest is
    what it looks like."""
    river: str
    kind: str = "waterfall"
    water: float = 1.0         # how much water: 0.3 … 2 x the river's own
    detail: str = "full"       # "full" = Detailed, "simple" = Simple
    stones: float = 1.0        # 0 … 2: stones in the lip, at the foot and on the banks
    mist: float = 1.0          # 0 … 2
    gate: float = -1.0         # a weir's gate: -1 none, 0 shut … 1 open
    seed: int = 1              # the same number, the same rocks
    k: int = 0
    row: tuple = ()
    id: str = "fall 1"

    def check(self) -> "Choice":
        if self.kind not in KINDS:
            raise FallError(f"'{self.kind}' is not a kind of fall: waterfall, weir or rapid")
        if self.detail not in DETAILS:
            raise FallError(f"'{self.detail}' is not a level of detail: simple or full")
        for name, lo, hi, what in (("water", 0.3, 2.0, "How much water"), ("stones", 0.0, 2.0, "Stones"),
                                   ("mist", 0.0, 2.0, "Mist"), ("gate", -1.0, 1.0, "The gate")):
            try:
                v = float(getattr(self, name))
            except (TypeError, ValueError):
                v = math.nan
            if not lo - 1e-6 <= v <= hi + 1e-6:
                raise FallError(f"{what} must be a number from {lo:g} to {hi:g}")
            setattr(self, name, round(min(max(v, lo), hi), 4))
        if self.gate < 0:
            self.gate = -1.0
        try:
            self.seed = int(self.seed) % 100000
            self.k = int(self.k)
            self.row = tuple((float(x), float(y)) for x, y in self.row)
        except (TypeError, ValueError, OverflowError):
            raise FallError("This fall's place is damaged") from None
        if not all(math.isfinite(v) for q in self.row for v in q) or self.row and not 0 <= self.k < len(self.row) - 2:
            raise FallError("This fall's place is damaged")
        self.river, self.id = str(self.river), str(self.id)
        return self

    def look(self) -> tuple:
        """What its shapes depend on (not where it stands)."""
        return (self.kind, self.water, self.detail, self.stones, self.mist, self.gate, self.seed)


def to_text(choices) -> str:
    return json.dumps([dataclasses.asdict(c) for c in choices], sort_keys=True)


def from_text(text) -> list:
    """The choices back; a damaged or unknown row is left out (a river without its fall still opens)."""
    try:
        rows = json.loads(text or "[]")
    except (TypeError, ValueError, RecursionError):
        return []
    names = {f.name for f in dataclasses.fields(Choice)}
    out = []
    for r in rows if isinstance(rows, list) else []:
        try:
            c = Choice(**{k: v for k, v in r.items() if k in names}).check()
        except (FallError, TypeError, AttributeError):
            continue
        if any(o.id == c.id for o in out):
            c.id = new_id(out)
        out.append(c)
    return out


def new_id(choices) -> str:
    have = {c.id for c in choices}
    return next(f"fall {i}" for i in range(1, len(have) + 2) if f"fall {i}" not in have)


def propose(fall) -> str:
    """The kind the app proposes for a place (it never adds one by itself)."""
    return "rapid" if fall.height < LOW or is_slope(fall.height, fall.length) else "waterfall"


def is_slope(height: float, length: float) -> bool:
    """The river runs down a slope here, not over a step."""
    return length > max(1.6, 0.5 * height)


def kind_drawn(choice, height: float, length: float = 0.0) -> str:
    """A waterfall lower than ``LOW`` is drawn as a rapid, and so is all that lies on a long slope."""
    return "rapid" if choice.kind == "waterfall" and height < LOW or is_slope(height, length) else choice.kind


def _same(old, new, near: float) -> dict:
    """{index in ``old``: index in ``new``}: the same drops along a river, never crossing. Each pair costs its distance,
    each drop left alone half of ``near`` – so a drop that is gone does not hand its fall to its neighbour."""
    n, m = len(old), len(new)
    cost = np.zeros((n + 1, m + 1))
    cost[:, 0], cost[0, :] = np.arange(n + 1) * near / 2, np.arange(m + 1) * near / 2
    for i in range(n):
        for j in range(m):
            cost[i + 1, j + 1] = min(cost[i, j] + math.dist(old[i], new[j]), cost[i, j + 1] + near / 2, cost[i + 1, j] + near / 2)
    out, i, j = {}, n, m
    while i and j:
        if cost[i, j] == cost[i - 1, j - 1] + math.dist(old[i - 1], new[j - 1]):
            i, j = i - 1, j - 1
            out[i] = j
        elif cost[i, j] == cost[i - 1, j] + near / 2:
            i -= 1
        else:
            j -= 1
    return out


def match(choices, falls, ends=None) -> dict:
    """{index of a choice: its ``water.Fall`` now}. A choice whose place is gone (its level dragged away) has none: it
    waits and comes back with the place. ``ends`` = {river id: (its first point, its last)}: a river moved as a whole
    takes its falls along, however far."""
    want = []
    for i, c in enumerate(choices):
        fs = sorted((f for f in falls if f.river == c.river), key=lambda f: f.s)
        if not fs or not c.row:
            continue
        new, old = [(f.x, f.y) for f in fs], list(c.row[1:-1])
        near = max(NEAR * fs[0].width, 15.0)
        e = (ends or {}).get(c.river)
        if e is not None:
            by = [(q[0] - p[0], q[1] - p[1]) for p, q in zip((c.row[0], c.row[-1]), e)]
            if math.dist(*by) < 0.05:
                old = [(x + by[0][0], y + by[0][1]) for x, y in old]
        same = _same(old, new, near)
        if not same and len(old) == len(new):                  # each of them moved far, none came or went
            same = {k: k for k in range(len(new))}
        if c.k in same:
            want.append((math.dist(old[c.k], new[same[c.k]]), i, fs[same[c.k]]))
    out, taken = {}, set()
    for _d, i, f in sorted(want, key=lambda w: w[:2]):
        if id(f) not in taken:
            taken.add(id(f))
            out[i] = f
    return out


def place(choice, falls, fall, ends=None) -> Choice:
    """The choice with its place as it is now."""
    fs = sorted((f for f in falls if f.river == fall.river), key=lambda f: f.s)
    e = (ends or {}).get(fall.river, ((fs[0].x, fs[0].y), (fs[-1].x, fs[-1].y)))
    row = tuple((round(float(x), 3), round(float(y), 3)) for x, y in (e[0], *((f.x, f.y) for f in fs), e[1]))
    return dataclasses.replace(choice, row=row, k=next(i for i, f in enumerate(fs) if f is fall))


def words(choice, fall) -> list:
    """What the page says about a fall, in plain words ([] = nothing to say)."""
    out = []
    if choice.kind == "waterfall" and fall.height < LOW:
        out.append(f"The water drops only {fall.height:.1f} m here: drawn as a rapid")
    elif choice.kind != "rapid" and is_slope(fall.height, fall.length):
        out.append(f"The river runs down a slope of {fall.length:.0f} m here, not over a step: drawn as a rapid. For a "
                   f"{choice.kind}, put two of the river's points close together")
    if fall.height > HEIGHT[1]:
        out.append(f"The water drops {fall.height:.1f} m: a fall looks right up to {HEIGHT[1]:.0f} m")
    if fall.width > WIDTH[1]:
        out.append(f"The river is {fall.width:.0f} m wide: a fall looks right up to {WIDTH[1]:.0f} m")
    if fall.width < WIDTH[0]:
        out.append(f"The river is only {fall.width:.1f} m wide: a fall needs at least {WIDTH[0]:.0f} m")
    return out


# ------------------------------------------------------------------------------------------------------ small maths

def sstep(a, b, x):
    t = np.clip((np.asarray(x, np.float32) - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


_TABLES: dict = {}


def _table(seed: int):
    got = _TABLES.get(seed)
    if got is None:
        rng = np.random.default_rng(seed + 7919)
        p = rng.permutation(256).astype(np.int32)
        g = rng.normal(size=(256, 3))
        g /= np.linalg.norm(g, axis=1)[:, None]
        if len(_TABLES) > 400:
            _TABLES.clear()
        got = _TABLES[seed] = (np.concatenate([p, p]), g.astype(np.float32))
    return got


def perlin(x, y, z=0.0, seed: int = 0) -> np.ndarray:
    """Gradient noise, about -1 … 1 (float32)."""
    x, y, z = np.broadcast_arrays(np.asarray(x, np.float32), np.asarray(y, np.float32), np.asarray(z, np.float32))
    p, g = _table(int(seed))
    fx, fy, fz = np.floor(x), np.floor(y), np.floor(z)
    i, j, k = (f.astype(np.int64).astype(np.int32) & 255 for f in (fx, fy, fz))
    fx, fy, fz = x - fx, y - fy, z - fz
    u, v, w = (f * f * f * (f * (f * 6 - 15) + 10) for f in (fx, fy, fz))
    out = 0.0
    for a in (0, 1):
        ia = p[(i + a) & 255]
        for b in (0, 1):
            ib = p[(ia + ((j + b) & 255)) & 255]
            for c in (0, 1):
                q = g[p[(ib + ((k + c) & 255)) & 255]]
                d = q[..., 0] * (fx - a) + q[..., 1] * (fy - b) + q[..., 2] * (fz - c)
                out = out + d * ((u if a else 1 - u) * (v if b else 1 - v) * (w if c else 1 - w))
    return np.asarray(out * 1.6, np.float32)


def fbm(x, y, z=0.0, octaves=4, seed=0, gain=0.5) -> np.ndarray:
    s, a, f = 0.0, 1.0, 1.0
    for o in range(octaves):
        s = s + a * perlin(np.asarray(x) * f, np.asarray(y) * f, np.asarray(z) * f, seed + o)
        a, f = a * gain, f * 2.0
    return s


def _grid_faces(nr: int, nc: int) -> np.ndarray:
    """Quads of a grid of nr rows (x) and nc columns (y), counter-clockwise from above when rows run along +x and
    columns along +y."""
    a = np.arange(nr * nc, dtype=np.int32).reshape(nr, nc)
    return np.stack([a[:-1, :-1], a[1:, :-1], a[1:, 1:], a[:-1, 1:]], -1).reshape(-1, 4)


def _blur(u: np.ndarray, sig: float, axis: int) -> np.ndarray:
    """Gaussian blur along an axis, ``sig`` in cells, edges repeated."""
    k = int(max(math.ceil(3 * sig), 1))
    g = np.exp(-0.5 * (np.arange(-k, k + 1) / max(sig, 1e-3)) ** 2)
    g = (g / g.sum()).astype(np.float32)
    v = np.moveaxis(np.asarray(u, np.float32), axis, 0)
    v = np.concatenate([np.repeat(v[:1], k, 0), v, np.repeat(v[-1:], k, 0)])
    out = np.zeros_like(v[2 * k:])
    n = len(out)
    for i, w in enumerate(g):
        out += w * v[i:i + n]
    return np.moveaxis(out, 0, axis)


def _spacing(x0, x1, near, far, fine_to) -> np.ndarray:
    """Places from x0 to x1: ``near`` apart up to ``fine_to``, then growing to ``far``."""
    out, x, d = [x0], x0, near
    while x < x1 and len(out) < 4000:
        if x > fine_to:
            d = min(d * 1.03, far)
        x += d
        out.append(x)
    out = np.asarray(out)
    return x0 + (out - x0) * (x1 - x0) / (out[-1] - x0)


# ------------------------------------------------------------------------------------------------------ the site

@dataclass
class Site:
    """The numbers of one place, in the fall's own frame. ``ground(x, y)`` = the terrain's height there."""
    kind: str
    height: float
    width: float
    depth: float
    ground: object
    speed: float = 1.0         # m/s: the river's mean speed above the drop (Manning)
    length: float = 0.0        # m: how long the river's steep reach is (0 = a step)
    up: float = 6.0            # m: free river above (to the next drop above) …
    down: float = 60.0         # … and below
    step: float = 0.5          # m: the terrain's grid
    lake: bool = False         # it falls into still water
    water: float = 1.0
    detail: str = "full"
    stones: float = 1.0
    mist: float = 1.0
    gate: float = -1.0
    seed: int = 1
    reach: tuple = (0.0, 0.0)  # m: the steep reach's start and end along the river …
    level: object = None       # … and the river's surface there, ``level(x)`` over the lower water (a slope's own)
    inside: object = None      # ``inside(x, y)``: on the terrain (None: everywhere)
    drift: float = 0.0         # m/s: what drifts on the calm river (0: ``speed``)
    lo: float | None = None    # x where its water may begin at the earliest …
    hi: float | None = None    # … and must end at the latest (None: a share of ``up`` / ``down``)
    joins: bool = False        # another fall's water begins where this one's must end
    carry: dict | None = None  # the water it takes over from the fall above (that one's ``Made.tail``)

    def __post_init__(self):
        self.height = float(min(max(self.height, 0.15), HEIGHT[1] * 2))
        self.width = float(min(max(self.width, 0.5), WIDTH[1] * 2))
        self.hw = self.width / 2
        self.simple = self.detail == "simple"
        self.slope = self.kind == "rapid" and self.level is not None and is_slope(self.height, self.length)
        self.open = 1.0 if self.gate < 0 or self.kind != "weir" else float(self.gate)
        self.flow = self.water * max(self.open, 0.0)
        # flow per metre of width: the parabola's mean depth x the speed
        self.q = min(max(self.speed, 0.6), 2.0) * 2 / 3 * self.depth * max(self.flow, 0.02)
        self.fall_time = math.sqrt(2 * self.height / G)
        self.drift = float(np.clip(self.drift or self.speed, 0.3, 2.5))
        self.lo = -max(UP_SHARE * self.up, 0.3) if self.lo is None else float(min(self.lo, -0.05))
        self.hi = max(DOWN_SHARE * self.down, 0.8) if self.hi is None else float(max(self.hi, 0.5))
        self.big = float(np.clip((self.width * self.height / 10.0) ** 0.28, 0.75, 2.4))       # everything's scale


@dataclass
class Made:
    """What ``build`` gives. ``solids``: {name: mesh dict} – "rock", "concrete", "steel"; ``water``: mesh dicts of the
    unbroken water; ``points``: {"drops" | "splash" | "mist": point dict}. A mesh dict: V (n, 3), F (m, 4 or 3), and
    per-point attributes by name. ``cut`` = (x0, x1, half width): where its water begins and ends; the river's own mesh is
    left out between the ``edge`` stations (x, half width). ``straight`` = (x, x): between these it stands in the fall's own
    frame, beyond them it follows the river's bends. ``tail`` = the water as it is where the next fall takes it over."""
    solids: dict = field(default_factory=dict)
    water: dict = field(default_factory=dict)
    points: dict = field(default_factory=dict)
    cut: tuple = (0.0, 0.0, 0.0)
    edge: tuple = ()
    straight: tuple = (-1.0, 1.0)
    tail: dict | None = None
    numbers: dict = field(default_factory=dict)
    level: object = None       # a slope: the river's surface along x that the water was made on


# ------------------------------------------------------------------------------------------------------ stones

_ICO: dict = {}


def _ico(sub: int):
    """An icosphere of radius 1: (points, triangles)."""
    if sub in _ICO:
        return _ICO[sub]
    if sub == 0:
        t = (1 + 5 ** 0.5) / 2
        V = np.array([(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t),
                      (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)], float)
        F = np.array([(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2),
                      (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5),
                      (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)], np.int64)
    else:
        V, F = _ico(sub - 1)
        n = len(V)
        E = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1)
        U, inv = np.unique(E[:, 0] * n + E[:, 1], return_inverse=True)
        V = np.concatenate([V, (V[U // n] + V[U % n]) / 2])
        a, b, c = (n + inv.reshape(3, -1))
        F = np.concatenate([np.stack([F[:, 0], a, c], 1), np.stack([F[:, 1], b, a], 1), np.stack([F[:, 2], c, b], 1),
                            np.stack([a, b, c], 1)])
    V = V / np.linalg.norm(V, axis=1)[:, None]
    _ICO[sub] = (V, F)
    return V, F


_SHAPES: dict = {}
BLOCKS = 9          # shapes 0 … 8 are worn boulders, 9 … 17 blocks


def _boulder(i: int, sub: int):
    """Broken stone ``i``: a ball cut by planes, its edges worn, a rough skin (radius about 1)."""
    key = (i, sub)
    if key not in _SHAPES:
        rng = np.random.default_rng(900 + i)
        D, F = _ico(sub)
        n = rng.normal(size=(13, 3))
        k = 14
        if i >= BLOCKS:                                        # a block broken out of the ledge: few faces, sharper edges
            n = np.concatenate([np.concatenate([np.eye(3), -np.eye(3)]) + rng.normal(0, 0.24, (6, 3)), rng.normal(size=(4, 3))])
            k = 26
        n /= np.linalg.norm(n, axis=1)[:, None]
        d = rng.uniform(0.62, 1.0, len(n))
        c = np.maximum(D @ n.T, 1e-3) / d
        r = 1.0 / (np.sum(c ** k, 1) + 1.0) ** (1 / k)
        o = rng.uniform(0, 90, 3)
        V = D * r[:, None]
        q = V * 1.7 + o
        V = V * (1 + 0.10 * fbm(q[:, 0], q[:, 1], q[:, 2], 4, 11 + i) + 0.03 * fbm(q[:, 0] * 5, q[:, 1] * 5, q[:, 2] * 5, 2, 40 + i))[:, None]
        _SHAPES[key] = (V.astype(np.float32), F)
    return _SHAPES[key]


@dataclass
class Stone:
    x: float
    y: float
    z: float
    r: float
    squash: float
    turn: float
    shape: int
    part: str          # "lip", "foot", "bank"
    long: float = 1.0  # longer along its own x


def _stone_mesh(stones, simple: bool, inside=None):
    Vs, Fs, off = [], [], 0
    if inside is not None:                                    # none floats beside the terrain
        stones = [s for s in stones if bool(inside(s.x, s.y))]
    for s in stones:
        V, F = _boulder(s.shape, 4 if s.r > (0.5 if simple else 0.32) else 3)
        c, d = math.cos(s.turn), math.sin(s.turn)
        P = V * (s.r * s.long, s.r * (0.72 + 0.28 * ((s.shape * 0.37) % 1)), s.r * s.squash)
        P = np.stack([P[:, 0] * c - P[:, 1] * d + s.x, P[:, 0] * d + P[:, 1] * c + s.y, P[:, 2] + s.z], 1)
        Vs.append(P)
        Fs.append(F + off)
        off += len(P)
    if not Vs:
        return np.zeros((0, 3), np.float32), np.zeros((0, 3), np.int64)
    return np.concatenate(Vs), np.concatenate(Fs)


# ------------------------------------------------------------------------------------------------------ the lip

def _tabled(fn):
    """A function of the place across, for many drops read from a table every few mm (a million noises are slow)."""
    def at(self, a):
        a = np.asarray(a, np.float32)
        if a.size < 20000:
            return fn(self, a)
        if fn.__name__ not in self.tables:
            g = np.linspace(-1.1 * self.st.hw - 0.2, 1.1 * self.st.hw + 0.2, max(int(self.st.hw / 0.002), 4000))
            v = fn(self, g)
            self.tables[fn.__name__] = (g, v if isinstance(v, tuple) else (v,), isinstance(v, tuple))
        g, v, many = self.tables[fn.__name__]
        out = tuple(np.interp(a, g, u).astype(np.float32) for u in v)
        return out if many else out[0]
    at.__doc__ = fn.__doc__
    return at


class Lip:
    """The edge the water leaves, along ``a`` (across): the rock's height and place, how much water runs there, how
    fast and which way it goes. ``splits`` = (middle, half width) of what stands in it: stones or a weir's piers."""

    def __init__(self, st: Site, x0: float, splits):
        self.st, self.x0, self.splits = st, x0, splits
        self.tables: dict = {}
        self.f = 1.0 / st.big ** 0.7                    # a big fall has bigger ropes
        self.o = (st.seed * 7.31) % 97.0
        self.thick = float(np.clip(0.22 * (st.q / 0.5) ** 0.6, 0.05, 0.8))       # m of water over the lip
        # more water in the river: fewer gaps in the curtain
        self.more = float(np.clip(0.30 * math.log(st.q / 0.53), -0.25, 0.40)) + 0.15 * (st.flow - 1)
        self.v0 = max(float(np.clip(1.55 * (st.q / 0.5) ** (1 / 3), 0.8, 3.2)), 1.2 * st.drift)       # m/s it leaves with
        self.feels = float(np.clip(2.0 * self.thick + 3.0 * st.depth, 1.2, 12.0))      # m: so far above, the river feels the edge
        self.up = min(1.6 * self.feels + 1.5, -st.lo)                                  # … and so far its water is drawn here

    @_tabled
    def z(self, a):
        """The rock under the water."""
        a = np.asarray(a, np.float32)
        return (self.st.height - self.thick * 1.15 + self.thick * (0.38 * perlin(a * 0.9 * self.f + self.o, 0.5, 0.5, 5)
                                                                   + 0.2 * perlin(a * 2.7 * self.f, 1.5, self.o, 6)))

    @_tabled
    def x(self, a):
        """How far the edge stands out, by place."""
        a = np.asarray(a, np.float32)
        if self.st.kind == "weir":
            return np.zeros_like(a)
        k = min(self.st.big, 1.6)
        return k * (0.22 * perlin(a * 0.55 * self.f + self.o, 0.3, 0.7, 8) + 0.10 * perlin(a * 1.9 * self.f, 0.3, self.o, 9))

    @_tabled
    def share(self, a):
        """How much water, about 0 … 1.7: thick ropes where the rock is low, thin between, none on a stone."""
        a = np.asarray(a, np.float32)
        st = self.st
        w = np.clip(0.72 + self.more + 1.15 * perlin(a * 1.05 * self.f + self.o, 0.4, 9.1, 61)
                    + 0.42 * perlin(a * 3.1 * self.f, 0.4, self.o, 62), 0.05, 1.75)
        w = w * sstep(st.hw * 1.0, st.hw * 0.90, np.abs(a))
        for c, h in self.splits:
            d = np.abs(a - c)
            w = w * sstep(h * 0.75, h * 1.25, d) * (1 + 0.45 * np.exp(-((d - h * 1.6) / (0.4 * h + 0.05)) ** 2))
        return w

    @_tabled
    def level(self, a):
        """The water's surface at the edge: drawn down, most where little runs."""
        return np.minimum(self.z(a) + self.thick * (0.35 + 0.75 * np.clip(self.share(a), 0, 1.3)), self.st.height - 0.30 * self.thick)

    @_tabled
    def sinks(self, a):
        """m/s downwards at the edge: the surface bends over it, it has no corner there."""
        return self.speeds(a)[0] * (self.st.height - self.level(a)) / (0.30 * self.feels) * sstep(0.0, 0.5, self.up)

    @_tabled
    def tears(self, a):
        """s after the edge when the water turns white: smooth and dark until then, longest where it is thick."""
        a = np.asarray(a, np.float32)
        return (0.045 + 0.085 * np.clip(self.share(a), 0, 1.4) + 0.075 * perlin(a * 1.7 * self.f + self.o, 5.1, 0.4, 65)
                + 0.045 * perlin(a * 5.3 * self.f, 5.1, self.o, 66)).clip(0.02, 0.30) * min(self.st.big, 1.7) * min(1.0, 0.4 + 0.3 * self.st.height)

    @_tabled
    def comes_from(self, a):
        """Where across the calm river the water at ``a`` comes from: it draws together towards the gaps."""
        g = np.linspace(-self.st.hw, self.st.hw, 400)
        w = 0.45 + np.clip(self.share(g), 0, 1.6)
        w = _blur(w[:, None], 6.0, 0)[:, 0]
        q = np.concatenate([[0], np.cumsum(0.5 * (w[1:] + w[:-1]))])
        return np.interp(np.asarray(a, np.float32), g, -self.st.hw + 2 * self.st.hw * q / q[-1]).astype(np.float32)

    @_tabled
    def speeds(self, a):
        """(out, sideways) m/s: towards the thick places, and together again below a stone."""
        a = np.asarray(a, np.float32)
        e = 0.06
        s = self.share(a)
        vs = self.v0 * (1 + 0.30 * perlin(a * 0.8 * self.f + 4.0, self.o, 0.2, 63) + 0.20 * (np.clip(s, 0, 1.4) - 0.7))
        va = np.clip((self.share(a + e) - self.share(a - e)) / (2 * e) * 0.16, -0.55, 0.55)
        va = va + 0.22 * perlin(a * 1.1 * self.f, 3.2, self.o, 64)
        for c, h in self.splits:
            d = a - c
            va = va - 0.5 * np.sign(d) * np.exp(-((np.abs(d) - h) / 0.22) ** 2) * (np.abs(d) > h * 0.6)
        return np.maximum(vs, 0.4 * self.v0), va


def _splits(st: Site, rng) -> list:
    """Stones in the lip: the river's width shared out, one here and there."""
    n = int(round(st.width * 0.60 / st.big ** 0.8 * st.stones))
    if st.width < 1.6 or n <= 0:
        return []
    out = []
    cell = 2 * st.hw * 0.86 / n
    for i in range(n):
        h = float(rng.uniform(0.22, 0.42)) * st.big * min(1.0, st.width / 3.5)
        c = -st.hw * 0.86 + (i + float(rng.uniform(0.25, 0.75))) * cell
        if rng.uniform() < 0.35 and n > 4:                   # a wide lip: no row of stones at even steps
            continue
        out.append((c, min(h, 0.3 * cell)))
    return out


# ------------------------------------------------------------------------------------------------------ the rock

def _bank_run(st: Site) -> float:
    return float(np.clip(1.3 + 0.55 * st.height, 1.5, 5.0))


def _where(st: Site) -> float:
    """x of the lip: just past where the terrain starts to fall (its grid cannot step on one spot)."""
    s = np.linspace(-1.5 * st.step, 3 * st.step + min(st.length, 3.0) + 1.0, 80)
    a = np.linspace(-0.4 * st.hw, 0.4 * st.hw, 7)
    h = st.ground(np.repeat(s, 7), np.tile(a, len(s))).reshape(-1, 7).mean(1)
    gone = np.flatnonzero(h < st.height - st.depth - 0.4 * st.height)
    x = float(s[gone[0]]) if len(gone) else 0.5
    return float(np.clip(x + 0.15, 0.15, 1.5))


def _rock_wall(st: Site, lip: Lip, run: float = 0.0):
    """The rock under and beside the water: the bed above the lip, the lip, a broken face with ledges, both banks.
    ``run`` > 0: the face leans (a rapid). It covers the terrain's own slope everywhere it stands, and its two ends go
    into the banks. (V, F)."""
    side = _bank_run(st)
    A = st.hw + side
    na = int(np.clip(2 * A / (0.045 if st.simple else 0.032), 120, 230 if st.simple else 400))
    nb = 26 if st.simple else 40
    nf = int(np.clip(st.height / (0.03 if not st.simple else 0.045) + run / 0.06, 60, 130 if st.simple else 230))
    a = np.linspace(-A, A, na)
    o = lip.o
    top_w = st.height
    # the ground above and below, across
    g_up = st.ground(np.full(na, -1.2 * st.step - 0.6), a)
    g_dn = st.ground(np.full(na, lip.x0 + run + st.length + 1.5 * st.step + 0.6), a)
    end = sstep(A - 0.9, A, np.abs(a))                       # 1 at the two ends: under the ground
    bank = sstep(st.hw * 0.93, st.hw * 0.93 + 0.30 + 0.12 * min(st.hw, 4), np.abs(a))
    rough = perlin(a * 0.9, 2.2, o, 21)
    shoulder = np.maximum(top_w + 0.28 + 0.16 * rough * min(st.big, 1.5), g_up + 0.10 + 0.22 * rough)
    top = lip.z(a) * (1 - bank) + shoulder * bank - end * (0.75 + np.maximum(shoulder - g_up, 0.0))
    foot = np.minimum(g_dn, -0.75 * st.depth) - 0.45
    foot = np.minimum(foot, top - 0.2)
    sl = lip.x0 + lip.x(a) + 0.22 * bank
    V = np.zeros((nb + nf, na, 3), np.float32)
    back = 1.4 + 1.2 * st.step
    for j in range(nb):
        f = j / (nb - 1)
        x = -back + f * (sl + back)
        V[j] = np.stack([x, a, top - (0.10 + 0.30 * bank) * (1 - f)], 1)
    # where the terrain still stands at each height: the face goes round it
    xs = np.linspace(0.0, lip.x0 + run + st.length + 2.5 * st.step + 1.0, 70)
    H = st.ground(np.repeat(xs, na), np.tile(a, len(xs))).reshape(len(xs), na)
    H = np.maximum.accumulate(H[::-1])[::-1]
    f = (np.arange(nf) + 1)[:, None] / nf
    z = top + f * (foot - top)
    drop = np.clip((top - z) / max(st.height, 0.3), 0, 1.6)
    led = 0.0
    scale = min(st.big, 1.8)
    for h, w, sd in ((0.24, 0.10, 31), (0.52, 0.16, 32), (0.80, 0.18, 33)):
        hh = h + 0.12 * perlin(a * 0.8, sd * 1.0, o, sd)
        led = led + scale * w * (0.6 + 0.9 * perlin(a * 0.6, 7.7 + o, sd * 1.0, sd)) * sstep(hh - 0.035, hh + 0.035, drop)
    x = sl - 0.06 * sstep(0, 0.15, drop) + led + run * np.clip(drop, 0, 1)
    low = np.maximum(z, g_dn + 0.12)
    over = np.zeros_like(z)
    for i in range(len(xs)):
        over = np.where(H[i] >= low, xs[i], over)
    x = np.maximum(x, np.minimum(over + 0.10, lip.x0 + run + st.length + 2.5 * st.step + 1.0))
    x = x + bank * (0.30 + 0.16 * rough) * np.minimum(top - z, st.height + 1.0) * (1 - 0.5 * end)          # the banks lean back …
    x = x * (1 - bank) + np.maximum.accumulate(x, 0) * bank                      # … and never hang over
    # its two ends run into the hill: at each height as far back as the ground stands over it (a sheer cliff too)
    xb = np.linspace(-back, xs[-1], 90)
    H = st.ground(np.repeat(xb, na), np.tile(a, len(xb))).reshape(len(xb), na)
    H = np.maximum.accumulate(H[::-1])[::-1]
    into = np.full_like(z, -back)
    for i in range(len(xb)):
        into = np.where(H[i] >= z + 0.35, xb[i], into)
    x = x + (np.minimum(np.maximum(into - 0.15, 0.2 - back), x) - x) * np.clip(end / 0.7, 0, 1)
    V[:nb, :, 0] = -back + (np.arange(nb) / (nb - 1))[:, None] * (x[0] + back)
    V[nb:] = np.stack([x, np.broadcast_to(a, x.shape), z], -1)
    X, Y, Z = V[..., 0].copy(), V[..., 1].copy(), V[..., 2].copy()
    # blocks: joints in the rock, then a rough skin
    s = 1.0 / min(st.big, 1.7)
    q = 3.2 * perlin(Y * 1.1 * s + 0.25 * fbm(Y * 3 * s, Z * 3 * s, o, 2, 45), Z * 1.6 * s, 0.3 + o, 41)
    blk = (np.floor(q) + sstep(0.35, 0.65, q - np.floor(q))) / 2
    d = (0.12 * blk + 0.17 * fbm(X * 1.2 * s, Y * 1.2 * s, Z * 1.6 * s + o, 5, 42, 0.50)) / s + 0.012 * fbm(X * 8, Y * 8, Z * 10, 2, 47)
    amp = np.ones(nb + nf)
    amp[:nb] = np.linspace(0.3, 0.6, nb)
    d = d * (amp[:, None] * (1 - 0.8 * end))
    face = np.zeros(nb + nf)
    face[nb:] = 1.0
    face[nb - 5:nb + 8] = np.linspace(0, 1, 13)
    face = face[:, None]
    calm = 0.35 + 0.65 * bank                              # the bed under the water stays as low as the lip says
    V[..., 0] += np.where(face > 0.5, np.maximum(d, -0.05), d) * face
    V[..., 2] += np.where(bank > 0.5, d, np.minimum(d, 0.04)) * 0.55 * (1 - face) * calm + 0.05 * d
    g = st.ground(V[..., 0].ravel(), V[..., 1].ravel()).reshape(V.shape[:2])                  # its two ends go into the ground
    V[..., 2] += np.minimum(g - 0.35 - V[..., 2], 0.0) * np.clip((end - 0.7) / 0.3, 0, 1)
    return V.reshape(-1, 3), _grid_faces(nb + nf, na)


def _seat(st: Site, stones) -> list:
    """Stones on a bank lie in the ground on their low side too: none hangs out over a slope."""
    t = np.linspace(0, 2 * math.pi, 9)[:8]
    for s in stones:
        if s.part == "bank":
            q = 0.8 * s.r
            low = float(st.ground(s.x + q * np.cos(t), s.y + q * np.sin(t)).min())
            s.z = min(s.z, max(low, -0.5) + 0.15 * s.r * s.squash)       # its widest part at the ground: no undercut
    return stones


def _fall_stones(st: Site, lip: Lip, rng, reach: float, run: float = 0.0) -> list:
    """Stones in the lip, where the water lands, and along both banks."""
    out = []
    for c, h in lip.splits:                                    # the ledge itself, broken: long blocks set in the bed, water over some
        low = rng.uniform() < 0.40
        zl, xl = float(lip.z(c)), lip.x0 + float(lip.x(c))
        squash = float(rng.uniform(0.80, 0.95) if low else rng.uniform(1.0, 1.25))      # most of it in the rock
        wide = float(rng.uniform(1.25, 1.7))                   # across the river: a piece of the ledge, not a ball on it
        r = h * 1.55 / wide
        top = lip.thick * 1.15 + (0.15 if low else float(rng.uniform(0.35, 0.85))) * h           # over the rock
        out.append(Stone(xl - 0.02 * h, c, zl + top - 0.86 * r * squash, r, squash, float(rng.normal(0, 0.22)) + math.pi * (int(rng.integers(0, 2)) + 0.5),
                         BLOCKS + int(rng.integers(0, 9)), "lip", wide))
        for _ in range(int(rng.integers(1, 4))):               # smaller ones wedged beside and behind it
            q = h * float(rng.uniform(0.35, 0.70))
            side = float(rng.choice((-1, 1)))
            y = c + side * h * float(rng.uniform(0.85, 1.35))
            if abs(y) < st.hw - 0.05:
                out.append(Stone(xl - h * float(rng.uniform(0.0, 1.6)), y, float(lip.z(y)) + float(rng.uniform(-0.15, 0.30)) * q, q,
                                 float(rng.uniform(0.55, 0.85)), float(rng.uniform(0, 6.28)), BLOCKS + int(rng.integers(0, 9)), "lip"))
    size = 0.38 * min(st.big, 2.0) * min(1.0, 0.5 + st.width / 8)
    n = int(round((2.0 + st.width * 1.5 / st.big ** 1.1) * st.stones))
    for i in range(n):                                        # shared out across, so no big empty place by chance
        r = float(np.clip(size * rng.lognormal(0, 0.32), 0.12, 1.7))
        a = (-1 + 2 * (i + rng.uniform(0.1, 0.9)) / n) * (st.hw + 0.3)
        x = lip.x0 + run + 0.25 + rng.uniform(0, 1) ** 1.3 * (reach + 1.3 * st.big)
        out.append(Stone(float(x), float(a), -0.10 + 0.14 * r, r, float(rng.uniform(0.62, 0.80)),
                         float(rng.uniform(0, 6.28)), int(rng.integers(0, 18)), "foot", float(rng.uniform(1.0, 1.35))))
    m = int(round((10 + 5 * st.height ** 0.7 + run) * st.stones))          # both water lines below
    for i in range(m):
        side = -1 if i % 2 else 1
        x = lip.x0 + 0.1 + rng.uniform(0, 1) ** 1.4 * (run + 5.0 + 2.2 * st.height)
        y = side * (st.hw + 0.05 + abs(rng.normal(0, 0.5)))
        r = float(np.clip(rng.lognormal(-1.35, 0.5) * min(st.big, 1.7), 0.10, 1.0))
        g = float(st.ground(np.array([x]), np.array([y]))[0])
        out.append(Stone(float(x), float(y), max(g, -0.3) + 0.12 * r, r, float(rng.uniform(0.55, 0.8)),
                         float(rng.uniform(0, 6.28)), int(rng.integers(0, 9)), "bank"))
    for i in range(int(round(6 * st.stones))):                # big ones against the face, beside the water
        side = -1 if i % 2 else 1
        r = float(rng.uniform(0.55, 0.95)) * min(st.big, 2.0) * min(1.0, 0.45 + st.height / 3)
        x = lip.x0 + rng.uniform(0.3, 1.6) * min(st.big, 1.6) * (1 + 0.5 * run)
        y = side * (st.hw + rng.uniform(0.9, 1.6) * max(r, 0.4) + 0.25)
        g = float(st.ground(np.array([x]), np.array([y]))[0])
        out.append(Stone(float(x), float(y), g + 0.15 * r, r, 0.85, float(rng.uniform(0, 6.28)), int(rng.integers(0, 9)), "bank"))
    return _seat(st, out)


class Top:
    """The highest solid thing at (x, y), on a grid: hundreds of thousands of drops tested at once."""

    def __init__(self, st: Site, V, x0, x1, half):
        self.c = float(np.clip(0.05 * st.big, 0.05, 0.10))
        self.x0, self.y0 = x0, -half
        nx, ny = int((x1 - x0) / self.c) + 1, int(2 * half / self.c) + 1
        H = np.full(nx * ny, -50.0, np.float32)
        i = np.round((V[:, 0] - x0) / self.c).astype(int)
        j = np.round((V[:, 1] + half) / self.c).astype(int)
        ok = (i >= 0) & (i < nx) & (j >= 0) & (j < ny)
        np.maximum.at(H, i[ok] * ny + j[ok], V[ok, 2])
        H = H.reshape(nx, ny)
        for _ in range(2):                                    # cells no point fell in: their neighbours' mean
            hole = H < -40
            if not hole.any():
                break
            P = np.pad(H, 1, constant_values=-50.0)
            n = np.stack([P[1 + a:nx + 1 + a, 1 + b:ny + 1 + b] for a in (-1, 0, 1) for b in (-1, 0, 1)])
            good = n > -40
            H = np.where(hole & (good.sum(0) >= 3), np.where(good, n, 0).sum(0) / np.maximum(good.sum(0), 1), H)
        xs, ys = x0 + np.arange(nx) * self.c, -half + np.arange(ny) * self.c
        g = st.ground(np.repeat(xs, ny), np.tile(ys, nx)).reshape(nx, ny)
        self.H = np.maximum(H, g).astype(np.float32)
        B = _blur(_blur(self.H, 1.2, 0), 1.2, 1)
        gx, gy = np.gradient(B, self.c)
        n = np.stack([-gx, -gy, np.ones_like(gx)], -1)
        self.N = (n / np.linalg.norm(n, axis=-1)[..., None]).astype(np.float32)

    def ij(self, x, y):
        return (np.clip(((x - self.x0) / self.c + 0.5).astype(np.int32), 0, self.H.shape[0] - 1),
                np.clip(((y - self.y0) / self.c + 0.5).astype(np.int32), 0, self.H.shape[1] - 1))


def _throw(top: Top, p, v, level: float, tmax: float, steps: int, skip: float = 0.0):
    """Thrown drops until they meet rock or the water at ``level``: (life s, landing place, on rock, landed)."""
    n = len(p)
    life = np.full(n, tmax, np.float32)
    rock, hit = np.zeros(n, bool), np.zeros(n, bool)
    ix = np.arange(n)
    dt = tmax / steps
    for i in range(1, steps + 1):
        t = i * dt
        if t < skip:
            continue
        if not len(ix):
            break
        P, U = p[ix], v[ix]
        z = P[:, 2] + U[:, 2] * t - 0.5 * G * t * t
        h = top.H[top.ij(P[:, 0] + U[:, 0] * t, P[:, 1] + U[:, 1] * t)]
        r = z < h
        got = r | (z < level)
        k = ix[got]
        life[k] = t - 0.5 * dt
        rock[k] = (r & (h > level))[got]
        hit[k] = True
        ix = ix[~got]
    e = p + v * life[:, None]
    e[:, 2] -= 0.5 * G * life ** 2
    return life, e, rock, hit


# ------------------------------------------------------------------------------------------------------ the drops

def _points(p, v, t0, life, rad, ga, delay, th, rng, gravity=1.0, slow=0.0):
    """One kind of points for the nodes: ``fr_v`` speed, ``fr_k`` (birth, life, comes back every … s – each its own),
    ``fr_g`` (place across the lip that lets it through, how long ago that was, its share 0 … 1), ``fr_r`` (radius,
    share of gravity, slowing)."""
    n = len(p)
    one = np.ones(n, np.float32)
    per = np.maximum(life * 1.12, life.max() * rng.uniform(1.02, 1.5, n)) if n else one
    return {"V": np.asarray(p, np.float32), "fr_v": np.asarray(v, np.float32),
            "fr_k": np.stack([t0, life, per], 1).astype(np.float32),
            "fr_g": np.stack([ga * one, delay * one, th * one], 1).astype(np.float32),
            "fr_r": np.stack([rad, gravity * one, slow * one], 1).astype(np.float32)}


def _fall_drops(st: Site, lip: Lip, top: Top, rng, n: int):
    """The falling water's drops: (points, landing dict)."""
    m = int(n * 2.6)
    a = rng.uniform(-st.hw, st.hw, m).astype(np.float32)
    d = lip.share(a)
    a = a[rng.uniform(size=m) * 1.5 < d][:n]
    k = len(a)
    vs, va = lip.speeds(a)
    loose = rng.uniform(size=k) < 0.15                       # a tail of loose drops flies wider
    jw = np.where(loose, 0.30, 0.07)[:, None]
    v = np.stack([vs * (1 + 0.10 * rng.normal(size=k)), va, 0.04 - lip.sinks(a)], 1) + rng.normal(size=(k, 3)) * jw
    th = lip.thick * (0.35 + 0.75 * np.clip(lip.share(a), 0, 1.3))
    p = np.stack([lip.x0 + lip.x(a) + 0.08, a + rng.normal(0, 0.008, k), lip.z(a) + rng.uniform(0.02, 1, k) * th], 1)
    p[:, 2] = np.minimum(p[:, 2], lip.level(a) + 0.02)
    r = np.clip(rng.lognormal(math.log(0.0038), 0.45, k), 0.0016, 0.011) * st.big ** 0.8 * (1.45 if st.simple else 1.0)
    r = np.where(loose, r * 0.8, r)
    tmax = st.fall_time * 1.25 + 0.25
    life, e, rock, hit = _throw(top, p, v, 0.0, tmax, 36, skip=0.05)
    late = (lip.tears(a) * rng.uniform(0.7, 1.9, k)).astype(np.float32)                 # it leaves the smooth water on the way down
    ok = life > late + 0.05                                  # caught on the lip at once: no drop
    a, p, v, r, life, e, rock, hit, late = (q[ok] for q in (a, p, v, r, life, e, rock, hit, late))
    k = len(a)
    t0 = rng.uniform(0, 50, k)
    p1, v1 = p + v * late[:, None], v.copy()
    p1[:, 2] -= 0.5 * G * late ** 2
    v1[:, 2] -= G * late
    pts = _points(p1, v1, t0 + late, life - late, r, a, late, rng.uniform(0, 1, k), rng)
    return pts, dict(a=a, e=e, rock=rock, hit=hit, life=life, v=v, t0=t0)


def _splash(st: Site, top: Top, land: dict, rng, n: int):
    """What is thrown up where the drops land: far off a stone, a low crown off the pool."""
    ok = np.flatnonzero(land["hit"])
    if not len(ok) or n <= 0:
        return None
    w = np.where(land["rock"][ok], 2.6, 1.0)
    i = ok[np.minimum(np.searchsorted(np.cumsum(w) / w.sum(), rng.uniform(size=n)), len(ok) - 1)]
    e, rock = land["e"][i], land["rock"][i]
    vin = land["v"][i].copy()
    vin[:, 2] -= G * land["life"][i]
    nn = top.N[top.ij(e[:, 0], e[:, 1])].copy()
    nn[~rock] = (0, 0, 1)
    sp = np.linalg.norm(vin, axis=1)
    refl = vin - 2 * np.sum(vin * nn, 1)[:, None] * nn
    rnd = rng.normal(size=(n, 3))
    rnd /= np.linalg.norm(rnd, axis=1)[:, None]
    out = 0.30 * refl / sp[:, None] + 0.72 * rnd + 0.60 * nn + np.array([0.20, 0, 0.14])
    out /= np.linalg.norm(out, axis=1)[:, None]
    f = np.where(rock, 0.42, 0.30) * rng.lognormal(-0.25, 0.50, n) * (2.0 / max(st.height, 1.0)) ** 0.25
    v = out * (sp * np.clip(f, 0.03, 0.8))[:, None]
    v[:, 2] = np.where(rock, v[:, 2], np.abs(v[:, 2]))
    fine = np.clip(rng.lognormal(math.log(0.0017), 0.62, n), 0.0006, 0.0075)      # most of it fine, a few big ones
    p = e + nn * 0.02
    v *= np.clip((fine / 0.0024) ** 0.5, 0.45, 1.25)[:, None]              # the air stops the fine ones close to the foot
    r = fine * st.big ** 0.7 * (1.45 if st.simple else 1.0)
    life, _e, _r, _h = _throw(top, p, v, -0.01, 0.55 + 0.35 * st.fall_time, 24, skip=0.04)
    t0 = land["t0"][i] + land["life"][i]
    return _points(p, v, t0, life, r, land["a"][i], land["life"][i], rng.uniform(0, 1, n), rng)


def _stone_spray(st: Site, stones, boil, rng, n: int, surf=None):
    """The river boiling up against the stones it runs into: short spurts on their upstream side."""
    ss = [s for s in stones if s.part == "foot" and s.r > 0.18 and abs(s.y) < st.hw]             # those in the water
    if not ss or n <= 0:
        return None
    w = np.array([s.r * float(boil(np.array([s.x - s.r]), np.array([s.y]))[0]) for s in ss])
    if w.sum() <= 1e-3:
        return None
    n = max(int(n * min(1.0, w.sum() / 0.5)), 1)                 # little white water round them, little spray
    i = rng.choice(len(ss), n, p=w / w.sum())
    S = np.array([(s.x, s.y, s.r) for s in ss])[i]
    th = math.pi + rng.normal(0, 0.75, n)
    p = np.stack([S[:, 0] + np.cos(th) * S[:, 2] * 0.92, S[:, 1] + np.sin(th) * S[:, 2] * 0.85, 0.03 + 0 * th], 1)
    if surf is not None:                                          # on a slope
        p[:, 2] += surf(p[:, 0], p[:, 1])
    up = np.abs(rng.normal(0, 1, n)) * 1.05 * min(st.big, 1.5) + 0.35
    v = np.stack([np.cos(th) * 0.40 + rng.normal(0.25, 0.35, n), np.sin(th) * 0.5 + rng.normal(0, 0.35, n), up], 1)
    life = np.clip(2 * up / G + 0.02, 0.05, 0.9)
    r = np.clip(rng.lognormal(math.log(0.0021), 0.62, n), 0.0007, 0.0090) * (1.45 if st.simple else 1.0)
    return _points(p, v, rng.uniform(0, 50, n), life, r, S[:, 1], 0.4, rng.uniform(0, 1, n), rng)


def _fizz(st: Site, x0, x1, half, boil, rng, n: int):
    """Small drops that hop out of the boiling water."""
    if n <= 0:
        return None
    px, py = rng.uniform(x0, x1, n), rng.uniform(-half, half, n)
    ok = rng.uniform(size=n) * 1.1 < boil(px, py) ** 2
    px, py = px[ok], py[ok]
    c = len(px)
    up = np.abs(rng.normal(0, 1, c)) * 0.62 * min(st.big, 1.5) + 0.2
    v = np.stack([rng.normal(0.35, 0.3, c), rng.normal(0, 0.3, c), up], 1)
    r = np.clip(rng.lognormal(math.log(0.0017), 0.58, c), 0.0006, 0.0060) * (1.45 if st.simple else 1.0)
    p = np.stack([px, py, 0.06 * np.clip(boil(px, py), 0, 1)], 1)
    return _points(p, v, rng.uniform(0, 50, c), np.clip(2 * up / G + 0.03, 0.05, 0.6), r, py, 0.4, rng.uniform(0, 1, c), rng)


def _mist(st: Site, x, y, rng, n: int, size: float, lift: float):
    """Fine mist: few large soft puffs that leave the foot, rise, slow down and thin out."""
    if n <= 0 or not len(x):
        return None
    i = rng.integers(0, len(x), n)
    p = np.stack([x[i], y[i], np.zeros(n)], 1) + rng.normal(0, 0.15, (n, 3)) * (1, 1, 0) + (0, 0, 0.15 * size)
    v = np.stack([rng.normal(0.35, 0.25, n), rng.normal(0, 0.28, n), np.abs(rng.normal(0.34, 0.2, n)) * lift], 1)
    rad = np.clip(rng.lognormal(math.log(0.42), 0.35, n), 0.2, 0.9) * size
    return _points(p, v, rng.uniform(0, 50, n), rng.uniform(1.4, 3.2, n), rad, y[i], 0.0, rng.uniform(0, 1, n), rng,
                   gravity=0.0, slow=1.0)


def _haze(st: Site, x, y, rng, n: int, size: float, up: float):
    """Spray too fine to see as drops: short bursts thrown up where the water lands, falling back and thinning out."""
    if n <= 0 or not len(x):
        return None
    i = rng.integers(0, len(x), n)
    p = np.stack([x[i], y[i], np.full(n, 0.05)], 1) + rng.normal(0, 0.10, (n, 3)) * (1, 1, 0)
    v = np.stack([rng.normal(0.55, 0.45, n), rng.normal(0, 0.40, n), np.abs(rng.normal(0.9, 0.45, n)) * up], 1)
    rad = np.clip(rng.lognormal(math.log(0.27), 0.38, n), 0.12, 0.65) * size
    return _points(p, v, rng.uniform(0, 50, n), rng.uniform(0.55, 1.25, n), rad, y[i], 0.0, rng.uniform(0, 1, n), rng,
                   gravity=0.12, slow=1.0)


def _join(*ps):
    ps = [p for p in ps if p is not None]
    return {k: np.concatenate([p[k] for p in ps]) for k in ps[0]} if ps else None


# ------------------------------------------------------------------------------------------------------ the water

def _field(x, y, U):
    """A function (x, y) -> U bilinear on the grid ``x`` (any spacing) by ``y`` (even)."""
    def at(X, Y):
        fi = np.clip(np.interp(X, x, np.arange(len(x))), 0, len(x) - 1.001)
        fj = np.clip((Y - y[0]) / (y[1] - y[0]), 0, len(y) - 1.001)
        i, j = fi.astype(int), fj.astype(int)
        u, v = fi - i, fj - j
        return (U[i, j] * (1 - u) + U[i + 1, j] * u) * (1 - v) + (U[i, j + 1] * (1 - u) + U[i + 1, j + 1] * u) * v
    return at


def _boil(st: Site, x, y, X, Y, W, spread: float, length: float):
    """How much the water boils (0 … 1.2) on the grid x, y: where ``W`` of water lands at X, Y, and carried on down."""
    c = 0.08 * min(st.big, 1.6)
    gx, gy = np.arange(x[0], x[-1] + c, c), np.arange(y[0], y[-1] + c, c)
    h, _, _ = np.histogram2d(X, Y, bins=(len(gx), len(gy)), range=((gx[0] - c / 2, gx[-1] + c / 2), (gy[0] - c / 2, gy[-1] + c / 2)), weights=W)
    near = _blur(_blur(h, 0.14 * st.big / c, 0), 0.14 * st.big / c, 1)
    far = _blur(_blur(h, spread / c, 0), spread / c, 1)
    trail = far.copy()
    k = 1 - c / length
    for i in range(1, len(gx)):                                       # the river carries it on, a little wider each step
        q = trail[i - 1]
        w = q.copy()
        w[1:-1] = q[1:-1] * 0.7 + 0.15 * (q[2:] + q[:-2])
        trail[i] = np.maximum(trail[i], w * k)
    near = near / max(float(np.quantile(near[near > near.max() * 0.05], 0.7)), 1e-9) if near.max() > 0 else near
    trail = trail / max(float(trail.max()), 1e-9)
    b = np.clip(0.60 * np.clip(near, 0, 1.2) + 0.85 * np.sqrt(trail), 0, 1.2)
    return _field(gx, gy, b.astype(np.float32))


def _ring(stones, X, Y):
    """0 … 1 close round the stones that stand in the water."""
    out = np.zeros_like(X)
    for s in stones:
        if s.part == "lip":
            continue
        d = np.hypot(X - s.x, Y - s.y) - 0.86 * s.r
        out = np.maximum(out, np.exp(-np.maximum(d, 0) / 0.22) * min(s.r / 0.35, 1.0))
    return out


def _surface(x, y, z, gate, along, place, white, tear, rope, heave, age=0.0, ripple=0.0, lanes=0.0):
    """A water mesh on a grid with what the nodes read: ``fr_c`` = (place across the lip that feeds it, travel time x
    ``RATE``, place across the river its pattern keeps), ``fr_w`` = (how white 0 … 1.2, how torn 0 … 1, water there),
    ``fr_h`` = (rope relief m, heave m, age: seconds since the edge, 9 below the fall), ``fr_fall_n`` = how high the flow's own
    small ripples stand (0: the river's alone), ``fr_l`` = how much its foam lies in lanes."""
    n = z.size

    def flat(u):
        return (np.asarray(u, np.float32) * np.ones(z.shape, np.float32)).ravel() if np.ndim(u) != 1 or np.size(u) != n else u
    return {"V": np.stack([flat(x), flat(y), z.ravel()], 1).astype(np.float32), "F": _grid_faces(*z.shape),
            "fr_c": np.stack([flat(gate), flat(along), flat(place)], 1).astype(np.float32),
            "fr_w": np.stack([flat(white), flat(tear[0]), flat(tear[1])], 1).astype(np.float32),
            "fr_h": np.stack([flat(rope), flat(heave), flat(age)], 1).astype(np.float32), "fr_fall_n": flat(ripple).astype(np.float32),
            "fr_l": flat(lanes).astype(np.float32)}


RATE = 4.2       # the flow's pattern: this many noise cells pass a place in a second


def _times(x, v, at: float):
    """Seconds of travel along x at the speeds v, 0 at x = ``at``."""
    tau = np.concatenate([[0], np.cumsum(np.diff(x) / (0.5 * (v[1:] + v[:-1])))])
    return tau - np.interp(at, x, tau)


def _coarse_up(up: float, near: float, far: float) -> np.ndarray:
    """Places from -up to 0, ``near`` apart at the edge and growing to ``far`` away from it."""
    return -_spacing(0.0, up, near, far, 0.6)[::-1]


def _taken_over(st: Site, y, x, start: float, keep: float):
    """The foam and ripples of a fall close above, as they drift into this one's water: (white, ripple, lanes, phase)
    on the grid x, y – at x = ``start`` exactly what that fall has there."""
    c = st.carry
    if c is None:
        return 0.0, 0.0, 0.0, 0.0
    k = np.exp(-np.maximum(np.asarray(x) - start, 0) / keep)
    return (np.interp(y, c["y"], c["white"]) * k, np.interp(y, c["y"], c["ripple"]) * k, c["lanes"], c["along"])


def _sheet(st: Site, lip: Lip, layer: int):
    """The unbroken water: from the calm river over the lip and down, on the drops' own paths; layer 1 = loose veils in
    front. Above the lip it speeds up, sinks and draws together towards the gaps; it bends over the edge smooth and dark
    and tears on the way down, at another height everywhere."""
    na = int(np.clip(st.width / (0.028 if st.simple else 0.017), 60, 260 if st.simple else 520))
    a = np.linspace(-st.hw, st.hw, na)
    vs, va = lip.speeds(a)
    q = lip.share(a)
    lx = lip.x0 + lip.x(a) + 0.08
    zt, sink, on = lip.level(a), lip.sinks(a), lip.tears(a)
    if layer:
        vs = vs * 1.16 + 0.10
    T = st.fall_time * 1.12 + 0.05
    nt = int(np.clip(T / 0.0075, 50, 90 if st.simple else 170))
    tau = np.linspace(0, T, nt)[:, None]
    X = lx + vs * tau
    Y = a + va * tau
    Z = zt - sink * tau - 0.5 * G * tau ** 2
    age = tau * np.ones_like(X)
    along = age * RATE
    Q = q * np.ones_like(X)
    rel = tau / T
    rope = 0.24 * sstep(0.6 * on, on + 0.36, tau) * min(st.big, 1.6)
    white = 1.02 * sstep(0.5 * on, on + 0.26, tau)
    tear = sstep(0.4 * on, on + 0.24, tau) * 0.48 + 0.37 * rel * sstep(0, 0.1, tau)
    rip, lane = 0.8 * np.ones_like(X), np.zeros_like(X)
    far = lip.comes_from(a) * (1 + OVER / st.hw)
    if not layer:
        up = lip.up
        u = _coarse_up(up, 0.035 if st.simple else 0.025, 0.30)[:-1]
        end = sstep(-up, -0.55 * up, u)
        g = (np.exp(u / (0.30 * lip.feels)) * end)[:, None]                        # how far it has sunk
        near, close = ((np.exp(u / (k * lip.feels)) * end)[:, None] for k in (0.10, 0.022))      # one stone is felt less far
        low = st.height - zt
        wide, some = (_blur(low[:, None], max(k * lip.feels / (a[1] - a[0]), 1.0), 0)[:, 0] for k in (0.30, 0.055))
        v = st.drift + (lip.v0 - st.drift) * np.exp(u / (0.45 * lip.feels)) * end        # how fast it runs
        lm = float(np.median(lx))
        t = _times(np.append(u + lm * np.exp(u) * np.clip(1 + u / up, 0, 1), lm), np.append(v, lip.v0), lm)[:-1]
        m = sstep(-min(1.25 * lip.feels, up), 0.0, u)[:, None]
        w, r, lanes, phase = _taken_over(st, far, u[:, None], -up, 0.6 * lip.feels + 1.0)
        U = u[:, None]
        X = np.concatenate([np.minimum(U + lx * np.exp(U) * np.clip(1 + U / up, 0, 1), lx - 0.004), X])
        Y = np.concatenate([far * (1 - m) + a * m, Y])
        Z = np.concatenate([st.height - wide * g - (some - wide) * near - (low - some) * close, Z])
        one = np.ones((len(u), na))
        age = np.concatenate([t[:, None] * one, age])
        if st.carry is not None:                                             # its pattern runs on from the fall above
            along = along + phase - t[0] * RATE
        along = np.concatenate([along[0, 0] + t[:, None] * RATE * one, along])
        Q = np.concatenate([np.where(U < -0.5, 1.0, np.maximum(q, sstep(-0.05, -0.5, U))), Q])
        rope, tear = (np.concatenate([0 * one, k]) for k in (rope, tear))
        white = np.concatenate([w * one, np.maximum(white, (w[-1] if np.ndim(w) else w))])
        rip = np.concatenate([np.maximum(0.8 * sstep(-up, -0.25 * lip.feels, U), r) * one, rip])
        lane = np.concatenate([lanes * sstep(0.0, -0.5 * up, U) * one, lane])
    c1 = np.broadcast_to(a, X.shape)
    return _surface(X, Y, Z.astype(np.float32), c1 + 13.7 * layer, along, np.broadcast_to(far, X.shape) + 13.7 * layer, white,
                    (tear, Q * (0.62 if layer else 1.0)), rope, 0.0, age, rip, lane)


def _pool_grid(st: Site, x0: float, x1: float, half: float, fine_to: float):
    k = (1.5 if st.simple else 1.0) * max(1.0, (half * (fine_to - x0) / 9.0) ** 0.42)
    x = _spacing(x0, x1, 0.032 * k, 0.24 * k, fine_to)
    y = np.linspace(-half, half, int(np.clip(2 * half / (0.034 * k), 40, 420)))
    return x, y


@dataclass
class Out:
    """How the water becomes the river's own again below a fall, along x: its speed, how white, how rippled, how much its
    foam lies in lanes, how high it still heaves; ``rest`` 1 … 0 and ``still`` 1 … 0 (its shape) at the end."""
    end: float
    joins: bool
    speed: object
    white: object
    ripple: object
    lanes: object
    heave: object
    rest: object
    still: object


def _runs_out(st: Site, toe: float, fast: float, amount: float = 1.0) -> Out:
    """Boil, then foam in lanes that drift off, get thinner and close, waves that run out, then the river's own ripples –
    over a length that grows with the height and the amount of water. No room for all of it: the next fall takes it over
    (``Made.tail``), or it ends sooner."""
    h, q = min(st.height, HEIGHT[1]), (st.q / 0.53) ** 0.4
    long = amount * (3.5 + 7.5 * math.sqrt(h)) * q
    room = max(st.hi - toe, 0.5)
    joins = st.joins and long > room
    length = long if joins else min(long, room)
    end = toe + min(long, room)
    w0 = 0.50 * min(0.55 + 0.45 * h, 1.15) * min(1.0, 0.5 + 0.5 * st.flow)
    slow = 0.22 * length

    def left(x):
        return 1.0 - np.clip((np.asarray(x, float) - toe) / length, 0, 1)
    r = min(0.4 * (end - toe), 5.0)
    return Out(end, joins,
               lambda x: st.drift + max(fast - st.drift, 0.0) * np.exp(-np.maximum(np.asarray(x, float) - toe, 0) / slow)
               * (1.0 if joins else sstep(end, end - r, x)),
               lambda x: w0 * left(x) ** 1.35, lambda x: left(x) ** 1.25, lambda x: sstep(toe, toe + 0.30 * length, x),
               lambda x: 0.045 * math.sqrt(h / 2) * left(x) ** 2,
               (lambda x: np.ones_like(np.asarray(x, np.float32))) if joins else (lambda x: sstep(end, end - r, x)),
               lambda x: sstep(end, end - min(r, 1.5), x))


def _sides(y, half: float):
    """1 on the river, 0 at the edges of the water's mesh, under its banks."""
    return sstep(half, half - 0.5, np.abs(y))


def _tail(o: Out, y, water: dict, shape) -> dict | None:
    """The last row of a fall's water, for the fall below that takes it over."""
    if not o.joins:
        return None
    row = slice(-shape[1], None)
    return dict(y=np.asarray(y, float), white=water["fr_w"][row, 0].astype(float), ripple=water["fr_fall_n"][row].astype(float),
                lanes=float(water["fr_l"][-1]), along=float(water["fr_c"][-1, 1]))


def _waterfall(st: Site, rng, out: Made):
    x0 = _where(st)
    lip = Lip(st, x0, _splits(st, rng))
    land_x = lip.v0 * st.fall_time
    stones = _fall_stones(st, lip, rng, land_x)
    V, F = _rock_wall(st, lip)
    SV, SF = _stone_mesh(stones, st.simple, st.inside)
    half = st.hw + _bank_run(st)
    top = Top(st, np.concatenate([V, SV]), x0 - 1.0, x0 + land_x * 2.2 + 3.0, half)
    out.solids["rock"] = _rock(st, x0, V, F, SV, SF, land_x)
    # how many drops: about the same over each square metre of falling water, larger ones on a large fall
    area = st.width * st.height ** 0.75
    n = int(np.clip(30000 * area / 8.4 / st.big ** 1.7, 9000, 330000) * 6.5 * (0.30 if st.simple else 1.0) * min(st.flow, 1.3) ** 0.5)
    n = min(n, 450000)
    drops, land = _fall_drops(st, lip, top, rng, n)
    spl = _splash(st, top, land, rng, int(n * 0.85))
    ok = land["hit"]
    ex, ey = land["e"][ok, 0], land["e"][ok, 1]
    lw = st.hw + 0.9
    toe = min(x0 + land_x * 1.1, 0.5 * st.hi)
    o = _runs_out(st, toe, min(0.55 * math.sqrt(2 * G * st.height), 3.2))
    x, y = _pool_grid(st, min(max(x0 - 0.45, 0.05), 0.3 * o.end), o.end, lw, min(x0 + land_x * 1.4 + 1.2, 0.7 * o.end))
    length = 0.9 + 0.5 * st.height ** 0.9
    boil = _boil(st, x, y, ex, ey, np.ones(len(ex)), 0.40 * st.big, length)
    X, Y = np.meshgrid(x, y, indexing="ij")
    b = boil(X, Y)
    lumps = b
    b = np.maximum(b, 0.85 * _ring(stones, X, Y) * np.clip(b * 2.2, 0, 1))
    out.water["pool"] = _pool(st, x, y, X, Y, b, lumps, o)
    out.tail = _tail(o, y, out.water["pool"], X.shape)
    out.water["sheet"] = _sheet(st, lip, 0)
    if not st.simple:
        out.water["veil"] = _sheet(st, lip, 1)
    spray = _stone_spray(st, stones, boil, rng, int(n * 0.12))
    out.points["drops"] = drops
    out.points["splash"] = _join(spl, spray, _fizz(st, x0, x0 + land_x * 2 + 1.5, st.hw + 0.4, boil, rng, int(n * 0.45)))
    size = min(st.big, 2.0) * (1.25 if st.simple else 1.0) * (0.85 + 0.075 * st.height)
    out.points["mist"] = _join(_mist(st, ex, ey, rng, _puffs(st, 34), size, 0.8 + 0.55 * st.height ** 0.5),
                               _haze(st, ex, ey, rng, _puffs(st, 210), size, 1.0 * st.height ** 0.4))
    out.cut = (-lip.up, o.end, lw)
    out.edge = ((-lip.up, st.hw + OVER), (0.0, st.hw), (0.0, lw), (o.end, lw))
    out.straight = (-0.8, x0 + land_x * 1.3 + 0.8)
    out.numbers.update(lip=x0, lands=land_x, pool=o.end, on_rock=float(land["rock"].mean()), stones=len(stones))


def _puffs(st: Site, n: int) -> int:
    k = st.mist * (st.width / 5.0) ** 0.7 * (0.45 if st.simple else 1.0) * min(st.height / 2.0, 2.2) * min(st.flow, 1.2)
    return int(round(min(n * k, 8 * n)))


def _place(st: Site, X, Y, x_from: float, end: float, x_top: float = 0.0, start: float = -1.0):
    """The pattern's place across: larger patches at a large fall, the river's own size where its water begins and ends."""
    f = 1.0 / min(st.big, 1.8) ** 0.6
    return Y * (f + (1 - f) * np.maximum(sstep(x_from, end, X), sstep(x_top, start, X)))


def _pool(st: Site, x, y, X, Y, b, lumps, o: Out):
    side, still, rest = _sides(y, y[-1])[None, :], o.still(x)[:, None], o.rest(x)[:, None]
    white = np.maximum(b, o.white(x)[:, None]) * side * rest
    rise = 0.10 * math.sqrt(st.height) * np.clip(b - 0.55, 0, 0.6) * side * still                    # it stands higher where it boils
    heave = (np.maximum(o.heave(x)[:, None], 0.04 * np.clip(3 * b, 0, 1)) + 0.30 * (min(st.height, 10.0) / 2.0) ** 0.5 * np.clip(lumps, 0, 1) ** 1.5) * side * still
    t = _times(x, o.speed(x), x[0])[:, None]
    return _surface(X, Y, rise.astype(np.float32), Y, t * RATE, _place(st, X, Y, x[0], o.end), white, (0.0 * X, 1.0), 0.0, heave,
                    9.0, np.maximum(o.ripple(x)[:, None], np.clip(2 * b, 0, 1)) * rest, o.lanes(x)[:, None])


def _wet(st: Site, x0, V, reach: float):
    """0 dry … 1 wet: beside and behind the falling water, and just above the lower water."""
    ay = np.abs(V[:, 1])
    fall = sstep(st.hw + 1.1, st.hw + 0.1, ay) * sstep(reach + 2.6, reach * 0.5 + 0.2, V[:, 0] - x0) \
        * sstep(st.height + 0.35, st.height - 0.05, V[:, 2])
    above = sstep(0.30, 0.06, V[:, 2] - st.height) * sstep(x0 + 0.3, x0 - 0.3, V[:, 0]) * sstep(st.hw + 2.2, st.hw + 1.2, ay)
    return np.maximum(np.maximum(fall, above), sstep(0.34, 0.10, V[:, 2])).astype(np.float32)


def _rock(st: Site, x0, V, F, SV, SF, reach: float):
    P = np.concatenate([V, SV]).astype(np.float32)
    T = np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]], SF + len(V)]) if len(SV) else np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]])
    return {"V": P, "F": T.astype(np.int32), "fr_wet": _wet(st, x0, P, reach)}


# ------------------------------------------------------------------------------------------------------ the slope

def _slide(st: Site, rng, out: Made, prof, x_top: float, x_toe: float, share, stones, lip: Lip, bumps=None, walls: float = 0.0,
           free: float = 0.0):
    """The water of a weir or a rapid: one surface from the calm river above, down the slope and on until it is the river
    again – no edge between them. ``prof(x)`` = (its height, its speed) along the middle; ``share(y)`` 0 … about 1.5 = how much
    runs there; ``walls`` = the side walls' thickness, which end at x = ``free``."""
    run = x_toe - x_top
    half = st.hw + (walls or 0.9)
    jump = 0.7 + 1.1 * math.sqrt(st.height)                           # the roller at the toe
    start = min(max(x_top - 1.6 * lip.feels - 1.5, st.lo), x_top - 0.3)
    o = _runs_out(st, x_toe, float(prof(np.array([x_toe - 0.02, x_toe - 0.01]))[1][0]), 0.85)
    end = o.end
    jump = min(jump, 0.8 * (end - x_toe))
    k = 1.5 if st.simple else 1.0
    k *= max(1.0, (half * (min(x_top - start, 1.6) + x_toe - min(x_top, 0.0) + jump) / 11.0) ** 0.42)
    x = np.concatenate([x_top + _coarse_up(x_top - start, 0.034 * k, 0.24 * k)[:-1], _spacing(x_top, end, 0.034 * k, 0.24 * k, x_toe + jump)])
    y = np.linspace(-half, half, int(np.clip(2 * half / (0.034 * k), 40, 420)))
    z, v = prof(x)
    v_top = float(np.interp(x_top, x, v))
    v = np.where(x < x_top, st.drift + (v_top - st.drift) * np.exp((x - x_top) / (0.45 * lip.feels)) * sstep(start, 0.55 * start + 0.45 * x_top, x),
                 np.where(x > x_toe, o.speed(x), v))
    tau = _times(x, v, x_top)
    X, Y = np.meshgrid(x, y, indexing="ij")
    q = np.clip(share(y), 0, 1.6)[None, :]
    s = np.clip((x - x_top) / max(min(run, 5.0) if st.slope else run, 0.1), 0, 1)[:, None]
    wob = 0.30 * perlin(Y * 1.3, X * 0.5, st.seed * 1.7, 71) + 0.24 * perlin(Y * 5.0, X * 0.8, st.seed, 72)
    on = sstep(0.05, 0.75, s * (0.8 + 0.4 * q) + wob * sstep(0.0, 0.3, s))                 # whiter on the way down, never on a line
    past = np.maximum(X - x_toe, 0.0)
    keep = np.exp(-np.maximum(past * (1 + 0.9 * wob) - 0.35 * jump, 0) / (0.42 * jump + 0.3))
    roll = np.exp(-((X - x_toe - 0.30 * jump) / (0.42 * jump)) ** 2)            # the roller stands up a little
    b = np.where(X < x_toe, on, np.maximum(on, 0.4) * keep) * (1 + sstep(0.8, 0.0, past) * (0.5 * wob - 0.22 * (1 - s))) + 0.35 * roll
    b = b * np.clip(0.45 + 0.65 * q, 0, 1.15) * min(1.0, 0.55 + 0.45 * st.flow)
    if st.kind == "rapid":                                                      # slower water: green tongues between the white
        b = b * np.clip(0.62 + 0.22 * min(st.height, 1.5) + 1.1 * wob + 0.5 * perlin(X * 1.1, Y * 2.4, st.seed * 0.7, 73), 0.12, 1.1)
        if st.slope:                                                            # a long run of water breathes: greener places
            b = b * np.clip(0.80 + 0.9 * perlin(X * 0.45, Y * 0.8, st.seed * 1.1, 74), 0.35, 1.05)
    side = np.broadcast_to(_sides(y, half)[None, :], X.shape)
    if walls:                                                                   # between the walls it is white to its sides
        k = sstep(free - 0.3, free + 1.2, x)[:, None]
        side = side * k + (1 - k)
        inner = half - walls - np.abs(Y)                                        # … but it runs slower and thinner along them
        ragged = inner + 0.28 * perlin(Y * 2.5, X * 0.9, st.seed, 73) + 0.12 * perlin(Y * 9.0, X * 1.6, st.seed, 74)
        b = b * (1 - 0.88 * (1 - k) * sstep(0.70, 0.22, ragged))
    rest = o.rest(x)[:, None]
    fade = side * o.still(x)[:, None] * sstep(start, 0.4 * start + 0.6 * x_top, x)[:, None]
    w, r, lanes, phase = _taken_over(st, y[None, :], x[:, None], start, 0.6 * lip.feels + 1.0)
    lay = o.lanes(x)[:, None] + lanes * sstep(x_top, 0.5 * (x_top + start), x)[:, None]
    b = np.maximum(b, 0.8 * _ring(stones, X, Y) * np.clip(b * 2.0, 0, 1)) * side
    boiled = b
    b = np.maximum(np.maximum(b, (o.white(x) * sstep(x_toe, x_toe + 0.5 * jump, x))[:, None] * side) * rest, w)
    ripple = np.where(X < x_top, 0.8 * sstep(start, x_top - 0.25 * lip.feels, X), np.where(X < x_toe, 0.8, np.maximum(o.ripple(x)[:, None] * side * rest, 0)))
    ripple = np.maximum(ripple, r)
    lift = roll * 0.10 * math.sqrt(st.height) * q
    Z = z[:, None] + (lift + (0.10 * (q - 0.8) * sstep(0.02, 0.4, s) * (1 - np.clip(past / jump, 0, 1)) * min(st.big, 1.3))) * fade
    if bumps is not None:
        Z = Z + bumps(X, Y) * fade
    wet = np.where(q < 0.05, 0.0, 1.0) if walls else np.ones_like(q)
    slope = sstep(0.0, 0.25, s) * (1 - np.clip(past / (0.6 * jump), 0, 1))
    tear = np.where(X > x_toe + 0.3, 0.0, sstep(0.30, 0.02, q) * (s > 0)) * np.ones_like(X)
    heave = (np.where(X > x_toe, o.heave(x)[:, None], 0.04) + 0.30 * math.sqrt(st.height / 2) * (roll * 0.8 + 0.5 * np.where(X > x_toe, boiled * keep, 0))
             * np.clip(q + 0.2, 0, 1)) * fade
    f = 1.0 / min(st.big, 1.8) ** 0.6
    along = tau * RATE + (phase - tau[0] * RATE if st.carry is not None else 0.0)
    out.water["slope"] = _surface(X, Y, Z.astype(np.float32), Y * f, along[:, None], _place(st, X, Y, x_toe, end, x_top, start), b,
                                  (tear, np.maximum(q, 0.25) * wet), slope * 0.10 * min(st.big, 1.5) * fade, heave,
                                  np.where(X > x_toe + 0.4 * jump, 9.0, np.maximum(tau, 0)[:, None] + 0.12), ripple, lay)
    out.tail = _tail(o, y, out.water["slope"], X.shape)
    out.cut = (start, end, half)
    out.edge = ((start, half), (end, half))
    out.straight = (x_top - (1.2 if walls else 0.6), x_toe + jump)
    boil = _field(x, y, boiled.astype(np.float32))
    surf = _field(x, y, Z.astype(np.float32))
    # broken water: short hops on the way down, the roller thrown up and back
    n = int(np.clip(21000 * st.width * (run + jump) / 12.0 / st.big ** 1.6, 6000, 300000) * (0.33 if st.simple else 1.0) * min(st.flow, 1.3) ** 0.5)
    m = n * 2
    u = np.sqrt(rng.uniform(0.02, 1, m))
    px = x_top + run * u
    py = rng.uniform(-st.hw, st.hw, m)
    keep = rng.uniform(size=m) * 1.2 < boil(px, py) * np.clip(share(py), 0, 1.3)
    px, py, u = px[keep][:n], py[keep][:n], u[keep][:n]
    c = len(px)
    _z, sp = prof(px)
    zz = surf(px, py)
    sl = np.clip((surf(px + 0.06, py) - zz) / 0.06, -3.0, 0.3)
    co = 1 / np.sqrt(1 + sl * sl)
    hop = np.abs(rng.normal(0, 1, c)) * (0.18 + 0.45 * u) * min(st.big, 1.4)
    vel = np.stack([sp * co - hop * sl * co, rng.normal(0, 0.12, c), sp * sl * co + hop * co], 1)
    life = np.clip(2 * hop / (G * co), 0.05, 0.40)
    life = np.minimum(life, np.maximum((x_toe + 0.45 * jump - px) / np.maximum(vel[:, 0], 0.3), 0.04))
    big = st.big ** 0.7 * (1.45 if st.simple else 1.0)
    r = np.clip(rng.lognormal(math.log(0.0038), 0.45, c), 0.0015, 0.012) * big
    lag = np.interp(px, x, tau)
    hops = _points(np.stack([px, py, zz + 0.01], 1), vel, rng.uniform(0, 50, c), life, r, py * f, lag, rng.uniform(0, 1, c), rng)
    m = int(n * 0.9)
    px = x_toe + jump * (rng.beta(1.6, 2.6, m) * 1.25 - 0.12)
    py = rng.uniform(-st.hw, st.hw, m)
    keep = rng.uniform(size=m) < boil(px, py)
    px, py = px[keep], py[keep]
    c = len(px)
    kk = np.exp(-np.maximum(px - x_toe, 0) / (0.6 * jump))
    vz = np.abs(rng.normal(0, 1, c)) * (0.40 + 0.95 * kk) * math.sqrt(min(st.height, 4.0)) ** 0.8 + 0.15
    vel = np.stack([rng.normal(0.15, 0.45, c) - 0.45 * kk, rng.normal(0, 0.34, c), vz], 1)
    r = np.clip(rng.lognormal(math.log(0.0038), 0.48, c), 0.0016, 0.0130) * big
    roller = _points(np.stack([px, py, surf(px, py) + 0.01], 1), vel, rng.uniform(0, 50, c), np.clip(2 * vz / G + 0.02, 0.04, 0.8), r,
                     py * f, np.interp(px, x, tau), rng.uniform(0, 1, c), rng)
    out.points["drops"] = hops
    out.points["splash"] = _join(roller, _stone_spray(st, stones, boil, rng, int(n * 0.25), surf))
    size = 0.8 * min(st.big, 1.8)
    out.points["mist"] = _join(_mist(st, px, py, rng, _puffs(st, 13), size, 0.7),
                               _haze(st, px, py, rng, _puffs(st, 90), size, 0.45 * st.height ** 0.4)) if c else None
    out.numbers.update(toe=x_toe, pool=end)
    return x, y, b


# ------------------------------------------------------------------------------------------------------ the rapid

def _bumps(st: Site, stones, x0: float, x1: float):
    """How the running water heaves over the bed and round the stones: fn(X, Y) → m."""
    def bumps(X, Y):
        z = 0.10 * min(st.height, 1.5) * (perlin(X * 1.6, Y * 1.4, st.seed * 2.3, 81) + 0.4 * perlin(X * 3.6, Y * 3.0, st.seed * 2.3, 82)) \
            * sstep(x0 - 0.4, x0 + 0.3, X) * sstep(x1 + 1.6, x1, X)
        for s in stones:                                               # it heaps up in front of a stone, a dip behind
            d = (Y - s.y) / (0.9 * s.r)
            z = z + 0.35 * s.r * np.exp(-d * d) * (np.exp(-((X - s.x + 1.05 * s.r) / (0.55 * s.r)) ** 2)
                                                 - 0.7 * np.exp(-((X - s.x - 1.2 * s.r) / (0.8 * s.r)) ** 2))
        return z
    return bumps


def _rapid(st: Site, rng, out: Made):
    """A low drop: water running down over broken rock and between stones."""
    if st.slope:
        return _long_rapid(st, rng, out)
    x0 = 0.0
    run = max(2.6 * st.height, min(st.length, 6.0), 1.2)
    lip = Lip(st, x0, [])
    run = min(run, max(0.7 * st.hi, 0.6))
    stones = _fall_stones(st, lip, rng, 0.4 * run, run)
    for i in range(int(round(st.width * run * 0.55 / st.big ** 1.5 * st.stones))):              # in the slope: the water goes round them
        r = float(np.clip(rng.lognormal(-1.25, 0.35) * min(st.big, 1.5), 0.12, 0.8)) * min(1.0, 0.4 + st.width / 6)
        x = x0 + rng.uniform(-0.1, 1.0) * run
        a = rng.uniform(-0.95, 0.95) * st.hw
        z, low = (st.height * (1 - np.clip((x + d - x0) / run, 0, 1)) for d in (0.0, 0.8 * r))
        z = min(float(z) + r * float(rng.uniform(-0.25, 0.15)), float(low) + 0.12 * r)                  # in the water on its low side too
        stones.append(Stone(float(x), float(a), z, r, float(rng.uniform(0.6, 0.85)),
                            float(rng.uniform(0, 6.28)), int(rng.integers(0, 9)), "foot"))
    V, F = _rock_wall(st, lip, run)
    SV, SF = _stone_mesh(stones, st.simple, st.inside)
    out.solids["rock"] = _rock(st, x0, V, F, SV, SF, run)
    steps = max(int(round(st.height / 0.35)), 1)

    def prof(x):
        s = np.clip((x - x0) / run, 0, 1)
        f = s - 0.6 / (2 * math.pi * steps) * np.sin(2 * math.pi * steps * s)                   # small steps
        z = st.height * (1 - f)
        z = z - 0.30 * min(lip.thick, 0.5 * st.height) * np.exp(-np.abs(x - x0) / (0.30 * lip.feels)) * sstep(-lip.up, -0.5 * lip.up, x)       # drawn down at the edge
        v = np.sqrt(min(st.speed, 2.0) ** 2 + 2 * G * 0.45 * np.maximum(st.height - z, 0))
        return z, v
    small = [s for s in stones if s.part == "foot"]

    bumps = _bumps(st, small, x0, x0 + run)
    _slide(st, rng, out, prof, x0, x0 + run, lambda a: np.clip(lip.share(a) * 0.5 + 0.55, 0, 1.4), small, lip, bumps)
    out.numbers.update(stones=len(stones), lip=x0)


def _long_rapid(st: Site, rng, out: Made):
    """The river running down a slope: white water on its own surface between stones, at most ``SLOPE`` m of it round
    the steepest place. The ground is the river's own bed: no rock face."""
    x0, x1 = max(st.reach[0], -SLOPE / 2), min(st.reach[1], SLOPE / 2, max(st.hi - 0.5, 1.0))
    run = x1 - x0
    lip = Lip(st, x0, [])
    drop = float(st.level(np.array([x0]))[0] - st.level(np.array([x1]))[0])
    stones = []
    for i in range(int(round(st.width * run * 0.40 / st.big ** 1.5 * st.stones))):
        r = float(np.clip(rng.lognormal(-1.1, 0.4) * min(st.big, 1.5), 0.12, 0.9)) * min(1.0, 0.4 + st.width / 6)
        x, a = x0 + rng.uniform(0.0, 1.05) * run, rng.uniform(-1.05, 1.05) * st.hw
        z = float(st.level(np.array([x]))[0])
        stones.append(Stone(float(x), float(a), z + r * float(rng.uniform(-0.25, 0.20)), r, float(rng.uniform(0.6, 0.85)),
                            float(rng.uniform(0, 6.28)), int(rng.integers(0, 9)), "foot"))
    small = list(stones)
    for i in range(int(round((6 + 1.4 * run) * st.stones))):
        side = -1 if i % 2 else 1
        x, y = x0 + rng.uniform(-0.03, 1.1) * run, side * (st.hw + 0.05 + abs(rng.normal(0, 0.5)))
        r = float(np.clip(rng.lognormal(-1.2, 0.5) * min(st.big, 1.7), 0.10, 1.0))
        g = float(st.ground(np.array([x]), np.array([y]))[0])
        stones.append(Stone(float(x), float(y), g + 0.12 * r, r, float(rng.uniform(0.55, 0.8)), float(rng.uniform(0, 6.28)),
                            int(rng.integers(0, 9)), "bank"))
    _seat(st, stones)
    SV, SF = _stone_mesh(stones, st.simple, st.inside)
    if len(SV):
        wet = sstep(0.34, 0.08, SV[:, 2] - st.level(SV[:, 0]))
        out.solids["rock"] = {"V": SV.astype(np.float32), "F": SF.astype(np.int32), "fr_wet": wet.astype(np.float32)}

    def prof(x):
        z = st.level(x)
        d = np.maximum(-np.gradient(z, x), 0.0) if len(x) > 1 else np.full(len(x), drop / max(run, 0.1))
        return z, np.clip(np.sqrt(st.drift ** 2 + 2 * G * 0.35 * np.minimum(d * 3.0, st.height)), st.drift, 7.0)
    bumps = _bumps(st, small, x0, x1)
    _slide(st, rng, out, prof, x0, x1, lambda a: np.clip(lip.share(a) * 0.5 + 0.55, 0, 1.4), small, lip, bumps)
    out.numbers.update(stones=len(stones), lip=x0)


# ------------------------------------------------------------------------------------------------------ the weir

def _box(x0, x1, y0, y1, z0, z1, z1b=None):
    """A box (its top may slope along x: z1 at x0, ``z1b`` at x1), cut into pieces of about 0.5 m."""
    z1b = z1 if z1b is None else z1b
    nx, ny, nz = (max(int(abs(b - a) / 0.5), 1) + 1 for a, b in ((x0, x1), (y0, y1), (z0, max(z1, z1b))))
    P, Q, off = [], [], 0

    def side(fn, nu, nv, turn):
        nonlocal off
        u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv), indexing="ij")
        x, y, w = fn(u.ravel(), v.ravel())
        z = z0 + w * (z1 + (z1b - z1) * (x - x0) / (x1 - x0) - z0)
        P.append(np.stack([x, y, z], 1))
        F = _grid_faces(nu, nv)
        Q.append((F[:, ::-1] if turn else F) + off)
        off += nu * nv
    dx, dy = x1 - x0, y1 - y0
    side(lambda u, v: (x0 + u * dx, y0 + v * dy, 1 + 0 * u), nx, ny, False)
    side(lambda u, v: (x0 + u * dx, y0 + v * dy, 0 * u), nx, ny, True)
    side(lambda u, v: (x0 + u * dx, y0 + 0 * u, v), nx, nz, False)
    side(lambda u, v: (x0 + u * dx, y1 + 0 * u, v), nx, nz, True)
    side(lambda u, v: (x0 + 0 * u, y0 + u * dy, v), ny, nz, True)
    side(lambda u, v: (x1 + 0 * u, y0 + u * dy, v), ny, nz, False)
    return np.concatenate(P), np.concatenate(Q)


def _gather(parts):
    V, F, off = [], [], 0
    for v, f in parts:
        V.append(v)
        F.append(f + off)
        off += len(v)
    return np.concatenate(V).astype(np.float32), np.concatenate(F).astype(np.int32)


def _weir(st: Site, rng, out: Made):
    """A concrete sill with side walls that holds the level above it; ``gate`` ≥ 0: a plain steel gate over it."""
    H = st.height
    head = float(np.clip((st.q / max(st.open, 0.05) / 1.705) ** (2 / 3), 0.10, 0.6 * H + 0.05))     # over a broad crest (Chow 1959)
    crest = H - head
    slope = 1 / 1.5 if H < 2 else 1 / STEEP
    wide = 0.45                                            # the crest's flat top
    top_at = wide                                          # x where the slope starts
    foot = -0.8 * st.depth
    run = (crest - 0.0) / slope                            # where the slope meets the water below
    toe = top_at + (crest - foot) / slope
    room = max(0.8 * st.hi - 0.45, 0.6)
    if toe > room + top_at:                                # the next drop is close: steeper
        slope = (crest - foot) / room
        run, toe = crest / slope, top_at + room
    hw, tw = st.hw, 0.35
    xs = np.array([-0.35, 0.0, top_at, toe, toe + 1.2])
    zs = np.array([foot - 0.4, crest, crest, foot, foot])
    na = max(int(2 * hw / 0.4), 2) + 1
    ya = np.linspace(-hw - 0.02, hw + 0.02, na)
    s = np.concatenate([np.linspace(a, b, max(int(math.hypot(b - a, d - c) / 0.4), 1) + 1)[:-1] for a, b, c, d in
                        zip(xs, xs[1:], zs, zs[1:])] + [xs[-1:]])
    P = np.stack([np.repeat(s, na), np.tile(ya, len(s)), np.repeat(np.interp(s, xs, zs), na)], 1)
    parts = [(P, _grid_faces(len(s), na))]
    # side walls: past the crest level with the bank, then down with the slope; into the ground behind them
    low = min(foot, float(st.ground(np.array([toe]), np.array([0.0]))[0])) - 0.5
    x_up, x_dn = -max(0.9, 0.5 + st.step), max(toe + 0.9, run + top_at + 1.6)
    zt = H + 0.30
    for side in (-1, 1):
        y0, y1 = sorted((side * hw, side * (hw + tw)))
        parts.append(_box(x_up, top_at + 0.5, y0, y1, low, zt))
        knee = min(top_at + 0.5 + max(H - 0.5, 0.2) / slope, x_dn - 0.3)
        zb = min(max(0.75, 0.22 * H), zt)
        parts.append(_box(top_at + 0.5, knee, y0, y1, low, zt, zb))
        parts.append(_box(knee, x_dn, y0, y1, low, zb))
        for xw in (x_up, ):                                # a cut-off wall into the bank: no water round the end
            ya0, ya1 = sorted((side * (hw + tw), side * (hw + tw + 1.2 + 0.35 * H + 2 * zt * 0.3)))
            parts.append(_box(xw, xw + tw, ya0, ya1, low, zt - 0.02))
    piers = []
    steel = []
    if st.gate >= 0:
        bays = max(int(math.ceil(st.width / BAY)), 1)
        for i in range(1, bays):
            c = -hw + 2 * hw * i / bays
            piers.append((c, 0.2))
            parts.append(_box(-0.55, top_at + 0.35, c - 0.2, c + 0.2, crest - 0.3, zt + 0.02))
        lift = head * 1.5 + 0.25
        leaf = head + 0.30
        zg = crest + st.open * lift
        posts = [-hw + 0.07] + [c for c, _h in piers] + [hw - 0.07]
        ztop = max(zt, crest + lift + leaf + 0.15)
        for c in posts:
            for dx in (-0.09, 0.07):
                steel.append(_box(0.06 + dx, 0.10 + dx, c - 0.07, c + 0.07, crest - 0.02, ztop))
        steel.append(_box(-0.10, 0.26, -hw - 0.1, hw + 0.1, ztop, ztop + 0.16))
        for a, b in zip(posts, posts[1:]):
            steel.append(_box(0.02, 0.06, a, b, zg, zg + leaf))
            for zz in (0.08, 0.5, 0.92):
                steel.append(_box(0.06, 0.12, a + 0.08, b - 0.08, zg + zz * leaf - 0.04, zg + zz * leaf + 0.04))
            mid = (a + b) / 2
            steel.append(_box(0.04, 0.08, mid - 0.03, mid + 0.03, zg + leaf, ztop + 0.45))
            steel.append(_box(-0.03, 0.19, mid - 0.11, mid + 0.11, ztop + 0.16, ztop + 0.38))
    V, F = _gather(parts)
    lvl = np.where(V[:, 0] < top_at, H, np.maximum(0.0, H - (V[:, 0] - top_at) * slope))
    inside = np.abs(V[:, 1]) < hw + 0.03
    out.solids["concrete"] = {"V": V, "F": F, "fr_wet": np.where(inside, sstep(0.45, 0.10, V[:, 2] - lvl), 0.0).astype(np.float32)}
    if steel:
        V, F = _gather(steel)
        out.solids["steel"] = {"V": V, "F": F, "fr_wet": np.zeros(len(V), np.float32)}
    stones = []
    for i in range(int(round((3 + st.width * 0.5) * st.stones))):       # rough stone where the bed starts again
        r = float(np.clip(rng.lognormal(-1.3, 0.4), 0.12, 0.6)) * min(st.big, 1.5)
        stones.append(Stone(float(x_dn + rng.uniform(-0.2, 2.0) + r), float(rng.choice((-1, 1)) * (hw + rng.normal(0.15, 0.35))),
                            -0.12 + 0.1 * r, r, 0.7, float(rng.uniform(0, 6.28)), int(rng.integers(0, 9)), "foot"))
    if stones:
        SV, SF = _stone_mesh(stones, st.simple, st.inside)
        out.solids["rock"] = {"V": SV.astype(np.float32), "F": SF.astype(np.int32), "fr_wet": sstep(0.34, 0.10, SV[:, 2]).astype(np.float32)}
    out.numbers.update(crest=crest, head=head, toe=toe, piers=len(piers), lip=0.0)
    lip = Lip(st, 0.0, [])
    if st.flow <= 0.02:                                    # shut: the river stands against the gate, still water below
        out.cut = (0.0, toe, hw + tw)
        out.edge = ((0.0, hw + tw), (toe, hw + tw))
        out.straight = (-1.2, toe)
        x = np.linspace(run + top_at - 0.05, toe, 12)
        y = np.linspace(-hw - tw, hw + tw, 40)
        X, Y = np.meshgrid(x, y, indexing="ij")
        out.water["slope"] = _surface(X, Y, np.zeros(X.shape, np.float32), Y, X / st.drift * RATE, Y, 0 * X, (0 * X, 1.0), 0.0, 0.0, 9.0)
        out.points = {"drops": None, "splash": None, "mist": None}
        return
    v0 = st.q / max(head * 0.62, 0.05)

    def prof(x):
        z = np.where(x <= top_at, H - 0.38 * head * sstep(max(-1.2 - 4.0 * head, -0.8 * lip.up), top_at + 0.1, x),
                     crest - slope * (x - top_at) + 0.62 * head * np.exp(-np.maximum(x - top_at, 0) / (0.4 + head)) + 0.05)
        under = crest - slope * np.maximum(x - top_at, 0)
        z = np.maximum(z, 0.0 + 0.05 * (under > 0))
        k = 0.12                                           # a soft bend into the water below
        z = np.where(x > top_at, k * np.logaddexp(z / k, 0.0) - k * math.log(2) * np.clip(1 - z / 0.5, 0, 1), z)
        v = np.where(x <= top_at, st.speed + (v0 - st.speed) * sstep(-1.5, top_at, x),
                     np.sqrt(v0 ** 2 + 2 * G * 0.75 * np.clip((x - top_at) * slope, 0, crest)))
        return z, v

    def share(a):
        w = np.clip(0.92 + 0.35 * perlin(np.asarray(a) * 1.0, 0.4, st.seed * 1.3, 61) + 0.22 * perlin(np.asarray(a) * 3.2, 0.4, st.seed, 62), 0.3, 1.5)
        for c, h in piers:
            w = w * sstep(h * 0.95, h * 1.3, np.abs(a - c))
        return w
    _slide(st, rng, out, prof, top_at, top_at + run, share, stones, lip, walls=tw, free=x_dn)


# ------------------------------------------------------------------------------------------------------ all of it

def build(st: Site) -> Made:
    """Everything of one fall in its own frame."""
    out = Made(level=st.level if st.slope else None)
    rng = np.random.default_rng(st.seed * 977 + 13)
    {"waterfall": _waterfall, "weir": _weir, "rapid": _rapid}[st.kind](st, rng, out)
    out.points = {k: v for k, v in out.points.items() if v is not None and len(v["V"])}
    out.numbers["points"] = {k: len(v["V"]) for k, v in out.points.items()}
    return out


def _seam(a, b) -> float:
    """m along the river where the water of the fall ``a`` ends at the latest and that of ``b``, the next below, may begin."""
    s0, s1 = a.s + a.length / 2, b.s - b.length / 2
    return s0 + DOWN_SHARE * max(s1 - s0, 0.0)


def site_of(choice: Choice, fall, river, t, others=(), lake: bool = False, drift: float = 0.0, stands: bool = False,
            carry: dict | None = None) -> Site:
    """The numbers of ``choice`` at ``fall`` (a ``water.Fall`` of ``river`` on the terrain ``t``); ``others`` = the
    river's other drops (they share the river with this one); ``drift`` = m/s of the calm river (``drift_speed``);
    ``stands`` = something is made of the next drop below too: it takes this one's water over; ``carry`` = what this one
    takes over from the fall above."""
    c, s = math.cos(math.radians(fall.toward)), math.sin(math.radians(fall.toward))
    h = t.h

    def ground(x, y):
        x, y = np.asarray(x, float), np.asarray(y, float)
        return t._bilinear(h, fall.x + x * c - y * s, fall.y + x * s + y * c) - fall.bottom
    from . import water as W
    L, lv = W._arc(river._P()), np.asarray(river.water_levels(), float)
    above, below = np.flatnonzero((L <= fall.s + 1e-6) & (lv >= fall.top - 1e-6)), np.flatnonzero((L >= fall.s - 1e-6) & (lv <= fall.bottom + 1e-6))
    reach = (float(L[above[-1]] - fall.s) if len(above) else 0.0, float(L[below[0]] - fall.s) if len(below) else 0.0)

    def inside(x, y):
        x, y = np.asarray(x, float), np.asarray(y, float)
        return on_terrain(t, fall.x + x * c - y * s, fall.y + x * s + y * c)
    up = min([fall.s - f.s - f.length for f in others if f.s < fall.s] + [fall.s, 8.0])
    down = min([f.s - fall.s - f.length for f in others if f.s > fall.s] + [river.length() - fall.s if not lake else 60.0, 60.0])
    above, below = [f for f in others if f.s < fall.s], [f for f in others if f.s > fall.s]
    prev, nxt = max(above, key=lambda f: f.s, default=None), min(below, key=lambda f: f.s, default=None)
    lo = _seam(prev, fall) - fall.s if prev is not None else -fall.s
    hi = _seam(fall, nxt) - fall.s if nxt is not None else (90.0 if lake else river.length() - fall.s)
    return Site(kind=kind_drawn(choice, fall.height, fall.length), height=fall.height, width=river.width, depth=river.depth, ground=ground,
                speed=reach_speed(river, fall), length=fall.length, drift=drift, lo=lo, hi=hi, joins=stands and nxt is not None, carry=carry,
                up=max(up, 0.5), down=max(down, 1.5), step=t.step, lake=lake,
                water=choice.water, detail=choice.detail, stones=choice.stones, mist=choice.mist, gate=choice.gate, seed=choice.seed,
                reach=reach, level=lambda x: np.interp(np.asarray(x, float) + fall.s, L, lv) - fall.bottom, inside=inside)


def on_terrain(t, x, y):
    """Which world points lie on the terrain's area."""
    x0, y0, x1, y1 = t.win_rect(t.whole())
    return (x >= x0 - 1e-6) & (x <= x1 + 1e-6) & (y >= y0 - 1e-6) & (y <= y1 + 1e-6)


def reach_speed(river, fall) -> float:
    """m/s in the reach above the drop (``River.speed`` counts the drops themselves in its slope)."""
    import dataclasses as dc

    from . import water as W
    P = river._P()
    L = W._arc(P)
    lv = river.water_levels()
    i = int(np.searchsorted(L, fall.s - fall.length / 2 - 1e-6, side="left")) - 1
    if i < 0 or L[i + 1] - L[i] <= 0:
        return 1.0
    r = dc.replace(river, points=(tuple(P[i]), tuple(P[i + 1])), levels=(float(lv[i]), float(max(lv[i + 1], fall.top - 1e-3))), meets=None)
    return float(np.clip(r.speed(), 0.5, 2.0))


def drift_speed(river, falls) -> float:
    """m/s of the calm river: what drifts on it everywhere but at its drops (``River.speed`` counts them in)."""
    import dataclasses as dc
    length = max(river.length(), 1e-3)
    lv = river.water_levels()
    calm = max(float(lv[0] - lv[-1]) - sum(f.height for f in falls if f.length > 0 or f.s < length - 1e-6), 0.0)
    r = dc.replace(river, points=((0.0, 0.0), (max(length - sum(f.length for f in falls), 0.2 * length), 0.0)), levels=(calm, 0.0), into="", meets=None)
    return float(np.clip(r.speed(), 0.4, 2.0))


# ------------------------------------------------------------------------------------------------------ into the world

def _middle(river, fall, reach: float):
    """The river's middle line near the fall with its corners rounded off (the foam's way down), and its arc length."""
    from . import water as W
    P = river._P()
    L = W._arc(P)
    a, b = max(fall.s - reach, 0.0), min(fall.s + reach, float(L[-1]))
    s = np.linspace(a, b, max(int((b - a) / max(0.12 * river.width, 0.25)), 8))
    q = np.stack([np.interp(s, L, P[:, 0]), np.interp(s, L, P[:, 1])], 1)
    k = max(0.45 * river.width / max(s[1] - s[0], 1e-6), 0.5)
    return np.asarray(_blur(q, min(k, len(s) / 6), 0), float)


class Frame:
    """From the fall's own frame into the world and back: straight between ``made.straight``, along the river's middle line
    beyond (``BEND`` m from one to the other)."""
    BEND = 3.0

    def __init__(self, made: Made, fall, river):
        from . import water as W
        self.f, self.c, self.s = fall, math.cos(math.radians(fall.toward)), math.sin(math.radians(fall.toward))
        self.lo, self.hi = made.straight
        mid = _middle(river, fall, max(abs(made.cut[0]), abs(made.cut[1])) + 2 * river.width + 5.0)
        self.mid, self.L = mid, W._arc(mid)
        d = np.gradient(mid, np.maximum(self.L, np.arange(len(mid)) * 1e-9), axis=0) if len(mid) > 1 else np.array([[self.c, self.s]])
        self.n = np.stack([-d[:, 1], d[:, 0]], 1) / np.maximum(np.linalg.norm(d, axis=1), 1e-9)[:, None]
        _d, at, _off = W._seg_dist(np.array([fall.x]), np.array([fall.y]), mid, closed=False)
        self.at = float(at[0])
        if self.at >= self.L[-1] - 1e-9 or self.at <= 1e-9:                                  # the fall lies past the line's end
            k = -1 if self.at > 1e-9 else 0
            self.at += float((fall.x - mid[k, 0]) * self.n[k, 1] - (fall.y - mid[k, 1]) * self.n[k, 0])

    def xy(self, x, y):
        """World (x, y) of the places x (along), y (across)."""
        x, y = np.asarray(x, float), np.asarray(y, float)
        X, Y = self.f.x + x * self.c - y * self.s, self.f.y + x * self.s + y * self.c
        w = np.maximum(sstep(self.lo, self.lo - self.BEND, x), sstep(self.hi, self.hi + self.BEND, x)).astype(float)
        on = w > 0
        if np.any(on):
            q = self.at + x[on]
            k = np.clip(q, self.L[0], self.L[-1])
            over = q - k                                              # past the river's end: straight on
            m = [np.interp(k, self.L, self.mid[:, i]) for i in (0, 1)]
            n = [np.interp(k, self.L, self.n[:, i]) for i in (0, 1)]
            u = w[on]
            X[on] = X[on] * (1 - u) + (m[0] + n[0] * y[on] + n[1] * over) * u
            Y[on] = Y[on] * (1 - u) + (m[1] + n[1] * y[on] - n[0] * over) * u
        return X, Y

    def holes(self, edge) -> tuple:
        """The river's hole as four-cornered pieces (world x, y), from the stations ``edge`` = (x, half width)."""
        out = []
        for (x0, h0), (x1, h1) in zip(edge, edge[1:]):
            n = max(int(math.ceil((x1 - x0) / 0.8)), 1) if x1 > x0 + 1e-9 else 0
            for i in range(n):
                a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
                ha, hb = h0 + (h1 - h0) * i / n, h0 + (h1 - h0) * (i + 1) / n
                X, Y = self.xy(np.array([a, b, b, a]), np.array([-ha, -hb, hb, ha]))
                out.append(tuple((round(float(u), 5), round(float(v), 5)) for u, v in zip(X, Y)))
        return tuple(out)


def to_world(made: Made, fall, river, t):
    """``made`` in world coordinates: (solids, one water mesh or None, points, the river's holes). Up and down the river the
    water follows its bends and its surface; water under the ground is left out."""
    c, s = math.cos(math.radians(fall.toward)), math.sin(math.radians(fall.toward))
    fr = Frame(made, fall, river)

    def put(V):
        return np.stack([fall.x + V[:, 0] * c - V[:, 1] * s, fall.y + V[:, 0] * s + V[:, 1] * c, fall.bottom + V[:, 2]], 1).astype(np.float32)
    level, slope = made.level, made.level is not None
    x_lo, y_lo, x_hi, y_hi = t.win_rect(t.whole())
    solids = {}
    for k, m in made.solids.items():
        V, F = put(m["V"]), m["F"]
        on = on_terrain(t, V[:, 0], V[:, 1])
        if not on.all():                                              # cut off at the terrain's edge, as the ground is
            V[:, 0], V[:, 1] = np.clip(V[:, 0], x_lo, x_hi), np.clip(V[:, 1], y_lo, y_hi)
            F = F[on[F].any(1)]
            if not len(F):
                continue
        solids[k] = {**m, "V": V, "F": F}
    points = {}
    for k, m in made.points.items():
        v = m["fr_v"]
        points[k] = {**m, "V": put(m["V"]), "fr_v": np.stack([v[:, 0] * c - v[:, 1] * s, v[:, 0] * s + v[:, 1] * c, v[:, 2]], 1).astype(np.float32)}
        P = points[k]["V"]
        ok = on_terrain(t, P[:, 0], P[:, 1])
        if slope:
            d, _a, _b, z = river._sn(P[:, 0].astype(float), P[:, 1].astype(float))
            P[:, 2] += (z - fall.bottom - level(m["V"][:, 0])).astype(np.float32)
            ok &= d < river.width / 2 + 0.2
        if not ok.all():
            points[k] = {n: a[ok] for n, a in points[k].items()}
    points = {k: m for k, m in points.items() if len(m["V"])}
    parts, off = [], 0
    lip = made.numbers.get("lip", 0.0)
    for name, m in made.water.items():
        x = m["V"][:, 0].astype(float)
        X, Y = fr.xy(x, m["V"][:, 1].astype(float))
        V = np.stack([X, Y, fall.bottom + m["V"][:, 2]], 1).astype(np.float32)
        d, along, across, z = river._sn(X, Y)
        down = sstep(lip + 0.3, lip + 2.5, x) if name in ("pool", "slope") else np.zeros(len(x))
        if slope:                                                     # it lies on the river's own surface, bends and all
            V[:, 2] += (z - fall.bottom - level(x)).astype(np.float32)
        else:
            V[:, 2] += (np.minimum(z - fall.bottom, 0.0) * down + np.maximum(z - fall.top, 0.0) * (x < 0)).astype(np.float32)
        C = m["fr_c"]
        h = t._bilinear(t.h, X, Y).astype(float)
        F = m["F"]
        near = d < river.width / 2 + 1.2
        if river.meets is not None:                                   # in its lake or pond: as far as the hole goes
            near |= (x > 0) & ((z <= float(river.meets) + 0.02) | (abs(fall.bottom - float(river.meets)) < 0.05))
        ok = (V[:, 2] > h - 0.30) & near | (m["fr_h"][:, 2] < 5.0) & (not slope)
        ok &= on_terrain(t, X, Y)
        F = F[ok[F].any(1)]
        V[:, 0], V[:, 1] = np.clip(V[:, 0], x_lo, x_hi), np.clip(V[:, 1], y_lo, y_hi)
        depth = np.maximum(V[:, 2] - h, 0.0)                          # over the rock it is dark water, not its shallow edge
        depth = np.where(m["fr_h"][:, 2] < 5.0, np.maximum(depth, 0.6 * sstep(made.straight[0] - 1.5, made.straight[0] + 0.5, x)), depth)
        parts.append((V, F + off, C, m["fr_w"], m["fr_h"], m["fr_fall_n"], m["fr_l"], depth.astype(np.float32),
                      np.stack([along, across], 1).astype(np.float32)))
        off += len(V)
    if not parts:
        return solids, None, points, fr.holes(made.edge)
    names = ("V", "F", "fr_c", "fr_w", "fr_h", "fr_fall_n", "fr_l", "fr_depth", "fr_flow")
    water = {n: np.concatenate([p[i] for p in parts]) for i, n in enumerate(names)}
    used = np.zeros(len(water["V"]), bool)
    used[water["F"]] = True
    new = np.cumsum(used) - 1
    water = {n: (new[a].astype(np.int32) if n == "F" else a[used]) for n, a in water.items()}
    return solids, water if len(water["F"]) else None, points, fr.holes(made.edge)


# ------------------------------------------------------------------------------------------------------ the river's hole

def cut_mesh(V, F, attrs: dict, hole):
    """The river's (or lake's) own mesh without the piece the fall draws: triangles inside the four-cornered ``hole``
    (world x, y, anticlockwise, no corner standing in) are taken out, those on its edge cut along it. (V, F, attrs)."""
    q = np.asarray(hole, np.float64)
    e = np.roll(q, -1, 0) - q
    size = np.linalg.norm(e, axis=1)
    if not len(F) or np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]) <= 1e-9 or size.min() <= 1e-9:
        return V, F, attrs
    V = np.asarray(V, np.float64)
    D = np.stack([(e[k, 0] * (V[:, 1] - q[k, 1]) - e[k, 1] * (V[:, 0] - q[k, 0])) / size[k] for k in range(4)], 1)       # ≥ 0: inside that side
    T = D[F]                                                                   # (m, 3, 4)
    out_all = (T <= 1e-9).all(1).any(1)                                        # wholly past one side: untouched
    in_all = (T >= -1e-9).all(1).all(1) & ~out_all
    part = np.flatnonzero(~out_all & ~in_all)
    keep = [F[out_all]]
    A = {k: np.asarray(a) for k, a in attrs.items()}
    names = list(A)
    wide = np.concatenate([V, D] + [A[k].reshape(len(V), -1) for k in names], 1)
    new, tri, n0 = [], [], len(V)

    def add(poly):
        i = n0 + len(new)
        new.extend(poly)
        tri.extend((i, i + k, i + k + 1) for k in range(1, len(poly) - 1))
    for f in part:
        poly = [wide[i] for i in F[f]]
        for k in range(4):                                                     # what lies past side k stays, the rest goes on
            d = 3 + k
            inside, past = [], []
            for p, q in zip(poly, poly[1:] + poly[:1]):
                (inside if p[d] >= 0 else past).append(p)
                if (p[d] >= 0) != (q[d] >= 0):
                    u = p[d] / (p[d] - q[d])
                    m = p + u * (q - p)
                    m[d] = 0.0
                    inside.append(m)
                    past.append(m)
            if len(past) >= 3:
                add(past)
            poly = inside
            if len(poly) < 3:
                break
    if tri:
        keep.append(np.asarray(tri, F.dtype))
        wide = np.concatenate([wide, np.asarray(new)])
    F = np.concatenate(keep) if keep else F[:0]
    used, inv = np.unique(F, return_inverse=True)
    F = inv.reshape(-1, 3).astype(np.int32)
    wide = wide[used]
    out, k = {}, 7
    for name in names:
        w = 1 if A[name].ndim == 1 else A[name].shape[1]
        a = wide[:, k:k + w].astype(np.float32)
        out[name] = a[:, 0] if A[name].ndim == 1 else a
        k += w
    return wide[:, :3].astype(np.float32), F, out
