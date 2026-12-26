"""A roller door's curtain and a sectional door's panels on the web 3D page (task 0736) – no Blender here.

In the app Geometry Nodes bend them from the door's joint (``workshop_doors.curtain_point`` / ``panel_place``). The
file holds their shape at the frame shown (right in every viewer); beside it each point carries where it stands when
the door is SHUT (``rest_points``: metres across the curtain, up from the sill, the panel's lower edge) and the page
(``web/fr_doors.js``) works out its place from how far the door is open – the same formula, whatever moves the joint:
a slider, the animation, the Film. That costs 12 bytes a point and no keys (panels as parts of their own: keys for
every panel; a curtain of rigid slats: some hundred parts, and never round on the roll).

``places`` is the page's twin in Python (tests compare it, a real browser and Blender).
"""

from __future__ import annotations

import math

import numpy as np

from . import workshop_doors as D

ATTRIBUTE = "_FR_DOOR"               # per point: (w across, m up from the sill when shut, the panel's lower edge s0)
# "fall": an overhead crane's hoist rope – its lower ends (s0 = 1) go down with the hoist joint, and lean with it when the
# load swings (task 0803c: ``lean``)
# "feed": a crane's trailing cable and its carriers (task 0831a) – every point as drawn at the frame shown, moved ``t`` (the
# attribute's first number) of the joint's way along; the second: how far down its loop it hangs (0 at a carrier, 1 lowest)
KEYS = {"feed": ("n", "long", "cable", "sag"), "fall": ("short",), "roll": ("guide", "core", "layer", "axle_y", "axle_z"), "panels": ("rise", "radius", "pitch")}


def rest_points(kind: str, co: np.ndarray, s0: np.ndarray | None) -> np.ndarray:
    """``ATTRIBUTE`` of points ``co`` (n, 3) of the shut door's own mesh (y across, z up from the sill)."""
    co = np.asarray(co, np.float32)
    low = np.zeros(len(co), np.float32) if s0 is None or kind == "roll" else np.asarray(s0, np.float32)
    return np.column_stack([co[:, 1], co[:, 2], low]).astype(np.float32)


def frame(kind: str, m: float, s0: float, lift: float, n: dict) -> tuple:
    """(y, z, dy, dz) of the row that stands ``m`` up when shut: its middle and its direction upwards; a point ``w``
    across it lies at (y + w dz, z - w dy)."""
    if kind == "fall":
        return 0.0, m - s0 * (lift + n["short"]), 0.0, 1.0
    if kind == "roll":
        y, z = D.curtain_point(m, 0.0, lift, n)
        y1, z1 = D.curtain_point(m, 0.01, lift, n)
        dz, dy = (y1 - y) / 0.01, -(z1 - z) / 0.01
        ln = math.hypot(dy, dz)
        return y, z, dy / ln, dz / ln
    (y, z), (dy, dz) = D.panel_place(s0, lift, n["pitch"], n["rise"], n["radius"])
    return y + (m - s0) * dy, z + (m - s0) * dz, dy, dz


def places(kind: str, rest: np.ndarray, lift: float, n: dict) -> np.ndarray:
    """(y, z) of every point (n, 2) with the door ``lift`` metres open."""
    out = np.empty((len(rest), 2))
    rows: dict = {}
    for i, (w, m, s0) in enumerate(np.asarray(rest, np.float64)):
        if (m, s0) not in rows:
            rows[(m, s0)] = frame(kind, m, s0, lift, n)
        y, z, dy, dz = rows[(m, s0)]
        out[i] = y + w * dz, z - w * dy
    return out


def sag(spec: dict, lift: float) -> float:
    """How deep the loops of a trailing cable hang (``workshop_crane_light.feed_points``) with its joint at ``lift``."""
    w = (spec["long"] + lift) / spec["n"]
    return spec["sag"] * math.sqrt(max(spec["cable"] ** 2 - w * w, 0.0))


def lift_of(spec: dict, at) -> float:
    """How far the door is open with its ``lift`` node at ``at`` (the file's coordinates)."""
    return spec["lift"] + float(np.dot(np.subtract(at, spec["p0"]), spec["ax"]))


def _turn(q) -> np.ndarray:
    """The 3 x 3 matrix of a quaternion (w, x, y, z)."""
    w, x, y, z = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)],
                     [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)],
                     [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])


def lean(spec: dict, rope, joint) -> np.ndarray:
    """The turn (3 x 3, in the rope's own coordinates) by which the hook leans: what the joint's node has turned on the
    rope's since it hung straight. ``rope`` / ``joint``: their 4 x 4 places now."""
    a, b = (np.asarray(m, np.float64)[:3, :3] for m in (rope, joint))
    return (a / np.linalg.norm(a, axis=0)).T @ (b / np.linalg.norm(b, axis=0)) @ _turn(spec["q"]).T


def page_points(doc: dict, binary: bytes, node: int, matrices: dict, k: int = 0) -> np.ndarray:
    """What the page draws of door node ``node`` (world metres, z up; the points in the file's order, all its looks'
    points shared): ``matrices`` {node: its 4 x 4 place now} of the door and of its joint's node."""
    from . import web3d as w3
    nd = doc["nodes"][node]
    spec = nd["extras"]["bend"]
    off, scale, holder = np.zeros(3), 1.0, nd
    if "mesh" not in nd:
        holder = doc["nodes"][nd["children"][0]]
        off, scale = np.asarray(holder.get("translation", [0, 0, 0]), float), float(holder.get("scale", [1.0])[0])
    a = doc["meshes"][holder["mesh"]]["primitives"][k]["attributes"]
    pos = w3.accessor_array(doc, binary, a["POSITION"]).astype(np.float64) * scale + off
    rest = w3.accessor_array(doc, binary, a[ATTRIBUTE])
    M = np.asarray(matrices[node], np.float64)
    if spec["k"] == "feed":
        way = np.asarray(spec["way"])
        at = (np.linalg.inv(M) @ np.asarray(matrices[spec["node"]])[:, 3])[:3]
        lift = spec["lift"] + float((at - spec["p0"]) @ way)
        pos = pos + way * (lift - spec["lift"]) * rest[:, :1]
        if spec["n"]:
            pos[:, 2] -= (sag(spec, lift) - sag(spec, spec["lift"])) * rest[:, 1]
        return pos @ M[:3, :3].T + M[:3, 3]
    lift = lift_of(spec, np.asarray(matrices[spec["node"]])[:3, 3])
    if "q" in spec:                       # a rope that leans with its hook: as long as it is, about its top
        Q, dn, piv = lean(spec, M, matrices[spec["node"]]), np.asarray(spec["dn"]), np.asarray(spec["piv"])
        lift = (lift + spec["top"]) / float(Q @ dn @ dn) - spec["top"]
    pos[:, 1:] = places(spec["k"], rest, lift, spec)
    if "q" in spec:
        low = rest[:, 2] > 0.5
        pos[low] = (pos[low] - piv) @ Q.T + piv
    return pos @ M[:3, :3].T + M[:3, 3]
