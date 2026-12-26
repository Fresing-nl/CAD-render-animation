"""Parts hidden inside others (task 0341): the app's confirmation of the reader's candidates, with rays.

The STEP reader lists *candidates* (``core/hidden_inside.py``: no outside air reaches them in a grid of the model,
``tree.json`` ``hidden_candidates``). A grid closes gaps narrower than its cells (14 cm on an 11,000-part topside), so
each candidate is checked here before it is left out: from points on its surface, rays go out in many directions
against every triangle of the model (Blender's BVH tree, on the main thread). A candidate one view reaches is kept.

The points are spread over the candidate's whole surface (``surface_points``: a sixteenth of its size apart). A
*view* is a fat ray: the ray and four rays beside it (``width`` apart: 2 mm, or 1/4000 of the model's size when that
is more – 9 mm on the topside) all leave the model without touching a triangle. A bolt seen only along its own axis
through the 1 mm clearance round its shank is not "seen"; a gap of a centimetre or so is. Each point tries
``DIRECTIONS`` directions turned at random (the same turn every time for the same part), so the parts' points together
look in thousands of directions.

The result goes into the stored import (``left_out`` rows with reason "hidden", ``hidden_checked``), so a second build
from the same import (Import again) leaves out the same parts without checking again; ``build`` skips them.
"""

from __future__ import annotations

import json
import os
import time
import zlib

import numpy as np

CHECKED = "hidden_checked"
DIRECTIONS = 64
MAX_POINTS = 1500                 # points on a candidate's surface, spread over all of it (``surface_points``)
MIN_WIDTH = 0.002                 # m: a view is at least this wide
WIDTH_SHARE = 1.0 / 4000.0        # … or this share of the model's size
TRIANGLE_BUDGET = 25_000_000      # placed triangles: a bigger model keeps every part (the tree would not fit)


def _directions(n: int) -> np.ndarray:
    """``n`` directions spread evenly over the sphere (a Fibonacci sphere)."""
    i = np.arange(n) + 0.5
    phi = np.arccos(1 - 2 * i / n)
    th = np.pi * (1 + 5 ** 0.5) * i
    return np.stack([np.cos(th) * np.sin(phi), np.sin(th) * np.sin(phi), np.cos(phi)], axis=1)


