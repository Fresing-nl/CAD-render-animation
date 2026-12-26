"""The Close-up form of the spreader beams, frames, beam clamps, hoists and the hook block (task 0825c, round 2; the rule:
``tasks/0918-close-up-for-what-stands-beside.md``) – plain Python + NumPy, metres, no Blender.

What ``core/gear_beams`` draws for 5 m and more, drawn here for 0.5 – 5 m: the **same** beams, padeyes, axles and named
points (``gear_beams.layout`` and the same numbers), so changing the level moves nothing. More of what a photo from there
shows: every edge with a radius, plates cut and ground, bolts with washer, chamfered head and a real thread, welds with
their spatter, an engraved rated-load plate with rivets, chain links with their weld, pockets in the chain wheels.

* A ``Piece`` is one closed shell. Per point it says how the look has to treat it: ``wear`` = (an edge where paint chips 0 … 1,
  rubbed bare 0 … 1, dirt in a corner 0 … 1) and ``cut`` = the way through the plate where its edge was cut (else 0).
* ``done`` joins the pieces to one ``lifting_shapes.Mesh``: ``attrs["wear"]``, ``attrs["cut"]`` per point, ``look`` per
  triangle: ``gear_hardware``'s five and the ones here (``STEEL`` …). ``blender/gear_close_looks.py`` has a material for each.

The forms are invented, no maker's. What was looked at: ``tasks/0825/SIZES.md``."""

from __future__ import annotations

import math
from functools import lru_cache

import numpy as np

from . import gear_beams as GB
from . import gear_hardware as HW
from . import lifting_shapes as SH

BODY, FITTING, WELD, PLATE, INK = range(5)
STEEL, CAST, RUBBER, CLOTH, CHAIN, YARN = range(5, 11)    # turned steel, cast and painted, a grip, the bag, chain steel, its stitches
LOOKS = 11


#: how much of each kind of wear a thing has, 0 … 1 (tasks/0921/WEAR-API.md; ``core.condition.KEYS`` in its order): the shape says
#: where, these say how much. All 0 = brand new
WEAR = ("edge", "scrape", "slide", "polish", "fade", "dirt", "dust", "rust", "streak", "grease")
READY = {"New": (0.0,) * 10, "Nearly new": (0.08, 0.10, 0.0, 0.15, 0.03, 0.05, 0.08, 0.02, 0.0, 0.10),
         "Used": (0.42, 0.42, 0.45, 0.85, 0.32, 0.60, 0.50, 0.32, 0.28, 0.55), "Worn": (1.0,) * 10}


# ---------------------------------------------------------------------------------------------------------------------
# pieces

class Piece:
    """One closed shell: points ``V``, triangles ``T``, per point ``wear`` (3) and ``cut`` (3), ``look`` per triangle."""

    def __init__(self, V, T, wear=None, cut=None, look: int = BODY, weld=None, sharp: float = 38.0, smooth: bool = False):
        self.V, self.T = np.asarray(V, float), np.asarray(T, np.int64)
        n = len(self.V)
        self.wear = np.zeros((n, 3)) if wear is None else np.asarray(wear, float)
        self.cut = np.zeros((n, 3)) if cut is None else np.asarray(cut, float)
        self.look = np.full(len(self.T), look, np.int8) if np.ndim(look) == 0 else np.asarray(look, np.int8)
        self.weld, self.sharp = weld, sharp

    def moved(self, M) -> "Piece":
        M = np.asarray(M, float)
        T = self.T if np.linalg.det(M[:3, :3]) > 0 else self.T[:, ::-1]
        return Piece(self.V @ M[:3, :3].T + M[:3, 3], T, self.wear.copy(), self.cut @ M[:3, :3].T, self.look, self.weld, self.sharp)

    def worn(self, edge=None, rub=None, dirt=None) -> "Piece":
        for k, v in enumerate((edge, rub, dirt)):
            if v is not None:
                self.wear[:, k] = np.maximum(self.wear[:, k], v)
        return self


def of(m: SH.Mesh, edge: float = 0.0, look: int | None = None, sharp: float = 38.0) -> Piece:
    """A mesh of the kit as a piece."""
    w = np.zeros((len(m.verts), 3))
    w[:, 0] = edge
    k = m.look if look is None else look
    return Piece(m.verts, m.tris, w, None, BODY if k is None else k, m.attrs.get("weld"), sharp)


def _shell(R, wear, cut=None, closed: bool = False, ends=None, look: int = BODY, sharp: float = 38.0) -> Piece:
    """``gear_hardware.loft`` with ``wear`` (m, n, 3) and ``cut`` (m, n, 3) of its rings' points."""
    m = HW.loft(R, closed, ends)
    q = [np.asarray(wear, float).reshape(-1, 3)] + ([] if cut is None else [np.asarray(cut, float).reshape(-1, 3)])
    if not closed:
        q = [np.vstack([a, a[: np.shape(R)[1]].mean(0), a[-np.shape(R)[1]:].mean(0)]) for a in q]
    return Piece(m.verts, m.tris, q[0], q[1] if len(q) > 1 else None, look, None, sharp)


def done(pieces, points: dict, rubs=(), dirt=()) -> SH.Mesh:
    """One mesh of the pieces. ``rubs``: [(place, radius, how much)] where something hangs or slides; ``dirt``: [(a, b, reach)]
    lines (a corner, a weld) where dust and grease collect."""
    V = np.vstack([p.V for p in pieces])
    wear = np.vstack([p.wear for p in pieces])
    for at, r, much in rubs:
        d = np.linalg.norm(V - np.asarray(at, float), axis=1)
        wear[:, 1] = np.maximum(wear[:, 1], much * HW._ease(1.6 - d / r))
    for a, b, reach in dirt:
        a, b = np.asarray(a, float), np.asarray(b, float)
        t = np.clip((V - a) @ (b - a) / max(float((b - a) @ (b - a)), 1e-12), 0, 1)
        d = np.linalg.norm(V - a - t[:, None] * (b - a), axis=1)
        wear[:, 2] = np.maximum(wear[:, 2], HW._ease(1.0 - d / reach))
    off = np.cumsum([0] + [len(p.V) for p in pieces])
    T = np.vstack([p.T + o for p, o in zip(pieces, off)])
    out = SH.Mesh(V, T, {k: np.asarray(p, float) for k, p in points.items()}, {}, np.concatenate([p.look for p in pieces]))
    out.attrs["corner"] = np.vstack([HW.crisp(SH.Mesh(p.V, p.T), p.sharp).attrs["corner"] for p in pieces])
    c = out.attrs["corner"]                                          # (a sliver between two cut letters has no way of its own)
    n = np.linalg.norm(c, axis=1)
    c[n < 0.5] = (0.0, 0.0, 1.0)
    c /= np.where(n < 0.5, 1.0, n)[:, None]
    out.attrs["wear"] = np.clip(wear, 0.0, 1.0)
    out.attrs["cut"] = np.vstack([p.cut for p in pieces])
    if any(p.weld is not None for p in pieces):
        out.attrs["weld"] = np.vstack([np.zeros((3 * len(p.T), 2)) if p.weld is None else p.weld for p in pieces])
    return out


# ---------------------------------------------------------------------------------------------------------------------
# outlines and profiles with real radii

def rounded(points, r, k: int = 3, closed: bool = True, support: float = 0.007, step: float = 0.0):
    """((n, 2) points, (n,) edge): a polyline with its corners rounded by ``r`` (one or one per corner) in ``k`` steps. A
    corner that sticks out (its way turns left) is an edge (1) that fades within ``support``; ``step``: no longer pieces."""
    P = np.asarray(points, float)
    n = len(P)
    r = np.broadcast_to(np.asarray(r, float), n)
    out, edge = [], []
    for i in range(n):
        if not closed and i in (0, n - 1):
            out.append(P[i][None])
            edge.append([0.0])
            continue
        a, b = P[i - 1] - P[i], P[(i + 1) % n] - P[i]
        la, lb = np.linalg.norm(a), np.linalg.norm(b)
        a, b = a / la, b / lb
        turn = math.acos(float(np.clip(-a @ b, -1, 1)))              # how far the way turns here
        left = float(-a[0] * b[1] + a[1] * b[0]) > 0
        if turn < 0.02:
            out.append(P[i][None])
            edge.append([0.0])
            continue
        e = 1.0 if left and turn > 0.6 else 0.0
        d = min(r[i] * math.tan(turn / 2), 0.45 * la, 0.45 * lb)
        rows, es = [], []
        if d > 1e-7:
            R = d / math.tan(turn / 2)
            c = P[i] + (a + b) / np.linalg.norm(a + b) * math.hypot(R, d)
            s0 = P[i] + a * d - c
            w = turn * np.linspace(0, 1, max(1, k if turn > 0.6 else 1) + 1) * (1 if left else -1)
            for q in w:
                rows.append(c + [s0[0] * math.cos(q) - s0[1] * math.sin(q), s0[0] * math.sin(q) + s0[1] * math.cos(q)])
                es.append(e)
        else:
            rows, es = [P[i]], [e]
        if e and support > 0:                                        # where the chipped edge ends
            for u, L, at in ((a, la, 0), (b, lb, None)):
                q = P[i] + u * min(d + support, 0.48 * L)
                if at == 0:
                    rows.insert(0, q)
                    es.insert(0, 0.0)
                else:
                    rows.append(q)
                    es.append(0.0)
        out.append(np.array(rows))
        edge.append(es)
    P, E = np.vstack(out), np.concatenate(edge)
    keep = np.r_[True, np.linalg.norm(np.diff(P, axis=0), axis=1) > 1e-7]
    P, E = P[keep], E[keep]
    if step > 0:
        rows, es = [], []
        for i in range(len(P) if closed else len(P) - 1):
            j = (i + 1) % len(P)
            m = max(1, int(math.ceil(np.linalg.norm(P[j] - P[i]) / step)))
            f = np.arange(m) / m
            rows.append(P[i] + f[:, None] * (P[j] - P[i]))
            es.append(E[i] + f * (E[j] - E[i]))
        if not closed:
            rows.append(P[-1:])
            es.append(E[-1:])
        P, E = np.vstack(rows), np.concatenate(es)
    return P, E


def turned(profile, n: int = 48, look: int = FITTING, r: float = 0.0006, k: int = 2, support: float = 0.003, M=None, phase: float = 0.0,
           shape=None, rub=None) -> Piece:
    """A turned part from its half section [(radius, z)] round z, its corners rounded by ``r``. ``shape(ang, radius, z)`` ->
    radius: what is cut into it (a thread, pockets). ``rub(radius, z)`` 0 … 1."""
    p, e = rounded(profile, r, k, False, support)
    a = np.linspace(0, 2 * math.pi, n, endpoint=False) + phase
    q = p[1:-1]
    rad = np.repeat(q[:, :1], n, 1)
    z = np.repeat(q[:, 1:], n, 1)
    if shape is not None:
        rad = shape(np.broadcast_to(a, rad.shape), rad, z)
    R = np.stack([rad * np.cos(a), rad * np.sin(a), z], 2)
    w = np.zeros((*rad.shape, 3))
    w[:, :, 0] = e[1:-1, None]
    if rub is not None:
        w[:, :, 1] = rub(rad, z)
    out = _shell(R, w, ends=[(0, 0, p[0, 1]), (0, 0, p[-1, 1])], look=look)
    return out if M is None else out.moved(M)


