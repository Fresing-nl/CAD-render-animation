"""Real Blender: undo of a background, machine lifted / lowered, terrain with quay / deck / sea, trees by a building, 25,000 objects."""
import sys, os, time, tempfile
sys.path.insert(0, sys.argv[sys.argv.index("--")+1])
R=sys.argv[-1]
import bpy, numpy as np, addon_utils, fresing_render; fresing_render.register()
from fresing_render.core import workshop as W
from fresing_render.blender import surroundings as B, world, logic, build, maker_terrain as M, maker_scatter as MS, maker_workshop as MW, clash, web3d
def new(imp=True):
    bpy.ops.wm.read_homefile(use_empty=True,use_factory_startup=True); addon_utils.enable("cycles",default_set=True); sc=bpy.context.scene; sc.fresing.out_folder=tempfile.gettempdir()
    if imp: bpy.ops.fresing.import_step(filepath=os.path.join(R,"tests/data/test_machine.step"),quality="draft")
    return sc
def st(t):
    sc=bpy.context.scene; s=sc.fresing; r=B.root_object(); print("  ",t,"| bg",s.background,s.env_look,"kind",r.get("fr_kind") if r else None,"objects",[o.name for o in B._objects(sc)],"empty meshes",[o.name for o in B._objects(sc) if o.type=="MESH" and not len(o.data.vertices)],flush=True)
print("== undo"); sc=new(); bpy.ops.ed.undo_push(message="a")
for b in ("SKY","QUAY","DECK","SKY","COLOR"): bpy.context.scene.fresing.background=b; bpy.ops.ed.undo_push(message=b); st(b)
for i in range(5): bpy.ops.ed.undo(); st("undo")
for i in range(5): bpy.ops.ed.redo(); st("redo")
print("== parts / clash / web"); s=bpy.context.scene.fresing; sc=bpy.context.scene; s.background="QUAY"; bpy.context.view_layer.update()
print("  model roots",[o.name for o in build.model_roots(sc)],"web objects",len(web3d.objects(sc)),"bounds",[np.round(v,2).tolist() for v in logic.cached_bounds(sc)])
print("== machine lifted / lowered after the background")
for look in ("REAL","PLAIN"):
    for dz in (1.0,-1.0):
        sc=new(); s=sc.fresing; s.background="SKY"; s.env_look=look; r=build.model_roots(sc)[0]; r.location.z+=dz; bpy.context.view_layer.update(); logic.drop_cache() if hasattr(logic,"drop_cache") else None; world.apply(sc,s); bpy.context.view_layer.update()
        fl=[(o.name,round(o.matrix_world.translation.z,2)) for o in sc.objects if "floor" in o.name.lower() or o.get(B.TAG)=="floor"]
        print("  ",look,"machine's bottom",round(float(B._model_box(sc)[0][2]),2),"floor",fl,"misfit said",B.misfit(sc))
print("== terrain + quay / deck / sea")
for b in ("QUAY","DECK","SEA","FACTORY"):
    sc=new(); s=sc.fresing; s.background=b; M.make(sc,64,64,.5); bpy.context.view_layer.update(); st(b); 
print("== trees by a building on the terrain")
sc=new(); s=sc.fresing; s.background="SKY"; M.make(sc,100,100,.5); MW.new_from(sc,W.rectangle(24,16,eaves=6,name="Hall",roof="flat")); bpy.context.view_layer.update()
n=0
for k in ("broadleaf","conifer","bush"):
    ly=MS.add_layer(sc,k,density=1.0) if False else MS.add_layer(sc,k); MS.paint(sc,ly.id,0,0,45); P=MS.layer_points(sc,ly.id); ws=MW.get(sc); xs=[p.x for p in ws.nodes.values()] if hasattr(next(iter(ws.nodes.values())),"x") else [p[0] for p in ws.nodes.values()]; ys=[p.y for p in ws.nodes.values()] if hasattr(next(iter(ws.nodes.values())),"y") else [p[1] for p in ws.nodes.values()]
    d=np.hypot(np.maximum(np.maximum(min(xs)-P["x"],P["x"]-max(xs)),0),np.maximum(np.maximum(min(ys)-P["y"],P["y"]-max(ys)),0)); print("  ",k,len(d),"plants, nearest trunk to a wall",round(float(d.min()),2) if len(d) else None,"m, inside",int((d==0).sum()))
print("== 25,000 objects"); sc=new(); me=bpy.data.meshes.new("c"); me.from_pydata([(0,0,0),(.1,0,0),(0,.1,0)],[],[(0,1,2)]); c=bpy.data.collections.new("many")
for i in range(25000): o=bpy.data.objects.new("m",me); o.location=(i%160*.2,i//160*.2,0); c.objects.link(o)
sc.collection.children.link(c); bpy.context.view_layer.update(); s=sc.fresing
for b in ("SKY","QUAY","DECK","SEA","COLOR","SKY"):
    t=time.perf_counter(); s.background=b; bpy.context.view_layer.update(); a=time.perf_counter()-t; t=time.perf_counter(); s.exposure+=.1; bpy.context.view_layer.update(); print("  ",b,round(a,2),"s; then Exposure",round(time.perf_counter()-t,2),"s",flush=True)
print("DONE")
