"""What the boats of task 0892f are drawn with (no modules of its own; no Blender): a hull by its long lines on any length and beam, the well of an open boat, a
bulwark, a cap or a rubbing strip round her, wires and masts, sails, nets, people. ``boat_kit.py`` has the pieces; ``tasks/0892/BOAT-WAY.md`` the way.

Sizes are written as on a drawing: ``f`` = metres from her stern, y to port, z over the water, for one boat of ``Draft.size``. ``Lay`` lays them out for another
length and beam: between ``grow[0]`` and ``grow[1]`` she gets longer, her ends keep their shape; the breadth follows her beam.
"""
import functools
import math
from dataclasses import dataclass, replace
from typing import Callable, Optional

import manifold3d as m3
import numpy as np

from .. import boat_kit as K, fit as F, hull as H, shared as S
from ..boat_kit import by, close, light
from ..cabin import Ring, ccw
from ..model import Model
from ..ship_form import Area, Form, Water
from ..ship_forms import weigh
from ..ship_frame import Field, House, Hull, Number, Option, form, shifted
from ...vehicles import kit
from ...vehicles.kit import Part, bar, part, tube
from .boat_crew_foredeck import Upright

E = np.array
TAU = 2 * math.pi


@dataclass(frozen=True)
class Draft:
    """One boat's drawing. ``lines`` = her long lines round one half of a section, from the deck's middle over the side to the keel, [(f, y, z), …] each; ``area`` = the
    piece of deck where things may stand; ``heavy`` = tonnes of the bare boat; ``carve(b, M)`` = what is cut from the plain body; ``props`` = (f, y, z, r) of her propeller."""
    size: tuple                          # length, beam, depth, draught
    lines: tuple
    grow: tuple
    area: tuple
    heavy: float
    carve: Optional[Callable] = None
    props: tuple = ()
    stand: Optional[float] = None        # the height people and things stand at in ``area`` (None: her deck)
    rows: tuple = (56, 30, 10)           # how many stations at the three levels
    power: float = 1.0
    ballast: float = .42

    @property
    def deck(self):
        return self.size[2] - self.size[3]


class Lay:
    """A drawing on another length and beam. ``own`` = the module's choices (``get``)."""
    def __init__(self, d: Draft, L=None, B=None, own=None):
        self.d, self.L, self.B = d, float(L or d.size[0]), float(B or d.size[1])
        self.more, self.k = self.L - d.size[0], self.B / d.size[1]
        self.get = (own or {}).get
        self.lines = [[(self.X(f), y * self.k, z) for f, y, z in q] for q in d.lines]
        self.deckz = d.deck

    def X(self, f):
        a, c = self.d.grow
        f = np.asarray(f, float)
        g = np.where(f <= a, f, np.where(f >= c, f + self.more, a + (f - a) * (c - a + self.more) / (c - a))) - self.L / 2
        return g if g.ndim else float(g)

    def f(self, x):
        """The drawing's f of a place."""
        a, c = self.d.grow
        q = x + self.L / 2
        return q if q <= a else q - self.more if q >= c + self.more else a + (q - a) * (c - a) / (c - a + self.more)

    def Y(self, y):
        return y * self.k

    def P(self, pts):
        """Points of the drawing."""
        return [(self.X(f), y * self.k, z) for f, y, z in pts]

    def n(self, k, a, c, least=1):
        """How many of ``k`` things between a and c on the drawing there are now."""
        return max(least, int(round(k * (self.X(c) - self.X(a)) / (c - a))))

    def on(self, k, f):
        """(y, z) of the long line ``k`` at a place."""
        P = E(self.d.lines[k], float)
        return float(H.curve(P[:, 0], P[:, 1], [f])[0]) * self.k, float(H.curve(P[:, 0], P[:, 2], [f])[0])

    def side(self, f, z):
        """Half her breadth at a place and height."""
        q = E([self.on(k, f) for k in range(len(self.lines) - 2, 0, -1)])
        return float(np.interp(z, np.maximum.accumulate(q[:, 1]), q[:, 0]))

    def deck(self, f, y=0.0):
        a, c = self.on(0, f)[1], self.on(1, f)
        return a + (c[1] - a) * min(1, abs(y) / max(c[0], 1e-6))

    def rim(self, f0, f1, n, k=1, d=0.0, dz=0.0):
        """Points along the long line ``k`` to port, ``d`` metres in, ``dz`` up."""
        f = np.linspace(f0, f1, n)
        P = E([(self.X(q), *self.on(k, q)) for q in f])
        t = np.gradient(P[:, :2], axis=0)
        t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
        P[:, 0] += t[:, 1] * d
        P[:, 1] -= t[:, 0] * d
        P[:, 1] = np.maximum(P[:, 1], 0)
        P[:, 2] += dz
        return P

    def round(self, f0, n, k=1, d=0.0, dz=0.0, tip=None):
        """The same from the stern to port round the bow to starboard's stern."""
        end = self.d.lines[k][-1][0]
        P = self.rim(f0, end, n, k, 0, dz)
        if d:
            t = np.gradient(P[:, :2], axis=0)
            t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
            P[:, 0] += t[:, 1] * d
            P[:, 1] -= t[:, 0] * d
            P = P[(P[:, 1] > 1e-4)]
            P = np.concatenate([P, [[P[-1, 0] + P[-1, 1] * .25, 0, P[-1, 2]]]]) if d > 0 else np.concatenate([P[:-1], [[P[-1, 0], 0, P[-1, 2]]]])
        return np.concatenate([P, P[-2::-1] * [1, -1, 1]]) if P[-1, 1] < 1e-6 else np.concatenate([P, P[::-1] * [1, -1, 1]])


def front(d, f):
    """Where a place of the drawing lies on a boat of another length: for ``Type.usual``."""
    return lambda L: Lay(d, L).X(f)


def shell(b, lines=None, n=None):
    return K.shell(lines or b.lines, n or by(*b.d.rows), b.d.power)


def body(b):
    """The closed hull as drawn: what floats."""
    M = shell(b)
    return b.d.carve(b, M) if b.d.carve else M


def well(b, t, floor, f0, f1, high=6.0, round_=True):
    """What an open boat leaves empty: her own lines moved in by ``t`` down to a floor (a number, or f(f) -> height), from f0 to f1. A solid to take away."""
    asked = floor if callable(floor) else lambda f: floor

    def fz(f):
        """The floor, higher where her sides close under it (towards the bow): it never comes through her skin."""
        z = np.linspace(asked(f), b.on(1, f)[1], 40)
        return float(next((q for q in z if b.side(f, q) > t + .035), z[-1] - .01))
    f = np.linspace(f0, f1, by(26, 16, 6))
    end = E([(p[0][0], p[0][2]) for p in b.d.lines[1:]])[::-1]                                       # her stern leans: the hollow keeps ``t`` off it at every height
    rows = []
    for q in f:
        P = [(max(b.on(k, q)[0] - t, .004), max(b.on(k, q)[1] + (t if k > 1 else 0), fz(q))) for k in range(1, len(b.d.lines) - 1)]
        P = [(P[0][0], high), *[p for p in P if p[1] > fz(q) + 1e-6], (float(np.interp(fz(q), [p[1] for p in P[::-1]], [p[0] for p in P[::-1]])), fz(q))]
        P += [(max(p[0] - .0, .004), fz(q)) for p in P[-1:]]
        rows.append(E([(max(b.X(q), b.X(np.interp(z, end[:, 1], end[:, 0])) + t), s * y, z) for y, z in P for s in (1, -1)]))
    return m3.Manifold.batch_boolean([m3.Manifold.hull_points(np.concatenate([p, q])) for p, q in zip(rows, rows[1:])], m3.OpType.Add)


