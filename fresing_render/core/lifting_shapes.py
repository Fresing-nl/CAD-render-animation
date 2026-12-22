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

from . import sling_standard as _SS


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
             # (a hair thinner than the round top: two faces on the same place render black – task 0813)
             box((0, 0, plate_t + (zc - r_hole - plate_t) / 2), (1.998 * R, 0.98 * t, zc - r_hole - plate_t)),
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


# =====================================================================================================================
# slings round a part (task 0603, W2 of study 0504): slings that look like slings
#
# The input is the wrap path of ``core/lifting_wrap`` in its dict form (``tasks/0602/WRAP-PATH.md``) – this module
# never imports that module. What is drawn, from how the slings are built and used (EN 1492-1 / -2 as makers and the
# rigging guides describe them; the sources and what is a planning number are in the report of task 0603):
#
# * a **round sling** is an endless loop: round the part and up to the hook it is TWO strands side by side. A basket
#   has a bight over the hook from each side; a choke passes one bight through the other and the doubled standing part
#   runs up to the hook. Where a strand bears (the part, the hook, the other bight) its cover lies flat to its lay
#   width; free in the air it rounds up.
# * a **web sling** is one wide flat band with a sewn eye at each end (the band folded back and stitched; the eye's
#   wear sleeve); a choke passes the band through its own eye, which opens into a triangle and stands up round it.
# * a **chain** keeps G1's links; the choke hook goes back round the standing chain.
#
# Every textile mesh carries three per-vertex attributes: ``normal`` (the exact normal: flat faces flat, edges round),
# ``fr_sling`` = (u, s, zone + 1): u metres across the cover / band from its middle (the same on both faces), s
# metres along the strand, the zone (``ZONE_*``), and ``fr_sling_w`` = (the way from edge to edge in m, the number of
# tracer stripes, 0) – the sling looks (``blender/finishes.py`` kind "sling") read them.

SLING_ATTR, SLING_WIDTH = "fr_sling", "fr_sling_w"
# which piece of the sling a vertex belongs to (``fr_sling_w``'s third number): its own strand or band, the eye over
# a bar, the eye a choke passes through, the label, an edge pad
PIECE_BODY, PIECE_EYE, PIECE_CHOKE_EYE, PIECE_LABEL, PIECE_PAD = 0, 1, 2, 3, 4
ZONE_BODY, ZONE_SLEEVE, ZONE_STITCH, ZONE_LABEL, ZONE_PAD = 0, 1, 2, 3, 4
#: the two detail levels (study 0504's table): near = the sling in a close shot, far = a 40-sling set / a distant view
DETAIL = {
    "near": dict(cap=5, flat=2, bcap=2, bflat=3, bend=math.radians(9.0), twist=math.radians(14.0), size=0.10,
                 span=0.6, sag=0.0008, links=True),
    "far": dict(cap=2, flat=1, bcap=1, bflat=1, bend=math.radians(22.0), twist=math.radians(40.0), size=0.30,
                span=2.5, sag=0.004, links=False),
}
#: planning numbers of the drawing (named in the report): how much of the leg's lean a choke's wrap follows, and the
#: most it is drawn askew
LEAN_SHARE, LEAN_MAX = 0.6, 25.0
#: a part drawn in facets: flats whose normals differ by less than FACET_FLAT are one flat, and a turn of at most
#: FACET_MAX at one place between two flats is a round surface's facet edge (``_Wrap._round_facets``)
FACET_FLAT, FACET_MAX = math.radians(0.3), math.radians(30.0)
#: the path comes onto / leaves a round surface drawn in facets at one of its facet edges: the turn it made there (at
#: most END_MAX) is drawn over at least END_REACH (m) of the facet beside it
END_MAX, END_REACH = FACET_MAX, 5e-3
TIDY_SAME, TIDY_SHORT = 1e-5, 2e-3      # m: a point on its neighbour; a hair's step in the middle of a flat
#: a seat's bar radius by what the top hangs on, when the caller gives none (m, planning numbers)
SEAT_RADIUS = {"crane_hook": 0.024, "hoist_hook": 0.016, "hook": 0.014, "shackle": 0.012, "master_link": 0.011,
               "quad_set": 0.011, "spreader": 0.014, "fixed_point": 0.012}


