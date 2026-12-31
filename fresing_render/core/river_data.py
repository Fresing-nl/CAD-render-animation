"""1035h. Offline reach attributes and drawing estimates, SI units throughout."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np


def catchment(heights, cell_m, outlet_rc):
    """Area in km² draining to one cell. Walk back along steepest descent.
    Equal neighbours, holes and the grid boundary do not contribute invented water.
    Use the source DEM, before interpolation or a channel cut.
    """
    z = np.asarray(heights, float)
    if z.ndim != 2 or not 0 < cell_m < np.inf:
        raise ValueError("Give a height grid and a positive cell size")
    h, w = z.shape
    j, i = outlet_rc
    if not (0 <= j < h and 0 <= i < w and np.isfinite(z[j, i])):
        raise ValueError("The outlet needs a height on this grid")
    z = np.where(np.isfinite(z), z, np.nan)
    padded = np.pad(z, 1, constant_values=np.nan)
    best = np.zeros_like(z)
    direction = np.zeros(z.shape, np.int8)
    steps = [(a, b) for a in (-1, 0, 1) for b in (-1, 0, 1) if a or b]
    for k, (a, b) in enumerate(steps, 1):
        slope = (z - padded[1+a:1+a+h, 1+b:1+b+w]) / np.hypot(a, b)
        better = slope > best
        direction[better] = k
        np.maximum(best, slope, out=best, where=better)
    todo = [(j, i)]
    count = 0
    while todo:
        y, x = todo.pop()
        count += 1
        for k, (a, b) in enumerate(steps, 1):
            if 0 <= y-a < h and 0 <= x-b < w and direction[y-a, x-b] == k:
                todo.append((y-a, x-b))
    return count * (cell_m / 1000.)**2


@dataclass(frozen=True)
class Flow:
    q: float
    source: str
    reach: str = ""


def flow(reach=None, area_km2=None, runoff_mm=350, user=None, fallback=1.):
    """Long-term mean discharge. Zero is evidence too."""
    row = reach or {}
    for value, source in ((user, "user"), (row.get("DIS_AV_CMS"), "reach estimate")):
        try:
            q = float(value)
        except (ValueError, TypeError, OverflowError):
            continue
        if 0 <= q <= 1e6:
            return Flow(q, source, str(row.get("HYRIV_ID", "")))
    if area_km2 is not None and 0 <= area_km2 <= 2e7 and 0 <= runoff_mm <= 20000:
        return Flow(area_km2 * runoff_mm / 31536., "catchment guess")
    return Flow(fallback, "class guess")


def sections(q, slope, width=None):
    """Width, centre depth and speed. Manning approximation on a wide parabola.
    Only the width law and roughness are empirical guesses. Solve Q = A v
    with A = 2/3 width × centre depth, hydraulic radius approximated by A/width.
    """
    grade = np.clip(slope, .00005, .25)
    roughness = .031 + .025 * np.minimum(1., np.sqrt(grade / .03))
    if width is None:
        width = np.clip(4 * max(.01, q)**.5 * (grade / .001)**-.12, .5, 2000.)
    mean = (max(q, .01) * roughness / (width * np.sqrt(grade)))**.6
    return width, 1.5 * mean, q / (width * mean)
