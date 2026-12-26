"""The vehicle kit's core (task 0836b, way A of study 0826; no Blender).

A vehicle's skin is ONE smooth surface: a cage of ~200 points in code, subdivided (Catmull-Clark). Doors, windows, lamps
and bonnet are outlines pushed through that surface ("a cookie cutter"); every piece gets a rolled edge, and every point
takes its normal from the fine surface – so few triangles still shine like many. Metres; x forward, y left, z up; the
origin on the ground under the middle of the front axle (0598's vehicle frame).

``Skin`` = the surface and its cutting, ``Part`` = one piece with its normals, ``rbox`` / ``tube`` / ``bar`` / ``revolve``
/ ``plate`` = the simple shapes. What they are made for ("near" or "light") is ``LEVEL``; use ``with at_level(...)``.
"""
from __future__ import annotations

import contextlib
import math
from dataclasses import dataclass, field, replace

import manifold3d as m3
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

DRAWN = 1                 # raise it when the kit draws its shapes another way: what was kept on the disk is made again (``bake.CODE``)
LEVEL = ["near"]          # what the simple shapes are made for: "close", "near" or "light"


@contextlib.contextmanager
def at_level(level: str):
    was, LEVEL[0] = LEVEL[0], level
    try:
        yield
    finally:
        LEVEL[0] = was


SMALL = ("BADGE", "LETTERS", "HANDLE POCKET", "PARK SENSOR", "WHEEL BOLTS", "WHEEL NUTS", "STEP GRIP",
         "TANK STRAP", "LENS", " RING", "STEERING", "CALIPER", "BRAKE", "MIRROR INDICATOR", "HINGE",
         "CATWALK RIB", "SHOCK", "VISOR FOOT", "GRILLE LINE", "TOW COUP", "PLATE LAMP", "TANK CAP",
         "SIDE MARKER", "FOG LAMP REF", "INDICATOR REF", "BATTERY BOX RIB", "GRAB BAR", "HOLDER",
         "MARKER LAMP", "DAY LIGHT", "AIR SPRING", "SEAT", "HUB", "AIR TANK", "SPRING", "WIPER", "REAR AXLE",
         "DRIVE SHAFT", "FRONT AXLE", "SILENCER", "EXHAUST", "STOP LAMP", "ROOF LOCKERS", "BUNK BASE",
         "INTAKE SLAT", "INSTRUMENTS", "CONSOLE", "DIFFERENTIAL", "CROSS MEMBER")


def light_only(parts):
    """The light model leaves out what is under a hand's width; a lamp stays."""
    return [p for p in parts if p.lamp or not any(w in p.name for w in SMALL)]


# --------------------------------------------------------------------------------------------- the cage and its subdivision
def box_cage(ni, nj, nk, pos):
    """The six faces of an ni x nj x nk lattice as quads facing out; ``pos(i, j, k)`` -> (x, y, z)."""
    idx, V, F = {}, [], []

    def v(i, j, k):
        key = (i, j, k)
        if key not in idx:
            idx[key] = len(V)
            V.append(pos(i, j, k))
        return idx[key]
    for i in range(ni - 1):
        for k in range(nk - 1):
            F.append((v(i, 0, k), v(i + 1, 0, k), v(i + 1, 0, k + 1), v(i, 0, k + 1)))
            j = nj - 1
            F.append((v(i, j, k), v(i, j, k + 1), v(i + 1, j, k + 1), v(i + 1, j, k)))
        for j in range(nj - 1):
            F.append((v(i, j, 0), v(i, j + 1, 0), v(i + 1, j + 1, 0), v(i + 1, j, 0)))
            k = nk - 1
            F.append((v(i, j, k), v(i + 1, j, k), v(i + 1, j + 1, k), v(i, j + 1, k)))
    for j in range(nj - 1):
        for k in range(nk - 1):
            F.append((v(0, j, k), v(0, j, k + 1), v(0, j + 1, k + 1), v(0, j + 1, k)))
            i = ni - 1
            F.append((v(i, j, k), v(i, j + 1, k), v(i, j + 1, k + 1), v(i, j, k + 1)))
    return np.array(V, float), np.array(F, int), idx


def subdivide(V, F, crease=None):
    """One Catmull-Clark step on a closed quad mesh. ``crease`` = {(a, b): sharpness}."""
    n, m = len(V), len(F)
    E = np.stack([F, np.roll(F, -1, 1)], 2).reshape(-1, 2)
    key = np.sort(E, 1)
    U, inv = np.unique(key, axis=0, return_inverse=True)
    inv = inv.reshape(-1)
    ne = len(U)
    face = np.repeat(np.arange(m), 4)
    fp = V[F].mean(1)
    fsum = np.zeros((ne, 3))
    np.add.at(fsum, inv, fp[face])
    mid = V[U].mean(1)
    ep = (V[U].sum(1) + fsum) / 4
    s = np.zeros(ne)
    if crease:
        look = {tuple(e): i for i, e in enumerate(U.tolist())}
        for (a, b), w in crease.items():
            s[look[(min(a, b), max(a, b))]] = w
        t = np.clip(s, 0, 1)[:, None]
        ep = ep * (1 - t) + mid * t
    val = np.zeros(n)
    np.add.at(val, F.reshape(-1), 1)
    Q = np.zeros((n, 3))
    np.add.at(Q, F.reshape(-1), np.repeat(fp, 4, 0))
    Q /= val[:, None]
    R = np.zeros((n, 3))
    cnt = np.zeros(n)
    for c in (0, 1):
        np.add.at(R, U[:, c], mid)
        np.add.at(cnt, U[:, c], 1)
    R /= cnt[:, None]
    vp = (Q + 2 * R + (val[:, None] - 3) * V) / val[:, None]
    if crease:
        cs, k, sm = np.zeros((n, 3)), np.zeros(n), np.zeros(n)
        sh = s > 0
        for c in (0, 1):
            np.add.at(cs, U[sh, c], V[U[sh, 1 - c]])
            np.add.at(k, U[sh, c], 1)
            np.add.at(sm, U[sh, c], s[sh])
        two, more = k == 2, k > 2
        t = np.clip(np.where(k > 0, sm / np.maximum(k, 1), 0), 0, 1)[:, None]
        vp = np.where(two[:, None], vp * (1 - t) + (6 * V + cs) / 8 * t, vp)
        vp = np.where(more[:, None], vp * (1 - t) + V * t, vp)
    W = np.concatenate([vp, ep, fp])
    e = inv.reshape(m, 4)
    f = n + ne + np.arange(m)
    G = np.concatenate([np.stack([F[:, a], n + e[:, a], f, n + e[:, a - 1]], 1) for a in range(4)])
    new = {}
    if crease:
        for (a, b), w in crease.items():
            if w > 1:
                i = n + look[(min(a, b), max(a, b))]
                new[(a, i)] = new[(i, b)] = w - 1
    return W, G, new


