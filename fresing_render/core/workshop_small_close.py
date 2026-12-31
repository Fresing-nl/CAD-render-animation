"""The small things outside a workshop from 0.5 – 5 m: their Close-up forms (task 0860c round 2; the rule:
``tasks/0918-close-up-for-what-stands-beside.md``). No Blender. Hand-over note: ``tasks/0860/SMALL-API.md``.

``shape(T, B, item)`` = the pieces (``vehicles.kit.Part``: points, triangles, normals, a material's name) of one item of
``workshop_wall_fittings.layout(T, key)``, in the building's coordinates. It is drawn from the item's own numbers (``Item.close``),
so size, place and what moves are Normal's; it stays in the boxes the item takes. Made only when a picture needs it.

Drawn on a wall in (k, v, z) as ``workshop_wall_fittings.Face`` has them: to the right seen from outside, out of the wall, up.
Material names (``blender/maker_looks_small_close.py`` answers them): ``paint <colour>`` · ``plastic <colour>`` · ``galv`` ·
``steel`` (stainless, zinc) · ``alu`` · ``brass`` · ``copper`` · ``rubber`` · ``cable`` · ``seal`` · ``concrete`` · ``iron`` ·
``dark`` · ``tape <colour>`` · ``rust`` / ``dirt`` / ``lime`` (a run on the wall, see-through) · ``logo`` · ``lamp:<role>``.
"""

from __future__ import annotations

import math
import zlib

import manifold3d as m3
import numpy as np

from . import workshop_wall_fittings as S
from .vehicles import kit as K

MOST = {"small": 40000, "middle": 120000, "large": 250000}           # the rule's triangles at Close-up
SIZE = {"lamp": "small", "bollard": "small", "corner": "small", "plate": "small", "entrance": "small", "sign": "small",
        "louvre": "small", "cowl": "small", "ridge": "small", "tap": "small", "foot": "small", "bin": "small",
        "meter": "middle", "tray": "middle", "unit": "middle", "lid": "middle", "ladder": "middle", "extract": "large"}
ALONG = (0.0, 1.0, 0.0)
UP = (0.0, 0.0, 1.0)


# ----------------------------------------------------------------------------------------------------------------------
# the pencil box
# ----------------------------------------------------------------------------------------------------------------------

def _turn_to(d) -> np.ndarray:
    """A rotation that takes +z to ``d``."""
    z = np.asarray(d, float)
    z = z / np.linalg.norm(z)
    x = np.cross((0.0, 0.0, 1.0) if abs(z[2]) < 0.9 else (0.0, 1.0, 0.0), z)
    x /= np.linalg.norm(x)
    return np.stack([x, np.cross(z, x), z], 1)


def fillet(pts, r: float, seg: int = 4) -> np.ndarray:
    """An open line (2D or 3D) with its corners rounded by ``r``."""
    P = [np.asarray(p, float) for p in pts]
    out = [P[0]]
    for a, p, b in zip(P[:-2], P[1:-1], P[2:]):
        u, w = a - p, b - p
        lu, lw = np.linalg.norm(u), np.linalg.norm(w)
        u, w = u / lu, w / lw
        ang = math.acos(max(-1.0, min(1.0, float(u @ w))))
        if ang > math.pi - 0.02 or r <= 0:
            out.append(p)
            continue
        d = min(r / math.tan(ang / 2), 0.48 * lu, 0.48 * lw)
        p0, p1 = p + u * d, p + w * d
        for i in range(seg + 1):                                             # a quadratic through both ends is round enough
            t = i / seg
            c = (1 - t) ** 2 * p0 + 2 * t * (1 - t) * (p + (p0 + p1 - 2 * p) * 0.14) + t * t * p1
            out.append(c)
    return np.array(out + [P[-1]])


def ribbon(pts, t: float, r: float = 0.004, seg: int = 3) -> np.ndarray:
    """The closed outline of sheet metal ``t`` thick bent along the 2D line ``pts``, bends of radius ``r``."""
    P = fillet(pts, r, seg)
    d = np.diff(P, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    n = np.stack([-d[:, 1], d[:, 0]], 1)
    m = np.concatenate([n[:1], n[:-1] + n[1:], n[-1:]])
    m /= np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-9)
    side = np.concatenate([n[:1], n])
    m /= np.maximum(np.einsum("ij,ij->i", m, side), 0.5)[:, None]
    return np.concatenate([P + m * t / 2, (P - m * t / 2)[::-1]])


