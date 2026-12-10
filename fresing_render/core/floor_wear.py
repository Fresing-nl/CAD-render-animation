"""Where a workshop floor is used (prep P0621 – prototype; proposed as shared with 0637's halls).

Pure NumPy: a small map over the workshop (``cell`` metres a pixel) with three channels, each 0 … 1:

- **R – traffic**: lanes from every door a truck or a person comes through, straight into the room and spreading,
  joined by an aisle along the room's long side; most worn just inside the door.
- **G – dust**: along the walls and in the corners, where nobody walks or sweeps.
- **B – spills**: a few patches, clustered near the walls between the doors and round the columns (benches, machines).

A material reads the map with the floor's UVs (metres; ``u, v = x, y``) and breaks its soft edges up with noise, so the
map never shows its pixels. Derived data: made again from the settings whenever the workshop is rebuilt.
"""

from __future__ import annotations

import math

import numpy as np

from . import workshop as W

DOORS = {"roller": 1.0, "sectional": 1.0, "gate": 1.0, "double": 0.55, "door": 0.3}   # how much traffic


def _seg_dist(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    t = np.clip(((px - ax) * dx + (py - ay) * dy) / max(L2, 1e-9), 0.0, 1.0)
    return np.hypot(px - (ax + t * dx), py - (ay + t * dy)), t


def wear_map(ws: "W.Workshop", cell: float = 0.25, seed: int = 1, margin: float = 1.0):
    """-> (pixels (h, w, 3) float32, (x0, y0) of the map's corner, cell)."""
    xs = [p[0] for p in ws.nodes.values()]
    ys = [p[1] for p in ws.nodes.values()]
    x0, y0 = min(xs) - margin, min(ys) - margin
    w = int(math.ceil((max(xs) - x0 + margin) / cell))
    h = int(math.ceil((max(ys) - y0 + margin) / cell))
    gx, gy = np.meshgrid(x0 + (np.arange(w) + 0.5) * cell, y0 + (np.arange(h) + 0.5) * cell)
    rng = np.random.default_rng(seed)
    traffic = np.zeros((h, w), np.float32)
    dust = np.zeros((h, w), np.float32)
    spill = np.zeros((h, w), np.float32)

    rooms = W.layout(ws)
    # aisles along each room's long side, through its middle
    for info in rooms:
        pts = np.asarray(info.outline, float)
        cx, cy = pts.mean(axis=0)
        ex, ey = np.ptp(pts[:, 0]), np.ptp(pts[:, 1])
        if ex >= ey:
            a, b = (pts[:, 0].min() + 1.5, cy), (pts[:, 0].max() - 1.5, cy)
            width = min(ey * 0.18, 3.0)
        else:
            a, b = (cx, pts[:, 1].min() + 1.5), (cx, pts[:, 1].max() - 1.5)
            width = min(ex * 0.18, 3.0)
        d, _ = _seg_dist(gx, gy, *a, *b)
        traffic = np.maximum(traffic, 0.55 * np.exp(-(d / width) ** 2))
    # lanes from the doors
    for op in ws.openings:
        k = DOORS.get(op.kind)
        if not k:
            continue
        try:
            s = W.opening_spec(ws, op.id)
        except Exception:
            continue
        cx, cy = s["centre"][:2]
        nx, ny = s["inner"][:2]
        for sign in (1.0, -1.0):            # a lane on each side that has a floor (a door between two rooms)
            ax, ay = cx + sign * nx * 0.3, cy + sign * ny * 0.3
            if not any(W._point_in(info.outline, ax, ay) for info in rooms):
                continue
            length = 14.0 * k + 4.0
            bx, by = ax + sign * nx * length, ay + sign * ny * length
            d, t = _seg_dist(gx, gy, ax, ay, bx, by)
            width = max(0.5, s["width"] * 0.35) * (1.0 + 1.2 * t)        # spreads as it goes in
            lane = k * np.exp(-(d / width) ** 2) * (1.0 - 0.6 * t)
            traffic = np.maximum(traffic, lane)
    # dust along the walls: distance to the room outlines
    near = np.full((h, w), 1e9, np.float32)
    for info in rooms:
        o = info.outline
        for i in range(len(o)):
            d, _ = _seg_dist(gx, gy, *o[i - 1], *o[i])
            near = np.minimum(near, d)
    dust = np.exp(-near / 0.45) * (1.0 - 0.7 * traffic)
    # spills: clusters near the walls and the columns, never in a lane's middle
    spots = []
    for info in rooms:
        o = np.asarray(info.outline, float)
        per = sum(math.dist(o[i - 1], o[i]) for i in range(len(o)))
        for _ in range(int(per / 9)):
            i = rng.integers(len(o))
            t = rng.random()
            p = o[i - 1] + t * (o[i] - o[i - 1])
            c = o.mean(axis=0)
            inward = (c - p) / max(np.linalg.norm(c - p), 1e-9)
            spots.append(p + inward * rng.uniform(0.8, 3.0))
        for (x, y, _hgt) in W.column_points(ws, info.room.id):
            if rng.random() < 0.4:
                spots.append(np.array((x, y)) + rng.normal(0, 0.8, 2))
    for p in spots:
        r = rng.uniform(0.3, 1.1)
        spill = np.maximum(spill, np.exp(-((gx - p[0]) ** 2 + (gy - p[1]) ** 2) / r ** 2) * rng.uniform(0.5, 1.0))
    spill *= (1.0 - traffic)
    px = np.stack([np.clip(traffic, 0, 1), np.clip(dust, 0, 1), np.clip(spill, 0, 1)], axis=-1).astype(np.float32)
    return px, (x0, y0), cell