def _unit(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def _smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def _rotate(v, axis, ang):
    """Rows of v turned about rows of unit ``axis`` by ``ang`` (radians, per row)."""
    c, s = np.cos(ang)[..., None], np.sin(ang)[..., None]
    return v * c + np.cross(axis, v) * s + axis * (axis * v).sum(-1, keepdims=True) * (1.0 - c)


def _tangents(P, closed: bool):
    """Unit tangents of a polyline whose points may repeat (a step in the section: two rings at one place)."""
    n = len(P)
    d = (np.roll(P, -1, axis=0) - P) if closed else np.diff(P, axis=0)
    L = np.linalg.norm(d, axis=1)
    ok = L > 1e-9
    if not ok.any():
        return np.tile([0.0, 0.0, 1.0], (n, 1))
    idx = np.where(ok, np.arange(len(d)), -1)
    fwd = np.maximum.accumulate(idx)
    first = int(np.argmax(ok))
    fwd[fwd < 0] = (int(np.flatnonzero(ok)[-1]) if closed else first)
    d = _unit(d[fwd])
    if closed:
        return _unit(d + np.roll(d, 1, axis=0))
    t = np.empty((n, 3))
    t[0], t[-1] = d[0], d[-1]
    t[1:-1] = _unit(d[:-1] + d[1:])
    return t


def _frames(P, Nc, closed: bool):
    """The thickness direction along a strand: ``Nc`` rows are given where the strand bears (the part's normal, away
    from a hook's bar) and NaN where it runs free – there the frame is carried along without twist and then turned
    evenly so it meets the next given row (a sling twists in its free runs, never where it bears)."""
    n = len(P)
    T = _tangents(P, closed)
    N = np.array(Nc, float)
    given = ~np.isnan(N[:, 0])
    if not given.any():
        ref = np.array([0.0, 0.0, 1.0]) if abs(T[0][2]) < 0.9 else np.array([1.0, 0.0, 0.0])
        N[0] = np.cross(T[0], ref)
        given[0] = True
    N[given] = _unit(N[given] - T[given] * (N[given] * T[given]).sum(1, keepdims=True))
    seg = np.linalg.norm((np.roll(P, -1, axis=0) - P), axis=1)
    g = np.flatnonzero(given)
    runs = [(g[k], g[k + 1]) for k in range(len(g) - 1)]
    if closed:
        runs.append((g[-1], g[0] + n))
    else:
        if g[0] > 0:                                   # a free start: carried back from the first given row
            for j in range(g[0] - 1, -1, -1):
                v = N[j + 1] - T[j] * float(N[j + 1] @ T[j])
                N[j] = v / max(1e-12, np.linalg.norm(v))
        if g[-1] < n - 1:
            for j in range(g[-1] + 1, n):
                v = N[j - 1] - T[j] * float(N[j - 1] @ T[j])
                N[j] = v / max(1e-12, np.linalg.norm(v))
    for a, b in runs:
        if b - a < 2:
            continue
        idx = np.arange(a, b + 1) % n
        tr = [N[idx[0]]]
        turns = (T[idx[1:]] * T[idx[:-1]]).sum(axis=1) < 1.0 - 1e-13     # a straight run carries its frame as it is
        for j, turn in zip(idx[1:], turns):
            if not turn and len(tr) > 1:
                tr.append(tr[-1])
                continue
            v = tr[-1] - T[j] * float(tr[-1] @ T[j])
            tr.append(v / max(1e-12, math.sqrt(float(v @ v))))
        tr = np.array(tr)
        end = N[idx[-1]]
        ang = math.atan2(float(np.cross(tr[-1], end) @ T[idx[-1]]), float(tr[-1] @ end))
        s = np.r_[0.0, np.cumsum(seg[idx[:-1]])]
        share = _smooth(s / max(s[-1], 1e-12))
        turned = _rotate(tr, T[idx], ang * share)
        N[idx[1:-1]] = turned[1:-1]
    return T, _unit(N)


def _thin(P, T, N, w, t, zone, lvl: dict, closed: bool, keep=None):
    """The stations a strand is drawn with: more where it bends, twists or changes its section, few on a straight."""
    n = len(P)
    j = (np.arange(n) + 1) % n if closed else np.minimum(np.arange(n) + 1, n - 1)
    bend = np.arccos(np.clip((T * T[j]).sum(1), -1.0, 1.0))
    tw = np.arccos(np.clip((N * N[j]).sum(1), -1.0, 1.0))
    tw = np.maximum(0.0, tw - bend)
    size = np.abs(np.log(np.maximum(w[j], 1e-9) / np.maximum(w, 1e-9))) + \
        np.abs(np.log(np.maximum(t[j], 1e-9) / np.maximum(t, 1e-9)))
    ln = np.linalg.norm(P[j] - P, axis=1)
    # a bend: by its angle, and – round a big part – by how far the chord between two stations would cut into it
    sag = np.sqrt(bend * ln / (8.0 * lvl["sag"]))
    cost = np.maximum(bend / lvl["bend"], sag) + tw / lvl["twist"] + size / lvl["size"] + ln / lvl["span"]
    C = np.r_[0.0, np.cumsum(cost[:-1])]
    pick = np.r_[True, np.floor(C[1:]) > np.floor(C[:-1])]
    step = (ln < 1e-9) & (np.arange(n) != j)            # a step: both of its rings
    pick |= step | np.roll(step, 1)
    pick |= (zone != np.roll(zone, 1)) | (zone != np.roll(zone, -1))
    if not closed:
        pick[0] = pick[-1] = True
    if keep is not None:
        pick[np.asarray(keep, int)] = True
    idx = np.flatnonzero(pick)
    if len(idx) < (3 if closed else 2):
        idx = np.unique(np.r_[idx, 0, n // 3, 2 * n // 3, n - 1])
    return idx


def _profile(cap: int, flat: int):
    """A flattened round section (a 'stadium': two flats, two round edges) as unit numbers per point, counter-clockwise:
    place = side · ((w − t) / 2 · sx + t / 2 · cx) + normal · t / 2 · cy; the outward normal is (cx, cy); ``edge`` =
    the way round from the right-hand edge's middle as (share of the round edge, share of the flat)."""
    th = np.linspace(-math.pi / 2, math.pi / 2, cap + 1)
    f = np.arange(1, flat) / flat
    sx = np.r_[np.ones(cap + 1), 1 - 2 * f, -np.ones(cap + 1), -1 + 2 * f]
    cx = np.r_[np.cos(th), np.zeros(flat - 1), -np.cos(th[::-1]), np.zeros(flat - 1)]
    cy = np.r_[np.sin(th), np.ones(flat - 1), np.sin(th[::-1]), -np.ones(flat - 1)]
    ang = np.r_[np.abs(th), np.full(flat - 1, math.pi / 2), math.pi - np.abs(th[::-1]), np.full(flat - 1, math.pi / 2)]
    fl = np.r_[np.zeros(cap + 1), f, np.ones(cap + 1), 1 - f]
    return sx, cx, cy, ang, fl


def _ribbon(P, Nc, w, t, lvl: dict, zone=None, per=None, closed=False, band=False, s0: float = 0.0,
            keep=None, stripes: int = 0, piece=PIECE_BODY, part=None, shade=None) -> Mesh:
    """A strand or band swept along ``P``: its section is ``w`` wide and ``t`` thick (per point; a flat with round
    edges), its thickness along ``Nc`` (NaN rows: free, see ``_frames``). ``closed``: an endless loop, else capped.
    ``shade``: the normals as they were given (NaN rows: free) when ``Nc`` is already a frame – see below.
    ``per``: the cover's true way round (m) for the look's u – the cover keeps its threads when it flattens."""
    P = np.asarray(P, float)
    n = len(P)
    w = np.maximum(np.broadcast_to(np.asarray(w, float), (n,)).copy(), 1e-5)
    t = np.maximum(np.broadcast_to(np.asarray(t, float), (n,)).copy(), 1e-5)
    w = np.maximum(w, 1.04 * t)                       # never a perfect circle: the flats keep a width
    zone = np.zeros(n, int) if zone is None else np.broadcast_to(np.asarray(zone, int), (n,)).copy()
    piece = np.broadcast_to(np.asarray(piece, float), (n,))
    T, N = _frames(P, Nc, closed)
    Gn = np.isnan(np.asarray(Nc if shade is None else shade, float)[:, 0])     # the stations that do not bear
    if part is not None:
        # nothing inside the part: the line gives way before it is thinned, so a run that would cut a corner
        # bends round it and keeps the stations of that bend. Two stations deep inside may come out on two
        # sides of a corner: stations are put in between them and fitted too.
        loose = np.isnan(np.asarray(Nc, float)[:, 0])

        def frames():
            """The frames along the line; a band that has no room to twist yet stays flat to the part there."""
            T, N = _frames(P, Nc, closed)
            N2 = part.flat_beside(P, T, N, w, t, loose) if band else None
            return T, (N if N2 is None else N2)
        T, N = frames()
        for _ in range(3):
            free = Gn | np.roll(Gn, 1) | np.roll(Gn, -1) | np.roll(Gn, 2) | np.roll(Gn, -2)
            P2, w2 = part.fit(P, N, np.cross(N, T), w, t, only=free)   # where it bears it lies on the part already
            if P2 is None:
                break
            g0 = np.linalg.norm(np.diff(P, axis=0), axis=1)
            g1 = np.linalg.norm(np.diff(P2, axis=0), axis=1)
            P, w = P2, w2
            k = np.where(g1 > 1.6 * g0 + 0.002, np.ceil(g1 / np.maximum(g0, 0.004)).astype(int), 1)
            k = np.minimum(k, 24)
            if (k > 1).any():
                tt = np.concatenate([i + np.arange(kk) / kk for i, kk in enumerate(k)] + [[len(P) - 1.0]])
                i0 = np.minimum(tt.astype(int), len(P) - 2)
                f = tt - i0

                def mix(x, near=False):
                    x = np.asarray(x)
                    if near:
                        return x[i0]
                    ff = f if x.ndim == 1 else f[:, None]
                    return x[i0] * (1 - ff) + x[i0 + 1] * ff
                P, w, t = mix(P), mix(w), mix(t)
                Nc = mix(np.asarray(Nc, float))
                shade = None if shade is None else mix(np.asarray(shade, float))
                zone, piece = mix(zone, True), mix(piece, True)
                loose = np.isnan(Nc[:, 0])
                if keep is not None:
                    keep = np.searchsorted(tt, np.asarray(keep, float))
                n = len(P)
                Gn = np.isnan(np.asarray(Nc if shade is None else shade, float)[:, 0])
            T, N = frames()
            if not (k > 1).any():
                break
    # the faces' drawn normal: where the strand bears, the normal it was given (the part's own – a flat face of the
    # part shades flat up to its edge); the rings themselves stand square to the line (a mitre at every bend)
    Nsh = N.copy()
    G = np.asarray(Nc if shade is None else shade, float)
    if G.shape == N.shape:
        ok = np.flatnonzero(~np.isnan(G[:, 0]))
        g = _unit(G[ok])
        near = (g * N[ok]).sum(axis=1) > math.cos(math.radians(20.0))
        Nsh[ok[near]] = g[near]
    s = s0 + np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    # the stations where the strand comes onto / leaves what it bears on stay: the straight to the next station
    # then leaves along the surface and never cuts a corner the strand has just turned
    ends = np.flatnonzero(Gn != np.roll(Gn, 1)) if closed else np.flatnonzero(Gn[1:] != Gn[:-1]) + 1
    ends = np.unique(np.r_[ends, ends - 1]) % n if len(ends) else ends
    keep = ends if keep is None else np.r_[np.asarray(keep, int), ends]
    idx = _thin(P, T, N, w, t, zone, lvl, closed, keep)
    # a zone begins at a station of its own (two rings at one place): no strip of mixed zones for the look
    step = np.flatnonzero(zone[idx][:-1] != zone[idx][1:])
    rep = np.ones(len(idx), int)
    rep[step] = 2
    first = np.cumsum(rep) - rep                      # where each station's (first) copy lands
    idx = np.repeat(idx, rep)
    P, T, N, w, t, zone, s, piece = P[idx], T[idx], N[idx], w[idx], t[idx], zone[idx], s[idx], piece[idx]
    Nsh = Nsh[idx]
    zone[first[step] + 1] = zone[first[step] + 2]
    w[first[step] + 1], t[first[step] + 1] = w[first[step] + 2], t[first[step] + 2]
    U = np.cross(N, T)
    m = len(P)
    sx, cx, cy, ang, fl = _profile(lvl["bcap" if band else "cap"], lvl["bflat" if band else "flat"])
    K = len(sx)
    x = (w - t)[:, None] / 2 * sx[None, :] + t[:, None] / 2 * cx[None, :]
    y = t[:, None] / 2 * cy[None, :]
    D = x[..., None] * U[:, None, :] + y[..., None] * N[:, None, :]
    V = P[:, None, :] + D
    Nv = _unit(cx[None, :, None] * U[:, None, :] + cy[None, :, None] * Nsh[:, None, :])
    half = math.pi * t / 2 + (w - t)                  # half the way round the section
    way = t[:, None] / 2 * ang[None, :] + (w - t)[:, None] * fl[None, :]
    pern = (2 * half) if per is None else np.broadcast_to(np.asarray(per, float), (m,))
    u = (way / half[:, None] - 0.5) * (pern / 2)[:, None]
    A = np.stack([u, np.broadcast_to(s[:, None], (m, K)), np.broadcast_to(zone[:, None] + 1.0, (m, K))], axis=-1)
    V, Nv, A = V.reshape(-1, 3), Nv.reshape(-1, 3), A.reshape(-1, 3)
    Wd = np.stack([np.repeat(pern / 2, K), np.full(m * K, float(stripes)), np.repeat(piece, K)], axis=-1)
    i = np.arange(m if closed else m - 1)
    jn = (i + 1) % m
    k = np.arange(K)
    kn = (k + 1) % K
    a = (i[:, None] * K + k[None, :]).ravel()
    b = (i[:, None] * K + kn[None, :]).ravel()
    c = (jn[:, None] * K + kn[None, :]).ravel()
    d = (jn[:, None] * K + k[None, :]).ravel()
    tris = [np.stack([a, b, c], 1), np.stack([a, c, d], 1)]
    if not closed:
        V = np.vstack([V, P[0], P[-1]])
        Nv = np.vstack([Nv, -T[0], T[-1]])
        A = np.vstack([A, [0.0, s[0], zone[0] + 1.0], [0.0, s[-1], zone[-1] + 1.0]])
        Wd = np.vstack([Wd, Wd[0], Wd[-1]])
        c0, c1 = len(V) - 2, len(V) - 1
        tris.append(np.stack([np.full(K, c0), kn, k], 1))
        tris.append(np.stack([np.full(K, c1), (m - 1) * K + k, (m - 1) * K + kn], 1))
    out = Mesh(V, np.vstack(tris).astype(np.int64))
    out.attrs = {"normal": Nv, SLING_ATTR: A, SLING_WIDTH: Wd}
    return out


def join_slings(*parts: Mesh) -> Mesh:
    """``join`` that keeps the per-vertex attributes (a part without one gets its own face normals / zeros)."""
    parts = [p for p in parts if p is not None and len(p.verts)]
    out = join(*parts)
    names = set().union(*[set(p.attrs) for p in parts])
    for nm in names:
        cols = []
        for p in parts:
            if nm in p.attrs:
                cols.append(np.asarray(p.attrs[nm], float))
            elif nm == "normal":
                cols.append(vertex_normals(p))
            else:
                cols.append(np.zeros((len(p.verts), 3)))
        out.attrs[nm] = np.vstack(cols)
    return out


def vertex_normals(m: Mesh) -> np.ndarray:
    """Area-weighted vertex normals of a mesh (for the parts that carry none of their own)."""
    V, T = m.verts, m.tris
    fn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    out = np.zeros_like(V)
    for k in range(3):
        np.add.at(out, T[:, k], fn)
    return _unit(out)


# ---------------------------------------------------------------------------------------------------------------------
# the wrap path read

class _Wrap:
    """The hand-over dict as arrays, a choke's lean drawn into it."""

    def __init__(self, d: dict):
        self.d = d
        self.kind = d.get("kind", "round_sling")
        self.hitch = d.get("hitch", "choke")
        self.P = np.array(d["points"], float)
        n = len(self.P)
        self.N = _unit(np.array(d["normal"], float))
        self.S = _unit(np.array(d["side"], float))
        on = np.array(d["on_part"], bool)
        if not (len(self.P) == len(self.N) == len(self.S) == len(on)) or n < 3:
            raise ValueError("The wrap path's points, normal, side and on_part must be lists of one length "
                             "(at least three points).")
        for nm, X in (("points", self.P), ("normal", np.array(d["normal"], float)[on]),
                      ("side", np.array(d["side"], float))):
            if not np.isfinite(X).all():
                raise ValueError("The wrap path has a %s entry that is not a number (point %d)."
                                 % (nm, int(np.flatnonzero(~np.isfinite(X).all(axis=1))[0])))
        if not on.any():
            raise ValueError("The wrap path has no point on the part.")
        self.a, self.b = int(np.flatnonzero(on)[0]), int(np.flatnonzero(on)[-1])
        self.sw = float(d.get("strand_width") or d.get("lay_width") or 0.05)
        self.th = float(d.get("thickness") or 0.008)
        self.dia = float(d.get("diameter") or 0.0)
        self.tops = [np.array(tp.get("point_rest", tp.get("point")), float) for tp in d.get("tops", [])]
        self.targets = [tp.get("target", "hook") for tp in d.get("tops", [])]
        ck = d.get("choke") if self.hitch == "choke" else None
        self.choke = ck
        self.ithr = int(ck["index_through"]) if ck else None
        pl = d.get("plane") or {}
        self.axis = _unit(np.array(pl["axis"], float)) if pl.get("axis") is not None else self.S[self.a]
        e1 = np.array(pl["e1"], float) if pl.get("e1") is not None else np.cross(self.axis, [0.0, 0.0, 1.0])
        self.e1 = _unit(e1) if np.linalg.norm(e1) > 1e-6 else np.array([1.0, 0.0, 0.0])
        if ck and not self.tops:
            self.tops = [self.P[-1]]
        if not ck and len(self.tops) < 2:
            self.tops = [self.P[0], self.P[-1]]
        self._tidy()
        self._round_facets()
        self.tilt = 0.0
        if ck:
            self._lean()

    def _tidy(self) -> None:
        """A path read off a mesh crosses the mesh's own triangle edges: it comes with points twice and with steps
        of a hair's length in the middle of a flat face. They say nothing about the part and would fold the sling
        drawn through them. On the part a point is dropped when it lies on its neighbour (``TIDY_SAME``), or when
        it lies within ``TIDY_SHORT`` of one neighbour – and ten times nearer than the other – on the straight line
        between them with the same normal as both: the line and the face stay exactly as they were. A path drawn
        evenly dense keeps every point."""
        a, b = self.a, self.b
        if b - a < 3:
            return
        P, N = self.P, self.N
        keep = list(range(a, b + 1))
        again = True
        while again and len(keep) > 3:
            again = False
            out = [keep[0]]
            for k in range(1, len(keep) - 1):
                i, h, j = keep[k], out[-1], keep[k + 1]
                if i == self.ithr:
                    out.append(i)
                    continue
                dh, dj = float(np.linalg.norm(P[i] - P[h])), float(np.linalg.norm(P[j] - P[i]))
                if dh < TIDY_SAME and float(N[i] @ N[h]) > math.cos(FACET_FLAT):
                    again = True
                    continue
                if min(dh, dj) < min(TIDY_SHORT, 0.1 * max(dh, dj)) and float(N[i] @ N[h]) > math.cos(FACET_FLAT) \
                        and float(N[i] @ N[j]) > math.cos(FACET_FLAT):
                    c = np.cross(P[i] - P[h], P[j] - P[h])
                    if float(np.linalg.norm(c)) <= 1e-6 * max(float(np.linalg.norm(P[j] - P[h])), 1e-9) \
                            and float((P[i] - P[h]) @ (P[j] - P[i])) >= 0.0:
                        again = True
                        continue
                out.append(i)
            out.append(keep[-1])
            keep = out
        if len(keep) == b - a + 1:
            return
        idx = np.r_[np.arange(a), np.array(keep, int), np.arange(b + 1, len(P))]
        if self.ithr is not None:
            self.ithr = int(np.flatnonzero(idx == self.ithr)[0])
        self.P, self.N, self.S = self.P[idx], self.N[idx], self.S[idx]
        self.b = a + len(keep) - 1

    def _round_facets(self) -> None:
        """A part's mesh is facets. Where the path on the part is flats that meet at a small turn (a round surface
        drawn as a polygon: the normal jumps by at most ``FACET_MAX`` within a length far shorter than the flats
        beside it), the sling lies on the facets but its faces turn smoothly, as the part's own shading does: such
        a vertex gets one point with the normal between its flats, and the turn is spread over the flats beside it
        – over half the shorter flat a side, so a long flat face beside a rounding stays flat. A real corner (a
        larger turn, or a rounding the path draws out point by point) is left as the path gives it."""
        a, b = self.a, self.b
        if b - a < 3:
            return
        P, N, S = self.P[a:b + 1], self.N[a:b + 1], self.S[a:b + 1]
        L = np.linalg.norm(np.diff(P, axis=0), axis=1)
        th = np.arccos(np.clip((N[:-1] * N[1:]).sum(axis=1), -1.0, 1.0))
        flat = th < FACET_FLAT
        runs, j = [], 0                                    # stretches of segments: (flat?, first, last)
        while j < len(L):
            k = j
            while k + 1 < len(L) and flat[k + 1] == flat[j]:
                k += 1
            runs.append((bool(flat[j]), j, k))
            j = k + 1
        verts = []                                         # (first point, last point, the flat before, the flat after)
        facets = set()                                     # the runs that are facets of a round surface
        for i in range(1, len(runs) - 1):
            f, j0, j1 = runs[i]
            if f or not (runs[i - 1][0] and runs[i + 1][0]):
                continue
            la = float(L[runs[i - 1][1]:runs[i - 1][2] + 1].sum())
            lb = float(L[runs[i + 1][1]:runs[i + 1][2] + 1].sum())
            turn = math.acos(max(-1.0, min(1.0, float(N[j0] @ N[j1 + 1]))))
            if turn <= FACET_MAX and float(L[j0:j1 + 1].sum()) <= 0.25 * min(la, lb):
                verts.append((j0, j1 + 1, la, lb))
                facets.update((i - 1, i + 1))
        for i, nb in ((0, 1), (len(runs) - 1, len(runs) - 2)):     # the path comes onto / leaves the part at a vertex
            f, j0, j1 = runs[i]                                    # of such a round surface (the facet beside it
            if f or nb not in facets:                              # ends in one): a real edge is left as it is
                continue
            lf = float(L[runs[nb][1]:runs[nb][2] + 1].sum())
            turn = math.acos(max(-1.0, min(1.0, float(N[j0] @ N[j1 + 1]))))
            run = float(L[j0:j1 + 1].sum())
            if turn <= END_MAX and run <= 0.25 * lf and run < self.th:
                verts.append((j0, j1 + 1, None, lf) if i == 0 else (j0, j1 + 1, lf, None))
        if not verts:
            return
        s = np.r_[0.0, np.cumsum(L)]
        keep = np.ones(len(P), bool)
        newP, newN, newS, at = [], [], [], []              # the points put in, each with its place along the path
        for j0, j1, la, lb in verts:
            keep[j0:j1 + 1] = False
            mid = (j0 + j1) // 2
            pv = P[mid] if (j1 - j0) % 2 == 0 else 0.5 * (P[mid] + P[mid + 1])
            sv = 0.5 * (s[j0] + s[j1])
            m = 0.5 * min(x for x in (la, lb) if x is not None)
            nv = _unit(N[j0] + N[j1])
            if la is None or lb is None:                              # at the path's end: the end point stays, with
                mid = j0 if la is None else j1                        # its own normal; the turn is drawn over a
                pv, sv, nv = P[mid], s[mid], N[mid].copy()            # length the strand can bend in
                m = min(m, max(2.0 * self.th, END_REACH))
            newP.append(pv), newN.append(nv), newS.append(S[mid]), at.append(sv)
            for sgn, jf, lf in ((-1.0, j0, la), (1.0, j1, lb)):       # where this vertex's share of the flat ends
                if lf is None:
                    continue
                if m < 0.5 * lf * 0.98:
                    t = _unit(P[jf] - P[jf + int(sgn)]) * -1.0 if lf > 1e-9 else np.zeros(3)
                    newP.append(P[jf] + t * m), newN.append(N[jf]), newS.append(S[jf])
                    at.append(s[jf] + sgn * m)
        # a point of the path inside a vertex's share takes the normal carried from the vertex to the flat's own
        for j0, j1, la, lb in verts:
            m = 0.5 * min(x for x in (la, lb) if x is not None)
            nv = _unit(N[j0] + N[j1])
            if la is None or lb is None:
                nv = N[j0 if la is None else j1].copy()
                m = min(m, max(2.0 * self.th, END_REACH))
            for sgn, jf, lf in ((-1.0, j0, la), (1.0, j1, lb)):
                if lf is None:
                    continue
                d = (s - s[jf]) * sgn
                inside = keep & (d > 0) & (d < m)
                if inside.any():
                    f = (d[inside] / m)[:, None]
                    N[inside] = _unit(nv * (1 - f) + N[jf] * f)
        allP = np.vstack([P[keep], np.array(newP)])
        allN = np.vstack([N[keep], np.array(newN)])
        allS = np.vstack([S[keep], np.array(newS)])
        order = np.argsort(np.r_[s[keep], np.array(at)], kind="stable")
        allP, allN, allS = allP[order], allN[order], allS[order]
        old = len(P)
        if self.ithr is not None:
            if self.ithr > b:
                self.ithr += len(allP) - old
            elif self.ithr >= a:
                self.ithr = a + int(np.argmin(np.linalg.norm(allP - self.P[self.ithr], axis=1)))
        self.P = np.vstack([self.P[:a], allP, self.P[b + 1:]])
        self.N = np.vstack([self.N[:a], allN, self.N[b + 1:]])
        self.S = np.vstack([self.S[:a], allS, self.S[b + 1:]])
        self.b = a + len(allP) - 1

    def _lean(self) -> None:
        """A leaning choke: the pull along the part drags the choke point with it and the wrap lies askew – the far
        side keeps its place (friction), every point moves along the part by its height above the far side."""
        C = self.P[self.ithr]
        top = self.tops[0]
        v = top - C
        L = float(np.linalg.norm(v))
        if L < 1e-9:
            return
        lean = math.degrees(math.asin(max(-1.0, min(1.0, float(v @ self.axis) / L))))
        tilt = max(-LEAN_MAX, min(LEAN_MAX, LEAN_SHARE * lean))
        if abs(tilt) < 0.5:
            return
        mid = self.P[self.a:self.b + 1].mean(axis=0)
        up = C - mid
        up -= self.axis * float(up @ self.axis)
        up = _unit(up)
        h = (self.P[:self.ithr + 1] - mid) @ up
        h0 = float(h[self.a:self.b + 1].min())
        shift = np.maximum(0.0, h - h0) * math.tan(math.radians(tilt))
        self.P[:self.ithr + 1] += shift[:, None] * self.axis
        self.tilt = tilt

    def across(self, lo: int, hi: int):
        """Across the band on the part for points lo..hi: square to the line as it really runs (a helix, a lean)."""
        P = self.P[lo:hi + 1]
        T = _tangents(P, False) if len(P) > 1 else np.tile(_unit(self.P[min(hi + 1, len(self.P) - 1)] - P[0]), (1, 1))
        B = np.cross(self.N[lo:hi + 1], T)
        B = _unit(B)
        flip = (B * self.S[lo:hi + 1]).sum(1) < 0
        B[flip] *= -1.0
        return B


BEYOND_SHARE = 0.6    # a face the sling leaves is taken to run on for this share of the free piece beside it


class _Part:
    """What the wrap path tells of the part near the sling, in the plane across the part's axis: the outline the
    sling lies on (its on-part points less half the loaded thickness) closed as a convex outline, with a cap
    between the two points where the sling leaves it – the part lies under both free pieces there, so the cap
    is a curve that leaves along them. ``clear`` keeps a strand's rings outside it: a strand that rounds up as it
    leaves the part, an eye's leg that twists beside it."""

    def __init__(self, w: _Wrap, outline=None):
        ax = w.axis
        e1 = w.e1 - ax * float(w.e1 @ ax)
        self.e1 = _unit(e1) if np.linalg.norm(e1) > 1e-6 else _unit(np.cross(ax, [0.0, 0.0, 1.0]))
        self.e2 = np.cross(ax, self.e1)
        a, b = w.a, w.b
        S = w.P[a:b + 1] - w.N[a:b + 1] * (w.th / 2)
        self.o = S.mean(axis=0)
        Q = self.flat(S)
        if outline is not None and len(outline) >= 3:
            Q = np.vstack([Q, self.flat(np.asarray(outline, float))])    # the part's own section: nothing to guess
        elif a > 0 and b < len(w.P) - 1:
            # between the two points where the sling leaves it the part is not seen. A line that runs right round
            # (a double wrap) shows the whole outline. Else the path's own ``corners`` say how the edge the sling
            # leaves on goes on: the rest of its rounding, then a flat face – up to where the two ends' faces
            # meet. Without them: a round cap that leaves along the two free pieces.
            Nq = _unit(np.stack([w.N[a:b + 1] @ self.e1, w.N[a:b + 1] @ self.e2], axis=-1))
            step = np.arctan2(Nq[:-1, 0] * Nq[1:, 1] - Nq[:-1, 1] * Nq[1:, 0], (Nq[:-1] * Nq[1:]).sum(axis=1)) \
                if len(Nq) > 1 else np.zeros(0)
            turned = float(step.sum())
            if abs(turned) < 2 * math.pi - 0.05:
                more = self._beyond(w, Q, Nq, step, 1.0 if turned >= 0 else -1.0)
                if more is None:
                    more = self._cap(Q[0], self.flat(w.P[a - 1]) - self.flat(w.P[a]),
                                     Q[-1], self.flat(w.P[b + 1]) - self.flat(w.P[b]))
                Q = np.vstack([Q, more])
        self.edges = self._hull(Q)
        self._coarse = None
        self.lo, self.hi = Q.min(axis=0), Q.max(axis=0)

    def _beyond(self, w: _Wrap, Q, Nq, step, sense: float):
        """The part's outline past the two points where the sling leaves it, from the path's ``corners`` (None
        when an end lies on no edge the path names)."""
        cs = [(self.flat(np.asarray(c["at"], float)), float(c.get("radius") or 0.0),
               math.radians(float(c.get("turn") or 0.0))) for c in (w.d.get("corners") or []) if c.get("at") is not None]
        if not cs:
            return None
        pts, rays, legs = [], [], []
        for end, way in ((len(Q) - 1, 1), (0, -1)):
            at, r, turn = min(cs, key=lambda c: abs(float(np.linalg.norm(Q[end] - c[0])) - 0.5 * c[1]))
            if float(np.linalg.norm(Q[end] - at)) > 1.6 * r + 0.003:
                return None
            centre = Q[end] - Nq[end] * r
            used, i = 0.0, end                                # how much of the edge's turn the sling lies on
            while 0 <= i - way < len(Q) and float(np.linalg.norm(Q[i - way] - Nq[i - way] * r - centre)) \
                    < 0.03 * r + 3e-4:
                used += abs(float(step[min(i, i - way)]))
                i -= way
            if 0 <= i - way < len(Q):                         # ... up to the face it came off (its own normal)
                used += abs(float(step[min(i, i - way)]))
            rem = min(max(0.0, turn - used), 2 * math.pi)
            sg = sense * way
            k = max(1, int(math.ceil(rem / math.radians(6.0))))
            ang = math.atan2(Nq[end][1], Nq[end][0]) + sg * np.linspace(0.0, rem, k + 1)
            nrm = np.stack([np.cos(ang), np.sin(ang)], axis=-1)
            pts.append(centre + nrm * r)
            rays.append((centre + nrm[-1] * r, sg * np.array([-nrm[-1][1], nrm[-1][0]])))
            legs.append(float(np.linalg.norm(self.flat(w.P[w.b + 1 if way > 0 else w.a - 1]) - Q[end])))
        # the face goes on to where the two faces meet, but no further than a share of the free piece beside it:
        # how far a face nobody sees runs is not known, and the sling's own free run needs its room
        x = self._meet(rays[0][0], rays[0][1], rays[1][0], rays[1][1])
        if x is not None:
            for (o, t), leg in zip(rays, legs):
                pts.append((o + t * min(BEYOND_SHARE * leg, float(np.linalg.norm(x - o))))[None, :])
        return np.vstack(pts)

    @staticmethod
    def _meet(a, ta, b, tb):
        """Where the line from a along ta meets the line from b along tb (None: they do not meet ahead, or only
        far away – more than three times the two points' distance)."""
        la, lb = float(np.linalg.norm(ta)), float(np.linalg.norm(tb))
        if la < 1e-9 or lb < 1e-9:
            return None
        ta, tb = ta / la, tb / lb
        det = ta[0] * (-tb[1]) - ta[1] * (-tb[0])
        if abs(det) < 1e-6:
            return None
        d = b - a
        x = (d[0] * (-tb[1]) - d[1] * (-tb[0])) / det
        y = (ta[0] * d[1] - ta[1] * d[0]) / det
        far = 3.0 * float(np.linalg.norm(d)) + 0.05
        return a + ta * x if (0 < x < far and 0 < y < far) else None

    def flat(self, X):
        d = np.asarray(X, float) - self.o
        return np.stack([d @ self.e1, d @ self.e2], axis=-1)

    @staticmethod
    def _cap(a, ta, b, tb):
        """A curve from a to b that leaves a along ta and comes into b against tb (a cubic): what a convex part
        can fill at most between the two points where a taut sling leaves it, drawn round rather than pointed."""
        chord = float(np.linalg.norm(b - a))
        la, lb = float(np.linalg.norm(ta)), float(np.linalg.norm(tb))
        if chord < 1e-6 or la < 1e-9 or lb < 1e-9:
            return np.zeros((0, 2))
        ta, tb = ta / la, tb / lb
        det = ta[0] * (-tb[1]) - ta[1] * (-tb[0])
        reach = chord
        if abs(det) > 1e-9:                                      # where the two free pieces would meet
            d = b - a
            x = (d[0] * (-tb[1]) - d[1] * (-tb[0])) / det
            y = (ta[0] * d[1] - ta[1] * d[0]) / det
            if x > 0 and y > 0:
                reach = min(reach, x, y)
        mu = reach * 2.0 / 3.0
        f = np.linspace(0.0, 1.0, 17)[1:-1, None]
        return (1 - f) ** 3 * a + 3 * (1 - f) ** 2 * f * (a + ta * mu) + 3 * (1 - f) * f ** 2 * (b + tb * mu) \
            + f ** 3 * b

    @staticmethod
    def _hull(Q):
        """The convex outline as (a point, the outward normal) per side; None for a line."""
        pts = np.unique(np.round(Q, 7), axis=0)
        if len(pts) < 3:
            return None
        pts = pts[np.lexsort((pts[:, 1], pts[:, 0]))]

        def half(seq):
            out = []
            for q in seq:
                while len(out) >= 2 and ((out[-1][0] - out[-2][0]) * (q[1] - out[-2][1])
                                         - (out[-1][1] - out[-2][1]) * (q[0] - out[-2][0])) <= 1e-12:
                    out.pop()
                out.append(q)
            return out[:-1]
        H = np.array(half(pts) + half(pts[::-1]))                # counter-clockwise
        if len(H) < 3:
            return None
        if len(H) > 48:                                          # a round outline: no vertex that adds < 0.03 mm
            keep, last = [0], H[0]
            for i in range(1, len(H) - 1):
                d1, d2 = H[i] - last, H[i + 1] - last
                if abs(d1[0] * d2[1] - d1[1] * d2[0]) > 3e-5 * float(np.hypot(*d2)):
                    keep.append(i)
                    last = H[i]
            keep.append(len(H) - 1)
            H = H[keep]
        d = np.roll(H, -1, axis=0) - H
        ln = np.linalg.norm(d, axis=1)
        ok = ln > 1e-9
        nrm = np.stack([d[ok, 1], -d[ok, 0]], axis=1) / ln[ok, None]
        area = 0.5 * float(np.abs((H[:, 0] * np.roll(H[:, 1], -1) - np.roll(H[:, 0], -1) * H[:, 1]).sum()))
        return (H[ok], nrm) if area > 1e-8 else None

    def depth(self, q):
        """How far inside the outline each 2D point lies (negative: outside, by at least that) and the side it is
        nearest to. A part drawn with many sides (a drum) is asked in two steps – every few sides and the long
        ones, then the sides round the best of those: the same answer wherever the outline is round or the point
        near it, in a fraction of the time."""
        H, nrm = self.edges
        E = len(H)
        if E <= 72 or len(q) < 8:
            sd = np.einsum("mej,ej->me", q[:, None, :] - H[None], nrm)
            e = sd.argmax(axis=1)
            return -sd[np.arange(len(q)), e], e
        if self._coarse is None:
            k = max(2, E // 28)
            ln = np.linalg.norm(np.roll(H, -1, axis=0) - H, axis=1)
            pick = np.zeros(E, bool)
            pick[::k] = True
            pick |= ln > 3.0 * float(np.median(ln))
            self._coarse = (k, np.flatnonzero(pick), (nrm * H).sum(axis=1))
        k, C, h = self._coarse
        sc = q @ nrm[C].T - h[C][None, :]
        c = C[sc.argmax(axis=1)]
        win = (c[:, None] + np.arange(-k, k + 1)[None, :]) % E
        sw = (q[:, None, :] * nrm[win]).sum(axis=2) - h[win]
        j = sw.argmax(axis=1)
        i = np.arange(len(q))
        best, e = sw[i, j], win[i, j]
        coarse = sc.max(axis=1)
        e = np.where(coarse > best, c, e)
        return -np.maximum(best, coarse), e

    def flat_beside(self, P, T, N, w, t, free, margin: float = 5e-4):
        """A band's free stations (frames still to choose) turned flat to the part where it has no room to twist
        yet: its width may stand out of the part's own direction only as far as the station's distance from the
        part allows. Returns the new thickness directions (None: nothing to turn)."""
        if self.edges is None or not free.any():
            return None
        H, nrm = self.edges
        c = self.flat(P)
        reach = float(w.max()) / 2 + float(t.max()) + 1e-3
        rows = np.flatnonzero(free & ((c > self.lo - reach) & (c < self.hi + reach)).all(axis=1))
        if not len(rows):
            return None
        ax = np.cross(self.e1, self.e2)
        sd = -self.depth(c[rows])[0]                               # outside: at least this far
        room = np.maximum(sd - t[rows] / 2 - margin, 0.0)
        Tr = T[rows]
        Ua = ax[None, :] - (Tr @ ax)[:, None] * Tr                 # the direction across the line nearest the axis
        ln = np.linalg.norm(Ua, axis=1)
        ok = ln > 0.2                                              # a line along the part itself: leave it
        Ua = Ua / np.maximum(ln, 1e-9)[:, None]
        Va = np.cross(Tr, Ua)
        U = np.cross(N[rows], Tr)
        psi = np.arctan2((U * Va).sum(axis=1), (U * Ua).sum(axis=1))
        back = np.abs(psi) > math.pi / 2                           # the band lies the other way round
        base = np.where(back, math.pi, 0.0)
        rel = np.where(back, psi - np.sign(psi) * math.pi, psi)
        most = np.arcsin(np.clip(room / np.maximum(w[rows] / 2, 1e-9), 0.0, 1.0))
        turn = ok & (np.abs(rel) > most + 1e-4) & (sd > -1e-4)
        if not turn.any():
            return None
        new = base + np.sign(rel) * np.minimum(np.abs(rel), most)
        U2 = np.cos(new)[:, None] * Ua + np.sin(new)[:, None] * Va
        N2 = N.copy()
        N2[rows[turn]] = np.cross(Tr, U2)[turn]
        return N2

    def fit(self, P, N, U, w, t, margin: float = 2e-4, only=None):
        """A strand's stations (middle ``P``, thickness along ``N``, width ``w`` along ``U``) made to fit beside the
        part: where its width stands into the part (an eye's leg on edge beside a thin bar) it gives way sideways
        – narrower, its middle moved over –, and what is then still inside is moved out. Returns (P, w), or
        (None, None) when nothing had to move."""
        if self.edges is None:
            return None, None
        H, nrm = self.edges
        reach = float(w.max()) / 2 + float(t.max()) + 1e-3
        c = self.flat(P)
        near = ((c > self.lo - reach) & (c < self.hi + reach)).all(axis=1)
        rows = np.flatnonzero(near if only is None else near & only)
        if len(rows):                                       # ... and of those only the ones within reach of the part
            rows = rows[self.depth(c[rows])[0] > -reach]
        if not len(rows):
            return None, None
        P, w = P.copy(), w.copy()
        moved = False
        # 1. sideways: how far along ±U the strand's middle plane can reach before it enters the part
        u2 = np.stack([U[rows] @ self.e1, U[rows] @ self.e2], axis=-1)
        sd = np.einsum("mej,ej->me", c[rows, None, :] - H[None], nrm)
        out = sd.max(axis=1) > 0                                    # the middle itself is outside
        half = w[rows] / 2
        lim = []
        for sgn in (1.0, -1.0):
            al = sgn * (u2 @ nrm.T)                                  # (m, E): how fast each side is neared
            with np.errstate(divide="ignore", invalid="ignore"):
                lower = np.where(al < -1e-9, sd / -al, -np.inf).max(axis=1)
                upper = np.where(al > 1e-9, -sd / al, np.inf).min(axis=1)
            never = ((np.abs(al) <= 1e-9) & (sd >= 0)).any(axis=1)
            enters = out & ~never & (lower < upper) & (lower < half) & (lower > 0)
            lim.append(np.where(enters, np.maximum(lower - margin, 0.0), half))
        hp, hm = lim
        floor = 0.8 * t[rows]
        narrow = (hp < half - 1e-6) | (hm < half - 1e-6)
        if narrow.any():
            hp, hm = np.maximum(hp, floor), np.maximum(hm, floor)
            r = rows[narrow]
            P[r] += U[r] * ((hp - hm) / 2)[narrow][:, None]
            w[r] = (hp + hm)[narrow]
            moved = True
        # 2. what is still inside: the station moved out by its deepest point
        sx0 = np.array([1.0, 1.0, 0.0, -1.0, -1.0, 0.0])
        cy0 = np.array([-1.0, 1.0, 1.0, 1.0, -1.0, -1.0])
        D0 = (w[rows] / 2)[:, None, None] * sx0[None, :, None] * U[rows][:, None, :] \
            + (t[rows] / 2)[:, None, None] * cy0[None, :, None] * N[rows][:, None, :]
        Pr = self.clear(P[rows], D0)
        if float(np.abs(Pr - P[rows]).max()) > 1e-7:
            P[rows] = Pr
            moved = True
        return (P, w) if moved else (None, None)

    def clear(self, P, D, margin: float = 1e-5):
        """The stations ``P`` moved so no ring point (``P`` + ``D``, per station) lies inside the part."""
        if self.edges is None:
            return P
        H, nrm = self.edges
        P = P.copy()
        reach = float(np.abs(D).max()) + 1e-3
        c = self.flat(P)
        rows = np.flatnonzero(((c > self.lo - reach) & (c < self.hi + reach)).all(axis=1))   # only those near it
        for _ in range(3):
            if not len(rows):
                break
            q = self.flat(P[rows, None, :] + D[rows])            # (m, K, 2)
            depth, e = self.depth(q.reshape(-1, 2))              # ... and the nearest side
            depth, e = depth.reshape(q.shape[:2]), e.reshape(q.shape[:2])
            k = depth.argmax(axis=1)
            i = np.arange(len(rows))
            dm = depth[i, k]
            hit = dm > margin
            if not hit.any():
                break
            push = (dm[hit] + margin)[:, None] * nrm[e[i, k]][hit]
            rows = rows[hit]
            P[rows] += push[:, :1] * self.e1 + push[:, 1:] * self.e2
        return P


def _clear_mesh(m: Mesh | None, part: _Part, rigid: int = 0, margin: float = 1e-5, sag: float = 0.0) -> Mesh | None:
    """A mesh with nothing inside the part: every vertex inside is moved out to the outline (a textile gives way);
    ``rigid`` = vertices per piece: each piece (a chain link) is moved as a whole by its deepest vertex. ``sag``
    (textiles): an edge whose middle is still more than that inside (it spans a corner of the part) gets a vertex
    there, on the outline – the mesh stays a closed shell."""
    if m is None or part.edges is None or not len(m.verts):
        return m
    H, nrm = part.edges
    V = m.verts
    q = part.flat(V)
    near = ((q > part.lo - 1e-3) & (q < part.hi + 1e-3)).all(axis=1)
    if not near.any():
        return m
    V = V.copy()
    tris = m.tris
    attrs = dict(getattr(m, "attrs", {}) or {})

    depth_of = part.depth

    if rigid:
        for _ in range(3):
            idx = np.flatnonzero(near)
            depth, e = depth_of(q[idx])
            dfull = np.full(len(V), -1.0)
            dfull[idx] = depth
            efull = np.zeros(len(V), int)
            efull[idx] = e
            dg = dfull.reshape(-1, rigid)
            k = dg.argmax(axis=1)
            g = np.arange(len(dg))
            dm = dg[g, k]
            hit = dm > margin
            if not hit.any():
                break
            push = (dm[hit] + margin)[:, None] * nrm[efull.reshape(-1, rigid)[g, k]][hit]
            V.reshape(-1, rigid, 3)[hit] += (push[:, :1] * part.e1 + push[:, 1:] * part.e2)[:, None, :]
            q = part.flat(V)
            near = ((q > part.lo - 1e-3) & (q < part.hi + 1e-3)).all(axis=1)
    else:
        todo = np.flatnonzero(near)
        for it in range(5):
            if len(todo):
                depth, e = depth_of(q[todo])
                hit = depth > margin
                push = (depth[hit] + margin)[:, None] * nrm[e[hit]]
                V[todo[hit]] += push[:, :1] * part.e1 + push[:, 1:] * part.e2
                q[todo[hit]] += push
            if sag <= 0.0 or it == 4:
                break
            # the edges that still pass through the part
            ed = np.concatenate([tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]])
            ed = ed[ed[:, 0] < ed[:, 1]]                         # a closed shell: every edge once each way
            qa, qb = q[ed[:, 0]], q[ed[:, 1]]
            over = ((np.maximum(qa, qb) > part.lo) & (np.minimum(qa, qb) < part.hi)).all(axis=1)
            ed = ed[over & (np.linalg.norm(qa - qb, axis=1) > 2.0 * sag)]
            dmid, _ = depth_of(0.5 * (q[ed[:, 0]] + q[ed[:, 1]])) if len(ed) else (np.zeros(0), None)
            bad = ed[dmid > sag]
            # ... and the faces whose middle is inside though their edges are not: their longest edge
            qt = q[tris]
            tover = np.flatnonzero(((qt.max(axis=1) > part.lo) & (qt.min(axis=1) < part.hi)).all(axis=1))
            if len(tover):
                dface, _ = depth_of(qt[tover].mean(axis=1))
                tb = tover[dface > sag]
                if len(tb):
                    ln = np.linalg.norm(qt[tb] - np.roll(qt[tb], -1, axis=1), axis=2)      # edges 01, 12, 20
                    k = ln.argmax(axis=1)
                    pair = np.sort(np.stack([tris[tb, k], tris[tb, (k + 1) % 3]], axis=1), axis=1)
                    bad = np.unique(np.vstack([bad, pair]), axis=0)
            if not len(bad):
                break
            n0 = len(V)
            mid = {(int(i), int(j)): n0 + k for k, (i, j) in enumerate(bad)}
            V = np.vstack([V, 0.5 * (V[bad[:, 0]] + V[bad[:, 1]])])
            for nm, col in list(attrs.items()):
                col = np.asarray(col, float)
                add = 0.5 * (col[bad[:, 0]] + col[bad[:, 1]])
                attrs[nm] = np.vstack([col, _unit(add) if nm == "normal" else add])
            out = []
            hitv = np.zeros(n0, bool)
            hitv[bad.ravel()] = True
            cand = hitv[tris].sum(axis=1) >= 2
            keep_t = [tris[~cand]]
            for a_, b_, c_ in tris[cand]:
                a_, b_, c_ = int(a_), int(b_), int(c_)
                for _r in range(3):                              # turned so a split edge comes first
                    if (min(a_, b_), max(a_, b_)) in mid:
                        break
                    a_, b_, c_ = b_, c_, a_
                mab = mid.get((min(a_, b_), max(a_, b_)))
                mbc = mid.get((min(b_, c_), max(b_, c_)))
                mca = mid.get((min(c_, a_), max(c_, a_)))
                if mab is None:
                    out.append((a_, b_, c_))
                elif mbc is None and mca is None:
                    out += [(a_, mab, c_), (mab, b_, c_)]
                elif mca is None:
                    out += [(mab, b_, mbc), (a_, mab, mbc), (a_, mbc, c_)]
                elif mbc is None:
                    out += [(a_, mab, mca), (mab, b_, c_), (mab, c_, mca)]
                else:
                    out += [(a_, mab, mca), (mab, b_, mbc), (mca, mbc, c_), (mab, mbc, mca)]
            keep_t.append(np.array(out, dtype=np.int64).reshape(-1, 3))
            tris = np.vstack(keep_t)
            q = np.vstack([q, 0.5 * (q[bad[:, 0]] + q[bad[:, 1]])])
            todo = np.arange(n0, len(V))
    out = Mesh(V, tris)
    out.attrs = attrs
    return out


def _dense(P, step: float, *cols):
    """A polyline with a point every ``step`` at most; ``cols`` (arrays along it) interpolated the same way."""
    P = np.asarray(P, float)
    L = np.linalg.norm(np.diff(P, axis=0), axis=1)
    k = np.maximum(1, np.ceil(L / step).astype(int))
    tt = np.concatenate([i + np.arange(kk) / kk for i, kk in enumerate(k)] + [[len(P) - 1.0]])
    i0 = np.minimum(tt.astype(int), len(P) - 2)
    f = (tt - i0)[:, None]
    out = [P[i0] * (1 - f) + P[i0 + 1] * f]
    for c in cols:
        c = np.asarray(c, float)
        if c.ndim == 1:
            out.append(c[i0] * (1 - f[:, 0]) + c[i0 + 1] * f[:, 0])
        else:
            out.append(c[i0] * (1 - f) + c[i0 + 1] * f)
    return out if cols else out[0]


def _way(P):
    """The way along a polyline at each of its points (m)."""
    return np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]


def _cut(P, N, x: float):
    """A polyline with a point at ``x`` metres along it (put in unless one is there): the points, their normals,
    that point's index."""
    s = _way(P)
    x = max(0.0, min(float(x), float(s[-1])))
    k = int(np.searchsorted(s, x))
    if k < len(s) and abs(s[k] - x) < 1e-6:
        return P, N, k
    if k > 0 and abs(s[k - 1] - x) < 1e-6:
        return P, N, k - 1
    f = (x - s[k - 1]) / max(s[k] - s[k - 1], 1e-12)
    p = P[k - 1] * (1 - f) + P[k] * f
    n = _unit(N[k - 1] * (1 - f) + N[k] * f)
    return np.vstack([P[:k], p, P[k:]]), np.vstack([N[:k], n, N[k:]]), k


def _fillets(pts, rad, step_deg: float = 7.0):
    """A polyline with its inner corners rounded: corner i by ``rad[i]`` (less where its two sides are too short).
    Returns the points and, per point, the corner it belongs to (−1: on a straight)."""
    pts = [np.asarray(p, float) for p in pts]
    out, tag = [pts[0]], [-1]
    for i in range(1, len(pts) - 1):
        a, c, b = pts[i - 1], pts[i], pts[i + 1]
        d1, d2 = a - c, b - c
        l1, l2 = float(np.linalg.norm(d1)), float(np.linalg.norm(d2))
        r = float(rad[i])
        if min(l1, l2) < 1e-9 or r <= 0.0:
            out.append(c)
            tag.append(i)
            continue
        d1, d2 = d1 / l1, d2 / l2
        beta = math.acos(max(-1.0, min(1.0, float(d1 @ d2))))
        if beta > math.pi - 2e-2:
            out.append(c)
            tag.append(i)
            continue
        beta = max(beta, math.radians(25.0))
        L = min(r / math.tan(beta / 2), 0.45 * min(l1, l2))
        r = L * math.tan(beta / 2)
        centre = c + _unit(d1 + d2) * r / math.sin(beta / 2)
        x = _unit(c + d1 * L - centre)
        t2 = c + d2 * L - centre
        y = _unit(t2 - x * float(t2 @ x))
        k = max(2, int(math.ceil((math.pi - beta) / math.radians(step_deg))))
        for ang in np.linspace(0.0, math.pi - beta, k + 1):
            out.append(centre + r * (x * math.cos(ang) + y * math.sin(ang)))
            tag.append(i)
    out.append(pts[-1])
    tag.append(-1)
    return np.array(out), np.array(tag)


class _Strand:
    """One strand's dense middle line, piece by piece: where it is, which way its flat faces (NaN = free), how wide
    and thick it is, its zone."""

    def __init__(self, step: float):
        self.step = step
        self.P, self.N, self.w, self.t, self.z = [], [], [], [], []
        self.last = None
        self.sec = None

    def add(self, P, N, sec, zone=0):
        """Points that bear (N given) or a free piece's own points (N None). ``sec`` = (width, thickness)."""
        P = np.atleast_2d(np.asarray(P, float))
        n = len(P)
        self.P.append(P)
        self.N.append(np.full((n, 3), np.nan) if N is None else np.broadcast_to(np.asarray(N, float), (n, 3)))
        self.w.append(np.broadcast_to(np.asarray(sec[0], float), (n,)))
        self.t.append(np.broadcast_to(np.asarray(sec[1], float), (n,)))
        self.z.append(np.broadcast_to(np.asarray(zone, int), (n,)))
        self.last = P[-1]
        self.sec = (float(self.w[-1][-1]), float(self.t[-1][-1]))

    def to(self, b, sec_b, sec_free=None, zone=0, ease=None):
        """A straight free run from where the strand is to ``b`` (not added): the section it has now turns into
        ``sec_free`` on the way and into ``sec_b`` at ``b``."""
        a, b = self.last, np.asarray(b, float)
        pa = self.sec
        pf = sec_free or sec_b
        L = float(np.linalg.norm(b - a))
        k = max(1, int(math.ceil(L / self.step)))
        f = np.linspace(0.0, 1.0, k + 1)[1:-1]
        if not len(f):
            return
        s = f * L
        la = min(ease or 3.0 * max(pa[0], pf[0]), 0.45 * L)
        lb = min(ease or 3.0 * max(sec_b[0], pf[0]), 0.45 * L)
        ga = _smooth(s / max(la, 1e-9))
        gb = _smooth((L - s) / max(lb, 1e-9))
        w = pa[0] + (pf[0] - pa[0]) * ga + (sec_b[0] - pf[0]) * (1 - gb)
        t = pa[1] + (pf[1] - pa[1]) * ga + (sec_b[1] - pf[1]) * (1 - gb)
        self.add(a + (b - a) * f[:, None], None, (w, t), zone)

    def arrays(self):
        return [np.vstack(self.P), np.vstack(self.N), np.concatenate(self.w).copy(), np.concatenate(self.t).copy(),
                np.concatenate(self.z).copy()]


def hook_seat(size: float) -> dict:
    """Where a sling's loop bears in ``hook(size)``: the bowl's bar (radius), its bow (the bowl's own radius) and
    how far the bar's middle lies under the hook's origin – the hook's z is the seat's ``up``, its x the ``axis``."""
    return {"radius": 0.32 * size, "bow": 0.9 * size, "drop": 0.09 * size}


def link_seat(bar: float, width_in: float) -> dict:
    """The same for the lower end of ``master_link`` / a shackle's bow: the bar and the bow it is bent to."""
    return {"radius": bar / 2, "bow": (width_in + bar) / 2, "drop": bar / 2}


class SectionBar(float):
    """Task 0813: a bar that is not round (a crane hook's forged steel), in a seat's ``"radius"``. As a number it is 0:
    the bar's place is its top, where the loop lies. ``section``: (n, 2) its convex outline across the bar – u across,
    z out of the steel, 0 = its top; ``across`` / ``out``: those two directions."""

    def __new__(cls, section, across, out):
        self = super().__new__(cls, 0.0)
        self.section = np.asarray(section, float)
        self.across, self.out = _unit(across), _unit(out)
        return self


def _over_section(lo_a, lo_b, c, bar: SectionBar, rho: float, step_deg: float = 6.0):
    """``_over_bar`` round a ``SectionBar``: the strand lies on the steel's outline (``rho`` off it) from where it comes
    up square to it to where it leaves; along the bar it leans evenly from the one side to the other."""
    w, n = bar.across, bar.out
    ax = np.cross(w, n)
    sg = 1.0 if float((np.asarray(lo_a, float) - np.asarray(lo_b, float)) @ w) >= 0 else -1.0

    def side(lo, s):
        v = np.asarray(lo, float) - c
        q = np.array([float(v @ w), float(v @ n)])
        fi = np.radians(np.arange(0.0, 181.0, 1.5))
        nn = np.stack([s * np.sin(fi), np.cos(fi)], axis=1)
        f = (nn @ bar.section.T).max(axis=1) + rho - nn @ q
        k = int(np.argmax(f <= 0)) if (f <= 0).any() else len(f) - 1
        k = max(1, k)
        t = f[k - 1] / max(1e-12, f[k - 1] - f[k])
        a = fi[k - 1] + (fi[k] - fi[k - 1]) * min(1.0, max(0.0, t))
        slope = float(v @ ax) / min(-1e-6, q[1])          # along the bar per metre up
        return a, slope
    fa, ka = side(lo_a, sg)
    fb, kb = side(lo_b, -sg)
    m = max(5, int(math.ceil((fa + fb) / math.radians(step_deg))))
    fi = np.linspace(sg * fa, -sg * fb, m + 1)
    e = np.roll(bar.section, -1, axis=0) - bar.section      # and both ends of every flat of the outline
    e = np.arctan2(e[:, 1], -e[:, 0])[np.linalg.norm(e, axis=1) > 1e-9]
    e = np.where(np.abs(e) <= math.pi, e, 0.0)
    lo, hi = min(fi), max(fi)
    for k in (e, -e, math.pi - e, e - math.pi):
        k = k[(k > lo + 1e-3) & (k < hi - 1e-3)]
        fi = np.r_[fi, k - 1e-4, k + 1e-4]
    fi = np.sort(fi)[:: 1 if sg < 0 else -1]
    nn = np.stack([np.sin(fi), np.cos(fi)], axis=1)
    P2 = bar.section[np.argmax(nn @ bar.section.T, axis=1)] + rho * nn
    k = np.where(fi * sg >= 0, ka, kb)
    keep, last = [0], P2[0]                                 # (points closer than a few mm add nothing)
    gap = 0.03 * float(np.ptp(bar.section[:, 0]))
    for i in range(1, len(P2) - 1):
        if np.hypot(*(P2[i] - last)) > gap and np.hypot(*(P2[i] - P2[-1])) > gap:
            keep.append(i)
            last = P2[i]
    keep.append(len(P2) - 1)
    P2, nn, k = P2[keep], nn[keep], k[keep]
    out = nn[:, :1] * w + nn[:, 1:] * n
    return c + P2[:, :1] * w + P2[:, 1:] * n + (k * np.minimum(P2[:, 1], 0.0))[:, None] * ax, out


def _bars(w: _Wrap, seats, legs, room: float, flats=None) -> list:
    """The bar each top bears on, as (centre, pull, along, radius): ``pull`` = from the bar's middle to the loop's
    apex. Two loops on one bar (a basket in one hook) sit side by side; on a bowed bar (a hook's bowl) each sits
    where the bowl is square to its leg."""
    n = len(legs)
    S = [dict(seats[i]) if seats and i < len(seats) and seats[i] else {} for i in range(n)]
    same = n == 2 and float(np.linalg.norm(w.tops[0] - w.tops[1])) < max(0.02, 0.5 * room)
    rows = []
    for i in range(n):
        s = S[i]
        target = w.targets[i] if i < len(w.targets) else "hook"
        r = s.get("radius")
        r = r if isinstance(r, SectionBar) else float(r or SEAT_RADIUS.get(target, 0.014))
        up = s.get("up")
        if up is None:
            up = (legs[0] + legs[1]) if same else legs[i]
        up = _unit(up)
        ax = s.get("axis")
        if ax is None:
            ax = flats[i] if flats is not None and flats[i] is not None else w.e1
        ax = np.asarray(ax, float)
        ax = ax - up * float(ax @ up)
        if np.linalg.norm(ax) < 1e-6:
            ax = np.cross(up, w.axis)
        ax = _unit(ax)
        bow = float(s.get("bow") or 0.0)
        lean = math.asin(max(-1.0, min(1.0, -float(legs[i] @ ax))))
        rows.append([w.tops[i], up, ax, r, bow, bow * lean if s.get("shift") is None else float(s["shift"])])
    if same and all(s.get("shift") is None for s in S):
        rows[1][1], rows[1][2] = rows[0][1], rows[0][2]            # one bar: one frame
        d = rows[0][5] - rows[1][5]
        need = room * 1.04
        if abs(d) < need:
            # which loop sits on which side: as the legs lean; legs that lean alike (both square to the bar) keep
            # the order of the line – never the sign of a rounding error, or a turned scene swaps the two loops
            lean = -float(legs[0] @ rows[0][2]) + float(legs[1] @ rows[0][2])
            sign = -1.0 if (d < -1e-7 or (abs(d) <= 1e-7 and lean < -1e-6)) else 1.0
            mid = 0.5 * (rows[0][5] + rows[1][5])
            rows[0][5], rows[1][5] = mid + sign * need / 2, mid - sign * need / 2
    out = []
    for top, up, ax, r, bow, shift in rows:
        c = top - up * r
        if bow > 1e-6:
            th = max(-1.2, min(1.2, shift / bow))
            out.append((c + ax * bow * math.sin(th) + up * bow * (1 - math.cos(th)),
                        up * math.cos(th) - ax * math.sin(th), ax * math.cos(th) + up * math.sin(th), r))
        else:
            out.append((c + ax * shift, up, ax, r))
    return out


def _over_bar(lo_a, lo_b, bar, t_bar: float, step_deg: float = 6.0):
    """A strand that comes up from ``lo_a``, lies over the bar and goes down to ``lo_b``: its points on the bar and
    the outward directions there (the thickness direction)."""
    c, pull, ax, r = bar
    if isinstance(r, SectionBar):                    # task 0813: a hook's own steel
        return _over_section(lo_a, lo_b, c, r, t_bar / 2 + 0.0007 + 0.006 * float(np.ptp(r.section[:, 0])),
                             step_deg)
    y = np.cross(ax, pull)
    rho = r + t_bar / 2
    va, vb = np.asarray(lo_a, float) - c, np.asarray(lo_b, float) - c
    sa = 1.0 if float(va @ y) >= float(vb @ y) else -1.0

    def leave(v, s):
        p, q = float(v @ pull), s * float(v @ y)
        al = math.atan2(q, p)
        if al < 0:
            al += 2 * math.pi
        return al - math.acos(min(1.0, rho / max(math.hypot(p, q), 1e-9)))
    fa, fb = leave(va, sa), leave(vb, -sa)
    k = max(3, int(math.ceil((fa + fb) / math.radians(step_deg))))
    ang = np.linspace(sa * fa, -sa * fb, k + 1)
    out = np.cos(ang)[:, None] * pull + np.sin(ang)[:, None] * y
    return c + rho * out, out


def _choke_frame(w: _Wrap, reach_eye: float, reach_bend: float):
    """What a choke's drawing starts from: the on-part stretch a..b it keeps, the choke point C, the direction back
    along the piece that comes through (dt), up the standing part (u), into the bend (bis), the bend plane's normal."""
    P = w.P
    it = w.ithr
    C = P[it].copy()
    u = _unit(w.tops[0] - C)
    a, b = w.a, min(w.b, it)
    s = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(P[:it + 1], axis=0), axis=1))]
    if a == 0 or s[a] < 1e-6:                            # the eye lies on the part: it lifts off a little before C
        a = int(np.searchsorted(s, min(reach_eye, 0.25 * s[-1])))
    if b >= it or s[it] - s[b] < 1e-6:
        b = int(np.searchsorted(s, s[it] - min(reach_bend, 0.25 * s[-1]), side="right")) - 1
    a = max(w.a, min(a, it - 2))
    b = max(a + 1, min(b, it - 1 if w.b >= it else w.b))
    dt = _unit(P[b] - C)
    nb = np.cross(dt, u)
    if np.linalg.norm(nb) < 0.05:
        nb = w.axis.copy()
    nb = _unit(nb)
    if float(nb @ w.axis) < 0:
        nb = -nb
    bis = dt + u
    if np.linalg.norm(bis) < 0.05:                       # the standing part runs straight on: the eye lies on top
        out = w.N[b] - u * float(w.N[b] @ u)
        bis = out if np.linalg.norm(out) > 1e-6 else np.cross(nb, u)
    bis = _unit(bis)
    beta = math.acos(max(-1.0, min(1.0, float(dt @ u))))
    return a, b, C, u, dt, bis, nb, max(beta, math.radians(25.0))


