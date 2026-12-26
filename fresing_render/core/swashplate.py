"""A helicopter's swashplate (task 0857g) – the numbers and words, no Blender.

**The machine.** A ring that does not turn (the *tilting ring*) sits on a ball that slides on the mast; a second ring (the
*turning ring*) turns with the rotor on top of it; a pitch link takes each blade along. The user moves four things
(``KEYS``), each an ordinary joint of the app: all blades (the rings go up and down along the mast), two tilts, the rotor. The
rest is a closed ring that ``loops.py`` works out.

**The frame** (``frame``): Z along the mast to the blades' side that is up, X to the front, Y to the left. A tilt forward puts the front
down, a tilt to the right the right side.

Lines are (point, direction) pairs; everything in metres and radians."""

from __future__ import annotations

import math

import numpy as np

from .platform import FRONTS, TOL, mm, over

KEYS = ("height", "tilt_x", "tilt_y", "rotor")
WORDS = {"height": "all blades", "tilt_x": "tilt left / right", "tilt_y": "tilt back / forward", "rotor": "rotor"}
LEAST, MOST = 2, 8                    # blades
MOST_TILT = math.radians(20.0)        # no slider goes further by itself, whatever the links reach
MOST_BLADE = math.radians(45.0)       # nor turns a blade further than this from how it was drawn
SAME_LINE = 2e-4                      # m: two round faces on one line
SLACK = 0.25                          # x a pin's radius: how much play its slot may have
__all__ = ["FRONTS", "KEYS", "TOL", "WORDS", "mm", "over"]


def unit(v) -> np.ndarray:
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def frame(z, front: str = "+X") -> np.ndarray:
    """3 x 3 with X (front), Y (left), Z (the mast) as columns."""
    z = unit(z)
    x = np.array(FRONTS.get(front, FRONTS["+X"]))
    if abs(x @ z) > 0.9:                                  # a mast that lies along the front (a tail rotor): the front is up
        x = np.array((0.0, 0.0, 1.0))
    x = unit(x - z * (x @ z))
    return np.column_stack((x, np.cross(z, x), z))


def off(points, p, d) -> np.ndarray:
    """How far each point is from the line through ``p`` along the unit vector ``d``."""
    v = np.atleast_2d(np.asarray(points, float)) - p
    return np.linalg.norm(v - np.outer(v @ d, d), axis=1)


def same_line(p, d, q, e, tol: float = SAME_LINE) -> bool:
    return abs(float(np.dot(d, e))) > 1 - 1e-6 and float(off(q, p, d)[0]) < tol


def distinct(lines) -> list:
    """The lines without doubles: rows (p, d, radius), the widest of each kept."""
    out: list = []
    for ln in sorted((np.asarray(v, float) for v in lines), key=lambda v: -v[6]):
        if not any(same_line(o[:3], o[3:6], ln[:3], ln[3:6]) for o in out):
            out.append(ln)
    return out


def apart(p, d, q, e) -> float:
    """The shortest distance between two lines."""
    n = np.cross(d, e)
    s = float(np.linalg.norm(n))
    return float(off(q, p, d)[0]) if s < 1e-9 else abs(float((np.asarray(q, float) - p) @ n)) / s


def foot(p, d, point) -> np.ndarray:
    """The point of the line nearest to ``point``."""
    return np.asarray(p, float) + d * float((np.asarray(point, float) - p) @ d)


def azimuth(point, o, R) -> float:
    """The angle round the mast (0 … 2 pi, 0 = the front, counted to the left)."""
    v = (np.asarray(point, float) - o) @ R
    return math.atan2(v[1], v[0]) % (2 * math.pi)


def round_mast(o, z, angle: float) -> np.ndarray:
    """4 x 4: a turn by ``angle`` about the mast (through ``o`` along ``z``)."""
    x, y, w = unit(z)
    c, s = math.cos(angle), math.sin(angle)
    K = np.array(((0, -w, y), (w, 0, -x), (-y, x, 0)))
    M = np.eye(4)
    M[:3, :3] = np.eye(3) + s * K + (1 - c) * K @ K
    M[:3, 3] = np.asarray(o, float) - M[:3, :3] @ o
    return M


