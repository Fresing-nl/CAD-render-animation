"""Is a mesh already what would be written into it? (task 0861f)

Writing any mesh - one triangle - makes Blender look at every object of the scene again before the next picture: about
65 - 75 ms in a project of 11,500 objects (study 0795, measured again in 0861f). The milled block, the chips, the coolant
and the liquid are drawn anew at every frame, often with exactly what they hold already (rapids, waits, a bit cutting
air, liquid at rest). Their writers ask ``holds`` first and leave such a mesh alone.

``holds`` reads the mesh itself and compares it bit for bit. It remembers nothing about what was written, so an undo, a
load, a model update or a change by hand can never leave it believing something that is not there.
"""

from __future__ import annotations

import numpy as np


def _is(collection, field: str, want: np.ndarray) -> bool:
    """``collection``'s ``field`` (foreach_get) holds exactly ``want``."""
    have = np.empty(want.size, dtype=want.dtype)
    collection.foreach_get(field, have)
    return bool(np.array_equal(have, want.ravel()))


def holds(me, co, corners=(), starts=(), attrs=(), faces=()) -> bool:
    """``me`` holds exactly these points (n, 3), face corners (the vertex of each) and face starts, and these values.

    ``attrs``: (name, field, array) - an attribute that must exist with these values; ``array`` None: must not exist.
    ``faces``: (field, array) - a value of every face read by its field (``material_index``).
    The arrays are compared in the types the writers use: float32, or int32 for whole numbers."""
    co = np.ascontiguousarray(co, dtype=np.float32)
    corners = np.ascontiguousarray(corners, dtype=np.int32)
    starts = np.ascontiguousarray(starts, dtype=np.int32)
    if len(me.vertices) != len(co) or len(me.loops) != corners.size or len(me.polygons) != starts.size:
        return False
    if len(co) and not _is(me.vertices, "co", co):
        return False
    if corners.size and not (_is(me.loops, "vertex_index", corners) and _is(me.polygons, "loop_start", starts)):
        return False
    for field, values in faces:
        if starts.size and not _is(me.polygons, field, np.ascontiguousarray(values, dtype=np.int32)):
            return False
    for name, field, values in attrs:
        a = me.attributes.get(name)
        if values is None:
            if a is not None:
                return False
            continue
        if a is None:
            return False
        values = np.asarray(values)
        kind = np.int32 if values.dtype.kind in "iu" else np.float32
        values = np.ascontiguousarray(values, dtype=kind)
        width = {"vector": 3}.get(field) or (4 if a.data_type == "QUATERNION" else 1)
        if len(a.data) * width != values.size or (values.size and not _is(a.data, field, values)):
            return False
    return True
