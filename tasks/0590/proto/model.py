"""Study 0590 prototype – read the importer's cache (tree.json + meshes.npz) as a FLAT part list.

Not app code: a study prototype (tasks/0590). NumPy only, like Blender's Python.

``load(folder)`` gives a ``Model``: the placed parts (uid, name, mesh, world matrix in mm) and, per unique mesh, the
face descriptors the finder needs:

* planes – CAD faces whose triangles all face one way: normal, offset, area, their triangles;
* rounds – CAD faces the reader gave an axis (``axes`` / ``axis_faces``): axis, radius measured from the vertices,
  hole (-1) or shaft (+1) from the vertex normals, extent along the axis, area.

The assembly tree is kept only in ``Model.tree`` (for the truth and the scores) – the finder never reads it.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field

import numpy as np


@dataclass
class Planes:
    n: np.ndarray        # (k, 3) unit normals, out of the material
    d: np.ndarray        # (k,) offsets: n . x = d on the face
    area: np.ndarray     # (k,) mm²
    lo: np.ndarray       # (k,) first triangle
    hi: np.ndarray       # (k,) one past the last


@dataclass
class Rounds:
    o: np.ndarray        # (k, 3) a point on the axis
    d: np.ndarray        # (k, 3) unit direction
    r: np.ndarray        # (k,) radius, mm
    sense: np.ndarray    # (k,) +1 shaft (normals out), -1 hole (normals in)
    t0: np.ndarray       # (k,) extent along d from o
    t1: np.ndarray
    area: np.ndarray


@dataclass
class Mesh:
    pos: np.ndarray      # (m, 3) mm, part coordinates
    tri: np.ndarray      # (t, 3)
    planes: Planes
    rounds: Rounds
    volume: float        # mm³ (signed sum; abs)
    bbox: np.ndarray     # (2, 3) mm


@dataclass
class Part:
    i: int
    uid: str
    name: str
    mesh: int
    M: np.ndarray        # 4x4 world, mm


@dataclass
class Model:
    name: str
    parts: list[Part]
    meshes: list[Mesh]
    tree: list[dict] = field(default_factory=list)     # the reader's nodes (only for truth and scores)
    read_s: float = 0.0


def _faces(pos, nrm, tri, starts, axes, axis_faces):
    v0, v1, v2 = pos[tri[:, 0]], pos[tri[:, 1]], pos[tri[:, 2]]
    cr = np.cross(v1 - v0, v2 - v0)
    ar = 0.5 * np.linalg.norm(cr, axis=1)
    tn = cr / np.maximum(2 * ar, 1e-12)[:, None]
    round_at = {}
    for k in range(0, len(axis_faces), 3):
        round_at[int(axis_faces[k])] = (int(axis_faces[k + 1]), int(axis_faces[k + 2]))
    P = {"n": [], "d": [], "area": [], "lo": [], "hi": []}
    R = {"o": [], "d": [], "r": [], "sense": [], "t0": [], "t1": [], "area": []}
    if starts is None:
        starts = np.array([0, len(tri)])
    for f in range(len(starts) - 1):
        lo, hi = int(starts[f]), int(starts[f + 1])
        if hi <= lo:
            continue
        a = ar[lo:hi]
        A = float(a.sum())
        if A <= 1e-9:
            continue
        hit = round_at.get(lo)
        if hit is not None and hit[0] == hi - lo:
            ax = axes[hit[1]]
            o = np.array(ax[0:3], float) * 1000.0
            d = np.array(ax[3:6], float)
            d /= np.linalg.norm(d)
            vi = np.unique(tri[lo:hi].reshape(-1))
            p = pos[vi] - o
            t = p @ d
            rad = p - t[:, None] * d
            rl = np.linalg.norm(rad, axis=1)
            ok = rl > 1e-6
            if not ok.any():
                continue
            r = float(np.median(rl[ok]))
            s = float(np.mean(np.einsum("ij,ij->i", nrm[vi][ok], rad[ok] / rl[ok, None])))
            # a round face whose vertex normals do not point radially (a cone, a torus end) still counts by sign
            R["o"].append(o); R["d"].append(d); R["r"].append(r); R["sense"].append(1.0 if s >= 0 else -1.0)
            R["t0"].append(float(t.min())); R["t1"].append(float(t.max())); R["area"].append(A)
            continue
        n = (tn[lo:hi] * a[:, None]).sum(0)
        ln = np.linalg.norm(n)
        if ln < 1e-9:
            continue
        n /= ln
        if np.min(tn[lo:hi] @ n) < 0.9998:      # not flat
            continue
        cen = ((v0[lo:hi] + v1[lo:hi] + v2[lo:hi]) / 3.0 * a[:, None]).sum(0) / A
        P["n"].append(n); P["d"].append(float(n @ cen)); P["area"].append(A); P["lo"].append(lo); P["hi"].append(hi)
    planes = Planes(np.array(P["n"]).reshape(-1, 3), np.array(P["d"]), np.array(P["area"]),
                    np.array(P["lo"], int), np.array(P["hi"], int))
    rounds = Rounds(np.array(R["o"]).reshape(-1, 3), np.array(R["d"]).reshape(-1, 3), np.array(R["r"]),
                    np.array(R["sense"]), np.array(R["t0"]), np.array(R["t1"]), np.array(R["area"]))
    vol = abs(float(np.einsum("ij,ij->i", v0, np.cross(v1, v2)).sum()) / 6.0)
    return planes, rounds, vol


def load(folder: str, name: str = "") -> Model:
    import time
    t0 = time.perf_counter()
    with open(os.path.join(folder, "tree.json"), encoding="utf-8") as fh:
        info = json.load(fh)
    arr = np.load(os.path.join(folder, "meshes.npz"))
    meshes = []
    for mid, meta in enumerate(info["meshes"]):
        if f"p{mid}" not in arr:
            meshes.append(None)
            continue
        pos = arr[f"p{mid}"].astype(np.float64) * 1000.0
        nrm = arr[f"n{mid}"].astype(np.float64)
        tri = arr[f"t{mid}"].astype(np.int64)
        starts = arr[f"f{mid}"] if f"f{mid}" in arr else None
        planes, rounds, vol = _faces(pos, nrm, tri, starts, meta.get("axes") or [], meta.get("axis_faces") or [])
        meshes.append(Mesh(pos, tri, planes, rounds, vol, np.array([pos.min(0), pos.max(0)])))
    nodes = info["nodes"]
    world = [None] * len(nodes)
    parts = []
    for i, n in enumerate(nodes):
        L = np.array(n["matrix"], float) if n.get("matrix") is not None else np.eye(4)
        L[:3, 3] *= 1000.0
        world[i] = L if n["parent"] < 0 else world[n["parent"]] @ L
        if n["kind"] == "part" and n.get("mesh", -1) >= 0 and meshes[n["mesh"]] is not None:
            parts.append(Part(len(parts), n["uid"], n["name"], n["mesh"], world[i]))
    return Model(name or os.path.basename(folder.rstrip("/")), parts, meshes, nodes, time.perf_counter() - t0)
