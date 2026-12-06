"""The shapes of lifting gear made from numbers (task 0479, Lifting G1; study 0458 section E) – plain Python + NumPy, no
Blender, no STEP.

Every item is a few swept circles and boxes: a bow / D shackle with a safety pin (nut + cotter) or a screw pin, a chain
link (EN 818-2 proportions: inside length 3 d, inside width 1.35 d), the far-away chain tube with a link pattern
(owner's pick 11: links near the camera as instances, a tube far away – G2 / G3 switch them by Geometry Nodes), a master
link, a quad set (master link + 2 intermediate links), hooks, an eye bolt, a swivel lift point, a beam clamp and the
manual chain / lever hoist bodies. Each function returns a :class:`Mesh` – vertices (n x 3, m) and TRIANGLES
(m x 3) – in the item's own frame, as said in its docstring. Blender only writes them (G2: ``foreach_set``).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np


@dataclass
class Mesh:
    verts: np.ndarray                         # (n, 3) float, m
    tris: np.ndarray                          # (m, 3) int
    points: dict = field(default_factory=dict)     # named points of the item (its own frame, m): seats, pins, ends
    attrs: dict = field(default_factory=dict)      # per-vertex attributes (the chain tube's ``along``)

    @property
    def triangles(self) -> int:
        return int(len(self.tris))

    def moved(self, M) -> "Mesh":
        M = np.asarray(M, float)
        v = self.verts @ M[:3, :3].T + M[:3, 3]
        pts = {k: (M @ np.r_[np.asarray(p, float), 1.0])[:3] for k, p in self.points.items()}
        return Mesh(v, self.tris.copy(), pts, {k: a.copy() for k, a in self.attrs.items()})


def _mesh(verts, faces) -> Mesh:
    """Polygons (any size, convex) to triangles (fans); triangles of no area (a tube's end drawn to a point, a path
    with a point twice) are left out – they would give a normal of NaN."""
    tris = []
    for f in faces:
        for i in range(1, len(f) - 1):
            tris.append((f[0], f[i], f[i + 1]))
    V = np.asarray(verts, float).reshape(-1, 3)
    T = np.asarray(tris, np.int64).reshape(-1, 3)
    if len(T):
        a = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1)
        T = T[a > 1e-14]
    return Mesh(V, T)


def join(*parts: Mesh) -> Mesh:
    V, T, off, pts = [], [], 0, {}
    for p in parts:
        V.append(p.verts)
        T.append(p.tris + off)
        off += len(p.verts)
        pts.update(p.points)
    return Mesh(np.vstack(V), np.vstack(T), pts)


def rot(axis, ang, at=(0.0, 0.0, 0.0)) -> np.ndarray:
    a = np.asarray(axis, float) / np.linalg.norm(axis)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    M = np.eye(4)
    M[:3, :3] = np.eye(3) + math.sin(ang) * K + (1 - math.cos(ang)) * K @ K
    M[:3, 3] = np.asarray(at, float)
    return M


def _frame(P):
    """Tangents, normals, binormals along a polyline (parallel transport)."""
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    ref = np.array([0.0, 0.0, 1.0]) if abs(T[0][2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    N = [np.cross(T[0], ref)]
    N[0] /= np.linalg.norm(N[0])
    for i in range(1, len(P)):
        n = N[-1] - T[i] * float(N[-1] @ T[i])
        N.append(n / np.linalg.norm(n))
    N = np.array(N)
    return T, N, np.cross(T, N)


def tube(path, r, n: int = 10, closed: bool = False, r_end: float | None = None) -> Mesh:
    """A tube of radius r (or r -> r_end along it) along a path; ``closed``: a ring, else capped ends."""
    P = np.asarray(path, float)
    _, N, B = _frame(P)
    m = len(P)
    rs = np.linspace(r, r if r_end is None else r_end, m)
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    V = (P[:, None, :] + rs[:, None, None] * (np.cos(a)[None, :, None] * N[:, None, :]
                                              + np.sin(a)[None, :, None] * B[:, None, :])).reshape(-1, 3)
    F = []
    for i in range(m if closed else m - 1):
        j = (i + 1) % m
        for k in range(n):
            F.append((i * n + k, i * n + (k + 1) % n, j * n + (k + 1) % n, j * n + k))
    if not closed:
        V = np.vstack([V, P[0], P[-1]])
        c0, c1 = len(V) - 2, len(V) - 1
        for k in range(n):
            F.append((c0, (k + 1) % n, k))
            F.append((c1, (m - 1) * n + k, (m - 1) * n + (k + 1) % n))
    return _mesh(V, F)


def cyl(a, b, r, n: int = 16) -> Mesh:
    return tube([a, b], r, n)


def box(c, size) -> Mesh:
    c, s = np.asarray(c, float), np.asarray(size, float) / 2
    V = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]) * s + c
    F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return _mesh(V, F)


def stadium(length_in: float, width_in: float, d: float, n_arc: int = 10, n: int = 8) -> Mesh:
    """An oblong ring in the x-z plane, its middle at 0: inside length along z, inside width along x, bar d."""
    rc = (width_in + d) / 2
    s = max(0.0, length_in + d - 2 * rc)
    pts = [(rc * math.cos(math.pi * k / n_arc), 0.0, s / 2 + rc * math.sin(math.pi * k / n_arc))
           for k in range(n_arc + 1)]
    pts += [(rc * math.cos(math.pi + math.pi * k / n_arc), 0.0, -s / 2 + rc * math.sin(math.pi + math.pi * k / n_arc))
            for k in range(n_arc + 1)]
    return tube(pts, d / 2, n=n, closed=True)


# ---------------------------------------------------------------------------------------------------------------------
# chain

def chain_link(d: float) -> Mesh:
    """One short-link chain link (bar d, m): inside length 3 d along z, inside width 1.35 d along x, middle at 0."""
    m = stadium(3.0 * d, 1.35 * d, d)
    m.points = {"top": np.array([0.0, 0.0, 1.5 * d]), "bottom": np.array([0.0, 0.0, -1.5 * d])}
    return m


def chain_along(a, b, d: float, phase: float = 0.0) -> list:
    """The links' 4 x 4 matrices from ``a`` to ``b`` (m): one per pitch (3 d), every other turned 90° about the chain;
    ``phase`` (m) runs the links along it (a hoist's chain moving). For instancing ``chain_link(d)``."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    p = 3.0 * d
    L = float(np.linalg.norm(b - a))
    if L < 1e-9:
        return []
    z = (b - a) / L
    x = np.cross(z, [0.0, 0.0, 1.0]) if abs(z[2]) < 0.99 else np.array([1.0, 0.0, 0.0])
    x /= np.linalg.norm(x)
    y = np.cross(z, x)
    off = phase % (2 * p)
    first = int(math.floor(-off / p))
    out = []
    i = first
    while True:
        s = off + p * (i + 0.5)
        if s > L + 1e-9:
            break
        if s >= -1e-9:
            ang = (math.pi / 2) * (i % 2)
            xr = x * math.cos(ang) + y * math.sin(ang)
            M = np.eye(4)
            M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = xr, np.cross(z, xr), z, a + z * s
            out.append(M)
        i += 1
    return out


def chain_tube(length: float, d: float, per_link: int = 4, n: int = 8) -> Mesh:
    """The chain seen from far away: a tube along z from 0 to ``length`` whose flat cross-section (3.35 d x d, the links'
    outside) turns 90° every pitch – the link pattern – with ``along`` (m) per vertex for a material's stripes."""
    p = 3.0 * d
    steps = max(2, int(math.ceil(length / p * per_link)) + 1)
    zs = np.linspace(0.0, length, steps)
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    w, t = 1.675 * d, 0.5 * d
    V = []
    for z in zs:
        k = int(z // p)
        turn = (k % 2) * math.pi / 2
        c, s = math.cos(turn), math.sin(turn)
        for ang in a:
            x0, y0 = w * math.cos(ang), t * math.sin(ang)
            V.append((x0 * c - y0 * s, x0 * s + y0 * c, z))
    F = []
    for i in range(steps - 1):
        for k in range(n):
            F.append((i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k))
    m = _mesh(V, F)
    m.attrs["along"] = np.repeat(zs, n)
    m.points = {"top": np.array([0.0, 0.0, 0.0]), "bottom": np.array([0.0, 0.0, length])}
    return m


# ---------------------------------------------------------------------------------------------------------------------
# fittings

def shackle(pin: float, jaw: float, inside: float, bar: float, style: str = "bow", pin_kind: str = "safety") -> Mesh:
    """A shackle in its own frame (m): x = the pin's axis (its middle at 0), z = towards the bow's crown (the leg).
    ``points``: "pin" (0), "crown" (the bow's inner crown – where the leg hangs)."""
    xe = jaw / 2 + bar / 2
    A = xe * (1.55 if style == "bow" else 1.0)
    z1 = 0.45 * inside if style == "bow" else max(0.0, inside - xe)
    path = [(-xe, 0.0, z1 * k / 6) for k in range(7)]
    top = inside + bar / 2 - z1
    for k in range(1, 25):
        ang = math.pi - math.pi * k / 24
        wdt = A if style == "bow" else xe
        x = wdt * math.cos(ang)
        z = z1 + top * math.sin(ang)
        if style == "bow" and (k < 5 or k > 19):
            t = (k if k < 5 else 24 - k) / 5
            x = (xe + (A - xe) * t) * math.copysign(1, x)
        path.append((x, 0.0, z))
    path += [(xe, 0.0, z1 * k / 6) for k in range(6, -1, -1)]
    eye_r = bar * 0.95
    parts = [tube(path, bar / 2, n=10)]
    for s in (-1, 1):
        parts.append(tube([(s * xe, eye_r * math.cos(t), eye_r * math.sin(t))
                           for t in np.linspace(0, 2 * math.pi, 17)[:-1]], bar * 0.4, n=8, closed=True))
    ext = xe + bar * 0.9
    parts.append(cyl((-ext, 0, 0), (ext, 0, 0), pin / 2))
    if pin_kind == "safety":
        parts.append(cyl((ext, 0, 0), (ext + pin * 0.7, 0, 0), pin * 0.75, n=6))
        parts.append(cyl((ext + pin * 0.35, -pin * 0.9, 0), (ext + pin * 0.35, pin * 0.9, 0), pin * 0.1, n=6))
        parts.append(cyl((-ext - pin * 0.35, 0, 0), (-ext, 0, 0), pin * 0.8, n=12))
    else:
        parts.append(cyl((-ext - pin * 0.5, 0, 0), (-ext, 0, 0), pin * 0.85, n=12))
        parts.append(tube([(-ext - pin * 0.25, pin * 0.45 * math.sin(t), pin * 1.25 + pin * 0.45 * math.cos(t))
                           for t in np.linspace(0, 2 * math.pi, 13)[:-1]], pin * 0.1, n=6, closed=True))
    m = join(*parts)
    m.points = {"pin": np.zeros(3), "crown": np.array([0.0, 0.0, inside])}
    return m


def shackle_of(wll_t: float, style: str = "bow", pin_kind: str = "safety") -> Mesh:
    """A built-in shackle's shape by its WLL (t)."""
    from . import lifting_gear as LG
    r = LG.shackle_numbers(wll_t, style)
    return shackle(r["pin"] / 1000, r["inside_width"] / 1000, r["inside_length"] / 1000, r["bow"] / 1000, style,
                   pin_kind)


def master_link(bar: float, length_in: float, width_in: float) -> Mesh:
    """A master link (m), its middle at 0, long along z; ``points`` "top" / "bottom" = its inner ends (the hook's seat,
    where the legs hang)."""
    m = stadium(length_in, width_in, bar, 12)
    m.points = {"top": np.array([0.0, 0.0, length_in / 2]), "bottom": np.array([0.0, 0.0, -length_in / 2])}
    return m


def quad_set(bar: float, length_in: float, width_in: float, link_bar: float, link_length: float,
             link_width: float) -> Mesh:
    """A master link + two intermediate links hanging from its bottom (m). ``points``: "top" (the hook's seat),
    "link 1" / "link 2" (each intermediate link's inner bottom: two legs each)."""
    m = master_link(bar, length_in, width_in)
    zb = -length_in / 2
    parts = [m]
    pts = {"top": m.points["top"]}
    for i, s in enumerate((-1, 1)):
        x = s * width_in * 0.28
        c = (x, 0.0, zb - link_length / 2 + link_bar * 0.2)
        parts.append(stadium(link_length, link_width, link_bar, 10).moved(rot((0, 0, 1), math.pi / 2, c)))
        pts[f"link {i + 1}"] = np.array([x, 0.0, zb - link_length + link_bar * 0.2])
    out = join(*parts)
    out.points = pts
    return out


def hook(size: float, latch: bool = True, style: str = "clevis_self_locking") -> Mesh:
    """A hook (m): the load seat at 0, its eye / clevis up along z; ``size`` = the throat's radius scale."""
    r = size
    path = [(0.0, 0.0, 2.6 * r - 0.9 * r * k / 4) for k in range(5)]
    for k in range(1, 23):
        ang = math.pi / 2 + (math.pi * 1.55) * k / 22
        path.append((0.9 * r * math.cos(ang), 0.0, 0.9 * r + 0.9 * r * math.sin(ang) - 0.09 * r))
    parts = [tube(path, 0.32 * r, n=10, r_end=0.16 * r)]
    if style.startswith("clevis"):
        for s in (-1, 1):
            parts.append(box((0, s * 0.22 * r, 3.05 * r), (0.5 * r, 0.12 * r, 0.9 * r)))
        parts.append(cyl((0, -0.32 * r, 3.2 * r), (0, 0.32 * r, 3.2 * r), 0.12 * r, n=10))
    else:
        parts.append(stadium(0.6 * r, 0.6 * r, 0.25 * r).moved(rot((0, 0, 1), math.pi / 2, (0, 0, 3.25 * r))))
    if latch:
        parts.append(cyl((-0.1 * r, 0, 1.9 * r), (0.85 * r, 0, 1.25 * r), 0.06 * r, n=6))
    m = join(*parts)
    m.points = {"seat": np.zeros(3), "top": np.array([0.0, 0.0, 3.25 * r])}
    return m


def eye_bolt(m: float) -> Mesh:
    """An eye bolt (DIN 580-like) for thread M (m in metres): the collar's underside at 0, the eye up along z in the
    y-z plane, the shank down. ``points`` "eye" = the eye's middle."""
    ring = tube([(0.0, 1.0 * m * math.cos(t), 1.25 * m + 1.0 * m * math.sin(t))
                 for t in np.linspace(0, 2 * math.pi, 25)[:-1]], 0.32 * m, n=10, closed=True)
    out = join(ring, cyl((0, 0, 0), (0, 0, 0.18 * m), 1.0 * m), cyl((0, 0, -1.5 * m), (0, 0, 0), 0.5 * m))
    out.points = {"eye": np.array([0.0, 0.0, 1.25 * m])}
    return out


def swivel_point(m: float) -> Mesh:
    """A swivel lift point for thread M: a round base, a bow that turns about the bolt; ``points`` "eye"."""
    base = cyl((0, 0, 0), (0, 0, 0.6 * m), 1.5 * m, n=20)
    bow = tube([(1.2 * m * math.cos(t), 0.0, 0.6 * m + 1.4 * m * math.sin(t)) for t in np.linspace(0, math.pi, 17)],
               0.3 * m, n=10)
    out = join(base, bow, cyl((0, 0, -1.6 * m), (0, 0, 0), 0.5 * m))
    out.points = {"eye": np.array([0.0, 0.0, 1.5 * m])}
    return out


def beam_clamp(flange_b: float, flange_t: float) -> Mesh:
    """A beam clamp under a flange (the flange's underside middle at 0, the beam along x). ``points`` "eye" = where the
    hoist's top hook hangs."""
    w = flange_b
    parts = []
    for s in (-1, 1):
        parts.append(box((0, s * (w / 2 + 0.012), 0.008), (0.06, 0.02, flange_t + 0.05)))
        parts.append(box((0, s * (w / 2 - 0.01), flange_t / 2 + 0.03), (0.06, 0.05, 0.016)))
        parts.append(box((0, s * w * 0.3, -0.04), (0.07, w * 0.5, 0.025)))
    parts.append(cyl((0, -w / 2 - 0.05, -0.04), (0, w / 2 + 0.05, -0.04), 0.01))
    parts.append(stadium(0.05, 0.04, 0.016).moved(rot((0, 0, 1), math.pi / 2, (0, 0, -0.1))))
    m = join(*parts)
    m.points = {"eye": np.array([0.0, 0.0, -0.133])}
    return m


def hoist(headroom: float, wll_t: float, kind: str = "chain_hoist") -> Mesh:
    """A manual chain hoist's or lever hoist's body with its top hook (m): the top hook's seat at 0, the body below.
    ``points``: "out" = where the load chain leaves the body, "hand" = the hand wheel's middle (chain hoist), "lever"
    = the lever's end (lever hoist). The chains themselves are drawn by ``chain_along`` / ``chain_tube`` from
    ``lifting_hoist.Hoist.chains``; the bottom hook by ``hook``."""
    s = 0.10 + 0.05 * math.sqrt(wll_t)
    top_h = 0.22 * headroom
    parts = [stadium(0.25 * s, 0.25 * s, 0.1 * s).moved(rot((0, 0, 1), math.pi / 2, (0, 0, -0.1 * s))),
             cyl((0, 0, -0.2 * s), (0, 0, -top_h), 0.12 * s)]
    zc = -top_h - s * 0.9
    parts += [box((0, 0, zc), (1.0 * s, 0.9 * s, 1.6 * s)),
              cyl((0, -0.45 * s, zc), (0, -0.75 * s, zc), 0.85 * s, n=24),
              cyl((0, 0.45 * s, zc), (0, 0.6 * s, zc), 0.7 * s, n=24)]
    pts = {"out": np.array([0.0, 0.0, zc - 0.8 * s])}
    if kind == "lever_hoist":
        parts += [cyl((0, -0.75 * s, zc), (0.0, -0.85 * s, zc - 3.2 * s), 0.12 * s),
                  cyl((0, -0.85 * s, zc - 3.2 * s), (0, -0.85 * s, zc - 3.6 * s), 0.18 * s)]
        pts["lever"] = np.array([0.0, -0.85 * s, zc - 3.6 * s])
    else:
        pts["hand"] = np.array([0.0, -0.75 * s, zc])
    m = join(*parts)
    m.points = pts
    return m


# ---------------------------------------------------------------------------------------------------------------------
# task 0544 (Lifting G2p): the kinds G1 had no shape for – crane hook block, fixed point, in-line swivel, wire rope leg,
# round sling, spreader beam / frame, welded padeye, a group (a set used as one piece). Sizes from the item's WLL (t) the
# way ``shackle_of`` does (a size scale ~ sqrt(WLL)); every part a closed solid.

def _wll_scale(wll_t: float) -> float:
    """A size scale (m) from a WLL (t): the pin of a shackle of that WLL (the 0232 rule, 9.8 mm x sqrt(WLL))."""
    return 0.0098 * math.sqrt(max(float(wll_t), 0.05))


def plate_ring(c, r_in: float, r_out: float, t: float, a0: float = 0.0, a1: float = 2 * math.pi, n: int = 24) -> Mesh:
    """A flat ring (or a piece of one, from angle a0 to a1 – 0 = +x, pi/2 = +z) in the x-z plane round ``c``, ``t``
    thick along y: a padeye's cheek, a sheave's side. Closed (ends capped when it is a piece)."""
    c = np.asarray(c, float)
    whole = abs(a1 - a0) >= 2 * math.pi - 1e-9
    k = n if whole else n + 1
    a = np.linspace(a0, a1, k, endpoint=not whole)
    V = []
    for y in (-t / 2, t / 2):
        for r in (r_in, r_out):
            V += [(c[0] + r * math.cos(x), c[1] + y, c[2] + r * math.sin(x)) for x in a]
    # rings: 0 = inside front, 1 = outside front, 2 = inside back, 3 = outside back
    F = []
    rng = range(k) if whole else range(k - 1)
    for i in rng:
        j = (i + 1) % k
        F += [(0 * k + i, 1 * k + i, 1 * k + j, 0 * k + j),      # front face
              (2 * k + j, 3 * k + j, 3 * k + i, 2 * k + i),      # back face
              (1 * k + i, 3 * k + i, 3 * k + j, 1 * k + j),      # outside
              (0 * k + j, 2 * k + j, 2 * k + i, 0 * k + i)]      # inside
    if not whole:
        for i in (0, k - 1):
            F.append((0 * k + i, 2 * k + i, 3 * k + i, 1 * k + i))
    return _mesh(V, F)


def padeye(wll_t: float, base: bool = True) -> Mesh:
    """A welded padeye (m): a lug in the x-z plane with a round top and a hole, two cheek rings round the hole, on a
    base plate (``base``). The base's underside at 0, z up. ``points`` "eye" = the hole's middle (the shackle pin)."""
    s = _wll_scale(wll_t)
    r_hole = 0.62 * s * 1.1                    # the pin's hole, a little over the pin
    R = 2.4 * s                                # the lug's round top
    t = 1.3 * s                                # plate thickness
    plate_t = 0.9 * s if base else 0.0
    zc = plate_t + 3.0 * s                     # the hole's middle
    parts = [plate_ring((0, 0, zc), r_hole, R, t, n=28),
             box((0, 0, plate_t + (zc - r_hole - plate_t) / 2), (2 * R, t, zc - r_hole - plate_t)),
             plate_ring((0, 0, zc), r_hole, 1.55 * s, t + 1.2 * s, n=24)]          # cheeks round the hole
    if base:
        parts.append(box((0, 0, plate_t / 2), (4.0 * R, 2.4 * R, plate_t)))
    m = join(*parts)
    m.points = {"eye": np.array([0.0, 0.0, zc]), "base": np.zeros(3)}
    return m


def crane_hook_block(wll_t: float, sheaves: int = 2) -> Mesh:
    """A crane's hook block (m): side plates round ``sheaves`` sheaves, a crosshead below and a big single hook that
    turns in it. The hook's seat at 0, the block up along z; the hook is about as tall as the block (study 0503: the
    block looked too small beside its hook – here the hook is sized from the block). ``points`` "seat", "top"."""
    r = 0.028 * float(max(wll_t, 1.0)) ** 0.4          # the hook's throat scale: 0.07 m at 10 t, 0.18 m at 100 t
    R = 0.95 * r                                       # sheave radius (the hook as big as the block)
    n = max(1, int(sheaves))
    w = 0.38 * r                                       # one sheave's width
    span = n * w + (n + 1) * 0.08 * r
    zc = 3.25 * r + 0.55 * r + 0.9 * r + 1.15 * R      # the sheaves' axle
    parts = []
    for s in (-1, 1):                                  # side plates: round top, straight sides down to the crosshead
        yp = s * (span / 2 + 0.09 * r)
        parts.append(cyl((0, yp - 0.09 * r, zc), (0, yp + 0.09 * r, zc), 1.32 * R, n=28))
        parts.append(box((0, yp, zc - 0.75 * R), (2.64 * R, 0.18 * r, 1.5 * R)))
    y0 = -span / 2 + 0.08 * r + w / 2
    for i in range(n):                                 # sheaves with a rope groove (a thinner middle)
        y = y0 + i * (w + 0.08 * r)
        parts.append(cyl((0, y - w / 2, zc), (0, y - w / 6, zc), R, n=28))
        parts.append(cyl((0, y - w / 6, zc), (0, y + w / 6, zc), 0.86 * R, n=28))
        parts.append(cyl((0, y + w / 6, zc), (0, y + w / 2, zc), R, n=28))
    parts.append(cyl((0, -span / 2 - 0.3 * r, zc), (0, span / 2 + 0.3 * r, zc), 0.22 * r, n=12))     # axle
    zx = zc - 1.5 * R - 0.25 * r                       # the crosshead under the plates
    parts.append(box((0, 0, zx), (2.3 * R, span + 0.36 * r, 0.5 * r)))
    parts.append(cyl((0, 0, zx - 0.25 * r), (0, 0, 3.25 * r), 0.38 * r, n=16))       # the hook's shank + nut
    parts.append(cyl((0, 0, zx + 0.25 * r), (0, 0, zx + 0.5 * r), 0.55 * r, n=6))
    parts.append(hook(r, True, "eye_latch"))
    m = join(*parts)
    m.points = {"seat": np.zeros(3), "top": np.array([0.0, 0.0, zc + 1.32 * R])}
    return m


def fixed_point(wll_t: float, length: float | None = None) -> Mesh:
    """A fixed lifting point (m): a short I-beam along x with a padeye welded under its bottom flange. The padeye's hole
    ``points`` "eye"; the beam's underside at 0."""
    s = _wll_scale(wll_t)
    h = max(0.08, 5.0 * s)                             # beam depth (the padeye must read beside it)
    b = 0.55 * h
    tf, tw = 0.07 * h, 0.045 * h
    L = length or 3.2 * h
    beam = [box((0, 0, tf / 2), (L, b, tf)), box((0, 0, h / 2), (L, tw, h - 2 * tf)), box((0, 0, h - tf / 2), (L, b, tf))]
    pe = padeye(wll_t, base=False)
    eye_z = -float(pe.points["eye"][2])
    pe = pe.moved(rot((1, 0, 0), math.pi, (0, 0, 0)))  # hanging down from the flange
    m = join(*beam, pe)
    m.points = {"eye": np.array([0.0, 0.0, eye_z])}
    return m


def swivel(wll_t: float) -> Mesh:
    """An in-line swivel (m): an eye on top, a round bearing body, an eye below turned 90° (the lower eye turns freely).
    The top eye's inner top at 0, the swivel hanging down along -z. ``points`` "top", "bottom"."""
    s = _wll_scale(wll_t)
    bar = 1.0 * s
    Li, Wi = 2.2 * s, 1.6 * s                          # each eye's inside
    z_top_eye = -(Li / 2)
    body_h = 2.6 * s
    zb0 = -(Li + bar * 0.6)
    zb1 = zb0 - body_h
    z_bot_eye = zb1 - bar * 0.6 - Li / 2
    parts = [stadium(Li, Wi, bar, 12).moved(rot((0, 0, 1), 0.0, (0, 0, z_top_eye))),
             cyl((0, 0, zb0 + 0.2 * bar), (0, 0, zb0 - 0.35 * body_h), 1.55 * s, n=20),
             cyl((0, 0, zb0 - 0.35 * body_h), (0, 0, zb1), 1.9 * s, n=20),           # the bearing housing
             cyl((0, 0, zb1), (0, 0, zb1 - 0.25 * bar), 1.0 * s, n=16),
             stadium(Li, Wi, bar, 12).moved(rot((0, 0, 1), math.pi / 2, (0, 0, z_bot_eye)))]
    m = join(*parts)
    m.points = {"top": np.zeros(3), "bottom": np.array([0.0, 0.0, z_bot_eye - Li / 2])}
    return m


def _teardrop(d: float, inside: float, n: int = 20) -> list:
    """The middle line of a rope's eye round a thimble: a teardrop in the x-z plane, its point at 0, round end up."""
    R = inside / 2 + d / 2
    zc = inside * 1.05 + d
    out = []
    a0 = math.asin(min(0.95, R / zc))
    for t in np.linspace(-(math.pi / 2 - a0), math.pi + (math.pi / 2 - a0), n):
        out.append((R * math.cos(t), 0.0, zc + R * math.sin(t)))
    return [(0.0, 0.0, 0.0)] + out + [(0.0, 0.0, 0.0)]


def wire_leg(diameter_mm: float, length: float) -> Mesh:
    """A wire rope leg (m): the rope along -z from a thimble eye on top to one at the bottom, a pressed ferrule at each
    eye. ``length`` = the inner top of the top eye to the inner bottom of the bottom eye (the leg's bearing length; at
    least the two eyes and their ferrules). ``points`` "top" (0, the top eye's inner top), "bottom"."""
    d = diameter_mm / 1000.0
    inside = 3.0 * d
    eye = _teardrop(d, inside)                         # its point at 0 (in the ferrule), its round end up
    th = _teardrop(d, inside, 20)
    E = inside * 1.05 + d + inside / 2 + d / 2 - d / 2  # the teardrop's point to its eye's inner top
    span = max(float(length) - 2 * E, 8.0 * d)         # ferrule point to ferrule point
    parts = [tube(eye[1:-1], d / 2, n=10),
             tube([(0.8 * x, y, 0.8 * z) for x, y, z in th[1:-1]], 0.28 * d, n=8),             # the thimble
             cyl((0, 0, 0.2 * d), (0, 0, -4.0 * d), 0.95 * d, n=12),                         # ferrule
             tube([(0, 0, -3.5 * d), (0, 0, -span + 3.5 * d)], d / 2, n=10),
             cyl((0, 0, -span + 4.0 * d), (0, 0, -span - 0.2 * d), 0.95 * d, n=12),
             tube([(x, y, -z - span) for x, y, z in eye[1:-1]], d / 2, n=10),
             tube([(0.8 * x, y, -0.8 * z - span) for x, y, z in th[1:-1]], 0.28 * d, n=8)]
    m = join(*parts).moved(rot((0, 0, 1), 0.0, (0, 0, -E)))
    m.points = {"top": np.zeros(3), "bottom": np.array([0.0, 0.0, -(span + 2 * E)])}
    return m


def round_sling(wll_t: float, length: float) -> Mesh:
    """A round sling (m): an endless loop hanging in the x-z plane, ``length`` from the inner top to the inner bottom
    (a sling's effective length), its round body pressed a little flat (wider than thick), with the label sewn on.
    ``points`` "top", "bottom". The colour of its cover says its WLL (``core/lifting_pictures``)."""
    d = (28.0 + 6.0 * float(wll_t)) / 1000.0           # the body (core/lifting_set._leg_numbers)
    width_in = 0.5 * d
    loop = stadium(length, width_in, d, n_arc=12, n=12)
    v = loop.verts.copy()
    c = (width_in + d) / 2                             # the middle line's x: flatten each side's section across y
    v[:, 1] *= 0.55
    loop = Mesh(v, loop.tris)
    lab = box((c, 0.0, 0.0), (0.18 * d, 0.62 * d, 0.9 * d))          # the label on one side
    m = join(loop, lab)
    m.points = {"top": np.array([0.0, 0.0, length / 2]), "bottom": np.array([0.0, 0.0, -length / 2])}
    return m


def spreader(bottom, wll_t: float = 10.0, top=None, padeye_t: float | None = None) -> Mesh:
    """A spreader beam or frame (m) from its padeyes: ``bottom`` = the bottom padeyes [x, y, (z)] (its own frame), ``top``
    = the top ones (default: two over the outer bottom ones, or four over a frame's corners). One row of padeyes (all
    y alike) gives a beam along x; padeyes spread in y give a rectangular frame. The beam's middle at 0. ``padeye_t``:
    the padeyes' WLL (t; default 60 % of the beam's)."""
    B = np.array([list(p)[:2] for p in (bottom or [])] or [[-0.5, 0.0], [0.5, 0.0]], float)
    s = _wll_scale(wll_t)
    h = max(0.08, 10.0 * s)
    w = 0.6 * h
    x0, x1 = B[:, 0].min(), B[:, 0].max()
    y0, y1 = B[:, 1].min(), B[:, 1].max()
    frame = (y1 - y0) > 2.0 * w
    L = max(x1 - x0, 0.6) + 2.5 * h
    parts = []
    pe = padeye(padeye_t if padeye_t else wll_t * 0.6, base=False)
    if frame:
        W = (y1 - y0) + 2.5 * h
        for y in (y0, y1):
            parts.append(box(((x0 + x1) / 2, y, 0), (L, w, h)))
        for x in (x0 - h * 0.8, x1 + h * 0.8, (x0 + x1) / 2):
            parts.append(box((x, (y0 + y1) / 2, 0), (w, W - 2 * w, h * 0.9)))
        tops = top if top is not None else [[x, y] for x in (x0, x1) for y in (y0, y1)]
    else:
        parts.append(box(((x0 + x1) / 2, (y0 + y1) / 2, 0), (L, w, h)))
        tops = top if top is not None else [[x0 + 0.15 * (x1 - x0), (y0 + y1) / 2], [x1 - 0.15 * (x1 - x0), (y0 + y1) / 2]]
        for x in (x0 - h * 1.0, x1 + h * 1.0):          # end plates
            parts.append(box((x, (y0 + y1) / 2, 0), (0.1 * h, 1.3 * w, 1.15 * h)))
    for x, y in [list(p)[:2] for p in tops]:
        parts.append(pe.moved(_at(x, y, h / 2)))
    flip = rot((1, 0, 0), math.pi)
    for x, y in B:
        parts.append(pe.moved(_at(x, y, -h / 2) @ flip))
    m = join(*parts)
    m.points = {"top": np.array([0.0, 0.0, h / 2]), "bottom": np.array([0.0, 0.0, -h / 2])}
    return m


def _at(x: float, y: float, z: float) -> np.ndarray:
    M = np.eye(4)
    M[:3, 3] = (x, y, z)
    return M


def hand_chain(length: float, d: float, gap: float) -> Mesh:
    """A chain hoist's hand chain hanging from its wheel (m): an endless loop of links, its two falls ``gap`` apart,
    from 0 down ``length``. Drawn thicker than the load chain on purpose: study 0503 found it too thin at 34 px."""
    parts = []
    for x in (-gap / 2, gap / 2):
        parts += [chain_link(d).moved(M) for M in chain_along((x, 0, 0), (x, 0, -length), d)]
    parts.append(tube([(gap / 2 * math.cos(t), 0.0, -length + gap / 2 * math.sin(t))
                       for t in np.linspace(0, -math.pi, 9)], d * 0.55, n=8))
    return join(*parts)


def chain_leg(diameter_mm: float, length: float, end: str = "hook") -> Mesh:
    """A chain leg (m) for a picture: links from 0 down ``length``, a hook at the end (``end`` "hook" / "none")."""
    d = diameter_mm / 1000.0
    parts = [chain_link(d).moved(M) for M in chain_along((0, 0, 0), (0, 0, -length), d)]
    if end == "hook":
        parts.append(hook(2.2 * d, True, "clevis_self_locking").moved(_at(0, 0, -length - 3.25 * 2.2 * d)))
    return join(*parts)


def group_set(legs: int = 4, diameter_mm: float = 10.0, length: float = 0.30) -> Mesh:
    """A saved set used as one piece (m), drawn small: a master link (1–2 legs) or a quad set (3–4 legs) with its short
    chain legs spread out, a hook on each (study 0503's "4-leg 10 mm"). The master link's top at 0."""
    d = diameter_mm / 1000.0
    n = max(1, min(int(legs), 4))
    if n <= 2:
        top = master_link(1.6 * d, 10.0 * d, 5.6 * d)
        seats = [top.points["bottom"]] * n
    else:
        top = quad_set(1.9 * d, 10.0 * d, 5.6 * d, 1.4 * d, 6.0 * d, 3.2 * d)
        seats = [top.points["link 1"], top.points["link 1"], top.points["link 2"], top.points["link 2"]][:n]
    top = top.moved(_at(0, 0, -5.0 * d))
    parts = [top]
    spread = 0.55 * length
    for i, p in enumerate(seats):
        a = np.asarray(p, float) + np.array([0, 0, -5.0 * d])
        f = (i - (n - 1) / 2) / max((n - 1) / 2, 1.0)
        b = a + np.array([f * spread, 0.0, -length])
        parts += [chain_link(d).moved(M) for M in chain_along(a, b, d)]
        parts.append(hook(2.2 * d, True, "clevis_self_locking").moved(_at(*(b + np.array([0, 0, -3.25 * 2.2 * d])))))
    m = join(*parts)
    m.points = {"top": np.zeros(3)}
    return m


def items() -> dict:
    """One of each shape at a usual size, for counting triangles (report) and the tests."""
    return {
        "bow shackle 4.75 t, safety pin": shackle_of(4.75, "bow", "safety"),
        "D shackle 4.75 t, screw pin": shackle_of(4.75, "d", "screw"),
        "chain link 10 mm": chain_link(0.010),
        "chain tube 1 m, 10 mm": chain_tube(1.0, 0.010),
        "master link (10 mm chain)": master_link(0.016, 0.100, 0.056),
        "quad set (10 mm chain)": quad_set(0.019, 0.100, 0.056, 0.014, 0.060, 0.032),
        "self-locking clevis hook (10 mm)": hook(0.022, True, "clevis_self_locking"),
        "eye hook with latch (10 mm)": hook(0.022, True, "eye_latch"),
        "eye bolt M20": eye_bolt(0.020),
        "swivel lift point M20": swivel_point(0.020),
        "beam clamp (150 mm flange)": beam_clamp(0.150, 0.016),
        "manual chain hoist CH-5": hoist(0.60, 5.0, "chain_hoist"),
        "lever hoist LH-3": hoist(0.38, 3.0, "lever_hoist"),
    }


def items_0544() -> dict:
    """Task 0544's shapes (the kinds G1 had none for), one of each at a usual size: tests and the report."""
    return {
        "crane hook block 20 t": crane_hook_block(20.0),
        "fixed point 5 t": fixed_point(5.0),
        "in-line swivel 5 t": swivel(5.0),
        "wire rope leg 16 mm, 1 m": wire_leg(16.0, 1.0),
        "round sling 2 t, 1 m": round_sling(2.0, 1.0),
        "spreader beam, 2 bottom padeyes": spreader([[-0.8, 0.0], [0.8, 0.0]], 10.0),
        "spreader frame, 4 bottom padeyes": spreader([[-1.0, -0.6], [1.0, -0.6], [1.0, 0.6], [-1.0, 0.6]], 10.0),
        "welded padeye 5 t": padeye(5.0),
        "group: 4 legs 10 mm": group_set(4, 10.0),
    }
