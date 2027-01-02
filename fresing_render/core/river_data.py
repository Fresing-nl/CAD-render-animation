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


def sections(q, slope, width=None, *, depth_flow_floor=.01):
    """Width, centre depth and speed. Manning approximation on a wide parabola.
    Only the width law and roughness are empirical guesses. Solve Q = A v
    with A = 2/3 width × centre depth, hydraulic radius approximated by A/width.
    """
    grade = np.clip(slope, .00005, .25)
    roughness = .031 + .025 * np.minimum(1., np.sqrt(grade / .03))
    if width is None:
        width = np.clip(4 * np.maximum(.01, q)**.5 * (grade / .001)**-.12, .5, 2000.)
    mean = (np.maximum(q, depth_flow_floor) * roughness / (width * np.sqrt(grade)))**.6
    return width, 1.5 * mean, q / (width * mean)


def outline_sections(points, outline):
    """Intersect normals with a closed mapped outer bank in local metres.
    Return the adjusted middle line and widths (NaN at an unmatched section).
    Use the two nearest enclosing edges, never jump across the next meander.
    """
    line = np.asarray(points, float)
    ring = np.asarray(outline, float)
    mid = line.copy()
    widths = np.full(len(line), np.nan)
    if len(line) < 2 or len(ring) < 3:
        return mid, widths
    for i, (p, t) in enumerate(zip(line, np.gradient(line, axis=0))):
        length = np.linalg.norm(t)
        if length == 0:
            continue
        t = t/length
        n = np.array([-t[1], t[0]])
        along, across = (ring-p)@t, (ring-p)@n
        end = np.roll(along, -1)
        crosses = (along > 0) != (end > 0)
        f = along[crosses]/(along-end)[crosses]
        hits = across[crosses] + f*(np.roll(across, -1)-across)[crosses]
        left, right = hits[hits > 0], hits[hits < 0]
        if len(left) % 2 and len(right) % 2:
            widths[i] = left.min()-right.max()
            mid[i] += n*(left.min()+right.max())/2
    return mid, widths


def features_on(points, things, local):
    """1035q water_feature Things to local point records. Cross-channel ways
    can be much wider than the river, so use the crossing, not their centroid.
    """
    line = np.asarray(points, float)
    d = np.diff(line, axis=0)

    def cross(a, b):
        return a[..., 0]*b[..., 1] - a[..., 1]*b[..., 0]

    result = []
    for thing in things:
        parts = [thing.points] if thing.points is not None else thing.rings
        for part in parts:
            if len(part) == 0:
                continue
            p = np.column_stack(local.xy(*np.asarray(part).T))
            hit = p[0] if len(p) == 1 else None
            for a, b in zip(p, p[1:]):
                denom = cross(d, b-a)
                den = np.where(abs(denom) > 1e-10, denom, np.nan)
                t = cross(a-line[:-1], b-a)/den
                f = cross(a-line[:-1], d)/den
                valid = np.flatnonzero((t >= 0) & (t <= 1) & (f >= 0) & (f <= 1))
                if len(valid):
                    i = valid[0]
                    hit = line[i] + t[i]*d[i]
                    break
            if hit is not None:
                result.append(dict(id=thing.id, tags=thing.tags, xy=tuple(hit)))
                break
    return result
