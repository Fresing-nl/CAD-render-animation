"""Simple bolts, nuts and washers (task 0342): a plain light shape in place of a fastener's CAD shape. Pure NumPy.

The import settings' "Bolts, nuts, washers: Simple" meshes each fastener at the coarsest settings first (its shape
read by OpenCascade, so the axis and the size are the part's own), then ``make`` replaces that mesh by

* a hex bolt / flange bolt / hex screw: a hex head + a round shank (8 sides);
* a socket cap, cheese, pan, button or low-head screw: a round head (12 sides) + a shank;
* a countersunk screw: a cone head + a shank;
* a stud, threaded rod, set screw, pin: a round rod;
* a nut: a hex prism; a washer: a flat ring (12 sides).

Where the shape cannot be read (no round face along the part, a size the mesh does not fit, an eye bolt …) ``make``
returns None and the coarse mesh stays: "else the part at Draft detail" (the brief).

Sizes: ``d_mm`` from the name (M12 → 12; 0 when the name has none: the mesh's own shank is used), the head's width
and height and the length always from the mesh (the name's length is under the head, the mesh is the truth).
Coordinates as the reader's: positions in metres in the part's own frame, axes [ox, oy, oz, dx, dy, dz, r] in metres.

    >>> import numpy as np
    >>> pos, nrm, tri = rod(np.zeros(3), np.array([0.0, 0.0, 1.0]), 0.005, 0.0, 0.04, sides=8)
    >>> len(tri)
    28
"""

from __future__ import annotations

import math

import numpy as np

HEX = ("hex_bolt", "flange_bolt", "bolt")
ROUND_HEAD = ("socket_cap", "socket_low_head", "cheese_head", "pan_head", "button_socket", "self_tapping")
CONE_HEAD = ("countersunk_socket", "countersunk_head")
RODS = ("stud", "threaded_rod", "set_screw", "dowel_pin", "spring_pin")
NUTS = ("hex_nut", "thin_nut", "lock_nut", "flange_nut", "weld_nut", "nut")
WASHERS = ("washer", "spring_washer", "lock_washer")

SHANK_SIDES = 8
ROUND_SIDES = 12
MAX_GROWTH = 1.25       # the simple shape's box may be at most this much larger than the part's own on any side


def kind_group(kind: str) -> str:
    """'hex', 'round', 'cone', 'rod', 'nut', 'washer' or '' (no simple shape for this kind)."""
    k = (kind or "").lower()
    for group, kinds in (("hex", HEX), ("round", ROUND_HEAD), ("cone", CONE_HEAD), ("rod", RODS), ("nut", NUTS),
                         ("washer", WASHERS)):
        if k in kinds:
            return group
    return ""                       # eye bolts, T-bolts, cap / castle / square nuts, split pins …: the coarse mesh


def size_of(size) -> float:
    """The nominal diameter in mm of a size string ("M12" → 12.0, "M2.5" → 2.5); 0 when it has none."""
    if not size:
        return 0.0
    s = str(size).upper().lstrip("M").replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return 0.0


# ---------------------------------------------------------------------------------------------------------------------
# shapes (all along the axis ``d`` through ``o``; t0 … t1 along it; metres)
# ---------------------------------------------------------------------------------------------------------------------

def _frame(d, ref=None):
    """Two unit vectors square to ``d`` (``ref``: a direction the first one should take, e.g. a hex corner)."""
    d = d / np.linalg.norm(d)
    if ref is not None:
        u = ref - d * float(ref @ d)
        if np.linalg.norm(u) > 1e-12:
            u = u / np.linalg.norm(u)
            return u, np.cross(d, u)
    a = np.array([1.0, 0.0, 0.0]) if abs(d[0]) < 0.9 else np.array([0.0, 1.0, 0.0])
    u = np.cross(d, a)
    u /= np.linalg.norm(u)
    return u, np.cross(d, u)


