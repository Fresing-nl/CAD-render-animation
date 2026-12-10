"""Study 0599: the bundle's non-scan head ("Head - Generic Topology", CC0, Paul Kotelevets) with its example shape
keys, subdivided, as .npz. Run in real Blender with scripts off on the bundle; nothing of the bundle is committed."""
import bpy, numpy as np, sys
out = sys.argv[sys.argv.index("--") + 1]
ob = bpy.data.objects["Head - Generic Topology"]
dg = bpy.context.evaluated_depsgraph_get()
kb = ob.data.shape_keys.key_blocks
for m in ob.modifiers:
    if m.type == "SUBSURF":
        m.levels = 2
for key in ("Basis", "Real_MALE", "Real_FEMALE"):
    for k in kb:
        k.value = 1.0 if k.name == key else 0.0
    ob.active_shape_key_index = 0
    ob.show_only_shape_key = False
    dg.update()
    ev = ob.evaluated_get(dg); me = ev.to_mesh()
    n = len(me.vertices); co = np.zeros(n * 3, np.float32); me.vertices.foreach_get("co", co)
    sizes = np.zeros(len(me.polygons), np.int32); me.polygons.foreach_get("loop_total", sizes)
    loops = np.zeros(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", loops)
    np.savez_compressed(f"{out}/head_generic_{key}.npz", co=co.reshape(-1, 3), sizes=sizes, loops=loops)
    c = co.reshape(-1, 3)
    print("HEAD", key, n, len(sizes), c.min(0).round(3), c.max(0).round(3))
    ev.to_mesh_clear()
