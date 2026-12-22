"""A crane's reeved hoist rope on the web 3D page (task 0613c), no Blender: the numbers and the page's twin.

The app draws the rope (task 0232, ``blender/lifting_rope.py``) as one line whose points belong to three groups –
drum, boom head, hook block –, each moved rigidly by one joint. The page gets the same line: ``ST.ropes`` holds one
entry per rope, every point in the coordinates of a **part of the page that rides on the same joint** (the head and
block sheaves; for the drum's point a part of the superstructure). Wherever the sliders (lead motions), the animation
or the Film put those parts, the page joins the points again and draws a tube along them (fr_page.js ``setupRopes``) –
the falls get longer and shorter as in the app, with no clip and no key of the rope's own in the file.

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
    return np.einsum("nij,nj->ni", m[:, :3, :3], p) + m[:, :3, 3]
