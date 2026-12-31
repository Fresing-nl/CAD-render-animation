"""A crane's reeved hoist rope on the web 3D page (task 0613c), no Blender: the numbers and the page's twin.

Each run of points rides on a page part carried by the same joint as its hook. With moving contacts
(1023j), the last node tracks the winding. The leading points are placeholders replaced at each pose
using the wheels (carrier index, point count, local centre, signed radius in m, lane in m), the head's
local axis and outward direction. The falls, older ropes and slings use their hook points directly.

An entry: ``{"r": radius m, "sides": n, "color": [r, g, b] linear, "metal", "rough", "nodes": [glTF node ids],
"runs": [[index into nodes, number of points], …] along the line, "p": [x, y, z, x, …]}``. ``points`` gives the line in
the coordinates of the parts' parent (Blender's world, m) – the same sum as the page's.
"""

from __future__ import annotations

import numpy as np

DIGITS = 5                   # decimals of a coordinate: 0.01 mm where the part's scale is 1


def digits(scale: float) -> int:
    """Decimals that keep 0.01 mm in the world in the coordinates of a part of this scale (``scale`` = metres in the
    world per unit of the part: a part drawn in mm has 0.001 and needs fewer)."""
    if not scale > 0.0:
        return DIGITS
    return max(0, DIGITS + int(np.ceil(np.log10(scale) - 1e-9)))


def entry(world, group, nodes: list, places, radius: float, sides: int, color, metal: float, rough: float) -> dict:
    """The page's entry of one rope: ``world`` (n, 3) its points (m) at the file's pose in order, ``group`` (n,) each
    point's index into ``nodes`` (glTF node ids), ``places`` (len(nodes), 4, 4) those parts' places in the file."""
    world = np.asarray(world, np.float64)
    group = [int(g) for g in group]
    places = np.asarray(places, np.float64)
    inv = np.linalg.inv(places)
    nd = [digits(float(np.cbrt(abs(np.linalg.det(m[:3, :3]))))) for m in places]
    runs: list = []
    flat: list = []
    for w, g in zip(world, group):
        if runs and runs[-1][0] == g:
            runs[-1][1] += 1
        else:
            runs.append([g, 1])
        flat += [round(float(v), nd[g]) + 0.0 for v in inv[g][:3, :3] @ w + inv[g][:3, 3]]
    return {"r": round(float(radius), 6), "sides": int(sides), "color": [round(float(c), 4) for c in color[:3]],
            "metal": round(float(metal), 3), "rough": round(float(rough), 3), "nodes": [int(n) for n in nodes],
            "runs": runs, "p": flat}


def points(e: dict, places) -> np.ndarray:
    """(n, 3): the rope's line (m) with its parts at ``places`` (len(e["nodes"]), 4, 4) – fr_page.js ``updateRope``."""
    places = np.asarray(places, np.float64)
    p = np.asarray(e["p"], np.float64).reshape(-1, 3)
    at = np.repeat([r[0] for r in e["runs"]], [r[1] for r in e["runs"]])
    m = places[at]
    line = np.einsum("nij,nj->ni", m[:, :3, :3], p) + m[:, :3, 3]
    if "wheels" in e:
        _lead(e, places, line)
    return line


def _lead(e, places, line):
    """Moving contacts from drum to first fall. See lifting_reeve._lead and fr_page.js ropeLead."""
    wheels = e["wheels"]
    head = places[wheels[-1][0], :3, :3]

    def unit(v):
        return v / np.linalg.norm(v)

    x, axis = (unit(head @ e[k]) for k in ("plumb", "axis"))
    z = unit(np.cross(x, axis))
    centres = np.array([places[g, :3] @ [*c, 1] for g, _, c, _, _ in wheels])
    radii = np.array([w[3] for w in wheels])
    radii[0] = max(radii[0], np.linalg.norm(places[-1, :3, 0]) - e["r"])
    delta = np.diff(centres, axis=0)
    dx, dz = delta @ x, delta @ z
    cosine = -np.diff(radii) / np.hypot(dx, dz)
    angles = np.r_[np.arctan2(dz, dx) + np.arccos(np.clip(cosine, -1, 1)), 0.]
    first = 0
    for i, (_, count, _, _, lane) in enumerate(wheels):
        sweep = angles[i-1] - angles[i] if i else 0.
        a = angles[i] + np.linspace(np.arctan2(np.sin(sweep), np.cos(sweep)), 0., count)
        offset = np.outer(np.cos(a), x) + np.outer(np.sin(a), z)
        line[first:first+count] = centres[i] + lane * axis + radii[i] * offset
        first += count
