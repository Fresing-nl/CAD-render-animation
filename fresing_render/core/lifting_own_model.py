"""The model of an own piece of lifting gear as a file beside its library item (task 0606, owner's answer Q2).

"Save to my library" writes ``<name>.glb`` beside ``<name>.json``: the item's parts as ONE mesh in the item's own frame
(under the middle of its top points, halfway up, z up – the frame of the item's file, ``lifting_own.origin``), plus the
round faces the window lights and clicks (``extras.fresing_own_gear``: each round face's axis and which triangles
lie on it). "Edit…" reads it back, so a gear made from parts of a project (no STEP file) opens again with its holes.

Plain glTF 2.0 (a viewer shows it upright): Blender's (x, y, z) is written as glTF's (x, z, -y). No Blender here.
"""

from __future__ import annotations

import struct

import numpy as np

from . import web3d

KEY = "fresing_own_gear"
VERSION = 1


def _to_gltf(p: np.ndarray) -> np.ndarray:
    p = np.asarray(p, np.float32).reshape(-1, 3)
    return np.stack([p[:, 0], p[:, 2], -p[:, 1]], axis=1)


def _from_gltf(p: np.ndarray) -> np.ndarray:
    p = np.asarray(p, np.float32).reshape(-1, 3)
    return np.stack([p[:, 0], -p[:, 2], p[:, 1]], axis=1)


def runs(tri_axis) -> np.ndarray:
    """(first triangle, count, axis) of every run of triangles on one round face (``tri_axis``: the round face of
    each triangle, -1 = none) – the importer's ``fr_axis_faces`` layout."""
    a = np.asarray(tri_axis, np.int64).ravel()
    if not len(a):
        return np.zeros((0, 3), np.int64)
    cut = np.flatnonzero(np.diff(a)) + 1
    starts = np.concatenate([[0], cut])
    ends = np.concatenate([cut, [len(a)]])
    out = [(s, e - s, a[s]) for s, e in zip(starts, ends) if a[s] >= 0]
    return np.array(out, np.int64).reshape(-1, 3)


def tri_axis_of(n_tris: int, axis_faces) -> np.ndarray:
    """The round face of each triangle from (first, count, axis) rows (-1 = none)."""
    out = np.full(int(n_tris), -1, np.int64)
    for start, count, ai in np.asarray(axis_faces, np.int64).reshape(-1, 3):
        if start >= 0 and count > 0:
            out[int(start):int(start) + int(count)] = int(ai)
    return out


def write_glb(points, triangles, axes=None, axis_faces=None, name: str = "Lifting gear") -> bytes:
    """The model as a ``.glb``: ``points`` (n, 3) m, ``triangles`` (m, 3), ``axes`` (k, 7) = origin, direction,
    radius (m) in the same frame, ``axis_faces`` (r, 3) = first triangle, count, axis."""
    P = np.asarray(points, np.float32).reshape(-1, 3)
    T = np.asarray(triangles, np.int64).reshape(-1, 3)
    if len(T) and (T.min() < 0 or T.max() >= len(P)):
        raise ValueError("a triangle names a point that is not there")
    g = web3d.Gltf()
    pos = g.accessor(_to_gltf(P), "VEC3", web3d.FLOAT, target=web3d.ARRAY_BUFFER, minmax=True)
    idx = g.accessor(T.astype(np.uint32).ravel(), "SCALAR", web3d.UINT, target=web3d.ELEMENT_ARRAY_BUFFER)
    ax = np.asarray(axes if axes is not None else np.zeros((0, 7)), float).reshape(-1, 7)
    af = np.asarray(axis_faces if axis_faces is not None else np.zeros((0, 3)), np.int64).reshape(-1, 3)
    extras = {KEY: {"version": VERSION, "frame": "blender z up, m",
                    "axes": [[round(float(v), 6) for v in row] for row in ax],
                    "axis_faces": [[int(v) for v in row] for row in af]}}
    g.doc["meshes"].append({"name": str(name), "primitives": [{"attributes": {"POSITION": pos}, "indices": idx,
                                                                 "mode": 4}], "extras": extras})
    g.node({"name": str(name), "mesh": 0})
    return g.glb()


def read_glb(data: bytes) -> dict:
    """``write_glb``'s file back: {'points', 'triangles', 'axes', 'axis_faces'} (Blender's frame). ValueError when it is
    not such a file (also one cut short, or a model from another program with no points)."""
    try:
        return _read_glb(data)
    except ValueError:
        raise
    except (KeyError, IndexError, TypeError, AttributeError, struct.error) as exc:
        raise ValueError(f"the file is not a model this app wrote ({type(exc).__name__})") from None


def _read_glb(data: bytes) -> dict:
    doc, binary = web3d.read_glb(bytes(data or b""))
    meshes = doc.get("meshes") or []
    if not meshes or not meshes[0].get("primitives"):
        raise ValueError("the file holds no model")
    prim = meshes[0]["primitives"][0]
    P = _from_gltf(web3d.accessor_array(doc, binary, prim["attributes"]["POSITION"]))
    if "indices" in prim:
        T = web3d.accessor_array(doc, binary, prim["indices"]).astype(np.int64).reshape(-1, 3)
    else:
        T = np.arange(len(P), dtype=np.int64).reshape(-1, 3)
    if len(T) and (T.min() < 0 or T.max() >= len(P)):
        raise ValueError("a triangle names a point that is not there")
    ex = (meshes[0].get("extras") or {}).get(KEY) or {}
    try:
        ax = np.asarray(ex.get("axes") or [], float).reshape(-1, 7)
        af = np.asarray(ex.get("axis_faces") or [], np.int64).reshape(-1, 3)
    except (TypeError, ValueError):
        ax, af = np.zeros((0, 7)), np.zeros((0, 3), np.int64)
    if len(af) and (af[:, 2].max() >= len(ax) or af.min() < 0 or (af[:, 0] + af[:, 1]).max() > len(T)):
        af = np.zeros((0, 3), np.int64)                     # a damaged list of round faces: the model alone
    return {"points": P.astype(np.float32), "triangles": T, "axes": ax, "axis_faces": af}
