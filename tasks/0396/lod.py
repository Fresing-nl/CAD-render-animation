"""Study 0396: level of detail to the horizon – does the sea "swim" when its fine zone follows the camera? (NumPy +
matplotlib's triangle interpolation; no Blender.)

    ~/venv/bin/python tasks/0396/lod.py        -> results/lod.json

The sea is frozen in time (North Sea, mix: the 26 long sines; Hs 2.0 m) so ANY change of the drawn surface at a fixed
world point is swimming. Three meshes:
  rings_model  – today: polar rings round the model (never move: no swim, but coarse where the camera is far away);
  rings_camera – the same rings round the camera's ground point, snapped to 0.5 m (the prototype);
  clipmap      – square grids, each level snapped to twice its own spacing (vertices always on the same world points:
                 no swim by construction); where two levels meet, a fine vertex in the middle of a coarse edge leaves a
                 crack unless it is morphed onto that edge (CDLOD) – the crack height is measured.
"""
from __future__ import annotations

import math
import os
import sys

import numpy as np
from matplotlib.tri import LinearTriInterpolator, Triangulation

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402
import presets as P  # noqa: E402
import sea2 as S  # noqa: E402

NEAR = 320.0


def ring_mesh(n=256, near=NEAR):
    rs, r = [], 0.4
    step = 1 + 2 * math.pi / n
    while r < near * 1.6:
        rs.append(r)
        r *= step
    ang = np.linspace(0, 2 * math.pi, n, endpoint=False)
    pts = [np.zeros((1, 2))] + [np.stack([q * np.cos(ang), q * np.sin(ang)], 1) for q in rs]
    return np.concatenate(pts)


def faded_height(x, y, rows, cx, cy):
    """Height with the prototype's fade: a wave fades out from 5 to 8 wavelengths from the mesh centre."""
    r = np.hypot(x - cx, y - cy)
    h = np.zeros_like(x)
    for a, dx, dy, k, ph, om in rows:
        lam = 2 * math.pi / k
        f = np.clip((8 * lam - r) / (3 * lam), 0, 1)
        h += a * np.sin(k * (dx * x + dy * y) + ph) * f
    return h


def surface_at(mesh_xy, centre, rows, probe):
    tri = Triangulation(mesh_xy[:, 0] + centre[0], mesh_xy[:, 1] + centre[1])
    z = faded_height(mesh_xy[:, 0] + centre[0], mesh_xy[:, 1] + centre[1], rows, *centre)
    return LinearTriInterpolator(tri, z)(probe[:, 0], probe[:, 1]).filled(np.nan)


def swim():
    rows = S.sines(P.spec_of("NORTH_SEA"), 28, hi=2.2)
    mesh = ring_mesh()
    out = {}
    rng = np.random.default_rng(1)
    for dist in (10.0, 50.0, 150.0, 300.0):
        ang = rng.uniform(0, 2 * math.pi, 400)
        probe = np.stack([dist * np.cos(ang), dist * np.sin(ang)], 1)
        base = surface_at(mesh, (0.0, 0.0), rows, probe)
        jumps = []
        for step in (0.5, 1.0, 1.5, 2.0):            # the camera moved 2 m: four 0.5 m snaps
            jumps.append(surface_at(mesh, (step, 0.0), rows, probe + 0.0) - base)
        j = np.abs(np.array(jumps))
        exact = faded_height(probe[:, 0], probe[:, 1], rows, 0.0, 0.0)
        out[f"{dist:.0f} m"] = dict(swim_mm_max=round(float(np.nanmax(j)) * 1000, 1),
                                    swim_mm_rms=round(float(np.sqrt(np.nanmean(j ** 2))) * 1000, 2),
                                    mesh_error_mm_rms=round(float(np.sqrt(np.nanmean((base - exact) ** 2))) * 1000, 1),
                                    ring_spacing_m=round(dist * 2 * math.pi / 256, 2))
    return out


def crack():
    """Clipmap without morphing: a fine level's vertex in the middle of a coarse edge (spacing s) vs the coarse edge's
    straight line: the gap the camera could see through (largest over 20,000 edges, every wave the fine level draws)."""
    rows = S.sines(P.spec_of("NORTH_SEA"), 28, hi=2.2)
    out = {}
    rng = np.random.default_rng(2)
    for s in (0.5, 2.0, 8.0):
        x = rng.uniform(0, 2000, 20000)
        y = rng.uniform(0, 2000, 20000)
        keep = [r for r in rows if 2 * math.pi / r[3] >= 4 * s]          # waves the coarse level still draws
        h = lambda xx: S.sines_height(xx, y, 0.0, keep)
        mid = h(x + s / 2)
        line = (h(x) + h(x + s)) / 2
        out[f"coarse spacing {s} m"] = round(float(np.abs(mid - line).max()) * 1000, 1)
    return out


if __name__ == "__main__":
    data = dict(sea="NORTH_SEA (mix: the long sines, Hs 2.0 m), frozen in time", swim_rings_camera=swim(),
                crack_mm_clipmap_without_morph=crack(),
                note="swim = change of the drawn surface at a fixed world point when the camera's mesh moves by "
                     "0.5 m snaps (2 m in all); mesh error = drawn surface vs the exact faded sea")
    print(data)
    common.save("lod", data)