def plate(outline, thick: float, hole: float = 0.0, r: float = 0.0015, corner=0.0, look: int = BODY, cut: bool = True, step: float = 0.02,
          rings=(0.007, 0.02), k: int = 3, rub_hole: float = 0.0) -> Piece:
    """A plate in the x-z plane, ``thick`` along y, its middle at y 0: as ``gear_hardware.plate``, its corners rounded by
    ``corner``, its edges by ``r``; the cut edge known (``cut``). ``rings``: how far from edge and hole its face has points."""
    O, _e = rounded(outline, corner, 6, True, 0.0, step)
    d = np.roll(O, -1, 0) - O
    d /= np.maximum(np.linalg.norm(d, axis=1), 1e-12)[:, None]
    nrm = np.stack([d[:, 1], -d[:, 0]], 1)                           # outwards, for an outline that turns left
    if float(np.sum(O[:, 0] * np.roll(O[:, 1], -1) - np.roll(O[:, 0], -1) * O[:, 1])) < 0:
        nrm = -nrm
    s = nrm + np.roll(nrm, 1, 0)
    mit = s / np.maximum((s * nrm).sum(1), 0.5)[:, None]
    h, g = thick / 2, min(r, 0.45 * thick)
    u = O / np.maximum(np.linalg.norm(O, axis=1), 1e-12)[:, None]
    far = np.linalg.norm(O, axis=1)
    a = np.linspace(0, math.pi / 2, k + 1)
    rows, edge, on, rub = [], [], [], []

    def add(p, y, e, c, q=0.0):
        rows.append(np.stack([p[:, 0], np.full(len(p), y), p[:, 1]], 1))
        edge.append(e)
        on.append(c)
        rub.append(q)
    q = min(0.6 * g, 0.2 * hole) if hole > 0 else 0.0
    room = (far - hole).min() if hole > 0 else far.min()
    ins = [x for x in rings if x < 0.42 * room]
    bore = [x for x in rings if x < 0.42 * room] if hole > 0 else []

    def side(way):                                                   # one face from the hole (or the middle) to the edge
        if hole > 0:
            add(u * (hole + q), way * h, 1.0, 0.0, rub_hole)
            for x in bore:
                add(u * (hole + q + x), way * h, 0.0, 0.0, rub_hole * (0.75 if x < 0.01 else 0.0))
        for x in ins[::-1]:
            add(u * (far - g - x)[:, None], way * h, 0.0, 0.0)
    side(-1)
    for x in a:
        add(O - mit * g * (1 - math.sin(x)), -h + g * (1 - math.cos(x)), 1.0, math.sin(x) ** 2 if cut else 0.0)
    if thick > 4 * g:
        w = min(0.3 * thick, 0.007)
        add(O, -h + g + w, 0.0, float(cut))
        add(O, h - g - w, 0.0, float(cut))
    for x in a[::-1]:
        add(O - mit * g * (1 - math.sin(x)), h - g * (1 - math.cos(x)), 1.0, math.sin(x) ** 2 if cut else 0.0)
    n0 = len(rows)
    side(1)
    rows[n0:], edge[n0:], on[n0:], rub[n0:] = rows[n0:][::-1], edge[n0:][::-1], on[n0:][::-1], rub[n0:][::-1]
    if hole > 0:
        add(u * hole, h - q, 1.0, 0.0, rub_hole)
        add(u * hole, -h + q, 1.0, 0.0, rub_hole)
    R = np.array(rows)
    w = np.zeros((*R.shape[:2], 3))
    w[:, :, 0], w[:, :, 1] = np.array(edge)[:, None], np.array(rub)[:, None]
    c = np.zeros_like(w)
    c[:, :, 1] = np.array(on)[:, None]
    return _shell(R, w, c, hole > 0, [(0, -h, 0), (0, h, 0)], look)


def bar(path, deep, wide, e=2.0, n: int = 36, closed: bool = False, ends=(0.0, 0.0), wide_out=None, look: int = BODY, phase: float = 0.0,
        sharp: float = 38.0) -> Piece:
    """``gear_hardware.bar``, finer; where its section has corners they are edges."""
    m = HW.bar(path, deep, wide, e, n, closed, ends, wide_out, look, phase)
    k = len(np.asarray(path))
    c, s = HW._round(n, np.broadcast_to(np.asarray(e, float), k), phase)
    edge = np.clip((np.minimum(np.abs(c), np.abs(s)) - 0.80) / 0.12, 0, 1) * (np.broadcast_to(np.asarray(e, float), k)[:, None] > 4.5)
    w = np.zeros((len(m.verts), 3))
    w[: k * n, 0] = edge.reshape(-1)
    return Piece(m.verts, m.tris, w, None, look, None, sharp)


def strip(outline, x0: float, x1: float, edge=None, stations=None, look: int = BODY) -> Piece:
    """A closed outline (y, z) drawn out along x from ``x0`` to ``x1`` (a rolled section), with points at ``stations``."""
    O = np.asarray(outline, float)
    x = np.linspace(x0, x1, 2) if stations is None else np.asarray(stations, float)
    R = np.stack([np.column_stack([np.full(len(O), q), O]) for q in x])
    w = np.zeros((*R.shape[:2], 3))
    if edge is not None:
        w[:, :, 0] = edge
    return R, w


# ---------------------------------------------------------------------------------------------------------------------
# fasteners

def _to(axis, at) -> np.ndarray:
    return HW.along(axis, at)


def hexhead(across: float, height: float, look: int = FITTING, washer_face: bool = True, both: bool = False) -> Piece:
    """A hexagon head standing on z 0, its corners cut by the 30° cone real ones have (``both``: a nut, at both ends)."""
    n = 72 if across > 0.012 else 48
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    f = (a + math.pi / 6) % (math.pi / 3) - math.pi / 6
    r = across / 2
    hexr = np.minimum(r / np.cos(f), r * 1.140)                      # (its six long edges a little round)
    rc = 0.95 * r
    drop = np.maximum(hexr - rc, 0) * math.tan(math.radians(30))
    rows = []
    if both:
        rows += [(np.full(n, 0.55 * r), np.zeros(n)), (np.full(n, rc), np.zeros(n)), (hexr, drop)]
    elif washer_face:
        rows += [(np.full(n, 0.95 * r), np.zeros(n)), (np.full(n, 0.95 * r), np.full(n, 0.05 * height)), (hexr, np.full(n, 0.05 * height))]
    else:
        rows += [(hexr, np.zeros(n))]
    rows += [(hexr, height - drop), (np.full(n, rc), np.full(n, height)), (np.full(n, 0.88 * rc), np.full(n, height)),
             (np.full(n, 0.55 * r), np.full(n, height))]
    R = np.stack([np.stack([q * np.cos(a), q * np.sin(a), z], 1) for q, z in rows])
    w = np.zeros((*R.shape[:2], 3))
    k = len(rows)
    w[k - 4, :, 0] = np.clip(1 - np.abs(np.abs(f) - math.pi / 6) / 0.12, 0, 1)
    w[k - 5, :, 0] = w[k - 4, :, 0]
    w[k - 3, :, 0] = 0.6
    return _shell(R, w, ends=[(0, 0, 0), (0, 0, height)], look=look, sharp=24.0)


def thread(d: float, z0: float, z1: float, look: int = FITTING, pitch: float = 0.0, n: int = 28, most: int = 400) -> Piece:
    """A threaded rod ``d`` round z from ``z0`` up to ``z1``: a real helix, its end broken."""
    p = pitch or max(0.0012, 0.122 * d)
    turns = (z1 - z0) / p
    if turns > most / 4:
        p *= turns * 4 / most
    k = max(4, int(round((z1 - z0) / p * 4)))
    z = np.linspace(z0, z1, k + 1)
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    f = (z[:, None] / p - a[None] / (2 * math.pi)) % 1.0
    r = d / 2 - 0.55 * p * (1 - np.abs(2 * f - 1)) ** 0.9
    r = np.minimum(r, d / 2 - np.maximum(0, z[:, None] - (z1 - 0.7 * p)) * 0.8)
    R = np.stack([r * np.cos(a), r * np.sin(a), np.repeat(z[:, None], n, 1)], 2)
    w = np.zeros((*r.shape, 3))
    w[:, :, 2] = 0.45                                                # (grease in the grooves)
    return _shell(R, w, ends=[(0, 0, z0), (0, 0, z1)], look=look, sharp=75.0)


def washer(d: float) -> Piece:
    h = 0.16 * d
    return turned([(0, 0), (1.0 * d, 0), (1.0 * d, h), (0, h)], 48 if d > 0.008 else 32, r=0.12 * h, k=1, support=0.0)


def bolted(d: float, at, axis, nut: bool = False, out: float = 0.0) -> list:
    """What one sees of a bolt ``d`` on a face at ``at`` looking along ``axis``: washer and head, or (``nut``) washer, nut
    and the end of the thread. ``out``: how high the old head was, if it must not stand out further."""
    h = (0.80 if nut else 0.62) * d
    k = 1.0 if not out else min(1.0, out / (h + 0.16 * d + (0.28 * d if nut else 0)))
    M = _to(axis, at) @ np.diag([1, 1, k, 1.0]) @ SH.rot((0, 0, 1), 0.37 * (1 + 7.1 * float(np.sum(np.asarray(at, float)))))
    rows = [washer(d), hexhead(1.5 * d, h, both=nut).moved(SH._at(0, 0, 0.158 * d))]
    if nut:
        rows.append(thread(0.97 * d, 0.1 * d, 0.158 * d + h + 0.28 * d, n=20))
    return [p.moved(M) for p in rows]


def socket_screw(d: float, at, axis) -> list:
    """A socket cap screw's head on a face: knurled, with its hexagon hole."""
    n = 72 if d > 0.007 else 36                                      # (its knurl is seen from M8 up)

    def knurl(a, r, z):
        return np.where((r > 0.70 * d) & (z > 0.1 * d) & (z < 0.85 * d), r * (1 - 0.022 * (np.cos(a * 24) > 0)), r)
    m = turned([(0, 0), (0.75 * d, 0), (0.75 * d, d), (0.42 * d, d), (0.42 * d, 0.45 * d), (0, 0.45 * d)], n, FITTING, 0.05 * d, 2 if n > 36 else 1, 0.0, shape=knurl if n > 36 else None)
    v = m.V
    q = np.hypot(v[:, 0], v[:, 1])
    a = np.arctan2(v[:, 1], v[:, 0])
    f = (a + math.pi / 6) % (math.pi / 3) - math.pi / 6
    on = np.abs(q - 0.42 * d) < 0.055 * d
    v[on, :2] *= (0.90 / np.cos(f[on]))[:, None]
    m.wear[(v[:, 2] < 0.6 * d) & (q < 0.5 * d), 2] = 1.0
    return [m.moved(_to(axis, at))]


# ---------------------------------------------------------------------------------------------------------------------
# welds, plates with letters

def weld(ends, leg: float, out, most: int = 90) -> Piece:
    """A weld between points, its ripples drawn by the look (``gear_hardware.bead``)."""
    m = HW.bead(ends, leg, False, HW.NEAR, out, most)
    p = Piece(m.verts, m.tris, None, None, WELD, m.attrs["weld"], 60.0)
    p.wear[:, 2] = 0.35
    return p


def ring_weld(m: SH.Mesh) -> Piece:
    p = Piece(m.verts, m.tris, None, None, WELD, m.attrs["weld"], 60.0)
    p.wear[:, 2] = 0.35
    return p


def spatter(places, normal, seed: int, size: float = 0.0011) -> list:
    """The little balls a weld throws beside it, half in the plate, under the paint."""
    rng = np.random.default_rng(seed)
    out = []
    P = np.asarray(places, float)
    a = np.linspace(0, 2 * math.pi, 7, endpoint=False)
    M0 = _to(normal, (0, 0, 0))
    for p in P:
        r = size * float(rng.uniform(0.35, 1.0)) ** 1.4
        rows = [(1.0, -0.3), (0.95, 0.35), (0.55, 0.85)]
        R = np.stack([np.stack([q * np.cos(a) * r, q * np.sin(a) * r, np.full(7, z * r)], 1) for q, z in rows])
        out.append(_shell(R, np.zeros((3, 7, 3)), ends=[(0, 0, -0.3 * r), (0, 0, r)], sharp=80.0).moved(SH._at(*p) @ M0))
    return out


def _manifold():
    try:
        import manifold3d
        return manifold3d
    except Exception:  # noqa: BLE001 – without it the letters lie on the plate instead of in it
        return None


