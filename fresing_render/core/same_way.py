"""Which way a copy moves (task 0835c; no Blender): "Use this set-up on…" puts a joint that follows something OUTSIDE the
sub-assembly (a cable's speed, a chuck's scroll, a carousel) onto a twin standing elsewhere, turned or upside down.

The twin's joint is the source's carried along by the twin's placement ``T`` (axis and all). Everything between the
leader and the joint is carried too – so what counts is the leader's own movement, carried by ``T``, against the
leader's movement as it really is there:

* the same: the twin moves with the source's ratio;
* the other way round: the ratio changes sign;
* neither: it cannot be known from the placement alone. A round roller gives a second reading: on which side of it the
  leader runs (``_side``), on which face of a disc it stands (``_on_disc``). What is still open is **asked, not
  guessed** (``sign`` None): a roller lifted straight up past a disc's face (on top of it, or under one above?), a
  wheel nearer the axis (inside a ring?), a slide across its leader.

Metres, radians, world coordinates; vectors are anything NumPy reads."""

from __future__ import annotations

import math

import numpy as np

ALONG = 0.5            # a roller rolls on a line from this sine of the angle between its axis and the line on (30°)
SURE = 0.9             # a carried direction is "the same way" / "the other way" from this cosine on (~25°)
PARALLEL = 0.98        # an axis is along the radius / parallel to the leader's axis from this cosine on (~11°)
LINE_TOL = 0.002       # m: the leader's axis carried by the placement is the same line
LINE_TURN = 0.0015     # … and 1 - cosine of its turn (~3°)
SAME_AT = 0.001        # m: a twin this near the source's distance from the leader's axis stands at the same distance
TOUCH = (0.9, 1.6)     # x the roller's radius: how far from its axis a line it rolls on lies (a rope has a thickness)


def _v(x) -> np.ndarray:
    return np.asarray([float(x[0]), float(x[1]), float(x[2])], dtype=float)


def unit(x) -> np.ndarray:
    v = _v(x)
    n = float(np.linalg.norm(v))
    return v / n if n > 1e-12 else v


def _sgn(x: float) -> int:
    return 1 if x > 0.0 else -1


def _side(c, a, p, d):
    """(how far the line through ``p`` along ``d`` passes the roller's axis – through ``c`` along ``a`` –, how the roller
    turns when the line moves along ``d`` over it: -1 … 1, 0 = it does not roll on it). Where along its axis the roller
    meets the line does not matter (a long roller, a wide slab)."""
    n = np.cross(a, d)
    size = float(np.linalg.norm(n))                 # the sine of the angle between them: the share that turns it
    if size < 1e-6:
        w = p - c
        return float(np.linalg.norm(w - d * float(w @ d))), 0.0
    t = float((p - c) @ n) / size
    return abs(t), (0.0 if abs(t) < 1e-3 else -_sgn(t) * size)


def _touches(dist: float, radii, rope: float | None) -> bool:
    """A line ``dist`` from the roller's axis runs on it (on one of its ``radii``: a flange is larger than the tread)."""
    for r in radii:
        if rope:                                    # a cable of the app: its own thickness is known
            if abs(dist - r - rope) <= max(0.005, 0.25 * (r + rope)):
                return True
        elif TOUCH[0] * r <= dist <= TOUCH[1] * r:
            return True
    return False


def _on_slide(T, src, tgt, kind: str, axis, roller, rope):
    """(sign, scale) on a leader that slides: ``src`` / ``tgt`` = (point, direction) of its movement at the source and at
    the twin (the same for a joint; a cable's own line differs from place to place)."""
    R = T[:3, :3]
    (ps, ds), (pt, dt) = src, tgt
    c = float((R @ ds) @ dt)
    carried = _sgn(c) if abs(c) >= SURE else None
    if kind != "ROTATE" or roller is None:
        return carried, 1.0
    a = axis[1]
    centre, radius, radii = roller[0], roller[1], roller[3]
    d_s, s_s = _side(centre, a, ps, ds)
    d_t, s_t = _side(R @ centre + T[:3, 3], R @ a, pt, dt)
    near = abs(d_t - d_s) <= max(LINE_TOL, 0.1 * radius)
    if abs(s_s) < ALONG:                            # it does not roll on the leader's line: a screw, or an arrow drawn
        square = float(np.linalg.norm(np.cross(a, ds))) >= ALONG        # through its axis
        return (carried if near or not square else None), 1.0
    if abs(s_t) < ALONG:
        return None, None
    side = _sgn(s_s * s_t)
    scale = abs(s_t / s_s)                          # only the speed square to its axis turns it
    scale = 1.0 if abs(scale - 1.0) < 0.01 else scale
    if _touches(d_s, radii, rope) and _touches(d_t, radii, rope):
        return side, scale                          # it rolls on the line itself: that decides
    # the leader's arrow lies elsewhere than where they touch (or it is a lever): only a twin as far from it counts
    if not near:
        return (None if radius > 0.0 or side != carried else side), None
    return (side if side == carried else None), (1.0 if scale == 1.0 else None)


