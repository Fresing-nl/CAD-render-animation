"""The steel hardware of the lifting gear as it is really made (task 0825a) – plain Python + NumPy, no Blender.

``core/lifting_shapes`` hands its shackles, hooks, links, eye bolts, swivels and padeyes over to this module: the same
names, arguments and named points as before, the shapes forged, turned and welded instead of tubes and boxes. The second
half is the **kit** the other gear is made with too (tasks 0825b and 0825c, ``tasks/0825/GEAR-KIT.md``): the weld bead,
hexagon bolt and nut, washer, thread, rated-load plate, tag and warning stripes.

* Every shape is a few closed shells of a loft, so nothing has a hole and every face looks outwards.
* ``crisp`` gives a mesh its normals per triangle corner (``attrs["corner"]``): flat faces flat, round ones round, an
  edge an edge. The vertices stay shared, so a shell can be followed by its numbers.
* ``Mesh.look`` says per triangle what it is made of: ``BODY``, ``FITTING`` (a bolt, a pin), ``WELD``, ``PLATE``
  (the rated-load plate), ``INK`` (its letters, the dark stripes).
* ``lv``: ``NEAR`` (Normal), ``FAR`` (Light: few triangles, the same outline) or, for a picture from very near, ``CLOSE``
  (only functions with ``@close_up``, task 0918).

Sizes and where they come from: ``tasks/0825/SIZES.md``. The forms are invented, no maker's.
"""

from __future__ import annotations

import inspect
import math
from functools import lru_cache

import numpy as np

from . import lifting_shapes as SH

CLOSE, NEAR, FAR = 0, 1, 2            # (CLOSE: task 0918, ``core/gear_close``: made for a picture only)
BODY, FITTING, WELD, PLATE, INK = range(5)
SHARP = 38.0                       # degrees: a sharper edge than this stays an edge

# DIN 580, mm (the table of the parts makers, tasks/0825/SIZES.md): thread -> collar Ø, ring outside Ø, ring inside Ø,
# collar + foot height, height over the collar's underside, bar, thread length
DIN580 = {8: (20, 36, 20, 6, 36, 8, 13), 10: (25, 45, 25, 8, 45, 10, 17), 12: (30, 54, 30, 10, 53, 12, 20.5),
          16: (35, 63, 35, 12, 62, 14, 27), 20: (40, 72, 40, 14, 71, 16, 30), 24: (50, 90, 50, 18, 90, 20, 36),
          30: (65, 108, 60, 22, 109, 24, 45), 36: (75, 126, 70, 26, 128, 28, 54)}


# ---------------------------------------------------------------------------------------------------------------------
# lofts

def _grid(m: int, n: int, along: bool) -> np.ndarray:
    """The triangles between ``m`` rings of ``n`` points each (``along``: the last ring runs into the first)."""
    i = np.arange(m if along else m - 1)[:, None]
    k = np.arange(n)[None, :]
    j, q = (i + 1) % m, (k + 1) % n
    a, b, c, d = (x.ravel() for x in np.broadcast_arrays(i * n + k, i * n + q, j * n + q, j * n + k))
    return np.stack([np.stack([a, b, c], 1), np.stack([a, c, d], 1)], 1).reshape(-1, 3)


def _outwards(V, T) -> np.ndarray:
    a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    return T if float(np.einsum("ij,ij->", a - V[0], np.cross(b - V[0], c - V[0]))) >= 0 else T[:, ::-1]


def loft(rings, closed: bool = False, ends=None, look: int = BODY) -> SH.Mesh:
    """A closed shell through ``rings`` (m, n, 3); ``closed``: a loop, else each end shut by a fan to its middle or to
    the two points ``ends``."""
    R = np.asarray(rings, float)
    m, n = R.shape[:2]
    V, T = R.reshape(-1, 3), _grid(m, n, closed)
    if not closed:
        e = [R[0].mean(0), R[-1].mean(0)] if ends is None else ends
        V = np.vstack([V, e[0], e[1]])
        k, q = np.arange(n), (np.arange(n) + 1) % n
        lo, hi = np.full(n, m * n), np.full(n, m * n + 1)
        T = np.vstack([T, np.stack([lo, q, k], 1), np.stack([hi, (m - 1) * n + k, (m - 1) * n + q], 1)])
    T = _outwards(V, T)
    return SH.Mesh(V, np.ascontiguousarray(T, np.int64), look=np.full(len(T), look, np.int8))


def _round(n: int, e=2.0, phase: float = 0.0) -> tuple:
    """A section's outline: a circle (``e`` 2) to a rounded box (4 and up), -1 … 1. ``e`` may be one per ring."""
    a = np.linspace(0, 2 * math.pi, n, endpoint=False) + phase
    p = 2.0 / np.atleast_1d(np.asarray(e, float))[:, None]
    c, s = np.cos(a)[None], np.sin(a)[None]
    c, s = np.where(np.abs(c) < 1e-12, 0.0, c), np.where(np.abs(s) < 1e-12, 0.0, s)
    return np.sign(c) * np.abs(c) ** p, np.sign(s) * np.abs(s) ** p


def bar(path, deep, wide, e=2.0, n: int = 12, closed: bool = False, ends: tuple = (0.0, 0.0), wide_out=None,
        look: int = BODY, phase: float = 0.0) -> SH.Mesh:
    """A forged bar along ``path`` (m, 2: x, z) in the x-z plane. Per point: ``deep`` = half its size in the plane,
    ``wide`` = half its size across (y) – on the left of the way –, ``wide_out`` on the right (default the same), ``e``
    the section (2 round … 4 a rounded box). ``ends``: how far the two ends bulge out. ``phase``: where the section's first
    point lies (0 = straight to the left)."""
    P = np.asarray(path, float)
    m = len(P)
    if closed:
        t = np.roll(P, -1, 0) - np.roll(P, 1, 0)
    else:
        t = np.gradient(P, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None]
    left = np.stack([-t[:, 1], t[:, 0]], 1)
    deep, wide = np.broadcast_to(deep, m).astype(float), np.broadcast_to(wide, m).astype(float)
    out = wide if wide_out is None else np.broadcast_to(wide_out, m).astype(float)
    c, s = _round(n, np.broadcast_to(np.asarray(e, float), m), phase)
    w = 0.5 * (wide + out)[:, None] + 0.5 * (wide - out)[:, None] * c
    R = np.empty((m, n, 3))
    R[:, :, 0] = P[:, :1] + left[:, :1] * deep[:, None] * c
    R[:, :, 2] = P[:, 1:] + left[:, 1:] * deep[:, None] * c
    R[:, :, 1] = w * s
    a, b = P[0] - t[0] * ends[0], P[-1] + t[-1] * ends[1]
    return loft(R, closed, [(a[0], 0.0, a[1]), (b[0], 0.0, b[1])], look)


def turned(profile, n: int = 20, look: int = BODY, phase: float = 0.0, M=None) -> SH.Mesh:
    """A turned part from its half section [(radius, z)] round z; the first and the last point lie on the axis (radius
    0). ``n`` 6: a hexagon."""
    p = np.asarray(profile, float)
    a = np.linspace(0, 2 * math.pi, n, endpoint=False) + phase
    r = p[1:-1]
    R = np.stack([r[:, :1] * np.cos(a), r[:, :1] * np.sin(a), np.repeat(r[:, 1:], n, 1)], 2)
    m = loft(R, False, [(0, 0, p[0, 1]), (0, 0, p[-1, 1])], look)
    return m if M is None else m.moved(M)


def along(axis, at=(0.0, 0.0, 0.0)) -> np.ndarray:
    """4 x 4: a part made along z stands along ``axis`` at ``at``."""
    z = np.asarray(axis, float) / np.linalg.norm(axis)
    x = np.cross([0.0, 1.0, 0.0], z) if abs(z[1]) < 0.9 else np.array([1.0, 0.0, 0.0])
    x /= np.linalg.norm(x)
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, np.cross(z, x), z, at
    return M


def plate(outline, thick: float, hole: float = 0.0, edge: float = 0.0, look: int = BODY, n: int = 0) -> SH.Mesh:
    """A flat plate in the x-z plane, ``thick`` along y, its middle at y 0. ``outline`` (k, 2) goes once round the origin
    and is seen whole from there; ``hole``: the radius of a bore at the origin; ``edge``: a broken edge."""
    O = np.asarray(outline, float)
    u = O / np.maximum(np.linalg.norm(O, axis=1), 1e-12)[:, None]
    h, g = thick / 2, min(edge, 0.4 * thick)
    rows = [(O - u * g, -h), (O, -h + g), (O, h - g), (O - u * g, h)] if g > 0 else [(O, -h), (O, h)]
    if hole > 0:
        q = min(0.5 * g, 0.2 * hole)
        inner = [(u * (hole + q), h), (u * hole, h - q), (u * hole, -h + q), (u * (hole + q), -h)] if q > 0 else \
            [(u * hole, h), (u * hole, -h)]
        rows = rows + inner
    R = np.array([np.stack([p[:, 0], np.full(len(p), y), p[:, 1]], 1) for p, y in rows])
    return loft(R, hole > 0, [(0, -h, 0), (0, h, 0)], look)


