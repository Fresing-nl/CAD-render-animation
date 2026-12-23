"""0805's promise "the ground round every part that stands on the seabed stays free": a model put down on the bed with Place, then moved 15 m; floor Stones and boulders. What stands in it, also after the update a render makes (world.apply)?"""
from common import *
from fresing_render.blender import ocean_floor as OF, world
from mathutils.bvhtree import BVHTree
sc = fresh("test_crane_a.step"); s = sc.fresing; crane = build.model_roots(sc)[0]
bpy.ops.fresing.import_step(filepath=D + "test_monopile.step" if os.path.exists(D + "test_monopile.step") else D + "test_sea.step", quality="draft"); ship = [r for r in build.model_roots(sc) if r != crane][0]
s.background = "SEA"; s.sea_depth = 12.0; s.sea_cutaway = True; s.sea_floor = True; s.sea_floor_kind = "BOULDERS"; s.sea_floor_much = 1.0; up()
P_ = [o for o in logic.descendants(crane) if o.type == "MESH"]
def bb(): mn, mx = build.world_bounds(P_); return Vector([float(x) for x in mn]), Vector([float(x) for x in mx])
def flags():
    for g in bpy.data.node_groups:
        for n in [n for n in g.nodes if n.bl_idname == "GeometryNodeIsViewport"]:
            f = g.nodes.new("FunctionNodeInputBool"); f.boolean = False
            for to in [k.to_socket for k in n.outputs[0].links]: g.links.new(f.outputs[0], to)
def report(tag):
    flags(); up(); vs, fs = [], []
    for o in P_:
        n = len(vs); vs += [o.matrix_world @ v.co for v in o.data.vertices]; fs += [[i + n for i in p.vertices] for p in o.data.polygons]
    T = BVHTree.FromPolygons(vs, fs); mn, mx = bb(); hit = {}
    for i in bpy.context.evaluated_depsgraph_get().object_instances:
        if not (i.is_instance and i.object.name.startswith("FR floor")): continue
        k = i.object.name.split()[2]; M = np.array(i.matrix_world)
        if k not in ("rock", "kelp", "bush", "red", "turf", "left") or not (mn.x - 2 < M[0, 3] < mx.x + 2 and mn.y - 2 < M[1, 3] < mx.y + 2): continue
        me = i.object.data; w = np.array([v.co for v in me.vertices]) @ M[:3, :3].T + M[:3, 3]
        if T.overlap(BVHTree.FromPolygons(w.tolist(), [p.vertices[:] for p in me.polygons])): hit.setdefault(k, []).append(round(float(np.ptp(w, axis=0).max()), 2))
    print(f"{tag}: crane at {np.round((mn + mx) / 2, 1)[:2]} foot z {mn.z:.2f} seabed {SU.seabed_z(sc):.2f}; through its parts: {({k: (len(v), 'biggest', max(v)) for k, v in hit.items()})}")
def move(x, y):
    mn, mx = bb(); c = (mn + mx) / 2; print("  note:", place.move(sc, [crane], Matrix.Translation((x - c.x, y - c.y, SU.seabed_z(sc) - mn.z)))); up()
x0 = 0.0
for x, y in ((0, -12), (14, -10), (-14, -14), (6, -18)):
    move(x, y); report("put down with Place"); world.apply(sc, s); up(); report("  after the update a render makes")
OF.remove if False else None; s.sea_floor = False; up(); s.sea_floor = True; up(); report("floor switched off and on")