def painted(M, cuts=(), hull="hull", deck="deck", z=0.0, angle=26, name="HULL", up=.80):
    """A body as painted parts: ``cuts`` = [(solid, walls, floor)] taken from it, each with looks of its own; what looks up higher than ``z`` is deck."""
    M = M.as_original()
    looks = {M.original_id(): (hull, deck)}
    for q, a, c in cuts:
        q = q.as_original()
        looks[q.original_id()] = (a, c)
        M = M - q
    me = M.to_mesh64()
    T, V = np.asarray(me.tri_verts, int), np.asarray(me.vert_properties)[:, :3]
    ri, ro = np.asarray(me.run_index), np.asarray(me.run_original_id)
    N = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-15)
    key = np.empty(len(T), object)
    zz = V[T].mean(1)[:, 2]
    for a, c, o in zip(ri[:-1], ri[1:], ro):
        s = slice(a // 3, c // 3)
        side, flat = looks.get(o, (hull, deck))
        key[s] = np.where((N[s, 2] > up) & ((zz[s] > z) | (o != next(iter(looks)))), flat, side)
    # All paints, including the outer skin, belong to the same closed plating.
    # ship_frame reduces every part prefixed with 'HULL ' together.
    return [Part(f"{name} {m}".upper() if name == "HULL" or m != hull else name,
                 m, *kit.auto_smooth(*kit.weld(V, T[key == m], 1e-5), angle)) for m in dict.fromkeys(key.tolist())]


def hull_parts(b, cuts=(), extra=(), **kw):
    """-> (parts, V, T, tree): her painted hull, the closed body that floats, and the tree that letters are laid on."""
    M = body(b)
    V, T = H.arrays(M)
    for q in extra:
        M = M + q
    return painted(M, cuts, z=kw.pop("z", b.deckz - .25), **kw), V, T, F.tree_of(V, T)


def tree(parts, *names):
    """The tree letters are laid on, from the parts of these names (her hull and bulwark)."""
    got = [p for p in parts if p.name.startswith(names or ("HULL", "BULWARK")) and not p.name.startswith(("BULWARK CAP", "HULL BAR"))]
    n, T = 0, []
    for p in got:
        T.append(np.asarray(p.T) + n)
        n += len(p.V)
    return F.tree_of(np.concatenate([p.V for p in got]), np.concatenate(T))


def loop_wall(A, C, t, out, ins, name="BULWARK", cut=(), closed=True, mid=None):
    """A wall between two lines of points, foot ``A`` and edge ``C``, both going to port round the bow and back along starboard: a plate ``t`` thick inwards, its two sides
    painted apart. ``cut`` = solids taken from it (freeing ports)."""
    A, C = E(A, float), E(C, float)
    n = len(A)
    d = np.gradient(A[:, :2], axis=0)
    if closed:
        d = np.roll(A[:, :2], -1, 0) - np.roll(A[:, :2], 1, 0)
    N = np.stack([d[:, 1], -d[:, 0], 0 * d[:, 0]], 1)
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)                     # stern -> port -> bow -> starboard: to the right is inwards
    V = np.concatenate([A, C, C + N * t, A + N * t])
    m = n if closed else n - 1
    i, T = np.arange(m), []
    j = (i + 1) % n
    for a in range(4):
        c = (a + 1) % 4
        T += [np.stack([a * n + i, a * n + j, c * n + j], 1), np.stack([a * n + i, c * n + j, c * n + i], 1)]
    if not closed:
        T += [E([(0, n, 2 * n), (0, 2 * n, 3 * n)]), E([(n - 1, 3 * n - 1, 2 * n - 1), (n - 1, 4 * n - 1, 3 * n - 1)])]
    M = H.solid(V, np.concatenate(T))
    for q in cut:
        M = M - q
    P, Nn = A[:, :2], N[:, :2]

    def sort(c, m_):
        k = np.argmin(((c[:, None, :2] - P[None]) ** 2).sum(2), 1)
        return np.where((m_[:, :2] * Nn[k]).sum(1) > .15, ins, out).astype(object)
    return H.faces(M, name, sort, 28), N


def bulwark(b, parts, f0, top, lean=0.0, rake=0.0, out="hull", ins="hull", t=.012, stern=True, corner=.35, ports=(), stays=.62, cap=("black", .030), n=(60, 34, 12), skip=None, edge=None, f1=None):
    """Her side carried on over the deck: from her stern's middle (``stern``) or from ``f0`` round the bow. ``top`` = [(f, height)], ``lean`` = metres out per metre up,
    ``rake`` = metres ahead per metre up at the bow, ``ports`` = [(f, long, height)] at the deck; ``edge`` = another line [(f, y, z)] it stands on; ``f1`` = where it ends before the bow. -> (foot, edge) as points."""
    tf, tz = E(top, float).T
    if edge is None:
        on, L1 = lambda q: b.on(1, q), b.d.lines[1][-1][0]
    else:
        ef = E(edge, float)
        on, L1 = lambda q: (float(H.curve(ef[:, 0], ef[:, 1], [q])[0]) * b.k, float(H.curve(ef[:, 0], ef[:, 2], [q])[0])), ef[-1, 0]
    whole = f1 is None
    L1 = L1 if whole else f1
    m = by(*n)
    u = 1 - (1 - np.linspace(0, 1, m)) ** 1.35
    f = f0 + (L1 - f0) * u
    A = E([(b.X(q), on(q)[0], on(q)[1] - .01) for q in f])
    if stern:
        y = A[0, 1]
        r = min(corner, y * .8)
        a = np.linspace(0, math.pi / 2, by(9, 6, 3))
        A = A[A[:, 0] > b.X(f0) + r]
        c = E([(b.X(f0) + r - r * math.cos(q), y - r + r * math.sin(q)) for q in a])
        c[:, 1] *= np.interp(c[:, 0], [b.X(f0), A[0, 0]], [1, A[0, 1] / y])
        st = np.linspace(0, y - r, by(7, 5, 3), endpoint=False)
        A = np.concatenate([[(b.X(f0), q, 0) for q in st], [(p, q, 0) for p, q in c], A])
        A[:, 2] = [on(b.f(x))[1] - .01 for x in A[:, 0]]
    d = np.gradient(A[:, :2], axis=0)
    o = np.stack([-d[:, 1], d[:, 0]], 1)
    o /= np.maximum(np.linalg.norm(o, axis=1, keepdims=True), 1e-9)
    ff = E([b.f(x) for x in A[:, 0]])
    C = A.copy()
    h = np.interp(ff, tf, tz) - A[:, 2]
    C[:, 2] += h
    w = 0 * ff if not whole else np.clip((ff - (f0 + (L1 - f0) * .55)) / ((L1 - f0) * .45), 0, 1) ** 1.5
    C[:, :2] += o * (h * lean * (1 - w * .3))[:, None] * (np.abs(ff - f0) > .01)[:, None]
    C[:, 0] += h * rake * w
    C[A[:, 1] < 1e-4, 1] = 0
    if not whole:
        ring = lambda Q: np.concatenate([Q[::-1] * [1, -1, 1], Q[1 if stern else 0:]])                 # noqa: E731
    elif stern:
        ring = lambda Q: np.concatenate([Q, Q[-2:0:-1] * [1, -1, 1]])                              # noqa: E731
    else:
        ring = lambda Q: np.concatenate([Q, Q[-2::-1] * [1, -1, 1]])                               # noqa: E731
    cut = []
    if not light():
        for q, l_, hh in ports:
            z = on(q)[1]
            cut.append(H.side_prism(kit.rounded([(b.X(q) - l_ / 2, z + .03), (b.X(q) + l_ / 2, z + .03), (b.X(q) + l_ / 2, z + .03 + hh), (b.X(q) - l_ / 2, z + .03 + hh)], min(hh * .45, .1), by(5, 3, 1)), -30, 30))
    RA, RC = ring(A), ring(C)
    got, N = loop_wall(RA, RC, t, out, ins, cut=cut, closed=stern and whole)
    parts += got
    if cap:
        parts.append(tube("BULWARK CAP", cap[0], RC + N * t / 2 + [0, 0, cap[1] * .4], cap[1], by(10, 7, 4), closed=stern and whole))
    if stays and not light():
        S_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(A, axis=0), axis=1))]
        for q in np.arange(S_[-1] * .02 + stays * .6, S_[-1] - .4, stays):
            p = E([np.interp(q, S_, A[:, k]) for k in range(3)])
            e = E([np.interp(q, S_, C[:, k]) for k in range(3)])
            k = int(np.argmin(np.abs(S_ - q)))
            inw = -o[k]
            if skip and skip(b.f(p[0]), p[1]):
                continue
            hi = e[2] - p[2] - .03
            for s in (1, -1):
                parts += K.stay((p[0] + inw[0] * t, s * (p[1] + inw[1] * t), p[2]), hi, .16, (inw[0], s * inw[1], 0), -float((e - p)[:2] @ inw) * -1 * (hi / max(e[2] - p[2], .01)) * -1, .010, ins, .045)
    return A, C


