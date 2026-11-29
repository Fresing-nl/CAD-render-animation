"""0415: synthetic forms of the imported stress model (Blender as a module, the app registered).
python s9_synth.py <src.blend> <boxes|lod25|lod10> <out.blend>
  boxes  : every part keeps its object, its place and its look, but its mesh is ONE shared 12-triangle box
           (same object count, ~135 k triangles): what the objects cost without their triangles
  lodNN  : every unique mesh decimated to NN % of its triangles (Decimate, collapse; applied): a light LOD look"""
import os, sys, time
sys.path.insert(0, os.environ["FR_ROOT"])
import bpy, addon_utils  # noqa
import fresing_render
src, variant, out = sys.argv[1:4]
bpy.ops.wm.open_mainfile(filepath=src)
addon_utils.enable("cycles", default_set=True)
try:
    fresing_render.register()
except Exception as e:  # noqa
    print("register", e)
from fresing_render.blender import build
parts = list(build.iter_parts(bpy.context.scene))
t0 = time.time()
if variant == "boxes":
    import bmesh
    me = bpy.data.meshes.new("FR0415 box")
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=0.05); bm.to_mesh(me); bm.free()
    for o in parts:
        mats = [s.material for s in o.material_slots]
        o.data = me
        for i, m in enumerate(mats[:1]):
            if o.material_slots:
                o.material_slots[0].link = "OBJECT"; o.material_slots[0].material = m
elif variant.startswith("lod"):
    ratio = int(variant[3:]) / 100
    meshes = {o.data for o in parts}
    tmp = bpy.data.scenes.new("FR0415 tmp")
    ob = bpy.data.objects.new("FR0415 dec", None if False else next(iter(meshes)))
    tmp.collection.objects.link(ob)
    mod = ob.modifiers.new("d", "DECIMATE"); mod.ratio = ratio
    users = {}
    for o in parts:
        users.setdefault(o.data, []).append(o)
    tri0 = tri1 = 0
    for me in meshes:
        ob.data = me
        with bpy.context.temp_override(scene=tmp, view_layer=tmp.view_layers[0]):
            dg = bpy.context.evaluated_depsgraph_get()
            dg.update()
        new = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
        new.name = me.name + " lod"
        for o in users[me]:
            o.data = new
    bpy.data.objects.remove(ob); bpy.data.scenes.remove(tmp)
print("variant", variant, round(time.time() - t0, 1), "s")
bpy.ops.wm.save_as_mainfile(filepath=out)
print("saved", out, os.path.getsize(out) / 1e6, "MB")
