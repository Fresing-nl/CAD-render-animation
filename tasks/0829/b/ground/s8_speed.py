"""argv: app folder. One Exposure step at 25,000 objects, where the time goes."""
import sys,time,cProfile,pstats,io; sys.path.insert(0,sys.argv[1])
import bpy, fresing_render; bpy.ops.wm.read_factory_settings(use_empty=True); fresing_render.register(); sc=bpy.context.scene
me=bpy.data.meshes.new("c"); me.from_pydata([(0,0,0),(.1,0,0),(0,.1,0)],[],[(0,1,2)]); c=bpy.data.collections.new("many")
for i in range(25000): o=bpy.data.objects.new("m",me); o.location=(i%160*.2,i//160*.2,0); c.objects.link(o)
sc.collection.children.link(c); bpy.context.view_layer.update(); s=sc.fresing
for b in ("COLOR","SKY"):
    s.background=b; bpy.context.view_layer.update(); L=[]
    for i in range(3): t=time.perf_counter(); s.exposure+=.1; L.append(round(time.perf_counter()-t,2))
    t=time.perf_counter(); sc.frame_current=sc.frame_current; bpy.context.view_layer.update(); print(b,"Exposure step",L,"s")
p=cProfile.Profile(); p.enable(); s.exposure+=.1; p.disable(); f=io.StringIO(); pstats.Stats(p,stream=f).sort_stats("tottime").print_stats(7); print(f.getvalue()[-1100:])
