"""argv: folder of the app 0.2.616 (git archive of the commit before 0638 / 0814), output .blend. A real older project."""
import sys; sys.path.insert(0,sys.argv[1])
import bpy, numpy as np, fresing_render
from fresing_render.blender import maker_terrain as M, maker_scatter as MS, workspaces
bpy.ops.wm.read_factory_settings(use_empty=True); fresing_render.register(); sc=bpy.context.scene; workspaces.use_all(sc)
sc.fresing.background="SKY"; M.make(sc,100,100,.5)
c=bpy.data.collections.new("My prop"); me=bpy.data.meshes.new("p"); me.from_pydata([(0,0,0),(3,0,0),(0,3,0),(0,0,5)],[],[(0,1,2),(0,1,3)]); o=bpy.data.objects.new("p",me); c.objects.link(o); m=bpy.data.materials.new("My own"); me.materials.append(m); c["fr_size"]=(3.,3.,5.)
for k in ("broadleaf","conifer","bush","grass"): MS.paint(sc,MS.add_layer(sc,k).id,0,0,30)
l=MS.add_layer(sc,"boulder",source_collection=c); MS.paint(sc,l.id,0,0,30)
# the user's own colour on a plant material
for m in bpy.data.materials:
    if m.name.startswith("FR plant"): print("mat",m.name)
for ly in MS.layers(sc): print(ly.id,ly.kind,len(MS.layer_points(sc,ly.id)["x"]) if "x" in MS.layer_points(sc,ly.id) else {k:len(v) for k,v in MS.layer_points(sc,ly.id).items()})
np.savez(sys.argv[2]+".npz",**{ly.id+"_"+k:v for ly in MS.layers(sc) for k,v in MS.layer_points(sc,ly.id).items()})
bpy.ops.wm.save_as_mainfile(filepath=sys.argv[2])
