"""1054h. A distant view for cranes without a light mesh. No scene state or level selection.

Keep each transform, pivot and part identifier on its owner. Only substitute the local
positions and triangles while drawing. The originals still serve picking, measurements,
clash, stills and films. Never put this geometry in the import or project cache.
"""
import numpy as np


def part(vertices, triangles, *, moving=False):
    """For one rigid STEP part or one workshop component. Keep moving rope points and flat plates."""
    if moving or len(triangles) <= 12:
        return vertices, triangles
    x, y, z = vertices.min(axis=0)
    a, b, c = vertices.max(axis=0)
    if x == a or y == b or z == c:
        return vertices, triangles
    corners = np.array([(x, y, z), (a, y, z), (a, b, z), (x, b, z),
                        (x, y, c), (a, y, c), (a, b, c), (x, b, c)], dtype=vertices.dtype)
    faces = np.array([(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7),
                      (0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5),
                      (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)], dtype=np.int32)
    return corners, faces


def workshop(piece):
    """One view mesh per workshop piece. Keep the gaps between legs and between girders."""
    if piece.moves is not None or not piece._m:
        m = piece.mesh
        return m.v, m.t
    positions, faces = [], []
    offset = 0
    for component in piece._m:
        v, t = part(component.v, component.t)
        positions.append(v)
        faces.append(t + offset)
        offset += len(v)
    return np.concatenate(positions), np.concatenate(faces).astype(np.int32, copy=False)