def _strokes(text: str, height: float, bold: float = 0.42):
    """A text's strokes as a 2D shape (``manifold3d.CrossSection``), its middle at 0, round ends."""
    mf = _manifold()
    u, x0, rows = height / 6.0, 0.0, []
    for ch in str(text):
        for st in HW._STROKES.get(ch, HW._STROKES.get(ch.upper(), ())):
            rows.append(np.array([[float(v) for v in q.split(",")] for q in st.split()]) + [x0, -3.0])
        x0 += 2.6 if ch in " .,:" else 5.6
    mid, w = (x0 - 1.6) / 2, bold * u
    a = np.linspace(0, 2 * math.pi, 14, endpoint=False)
    dot = np.stack([np.cos(a), np.sin(a)], 1) * w
    got = []
    for p in rows:
        p = (p - [mid, 0]) * u
        if len(p) > 2:                                               # its corners round, as a pen draws them
            p = rounded(p, 0.75 * u, 4, bool(np.allclose(p[0], p[-1])), 0.0)[0] if not np.allclose(p[0], p[-1]) else \
                np.vstack([(c := rounded(p[:-1], 0.75 * u, 4, True, 0.0)[0]), c[:1]])
        for s, e in zip(p[:-1], p[1:]):
            got.append(mf.CrossSection.hull_points(np.vstack([dot + s, dot + e])))
    return mf.CrossSection.batch_boolean(got, mf.OpType.Add) if got else None


def _of_manifold(M, look_of) -> Piece:
    """A ``Manifold`` (x right, y up, z towards the reader) as a piece in the x-z plane that looks to -y."""
    g = M.to_mesh()
    V, T = np.array(g.vert_properties)[:, :3].astype(float), np.array(g.tri_verts).astype(np.int64)
    W = np.column_stack([V[:, 0], -V[:, 2], V[:, 1]])
    return Piece(W, T, None, None, look_of(V[T]), None, 30.0)


@lru_cache(maxsize=64)
def _painted(text: str, height: float, proud: float):
    s = _strokes(text, height)
    if s is None:
        return None
    return _of_manifold(s.simplify(1e-5).extrude(proud + 0.0004).translate((0, 0, -0.0004)), lambda t: np.full(len(t), INK, np.int8))


def painted(text: str, height: float, proud: float = 0.00025) -> list:
    """Letters painted through a stencil: a skin of paint on the paint, looking to -y."""
    if _manifold() is None:
        m = HW.letters(text, height, proud)
        return [] if m is None else [of(m)]
    p = _painted(str(text), round(float(height), 6), proud)
    return [] if p is None else [p.moved(np.eye(4))]


@lru_cache(maxsize=64)
def _load_plate(lines: tuple, width: float):
    mf = _manifold()
    rows = max(1, len(lines))
    h, t = width * (0.24 + 0.22 * rows), 0.02 * width
    o, _e = rounded([(width / 2, h / 2), (-width / 2, h / 2), (-width / 2, -h / 2), (width / 2, -h / 2)], 0.05 * width, 8, True, 0.0)
    out = []
    if mf is None:
        m = HW.load_plate(list(lines), width)
        return [of(m)], (width, t, h)
    body = mf.CrossSection([o]).extrude(t - 0.12 * t) + mf.CrossSection([o]).offset(-0.12 * t, mf.JoinType.Round).extrude(t)
    deep = max(0.00022, 0.16 * t)
    cuts = []
    for i, tx in enumerate(lines):
        s = _strokes(tx, 0.13 * width, 0.40)
        if s is None:
            continue
        b = s.bounds()
        f = min(1.0, 0.80 * width / (b[2] - b[0]))
        cuts.append(s.scale((f, 1.0)).translate((0.0, (0.5 * (rows - 1) - i) * 0.21 * width)))
    frame = mf.CrossSection([o]).offset(-0.030 * width, mf.JoinType.Round)
    cuts.append(frame - frame.offset(-0.007 * width, mf.JoinType.Round))
    for x in (-1, 1):                                                # (the line round it stops at the rivets)
        for z in (-1, 1):
            cuts[-1] = cuts[-1] - mf.CrossSection.circle(0.050 * width, 32).translate((x * 0.45 * width, z * (h / 2 - 0.05 * width)))
    cut = mf.CrossSection.batch_boolean(cuts, mf.OpType.Add).simplify(0.00004 * width / 0.1)
    body = body - cut.extrude(t).translate((0, 0, t - deep))

    def look(P):
        low = P[:, :, 2].max(1) < t - 0.5 * deep
        flat = np.ptp(P[:, :, 2], axis=1) < 1e-7
        return np.where(low & flat & (P[:, :, 2].min(1) > t - 1.5 * deep), INK, PLATE).astype(np.int8)
    out.append(_of_manifold(body, look))
    for x in (-1, 1):                                                # blind rivets: a flat dome with the broken nail in it
        for z in (-1, 1):
            r = 0.026 * width
            p = [(0, 0), (r, 0), (r, 0.25 * r), (0.85 * r, 0.50 * r), (0.55 * r, 0.68 * r), (0.38 * r, 0.70 * r), (0.36 * r, 0.42 * r), (0, 0.46 * r)]
            out.append(turned(p, 32, FITTING, 0.03 * r, 1, 0.0, _to((0, -1, 0), (x * 0.45 * width, -t, z * (h / 2 - 0.05 * width)))))
    return out, (width, t, h)


def load_plate(lines, width: float) -> list:
    """The rated-load plate as pieces: engraved, its letters filled black, a line round it, four rivets (its back at y 0)."""
    lines = (lines,) if isinstance(lines, str) else tuple(lines)
    rows, _size = _load_plate(lines, round(float(width), 6))
    return [p.moved(np.eye(4)) for p in rows]


# ---------------------------------------------------------------------------------------------------------------------
# beams and frames

def _around(places, near=(0.004, 0.012, 0.03)) -> list:
    return [p + q * s for p in places for q in near for s in (-1, 1)]


def h_beam(s: GB.Section, length: float, at=(), step: float = 0.03) -> Piece:
    """A rolled (or welded) H section along x with its real radii, points close together at the places ``at``."""
    h, b, tf, w = s.h, s.b, s.tf, s.tw / 2
    z1 = -h / 2 + tf
    tip = min(0.0022, 0.25 * tf) if s.r > 0 else min(0.0012, 0.15 * tf)
    right = [(b / 2, -h / 2), (b / 2, z1), (w, z1), (w, -z1), (b / 2, -z1), (b / 2, h / 2)]
    rad = [tip, tip, max(s.r, 0.0015), max(s.r, 0.0015), tip, tip]
    P = [(0.0, -h / 2)] + right + [(0.0, h / 2)]
    half, e = rounded(P, [0] + rad + [0], 5, False, 0.008, max(step, 0.1 * h))
    O = np.vstack([half, half[-2:0:-1] * [-1, 1]])
    E = np.r_[e, e[-2:0:-1]]
    x = np.linspace(-length / 2, length / 2, max(3, int(length / step) + 1))
    more = np.array([q for q in _around(at) if abs(q) < length / 2 - 0.002] or [0.0])
    x = np.sort(np.r_[x, more])
    x = x[np.r_[True, np.diff(x) > 0.0015]]
    x[-1] = length / 2
    R, wear = strip(O, 0, 0, E, x)
    n, k = len(O), len(half)
    V = R.reshape(-1, 3)
    T = HW._grid(len(x), n, False)
    i = np.arange(k - 1)
    left = (n - np.arange(k)) % n                                    # the mirror of each point of the right half
    cap = np.vstack([np.stack([i, i + 1, left[i + 1]], 1), np.stack([i, left[i + 1], left[i]], 1)])
    cap = cap[(cap[:, 0] != cap[:, 1]) & (cap[:, 1] != cap[:, 2]) & (cap[:, 0] != cap[:, 2])]
    q = V[T[0]]
    if np.cross(q[1] - q[0], q[2] - q[0]) @ (q.mean(0) * [0, 1, 1]) < 0:
        T = T[:, ::-1]
    # the caps the other way round than the sides at their shared edges
    side = {(int(a), int(c)) for t in T[: 2 * n] for a, c in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0]))}
    if (0, 1) in side:
        cap = cap[:, ::-1]
    T = np.vstack([T, cap, cap[:, ::-1] + (len(x) - 1) * n])
    return Piece(V, T, wear.reshape(-1, 3), None, BODY)


def padeye(s: float, eye: float, half: float, seed: int, plain: bool = False) -> list:
    """``gear_beams.padeye`` for a close shot: plate, cheek plates, their welds, the hole worn by its shackle's pin."""
    hole, R, t, leg = 0.682 * s, 2.4 * s, 1.3 * s, 0.34 * s
    half = half or GB.foot_half(s, eye)
    o = HW._lug_outline(R, eye, half, HW.NEAR)
    sink = 0.02 * s
    o = np.where((o[:, 1] < -eye + 1e-9)[:, None], o - [0, sink], o)
    M = SH._at(0, 0, eye)
    edge = 0.09 * s
    out = [plate(o, t, hole, edge, 0.0, step=0.35 * s, rub_hole=1.0, rings=(0.3 * s, 0.9 * s)).moved(M)]
    a = np.linspace(0, 2 * math.pi, 40 if plain else 64, endpoint=False)
    c = np.stack([np.cos(a), np.sin(a)], 1)
    ck, ct = 1.55 * s, 0.6 * s
    for y in (-1, 1):
        out.append(plate(c * ck, ct + 0.02 * s, hole, 0.08 * s, step=1.0, rub_hole=1.0, rings=(0.2 * s, 0.45 * s)).moved(
            SH._at(0, y * (t + ct - 0.02 * s) / 2, eye)))
        ring = np.stack([c[:, 0] * ck, np.full(len(c), y * t / 2), eye + c[:, 1] * ck], 1)
        out.append(ring_weld(HW._fillet(ring, np.tile([0.0, y, 0.0], (len(c), 1)), np.column_stack([c[:, 0], 0 * a, c[:, 1]]), 0.85 * leg, True, HW.NEAR)))
    # its foot's weld, in finer steps than the near form's
    out.append(ring_weld(_fine(HW._foot_weld, half, t, leg, edge, HW._lean(o))))
    if not plain:
        rng = np.random.default_rng(seed)
        k = 26
        x, q = rng.uniform(-1.2 * half, 1.2 * half, k), rng.choice([-1.0, 1.0], k)
        d = t / 2 + leg * (1.35 + 1.6 * rng.random(k) ** 2)
        out += spatter(np.column_stack([x, q * d, np.zeros(k)]), (0, 0, 1), seed, 0.05 * s)
    # the bow of the shackle rubs the plate's round top and the cheeks' lower half
    rub = [((0, y * (t / 2 + ct), eye + 0.9 * s), 1.1 * s, 0.75) for y in (-1, 1)] + [((0, 0, eye + R), 1.0 * s, 0.85)]
    for p in out[:1] + [q for q in out if q.look[0] == BODY]:
        for at, r, much in rub:
            p.worn(rub=much * HW._ease(1.6 - np.linalg.norm(p.V - np.asarray(at), axis=1) / r))
    return out