def _label(P, N, at: int, length: float, width: float, lift, lvl: dict) -> Mesh | None:
    """A plain tag (no text, no mark) lying on a strand from dense index ``at`` on."""
    s = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(P[at:], axis=0), axis=1))]
    k = int(np.searchsorted(s, length))
    if k < 2 or at + k >= len(P):
        return None
    sl = slice(at, at + k + 1)
    lift = np.broadcast_to(np.asarray(lift, float), (len(P),))[sl]
    return _ribbon(P[sl] + N[sl] * (lift[:, None] + 0.0009), N[sl], width, 0.0012, lvl, zone=ZONE_LABEL, band=True,
                   piece=PIECE_LABEL)


# ---------------------------------------------------------------------------------------------------------------------
# a round sling: the endless loop, doubled

def _round_sections(w: _Wrap):
    sw, th = w.sw, w.th
    per = 2 * (sw - th) + math.pi * th
    dia = w.dia if w.dia > 1e-6 else per / math.pi * 0.72
    return dict(on=(sw, th), free=(1.16 * dia, 0.88 * dia), bar=(0.9 * sw, 1.12 * th), per=per)


def _round_sling(w: _Wrap, seats, lvl: dict, part: _Part) -> list:
    sec = _round_sections(w)
    on, fr, onbar, per = sec["on"], sec["free"], sec["bar"], sec["per"]
    wf, tf = fr
    half = 0.51 * w.sw
    st = _Strand(max(0.006, 0.3 * wf))
    if w.choke:
        rho_t = 0.45 * max(wf, tf) + tf / 2              # the pair bends round the eye's own strand
        a, b, C, u, dt, bis, nb, beta = _choke_frame(w, 1.6 * w.sw, rho_t / math.tan(math.radians(60.0)) + 0.5 * w.sw)
        Pon, Non, B = w.P[a:b + 1], w.N[a:b + 1], w.across(a, b)
        A = C + bis * rho_t / math.sin(beta / 2)         # the eye's strand: the middle of the pair's bend
        arc, tag = _fillets([Pon[-1], C, w.tops[0]], [0.0, rho_t, 0.0])
        arc = arc[1:-1]
        Ta = _tangents(np.vstack([Pon[-1], arc, w.tops[0]]), False)[1:-1]
        Narc = np.cross(Ta, nb)
        if float(Narc[0] @ Non[-1]) < 0:
            Narc = -Narc
        op = 0.51 * wf
        bar = _bars(w, seats, [u], onbar[0])[0]
        over, out = _over_bar(arc[-1] + nb * op, arc[-1] - nb * op, bar, onbar[1])
        de = A - Pon[0]
        de = _unit(de) if np.linalg.norm(de) > 1e-6 else -dt
        au = _unit(nb - de * float(nb @ de))
        nU = np.cross(au, de)
        if float(nU @ Non[0]) < 0:
            nU = -nU
        hw = 1.01 * wf + 0.5 * wf + 0.001                 # the eye's legs pass either side of the pair
        re = min(hw, 1.25 * wf)
        tt = np.linspace(0.0, math.pi / 2, 7)
        cm = A - au * (hw - re) - de * re
        cp = A + au * (hw - re) - de * re
        Um = cm + re * (-np.cos(tt)[:, None] * au + np.sin(tt)[:, None] * de)
        Up = cp + re * (np.sin(tt)[:, None] * au + np.cos(tt)[:, None] * de)
        st.add(Pon + B * half, Non, on)                              # round the part, one strand
        st.to(arc[0] + nb * op, fr, fr)
        st.add(arc + nb * op, Narc, fr)                              # through the eye and up
        st.to(over[0], onbar, fr)
        st.add(over, out, onbar)                                     # the bight over the hook
        st.to(arc[-1] - nb * op, fr, fr)
        st.add((arc - nb * op)[::-1], Narc[::-1], fr)                # down through the eye
        st.to(Pon[-1] - B[-1] * half, on, fr)
        st.add((Pon - B * half)[::-1], Non[::-1], on)                # back round the part, the other strand
        eye0 = sum(len(p) for p in st.P)
        st.to(Um[0], fr, fr)
        st.add(np.vstack([Um, Up]), nU, fr)                          # the eye: the bight the pair passes through
        st.to(Pon[0] + B[0] * half, on, fr)
        mark = 3                                                     # the label: on the standing part, going up
    else:
        a, b = w.a, w.b
        Pon, Non, B = w.P[a:b + 1], w.N[a:b + 1], w.across(a, b)
        legs = [_unit(w.tops[0] - Pon[0]), _unit(w.tops[1] - Pon[-1])]
        bars = _bars(w, seats, legs, onbar[0])
        o0, n0 = _over_bar(Pon[0] - B[0] * half, Pon[0] + B[0] * half, bars[0], onbar[1])
        o1, n1 = _over_bar(Pon[-1] + B[-1] * half, Pon[-1] - B[-1] * half, bars[1], onbar[1])
        st.add(Pon + B * half, Non, on)
        st.to(o1[0], onbar, fr)
        st.add(o1, n1, onbar)
        st.to(Pon[-1] - B[-1] * half, on, fr)
        st.add((Pon - B * half)[::-1], Non[::-1], on)
        st.to(o0[0], onbar, fr)
        mark = len(st.P)                                             # the label: on the first leg, going up
        st.add(o0, n0, onbar)
        st.to(Pon[0] + B[0] * half, on, fr)
    P, N, ww, tt_, z = st.arrays()
    out = []
    # the cover's joint (its ends overlapped and sewn) and the label beside it, on a free run clear of hook and part
    starts = np.r_[0, np.cumsum([len(p) for p in st.P])]
    i0, i1 = (int(starts[mark - 1]), int(starts[mark])) if w.choke else (int(starts[mark - 1]), int(starts[mark]))
    T, Nf = _frames(P, N, True)
    if i1 - i0 > 12:
        j = i0 + int(0.55 * (i1 - i0))
        k = min(i1 - 2, j + max(2, int(round(0.07 / st.step))))
        z[j:k] = ZONE_STITCH
        tt_[j:k] *= 1.12
        if lvl["links"]:
            out.append(_label(P, Nf, k, 0.075, min(0.04, 1.2 * wf), tt_ / 2, lvl))
    piece = np.zeros(len(P))
    if w.choke:
        piece[eye0:] = PIECE_CHOKE_EYE
    out.insert(0, _ribbon(P, Nf, ww, tt_, lvl, zone=z, per=per, closed=True, piece=piece, part=part, shade=N))
    return out


