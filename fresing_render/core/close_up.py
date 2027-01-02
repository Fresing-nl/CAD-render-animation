"""Close-up quality: when a thing beside a machine is drawn with everything a photo shows (task 0918). No Blender.

**The rule** (``tasks/0918/CLOSE-API.md``). A thing gets its Close-up form when both hold somewhere in the shot:

* one point of the picture covers at most ``FINE`` m on it – a video of 1,920 points through a 40° lens from about 5 m, a
  4K picture from about 10 m: from there its small pieces are larger than a point;
* the thing is at least ``LONG`` points long in the picture: on a shackle of 10 cm that asks for about 2 m.

It counts for the whole shot – from one cut to the next –, so nothing changes while one looks at it. The camera's places in
between two looked-at moments are worked out in a straight line (``between``).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

AUTO, CLOSE, NORMAL, LIGHT = "AUTO", "CLOSE", "NORMAL", "LIGHT"
FINE = 0.002                        # m on the thing one point of the picture may cover
LONG = 100.0                        # points: a smaller thing shows none of it
MARGIN = 1.06                       # a little beyond the picture's edge counts too
MOST_TRIANGLES = 12_000_000         # of all different Close-up forms in one shot together: the largest in the picture first
SAMPLES = 60                        # moments of a film looked at (besides both sides of every cut) …
EVERY = 12                          # … and at least one in so many frames: a short visit in a long film
STEPS = 8                           # places worked out between two of them

_GRID = np.array([(x, y, z) for x in (0.0, 0.5, 1.0) for y in (0.0, 0.5, 1.0) for z in (0.0, 0.5, 1.0)])


@dataclass(frozen=True)
class Eye:
    """A camera at one moment: ``view`` (4 x 4) world → camera, ``proj`` (4 x 4) camera → picture (OpenGL's way, with
    shift and sensor in it), ``wide`` the picture's width in points."""
    view: np.ndarray
    proj: np.ndarray
    wide: float


def between(a: Eye, b: Eye, t: float) -> Eye:
    """The eye a share ``t`` of the way from ``a`` to ``b`` (its place and lens in a straight line, its turn made whole)."""
    if t <= 0.0:
        return a
    A, B = np.linalg.inv(a.view), np.linalg.inv(b.view)
    M = (1 - t) * A + t * B
    u, _s, vt = np.linalg.svd(M[:3, :3])
    M[:3, :3] = u @ vt
    return Eye(np.linalg.inv(M), (1 - t) * a.proj + t * b.proj, a.wide)


def seen(eye: Eye, places, boxes) -> tuple:
    """(m of the thing per point of the picture, its length in points) of n things. ``places`` (n, 4, 4) their frames in
    the world, ``boxes`` (n, 2, 3) their lowest and highest corner in their own frame. A thing outside the picture or
    behind the camera: (inf, 0)."""
    M, B = np.asarray(places, float).reshape(-1, 4, 4), np.asarray(boxes, float).reshape(-1, 2, 3)
    n = len(M)
    if n == 0:
        return np.zeros(0), np.zeros(0)
    V = eye.view @ M                                                    # the thing's own frame → the camera's
    R = V[:, :3, :3]
    with np.errstate(divide="ignore", invalid="ignore"):
        inv = np.linalg.pinv(R)
    through = _through(V, B, inv)
    # A crowd of plants can fill a whole kilometre. Bound its boxes in clip
    # space first. Keep middle-ray hits even for singular or shifted cameras.
    if n >= 64:
        keep = through | _possible(eye.proj, V, B)
        if not keep.all():
            fine, long = np.full(n, np.inf), np.zeros(n)
            if keep.any():
                fine[keep], long[keep] = _sample(eye, V[keep], B[keep], inv[keep], through[keep])
            return fine, long
    return _sample(eye, V, B, inv, through)


def _possible(proj, V, B):
    """Reject only a box wholly outside a plane. Round-off and boxes crossing the eye stay in."""
    # The projection acts on (camera x, y, z, 1), including for orthographic views.
    proj = np.asarray(proj, dtype=float)  # multiplying a float32 projection rounds the margin inward
    planes = np.array([proj[3], MARGIN * proj[3] + proj[0], MARGIN * proj[3] - proj[0],
                       MARGIN * proj[3] + proj[1], MARGIN * proj[3] - proj[1]])
    axes = planes[:, :3] @ V[:, :3, :3]
    centre = B.mean(axis=1)
    radius = np.abs(B[:, 1] - B[:, 0]) * .5
    mid = np.einsum("nij,nj->ni", V[:, :3, :3], centre) + V[:, :3, 3]
    high = mid @ planes[:, :3].T + planes[:, 3] + np.einsum("nij,nj->ni", np.abs(axes), radius)
    return ~np.any(high < -1e-6, axis=1)


