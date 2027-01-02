"""The room inside a car and the tools to line it (task 0905h): the body's own section seen from within, long mouldings, dished shells and cushions, plates that lie on a bent wall.
x along the car, y to the left, z from the rail, metres. Nothing here knows which car it is: ``Room`` takes any ``body_car.Plan``."""
from __future__ import annotations

import math

import numpy as np

from ... import machine_kit as M
from ...kit import FRONT, TOP, Part, bar, part, revolve, tube                               # noqa: F401
from .._side import Side, box, grown, union                                       # noqa: F401
from ..body_car import WALL

# what each sort of inside is made of: the posts, cloth, walls, floor, the seats' shells
STYLE = {"shell": dict(post="room_steel", cloth="room_cloth", wall="room_wall", panel="room_panel", floor="room_floor", shell="room_shell", trim="room_dark", leaf="room_alu"),
         "bench": dict(post="room_blue", cloth="room_cloth", wall="room_wall", panel="room_panel", floor="room_floor", shell="room_shell", trim="room_dark", leaf="room_panel"),
         "back": dict(post="room_yellow", cloth="room_cloth", wall="room_wall", panel="room_panel", floor="room_floor", shell="room_shell", trim="room_dark", leaf="room_panel"),
         "old": dict(post="room_red", cloth="room_cloth_b", wall="room_wall", panel="room_panel", floor="room_lino", shell="room_shell", trim="room_dark", leaf="room_red")}


class Inner:
    """A section with its sides turned round: ``d`` goes into the room, and it is counted from the roof down, so that all of ``Side`` works on it."""
    def __init__(self, S, off):
        self.S, self.off, self.first, self.end = S, off, -S.end, -S.first

    def rows(self, off, degrees=90.0):
        return -self.S.rows(off, degrees)[::-1]

    def way(self, s):
        ny, nz = self.S.way(-np.asarray(s, float))
        return -ny, -nz

    def yz(self, s):
        y, z = self.S.yz(-np.asarray(s, float))
        ny, nz = self.way(s)
        return y + self.off * ny, z + self.off * nz

    def lay(self, x, s, d=0.0):
        P, N = self.S.lay(x, -np.asarray(s, float), -(self.off + np.asarray(d)))
        return P, -N


def turned_over(c):
    return c.mirror((0, 1))


class Lining(Side):
    """``aim`` = turn every ring so that it looks at the middle of its own window from the room."""
    aim = False

    def lay_out(self, p, both=True):
        if self.aim:
            m = p.V.mean(0)
            faced(p, m + np.array([0, -math.copysign(.10, m[1]), 0]))
        return super().lay_out(p, both)


class Wall:
    """Panels, sheets and rings on the lining, ``off`` behind the outer sheet. Outlines are (x, s) as the outside's; ``d`` > 0 stands into the room."""
    def __init__(self, S, v, put, off=WALL):
        self.S, self.off, self.side = S, off, Lining(Inner(S, off), v, put)
        q = np.linspace(S.first, S.end, 900)
        self._s, (y, z) = q, S.yz(q)
        ny, nz = S.way(q)
        self._y, self._z = y - off * ny, z - off * nz
        self._top = int(np.argmax(self._z))

    def at_z(self, z):
        """s where the lining is at this height."""
        k = self._top + 1
        return float(np.interp(z, self._z[:k], self._s[:k]))

    def half(self, z):
        k = self._top + 1
        return float(np.interp(z, self._z[:k], self._y[:k]))

    def _turn(self, d):
        return (lambda x, s: d(x, -s)) if callable(d) else d

    def sheet(self, name, mat, c, d=0.0, **kw):
        if c.is_empty():
            return None
        return self.side.sheet(name, mat, turned_over(c), self._turn(d), **kw)

    def panel(self, name, mat, c, d=0.0, r=.004, deep=.012, **kw):
        if c.is_empty():
            return None
        return self.side.panel(name, mat, turned_over(c), self._turn(d), r=r, deep=deep, **kw)

    def ring(self, name, mat, c, section, d=0.0, aim=False, **kw):
        if not c.is_empty():
            self.side.aim = aim
            self.side.ring(name, mat, turned_over(c), section, d, **kw)
            self.side.aim = False

    def box(self, x0, z0, x1, z1, r=0.0, n=5):
        """An outline between two heights on the lining."""
        return box(x0, self.at_z(z0), x1, self.at_z(z1), r, n)

    def frame(self, k, x, z0, z1, lift=0.0):
        """A flat place on the left (k = 1) or right wall between two heights: (turn, middle) for parts drawn in the plane (u to the reader's right, v up, w out of it)."""
        a, b = np.array([0, k * self.half(z0), z0]), np.array([0, k * self.half(z1), z1])
        up = (b - a) / np.linalg.norm(b - a)
        right = np.array([k, 0, 0.0])
        out = np.cross(right, up)
        return np.stack([right, up, out], 1), (a + b) / 2 + [x, 0, 0] + out * lift


