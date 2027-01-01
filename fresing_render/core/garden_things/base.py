"""What every thing of a garden or a yard is made with (task 1015c; no Blender). Hand-over note: ``tasks/1015/THINGS-API.md``.

``Thing`` = what one is: its sizes, choices, colours, which side goes to a wall. ``Draw`` = the hand that draws it, at one of three
levels ("close", "near", "far"): boxes with broken edges, sticks, tubes, turned shapes, sheets, boards, heaps, cloth. Every piece carries, per
point, where it lies in its own grain (``g``: x along the wood), its own tone and whether it is an edge that wears.

A look is a word of ``LOOKS``, alone (it takes the thing's colour) or with a colour of its own behind it ("plastic#d02010").
Metres; front to -y, back to +y, z up, the origin on the ground in the middle of the footprint."""
from __future__ import annotations

import contextlib
import math
import random
import zlib
from dataclasses import dataclass, field

import numpy as np

LEVELS = ("close", "near", "far")
LIMITS = {"small": (40_000, 2_500, 120), "middle": (120_000, 9_000, 300), "large": (250_000, 36_000, 400)}        # triangles, by level

LOOKS = ("wood", "painted", "paint", "plastic", "zinc", "steel", "chrome", "alu", "rusty", "rubber", "brick", "concrete", "stone", "clay", "felt",
         "tiles", "cloth", "canvas", "net", "glass", "milk", "water", "sand", "soil", "gravel", "grass", "leaf", "moss", "chalk", "straw", "ash", "log", "board",
         "leather", "glow", "slab")
"""wood: bare or stained · painted: wood under paint · paint: steel under paint · board: chipboard or ply · log: cut ends of firewood · milk: a clear
plastic that is not quite clear · net: a mesh with holes one sees through"""

COLOURS = {
    "white": "#e6e5df", "cream": "#dcd2b4", "light_grey": "#b4b6b4", "grey": "#7d8183", "anthracite": "#3a3e42", "black": "#1b1c1e",
    "red": "#a8261d", "dark_red": "#64201c", "orange": "#d3631a", "yellow": "#dba813", "green": "#3f6a35", "dark_green": "#25422f", "sage": "#8b9a80",
    "lime": "#8cb02c", "blue": "#24559b", "light_blue": "#79a7c6", "navy": "#1f2e4a", "teal": "#23716f", "pink": "#d5779a", "purple": "#66417c",
    "brown": "#5d402b", "beige": "#c2ae8c", "sand": "#cdb98f", "terracotta": "#b0603c", "brick": "#8e4a36", "taupe": "#867a6c",
    "pine": "#bd9c70", "larch": "#a1784f", "oak": "#977a57", "teak": "#86643f", "walnut": "#57402f", "impregnated": "#8f8a58", "silver_wood": "#98928a", "bamboo": "#c3a566",
}


def rgb(colour: str) -> tuple:
    """A word of ``COLOURS`` or "#rrggbb" -> linear numbers."""
    h = COLOURS.get(colour, colour)
    if not (isinstance(h, str) and len(h) == 7 and h[0] == "#"):
        raise ValueError(f"no colour {colour!r}: a word of COLOURS or '#rrggbb'")
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)


def split_look(look: str) -> tuple:
    """"plastic#d02010" -> ("plastic", "#d02010"); "wood" -> ("wood", "")."""
    kind, _, c = look.partition("#")
    if kind not in LOOKS:
        raise KeyError(f"no look {look!r}")
    return kind, "#" + c if c else ""


def oblong(w, d, x=0.0, y=0.0) -> list:
    """An outline w x d round (x, y), anticlockwise."""
    return [(x - w / 2, y - d / 2), (x + w / 2, y - d / 2), (x + w / 2, y + d / 2), (x - w / 2, y + d / 2)]


