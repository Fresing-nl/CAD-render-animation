"""Shortest repeat of o1: the second end job, vessel motion on / off, last frame, several layouts: what goes through the laid cable?"""
from common import *
import second_end_job as J
from fresing_render.blender import ocean_floor as OF, paths
sc = J.start(tempfile.mkdtemp()); made = J.line(sc, depth=20.0); J.fasten(sc, made)
bpy.ops.fresing.anim_add(); J.animate(sc, made)
s = sc.fresing; s.background = "SEA"; s.sea_depth = 20.0; s.sea_cutaway = True; s.sea_floor = True; s.sea_floor_kind = "BOULDERS"; it = J.cable(sc, made)
def flags():
    for g in bpy.data.node_groups:
        for n in [n for n in g.nodes if n.bl_idname == "GeometryNodeIsViewport"]:
            f = g.nodes.new("FunctionNodeInputBool"); f.boolean = False
            for to in [k.to_socket for k in n.outputs[0].links]: g.links.new(f.outputs[0], to)
def hits(what):
    sc.frame_set(sc.frame_end); up(); dg = bpy.context.evaluated_depsgraph_get()
    zb = bpy.data.objects["FR Sea: seabed"].evaluated_get(dg).matrix_world.translation.z
    line = np.array(paths.shape_now(sc, J.cable(sc, made)), float); low = line[line[:, 2] < zb + .5]; seen = {}; big = 0
    for i in dg.object_instances:
        if not (i.is_instance and i.object.name.startswith("FR floor")): continue
        k = i.object.name.split()[2]
        if k not in ("rock", "pebble", "kelp", "bush", "red", "turf", "shell"): continue
        M = np.array(i.matrix_world)
        if np.hypot(*(low[:, :2] - M[:2, 3]).T).min() > 2: continue
        me = i.object.data; co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); w = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        w = w[w[:, 2] > zb - .02]
        if len(w) and np.sqrt(((w[None] - low[:, None]) ** 2).sum(2)).min() < .5 * float(it.diameter):
            seen[k] = seen.get(k, 0) + 1; big = max(big, float(np.ptp(w, axis=0).max())) if k == "rock" else big
    w = json.loads(bpy.data.objects[OF.WAYS]["fr_floor_sig"])[0][0]; p = np.array(w)
    L, W = sorted((np.linalg.norm(p[1] - p[0]), np.linalg.norm(p[2] - p[1])))[::-1]
    c = p.mean(0); u = (p[1] - p[0]) / np.linalg.norm(p[1] - p[0]); u = u if np.linalg.norm(p[1] - p[0]) > np.linalg.norm(p[2] - p[1]) else np.array((-u[1], u[0]))
    side = np.abs((low[:, :2] - c - np.array(bpy.data.objects[OF.WAYS]["fr_floor_centre"])[:2] * 0) @ np.array((-u[1], u[0]))).max()
    print(f"{what}: clear way {W:.2f} m wide (half {W/2:.2f}), the laid cable strays {side:.2f} m from its middle; things through the cable {seen}, biggest stone {big:.2f} m")
for ves in (False, True):
    s.vessel.enabled = ves; up(); J.build(sc, made); flags()
    for sh in (0, 1, 2, 3):
        s.sea_floor_shuffle = sh; up(); flags(); hits(f"vessel motion {'ON ' if ves else 'off'} shuffle {sh}")