def prism(o, d, r_out, t0, t1, sides, ref=None, smooth=True, r_end=None):
    """A closed prism (``smooth``: a round one, side normals radial) or a cone frustum (``r_end`` at t1). Returns
    (positions, normals, triangles) – side vertices split from the caps' so each cap is flat."""
    d = d / np.linalg.norm(d)
    u, v = _frame(d, ref)
    r_end = r_out if r_end is None else r_end
    ang = np.arange(sides) * (2 * math.pi / sides)
    ring = np.cos(ang)[:, None] * u + np.sin(ang)[:, None] * v           # (sides, 3)
    a, b = o + d * t0, o + d * t1
    pos, nrm, tri = [], [], []
    # sides
    if smooth:
        slope = (r_out - r_end) / max(abs(t1 - t0), 1e-12) * np.sign(t1 - t0)
        n_side = ring + d * slope
        n_side /= np.linalg.norm(n_side, axis=1, keepdims=True)
        pos += [a + ring * r_out, b + ring * r_end]
        nrm += [n_side, n_side]
        i = np.arange(sides)
        j = (i + 1) % sides
        tri.append(np.stack([i, j, sides + j], 1))
        tri.append(np.stack([i, sides + j, sides + i], 1))
        base = 2 * sides
    else:                                                    # flat sides (a hex): 4 vertices per side
        base = 0
        for k in range(sides):
            p0, p1 = ring[k], ring[(k + 1) % sides]
            n = (p0 + p1) / 2
            n /= np.linalg.norm(n)
            pos.append(np.array([a + p0 * r_out, a + p1 * r_out, b + p1 * r_end, b + p0 * r_end]))
            nrm.append(np.repeat(n[None], 4, 0))
            tri.append(np.array([[base, base + 1, base + 2], [base, base + 2, base + 3]]))
            base += 4
    # caps (a fan from the first corner)
    flip = 1.0 if t1 >= t0 else -1.0
    for centre, r, n, outward in ((a, r_out, -d * flip, False), (b, r_end, d * flip, True)):
        if r <= 0:
            continue
        pts = centre + ring * r
        pos.append(pts)
        nrm.append(np.repeat(n[None], sides, 0))
        k = np.arange(1, sides - 1)
        fan = np.stack([np.zeros_like(k), k, k + 1], 1) + base
        tri.append(fan if outward else fan[:, (0, 2, 1)])
        base += sides
    P = np.concatenate([np.asarray(p, float).reshape(-1, 3) for p in pos])
    N = np.concatenate([np.asarray(n, float).reshape(-1, 3) for n in nrm])
    T = np.concatenate(tri).astype(np.int64)
    return P, N, _outward(P, N, T)


def _outward(P, N, T):
    """Every triangle wound so its face points the way its vertices' normals do."""
    v0, v1, v2 = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]
    fn = np.cross(v1 - v0, v2 - v0)
    want = N[T[:, 0]] + N[T[:, 1]] + N[T[:, 2]]
    flip = (fn * want).sum(1) < 0
    T = T.copy()
    T[flip] = T[flip][:, (0, 2, 1)]
    return T


def ring_solid(o, d, r_out, r_in, t0, t1, sides):
    """A flat ring (a washer): outer and inner walls round, both faces flat."""
    d = d / np.linalg.norm(d)
    u, v = _frame(d)
    ang = np.arange(sides) * (2 * math.pi / sides)
    ring = np.cos(ang)[:, None] * u + np.sin(ang)[:, None] * v
    a, b = o + d * t0, o + d * t1
    i = np.arange(sides)
    j = (i + 1) % sides
    pos = [a + ring * r_out, b + ring * r_out, a + ring * r_in, b + ring * r_in,        # walls
           a + ring * r_out, a + ring * r_in, b + ring * r_out, b + ring * r_in]        # faces
    s = sides
    nrm = [ring, ring, -ring, -ring] + [np.repeat(-d[None], s, 0)] * 2 + [np.repeat(d[None], s, 0)] * 2
    tri = [np.stack([i, j, s + j], 1), np.stack([i, s + j, s + i], 1),                   # outer wall
           np.stack([2 * s + i, 3 * s + j, 2 * s + j], 1), np.stack([2 * s + i, 3 * s + i, 3 * s + j], 1),
           np.stack([4 * s + i, 5 * s + j, 4 * s + j], 1), np.stack([4 * s + i, 5 * s + i, 5 * s + j], 1),
           np.stack([6 * s + i, 6 * s + j, 7 * s + j], 1), np.stack([6 * s + i, 7 * s + j, 7 * s + i], 1)]
    P = np.concatenate(pos)
    N = np.concatenate(nrm)
    T = np.concatenate(tri).astype(np.int64)
    return P, N, _outward(P, N, T)


def rod(o, d, r, t0, t1, sides=SHANK_SIDES):
    return prism(o, d, r, t0, t1, sides, smooth=True)


def _join(*parts):
    P, N, T, off = [], [], [], 0
    for p, n, t in parts:
        P.append(p)
        N.append(n)
        T.append(t + off)
        off += len(p)
    return np.concatenate(P), np.concatenate(N), np.concatenate(T)