def carry(name, mat, path, section, out=None, node="body", closed=False, angle=35):
    """A moulding carried round her: ``section`` = [(out, up)]."""
    P = E(path, float)
    if out is None:
        t = np.gradient(P, axis=0)
        out = np.stack([-t[:, 1], t[:, 0], 0 * t[:, 0]], 1)
        out /= np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-9)
    return F.outward(bar(name, mat, P, section, out, node, closed, angle=angle))


def raised(b, f0, edge, camber=.05, n=(26, 16, 6)):
    """A raised end: from ``f0`` to her bow her side goes on up to the line ``edge`` [(f, y, z)]. A solid."""
    P = E(edge, float)
    f = np.linspace(f0, b.d.lines[1][-1][0], 14)
    low = [(b.X(q), *b.on(1, q)) for q in f]
    top = [(b.X(q), y * b.k, z) for q, y, z in P]
    y1 = max(p[1] for p in P)
    return K.shell([[(x, 0, z + camber * p[1] / y1) for (x, _y, z), p in zip(top, P)], top, [(x, max(y - .002, 0), z - .03) for x, y, z in low], [(x, 0, z - .35) for x, y, z in low]], by(*n))


def rounded_stern(b, M, r, k=1, n=9, f=0.0):
    """Her after corners rounded, seen from above."""
    y, x = b.on(k, f)[0], b.X(f)
    (y1, z1), (y3, z3) = (b.on(q, min(f + r / 2, .4)) for q in (k, k + 2))                             # she leans in towards the water: the round leans with her
    lean = (y1 - y3) / max(.05, z1 - z3)
    a = np.linspace(0, math.pi / 2, by(n + 5, 7, 3))
    lo, hi = -8.0, 8.0
    P = [(x + r - r * math.cos(q), y - r + r * math.sin(q)) for q in a] + [(x + r + .01, y + 3), (x + b.L + 5, y + 3)]
    P = E(P + [(u, -w) for u, w in P[::-1]])
    parts = [np.column_stack([P[:, 0], P[:, 1] + np.sign(P[:, 1]) * lean * (z - z1), np.full(len(P), z)]) for z in (lo, hi)]
    m = len(P)
    i = np.arange(m)
    j = (i + 1) % m
    cap = np.asarray(m3.triangulate([P if np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]) > 0 else P[::-1]]), int)
    if np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]) > 0:
        T = np.concatenate([np.stack([i, j, m + j], 1), np.stack([i, m + j, m + i], 1), cap[:, ::-1], cap + m])
    else:
        cap = m - 1 - cap
        T = np.concatenate([np.stack([j, i, m + j], 1), np.stack([m + j, i, m + i], 1), cap[:, ::-1], cap + m])
    tool = m3.Manifold(m3.Mesh64(np.concatenate(parts).astype(float), T.astype(np.uint64)))
    if tool.status() != m3.Error.NoError or tool.volume() < 0:
        raise ValueError("the round of her stern did not close")
    return M ^ tool


def scaled(lines, sx, sy, sz, dz=0.0, low=None):
    """Another boat's lines, longer, wider, higher; ``low`` = a factor of its own for what is under water."""
    return tuple(tuple((f * sx, y * sy, (z * (sz if z >= 0 or low is None else low)) + dz) for f, y, z in q) for q in lines)


def barge(L, B, z, T, bow=4.0, stern=3.0, nose=.42, tail=.86, rise=.55, sheer=.12, round_=.30):
    """The lines of a boat like a box: upright sides, a flat bottom that comes up at both ends. ``nose`` = how broad her bow still is halfway its round, ``tail`` = her stern's
    breadth as a share, ``rise`` = how far aft of the bow the bottom starts to come up (share of ``bow``)."""
    h, F0 = B / 2, L - bow
    side = [(0, tail), (stern * .45, tail + (1 - tail) * .72), (stern, 1), (F0, 1), (F0 + bow * .40, .5 + nose), (F0 + bow * .72, .18 + nose), (F0 + bow * .92, nose * .52), (L, 0)]
    S_ = lambda dy, zz, back=0.0, up=0.0: tuple((f - back * max(0, (f - F0) / bow) ** 2, max(0, h * k - dy) if k else 0, zz + up * max(0, (f - F0) / bow) ** 2) for f, k in side)      # noqa: E731
    r = round_ * T
    low = [(0, -.10 * T), (stern * .7, -.72 * T), (stern * 1.25, -T), (F0 + bow * (.45 - rise * .4), -T), (F0 + bow * .62, -.78 * T), (F0 + bow * .86, -.28 * T), (F0 + bow * .93, 0.0)]
    bot = lambda k: tuple((f, k * h * float(np.interp(f, [q[0] for q in side], [q[1] for q in side])) * (.94 if f < F0 else .8 - .55 * max(0, (f - F0) / bow - .3)), zz) for f, zz in low[:-1]) + ((low[-1][0], 0, low[-1][1]),)        # noqa: E731
    mid = tuple((f, 0, zz) for f, zz in low)
    bilge = tuple((f, y * 1.0 + .0, zz + r * (1 if stern < f < F0 else .8)) for f, y, zz in bot(1.05))
    return (tuple((f, 0, zz + .02) for f, _y, zz in S_(0, z, 0, sheer)), S_(0, z, 0, sheer), S_(.02, z * .45, bow * .035, sheer * .8), S_(.05, -.05 * T, bow * .07, .02), bilge, bot(.92), bot(.45), mid)


def plain(M, name, mat, angle=30, node="body"):
    """A solid of one look as a part."""
    p = H.faces(M, name, lambda c, n: np.full(len(c), mat, object), angle)
    return replace(p[0], name=name, node=node) if isinstance(p, list) else p


def post(name, mat, a, c, w0, d0, w1=None, d1=None, node="body", r=.0):
    """A square post or beam between two places: ``w`` along her, ``d`` across (at ``a``, at ``c``)."""
    w1, d1 = w0 if w1 is None else w1, d0 if d1 is None else d1
    P = [E(q, float) + [i * w / 2, j * e / 2, 0] for q, w, e in ((a, w0, d0), (c, w1, d1)) for i in (-1, 1) for j in (-1, 1)]
    return plain(m3.Manifold.hull_points(E(P)), name, mat, 20, node)


def foil(chord, thick, n=10):
    """A wing's outline [(x, y)], its nose at x = 0, going aft."""
    x = (1 - np.cos(np.linspace(0, math.pi, n))) / 2
    y = 5 * thick * chord * (.2969 * np.sqrt(x) - .126 * x - .3516 * x ** 2 + .2843 * x ** 3 - .1036 * x ** 4)
    return ccw(np.concatenate([np.column_stack([-x * chord, y]), np.column_stack([-x[-2:0:-1] * chord, -y[-2:0:-1]])]))


def dive(P, w):
    """The two ends of a band along her side taper away into it, over the length of three widths."""
    P = np.array(P, float)
    at = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    s = np.unique(np.r_[at[0], at[(at > 3 * w) & (at < at[-1] - 3 * w)], 3 * w, at[-1] - 3 * w, at[-1]])
    Q = np.stack([np.interp(s, at, P[:, i]) for i in range(3)], 1)
    for i in (0, -1):
        Q[i, 1] -= math.copysign(min(w * 1.05, abs(Q[i, 1])), Q[i, 1])
    return Q