class Kit:
    """Collects the pieces of one thing."""

    def __init__(self, seed: int = 0):
        self.parts: list = []
        self.rng = np.random.default_rng(seed)

    # -- the simple shapes -------------------------------------------------------------------------------------------
    def put(self, p) -> None:
        self.parts.append(p)

    def box(self, k0, k1, v0, v1, z0, z1, m, r=0.002, seg=2) -> None:
        size = (k1 - k0, v1 - v0, z1 - z0)
        self.put(K.rbox("", m, size, ((k0 + k1) / 2, (v0 + v1) / 2, (z0 + z1) / 2), min(r, 0.45 * min(size)), seg))

    def turn(self, prof, at, d, m, n=32, angle=32.0) -> None:
        """``prof`` = [(radius, along)] turned round the line through ``at`` along ``d``."""
        P = np.asarray(prof, float)
        a = np.arange(n) * 2 * math.pi / n
        V = np.stack([np.outer(P[:, 0], np.cos(a)), np.outer(P[:, 0], np.sin(a)), np.repeat(P[:, 1:2], n, 1)], 2).reshape(-1, 3)
        i = np.arange(n)
        j = (i + 1) % n
        T = np.concatenate([np.concatenate([np.stack([q * n + i, q * n + j, q * n + n + j], 1),
                                            np.stack([q * n + i, q * n + n + j, q * n + n + i], 1)]) for q in range(len(P) - 1)])
        V, T = K.weld(V, T, 1e-7)
        c = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
        if np.einsum("ij,ij->i", V[T[:, 0]] - V.mean(0), c).sum() < 0:
            T = T[:, ::-1]
        self.put(K.part("", m, V, T, angle).moved(_turn_to(d), at))

    def tube(self, pts, r, m, n=12, bend=0.0, seg=6, caps=True) -> None:
        P = fillet(pts, bend, seg) if bend else np.asarray(pts, float)
        keep = np.concatenate([[True], np.linalg.norm(np.diff(P, axis=0), axis=1) > 1e-6])
        self.put(K.tube("", m, P[keep], r, n, caps=caps))

    def push(self, outline, o, eu, ev, ew, long, m, angle=35.0) -> None:
        """A closed 2D outline in the plane (eu, ev) at ``o``, pushed ``long`` along ``ew``."""
        S2 = np.asarray(outline, float)
        if np.sum(S2[:, 0] * np.roll(S2[:, 1], -1) - np.roll(S2[:, 0], -1) * S2[:, 1]) < 0:
            S2 = S2[::-1]
        o, eu, ev, ew = (np.asarray(q, float) for q in (o, eu, ev, ew))
        base = o + S2[:, :1] * eu + S2[:, 1:] * ev
        n = len(S2)
        V = np.concatenate([base, base + ew * long])
        i = np.arange(n)
        j = (i + 1) % n
        cap = np.asarray(m3.triangulate([S2]), int)
        T = np.concatenate([np.stack([i, j, n + j], 1), np.stack([i, n + j, n + i], 1), cap[:, ::-1], cap + n])
        if np.cross(eu, ev) @ ew < 0:
            T = T[:, ::-1]
        self.put(K.part("", m, V, T, angle))

    def frame(self, k0, k1, z0, z1, section, m, closed=True) -> None:
        """A mitred frame: ``section`` = a closed outline [(inwards, v)] carried round the rectangle."""
        S2 = np.asarray(section, float)
        n = len(S2)
        rows = [np.stack([np.full(n, k) + sk * S2[:, 0], S2[:, 1], np.full(n, z) + sz * S2[:, 0]], 1)
                for k, z, sk, sz in ((k0, z0, 1, 1), (k1, z0, -1, 1), (k1, z1, -1, -1), (k0, z1, 1, -1))]
        V, i = np.concatenate(rows), np.arange(n)
        j = (i + 1) % n
        T = np.concatenate([np.concatenate([np.stack([a * n + i, a * n + j, b * n + j], 1),
                                            np.stack([a * n + i, b * n + j, b * n + i], 1)]) for a, b in ((0, 1), (1, 2), (2, 3), (3, 0))])
        if np.einsum("ij,ij->i", V[T[:, 0]] - V.mean(0), np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])).sum() < 0:
            T = T[:, ::-1]
        self.put(K.part("", m, V, T, 35.0))

    def cut(self, cs, v0, v1, m, bevel=0.0, frame=K.SIDE) -> None:
        """A flat plate from a ``CrossSection`` seen from outside (k, z), from depth v0 to v1; its front edge broken."""
        if bevel:
            M = K.prism(cs, frame, v0, v1 - bevel) + K.prism(cs.offset(-bevel, m3.JoinType.Round, 2.0, 16), frame, v0, v1)
        else:
            M = K.prism(cs, frame, v0, v1)
        me = M.to_mesh()
        self.put(K.part("", m, np.asarray(me.vert_properties, float)[:, :3], np.asarray(me.tri_verts, int), 50))

    def patch(self, pts, m) -> None:
        """Four points (k, v, z) with a picture or a run on them: uv from its first point across and up."""
        V = np.asarray(pts, float)
        n = np.cross(V[1] - V[0], V[2] - V[0])
        q = K.Part("", m, V, np.array([[0, 1, 2], [0, 2, 3]]), np.repeat((n / np.linalg.norm(n))[None], 4, 0))
        if n[1] < 0:                                                         # it faces out of the wall
            q.T, q.N = q.T[:, ::-1], -q.N
        q.uv = np.array([(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])
        self.put(q)

    # -- fixings -----------------------------------------------------------------------------------------------------
    def screw(self, at, d=ALONG, s=1.0, rubber=False, m="steel") -> None:
        """A hexagon self-driller with a washer under its head (``s`` = 1: 8 mm across flats), a rubber ring under that."""
        h = 0.0
        if rubber:
            self.turn([(0.0, 0.0), (0.0078 * s, 0.0), (0.0082 * s, 0.0012 * s), (0.0074 * s, 0.0022 * s), (0.0, 0.0022 * s)], at, d,
                      "rubber", 20)
            h = 0.0020 * s
        self.turn([(0.0, h), (0.0072 * s, h), (0.0075 * s, h + 0.0004 * s), (0.0072 * s, h + 0.0013 * s), (0.0, h + 0.0015 * s)],
                  at, d, m, 20)
        self._hex(at, d, 0.0046 * s, h + 0.0013 * s, h + 0.0055 * s, m)

    def _hex(self, at, d, r, z0, z1, m) -> None:
        """A hexagon head with its corners turned off."""
        c = 0.12 * r
        turn = float(self.rng.uniform(0, math.pi / 3))
        rows = [(r, z0, 0.0), (r, z1 - 1.6 * c, 0.0), (0.87 * r, z1, 0.0)]
        a = turn + np.arange(6) * math.pi / 3
        V = [np.stack([q * np.cos(a), q * np.sin(a), np.full(6, z)], 1) for q, z, _ in rows] + [np.array([[0, 0, z1]])]
        i = np.arange(6)
        j = (i + 1) % 6
        T = [np.stack([q * 6 + i, q * 6 + j, q * 6 + 6 + j], 1) for q in (0, 1)] + \
            [np.stack([q * 6 + i, q * 6 + 6 + j, q * 6 + 6 + i], 1) for q in (0, 1)] + [np.stack([12 + i, 12 + j, np.full(6, 18)], 1)]
        self.put(K.part("", m, np.concatenate(V), np.concatenate(T), 20).moved(_turn_to(d), at))

    def bolt(self, at, d=ALONG, size=0.010, thread=0.010, m="steel") -> None:
        """A washer, a nut and the end of a threaded rod (``size`` = its diameter)."""
        q = size
        self.turn([(0.0, 0.0), (1.0 * q, 0.0), (1.02 * q, 0.03 * q), (1.0 * q, 0.2 * q), (0.0, 0.2 * q)], at, d, m, 24)
        self._hex(at, d, 0.95 * q, 0.2 * q, 1.0 * q, m)
        if thread > 0:                                                       # turns of thread as rings 1.5 mm apart
            p, rows, z = 0.15 * q, [(0.0, 0.5 * q)], 0.9 * q
            top = 1.0 * q + thread
            while z < top - p:
                rows += [(0.43 * q, z), (0.5 * q, z + p / 2)]
                z += p
            self.turn(rows + [(0.42 * q, top), (0.0, top)], at, d, m, 14, 20.0)

    def weld(self, pts, r, m, closed=False, long=0.9, sides=7) -> None:
        """A weld bead: a rope of small scales along ``pts``."""
        P = np.asarray(pts, float)
        if closed:
            P = np.concatenate([P, P[:1]])
        L = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        n = max(3, int(L[-1] / (long * r)))
        t = np.linspace(0, L[-1], n + 1)
        Q = np.stack([np.interp(t, L, P[:, c]) for c in range(3)], 1)
        k = np.arange(n + 1)
        R = r * (1.0 + 0.13 * np.where(k % 3 == 0, 1.0, np.where(k % 3 == 1, 0.2, -0.5)) + self.rng.uniform(-0.05, 0.05, n + 1))
        self.put(K.tube("", m, Q, R, sides, caps=not closed))

    def bead(self, k0, k1, z0, z1, r=0.004, v=0.0015) -> None:
        """Sealant run round a rectangle on the wall."""
        c = np.array([(k0, z0), (k1, z0), (k1, z1), (k0, z1), (k0, z0)])
        L = np.concatenate([[0.0], np.cumsum(np.abs(np.diff(c, axis=0)).sum(1))])
        n = max(12, int(L[-1] / 0.02))
        t = np.linspace(0, L[-1], n + 1)
        w = self.rng.uniform(-1, 1, n + 1) * 0.0006
        P = np.stack([np.interp(t, L, c[:, 0]) + w, np.full(n + 1, v), np.interp(t, L, c[:, 1]) + w[::-1]], 1)
        self.put(K.tube("", "seal", P, r * self.rng.uniform(0.82, 1.15, n + 1), 7))

    def run(self, k, z, w, long, m="rust", v=0.0012) -> None:
        """What rain washed down the wall from (k, z)."""
        self.patch([(k - w / 2, v, z - long), (k + w / 2, v, z - long), (k + w / 2, v, z), (k - w / 2, v, z)], m)

    def text(self, text, k, z, high, v0, v1, m, fat=0.075, bevel=0.0) -> None:
        """``text`` centred on k, its foot at z: letters with round corners from depth v0 to v1."""
        cs = m3.CrossSection()
        x, u, t = k - S.text_width(text) * high / 2, high / 6.0, high * fat
        for c in text:
            if c == " ":
                x += 0.55 * high
                continue
            thin, shapes = c in "I.", []
            for stroke in S.FONT.get(c, "03 43").split("|"):
                P = [np.array([(int(q[0]) - (2 if thin else 0)) * u + (0.07 * high if thin else 0.0), int(q[1]) * u]) for q in stroke.split()]
                runs, row = [], [P[0]]                                       # wide corners are curves, the others mitres
                for _a, _p, _b in zip(P[:-2], P[1:-1], P[2:]):
                    e, f = (_a - _p) / np.linalg.norm(_a - _p), (_b - _p) / np.linalg.norm(_b - _p)
                    row.append(_p)
                    if e @ f > -0.5:
                        runs.append(row)
                        row = [_p]
                        half = math.acos(max(-1.0, min(1.0, float(e @ f)))) / 2         # the outer corner to its point
                        ne, nf = np.array([-e[1], e[0]]), np.array([-f[1], f[0]])
                        ne, nf = ne * (-1 if ne @ f > 0 else 1), nf * (-1 if nf @ e > 0 else 1)
                        tip = _p - (e + f) / np.linalg.norm(e + f) * t / math.sin(half)
                        shapes.append(m3.CrossSection([np.array([_p, _p + ne * t, tip, _p + nf * t])], m3.FillRule.NonZero))
                runs.append(row + [P[-1]])
                ring = len(P) > 2 and np.allclose(P[0], P[-1])
                for Q in runs:
                    if ring and len(runs) == 1:                              # an O: start in the middle of a straight
                        half = (Q[1] + Q[2]) / 2
                        Q = [half, *Q[2:], Q[1], half]
                    Q = fillet(Q, 1.8 * u, 12) if len(Q) > 2 else np.array(Q)
                    free = [ends_at is not None and min(ends_at, 6 * u - ends_at) < 0.01 * u for ends_at in (
                        Q[0][1] if np.allclose(Q[0], P[0]) and not ring else None, Q[-1][1] if np.allclose(Q[-1], P[-1]) and not ring else None)]
                    for i, (_a, _b) in enumerate(zip(Q[:-1], Q[1:])):
                        d = (_b - _a) / max(np.linalg.norm(_b - _a), 1e-9)
                        slant = 1.0 + 1.6 * abs(d[0]) * (abs(d[1]) > 0.2)    # a leaning leg reaches further and is cut level
                        _a = _a - d * (t * slant if i == 0 and free[0] else 0.0)
                        _b = _b + d * (t * slant if i == len(Q) - 2 and free[1] else 0.0)
                        q = np.array([-d[1], d[0]]) * t
                        shapes.append(m3.CrossSection([np.array([_a - q, _b - q, _b + q, _a + q])]))
                    shapes += [m3.CrossSection.circle(t, 24).translate(_p) for _p in Q[1:-1]]
                    if ring and len(runs) == 1:
                        shapes.append(m3.CrossSection.circle(t, 24).translate(Q[0]))
            page = m3.CrossSection.square((3 * high, 6 * u + 2 * t)).translate((-high, -t))
            cs = cs + (m3.CrossSection.batch_boolean(shapes, m3.OpType.Add) ^ page).translate((x, z))
            x += (0.34 if thin else 0.9) * high
        cs = cs.simplify(high * 0.002)
        self.cut(cs, v0, v1, m, bevel)

    def wires(self, rows, r, m, n=5) -> None:
        """Many straight thin wires [(a, b)] as one piece."""
        A, B = np.asarray([q[0] for q in rows], float), np.asarray([q[1] for q in rows], float)
        d = B - A
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        e = np.cross(d, np.where(np.abs(d[:, 1:2]) < 0.9, [[0.0, 1.0, 0.0]], [[1.0, 0.0, 0.0]]))
        e /= np.linalg.norm(e, axis=1, keepdims=True)
        f = np.cross(d, e)
        a = np.arange(n) * 2 * math.pi / n
        O = np.cos(a)[None, :, None] * e[:, None] + np.sin(a)[None, :, None] * f[:, None]
        V = np.concatenate([A[:, None] + r * O, B[:, None] + r * O], 1).reshape(-1, 3)
        N = np.concatenate([O, O], 1).reshape(-1, 3)
        i = np.arange(n)
        j = (i + 1) % n
        one = np.concatenate([np.stack([i, j, n + j], 1), np.stack([i, n + j, n + i], 1)])
        T = (one[None] + np.arange(len(A))[:, None, None] * 2 * n).reshape(-1, 3)
        self.put(K.Part("", m, V, T, N))

    def copies(self, parts, places) -> None:
        for p in parts:
            self.put(K.join([p.moved(t=t) for t in places]))

    def sub(self) -> "Kit":
        k = Kit()
        k.rng = self.rng
        return k


def _rings(n: int, r: float, turn: float = 0.0):
    return [(r * math.cos(turn + 2 * math.pi * i / n), r * math.sin(turn + 2 * math.pi * i / n)) for i in range(n)]


def _anchors(g: Kit, points, v, size=0.010) -> None:
    for k, z in points:
        g.bolt((k, v, z), ALONG, size, 0.8 * size)


# ----------------------------------------------------------------------------------------------------------------------
# the kinds: fn(g, F, **numbers)
# ----------------------------------------------------------------------------------------------------------------------

def lamp(g: Kit, F, x, z, w, h, d, what) -> None:
    """An LED flood lamp: cast housing with cooling fins, a framed glass, its chips, a hinged arm on a wall box, its cable."""
    c, s = math.cos(S.TIP), math.sin(S.TIP)
    q = g.sub()                                                              # tilted: side, along its aim, up
    fw, fh, deep = w * 1.03, h * 1.03, 0.5 * h
    hole = K.cross(K.rect(-w / 2 + 0.016, -h / 2 + 0.016, w / 2 - 0.016, h / 2 - 0.016, 0.010, 5))
    ring = K.cross(K.rect(-fw / 2, -fh / 2, fw / 2, fh / 2, 0.016, 6))
    q.cut(ring - hole, -0.014, 0.008, S_PAINT, 0.0015)
    q.box(-w / 2 + 0.006, w / 2 - 0.006, -0.040, -0.014, -h / 2 + 0.006, h / 2 - 0.006, S_PAINT, 0.004)
    q.cut(hole.offset(0.001), -0.001, 0.002, "lamp:lens")
    pane = q.parts[-1]                                                       # one sheet: a pane with two sides traps the light
    front = pane.V[pane.T][:, :, 1].min(1) > 0.0019
    q.parts[-1] = K.part("", pane.mat, pane.V, pane.T[front], 50)
    q.cut(hole, -0.0139, -0.011, "lamp:reflector")
    pitch = 0.026 if h < 0.2 else 0.032
    nx, nz = max(2, int((w - 0.05) / pitch)), max(2, int((h - 0.05) / pitch))
    for i in range(nx):
        for j in range(nz):
            at = ((i - (nx - 1) / 2) * pitch, -0.0112, (j - (nz - 1) / 2) * pitch)
            q.turn([(0.0095, 0.0), (0.0088, 0.0030), (0.0062, 0.0058), (0.0, 0.0072)], at, ALONG, "lamp:source", 16, 60)
            q.turn([(0.0100, 0.0), (0.0118, 0.0), (0.0112, 0.0022), (0.0100, 0.0010)], at, ALONG, "alu", 16)
    for sk in (-1, 1):
        for sz in (-1, 1):
            q.screw((sk * (fw / 2 - 0.0075), 0.008, sz * (fh / 2 - 0.0075)), ALONG, 0.55)
    back = -0.95 * deep
    n = int((w - 0.03) / 0.0115)
    for i in range(n):                                                       # the fins, lower beside the driver's lid
        k = -w / 2 + 0.018 + (w - 0.036) * i / (n - 1)
        low = abs(k) < 0.038
        q.box(k - 0.0013, k + 0.0013, back * (0.72 if low else 1.0), -0.038, -h / 2 + 0.012, h / 2 - 0.012, S_PAINT, 0.0009, 1)
    q.box(-0.036, 0.036, back * 1.0, back * 0.55, -0.032, 0.032, S_PAINT, 0.005, 3)
    for sk in (-1, 1):
        for sz in (-1, 1):
            q.screw((sk * 0.029, back, sz * 0.025), (0, -1, 0), 0.4)
    R = np.array([[1, 0, 0], [0, c, s], [0, -s, c]])
    g.parts += [p.moved(R, (x, d, z)) for p in q.parts]
    zb, vb = z + deep * s, d - deep * c
    g.box(x - 0.05, x + 0.05, 0.0, 0.024, zb - 0.05, zb + 0.05, S_PAINT, 0.004, 3)                      # the wall box
    g.box(x - 0.047, x + 0.047, 0.0236, 0.027, zb - 0.047, zb + 0.047, S_PAINT, 0.0012)
    for sk in (-1, 1):
        for sz in (-1, 1):
            g.screw((x + sk * 0.038, 0.027, zb + sz * 0.038), ALONG, 0.5)
    g.bead(x - 0.051, x + 0.051, zb - 0.051, zb + 0.051, 0.003)
    if vb > 0.045:                                                           # the arm with its hinge
        g.box(x - 0.017, x + 0.017, 0.026, vb - 0.004, zb - 0.017, zb + 0.017, S_PAINT, 0.004, 3)
        for sk in (-1, 1):
            g.box(x + sk * 0.0215 - 0.004, x + sk * 0.0215 + 0.004, vb - 0.022, vb + 0.030, zb - 0.021, zb + 0.021, S_PAINT, 0.0035)
            g.bolt((x + sk * 0.0255, vb + 0.004, zb), (sk, 0, 0), 0.007, 0.0)
    k = x + 0.036                                                            # the cable: a gland in the box, a drip loop, a gland in the lid
    end = R @ np.array([0.030, back * 0.92, -0.036]) + np.array([x, d, z])
    g.turn([(0.0, 0.0), (0.0085, 0.0), (0.0085, 0.006), (0.0068, 0.007), (0.0064, 0.013), (0.0, 0.013)], (k, 0.0135, zb - 0.049),
           (0, 0, -1), "plastic RAL 9005", 16)
    g.turn([(0.0, 0.0), (0.0080, 0.0), (0.0080, 0.006), (0.0060, 0.012), (0.0, 0.012)], end, R @ np.array([0, 0, -1.0]), "plastic RAL 9005", 16)
    e2 = end + R @ np.array([0, 0, -0.018])
    lowest = max(z - 0.53 * h * c, min(zb - 0.085, e2[2] - 0.004))
    g.put(K.tube("", "cable", [(k, 0.0135, zb - 0.050), (k, 0.0145, (zb - 0.05 + lowest) / 2), (k, 0.6 * 0.0145 + 0.4 * e2[1], lowest),
                               (x + 0.033, 0.25 * 0.0145 + 0.75 * e2[1], min(lowest + 0.006, e2[2])), e2, end], 0.0042, 10, spline=8))
    g.run(x, zb - 0.052, 0.09, 0.34)


S_PAINT = "paint " + S.DARK.partition(" ")[2]


def bollard(g: Kit, F, x, v) -> None:
    """A steel post: paint and black tape in its bands, a pressed cap welded on, set in grout; scraped at bumper height."""
    n, r = 72, 0.0795
    a = np.arange(n) * 2 * math.pi / n
    dents = [(g.rng.uniform(0.6, 2.5), g.rng.uniform(0.32, 0.62), g.rng.uniform(0.002, 0.005)) for _ in range(2)]

    def skin(z0, z1, rr, m, lip=0.0) -> None:
        zs = np.concatenate([[z0, z0 + 0.0012], np.linspace(z0 + 0.01, z1 - 0.01, max(4, int((z1 - z0) / 0.012))), [z1 - 0.0012, z1]])
        R = np.full((len(zs), n), rr)
        R[[0, -1]] -= lip
        for ang, h, deep in dents:
            da = np.abs((a - ang + math.pi) % (2 * math.pi) - math.pi) * r
            R -= deep * np.exp(-(da[None] / 0.030) ** 2 - ((zs[:, None] - h) / 0.022) ** 2)
        V = np.stack([x + R * np.cos(a), v + R * np.sin(a), np.repeat(zs[:, None], n, 1)], 2).reshape(-1, 3)
        i = np.arange(n)
        j = (i + 1) % n
        T = np.concatenate([np.concatenate([np.stack([q * n + i, q * n + j, q * n + n + j], 1), np.stack([q * n + i, q * n + n + j, q * n + n + i], 1)])
                            for q in range(len(zs) - 1)])
        g.put(K.part("", m, V, T, 35))
    skin(-0.05, 1.002, r - 0.0006, "scraped RAL 1023")
    for z0, z1 in ((0.30, 0.48), (0.66, 0.84)):
        skin(z0, z1, r, "scraped tape RAL 9005", 0.0006)
    g.turn([(r - 0.002, 0.0), (r - 0.0022, 0.010), (r * 0.93, 0.024), (r * 0.76, 0.037), (r * 0.5, 0.045), (r * 0.22, 0.0485), (0.0, 0.049)],
           (x, v, 1.0), UP, "scraped RAL 1023", 64, 45)
    g.weld([(x + (r - 0.0015) * c, v + (r - 0.0015) * s, 1.003) for c, s in _rings(64, 1.0)], 0.0022, "scraped RAL 1023", True)
    zs = [(r - 0.004, -0.06), (0.084, -0.06), (0.0848, 0.004), (0.083, 0.0068), (0.0806, 0.0045), (r - 0.004, 0.003)]
    g.turn(zs, (x, v, 0.0), UP, "concrete", 48, 50)


def corner(g: Kit, F, k0, k1) -> None:
    """A rubber guard in five colours, each with a groove to the next, held by countersunk screws."""
    left = k0 < 0
    for j in range(5):
        z0, z1 = 0.02 + 1.28 * j / 5, 0.02 + 1.28 * (j + 1) / 5
        m = "tape RAL 9005" if j % 2 else "plastic RAL 1023"
        prof = [(0.0, 0.0), (0.0, 0.034), (0.006, 0.040), (k1 - k0 - 0.018, 0.040), (k1 - k0 - 0.002, 0.024), (k1 - k0, 0.0)]
        prof = K.rounded(prof, [0, 0.004, 0.004, 0.008, 0.006, 0], 4)
        o, eu = ((k0, 0.0, z0), (1, 0, 0)) if left else ((k1, 0.0, z0), (-1, 0, 0))
        g.push(prof, (o[0], o[1], z0 + 0.0012), eu, ALONG, UP, z1 - z0 - 0.0024, m, 40)
        at = (k0 + 0.055 if left else k1 - 0.055, 0.0402, (z0 + z1) / 2)
        if j % 2 == 0:
            g.turn([(0.0125, 0.0), (0.0118, 0.0008), (0.0070, -0.0040), (0.0, -0.0040)], at, ALONG, "steel", 24)
            g._hex(at, ALONG, 0.0045, -0.0042, -0.0010, "steel")


def plate(g: Kit, F, x, z, a, text) -> None:
    """A number on a white plate: raised figures, four screws, a grey rim."""
    h = a / 2
    big = a > 0.4
    g.cut(K.cross(K.rect(x - h, z - h, x + h, z + h, 0.05 * a, 6)), 0.004, 0.0195, "paint RAL 9016", 0.0015)
    rim = K.cross(K.rect(x - h + 0.02 * a, z - h + 0.02 * a, x + h - 0.02 * a, z + h - 0.02 * a, 0.04 * a, 6))
    g.cut(rim - rim.offset(-0.012 * a), 0.0190, 0.0202, "paint RAL 9005")
    g.box(x - h + 0.01, x + h - 0.01, 0.0, 0.005, z - h + 0.01, z + h - 0.01, "seal", 0.001)
    g.text(text, x, z - a * 0.32, a * (0.64 if len(text) < 2 else 0.5), 0.0192, 0.0235 if big else 0.0215, "paint RAL 9005", bevel=0.0006)
    for sk in (-1, 1):
        for sz in (-1, 1):
            g.screw((x + sk * (h - 0.075 * a), 0.0196, z + sz * (h - 0.075 * a)), ALONG, 1.0 if big else 0.6)
            g.run(x + sk * (h - 0.075 * a), z - h, 0.03, 0.22 if big else 0.10, "dirt")


def sign(g: Kit, F, x, w, high, z, text, logo, face, ink) -> None:
    """A folded aluminium tray on two rails, built-up letters that stand off it, screws in its edges."""
    face, ink = ("paint " + q.partition(" ")[2] for q in (face, ink))
    k0, k1, z1 = x - w / 2, x + w / 2, z + high
    g.cut(K.cross(K.rect(k0, z, k1, z1, 0.006, 4)), 0.094, 0.100, face, 0.0022)
    sheet = ribbon([(0.0, 0.0975), (0.0, 0.052), (0.028, 0.052)], 0.002, 0.004)
    g.frame(k0 + 0.001, k1 - 0.001, z + 0.001, z1 - 0.001, sheet, face)
    g.box(k0 + 0.02, k1 - 0.02, 0.090, 0.0945, z + 0.02, z1 - 0.02, "alu", 0.001)
    for sg in (-1, 1):
        k = x + sg * w * 0.35
        c = ribbon([(-0.022, 0.050), (-0.030, 0.050), (-0.030, 0.004), (0.030, 0.004), (0.030, 0.050), (0.022, 0.050)], 0.0025, 0.004)
        g.push(c, (k, 0.0, z + 0.05), (1, 0, 0), ALONG, UP, high - 0.10, "galv")
        for q in (z + 0.11, z1 - 0.11):
            g.bolt((k, 0.0055, q), ALONG, 0.010, 0.008)
            g.screw((k + sg * 0.012, 0.0995, q if q > z + high / 2 else z + 0.022), ALONG, 0.9, True)
        g.run(k, z + 0.05, 0.06, min(0.9, z - F.foot - 0.1))
    n = max(2, int(w / 0.6))
    for i in range(n + 1):
        for q, d in ((z - 0.0, -1), (z1, 1)):
            g.screw((k0 + 0.05 + (w - 0.10) * i / n, 0.074, q), (0, 0, d), 0.55)
    if logo:
        g.patch([(k0 + 0.02, 0.1008, z + 0.02), (k1 - 0.02, 0.1008, z + 0.02), (k1 - 0.02, 0.1008, z1 - 0.02), (k0 + 0.02, 0.1008, z1 - 0.02)], "logo")
    else:
        g.text(text, x, z + high * 0.215, high * 0.57, 0.1035, 0.1185, ink, bevel=0.0012)
        g.text(text, x, z + high * 0.215, high * 0.57, 0.0995, 0.1040, "dark", 0.055)
    for sg in (-1, 1):
        g.run(x + sg * (w / 2 - 0.012), z, 0.035, min(1.1, z - F.foot - 0.1), "dirt")


def entrance(g: Kit, F, x, w, h, text, face, ink) -> None:
    """A brushed plate on four stand-offs with cut letters."""
    z = 1.35
    face, ink = ("paint " + q.partition(" ")[2] for q in (face, ink))
    g.cut(K.cross(K.rect(x - w / 2, z, x + w / 2, z + h, 0.006, 5)), 0.015, 0.0205, face, 0.0010)
    for sk in (-1, 1):
        for sz in (0, 1):
            at = (x + sk * (w / 2 - 0.022), 0.0, z + 0.022 + sz * (h - 0.044))
            g.turn([(0.0, 0.0), (0.008, 0.0), (0.008, 0.015), (0.0, 0.015)], at, ALONG, "steel", 24)
            g.turn([(0.0085, 0.0205), (0.0090, 0.0215), (0.0090, 0.0250), (0.0080, 0.0262), (0.0, 0.0262)], at, ALONG, "steel", 28)
    size = min(0.09, 0.5 / max(S.text_width(text), 1.0))
    g.text(text, x, z + 0.20, size, 0.0203, 0.0232, ink, bevel=0.0004)
    for i, line in enumerate(("OFFICE  MON - FRI 07.30 - 16.30", "GOODS  RING AT DOOR 2")):
        g.text(line.replace("  ", " "), x, z + 0.105 - i * 0.045, 0.40 / S.text_width(line.replace("  ", " ")), 0.0203, 0.0212, ink)


def louvre(g: Kit, F, x, z, w, h) -> None:
    """A weather louvre: mitred folded frame, blades with a drip nose and a hook, bird mesh behind, sealed and screwed."""
    t, k0, k1, z1 = 0.05 if h > 0.5 else 0.025, x - w / 2, x + w / 2, z + h
    sec = ribbon([(-0.0, 0.0025), (0.0, 0.079), (t, 0.079), (t, 0.058)], 0.0022, 0.004)
    sec[:, 0] = np.clip(sec[:, 0], 0.0, None)
    g.frame(k0, k1, z, z1, sec, "galv")
    g.box(k0 + 0.004, k1 - 0.004, 0.0005, 0.0025, z + 0.004, z1 - 0.004, "dark", 0.0005)
    a0, a1, b0, b1 = k0 + t * 0.4, k1 - t * 0.4, z + t * 0.4, z1 - t * 0.4
    p = 0.0125
    g.wires([((k, 0.012, b0), (k, 0.012, b1)) for k in np.arange(a0 + p, a1, p)] +
            [((a0, 0.0132, q), (a1, 0.0132, q)) for q in np.arange(b0 + p, b1, p)], 0.0006, "steel", 4)
    m = max(3, round((h - 2 * t) / 0.11))
    for j in range(m):
        q = z + t + (h - 2 * t) * (j + 0.5) / m
        s = (h - 2 * t) / m * 0.45
        blade = ribbon([(0.0715, q - s + 0.010), (0.0745, q - s), (0.066, q - s + 0.002), (0.024, q + s - 0.004), (0.020, q + s + 0.008)], 0.0016, 0.003)
        g.push(blade, (k0 + t * 0.5, 0, 0), ALONG, UP, (1, 0, 0), w - t, "galv")
        for k in (k0 + t + 0.004, k1 - t - 0.004):                           # the side rail each blade is riveted to
            g.box(k - 0.0012, k + 0.0012, 0.022, 0.060, q - s, q + s, "galv", 0.0005, 1)
    big = h > 0.5
    for k in np.linspace(k0 + t / 2, k1 - t / 2, 4 if big else 2):
        for q in (z + t / 2, z1 - t / 2):
            g.screw((k, 0.0801, q), ALONG, 0.9 if big else 0.55, big)
    if big:
        for k in (k0 + t / 2, k1 - t / 2):
            g.screw((k, 0.0801, (z + z1) / 2), ALONG, 0.9, True)
    g.bead(k0 - 0.0012, k1 + 0.0012, z - 0.0012, z1 + 0.0012, 0.0025)
    for k in (k0 + 0.01, k1 - 0.01, x + 0.13 * w):
        g.run(k, z - 0.002, 0.05, min(0.8, z - F.foot - 0.1) * float(g.rng.uniform(0.6, 1.0)), "dirt" if k == k0 + 0.01 else "rust")


def _spiral(g: Kit, c, r, z0, z1, m="galv", pitch=0.13, n=64) -> None:
    """Spiral duct: the lock seam climbs round it as a flat ridge 7 mm wide and 2 mm high."""
    prof = [(0.0, 0.0), (0.0008, 0.0016), (0.0022, 0.0020), (0.0052, 0.0020), (0.0064, 0.0006), (0.0072, 0.0), (0.045, 0.0002), (0.088, 0.0002)]
    if (z1 - z0) / pitch > 45:                                               # a tall one: the same ridge from fewer rows
        prof, n = [(0.0, 0.0), (0.0012, 0.0020), (0.0055, 0.0020), (0.0070, 0.0), (0.080, 0.0002)], 48
        pitch = 0.16
    k = len(prof)
    turns = int(math.ceil((z1 - z0) / pitch)) + 1
    h = np.concatenate([[q * pitch + p[0] for p in prof] for q in range(-1, turns)] + [[turns * pitch]])
    dr = np.concatenate([[p[1] for p in prof] * (turns + 1), [0.0]])
    a = np.arange(n + 1) * 2 * math.pi / n
    Z = z0 + h[:, None] + pitch * a[None] / (2 * math.pi)
    R = r + dr[:, None] + np.zeros_like(Z)
    Zc = np.clip(Z, z0, z1)
    V = np.stack([c[0] + R * np.cos(a), c[1] + R * np.sin(a), Zc], 2).reshape(-1, 3)
    rows, w = len(h), n + 1
    i, j = (q.ravel() for q in np.meshgrid(np.arange(rows - 1), np.arange(n), indexing="ij"))
    q0 = i * w + j
    T = np.concatenate([np.stack([q0, q0 + 1, q0 + w + 1], 1), np.stack([q0, q0 + w + 1, q0 + w], 1)])
    zt = V[T][:, :, 2]
    T = T[(zt.max(1) - zt.min(1)) > 1e-7]
    V, T = K.weld(V, T, 1e-6)
    p = K.part("", m, V, T, 32)
    g.put(p)


def _collar(g: Kit, c, r, z, m="galv", tall=0.075) -> None:
    """A slip coupling: two rolled beads, a rubber lip on both ends, three screws."""
    b = 0.0028
    q = [(r + 0.0012, 0.0), (r + 0.0030, 0.0006), (r + 0.0030, 0.018), (r + 0.0030 + b, 0.021), (r + 0.0030 + b, 0.024), (r + 0.0030, 0.027),
         (r + 0.0030, tall - 0.027), (r + 0.0030 + b, tall - 0.024), (r + 0.0030 + b, tall - 0.021), (r + 0.0030, tall - 0.018),
         (r + 0.0030, tall - 0.0006), (r + 0.0012, tall)]
    g.turn(q, (*c, z), UP, m, 64, 40)
    for a in (0.9, 3.0, 5.1):
        a += float(g.rng.uniform(-0.2, 0.2))
        d = (math.cos(a), math.sin(a), 0.0)
        g.screw((c[0] + d[0] * (r + 0.003), c[1] + d[1] * (r + 0.003), z + 0.010), d, 0.55)


def _guard(g: Kit, k, v, z, r, m="steel") -> None:
    """A wire guard: rings and spokes, bowed out in the middle, with a badge plate."""
    n = max(5, int(r / 0.016))
    rows = []
    for i in range(n + 1):
        q = r * (0.16 + 0.84 * i / n)
        dv = 0.010 * (1 - (q / r) ** 2)
        P = [(k + q * math.cos(a), v + dv, z + q * math.sin(a)) for a in np.arange(48) * 2 * math.pi / 48]
        rows += list(zip(P, P[1:] + P[:1]))
    g.wires(rows, 0.0012 if r < 0.2 else 0.0015, m, 6)
    for i in range(8):
        a = math.pi / 8 + i * math.pi / 4
        P = [(k + q * math.cos(a), v + 0.010 * (1 - (q / r) ** 2) - 0.0020, z + q * math.sin(a)) for q in np.linspace(0.16 * r, r * 1.02, 7)]
        g.tube(P, 0.0019, m, 7)
    g.turn([(0.17 * r, 0.0085), (0.17 * r, 0.0115), (0.15 * r, 0.0125), (0.0, 0.0125)], (k, v, z), ALONG, m, 28)


def _blades(g: Kit, k, v, z, r, m, count=5, hub=0.26) -> None:
    """Swept fan blades with a twist, and their hub."""
    g.turn([(hub * r, -0.030), (hub * r, 0.004), (hub * r * 0.86, 0.012), (0.0, 0.013)], (k, v, z), ALONG, m, 32)
    R = np.linspace(hub * r * 0.96, r, 9)
    for b in range(count):
        f = np.linspace(0, 1, 9)
        mid = b * 2 * math.pi / count + 0.35 + 0.55 * f ** 1.6
        wide = 0.52 - 0.10 * f
        top, C = [], np.linspace(-1, 1, 11)
        for i in range(9):
            a = mid[i] + wide[i] * C * (1 - 0.15 * f[i])
            top.append(np.stack([k + R[i] * np.cos(a), v - 0.012 + 0.018 * C * (1 - 0.35 * f[i]) - 0.005 * C ** 2, z + R[i] * np.sin(a)], 1))
        V = np.array(top)
        lo = V - np.array([0, 0.0022, 0])
        P = np.concatenate([V.reshape(-1, 3), lo.reshape(-1, 3)])
        i, j = (q.ravel() for q in np.meshgrid(np.arange(8), np.arange(10), indexing="ij"))
        q = i * 11 + j
        up = np.concatenate([np.stack([q, q + 12, q + 1], 1), np.stack([q, q + 11, q + 12], 1)])
        rim = [x for x in range(11)] + [i * 11 + 10 for i in range(1, 9)] + [8 * 11 + x for x in range(9, -1, -1)] + [i * 11 for i in range(7, 0, -1)]
        side = [t for a, c in zip(rim, rim[1:] + rim[:1]) for t in ((a, c, c + 99), (a, c + 99, a + 99))]
        T = np.concatenate([up, up[:, ::-1] + 99, np.array(side)])
        if np.cross(P[T[0, 1]] - P[T[0, 0]], P[T[0, 2]] - P[T[0, 0]])[1] < 0:
            T = T[:, ::-1]
        g.put(K.part("", m, P, T, 40))


def _clamp(g: Kit, x, d, r, z) -> None:
    """A two-part pipe clamp with its rubber, on a rod and a wall plate."""
    ring = [(r + 0.0035, 0.004), (r + 0.0085, 0.004), (r + 0.0090, 0.0055), (r + 0.0090, 0.0445), (r + 0.0085, 0.046), (r + 0.0035, 0.046), (r + 0.0035, 0.004)]
    g.turn(ring, (x, d, z), UP, "galv", 64, 40)
    g.turn([(r + 0.0002, 0.001), (r + 0.0045, 0.001), (r + 0.0045, 0.049), (r + 0.0002, 0.049)], (x, d, z), UP, "rubber", 64, 40)
    for sk in (-1, 1):
        k = x + sk * (r + 0.019)
        for sv in (-1, 1):
            g.box(min(x + sk * (r + 0.007), k + sk * 0.011), max(x + sk * (r + 0.007), k + sk * 0.011), d + sv * 0.0035 - 0.002, d + sv * 0.0035 + 0.002, z + 0.004, z + 0.046, "galv", 0.0012)
        g.bolt((k - sk * 0.001, d + 0.0055, z + 0.025), ALONG, 0.008, 0.006)
        g._hex((k - sk * 0.001, d - 0.0055, z + 0.025), (0, -1, 0), 0.0076, 0.0, 0.006, "steel")
    if d - r > 0.02:
        g.turn([(0.0075, 0.0), (0.0075, d - r - 0.004)], (x, 0.0, z + 0.025), ALONG, "steel", 16)
        g._hex((x, d - r - 0.018, z + 0.025), ALONG, 0.0115, 0.0, 0.010, "steel")
        g.box(x - 0.04, x + 0.04, 0.0, 0.006, z + 0.003, z + 0.047, "galv", 0.002)
        _anchors(g, [(x - 0.027, z + 0.025), (x + 0.027, z + 0.025)], 0.006, 0.007)
        g.run(x + 0.01, z + 0.003, 0.08, 0.7)


def extract(g: Kit, F, x, d, r, low, top) -> None:
    """The extractor: out of the wall through a sealed flange, a fan in a folded casing, spiral duct up past the roof with
    couplings and clamps, a cowl with a rolled rim."""
    z = 2.75
    a = r + 0.06
    hole = m3.CrossSection.circle(r + 0.002, 64).translate((x, z))
    g.cut(K.cross(K.rect(x - a, z - a, x + a, z + a, 0.012, 5)) - hole, 0.001, 0.004, "galv", 0.0008)
    g.cut(m3.CrossSection.circle(r + 0.022, 64).translate((x, z)) - hole, 0.003, 0.010, "galv", 0.0015)
    for sk in (-1, 0, 1):
        for sz in (-1, 0, 1):
            if sk or sz:
                g.screw((x + sk * (a - 0.018), 0.004, z + sz * (a - 0.018)), ALONG, 0.9, True)
    g.bead(x - a, x + a, z - a, z + a, 0.0045)
    g.run(x - 0.7 * a, z - a, 0.05, 0.7, "dirt")
    g.run(x + 0.6 * a, z - a, 0.08, 1.0, "rust")
    g.turn([(r, 0.0), (r, 0.030), (r + 0.003, 0.033), (r + 0.003, 0.038), (r, 0.041), (r, d - r)], (x, 0.0, z), ALONG, "galv", 64, 40)
    # the casing: folded sheets between corner posts, a lid with quarter turns, the motor's guard in front
    k0, k1, v0, v1, z0, z1 = x - r - 0.04, x + r + 0.04, d - r - 0.03, d + r + 0.04, z - r - 0.08, z + r + 0.10
    e = 0.028
    p = S_PAINT
    for k in (k0 + e / 2, k1 - e / 2):
        for v in (v0 + e / 2, v1 - e / 2):
            g.box(k - e / 2, k + e / 2, v - e / 2, v + e / 2, z0 + 0.002, z1 - 0.002, p, 0.004, 3)
    for q in (z0 + e / 2, z1 - e / 2):
        for v in (v0 + e / 2, v1 - e / 2):
            g.box(k0 + e, k1 - e, v - e / 2 + 0.001, v + e / 2 - 0.001, q - e / 2, q + e / 2, p, 0.004)
        for k in (k0 + e / 2, k1 - e / 2):
            g.box(k - e / 2 + 0.001, k + e / 2 - 0.001, v0 + e, v1 - e, q - e / 2, q + e / 2, p, 0.004)
        for k in (k0 + e / 2, k1 - e / 2):
            for v in (v0 + e / 2, v1 - e / 2):
                g.box(k - e / 2 - 0.0012, k + e / 2 + 0.0012, v - e / 2 - 0.0012, v + e / 2 + 0.0012, q - e / 2 - 0.0012, q + e / 2 + 0.0012,
                      "plastic RAL 9005", 0.007, 4)
    for k, v in ((k0, 1), (k1, -1)):                                         # the side panels stand 3 mm back, a cross pressed in
        q = k + v * 0.0045
        g.box(min(q, q + v * 0.004), max(q, q + v * 0.004), v0 + e + 0.002, v1 - e - 0.002, z0 + e + 0.002, z1 - e - 0.002, p, 0.0015)
        for sg in (-1, 1):
            g.tube([(q, v0 + e + 0.02, (z0 + z1) / 2 - sg * (z1 - z0) * 0.36), (q, v1 - e - 0.02, (z0 + z1) / 2 + sg * (z1 - z0) * 0.36)], 0.0030, p, 8)
        for sg in (-1, 1):
            at = (k + v * 0.0045, (v0 + v1) / 2 + sg * (v1 - v0) * 0.36, (z0 + z1) / 2)
            g.turn([(0.0, 0.0), (0.011, 0.0), (0.011, 0.002), (0.009, 0.0036), (0.0, 0.0036)], at, (-v, 0, 0), "plastic RAL 9005", 20)
    g.box(k0 + e, k1 - e, v0 + e, v1 - e, z0 + 0.003, z0 + 0.007, p, 0.001)
    g.cut(K.cross(K.rect(k0 + e + 0.001, z0 + e + 0.001, k1 - e - 0.001, z1 - e - 0.001, 0.004, 3)) - m3.CrossSection.circle(r * 0.84, 64).translate((x, z)),
          v1 - 0.009, v1 - 0.004, p, 0.0008)
    g.turn([(r * 0.90, 0.0), (r * 0.88, 0.004), (r * 0.84, 0.005), (r * 0.83, -0.010), (r * 0.83, -0.085)], (x, v1 - 0.005, z), ALONG, p, 64, 40)
    g.cut(m3.CrossSection.circle(r * 0.86, 48).translate((x, z)), v1 - 0.095, v1 - 0.091, "dark")
    _blades(g, x, v1 - 0.045, z, r * 0.79, "alu", 7)
    _guard(g, x, v1 - 0.0145, z, r * 0.85)
    for sk in (-1, 1):
        for sz in (-1, 1):
            g.screw((x + sk * (k1 - x - e - 0.012), v1 - 0.004, z + sz * (r + 0.02)), ALONG, 0.7)
    g.box(k1 - 0.0045, k1 - 0.0005, v0 + 0.055, v0 + 0.125, z0 + 0.05, z0 + 0.095, "alu", 0.0012)          # the rating plate
    # its two brackets on the wall
    drop = min(0.20, z0 - 2.36)
    for k in (k0 + 0.05, k1 - 0.05):
        ang = ribbon([(0.0, -0.036), (0.0, 0.0), (0.036, 0.0)], 0.004, 0.005)
        g.push(ang[:, ::-1] * [1, 1] + [0, 0], (k - 0.018, 0.006, z0 - 0.0), UP, (1, 0, 0), ALONG, v1 - 0.09, "galv")
        g.box(k - 0.030, k + 0.030, 0.0, 0.006, z0 - drop, z0 + 0.002, "galv", 0.002)
        g.tube([(k + 0.0, 0.008, z0 - drop + 0.015), (k + 0.0, (v1 - 0.12), z0 - 0.018)], 0.009, "galv", 10)
        g.weld([(k - 0.018, 0.008, z0 - 0.003), (k + 0.018, 0.008, z0 - 0.003)], 0.0035, "galv")
        _anchors(g, [(k + 0.020, z0 - 0.5 * drop), (k - 0.020, z0 - 0.5 * drop)], 0.006, 0.010)
        g.run(k, z0 - drop, 0.06, 0.8)
    # an isolator beside it, its cable into the casing
    iz = z0 + 0.03
    g.turn([(0.0, 0.0), (0.009, 0.0), (0.009, 0.007), (0.007, 0.008), (0.0065, 0.016), (0.0, 0.016)], (x + r * 0.5, d - r - 0.03, iz), (0, -1, 0),
           "plastic RAL 9005", 16)
    P = [(x + r * 0.5, d - r - 0.045, iz), (x + r * 0.5, max(0.030, (d - r) * 0.45), iz - 0.005), (x + r * 0.5 + 0.01, 0.011, iz - 0.03),
         (x + r * 0.5 + 0.01, 0.009, z0 - 0.02), (x + r * 0.5 + 0.01, 0.007, 2.375), (x + r * 0.5 + 0.01, -0.004, 2.365)]
    if d - r - 0.045 > 0.012:
        g.put(K.tube("", "cable", P, 0.0055, 10, spline=8))
    # up
    s0, s1 = z1 - 0.004, top - 0.42
    _spiral(g, (x, d), r, s0, s1)
    g.turn([(r + 0.028, 0.0), (r + 0.028, 0.003), (r + 0.006, 0.004), (r + 0.004, 0.030), (r + 0.001, 0.031)], (x, d, z1 - 0.0005), UP, "galv", 64, 40)
    for c, s in _rings(8, r + 0.017, 0.2):
        g.screw((x + c, d + s, z1 + 0.0025), UP, 0.6)
    n = max(1, int((s1 - s0) / 2.4))
    for i in range(1, n + 1):
        _collar(g, (x, d), r, s0 + (s1 - s0) * i / (n + 1))
    q = 3.9
    while q < low - 0.06:
        _clamp(g, x, d, r, q)
        q += 2.5
    _collar(g, (x, d), r, s1 - 0.040)
    g.turn([(r + 0.0005, 0.0), (r + 0.0005, 0.036), (r * 0.8, 0.150), (r * 0.8, 0.156), (r * 0.8 + 0.003, 0.158), (r * 0.8 + 0.003, 0.161),
            (r * 0.8 - 0.002, 0.161), (r * 0.8 - 0.002, 0.10)], (x, d, s1), UP, "galv", 64, 30)
    for i in range(3):
        b = 2 * math.pi * i / 3 + 0.3
        c, s = math.cos(b), math.sin(b)
        P = [(x + (r * 0.8 + 0.002) * c, d + (r * 0.8 + 0.002) * s, top - 0.300), (x + (r * 0.8 + 0.002) * c, d + (r * 0.8 + 0.002) * s, top - 0.255),
             (x + r * 0.98 * c, d + r * 0.98 * s, top - 0.150), (x + r * 0.98 * c, d + r * 0.98 * s, top - 0.112)]
        g.put(K.bar("", "galv", fillet(P, 0.01), K.rect(-0.0015, -0.012, 0.0015, 0.012, 0.001, 2), up=(c, s, 0.0)))
        for q in (0.286, 0.268):
            g.turn([(0.0, 0.0), (0.0045, 0.0), (0.0036, 0.0022), (0.0, 0.003)], (x + (r * 0.8 + 0.0034) * c, d + (r * 0.8 + 0.0034) * s, top - q), (c, s, 0), "steel", 12)
    R = r * 1.2
    g.turn([(R - 0.003, 0.0055), (R, 0.0015), (R - 0.003, -0.0025), (R - 0.0065, 0.0015), (R - 0.005, 0.0060), (R * 0.55, 0.078), (0.024, 0.123),
            (0.012, 0.127), (0.0, 0.127)], (x, d, top - 0.137), UP, "galv", 64, 40)
    g.turn([(R - 0.006, 0.0045), (R * 0.55, 0.074), (0.0, 0.118)], (x, d, top - 0.137), UP, "galv", 64, 50)
    g.weld([(x + (R * 0.80) * 0.0 + q * math.cos(1.1), d + q * math.sin(1.1), top - 0.137 + np.interp(q, [0.024, R * 0.55, R - 0.005], [0.1235, 0.0785, 0.0065]))
            for q in np.linspace(R - 0.01, 0.03, 12)], 0.0016, "galv")


def meter(g: Kit, F, x, w, h, dp, z0) -> None:
    """The meter cabinet: a frame, two doors with a gap and a seal, hinges, a swing handle with its lock, pressed vents, a
    sloping roof with a drip edge, ducts out of the ground with glands."""
    p = "paint RAL 7035"
    k0, k1, z1 = x - w / 2, x + w / 2, z0 + h
    big = w > 0.7
    body = z1 - 0.035
    g.box(k0 + 0.06, k1 - 0.06, S.OFF, 0.052, z0 + 0.1, z1 - 0.1, "galv", 0.002)
    g.box(k0 + 0.006, k1 - 0.006, 0.050, dp - 0.026, z0 + 0.004, body, p, 0.004, 3)                        # the case
    sec = ribbon([(0.0, dp - 0.070), (0.0, dp - 0.022), (0.020, dp - 0.022), (0.020, dp - 0.012), (0.026, dp - 0.012)], 0.0025, 0.004)
    g.frame(k0 + 0.004, k1 - 0.004, z0 + 0.002, body, sec, p)
    g.frame(k0 + 0.012, k1 - 0.012, z0 + 0.010, body - 0.008, K.circle(0.004, dp - 0.0165, 0.0045, 10), "rubber")
    doors = ((k0 + 0.007, x - 0.0025), (x + 0.0025, k1 - 0.007)) if big else ((k0 + 0.007, k1 - 0.007),)
    d0, d1 = z0 + 0.007, body - 0.007
    for i, (a, b) in enumerate(doors):
        g.cut(K.cross(K.rect(a, d0, b, d1, 0.007, 4)), dp - 0.0125, dp - 0.0005, p, 0.0026)
        for q in range(6):                                                   # pressed vents: a hood over each slot
            zz = d0 + 0.06 + q * 0.020
            for c in ((a + b) / 2 - 0.052, (a + b) / 2 + 0.052):
                hood = K.rounded([(0.0, 0.0), (0.0055, 0.001), (0.0045, 0.0075), (0.0, 0.0105)], [0, 0.001, 0.002, 0], 3)
                g.push(hood, (c - 0.045, dp - 0.0008, zz), ALONG, UP, (1, 0, 0), 0.090, p, 50)
                g.box(c - 0.0435, c + 0.0435, dp - 0.0012, dp + 0.0036, zz - 0.0008, zz + 0.0010, "dark", 0.0003, 1)
        side = (k0 if i == 0 else k1) if big else k1
        for zz in (d0 + 0.12, (d0 + d1) / 2, d1 - 0.12) if big else (d0 + 0.10, d1 - 0.10):                # the hinges
            sg = 1 if side == k0 else -1
            c = side + sg * 0.0068
            for q in (-0.030, 0.0015):
                g.turn([(0.0, 0.0), (0.0052, 0.0), (0.0058, 0.0008), (0.0058, 0.0275), (0.0052, 0.0283), (0.0, 0.0283)], (c, dp + 0.0015, zz + q), UP, "steel", 18)
            g.box(min(c, c + sg * 0.034), max(c, c + sg * 0.034), dp - 0.0012, dp + 0.0012, zz + 0.003, zz + 0.028, p, 0.0008)
            for q in (0.018, 0.028):
                g.turn([(0.0045, 0.0), (0.0036, 0.0016), (0.0, 0.0022)], (c + sg * q, dp + 0.0012, zz + 0.0155), ALONG, "steel", 14)
    hk = x + 0.05 if big else k0 + 0.05                                      # the swing handle in its dish
    hz = z0 + h * 0.525
    g.cut(K.cross(K.rect(hk - 0.019, hz - 0.085, hk + 0.019, hz + 0.085, 0.017, 6)), dp - 0.0010, dp + 0.0040, "plastic RAL 9005", 0.0012)
    g.box(hk - 0.0125, hk + 0.0125, dp + 0.004, dp + 0.021, hz - 0.070, hz + 0.045, "plastic RAL 9005", 0.0065, 4)
    g.turn([(0.0105, 0.0), (0.0105, 0.0080), (0.0095, 0.0092), (0.0068, 0.0092), (0.0066, 0.0080), (0.0, 0.0080)], (hk, dp + 0.004, hz + 0.062), ALONG, "steel", 24)
    g.box(hk - 0.0008, hk + 0.0008, dp + 0.0115, dp + 0.0123, hz + 0.0575, hz + 0.0665, "dark", 0.0002, 1)
    tri = K.rounded([(x - w * 0.36, z0 + h * 0.66), (x - w * 0.16, z0 + h * 0.66), (x - w * 0.26, z0 + h * 0.66 + w * 0.18)], 0.008, 5)
    if not big:
        tri = tri + [w * 0.26, 0.0]
    cs = K.cross(tri)
    g.cut(cs, dp - 0.001, dp + 0.0003, "tape RAL 9005")
    g.cut(cs.offset(-0.0075), dp - 0.001, dp + 0.0006, "tape RAL 1023")
    c = tri.mean(0)
    s = w * 0.0021
    bolt = [(1, 30), (-9, 3), (-1, 5), (-5, -14), (-9, -12), (-3, -24), (5, -11), (1, -12), (7, 11), (-1, 9), (7, 30)]
    g.cut(K.cross([(c[0] + q[0] * s, c[1] + q[1] * s * 1.05 - 0.012 * w) for q in bolt]), dp - 0.001, dp + 0.0009, "tape RAL 9005")
    lk = x + w * 0.27 if big else x                                          # its paper of numbers
    g.box(lk - 0.045, lk + 0.045, dp - 0.001, dp + 0.0004, z0 + h * 0.70, z0 + h * 0.70 + 0.055, "alu", 0.0002, 1)
    for q in range(4):
        g.box(lk - 0.038, lk + (0.030 if q % 2 else 0.012), dp, dp + 0.0005, z0 + h * 0.70 + 0.008 + q * 0.012, z0 + h * 0.70 + 0.0105 + q * 0.012, "dark", 0.0001, 1)
    # the roof: slopes forward, its edge folded down
    roof = ribbon([(0.0365, z1 - 0.034), (0.0365, z1 - 0.0015), (dp + 0.028, z1 - 0.013), (dp + 0.028, z1 - 0.033), (dp + 0.022, z1 - 0.034)], 0.0025, 0.005)
    g.push(roof, (k0, 0, 0), ALONG, UP, (1, 0, 0), w, p)
    for k in (k0 + 0.0013, k1 - 0.0013):
        g.push([(0.037, z1 - 0.033), (0.037, z1 - 0.003), (dp + 0.027, z1 - 0.0145), (dp + 0.027, z1 - 0.032)], (k - 0.0012, 0, 0), ALONG, UP, (1, 0, 0), 0.0024, p)
    for k in (k0 + 0.10, k1 - 0.10):
        g.screw((k, 0.062, z1 - 0.0035), UP, 0.45)
    # ducts out of the ground into glands under it
    n = 4 if big else 2
    for i in range(n):
        k = x + (i - (n - 1) / 2) * (0.095 if big else 0.07) - (0.12 if big else 0.0)
        r = (0.030, 0.021, 0.021, 0.016)[i]
        g.turn([(r * 0.62, 0.0), (r * 1.08, 0.0), (r * 1.08, 0.014), (r * 0.92, 0.016), (r * 0.80, 0.030), (r * 0.60, 0.031)], (k, 0.150, z0 + 0.0045), (0, 0, -1), "plastic RAL 9005", 24)
        g.run(k, z0 - 0.02, 0.05, 0.2, "dirt")
    g.run(k0 + 0.10, z0 - 0.01, 0.10, z0 - max(F.foot, 0.0) - 0.05 if z0 - F.foot > 0.2 else 0.05)
    g.run(k1 - 0.16, z0 - 0.01, 0.07, z0 - max(F.foot, 0.0) - 0.09 if z0 - F.foot > 0.2 else 0.05, "dirt")


def tray(g: Kit, F, x, foot, z, a, b, way) -> None:
    """A perforated tray on brackets: slots through its floor and sides, joint plates, cables of several sizes laid by hand
    and tied, down through a bushing into the cabinet's glands."""
    L, t = b - a, 0.0015
    n = max(1, round(L / 0.5))
    U = L / n
    slot = m3.CrossSection([K.rect(-0.0125, -0.0035, 0.0125, 0.0035, 0.0034, 3 if L < 7.5 else 1)])
    floor = m3.CrossSection.square((U, 0.200)).translate((0.0, 0.040))
    hole = m3.CrossSection.batch_boolean([slot.translate((U * (i + 0.5) / 10, 0.040 + 0.200 * (j + 0.5) / 5)) for i in range(10) for j in range(5)
                                          if (i + j) % 2 == 0 and (L < 7.5 or i % 4 < 2)], m3.OpType.Add)
    q = g.sub()
    q.cut(floor - hole, 0.0, t, "galv", 0.0, K.TOP)
    side = m3.CrossSection.square((U, 0.048)).translate((0.0, 0.004))
    hole = m3.CrossSection.batch_boolean([slot.translate((U * (i + 0.5) / 5, 0.030)) for i in range(5)], m3.OpType.Add)
    for v in (0.040, 0.2385):
        q.cut(side - hole, v, v + t, "galv")
        lip = ribbon([(0.0, 0.0), (0.0, 0.056), (0.010 if v < 0.1 else -0.010, 0.056), (0.010 if v < 0.1 else -0.010, 0.049)], t, 0.003)
        lip = lip[(lip[:, 1] > 0.045)]
        q.push(lip, (0.0, v + t / 2, 0.0), ALONG, UP, (1, 0, 0), U, "galv")
        q.box(0.0, U, v, v + t, 0.0, 0.0045, "galv", 0.0006, 1 if L < 7.5 else 0)
    g.copies(q.parts, [(a + U * i, 0.0, z) for i in range(n)])
    for k in np.arange(a + 2.0, b - 0.3, 2.0):                               # joint plates every 2 m
        for v, d in ((0.0385, -1), (0.2402, 1)):
            g.box(k - 0.09, k + 0.09, v - 0.0008, v + 0.0008, z + 0.008, z + 0.044, "galv", 0.0006, 1)
            for q in (-0.06, -0.025, 0.025, 0.06):
                if d > 0:
                    g.bolt((k + q, v + 0.0008, z + 0.026), (0, d, 0), 0.0055, 0.0)
        g.box(k - 0.0006, k + 0.0006, 0.041, 0.239, z + t, z + t + 0.0006, "dark", 0.0002, 1)
    m = max(2, int(L / 1.5) + 1)
    for i in range(m):                                                       # the brackets
        c = a + 0.12 + (L - 0.24) * i / (m - 1)
        arm = [(0.0, z - 0.0005), (0.248, z - 0.0005), (0.248, z - 0.014), (0.0, z - 0.030)]
        for sg in (-1, 1):
            g.push(K.rounded(arm, [0, 0.002, 0.004, 0], 3), (c + sg * 0.018 - 0.0012, 0, 0), ALONG, UP, (1, 0, 0), 0.0024, "galv")
        g.box(c - 0.019, c + 0.019, 0.004, 0.248, z - 0.0030, z - 0.0004, "galv", 0.0008, 1)
        g.box(c - 0.0195, c + 0.0195, 0.0, 0.005, z - 0.030, z + 0.090, "galv", 0.0015)
        g.weld([(c - 0.019, 0.006, z - 0.028), (c - 0.019, 0.006, z - 0.002)], 0.0024, "galv", False, 1.5, 5)
        g.weld([(c + 0.019, 0.006, z - 0.028), (c + 0.019, 0.006, z - 0.002)], 0.0024, "galv", False, 1.5, 5)
        g.bolt((c, 0.005, z + 0.070), ALONG, 0.009, 0.010 if L < 7.5 else 0.0)
        for v in (0.09, 0.19):
            g.turn([(0.0, 0.0), (0.0072, 0.0), (0.0060, 0.0024), (0.0, 0.0030)], (c, v, z + t), UP, "steel", 16)
        g.run(c, z - 0.030, 0.05, float(g.rng.uniform(0.4, 0.9)))
    # the cables: (radius, height in the heap, side)
    rows = [(0.0125, 0.0, 0.066), (0.0125, 0.0, 0.094), (0.0090, 0.0, 0.119), (0.0090, 0.0, 0.140), (0.0075, 0.0, 0.160), (0.0055, 0.0, 0.176),
            (0.0055, 0.0, 0.190), (0.0075, 0.021, 0.080), (0.0045, 0.0, 0.203), (0.0060, 0.015, 0.130)]
    end = b - 0.035 if way > 0 else a + 0.035
    down = {0: -0.045, 1: -0.012, 2: 0.022, 3: 0.052}
    N = max(6, int(L / max(0.12, L / 70)))
    for i, (r, up, v) in enumerate(rows):
        s0 = x if i in down else (a + 0.05 if way > 0 else b - 0.05)
        ks = np.linspace(s0 + (down[i] + way * 0.075 if i in down else 0.0), end, N)
        ph = g.rng.uniform(0, 6.28, 3)
        wave = 0.0028 * np.sin(ks * 3.1 + ph[0]) + 0.0018 * np.sin(ks * 7.3 + ph[1])
        zz = z + t + r + up + 0.0010 * (1 + np.sin(ks * 5.0 + ph[2]))
        P = [(k, v + q, h) for k, q, h in zip(ks, wave, zz)]
        if i in down:                                                        # up from the cabinet, round into the tray
            k = x + down[i]
            y = 0.066
            P = [(k, y, foot + 0.030), (k, y, (foot + z) / 2), (k, y, z - 0.055)] + \
                [(k + way * 0.075 * (1 - math.cos(q)) * 0.7, y + (v - y) * (1 - math.cos(q)), z - 0.055 + (P[0][2] - z + 0.055) * math.sin(q))
                 for q in np.linspace(0.15, math.pi / 2, 7)] + P[1:]
        tip = P[-1]                                                          # the end turns into the wall
        P += [(tip[0] + way * 0.010, tip[1] * 0.86, tip[2] + 0.004), (tip[0] + way * 0.014, max(0.02, tip[1] * 0.45), z + 0.034), (tip[0] + way * 0.014, 0.004, z + 0.034)] \
            if i % 3 == 0 else []
        g.put(K.tube("", "cable" if i % 4 != 2 else "plastic RAL 7001", P, r, (14 if r > 0.008 else 10) - (0 if L < 7.5 else 3), spline=3 if L < 7.5 else 2))
    g.box(x - 0.066, x + 0.074, 0.044, 0.090, z - 0.0025, z + 0.0055, "rubber", 0.002)                      # the bushing in the floor
    for i in range(4):
        k = x + down[i]
        r = rows[i][0]
        g.turn([(r, 0.034), (r * 1.25, 0.032), (r * 1.45, 0.022), (r * 1.5, 0.020), (r * 1.5, 0.004), (r * 1.7, 0.003), (r * 1.7, 0.001), (r, 0.001)],
               (k, 0.066, foot), UP, "plastic RAL 9005", 24)
    if z - foot > 0.6:                                                       # a rail that holds them on the wall
        for q in np.arange(foot + 0.35, z - 0.2, 0.45):
            g.box(x - 0.085, x + 0.085, S.OFF, 0.051, q, q + 0.028, "galv", 0.0015)
            for i in range(4):
                k, r = x + down[i], rows[i][0]
                P = [(k - r - 0.006, 0.052, q + 0.014), (k - r - 0.002, 0.052, q + 0.014)] + \
                    [(k - (r + 0.0015) * math.cos(e), 0.066 + (r + 0.0015) * math.sin(e), q + 0.014) for e in np.linspace(0, math.pi, 9)] + \
                    [(k + r + 0.002, 0.052, q + 0.014), (k + r + 0.006, 0.052, q + 0.014)]
                g.put(K.bar("", "steel", P, K.rect(-0.0009, -0.007, 0.0009, 0.007, 0.0006, 2), up=[(0, 1, 0.0)] * 2 + [(-math.cos(e), math.sin(e), 0.0) for e in np.linspace(0, math.pi, 9)] + [(0, 1, 0.0)] * 2))
    for k in np.arange(a + 0.45, b - 0.2, 0.55):                             # cable ties
        k += float(g.rng.uniform(-0.05, 0.05))
        P = [(k, 0.051, z + 0.004), (k, 0.050, z + 0.022), (k, 0.068, z + 0.0455), (k, 0.092, z + 0.0445), (k, 0.128, z + 0.0320), (k, 0.166, z + 0.0190),
             (k, 0.190, z + 0.0150), (k, 0.211, z + 0.0110), (k, 0.212, z + 0.004)]
        g.put(K.bar("", "plastic RAL 9005", fillet(P, 0.01, 4), K.rect(-0.0007, -0.0024, 0.0007, 0.0024, 0.0004, 1), up=(0.0, 0.3, 1.0)))
        g.box(k - 0.0035, k + 0.0035, 0.100, 0.109, z + 0.0405, z + 0.0470, "plastic RAL 9005", 0.001)


def tap(g: Kit, F, x) -> None:
    """A bib tap: screwed board, clipped copper pipe, turned body, gland nut, spindle, a red wheel, a hose tail."""
    g.box(x - 0.10, x + 0.10, S.OFF, 0.050, 0.42, 0.93, "plastic RAL 7035", 0.005, 3)
    for sk in (-1, 1):
        for q in (0.445, 0.905):
            g.turn([(0.0, 0.0), (0.0085, 0.0), (0.0085, 0.0010), (0.0060, 0.0036), (0.0, 0.0042)], (x + sk * 0.080, 0.050, q), ALONG, "steel", 20)
            g.box(x + sk * 0.080 - 0.0045, x + sk * 0.080 + 0.0045, 0.0535, 0.0545, q - 0.0006, q + 0.0006, "dark", 0.0002, 1)
    P = [(x, 0.066, 0.405), (x, 0.066, 0.735)]
    g.tube(P, 0.0075, "copper", 20)
    for q in (0.49, 0.66):                                                   # clips
        g.box(x - 0.017, x + 0.017, 0.050, 0.055, q - 0.008, q + 0.008, "brass", 0.0015)
        g.turn([(0.0078, 0.0), (0.0105, 0.0), (0.0110, 0.0008), (0.0110, 0.0132), (0.0105, 0.014), (0.0078, 0.014)], (x, 0.066, q - 0.007), UP, "brass", 24)
    g.turn([(0.0078, 0.0), (0.0110, 0.0008), (0.0118, 0.004), (0.0118, 0.014), (0.0098, 0.016), (0.0098, 0.026), (0.0110, 0.028), (0.0110, 0.034), (0.0, 0.034)],
           (x, 0.066, 0.722), UP, "copper", 28)
    g._hex((x, 0.066, 0.738), UP, 0.0150, 0.0, 0.012, "brass")
    g.box(x - 0.028, x + 0.028, 0.0495, 0.054, 0.750, 0.810, "brass", 0.004, 3)                             # the wall plate elbow
    for q in (0.758, 0.802):
        for sk in (-1, 1):
            g.turn([(0.0, 0.0), (0.0040, 0.0), (0.0034, 0.0018), (0.0, 0.0024)], (x + sk * 0.020, 0.054, q), ALONG, "steel", 14)
    g.turn([(0.0115, 0.0), (0.0135, 0.008), (0.0135, 0.026), (0.0120, 0.030), (0.0, 0.030)], (x, 0.066, 0.750), UP, "brass", 28)
    body = [(0.0, 0.0), (0.0125, 0.0), (0.0145, 0.002), (0.0145, 0.010), (0.0112, 0.012), (0.0105, 0.017), (0.0118, 0.022), (0.0150, 0.030), (0.0162, 0.038),
            (0.0150, 0.046), (0.0118, 0.053), (0.0112, 0.058), (0.0112, 0.064), (0.0, 0.064)]
    g.turn(body, (x, 0.064, 0.780), ALONG, "brass", 32, 45)
    g._hex((x, 0.0665, 0.780), ALONG, 0.0165, 0.0, 0.008, "brass")
    c = (0.0, 0.30, -0.954)
    s = (x, 0.114, 0.776)
    g.turn([(0.0098, 0.0), (0.0098, 0.018), (0.0125, 0.019), (0.0130, 0.021), (0.0130, 0.030), (0.0120, 0.032), (0.0086, 0.033), (0.0098, 0.036), (0.0080, 0.0415),
            (0.0098, 0.043), (0.0080, 0.0485), (0.0098, 0.050), (0.0080, 0.0555), (0.0092, 0.057), (0.0075, 0.062), (0.0060, 0.062), (0.0058, 0.040), (0.0, 0.040)],
           s, c, "brass", 28, 30)
    g._hex((s[0], s[1] + 0.020 * c[1], s[2] + 0.020 * c[2]), c, 0.0145, 0.0, 0.009, "brass")
    d = (0.0, 0.0, 1.0)                                                      # bonnet, gland nut, spindle, wheel
    o = (x, 0.101, 0.790)
    g._hex(o, d, 0.0135, 0.004, 0.014, "brass")
    g.turn([(0.0100, 0.0), (0.0100, 0.005), (0.0092, 0.014), (0.0088, 0.022), (0.0, 0.022)], o, d, "brass", 24)
    g._hex(o, d, 0.0105, 0.021, 0.029, "brass")
    g.turn([(0.0042, 0.028), (0.0042, 0.054), (0.0, 0.055)], o, d, "brass", 14)
    W0 = np.array(o) + np.array([0, 0, 0.049])
    ring = [(W0[0] + 0.024 * math.cos(e), W0[1] + 0.024 * math.sin(e), W0[2] + 0.0016 * math.cos(5 * e)) for e in np.arange(40) * 2 * math.pi / 40]
    p = K.tube("", "paint RAL 3020", ring, 0.0042, 12, closed=True)
    g.put(p)
    for i in range(5):
        e = 2 * math.pi * i / 5
        g.tube([(W0[0], W0[1], W0[2] + 0.0005), (W0[0] + 0.023 * math.cos(e), W0[1] + 0.023 * math.sin(e), W0[2] + 0.0014)], [0.0040, 0.0030], "paint RAL 3020", 8)
    g.turn([(0.0085, -0.005), (0.0085, 0.004), (0.0065, 0.0055), (0.0, 0.0055)], W0, d, "paint RAL 3020", 20)
    g._hex(W0, d, 0.0052, 0.005, 0.009, "brass")
    g.patch([(x - 0.030, 0.0506, 0.425), (x + 0.044, 0.0506, 0.425), (x + 0.044, 0.0506, 0.745), (x - 0.030, 0.0506, 0.745)], "lime")


def unit(g: Kit, F, x, z) -> None:
    """The outdoor unit: folded casing with pressed edges, fan in a bell mouth behind its guard, side grille over the coil,
    valves with flare nuts, lagged pipes, cable, brackets with rubber feet."""
    p = "paint RAL 9016"
    k0, k1, v0, v1, z1 = x - 0.42, x + 0.42, 0.12, 0.46, z + 0.66
    fk, fz, r = x - 0.10, z + 0.33, 0.25
    g.cut(K.cross(K.rect(k0 + 0.003, z + 0.022, k1 - 0.150, z1 - 0.032, 0.012, 5)) - m3.CrossSection.circle(r + 0.004, 96).translate((fk, fz)),
          v1 - 0.016, v1 - 0.004, p, 0.0045)
    g.cut(K.cross(K.rect(k1 - 0.1465, z + 0.022, k1 - 0.003, z1 - 0.032, 0.012, 5)), v1 - 0.016, v1 - 0.004, p, 0.0045)
    for i in range(9):                                                       # finger grooves in the service cover
        q = z + 0.30 + i * 0.016
        g.box(k1 - 0.120, k1 - 0.028, v1 - 0.0048, v1 - 0.0010, q, q + 0.006, p, 0.0018)
    g.box(k0 + 0.004, k1 - 0.004, v0 + 0.02, v1 - 0.10, z + 0.018, z1 - 0.030, "dark", 0.004)
    lid = K.rect(v0 - 0.002, z1 - 0.034, v1 + 0.002, z1, 0.012, 5)
    g.push(lid, (k0 - 0.002, 0, 0), ALONG, UP, (1, 0, 0), 0.844, p, 40)
    g.box(k0, k1, v0, v1 - 0.002, z, z + 0.024, p, 0.004, 3)
    for k in (k0 + 0.02, k1 - 0.02):
        g.box(k - 0.020, k + 0.020, v1 - 0.045, v1 - 0.006, z + 0.02, z1 - 0.03, p, 0.008, 4)
    # sides: a grille of slots on the left, the valve cover on the right, the coil at the back
    for i in range(17):
        q = z + 0.075 + i * 0.030
        lou = K.rounded([(0.0, 0.0), (0.012, 0.004), (0.011, 0.007), (0.0, 0.012)], [0, 0.001, 0.001, 0], 2)
        g.push(lou, (k0 + 0.013, v0 + 0.055, q), (-1, 0, 0), UP, ALONG, 0.225, p, 50)
    g.box(k0 + 0.001, k0 + 0.004, v0 + 0.02, v0 + 0.055, z + 0.03, z1 - 0.04, p, 0.001)
    g.box(k0 + 0.001, k0 + 0.004, v1 - 0.18, v1 - 0.03, z + 0.03, z + 0.07, p, 0.001)
    for q0, q1 in ((v0 + 0.004, 0.166), (0.334, v1 - 0.03)):                 # the right side: a sheet round the valve cover
        g.box(k1 - 0.006, k1 - 0.001, q0, q1, z + 0.022, z1 - 0.032, p, 0.0018)
    g.box(k1 - 0.006, k1 - 0.001, 0.166, 0.334, z + 0.374, z1 - 0.032, p, 0.0018)
    g.box(k1 - 0.006, k1 - 0.001, 0.166, 0.334, z + 0.022, z + 0.066, p, 0.0018)
    for i in range(6):
        q = z + 0.43 + i * 0.024
        lou = K.rounded([(0.0, 0.0), (0.006, 0.003), (0.0055, 0.006), (0.0, 0.010)], [0, 0.001, 0.001, 0], 2)
        g.push(lou, (k1 - 0.0015, 0.19, q), (1, 0, 0), UP, ALONG, 0.12, p, 50)
    fins = [((k, v0 + 0.012, z + 0.03), (k, v0 + 0.012, z1 - 0.04)) for k in np.arange(k0 + 0.01, k1 - 0.01, 0.0045)]
    g.wires(fins, 0.0007, "alu", 3)
    for i in range(12):
        g.tube([(k0 + 0.01, v0 + 0.020, z + 0.06 + i * 0.046), (k1 - 0.02, v0 + 0.020, z + 0.06 + i * 0.046)], 0.0045, "copper", 8)
    # the fan
    g.turn([(r + 0.012, -0.002), (r + 0.010, 0.0025), (r + 0.004, 0.003), (r - 0.002, -0.006), (r - 0.006, -0.025), (r - 0.006, -0.080)], (fk, v1 - 0.005, fz), ALONG, p, 96, 40)
    g.cut(m3.CrossSection.circle(r + 0.01, 64).translate((fk, fz)), v1 - 0.105, v1 - 0.099, "dark")
    _blades(g, fk, v1 - 0.045, fz, r - 0.012, "plastic RAL 7016", 3, 0.24)
    q = g.sub()
    _guard(q, fk, v1 - 0.0125, fz, r + 0.004, "paint RAL 7035")
    g.parts += q.parts
    for i in range(4):
        e = math.pi / 4 + i * math.pi / 2
        g.screw((fk + (r + 0.017) * math.cos(e), v1 - 0.004, fz + (r + 0.017) * math.sin(e)), ALONG, 0.55)
    for k in (k0 + 0.014, k1 - 0.160, k1 - 0.014):
        for q in (z + 0.034, z1 - 0.044):
            g.screw((k, v1 - 0.004, q), ALONG, 0.5)
    g.box(k1 - 0.120, k1 - 0.028, v1 - 0.005, v1 - 0.0035, z + 0.08, z + 0.17, "alu", 0.0002, 1)             # the plate of numbers
    for i in range(6):
        g.box(k1 - 0.114, k1 - 0.114 + (0.075 if i % 3 else 0.045), v1 - 0.0036, v1 - 0.0033, z + 0.090 + i * 0.012, z + 0.0925 + i * 0.012, "dark", 0.0001, 1)
    # valves and lagged pipes to the wall
    g.box(k1 - 0.001, k1 + 0.006, 0.17, 0.33, z + 0.07, z + 0.37, p, 0.002)
    for q, rr in ((z + 0.29, 0.0095), (z + 0.18, 0.0125)):
        v = 0.25
        g.turn([(0.0, 0.0), (0.015, 0.0), (0.015, 0.004), (0.011, 0.005), (0.011, 0.016), (0.0, 0.016)], (k1 + 0.005, v, q), (1, 0, 0), "brass", 24)
        g._hex((k1 + 0.013, v, q + 0.010), UP, 0.0085, 0.0, 0.014, "brass")
        g._hex((k1 + 0.013, v - 0.010, q), (0, -1, 0), rr * 1.15, 0.0, 0.016, "brass")
        g.tube([(k1 + 0.013, v - 0.024, q), (k1 + 0.013, v - 0.045, q)], rr * 0.55, "copper", 14)
        path = np.array([(k1 + 0.013, v - 0.040, q), (k1 + 0.014, 0.15, q - 0.004), (k1 + 0.014, 0.08, z + 0.226 + (0.012 if q > z + 0.25 else -0.014)),
                         (k1 + 0.013, 0.002, z + 0.226 + (0.012 if q > z + 0.25 else -0.014))])
        fine = fillet(path, 0.05, 8)
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(fine, axis=0), axis=1))])
        t = np.linspace(0, L[-1], 60)
        fine = np.stack([np.interp(t, L, fine[:, c]) for c in range(3)], 1)
        g.put(K.tube("", "plastic RAL 9001", fine, rr * 1.28 + 0.0007 * (np.arange(60) % 6 < 3), 14))        # lagging, wound with tape
    g.turn([(0.031, 0.0), (0.030, 0.003), (0.022, 0.006), (0.0, 0.006)], (k1 + 0.010, 0.0, z + 0.227), ALONG, "seal", 28, 50)
    g.put(K.tube("", "cable", [(k1 + 0.004, 0.31, z + 0.11), (k1 + 0.018, 0.29, z + 0.085), (k1 + 0.020, 0.18, z + 0.075), (k1 + 0.016, 0.06, z + 0.17), (k1 + 0.012, 0.004, z + 0.212)], 0.0045, 10, spline=8))
    for sg in (-0.3, 0.3):                                                   # the brackets
        k = x + sg
        c = ribbon([(-0.019, -0.026), (-0.019, -0.012), (0.019, -0.012), (0.019, -0.026)], 0.0025, 0.004)
        g.push(c, (k, 0.004, z - 0.001), (1, 0, 0), UP, ALONG, 0.452, "galv")
        up = ribbon([(-0.019, 0.022), (-0.019, 0.004), (0.019, 0.004), (0.019, 0.022)], 0.0025, 0.004)
        g.push(up, (k, 0.0, z - 0.04), (1, 0, 0), ALONG, UP, 0.29, "galv")
        for s in (-1, 1):
            g.push([(0.022, z - 0.038), (0.022, z - 0.008), (0.05, z - 0.014), (0.03, z - 0.038)], (k + s * 0.0205 - 0.001, 0, 0), ALONG, UP, (1, 0, 0), 0.002, "galv")
            g.weld([(k + s * 0.0212, 0.024, z - 0.034), (k + s * 0.0212, 0.024, z - 0.012)], 0.0022, "galv")
        _anchors(g, [(k, z + 0.06), (k, z + 0.20)], 0.0055, 0.009)
        for v in (0.17, 0.40):
            g.turn([(0.0, 0.0), (0.016, 0.0), (0.0175, 0.003), (0.0175, 0.008), (0.015, 0.0115), (0.0, 0.0115)], (k, v, z - 0.0118), UP, "rubber", 24)
            g.bolt((k, v, z - 0.0145), (0, 0, -1), 0.007, 0.006)
        g.run(k, z - 0.04, 0.05, min(1.3, z - F.foot - 0.1))
    g.turn([(0.006, 0.0), (0.009, 0.001), (0.009, 0.012), (0.006, 0.013)], (x - 0.05, 0.24, z + 0.001), (0, 0, -1), "plastic RAL 9005", 16)


