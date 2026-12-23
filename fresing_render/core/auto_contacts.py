"""Find joints, part 1 (task 0751, study 0590): which faces of two parts touch – no Blender, NumPy only.

The input is a FLAT list of placed parts (``Part``: a unique ``Shape`` + its world matrix), the way every import
already stores them: the mesh in the part's own coordinates (metres), its CAD faces (``fr_face_starts``) and its round
faces' axes (``fr_axes``, ``fr_axis_faces``, ``fr_axis_radii`` – task 0608: each round face's OWN radius). The STEP
tree is never read: a customer's file is often a flat list.

``contacts(parts)`` gives every ``Contact`` between parts whose boxes come within ``NEAR``:

* **flat** – two flat faces facing each other, ``-TOUCH … GAP`` apart and overlapping (a block on a plate, a guide
  block's side in its channel);
* **round** – a shaft in a bore on one axis, the bore up to ``ROUND_GAP`` of the shaft's radius larger (a pin in its
  eye, a rod in its barrel);
* **line** – a roller on a flat: a round shaft face whose axis lies parallel to a flat face of the other part, one
  radius away (study 0590 missed the scissor lift's two rollers).

Lengths inside the module are millimetres; everything handed out (``Contact``) is in metres and world coordinates,
like the input. ``Part.shape`` is shared by the copies of one part: its faces are read once (``faces_of``).

The joints themselves (what a contact lets move, rigid bodies, proposals) are ``core/auto_joints.py``.
The interface for the tasks after this one: ``tasks/0751/AUTO-JOINTS-API.md``.
"""

from __future__ import annotations

import json
import math
import os
from dataclasses import dataclass, field

import numpy as np

# tolerances, millimetres (study 0590's, kept where the scores held)
TOUCH = 0.05          # touching
GAP = 2.0             # a clearance still counts for what can move (guide blocks, pins in eyes)
NEAR = 3.0            # boxes this close are looked at (every contact needs GAP)
PAR = 0.9995          # cos of ~1.8°: parallel
PERP = 0.03           # |cos| below this: square
AXIS_OFF = 0.6        # two round faces on one axis
ROUND_GAP = 0.15      # a bore up to 15 % larger than its shaft (at most ROUND_GAP_MAX)
ROUND_GAP_MAX = 10.0
MIN_AREA = 1.0        # mm²: a flat overlap smaller than this is an edge, not a face
MIN_LENGTH = 0.5      # mm: round faces must overlap this much along their axis
FLAT = 0.9998         # every triangle of a flat face within ~1.1° of its normal
SLACK = 0.005         # a measure drawn exactly at a limit (a 2.0 mm gap) is judged the same way wherever the model
                      # stands: places are 32-bit numbers, 0.001 mm off a few metres from the origin (task 0835i)


# ------------------------------------------------------------------------------------------------ the input

@dataclass(eq=False)
class Shape:
    """One unique mesh in its part's own coordinates, metres – what an import stores on a Blender mesh.

    ``points`` (n, 3); ``tris`` (t, 3) vertex indices, wound outwards (Blender's polygons of an imported part, one
    triangle each, in the import's order); ``face_starts`` the first triangle of every CAD face plus the count at the end
    (``fr_face_starts``; None: the whole mesh is one face); ``axes`` (k, 7) = point (3), direction (3), radius
    (``fr_axes`` as rows); ``axis_faces`` (m, 3) = first triangle, triangle count, axis row (``fr_axis_faces`` as rows);
    ``axis_radii`` (m,) each round face's own radius (``fr_axis_radii``; None: the axis's radius is used)."""
    points: np.ndarray
    tris: np.ndarray
    face_starts: np.ndarray | None = None
    axes: np.ndarray | None = None
    axis_faces: np.ndarray | None = None
    axis_radii: np.ndarray | None = None
    _faces: "Faces | None" = field(default=None, repr=False)


@dataclass(eq=False)
class Part:
    """A placed part. ``key``: a stable, unique id (the object's ``fr_uid`` or name) – proposals name parts by their
    index in the list given, and the order of the list never changes an answer (parts are sorted by ``key`` inside).
    ``name``: the part's name (the fastener rules read it). ``matrix`` (4, 4): world, metres (``matrix_world``)."""
    key: str
    name: str
    shape: Shape
    matrix: np.ndarray


# ------------------------------------------------------------------------------------------------ the output

