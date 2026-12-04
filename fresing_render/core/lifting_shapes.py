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
