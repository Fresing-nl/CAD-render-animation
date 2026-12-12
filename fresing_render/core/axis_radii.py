"""Each round face's own radius (task 0608) – no Blender.

The importer keeps ONE axis per line (``fr_axes``: point, direction, radius – the line's LARGEST radius, so joints,
paths, tracks and the other readers of "the line" stay as they were) and, beside ``fr_axis_faces`` (first triangle,
count, axis per round face), one number per round face: that face's own radius in metres (``fr_axis_radii``, cache
``axis_radii``). A padeye's Ø76 bore on the line of its R120 round end: its axis says 0.120, its face 0.038.

A mesh without the list (an older cache, a mesh the app made itself) falls back to the axis's radius: ``radius_of``
and ``per_face`` never fail on it.
"""

from __future__ import annotations

import numpy as np

KEY = "fr_axis_radii"


def checked(axis_faces, radii) -> list | None:
    """``radii`` as a plain float list when it has one number per ``axis_faces`` triple, else None."""
    if radii is None:
        return None
    try:
        out = [float(v) for v in radii]
    except (TypeError, ValueError):
        return None
    return out if len(out) == len(axis_faces) // 3 and all(np.isfinite(out)) else None


def of_mesh(me):
    """The mesh's own-radius list (``fr_axis_radii``) or None (not there, or not one per round face)."""
    if me is None or KEY not in me or "fr_axis_faces" not in me:
        return None
    return checked(me["fr_axis_faces"], me[KEY])


def radius_of(axes, radii, k: int, idx: int) -> float:
    """The own radius of round face number ``k`` (its triple in ``fr_axis_faces``) whose axis is ``idx``; the axis's
    radius when the face has none."""
    if radii is not None and 0 <= k < len(radii):
        return float(radii[k])
    return float(axes[idx * 7 + 6]) if 0 <= idx * 7 + 6 < len(axes) else 0.0


def per_face(axes, axis_faces, radii=None) -> np.ndarray:
    """(n,) the own radius of every round face (``fr_axis_faces`` triple), the axis's where there is none."""
    af = np.asarray(axis_faces, np.int64).ravel()
    af = af[:len(af) // 3 * 3].reshape(-1, 3)
    own = checked(af.ravel(), radii)
    if own is not None:
        return np.asarray(own, np.float64)
    ax = np.asarray(axes, np.float64).ravel()
    ax = ax[:len(ax) // 7 * 7].reshape(-1, 7)
    out = np.zeros(len(af), np.float64)
    ok = (af[:, 2] >= 0) & (af[:, 2] < len(ax))
    out[ok] = ax[af[ok, 2], 6]
    return out