def pipe_foot(g: Kit, F, k, v, z, r, slab) -> None:
    """A cast-iron standpipe round the downpipe's end with a rodding eye, over a gully: frame, grate with real slots, a
    kerbed slab, what the water left behind."""
    if slab is not None:
        a0, a1, b0, b1, c0, c1 = slab
        gk0, gk1, gv0, gv1 = k - 0.11, k + 0.11, v + 0.06, v + 0.24
        pit = K.cross([(gk0 + 0.012, gv0 + 0.012), (gk1 - 0.012, gv0 + 0.012), (gk1 - 0.012, gv1 - 0.012), (gk0 + 0.012, gv1 - 0.012)])
        body = K.cross(K.rect(a0, b0, a1, b1, 0.010, 4))
        well = K.cross(K.rect(k - r - 0.045, max(b0 + 0.02, v - r - 0.045), k + r + 0.045, gv0 + 0.004, 0.02, 4))
        M = K.prism(body, K.TOP, c0, c1 - 0.007) + K.prism(body.offset(-0.007), K.TOP, c0, c1)
        M = M - K.prism(pit, K.TOP, c1 - 0.12, c1 + 0.1) - K.prism(well, K.TOP, c1 - 0.010, c1 + 0.1)
        me = M.to_mesh()
        g.put(K.part("", "concrete", np.asarray(me.vert_properties, float)[:, :3], np.asarray(me.tri_verts, int), 35))
        rim = K.cross(K.rect(gk0, gv0, gk1, gv1, 0.006, 4))
        g.cut(rim - pit, c1 - 0.004, c1 + 0.008, "iron", 0.0015, K.TOP)
        bars = K.cross(K.rect(gk0 + 0.0145, gv0 + 0.0145, gk1 - 0.0145, gv1 - 0.0145, 0.004, 3))
        holes = m3.CrossSection.batch_boolean([m3.CrossSection([K.rect(gk0 + 0.030 + i * 0.0245, gv0 + 0.028, gk0 + 0.0425 + i * 0.0245, gv1 - 0.028, 0.006, 5)]) for i in range(7)], m3.OpType.Add)
        g.cut(bars - holes, c1 - 0.012, c1 + 0.006, "iron", 0.0015, K.TOP)
        g.box(gk0 + 0.013, gk1 - 0.013, gv0 + 0.013, gv1 - 0.013, c1 - 0.115, c1 - 0.105, "dark", 0.001)
        for _ in range(5):                                                   # a few leaves the rain brought
            c = np.array([k + g.rng.uniform(-0.16, 0.16), v + g.rng.uniform(0.02, 0.255), c1 + (0.0085 if slab else 0.0)])
            e, s = g.rng.uniform(0, 6.28), g.rng.uniform(0.012, 0.018)
            c[0] = np.clip(c[0], a0 + 0.02, a1 - 0.02)
            c[1] = np.clip(c[1], b0 + 0.02, b1 - 0.02)
            U = np.linspace(-1, 1, 9)
            half = 0.42 * np.sqrt(np.clip(1 - U ** 2, 0, 1)) * (1 - 0.25 * U)
            V = np.concatenate([np.stack([U, sg * half, 0.10 * np.abs(sg) + 0.16 * U ** 2], 1) for sg in (-1, 0, 1)]) * s
            R = np.array([[math.cos(e), -math.sin(e), 0], [math.sin(e), math.cos(e), 0], [0, 0, 1]])
            T = [t for b in (0, 9) for i in range(8) for t in ((b + i, b + i + 1, b + i + 10), (b + i, b + i + 10, b + i + 9))]
            g.put(K.part("", "leaf", V @ R.T + c, np.array(T), 60))
    R0 = min(r + 0.010, v - 0.004)
    top = z + 0.9985
    foot = z + 0.027
    prof = [(R0, 0.0), (R0 + 0.0, 0.010), (R0, 0.70)]
    if v - R0 > 0.012:
        prof = [(R0, 0.0), (R0 + 0.008, 0.002), (R0 + 0.008, 0.016), (R0, 0.022), (R0, 0.70)]
    h = top - foot
    prof = [q for q in prof if q[1] < h - 0.10] + [(R0, h - 0.055), (R0 + 0.0075, h - 0.048), (R0 + 0.0085, h - 0.042), (R0 + 0.0085, h - 0.006), (R0 + 0.0070, h),
                                                   (r + 0.0045, h), (r + 0.0040, h - 0.020)]
    prof = [(min(q[0], v - 0.0005), q[1]) for q in prof]
    g.turn(prof, (k, v, foot), UP, "iron", 56, 40)
    g.turn([(r + 0.0050, 0.0), (r + 0.0045, 0.0020), (r + 0.0005, 0.0035)], (k, v, top - 0.004), UP, "seal", 40, 60)
    ez = z + 0.34                                                            # the rodding eye: an oval cover with two bolts
    out = v + R0
    g.cut(K.cross(K.rounded([(k - 0.030, ez - 0.055), (k + 0.030, ez - 0.055), (k + 0.030, ez + 0.055), (k - 0.030, ez + 0.055)], 0.028, 8)), out - 0.018, out + 0.0035, "iron", 0.002)
    g.cut(K.cross(K.rounded([(k - 0.022, ez - 0.038), (k + 0.022, ez - 0.038), (k + 0.022, ez + 0.038), (k - 0.022, ez + 0.038)], 0.020, 8)), out, out + 0.0075, "iron", 0.002)
    for q in (-0.0455, 0.0455):
        g.bolt((k, out + 0.0035, ez + q), ALONG, 0.0062, 0.002)
    for q in (z + 0.16, z + 0.78):                                           # two ears on the wall
        if v - R0 < 0.05:
            for sk in (-1, 1):
                e = k + sk * (R0 + 0.010)
                g.box(e - 0.013, e + 0.013, max(0.001, 0.0), 0.0085, q - 0.018, q + 0.018, "iron", 0.003, 3)
                g._hex((e + sk * 0.003, 0.0085, q), ALONG, 0.0065, 0.0, 0.005, "steel")
    if z > -0.2:
        g.run(k + 0.02, z + 0.45, 0.20, 0.40, "dirt")