def _about(q, a, p, l):
    """``q``'s distance from the leader's axis, its height along it and ``a``'s parts (out, round, along) about it."""
    v = q - p
    h = float(v @ l)
    rad = v - l * h
    dist = float(np.linalg.norm(rad))
    if dist < 1e-6:
        return dist, h, None
    e_r = rad / dist
    return dist, h, (float(a @ e_r), float(a @ np.cross(l, e_r)), float(a @ l))


def _on_disc(R, l, at_s, at_t, d_s, d_t, h_s, h_t, roller, k: float, out):
    """(sign, scale) for a roller whose axis points along the radius (a support roller under a disc)."""
    _centre, radius, reach, radii = roller
    if out is not None and d_t > out + reach + LINE_TOL:
        return None, None                           # beyond the leader's own parts: it does not run on them
    sign = None
    same = _sgn(at_s[0] * at_t[0])
    touch = -_sgn(k * at_s[0])                      # the face it touches lies along +1 / -1 of the leader's axis
    up = (h_t - h_s) * touch                        # how far the twin stands further towards (and past) that face
    kept = float((R @ l) @ l)
    if abs(up) <= max(LINE_TOL, 0.1 * radius):
        sign = same                                 # at the same height it touches the same face
    elif kept > PARALLEL and up < radius:
        sign = same
    elif kept < -PARALLEL and up > 0.0:
        sign = -same                                # upside down on the other face
    # the ratio: the face's speed grows with the distance from the leader's axis
    if abs(d_t - d_s) < SAME_AT:
        return sign, 1.0
    if radius < 1e-6 or abs(k) < 1e-9:
        return sign, None
    if any(abs(d_s / abs(k) - r) <= 0.01 * r for r in radii):
        return sign, d_t / d_s                      # it runs on its middle (a flange is larger than its tread)
    face = abs(k) * radius                          # where the source touches it, from its own ratio
    if abs(face - d_s) > reach + 0.001:
        return sign, None                           # the source's ratio is no roller's on that leader
    new = face + (d_t - d_s)
    return sign, (new / face if new > 1e-6 and face > 1e-9 else None)


def _on_turn(T, leader, kind: str, axis, roller, k: float, out):
    """(sign, scale) for a joint that follows a turning leader."""
    R = T[:3, :3]
    p, l = leader
    a = axis[1]
    c = float((R @ l) @ l)
    off = R @ p + T[:3, 3] - p
    off = off - l * float(off @ l)
    onto = abs(c) > 1.0 - LINE_TURN and float(np.linalg.norm(off)) <= LINE_TOL     # its axis is carried onto itself
    if roller is None:
        roller = (axis[0], 0.0, 0.0, ())
    centre = roller[0] if kind == "ROTATE" else axis[0]
    c_t = R @ centre + T[:3, 3]
    d_s, h_s, at_s = _about(centre, a, p, l)
    d_t, h_t, at_t = _about(c_t, R @ a, p, l)
    if kind != "ROTATE":
        if not onto:
            return None, 1.0                        # a slide elsewhere on a turning leader: a rack above or below it?
        if c < 0.0 and at_s is not None and abs(at_s[0]) > ALONG:
            return None, 1.0                        # a jaw on the scroll's back: which way its spiral runs there?
        return _sgn(c), 1.0
    if at_s is not None and at_t is not None and abs(at_s[0]) > PARALLEL and abs(at_t[0]) > PARALLEL:
        return _on_disc(R, l, at_s, at_t, d_s, d_t, h_s, h_t, roller, k, out)
    if onto:
        return _sgn(c), 1.0                         # a wheel on its rim, a worm …: known, wherever round it stands
    if abs(d_t - d_s) >= SAME_AT:
        return None, None                           # a wheel nearer or further out: on another rim, or inside a ring?
    if at_s is not None and at_t is not None and abs(at_s[2]) > PARALLEL and abs(at_t[2]) > PARALLEL:
        return _sgn(at_s[2] * at_t[2]), 1.0         # parallel to the leader (a friction wheel, a gear)
    return None, 1.0


