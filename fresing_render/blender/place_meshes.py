"""One save's scratch space for derived fences and gardens (1054e).

Save still empties the geometry. Keep only the flat arrays the mesh writer
needs until the matching refill. No Blender references, no disk cache, and
a fixed ceiling even if the whole town is fenced.
"""

import numpy as np
from bpy.app.handlers import persistent

_LIMIT = 384 * 1024**2
_kept = {}
_bytes = 0


@persistent
def clear(*_args):
    global _bytes
    _kept.clear()
    _bytes = 0


def remember(me, key, tint):
    global _bytes
    nv, nl, nf = len(me.vertices), len(me.loops), len(me.polygons)
    size = 24 * nv + 12 * nl + 9 * nf
    if not key or me.users != 1 or nf < 1000 or size + _bytes > _LIMIT:
        return
    if tint not in me.attributes or "UVMap" not in me.uv_layers:
        return

    def read(items, prop, width=1, dtype="f"):
        a = np.empty(len(items) * width, dtype)
        items.foreach_get(prop, a)
        return a

    try:
        index = me.attributes.get("material_index")
        flat = me.attributes.get("sharp_face")
        arrays = (read(me.attributes["position"].data, "vector", 3),
                  read(me.attributes[".corner_vert"].data, "value", dtype="i"),
                  read(me.polygons, "loop_start", dtype="i"),
                  read(index.data, "value", dtype="i") if index else np.zeros(nf, "i"),
                  read(flat.data, "value", dtype="?") if flat else np.zeros(nf, "?"),
                  read(me.uv_layers["UVMap"].uv, "vector", 2),
                  read(me.attributes[tint].data, "vector", 3))
    except (MemoryError, KeyError, TypeError, RuntimeError):
        return  # the normal refill needs no scratch space
    _kept[me.session_uid] = key, arrays
    _bytes += size


def take(me, key):
    got = _kept.pop(me.session_uid, None)
    if got and got[0] == key and not len(me.vertices):
        return got[1]


def put(me, tint, co, loops, starts, indices, flat, uv, colours):
    """Write contiguous attributes directly, including the inverse of use_smooth."""
    me.clear_geometry()
    me.vertices.add(len(co) // 3)
    me.attributes["position"].data.foreach_set("vector", co)
    me.loops.add(len(loops))
    me.attributes[".corner_vert"].data.foreach_set("value", loops)
    me.polygons.add(len(starts))
    me.polygons.foreach_set("loop_start", starts)
    for name, kind, a in (("material_index", "INT", indices), ("sharp_face", "BOOLEAN", flat)):
        attr = me.attributes.get(name) or me.attributes.new(name, kind, "FACE")
        attr.data.foreach_set("value", a)
    me.update(calc_edges=True)
    layer = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    layer.uv.foreach_set("vector", uv)
    if colours is not None:
        attr = me.attributes.get(tint) or me.attributes.new(tint, "FLOAT_VECTOR", "POINT")
        attr.data.foreach_set("vector", colours)