def rubbing(b, f0, f1, k=1, w=.06, h=.09, mat="fender", dz=-.06, n=None, name="RUBBING BAND"):
    """A band along her side on either hand, on the long line ``k``."""
    P = dive(b.rim(f0, f1, n or by(44, 24, 9), k, -.002, dz), w)
    S_ = [(-.02, -h / 2), *[(w * math.cos(a) ** .7 if abs(a) < 1.57 else 0, h / 2 * math.sin(a)) for a in np.linspace(-1.4, 1.4, by(7, 5, 3))], (-.02, h / 2)]
    return F.both([carry(name, mat, P, S_)])


def wires(points, r=.0045, mat="steel", node="body", name="WIRE"):
    return [tube(name, mat, points, r * by(1, 1.2, 2.0), by(5, 4, 3), node)]


def stanchions(path, h=.62, step=1.9, rows=(.5, 1.0), mat="chrome", r=.0125, wire=.0035):
    """Thin posts with wires through them: a yacht's side."""
    P = E(path, float)
    Q, _ = F.along(P, step * (2 if light() else 1))
    out = [tube("STANCHION", mat, [q, q + E([0, 0, h])], r * by(1, 1, 1.5), by(8, 6, 4)) for q in Q]
    if close():
        out += [K.cyl("STANCHION FOOT", mat, q, q + E([0, 0, .05]), r * 1.6, 8) for q in Q]
    return out + [tube("LIFELINE", "steel", P + E([0, 0, h * k - .01]), wire * by(1, 1.3, 2.2), by(5, 4, 3)) for k in rows]


