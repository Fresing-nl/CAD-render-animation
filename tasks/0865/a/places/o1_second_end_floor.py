"""The second end over the quadrant (0532g) on the detailed ocean floor (0805): do stones stand in the cable or the quadrant?"""
from common import *
import test_ocean_floor as TO, second_end_job as J
from fresing_render.blender import ocean_floor as OF, paths, paths_sea
from fresing_render.core import ocean_floor as F
kind = sys.argv[1] if len(sys.argv) > 1 else "BOULDERS"
sc = J.start(tempfile.mkdtemp()); made = J.line(sc, depth=20.0); J.fasten(sc, made)
bpy.ops.fresing.anim_add(); J.animate(sc, made)
s = sc.fresing; s.background = "SEA"; s.sea_depth = 20.0; s.sea_cutaway = True; s.sea_floor = True; s.sea_floor_kind = kind; s.sea_floor_much = .5
if "vessel" in sys.argv: s.vessel.enabled = True
up()
t0 = time.time(); r = J.build(sc, made); print("build", round(time.time() - t0, 1), "s", r["notes"])
print("sig ways after Build:", [[len(w[0]), np.ptp(np.array(w[0]), axis=0).round(2).tolist()] for w in json.loads(OF.bpy.data.objects[OF.WAYS]["fr_floor_sig"])])
for n in [n for g in bpy.data.node_groups for n in g.nodes if n.bl_idname == "GeometryNodeIsViewport"]:
    ng = n.id_data; f = ng.nodes.new("FunctionNodeInputBool"); f.boolean = False
    for to in [k.to_socket for k in n.outputs[0].links]: ng.links.new(f.outputs[0], to)
q = [o for o in build.iter_parts(sc) if "QUADRANT" in str(o.get(build.PROP_NAME)) or any("QUADRANT" in str(p.get(build.PROP_NAME)) for p in [o.parent] if p)]
qtop = J.part(sc, "QUADRANT.ASM"); q = [o for o in build.iter_parts(sc) if qtop in [o, *iter_up(o)]] if False else [o for o in logic.descendants(qtop) if o.type == "MESH"]
it = J.cable(sc, made)
from mathutils.bvhtree import BVHTree
def inst():
    out = []
    for i in bpy.context.evaluated_depsgraph_get().object_instances:
        if i.is_instance and i.object.name.startswith("FR floor"):
            k = i.object.name.split()[2]
            if k in ("rock", "left", "stone", "kelp", "bush", "red", "turf"): out.append((k, i.object.name, np.array(i.matrix_world), i.object))
    return out
end = sc.frame_end; print("frames", sc.frame_start, end, "let go", made["let_go"], "quadrant parts", [o.get(build.PROP_NAME) for o in q])
for f in sorted({1, 150, 300, 400, 450, 480, made["let_go"] - 5, made["let_go"] + 60, end}):
    sc.frame_set(f); up(); bed = bpy.data.objects["FR Sea: seabed"]; dg = bpy.context.evaluated_depsgraph_get()
    zb = bed.evaluated_get(dg).matrix_world.translation.z
    line = np.array(paths.shape_now(sc, it), float); low = line[line[:, 2] < zb + .5]
    qz = min((o.matrix_world @ Vector(c)).z for o in q for c in o.bound_box)
    th = inst(); hitc, hitq = {}, {}
    trees = [BVHTree.FromPolygons([o.matrix_world @ v.co for v in o.data.vertices], [p.vertices[:] for p in o.data.polygons]) for o in q] if qz < zb + 3 else []
    near = 9e9; nearq = 9e9
    for k, nm, M, ob in th:
        me = bpy.data.objects[nm].data; co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co)
        w = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        if len(low):
            c = M[:3, 3]; d0 = np.hypot(*(low[:, :2] - c[:2]).T).min()
            if d0 < 4:
                d = np.sqrt(((w[None, ::3] - low[:, None]) ** 2).sum(2)).min(); near = min(near, d)
                if d < .5 * float(it.diameter): hitc[k] = hitc.get(k, 0) + 1
        if trees and np.linalg.norm(M[:3, 3] - np.array(qtop.matrix_world @ (qtop.matrix_world.inverted() @ (sum(((o.matrix_world @ Vector(b)) for o in q for b in o.bound_box), Vector()) / (8 * len(q)))))) < 8:
            T2 = BVHTree.FromPolygons(w.tolist(), [p.vertices[:] for p in me.polygons])
            if any(t.overlap(T2) for t in trees): hitq.setdefault(k, []).append(round(float(np.ptp(w, axis=0).max()), 2))
    print(f"frame {f}: seabed z {zb:.2f}, lowest quadrant {qz:.2f}, cable points on the bed {len(low)}, nearest thing to the cable {near:.2f} m, through the cable {hitc}; things standing in the quadrant (size m) {hitq}")