def missing_blades(angles) -> int:
    """How many blades are missing in an even round (0: none, or it is not even): angles of 0°, 90°, 180° → 1."""
    a = np.sort(np.asarray(angles, float) % (2 * math.pi))
    if len(a) < 3:
        return 0
    gaps = np.diff(np.append(a, a[0] + 2 * math.pi))
    n = round(2 * math.pi / gaps.min())
    k = gaps / (2 * math.pi / n)
    return n - len(a) if np.abs(k - np.round(k)).max() < 0.03 and n <= MOST else 0


def count_problem(n: int) -> str:
    """'' for two to eight blades with their pitch links, else what to do."""
    if LEAST <= n <= MOST:
        return ""
    if n < LEAST:
        return (("No blade" if not n else "Only one blade") + " with its pitch link yet: two to eight are needed. Click a pitch link that is "
                "missing in the main window, then press Add clicked")
    return f"{n} blades: this set-up takes two to eight. Untick the ones that are no blades"


def slot_side(point, radius: float, tri, z) -> list:
    """The flat faces a pin of ``radius`` at ``point`` slides between: [(the foot of ``point`` on the face, the face's
    direction towards the pin)]. ``tri``: (n, 3, 3), a part's triangles with their corners counted from outside."""
    tri = np.asarray(tri, float)
    w = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    size = np.linalg.norm(w, axis=1)
    keep = size > 1e-14
    tri, w = tri[keep], w[keep] / size[keep][:, None]
    p = np.asarray(point, float)
    far = np.einsum("ij,ij->i", p - tri[:, 0], w)
    ok = (np.abs(w @ z) < 0.02) & (far > radius * 0.95) & (far < radius * (1 + SLACK) + 1e-4)
    at = p - far[:, None] * w
    for a, b in ((0, 1), (1, 2), (2, 0)):
        ok &= np.einsum("ij,ij->i", np.cross(tri[:, b] - tri[:, a], at - tri[:, a]), w) >= -1e-9
    out: list = []
    for i in np.nonzero(ok)[0]:
        if not any(w[i] @ e > 0.9999 for _q, e in out):
            out.append((at[i], w[i]))
    return out


def in_slot(sides) -> bool:
    """Is it between two faces that look at each other?"""
    return any(a @ b < -0.9999 for i, (_p, a) in enumerate(sides) for _q, b in sides[i + 1:])


def last_good(ok, a: float, b: float, steps: int = 8, halve: int = 16) -> float:
    """The last value on the way from ``a`` (good) to ``b`` at which ``ok(value)`` holds."""
    if a == b:
        return b
    good = a
    for k in range(1, steps + 1):
        v = a + (b - a) * k / steps
        if not ok(v):
            for _ in range(halve):
                mid = 0.5 * (good + v)
                if ok(mid):
                    good = mid
                else:
                    v = mid
            return good
        good = v
    return b


def lengths(A, B, R, t) -> np.ndarray:
    """The cylinders' lengths: ``A`` the balls in the housing, ``B`` those in the ring as drawn, which now is at R x + t."""
    return np.linalg.norm(np.asarray(B, float) @ np.asarray(R).T + t - np.asarray(A, float), axis=1)


def stop_words(why: str, name: str, missing: float) -> str:
    """Why a slider stopped, for its row: ``why`` and ``name`` as ``loops.Unreachable`` has them, or "stroke"."""
    if why == "stroke":
        return f"Stops here: '{name}' is at the end of its stroke"
    if why == "short" or why == "long":
        return f"Stops here: '{name}' is too {why} to go further"
    if why == "dead":
        return f"Stops here: '{name}' cannot go further without going past its dead point"
    if why == "limit":
        return f"Stops here: '{name}' is at its limit"
    return f"Stops here: '{name}' reaches no further"