# ---------------------------------------------------------------------------------------------------------------------
# a web sling: one flat band, a sewn eye at each end

def web_eye_length(width: float) -> float:
    """A sewn eye's inside length (m): at least 3 x the band's width up to 150 mm, 2.5 x above (EN 1492-1 as makers
    quote it); narrow slings are drawn with the 0.25 m most makers give them at least. A planning number."""
    return max(0.25, 3.0 * width) if width <= 0.15 else 2.5 * width


def _web_sling(w: _Wrap, seats, lvl: dict, part: _Part) -> list:
    W, T = w.sw, w.th
    stripes = sling_stripes(w.d)
    ply = T / 2
    We = W / 2 if W > 0.075 else W                       # a wide sling's eye is folded to half its width
    te = ply * W / We
    sleeve = 0.0015
    band, stitch = (W, T), (W, 1.22 * T)
    ring0, ring, ringw = (W - 0.002, ply), (We, te), (We + 0.004, te + sleeve)
    bury = min(0.03, 0.5 * W)                            # the eye's plies start inside the sewn overlap
    Le = web_eye_length(W)
    step = max(0.006, 0.15 * W)
    out = []

    def apex(bar):
        return bar[0] + bar[1] * bar[3]

    def top_eye(st, base, n_out, bar, leg):
        """The eye over a bar, from the band's end at ``base`` (the two plies part there; they start a little
        inside the sewn overlap, so no end shows)."""
        o, no = _over_bar(base + n_out * ply / 2, base - n_out * ply / 2, bar, ringw[1])
        back = base - leg * bury
        st.add(np.array([back, base]) + n_out * ply / 2, n_out, ring0)
        st.to(o[0], ringw, ring, ease=1.2 * W)
        st.add(o, no, ringw)
        st.to(base - n_out * ply / 2, ring0, ring, ease=1.2 * W)
        st.add(np.array([base, back]) - n_out * ply / 2, -n_out, ring0)

    def finish_ring(st, base, piece=PIECE_EYE):
        P, N, ww, tt_, z = st.arrays()
        far = np.linalg.norm(P - base, axis=1)
        m = far > 0.32 * far.max()                       # the wear sleeve: on the part of the eye that bears
        z[m] = ZONE_SLEEVE
        ww[m] = np.maximum(ww[m], ringw[0])
        tt_[m] = np.maximum(tt_[m], ringw[1])
        return _ribbon(P, N, ww, tt_, lvl, zone=z, band=True, stripes=stripes, piece=piece, part=part)

    def body(st, zone_len_a, zone_len_b):
        P, N, ww, tt_, z = st.arrays()
        s = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        m = (s < zone_len_a) | (s > s[-1] - zone_len_b)
        z[m] = ZONE_STITCH
        tt_[m] = stitch[1]
        on = m & ~np.isnan(N[:, 0])                      # sewn where it bears: thicker, so its middle lies higher
        P[on] += _unit(N[on]) * (stitch[1] - T) / 2
        return P, N, ww, tt_, z, s

    if w.choke:
        ts = ringw[1]
        a, b, C, u, dt, bis, nb, beta = _choke_frame(w, 0.12, 0.5 * We / math.sin(math.radians(60.0)) + 0.02)
        Pon, Non = w.P[a:b + 1], w.N[a:b + 1]
        cut = 0.5 * We / math.sin(beta / 2)              # the band lies flat on the eye's strap: a bevelled bend
        if beta > math.pi - 0.05:
            line, tag = np.vstack([Pon[-1], C, w.tops[0]]), np.array([-1, 1, -1])
        else:
            line, tag = _fillets([Pon[-1], C + dt * min(cut, 0.8 * np.linalg.norm(Pon[-1] - C)), C + u * cut,
                                  w.tops[0]], [0.0, 1.6 * T, 1.6 * T, 0.0])
        Tl = _tangents(line, False)
        Nl = np.cross(Tl, nb)
        if float(Nl[0] @ Non[-1]) < 0:
            Nl = -Nl
        bend, Nbend = line[1:-1], Nl[1:-1]
        A = C + bis * (0.5 * We / math.tan(beta / 2) + T / 2 + ts / 2) if beta < math.pi - 0.05 else \
            C + bis * (T / 2 + ts / 2)
        # the top eye
        bar = _bars(w, seats, [u], We, [np.cross(Nl[-1], u)])[0]
        ut = _unit(apex(bar) - bend[-1])                 # the band aims at where its eye really bears
        room = float(np.linalg.norm(apex(bar) - bend[-1]))
        le = min(Le, 0.45 * room)
        base_t = apex(bar) - ut * le
        y = np.cross(bar[2], bar[1])
        n_t = y - ut * float(y @ ut)
        n_t = _unit(n_t) * (1.0 if float(n_t @ Nl[-1]) >= 0 else -1.0)
        # the choke's eye: a belt round the band – strap across its back, a leg past each edge, back to the base.
        # The eye has its full length: where the free piece is shorter, its sewn base lies back on the part and
        # the eye's two plies lie on the part up to where the sling leaves it.
        free = float(np.linalg.norm(A - Pon[0]))
        hw = W / 2 + ts / 2 + 0.001
        rc = ts / 2 + T / 2 + 0.001
        h_ring = math.sqrt(max((Le - hw) ** 2 - hw ** 2, (2.5 * hw) ** 2))
        de = _unit(A - Pon[0])
        au = _unit(w.axis - de * float(w.axis @ de))
        n_e = np.cross(au, de)
        if float(n_e @ Non[0]) < 0:
            n_e = -n_e
        need = h_ring + rc
        s_on = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(Pon, axis=0), axis=1))]
        back = min(need - free, 0.45 * s_on[-1])         # how far back on the part the base lies (< 0: in the air)
        st = _Strand(step)
        if back > 1e-4:
            Pon, Non, ke = _cut(Pon, Non, back)
            Pon, Non, kb = _cut(Pon, Non, min(back + bury, 0.5 * s_on[-1]))
            base_e = Pon[ke].copy()
            st.add(Pon[ke], Non[ke], stitch)
            st.add(Pon[ke + 1:], Non[ke + 1:], band)
        else:
            base_e = A - de * need
            st.add(base_e, n_e, stitch)
            st.to(Pon[0], band, band)
            st.add(Pon, Non, band)
        st.to(bend[0], band, band)
        st.add(bend, Nbend, band)
        st.to(base_t, band, band)
        st.add(base_t, n_t, stitch)
        ls = min(1.2 * W + 0.06, 0.4 * (room - le))
        P, N, ww, tt_, z, s = body(st, min(1.2 * W + 0.06, 0.3 * s_on[-1] + max(0.0, -back)), ls)
        T_, Nf = _frames(P, N, False)
        out.append(_ribbon(P, Nf, ww, tt_, lvl, zone=z, band=True, stripes=stripes, part=part, shade=N))
        if lvl["links"] and ls > 0.05:
            at = int(np.searchsorted(s, s[-1] - ls - 0.045))
            out.append(_label(P, Nf, at, 0.07, 0.035, tt_ / 2, lvl))
        r1 = _Strand(step)
        top_eye(r1, base_t, n_t, bar, ut)
        out.append(finish_ring(r1, base_t))
        tq = np.linspace(0.0, math.pi / 2, 6)
        cp = A + au * (hw - rc) - de * rc
        cm = A - au * (hw - rc) - de * rc
        Kp = cp + rc * (np.cos(tq)[:, None] * au + np.sin(tq)[:, None] * de)
        Km = cm + rc * (-np.sin(tq)[:, None] * au + np.cos(tq)[:, None] * de)
        r2 = _Strand(step)
        if back > 1e-4:
            # on the part the two plies lie on each other; they part towards the band's edges over the eye's last
            # stretch (the free piece, or three half-widths when that is shorter)
            Pe, Ne = Pon[:kb + 1], Non[:kb + 1]
            se = _way(Pe)
            Bv = _unit(np.cross(Ne, _tangents(Pe, False)))
            if float(Bv[0] @ au) < 0:
                Bv = -Bv
            run = max(free - rc, 1e-3)
            fan = min(run + back, max(run, 3.0 * hw))
            off = (hw * np.clip(1.0 - (run + se) / fan, 0.0, 1.0))[:, None] * Bv
            r2.add((Pe + Ne * ply / 2 + off)[::-1], -Ne[::-1], ring0)
            r2.to(Kp[0], ringw, ring, ease=1.2 * W)
            r2.add(Kp, -(Kp - cp) / rc, ringw)
            r2.to(Km[0], ringw, ringw)
            r2.add(Km, -(Km - cm) / rc, ringw)
            r2.to(Pe[0] - Ne[0] * ply / 2 - off[0], ring0, ring, ease=1.2 * W)
            r2.add(Pe - Ne * ply / 2 - off, Ne, ring0)
        else:
            back_e = base_e - de * bury
            r2.add(np.array([back_e, base_e]) + n_e * ply / 2, -n_e, ring0)
            r2.to(Kp[0], ringw, ring, ease=1.2 * W)
            r2.add(Kp, -(Kp - cp) / rc, ringw)
            r2.to(Km[0], ringw, ringw)
            r2.add(Km, -(Km - cm) / rc, ringw)
            r2.to(base_e - n_e * ply / 2, ring0, ring, ease=1.2 * W)
            r2.add(np.array([base_e, back_e]) - n_e * ply / 2, n_e, ring0)
        out.append(finish_ring(r2, base_e, PIECE_CHOKE_EYE))
        return out
    a, b = w.a, w.b
    Pon, Non = w.P[a:b + 1], w.N[a:b + 1]
    B = w.across(a, b)
    legs = [_unit(w.tops[0] - Pon[0]), _unit(w.tops[1] - Pon[-1])]
    bars = _bars(w, seats, legs, We, [B[0], B[-1]])
    bases, ns, ls = [], [], []
    for i, (lo, nrm) in enumerate(((Pon[0], Non[0]), (Pon[-1], Non[-1]))):
        legs[i] = _unit(apex(bars[i]) - lo)              # the band aims at where its eye really bears
        room = float(np.linalg.norm(apex(bars[i]) - lo))
        le = min(Le, 0.45 * room)
        bases.append(apex(bars[i]) - legs[i] * le)
        y = np.cross(bars[i][2], bars[i][1])
        n_t = y - legs[i] * float(y @ legs[i])
        ns.append(_unit(n_t) * (1.0 if float(n_t @ nrm) >= 0 else -1.0))
        ls.append(min(1.2 * W + 0.06, 0.4 * (room - le)))
    st = _Strand(step)
    st.add(bases[0], ns[0], stitch)
    st.to(Pon[0], band, band)
    st.add(Pon, Non, band)
    st.to(bases[1], band, band)
    st.add(bases[1], ns[1], stitch)
    P, N, ww, tt_, z, s = body(st, ls[0], ls[1])
    T_, Nf = _frames(P, N, False)
    out.append(_ribbon(P, Nf, ww, tt_, lvl, zone=z, band=True, stripes=stripes, part=part, shade=N))
    if lvl["links"] and ls[0] > 0.05:
        at = int(np.searchsorted(s, ls[0] + 0.01))
        out.append(_label(P, Nf, at, 0.07, 0.035, tt_ / 2, lvl))
    for i in (0, 1):
        r = _Strand(step)
        top_eye(r, bases[i], ns[i], bars[i], legs[i])
        out.append(finish_ring(r, bases[i]))
    return out