def crisp(m: SH.Mesh, sharp: float = SHARP) -> SH.Mesh:
    """Gives ``m`` its normals per triangle corner (``attrs["corner"]``, 3 per triangle): the faces round the vertex
    that lean less than ``sharp`` degrees from the corner's own one, by their area."""
    V, T = m.verts, m.tris
    A = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    F = A / np.maximum(np.linalg.norm(A, axis=1), 1e-30)[:, None]
    v = T.reshape(-1)
    order = np.argsort(v, kind="stable")
    tri = order // 3
    first = np.searchsorted(v[order], np.arange(len(V) + 1))
    many = np.diff(first)[v]                                    # every corner with each corner at its vertex
    a = np.repeat(np.arange(len(v)), many)
    b = tri[np.repeat(first[v] - np.r_[0, np.cumsum(many)[:-1]], many) + np.arange(len(a))]
    ok = np.einsum("ij,ij->i", F[a // 3], F[b]) > math.cos(math.radians(sharp))
    a, b = a[ok], b[ok]
    big = np.linalg.norm(A, axis=1)                             # (a big face counts for more than its area: flat stays flat)
    N = np.stack([np.bincount(a, A[b, k] * big[b], len(v)) for k in range(3)], 1)
    m.attrs["corner"] = N / np.maximum(np.linalg.norm(N, axis=1), 1e-30)[:, None]
    return m


def by_look(m: SH.Mesh) -> list:
    """[(look, Mesh)]: ``m`` taken apart by what it is made of, each part with its own normals."""
    if m.look is None or not len(m.tris) or (m.look == m.look[0]).all():
        return [(BODY if m.look is None or not len(m.tris) else int(m.look[0]), m)]
    out = []
    for k in np.unique(m.look):
        on = m.look == k
        T = m.tris[on]
        use, T = np.unique(T, return_inverse=True)
        at = {q: (a[np.repeat(on, 3)] if q in SH.PER_CORNER else a[use]) for q, a in m.attrs.items()}
        out.append((int(k), SH.Mesh(m.verts[use], T.reshape(-1, 3), {}, at, m.look[on], m.close)))
    return out


def _ready(parts, points: dict) -> SH.Mesh:
    m = _whole(parts)
    m.points = {k: np.asarray(p, float) for k, p in points.items()}
    return m


def _whole(parts) -> SH.Mesh:
    """``join`` with normals: a part keeps its own (a weld's ripples, a hexagon's edges), the others get ``crisp``'s."""
    m = SH.join(*parts)
    return m if "corner" in m.attrs else crisp(m)


def _copy(m: SH.Mesh) -> SH.Mesh:
    return SH.Mesh(m.verts.copy(), m.tris.copy(), {k: np.array(p) for k, p in m.points.items()},
                   {k: np.array(a) for k, a in m.attrs.items()}, None if m.look is None else m.look.copy(), m.close)


def close_up(fn):
    """Task 0918: this piece has a Close-up form, ``fn(…, lv=CLOSE)``. It is never made while modelling: the pieces drawn
    remember what they were asked for (``Mesh.close``), and ``blender/close_up`` asks again for a picture that needs it."""
    sig, where = inspect.signature(fn), f"{fn.__module__.rsplit('.', 1)[-1]}.{fn.__name__}"

    def ask(*a, **k):
        given = sig.bind(*a, **k)
        given.apply_defaults()
        if given.arguments["lv"] == CLOSE:
            return fn(*given.args, **given.kwargs)
        m = fn(*a, **k)
        args = [round(float(x), 5) if isinstance(x, float) else x for n, x in given.arguments.items() if n != "lv"]
        # Padeye positions may arrive as arrays or mathutils vectors.
        if where == "gear_beams.spreader":
            for i in (0, 2):
                if args[i] is not None:
                    args[i] = [[float(v) for v in p[:3] if v is not None] for p in args[i]]
        m.close = ({"f": where, "a": args}, np.eye(4))
        return m
    ask.__doc__, ask.__name__, ask.__wrapped__ = fn.__doc__, fn.__name__, fn
    return ask


def _made_once(fn):
    """The same piece is asked for many times (every leg's shackle): made once per size, handed out as a copy."""
    kept = lru_cache(maxsize=96)(fn)

    def ask(*a, **k):
        return _copy(kept(*(round(float(x), 7) if isinstance(x, float) else x for x in a), **k))
    ask.__doc__, ask.__name__, ask.__wrapped__ = fn.__doc__, fn.__name__, fn
    return ask


def _ease(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def _bend(p0, t0, p1, t1, k: int, pull: float = 1.0) -> np.ndarray:
    """``k`` points of a smooth way from ``p0`` (heading ``t0``) to ``p1`` (heading ``t1``), both ends left out."""
    p0, t0, p1, t1 = (np.asarray(x, float) for x in (p0, t0, p1, t1))
    L = pull * float(np.linalg.norm(p1 - p0))
    s = np.linspace(0, 1, k + 2)[1:-1, None]
    return ((2 * s**3 - 3 * s**2 + 1) * p0 + (s**3 - 2 * s**2 + s) * L * t0
            + (3 * s**2 - 2 * s**3) * p1 + (s**3 - s**2) * L * t1)


# ---------------------------------------------------------------------------------------------------------------------
# the kit: what beams, hoists and slings use too

def hexagon(across: float, height: float, lv: int = NEAR, look: int = FITTING) -> SH.Mesh:
    """A hexagon (a bolt's head, a nut) ``across`` its flats, standing on z 0, its edges broken."""
    R, c = across / math.sqrt(3.0), 0.12 * height
    p = [(0, 0), (R, 0), (R, height), (0, height)] if lv == FAR else \
        [(0, 0), (0.955 * R, 0), (R, c), (R, height - c), (0.93 * R, height), (0, height)]
    return crisp(turned(p, 6, look), 12.0)


def washer(d: float, lv: int = NEAR, look: int = FITTING) -> SH.Mesh:
    """A flat washer for a bolt ``d``, standing on z 0."""
    R, h = 1.0 * d, 0.16 * d
    return turned([(0, 0), (R, 0), (R, 0.75 * h), (0.94 * R, h), (0, h)], 20 if lv == NEAR else 8, look)


def thread(d: float, length: float, lv: int = NEAR, look: int = FITTING, turns: int = 0) -> SH.Mesh:
    """A threaded shank ``d`` from z 0 down to ``-length``, a point at its end."""
    r = d / 2
    if lv == FAR:
        return turned([(0, -length), (0.8 * r, -length), (r, -length + 0.2 * r), (r, 0), (0, 0)], 6, look)
    k = turns or int(min(14, max(4, round(length / (0.125 * d)))))
    lo = -length + 0.25 * r
    z = np.linspace(lo, 0, 2 * k + 1)
    rad = np.where(np.arange(2 * k + 1) % 2 == 0, r, 0.87 * r)
    return turned([(0, -length), (0.76 * r, -length)] + list(zip(rad, z)) + [(0, 0)], 16, look)


def bolt(d: float, grip: float, lv: int = NEAR, nut: bool = True) -> SH.Mesh:
    """A hexagon bolt ``d`` through ``grip`` of steel (ISO 4014 / 4032: 1.5 d across the flats, head 0.62 d, nut 0.85 d):
    along z, the head's underside at 0, the shank down to the nut at ``-grip`` and a little out of it."""
    grip = max(grip, 0.01 * d)
    parts = [hexagon(1.5 * d, 0.62 * d, lv).moved(SH._at(0, 0, 0.16 * d)), washer(d, lv)]
    if nut:
        end = -grip - 1.25 * d
        parts += [turned([(0, -grip), (d / 2, -grip), (d / 2, 0), (0, 0)], 12 if lv == NEAR else 6, FITTING),
                  washer(d, lv).moved(SH._at(0, 0, -grip - 0.16 * d)),
                  hexagon(1.5 * d, 0.85 * d, lv).moved(SH._at(0, 0, -grip - 1.01 * d)),
                  thread(d, 0.35 * d, lv, turns=3).moved(SH._at(0, 0, end + 0.35 * d))]
    return _whole(parts)


RIPPLE = 0.0024                # m between two ripples in the weld's look (``weld_looks``, by hand); "weld" is counted in them
_TUCK = 0.03                   # of the leg: the weld's toes lie this far under the two plates, so no edge stands free


def _fillet(P, up, off, leg: float, closed: bool, lv: int) -> SH.Mesh:
    """A fillet weld over the points ``P`` (m, 3) of the corner between two plates: from each it runs ``leg`` along ``up``
    on the one plate and ``leg`` along ``off`` on the other ((m, 3), unit), a little proud between them. Its ripples are
    no geometry: ``attrs["weld"]`` (per triangle corner) = metres along it, 0 … 1 across it, for the look to draw them."""
    P, up, off = (np.asarray(x, float) for x in (P, up, off))
    n, near = len(P), lv == NEAR
    mid = P + 0.45 * leg * (up + off)
    d = np.linalg.norm(np.diff(np.vstack([mid, mid[:1]]) if closed else mid, axis=0), axis=1)
    U = np.r_[0.0, np.cumsum(d)]                                     # along the weld's middle
    q = 2 * math.pi * U[:n] / max(U[-1], 1e-12)
    many = max(2, int(U[-1] / (9 * leg)))                            # a hand's unevenness, the same every time
    size = np.ones(n) if not near else 1 + 0.035 * np.sin(many * q + 0.7) + 0.025 * np.sin((2 * many + 1) * q)
    if not closed:                                                   # it runs out at its ends
        size = size * (0.55 + 0.45 * _ease(np.minimum(U[:n], U[-1] - U[:n]) / (0.9 * leg)))
    v = np.linspace(0, 1, 5 if near else 3)
    a = P + (leg * size)[:, None] * up - _TUCK * leg * off
    b = P + (leg * size)[:, None] * off - _TUCK * leg * up
    out = (up + off) / np.linalg.norm(up + off, axis=1)[:, None]
    proud = (0.16 * leg * size)[:, None, None] * np.sin(np.pi * v)[None, :, None] * out[:, None]
    R = a[:, None] + (b - a)[:, None] * v[None, :, None] + proud
    R = np.concatenate([R, (P - 0.12 * leg * out)[:, None]], 1)      # (its back, in the plates)
    m = loft(R, closed, look=WELD)
    k = R.shape[1]
    pitch = min(max(0.35 * leg, 0.0014), 0.004)                      # a bigger weld has bigger ripples
    far = max(1, round(U[-1] / pitch)) * RIPPLE                      # a whole number of them: no seam where it closes
    hand = 0.6 * RIPPLE * (np.sin((many + 1) * q) + 0.6 * np.sin((3 * many + 2) * q + 1.1) - 0.6 * math.sin(1.1)) if near else 0.0
    u, w = np.r_[U[:n] / max(U[-1], 1e-12) * far + hand, 0.0, far], np.r_[v, 0.5]     # (never quite evenly spaced)
    ring = np.where(m.tris < n * k, m.tris // k, n + m.tris - n * k)
    uu = u[ring]
    if closed:
        uu[(ring == 0) & (ring == n - 1).any(1)[:, None]] = far
    m.attrs["weld"] = np.stack([uu, np.where(m.tris < n * k, w[m.tris % k], 0.5)], 2).reshape(-1, 2)
    return crisp(m, 60.0)


def bead(path, leg: float, closed: bool = False, lv: int = NEAR, out=None, most: int = 60) -> SH.Mesh:
    """A weld along ``path`` (m, 3: the corner between the two plates), ``leg`` high on both of them. ``out``: (3,) or (m, 3)
    the way it looks, from the corner into the room, halfway between the plates (None: any way – a round bead).
    ``most``: how many sections it has at most. The look draws its ripples (``_fillet``)."""
    P = np.asarray(path, float)
    Q = np.vstack([P, P[:1]]) if closed else P
    s = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]
    L = s[-1]
    x = np.linspace(0, L, max(5, min(most, int(L / (1.6 * leg)) + 2 if lv == NEAR else 12)))
    turns = s[1:-1]                                                  # its corners stay corners
    if 0 < len(turns) <= most:
        x = np.r_[x[[0, -1]], x[1:-1][np.abs(x[1:-1, None] - turns).min(1) > 0.35 * (x[1] - x[0])], turns]
    if not closed and lv == NEAR and L > 3 * leg:
        x = np.r_[x, 0.4 * leg, L - 0.4 * leg]
    x = np.sort(x)
    x = x[np.r_[True, np.diff(x) > 1e-3 * min(leg, L)]]
    if closed:
        x = x[:-1] if L - x[-1] < 1e-3 * min(leg, L) else x
    C = np.stack([np.interp(x, s, Q[:, j]) for j in range(3)], 1)
    t = (np.roll(C, -1, 0) - np.roll(C, 1, 0)) if closed else np.gradient(C, axis=0)
    t /= np.maximum(np.linalg.norm(t, axis=1), 1e-12)[:, None]
    if out is None:
        O = np.broadcast_to(np.eye(3)[int(np.argmin(np.abs(t).max(0)))], C.shape)
    else:
        O = np.asarray(out, float)
        O = np.broadcast_to(O, C.shape) if O.ndim == 1 else \
            np.stack([np.interp(x, s, (np.vstack([O, O[:1]]) if closed else O)[:, j]) for j in range(3)], 1)
    O = O - t * np.einsum("ij,ij->i", O, t)[:, None]
    O = O / np.maximum(np.linalg.norm(O, axis=1), 1e-12)[:, None]
    B = np.cross(t, O)
    if out is not None:
        return _fillet(C, (O + B) * math.sqrt(0.5), (O - B) * math.sqrt(0.5), leg, closed, lv)
    a = np.linspace(0, 2 * math.pi, 10 if lv == NEAR else 5, endpoint=False)
    R = C[:, None] + 0.8 * leg * (np.cos(a)[None, :, None] * O[:, None] + np.sin(a)[None, :, None] * B[:, None])
    return crisp(loft(R, closed, look=WELD), 60.0)


# letters of one stroke in a field of 4 x 6
_STROKES = {
    "0": ["0,1 0,5 1,6 3,6 4,5 4,1 3,0 1,0 0,1"], "1": ["1,5 2,6 2,0"], "2": ["0,5 1,6 3,6 4,5 4,4 0,0 4,0"],
    "3": ["0,5 1,6 3,6 4,5 4,4 3,3 4,2 4,1 3,0 1,0 0,1", "2,3 3,3"], "4": ["3,0 3,6 0,2 4,2"],
    "5": ["4,6 0,6 0,3 3,3 4,2 4,1 3,0 0,0"], "6": ["4,6 2,6 0,4 0,1 1,0 3,0 4,1 4,2 3,3 0,3"], "7": ["0,6 4,6 1,0"],
    "8": ["1,3 0,4 0,5 1,6 3,6 4,5 4,4 3,3 1,3 0,2 0,1 1,0 3,0 4,1 4,2 3,3"], "9": ["0,0 2,0 4,2 4,5 3,6 1,6 0,5 0,4 1,3 4,3"],
    "W": ["0,6 1,0 2,4 3,0 4,6"], "L": ["0,6 0,0 4,0"], "S": ["4,5 3,6 1,6 0,5 0,4 4,2 4,1 3,0 1,0 0,1"],
    "N": ["0,0 0,6 4,0 4,6"], "M": ["0,0 0,6 2,3 4,6 4,0"], "K": ["0,0 0,6", "4,6 0,2.5 4,0"], "G": ["4,5 3,6 1,6 0,5 0,1 1,0 3,0 4,1 4,3 2,3"],
    "T": ["0,6 4,6", "2,6 2,0"], "D": ["0,0 0,6 2,6 4,4 4,2 2,0 0,0"], "E": ["4,6 0,6 0,0 4,0", "0,3 3,3"], "O": ["0,1 0,5 1,6 3,6 4,5 4,1 3,0 1,0 0,1"],
    "A": ["0,0 2,6 4,0", "0.7,2 3.3,2"], "B": ["0,0 0,6 3,6 4,5 4,4 3,3 0,3", "3,3 4,2 4,1 3,0 0,0"], "C": ["4,5 3,6 1,6 0,5 0,1 1,0 3,0 4,1"],
    "F": ["4,6 0,6 0,0", "0,3 3,3"], "H": ["0,0 0,6", "4,0 4,6", "0,3 4,3"], "I": ["2,0 2,6"], "J": ["4,6 4,1 3,0 1,0 0,1"],
    "P": ["0,0 0,6 3,6 4,5 4,4 3,3 0,3"], "Q": ["0,1 0,5 1,6 3,6 4,5 4,1 3,0 1,0 0,1", "2.5,1.5 4,0"], "R": ["0,0 0,6 3,6 4,5 4,4 3,3 0,3", "2,3 4,0"],
    "U": ["0,6 0,1 1,0 3,0 4,1 4,6"], "V": ["0,6 2,0 4,6"], "X": ["0,0 4,6", "0,6 4,0"], "Y": ["0,6 2,3 4,6", "2,3 2,0"], "Z": ["0,6 4,6 0,0 4,0"],
    "°": ["1,5 1,6 2,6 2,5 1,5"], "%": ["0,0 4,6", "0,5 1,6", "3,0 4,1"], "+": ["0.5,3 3.5,3", "2,1.5 2,4.5"], "(": ["2,6 1,4.5 1,1.5 2,0"], ")": ["1,6 2,4.5 2,1.5 1,0"],
    "t": ["1,5.5 1,1 2,0 3,0", "0,4 3,4"], "k": ["0,0 0,6", "3,4 0,2 3,0"], "g": ["3,4 1,4 0,3 0,1 1,0 3,0", "3,4 3,-1 2,-2 0,-2"],
    "m": ["0,0 0,4 2,4 2,0", "2,4 4,4 4,0"], ".": ["1,0 1,0.6"], ",": ["1,0.6 0.5,-0.8"], "-": ["0.5,3 3.5,3"], "/": ["0,0 4,6"], ":": ["1,1 1,1.6", "1,3.6 1,4.2"],
}


def letters(text: str, height: float, proud: float, look: int = INK) -> SH.Mesh | None:
    """Raised letters in the x-z plane, the text's middle at 0, standing ``proud`` out of the plane towards -y."""
    u, x0, bars = height / 6.0, 0.0, []
    for ch in str(text):
        for st in _STROKES.get(ch, _STROKES.get(ch.upper(), ())):
            p = np.array([[float(v) for v in q.split(",")] for q in st.split()]) + [x0, -3.0]
            bars += list(zip(p[:-1], p[1:]))
        x0 += 2.6 if ch in " .,:" else 5.6
    if not bars:
        return None
    mid = (x0 - 1.6) / 2
    out = []
    for a, b in bars:
        a, b = (a - [mid, 0]) * u, (b - [mid, 0]) * u
        d = (b - a) / max(1e-12, float(np.linalg.norm(b - a))) * 0.42 * u
        q = np.array([-d[1], d[0]])
        c = np.array([a - d - q, b + d - q, b + d + q, a - d + q])
        R = np.array([np.stack([c[:, 0], np.full(4, y), c[:, 1]], 1) for y in (0.0, -proud * (1 + 0.06 * (len(out) % 4)))])
        out.append(loft(R, look=look))     # (each stroke a hair apart in height: two that cross never share a face)
    return SH.join(*out)


def _rounded(w: float, h: float, r: float, k: int = 4) -> np.ndarray:
    """A rounded oblong's outline (x, z) round 0."""
    a = np.linspace(0, math.pi / 2, k)
    q = np.stack([np.cos(a), np.sin(a)], 1) * r
    out = []
    for j, (sx, sz) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        c, s = [(1, 0), (0, 1), (-1, 0), (0, -1)][j]
        out.append(q @ np.array([[c, s], [-s, c]]) + [sx * (w / 2 - r), sz * (h / 2 - r)])
    return np.vstack(out)


def load_plate(lines, width: float, lv: int = NEAR) -> SH.Mesh:
    """A rated-load plate in the x-z plane, its back at y 0, looking to -y: raised letters (``lines``: one text or a
    few, "WLL 10 t"), four rivets. ``points`` "size" = (width, thickness, height)."""
    lines = [lines] if isinstance(lines, str) else list(lines)
    rows = max(1, len(lines))
    h, t = width * (0.24 + 0.22 * rows), 0.02 * width
    parts = [plate(_rounded(width, h, 0.05 * width), t, 0, 0.3 * t, PLATE).moved(SH._at(0, -t / 2, 0))]
    if lv == NEAR:
        for s in (-1, 1):
            for q in (-1, 1):
                parts.append(turned([(0, 0), (0.022 * width, 0), (0.016 * width, 0.012 * width), (0, 0.016 * width)], 8, FITTING,
                                    M=along((0, -1, 0), (s * 0.45 * width, -t, q * (h / 2 - 0.05 * width)))))
        for i, tx in enumerate(lines):
            m = letters(tx, 0.13 * width, 0.008 * width)
            if m is not None:
                k = min(1.0, 0.80 * width / float(np.ptp(m.verts[:, 0])))
                m = m.moved(np.diag([k, 1.0, k, 1.0]) @ np.eye(4))
                parts.append(m.moved(SH._at(0, -t, (0.5 * (rows - 1) - i) * 0.21 * width)))
    m = _whole(parts)
    m.points = {"size": np.array([width, t, h])}
    return m


def tag(text: str, size: float, lv: int = NEAR) -> SH.Mesh:
    """A sling's tag: an eight-sided plate ``size`` high with its hole on top, the ring in it. ``points`` "eye" 0 = the
    ring's top (inside), the tag hanging down -z, looking to -y and y."""
    t, r = 0.045 * size, 0.09 * size
    a = np.linspace(0, 2 * math.pi, 32 if lv == NEAR else 16, endpoint=False)
    u = np.stack([np.cos(a), np.sin(a)], 1)
    c = np.array([0.0, -0.36 * size])                                # the plate's middle seen from its hole
    k = np.arange(8) * math.pi / 4
    N, d = np.stack([np.cos(k), np.sin(k)], 1), 0.5 * size
    with np.errstate(divide="ignore"):
        q = np.where(u @ N.T > 1e-9, (d + c @ N.T) / (u @ N.T), np.inf)
    ring, wire = 0.20 * size, 0.030 * size
    zh = -(2 * ring + wire) + r * 0.2                               # the hole's middle: the ring runs through it
    parts = [plate(u * q.min(1)[:, None], t, r, 0.25 * t, PLATE).moved(SH._at(0, 0, zh)),
             bar(np.stack([np.cos(a), np.sin(a)], 1) * (ring + wire) + [0, -(ring + wire) + wire], wire, wire, n=6 if lv == NEAR else 4,
                 closed=True, look=FITTING).moved(SH.rot((0, 0, 1), math.pi / 2, (0, 0, 0)))]
    if lv == NEAR and text:
        for s in (0, math.pi):
            m = letters(text, 0.17 * size, 0.012 * size)
            if m is None:
                break
            f = min(1.0, 0.74 * size / float(np.ptp(m.verts[:, 0])))
            parts.append(m.moved(SH.rot((0, 0, 1), s, (0, 0, zh + c[1])) @ np.diag([f, 1, f, 1]) @ SH._at(0, -t / 2, 0)))
    m = _whole(parts)
    m.points = {"eye": np.zeros(3)}
    return m


def stripes(length: float, height: float, pitch: float = 0.0, proud: float = 0.0004) -> SH.Mesh:
    """Dark warning stripes at 45° over a field ``length`` x ``height`` in the x-z plane (middle 0), lying ``proud`` on
    the paint towards -y: the paint under them is the other colour."""
    if min(length, height) < 1e-6:
        return SH.Mesh(np.zeros((0, 3)), np.zeros((0, 3), np.int64), {}, {"corner": np.zeros((0, 3))}, np.zeros(0, np.int8))
    p = pitch or 0.62 * height
    L, h = length / 2, height / 2
    out = []
    for k in range(int(-(L + 2 * h) / p) - 1, int((L + 2 * h) / p) + 2):
        x = k * p
        q = [np.array([x - h, -h]), np.array([x - h + p / 2, -h]), np.array([x + h + p / 2, h]), np.array([x + h, h])]
        for lim, sg in ((-L, 1.0), (L, -1.0)):                       # cut at the field's two ends
            got = []
            for i in range(len(q)):
                a, b = q[i], q[(i + 1) % len(q)]
                ia, ib = sg * (a[0] - lim) >= 0, sg * (b[0] - lim) >= 0
                if ia:
                    got.append(a)
                if ia != ib:
                    got.append(a + (b - a) * (lim - a[0]) / (b[0] - a[0]))
            q = got
            if not q:
                break
        q = [a for i, a in enumerate(q) if np.linalg.norm(a - q[i - 1]) > 1e-6]
        if len(q) < 3:
            continue
        c = np.array(q)
        if np.ptp(c[:, 0]) * np.ptp(c[:, 1]) < 0.01 * p * min(p, length):
            continue
        out.append(loft(np.array([np.stack([c[:, 0], np.full(len(c), y), c[:, 1]], 1) for y in (0.0, -proud)]), look=INK))
    return crisp(SH.join(*out))


# ---------------------------------------------------------------------------------------------------------------------
# shackles

EYE = 1.05                         # a shackle's eyes: their radius ÷ the pin's Ø
FOOT = 0.86                        # up to this much of the eye the bar stands straight: the bolt's head and nut lie on it


@lru_cache(maxsize=256)
def bow_radius(pin: float, jaw: float, inside: float, bar_d: float) -> float:
    """The inside radius of a bow shackle's crown (m): wide as they are made, narrower on a short shackle, so that the bar
    never bends tighter than it is thick."""
    xe, top, b = (jaw + bar_d) / 2, inside + bar_d / 2, bar_d / 2
    most = min(1.42 * xe, max(0.62 * top, 1.02 * xe))
    for R in np.linspace(most, min(xe, most), 24):
        P = _bow_way(jaw, inside, bar_d, "bow", EYE * pin, NEAR, float(R))
        a, c = np.diff(P[:-1], axis=0), np.diff(P[1:], axis=0)
        la, lc = np.linalg.norm(a, axis=1), np.linalg.norm(c, axis=1)
        turn = np.abs(np.arctan2(a[:, 0] * c[:, 1] - a[:, 1] * c[:, 0], np.einsum("ij,ij->i", a, c)))
        if (turn * 1.25 * b < 0.5 * (la + lc)).all():
            break
    return float(R) - b


def _bow_way(jaw: float, inside: float, bar_d: float, style: str, eye: float, lv: int, R: float) -> np.ndarray:
    """The middle line of a shackle's bar from the one eye's underside round the bow to the other's (x, z)."""
    xe, top = (jaw + bar_d) / 2, inside + bar_d / 2
    near = lv == NEAR
    foot = [(-xe, eye * f) for f in ((-0.99, -0.94, -0.82, -0.62, -0.35, 0.0, 0.45, FOOT) if near else (-0.985, -0.6, 0.45, FOOT))]
    if style == "bow" and top - R > 0.25 * R:                      # a round bow, wider than the jaw
        zc, dip = top - R, math.radians(26.0)
        low = (FOOT + 0.35) * eye
        if zc - R * math.sin(dip) < low:
            dip = math.asin(max(-0.5, min(1.0, (zc - low) / R)))
        a = np.linspace(math.pi + dip, math.pi / 2, 14 if near else 4)
        arc = np.stack([R * np.cos(a), zc + R * np.sin(a)], 1)
        head = np.array([math.sin(a[0]), -math.cos(a[0])])
        foot = np.array(foot)
        side = _bend(foot[-1], (0, 1), arc[0], head, 5 if near else 1)
        half = np.vstack([foot, side, arc])
    else:                                                          # straight legs, a half round (or flat) crown
        h = min(xe, 0.72 * top)
        zc = top - h
        foot = [p for p in foot if p[1] < zc - 0.05 * eye]
        a = np.linspace(math.pi, math.pi / 2, 12 if near else 4)
        k = np.linspace(foot[-1][1], zc, 5 if near else 2)[1:-1]
        half = np.vstack([foot, [(-xe, z) for z in k] + [(-xe * 1.0, zc)],
                          np.stack([xe * np.cos(a), zc + h * np.sin(a)], 1)[1:]]) if len(k) else \
            np.vstack([foot, np.stack([xe * np.cos(a), zc + h * np.sin(a)], 1)])
    return np.vstack([half, half[-2::-1] * [-1, 1]])


def _split_pin(r: float, d: float, lv: int) -> SH.Mesh | None:
    """A split pin through a bolt of radius ``r`` (its middle at 0, along z): the eye above, both ends bent open."""
    if lv == FAR:
        return None
    w = 0.5 * d
    out = []
    a = np.linspace(-0.42 * math.pi, 1.42 * math.pi, 9)
    e = 0.9 * d
    eye = np.stack([e * np.cos(a), r + e * 1.5 + e * np.sin(a)], 1)
    out.append(bar(np.vstack([[(w * 0.6, 0)], eye, [(-w * 0.6, 0)]]), w, w, n=5, ends=(0, 0), look=FITTING))
    for s in (-1, 1):
        p = np.array([(s * w * 0.6, 0.0), (s * w * 0.6, -r * 0.98), (s * w * 1.7, -r - 0.8 * d), (s * w * 4.4, -r - 1.5 * d)])
        out.append(bar(p, w * 0.8, w, n=5, look=FITTING))
    return SH.join(*out)


@close_up
@_made_once
def shackle(pin: float, jaw: float, inside: float, bar_d: float, style: str = "bow", pin_kind: str = "safety",
            lv: int = NEAR) -> SH.Mesh:
    """A forged shackle (m): one round bar bent to a bow, its ends forged flat round the pin; a safety bolt with a
    hexagon nut and a split pin, or a screw pin with a collar and an eye. The frame of ``lifting_shapes.shackle``."""
    if lv == CLOSE:
        from . import gear_close
        return gear_close.shackle(pin, jaw, inside, bar_d, style, pin_kind)
    near = lv == NEAR
    b = bar_d / 2
    eye = EYE * pin                                                  # the eyes' radius
    P = _bow_way(jaw, inside, bar_d, style, eye, lv, bow_radius(pin, jaw, inside, bar_d) + b)
    s = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    z = np.minimum(s, s[-1] - s) + P[0, 1]                           # the way from the pin's middle, both sides alike
    q, end = 0.45 * eye, max(2.3 * eye, 1.2 * eye + b)
    f = np.clip((z - q) / (end - q), 0, 1)
    w0, g0 = math.sqrt(eye * eye - q * q), -q / math.sqrt(eye * eye - q * q) * (end - q)
    wide = np.where(z < q, np.sqrt(np.maximum(eye * eye - np.minimum(z, q) ** 2, 0.0)),
                    (2 * f**3 - 3 * f**2 + 1) * w0 + (f**3 - 2 * f**2 + f) * g0 + (3 * f**2 - 2 * f**3) * b)
    deep = b * np.where(z < -0.96 * eye, 0.80, np.where(z < -0.9 * eye, 0.96, 1.0))
    parts = [bar(P, deep, wide, 2.0 + 3.0 * (1 - _ease((z - 0.3 * eye) / (end - 0.3 * eye))), 14 if near else 5,
                 ends=(0.01 * eye, 0.01 * eye))]
    face = jaw / 2 + bar_d                                           # the eyes' outsides
    r = pin / 2
    gap = min(0.02 * pin, 0.0003)                                    # (head and nut lie on the eyes, a hair off)
    nr = 18 if near else 6
    if pin_kind == "safety":
        nut, end = 0.66 * pin, face + 1.22 * pin
        parts.append(turned([(0, -face - gap), (r, -face - gap), (r, end - 0.12 * pin), (0.82 * r, end), (0, end)] if near else
                            [(0, -face - gap), (r, -face - gap), (r, end), (0, end)], nr, FITTING, M=along((1, 0, 0))))
        parts.append(hexagon(1.55 * pin, 0.55 * pin, lv).moved(along((-1, 0, 0), (-face - gap, 0, 0))))
        parts.append(hexagon(1.55 * pin, nut, lv).moved(along((1, 0, 0), (face + gap, 0, 0))))
        if near:
            sp = _split_pin(r, 0.15 * pin, lv)
            parts.append(sp.moved(SH.rot((0, 0, 1), math.pi / 2, (face + gap + nut + 0.24 * pin, 0, 0))))
    else:
        tip = face + 0.14 * pin
        parts.append(turned([(0, -face - gap), (r, -face - gap), (r, tip - 0.08 * pin), (0.86 * r, tip), (0, tip)] if near else
                            [(0, -face - gap), (r, -face - gap), (r, tip), (0, tip)], nr, FITTING, M=along((1, 0, 0))))
        c = 0.22 * pin                                               # the collar, then a flat lug with its hole
        parts.append(turned([(0, 0), (0.80 * pin, 0), (0.80 * pin, 0.7 * c), (0.72 * pin, c), (0, c)] if near else
                            [(0, 0), (0.80 * pin, 0), (0.80 * pin, c), (0, c)], nr, FITTING, M=along((-1, 0, 0), (-face - gap, 0, 0))))
        k = 24 if near else 8
        a = np.linspace(0, 2 * math.pi, k, endpoint=False)
        lug = np.stack([np.cos(a), np.sin(a)], 1) * 0.60 * pin
        lug[:, 0] = np.where(lug[:, 0] > 0, lug[:, 0] * 1.25, lug[:, 0])     # its foot runs into the collar
        parts.append(plate(lug, 0.42 * pin, 0.27 * pin, 0.09 * pin if near else 0.0, FITTING).moved(
            SH._at(-face - gap - c - 0.62 * pin, 0, 0)))
    return _ready(parts, {"pin": (0, 0, 0), "crown": (0, 0, inside)})


# ---------------------------------------------------------------------------------------------------------------------
# links

def link(length: float, width: float, d: float, lv: int = NEAR, weld: bool = True, segs: tuple | None = None) -> SH.Mesh:
    """An oblong link in the x-z plane, its middle at 0 (inside length along z, inside width along x, bar ``d``), with
    the low collar of its butt weld on one side. Its normals are smooth all over."""
    na, n = segs or ((16, 12) if lv == NEAR else (4, 5))
    rc = (width + d) / 2
    h = max(0.0, length + d - 2 * rc) / 2
    a = np.linspace(0, math.pi, na + 1)
    top = np.stack([rc * np.cos(a), h + rc * np.sin(a)], 1)
    rows, thick = [top], [np.ones(na + 1)]
    if weld and h > 0.6 * d and lv == NEAR:
        z = np.array([0.30, 0.16, -0.16, -0.30]) * d
        rows.append(np.stack([np.full(4, -rc), z], 1))
        thick.append(np.array([1.0, 1.045, 1.045, 1.0]))
    rows.append(-top)
    thick.append(np.ones(na + 1))
    P, k = np.vstack(rows), np.concatenate(thick) * d / 2
    if h < 1e-9:                                                     # a round ring: no point twice
        P, k = np.delete(P, (na, 2 * na + 1), 0), np.delete(k, (na, 2 * na + 1))
    return bar(P, k, k, n=n, closed=True, phase=math.pi / n)         # (a flat to its inside: it lies ON what it hangs in)


def master_link(d: float, length: float, width: float, lv: int = NEAR) -> SH.Mesh:
    m = crisp(link(length, width, d, lv), 60.0)
    m.points = {"top": np.array([0.0, 0.0, length / 2]), "bottom": np.array([0.0, 0.0, -length / 2])}
    return m


def _under_bow(x: float, width: float, link_bar: float) -> float:
    """How far over the lowest inside of a link ``width`` wide the inside of a link hung in it lies, ``x`` beside its
    middle: a round bar in the bend."""
    R = width / 2
    q = max(1e-9, R - link_bar / 2)
    return R - math.sqrt(max(0.0, q * q - x * x)) - link_bar / 2


def quad_set(d: float, length: float, width: float, link_bar: float, link_length: float, link_width: float,
             lv: int = NEAR) -> SH.Mesh:
    parts, pts = [link(length, width, d, lv)], {"top": (0, 0, length / 2)}
    zb = -length / 2
    for i, s in enumerate((-1, 1)):
        x = s * width * 0.28
        drop = _under_bow(x, width, link_bar)                     # on the bend beside its lowest place
        z = zb + drop
        parts.append(link(link_length, link_width, link_bar, lv).moved(
            SH.rot((0, 0, 1), math.pi / 2, (x, 0, z - link_length / 2))))
        pts[f"link {i + 1}"] = np.array([x, 0.0, z - link_length])
    m = crisp(SH.join(*parts), 60.0)
    m.points = {k: np.asarray(p, float) for k, p in pts.items()}
    return m


# ---------------------------------------------------------------------------------------------------------------------
# hooks

# A sling hook's forged body in units of its bowl's inside diameter: the inside line (x, z – the bowl's lowest inside at
# 0), the heading (degrees), how deep the steel is there (away from the inside), how wide inside and outside. From the
# neck down the back, under the load and up to the tip: thickest under the load, thinner to the tip.
_BODY = [(.215, 1.78, -90, .43, .43, .43), (.215, 1.62, -91, .43, .43, .43), (.13, 1.36, -115, .43, .44, .41),
         (-.20, 1.10, -141, .45, .47, .38), (-.455, .72, -112, .50, .50, .35), (-.492, .41, -80, .54, .53, .35),
         (-.354, .146, -45, .59, .55, .36), (-.13, .017, -15, .62, .56, .36), (.13, .017, 15, .61, .54, .35),
         (.354, .146, 45, .55, .50, .32), (.485, .38, 76, .47, .44, .28), (.505, .62, 92, .39, .38, .25),
         (.485, .84, 97, .31, .31, .21), (.455, 1.00, 101, .23, .24, .17), (.435, 1.09, 101, .15, .17, .13)]


def _spline(rows, k: int) -> np.ndarray:
    """The rows with ``k`` steps between each two, smooth through every one (Catmull-Rom)."""
    A = np.asarray(rows, float)
    if k < 2:
        return A
    B = np.vstack([2 * A[0] - A[1], A, 2 * A[-1] - A[-2]])
    out = []
    for i in range(len(A) - 1):
        a, b, c, d = B[i:i + 4]
        for t in np.arange(k) / k:
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t**3))
    return np.vstack(out + [A[-1:]])


def _hook_body(a: float, at: float, lv: int) -> SH.Mesh:
    """The forged body, ``a`` = the bowl's inside diameter, its lowest inside at z ``at``."""
    r = _spline(_BODY, 3) if lv == NEAR else np.asarray(_BODY)[[0, 2, 3, 5, 7, 8, 10, 12, 14]]
    h = np.radians(r[:, 2])
    left = np.stack([-np.sin(h), np.cos(h)], 1)                      # to the inside
    P = (r[:, :2] - left * r[:, 3:4] / 2) * a + [0, at]
    return bar(P, r[:, 3] / 2 * a, r[:, 4] / 2 * a, 2.35, 16 if lv == NEAR else 6, wide_out=r[:, 5] / 2 * a,
               ends=(0.0, 0.05 * a))


def _latch(a: float, at: float, lv: int) -> list:
    """A pressed spring latch: a channel of sheet that turns on a pin through the neck and rests inside the tip."""
    p0, p1 = np.array([.20, 1.50]), np.array([.415, 1.045])
    d = (p1 - p0) / np.linalg.norm(p1 - p0)
    q = np.array([-d[1], d[0]])
    way = np.array([p0 - d * .02 + q * .10, p0 + d * .10 + q * .095, p0 + d * .30 + q * .04, p1, p1 + d * .07 - q * .015]) * a + [0, at]
    w = np.array([.30, .30, .25, .19, .16]) * a / 2
    parts = [bar(way, 0.022 * a, w, 4.0, 10 if lv == NEAR else 4, ends=(0, 0), look=FITTING)]
    if lv == NEAR:
        for s in (-1, 1):                                            # its two cheeks round the neck, on the pin
            u = np.linspace(0, 2 * math.pi, 14, endpoint=False)
            o = np.stack([np.cos(u) * .115, np.sin(u) * .115], 1)
            o = o + d * np.clip(o @ d, 0, None)[:, None] * 1.1 + q * np.clip(o @ q, 0, None)[:, None] * 0.35
            parts.append(plate(o * a, 0.035 * a, 0, 0.008 * a, FITTING).moved(SH._at(p0[0] * a, s * 0.238 * a, p0[1] * a + at)))
        parts.append(turned([(0, -.285 * a), (.040 * a, -.285 * a), (.055 * a, -.27 * a), (.055 * a, .27 * a), (.040 * a, .285 * a),
                             (0, .285 * a)], 10, FITTING, M=along((0, 1, 0), (p0[0] * a, 0, p0[1] * a + at))))
    return parts


def _gate(a: float, at: float, lv: int) -> list:
    """A self-locking hook's forged lever: it turns on a pin through the neck, closes the whole mouth and hooks over the
    tip; the small trigger at the back lets it go."""
    way = np.array([(.07, 1.56), (.25, 1.545), (.40, 1.43), (.475, 1.27), (.46, 1.125)]) * a + [0, at]
    r = _spline(np.column_stack([way, np.array([.13, .125, .10, .085, .06]) * a, np.array([.27, .265, .20, .155, .13]) * a]), 2)
    if lv == FAR:
        r = r[::2]
    parts = [bar(r[:, :2], r[:, 2], r[:, 3], 3.0, 12 if lv == NEAR else 5, ends=(.05 * a, .02 * a))]
    if lv == NEAR:
        parts.append(turned([(0, -.31 * a), (.060 * a, -.31 * a), (.075 * a, -.295 * a), (.075 * a, .295 * a), (.060 * a, .31 * a),
                             (0, .31 * a)], 12, FITTING, M=along((0, 1, 0), (.06 * a, 0, 1.56 * a + at))))
        trig = np.array([(-.13, 1.60), (-.235, 1.54), (-.285, 1.43), (-.29, 1.34)]) * a + [0, at]
        parts.append(bar(trig, np.array([.05, .045, .035, .025]) * a, np.array([.13, .12, .11, .09]) * a, 3.0, 8,
                         ends=(0, .01 * a), look=FITTING))
    return parts


def hook_for(chain: float) -> float:
    """``hook``'s size for a grade 8 chain ``chain`` (m): its reach from the pin to the seat is that of real ones
    (95 mm for 7 / 8, 125 for 10, 157 for 13, 189 for 16: ``tasks/0825/SIZES.md``)."""
    return 3.8 * chain


@_made_once
def hook(size: float, latch: bool = True, style: str = "clevis_self_locking", lv: int = NEAR) -> SH.Mesh:
    """A forged sling hook (m) in the frame of ``lifting_shapes.hook``: the bowl's inside is ``hook_seat``'s, the eye or
    the clevis' pin at ``top``."""
    r, near = size, lv == NEAR
    a, at = 1.16 * r, 0.23 * r                                       # the bowl of ``hook_seat``: 0.58 r round
    parts = [_hook_body(a, at, lv)]
    zt = 3.25 * r
    if str(style).startswith("clevis"):                              # the fork: a U from ear to ear, a pin through both
        g, t, R = 0.24 * r, 0.10 * r, 0.33 * r
        y, low = g + t, zt - 0.86 * r
        half = [(-y, zt + 0.99 * R), (-y, zt + 0.93 * R), (-y, zt + 0.80 * R), (-y, zt + 0.58 * R), (-y, zt + 0.30 * R), (-y, zt), (-y, zt - 0.5 * R), (-y, low + 0.30 * r),
                (-0.80 * y, low + 0.09 * r), (-0.40 * y, low)]
        if not near:
            half = [half[i] for i in (0, 3, 5, 7, 9)]
        P = np.array(half + [(-p, q) for p, q in half[::-1]])
        up = P[:, 1] - zt
        wide = np.where(up > 0, np.sqrt(np.maximum(R * R - up * up, 0.0)), R - 0.06 * r * _ease(-up / (0.5 * r)))
        deep = np.where(P[:, 1] < low + 0.2 * r, 0.17 * r, t)
        fork = bar(P, deep, wide, 4.0, 12 if near else 5, ends=(0.015 * R, 0.015 * R))
        parts.append(fork.moved(SH.rot((0, 0, 1), math.pi / 2)))
        e, q = y + t, 0.15 * r
        parts.append(turned([(0, -e - .05 * r), (.88 * q, -e - .05 * r), (q, -e - .02 * r), (q, e + .02 * r), (.88 * q, e + .05 * r),
                             (0, e + .05 * r)], 14 if near else 5, FITTING, M=along((0, 1, 0), (0, 0, zt))))
    else:                                                            # a forged eye in the hook's own plane
        k = 28 if near else 9
        u = np.linspace(0, 2 * math.pi, k, endpoint=False) - math.pi / 2
        c = 0.17 * r
        R = 0.34 * r + c
        foot = _ease(1 - np.abs((u + math.pi / 2 + math.pi) % (2 * math.pi) - math.pi) / 0.9)     # stouter over the neck
        parts.append(bar(np.stack([(R + 0.4 * c * foot) * np.cos(u), zt + (R + 0.4 * c * foot) * np.sin(u)], 1), c * (1 + 0.4 * foot),
                         c * (1.05 + 0.25 * foot), 2.4, 12 if near else 5, closed=True))
        if near:                                                     # the neck widens into it
            z = np.array([2.08, 2.29, 2.44, 2.60, 2.72, 2.80]) * r
            parts.append(bar(np.stack([np.zeros(6), z], 1), np.array([.215, .249, .275, .335, .385, .36]) * r,
                             np.array([.215, .249, .245, .235, .20, .13]) * r, 2.35, 16))
        else:
            parts.append(bar([(0, 2.0 * r), (0, 2.7 * r)], .25 * r, .23 * r, n=5))
    if latch:
        parts += _gate(a, at, lv) if "self" in str(style) else _latch(a, at, lv)
    return _ready(parts, {"seat": (0, 0, 0), "top": (0, 0, zt)})


# ---------------------------------------------------------------------------------------------------------------------
# lifting points

def din580(m: float) -> dict:
    """An eye bolt's sizes (m) for a thread ``m`` (m): the DIN 580 table, between two threads and beyond it in line."""
    M = m * 1000.0
    k = sorted(DIN580)
    T = np.array([DIN580[i] for i in k], float)
    row = [float(np.interp(M, k, T[:, j])) if k[0] <= M <= k[-1] else float(T[0 if M < k[0] else -1, j]) * M /
           (k[0] if M < k[0] else k[-1]) for j in range(T.shape[1])]
    return dict(zip(("collar", "outside", "inside", "foot", "height", "bar", "length"), (x / 1000.0 for x in row)))


@_made_once
def eye_bolt(m: float, lv: int = NEAR) -> SH.Mesh:
    """An eye bolt after DIN 580: a forged ring on a turned collar, the threaded shank under it. The collar's underside at
    0, the ring in the y-z plane; ``points`` "eye" = the ring's middle."""
    s, near = din580(m), lv == NEAR
    c, R, zc = s["collar"] / 2, (s["outside"] + s["inside"]) / 4, s["height"] - s["outside"] / 2
    b, foot = (s["outside"] - s["inside"]) / 4, s["foot"]
    k = 32 if near else 9
    u = np.linspace(0, 2 * math.pi, k, endpoint=False) - math.pi / 2
    f = _ease(1 - np.abs((u + math.pi / 2 + math.pi) % (2 * math.pi) - math.pi) / 1.0)            # stouter at its foot
    ring = bar(np.stack([R * np.cos(u), zc + R * np.sin(u)], 1), b * np.ones(k), b * (1 + 0.45 * f), 2.0, 14 if near else 5,
               closed=True).moved(SH.rot((0, 0, 1), math.pi / 2))
    n = 28 if near else 9
    t = 0.52 * foot                                                  # the collar, then a hollow shoulder up into the ring
    low = zc - s["inside"] / 2                                       # (it ends inside the ring's bar)
    prof = [(0, 0), (0.95 * c, 0), (c, 0.05 * c), (c, t - 0.05 * c), (0.95 * c, t), (0.78 * c, t + 0.30 * (low - t)),
            (0.66 * c, t + 0.60 * (low - t)), (0.55 * c, t + 0.80 * (low - t)), (0, t + 0.82 * (low - t))] if near else \
        [(0, 0), (c, 0), (c, t), (0.55 * c, t + 0.8 * (low - t)), (0, t + 0.8 * (low - t))]
    parts = [ring, turned(prof, n), thread(m, s["length"], lv, BODY)]
    return _ready(parts, {"eye": (0, 0, zc)})


@_made_once
def swivel_point(m: float, lv: int = NEAR) -> SH.Mesh:
    """A swivel lift point (m, for a thread ``m``): a base plate, a forged body that turns on it, a bail on two
    trunnions, the bolt's head in the middle. The base's underside at 0; ``points`` "eye"."""
    near = lv == NEAR
    n = 28 if near else 9
    parts = [turned([(0, 0), (1.44 * m, 0), (1.5 * m, .06 * m), (1.5 * m, .20 * m), (1.42 * m, .27 * m), (0, .27 * m)] if near else
                    [(0, 0), (1.5 * m, 0), (1.5 * m, .27 * m), (0, .27 * m)], n, FITTING),
             turned([(0, .29 * m), (1.22 * m, .29 * m), (1.30 * m, .37 * m), (1.30 * m, .72 * m), (1.18 * m, .88 * m), (.92 * m, .94 * m),
                     (0, .94 * m)] if near else [(0, .28 * m), (1.3 * m, .28 * m), (1.3 * m, .8 * m), (1.0 * m, .94 * m), (0, .94 * m)], n),
             thread(m, 1.6 * m, lv)]
    hd = hexagon(1.5 * m, .30 * m, lv).moved(SH._at(0, 0, .94 * m))
    parts.append(hd)
    b, x, zp = .28 * m, 1.42 * m, .58 * m                            # the bail: on its trunnions, square to the bolt
    top = 2.03 * m
    a = np.linspace(math.pi, 0, 17 if near else 7)
    zc = top - x
    half = np.stack([x * np.cos(a), np.maximum(zc, zp) + (top - max(zc, zp)) * np.sin(a)], 1)
    ends = np.array([(-x, zp - .30 * m), (-x, zp - .12 * m), (-x, zp + .08 * m)])
    P = np.vstack([ends, half[1:-1], ends[::-1] * [-1, 1]])
    up = P[:, 1] - zp
    wide = b + (0.36 * m - b) * (1 - _ease((up + .05 * m) / (0.55 * m)))
    wide[[0, -1]] *= 0.62
    deep = np.full(len(P), b * 0.92)
    parts.append(bar(P, deep, wide, 2.0 + 1.6 * (1 - _ease((up + .05 * m) / (.6 * m))), 14 if near else 5, ends=(.05 * m, .05 * m)))
    if near:
        for s in (-1, 1):
            parts.append(turned([(0, 0), (.27 * m, 0), (.27 * m, .06 * m), (.21 * m, .12 * m), (0, .12 * m)], 14, FITTING,
                                M=along((s, 0, 0), (s * (x + .9 * b), 0, zp))))
    return _ready(parts, {"eye": (0, 0, 1.5 * m)})


@_made_once
def swivel(wll_t: float, lv: int = NEAR) -> SH.Mesh:
    """An in-line swivel (m) in the frame of ``lifting_shapes.swivel``: a forged eye whose shank turns in a housing, the
    lower eye forged on the housing's nut, square to the upper one."""
    s, near = SH._wll_scale(wll_t), lv == NEAR
    Li, Wi, d = 2.2 * s, 1.6 * s, 1.0 * s
    z0 = -(Li + 0.6 * d)
    z1 = z0 - 2.6 * s
    zb = z1 - 0.6 * d - Li / 2                                       # the lower eye's middle
    na = 14 if near else 4
    n = 24 if near else 8

    def eye():
        return link(Li, Wi, d, lv, False, (na, 14 if near else 5))
    parts = [eye().moved(SH._at(0, 0, -Li / 2)), eye().moved(SH.rot((0, 0, 1), math.pi / 2, (0, 0, zb)))]
    up = -Li - 0.35 * d                                              # inside the upper eye's bar
    dn = z1 - 0.25 * d
    if near:
        prof = [(0, up), (.62 * s, up), (.70 * s, up - .25 * s), (.80 * s, z0 - .05 * s), (1.15 * s, z0 - .22 * s),
                (1.20 * s, z0 - .34 * s), (1.20 * s, z0 - .52 * s), (.98 * s, z0 - .56 * s), (.98 * s, z0 - .66 * s)]
        house = [(1.62 * s, z0 - .68 * s), (1.80 * s, z0 - .82 * s), (1.86 * s, z0 - 1.05 * s), (1.86 * s, z0 - 1.62 * s),
                 (1.72 * s, z0 - 1.92 * s), (1.30 * s, z0 - 2.32 * s), (.92 * s, z1 + .02 * s), (.72 * s, dn + .1 * s), (.62 * s, dn),
                 (0, dn)]
        parts += [turned(prof + [(0, z0 - .66 * s)], n), turned([(0, z0 - .60 * s), (.9 * s, z0 - .60 * s)] + house, n)]
    else:
        parts.append(turned([(0, up), (.7 * s, up), (1.2 * s, z0 - .4 * s), (1.85 * s, z0 - .8 * s), (1.85 * s, z0 - 1.7 * s),
                             (.7 * s, dn), (0, dn)], n))
    return _ready(parts, {"top": (0, 0, 0), "bottom": (0, 0, zb - Li / 2)})


def _lug_outline(R: float, drop: float, half: float, lv: int) -> np.ndarray:
    """A lug's outline round its hole (x, z): a round top ``R``, straight sides that touch it, a flat foot ``drop`` under
    the hole, ``half`` wide to each side."""
    g = np.array([half, -drop])                                      # its corner seen from the hole
    q = float(np.hypot(*g))
    c = math.atan2(g[1], g[0])
    th = c + math.acos(min(1.0, R / q))                              # where the side touches the round
    a = np.linspace(-math.pi / 2, math.pi / 2, 19 if lv == NEAR else 7)
    a = a[(np.abs(a - th) > 0.06) & (np.abs(a - c) > 0.06)]
    a = np.sort(np.r_[a, c, th])
    u = np.stack([np.cos(a), np.sin(a)], 1)
    m = np.array([math.cos(th), math.sin(th)])                       # square to the side
    with np.errstate(divide="ignore"):
        r = np.where(a >= th, R, np.where(a >= c, R / np.maximum(u @ m, 1e-9), drop / np.maximum(-u[:, 1], 1e-9)))
    right = u * r[:, None]
    return np.vstack([right, right[-2:0:-1] * [-1, 1]])


def _foot_weld(half: float, t: float, z: float, leg: float, lv: int, edge: float = 0.0, lean: float = 0.0) -> SH.Mesh:
    """The weld all round the foot of a plate ``t`` thick and 2 x ``half`` long that stands on z ``z``: it goes round the
    plate's corners (broken by ``edge``) in one go. ``lean``: how much the plate's two ends lean in, per metre up."""
    e = max(edge, 0.02 * leg)
    near = lv == NEAR
    P, O = [], []
    turn = np.linspace(0, math.pi / 2, 4 if near else 2)
    for k, L in enumerate((2 * half, t, 2 * half, t)):
        o = np.array([(0, -1), (1, 0), (0, 1), (-1, 0)][k], float)
        d = np.array([-o[1], o[0]])                                  # the way along this side
        at = o * (t / 2 if k % 2 == 0 else half)
        n = max(2, int((L - 2 * e) / (2.6 * leg)) + 1) if near else 2
        for q in np.linspace(-(L / 2 - e), L / 2 - e, n)[:-1]:
            P.append(at + d * q)
            O.append(o)
        for f in turn[:-1]:                                          # the corner after it
            P.append(at + d * (L / 2 - e) + e * (d * f - o * f) / turn[-1])
            O.append(o * math.cos(f) + d * math.sin(f))
        P.append(at + d * L / 2 - o * e)
        O.append(d)
    P, O = np.array(P), np.array(O)
    keep = np.r_[True, (np.linalg.norm(np.diff(P, axis=0), axis=1) + np.linalg.norm(np.diff(O, axis=0), axis=1)) > 1e-9]
    if np.allclose(P[0], P[-1]) and np.allclose(O[0], O[-1]):
        keep[-1] = False
    P, O = P[keep], O[keep]
    up = np.column_stack([-lean * P[:, 0] / half, np.zeros(len(O)), np.ones(len(O))])
    return _fillet(np.column_stack([P, np.full(len(P), z)]), up / np.linalg.norm(up, axis=1)[:, None],
                   np.column_stack([O, np.zeros(len(O))]), leg, True, lv)


def _lean(outline) -> float:
    """How much the side of ``_lug_outline``'s plate leans in, per metre up."""
    O = np.asarray(outline)
    i = int(np.argmin(np.hypot(O[:, 0] - O[:, 0].max(), O[:, 1] - O[:, 1].min())))
    up = O[(O[:, 0] > 0) & (O[:, 1] > O[i, 1] + 1e-9)]
    j = up[np.argmin(up[:, 1])]
    return float((O[i, 0] - j[0]) / (j[1] - O[i, 1]))


@_made_once
def padeye(wll_t: float, base: bool = True, lv: int = NEAR) -> SH.Mesh:
    """A welded padeye (m) in the frame of ``lifting_shapes.padeye``: one plate with a round top and a wider foot, bored
    for the pin, a cheek plate welded on each side, all welded to its base plate (``base``)."""
    s, near = SH._wll_scale(wll_t), lv == NEAR
    hole, R, t = 0.682 * s, 2.4 * s, 1.3 * s
    foot = 0.9 * s if base else 0.0
    zc = foot + 3.0 * s
    leg = 0.34 * s                                                   # the welds
    half = 3.0 * s if base else 2.75 * s                             # half the plate's foot
    outline = _lug_outline(R, 3.0 * s, half, lv)
    parts = [plate(outline, t, hole, 0.09 * s if near else 0.0).moved(SH._at(0, 0, zc))]
    ck, ct = 1.55 * s, 0.6 * s
    a = np.linspace(0, 2 * math.pi, 22 if near else 8, endpoint=False)
    c = np.stack([np.cos(a), np.sin(a)], 1)
    for y in (-1, 1):
        parts.append(plate(c * ck, ct + 0.02 * s, hole, 0.08 * s if near else 0.0).moved(SH._at(0, y * (t + ct - 0.02 * s) / 2, zc)))
        if near:
            ring = np.stack([c[:, 0] * ck, np.full(len(c), y * t / 2), zc + c[:, 1] * ck], 1)
            parts.append(_fillet(ring, np.tile([0.0, y, 0.0], (len(c), 1)), np.column_stack([c[:, 0], 0 * a, c[:, 1]]),
                                 0.85 * leg, True, lv))
    if base:
        parts.append(plate(_rounded(9.6 * s, 5.76 * s, 0.35 * s, 4 if near else 2), foot, 0, 0.08 * s if near else 0.0).moved(
            SH.rot((1, 0, 0), math.pi / 2, (0, 0, foot / 2))))
    if near:                                                         # all round the plate's foot
        parts.append(_foot_weld(half, t, foot, leg, lv, 0.09 * s, _lean(outline)))
    return _ready(parts, {"eye": (0, 0, zc), "base": (0, 0, 0)})


def lug_height(pin: float) -> float:
    """How far over the surface the hole of the lug under a shackle ``pin`` lies: the shackle's eyes and its nut turn
    free of the surface and of the weld."""
    return 1.35 * pin


@_made_once
def lug(pin: float, jaw: float, lv: int = NEAR) -> SH.Mesh:
    """A plain lug welded on a load that has no lifting eyes (m), for the shackle ``pin`` / ``jaw``: a plate in the x-z
    plane, 0.78 of the jaw thick, its bore a little over the pin. The surface at 0, z out of it; ``points`` "eye"."""
    near = lv == NEAR
    t, zc = 0.78 * jaw, lug_height(pin)
    bore = pin / 2 + min(0.003, max(0.001, 0.015 * pin))
    R, half = 1.15 * pin, 1.75 * pin
    outline = _lug_outline(R, zc, half, lv)
    parts = [plate(outline, t, bore, 0.05 * pin if near else 0.0).moved(SH._at(0, 0, zc))]
    parts.append(_foot_weld(half, t, 0.0, 0.25 * pin, lv, 0.05 * pin, _lean(outline)))
    return _ready(parts, {"eye": (0, 0, zc)})