def _fine(make, half, t, leg, edge, lean) -> SH.Mesh:
    """The foot's weld with a section every 0.8 leg."""
    was = HW._foot_weld(half, t, 0.0, leg, HW.NEAR, edge, lean)
    k = 6                                                            # (a section: 5 points and its back)
    n = (len(was.verts) - (0 if len(was.verts) % k == 0 else 2)) // k
    P = was.verts[: n * k].reshape(n, k, 3)
    back = P[:, 5]
    d = np.linalg.norm(np.diff(np.vstack([back, back[:1]]), axis=0), axis=1)
    u = np.r_[0, np.cumsum(d)]
    x = np.arange(0, u[-1], 0.9 * leg)
    x = np.unique(np.round(np.r_[x, u[:-1]], 7))
    x = x[np.r_[True, np.diff(x) > 0.25 * leg]]
    wob = 1 + 0.05 * np.sin(x / leg * 1.9 + 1) + 0.035 * np.sin(x / leg * 4.3)
    rows = np.stack([np.stack([np.interp(x, u, np.r_[P[:, i, j], P[0, i, j]]) for j in range(3)], 1) for i in range(k)], 1)
    mid = rows[:, 5:6]
    rows[:, 1:4] = mid + (rows[:, 1:4] - mid) * wob[:, None, None]
    m = HW.loft(rows, True, look=WELD)
    pitch = min(max(0.35 * leg, 0.0014), 0.004)
    many = max(1, round(u[-1] / pitch)) * HW.RIPPLE
    v = np.r_[np.linspace(0, 1, 5), 0.5]
    ring = m.tris // k
    uu = (x / u[-1] * many)[ring]
    uu[(ring == 0) & (ring == len(x) - 1).any(1)[:, None]] = many
    m.attrs["weld"] = np.stack([uu, v[m.tris % k]], 2).reshape(-1, 2)
    return m


def _stiffener(s: GB.Section, side: int, t: float, welds: bool, step: float) -> list:
    w = (s.b - s.tw) / 2 - 0.02 * s.b
    h = s.h - 2 * s.tf + 0.002
    c = min(max(1.15 * s.r, 0.12 * w), 0.4 * w)
    y = side * (s.tw / 2 + w / 2 - 0.0005)
    o = np.array([(w / 2, h / 2), (-w / 2 + c, h / 2), (-w / 2, h / 2 - c), (-w / 2, -h / 2 + c), (-w / 2 + c, -h / 2), (w / 2, -h / 2)])
    o = o if side > 0 else o[::-1] * [-1, 1]
    out = [plate(o, t, 0.0, min(0.0012, 0.2 * t), step=step, rings=(0.008,)).moved(GB._across(0, y))]
    if welds:
        leg, zf = max(0.004, 0.5 * t), s.h / 2 - s.tf
        for k in (-1, 1):
            xk = k * t / 2
            out.append(weld([(xk, side * s.tw / 2, -zf + c), (xk, side * s.tw / 2, zf - c)], leg, (k, side, 0), 40))
            for q in (-1, 1):
                out.append(weld([(xk, side * (s.tw / 2 + c), q * zf), (xk, side * (s.b / 2 - 0.03 * s.b), q * zf)], leg, (k, 0, -q), 24))
    return out


def _stripes(length: float, height: float, pitch: float) -> list:
    m = HW.stripes(length, height, pitch, 0.00025)
    return [of(m)] if len(m.tris) else []


def _end(s: GB.Section, k: int) -> list:
    t = max(0.008, 0.045 * s.h)
    edge = max(0.004, 0.025 * s.h)
    w, h = s.b + 2 * edge, s.h + 2 * edge
    o = [(w / 2, h / 2), (-w / 2, h / 2), (-w / 2, -h / 2), (w / 2, -h / 2)]
    out = [plate(o, t, 0.0, min(0.0018, 0.2 * t), min(0.008, 0.1 * min(w, h)), step=0.025).moved(GB._across(k * (t / 2 - 0.0005)))]
    face = k * (t - 0.0005)
    M = GB._across(face) if k > 0 else SH.rot((0, 0, 1), -math.pi / 2, (face, 0, 0))
    out += [p.moved(M) for p in _stripes(0.94 * w, 0.94 * h, 0.55 * h)]
    leg, zf = max(0.004, 0.4 * t), s.h / 2 - s.tf - s.r
    for side in (-1, 1):
        out.append(weld([(0, side * s.tw / 2, -zf), (0, side * s.tw / 2, zf)], leg, (-k, side, 0), 60))
        out.append(weld([(0, -s.b / 2, side * s.h / 2), (0, s.b / 2, side * s.h / 2)], min(leg, edge), (-k, 0, side), 60))
    return out


def _cross_ends(c: GB.Section, length: float, s: GB.Section) -> list:
    out = []
    t = 0.8 * c.tf + 0.004
    d = min(0.030, max(0.010, 0.11 * c.b))
    h = min(s.h, c.h if c.h > 0.9 * s.h else c.h + 0.3 * c.b)
    w = 1.06 * c.b
    o = [(w / 2, h / 2), (-w / 2, h / 2), (-w / 2, -h / 2), (w / 2, -h / 2)]
    for k in (-1, 1):
        x = k * length / 2
        out.append(plate(o, t, 0.0, min(0.0015, 0.2 * t), min(0.008, 0.1 * min(w, h)), step=0.03).moved(GB._across(x - k * (t / 2 - 0.0001))))
        inner = x - k * (t - 0.0001)
        zs = [q * (c.h / 2 - c.tf - 1.6 * d) for q in (-1, 1)]
        zs = zs if zs[1] >= 0.9 * d else [0.0]
        for y in (-1, 1):
            for z in zs:
                out += bolted(d, (inner, y * (c.tw / 2 + 0.55 * (c.b - c.tw) / 2), z), (-k, 0, 0), out=0.62 * d + 0.16 * d)
        leg, zf = max(0.004, 0.45 * c.tf), c.h / 2 - c.tf - c.r
        for side in (-1, 1):
            out.append(weld([(inner, side * c.tw / 2, -zf), (inner, side * c.tw / 2, zf)], leg, (-k, side, 0), 30))
            if h > c.h + 2.2 * leg:
                out.append(weld([(inner, -c.b / 2, side * c.h / 2), (inner, c.b / 2, side * c.h / 2)], leg, (-k, 0, side), 40))
    return out


def _words(b: GB.Beam, wll_t: float, span: str, sides, plated: bool) -> list:
    """The letters and the plate where ``gear_beams._words`` puts them."""
    s = b.section
    left, right = (b.length / 2 if at is None else at[0] - 0.02 for at in GB._striped(b))
    x = np.array([-left, *b.stops, right])
    k = int(np.argmax(np.diff(x) - 1e-6 * np.abs(x[:-1] + x[1:])))
    room, mid = 0.9 * (x[k + 1] - x[k]), (x[k] + x[k + 1]) / 2
    clear = s.h - 2 * s.tf - 2 * s.r
    text = f"WLL {wll_t:g} t"
    big = min(0.6 * clear, 0.24)
    near = HW.letters(text, big, 0.0012)
    pw = min(1.25 * clear, 0.30, 0.3 * room)
    wide = float(np.ptp(near.verts[:, 0]))
    f = min(1.0, room / max(wide + 1.45 * pw, 1e-9))
    if f < 0.25 or clear < 0.03:
        return []
    out = []
    for side in sides:
        M = SH.rot((0, 0, 1), 0.0 if side < 0 else math.pi, (mid, side * s.tw / 2, 0))
        out += [p.moved(M @ SH._at(-0.5 * f * 1.45 * pw, 0, 0) @ np.diag([f, 1, f, 1])) for p in painted(text, big)]
        if plated and side == sides[0]:
            out += [p.moved(M @ SH._at(0.5 * f * (wide + 0.45 * pw), 0, 0)) for p in load_plate([text, span], f * pw)]
    return out


def spreader(bottom, wll_t: float = 10.0, top=None, padeye_t: float | None = None, rated: bool = True) -> SH.Mesh:
    """``gear_beams.spreader`` for a close shot: the same beams, holes and named points."""
    q = GB.layout(bottom, wll_t, top, padeye_t)
    near = GB.spreader(bottom, wll_t, top, padeye_t, HW.FAR, rated)
    main = q.beams[0].section
    frame = len(q.beams) > 1
    plain = len(q.eyes) > 8
    long = sum(b.length for b in q.beams)
    step = max(0.03, long / 420)                                     # (a long frame's beams have their points further apart)
    x, y = np.ptp(np.array([p[:2] for p in GB._key(bottom) or ((-0.5, 0.0), (0.5, 0.0))], float), axis=0)
    span = f"{x:.3g} x {y:.3g} m" if frame else f"SPAN {math.hypot(x, y):.3g} m"
    crosses = [b for b in q.beams if b.kind == "cross"]
    pieces = []
    for i, b in enumerate(q.beams):
        s, mine, t = b.section, [], max(0.008, 0.4 * b.section.tf)
        at = [*b.stops, *(a for a, _g, _w in b.closed)]
        lines = []
        mine.append(h_beam(s, b.length, at, step))
        if b.kind == "cross":
            mine += _cross_ends(s, b.length, main)
            for a in b.stops:
                for side in (-1, 1):
                    mine += [p.moved(SH._at(a, 0, 0)) for p in _stiffener(s, side, t, False, 0.05)]
        else:
            out = (1, -1) if not frame else ((-1,) if i == 0 else (1,))
            for k in (-1, 1):
                mine += [p.moved(SH._at(k * b.length / 2, 0, 0)) for p in _end(s, k)]
                lines.append(((k * b.length / 2, 0, -s.h / 2 + s.tf), (k * b.length / 2, 0, s.h / 2 - s.tf), 0.05))
            for (a, side, wide), c in zip(b.closed, crosses):
                tp = 0.7 * c.section.tf + 0.004
                o = np.array([(1, 1), (-1, 1), (-1, -1), (1, -1)]) * [wide * 0.56, s.h / 2 - s.tf + 0.001]
                mine.append(plate(o, tp, 0.0, 0.0012, 0.004, step=0.04).moved(SH._at(a, side * (s.b / 2 - tp / 2 - 0.0002), 0)))
            for a in b.stops:
                for side in (-1, 1):
                    if any(side == g and abs(a - z) < (wide + t) for z, g, wide in b.closed):
                        continue
                    mine += [p.moved(SH._at(a, 0, 0)) for p in _stiffener(s, side, t, side in out, 0.04)]
                    lines.append(((a, side * s.tw / 2, -s.h / 2 + s.tf), (a, side * s.b / 2, -s.h / 2 + s.tf), 0.035))
            for k, at_ in zip((-1, 1), GB._striped(b)):
                if at_ is None:
                    continue
                for side in out:
                    M = SH.rot((0, 0, 1), 0.0 if side < 0 else math.pi, (k * (at_[0] + at_[1]) / 2, side * s.tw / 2, 0))
                    mine += [p.moved(M) for p in _stripes(at_[1] - at_[0], s.h - 2 * s.tf - 2 * s.r - 0.01, 0.55 * s.h)]
            if rated:
                mine += _words(b, wll_t, span, out[::-1] if not frame else out, i == 0)
        beam = mine[0]
        for a, c, reach in lines:                                    # dust lies in the corners of the lower flange
            a, c = np.asarray(a, float), np.asarray(c, float)
            u = np.clip((beam.V - a) @ (c - a) / max(float((c - a) @ (c - a)), 1e-12), 0, 1)
            beam.worn(dirt=0.8 * HW._ease(1 - np.linalg.norm(beam.V - a - u[:, None] * (c - a), axis=1) / reach))
        inner = (np.abs(beam.V[:, 1]) < s.tw / 2 + 1.5 * max(s.r, 0.006)) & (beam.V[:, 2] < -s.h / 2 + s.tf + 1.5 * max(s.r, 0.006)) & \
            (beam.V[:, 2] > -s.h / 2 + 0.5 * s.tf)
        beam.worn(dirt=0.7 * inner)
        under = beam.V[:, 2] < -s.h / 2 + 1e-6
        beam.worn(edge=0.30 * under)                                 # it is put down on timber and concrete
        pieces += [p.moved(b.M()) for p in mine]
    turn = SH.rot((1, 0, 0), math.pi)
    for i, (x, y, face, eye, way, half) in enumerate(q.eyes):
        M = SH._at(x, y, face) if way > 0 else SH._at(x, y, face) @ turn
        pieces += [p.moved(M) for p in padeye(q.scale, eye, half, 100 + i, plain)]
    return done(pieces, near.points)


# ---------------------------------------------------------------------------------------------------------------------
# hooks, chains, wire