def bin_(g: Kit, F, x, colour) -> None:
    """A two-wheeled 240 l bin: a moulded shell with a drawn-in foot, ribs under its rim, a comb, a domed lid on pins, the grip,
    axle, wheels with a tread and spokes."""
    p = "plastic " + colour.partition(" ")[2]
    g.box(x - 0.34, x + 0.34, 0.05, 0.95, -0.12, 0.025, "concrete", 0.008, 3)
    n = 18

    def ring(z, h, w, v0, v1, r) -> np.ndarray:
        q = K.rounded([(-w, v0), (w, v0), (w, v1), (-w, v1)], r, n // 2)
        return np.column_stack([q[:, 0] + x, q[:, 1], np.full(len(q), z)])

    def lie(t):                                                              # width / back / front over the height
        return 0.228 + 0.050 * t, 0.205 - 0.055 * t, 0.715 + 0.120 * t
    rows, zs = [], np.concatenate([[0.072, 0.074, 0.080, 0.092], np.linspace(0.12, 0.90, 14), [0.915, 0.920, 0.940, 0.945, 0.990, 0.995]])
    for i, z in enumerate(zs):
        t = (z - 0.07) / 0.93
        w, b, f = lie(t)
        s = (-0.022, -0.012, -0.004, 0.0)[i] if i < 4 else 0.0
        s += {18: 0.0, 19: 0.004, 20: 0.012, 21: 0.014, 22: 0.014, 23: 0.012}.get(i, 0.0)
        if 0.35 < z < 0.80:                                                  # the panel in its front and sides stands back 3 mm
            s -= 0.003 * min(1.0, (z - 0.35) / 0.03, (0.80 - z) / 0.03)
        rows.append(ring(z, 0, w + s, b - s, f + s, 0.055))
    V = np.concatenate(rows)
    m = len(rows[0])
    i = np.arange(m)
    j = (i + 1) % m
    T = [np.concatenate([np.stack([q * m + i, q * m + j, q * m + m + j], 1), np.stack([q * m + i, q * m + m + j, q * m + m + i], 1)]) for q in range(len(rows) - 1)]
    cap = np.asarray(m3.triangulate([rows[0][:, :2]]), int)
    T = np.concatenate(T + [cap[:, ::-1]])
    g.put(K.part("", p, V, T, 38))
    for q in np.linspace(-0.20, 0.20, 9):                                    # ribs under the rim, front
        g.box(x + q - 0.002, x + q + 0.002, 0.812, 0.8435, 0.900, 0.944, p, 0.0012, 1)
    for sg in (-1, 1):
        for q in np.linspace(0.24, 0.76, 9):
            g.box(x + sg * 0.279 - 0.008, x + sg * 0.279 + 0.008, q - 0.002, q + 0.002, 0.902, 0.944, p, 0.0012, 1)
    g.box(x - 0.17, x + 0.17, 0.836, 0.852, 0.945, 0.982, p, 0.005, 3)       # the comb the lorry lifts it by
    # the lid: domed, its rim turned down, a grip in front
    U, W0 = np.linspace(-1, 1, 25), np.linspace(-1, 1, 31)
    a, b = np.meshgrid(U, W0, indexing="ij")
    kk = 0.297 * a
    vv = 0.500 + 0.372 * b
    corner_ = np.clip((np.abs(a) - 0.80) / 0.20, 0, 1) ** 2 * np.clip((np.abs(b) - 0.84) / 0.16, 0, 1) ** 2
    kk -= np.sign(a) * 0.018 * corner_
    vv -= np.sign(b) * 0.018 * corner_
    edge = np.maximum(np.abs(a) ** 10, np.abs(b) ** 14)
    zz = 1.012 + 0.034 * (1 - np.abs(a) ** 2.2) * (1 - 0.6 * np.abs(b) ** 3) * 1.0 - 0.024 * edge
    zz += 0.0030 * (np.abs(np.abs(a) - 0.55) < 0.05)
    up = np.stack([kk + x, vv, np.minimum(zz, 1.0495)], 2)
    lo = up - np.array([0, 0, 0.004])
    P = np.concatenate([up.reshape(-1, 3), lo.reshape(-1, 3)])
    na, nb = up.shape[:2]
    i, j = (q.ravel() for q in np.meshgrid(np.arange(na - 1), np.arange(nb - 1), indexing="ij"))
    q = i * nb + j
    top = np.concatenate([np.stack([q, q + nb, q + nb + 1], 1), np.stack([q, q + nb + 1, q + 1], 1)])
    rim = list(range(nb)) + [i * nb + nb - 1 for i in range(1, na)] + [(na - 1) * nb + c for c in range(nb - 2, -1, -1)] + [i * nb for i in range(na - 2, 0, -1)]
    off = na * nb
    side = [t for c, e in zip(rim, rim[1:] + rim[:1]) for t in ((c, e + off, e), (c, c + off, e + off))]
    g.put(K.part("", p, P, np.concatenate([top, top[:, ::-1] + off, np.array(side)]), 40))
    g.box(x - 0.09, x + 0.09, 0.862, 0.888, 0.985, 1.004, p, 0.007, 4)
    # the grip and the lid's hinge behind
    for sg in (-1, 1):
        g.box(x + sg * 0.222 - 0.014, x + sg * 0.222 + 0.014, 0.090, 0.190, 0.985, 1.022, p, 0.010, 4)
        g.turn([(0.0, 0.0), (0.009, 0.0), (0.009, 0.006), (0.007, 0.008), (0.0, 0.008)], (x + sg * 0.236, 0.108, 1.006), (sg, 0, 0), "plastic RAL 9005", 20)
    g.tube([(x - 0.235, 0.100, 1.012), (x + 0.235, 0.100, 1.012)], 0.0145, p, 24)
    # axle and wheels
    g.tube([(x - 0.285, 0.19, 0.125), (x + 0.285, 0.19, 0.125)], 0.010, "steel", 20)
    for sg in (-1, 1):
        c = (x + sg * 0.258, 0.19, 0.125)
        d = (sg, 0, 0)
        g.turn([(0.078, -0.022), (0.094, -0.021), (0.0985, -0.016), (0.0985, -0.0065), (0.0960, -0.0060), (0.0960, -0.0035), (0.0985, -0.0030), (0.0985, 0.0030), (0.0960, 0.0035),
                (0.0960, 0.0060), (0.0985, 0.0065), (0.0985, 0.016), (0.094, 0.021), (0.078, 0.022), (0.078, -0.022)], c, d, "rubber", 72, 30)
        g.turn([(0.079, -0.018), (0.079, 0.018), (0.070, 0.018), (0.068, 0.006), (0.068, -0.006), (0.070, -0.018), (0.079, -0.018)], c, d, "plastic RAL 9005", 56, 35)
        g.turn([(0.0, -0.020), (0.022, -0.020), (0.022, 0.018), (0.018, 0.021), (0.0, 0.021)], c, d, "plastic RAL 9005", 32)
        for i in range(8):
            e = 2 * math.pi * i / 8
            a0, a1 = np.array([0, math.cos(e), math.sin(e)]) * 0.018 + c, np.array([0, math.cos(e), math.sin(e)]) * 0.072 + c
            g.put(K.bar("", "plastic RAL 9005", [a0, a1], K.rect(-0.004, -0.010, 0.004, 0.010, 0.002, 2), up=(0, -math.sin(e), math.cos(e))))
        g.cut(m3.CrossSection.circle(0.070, 40).translate((c[1], c[2])), c[0] - 0.002, c[0] + 0.002, "plastic RAL 9005", 0.0, np.array([[0., 0, 1], [1, 0, 0], [0, 1, 0]]))
    first = len(g.parts)
    g.cut(K.cross(K.rect(x - 0.055, 0.60, x + 0.055, 0.665, 0.004, 3)), -0.002, 0.0015, "paint RAL 9016")
    num = str(int(g.rng.integers(12, 98)))
    g.text(num, x, 0.612, 0.040, 0.001, 0.0018, "paint RAL 9005")
    for q in g.parts[first:]:                                                # on the shell's sloping front
        q.V[:, 1] += 0.7846 + 0.129 * (q.V[:, 2] - 0.6325)


def ladder(g: Kit, F, x, d, w, top, low, flights, step) -> None:
    """The caged ladder: stiles, ribbed rungs welded in, wall brackets on anchors, hoops and straps bolted together, joints,
    a grating between two flights, a tread plate onto the roof."""
    per = top / flights
    m = "galv"
    for c, z in S._brackets(F, x, top, low, flights, step):
        for sg in (-1, 1):
            k = c + sg * w
            g.box(k - 0.026, k + 0.026, 0.0, 0.006, z - 0.028, z + 0.028, m, 0.0015, 1)
            g.box(k - 0.003, k + 0.003, 0.005, d + 0.006, z - 0.019, z + 0.019, m, 0.0012, 1)
            g.weld([(k + 0.004, 0.007, z - 0.018), (k + 0.004, 0.007, z + 0.018)], 0.0026, m)
            g.weld([(k - 0.004, 0.007, z - 0.018), (k - 0.004, 0.007, z + 0.018)], 0.0026, m)
            _anchors(g, [(k + sg * 0.014, z), ], 0.006, 0.009)
            g.bolt((k + sg * 0.016, d, z), (sg, 0, 0), 0.009, 0.0)
        g.run(c + w, z - 0.028, 0.05, float(g.rng.uniform(0.3, 0.8)))
        g.run(c - w, z - 0.028, 0.04, float(g.rng.uniform(0.3, 0.7)), "dirt")
    rung = g.sub()                                                           # one rung: 28 mm square, ribs on top, its two welds
    rung.push(K.rect(-0.014, -0.014, 0.014, 0.014, 0.004, 3), (-w + 0.012, 0, 0), ALONG, UP, (1, 0, 0), 2 * w - 0.024, m)
    for i in range(4):
        rung.box(-w + 0.03, w - 0.03, -0.0095 + i * 0.0063 - 0.0011, -0.0095 + i * 0.0063 + 0.0011, 0.0132, 0.0152, m, 0.0007, 0)
    sq = [(s, q) for s, q in K.rect(-0.0145, -0.0145, 0.0145, 0.0145, 0.004, 2)]
    for sg in (-1, 1):
        rung.weld([(sg * (w - 0.0128), s, q) for s, q in sq], 0.0028, m, True, 1.5 if top < 7.5 else 2.6, 5)
    for i in range(flights):
        c = x + (step if i % 2 else 0.0)
        z0 = 0.10 if i == 0 else per * i
        z1 = top + 1.1 if i == flights - 1 else per * (i + 1) + 1.0
        for sg in (-1, 1):
            k = c + sg * w
            g.box(k - 0.0125, k + 0.0125, d - 0.0325, d + 0.0325, z0, z1, m, 0.004, 3)
            for q in np.arange(z0 + 2.8, z1 - 0.6, 2.8):                     # a joint in the stile
                g.box(k + sg * 0.0125 - 0.003, k + sg * 0.0125 + 0.003, d - 0.022, d + 0.022, q - 0.09, q + 0.09, m, 0.0012)
                g.box(k - 0.0129, k + 0.0129, d - 0.0329, d + 0.0329, q - 0.0006, q + 0.0006, "dark", 0.0002, 1)
                for e in (-0.065, -0.030, 0.030, 0.065):
                    g._hex((k + sg * 0.0155, d, q + e), (sg, 0, 0), 0.0072, 0.0, 0.0050, "steel")
            g.box(k - 0.0135, k + 0.0135, d - 0.034, d + 0.034, z0 - 0.004, z0 + 0.012, "plastic RAL 9005", 0.003)
            g.box(k - 0.0132, k + 0.0132, d - 0.0332, d + 0.0332, z1 - 0.004, z1 + 0.0015, m, 0.002)
        n = int((min(z1, per * (i + 1)) - z0) / S.RUNG)
        g.copies(rung.parts, [(c, d, z0 + q * S.RUNG) for q in range(1, n + 1)])
        base = z0 + (S.CAGE_FROM if i == 0 else 2.2)
        if z1 - base <= 0.8:
            continue
        N = 28 if top < 7.5 else 20
        R = w + 0.10
        A = np.linspace(0, math.pi, N + 1)
        P = np.stack([c - R * np.cos(A), d + 0.02 + 0.74 * np.sin(A) * 0.945, np.zeros(N + 1)], 1)
        up = np.stack([-np.cos(A) / R, np.sin(A) / 0.70, np.zeros(N + 1)], 1)
        hoop = g.sub()
        sec = K.rect(-0.0025, -0.025, 0.0025, 0.025, 0.0016, 1)
        hoop.put(K.bar("", m, P, sec, up=up))
        for sg in (-1, 1):                                                   # its lug on the stile
            a, b = c + sg * (w + 0.0125), c + sg * (R + 0.0025)
            hoop.box(min(a, b), max(a, b), d + 0.004, d + 0.010, -0.025, 0.025, m, 0.0015, 1)
            hoop.box(c + sg * (w + 0.015) - 0.0025, c + sg * (w + 0.015) + 0.0025, d - 0.026, d + 0.010, -0.025, 0.025, m, 0.0012, 1)
            hoop.bolt((c + sg * (w + 0.0175), d - 0.010, 0.0), (sg, 0, 0), 0.009, 0.0)
            hoop.weld([(c + sg * (R + 0.0005), d + 0.012, -0.023), (c + sg * (R + 0.0005), d + 0.012, 0.023)], 0.0026, m, False, 1.5, 5)
        straps = [0.52, 1.05, math.pi / 2, math.pi - 1.05, math.pi - 0.52]
        spots = [(np.array([c - (R - 0.004) * math.cos(e), d + 0.02 + 0.6955 * math.sin(e), 0.0]), np.array([-math.cos(e) / R, math.sin(e) / 0.70, 0.0])) for e in straps]
        for o, u in spots:
            u = u / np.linalg.norm(u)
            hoop.turn([(0.0085, 0.0), (0.0080, 0.0016), (0.0045, 0.0042), (0.0, 0.0050)], o + u * 0.0066, u, "steel", 18, 50)
            hoop._hex(o - u * 0.0030, -u, 0.0068, 0.0, 0.0055, "steel")
        hoops = max(2, int(math.ceil((z1 - 0.1 - base) / 1.1)) + 1)
        g.copies(hoop.parts, [(0.0, 0.0, base + (z1 - 0.1 - base) * q / (hoops - 1)) for q in range(hoops)])
        for o, u in spots:
            u = u / np.linalg.norm(u)
            g.push(K.rect(-0.0015, -0.020, 0.0015, 0.020, 0.0010, 2), (o[0], o[1], base - 0.024), u, np.cross(UP, u), UP, z1 - 0.1 - base + 0.048, m)
        if i < flights - 1:                                                  # the landing: a grating in a frame
            z = per * (i + 1)
            a0, a1, b0, b1 = x - w - 0.02, x + w + 0.02 + step, max(S.OFF, d - 0.55), d - 0.05
            g.box(a0, a1, b0, b0 + 0.004, z - 0.05, z, m, 0.001, 1)
            g.box(a0, a1, b1 - 0.004, b1, z - 0.05, z, m, 0.001, 1)
            for k in (a0, a1 - 0.004):
                g.box(k, k + 0.004, b0, b1, z - 0.05, z, m, 0.001, 1)
            for k in np.arange(a0 + 0.034, a1 - 0.01, 0.034):
                g.box(k - 0.0015, k + 0.0015, b0 + 0.003, b1 - 0.003, z - 0.030, z - 0.001, m, 0.0006, 0)
            for v in np.arange(b0 + 0.038, b1 - 0.01, 0.038):
                g.tube([(a0 + 0.003, v, z - 0.005), (a1 - 0.003, v, z - 0.005)], 0.0028, m, 6)
    c = x + (step if (flights - 1) % 2 else 0.0)                             # the plate onto the roof, its front edge turned down
    inn = S._inn(F)
    sheet = ribbon([(d - 0.043, top + 0.036), (d - 0.043, top + 0.0755), (inn + 0.012, top + 0.0755), (inn + 0.002, top + 0.068)], 0.004, 0.006)
    g.push(sheet, (c - 0.27, 0, 0), ALONG, UP, (1, 0, 0), 0.54, m)
    drop = g.sub()
    drop.put(K.rbox("", m, (0.026, 0.006, 0.0032), (0, 0, 0), 0.0015, 0).moved(_yaw(0.7)))
    other = g.sub()
    other.put(K.rbox("", m, (0.026, 0.006, 0.0032), (0, 0, 0), 0.0015, 0).moved(_yaw(-0.7)))
    spots = [(c + k, v, top + 0.0778) for k in np.arange(-0.24, 0.25, 0.032) for v in np.arange(inn + 0.03, d - 0.05, 0.032)]
    g.copies(drop.parts, spots[::2])
    g.copies(other.parts, spots[1::2])
    for sg in (-1, 1):
        g.bolt((c + sg * 0.20, d - 0.075, top + 0.0776), UP, 0.009, 0.0)


def _yaw(a: float) -> np.ndarray:
    return np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1.0]])