# ---------------------------------------------------------------------------------------------------------------------
# a chain round a part

CHAIN_LIE = 1.331        # x d: how far a link's middle lies off the part when the links lie at ±45° on it


CHAIN_NEAR_BUDGET = 24000     # triangles of one chain sling's links at the near level (study 0504's table: 25k)


def _link(d: float, count: int) -> Mesh:
    """G1's link, a little lighter (there are many round a part), and lighter still on a long chain, so one sling's
    links stay within ``CHAIN_NEAR_BUDGET``."""
    for n_arc, n in ((7, 6), (6, 6), (6, 5), (5, 5), (4, 5), (4, 4), (3, 4)):
        link = stadium(3.0 * d, 1.35 * d, d, n_arc=n_arc, n=n)
        if count * len(link.tris) <= CHAIN_NEAR_BUDGET:
            break
    return link


def _links(line, Nc, d: float, start: float = 0.0):
    """G1's link at every pitch along a line, every other one turned 90° (±45° to the given normals, so each link
    lies on the part): the mesh, with its own normals."""
    T, N = _frames(line, Nc, False)
    s = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    p = 3.0 * d
    n = int(math.floor((s[-1] - start) / p + 1e-6))      # a line cut to whole links keeps its last one
    if n < 1:
        return None
    sm = start + p * (np.arange(n) + 0.5)

    def at(x):
        return np.stack([np.interp(x, s, line[:, k]) for k in range(3)], axis=1)
    c = at(sm)
    z = _unit(at(np.minimum(sm + p / 2, s[-1])) - at(np.maximum(sm - p / 2, 0.0)))
    nn = np.stack([np.interp(sm, s, N[:, k]) for k in range(3)], axis=1)
    nn = _unit(nn - z * (nn * z).sum(1, keepdims=True))
    bb = np.cross(z, nn)
    sg = np.where(np.arange(n) % 2 == 0, 1.0, -1.0)[:, None]
    x = _unit(nn * math.cos(math.pi / 4) + sg * bb * math.sin(math.pi / 4))
    y = np.cross(z, x)
    link = _link(d, n)
    R = np.stack([x, y, z], axis=2)                       # (n, 3, 3): columns = the link's axes
    V = np.einsum("nij,vj->nvi", R, link.verts) + c[:, None, :]
    F = link.tris[None, :, :] + (np.arange(n) * len(link.verts))[:, None, None]
    return Mesh(V.reshape(-1, 3), F.reshape(-1, 3).astype(np.int64))