def _sample(eye, V, B, inv, through):
    R, o = V[:, :3, :3], V[:, :3, 3]
    size = B[:, 1] - B[:, 0]
    pts = B[:, None, 0] + _GRID[None] * size[:, None]                    # 27 points of each box …
    stretch = np.linalg.norm(R, axis=1)
    near = np.clip(np.einsum("nij,nj->ni", inv, -o), B[:, 0], B[:, 1])  # … and the one nearest to the camera
    pts = np.concatenate([pts, near[:, None]], 1)
    cam = np.einsum("nij,npj->npi", R, pts) + o[:, None]
    P = eye.proj
    clip = np.einsum("ij,npj->npi", P[:, :3], cam) + P[:, 3]
    w = clip[..., 3]
    front = w > 1e-6
    safe = np.where(front, w, 1.0)
    inside = front & (np.abs(clip[..., 0]) <= MARGIN * safe) & (np.abs(clip[..., 1]) <= MARGIN * safe)
    per = np.where(inside, 2.0 * safe / (abs(P[0, 0]) * eye.wide), np.inf)      # m one point covers, there
    # a camera inside or right before a large thing may see it between the points: its nearest place counts when the
    # picture's middle goes through the box
    fine = per.min(axis=1)
    if through.any():
        d = np.maximum(np.linalg.norm(cam[:, -1], axis=1), 1e-3)
        flat = abs(P[3, 2]) < 0.5                                       # (parallel rays: the same everywhere)
        fine = np.where(through, np.minimum(fine, 2.0 * (1.0 if flat else d) / (abs(P[0, 0]) * eye.wide)), fine)
    long = (size * stretch).max(axis=1)
    return fine, np.where(np.isfinite(fine), long / np.maximum(fine, 1e-9), 0.0)


def _through(V, B, inv) -> np.ndarray:
    """Does the camera's middle ray meet the box? (n,)"""
    n = len(V)
    out = np.zeros(n, bool)
    with np.errstate(divide="ignore", invalid="ignore"):
        o = -np.einsum("nij,nj->ni", inv, V[:, :3, 3])
        d = -inv[:, :, 2]                                                # the camera looks along its −z
        a, b = (B[:, 0] - o) / d, (B[:, 1] - o) / d
        lo, hi = np.nanmax(np.minimum(a, b), axis=1), np.nanmin(np.maximum(a, b), axis=1)
    out[:] = (hi >= np.maximum(lo, 0.0)) & np.isfinite(hi)
    return out


def wanted(fine, long, share=1.0) -> np.ndarray:
    """Which of the things get their Close-up form. ``share``: how much coarser a kind may be seen and still show it (a
    tree's bark and leaves are larger than a bolt's thread)."""
    return (np.asarray(fine) <= FINE * np.asarray(share, float) * (1 + 1e-9)) & (np.asarray(long) >= LONG)


def level(choice: str, best: str, close: bool) -> str:
    """What a thing shows in a picture: its own ``choice`` (Automatic, Close-up, Normal, Light), never better than the
    project's ``best`` (Close-up or Normal); ``close`` = the rule asks for it. ``AUTO`` back = Normal or Light, as before
    this task."""
    if best == NORMAL and choice in (AUTO, CLOSE):
        return AUTO if choice == AUTO else NORMAL
    if choice == AUTO:
        return CLOSE if close else AUTO
    return choice


def shots(first: int, last: int, cuts) -> list:
    """[(first frame, last frame)] of a film's shots: a new one at every frame of ``cuts``."""
    at = sorted({int(c) for c in cuts if first < int(c) <= last})
    edges = [first, *at, last + 1]
    return [(a, b - 1) for a, b in zip(edges, edges[1:])]


def moments(pieces, most: int = SAMPLES) -> list:
    """The frames to look at, per shot: its first, its last and evenly between, about ``most`` in all, more in a long film."""
    whole = sum(b - a + 1 for a, b in pieces)
    out = []
    for a, b in pieces:
        n = max(2, round(most * (b - a + 1) / max(1, whole)), (b - a) // EVERY + 2) if b > a else 1
        out.append(sorted({int(round(x)) for x in np.linspace(a, b, min(n, b - a + 1))}))
    return out


def jumps(places) -> list:
    """The frames (counted from 0) at which a camera's way (n, 3) jumps: a cut nobody named. A step more than 0.3 m that is
    ten times the steps before and after it."""
    P = np.asarray(places, float).reshape(-1, 3)
    if len(P) < 3:
        return []
    d = np.linalg.norm(np.diff(P, axis=0), axis=1)
    before, after = np.r_[np.inf, d[:-1]], np.r_[d[1:], np.inf]
    before[0], after[-1] = after[0], before[-1]
    return [int(i) + 1 for i in np.flatnonzero((d > 0.3) & (d > 10 * np.maximum(before, after)))]