# -- on the roof: drawn round (0, 0, 0) = the roof's surface; x along the ridge, y across --------------------------------

def lid(g: Kit, F, **_no) -> None:
    """The roof hatch: a kerb with its flashing, a double-skinned lid with a turned edge and a pressed cross, hinges, a hasp."""
    sheet = ribbon([(-0.070, 0.0035), (0.0, 0.0035), (0.0, 0.285)], 0.002, 0.012, 4)
    g.frame(-0.42, 0.42, -0.42, 0.42, sheet, "paint RAL 7035")                # frame() lies in (k, z): turned flat below
    p = g.parts.pop()
    V = p.V[:, [0, 2, 1]]
    g.put(K.part("", p.mat, V, p.T[:, ::-1], 35))
    for sk in (-1, 1):
        for q in np.linspace(-0.44, 0.44, 5):
            for at in ((sk * 0.468, q), (q, sk * 0.468)):
                g.screw((*at, 0.0040), UP, 0.8, True)
    g.box(-0.425, 0.425, -0.425, 0.425, 0.283, 0.297, "rubber", 0.004)
    U = np.linspace(-1, 1, 33)
    a, b = np.meshgrid(U, U, indexing="ij")
    out = np.maximum(np.abs(a), np.abs(b))
    z = 0.352 + 0.022 * (1 - out ** 2)
    z += 0.0045 * np.exp(-((np.abs(a) - np.abs(b)) / 0.05) ** 2) * (out < 0.86) * (out > 0.1)
    s = 0.478
    V = np.stack([a * s, b * s, z], 2).reshape(-1, 3)
    n = 33
    i, j = (q.ravel() for q in np.meshgrid(np.arange(n - 1), np.arange(n - 1), indexing="ij"))
    q = i * n + j
    g.put(K.part("", "galv", V, np.concatenate([np.stack([q, q + n, q + n + 1], 1), np.stack([q, q + n + 1, q + 1], 1)]), 40))
    skirt = ribbon([(0.004, 0.3525), (0.0, 0.3485), (0.0, 0.3000), (0.012, 0.3000)], 0.0016, 0.003)
    g.frame(-0.4795, 0.4795, -0.4795, 0.4795, skirt, "galv")
    p = g.parts.pop()
    g.put(K.part("", p.mat, p.V[:, [0, 2, 1]], p.T[:, ::-1], 35))
    for k in (-0.28, 0.28):                                                  # hinges at one side, a hasp with its padlock at the other
        g.turn([(0.0, -0.045), (0.0075, -0.045), (0.0075, 0.045), (0.0, 0.045)], (k, 0.487, 0.305), (1, 0, 0), "steel", 18)
        g.box(k - 0.040, k + 0.040, 0.478, 0.483, 0.300, 0.345, "steel", 0.0015)
        for e in (-0.025, 0.025):
            g._hex((k + e, 0.483, 0.330), ALONG, 0.0055, 0.0, 0.0035, "steel")
    g.box(-0.018, 0.018, -0.4845, -0.4795, 0.235, 0.340, "steel", 0.0015)
    g.box(-0.020, 0.020, -0.496, -0.481, 0.205, 0.243, "brass", 0.004, 3)
    g.tube([(-0.012, -0.4885, 0.240), (-0.012, -0.4885, 0.262), (0.012, -0.4885, 0.262), (0.012, -0.4885, 0.240)], 0.0032, "steel", 12, 0.011, 6)