# --------------------------------------------------------------------------------------------- cloth
def sail(name, tack, clew, head, belly=.10, roach=0.0, top=None, hollow=0.0, n=(16, 26), node="body", mat="sail", side=1, twist=.10):
    """A sail that is full of wind: from its tack and clew up to its head (``top`` = the head's after corner, a mainsail's board). ``belly`` = its depth as a share of its breadth, to
    ``side`` (+1 port); ``roach`` = how far its after edge stands out (minus: hollow); ``twist`` = how much more the head falls away. Two skins 3 mm apart."""
    tack, clew, head = E(tack, float), E(clew, float), E(head, float)
    top = head if top is None else E(top, float)
    nu, nv = (by(n[0], n[0] // 2, 4), by(n[1], n[1] // 2, 6))
    u, v = np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1)
    rows = []
    foot = clew - tack
    for q in v:
        a = tack + (head - tack) * q
        c = clew + (top - clew) * q
        along = (foot - (head - tack) * (foot @ (head - tack)) / ((head - tack) @ (head - tack)))
        along /= np.linalg.norm(along)
        c = c + along * (roach * math.sin(math.pi * q ** .85)) - along * 0
        a = a + along * hollow * math.sin(math.pi * q)
        w = c - a
        wide = np.linalg.norm(w)
        out = np.cross(E([0, 0, 1.0]), w / max(wide, 1e-6)) if wide > 1e-6 else E([0, 1.0, 0])
        out = out / max(np.linalg.norm(out), 1e-9)
        out = out * (side * np.sign(out[1]) if abs(out[1]) > 1e-6 else side)
        prof = 6.75 * u * (1 - u) ** 2 * (1 - .15 * u)                                            # deepest a third back
        deep = belly * wide * (.35 + .65 * math.sin(math.pi * min(1, q * .8 + .18)))
        rows.append(a + w * u[:, None] + out * (deep * prof)[:, None] + out * (twist * wide * q * u)[:, None])
    A = E(rows)
    r, m = A.shape[:2]
    V = A.reshape(-1, 3)
    i, j = np.meshgrid(np.arange(r - 1), np.arange(m - 1), indexing="ij")
    i, j = i.ravel(), j.ravel()
    a, c, d, e = i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j
    T = np.concatenate([np.stack([a, c, d], 1), np.stack([a, d, e], 1)])
    p = part(name, mat, V, T, 60, node)
    q = Part(name, mat, p.V - p.N * .003, p.T[:, ::-1], -p.N, node)
    return [p, q], A


def on_sail(A, u, v):
    """A place on a sail made by ``sail``."""
    r, m = A.shape[:2]
    i, j = v * (r - 1), u * (m - 1)
    a, c = int(min(i, r - 2)), int(min(j, m - 2))
    s, t = i - a, j - c
    return (A[a, c] * (1 - t) + A[a, c + 1] * t) * (1 - s) + (A[a + 1, c] * (1 - t) + A[a + 1, c + 1] * t) * s


def bundle(name, mat, path, r, node="body", seed=0, folds=7, deep=.22, n=None):
    """Cloth or netting gathered along a line: a thick rope full of folds. ``r`` = a number, or one per point."""
    P = E(path, float)
    P, _ = (F.along(P, by(.10, .22, .9)) if len(P) > 1 else (P, 0))
    P = E(P)
    s = np.linspace(0, 1, len(P))
    R = np.interp(s, np.linspace(0, 1, len(np.atleast_1d(r))), np.atleast_1d(E(r, float))) if np.ndim(r) else np.full(len(P), float(r))
    n = n or by(26, 14, 6)
    t = np.gradient(P, axis=0)
    t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
    e = E([0, 0, 1.0]) if abs(t[len(t) // 2, 2]) < .8 else E([1.0, 0, 0])
    a = np.linspace(0, TAU, n, endpoint=False)
    rows = []
    for k, (p, d) in enumerate(zip(P, t)):
        x = np.cross(d, e)
        x /= np.linalg.norm(x)
        y = np.cross(x, d)
        L = k * .22
        w = 1 + deep * (np.sin(folds * a + 1.3 * math.sin(L * .7 + seed) + seed) * .5 + np.sin(3 * a - L * 1.7 + 2 * seed) * .35 + np.sin((folds + 4) * a + 2.1 * L) * .25)
        rows.append(p + (np.cos(a) * w)[:, None] * x * R[k] + (np.sin(a) * w)[:, None] * y * R[k])
    A = E(rows)
    V = np.concatenate([A.reshape(-1, 3), [P[0], P[-1]]])
    i, j = np.meshgrid(np.arange(len(P) - 1), np.arange(n), indexing="ij")
    i, j = i.ravel(), j.ravel()
    k = (j + 1) % n
    c = len(P) * n
    T = np.concatenate([np.stack([i * n + j, i * n + k, (i + 1) * n + k], 1), np.stack([i * n + j, (i + 1) * n + k, (i + 1) * n + j], 1),
                        np.stack([np.full(n, c), (np.arange(n) + 1) % n, np.arange(n)], 1), np.stack([np.full(n, c + 1), c - n + np.arange(n), c - n + (np.arange(n) + 1) % n], 1)])
    return F.outward(part(name, mat, V, T, 50, node))


def netting(name, mat, path, r, node="body", seed=0, folds=7, deep=.22, twine="black", gap=.16):
    """A net gathered along a line (``bundle``), its meshes drawn on it from close by: twine that crosses in diamonds, and it hangs out between them."""
    M = bundle(name, mat, path, r, node, seed, folds, deep)
    if not close():
        return [M]
    n = 26
    A = M.V[:(len(M.V) - 2) // n * n]
    if len(M.V) < 2 * n + 2 or len(A) != len(M.V) - 2:
        return [M]
    A = A.reshape(-1, n, 3)
    A = A + (A - A.mean(1, keepdims=True)) * .02
    k, out = len(A), []
    for way in (1, -1):
        for j0 in range(0, n, 2):
            out.append(tube(name + " TWINE", twine, [A[i, (j0 + way * i) % n] for i in range(k)], .009, 3, node))
    return [M] + out


# --------------------------------------------------------------------------------------------- a wheelhouse from inside, masts
def bridge(b, parts, f0, f1, y0, y1, z, up, seats=((0.0),), wide=None, back=.95, helm=None, desk=.92, table=False):
    """Floor, ceiling, desk with screens, chairs, someone at the wheel, in a wheelhouse from ``f0`` (its after wall) to ``f1`` (its front at the floor); half breadth ``y0`` aft, ``y1`` at the front."""
    if light():
        return
    P = K.mirrored([(b.X(f1) - .10, y1 - .10), (b.X(f0) + .08, y0 - .08)])
    parts += [part("BRIDGE FLOOR", "lining", *H.arrays(H.prism(P, z - .03, z)), 30), part("BRIDGE CEILING", "ceiling", *H.arrays(H.prism(P, up - .03, up)), 30)]
    w = wide or 2 * y1 - .5
    parts += K.console(b.X(f1) - .14, 0, z, w, .62, max(2, int(w / .62)), desk)
    for y in seats:
        parts += K.chair((b.X(f1) - .14 - .62 - back, y, z), 0)
    if table:
        parts += [K.box("SETTEE", "seat", (1.5, .5, .42), (b.X(f0) + 1.1, -y0 + .5, z + .21), .05), K.box("SETTEE", "seat", (1.5, .12, .5), (b.X(f0) + 1.1, -y0 + .28, z + .62), .04), K.box("TABLE", "lining", (.9, .5, .04), (b.X(f0) + 1.1, -y0 + 1.05, z + .72), .01)]
    if helm is not None:
        parts += K.person((b.X(f1) - .14 - .62 - .30, helm, z), 0, "OPERATOR", "OFFICE", 1.80, 1, helmet=False)


def lattice(parts, a, c, w0, w1, mat, step=.85, r=.045, node="body", legs=3, up=(1, 0, 0), name="LATTICE"):
    """A lattice boom or mast from ``a`` to ``c``: ``legs`` tubes with bars between them; ``w0`` … ``w1`` = its width."""
    a, c = E(a, float), E(c, float)
    d = (c - a) / np.linalg.norm(c - a)
    x = E(up, float) - d * (E(up, float) @ d)
    x /= np.linalg.norm(x)
    y = np.cross(d, x)
    ang = [math.pi / 2 + k * TAU / legs + (math.pi / 4 if legs == 4 else 0) for k in range(legs)]
    at = lambda k, t: a + (c - a) * t + (x * math.cos(ang[k % legs]) + y * math.sin(ang[k % legs])) * (w0 + (w1 - w0) * t) * .58            # noqa: E731
    if light():
        parts.append(tube(name, mat, [a, c], max(w0, w1) * .42, 4, node))
        return
    n = max(2, int(round(np.linalg.norm(c - a) / (step * by(1, 1.7, 3)))))
    parts += [tube(name, mat, [at(k, 0), at(k, 1)], r, by(9, 6, 4), node) for k in range(legs)]
    for q in range(n):
        for k in range(legs):
            parts.append(tube(name, mat, [at(k + q % 2, q / n), at(k + 1 - q % 2, (q + 1) / n)], r * .5, by(6, 4, 3), node))


def block(at, r=.13, mat="gear", node="body", turn=(0, 1, 0)):
    """A pulley block: cheeks, sheave, eye."""
    at, y = E(at, float), E(turn, float)
    if light():
        return []
    return [K.cyl("BLOCK", mat, at - y * r * .42, at - y * r * .30, r, by(14, 9, 5), node), K.cyl("BLOCK", mat, at + y * r * .30, at + y * r * .42, r, by(14, 9, 5), node), K.cyl("BLOCK", "steel", at - y * r * .28, at + y * r * .28, r * .82, by(14, 9, 5), node),
            tube("BLOCK", "steel", [at + [0, 0, r * .8], at + [0, 0, r * 1.5]], r * .16, 6, node)]


# --------------------------------------------------------------------------------------------- people, marks
# How people sit and stand in small boats (``props_detail.POSES`` says what the angles are; the arms were worked out so that both hands lie on the paddle's shaft with its blade in the
# water, or on the bars)
ROWING = {"pelvis": (8, 0, 0), "spine": (10, 0, 0), "chest": (6, 0, 0), "head": (-10, 0, 0), "l_thigh": (90, 7, 0), "r_thigh": (90, 7, 0), "l_shin": 28, "r_shin": 28, "l_foot": 8, "r_foot": 8,
          "l_arm": (56, 6, 0), "r_arm": (56, 6, 0), "l_forearm": 18, "r_forearm": 18, "l_fingers": .9, "r_fingers": .9}
PADDLING = {"pelvis": (-2, 0, 0), "spine": (5, 0, 8), "chest": (4, 0, 10), "head": (0, 0, -14), "l_thigh": (80, 9, 0), "r_thigh": (80, 9, 0), "l_shin": 16, "r_shin": 16,
            "l_foot": 0, "r_foot": 0, "l_arm": (39.2, -3.1, -3.0), "r_arm": (-5.1, 24.0, 16.6), "l_forearm": 82.8, "r_forearm": 90.7, "l_fingers": 0.9, "r_fingers": 0.9}
PADDLE_ONE = {**PADDLING, "l_thigh": (80, 2, 0), "r_thigh": (80, 2, 0), "spine": (8, 0, 8), "chest": (6, 0, 14), "l_arm": (66.1, -7.2, -59.8), "r_arm": (-14.2, 50.8, 14.2), "l_forearm": 83.4, "r_forearm": 79.7}
STAND_PADDLE = {"spine": (8, 0, 6), "chest": (9.7, 0, -10.6), "head": (0, 0, -8), "l_thigh": (14, 8, 0), "r_thigh": (14, 8, 0), "l_shin": 18, "r_shin": 18,
                "l_foot": 4, "r_foot": 4, "l_arm": (115.9, -25.0, -16.3), "r_arm": (49.8, 17.7, -5.0), "l_forearm": 41.2, "r_forearm": 5.6, "l_fingers": 0.9, "r_fingers": 0.9}
STEERING = {"spine": (4, 0, 0), "head": (-2, 0, 0), "l_thigh": (80, 9, 0), "r_thigh": (80, 9, 0), "l_shin": 74, "r_shin": 74,
            "l_arm": (22, 8, 0), "l_forearm": 40, "r_arm": (4, 38, 0), "r_forearm": 38, "l_fingers": 0.6, "r_fingers": 0.9}
ASTRIDE = {"pelvis": (6, 0, 0), "spine": (12, 0, 0), "chest": (6, 0, 0), "head": (-14, 0, 0), "l_thigh": (62, 24, 0), "r_thigh": (62, 24, 0), "l_shin": 78, "r_shin": 78,
           "l_foot": 8, "r_foot": 8, "l_arm": (46.7, 27.5, 0.1), "r_arm": (49.6, 5.0, 15.4), "l_forearm": 83.6, "r_forearm": 83.8, "l_fingers": 0.9, "r_fingers": 0.9}


class Pose(dict):
    """A pose that can be kept by its name (``boat_crew`` keeps what it has made)."""
    def __init__(self, name, d):
        super().__init__(d)
        self.name = name

    def __hash__(self):
        return hash(self.name)


SAILING = {**STEERING, "l_thigh": (100, 9, 0), "r_thigh": (98, 9, 0), "l_shin": 86, "r_shin": 88}
LOUNGE = {**STEERING, "pelvis": (-8, 0, 0), "spine": (-6, 0, 0), "head": (8, 0, 0), "l_thigh": (86, 6, 0), "r_thigh": (82, 9, 0), "l_shin": 6, "r_shin": 4, "l_arm": (14, 6, 0), "r_arm": (14, 6, 0), "l_forearm": 40, "r_forearm": 40}
EASE = {"l_thigh": (84, 9, 0), "r_thigh": (82, 11, 0), "l_shin": 82, "r_shin": 86, "l_arm": (24, 5, 0), "r_arm": (20, 6, 0), "l_forearm": 36, "r_forearm": 44, "l_twist": 0, "r_twist": 0, "l_fingers": .5, "r_fingers": .5, "spine": (-2, 0, 0), "head": (4, 0, 8)}
LOW_SEAT = {**STEERING, "l_thigh": (90, 6, 0), "r_thigh": (90, 6, 0), "l_shin": 46, "r_shin": 46, "l_arm": (28, 8, 0), "r_arm": (28, 8, 0), "l_forearm": 44, "r_forearm": 44}
LOUNGE, EASE, ROWING, PADDLING, SAILING, LOW_SEAT, PADDLE_ONE, STAND_PADDLE, STEERING, ASTRIDE = (Pose(n, d) for n, d in (("LOUNGE", LOUNGE), ("EASE", EASE), ("ROWING", ROWING), ("PADDLING", PADDLING), ("SAILING", SAILING), ("LOW_SEAT", LOW_SEAT), ("PADDLE_ONE", PADDLE_ONE), ("STAND_PADDLE", STAND_PADDLE), ("STEERING", STEERING), ("ASTRIDE", ASTRIDE)))


@functools.lru_cache(maxsize=64)
def _eased(pose, look):
    """Not everyone sits alike: two of three have their hands on their knees."""
    return EASE if isinstance(pose, str) and pose == "SITTING" and look % 3 else pose


def bones(pose, height, look=0):
    """Where the hands, the hips and the soles of someone in this pose are, looking along +x from (0, 0, 0): {"l_hand": (x, y, z), …}; the figure's feet are at z = 0."""
    from ... import props_detail as D
    from ..boat_kit import SITTING
    pose = _eased(pose, look)
    _s, sk, up = D._raw_person(SITTING if pose == "SITTING" else pose, "WORKSHOP", False, False, look, D.LIGHT)
    k = height / D.REST_HEIGHT if height else 1.0
    return {n: E([-q[1], q[0], q[2] + up]) * k for n, q in ((n, (sk[n][0] + sk[n][2]) / 2 if n.endswith("hand") else sk[n][0]) for n in ("l_hand", "r_hand", "pelvis", "l_foot", "r_foot", "l_thigh", "r_thigh", "l_shin", "r_shin"))}


# What people wear who are not at work: (above the waist, below it)
DRESS = (("wear_blue", "wear_tan"), ("wear_white", "canvas"), ("wear_red", "wear_black"), ("wear_tan", "wear_blue"), ("wear_green", "wear_tan"), ("wear_ochre", "canvas"), ("cloth", "wear_tan"), ("wear_black", "wear_blue"), ("wear_white", "wear_black"), ("wear_blue", "wear_black"))


HAIR = ("hair", "hair_brown", "hair_grey", "hair", "hair_fair")


def _halves(p, z):
    """A part cut by the level z: (above, below), the seam a clean line."""
    V, N, T = p.V, p.N, p.T
    up = V[:, 2][T] > z
    k = up.sum(1)
    A, B, nv, nn = [T[k == 3]], [T[k == 0]], [], []
    base = len(V)
    for one, side, other in ((1, A, B), (2, B, A)):                                                   # one corner alone on its side
        Q = T[k == one]
        lone = np.argmax(up[k == one] == (one == 1), 1)
        i = np.arange(len(Q))
        a, b, c = Q[i, lone], Q[i, (lone + 1) % 3], Q[i, (lone + 2) % 3]
        new = []
        for q in (b, c):
            t = ((z - V[a, 2]) / (V[q, 2] - V[a, 2]))[:, None]
            nv.append(V[a] + (V[q] - V[a]) * t)
            nn.append(N[a] + (N[q] - N[a]) * t)
            new.append(base + np.arange(len(a)))
            base += len(a)
        side.append(np.stack([a, new[0], new[1]], 1))
        other += [np.stack([new[0], b, c], 1), np.stack([new[0], c, new[1]], 1)]
    V, N = np.concatenate([V, *nv]), np.concatenate([N, *nn])
    N = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
    out = []
    for q in (A, B):
        q = np.concatenate(q)
        use, t = np.unique(q, return_inverse=True)
        out.append(Part(p.name, p.mat, V[use], t.reshape(-1, 3), N[use], p.node))
    return out


def folk(at, turn=0.0, pose="STANDING", height=1.75, look=0, jacket=False, dress=None, above=None):
    """Someone in their own clothes: a top and trousers of another colour (``DRESS``). ``above`` = what lies lower than this is left out (legs inside a closed deck)."""
    pose = _eased(pose, look)
    got = K.person((0, 0, 0), turn, pose, "OFFICE", height, look, helmet=False, jacket=jacket)
    top, legs = DRESS[(look if dress is None else dress) % len(DRESS)]
    joints = bones(pose, height, look)
    waist = joints["pelvis"][2] + .085 * height / 1.78
    a = math.radians(turn)
    R = E([[math.cos(a), math.sin(a), 0], [-math.sin(a), math.cos(a), 0], [0, 0, 1]])                 # rows: R.T turns
    knees = [(joints[s + "_thigh"] @ R, joints[s + "_shin"] @ R) for s in "lr"]
    out = []
    for p in got:
        if above is not None:
            p = _halves(p, above - at[2])[0]
        for q, mat in zip(_halves(p, waist), (top, legs)) if p.mat == "cloth" else ((p, HAIR[look % len(HAIR)] if p.mat == "hair" else p.mat),):
            if mat == top and len(q.T) and pose != "STANDING":                                       # raised knees are trousers too
                c, on = q.V[q.T].mean(1), np.zeros(len(q.T), bool)
                for a, b in knees:
                    t = np.clip((c - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1.15)
                    on |= (t > .30) & (np.linalg.norm(c - a - t[:, None] * (b - a), axis=1) < .115)
                for pick_, m in ((on, legs), (~on, top)):
                    if pick_.any():
                        out.append(replace(q, T=q.T[pick_]).moved(t=at))
                        out[-1] = replace(out[-1], mat=m)
                continue
            if len(q.T):
                out.append(replace(q.moved(t=at), mat=mat))
    return out


@functools.lru_cache(maxsize=32)
def _reach(name, height, look, rise):
    """The pose ``name`` with its arms raised so the hands are ``rise`` over the hips."""
    base = {"ROWING": ROWING}[name]
    best = None
    for a in range(30, 112, 3):
        q = Pose(f"{name}{a}", {**base, "l_arm": (a, 6, 0), "r_arm": (a, 6, 0)})
        h = bones(q, height, look)
        d = abs(h["l_hand"][2] - h["pelvis"][2] - rise)
        if best is None or d < best[0]:
            best = d, q
    return best[1]


def people(b, crew, parts, up=None, shift=(0, 0, 0)):
    """``crew`` = [(f, y, z or None = her deck, turn, pose, outfit, height, look, jacket)]; the outfit "OFFICE" = their own clothes."""
    for f, y, z, turn, pose, outfit, high, look, *jacket in crew:
        p = (b.X(f) + shift[0], b.Y(y) + shift[1], (b.deck(f, y) if z is None else z) + shift[2])
        if light():
            continue
        parts += folk(p, turn, pose, high, look, bool(jacket and jacket[0])) if outfit == "OFFICE" else K.person(p, turn, pose, outfit, high, look, helmet=False, jacket=jacket[0] if jacket else None)


def marks(b, v, parts, tree, bow=None, stern=None, h=.28, port=.12, draught=(), mat="mark"):
    """Her name on both bows (``bow`` = (f, z)), name and port on the stern (``stern`` = z of the name), draught figures at ``draught`` = f …"""
    if light():
        return
    for s in (1, -1):
        if bow:
            parts += K.letters(v.name, h, F.on_side(tree, b.X(bow[0]), bow[1], s), mat, "NAME")
        for f in draught:
            parts += F.draught_marks(tree, b.X(f), -b.d.size[3], b.on(1, f)[1] - .30, s)
    if stern is not None:
        parts += K.letters(v.name, h * .7, F.on_stern(tree, 0, stern), mat, "NAME")
        if port:
            parts += K.letters(v.port, port, F.on_stern(tree, 0, stern - port * 1.9), mat, "NAME")


def number(b, text, parts, tree, f, z, h=.3, mat="mark"):
    """A registration painted on both sides."""
    if not light():
        for s in (1, -1):
            parts += K.letters(text, h, F.on_side(tree, b.X(f), z, s), mat, "NAME")


# --------------------------------------------------------------------------------------------- modules
class Craft(Form):
    """A drawing's lines as the frame asks for them."""
    family = "one"

    def __init__(self, d: Draft, length, beam, depth, draught):
        self.d, self.length, self.beam, self.depth, self.draught = d, length, beam, depth, draught
        self.b, self.up = Lay(d, length, beam), Upright(depth, draught, d.deck, d.size[3], 0.0)
        self.stern, self.bow, self.y0 = min(q[0][0] for q in self.b.lines), max(q[-1][0] for q in self.b.lines), 0.0
        self.ballast = d.ballast
        self._w = {}

    def areas(self):
        a, c = self.b.X(self.d.area[0]), self.b.X(self.d.area[1])
        return (Area("main", a, c, self.up(self.d.deck if self.d.stand is None else self.d.stand), min(self.edge(x) for x in np.linspace(a, c, 7))),)

    def deck(self, x):
        return self.up(self.b.deck(self.b.f(x)) if self.d.stand is None else self.d.stand)

    def edge(self, x):
        return max(.1, self.b.on(1, self.b.f(x))[0] - .12)

    def side(self, x, z):
        q = E([self.b.on(k, self.b.f(x)) for k in range(len(self.b.lines) - 2, 0, -1)])
        return float(np.interp(z, np.maximum.accumulate(self.up(q[:, 1])), q[:, 0]))

    def under(self, x, y):
        q = E([self.b.on(k, self.b.f(x)) for k in range(len(self.b.lines) - 1, 1, -1)])
        return float(np.interp(abs(y), np.maximum.accumulate(q[:, 0]), self.up(q[:, 1])))

    def spots(self, what, n):
        if not self.d.props:
            return super().spots(what, n)
        f, y, z, r = self.d.props
        x, y = self.b.X(f), self.b.Y(y)
        return tuple((x, s * y, self.up(z), r, self.under(x, y)) for s in ((1, -1) if n == 2 else (0,)))

    def solid(self, fine):
        with kit.at_level("near" if fine[1] >= 60 else "light"):
            return self.up.solid(body(self.b))

    def skin(self, M, angle=28.0):
        return S.hull_parts(M, self.up(self.d.deck) - .2, 24)

    def water(self, draught=None) -> Water:
        T = round(self.draught if draught is None else draught, 4)
        if T not in self._w:
            with kit.at_level("near"):
                self._w[T] = weigh(self.up.solid(body(self.b)), T, T - self.draught)
        return self._w[T]

    def body(self):
        L, B, D, _T = self.d.size
        return self.d.heavy * self.length * self.beam * self.depth / (L * B * D)


def pick(i, label, options, group="Hull"):
    """A choice of a module: [(id, label, how often)]."""
    return Field(i, label, tuple(Option(*q) for q in options), True, group)


def _lift(up, parts, moves, lamps):
    return up.parts(parts), {n: replace(q, at=(*q.at[:2], up(q.at[2]))) if not q.on else q for n, q in moves.items()}, [replace(q, at=(*q.at[:2], up(q.at[2]))) for q in lamps]


def hull(i, label, d: Draft, draw, out=(0, 0, 0, 1.0, 0), rooms=(), far=(), steel=False, ships=None, **kw) -> Hull:
    """A hull module. ``draw(v, b, parts, moves, lamps)`` -> (V, T) of the closed body. ``out`` = how far she stands out: aft, ahead, to each side, the highest point over the water,
    below her keel (also f(v)); ``rooms`` = boxes (f0, f1, y0, y1, z0, z1) nothing else may be in; ``far`` = boxes (name, look, f0, f1, half y, z0, z1) for the far level."""
    def make(v):
        f = form(v)
        b = Lay(d, v.length, v.beam, v._got)
        parts, moves, lamps = [], {}, []
        V, T = draw(v, b, parts, moves, lamps)
        parts, moves, lamps = _lift(f.up, K.seen(parts), moves, lamps)
        return Model(K.dressed(parts) if steel else parts, (np.column_stack([V[:, :2], f.up(V[:, 2])]), T), lamps, moves)

    def extent(v):
        f, q = form(v), out(v) if callable(out) else out
        return f.stern - q[0], f.bow + q[1], f.beam / 2 + q[2], f.up(q[3]), f.draught + q[4]

    def boxes(v):
        b, f = Lay(d, v.length, v.beam), form(v)
        return tuple((b.X(a), b.X(c), b.Y(y0), b.Y(y1), f.up(z0), f.up(z1)) for a, c, y0, y1, z0, z1 in (rooms(v) if callable(rooms) else rooms))

    def distant(v):
        b, f = Lay(d, v.length, v.beam), form(v)
        return [K.box(n, m, (b.X(c) - b.X(a), 2 * y, z1 - z0), ((b.X(a) + b.X(c)) / 2, 0, f.up((z0 + z1) / 2)), 0) for n, m, a, c, y, z0, z1 in (far(v) if callable(far) else far)]
    lo, hi = ships
    if rooms:
        kw["rooms"] = boxes
    return Hull(i, label, make, version=2, form=lambda v: Craft(d, v.length, v.beam, v.depth, v.draught), family="one", ships=(lo, hi), weight=0,
                asks=("length", "beam", "depth", "draught", "name", "port", "busy"), size=lambda v: (v.length, v.beam, v.depth), extent=extent, distant=distant, **kw)


def house(i, label, d: Draft, draw, foot, wide, deck, rooms, tonnes, eye, far=(), ships=None, long=None, fields=(), steel=False, indoors=(), high=None, **kw) -> House:
    """A house module drawn on her drawing. ``draw(v, b, parts, moves, lamps)``; ``foot`` = (f0, f1), ``wide`` metres, on a deck ``deck`` high; ``rooms`` = boxes on the drawing.
    ``long`` = (least, most): it grows with her (the drawing's ``grow`` lies within its foot). ``eye`` = (f, z)."""
    base = foot[1] - foot[0]

    def lay(v):
        more = (v.long - base) if long else 0.0
        return Lay(d, d.size[0] + more, d.size[1], v._got)

    def zero(b):
        return (b.X(foot[0]) + b.X(foot[1])) / 2

    def make(v):
        b = lay(v)
        parts, moves, lamps = [], {}, []
        draw(v, b, parts, moves, lamps)
        parts = K.seen(parts)
        return shifted(Model(K.dressed(parts) if steel else parts, (), lamps, moves, []), (-zero(b), 0, -deck))

    def boxes(v):
        b = lay(v)
        c = zero(b)
        return tuple((b.X(a) - c, b.X(e) - c, y0, y1, z0 - deck, z1 - deck) for a, e, y0, y1, z0, z1 in rooms)

    def distant(v):
        b = lay(v)
        c = zero(b)
        return [K.box(n, m, (b.X(e) - b.X(a), 2 * y, z1 - z0), ((b.X(a) + b.X(e)) / 2 - c, 0, (z0 + z1) / 2 - deck), 0) for n, m, a, e, y, z0, z1 in far]
    top = max(q[5] for q in rooms) - deck
    mine = (Number("long", "Length", long[0], long[1], .05, "m", True, "House"),) if long else ()
    if long:
        kw["auto"] = {"long": lambda f: round(min(long[1], max(long[0], base + f["length"] - d.size[0])), 3)}
    m = House(i, label, make, fields=(*mine, *fields), ships=ships, weight=0, share=0, places=("middle",), size=lambda v: (v.long if long else base, wide, top), rooms=boxes, roof=lambda v: (0.0, 0.0, 0.0, top),
              eye=lambda v: (lay(v).X(eye[0]) - zero(lay(v)), eye[1] - deck), mass=lambda v: tonnes * ((v.long / base) if long else 1), high=lambda v: high or .4 * top, distant=distant, **kw)
    LAMPS[i] = lambda v: [(lay(v).X(f) - zero(lay(v)), y, z - deck, w) for f, y, z, w in (indoors(lay(v)) if callable(indoors) else indoors)]
    return m


LAMPS = {}                                       # house -> its lamps under the ceiling, for a picture at dusk


def indoors(v):
    """``INDOORS`` of a file of houses."""
    return LAMPS[v._module.id](v)


def ring(b, z, half, r=None):
    """A storey's outline from half of it: [(f, y)] to port from the front to aft."""
    return Ring(z, tuple(K.mirrored([(b.X(f), y) for f, y in half])), r)


def spot(w, x, z):
    """A place on a wall in the wall's own metres, from its x and height."""
    q = (z - w.o[2]) / w.v[2]
    return (x - w.o[0] - w.v[0] * q) / w.u[0], q


def glaze(c, k, i, P, **kw):
    """A pane in a side wall by its corners [(x, z)]."""
    return c.pane(k, i, 0, 0, 0, 0, shape=ccw([spot(c.wall(k, i), x, z) for x, z in P]), **kw)


def slab(name, mat, outline, z0, z1, soft=.0, node="body", grow=0.0, angle=26):
    """A flat body: an outline [(x, y)] with its upper edge rounded by ``soft``."""
    P = ccw(outline)
    if grow:
        P = E(K.ring_out(P, grow))
    n = by(4, 2, 1)
    if not soft:
        return part(name, mat, *H.arrays(H.prism(P, z0, z1)), angle, node)
    rows = [(P, z0)] + [(E(K.ring_out(P, -soft * (1 - math.cos(a)))), z1 - soft * (1 - math.sin(a))) for a in np.linspace(0, math.pi / 2, n + 1)]
    m = len(P)
    V = np.concatenate([np.column_stack([q, np.full(m, z)]) for q, z in rows])
    i, T = np.arange(m), []
    j = (i + 1) % m
    for k in range(len(rows) - 1):
        T += [np.stack([k * m + i, k * m + j, (k + 1) * m + j], 1), np.stack([k * m + i, (k + 1) * m + j, (k + 1) * m + i], 1)]
    tt = np.asarray(m3.triangulate([rows[-1][0]]), int)
    T += [tt + (len(rows) - 1) * m, np.asarray(m3.triangulate([P]), int)[:, ::-1]]
    return part(name, mat, V, np.concatenate(T), angle, node)


def arch(name, mat, hoops, t=.012, node="body", angle=50):
    """A cover over hoops: ``hoops`` = lines of points from one side over the top to the other, one behind the other; a skin ``t`` thick."""
    A = E(hoops, float)
    r, m = A.shape[:2]
    i, j = np.meshgrid(np.arange(r - 1), np.arange(m - 1), indexing="ij")
    i, j = i.ravel(), j.ravel()
    T = np.concatenate([np.stack([i * m + j, i * m + j + 1, (i + 1) * m + j + 1], 1), np.stack([i * m + j, (i + 1) * m + j + 1, (i + 1) * m + j], 1)])
    p = part(name, mat, A.reshape(-1, 3), T, angle, node)
    if (p.N[:, 2] * 1.0).sum() < 0:
        p = Part(name, mat, p.V, p.T[:, ::-1], -p.N, node)
    return [p, Part(name, mat, p.V - p.N * t, p.T[:, ::-1], -p.N, node)]


def hoop(x, half, z0, z1, n=None, rake=0.0, fat=2.6):
    """A bow of a sprayhood or a cover, seen from ahead: from (x, half, z0) over the top z1 to the other side."""
    a = np.linspace(0, math.pi, n or by(21, 13, 7))
    c, s_ = np.cos(a), np.sin(a)
    return np.column_stack([x + rake * np.abs(s_) ** (2 / fat), half * np.sign(c) * np.abs(c) ** (2 / fat), z0 + (z1 - z0) * np.abs(s_) ** (2 / fat)])


def cushion(x, y, z, mat="cushion", h=.09, r=.03):
    """A cushion between (x0, x1), (y0, y1) lying at z."""
    return K.box("CUSHION", mat, (x[1] - x[0], y[1] - y[0], h), ((x[0] + x[1]) / 2, (y[0] + y[1]) / 2, z + h / 2), r, seg=by(2, 1, 0))


def hatch_glass(at, l=.5, w=.5, turn=0.0, h=.05):
    """A yacht's deck hatch: a frame of aluminium, dark acrylic in it."""
    out = [K.box("DECK HATCH", "alu", (l, w, h), (0, 0, h / 2), .015), K.box("DECK HATCH", "frit", (l - .08, w - .08, .012), (0, 0, h + .003), .004)]
    return F.turned(out, z=turn, t=at) if not light() else []


def yacht_winch(at, r=.075, h=.16):
    at = E(at, float)
    if light():
        return []
    return [K.cyl("SHEET WINCH", "chrome", at, at + [0, 0, h * .3], r, by(18, 10, 5)), K.cyl("SHEET WINCH", "chrome", at + [0, 0, h * .3], at + [0, 0, h * .85], r * .72, by(18, 10, 5)), K.cyl("SHEET WINCH", "chrome", at + [0, 0, h * .85], at + [0, 0, h], r * .9, by(18, 10, 5), bevel=.006)]


def ball_fender(at, r=.12, long=.55, mat="fender", rope=.5):
    """A fender hung over the side: ``at`` = its middle; ``rope`` = how far up its line goes."""
    at = E(at, float)
    h = long / 2
    prof = [(.0001, -h), (r * .55, -h + r * .15), (r * .92, -h + r * .6), (r, -h + r * 1.1), (r, h - r * 1.1), (r * .92, h - r * .6), (r * .5, h - r * .1), (r * .28, h + r * .25), (.0001, h + r * .3)]
    return [kit.revolve("HUNG FENDER", mat, prof, by(16, 10, 5), "z", 50).moved(t=at)] + ([tube("FENDER LINE", "rope", [at + [0, 0, h], at + [0, 0, h + rope]], .007, by(5, 4, 3))] if not light() else [])


def flag(at, h=1.0, lean=-25, colours=("red", "white", "funnel")):
    """An ensign on its staff at the stern (three made-up bars)."""
    if light():
        return []
    at, a = E(at, float), math.radians(lean)
    up = E([math.sin(a), 0, math.cos(a)])
    out = [tube("FLAG STAFF", "varnish", [at, at + up * h], .012, 7)]
    n = by(12, 6, 2)
    for k, m in enumerate(colours):
        rows = [[at + up * (h - .04 - .11 * (k + q)) + E([-.02 - .50 * u, .045 * math.sin(u * 7 + 1) * u, -.16 * u * u]) for u in np.linspace(0, 1, n + 1)] for q in (0, 1)]
        out += arch("FLAG", m, rows, .003)
    return out


def rope_round(b, f0, r=.05, dz=-.03, mat="rope", k=1, n=(90, 46, 16), stern=True, name="ROPE FENDER"):
    """A thick rope all round her under the gunwale."""
    P = b.round(f0, by(*n) // 2, k, -r * .8, dz)
    return [tube(name, mat, P, r, by(12, 8, 5), closed=stern)]


def mast(name, mat, P, r, n=None, node="body"):
    return tube(name, mat, P, r, n or by(16, 10, 5), node)


def screen(name, mat, corners, t=.010, node="body"):
    """A plate or pane between four corners in space."""
    A = E(corners, float)
    n = np.cross(A[1] - A[0], A[3] - A[0])
    n = n / np.linalg.norm(n) * t / 2
    M = m3.Manifold.hull_points(np.concatenate([A + n, A - n]))
    return part(name, mat, *H.arrays(M), 20, node)