def _chain(w: _Wrap, seats, lvl: dict, part: "_Part | None" = None) -> tuple:
    d = w.dia if w.dia > 1e-6 else w.th / 3.35
    P, a, b = w.P.copy(), w.a, w.b
    drop = max(0.0, w.th / 2 - CHAIN_LIE * d)             # the core's line: links upright; drawn: at ±45°, lower
    P[a:b + 1] -= w.N[a:b + 1] * drop
    Nc = np.full_like(P, np.nan)
    Nc[a:b + 1] = w.N[a:b + 1]
    parts, fittings = [], []
    if w.choke:
        r = 3.6 * d                                       # the choke hook's size for this chain (a planning number)
        seat = hook_seat(r)
        rho = seat["radius"] + CHAIN_LIE * d
        a2, b2, C, u, dt, bis, nb, beta = _choke_frame(w, 1.0 * r, rho)
        centre = C + bis * rho / math.sin(beta / 2)
        zh = P[a2] - centre
        zh = _unit(zh) if np.linalg.norm(zh) > 1e-6 else -bis
        tm = _unit(u - dt)
        yh = tm - zh * float(tm @ zh)
        yh = _unit(yh) if np.linalg.norm(yh) > 1e-6 else nb
        xh = np.cross(yh, zh)
        M = np.eye(4)
        M[:3, 0], M[:3, 1], M[:3, 2] = xh, yh, zh
        M[:3, 3] = centre + zh * seat["drop"]
        hk = hook(r).moved(M)
        lift = np.zeros(3)
        if part is not None:                              # the hook as a whole off the part; the chain comes to it
            clear = _clear_mesh(hk, part, rigid=len(hk.verts))
            lift = clear.verts[0] - hk.verts[0]
            hk = clear
        fittings.append(hk)
        top_h = M[:3, 3] + lift + zh * 3.25 * r
        bend, tag = _fillets([P[b2], C + lift, w.tops[0]], [0.0, rho, 0.0])
        line = np.vstack([top_h, P[a2:b2 + 1], bend[1:]])
        Nl = np.full_like(line, np.nan)
        Nl[1:2 + b2 - a2] = w.N[a2:b2 + 1]
    else:
        wide = 3.35 * d                                   # a link's outside width
        if a > 0 and b < len(P) - 1 and float(np.linalg.norm(P[0] - P[-1])) < 1.1 * wide:
            # both legs in one hook: they hang side by side there (in a master link), never one through the other
            up = _unit(P[0] - 0.5 * (P[a] + P[b]))
            ax = P[a] - P[b]
            ax = ax - up * float(ax @ up)
            ax = _unit(ax) if np.linalg.norm(ax) > 1e-6 else w.e1
            for lo, hi, top, sgn in ((0, a, 0, 1.0), (b, len(P) - 1, len(P) - 1, -1.0)):
                way = np.linalg.norm(P[lo:hi + 1] - P[top], axis=1)
                far = float(np.linalg.norm(P[a if top == 0 else b] - P[top]))
                P[lo:hi + 1] += sgn * 0.55 * wide * np.clip(1.0 - way / max(far, 1e-9), 0.0, 1.0)[:, None] * ax
        line, Nl = P, Nc
    line, Nl = _dense(line, max(0.5 * d, 0.004), Nl)
    # whole links only, counted from the line's start (a choke: its first link hangs in the choke hook): what is
    # left over goes off the far end – so the far level's tube ends where the near level's links end
    sl = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    left = sl[-1] - 3.0 * d * math.floor(sl[-1] / (3.0 * d))
    lead = 0.0
    if left > 1e-6 and sl[-1] > 3.0 * d:
        i0 = int(np.searchsorted(sl, lead, side="right")) - 1
        i1 = int(np.searchsorted(sl, sl[-1] - (left - lead), side="left"))
        if i0 < i1 and np.isnan(Nl[i0, 0]) and np.isnan(Nl[i1, 0]):
            def at(x):
                return np.array([np.interp(x, sl, line[:, k]) for k in range(3)])
            first, last = at(lead), at(sl[-1] - (left - lead))
            line, Nl = line[i0:i1 + 1].copy(), Nl[i0:i1 + 1].copy()
            line[0], line[-1] = first, last
    if lvl["links"]:
        lk = _links(line, Nl, d)
        if lk is not None:
            if part is not None:
                count = int(math.floor(float(np.linalg.norm(np.diff(line, axis=0), axis=1).sum()) / (3.0 * d) + 1e-6))
                lk = _clear_mesh(lk, part, rigid=len(_link(d, count).verts))
            parts.append(lk)
    else:
        T, N = _frames(line, Nl, False)
        given = np.isnan(Nl[:, 0])
        ends = np.flatnonzero(given[1:] != given[:-1])
        keep = _thin(line, T, N, np.full(len(line), d), np.full(len(line), d), np.zeros(len(line), int), lvl, False,
                     np.unique(np.r_[ends, ends + 1]))
        tb = tube(line[keep], 1.15 * d, n=6)
        parts.append(_clear_mesh(tb, part, sag=lvl["sag"] + 1e-4) if part is not None else tb)
    return parts, fittings