def ridge(g: Kit, F, a, w, half) -> None:
    """A ridge vent: throat and folded flanges on both slopes, two blades a side, end plates, a cap over the ridge with ribs,
    screws with rubber rings. Each half is drawn on its own slope (``half`` = -1 / 1)."""
    s = half

    def put(outline, k0, k1, m) -> None:
        q = np.asarray(outline, float) * [s, 1.0]
        g.push(q, (k0, 0, 0), ALONG, UP, (1, 0, 0), k1 - k0, m)
    t = w * 0.66
    put(ribbon([(w * 0.995, 0.0030), (t, 0.0030), (t, 0.050), (t - 0.012, 0.056)], 0.0016, 0.004), -a, a, "galv")            # flange and lower throat
    put([(0.0, 0.002), (t - 0.030, 0.002), (t - 0.030, 0.196), (0.0, 0.196)], -a + 0.02, a - 0.02, "dark")
    for j in range(2):
        q = 0.045 + j * 0.090
        put(ribbon([(t - 0.018, q + 0.074), (t - 0.004, q + 0.062), (w * 0.84, q + 0.010), (w * 0.86, q)], 0.0014, 0.004), -a + 0.028, a - 0.028, "galv")
    p = 0.0125
    g.wires([((k, s * (t - 0.024), 0.05), (k, s * (t - 0.024), 0.196)) for k in np.arange(-a + 0.03, a - 0.03, p)] +
            [((-a + 0.03, s * (t - 0.0228), q), (a - 0.03, s * (t - 0.0228), q)) for q in np.arange(0.06, 0.195, p)], 0.0006, "steel", 4)
    for e in (-1, 1):                                                        # the end plate with its rim
        put([(0.0, 0.0012), (w * 0.90, 0.0012), (w * 0.90, 0.200), (0.0, 0.210)], e * a - (0.026 if e > 0 else -0.024), e * a - (0.024 if e > 0 else -0.026), "galv")
        put([(w * 0.90 - 0.0016, 0.0012), (w * 0.90, 0.0012), (w * 0.90, 0.200), (w * 0.90 - 0.0016, 0.200)], *sorted((e * a - e * 0.025, e * a)), "galv")
    put(ribbon([(0.0, 0.2325), (w * 0.955, 0.2265), (w * 0.985, 0.2230), (w * 0.985, 0.2125), (w * 0.950, 0.2125)], 0.0016, 0.003), -a - 0.046, a + 0.046, "galv")
    for k in np.linspace(-a + 0.18, a - 0.18, 5):                            # ribs in the cap
        put(K.rounded([(0.0, 0.2325), (w * 0.93, 0.2270), (w * 0.90, 0.2310), (0.0, 0.2365)], [0, 0.002, 0.004, 0], 3), k - 0.014, k + 0.014, "galv")
    for k in np.linspace(-a + 0.06, a - 0.06, 8):
        g.screw((k, s * w * 0.84, 0.0038), UP, 0.8, True)
    for k in (-a + 0.05, 0.0, a - 0.05):
        g.screw((k, s * w * 0.60, 0.2300), UP, 0.7, True)
    P = [(k, s * (w * 0.999), 0.0015) for k in np.linspace(-a, a, 60)]
    g.put(K.tube("", "seal", P, 0.004 * g.rng.uniform(0.8, 1.15, 60), 7))


