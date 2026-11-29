"""0415: Blender alone (factory settings, real Blender under xvfb): orbit-picture cost against the object count.
blender --factory-startup -p 0 0 W H --python s10_scale.py -- out.json shared|unique
N small boxes (12 triangles) on a grid; each N: 3 warm + 12 orbit pictures (view turned, DRAW_SWAP)."""
import bpy, bmesh, json, math, sys, time
from mathutils import Quaternion
args = sys.argv[sys.argv.index("--") + 1:]
out, kind = args[:2]
NS = [int(x) for x in args[2].split(",")] if len(args) > 2 else [1, 2000, 5000, 11500, 23000]
MODE = args[3] if len(args) > 3 else ""
RES = {"kind": kind, "rows": []}

def area3d():
    best = None
    for a in bpy.context.window.screen.areas:
        if a.type == "VIEW_3D":
            r = [r for r in a.regions if r.type == "WINDOW"][0]
            if best is None or r.width * r.height > best[2].width * best[2].height:
                best = (bpy.context.window, a, r)
    return best

def make(n):
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    for m in list(bpy.data.meshes):
        bpy.data.meshes.remove(m)
    shared = None
    side = int(math.ceil(n ** (1 / 3)))
    col = bpy.context.scene.collection
    if kind in ("gn", "joined"):
        import numpy as np
        box = bpy.data.meshes.new("box"); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=0.3); bm.to_mesh(box); bm.free()
        P = np.array([(i % side, (i // side) % side, i // (side * side)) for i in range(n)], np.float32)
        if kind == "gn":
            pts = bpy.data.meshes.new("pts"); pts.vertices.add(n); pts.vertices.foreach_set("co", P.ravel())
            o = bpy.data.objects.new("inst", pts); col.objects.link(o)
            src = bpy.data.objects.new("src", box)
            ng = bpy.data.node_groups.new("i", "GeometryNodeTree")
            ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
            ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
            gi, go = ng.nodes.new("NodeGroupInput"), ng.nodes.new("NodeGroupOutput")
            oi = ng.nodes.new("GeometryNodeObjectInfo"); oi.inputs["Object"].default_value = src
            iop = ng.nodes.new("GeometryNodeInstanceOnPoints")
            ng.links.new(gi.outputs[0], iop.inputs["Points"]); ng.links.new(oi.outputs["Geometry"], iop.inputs["Instance"])
            ng.links.new(iop.outputs[0], go.inputs[0])
            o.modifiers.new("i", "NODES").node_group = ng
        else:
            V = np.array([v.co for v in box.vertices], np.float32); F = [list(p.vertices) for p in box.polygons]
            verts = (P[:, None, :] + V[None]).reshape(-1, 3)
            faces = [[f + 8 * i for f in fc] for i in range(n) for fc in F]
            me = bpy.data.meshes.new("joined"); me.from_pydata(verts.tolist(), [], faces); me.update()
            col.objects.link(bpy.data.objects.new("joined", me))
        bpy.context.view_layer.update()
        return
    for i in range(n):
        if kind == "shared":
            if shared is None:
                shared = bpy.data.meshes.new("box"); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=0.3); bm.to_mesh(shared); bm.free()
            me = shared
        else:
            me = bpy.data.meshes.new("box"); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=0.3); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new("b", me)
        o.location = (i % side, (i // side) % side, i // (side * side))
        col.objects.link(o)
    bpy.context.view_layer.update()

def orbit(w, a, r, k=12):
    rv = a.spaces.active.region_3d
    q0 = rv.view_rotation.copy()
    with bpy.context.temp_override(window=w, area=a, region=r):
        bpy.ops.view3d.view_all()
        for j in range(3):
            rv.view_rotation = Quaternion((0, 0, 1), math.radians(2 * j)) @ q0
            bpy.ops.wm.redraw_timer(type="DRAW_SWAP", iterations=1)
        t = []
        for j in range(k):
            rv.view_rotation = Quaternion((0, 0, 1), math.radians(4 * (j + 1))) @ q0
            t0 = time.perf_counter(); bpy.ops.wm.redraw_timer(type="DRAW_SWAP", iterations=1)
            t.append((time.perf_counter() - t0) * 1000)
    t.sort(); return sum(t[2:-2]) / (k - 4)

def run():
    w, a, r = area3d()
    a.spaces.active.shading.type = "SOLID"
    RES["region"] = [r.width, r.height]
    sp = a.spaces.active
    if MODE == "nooverlay":
        sp.overlay.show_overlays = False
    if MODE == "nooutline":
        sp.shading.show_object_outline = False
    if MODE == "loop":
        make(NS[0]); open(out + ".go", "w").write("go"); t_end = time.time() + 40; j = 0
        rv = sp.region_3d; q0 = rv.view_rotation.copy()
        with bpy.context.temp_override(window=w, area=a, region=r):
            while time.time() < t_end:
                j += 1; rv.view_rotation = Quaternion((0, 0, 1), math.radians(j % 90)) @ q0
                bpy.ops.wm.redraw_timer(type="DRAW_SWAP", iterations=1)
        import os; os.remove(out + ".go"); bpy.ops.wm.quit_blender(); return
    for n in NS:
        make(n)
        ms = orbit(w, a, r)
        RES["rows"].append([n, round(ms, 2)])
        print("0415 scale", kind, n, round(ms, 2), flush=True)
        json.dump(RES, open(out, "w"))
    bpy.ops.wm.quit_blender()

bpy.app.timers.register(run, first_interval=3.0)