def tube(points, r, n: int = 10, closed: bool = False, look: int = FITTING) -> Piece:
    """A round bar along any way of points (k, 3); ``r`` one or one per point."""
    P = np.asarray(points, float)
    k = len(P)
    t = np.roll(P, -1, 0) - np.roll(P, 1, 0) if closed else np.gradient(P, axis=0)
    t /= np.maximum(np.linalg.norm(t, axis=1), 1e-12)[:, None]
    u = np.cross(t[0], [0.0, 0.0, 1.0] if abs(t[0][2]) < 0.9 else [1.0, 0.0, 0.0])
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    R = np.empty((k, n, 3))
    r = np.broadcast_to(np.asarray(r, float), k)
    for i in range(k):                                               # (carried along: it does not twist)
        u = u - t[i] * (u @ t[i])
        u /= max(np.linalg.norm(u), 1e-12)
        R[i] = P[i] + r[i] * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * np.cross(t[i], u))
    return _shell(R, np.zeros((k, n, 3)), closed=closed, ends=None if closed else [P[0], P[-1]], look=look, sharp=50.0)


def _fine_row(rows, k: int) -> np.ndarray:
    return HW._spline(np.asarray(rows, float), k)


def hook_pieces(r: float, k: int = 6, n: int = 40, shank: bool = False) -> list:
    """``gear_hardware.hook`` (size ``r``, "eye_latch"), closer: the line the forging dies left round it, the bowl worn
    bright, a pressed latch with its spring on a pin. ``shank``: a block's hook, forged with a shoulder and a shank in place
    of the eye (from the eye's height up to 3.7 r)."""
    a, at = 1.16 * r, 0.23 * r
    q = _fine_row(HW._BODY, k)
    h = np.radians(q[:, 2])
    left = np.stack([-np.sin(h), np.cos(h)], 1)
    P = (q[:, :2] - left * q[:, 3:4] / 2) * a + [0, at]

    def forged(p: Piece, rings: int, m: int) -> Piece:               # the dies' line, ground off but still there
        V = p.V[: rings * m].reshape(rings, m, 3)
        mid = V.mean(1, keepdims=True)
        for j in (0, m // 2):
            d = V[:, j] - mid[:, 0]
            V[:, j] += d / np.maximum(np.linalg.norm(d, axis=1), 1e-9)[:, None] * 0.016 * r
        p.V[: rings * m] = V.reshape(-1, 3)
        p.wear.reshape(-1, 3)[: rings * m].reshape(rings, m, 3)[:, (0, m // 2), 0] = 0.55
        return p
    body = forged(bar(P, q[:, 3] / 2 * a, q[:, 4] / 2 * a, 2.35, n, wide_out=q[:, 5] / 2 * a, ends=(0.0, 0.05 * a), look=CAST, sharp=60.0), len(P), n)
    d = np.linalg.norm(body.V - [0, 0, 0.45 * r], axis=1)
    inside = body.V[:, 2] < 0.62 * r
    body.worn(rub=HW._ease((0.80 * r - d) / (0.28 * r)) * inside)
    zt = 3.25 * r
    m = 72
    u = np.linspace(0, 2 * math.pi, m, endpoint=False) - math.pi / 2
    c = 0.17 * r
    R = 0.34 * r + c
    foot = HW._ease(1 - np.abs((u + math.pi / 2 + math.pi) % (2 * math.pi) - math.pi) / 0.9)
    eye = bar(np.stack([(R + 0.4 * c * foot) * np.cos(u), zt + (R + 0.4 * c * foot) * np.sin(u)], 1), c * (1 + 0.4 * foot),
              c * (1.05 + 0.25 * foot), 2.4, 28, closed=True, look=CAST, sharp=60.0)
    d = np.hypot(eye.V[:, 0], eye.V[:, 2] - zt)
    eye.worn(rub=0.9 * HW._ease((0.46 * r - d) / (0.10 * r)))
    z = np.array([2.08, 2.29, 2.44, 2.60, 2.72, 2.80]) * r
    neck = _fine_row(np.column_stack([z, np.array([.215, .249, .275, .335, .385, .36]) * r, np.array([.215, .249, .245, .235, .20, .13]) * r]), 4)
    if shank:                                                        # as wide as the eye was; the shank is turned from 3.56 r up
        p = np.array([(0, 2.05), (.215, 2.05), (.249, 2.29), (.29, 2.55), (.42, 2.86), (.53, 3.04), (.53, 3.34), (.43, 3.50), (.31, 3.56), (0, 3.56)]) * r
        neck_ = turned(p, 64, CAST, np.array([0, 0, .5, .6, .5, .12, .10, .08, .02, 0]) * r, 7, 0.0)
        out = [body, neck_, turned([(0, 3.5 * r), (.30 * r, 3.5 * r), (.30 * r, 3.75 * r), (0, 3.75 * r)], 64, STEEL, 0.0)]
    else:
        out = [body, eye, bar(np.stack([0 * neck[:, 0], neck[:, 0]], 1), neck[:, 1], neck[:, 2], 2.35, n, look=CAST, sharp=60.0)]
    # the latch: a channel of sheet, its cheeks, the pin riveted over, the spring round it
    p0, p1 = np.array([.20, 1.50]), np.array([.415, 1.045])
    d = (p1 - p0) / np.linalg.norm(p1 - p0)
    s = np.array([-d[1], d[0]])
    way = np.array([p0 - d * .02 + s * .10, p0 + d * .10 + s * .095, p0 + d * .30 + s * .04, p1, p1 + d * .07 - s * .015]) * a + [0, at]
    rows = _fine_row(np.column_stack([way, np.array([.30, .30, .25, .19, .16]) * a / 2]), 5)
    out.append(bar(rows[:, :2], 0.022 * a, rows[:, 2], 7.0, 24, look=FITTING))
    w = np.linspace(0, 2 * math.pi, 40, endpoint=False)
    o = np.stack([np.cos(w) * .115, np.sin(w) * .115], 1)
    o = o + d * np.clip(o @ d, 0, None)[:, None] * 1.1 + s * np.clip(o @ s, 0, None)[:, None] * 0.35
    x0, z0 = p0[0] * a, p0[1] * a + at
    for side in (-1, 1):
        out.append(plate(o * a, 0.035 * a, 0, 0.008 * a, look=FITTING, cut=False, rings=(0.02 * a,), step=0.05 * a, k=2).moved(SH._at(x0, side * 0.238 * a, z0)))
        turns = np.linspace(0, 3.2 * 2 * math.pi, 58)
        wire = np.stack([.066 * a * np.cos(turns), side * (0.150 + 0.018 * turns / math.pi) * a, .066 * a * np.sin(turns)], 1)
        out.append(tube(wire + [x0, 0, z0], 0.0115 * a, 7, look=STEEL))
    out.append(turned([(0, -.285 * a), (.055 * a, -.285 * a), (.050 * a, -.262 * a), (.042 * a, -.256 * a), (.042 * a, .256 * a), (.050 * a, .262 * a),
                       (.055 * a, .285 * a), (0, .285 * a)], 28, STEEL, 0.008 * a, support=0.0, M=_to((0, 1, 0), (x0, 0, z0))))
    return out


@lru_cache(maxsize=16)
def _link(d: float, far: bool) -> tuple:
    """A load chain's link as ``lifting_shapes.chain_link`` has it (pitch 3 d), with its weld's low, uneven collar."""
    o = SH.chain_link(d)
    size = np.ptp(np.asarray(o.verts), axis=0)
    L, W = float(size[2]) - 2 * d, float(max(size[0], size[1])) - 2 * d
    na, n = (10, 12) if far else (18, 18)
    rc = (W + d) / 2
    h = max(0.0, L + d - 2 * rc) / 2
    a = np.linspace(0, math.pi, na + 1)
    top = np.stack([rc * np.cos(a), h + rc * np.sin(a)], 1)
    z = np.array([0.34, 0.24, 0.13, 0.05, -0.05, -0.13, -0.24, -0.34]) * d
    k = np.array([1.0, 1.02, 1.12, 1.17, 1.15, 1.11, 1.02, 1.0])
    P = np.vstack([top, np.stack([np.full(8, -rc), z], 1), -top])
    t = np.concatenate([np.ones(na + 1), k, np.ones(na + 1)]) * d / 2
    p = bar(P, t, t, n=n, closed=True, phase=math.pi / n, look=CHAIN, sharp=70.0)
    if size[1] > size[0]:
        p = p.moved(SH.rot((0, 0, 1), math.pi / 2))
    # where link lies in link: the inside of both bends
    q = np.abs(p.V[:, 2])
    at = np.stack([p.V[:, 0], p.V[:, 1], q - L / 2 - 0.15 * d], 1)
    p.worn(rub=HW._ease(1.35 - np.linalg.norm(at, axis=1) / (0.62 * d)), dirt=0.45)
    w = np.abs(p.V[:, 2]) < 0.30 * d
    p.wear[w & (p.V.sum(1) < 0), 0] = 0.7
    return p.V, p.T, p.wear


def chain_link(d: float, far: bool = False) -> Piece:
    V, T, w = _link(round(float(d), 6), far)
    return Piece(V, T, w.copy(), None, CHAIN, None, 70.0)


def links(points, d: float, start: int = 0, far: bool = False) -> list:
    """Chain links along a way of points (``gear_beams._links``), each lying a little its own way."""
    P = np.asarray(points, float)
    s = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    p, out = chain_link(d, far), []
    for i in range(max(1, int(s[-1] / (3 * d)))):
        a, b = (np.array([np.interp(q * 3 * d, s, P[:, k]) for k in range(3)]) for q in (i, i + 1))
        z = (b - a) / max(np.linalg.norm(b - a), 1e-9)
        out.append(p.moved(_to(z, (a + b) / 2) @ SH.rot((0, 0, 1), math.pi / 2 * ((i + start) % 2) + 0.10 * math.sin(2.4 * i))))
    return out


def chain(points, d: float) -> SH.Mesh:
    return done(links(points, d), {})


# ---------------------------------------------------------------------------------------------------------------------
# wheels, covers, cloth

def wheel(r: float, w: float, groove: float, pockets: int = 0, look: int = FITTING, n: int = 0) -> Piece:
    """``gear_beams._wheel``, closer; ``pockets``: a chain wheel's, one per link that lies flat in it."""
    g = groove * r
    p = [(0, -0.62 * w), (0.30 * r, -0.62 * w), (0.30 * r, -0.36 * w), (0.74 * r, -0.36 * w), (0.80 * r, -w / 2), (0.98 * r, -w / 2), (r, -0.42 * w)]
    a = np.linspace(-1, 1, 13)
    p += [(r - g * math.sqrt(max(0.0, 1 - (0.42 * x / 0.42) ** 2)) - 0.0 * r, 0.42 * w * x) for x in a[1:-1]]
    p += [(r, 0.42 * w), (0.98 * r, w / 2), (0.80 * r, w / 2), (0.74 * r, 0.36 * w), (0.30 * r, 0.36 * w), (0.30 * r, 0.62 * w), (0, 0.62 * w)]

    def cut(ang, rad, z):
        f = np.cos(pockets * ang)
        deep = HW._ease((f + 0.35) / 0.7) * HW._ease((rad - (r - 1.3 * g)) / (0.5 * g)) * (np.abs(z) < 0.36 * w)
        return rad - 0.75 * g * deep
    return turned(p, n or (96 if not pockets else 12 * pockets), look, 0.008 * r, 2, 0.02 * r, shape=cut if pockets else None,
                  rub=lambda rad, z: 0.9 * (np.abs(z) < 0.40 * w) * (rad > r - 1.9 * g) * (rad < r + 1e-6)).worn(dirt=0.25)


def _y(at=(0.0, 0.0, 0.0), sign: int = 1) -> np.ndarray:
    return HW.along((0, sign, 0), at)


def block(size, holes, corner: float, r: float, look: int = CAST) -> Piece:
    """A block (x, y, z), its middle at 0, with oblong ways through it along z: [(x, y, wide, deep)]."""
    mf = _manifold()
    sx, sy, sz = size
    o = np.array([(sx / 2, sy / 2), (-sx / 2, sy / 2), (-sx / 2, -sy / 2), (sx / 2, -sy / 2)])
    if mf is None:
        return of(SH.box((0, 0, 0), size), 0.0, look)
    c = mf.CrossSection([rounded(o, corner, 6, True, 0.0)[0]])
    for x, y, w, d in holes:
        e = min(w, d) / 2
        q = [(x + w / 2, y + d / 2), (x - w / 2, y + d / 2), (x - w / 2, y - d / 2), (x + w / 2, y - d / 2)]
        c = c - mf.CrossSection([rounded(q, 0.98 * e, 8, True, 0.0)[0]])
    J = mf.JoinType.Round
    m = c.offset(-r, J).extrude(sz)
    for f in (0.3, 0.7, 1.0):
        g = r * math.sin(f * math.pi / 2)
        k = r * (1 - math.cos(f * math.pi / 2))
        m = m + c.offset(-(r - g), J).simplify(1e-6).extrude(sz - 2 * k).translate((0, 0, k))
    g = m.translate((0, 0, -sz / 2)).to_mesh()
    p = Piece(np.array(g.vert_properties)[:, :3], np.array(g.tri_verts), None, None, look, None, 42.0)
    p.worn(edge=0.5 * (np.abs(np.abs(p.V[:, 2]) - sz / 2) < r))
    return p


def bag(w: float, d: float, h: float, t: float, seed: int) -> list:
    """``gear_beams._bag``, closer: coated cloth with folds, a hem sewn over a wire, its stitches."""
    n = 96
    rng = np.random.default_rng(seed)
    o = HW._rounded(1.0, d / w, 0.28 * min(1.0, d / w), 9)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([o, o[:1]]), axis=0), axis=1))]
    u = np.linspace(0, s[-1], n, endpoint=False)
    O = np.stack([np.interp(u, s, np.r_[o[:, i], o[:1, i]]) for i in (0, 1)], 1) * w
    out_ = O / np.linalg.norm(O, axis=1)[:, None]
    ang = np.linspace(0, 2 * math.pi, n, endpoint=False)
    rows = [(-1.0, .66), (-.93, .82), (-.80, .90), (-.62, .955), (-.45, .99), (-.28, 1.0), (-.12, 1.0)]
    q = _fine_row(rows, 7)

    def folds(z):                                                    # it hangs heavy: pleats from the corners, a belly
        v = sum(k * np.sin(m * ang + f + 2.2 * z) for m, k, f in zip((3, 5, 8, 13), (0.35, 0.30, 0.22, 0.12), rng_f))
        crease = np.exp(-((z + 0.30 + 0.05 * np.sin(2 * ang + rng_f[1])) / 0.035) ** 2) + 0.8 * np.exp(-((z + 0.62 + 0.07 * np.sin(ang + rng_f[2])) / 0.045) ** 2)
        return 0.040 * w * v * HW._ease(-z / 0.35) * HW._ease((1.05 + z) / 0.2) - 0.022 * w * crease * (0.6 + 0.4 * np.sin(3 * ang + rng_f[0]))
    rng_f = rng.uniform(0, 6.28, 4)
    R = [np.column_stack([O * f + out_ * folds(z)[:, None], np.full(n, z * h)]) for z, f in q]
    hem = [(-.118, 1.045), (-.104, 1.062), (-.055, 1.060), (-.012, 1.058), (.0, 1.050), (.008, 1.030), (.004, 1.012), (-.02, 1.0)]
    R += [np.column_stack([O * f, np.full(n, z * h)]) for z, f in hem]
    R += [np.column_stack([O * f - out_ * t + out_ * folds(z)[:, None], np.full(n, z * h)]) for z, f in q[::-1][2:]]
    R = np.array(R)
    p = _shell(R, np.zeros((*R.shape[:2], 3)), look=CLOTH, sharp=80.0, ends=[(0, 0, -1.01 * h), (0, 0, -1.0 * h + 1.5 * t)])
    p.worn(edge=0.5 * (p.V[:, 2] > -0.02 * h))
    out = [p]
    for z in (-0.028, -0.092):                                       # two rows of stitches
        for i in range(0, n, 2):
            a, b = O[i] * 1.0605, O[(i + 1) % n] * 1.0605
            c = [(*(a + (b - a) * f), z * h) for f in (0.15, 0.4, 0.6, 0.85)]
            out.append(tube(np.array(c) + np.array([(0, 0, 0), *2 * [(*(out_[i] * 0.0003), 0)], (0, 0, 0)]), 0.00042, 5, look=YARN))
    return out