def _turn(rng) -> np.ndarray:
    """A random rotation matrix."""
    q = rng.normal(size=4)
    w, x, y, z = q / np.linalg.norm(q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def _sides(d: np.ndarray) -> np.ndarray:
    """Two unit vectors square to each direction (n, 2, 3)."""
    a = np.where(np.abs(d[:, :1]) < 0.9, np.array([[1.0, 0, 0]]), np.array([[0, 1.0, 0]]))
    u = np.cross(d, a)
    u /= np.linalg.norm(u, axis=1)[:, None]
    v = np.cross(d, u)
    return np.stack([u, v], axis=1)


def _world(nodes: list) -> list:
    out: list = []
    for n in nodes:
        m = np.array(n.get("matrix") or np.eye(4), dtype=np.float64).reshape(4, 4)
        out.append(m if n["parent"] < 0 else out[n["parent"]] @ m)
    return out


def _write(cache_dir: str, info: dict) -> None:
    path = os.path.join(cache_dir, "tree.json")
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(info, fh)
    os.replace(tmp, path)


def surface_points(w: np.ndarray, t: np.ndarray, width: float) -> np.ndarray:
    """Points spread over a part's whole surface (review of task 0341: corners and triangle middles alone never looked
    from the middle of a big face, and a panel seen through a window was left out): no further apart than a sixteenth
    of the part's size, never closer than 4 view widths; at most ``MAX_POINTS`` (spread evenly)."""
    from ..core.hidden_inside import _mesh_samples
    size = float(np.max(w.max(axis=0) - w.min(axis=0))) if len(w) else 0.0
    step = max(size / 16.0, 4.0 * width)
    pts = _mesh_samples(w, t, step)
    if len(pts) > MAX_POINTS:
        pts = pts[np.linspace(0, len(pts) - 1, MAX_POINTS).astype(np.int64)]
    return pts


def visible(bvh, points: np.ndarray, width: float, seed: int, directions: int = DIRECTIONS, own=(0, 0)) -> bool:
    """Does a view reach any of ``points`` (fat rays, see the module's text)? ``own``: the candidate's own triangles
    (first, end) – a side ray that starts beside a slanted face may start behind it and hit the part itself: it goes
    on through the part (review of task 0341). The rays are worked out in NumPy and handed to the tree as plain
    tuples (a ``Vector`` per ray cost more than the ray)."""
    rng = np.random.default_rng(seed)
    base = _directions(directions)
    cast = bvh.ray_cast
    first, end = own

    def clear(o, d) -> bool:
        for _ in range(8):
            hit = cast(o, d)
            if hit[0] is None:
                return True
            if not first <= hit[2] < end:
                return False
            p = hit[0]
            o = (p[0] + d[0] * 1e-4, p[1] + d[1] * 1e-4, p[2] + d[2] * 1e-4)
        return False

    for p in points:
        dirs = base @ _turn(rng).T
        origins = (p + dirs * 2e-4).tolist()
        dl = dirs.tolist()
        for o, d in zip(origins, dl):
            if cast(o, d)[0] is not None:
                continue
            u, v = _sides(np.array([d]))[0] * width
            if all(clear((o[0] + e[0], o[1] + e[1], o[2] + e[2]), d) for e in (u, -u, v, -v)):
                return True
    return False


def confirm(cache_dir: str, progress=None) -> dict:
    """Check the candidates of a stored import read with "Leave out parts hidden inside others" (once: the result is
    stored). Returns the numbers ({} when there was nothing to do)."""
    path = os.path.join(cache_dir, "tree.json")
    try:
        with open(path, encoding="utf-8") as fh:
            info = json.load(fh)
    except (OSError, ValueError):
        return {}
    if not (info.get("leave") or {}).get("hidden") or info.get(CHECKED):
        return {}
    t0 = time.perf_counter()
    cands = list(info.get("hidden_candidates") or [])
    stats = info.setdefault("stats", {})
    hidden: list = []
    note = ""
    if cands:
        try:
            hidden, note = _check(cache_dir, info, set(cands), progress)
        except (MemoryError, RuntimeError, ValueError, OSError) as exc:     # never stop an import over it: keep all
            hidden, note = [], f"could not be checked ({exc or type(exc).__name__}): every part kept"
    rows = [{"uid": uid, "name": name, "reason": "hidden"} for uid, name in hidden]
    info["left_out"] = list(info.get("left_out") or []) + rows
    info[CHECKED] = True
    stats["parts_hidden"] = len(rows)
    stats["seconds_hidden_rays"] = round(time.perf_counter() - t0, 2)
    if note:
        info["hidden_note"] = note
    try:
        _write(cache_dir, info)
    except OSError as exc:                     # a read-only cache: the build still leaves them out this once
        print("Fresing Render: hidden-inside result not stored:", exc)
    return {"candidates": len(cands), "hidden": len(rows), "seconds": stats["seconds_hidden_rays"], "note": note}


def _check(cache_dir: str, info: dict, cands: set, progress=None) -> tuple:
    import bpy  # noqa: F401  (mathutils comes with bpy)
    from mathutils.bvhtree import BVHTree
    nodes = info.get("nodes") or []
    meta = info.get("meshes") or []
    total = sum(int(meta[n["mesh"]].get("tris") or 0) for n in nodes
                if n.get("kind") == "part" and isinstance(n.get("mesh"), int) and 0 <= n["mesh"] < len(meta))
    if total > TRIANGLE_BUDGET:
        return [], f"too big to look inside ({total / 1e6:.0f} M triangles): every part kept"
    world = _world(nodes)
    arrays = np.load(os.path.join(cache_dir, "meshes.npz"))
    verts, tris, mine = [], [], {}
    off = t_off = 0
    lo, hi = np.full(3, np.inf), np.full(3, -np.inf)
    with arrays:
        names = set(arrays.files)
        for i, n in enumerate(nodes):
            mid = n.get("mesh", -1)
            if n.get("kind") != "part" or not isinstance(mid, int) or f"p{mid}" not in names:
                continue
            p = np.asarray(arrays[f"p{mid}"], dtype=np.float64)
            t = np.asarray(arrays[f"t{mid}"], dtype=np.int64)
            w = p @ world[i][:3, :3].T + world[i][:3, 3]
            if len(w):
                lo, hi = np.minimum(lo, w.min(axis=0)), np.maximum(hi, w.max(axis=0))
            verts.append(w)
            tris.append(t + off)
            off += len(w)
            if n["uid"] in cands and len(t):
                mine[n["uid"]] = (n.get("name", ""), (w, t), (t_off, t_off + len(t)))
            t_off += len(t)
    if not verts or not mine:
        return [], ""
    if progress:
        progress("Checking parts hidden inside others")
    bvh = BVHTree.FromPolygons(np.concatenate(verts).tolist(), np.concatenate(tris).tolist(), all_triangles=True)
    del verts, tris
    width = max(MIN_WIDTH, float(np.max(hi - lo)) * WIDTH_SHARE)
    hidden = []
    for uid in sorted(mine):
        name, (w, t), own = mine[uid]
        pts = surface_points(w, t, width)
        if not visible(bvh, pts, width, zlib.crc32(uid.encode("utf-8")), own=own):
            hidden.append((uid, name))
    return hidden, ""


def hidden_uids(info: dict) -> set:
    """The parts a stored import leaves out as hidden inside others (confirmed)."""
    return {r.get("uid", "") for r in info.get("left_out") or [] if r.get("reason") == "hidden"}
