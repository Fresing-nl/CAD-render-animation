"""Which way a copy moves (task 0835c; no Blender): "Use this set-up on…" puts a joint that follows something OUTSIDE the
sub-assembly (a cable's speed, a chuck's scroll, a carousel) onto a twin standing elsewhere, turned or upside down.

The twin's joint is the source's carried along by the twin's placement ``T`` (axis and all). Everything between the
leader and the joint is carried too – so what counts is the leader's own movement, carried by ``T``, against the
leader's movement as it really is there:

* the same: the twin moves with the source's ratio;
* the other way round: the ratio changes sign;
* neither: it cannot be known from the placement alone. A round roller gives a second reading: on which side of it the
  leader runs (``_side``, ``_rolls_on_disc``). What is still open is **asked, not guessed** (``sign`` None).

Metres, radians, world coordinates; vectors are anything NumPy reads."""

from __future__ import annotations

import math

import numpy as np

ALONG = 0.5            # a carried direction counts as "the same way" / "the other way" from this cosine on (60°)
PARALLEL = 0.98        # an axis is along the radius / parallel to the leader's axis from this cosine on (~11°)
LINE_TOL = 0.002       # m: the leader's axis carried by the placement is the same line
LINE_TURN = 0.0015     # … and 1 - cosine of its turn (~3°)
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
    """(how far the line through ``p`` along ``d`` runs from the roller's centre ``c``, which way the roller about ``a``
    turns when the line moves along ``d`` over it: -1 … 1, 0 = it does not roll on it)."""
    w = p - c
    w = w - d * float(w @ d)
    dist = float(np.linalg.norm(w))
    if dist < 1e-3:
        return dist, 0.0
    return dist, float(np.cross(a, w / dist) @ d)


def _touches(dist: float, radius: float, rope: float | None) -> bool:
    if radius <= 0.0:
        return False
    if rope:                                    # a cable of the app: its own thickness is known
        return abs(dist - radius - rope) <= max(0.005, 0.25 * (radius + rope))
    return TOUCH[0] * radius <= dist <= TOUCH[1] * radius


def _on_slide(T, src, tgt, kind: str, axis, roller, rope):
    """The sign on a leader that slides: ``src`` / ``tgt`` = (point, direction) of its movement at the source and at the
    twin (the same for a joint; a cable's own line differs from place to place)."""
    R = T[:3, :3]
    (ps, ds), (pt, dt) = src, tgt
    c = float((R @ ds) @ dt)
    carried = _sgn(c) if abs(c) >= ALONG else None
    if kind != "ROTATE" or roller is None:
        return carried
    a = axis[1]
    centre, radius, _reach = roller
    d_s, s_s = _side(centre, a, ps, ds)
    d_t, s_t = _side(R @ centre + T[:3, 3], R @ a, pt, dt)
    if abs(s_s) < ALONG or abs(s_t) < ALONG:
        return carried                          # it does not roll on the leader's line: a screw, a lever …
    side = _sgn(s_s * s_t)
    if side == carried or (_touches(d_s, radius, rope) and _touches(d_t, radius, rope)):
        return side                             # both say the same, or it rolls on the line itself: that decides
    return None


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


def _on_turn(T, leader, axis, roller, k: float):
    """(sign, scale) for a joint that TURNS with a turning leader the placement does not carry onto itself."""
    R = T[:3, :3]
    p, l = leader
    a = axis[1]
    centre, radius, reach = roller if roller is not None else (axis[0], 0.0, 0.0)
    c_t = R @ centre + T[:3, 3]
    d_s, h_s, at_s = _about(centre, a, p, l)
    d_t, h_t, at_t = _about(c_t, R @ a, p, l)
    if at_s is None or at_t is None:
        return None, None
    sign = None
    if abs(at_s[2]) > PARALLEL and abs(at_t[2]) > PARALLEL:         # parallel to the leader (a friction wheel, a gear)
        sign = _sgn(at_s[2] * at_t[2])
    elif abs(at_s[0]) > PARALLEL and abs(at_t[0]) > PARALLEL:       # along the radius (a support roller under a disc)
        same = _sgn(at_s[0] * at_t[0])
        touch = -_sgn(k * at_s[0])              # the face it touches lies along +1 / -1 of the leader's axis
        up = (h_t - h_s) * touch                # how far the twin stands further towards (and past) that face
        kept = float((R @ l) @ l)
        if abs(h_t - h_s) <= max(LINE_TOL, 0.1 * radius):
            sign = same                         # at the same height it touches the same face
        elif kept > PARALLEL and up < radius:
            sign = same
        elif kept < -PARALLEL and up > 0.0:
            sign = -same                        # upside down on the other face
    # the ratio: the face's speed grows with the distance from the leader's axis
    if abs(d_t - d_s) < 0.001:
        return sign, 1.0
    face = abs(k) * radius                      # where the source touches it, from its own ratio
    if radius < 1e-6 or abs(face - d_s) > reach + 0.001:
        return sign, None                       # the source's ratio is no roller's on that leader
    new = face + (d_t - d_s)
    return sign, (new / face if new > 1e-6 and face > 1e-9 else None)


def way(T, leader_kind: str, src, tgt, kind: str, axis, roller=None, ratio: float = 1.0, rope: float | None = None):
    """(sign, scale) – what the source's ratio is multiplied with on the twin; None = it cannot be worked out.

    ``T`` 4x4: the twin's placement (world = T @ the source's world). ``leader_kind`` / ``kind``: "ROTATE" or "SLIDE"
    (the leader's, the follower's). ``src`` / ``tgt``: (point, direction) of the leader's axis at the source and at the
    twin. ``axis``: the follower's (point, direction) on the source. ``roller``: (centre, radius, reach) of what turns, or
    None. ``ratio``: the source's. ``rope``: a cable's radius."""
    T = np.asarray(T, dtype=float)
    src, tgt = (_v(src[0]), unit(src[1])), (_v(tgt[0]), unit(tgt[1]))
    axis = (_v(axis[0]), unit(axis[1]))
    if roller is not None:
        roller = (_v(roller[0]), float(roller[1]), float(roller[2]))
    if leader_kind != "ROTATE":
        return _on_slide(T, src, tgt, kind, axis, roller, rope), 1.0
    R = T[:3, :3]
    p, l = src
    c = float((R @ l) @ l)
    off = R @ p + T[:3, 3] - p
    off = off - l * float(off @ l)
    if abs(c) > 1.0 - LINE_TURN and float(np.linalg.norm(off)) <= LINE_TOL:
        return _sgn(c), 1.0                     # the leader's axis is carried onto itself: known, whatever follows
    if kind != "ROTATE":
        return None, 1.0                        # a slide elsewhere on a turning leader: a rack above or below it?
    return _on_turn(T, src, axis, roller, float(ratio))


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


def same_points(a: np.ndarray, b: np.ndarray, tol: float) -> bool:
    """Two shapes' points (n, 3) are the same set to ``tol``, in any order. Along each of seven directions the sorted
    distances must agree: a point moved by less than ``tol`` moves no sorted distance by more, a mirrored or another
    shape differs along at least one of them."""
    if a.shape != b.shape:
        return False
    if not len(a) or float(np.abs(a - b).max()) <= tol:
        return True                             # (a copy: the same points in the same order)
    for d in LOOKS:
        if float(np.abs(np.sort(a @ d) - np.sort(b @ d)).max()) > tol:
            return False
    return True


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
