import sys, time
sys.path.insert(0, "/home/user/CAD-render-animation")
import bpy
from fresing_render.blender import callouts
me = bpy.data.meshes.new("m"); me.from_pydata([(0,0,0),(1,0,0),(0,1,0)],[],[(0,1,2)])
sc = bpy.context.scene
for i in range(11000):
    ob = bpy.data.objects.new(f"p{i}", me); ob[callouts.PROP_KIND] = "part"; sc.collection.objects.link(ob)
bpy.context.view_layer.update()
for _ in range(3):
    t=time.perf_counter(); callouts.PartBoxes(sc); print("PartBoxes 11k: %.1f ms" % ((time.perf_counter()-t)*1000))