class Room:
    """One car's inside: its plan ``P`` (``_city.City``), its values ``v``, where the parts go (``s``: a ``Look``)."""
    def __init__(self, s, A, P, v):
        self.s, self.A, self.P, self.v, self.L, self.S, self.st = s, A, P, v, P.L, P.S, STYLE[P.style]
        if v.trim != "usual":
            self.st = {**self.st, **{k: f"room_{k}_{v.trim}" for k in ("cloth", "post", "floor", "wall")}}
        self.style, self.bed, self.top = P.style, P.bed, P.ceiling
        self.wall = Wall(P.S, v, s.put)
        self.put, self.both = s.put, s.both
        self.x0, self.x1 = -P.L + .10, P.L - .10
        self.rng = np.random.default_rng(int(P.L * 100) + 5)

    def lamp(self, near=0.0, side=1):
        """What a part is called to shine with the car's light."""
        return next((q.lamp for q in self.s.out if q.lamp.startswith("inside") and q.lamp.endswith("face")), "")


# --------------------------------------------------------------------------------------------- long mouldings
def faced(p, toward):
    """An open skin turned so that its front looks at a point (or, for an array, each triangle at its own)."""
    g = np.cross(p.V[p.T[:, 1]] - p.V[p.T[:, 0]], p.V[p.T[:, 2]] - p.V[p.T[:, 0]])
    if np.einsum("ij,ij->i", g, np.asarray(toward, float) - p.V[p.T].mean(1)).sum() < 0:
        p.T, p.N = p.T[:, ::-1], -p.N
    return p


def run(name, mat, line, x0, x1, inside=(0.0, None), angle=32, closed=False):
    """An outline across the car ((y, z), …) carried from x0 to x1: open skin, or a solid with ends when ``closed``."""
    Q = np.asarray(line, float)
    if closed:
        return M.loft(name, mat, [np.column_stack([np.full(len(Q), x), Q]) for x in (x0, x1)], angle=angle)
    n = len(Q)
    V = np.concatenate([np.column_stack([np.full(n, x), Q]) for x in (x0, x1)])
    i = np.arange(n - 1)
    T = np.concatenate([np.stack([i, i + 1, n + i + 1], 1), np.stack([i, n + i + 1, n + i], 1)])
    y, z = inside
    return faced(part(name, mat, V, T, angle), ((x0 + x1) / 2, y, Q[:, 1].mean() - 1.0 if z is None else z))


def soft(line, r, n=4):
    """An open line of straight pieces with its corners rounded; ``r`` one number or one for every inner corner."""
    P = [np.asarray(p, float) for p in line]
    rs = [r] * (len(P) - 2) if np.isscalar(r) else list(r)
    out = [P[0]]
    for a, b, c, q in zip(P[:-2], P[1:-1], P[2:], rs):
        u, w = a - b, c - b
        la, lb = np.linalg.norm(u), np.linalg.norm(w)
        u, w = u / la, w / lb
        t = min(q / max(math.tan(math.acos(np.clip(u @ w, -1, 1)) / 2), 1e-6), .48 * la, .48 * lb)
        if q <= 0 or t < 1e-5:
            out.append(b)
            continue
        for k in np.linspace(0, 1, n + 1):
            out.append((1 - k) ** 2 * (b + u * t) + 2 * k * (1 - k) * b + k * k * (b + w * t))
    return np.array([*out, P[-1]])