# ---------------------------------------------------------------------------------------------------------------------
# reading the coarse mesh
# ---------------------------------------------------------------------------------------------------------------------

def _main_axis(pos, axes, axis_faces):
    """The axis whose round faces hold the most triangles (a bolt's shank, a nut's or washer's hole); None if none."""
    if not axes:
        return None
    weight = np.zeros(len(axes))
    af = list(axis_faces or [])
    for k in range(0, len(af) - 2, 3):
        idx = int(af[k + 2])
        if 0 <= idx < len(axes):
            weight[idx] += int(af[k + 1])
    best = int(np.argmax(weight)) if weight.max() > 0 else 0
    ax = axes[best]
    o, d = np.array(ax[:3], float), np.array(ax[3:6], float)
    if np.linalg.norm(d) < 1e-9:
        return None
    return o, d / np.linalg.norm(d)


def make(pos, axes, axis_faces, kind: str, d_mm: float = 0.0):
    """(positions, normals, triangles) of the simple shape (float32 / float32 / int32, metres), or None when this
    fastener's shape cannot be read – the caller keeps its coarse mesh."""
    group = kind_group(kind)
    pos = np.asarray(pos, float).reshape(-1, 3)
    if not group or len(pos) < 8:
        return None
    hit = _main_axis(pos, axes, axis_faces)
    if hit is None:
        return None
    o, d = hit
    rel = pos - o
    t = rel @ d
    radial_vec = rel - np.outer(t, d)
    radial = np.linalg.norm(radial_vec, axis=1)
    t0, t1 = float(t.min()), float(t.max())
    length = t1 - t0
    r_max = float(radial.max())
    if length <= 1e-6 or r_max <= 1e-6:
        return None
    r_name = d_mm * 0.0005                                   # mm diameter → m radius
    if group == "washer":
        inner = radial[radial < 0.95 * r_max]
        r_in = float(inner.min()) if len(inner) else 0.0
        if r_name and abs(r_in - r_name) > 0.5 * r_name:
            r_in = min(r_name, 0.9 * r_max)
        out = ring_solid(o, d, r_max, max(r_in, 0.0), t0, t1, ROUND_SIDES) if r_in > 0.05 * r_max \
            else prism(o, d, r_max, t0, t1, ROUND_SIDES)
    elif group == "nut":
        corner = radial_vec[int(np.argmax(radial))]
        out = prism(o, d, r_max, t0, t1, 6, ref=corner, smooth=False)
    else:
        near0 = radial[t < t0 + 0.2 * length].max(initial=0.0)
        near1 = radial[t > t1 - 0.2 * length].max(initial=0.0)
        if group == "rod":
            r_shank = r_name if r_name and 0.7 * r_max <= r_name <= 1.3 * r_max else r_max
            out = rod(o, d, r_shank, t0, t1)
        else:
            head_at, tail = (t0, t1) if near0 >= near1 else (t1, t0)
            sign = 1.0 if tail > head_at else -1.0
            r_tail = min(near0, near1)                        # the tip: the shank's own radius (or a chamfer's)
            r_shank = r_name if r_name and 0.7 * r_tail <= r_name <= 1.3 * r_tail else r_tail
            wide = radial > 1.2 * r_shank
            if not wide.any():
                return None                                   # no head to be seen: keep the coarse mesh
            k = float(np.abs(t[wide] - head_at).max())
            r_head = float(radial[wide].max())
            if k <= 0 or k >= length:
                return None
            h_end = head_at + sign * k
            if group == "hex":
                corner = radial_vec[wide][int(np.argmax(radial[wide]))]
                head = prism(o, d, r_head, head_at, h_end, 6, ref=corner, smooth=False)
            elif group == "cone":
                head = prism(o, d, r_head, head_at, h_end, ROUND_SIDES, smooth=True, r_end=r_shank)
            else:
                head = prism(o, d, r_head, head_at, h_end, ROUND_SIDES, smooth=True)
            out = _join(head, rod(o, d, r_shank, h_end, tail))
    P, N, T = out
    lo, hi = pos.min(0), pos.max(0)
    size = np.maximum(hi - lo, 1e-6)
    if (P.min(0) < lo - (MAX_GROWTH - 1) * size).any() or (P.max(0) > hi + (MAX_GROWTH - 1) * size).any():
        return None                                           # it would not sit where the part is
    return P.astype(np.float32), N.astype(np.float32), T.astype(np.int32)