# ---------------------------------------------------------------------------------------------------------------------
# hoists

def hoist(headroom: float, wll_t: float, kind: str = "chain_hoist", rated: bool = True) -> SH.Mesh:
    """``gear_beams.hoist`` for a close shot: the same housing, wheels, hook and named points."""
    lever = kind == "lever_hoist"
    falls = GB.falls_of(wll_t, kind)
    q = wll_t / falls
    D = 0.158 * q ** 0.25 if lever else 0.145 * q ** 0.30
    r = GB.hook_size(wll_t)
    ch = 0.0062 * q ** 0.44
    zp = -3.02 * r
    zc = min(zp - 0.62 * r - 0.30 * D, -0.30 * headroom)
    gap = max(0.075 * D, 0.62 * r)
    t = max(0.004, 0.035 * D)
    wide = 0.20 * D * max(0, falls // 2 - 1)
    P = []
    top = SH.rot((1, 0, 0), math.pi, (0, 0, GB.SEAT * r))
    P += [p.moved(top) for p in hook_pieces(r)]
    out = GB._hull(np.vstack([GB._ring(0.80 * r, 60, (0, zp - zc)), GB._ring(0.46 * D, 72, (-wide, 0)), GB._ring(0.46 * D, 72, (wide, 0))]))
    for s in (-1, 1):
        P.append(plate(out, t, 0.0, 0.16 * t, step=0.02).moved(SH._at(0, s * (gap + t / 2), zc)))
    e = gap + t
    pin = 0.30 * r
    P.append(turned([(0, -e - 0.12 * r), (pin, -e - 0.12 * r), (pin, e + 0.12 * r), (0, e + 0.12 * r)], 48, STEEL, 0.04 * r, 3, M=_y((0, 0, zp))))
    for s in (-1, 1):                                                # the ring that keeps the pin in
        a = np.linspace(0.5, 2 * math.pi - 0.5, 34)
        P.append(tube(np.stack([1.07 * pin * np.cos(a), np.full(34, s * (e + 0.045 * r)), zp + 1.07 * pin * np.sin(a)], 1), 0.028 * r, 8, look=STEEL))
    for x in (-wide, wide) if wide > 0 else (0.0,):
        P.append(wheel(0.33 * D, 1.64 * gap, 0.16, 5, STEEL).moved(_y((x, 0, zc))))
    dz = 0.030 * D                                                   # distance bolts through both plates
    for a in np.radians((205.0, 335.0, 25.0, 155.0)):
        x, z = 0.40 * D * math.cos(a), 0.40 * D * math.sin(a)
        x += math.copysign(wide, x)
        P.append(turned([(0, -gap), (dz, -gap), (dz, gap), (0, gap)], 24, FITTING, 0.0004, M=_y((x, 0, zc + z))))
        for s in (-1, 1):
            on, x1, z1 = 0.030 * D if math.hypot(x, z) < 0.42 * D else 0.0, x, z
            if s < 0 and lever:
                on, x1, z1 = 0.17 * D, 0.89 * x, 0.89 * z
            P += bolted(0.052 * D, (x1, s * (e + on), zc + z1), (0, s, 0), out=0.060 * D)
    yc = 0.30 * D                                                    # the gears' cover: deep drawn
    prof = [(0, 0), (0.41 * D, 0), (0.41 * D, 0.030 * D), (0.375 * D, 0.034 * D), (0.36 * D, 0.55 * yc), (0.335 * D, 0.86 * yc), (0.27 * D, 0.91 * yc),
            (0.165 * D, 0.92 * yc), (0.15 * D, yc), (0.06 * D, 1.02 * yc), (0, 1.02 * yc)]
    P.append(turned(prof, 120, BODY, [0, 0.004 * D, 0.006 * D, 0.012 * D, 0.10 * D, 0.045 * D, 0.03 * D, 0.012 * D, 0.012 * D, 0.01 * D, 0], 5, 0.004,
                    _y((0, e, zc))))
    for a in np.radians((90.0, 270.0)):
        P += socket_screw(0.022 * D, (0.392 * D * math.cos(a), e + 0.029 * D, zc + 0.392 * D * math.sin(a)), (0, 1, 0))
    pts = {"out": (0, 0, zc - 0.50 * D)}
    rubs = []
    if lever:
        a = 0.17 * D
        P.append(turned([(0, 0), (0.43 * D, 0), (0.43 * D, 0.85 * a), (0.40 * D, a), (0.345 * D, a), (0.335 * D, 0.965 * a), (0, 0.965 * a)], 120, BODY,
                        [0, 0.01 * D, 0.03 * D, 0.03 * D, 0.008 * D, 0.008 * D, 0], 5, 0.004, _y((0, -e, zc), -1)))
        y = -e - a
        b = 0.16 * D
        P.append(turned([(0, -0.05 * a), (0.30 * D, -0.05 * a), (0.30 * D, b), (0.24 * D, b), (0.235 * D, 0.95 * b), (0, 0.95 * b)], 96, BODY,
                        [0, 0.004 * D, 0.028 * D, 0.006 * D, 0.006 * D, 0], 5, 0.004, _y((0, y, zc), -1)))
        L = 0.29 + 0.09 * min(1.0, max(0.0, (q - 0.75) / 0.75))
        rows = np.array([(0, -0.10 * D, .19), (0, -0.30 * D, .17), (0, -0.45 * D, .10), (0, -0.70 * L, .075), (0, -0.71 * L, .075), (0, -L, .065),
                         (0, -L - 0.004, .05)])
        rows = np.vstack([_fine_row(rows[:4], 8), rows[4:]])
        ym = y - b / 2
        P.append(bar(rows[:, :2], rows[:, 2] * D, 0.36 * b, 6.0, 44).moved(SH._at(0, ym, zc)))
        # pressed ribs down its middle, a selector on its head
        z0, z1 = -0.47 * D, -0.655 * L
        if z0 - z1 > 0.03:
            zz = np.linspace(z0, z1, 14)
            f = np.sqrt(np.clip(1 - np.abs(np.linspace(-1, 1, 14)) ** 6, 0.05, 1))
            for s in (-1, 1):
                P.append(bar(np.stack([0 * zz, zz], 1), 0.030 * D * f, 0.05 * b * f, 2.6, 16).moved(SH._at(0, ym + s * 0.36 * b, zc)))
        sel = [(0, -0.300 * D), (0, -0.345 * D), (0, -0.395 * D)]
        P.append(bar(_fine_row(np.column_stack([sel, [0.034 * D, 0.026 * D, 0.020 * D]]), 4)[:, :2] + [0.0, 0.0],
                     _fine_row(np.column_stack([sel, [0.034 * D, 0.026 * D, 0.020 * D]]), 4)[:, 2], 0.07 * b, 4.0, 20, ends=(0.012 * D, 0.012 * D), look=INK)
                 .moved(SH._at(0, ym - 0.36 * b - 0.07 * b, zc)))
        P += [p.moved(SH._at(0, ym - 0.36 * b - 0.14 * b, zc - 0.30 * D)) for p in socket_screw(0.018 * D, (0, 0, 0), (0, -1, 0))]
        zz = np.linspace(-0.68 * L, -1.025 * L, 66)                  # the grip: rubber with rings for the fingers
        u = np.linspace(0, 1, 66)
        body = np.interp(u, [0, 0.03, 0.06, 0.92, 0.96, 1.0], [0.080, 0.112, 0.108, 0.102, 0.110, 0.080])
        body = body - 0.007 * ((np.arange(66) % 6 < 2) & (u > 0.10) & (u < 0.88))
        P.append(bar(np.stack([0 * zz, zz], 1), body * D, body / 0.105 * 0.50 * b, 2.8, 36, ends=(0, 0.004), look=RUBBER, sharp=30.0).worn(rub=0.4).moved(SH._at(0, ym, zc)))
        rubs.append(((0, ym, zc - 0.67 * L), 0.05, 0.6))
        y -= b

        def scallop(ang, rad, z):
            return rad * (1 - 0.055 * HW._ease((np.cos(12 * ang) + 0.2) / 1.2) * (rad > 0.16 * D))
        P.append(turned([(0, -0.03 * D), (0.11 * D, -0.03 * D), (0.11 * D, 0.05 * D), (0.215 * D, 0.06 * D), (0.215 * D, 0.17 * D), (0.12 * D, 0.17 * D),
                         (0.11 * D, 0.155 * D), (0, 0.155 * D)], 144, RUBBER, [0, 0.004 * D, 0.01 * D, 0.012 * D, 0.03 * D, 0.006 * D, 0.006 * D, 0], 4, 0.003,
                        _y((0, y, zc), -1), shape=scallop))
        P += bolted(0.055 * D, (0, y - 0.155 * D, zc), (0, -1, 0), True, 0.07 * D)
        pts["lever"] = (0, -e - a - b / 2, zc - 1.025 * L)
        plate_at, plate_w = (0.0, e + 1.02 * yc, zc), 0.24 * D
    else:
        R, b = 0.53 * D, 0.24 * D
        P.append(turned([(0, 0), (0.42 * D, 0), (0.42 * D, 0.04 * D), (0.20 * D, 0.045 * D), (0.18 * D, 0.10 * D), (0, 0.10 * D)], 96, BODY,
                        [0, 0.004 * D, 0.012 * D, 0.012 * D, 0.012 * D, 0], 4, 0.004, _y((0, -e, zc), -1)))
        ym = -e - 0.05 * D - b / 2
        P.append(wheel(0.43 * D, 0.55 * b, 0.20, 12).moved(_y((0, ym, zc))))
        a = np.radians(np.linspace(-28.0, 208.0, 80))
        rim = np.stack([R * np.cos(a), R * np.sin(a)], 1)
        P.append(bar(rim, 0.016 * D, b / 2, 9.0, 32, ends=(0.002 * D, 0.002 * D)).moved(SH._at(0, ym, zc)))
        for g in np.radians((25.0, 90.0, 155.0)):
            lug = plate([(0.048 * D, 0.05 * D), (-0.048 * D, 0.05 * D), (-0.048 * D, -0.05 * D), (0.048 * D, -0.05 * D)], 0.09 * D + 0.4 * t, 0.0, 0.0010, 0.012 * D,
                        CAST, False)
            P.append(lug.moved(SH._at(0, -e + 0.2 * t - 0.045 * D, zc) @ SH.rot((0, 1, 0), -g) @ SH._at(0.482 * D, 0, 0)))
        front = GB._ring(R + 0.012 * D, 120)
        front[:, 1] = np.maximum(front[:, 1], -0.62 * R)
        P.append(plate(front, 0.022 * D, 0.0, 0.007 * D, step=0.012).moved(SH._at(0, ym - b / 2, zc)))
        yf = ym - b / 2 - 0.011 * D
        P.append(turned([(0, -0.004 * D), (0.33 * D, -0.004 * D), (0.31 * D, 0.030 * D), (0, 0.034 * D)], 96, BODY, [0, 0, 0.035 * D, 0], 6, 0.003, _y((0, yf, zc), -1)))
        for g in np.radians((40.0, 140.0, 196.0, 344.0)):
            P += socket_screw(0.026 * D, (0.455 * D * math.cos(g), yf + 0.001 * D, zc + 0.455 * D * math.sin(g)), (0, -1, 0))
        for x in (-1, 1):
            way = GB._way([(x * 0.485 * D, -0.20 * D), (x * 0.475 * D, -0.47 * D), (x * 0.52 * D, -0.56 * D)], (0.06 * D,), 5.0)
            way = np.vstack([np.linspace(way[0], way[1], 6)[:-1], way[1:]])
            P.append(bar(way, 0.010 * D, 0.40 * b, 8.0, 32, look=FITTING).worn(rub=0.5 * 0).moved(SH._at(0, ym, zc)))
            rubs.append(((x * 0.47 * D, ym, zc - 0.47 * D), 0.05 * D, 0.9))
        yf -= 0.034 * D
        pts["hand"] = (0, ym, zc)
        pts["grip"] = (0.43 * D * 0.92, ym, zc)
        plate_at, plate_w = (0.0, yf, zc), 0.40 * D
    if rated:
        M = SH._at(*plate_at) if plate_at[1] < 0 else SH.rot((0, 0, 1), math.pi, plate_at)
        P += [p.moved(M) for p in load_plate(f"{wll_t:g} t", plate_w)]
    zo = zc - 0.46 * D
    x = 0.17 * D
    room = 4.0 * ch                                                  # the block that leads the chain in and off its wheel
    ways = [(0, 0, room, min(room, 1.6 * gap)), (x, 0, room, min(room, 1.6 * gap))] if x > room + 0.002 else \
        [(x / 2, 0, x + room, min(room, 1.6 * gap))]
    P.append(block((0.50 * D, 2 * gap + t, 0.12 * D), ways, 0.02 * D, 0.012 * D).moved(SH._at(0, 0, zo + 0.02 * D)))
    if lever:
        P += links([(x, 0, zo), (x, 0, zo - 15.2 * ch)], ch)
        a = np.linspace(0, 2 * math.pi, 48, endpoint=False)
        P.append(bar(2.5 * ch * np.stack([np.cos(a), np.sin(a)], 1), ch / 2, ch / 2, n=20, closed=True, look=CHAIN).moved(SH._at(x, 0, zo - 17.0 * ch)))
    else:
        w, d, h = max(0.62 * D, 11 * ch), max(0.44 * D, 9 * ch), 0.85 * D
        xb, zb = 0.46 * D + w / 2, zo - 0.15 * D
        P += [p.moved(SH._at(xb, 0, zb)) for p in bag(w, d, h, 0.0022, int(1000 * D))]
        way = [(x, 0, zo), (x + 0.10 * D, 0, zo - 0.07 * D), (xb - 0.30 * w, 0, zb + 0.10 * D), (xb - 0.10 * w, 0, zb + 0.03 * D),
               (xb, 0, zb - 0.18 * D), (xb, 0, zb - 0.55 * h)]
        P += links(way, ch)
        for s in (-1, 1):
            up = GB._way([(0.36 * D, 0.06 * D + zc), (0.36 * D + 0.25 * w, 0.02 * D + zc), (xb + 0.30 * w, zb - 0.04 * h)], (0.06 * D,), 5.0)
            y = s * min(d / 2 + 0.003, e - 0.05 * D)
            P.append(bar(up, 0.0016, 0.055 * D, 10.0, 28, look=CLOTH).moved(SH._at(0, y, 0)))
            end = up[-1]                                             # riveted to the hem
            u = (up[-1] - up[-2]) / np.linalg.norm(up[-1] - up[-2])
            nrm = np.array([-u[1], u[0]])
            for f in (0.012, 0.030):
                c = end - u * f + nrm * 0.0014
                P.append(turned([(0, 0), (0.0042, 0), (0.0040, 0.0010), (0.0022, 0.0018), (0, 0.0019)], 24, FITTING, 0.0003, 2, 0.0,
                                _to((nrm[0], 0, nrm[1]), (c[0], y, c[1]))))
    return done(P, pts, rubs)


# ---------------------------------------------------------------------------------------------------------------------
# beam clamp

def beam_clamp(flange_b: float, flange_t: float, wll_t: float = 0.0) -> SH.Mesh:
    """``gear_beams.beam_clamp`` for a close shot: the same jaws, spindle, bar and "eye"."""
    w = wll_t if wll_t > 0 else GB.clamp_wll(flange_b)
    t = 0.004 + 0.010 * min(1.0, max(0.0, (w - 1.0) / 9.0)) ** 0.8
    bar_d = 0.020 + 0.018 * min(1.0, max(0.0, (w - 1.0) / 9.0)) ** 0.9
    sp = 0.75 * bar_d
    rh = GB.hook_size(w)
    C = max(0.050 if w <= 2 else 0.070, 0.76 * rh + 2 * t)
    b = flange_b / 2
    half = 0.50 * bar_d + 0.010
    zs = -(half + 0.9 * sp + 0.008)
    ze = zs - 0.5 * sp - 1.02 * rh - 0.5 * bar_d - 0.010
    grip = min(0.42 * b, 0.030 + 0.012 * w ** 0.5)
    ys = max(0.60 * b, 0.030)
    yo = b + half + 0.003
    way = GB._way([(b - grip, flange_t + half), (yo, flange_t + half), (yo, -half), (ys, zs), (0.0, ze)],
                  (half * 1.3, half * 1.5, half * 1.2), 4.0)
    rows = [way[0]]
    for p, q in zip(way[:-1], way[1:]):                              # points close together: what is worn needs them
        m = max(1, int(np.linalg.norm(q - p) / 0.008))
        rows += [p + (q - p) * i / m for i in range(1, m + 1)]
    way = np.array(rows)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(way, axis=0), axis=1))]
    old = GB._way([(b - grip, flange_t + half), (yo, flange_t + half), (yo, -half), (ys, zs), (0.0, ze)], (half * 1.3, half * 1.5, half * 1.2), 15.0)
    f = np.interp(s, np.r_[0, np.cumsum(np.linalg.norm(np.diff(old, axis=0), axis=1))], np.linspace(0, 1, len(old)))
    deep = half * (0.72 + 0.28 * HW._ease(f / 0.15)) * (1 + 0.10 * np.exp(-((f - 0.8) / 0.12) ** 2))
    P = []
    o = 0.0
    for side in (1, -1):
        off = C / 2 - t / 2 if side > 0 else C / 2 + 0.55 * t + 0.0005
        for x in (-off, off):
            p = _cut_bar(way * [side, 1], deep, t / 2, min(0.0012, 0.2 * t), half * 0.7)
            P.append(p.moved(SH.rot((0, 0, 1), math.pi / 2, (x, 0, 0))))
        o = off + t / 2
        P.append(turned([(0, -o - 0.004), (0.85 * sp, -o - 0.004), (0.85 * sp, o + 0.004), (0, o + 0.004)], 48, STEEL, 0.0012, 2, 0.002,
                        HW.along((1, 0, 0), (0, side * ys, zs))))
        for k in (-1, 1):                                            # a snap ring keeps each nut between its plates
            a = np.linspace(0.45, 2 * math.pi - 0.45, 40) + (0.8 if k > 0 else 2.0)
            P.append(tube(np.stack([np.full(40, k * (o + 0.0018)), side * ys + 0.87 * sp * np.cos(a), zs + 0.87 * sp * np.sin(a)], 1), 0.0011, 7, look=STEEL))
    o = C / 2 + 1.1 * t + 0.0005
    h = 0.35 * bar_d
    P.append(turned([(0, -o - h), (0.8 * bar_d, -o - h), (0.8 * bar_d, -o), (bar_d / 2, -o), (bar_d / 2, o), (0.8 * bar_d, o), (0.8 * bar_d, o + h), (0, o + h)],
                    64, FITTING, [0, 0.0018, 0.0006, 0, 0, 0.0006, 0.0018, 0], 3, 0.002, HW.along((1, 0, 0), (0, 0, ze))))
    y1 = yo + 0.055
    L = y1 + ys + 0.045
    pitch = 0.17 * sp                                                # one half cut left, one right: that draws the jaws together
    right = thread(sp, 0.0, y1 - 0.006, STEEL, pitch)
    left = thread(sp, 0.0, L - y1 - 0.006, STEEL, pitch)
    P.append(right.moved(HW.along((0, 1, 0), (0, 0.006, zs))))
    P.append(left.moved(HW.along((0, 1, 0), (0, 0, zs)) @ np.diag([1, 1, -1, 1.0]) @ SH._at(0, 0, 0.006)))
    P.append(turned([(0, -0.008), (0.5 * sp, -0.008), (0.5 * sp, 0.008), (0, 0.008)], 40, STEEL, 0.0008, 2, 0.002, HW.along((0, 1, 0), (0, 0, zs))))
    arm = 0.1075 + 0.03 * min(1.0, (w - 1.0) / 9.0)
    P.append(turned([(0, 0), (0.95 * sp, 0), (0.95 * sp, 1.6 * sp), (0, 1.6 * sp)], 56, FITTING, 0.10 * sp, 4, 0.002, HW.along((0, 1, 0), (0, y1 - 0.002, zs))))
    g = 0.26 * sp
    P.append(turned([(0, -arm), (1.7 * g, -arm), (1.7 * g, -arm + 1.7 * g), (g, -arm + 2 * g), (g, arm - 2 * g), (1.7 * g, arm - 1.7 * g), (1.7 * g, arm), (0, arm)],
                    40, FITTING, [0, 0.65 * g, 0.4 * g, 0.3 * g, 0.3 * g, 0.4 * g, 0.65 * g, 0], 4, 0.003, HW.along((1, 0, 0), (0, y1 + 0.8 * sp, zs)))
             .worn())
    if wll_t > 0:
        M = SH.rot((0, 0, 1), -math.pi / 2, (-(C / 2 + 1.05 * t + 0.0005), -yo + 0.2 * half, flange_t / 2)) @ SH.rot((0, 1, 0), math.pi / 2)
        P += [p.moved(M) for p in load_plate(f"{w:g} t", min(1.5 * half, 0.035))]
    pts = {"eye": (0, 0, ze + bar_d / 2)}
    rubs = [((0, 0, ze + bar_d / 2), 0.55 * C, 1.0), ((-arm * 0.6, y1 + 0.8 * sp, zs), 0.045, 0.55), ((arm * 0.6, y1 + 0.8 * sp, zs), 0.045, 0.55)]
    rubs += [((k * C / 2, side * (b - 0.5 * grip), flange_t), 0.020, 0.8) for k in (-1, 1) for side in (-1, 1)]      # where the jaws grip
    dirt = [((-o, side * ys, zs), (o, side * ys, zs), 1.5 * sp) for side in (-1, 1)]
    return done(P, pts, rubs, dirt)


