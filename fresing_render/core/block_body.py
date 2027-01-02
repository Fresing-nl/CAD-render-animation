"""1046a. Editable source solids in metres. Only the outside of their union is dressed.

A side is named by the source block and its first coplanar triangle. The boolean
carries that number through cuts, so a change in bay count or visibility cannot
move an edit onto the next face. Keep the sources, never the boolean result.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import manifold3d as m
import numpy as np

from .building import BuildingError

EPS = 1.e-5


def prism(points, height, base=0., rise=0.):
    """CCW footprint, optional fall from back to front."""
    xy = np.asarray(points, dtype=float)
    n = len(xy)
    if n < 3 or height <= 0 or height + rise <= 0 or np.ptp(xy[:, 1]) < EPS:
        raise BuildingError("Give the block a floor and a top above it.")
    z = (xy[:, 1] - xy[:, 1].min()) / np.ptp(xy[:, 1])
    v = np.column_stack((np.tile(xy, (2, 1)), np.r_[np.zeros(n), height + z * rise] + base))
    t = []
    for i in range(n):
        j = (i + 1) % n
        t.extend([[i, j, j+n], [j+n, i+n, i]])
    for a, b, c in m.triangulate([xy]).tolist():
        t.extend([[a, c, b], [a+n, b+n, c+n]])
    return dict(v=v.tolist(), t=t)


def box(x0, y0, x1, y1, top, base=0., rise=0., radius=0.):
    """The first two clicks in either order. Round the front right corner."""
    a, b = sorted((x0, x1))
    c, d = sorted((y0, y1))
    if min(b-a, d-c, top-base) < .25:
        raise BuildingError("Draw a block at least 25 cm wide, deep and high.")
    if radius > min(b-a, d-c) - .05:
        raise BuildingError("Use a smaller corner radius or draw a wider block.")
    pts = [(a, c)]
    if radius > 0:
        pts += [(b-radius+radius*math.sin(t), c+radius-radius*math.cos(t))
                for t in np.linspace(0, math.pi/2, 9)]
    else:
        pts.append((b, c))
    block = prism(pts + [(b, d), (a, d)], top-base, base, rise)
    if radius > 0:
        block["radius"] = radius
    return block


def _planes(block):
    v = np.array(block["v"], dtype=float)
    t = np.array(block["t"], dtype=np.int64)
    if (v.ndim != 2 or v.shape[1] != 3 or not np.isfinite(v).all() or t.ndim != 2
            or t.shape[1] != 3 or t.min() < 0 or t.max() >= len(v) or len(t) > 20000):
        raise BuildingError("Pick a simple closed mesh with at most 20,000 triangles.")
    p, q, r = v[t].transpose(1, 0, 2)
    normals = np.cross(q-p, r-p)
    size = np.linalg.norm(normals, axis=1)
    if size.min() < 1.e-10:
        raise BuildingError("The mesh has a collapsed face. Pick a clean closed block.")
    normals /= size[:, None]
    # Adjacent triangles only. Two ends in the same plane can be pulled separately.
    edges, ids = {}, np.arange(len(t))
    for k, tri in enumerate(t):
        for a, b in zip(tri, (tri[1], tri[2], tri[0])):
            other = edges.get((b, a))
            edges[a, b] = k
            if other is None or normals[k] @ normals[other] < 1 - 1.e-10:
                continue
            left, right = k, other
            while ids[left] != left:
                left = ids[left]
            while ids[right] != right:
                right = ids[right]
            ids[max(left, right)] = min(left, right)
    while np.any(ids != ids[ids]):
        ids = ids[ids]
    return v, t, normals, ids


@dataclass
class Face:
    key: str
    normal: np.ndarray
    triangles: np.ndarray

    @property
    def points(self):
        return self.triangles.reshape(-1, 3)

    @property
    def centre(self):
        return self.points.mean(0)

    @property
    def area(self):
        a, b, c = self.triangles.transpose(1, 0, 2)
        return np.linalg.norm(np.cross(b-a, c-a), axis=1).sum() / 2


def envelope(blocks):
    if not blocks:
        raise BuildingError("Draw a block or pick one first.")
    solids, sources = [], []
    for i, block in enumerate(blocks):
        v, t, normals, ids = _planes(block)
        mesh = m.Mesh64(v, t.astype(np.uint64), face_id=(ids + len(sources)).astype(np.uint64))
        solid = m.Manifold(mesh)
        if solid.status() != m.Error.NoError or solid.volume() <= EPS:
            raise BuildingError("Pick a closed block with its faces pointing outwards.")
        sources.extend((f"{i}.{j}", normal) for j, normal in enumerate(normals))
        # A STEP assembly can arrive as separate, intersecting shells in one mesh.
        # Keep inward shells with their parent so cavities are not filled.
        parts = solid.decompose()
        solids.extend(parts if all(part.volume() > EPS for part in parts) else [solid])
    whole = m.Manifold.batch_boolean(solids, m.OpType.Add)
    if whole.status() != m.Error.NoError or whole.is_empty():
        raise BuildingError("The blocks cannot be joined here. Move the last side a little.")
    if any(part.bounding_box()[2] > EPS and part.volume() > EPS for part in whole.decompose()):
        raise BuildingError("A block is hanging in the air. Let it touch a roof or the ground.")
    mesh = whole.to_mesh64()
    groups = {}
    for k, tri in zip(mesh.face_id, mesh.tri_verts):
        groups.setdefault(k, []).append(tri)
    return [Face(*sources[k], mesh.vert_properties[groups[k]]) for k in sorted(groups)]


def pull(blocks, key, distance):
    """Move the original side, including any vertices it shares with the roof."""
    i, j = map(int, key.split("."))
    block = blocks[i]
    v, t, normals, ids = _planes(block)
    indices = np.unique(t[ids == j])
    if block.get("radius") and j in (0, 18):
        # The eight facets move together with either tangent wall.
        n = len(v)//2
        indices = np.r_[indices, 1:10, n+1:n+10]
        indices = np.unique(indices)
    v[indices] += normals[j] * distance
    moved = dict(block, v=v.tolist())
    _, _, after, _ = _planes(moved)
    if np.any((normals * after).sum(1) <= 0):
        raise BuildingError("That goes past another side. Pull back a little.")
    result = list(blocks)
    result[i] = moved
    envelope(result)
    return result


def room_block(room, level):
    """Clip the footprint (including any yard) to the Workshop roof in its ridge frame."""
    fr = room._frame
    base = room.level - level
    if not room.holes and room.roof == "flat":
        return prism(room.outline, room.eaves, base)
    # Clip in ridge coordinates. A rotated footprint in world space would leave
    # micron slivers where its bounding edge and the roof meet.
    path = [(v, room.eaves + fr.under(v) - fr.base)
            for v in (room.vmin, *fr.breaks, room.vmax)]
    profile = [(room.vmin, 0), (room.vmax, 0), *reversed(path)]
    u = room.umin - 1
    cap = m.CrossSection([profile]).extrude(room.umax-u+1).transform((
        (0, 0, 1, u), (1, 0, 0, 0), (0, 1, 0, 0)))
    rings = [[room.uv(x, y) for x, y in ring] for ring in [room.outline, *room.holes]]
    footprint = m.CrossSection(rings, m.FillRule.EvenOdd)
    solid = footprint.extrude(max(z for v, z in path)+1) ^ cap
    if room.roof == "hipped":
        for sign, end in ((1, room.umin), (-1, room.umax)):
            slope = sign * fr.tp
            solid = solid.trim_by_plane((slope, 0, -1), (end*slope-room.eaves)/math.hypot(1, slope))
    if solid.is_empty() or solid.status() != m.Error.NoError:
        raise BuildingError("The footprint and roof do not make a closed block.")
    mesh = solid.simplify(1.e-6).transform(((room.ux, room.vx, 0, 0),
                                           (room.uy, room.vy, 0, 0), (0, 0, 1, base))).to_mesh64()
    return dict(v=mesh.vert_properties.tolist(), t=mesh.tri_verts.tolist())