# ---------------------------------------------------------------------------------------------------------------------
# pads, and the whole sling

PAD_THICK, PAD_REACH = 0.006, 0.10       # a plain edge pad: its thickness and how far it runs past the edge (m)


def _pads(w: _Wrap, lvl: dict) -> list:
    """A plain pad under the sling at each padded edge; the sling's line is lifted onto it. Edges closer together
    than a pad is long share ONE pad (never pad on pad); a pad thins out over its last 20 mm, and the sling comes
    down with it – it lies on the pad everywhere, never in it."""
    out = []
    lay = float(w.d.get("lay_width") or w.sw)
    runs = []
    for c in w.d.get("corners") or []:
        if not c.get("padded"):
            continue
        at = np.asarray(c["at"], float)
        dist = np.linalg.norm(w.P[w.a:w.b + 1] - at, axis=1)
        reach = float(c.get("radius") or 0.0) + PAD_REACH + w.th
        m = np.flatnonzero(dist < reach) + w.a
        if len(m) < 2:
            continue
        # the stretch round this edge only: the points near it that follow one another (a line that comes back
        # past the same edge – a second turn – is a stretch of its own)
        cut = np.flatnonzero(np.diff(m) > 1)
        for part in np.split(m, cut + 1):
            if len(part) >= 2:
                runs.append([int(part[0]), int(part[-1])])
    runs.sort()
    merged = []
    for lo, hi in runs:
        if merged and lo <= merged[-1][1] + 1:
            merged[-1][1] = max(merged[-1][1], hi)
        else:
            merged.append([lo, hi])
    for lo, hi in merged:
        base = w.P[lo:hi + 1] - w.N[lo:hi + 1] * (w.th / 2)
        s = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(base, axis=0), axis=1))]
        ramp = _smooth(np.minimum(s, s[-1] - s) / 0.02)
        thick = np.maximum(PAD_THICK * ramp, 2e-4)
        w.P[lo:hi + 1] += w.N[lo:hi + 1] * (thick + 3e-5)[:, None]
        out.append(_ribbon(base + w.N[lo:hi + 1] * (thick / 2)[:, None], w.N[lo:hi + 1], 1.3 * lay + 0.03, thick, lvl,
                           zone=ZONE_PAD, band=True, piece=PIECE_PAD))
    return out