def cowl(g: Kit, F, **_no) -> None:
    """A roof cowl: kerb with a turned flange, a spun pipe, a mushroom cap on three straps over a bird mesh."""
    sheet = ribbon([(-0.018, 0.0030), (0.0, 0.0030), (0.0, 0.246), (0.05, 0.246)], 0.0025, 0.008, 4)
    g.frame(-0.28, 0.28, -0.28, 0.28, sheet, "paint RAL 7035")
    p = g.parts.pop()
    g.put(K.part("", p.mat, p.V[:, [0, 2, 1]], p.T[:, ::-1], 35))
    hole = m3.CrossSection.circle(0.161, 64)
    g.cut(K.cross(K.rect(-0.262, -0.262, 0.262, 0.262, 0.02, 5)) - hole, 0.2465, 0.2495, "alu", 0.0008, K.TOP)
    for sk in (-1, 0, 1):
        for sz in (-1, 0, 1):
            if sk or sz:
                g.screw((sk * 0.235, sz * 0.235, 0.2495), UP, 0.8, True)
    g.turn([(0.205, 0.249), (0.180, 0.252), (0.166, 0.262), (0.162, 0.285), (0.160, 0.330), (0.160, 0.545), (0.1635, 0.548), (0.1635, 0.552), (0.157, 0.552), (0.157, 0.40)],
           (0, 0, 0), UP, "alu", 128, 35)
    g.cut(m3.CrossSection.circle(0.156, 48), 0.40, 0.403, "dark", 0.0, K.TOP)
    g.turn([(0.262, 0.571), (0.258, 0.566), (0.254, 0.571), (0.2545, 0.582), (0.2538, 0.600), (0.2505, 0.619), (0.243, 0.635), (0.231, 0.650), (0.215, 0.664), (0.195, 0.676), (0.170, 0.688), (0.140, 0.699), (0.105, 0.708), (0.070, 0.7145), (0.035, 0.7178), (0.0, 0.7185)],
           (0, 0, 0), UP, "alu", 96, 40)
    g.turn([(0.2525, 0.575), (0.2515, 0.612), (0.233, 0.642), (0.188, 0.674), (0.0, 0.700)], (0, 0, 0), UP, "alu", 128, 40)
    ring = [(0.200 * c, 0.200 * s) for c, s in _rings(96, 1.0)]
    g.wires([((c, s, 0.548), (c * 1.02, s * 1.02, 0.660)) for c, s in ring], 0.0008, "steel", 4)
    for q in np.linspace(0.555, 0.655, 9):
        g.wires([((*a, q), (*b, q)) for a, b in zip(ring, ring[1:] + ring[:1])], 0.0008, "steel", 4)
    g.turn([(0.162, 0.546), (0.203, 0.546), (0.203, 0.549), (0.162, 0.549)], (0, 0, 0), UP, "alu", 128)
    for i in range(3):
        e = 2 * math.pi * i / 3 + 0.4
        c, s = math.cos(e), math.sin(e)
        P = [(0.162 * c, 0.162 * s, 0.47), (0.163 * c, 0.163 * s, 0.53), (0.215 * c, 0.215 * s, 0.575), (0.215 * c, 0.215 * s, 0.655)]
        g.put(K.bar("", "steel", fillet(P, 0.012), K.rect(-0.0015, -0.012, 0.0015, 0.012, 0.001, 2), up=(c, s, 0.0)))
    g._hex((0, 0, 0.7178), UP, 0.0095, 0.0, 0.0016, "steel")
    r = [(q * c, q * s, 0.2505) for q in (0.206,) for c, s in _rings(64, 1.0)]
    g.put(K.tube("", "seal", r, 0.0035, 7, closed=True))