def way(T, leader_kind: str, src, tgt, kind: str, axis, roller=None, ratio: float = 1.0, rope: float | None = None,
        out: float | None = None):
    """(sign, scale) – what the source's ratio is multiplied with on the twin; None = it cannot be worked out.

    ``T`` 4x4: the twin's placement (world = T @ the source's world). ``leader_kind`` / ``kind``: "ROTATE" or "SLIDE"
    (the leader's, the follower's). ``src`` / ``tgt``: (point, direction) of the leader's axis at the source and at the
    twin. ``axis``: the follower's (point, direction) on the source. ``roller``: (centre, radius, reach[, radii]) of what
    turns, or None (``radii``: every radius it has – a flange, the tread). ``ratio``: the source's. ``rope``: a cable's
    radius. ``out``: how far the turning leader's own parts reach from its axis (None: not known)."""
    T = np.asarray(T, dtype=float)
    src, tgt = (_v(src[0]), unit(src[1])), (_v(tgt[0]), unit(tgt[1]))
    axis = (_v(axis[0]), unit(axis[1]))
    if roller is not None:
        radius = float(roller[1])
        radii = [float(r) for r in (roller[3] if len(roller) > 3 else (radius,)) if r > 0.0]
        roller = (_v(roller[0]), radius, float(roller[2]), radii)
    if leader_kind != "ROTATE":
        return _on_slide(T, src, tgt, kind, axis, roller, rope)
    return _on_turn(T, src, kind, axis, roller, float(ratio), out)


def mirrored(lo: float, hi: float, about: float) -> tuple:
    """The limits of a joint that goes the other way, seen from its value ``about`` where the leader stands at 0."""
    return 2.0 * about - hi, 2.0 * about - lo


# ---------------------------------------------------------------------------------------------------------------------
# the same shape
# ---------------------------------------------------------------------------------------------------------------------

def _looks() -> np.ndarray:
    """Seven directions in general position (no two alike under a mirror or a turn of the axes)."""
    d = np.array([[0.8017, 0.2673, 0.5345], [-0.3244, 0.8111, 0.4867], [0.1690, -0.5071, 0.8452],
                  [0.6124, 0.7655, -0.1977], [-0.7061, 0.1569, 0.6905], [0.4243, -0.7990, -0.4260],
                  [0.9428, -0.0943, 0.3197]])
    return d / np.linalg.norm(d, axis=1)[:, None]


LOOKS = _looks()


def _all_near(a: np.ndarray, b: np.ndarray, tol: float) -> bool:
    """Every point of ``a`` has one of ``b`` within ``tol`` (a grid of cells twice as wide)."""
    cell, lo = 2.0 * tol, b.min(axis=0) - 4.0 * tol
    gb = np.floor((b - lo) / cell).astype(np.int64)
    n = gb.max(axis=0) + 3

    def key(g):
        return (g[:, 0] * n[1] + g[:, 1]) * n[2] + g[:, 2]
    kb = key(gb)
    order = np.argsort(kb, kind="stable")
    kb, b = kb[order], b[order]
    first = np.floor((a - lo) / cell - 0.5).astype(np.int64)
    if (first < 0).any() or (first + 1 >= n).any():
        return False                                # outside b's box
    open_ = np.arange(len(a))
    for corner in range(8):
        g = first[open_] + np.array([corner >> 2 & 1, corner >> 1 & 1, corner & 1])
        k = key(g)
        at, end = np.searchsorted(kb, k, "left"), np.searchsorted(kb, k, "right")
        found = np.zeros(len(open_), dtype=bool)
        while True:
            live = np.flatnonzero((at < end) & ~found)
            if not len(live):
                break
            found[live] = np.abs(b[at[live]] - a[open_[live]]).max(axis=1) <= tol
            at[live] += 1
        open_ = open_[~found]
        if not len(open_):
            return True
    return False


def same_points(a: np.ndarray, b: np.ndarray, tol: float) -> bool:
    """Two shapes' points (n, 3) are the same set to ``tol``, in any order. First quickly: along each of seven directions
    the sorted distances must agree (a point moved by less than ``tol`` moves no sorted distance by more). In a dense part
    a moved hole hides between other points there, so each point must also have its twin at its place."""
    if a.shape != b.shape:
        return False
    if not len(a) or float(np.abs(a - b).max()) <= tol:
        return True                             # (a copy: the same points in the same order)
    for d in LOOKS:
        if float(np.abs(np.sort(a @ d) - np.sort(b @ d)).max()) > tol * 1.8:       # (tol in x, y and z each)
            return False
    a, b = np.asarray(a, dtype=np.float64), np.asarray(b, dtype=np.float64)
    return _all_near(a, b, tol) and _all_near(b, a, tol)


def is_mirror(a: np.ndarray, b: np.ndarray, tol: float) -> bool:
    """``b`` is ``a`` mirrored in a plane square to x, y or z (wherever that plane lies)."""
    if a.shape != b.shape or not len(a):
        return False
    a, b = a - (a.min(axis=0) + a.max(axis=0)) / 2.0, b - (b.min(axis=0) + b.max(axis=0)) / 2.0
    if same_points(a, b, tol):
        return False
    for k in range(3):
        m = a.copy()
        m[:, k] = -m[:, k]
        if same_points(m, b, tol):
            return True
    return False