# --------------------------------------------------------------------------------------------- shells and cushions
class Curve:
    """The line down the middle of a seat, seen from its side ((x, z), …), from its front lip over the pan up the back; the sitter is on its left."""
    def __init__(self, pts, step=.012):
        self.P = M.through(pts, step)
        d = np.gradient(self.P, axis=0)
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        self.N = np.stack([d[:, 1], -d[:, 0]], 1)
        self.s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(self.P, axis=0), axis=1))]
        self.long = self.s[-1]

    def at(self, s):
        f = lambda A: np.stack([np.interp(s, self.s, A[:, k]) for k in (0, 1)], -1)          # noqa: E731
        n = f(self.N)
        return f(self.P), n / np.linalg.norm(n, axis=-1, keepdims=True)


def spread(a, b, n, edge):
    """Places from a to b, close together within ``edge`` of both ends."""
    if b - a < 2.2 * edge:
        return a + (b - a) * (1 - np.cos(np.linspace(0, math.pi, n))) / 2
    m = max(3, n // 4)
    c = edge * (1 - np.cos(np.linspace(0, math.pi / 2, m)))
    return np.r_[a + c, np.linspace(a + edge, b - edge, n - 2 * m + 2)[1:-1], b - c[::-1]]


def sheet(name, mat, C, half, s0=0.0, s1=None, thick=.005, dish=None, r=.035, lift=0.0, puff=0.0, soft_=.018, ns=22, nv=13, tuck=0.0):
    """A closed pressed sheet along a curve: ``half`` its half width, ``r`` its corners, ``dish(t, w)`` = how far it is bent to the sitter at ``w`` = −1 … 1 across; with ``puff`` a cushion that
    is so high in the middle and falls to its edge over ``soft_``. ``lift`` = off the curve; ``tuck`` = a button line pressed in across its middle."""
    s1 = C.long if s1 is None else s1
    S, W = spread(s0, s1, ns, max(r, soft_)), None
    d = np.minimum(S - s0, s1 - S)
    H = half - r + np.sqrt(np.maximum(r * r - np.maximum(r - d, 0) ** 2, 0))
    W = spread(-1.0, 1.0, nv, min(.45, max(r, soft_) / half))
    P, N = C.at(S)
    Y = H[:, None] * W[None]
    bend = np.zeros_like(Y) if dish is None else np.array([[dish((q - 0) / C.long, y / half) for y in row] for q, row in zip(S, Y)])
    top = np.full(Y.shape, lift + thick) + bend
    if puff:
        e = np.minimum(d[:, None] + 0 * Y, H[:, None] - np.abs(Y))
        k = np.clip(e / soft_, 0, 1)
        top += puff * np.sqrt(1 - (1 - k) ** 2) * (1 + .10 * (1 - (Y / half) ** 2))
        if tuck:
            top -= tuck * np.exp(-((S[:, None] - (s0 + s1) / 2) / .010) ** 2) * k
    low = lift + bend
    at = lambda D: np.stack([P[:, None, 0] + N[:, None, 0] * D, Y, P[:, None, 1] + N[:, None, 1] * D], -1).reshape(-1, 3)          # noqa: E731
    n, m = Y.shape
    A = np.arange(n * m).reshape(n, m)
    quad = lambda a: np.concatenate([np.stack([a[:-1, :-1], a[1:, :-1], a[1:, 1:]], -1).reshape(-1, 3), np.stack([a[:-1, :-1], a[1:, 1:], a[:-1, 1:]], -1).reshape(-1, 3)])       # noqa: E731
    rim = np.r_[A[0, :-1], A[:-1, -1], A[-1, :0:-1], A[:0:-1, 0]]
    nxt = np.roll(rim, -1)
    T = np.concatenate([quad(A), quad(A)[:, ::-1] + n * m, np.stack([rim, nxt, nxt + n * m], 1), np.stack([rim, nxt + n * m, rim + n * m], 1)])
    V = np.concatenate([at(top), at(low)])
    g = np.einsum("ij,ij->i", V[T[:, 0]] - V.mean(0), np.cross(V[T[:, 1]] - V.mean(0), V[T[:, 2]] - V.mean(0))).sum()
    return part(name, mat, V, T if g > 0 else T[:, ::-1], 55)


def piping(name, mat, C, half, s0, s1, r=.035, lift=.012, thick=.0035, dish=None, n=5):
    """The welt round a cushion."""
    q = np.linspace(0, math.pi / 2, 4)
    c = np.stack([r * (1 - np.cos(q)), r * (1 - np.sin(q))], 1)                                    # (along, across) from the corner
    side = [(s0 + b, half - a) for a, b in c[::-1]][::-1]
    pts = [(s, y) for s, y in side] + [(s, half) for s in np.linspace(s0 + r, s1 - r, 9)[1:-1]] + [(s1 - (s - s0), y) for s, y in side[::-1]]
    row = np.linspace(-(half - r), half - r, 9)[1:-1]
    ring = np.array(pts + [(s1, y) for y in row[::-1]] + [(s, -y) for s, y in pts[::-1]] + [(s0, y) for y in row])
    P, N = C.at(ring[:, 0])
    b = np.zeros(len(ring)) if dish is None else np.array([dish(s / C.long, y / half) for s, y in ring])
    V = np.column_stack([P[:, 0] + N[:, 0] * (lift + b), ring[:, 1], P[:, 1] + N[:, 1] * (lift + b)])
    keep = np.r_[True, np.linalg.norm(np.diff(V, axis=0), axis=1) > 1e-4]
    return tube(name, mat, V[keep], thick, n, closed=True)


# --------------------------------------------------------------------------------------------- tubes and their fittings
def boot(name, mat, x, y, z, up, r=.017, high=.030, wide=.0425):
    """The flange a post stands in: a turned cup, screws under a cover ring."""
    p = [(0, 0), (wide, 0), (wide, .004), (wide - .003, .0075), (r + .010, high * .55), (r + .0035, high * .85), (r + .0025, high), (r - .001, high), (0, high)]
    q = revolve(name, mat, p, 28, "z", 24)
    return q.moved(None if up > 0 else np.diag([1.0, -1.0, -1.0]), (x, y, z))


def post(mat, pts, r=.017, n=16, spline=0, ends=(True, True), name="ROOM POST"):
    """A tube through points with a flange at its foot and head."""
    P = np.asarray(pts, float)
    out = [tube(name, mat, P, r, n, spline=spline)]
    for on, p, q in ((ends[0], P[0], P[1]), (ends[1], P[-1], P[-2])):
        if on:
            out.append(boot(name + " BOOT", mat, *p, 1 if q[2] > p[2] else -1, r))
    return out


def sleeve(mat, at, along, r=.017, long=.054, name="ROOM POST TEE"):
    """A cast sleeve round a rail with its set screw."""
    u = np.asarray(along, float) / np.linalg.norm(along)
    a = np.asarray(at, float)
    k = r + .0055
    out = [tube(name, mat, [a - u * long / 2, a - u * (long / 2 - .003), a + u * (long / 2 - .003), a + u * long / 2], [k - .003, k, k, k - .003], 18)]
    side = np.cross(u, [0, 0, 1.0]) if abs(u[2]) < .8 else np.array([1.0, 0, 0])
    side = side / np.linalg.norm(side)
    out += M.bolt(a + side * (k - .001), side, .005, "room_dark", False)
    return out


def loop(name, mat, pts, r, n=8):
    return tube(name, mat, pts, r, n, closed=True)


def screw(at, out, r=.0045, mat="room_steel"):
    """A flat screw head with its slot in the dark."""
    p = revolve("ROOM SCREW", mat, [(0, .0004), (r * .42, .0004), (r * .5, .0014), (r * .92, .0010), (r, 0)], 12, "z", 40)
    return p.moved(M._turn(out), at)


TURN = {"y": np.eye(3), "z": np.array([[1., 0, 0], [0, 0, -1], [0, 1, 0]]), "x": np.array([[0., 1, 0], [-1, 0, 0], [0, 0, 1]])}


def turned(name, mat, prof, axis="z", n=32, at=(0, 0, 0)):
    """A turned part, its profile [(radius, along the axis)]."""
    p = M.turned(name, mat, prof, n)
    p = p if axis == "y" else p.moved(TURN[axis])
    return p.moved(t=at) if any(at) else p


def laid(parts, R, t):
    return [p.moved(R, t) for p in parts]


__all__ = ["Curve", "Inner", "Part", "Room", "STYLE", "Wall", "bar", "boot", "faced", "laid", "loop", "piping", "post", "run", "screw", "sheet", "sleeve", "soft", "spread", "turned"]