# ----------------------------------------------------------------------------------------------------------------------
# one item
# ----------------------------------------------------------------------------------------------------------------------

WALL = {"lamp": lamp, "bollard": bollard, "corner": corner, "plate": plate, "sign": sign, "entrance": entrance, "louvre": louvre,
        "extract": extract, "meter": meter, "tray": tray, "tap": tap, "unit": unit, "foot": pipe_foot, "bin": bin_, "ladder": ladder}
ROOF = {"lid": lid, "cowl": cowl, "ridge": ridge}


def shape(T, B, item) -> list:
    """The Close-up pieces of ``item`` (of ``B.items``) in the building's coordinates, one per material."""
    what, n = item.close
    g = Kit(zlib.crc32(f"{B.id}:{what}:{item.where}:{item.solid[0][1]:.3f}:{item.solid[0][0][0][0]:.2f}".encode()))
    if what in WALL:
        F = next(F for F in B.faces if F.wid == item.where)
        WALL[what](g, F, **n)
        R = np.array([[F.u[0], F.n[0], 0.0], [F.u[1], F.n[1], 0.0], [0.0, 0.0, 1.0]])
        parts = [p.moved(R, (F.o[0], F.o[1], F.level)) for p in g.parts]
    else:
        parts = _on_roof(T, g, what, n)
    by: dict = {}
    for p in parts:
        by.setdefault(p.mat, []).append(p)
    out = []
    for m, ps in by.items():
        q = K.join(ps)
        if any(p.uv is not None for p in ps):
            q.uv = np.concatenate([p.uv if p.uv is not None else np.zeros((len(p.V), 2)) for p in ps])
        out.append(q)
    return out


def _on_roof(T, g: Kit, what: str, n: dict) -> list:
    """Drawn on a flat table, then laid on the roof: every point goes up by the roof's height under it."""
    sh, u, v = n["sh"], n["u"], n["v"]
    fr, lv = sh.frame, T.room_level.get(sh.r.id, 0.0)
    if what == "ridge":
        for half in (-1, 1):
            ridge(g, None, n["a"], n["w"], half)
    else:
        ROOF[what](g, None)
    out = []
    for p in g.parts:
        U, V2 = u + p.V[:, 0], v + p.V[:, 1]
        h = np.array([fr.under_uv(a, b) for a, b in zip(U.tolist(), V2.tolist())]) + fr.th + lv
        V = np.stack([U * fr.ux + V2 * fr.vx, U * fr.uy + V2 * fr.vy, h + p.V[:, 2]], 1)
        T2 = p.T if fr.ux * fr.vy - fr.uy * fr.vx > 0 else p.T[:, ::-1]
        e = 1e-3                                                             # the slope bends the normals along
        gu = np.array([(fr.under_uv(a + e, b) - fr.under_uv(a - e, b)) / (2 * e) for a, b in zip(U.tolist(), V2.tolist())])
        gv = np.array([(fr.under_uv(a, b + e) - fr.under_uv(a, b - e)) / (2 * e) for a, b in zip(U.tolist(), V2.tolist())])
        N = np.stack([p.N[:, 0] - gu * p.N[:, 2], p.N[:, 1] - gv * p.N[:, 2], p.N[:, 2]], 1)
        N = np.stack([N[:, 0] * fr.ux + N[:, 1] * fr.vx, N[:, 0] * fr.uy + N[:, 1] * fr.vy, N[:, 2]], 1)
        out.append(K.Part("", p.mat, V, T2, N / np.linalg.norm(N, axis=1, keepdims=True), uv=p.uv))
    return out


def triangles(parts) -> int:
    return sum(len(p.T) for p in parts)