def _cut_bar(way, deep, half: float, r: float, end: float) -> Piece:
    """A plate cut along a way (x, z), ``deep`` half its width, ``half`` half its thickness, its edges rounded by ``r``, its
    last end round."""
    P = np.asarray(way, float)
    d = np.asarray(deep, float).copy()
    a = np.linspace(0, math.pi / 2, 9)[1:]                           # the round end
    t1 = (P[-1] - P[-2]) / np.linalg.norm(P[-1] - P[-2])
    P = np.vstack([P, P[-1] + np.outer(end * np.sin(a[:-1]), t1)])
    d = np.r_[d, d[-1] * np.cos(a[:-1])]
    t = np.gradient(P, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None]
    n = np.stack([-t[:, 1], t[:, 0]], 1)
    q = np.linspace(0, math.pi / 2, 4)
    # one quarter of the section: (in from the plate's edge, half thickness, edge, cut)
    row = [(0.0, 0.0, 0.0, 1.0), (0.0, half - r - min(0.002, 0.3 * half), 0.0, 1.0)] + \
          [(r * (1 - math.cos(u)), half - r + r * math.sin(u), 1.0, math.cos(u) ** 2) for u in q] + [(r + 0.005, half, 0.0, 0.0), (r + 0.012, half, 0.0, 0.0)]
    sec = [(1, *x) for x in row] + [(-1, *x) for x in row[::-1]]
    sec += [(s, i, -y, e, c) for s, i, y, e, c in sec[-2:0:-1] if y > 0]
    R, w, cut = [], [], []
    for s, i, y, e, c in sec:
        off = s * np.maximum(d - i, 0.0)
        R.append(np.stack([P[:, 0] + n[:, 0] * off, np.full(len(P), y), P[:, 1] + n[:, 1] * off], 1))
        w.append(np.stack([np.full(len(P), e), np.zeros(len(P)), np.zeros(len(P))], 1))
        cut.append(np.stack([np.zeros(len(P)), np.full(len(P), c), np.zeros(len(P))], 1))
    return _shell(np.stack(R, 1), np.stack(w, 1), np.stack(cut, 1))