def smooth(V, F, levels, crease=None):
    for _ in range(levels):
        V, F, crease = subdivide(V, F, crease)
    return V, F


def tris(F):
    return np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]])


def vertex_normals(V, T):
    fn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    N = np.zeros_like(V)
    for c in range(3):
        np.add.at(N, T[:, c], fn)
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)


# --------------------------------------------------------------------------------------------- a piece of the vehicle
@dataclass
class Part:
    name: str
    mat: str
    V: np.ndarray
    T: np.ndarray
    N: np.ndarray
    node: str = "body"                       # what it moves with: body, wheel_fl, door_fl, steer …
    lamp: str = ""                           # "dipped:lens": the lamp it belongs to and its role there (core.lamps.ROLES)
    zone: int = 0                            # paint: 0 = the cab, 1 = the body behind it, 2 = its rear (hatching)
    uv: np.ndarray | None = None             # per point, only the number plate: 0 … 1 across and up
    sheet: float = 0.0                       # cut out of a ``Skin``: faces wider than this must shine the way they lie (``light_right``)

    def moved(self, R=None, t=(0, 0, 0), name=None, node=None):
        R = np.eye(3) if R is None else np.asarray(R, float)
        V, N, T = self.V @ R.T + np.asarray(t, float), self.N @ R.T, self.T
        if np.abs(R @ R.T - np.eye(3)).max() > 1e-9:                                # made larger or smaller, or bent out of square: the way out goes the other way round
            N = self.N @ np.linalg.inv(R)
            N = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
        if np.linalg.det(R) < 0:
            T = T[:, ::-1]
        return Part(name or self.name, self.mat, V, T, N, node or self.node, self.lamp, self.zone, self.uv, self.sheet)

    def mirrored(self, node=None, name=None):
        """The same on the other side (y -> -y); a left lamp's face becomes the right one's."""
        q = self.moved(np.diag([1, -1, 1]), name=name, node=node)
        q.lamp = q.lamp.replace(".L:", ".R:")
        return q


@dataclass
class Door:
    """What opens: the hinge's place, how (``"z"`` = turns about an upright hinge, ``"y"`` = tips about one across, ``"slide"``) and how far
    (degrees, or metres along x, y, z). ``on`` = the part it sits on and goes along with (a tailgate on the body that tips)."""
    pivot: tuple
    how: str
    far: object
    on: str = ""


@dataclass
class Axle:
    """One axle: ``wheels`` = {side "L" / "R": node}, the wheel's middle on the left side, tyre radius and width over all."""
    x: float
    y: float
    r: float
    w: float
    wheels: dict
    steered: bool = False
    driven: bool = False
    twin: bool = False


@dataclass
class Model:
    """One vehicle's shape at one level: what a kind's ``make`` gives."""
    parts: list
    skin: object = None                                     # the smooth surface (stickers and the far shape are laid on it); None = flat bodies: ``boxes``
    lamps: list = field(default_factory=list)               # core.lamps.Lamp
    axles: list = field(default_factory=list)
    doors: dict = field(default_factory=dict)               # node -> Door
    boxes: list = field(default_factory=list)               # (size, middle) of the far shape's boxes
    far: list = field(default_factory=list)                 # parts of few triangles the far shape has too (a tank)
    logo: list = field(default_factory=list)                # (side +1 / -1, x, z, width, height, y or None = on the skin)
    steer: tuple = ()                                       # the steering wheel: middle, axis
    warp: object = None                                     # points of the skin -> where they are after a stretch


def join(parts, name=None, mat=None, node=None):
    V, T, N, n = [], [], [], 0
    for p in parts:
        V.append(p.V), T.append(p.T + n), N.append(p.N)
        n += len(p.V)
    p = parts[0]
    return Part(name or p.name, mat or p.mat, np.concatenate(V), np.concatenate(T), np.concatenate(N), node or p.node, p.lamp, p.zone)


FLATS = [True]             # a big flat face keeps its own way out and the bevel beside it bends all the way (task 0891b for machines; everything since 0910)


@contextlib.contextmanager
def flats_keep():
    was, FLATS[0] = FLATS[0], True
    try:
        yield
    finally:
        FLATS[0] = was


def _flat_areas(V, T, un, ar):
    """For each triangle the area of the flat face it is a part of, and which face that is."""
    e = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), axis=1)
    e = e[:, 0] * (len(V) + 1) + e[:, 1]
    o = np.argsort(e, kind="stable")
    same = e[o][1:] == e[o][:-1]
    a, b = o[1:][same] % len(T), o[:-1][same] % len(T)
    k = np.einsum("ij,ij->i", un[a], un[b]) > 1 - 1.4e-5                          # 0.3 degrees
    a, b = a[k], b[k]
    label = np.arange(len(T))
    while True:
        m = np.minimum(label[a], label[b])
        new = label.copy()
        np.minimum.at(new, label[a], m), np.minimum.at(new, label[b], m)
        new = new[new]
        if np.array_equal(new, label):
            break
        label = new[new]
    return np.bincount(label, ar, len(T))[label], label