#: the EN 1492 colour code as drawn (linear RGB) – made from ``sling_standard.NAMES``, the one shade per colour the
#: node pictures draw too (owner's Q5, task 0657a; before it this table was its own, a darker "used" shade)
SLING_COLOURS = {n: _SS.linear(h) for n, h in _SS.NAMES.items()}


def sling_colour(path: dict) -> tuple:
    """The colour a textile sling is drawn in (linear RGB): by its WLL's colour name; an unknown name: a plain light
    sling. A company's own colour (owner, 11 Dec 2026): ``colour`` may also be three numbers 0 … 1 (linear RGB)."""
    col = path.get("colour")
    if isinstance(col, (list, tuple)) and len(col) == 3:
        try:
            rgb = tuple(float(c) for c in col)
        except (TypeError, ValueError):
            rgb = None
        if rgb is not None and all(math.isfinite(c) for c in rgb):
            return tuple(min(1.0, max(0.0, c)) for c in rgb)
        return (0.75, 0.75, 0.72)
    if isinstance(col, str) and col.strip().startswith("#"):   # task 0657a: a company's own "#RRGGBB"
        rgb = _SS.linear(col)
        if rgb is not None:
            return rgb
    return SLING_COLOURS.get(str(col or "").lower(), (0.75, 0.75, 0.72))


def sling_stripes(path: dict) -> int:
    """Black tracer stripes woven into a web sling: the path's own ``stripes`` when a company's table gave them (task
    0657a, F4), else one per tonne of WLL – a makers' convention, not EN 1492-1 –, none on a round sling's cover, none
    above 10 t."""
    if path.get("kind") != "web_sling":
        return 0
    own = path.get("stripes")
    if _SS.whole(own) and 0 <= own <= _SS.MAX_STRIPES:
        return int(own)
    t = float(path.get("wll") or 0.0) / 1000.0
    if t > 10.0 + 1e-6:
        return 0
    return max(1, int(math.floor(t + 0.5)))


def sling_round_part(path: dict, seats=None, detail: str = "near", outline=None) -> dict:
    """A sling round a part as meshes, from its wrap path (the dict form of ``tasks/0602/WRAP-PATH.md``), in the
    path's own frame (the load at rest).

    ``seats``: per top what its loop bears on – ``{"radius", "axis", "up", "bow", "shift"}`` (``hook_seat``,
    ``link_seat``; ``shift`` = where along the bar the loop sits, m, for several slings in one hook);
    left out: a bar by the top's ``target``, a round sling's loops across the sling's plane, a web sling's eye flat.
    ``detail``: "near" or "far" (``DETAIL``).
    ``outline``: the part's section where the sling goes round it, as points in the path's frame (the convex
    outline the wrap was worked out on) – with it nothing is drawn inside the part itself. Left out, the part is
    taken from the path: where the sling lies on it, and past the two points where it leaves from the path's
    ``corners`` (the rest of that edge's rounding, then a flat face up to where the two faces meet – the fullest
    part the path allows, so nothing is drawn inside a part that is not seen).

    Returns ``{"textile", "steel", "fittings", "pads"}``, each a Mesh or None: the textile sling; a chain's links;
    a chain choke's hook (its own mesh, so it can have its own colour); the edge pads. The textile and the pads
    carry ``attrs["normal"]``, ``attrs["fr_sling"]`` and ``attrs["fr_sling_w"]`` per vertex (the look reads them);
    every piece is a closed shell."""
    lvl = DETAIL[detail]
    w = _Wrap(path)
    pads = _pads(w, lvl)
    textile, steel, fittings = [], [], []
    part = _Part(w, outline)
    if w.kind == "chain":
        steel, fittings = _chain(w, seats, lvl, part)
    elif w.kind == "web_sling":
        textile = _web_sling(w, seats, lvl, part)
    else:
        textile = _round_sling(w, seats, lvl, part)
    textile = [_clear_mesh(m, part, sag=lvl["sag"] + 1e-4) for m in textile if m is not None]
    return {"textile": join_slings(*textile) if textile else None,
            "steel": join(*steel) if steel else None,
            "fittings": join(*fittings) if fittings else None,
            "pads": join_slings(*pads) if pads else None}


def sling_sizes(kind: str, wll_t: float) -> dict:
    """Sizes of a textile sling by its WLL for hand-made paths, pictures and tests (m) – invented, in the range
    makers print (report of task 0603: read from search extracts, so planning numbers). The app's own numbers come
    with the wrap path (``core/lifting_wrap.sling_of``)."""
    t = float(wll_t)
    if kind == "web_sling":
        w = 0.030 * t                                   # 30 mm of width per tonne (duplex)
        return {"strand_width": w, "lay_width": w, "thickness": 0.006, "diameter": 0.0, "strands": 1}
    w = (38.0 + 7.0 * t) / 1000.0                       # one strand flattened under load
    th = (5.0 + 1.2 * t) / 1000.0
    per = 2 * (w - th) + math.pi * th
    return {"strand_width": w, "lay_width": 2 * w, "thickness": th, "diameter": per / math.pi * 0.72, "strands": 2}