def disc(r, x=0.0, y=0.0, n=16) -> list:
    return [(x + r * math.cos(2 * math.pi * i / n), y + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


@dataclass(frozen=True)
class Thing:
    """One kind of thing. ``draw(d, a)`` draws it; ``least`` / ``most`` None = one size only."""
    id: str
    label: str
    draw: object
    size: tuple                              # usual (w, d, h)
    least: tuple | None = None               # (w, d) or (w, d, h)
    most: tuple | None = None
    choices: dict = field(default_factory=dict)              # {word: (values …)}, the usual one first
    colours: object = ("grey",)              # the usual ones, or (ask) -> them
    at_wall: object = "free"                 # back · may · hang · lean · free, or (a) -> one of them
    on: object = "any"                       # hard · grass · soil · any, or (a) -> one of them
    group: str = "middle"                    # its triangles: ``LIMITS``
    forms: int = 1                           # how many different ones ``number`` picks from
    step: float = .1                         # sizes are rounded to this
    outline: object = None                   # (a) -> [(x, y) …]; None = w x d
    free: object = None                      # (a) -> [outline …] that must stay empty
    door: object = None                      # (a) -> (x, y, width) or None
    back: float | None = None                # hangs on a wall: the wall's face is at this y (None = d / 2)
    deep: object = 0.0                       # how far it is drawn below the ground
    fits: object = None                      # (dict) -> dict: sizes and choices that go together
    tall: object = None                      # (a) -> its height; None = a.h


class Asked:
    """What ``draw`` gets: ``a.w a.d a.h``, ``a["word"]``, ``a.rnd`` (the same for the same form), ``a.form``, ``a.id``."""

    def __init__(self, thing: Thing, ask: dict):
        self.thing, self.ask, self.id = thing, ask, thing.id
        self.w, self.d, self.h = ask["size"]
        self.form = ask["number"] % thing.forms
        self.rnd = random.Random(zlib.crc32(f"{thing.id} {self.form}".encode()))

    def __getitem__(self, word):
        return self.ask[word]


# ---------------------------------------------------------------------------------------------------------------------
# asking
# ---------------------------------------------------------------------------------------------------------------------

def cut_size(t: Thing, size, exact=False) -> tuple:
    """Steps count from the usual size, so the usual one and its neighbours stay round. ``exact``: only held within least and most."""
    out = list(t.size)
    if t.least is None or size is None:
        return tuple(out)
    for i, v in enumerate(tuple(size)[:3]):
        v = float(v)
        if not math.isfinite(v):
            raise ValueError(f"{t.id}: a size must be a number")
        if i < len(t.least):
            v = v if exact else t.size[i] + round((v - t.size[i]) / t.step) * t.step
            v = min(max(v, t.least[i]), t.most[i])
            out[i] = round(v, 3)
    return tuple(out)


def ask(t: Thing, size=None, colour="", wear=0.2, number=0, exact=False, **choices) -> dict:
    out = {"thing": t.id, "size": cut_size(t, size, exact), "colour": colour, "wear": round(min(max(float(wear), 0.0), 1.0), 3), "number": int(number)}
    if colour:
        rgb(colour)
    for word, v in choices.items():
        if word not in t.choices:
            raise ValueError(f"{t.id} has no choice {word!r}; it has {', '.join(t.choices) or 'none'}")
        if v not in t.choices[word]:
            raise ValueError(f"{t.id}: {word} is one of {', '.join(map(str, t.choices[word]))}, not {v!r}")
    for word, vals in t.choices.items():
        out[word] = choices.get(word, vals[0])
    if t.fits:
        out = t.fits(out)
        out["size"] = tuple(round(float(x), 3) for x in out["size"])
    out["size"] = list(out["size"])
    return out


def shape_key(t: Thing, a: dict) -> str:
    """Asks with the same key are one mesh: colour and wear are not in it, the number only as the form it picks."""
    rows = [t.id, "x".join(f"{x:g}" for x in a["size"]), str(a["number"] % t.forms)] + [f"{w}={a[w]}" for w in sorted(t.choices)]
    return " ".join(rows)


@dataclass
class Info:
    outline: list
    height: float
    box: tuple
    free: list
    door: tuple | None
    at_wall: str
    on: str
    back: float
    deep: float


def info(t: Thing, a: dict) -> Info:
    q = Asked(t, a)
    o = [(round(float(x), 3), round(float(y), 3)) for x, y in (t.outline(q) if t.outline else oblong(q.w, q.d))]
    h = float(t.tall(q)) if t.tall else q.h
    xs, ys = [p[0] for p in o], [p[1] for p in o]
    deep = t.deep(q) if callable(t.deep) else t.deep
    return Info(o, h, ((min(xs), min(ys), -deep), (max(xs), max(ys), h)), [list(f) for f in t.free(q)] if t.free else [],
                t.door(q) if t.door else None, t.at_wall(q) if callable(t.at_wall) else t.at_wall, t.on(q) if callable(t.on) else t.on, max(ys) if t.back is None else t.back, deep)


# ---------------------------------------------------------------------------------------------------------------------
# drawing
# ---------------------------------------------------------------------------------------------------------------------

def _turn(rx=0.0, ry=0.0, rz=0.0) -> np.ndarray:
    a, b, c = (math.radians(q) for q in (rx, ry, rz))
    X = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    Y = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    Z = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    return Z @ Y @ X


# a box with broken edges: 24 points, each on one of its six faces, so a face stays flat and the broken edge bends the light all the way
_SGN = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float)
_FACE = [(c, ax) for c in range(8) for ax in range(3)]                                  # the point of corner c that lies on the face across axis ax


def _box_tris():
    at = {k: i for i, k in enumerate(_FACE)}
    T, edge = [], []

    def add(pts, e):
        P = np.array([_SGN[_FACE[p][0]] * np.where(np.arange(3) == _FACE[p][1], 1.0, .8) for p in pts])
        n = np.cross(P[1] - P[0], P[2] - P[0])
        if n @ P.mean(0) < 0:
            pts = pts[::-1]
        for k in range(1, len(pts) - 1):
            T.append((pts[0], pts[k], pts[k + 1]))
            edge.append(e)
    for ax in range(3):
        u, v = [k for k in range(3) if k != ax]
        for s in (-1, 1):
            cs = [c for c in range(8) if _SGN[c][ax] == s]
            cs.sort(key=lambda c: math.atan2(_SGN[c][v], _SGN[c][u]))
            add([at[c, ax] for c in cs], 0)
    for c in range(8):
        add([at[c, 0], at[c, 1], at[c, 2]], 1)
        for ax in range(3):                                                             # the edge that runs along ax, from this corner
            if _SGN[c][ax] < 0:
                o = next(q for q in range(8) if (_SGN[q] == _SGN[c] * np.where(np.arange(3) == ax, -1, 1)).all())
                u, v = [k for k in range(3) if k != ax]
                add([at[c, u], at[c, v], at[o, v], at[o, u]], 1)
    return np.array(T), np.array(edge)


_BOX_T, _BOX_E = _box_tris()
_PLAIN = _BOX_E == 0


class Draw:
    """Draws one thing at one level. Everything goes through ``put``; ``with d.at(…)`` moves what is drawn inside it."""

    def __init__(self, level: str, a: Asked):
        # Only drawing needs the vehicle geometry helpers and Blender's mathutils.
        from ..vehicles import kit
        self.kit = kit
        self.level, self.a = level, a
        self.close, self.far = level == "close", level == "far"
        self.rows, self.boxes = [], 0
        self.R, self.t = np.eye(3), np.zeros(3)
        self.rnd = random.Random(zlib.crc32(f"{a.id} draw {a.form}".encode()))
        self.tint = ""

    @contextlib.contextmanager
    def at(self, t=(0, 0, 0), rx=0.0, ry=0.0, rz=0.0, R=None):
        was = self.R, self.t
        self.t = self.t + self.R @ np.asarray(t, float)
        self.R = self.R @ (_turn(rx, ry, rz) if R is None else np.asarray(R, float))
        try:
            yield self
        finally:
            self.R, self.t = was

    @contextlib.contextmanager
    def laid(self, rx, at=(0, 0, 0), rz=0.0):
        """What is drawn in here falls over by ``rx`` and comes to rest: on the three points it would really lie on, on the ground."""
        n = len(self.rows)
        with self.at(at, rx=rx, rz=rz):
            yield self
        got = self.rows[n:]
        if not got:
            return
        import manifold3d as m3
        z = self.t[2] + self.R[2] @ np.asarray(at, float)
        V = np.concatenate([q[1] for q in got])
        me = m3.Manifold.hull_points(V).to_mesh()
        P, T = np.asarray(me.vert_properties, float)[:, :3], np.asarray(me.tri_verts, int)
        mid = np.average(V, axis=0)
        A = P[T]
        N = np.cross(A[:, 1] - A[:, 0], A[:, 2] - A[:, 0])
        size = np.linalg.norm(N, axis=1)
        N = N / np.maximum(size, 1e-12)[:, None]
        # the face it stands on: turned down by less than 45 degrees, its middle above it, else the one that is most nearly down
        best, score = None, -9.0
        for k in np.flatnonzero((N[:, 2] < -.7) & (size > 1e-6)):
            f = mid - N[k] * float((mid - A[k, 0]) @ N[k])
            inside = min(float(np.cross(A[k, (j + 1) % 3] - A[k, j], f - A[k, j]) @ N[k]) for j in range(3)) >= 0
            if -N[k, 2] + 2 * inside > score:
                best, score = k, -N[k, 2] + 2 * inside
        R = np.eye(3)
        if best is not None:
            c = -N[best, 2]
            v = np.cross(N[best], (0, 0, -1.0))
            K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
            R = np.eye(3) + K + K @ K / (1 + c)
        low = float(((P - mid) @ R.T)[:, 2].min())
        t = np.array([mid[0], mid[1], z - low + .001])
        self.rows[n:] = [(q[0], (q[1] - mid) @ R.T + t, q[2] @ R.T, *q[3:]) for q in got]

    def n(self, close, near, far=None):
        """One of three numbers, by level."""
        return close if self.close else far if self.far and far is not None else near

    def put(self, look, V, N, T, g=None, edge=0.0, tone=None):
        V, N, T = np.asarray(V, float), np.asarray(N, float), np.asarray(T, int)
        if not len(T):
            return
        if self.tint and "#" not in look and look not in NO_COLOUR:
            look += self.tint
        split_look(look)
        if g is None:
            g = V
        r = self.rnd
        g = np.asarray(g, float) + (0, 0, 0) if look.partition("#")[0] in FACED else np.asarray(g, float) + (r.uniform(0, 40), r.uniform(0, 7), r.uniform(0, 7))
        e = np.broadcast_to(np.asarray(edge, float), (len(V),)).copy()
        if np.linalg.det(self.R) < 0:
            T = T[:, ::-1]
        self.rows.append((look, V @ self.R.T + self.t, N @ self.R.T, T, g, e, r.random() if tone is None else tone))

    def part(self, look, p, along=None):
        """A piece of ``vehicles.kit``. ``along``: which axis its grain runs along (0, 1, 2); None = its longest."""
        look = look or p.mat
        if look.partition("#")[0] in FACED:
            return self.put(look, p.V, p.N, p.T, faced(p.V, p.N))
        s = np.ptp(p.V, axis=0)
        k = int(np.argmax(s)) if along is None else along
        o = [k] + [q for q in range(3) if q != k]
        self.put(look, p.V, p.N, p.T, p.V[:, o])

    # -- simple shapes
    def box(self, look, size, at=(0, 0, 0), r=None, rx=0.0, ry=0.0, rz=0.0, along=None, taper=None, tone=None):
        """A box round ``at`` (its middle); ``r`` = how far its edges are broken (None: a little, by its size)."""
        s = np.asarray(size, float) / 2
        if (s <= 0).any():
            return
        self.boxes += 1                    # no two boards in exactly one plane: where they cross, a picture would show a black patch
        s = s - min(.0004, float(s.min()) * .08) * (self.boxes * .618034 % 1.0)
        if r is None:
            r = min(.003, float(s.min()) * .35)
        r = 0.0 if self.far else min(r, float(s.min()) * .95)
        C = _SGN[[c for c, _ in _FACE]] * s
        ax = np.array([k for _, k in _FACE])
        N = np.zeros((24, 3))
        N[np.arange(24), ax] = _SGN[[c for c, _ in _FACE], ax]
        P = C - np.sign(C) * r
        P[np.arange(24), ax] = C[np.arange(24), ax]
        if taper is not None:
            P = np.asarray(taper(P), float)
        T = _BOX_T if r > 0 else _BOX_T[_PLAIN]
        k = int(np.argmax(s)) if along is None else along
        o = [k] + [q for q in range(3) if q != k]
        g = P[:, o]
        with self.at(at, rx, ry, rz):
            if look.partition("#")[0] in FACED:
                g = faced(P + np.asarray(at, float), N)
            self.put(look, P, N, T, g, tone=tone)

    def stand(self, look, size, at=(0, 0, 0), **kw):
        """A box that stands on ``at``."""
        self.box(look, size, (at[0], at[1], at[2] + size[2] / 2), **kw)

    def soft(self, look, size, at=(0, 0, 0), r=.05, rx=0.0, ry=0.0, rz=0.0, puff=0.0):
        """A cushion or a moulded box: large round edges, ``puff`` = its faces swell this much."""
        if self.far:
            return self.box(look, size, at, rx=rx, ry=ry, rz=rz)
        s = np.asarray(size, float) / 2

        def swell(V):
            q = np.clip(1 - (V / s) ** 2, 0, 1)
            out = V.copy()
            for k in range(3):
                u, v = [i for i in range(3) if i != k]
                out[:, k] += np.sign(V[:, k]) * puff * np.sqrt(q[:, u] * q[:, v]) * (np.abs(V[:, k]) > s[k] * .6)
            return out
        if puff:
            n = self.n(9, 5)
            ln = [np.unique(np.concatenate([-s[k] + r * (1 - np.cos(np.linspace(0, math.pi / 2, self.n(5, 3)))), np.linspace(-s[k] + r, s[k] - r, n),
                                            s[k] - r * (1 - np.cos(np.linspace(0, math.pi / 2, self.n(5, 3))))]).round(6)) for k in range(3)]
            V, F, _ = self.kit.box_cage(len(ln[0]), len(ln[1]), len(ln[2]), lambda i, j, k: (ln[0][i], ln[1][j], ln[2][k]))
            c = np.clip(V, -(s - r), s - r)
            q = V - c
            L = np.linalg.norm(q, axis=1, keepdims=True)
            V = swell(np.where(L > 1e-9, c + q / np.maximum(L, 1e-9) * r, V))
            p = self.kit.part("s", look, V, self.kit.tris(F), 60)
        else:
            with self.kit.at_level("near"):
                p = self.kit.rbox("s", look, size, r=min(r, float(s.min()) * .98), seg=self.n(4, 2))
        with self.at(at, rx, ry, rz):
            self.part(look, p)

    def stick(self, look, a, b, r, r2=None, n=None, caps=True):
        """A straight round bar from a to b."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        n = n or self.n(16 if r > .008 else 10, 8 if r > .008 else 5, 3 if r < .03 else 5)
        t = b - a
        L = float(np.linalg.norm(t))
        if L < 1e-6:
            return
        t = t / L
        u = np.cross(t, (0, 0, 1.0) if abs(t[2]) < .9 else (1.0, 0, 0))
        u /= np.linalg.norm(u)
        w = np.cross(t, u)
        q = 2 * math.pi * np.arange(n) / n
        o = np.cos(q)[:, None] * u + np.sin(q)[:, None] * w
        r2 = r if r2 is None else r2
        V = np.concatenate([a + r * o, b + r2 * o])
        N = np.concatenate([o, o])
        i, j = np.arange(n), (np.arange(n) + 1) % n
        T = np.concatenate([np.stack([i, j, j + n], 1), np.stack([i, j + n, i + n], 1)])
        g = np.concatenate([np.stack([np.zeros(n), r * np.cos(q), r * np.sin(q)], 1), np.stack([np.full(n, L), r2 * np.cos(q), r2 * np.sin(q)], 1)])
        if caps and r > .004 and not (self.far and r < .03):
            k = np.arange(1, n - 1)
            z = np.zeros(n - 2, int)
            V = np.concatenate([V, V])
            N = np.concatenate([N, np.tile(-t, (n, 1)), np.tile(t, (n, 1))])
            g = np.concatenate([g, g])
            T = np.concatenate([T, np.stack([z, k + 1, k], 1) + 2 * n, np.stack([z, k, k + 1], 1) + 3 * n])
        self.put(look, V, N, T, g)

    def stick_square(self, look, a, b, size, **kw):
        """A straight bar with a square section from a to b."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        q = b - a
        L = float(np.linalg.norm(q))
        if L < 1e-6:
            return
        x = q / L
        y = np.cross((0, 0, 1.0) if abs(x[2]) < .9 else (0, 1.0, 0), x)
        y /= np.linalg.norm(y)
        w, h = size if isinstance(size, tuple) else (size, size)
        with self.at((a + b) / 2, R=np.stack([x, y, np.cross(x, y)], 1)):
            self.box(look, (L, w, h), along=0, **kw)

    def net(self, look, at, u, v):
        """A flat piece of netting, wire mesh or cloth over the corner ``at`` and the sides u and v."""
        at, u, v = (np.asarray(q, float) for q in (at, u, v))
        n = np.cross(u, v)
        n /= np.linalg.norm(n)
        a, b = np.linalg.norm(u), np.linalg.norm(v)
        self.put(look, [at, at + u, at + u + v, at + v], [n] * 4, [(0, 1, 2), (0, 2, 3)], [(0, 0, 0), (a, 0, 0), (a, b, 0), (0, b, 0)])

    def tube(self, look, pts, r, spline=0, closed=False, n=None, flat=1.0, caps=True):
        """A bent bar, hose or rope along points; ``spline`` = extra points a stretch."""
        P = np.asarray(pts, float)
        if self.far:
            n, spline = 3 if np.max(r) < .03 else 4, 0
            if len(P) > 13:
                k = np.unique(np.linspace(0, len(P) - 1, 13).round().astype(int))[:None if not closed else -1]
                P, r = P[k], r if np.ndim(r) == 0 else np.asarray(r)[k]
        n = n or self.n(14 if np.max(r) > .008 else 8, 7 if np.max(r) > .008 else 5)
        if spline:
            P, r = _curve(P, r, spline * (2 if self.close else 1), closed)
        with self.kit.at_level("near"):
            p = self.kit.tube("t", look, P, r, n=n, closed=closed, flat=flat, caps=caps)
        self.put(look, p.V, p.N, p.T, self._along(P, p.V))

    @staticmethod
    def _along(P, V):
        """How far along the way each point lies, and how far off it."""
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        k = np.argmin(((V[:, None] - P[None]) ** 2).sum(2), axis=1)
        q = V - P[k]
        return np.stack([s[k], q[:, 0] + q[:, 1], q[:, 2]], 1)

    def turned(self, look, prof, at=(0, 0, 0), axis="z", n=None, angle=30.0, rx=0.0, ry=0.0, rz=0.0, closed=False):
        """[(radius, along)] turned round the axis; the solid on the left going along the list (a jar: outside up, inside down)."""
        n = n or self.n(48, 20, 7)
        if self.far:
            n, prof = min(n, 10), _fewer(prof, 9 if closed else 7)
        with self.kit.at_level("near"):
            p = self.kit.revolve("r", look, prof, n=n, axis=axis, angle=angle, closed=closed)
        with self.at(at, rx, ry, rz):
            self.part(look, p)

    def ball(self, look, r, at=(0, 0, 0), squash=1.0, n=None):
        m = self.n(14, 8, 4)
        q = np.linspace(-math.pi / 2, math.pi / 2, m + 1)
        self.turned(look, [(max(r * math.cos(a), 0.0), r * squash * math.sin(a)) for a in q], at, n=n or self.n(28, 14, 6), angle=80)

    def plate(self, look, outline, thick, at=(0, 0, 0), frame="top", bevel=0.0, holes=(), rx=0.0, ry=0.0, rz=0.0, along=None):
        """A flat plate cut to an outline. ``frame``: "top" lies (x, y), "front" stands (x, z), "side" stands (y, z)."""
        F = {"top": self.kit.TOP, "front": self.kit.SIDE, "side": self.kit.FRONT}[frame]
        with self.kit.at_level("light" if self.far else "near"):
            p = self.kit.plate("p", look, np.asarray(outline, float), F, -thick / 2, thick / 2, 0.0 if self.far else bevel, holes=() if self.far else holes)
        p = _outward(p)
        with self.at(at, rx, ry, rz):
            self.part(look, p, along)

    def grid(self, look, P, thick=0.0, angle=60.0, g=None, two=True):
        """A bent sheet through points P[i, j]; ``thick`` = its other face this far behind; without it both sides are drawn once."""
        P = np.asarray(P, float)
        a, b = P.shape[:2]
        if self.far:
            ia, ib = np.unique(np.linspace(0, a - 1, min(a, 4)).round().astype(int)), np.unique(np.linspace(0, b - 1, min(b, 4)).round().astype(int))
            P = P[ia][:, ib]
            g = None if g is None else np.asarray(g)[ia][:, ib]
            a, b = P.shape[:2]
        i, j = np.meshgrid(np.arange(a - 1), np.arange(b - 1), indexing="ij")
        q = (i * b + j).ravel()
        T = np.concatenate([np.stack([q, q + b, q + b + 1], 1), np.stack([q, q + b + 1, q + 1], 1)])
        V = P.reshape(-1, 3)
        du = np.gradient(P, axis=0)
        dv = np.gradient(P, axis=1)
        if g is None:
            su = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2).mean(1))])
            sv = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2).mean(0))])
            g = np.stack([*np.meshgrid(su, sv, indexing="ij"), np.zeros((a, b))], 2)
        G = np.asarray(g, float).reshape(-1, 3)
        if thick and not self.far:
            N = np.cross(du, dv).reshape(-1, 3)
            N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
            n = len(V)
            ring = np.concatenate([np.arange(b), np.arange(1, a) * b + b - 1, (a - 1) * b + np.arange(b - 2, -1, -1), np.arange(a - 2, 0, -1) * b])
            nx = np.roll(ring, -1)
            S = np.concatenate([np.stack([ring, nx, nx + n], 1), np.stack([ring, nx + n, ring + n], 1)])
            V, T, G = np.concatenate([V, V - N * thick]), np.concatenate([T, T[:, ::-1] + n, S]), np.concatenate([G, G])
        V2, T2, N2 = self.kit.auto_smooth(V, T, angle)
        self.put(look, V2, N2, T2, _nearest(V2, V, G))

    def bent(self, look, w, out, up=None, thick=0.0, at=(0, 0, 0), **kw):
        """A sheet w wide (x) along a curve ``out`` = [(y, z) …]."""
        q = np.asarray(out, float)
        xs = np.linspace(-w / 2, w / 2, 2)
        P = np.stack([np.stack([np.full(len(q), x), q[:, 0], q[:, 1]], 1) for x in xs])
        with self.at(at):
            self.grid(look, P, thick, **kw)

    # -- larger shapes
    def boards(self, look, w, h, at=(0, 0, 0), board=.12, thick=.019, up=False, gap=.004, lap=0.0, holes=(), rz=0.0, top=None, r=None):
        """A wall of boards in the plane x-z, its foot's middle at ``at``, its outer face to -y. ``up``: boards stand. ``lap``: each lies this much over the
        next. ``holes`` = [(x0, z0, x1, z1)]. ``top(x)`` = where the wall ends above (a gable)."""
        with self.at(at, rz=rz):
            xs = [-w / 2, w / 2]
            ztop = (lambda x: h) if top is None else top
            if self.far:
                self._panel(look, w, ztop, thick, holes)
                return
            n = max(1, round((w if up else h if top is None else max(ztop(x) for x in np.linspace(*xs, 41))) / board))
            H = h if top is None else max(ztop(x) for x in np.linspace(*xs, 41))
            b = (w if up else H) / n
            for i in range(n):
                if up:
                    x0, x1 = -w / 2 + i * b + gap / 2, -w / 2 + (i + 1) * b - gap / 2
                    m = (x0 + x1) / 2
                    cuts = sorted((max(z0, 0), z1) for hx0, z0, hx1, z1 in holes if hx0 < m < hx1)
                    z = 0.0
                    za, zb = ztop(x0), ztop(x1)
                    y = -thick * .55 if lap and i % 2 else 0.0
                    e = lap if lap and i % 2 else 0.0
                    for c0, c1 in [*cuts, (None, None)]:
                        if c0 is None:
                            if min(za, zb) - z > .01:
                                self._slant(look, x0 - e, x1 + e, z, za, zb, y, thick, r)
                        elif c0 - z > .01:
                            self.box(look, (x1 - x0 + 2 * e, thick, c0 - z), (m, y, (z + c0) / 2), r=r)
                        z = max(z, c1 or 0)
                else:
                    z0, z1 = i * b + gap / 2, (i + 1) * b - gap / 2
                    m = (z0 + z1) / 2
                    lo, hi = _span(ztop, xs, z0 if top else 0), _span(ztop, xs, z1 if top else 0)
                    if lo is None:
                        continue
                    hi = hi or (((lo[0] + lo[1]) / 2,) * 2 if top(lo[0]) < top((lo[0] + lo[1]) / 2) else (lo[1], lo[1]) if top(lo[1]) > top(lo[0]) else (lo[0], lo[0]))
                    x = lo[0]
                    for c0, c1 in [*sorted((hx0, hx1) for hx0, hz0, hx1, hz1 in holes if hz0 < m < hz1), (lo[1], lo[1])]:
                        if c0 - x > .01:
                            da, db = (hi[0] - lo[0] if x == lo[0] else 0.0), (hi[1] - lo[1] if c0 == lo[1] else 0.0)
                            c = (x + c0) / 2

                            def skew(P, da=da, db=db):
                                P = P.copy()
                                u = P[:, 2] > 0
                                P[u, 0] += np.where(P[u, 0] < 0, da, db)
                                return P
                            self.box(look, (c0 - x, thick, z1 - z0 + lap), (c, 0, m), r=r, rx=-math.degrees(math.atan2(thick * .8, b)) if lap else 0.0, along=0,
                                     taper=skew if abs(da) + abs(db) > 1e-6 else None)
                        x = max(x, c1)

    def _slant(self, look, x0, x1, z, za, zb, y, thick, r):
        """A standing board whose top follows a gable."""
        h = max(za, zb) - z

        def cut(P):
            P = P.copy()
            up = P[:, 2] > 0
            f = (P[up, 0] - (x0 - x1) / 2) / (x1 - x0)
            P[up, 2] += (za + (zb - za) * f) - max(za, zb)
            return P
        self.box(look, (x1 - x0, thick, h), ((x0 + x1) / 2, y, z + h / 2), r=r, taper=cut if abs(za - zb) > 1e-6 else None, along=2)

    def _panel(self, look, w, top, thick, holes=()):
        """A plain wall in x-z, for Far."""
        gable = abs(top(0) - (top(-w / 2) + top(w / 2)) / 2) > 1e-3
        pts = [(-w / 2, 0), (w / 2, 0), (w / 2, top(w / 2)), *([(0, top(0))] if gable else []), (-w / 2, top(-w / 2))]
        with self.kit.at_level("near"):
            p = self.kit.plate("w", look, np.asarray(pts, float), self.kit.SIDE, -thick / 2, thick / 2, 0.0, holes=[[(a, b), (c, b), (c, e), (a, e)] for a, b, c, e in holes])
        self.part(look, _outward(p), along=0)

    def wall(self, look, w, h, thick, at=(0, 0, 0), holes=(), rz=0.0, top=None):
        """A solid wall (brick, concrete, plain sheet), its foot's middle at ``at``; holes as in ``boards``."""
        with self.at(at, rz=rz):
            F = self.kit.SIDE
            ztop = (lambda x: h) if top is None else top
            q = [-w / 2, w / 2] if top is None else [-w / 2, 0.0, w / 2]
            pts = [(-w / 2, 0), (w / 2, 0)] + [(x, ztop(x)) for x in reversed(q)]
            with self.kit.at_level("near"):
                p = self.kit.plate("w", look, np.asarray(pts, float), F, -thick / 2, thick / 2, 0.0 if self.far or thick < .03 else .004,
                              holes=[[(a, b), (c, b), (c, e), (a, e)] for a, b, c, e in holes])
            p = _outward(p)
            self.part(look, p, along=0)

    def ribbed(self, look, w, h, at=(0, 0, 0), pitch=.076, depth=.018, round_=True, rz=0.0, rx=0.0, holes=(), top=None, thick=0.0, seam=False):
        """Corrugated sheet (or, ``round_`` False, sheet with trapezes; ``seam``: standing seams) in the plane x-z, its ribs upright, face to -y."""
        with self.at(at, rx=rx, rz=rz):
            ztop = (lambda x: h) if top is None else top
            if self.far:
                return self._panel(look, w, ztop, .01, holes)
            n = max(2, round(w / pitch))
            if seam:
                f, y = np.array([0, .46, .47, .53, .54]), np.array([0, 0, 1, 1, 0])
            elif round_:
                k = self.n(10, 6)
                f = np.arange(k) / k
                y = .5 - .5 * np.cos(2 * math.pi * f)
            else:
                f, y = np.array([0, .30, .42, .72, .86]), np.array([0, 0, 1, 1, 0])
            x = np.concatenate([(i + f) / n for i in range(n)] + [[1.0]]) * w - w / 2
            yy = -np.concatenate([np.tile(y, n), y[:1]]) * depth
            rows = sorted({0.0, *(q for a in holes for q in (a[1], a[3]) if 0 < q)})
            for z0, z1 in zip(rows, [*rows[1:], None]):
                keep = np.ones(len(x), bool)
                for a in holes:
                    if a[1] <= z0 < a[3]:
                        keep &= ~((x > a[0]) & (x < a[2]))
                for run in np.split(np.arange(len(x)), np.flatnonzero(np.diff(keep.astype(int))) + 1):
                    if len(run) < 2 or not keep[run[0]]:
                        continue
                    t = np.array([ztop(q) for q in x[run]]) if z1 is None else np.full(len(run), z1)
                    P = np.stack([np.stack([x[run], yy[run], np.full(len(run), z0)], 1), np.stack([x[run], yy[run], t], 1)], 1)
                    self.grid(look, P, thick, angle=50 if round_ else 20, g=np.stack([P[..., 2], P[..., 0], P[..., 1]], 2))

    def heap(self, look, w, d, h, at=(0, 0, 0), steep=1.0, rough=.12, lumps=3.0):
        """A heap of something loose, w x d at its foot."""
        a, b = self.n(64, 28, 8), self.n(16, 9, 3)
        q = np.linspace(0, 2 * math.pi, a, endpoint=False)
        s = np.linspace(0, 1, b + 1)[1:]
        ph = [self.rnd.uniform(0, 6.3) for _ in range(12)]

        def wob(x, y, k):
            return sum(math.pow(.6, i) * np.sin((x * math.cos(ph[i]) + y * math.sin(ph[i])) * k * (1.7 ** i) + ph[i + 6]) for i in range(5)) / 2.2
        rim = 1 + .10 * np.sin(2 * q + ph[0]) + .06 * np.sin(5 * q + ph[1])
        X, Y = np.outer(s, np.cos(q) * rim) * w / 2 * .92, np.outer(s, np.sin(q) * rim) * d / 2 * .92
        Z = h * np.power(1 - s, steep)[:, None] * (1 + rough * wob(X, Y, lumps * 2 / max(w, .1) * 2)) + h * rough * .5 * (wob(X, Y, 9 / max(w, .1) * 2) * (1 - s[:, None]) * s[:, None] * 3)
        Z[-1] = -.004
        V = np.concatenate([[[0, 0, h * (1 + rough * .3)]], np.stack([X, Y, Z], 2).reshape(-1, 3)])
        i, j = np.arange(a), (np.arange(a) + 1) % a
        T = [np.stack([np.zeros(a, int), 1 + i, 1 + j], 1)]
        for k in range(b - 1):
            u, v = 1 + k * a, 1 + (k + 1) * a
            T += [np.stack([u + i, v + i, v + j], 1), np.stack([u + i, v + j, u + j], 1)]
        V, T, N = self.kit.auto_smooth(V, np.concatenate(T), 70)
        with self.at(at):
            self.put(look, V, N, T, V)

    def bits(self, look, places, size, flat=.6, corners=8):
        """Stones, clods: a lumpy piece at every place [(x, y, z)], sizes about ``size``."""
        if self.far:
            places = places[::max(1, len(places) // 6)]
        import manifold3d as m3
        r = np.random.default_rng(self.rnd.randrange(1 << 30))
        shapes = []
        for _ in range(5):
            q = r.normal(size=(self.n(corners * 3, corners), 3))
            q /= np.linalg.norm(q, axis=1, keepdims=True)
            me = m3.Manifold.hull_points(q * (.5, .42, .5 * flat) * r.uniform(.85, 1.1, (len(q), 1))).to_mesh()
            V, T = np.asarray(me.vert_properties, float)[:, :3], np.asarray(me.tri_verts, int)
            shapes.append(self.kit.auto_smooth(V, T, self.n(40, 30)))
        for p in places:
            V, T, N = shapes[int(r.integers(5))]
            k = size * r.uniform(.6, 1.35)
            with self.at(p, rz=float(r.uniform(0, 360)), rx=float(r.uniform(-14, 14))):
                self.put(look, V * k, N, T, V * k)

    def leaves(self, look, places, size, curl=.25):
        """Loose leaves lying about: a bent diamond at each place, seen from both sides."""
        if self.far:
            places, curl = places[::max(1, len(places) // 20)], curl * .2
        lean = 6 if self.far else 25
        r = np.random.default_rng(self.rnd.randrange(1 << 30))
        L = np.array([[0, -.5, 0], [.28, -.1, 1], [0, .55, .1], [-.28, -.1, 1], [0, -.05, 0]])
        F = np.array([[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4]])
        for p in places:
            k = size * r.uniform(.6, 1.3)
            V = L * (k, k, k * curl * r.uniform(0, 1))
            with self.at(p, rx=float(r.uniform(-lean, lean)), ry=float(r.uniform(-lean, lean)), rz=float(r.uniform(0, 360))):
                self.put(look, V, np.tile([0, 0, 1.0], (5, 1)), F, V)

    def bolt(self, look, at, r=.006, out="z", h=None):
        """A bolt's or a screw's head; Close-up only."""
        if not self.close:
            return
        h = h or r * .7
        rx, ry = {"z": (0, 0), "-y": (90, 0), "y": (-90, 0), "x": (0, 90), "-x": (0, -90)}[out]
        with self.at(at, rx=rx, ry=ry):
            self.turned(look, [(0, 0), (r, 0), (r, h * .6), (r * .75, h), (0, h)], n=10, angle=50)

    def wheel(self, r, at, axis="y", w=.05, look="rubber", hub="steel", rim=.62):
        """A small wheel: tyre and disc."""
        k = w / 2
        t = [(r * rim, -k * .8), (r * .93, -k), (r, -k * .55), (r, k * .55), (r * .93, k), (r * rim, k * .8)]
        self.turned(look, t, at, axis=axis, n=self.n(40, 20, 8))
        self.turned(hub, [(0, -k * .5), (r * rim, -k * .7), (r * rim, k * .7), (0, k * .5)], at, axis=axis, n=self.n(32, 16, 8))
        if self.close:
            self.turned("steel", [(0, -k * 1.1), (r * .12, -k * 1.1), (r * .12, k * 1.1), (0, k * 1.1)], at, axis=axis, n=16)

    def other(self, thing: str, at=(0, 0, 0), rz=0.0, colour="", number=0, size=None, rx=0.0, ry=0.0, **choices):
        """Another thing inside this one, in a colour of its own."""
        from . import colour_of, things
        t = things()[thing]
        a = ask(t, size, colour, 0.0, number, **choices)
        c = colour_of(a)
        was, self.tint = self.tint, "#" + "".join(f"{round(255 * (12.92 * x if x <= .0031308 else 1.055 * x ** (1 / 2.4) - .055)):02x}" for x in c)
        try:
            with self.at(at, rx, ry, rz):
                t.draw(self, Asked(t, a))
        finally:
            self.tint = was

    # -- the whole
    def arrays(self) -> dict:
        """All of it as arrays; Far keeps the largest pieces within its limit."""
        rows = self.rows
        if self.far:
            most = LIMITS[self.a.thing.group][2]

            def area(q):
                _l, V, _n, T, *_ = q
                return float(np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1).sum()) / len(T) ** .5
            size = [area(q) for q in rows]
            lo, hi = np.array([q[1].min(0) for q in rows]), np.array([q[1].max(0) for q in rows])
            out = []                                                 # the pieces that make its size come first: one at each side
            for k in range(3):
                for reach, end in ((-lo[:, k], -lo[:, k].min()), (hi[:, k], hi[:, k].max())):
                    there = np.flatnonzero(reach > end - .02 * float(np.ptp(np.concatenate([lo[:, k], hi[:, k]]))) - 1e-6)
                    out.append(max(there, key=lambda i: size[i]))
            keep, n = set(), 0
            for i in dict.fromkeys(out + sorted(range(len(rows)), key=lambda i: -size[i])):
                if n + len(rows[i][3]) <= most:
                    keep.add(i)
                    n += len(rows[i][3])
            rows = [q for i, q in enumerate(rows) if i in keep]
        names = sorted({q[0] for q in rows})
        out = {k: [] for k in ("V", "N", "T", "g", "edge", "tone", "mat")}
        n = 0
        for look, V, N, T, g, e, tone in rows:
            out["V"].append(V), out["N"].append(N), out["T"].append(T + n), out["g"].append(g), out["edge"].append(e)
            out["tone"].append(np.full(len(V), tone)), out["mat"].append(np.full(len(T), names.index(look)))
            n += len(V)
        got = {k: np.concatenate(v) for k, v in out.items()}
        N = got["N"]
        got["N"] = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
        got["names"] = names
        return got


NO_COLOUR = ("zinc", "steel", "chrome", "alu", "rusty", "rubber", "glass", "milk", "water", "glow")               # looks that have their own
FACED = ("brick", "concrete", "tiles", "slab", "stone")            # looks laid on a wall by its face: u across, v up


def faced(V, N) -> np.ndarray:
    k = np.argmax(np.abs(N), axis=1)
    u = np.where(k == 0, V[:, 1], V[:, 0])
    v = np.where(k == 2, V[:, 1], V[:, 2])
    return np.stack([u, v, np.zeros(len(V))], 1)


def _curve(P, r, k, closed=False):
    """A smooth way through the points (Catmull-Rom), its radius with it."""
    R = np.broadcast_to(np.asarray(r, float), (len(P),))
    Q = np.concatenate([P, R[:, None]], 1)
    Q = np.concatenate([Q[-1:], Q, Q[:2]]) if closed else np.concatenate([[2 * Q[0] - Q[1]], Q, [2 * Q[-1] - Q[-2]]])
    s = np.linspace(0, 1, k, endpoint=False)[:, None]
    out = [.5 * (2 * b + (c - a) * s + (2 * a - 5 * b + 4 * c - e) * s * s + (3 * b - a - 3 * c + e) * s ** 3) for a, b, c, e in zip(Q, Q[1:], Q[2:], Q[3:])]
    out = np.concatenate(out if closed else [*out, Q[-2:-1]])
    return out[:, :3], np.maximum(out[:, 3], .0005)


def _fewer(prof, most) -> list:
    """An outline with fewer points: those that shape it least are left out first."""
    p = [np.asarray(q, float) for q in prof]
    P = np.array(p)
    must = {tuple(P[k]) for k in (P[:, 0].argmax(), P[:, 1].argmin(), P[:, 1].argmax())}              # its width and its height stay
    while len(p) > most:
        bend = [9e9 if tuple(b) in must else abs((b - a)[0] * (c - a)[1] - (b - a)[1] * (c - a)[0]) for a, b, c in zip(p, p[1:], p[2:])]
        del p[int(np.argmin(bend)) + 1]
    return p


def _span(top, xs, z):
    """Where a wall between xs is at least z high: (from, to) or None."""
    q = np.linspace(xs[0], xs[1], 401)
    ok = q[np.array([top(x) for x in q]) >= z - 1e-9]
    return (float(ok[0]), float(ok[-1])) if len(ok) > 1 else None


def _outward(p):
    """The same piece with its faces and its normals to the outside."""
    c = np.cross(p.V[p.T[:, 1]] - p.V[p.T[:, 0]], p.V[p.T[:, 2]] - p.V[p.T[:, 0]])
    if np.einsum("ij,ij->i", p.V[p.T[:, 0]], c).sum() < 0:
        p.T, c = p.T[:, ::-1], -c
    if (np.einsum("ij,ij->i", c, p.N[p.T[:, 0]]) < 0).mean() > .5:
        p.N = -p.N
    return p


def _nearest(V2, V, G):
    """The rows of G at the points V2 (each one of V, split at sharp edges)."""
    key = {tuple(q): i for i, q in enumerate(np.round(V, 7).tolist())}
    return G[[key[tuple(q)] for q in np.round(V2, 7).tolist()]]


def draw(t: Thing, a: dict, level: str) -> dict:
    q = Asked(t, a)
    d = Draw(level, q)
    t.draw(d, q)
    return d.arrays()