@dataclass
class Contact:
    """A contact between parts ``a`` and ``b`` (indices into the part list), world coordinates, metres.

    ``kind``: "flat" | "round" | "line". ``touching``: within ``TOUCH`` (else a clearance up to ``GAP``).
    ``direction``: flat – ``a``'s outward normal (towards ``b``); round / line – the axis (of the shaft / roller).
    ``point``: flat – the middle of the overlap; round – the middle of the overlap on the axis; line – the middle of
    the line where the roller meets the flat. ``area``: m² (round: the overlap's length x the shaft's circumference;
    line: the line's length x 1 mm). ``radius``: round – the shaft's own radius; line – the roller's. ``hole_radius``:
    round – the bore's own radius. ``shaft``: round / line – the part that holds the shaft / roller (``a`` or ``b``).
    ``length``: round / line – the overlap along the axis. ``gap``: the clearance (bore minus shaft, or between the
    faces), m. ``normal``: line – the flat's outward normal (towards the roller), else None."""
    a: int
    b: int
    kind: str
    touching: bool
    direction: np.ndarray
    point: np.ndarray
    area: float
    gap: float = 0.0
    radius: float = 0.0
    hole_radius: float = 0.0
    shaft: int = -1
    length: float = 0.0
    normal: np.ndarray | None = None


# ------------------------------------------------------------------------------------------------ faces of a shape

@dataclass
class Faces:
    """A shape's faces in its own coordinates, millimetres (made once per shape, ``faces_of``)."""
    pos: np.ndarray            # (n, 3) mm
    tri: np.ndarray            # (t, 3)
    pn: np.ndarray             # (k, 3) flat faces: unit normals, out of the material
    parea: np.ndarray          # (k,) mm²
    plo: np.ndarray            # (k,) first triangle
    phi: np.ndarray            # (k,) one past the last
    ro: np.ndarray             # (m, 3) round faces: a point on the axis
    rd: np.ndarray             # (m, 3) unit direction
    rr: np.ndarray             # (m,) own radius, mm
    rs: np.ndarray             # (m,) +1 shaft (material inside), -1 bore (material outside)
    rt0: np.ndarray            # (m,) extent along rd from ro
    rt1: np.ndarray
    rarea: np.ndarray          # (m,) mm²
    lo: np.ndarray             # (3,) box
    hi: np.ndarray
    volume: float              # mm³
    pblo: np.ndarray | None = None      # (k, 3) each flat face's box
    pbhi: np.ndarray | None = None
    pfirst: np.ndarray | None = None    # (k, 3) a point of each flat face
    cache: dict = field(default_factory=dict)   # per flat face: samples, its triangles in 2D