# ---------------------------------------------------------------------------------------------------------------------
# hook block

def _keeper(r: float, y: float, s: int, zc: float) -> list:
    """An axle's end with the plate that keeps it from turning: in a slot, on two bolts."""
    out = [turned([(0, -0.05 * r), (0.26 * r, -0.05 * r), (0.26 * r, 0.16 * r), (0, 0.16 * r)], 72, STEEL, 0.03 * r, 3, 0.002, _y((0, y, zc), s))]
    o = [(0.40 * r, 0.085 * r), (-0.40 * r, 0.085 * r), (-0.40 * r, -0.085 * r), (0.40 * r, -0.085 * r)]
    z = zc + 0.20 * r
    out.append(plate(o, 0.06 * r, 0.0, 0.008 * r, 0.03 * r, FITTING, step=0.05 * r).moved(SH._at(0, y + s * 0.03 * r, z)))
    for x in (-0.31 * r, 0.31 * r):
        out += bolted(0.07 * r, (x, y + s * 0.0595 * r, z), (0, s, 0))
    # a grease nipple in the middle of the axle's end
    p = [(0, 0), (0.036 * r, 0), (0.036 * r, 0.03 * r), (0.020 * r, 0.04 * r), (0.024 * r, 0.06 * r), (0.018 * r, 0.075 * r), (0, 0.078 * r)]
    out.append(turned(p, 24, FITTING, 0.003 * r, 2, 0.0, _y((0, y + s * 0.158 * r, zc), s)).worn(dirt=0.6))
    return out


def crane_hook_block(wll_t: float, sheaves: int = 2, rated: bool = True) -> SH.Mesh:
    """``gear_beams.crane_hook_block`` for a close shot: the same sheaves, plates, hook and named points."""
    r = 0.028 * float(max(wll_t, 1.0)) ** 0.4
    R = 0.95 * r
    n = max(1, int(sheaves))
    w = 0.38 * r
    pack = n * w + (n + 1) * 0.08 * r
    span = max(pack, 1.08 * r)
    zc = 3.25 * r + 1.45 * r + 1.15 * R
    zx = zc - 1.5 * R - 0.25 * r
    t = 0.11 * r
    k = 120
    out = GB._hull(np.vstack([GB._ring(1.24 * R, k), [(-1.05 * R, zx - zc - 0.42 * r), (1.05 * R, zx - zc - 0.42 * r)],
                              GB._ring(0.25 * r, 24, (-0.85 * R, zx - zc - 0.40 * r)), GB._ring(0.25 * r, 24, (0.85 * R, zx - zc - 0.40 * r))]))
    P = []
    for i in range(n):
        y = -pack / 2 + 0.08 * r + w / 2 + i * (w + 0.08 * r)
        P.append(wheel(R, w, 0.14, 0, STEEL, 128).moved(_y((0, y, zc))))
    e = span / 2 + t
    f = e + 0.25 * r
    for s in (-1, 1):
        P.append(plate(out, t, 0.0, 0.12 * t, step=max(0.012, 0.09 * r)).moved(SH._at(0, s * (span / 2 + t / 2), zc)))
        c = GB._hull(np.vstack([GB._ring(0.70 * R, k, (0, -0.10 * R)), GB._ring(0.45 * R, k, (0, -0.95 * R))]))
        P.append(plate(c, 0.26 * r, 0.0, 0.055 * r, look=CAST, cut=False, step=max(0.012, 0.09 * r), k=5).moved(SH._at(0, s * (e + 0.125 * r), zc)))
        M = SH.rot((0, 0, 1), 0 if s < 0 else math.pi, (0, s * (f + 0.005 * r), zc - 0.95 * R))
        P += [of(HW.stripes(0.90 * R, 0.56 * R, 0.42 * R, 0.00025)).moved(M)]
        P += _keeper(r, s * (f + 0.004 * r), s, zc)
        for x in (-1, 1):
            P += bolted(0.15 * r, (x * 1.02 * R, s * e, zc + 0.15 * R), (0, s, 0), True, 0.13 * r)
            P += bolted(0.15 * r, (x * 0.90 * R, s * e, zc - 1.0 * R), (0, s, 0), True, 0.13 * r)
    P.append(turned([(0, -f), (0.2 * r, -f), (0.2 * r, f), (0, f)], 48, STEEL, 0.004 * r, M=_y((0, 0, zc))))
    for x in (-1.02 * R, 1.02 * R):
        P.append(turned([(0, -span / 2 - 0.01 * r), (0.09 * r, -span / 2 - 0.01 * r), (0.09 * r, span / 2 + 0.01 * r), (0, span / 2 + 0.01 * r)], 32, FITTING,
                        0.002 * r, M=_y((x, 0, zc + 0.15 * R))))
    half = max(0.30 * r, span / 2 - 0.01 * r)
    rows = np.array([(-0.95 * R, zx, .20), (-0.90 * R, zx, .235), (-0.80 * R, zx, .27), (-0.70 * R, zx, .27), (0.70 * R, zx, .27), (0.80 * R, zx, .27),
                     (0.90 * R, zx, .235), (0.95 * R, zx, .20)])
    P.append(bar(rows[:, :2], rows[:, 2] * r, half, 7.0, 52, look=CAST))
    P.append(turned([(0, -e - 0.10 * r), (0.24 * r, -e - 0.10 * r), (0.24 * r, e + 0.10 * r), (0, e + 0.10 * r)], 64, STEEL, 0.03 * r, 3, 0.002, _y((0, 0, zx))))
    for s in (-1, 1):                                                # a ring keeps the trunnion in its plates
        a = np.linspace(0.4, 2 * math.pi - 0.4, 48)
        P.append(tube(np.stack([0.252 * r * np.cos(a), np.full(48, s * (e + 0.030 * r)), zx + 0.252 * r * np.sin(a)], 1), 0.020 * r, 8, look=STEEL))
    top = zx + 0.27 * r
    P.append(turned([(0, 3.7 * r), (0.30 * r, 3.7 * r), (0.30 * r, top), (0, top)], 64, STEEL, 0.0))
    P.append(turned([(0, zx - 0.45 * r), (0.40 * r, zx - 0.45 * r), (0.50 * r, zx - 0.40 * r), (0.50 * r, zx - 0.26 * r), (0, zx - 0.26 * r)], 72, STEEL, 0.02 * r, 3,
                    0.002))
    P.append(turned([(0, top - 0.01 * r), (0.46 * r, top - 0.01 * r), (0.46 * r, top + 0.035 * r), (0.425 * r, top + 0.040 * r), (0.425 * r, top + 0.052 * r),
                     (0.46 * r, top + 0.057 * r), (0.46 * r, top + 0.10 * r), (0, top + 0.10 * r)], 72, STEEL, 0.006 * r, 2, 0.0).worn(dirt=0.5))
    P.append(hexhead(0.80 * r, 0.30 * r, STEEL, both=True).moved(SH._at(0, 0, top + 0.095 * r)))
    P.append(thread(0.56 * r, top + 0.2 * r, top + 0.46 * r, STEEL, 0.06 * r, 64))
    P += hook_pieces(r, shank=True)
    if rated:
        P += [p.moved(SH._at(0, -e, zc + 0.86 * R)) for p in load_plate(f"{wll_t:g} t", 0.62 * R)]
    return done(P, {"seat": (0, 0, 0), "top": (0, 0, zc + 1.24 * R)}, dirt=[((-0.8 * R, 0, zx), (0.8 * R, 0, zx), 0.5 * r)])