def auto_smooth(V, T, angle=35.0):
    """Corner normals: neighbours within ``angle`` are averaged (area weighted), other edges stay sharp -> split points."""
    V, T = np.asarray(V, float), np.asarray(T, int)
    fn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    ar = np.linalg.norm(fn, axis=1)
    ok = ar > 1e-14
    T, fn, ar = T[ok], fn[ok], ar[ok]
    un = fn / ar[:, None]
    nt = len(T)
    cv = T.reshape(-1)
    order = np.argsort(cv, kind="stable")
    sv = cv[order]
    start = np.searchsorted(sv, np.arange(len(V)))
    end = np.searchsorted(sv, np.arange(len(V)), side="right")
    cnt = (end - start)[cv]
    a = np.repeat(np.arange(3 * nt), cnt)
    off = np.arange(cnt.sum()) - np.repeat(np.cumsum(cnt) - cnt, cnt)
    b = order[start[cv[a]] + off]
    near = np.einsum("ij,ij->i", un[a // 3], un[b // 3]) > math.cos(math.radians(angle))
    soft = near.copy()
    if FLATS[0]:
        area, face = _flat_areas(V, T, un, ar)
        flat = area[b // 3]
        most = np.zeros(3 * nt)
        np.maximum.at(most, a[near], flat[near])
        near &= flat > most[a] / 6
    N = np.zeros((3 * nt, 3))
    if FLATS[0]:                                                                  # by the whole face and its angle here: which way a face is cut in two does not turn the shine
        P = V[T]
        e, w = np.roll(P, -1, 1) - P, np.roll(P, 1, 1) - P
        c = np.arctan2(np.linalg.norm(np.cross(e, w), axis=2), np.einsum("tij,tij->ti", e, w)).reshape(-1).clip(1e-3)                # a needle's point still says something
        m = b[near]
        np.add.at(N, a[near], un[m // 3] * (c[m] * flat[near] / most[a[near]])[:, None])
    else:
        np.add.at(N, a[near], fn[b[near] // 3])
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-14)
    if FLATS[0]:                                                                  # a slope between two flats that both keep theirs: it has edges, or it would vanish
        m = N.reshape(nt, 3, 3).sum(1)
        P = V[T]
        wide = ar / np.maximum(np.linalg.norm(P - np.roll(P, 1, 1), axis=2).max(1), 1e-12)
        lost = (np.einsum("ij,ij->i", m, un) < np.linalg.norm(m, axis=1) * math.cos(math.radians(11))) & (wide > .0025)
        lost = np.isin(face, np.unique(face[lost]))
        own = lost[a // 3] & soft & (face[a // 3] == face[b // 3])
        n = np.zeros((3 * nt, 3))
        np.add.at(n, a[own], fn[b[own] // 3])
        i = np.repeat(lost, 3)
        N[i] = n[i] / np.maximum(np.linalg.norm(n[i], axis=1, keepdims=True), 1e-14)
    key = np.concatenate([cv[:, None], np.round(N * 1000).astype(int)], 1)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    return V[cv[first]], inv.reshape(-1, 3), N[first]


def part(name, mat, V, T, angle=35.0, node="body"):
    return Part(name, mat, *auto_smooth(V, T, angle), node)


# --------------------------------------------------------------------------------------------- outlines (2D)
CHORD = .0005              # metres: a round corner drawn as straight pieces (task 0910)


def rounded(pts, r, seg=None):
    """A closed outline with round corners; ``r`` one number or one per corner. ``seg`` = pieces in a quarter turn; not said: 6, or as many
    as keep each within ``CHORD`` of the round where one is near enough to see it."""
    fine, seg = seg is None and LEVEL[0] != "light", seg or 6
    pts = [np.asarray(p[:2], float) for p in pts]
    n, out = len(pts), []
    rs = [r] * n if np.isscalar(r) else list(r)
    for i, p in enumerate(pts):
        a, b = pts[i - 1] - p, pts[(i + 1) % n] - p
        la, lb = np.linalg.norm(a), np.linalg.norm(b)
        a, b = a / la, b / lb
        ang = math.acos(np.clip(a @ b, -1, 1))
        if rs[i] <= 0 or ang > math.pi - 1e-3:
            out.append(p)
            continue
        d = min(rs[i] / math.tan(ang / 2), 0.49 * la, 0.49 * lb)
        rr = d * math.tan(ang / 2)
        c = p + (a + b) / np.linalg.norm(a + b) * rr / math.sin(ang / 2)
        p0, p1 = p + a * d - c, p + b * d - c
        t0 = math.atan2(p0[1], p0[0])
        dt = (math.atan2(p1[1], p1[0]) - t0 + math.pi) % (2 * math.pi) - math.pi
        k = max(2, int(round(seg * abs(dt) / (math.pi / 2))))
        if fine and rr > CHORD:
            k = max(k, min(int(math.ceil(abs(dt) / (2 * math.acos(1 - CHORD / rr)) - 1e-6)), 3 * k))
        out += [c + rr * np.array([math.cos(t0 + dt * s / k), math.sin(t0 + dt * s / k)]) for s in range(k + 1)]
    return np.array(out)


def rect(x0, z0, x1, z1, r=0.03, seg=None):
    return rounded([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], r, seg or (5 if LEVEL[0] == "light" else None))


def circle(x, z, r, n=48, a0=0.0, a1=360.0):
    a = np.radians(np.linspace(a0, a1, n, endpoint=abs(a1 - a0) < 359.9))
    return np.stack([x + r * np.cos(a), z + r * np.sin(a)], 1)


def cross(poly):
    P = np.asarray(poly, float)
    if np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]) < 0:
        P = P[::-1]
    return m3.CrossSection([P])


# the looking directions a cutter can have: 2D (u, v) and depth w -> x, y, z
SIDE = np.array([[1., 0, 0], [0, 0, 1], [0, 1, 0]])                 # u = x, v = z, depth = y (columns: u, v, w)
FRONT = np.array([[0., 0, 1], [1, 0, 0], [0, 1, 0]])                # u = y, v = z, depth = x
TOP = np.array([[1., 0, 0], [0, 1, 0], [0, 0, 1]])                  # u = x, v = y, depth = z


def prism(cs, frame, w0, w1):
    """An outline pushed through space along ``frame``'s third axis from depth w0 to w1."""
    M = cs.extrude(w1 - w0).translate([0, 0, w0])
    A = np.concatenate([frame, np.zeros((3, 1))], 1)
    return M.transform(A)


# --------------------------------------------------------------------------------------------- the skin
class Skin:
    def __init__(self, V, F, crease=None, solid=3, master=4, tol=0.0004, height=None, scores=(), keep=1.0, lips=True):
        """``height(P)`` -> metres the skin stands out (+) or is pressed in (−) at points; ``scores`` = prisms along whose
        borders points are wanted (the pressings' edges); ``keep`` = the share of triangles a piece keeps."""
        self.height, self.scores, self.keep, self.lips = height, list(scores), keep, lips
        Vm, Fm = smooth(V, F, master, crease)
        self.Tm = tris(Fm)
        self.Vm, self.Nm = Vm, vertex_normals(Vm, self.Tm)
        self.bvh = BVHTree.FromPolygons(Vm.tolist(), self.Tm.tolist())
        Vs, Fs = smooth(V, F, solid, crease)
        S = m3.Manifold(m3.Mesh(Vs.astype(np.float32), tris(Fs).astype(np.uint32)))
        assert S.status() == m3.Error.NoError and S.volume() > 0, (S.status(), S.volume())
        if tol:
            S = S.simplify(tol)
        self.solid = S.as_original()
        self.sid = self.solid.original_id()
        self.taken = []                      # what is already cut out
        self.parts = []

    def coarse(self, tol=.012):
        """The same skin with far fewer triangles (for what lies behind it)."""
        c = object.__new__(Skin)
        c.__dict__.update(self.__dict__)
        c.solid = self.solid.simplify(tol).as_original()
        c.sid, c.scores, c.taken, c.parts = c.solid.original_id(), [], [], []
        return c

    # -- the fine surface
    def normals(self, P):
        """The fine surface's own normal at the place nearest to each point."""
        near = self.bvh.find_nearest
        got = [near(p) for p in np.asarray(P, float).tolist()]
        co, t = np.array([g[0] for g in got]).reshape(-1, 3), self.Tm[[g[2] for g in got]]
        a, b, c = self.Vm[t[:, 0]], self.Vm[t[:, 1]], self.Vm[t[:, 2]]
        v0, v1, v2 = b - a, c - a, co - a
        d00, d01, d11, d20, d21 = (np.einsum("ij,ij->i", p, q) for p, q in ((v0, v0), (v0, v1), (v1, v1), (v2, v0), (v2, v1)))
        q = np.maximum(d00 * d11 - d01 * d01, 1e-30)
        v, w = (d11 * d20 - d01 * d21) / q, (d00 * d21 - d01 * d20) / q
        N = (1 - v - w)[:, None] * self.Nm[t[:, 0]] + v[:, None] * self.Nm[t[:, 1]] + w[:, None] * self.Nm[t[:, 2]]
        return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)

    def shape(self, P, N):
        """The pressings: points moved, normals leaned."""
        if self.height is None:
            return P, N
        return P + N * self.height(P)[:, None], self.lean(P, N)

    def lean(self, P, N):
        if self.height is None:
            return N
        e, g = 0.0008, np.zeros_like(P)
        for c in range(3):
            d = np.zeros(3)
            d[c] = e
            g[:, c] = (self.height(P + d) - self.height(P - d)) / (2 * e)
        g -= np.einsum("ij,ij->i", g, N)[:, None] * N
        M = N - g
        return M / np.linalg.norm(M, axis=1, keepdims=True)

    def on(self, origin, direction):
        """Where a line meets the skin: point and normal (with the pressings), or None."""
        hit = self.bvh.ray_cast(Vector(origin), Vector(direction).normalized())
        if hit[0] is None:
            return None
        P = np.array([hit[0]])
        P, N = self.shape(P, self.normals(P))
        return P[0], N[0]

    # -- cutting
    def surface(self, M):
        """The skin's own triangles of a cut solid, welded -> (points, triangles)."""
        me = M.to_mesh64()
        T, V = np.asarray(me.tri_verts, int), np.asarray(me.vert_properties)[:, :3]
        ri, ro = np.asarray(me.run_index), np.asarray(me.run_original_id)
        keep = np.zeros(len(T), bool)
        for a, b, o in zip(ri[:-1], ri[1:], ro):
            if o == self.sid:
                keep[a // 3:b // 3] = True
        return weld(V, T[keep])

    def cut(self, name, cutter, mat, gap=0.004, r=0.0022, depth=0.012, node="body", lift=0.0, keep=True, minus=(),
            lip=True, take=None):
        """One piece: what lies inside ``cutter(offset)`` -> prism. ``take`` = the cutter that is lost to the pieces after it."""
        if not self.lips:
            gap = min(gap, .001)
        inner = cutter(-(gap / 2 + (r if lip and self.lips else 0)))
        M = self.solid ^ inner
        for c in self.taken + list(minus):
            M = M - c
        self.taken.append((take or cutter)(gap / 2 + (r if lip and self.lips else 0)))
        return self.finish(name, M, mat, r, depth, node, lift, lip) if keep else None

    def rest(self, name, mat, minus=(), **kw):
        M = self.solid
        for c in self.taken + list(minus):
            M = M - c
        return self.finish(name, M, mat, **kw)

    def finish(self, name, M, mat, r=0.0022, depth=0.012, node="body", lift=0.0, lip=True):
        pieces = [M]
        for c in self.scores:
            new = []
            for p in pieces:
                a, b = p.split(c)
                new += [q for q in (a, b) if not q.is_empty()]
            pieces = new
        Vs, Ts, n = [], [], 0
        for p in pieces:
            V, T = self.surface(p)
            Vs.append(V), Ts.append(T + n)
            n += len(V)
        V, T = weld(np.concatenate(Vs), np.concatenate(Ts))
        if not len(T):
            raise ValueError(f"{name}: nothing cut")
        N = self.normals(V)
        P, N = self.shape(V, N)
        if lift:
            P = P + N * lift
        if self.keep < 1 and len(T) > 40:
            P, T = decimate(P, T, int(self.keep * len(T)))
            N = self.lean(P, self.normals(P))
        out = Part(name, mat, P, T, N, node)
        if lip and self.lips:
            add_lips(out, r, depth)
        out.sheet = max(1.2 * r, .0025)
        self.parts.append(out)
        return out


def weld(V, T, eps=2e-5):
    if not len(T):
        return V[:0], T
    key = np.round(V / eps).astype(np.int64)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    T = inv.reshape(-1)[T]
    T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]
    used = np.unique(T)
    re = np.full(len(first), -1)
    re[used] = np.arange(len(used))
    return V[first[used]], re[T]


def loops(T):
    """The open borders of a triangle mesh as rings of points, the surface on their left."""
    E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    have = set(map(tuple, E.tolist()))
    nxt = {}
    for a, b in have:
        if (b, a) not in have:
            nxt.setdefault(a, []).append(b)
    out = []
    while nxt:
        a = next(iter(nxt))
        ring, p = [a], a
        while True:
            q = nxt[p].pop()
            if not nxt[p]:
                del nxt[p]
            if q == a or q not in nxt:
                break
            ring.append(q)
            p = q
        if len(ring) > 2:
            out.append(ring)
    return out


def add_lips(p: Part, r, depth, steps=2):
    """The rolled edge of a panel: a small radius out and down, then a flange inwards. Each edge of the ring counts by its direction, not its length; at a sharp
    corner the two sides keep the way they face."""
    unit = lambda q: q / np.maximum(np.linalg.norm(q, axis=1, keepdims=True), 1e-9)     # noqa: E731
    V, T, N = [p.V], [p.T], [p.N]
    n = len(p.V)
    for ring in loops(p.T):
        ring = np.array(ring)
        P, Nr = p.V[ring], p.N[ring]
        e = unit(np.roll(P, -1, 0) - P)                                       # the edge from each point, and the one to it
        was = np.roll(e, 1, 0)
        t = unit(e + was)
        t = np.where(np.einsum("ij,ij->i", e, was)[:, None] < -.9, e, t)
        o = unit(np.cross(t, Nr))
        sharp = np.einsum("ij,ij->i", e, was) < math.cos(math.radians(40))
        on = np.where(sharp[:, None], unit(np.cross(e, Nr)), o)               # how the edge from here faces; at a sharp corner the one to here faces its own way
        k, two = len(ring), np.flatnonzero(sharp)
        back = unit(np.cross(was, Nr))[two]
        base = last = ring
        rows = [(r * math.sin(a), r * (1 - math.cos(a)), math.cos(a), math.sin(a))
                for a in (math.pi / 2 * s / steps for s in range(1, steps + 1))] + [(r, r + depth, 0.0, 1.0)]
        for so, sn, cn, co in rows:
            Q = P + o * so - Nr * sn
            V += [Q, Q[two]]
            N += [Nr * cn + on * co, Nr[two] * cn + back * co]
            new = np.arange(n, n + k)
            end = new.copy()
            end[two] = n + k + np.arange(len(two))
            a, b = base, np.roll(last, -1)
            c, d = new, np.roll(end, -1)
            T += [np.stack([b, a, c], 1), np.stack([b, c, d], 1)]
            base, last, n = new, end, n + k + len(two)
    p.V, p.T, p.N = np.concatenate(V), np.concatenate(T), np.concatenate(N)


def light_right(p: Part, off=10.0) -> Part:
    """A finished piece of a skin (``sheet``) with its shine put right: where a point says clearly another way out than the surface runs there (the corner of a
    cut, the border of a pressing), the corners of the faces round it take the surface's own. A point gets a second direction, never another place – so this
    comes last, after thinning. Rolled edges and other faces narrower than ``sheet`` shine by themselves and stay."""
    T = p.T
    P = p.V[T]
    fn = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    ar = np.linalg.norm(fn, axis=1)
    wide = ar / np.maximum(np.linalg.norm(P - np.roll(P, 1, 1), axis=2).max(1), 1e-12) > p.sheet
    cv, own = T.reshape(-1), np.repeat(fn / np.maximum(ar, 1e-15)[:, None], 3, 0)
    a = np.flatnonzero((np.einsum("ij,ij->i", p.N[cv], own) < math.cos(math.radians(off))) & np.repeat(wide, 3))
    if not len(a):
        return p
    order = np.argsort(cv, kind="stable")                                    # what the surface does round each point: the faces within 25 degrees of this one
    start, end = (np.searchsorted(cv[order], cv[a], side) for side in ("left", "right"))
    cnt = end - start
    k = np.repeat(np.arange(len(a)), cnt)
    b = order[np.repeat(start, cnt) + np.arange(cnt.sum()) - np.repeat(np.cumsum(cnt) - cnt, cnt)]
    near = np.einsum("ij,ij->i", own[a[k]], own[b]) > math.cos(math.radians(25))
    N = np.zeros((len(a), 3))
    np.add.at(N, k[near], fn[b[near] // 3])
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-15)
    bad = np.einsum("ij,ij->i", p.N[cv[a]], N) < math.cos(math.radians(off))                     # a round corner drawn with few faces is no fault
    if not bad.any():
        return p
    a, N = a[bad], N[bad]
    _, one, inv = np.unique(np.concatenate([cv[a, None], np.round(N * 1000).astype(int)], 1), axis=0, return_index=True, return_inverse=True)
    c = cv.copy()
    c[a] = len(p.V) + inv.reshape(-1)
    from_ = cv[a[one]]
    return replace(p, V=np.concatenate([p.V, p.V[from_]]), N=np.concatenate([p.N, N[one]]), T=c.reshape(-1, 3), uv=None if p.uv is None else np.concatenate([p.uv, p.uv[from_]]))


def lit(parts):
    """The last step of a shape near enough to see its shine: ``light_right`` for every piece cut out of a skin."""
    return parts if LEVEL[0] == "light" else [light_right(p) if p.sheet else p for p in parts]


def cutter(outline, frame, w0, w1):
    """offset -> prism: the same outline a little smaller or larger (round corners)."""
    cs = cross(outline)

    def make(off=0.0):
        c = cs.offset(off, m3.JoinType.Round, 2.0, 24) if abs(off) > 1e-9 else cs
        return prism(c, frame, w0 - off, w1 + off)
    return make


def both(outline, frame, w0, w1):
    """The same cutter on the right side too (y -> −y)."""
    one = cutter(outline, frame, w0, w1)
    return lambda off=0.0: one(off) + one(off).mirror([0, 1, 0])


def _normals(V, T):
    return np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])


def decimate(V, T, want, rounds=60):
    """About ``want`` triangles, the flat places thinned first (quadric edge collapse, many far-apart edges at once). A
    border keeps its line (points on a straight stretch of it go); no triangle turns over; points are left out, never moved."""
    V, T = np.asarray(V, float), np.asarray(T, np.int64).copy()
    n = len(V)
    fn = _normals(V, T)
    ar = np.linalg.norm(fn, axis=1)
    pl = np.concatenate([fn, -np.einsum("ij,ij->i", fn, V[T[:, 0]])[:, None]], 1) / np.maximum(ar, 1e-15)[:, None]
    K = np.einsum("ij,ik,i->ijk", pl, pl, ar / 2).reshape(-1, 16)
    Q = np.zeros((n, 16))
    for c in range(3):
        np.add.at(Q, T[:, c], K)
    H = np.concatenate([V, np.ones((n, 1))], 1)
    # a border: a plane through it, upright on its triangle, holds its line
    E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    code, first, cnt = np.unique(np.minimum(E[:, 0], E[:, 1]) * n + np.maximum(E[:, 0], E[:, 1]), return_index=True, return_counts=True)
    b = first[cnt == 1]
    if len(b):
        d = V[E[b, 1]] - V[E[b, 0]]
        w = np.cross(d, fn[b % len(T)])
        w /= np.maximum(np.linalg.norm(w, axis=1, keepdims=True), 1e-15)
        pl = np.concatenate([w, -np.einsum("ij,ij->i", w, V[E[b, 0]])[:, None]], 1)
        K = np.einsum("ij,ik,i->ijk", pl, pl, 3 * np.einsum("ij,ij->i", d, d)).reshape(-1, 16)
        for c in (0, 1):
            np.add.at(Q, E[b, c], K)
    refused, idle = np.zeros(0, np.int64), 0                          # edges that turned a triangle over; asked again later
    for _ in range(rounds):
        if len(T) <= want:
            break
        E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
        E.sort(1)
        code, cnt = np.unique(E[:, 0] * n + E[:, 1], return_counts=True)
        E = np.stack([code // n, code % n], 1)
        rim = np.bincount(E[cnt == 1].ravel(), minlength=n)
        rim[E[cnt > 2].ravel()] = 9
        S = (Q[E[:, 0]] + Q[E[:, 1]]).reshape(-1, 4, 4)
        cost = np.stack([np.einsum("ij,ijk,ik->i", H[E[:, b]], S, H[E[:, b]]) for b in (1, 0)], 1)     # 0 onto 1, 1 onto 0
        cost += 1e-9 * np.linalg.norm(V[E[:, 0]] - V[E[:, 1]], axis=1)[:, None]
        cost[(rim[E] > 0) & ~((cnt == 1)[:, None] & (rim[E] == 2))] = np.inf          # a border point only along its border
        way = cost.argmin(1)
        cost = cost.min(1)
        ok = np.isfinite(cost) & ~np.isin(code, refused)
        if not ok.any():
            if idle or not len(refused):
                break
            refused, idle = refused[:0], 1
            continue
        k = min(int(ok.sum()) - 1, max(8, int(ok.sum() * .35)))
        ok &= cost <= np.partition(cost[ok], k)[k]
        rank = np.full(len(E), len(E))
        rank[np.argsort(cost, kind="stable")] = np.arange(len(E))
        rank[~ok] = len(E)
        low = np.full(n, len(E))
        for _twice in range(2):                                    # the best edge within two steps of a point
            got = low.copy()
            for c in (0, 1):
                np.minimum.at(got, E[:, c], np.minimum(rank, low[E[:, 1 - c]]))
            low = got
        pick = np.flatnonzero(ok & (low[E[:, 0]] == rank) & (low[E[:, 1]] == rank))
        if not len(pick):
            break
        u, v = E[pick, way[pick]], E[pick, 1 - way[pick]]
        to, who = np.arange(n), np.full(n, -1)
        to[u], who[u] = v, np.arange(len(u))
        both_ = np.concatenate([E, E[:, ::-1]])                      # the two ends may share exactly two neighbours
        b = both_[who[both_[:, 0]] >= 0]
        w = who[b[:, 0]]
        lo, hi = np.minimum(v[w], b[:, 1]), np.maximum(v[w], b[:, 1])
        at = np.minimum(np.searchsorted(code, lo * n + hi), len(code) - 1)
        bad = np.bincount(w, code[at] == lo * n + hi, len(u)) != cnt[pick]
        W = to[T]
        touched = np.flatnonzero((who[T] >= 0).any(1) & (W[:, 0] != W[:, 1]) & (W[:, 1] != W[:, 2]) & (W[:, 0] != W[:, 2]))
        a0, a1 = _normals(V, T[touched]), _normals(V, W[touched])
        l0, l1 = np.linalg.norm(a0, axis=1), np.linalg.norm(a1, axis=1)
        long = lambda F: np.stack([np.linalg.norm(V[F[:, c]] - V[F[:, c - 1]], axis=1) for c in range(3)], 1).max(1) ** 2     # noqa: E731
        thin = l1 / long(W[touched]) < np.minimum(.03, .8 * l0 / long(T[touched]))
        turned = (np.einsum("ij,ij->i", a0, a1) < .5 * l0 * l1) | thin
        bad[who[T[touched[turned]]].max(1)] = True
        gone = (len(T) - want) // 2 + 1
        refused = np.concatenate([refused, code[pick[bad]]])
        good = np.flatnonzero(~bad)
        good = good[np.argsort(rank[pick[good]])][:gone]
        if not len(good):
            continue
        idle, to = 0, np.arange(n)
        to[u[good]] = v[good]
        np.add.at(Q, v[good], Q[u[good]])
        T = to[T]
        T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]
    u, inv = np.unique(T, return_inverse=True)
    return V[u], inv.reshape(-1, 3)


def smoothstep(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def rect_sd(x, z, x0, z0, x1, z1, r):
    """Signed distance to a rounded rectangle (− inside)."""
    cx, cz, hx, hz = (x0 + x1) / 2, (z0 + z1) / 2, (x1 - x0) / 2 - r, (z1 - z0) / 2 - r
    qx, qz = np.abs(x - cx) - hx, np.abs(z - cz) - hz
    return np.hypot(np.maximum(qx, 0), np.maximum(qz, 0)) + np.minimum(np.maximum(qx, qz), 0) - r


# --------------------------------------------------------------------------------------------- simple shapes
def revolve(name, mat, prof, n=48, axis="y", angle=30.0, node="body", closed=False):
    """``prof`` = [(radius, along)] turned round the axis; the solid on the left going along the list."""
    P = np.asarray(prof, float)
    n = min(n, 10 if LEVEL[0] == "light" else 40 if P[:, 0].max() > .15 else 24)
    k = len(P)
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    c, s = np.cos(a), np.sin(a)
    V = np.stack([np.outer(P[:, 0], c), np.repeat(P[:, 1:2], n, 1), np.outer(P[:, 0], s)], 2).reshape(-1, 3)
    T = []
    rng = range(k if closed else k - 1)
    i = np.arange(n)
    j = (i + 1) % n
    for q in rng:
        a0, b0 = q * n, ((q + 1) % k) * n
        T += [np.stack([a0 + i, b0 + i, b0 + j], 1), np.stack([a0 + i, b0 + j, a0 + j], 1)]
    T = np.concatenate(T)
    if axis == "x":
        V = V[:, [1, 0, 2]] * [1, -1, 1]
    elif axis == "z":
        V = V[:, [0, 2, 1]] * [1, -1, 1]
    V, T = weld(V, T, 1e-7)
    return part(name, mat, V, T, angle, node)


def rbox(name, mat, size, at=(0, 0, 0), r=0.01, seg=2, node="body", taper=None):
    """A box with round edges; ``taper(V)`` may bend it."""
    s = np.asarray(size, float) / 2
    if LEVEL[0] == "light":
        seg = 1 if max(size) > .7 and r > .04 else 0
    r = min(r, *(s * 0.999))
    if seg < 1 or r <= 0:
        V, F, _ = box_cage(2, 2, 2, lambda i, j, k: ((2 * i - 1) * s[0], (2 * j - 1) * s[1], (2 * k - 1) * s[2]))
        V = V if taper is None else taper(V)
        return part(name, mat, V + np.asarray(at, float), tris(F), 20, node)
    n = seg
    g = np.concatenate([-np.cos(np.linspace(0, math.pi / 2, n + 1)) * 1.0, []])
    ln = [np.concatenate([-(s[a] - r) + r * g, (s[a] - r) - r * g[::-1]]) for a in range(3)]
    m = 2 * (n + 1)
    V, F, _ = box_cage(m, m, m, lambda i, j, k: (ln[0][i], ln[1][j], ln[2][k]))
    c = np.clip(V, -(s - r), s - r)
    d = V - c
    # push lattice points of the edge zone onto the round
    L = np.linalg.norm(d, axis=1, keepdims=True)
    V = np.where(L > 1e-9, c + d / np.maximum(L, 1e-9) * r, V)
    if taper is not None:
        return part(name, mat, taper(V) + np.asarray(at, float), tris(F), 40, node)
    return Part(name, mat, V + np.asarray(at, float), tris(F), d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-12), node)     # the way out is known: nothing to guess


def tube(name, mat, pts, r, n=10, node="body", closed=False, spline=0, flat=1.0, caps=True):
    """A round bar or hose along points; ``spline`` = extra points per piece (Catmull-Rom)."""
    P = np.asarray(pts, float)
    if LEVEL[0] == "light":
        n, spline = min(n, 5), 0
        P = P[::3] if len(P) > 12 else P
        r = np.asarray(r, float) if np.isscalar(r) or len(np.shape(r)) == 0 else np.asarray(r, float)[:len(P)]
    if spline:
        Q = np.concatenate([[2 * P[0] - P[1]], P, [2 * P[-1] - P[-2]]])
        out = []
        for i in range(1, len(Q) - 2):
            for s in np.linspace(0, 1, spline, endpoint=False):
                a, b, c, d = Q[i - 1:i + 3]
                out.append(0.5 * (2 * b + (c - a) * s + (2 * a - 5 * b + 4 * c - d) * s * s + (3 * b - a - 3 * c + d) * s ** 3))
        P = np.array(out + [P[-1]])
    t = np.gradient(P, axis=0) if not closed else np.roll(P, -1, 0) - np.roll(P, 1, 0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    up = np.array([0, 0, 1.0]) if abs(t[0][2]) < 0.9 else np.array([1.0, 0, 0])
    R = np.broadcast_to(np.asarray(r, float), (len(P),))
    V, T, k = [], [], len(P)
    u = np.cross(up, t[0])
    for i in range(k):
        u = u - (u @ t[i]) * t[i]
        u /= np.linalg.norm(u)
        w = np.cross(t[i], u)
        a = 2 * np.pi * np.arange(n) / n
        V.append(P[i] + R[i] * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w * flat))
    i = np.arange(n)
    j = (i + 1) % n
    for q in range(k if closed else k - 1):
        a0, b0 = q * n, ((q + 1) % k) * n
        T += [np.stack([a0 + i, a0 + j, b0 + j], 1), np.stack([a0 + i, b0 + j, b0 + i], 1)]
    V = np.concatenate(V)
    if caps and not closed:
        c = len(V)
        V = np.concatenate([V, [P[0], P[-1]]])
        T += [np.stack([np.full(n, c), j, i], 1), np.stack([np.full(n, c + 1), (k - 1) * n + i, (k - 1) * n + j], 1)]
    return part(name, mat, V, np.concatenate(T), 40, node)


def bar(name, mat, path, section, up=None, node="body", closed=False, angle=35, caps=True):
    """A 2D outline ``section`` [(out, up)] carried along ``path``; ``up`` = the 'out' direction per point (normals)."""
    P, S = np.asarray(path, float), np.asarray(section, float)
    t = np.gradient(P, axis=0) if not closed else np.roll(P, -1, 0) - np.roll(P, 1, 0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    o = np.broadcast_to(np.asarray(up, float), P.shape)
    o = o - np.einsum("ij,ij->i", o, t)[:, None] * t
    o = o / np.linalg.norm(o, axis=1, keepdims=True)
    w = np.cross(o, t)
    n, k = len(S), len(P)
    V = (P[:, None] + S[None, :, 0:1] * o[:, None] + S[None, :, 1:2] * w[:, None]).reshape(-1, 3)
    area = np.sum(S[:, 0] * np.roll(S[:, 1], -1) - np.roll(S[:, 0], -1) * S[:, 1])
    i = np.arange(n)
    j = (i + 1) % n
    T = []
    for q in range(k if closed else k - 1):
        a0, b0 = q * n, ((q + 1) % k) * n
        T += [np.stack([a0 + i, a0 + j, b0 + j], 1), np.stack([a0 + i, b0 + j, b0 + i], 1)]
    if caps and not closed:
        tt = np.asarray(m3.triangulate([S if area > 0 else S[::-1]]), int)
        if area < 0:
            tt = (n - 1 - tt)[:, ::-1]
        T += [tt[:, ::-1], tt + (k - 1) * n]
    T = np.concatenate(T)
    # face out
    c = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    vol = np.einsum("ij,ij->i", V[T[:, 0]], c).sum()
    ctr = V.mean(0)
    vol = np.einsum("ij,ij->i", V[T[:, 0]] - ctr, c).sum()
    if vol < 0:
        T = T[:, ::-1]
    return part(name, mat, V, T, angle, node)


def plate(name, mat, outline, frame, w0, w1, bevel=0.0, node="body", holes=()):
    """A flat plate cut to an outline (with holes), its edges broken by ``bevel``."""
    cs = cross(outline)
    if LEVEL[0] == "light":
        bevel, holes, cs = 0.0, (), cs.simplify(.006)
    for h in holes:
        cs = cs - cross(h)
    if bevel:
        M = prism(cs.offset(-bevel, m3.JoinType.Round, 2.0, 24), frame, w0, w1) + prism(cs, frame, w0 + bevel, w1 - bevel)
        M = m3.Manifold.batch_boolean([M], m3.OpType.Add)
    else:
        M = prism(cs, frame, w0, w1)
    me = M.to_mesh()
    return part(name, mat, np.asarray(me.vert_properties, float)[:, :3], np.asarray(me.tri_verts, int), 50, node)


def solid(name, mat, M, angle=35, node="body"):
    me = M.to_mesh64()
    V, T = weld(np.asarray(me.vert_properties)[:, :3], np.asarray(me.tri_verts, int), 1e-6)
    return part(name, mat, V, T, angle, node)


def manifold(p: Part):
    V, T = weld(p.V, p.T, 1e-6)
    M = m3.Manifold(m3.Mesh(V.astype(np.float32), T.astype(np.uint32)))
    assert M.status() == m3.Error.NoError, (p.name, M.status())
    return M


def thinned(p: Part, ratio, angle=35):
    """A finished shape with fewer triangles, its shine taken from the full one."""
    V, T = weld(p.V, p.T, 1e-6)
    V, T = decimate(V, T, int(ratio * len(T)))
    q = part(p.name, p.mat, V, T, angle, p.node)
    q.lamp, q.zone, q.sheet = p.lamp, p.zone, p.sheet
    near = BVHTree.FromPolygons(p.V.tolist(), p.T.tolist()).find_nearest
    t = p.T[[near(v)[2] for v in q.V.tolist()]]
    w = 1 / (np.linalg.norm(p.V[t] - q.V[:, None], axis=2) + 1e-6)
    n = (p.N[t] * w[:, :, None]).sum(1)
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    same = np.einsum("ij,ij->i", n, q.N) > (.985 if FLATS[0] else .7)
    q.N[same] = n[same]
    return q


PAINT = ("EDGE", "PANEL", "CAB DOOR", "FRONT DOOR", "SLIDING DOOR", "REAR DOOR", "BONNET", "BUMPER", "FLAP")             # where a coarse triangle shows in the reflection


def within(parts, limit, keep=("BODY", "CAB", "LETTERS", "INNER SHELL"), skin=("BUMPER", "PANEL", "GLASS", "SCREEN", "BONNET", "DOOR", "COWL", "TRIM", "STRIP", "TAIL", "COVER", "PLATE")):
    """Thin the parts with the most triangles until the whole is within ``limit`` (the same shape once, however often used)."""
    n = triangles(parts)
    if n <= limit:
        return lit(parts)
    can = [p for p in parts if len(p.T) >= (150 if limit > 9000 else 40) and p.name not in keep and not any(w in p.name for w in (PAINT if limit > 9000 else skin))]
    c = triangles(can)
    if not c:
        return lit(parts)
    f = max(.25, 1 - (n - limit) * 1.04 / c)
    ids = {id(p) for p in can}
    return lit([thinned(p, f) if id(p) in ids else p for p in parts])


def triangles(parts):
    return sum(len(p.T) for p in parts)
