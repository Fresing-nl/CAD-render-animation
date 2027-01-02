"""1055a – bounded, display-only boxes, largest first. No influence on the final model."""
from __future__ import annotations

import os
import re
from collections import defaultdict

import numpy as np

MAX_BOXES = 2500
_CORNERS = np.array([[x, y, z] for x in (0, 1) for y in (0, 1) for z in (0, 1)])
_COORD = rb"\('',\s*\(([-+0-9.E,\s]+)\)\s*\);"
_VERTEX = re.compile(rb"VERTEX_POINT\('',#\d+\);\s*#\d+ = CARTESIAN_POINT" + _COORD)
_AXIS = re.compile(rb"#(\d+) = AXIS2_PLACEMENT_3D[^;]+;\s*#\d+ = CARTESIAN_POINT" + _COORD
                   + rb"\s*#\d+ = DIRECTION" + _COORD + rb"\s*#\d+ = DIRECTION" + _COORD)
_LINK = re.compile(rb" REPRESENTATION_RELATIONSHIP\('',\s*'',\s*#(\d+),\s*#(\d+)\)\s*"
                   rb"REPRESENTATION_RELATIONSHIP_WITH_TRANSFORMATION\(#\d+\)\s*"
                   rb"SHAPE_REPRESENTATION_RELATIONSHIP\(\) \);\s*#\d+ = "
                   rb"ITEM_DEFINED_TRANSFORMATION\('',\s*'',\s*#11,\s*#(\d+)\);")


def largest(parts):
    """World corners of the biggest visible boxes by surface area, in metres."""
    ranked = []
    for bounds, matrix in parts:
        if bounds is None:
            continue
        lo, hi = bounds
        a, b, c = hi - lo
        area = a * b + a * c + b * c
        if area > 0 and np.isfinite(area):
            ranked.append((area, bounds, matrix))
    # Equal-sized screws can fill the whole budget in the first few rows.
    # Interleave the occurrences before the stable sort to cover the assembly.
    stride = max(1, (len(ranked) + MAX_BOXES - 1) // MAX_BOXES)
    ranked = [row for start in range(stride) for row in ranked[start::stride]]
    ranked.sort(key=lambda r: -r[0])
    boxes = []
    for _, (lo, hi), matrix in ranked[:MAX_BOXES]:
        corners = lo + _CORNERS * (hi - lo)
        boxes.append(corners @ matrix[:3, :3].T + matrix[:3, 3])
    return np.asarray(boxes, dtype=np.float32)


def early(path, pattern):
    """Fast first impression for the common OCCT millimetre layout. Sample
    vertices, ignoring curved extrema. The transferred bounds follow later."""
    if not os.path.isfile(path) or os.path.getsize(path) > 512_000_000:
        return None
    with open(path, "rb") as stream:
        if b"Open CASCADE STEP processor" not in stream.read(1024):
            return None
        stream.seek(0)
        data = stream.read().replace(b"\r\n", b"\n")
    if b"SI_UNIT(.MILLI.,.METRE.)" not in data:
        return None
    bounds, outside, last = {}, [], 0
    for m in pattern.finditer(data):
        first, end = map(int, m.groups())
        stop = data.index(b"\n#%d =" % end, m.end())
        outside.append(data[last:m.end()])
        last = stop
        points = _VERTEX.findall(data, m.end(), stop)
        if points:
            pts = np.fromstring(b",".join(points), sep=",").reshape(-1, 3) * .001
            lo, hi = pts.min(axis=0), pts.max(axis=0)
            # A cylinder can have only the two seam vertices. Give that
            # line a thin silhouette until the true bounds are available.
            pad = np.maximum(0, (hi - lo).max() * .012 - (hi - lo)) / 2
            bounds[first - 1] = (lo - pad, hi + pad)
    if not bounds:
        return None
    outside.append(data[last:])
    tree = re.sub(rb"\n *", b"", b"".join(outside))
    axes = {}
    for key, loc, z, x in _AXIS.findall(tree):
        pos, up, right = (np.fromstring(v, sep=",") for v in (loc, z, x))
        mat = np.eye(4)
        mat[:3, :3] = np.column_stack((right, np.cross(up, right), up))
        mat[:3, 3] = pos * .001
        axes[key] = mat
    children = defaultdict(list)
    for child, parent, axis in _LINK.findall(tree):
        children[int(parent)].append((int(child), axes[axis]))
    todo = [(10, np.eye(4))]
    parts = []
    for _ in range(100_000):
        if not todo:
            return largest(parts)
        node, matrix = todo.pop()
        if node in bounds:
            parts.append((bounds[node], matrix))
        else:
            todo.extend((n, matrix @ transform) for n, transform in children.get(node, ()))
        if len(todo) > 100_000:
            break
    return None


def transferred(shapes, nodes, matrices):
    from OCP.Bnd import Bnd_Box
    from OCP.BRepBndLib import BRepBndLib
    bounds = []
    for shape in shapes:
        box = Bnd_Box()
        BRepBndLib.Add_s(shape, box, False)
        bounds.append(None if box.IsVoid() or box.IsOpen() else np.array(box.Get()).reshape(2, 3) * .001)
    return largest((bounds[n["mesh"]], m) for n, m in zip(nodes, matrices) if n["kind"] == "part")