def from_blender_like(points, tris, face_starts=None, axes=None, axis_faces=None, axis_radii=None) -> Shape:
    """A ``Shape`` from flat lists as a Blender mesh keeps them (``fr_axes`` 7 numbers a row, ``fr_axis_faces`` 3)."""
    ax = None if axes is None else np.asarray(axes, np.float64).ravel()
    af = None if axis_faces is None else np.asarray(axis_faces, np.int64).ravel()
    return Shape(np.asarray(points, np.float64).reshape(-1, 3), np.asarray(tris, np.int64).reshape(-1, 3),
                 None if face_starts is None else np.asarray(face_starts, np.int64).ravel(),
                 None if ax is None else ax[:len(ax) // 7 * 7].reshape(-1, 7),
                 None if af is None else af[:len(af) // 3 * 3].reshape(-1, 3),
                 None if axis_radii is None else np.asarray(axis_radii, np.float64).ravel())


def faces_of(shape: Shape) -> Faces:
    """The shape's flat and round faces (cached on the shape)."""
    if shape._faces is None:
        shape._faces = _read_faces(shape)
    return shape._faces


def _empty_faces(pos, tri) -> Faces:
    z3, z1, zi = np.zeros((0, 3)), np.zeros(0), np.zeros(0, np.int64)
    lo = pos.min(0) if len(pos) else np.zeros(3)
    hi = pos.max(0) if len(pos) else np.zeros(3)
    return Faces(pos, tri, z3, z1, zi, zi, z3, z3, z1, z1, z1, z1, z1, lo, hi, 0.0)


def _read_faces(shape: Shape) -> Faces:
    pos = np.asarray(shape.points, np.float64).reshape(-1, 3) * 1000.0
    tri = np.asarray(shape.tris, np.int64).reshape(-1, 3)
    if not len(pos) or not len(tri) or tri.max() >= len(pos) or tri.min() < 0:
        return _empty_faces(pos, tri if len(tri) and len(pos) and tri.max() < len(pos) else np.zeros((0, 3), np.int64))
    v0, v1, v2 = pos[tri[:, 0]], pos[tri[:, 1]], pos[tri[:, 2]]
    cr = np.cross(v1 - v0, v2 - v0)
    ln = np.linalg.norm(cr, axis=1)
    ar = 0.5 * ln
    tn = cr / np.maximum(ln, 1e-12)[:, None]
    cen = (v0 + v1 + v2) / 3.0
    nt = len(tri)
    starts = shape.face_starts
    if starts is None or len(starts) < 2:
        starts = np.array([0, nt], np.int64)
    starts = np.clip(np.asarray(starts, np.int64), 0, nt)
    # round faces: one per fr_axis_faces triple
    round_tri = np.zeros(nt, bool)
    R = {"o": [], "d": [], "r": [], "s": [], "t0": [], "t1": [], "a": []}
    axes = shape.axes if shape.axes is not None else np.zeros((0, 7))
    af = shape.axis_faces if shape.axis_faces is not None else np.zeros((0, 3), np.int64)
    radii = shape.axis_radii
    if radii is not None and len(radii) != len(af):
        radii = None
    for k in range(len(af)):
        lo, cnt, row = int(af[k, 0]), int(af[k, 1]), int(af[k, 2])
        hi = lo + cnt
        if cnt <= 0 or lo < 0 or hi > nt or not 0 <= row < len(axes):
            continue
        round_tri[lo:hi] = True
        o = np.asarray(axes[row, 0:3], np.float64) * 1000.0
        d = np.asarray(axes[row, 3:6], np.float64)
        dl = np.linalg.norm(d)
        A = float(ar[lo:hi].sum())
        if dl < 1e-9 or A <= 1e-9 or not np.all(np.isfinite(o)):
            continue
        d = d / dl
        vi = np.unique(tri[lo:hi].reshape(-1))
        p = pos[vi] - o
        t = p @ d
        radial = p - t[:, None] * d
        rl = np.linalg.norm(radial, axis=1)
        if not np.any(rl > 1e-6):
            continue
        if radii is not None and np.isfinite(radii[k]) and radii[k] > 0:
            r = float(radii[k]) * 1000.0
        else:
            r = float(np.median(rl[rl > 1e-6]))
        # out of the material: a shaft's triangles face away from the axis, a bore's towards it
        cp = cen[lo:hi] - o
        cr_ = cp - (cp @ d)[:, None] * d
        crl = np.linalg.norm(cr_, axis=1)
        ok = crl > 1e-9
        s = float(np.sum(ar[lo:hi][ok] * np.einsum("ij,ij->i", tn[lo:hi][ok], cr_[ok] / crl[ok, None])))
        R["o"].append(o)
        R["d"].append(d)
        R["r"].append(r)
        R["s"].append(1.0 if s >= 0 else -1.0)
        R["t0"].append(float(t.min()))
        R["t1"].append(float(t.max()))
        R["a"].append(A)
    # flat faces: the CAD faces that are not round and whose triangles all face one way (all faces at once)
    flo, fhi = starts[:-1], starts[1:]
    has = fhi > flo
    flo, fhi = flo[has], fhi[has]
    if len(flo):
        fid = np.repeat(np.arange(len(flo)), fhi - flo)
        tri_of = np.concatenate([np.arange(x, y) for x, y in zip(flo, fhi)]) if len(flo) < 64 else \
            (np.arange(int((fhi - flo).sum())) - np.repeat(np.cumsum(fhi - flo) - (fhi - flo), fhi - flo)
             + np.repeat(flo, fhi - flo))
        A = np.bincount(fid, ar[tri_of], len(flo))
        nsum = np.stack([np.bincount(fid, (tn[tri_of, k] * ar[tri_of]), len(flo)) for k in range(3)], 1)
        nl = np.linalg.norm(nsum, axis=1)
        nrm = nsum / np.maximum(nl, 1e-12)[:, None]
        dots = np.einsum("ij,ij->i", tn[tri_of], nrm[fid])
        sliver = ar[tri_of] <= A[fid] * 1e-6               # slivers carry no direction
        dots[sliver] = 1.0
        worst = np.full(len(flo), 1.0)
        np.minimum.at(worst, fid, dots)
        allround = np.bincount(fid, round_tri[tri_of].astype(np.float64), len(flo)) >= (fhi - flo)
        ok = (A > 1e-9) & (nl > 1e-9) & (worst >= FLAT) & ~allround
    else:
        ok = np.zeros(0, bool)
        nrm, A = np.zeros((0, 3)), np.zeros(0)
    P = {"n": list(nrm[ok]), "a": list(A[ok]), "lo": list(flo[ok]), "hi": list(fhi[ok])}
    vol = abs(float(np.einsum("ij,ij->i", v0, np.cross(v1, v2)).sum()) / 6.0)
    plo_ = np.array(P["lo"], np.int64)
    phi_ = np.array(P["hi"], np.int64)
    tlo = np.minimum(np.minimum(v0, v1), v2)
    thi = np.maximum(np.maximum(v0, v1), v2)
    pblo = np.array([tlo[a:b].min(0) for a, b in zip(plo_, phi_)]).reshape(-1, 3)
    pbhi = np.array([thi[a:b].max(0) for a, b in zip(plo_, phi_)]).reshape(-1, 3)
    pfirst = v0[plo_] if len(plo_) else np.zeros((0, 3))
    return Faces(pos, tri, np.array(P["n"], np.float64).reshape(-1, 3), np.array(P["a"], np.float64),
                 np.array(P["lo"], np.int64), np.array(P["hi"], np.int64),
                 np.array(R["o"], np.float64).reshape(-1, 3), np.array(R["d"], np.float64).reshape(-1, 3),
                 np.array(R["r"], np.float64), np.array(R["s"], np.float64), np.array(R["t0"], np.float64),
                 np.array(R["t1"], np.float64), np.array(R["a"], np.float64), pos.min(0), pos.max(0), vol,
                 pblo, pbhi, pfirst)


# ------------------------------------------------------------------------------------------------ contacts

class World:
    """Per placed part: its faces in world coordinates (mm), made when first asked. Only face normals, offsets, boxes
    and axes are placed; the triangles stay in the part's own coordinates (``_samples`` / ``_on_face``)."""

    def __init__(self, parts: list[Part]):
        self.parts = parts
        self.cache: dict = {}

    def get(self, i: int) -> dict:
        hit = self.cache.get(i)
        if hit is not None:
            return hit
        p = self.parts[i]
        F = faces_of(p.shape)
        M = np.asarray(p.matrix, np.float64)
        R, T = M[:3, :3].copy(), M[:3, 3] * 1000.0
        s = scale_of(M)
        ok = s > 1e-10
        s = s if ok else 1.0
        Rn = R / s
        Rinv = np.linalg.inv(R) if ok else np.eye(3)
        Ninv = Rinv.T * s                                   # normals stay outward, also when mirrored
        pn = F.pn @ Ninv.T
        pn /= np.linalg.norm(pn, axis=1, keepdims=True).clip(1e-12)
        pd = np.einsum("ij,ij->i", pn, F.pfirst @ R.T + T) if len(pn) else np.zeros(0)
        ro = F.ro @ R.T + T
        rd = F.rd @ Rn.T
        rd /= np.linalg.norm(rd, axis=1, keepdims=True).clip(1e-12)
        if len(pn):                                         # each flat face's box, placed
            c = F.pblo[:, None, :] + _CORNERS[None] * (F.pbhi - F.pblo)[:, None, :]
            w = c @ R.T + T
            pblo, pbhi = w.min(1), w.max(1)
            far = 1.7321 * float(np.abs(w).max())           # no flat face lies further from the origin than this
        else:
            pblo = pbhi = np.zeros((0, 3))
            far = 0.0
        hit = dict(F=F, R=R, T=T, Rinv=Rinv, s=s, pn=pn, pd=pd, parea=F.parea * s * s, pblo=pblo, pbhi=pbhi, far=far,
                   ro=ro, rd=rd, rr=F.rr * s, rs=F.rs, rt0=F.rt0 * s, rt1=F.rt1 * s, rarea=F.rarea * s * s)
        self.cache[i] = hit
        return hit


def scale_of(M) -> float:
    """A placement's scale; rounding is no scale, so copies of one part keep exactly one size (what is as big as
    something else is then ordered by its key, wherever the model stands)."""
    s = abs(float(np.linalg.det(np.asarray(M, np.float64)[:3, :3]))) ** (1.0 / 3.0)
    return 1.0 if abs(s - 1.0) < 1e-5 else s


_CORNERS = np.array([[x, y, z] for x in (0, 1) for y in (0, 1) for z in (0, 1)], np.float64)


def boxes(parts: list[Part]) -> tuple[np.ndarray, np.ndarray]:
    """(n, 3) world boxes, mm (from each shape's own box: no pass over the points of every part)."""
    lo = np.zeros((len(parts), 3))
    hi = np.zeros((len(parts), 3))
    for i, p in enumerate(parts):
        F = faces_of(p.shape)
        c = F.lo + _CORNERS * (F.hi - F.lo)
        M = np.asarray(p.matrix, np.float64)
        w = c @ M[:3, :3].T + M[:3, 3] * 1000.0
        lo[i], hi[i] = w.min(0), w.max(0)
    return lo, hi


def near_pairs(lo: np.ndarray, hi: np.ndarray, gap: float = NEAR, among=None) -> list[tuple[int, int]]:
    """Pairs (i < j) whose boxes come within ``gap`` mm: a sweep along the longest spread. ``among``: indices – only
    pairs with at least one of them."""
    n = len(lo)
    if n < 2:
        return []
    ax = int(np.argmax(hi.max(0) - lo.min(0)))
    order = np.lexsort((np.arange(n), lo[:, ax]))
    slo, shi = lo[order], hi[order]
    starts = slo[:, ax]
    wanted = None if among is None else np.zeros(n, bool)
    if wanted is not None:
        wanted[list(among)] = True
    out = []
    for k in range(n):
        j_end = int(np.searchsorted(starts, shi[k, ax] + gap, side="right"))
        if j_end <= k + 1:
            continue
        cand = np.arange(k + 1, j_end)
        ok = np.all((slo[cand] <= shi[k] + gap) & (shi[cand] >= slo[k] - gap), axis=1)
        a = order[k]
        for j in cand[ok]:
            b = order[j]
            if wanted is not None and not (wanted[a] or wanted[b]):
                continue
            out.append((a, b) if a < b else (b, a))
    out.sort()
    return out


def _frame(n):
    n = np.asarray(n, np.float64)
    a = np.array([1.0, 0.0, 0.0]) if abs(n[0]) < 0.9 else np.array([0.0, 1.0, 0.0])
    u = a - (a @ n) * n
    u /= np.sqrt(u @ u)
    v = np.array([n[1] * u[2] - n[2] * u[1], n[2] * u[0] - n[0] * u[2], n[0] * u[1] - n[1] * u[0]])
    return u, v


def _local_samples(F: Faces, f: int, total: int = 96):
    """Points spread over flat face ``f`` (the part's own coordinates, mm) with their areas: each triangle cut into
    k x k pieces, k by its share of the face (a face drawn in two triangles or in two hundred is sampled alike)."""
    key = ("s", f)
    hit = F.cache.get(key)
    if hit is not None:
        return hit
    t = F.tri[F.plo[f]:F.phi[f]]
    a, b, c = F.pos[t[:, 0]], F.pos[t[:, 1]], F.pos[t[:, 2]]
    ar = 0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)
    A = max(float(ar.sum()), 1e-12)
    ks = np.clip(np.ceil(np.sqrt(total * ar / A)), 1, 8).astype(int)
    pts, w = [], []
    for k in np.unique(ks):
        sel = ks == k
        uv = _UV[int(k)]
        aa, bb, cc = a[sel], b[sel], c[sel]
        p = aa[:, None] + uv[None, :, 0:1] * (bb - aa)[:, None] + uv[None, :, 1:2] * (cc - aa)[:, None]
        pts.append(p.reshape(-1, 3))
        w.append(np.repeat(ar[sel] / (k * k), len(uv)))
    hit = (np.concatenate(pts), np.concatenate(w))
    F.cache[key] = hit
    return hit


def _uv(k):
    uv = [((i + 1 / 3) / k, (j + 1 / 3) / k) for i in range(k) for j in range(k - i)]
    uv += [((i + 2 / 3) / k, (j + 2 / 3) / k) for i in range(k) for j in range(k - 1 - i)]
    return np.array(uv)


_UV = {k: _uv(k) for k in range(1, 9)}


def _samples(W: dict, f: int):
    """``_local_samples`` placed in the world (mm)."""
    pts, w = _local_samples(W["F"], f)
    return pts @ W["R"].T + W["T"], w


def _edges(tri2: np.ndarray):
    """The 2D triangles (T, 3, 2) as edge lines: ``A`` (2, 3T), ``c`` (3T,) with ``p @ A + c`` = each edge's distance
    (mm) of a point, positive on the triangle's side. Triangles of no area are left out."""
    a, b, c = tri2[:, 0], tri2[:, 1], tri2[:, 2]
    den = (b - a)[:, 0] * (c - a)[:, 1] - (b - a)[:, 1] * (c - a)[:, 0]
    good = np.abs(den) > 1e-9
    t = tri2[good]
    sg = np.sign(den[good])
    p, q = t, np.roll(t, -1, axis=1)                    # edges a-b, b-c, c-a
    e = q - p
    ln = np.linalg.norm(e, axis=2).clip(1e-12)
    k = sg[:, None] / ln
    ax, ay = -e[..., 1] * k, e[..., 0] * k
    c0 = -(ax * p[..., 0] + ay * p[..., 1])
    return np.stack([ax.T.ravel(), ay.T.ravel()]), c0.T.ravel()          # edge-major: all first edges, then …


def _inside(p2: np.ndarray, edges, chunk: int = 600_000) -> np.ndarray:
    """Which 2D points (P, 2) lie in any of the triangles given as ``_edges`` (a point within
    SLACK of an edge counts)."""
    A, c0 = edges
    out = np.zeros(len(p2), bool)
    T = len(c0) // 3
    if not T or not len(p2):
        return out
    step = max(1, chunk // len(c0))
    for s in range(0, len(p2), step):
        d = p2[s:s + step] @ A
        d += c0
        m = np.minimum(np.minimum(d[:, :T], d[:, T:2 * T]), d[:, 2 * T:])
        out[s:s + step] = (m >= -SLACK).any(axis=1)
    return out


def _flat2d(F: Faces, f: int):
    """Flat face ``f``'s triangles in 2D, in its own plane (the part's coordinates), as edge lines; cached."""
    key = ("2d", f)
    hit = F.cache.get(key)
    if hit is None:
        u, v = _frame(F.pn[f])
        t = F.tri[F.plo[f]:F.phi[f]]
        tri2 = np.stack([np.stack([F.pos[t[:, k]] @ u, F.pos[t[:, k]] @ v], 1) for k in range(3)], 1)
        hit = (u, v, _edges(tri2), tri2.reshape(-1, 2).min(0) - SLACK, tri2.reshape(-1, 2).max(0) + SLACK)
        F.cache[key] = hit
    return hit


def _on_face(W: dict, f: int, pts: np.ndarray) -> np.ndarray:
    """Which world points (mm), dropped onto flat face ``f``'s plane, land on the face."""
    u, v, edges, lo2, hi2 = _flat2d(W["F"], f)
    loc = (pts - W["T"]) @ W["Rinv"].T
    p2 = np.stack([loc @ u, loc @ v], 1)
    cand = np.all((p2 >= lo2) & (p2 <= hi2), axis=1)
    ins = np.zeros(len(p2), bool)
    if cand.any():
        ins[cand] = _inside(p2[cand], edges)
    return ins


def _gap(WA: dict, WB: dict, fa, fb, at):
    """How far (mm) flat faces ``fb`` lie out along the normals of ``fa``, at the points ``at``."""
    return np.einsum("...i,...i", WA["pn"][fa] + WB["pn"][fb], at) - WA["pd"][fa] - WB["pd"][fb]


def _flat(ia: int, ib: int, WA: dict, WB: dict, out: list):
    if not len(WA["pn"]) or not len(WB["pn"]):
        return
    D = WA["pn"] @ WB["pn"].T
    fa_, fb_ = np.nonzero(D < -PAR)
    if not len(fa_):
        return
    # how far B's face lies out along A's normal. Faces up to 1.8° out of parallel count, and measured at the origin
    # of the places a hair of that became millimetres (task 0835i): the quick look allows for it (|a + b|, two unit
    # normals, times the distance), then the gap is measured where the two boxes overlap, and at last in the contact
    gap = -WB["pd"][fb_] - WA["pd"][fa_]
    lean = np.sqrt(np.maximum(2.0 + 2.0 * D[fa_, fb_], 0.0))
    far = lean * max(WA["far"], WB["far"]) + SLACK
    keep = (gap >= -TOUCH - far) & (gap <= GAP + far)
    fa_, fb_, far = fa_[keep], fb_[keep], far[keep]
    if not len(fa_):
        return
    lo_ = np.maximum(WA["pblo"][fa_], WB["pblo"][fb_])
    hi_ = np.minimum(WA["pbhi"][fa_], WB["pbhi"][fb_])
    size = hi_ - lo_
    # the shared part of the two faces' boxes (B's moved by at most the gap along the normal), seen along the
    # normal, is at least as large as the contact: smaller than MIN_AREA – no contact, no samples
    n = np.abs(WA["pn"][fa_])
    d = np.maximum(size + (GAP + 2 * SLACK) * n + SLACK, 0.0)
    bound = n[:, 0] * d[:, 1] * d[:, 2] + n[:, 1] * d[:, 0] * d[:, 2] + n[:, 2] * d[:, 0] * d[:, 1]
    keep = bound >= MIN_AREA
    if far.max() > 0.1:                                        # (faces drawn parallel: the quick look was exact)
        gap = _gap(WA, WB, fa_, fb_, 0.5 * (lo_ + hi_))
        lean = np.linalg.norm(WA["pn"][fa_] + WB["pn"][fb_], axis=1) * np.linalg.norm(size.clip(0.0), axis=1)
        keep &= (gap >= -TOUCH - lean - SLACK) & (gap <= GAP + lean + SLACK)
    for fa, fb in zip(fa_[keep], fb_[keep]):
        small, big, sw, bw = (fa, fb, WA, WB) if WA["parea"][fa] <= WB["parea"][fb] * (1 + 1e-5) else (fb, fa, WB, WA)
        pts, w = _samples(sw, small)
        ins = _on_face(bw, big, pts)
        area = float(w[ins].sum()) * sw["s"] ** 2
        if area < MIN_AREA:
            continue
        mid = (pts[ins] * w[ins, None]).sum(0) / max(float(w[ins].sum()), 1e-30)
        g = float(_gap(WA, WB, fa, fb, mid))
        if not -TOUCH - SLACK <= g <= GAP + SLACK:
            continue
        mid = mid + WA["pn"][fa] * (0.5 * g if sw is WA else -0.5 * g)
        out.append(Contact(ia, ib, "flat", bool(g <= TOUCH + SLACK), WA["pn"][fa].copy(), mid / 1000.0, area * 1e-6,
                           gap=float(max(g, 0.0)) / 1000.0))


def _round(ia: int, ib: int, WA: dict, WB: dict, out: list):
    if not len(WA["rd"]) or not len(WB["rd"]):
        return
    D = np.abs(WA["rd"] @ WB["rd"].T)
    for a, b in zip(*np.nonzero(D > PAR)):
        sa, sb = WA["rs"][a], WB["rs"][b]
        if sa == sb:
            continue
        d = WA["rd"][a]
        w = WB["ro"][b] - WA["ro"][a]
        if np.linalg.norm(w - (w @ d) * d) > AXIS_OFF:
            continue
        ra, rb = WA["rr"][a], WB["rr"][b]
        shaft, r_s, r_h = (ia, ra, rb) if sa > 0 else (ib, rb, ra)
        g = r_h - r_s
        if g < -TOUCH - SLACK or g > max(GAP, min(ROUND_GAP * r_s, ROUND_GAP_MAX)) + SLACK:
            continue
        sgn = 1.0 if (WB["rd"][b] @ d) > 0 else -1.0
        base = w @ d
        b0, b1 = sorted((base + sgn * WB["rt0"][b], base + sgn * WB["rt1"][b]))
        t0, t1 = max(WA["rt0"][a], b0), min(WA["rt1"][a], b1)
        if t1 - t0 < MIN_LENGTH:
            continue
        p = WA["ro"][a] + d * 0.5 * (t0 + t1)
        out.append(Contact(ia, ib, "round", bool(g <= TOUCH + SLACK), d.copy(), p / 1000.0,
                           float((t1 - t0) * 2 * math.pi * r_s) * 1e-6, gap=float(max(g, 0.0)) / 1000.0,
                           radius=float(r_s) / 1000.0, hole_radius=float(r_h) / 1000.0, shaft=shaft,
                           length=float(t1 - t0) / 1000.0))


def _line(ir: int, iflat: int, WR: dict, WF: dict, out: list, flat_normals: list):
    """A roller (a shaft face of ``ir`` going most of the way round) lying on a flat face of ``iflat``."""
    if not len(WR["rd"]) or not len(WF["pn"]):
        return
    for k in np.nonzero(WR["rs"] > 0)[0]:
        d, o, r = WR["rd"][k], WR["ro"][k], WR["rr"][k]
        L = WR["rt1"][k] - WR["rt0"][k]
        if L < MIN_LENGTH or r <= 0:
            continue
        if WR["rarea"][k] < 0.4 * 2 * math.pi * r * L:          # a fillet or a part of a turn: no roller
            continue
        par = np.abs(WF["pn"] @ d) < PERP
        dist = WF["pn"] @ o - WF["pd"]                         # the axis this far out of each face's plane
        g = dist - r
        for f in np.nonzero(par & (g >= -TOUCH - SLACK) & (g < GAP - SLACK))[0]:
            n = WF["pn"][f]
            if any(abs(float(n @ m)) > PAR for m in flat_normals):
                continue                                       # the part rests on this plane with a flat face too
            t = WR["rt0"][k] + (np.arange(16) + 0.5) / 16 * L
            pts = o + t[:, None] * d - dist[f] * n
            ins = _on_face(WF, int(f), pts)
            if ins.sum() < 2:
                continue
            seg = t[ins]
            mid = o + d * 0.5 * (seg.min() + seg.max()) - (dist[f] - 0.5 * g[f]) * n
            length = float(ins.sum()) / 16 * L
            out.append(Contact(ir, iflat, "line", bool(g[f] <= TOUCH + SLACK), d.copy(), mid / 1000.0, length * 1e-6,
                               gap=float(max(g[f], 0.0)) / 1000.0, radius=float(r) / 1000.0, shaft=ir,
                               length=length / 1000.0, normal=n.copy()))


def pair_contacts(ia: int, ib: int, WA: dict, WB: dict) -> list[Contact]:
    """The contacts between two placed parts (``WA`` / ``WB`` from ``World.get``)."""
    out: list = []
    _flat(ia, ib, WA, WB, out)
    _round(ia, ib, WA, WB, out)
    if not any(c.kind == "round" for c in out):             # a gap drawn exactly at the limit: beside a shaft in its bore
        out = [c for c in out if c.gap * 1000.0 < GAP - SLACK]      # it holds it along its axis, alone it holds nothing
    flats = [c.direction for c in out if c.kind == "flat"]
    _line(ia, ib, WA, WB, out, flats)
    _line(ib, ia, WB, WA, out, flats)
    return out


def contacts(parts: list[Part], chosen=None, world: World | None = None, pairs=None) -> list[Contact]:
    """Every contact between the parts (``chosen``: indices – only pairs with at least one of them). Sorted by the
    pair (a < b)."""
    W = world or World(parts)
    if pairs is None:
        lo, hi = boxes(parts)
        pairs = near_pairs(lo, hi, NEAR, chosen)
    out: list = []
    for a, b in pairs:
        out.extend(pair_contacts(a, b, W.get(a), W.get(b)))
    return out


# ------------------------------------------------------------------------------------------------ an import's cache

def from_cache(folder: str) -> list[Part]:
    """The placed parts of an import's cache (``tree.json`` + ``meshes.npz``) as a flat list (tests, tools).
    ``Part.key`` = the node's ``uid`` (its path of names, as ``fr_uid``)."""
    with open(os.path.join(folder, "tree.json"), encoding="utf-8") as fh:
        info = json.load(fh)
    arr = np.load(os.path.join(folder, "meshes.npz"))
    shapes: list = []
    for mid, meta in enumerate(info["meshes"]):
        if f"p{mid}" not in arr:
            shapes.append(None)
            continue
        shapes.append(from_blender_like(arr[f"p{mid}"], arr[f"t{mid}"], arr[f"f{mid}"] if f"f{mid}" in arr else None,
                                        [v for a in meta.get("axes") or [] for v in a], meta.get("axis_faces") or [],
                                        meta.get("axis_radii") or None))
    world: list = [None] * len(info["nodes"])
    out = []
    for i, n in enumerate(info["nodes"]):
        L = np.array(n["matrix"], np.float64) if n.get("matrix") is not None else np.eye(4)
        world[i] = L if n["parent"] < 0 else world[n["parent"]] @ L
        if n["kind"] == "part" and n.get("mesh", -1) >= 0 and shapes[n["mesh"]] is not None:
            out.append(Part(n["uid"], n["name"], shapes[n["mesh"]], world[i]))
    return out
