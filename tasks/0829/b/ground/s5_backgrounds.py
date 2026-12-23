"""Backgrounds after each other, an older project, the Client view, floor gap / a moved machine beside a terrain and a workshop."""
import sys, os, json, collections, tempfile
import bpy, addon_utils, numpy as np
R=__file__.split("/tasks/")[0]; sys.path.insert(0,R)
import fresing_render
from fresing_render.core import surroundings as S, workshop as W
from fresing_render.blender import surroundings as B, world, props, logic, maker_terrain, maker_workshop, lock, build
bpy.ops.wm.read_factory_settings(use_empty=True); addon_utils.enable("cycles", default_set=True); fresing_render.register()
STEP=os.path.join(R,"tests/data/test_machine.step"); tmp=tempfile.mkdtemp()
def new():
    bpy.ops.wm.read_factory_settings(use_empty=True); addon_utils.enable("cycles", default_set=True)
    sc=bpy.context.scene; sc.fresing.out_folder=tmp
    bpy.ops.fresing.import_step(filepath=STEP, quality="draft"); return sc
def ground(sc):
    ob=[o for o in B._objects(sc) if o[B.TAG]=="floor"]; ob=[o for o in ob if any(m and m.get("fr_env")=="open_ground" for m in o.data.materials)]
    if not ob: return None
    bpy.context.view_layer.update(); o=ob[0]; V=np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get("co",V); return V.reshape(-1,3)+np.array(o.matrix_world.translation)
def old(sc,bg):
    props.KEEP_LOOK[0]=True; sc.fresing.background=bg; props.KEEP_LOOK[0]=False
    assert not sc.fresing.is_property_set("env_look")
print("== 1 switching round")
sc=new(); s=sc.fresing
def counts(): return {k:len(getattr(bpy.data,k)) for k in ("objects","meshes","materials","node_groups","images","collections")}
order=["SKY","QUAY","DECK","SEA","FACTORY","HDRI","CNC","WAREHOUSE","ASSEMBLY","TRANSPARENT","SKY","DECK","QUAY","COLOR"]
seen={}
for rnd in range(3):
    for i,k in enumerate(order):
        s.background=k; bpy.context.view_layer.update()
        r=B.root_object(); sig=(r.get("fr_kind"),len(B._objects(sc)),round(r.location.z,4),round(float(logic.cached_bounds(sc)[0][2]),4))
        if (rnd,i)==(0,i): seen[i]=sig
        elif sig!=seen[i]: print("  differs round",rnd,k,seen[i],sig)
    print(" round",rnd,counts(),"camera clip",[ (round(c.clip_start,4),c.clip_end) for c in bpy.data.cameras])
print("== 2 older project (Sky, no look stored): Client view, a light look tried, view left again")
sc=new(); s=sc.fresing; old(sc,"SKY")
print("  before: background",s.background,"look",s.env_look,"objects of a background",len(B._objects(sc)))
from fresing_render.blender import workspaces; was=workspaces.name_of(sc); workspaces.switch(sc,'Client view'); print('  locked',lock.ON,was)
bpy.ops.fresing.light_look(look="PRODUCT"); print("  tried Product: background",s.background)
workspaces.switch(sc,was)
print("  after leaving: background",s.background,"look",s.env_look,"objects",len(B._objects(sc)))
print("== 3 save in the Client view after trying a look")
sc=new(); s=sc.fresing; old(sc,"SKY"); workspaces.switch(sc,"Client view"); bpy.ops.fresing.light_look(look="PRODUCT")
p=os.path.join(tmp,"o.blend"); bpy.ops.wm.save_as_mainfile(filepath=p); print('  still tried, look',s.background,s.env_look); bpy.ops.wm.open_mainfile(filepath=p); s=bpy.context.scene.fresing
print("  in the saved file: background",s.background,"look",s.env_look,"set",s.is_property_set("env_look"),"objects",len(B._objects(bpy.context.scene)))
print("== 4 floor gap changed with a terrain under Sky")
sc=new(); s=sc.fresing; s.background="SKY"; maker_terrain.make(sc,64,64,0.5); t=maker_terrain.current(sc)
def step():
    V=ground(sc); x0,y0,x1,y1=t.rect; on=(np.abs(V[:,0]-x0)<1e-3)&(V[:,1]>=y0)&(V[:,1]<=y1); return float((V[on,2]-t.height(V[on,0],V[on,1])).mean()), int(on.sum())
print("  ground minus terrain along the west border:",step())
s.floor_offset=0.5; print("  Floor gap 0.5 m:",step(),"root z",round(B.root_object().location.z,3))
s.floor_offset=0.0; print("  back:",step())
print("== 5 workshop, machine not at z = 0")
for z in (0.0,0.8,-0.8):
    sc=new(); s=sc.fresing; r=build.model_roots(sc)[0]; mn=logic.cached_bounds(sc)[0][2]; r.location.z+=z-float(mn); bpy.context.view_layer.update(); logic.drop_tree_cache() if hasattr(logic,"drop_tree_cache") else None
    maker_workshop.new_from(sc,W.rectangle(24,16,eaves=6,name="Hall",roof="flat")); s.background="SKY"
    V=ground(sc); near=np.hypot(V[:,0],V[:,1])<40; print(f"  machine's lowest point {z:+.1f}: ground round the workshop at {V[near,2].min():+.3f} … {V[near,2].max():+.3f}, workshop floor at 0")
print("== 6 machine moved after Sky was picked")
sc=new(); s=sc.fresing; s.background="SKY"; r=build.model_roots(sc)[0]; r.location.x+=100; r.location.z+=1; bpy.context.view_layer.update()
world.apply(sc,s); print("  machine moved 100 m; root",[round(v,2) for v in B.root_object().location],"misfit",B.misfit(sc))

print("== 7 the workshop's doors counted as the machine")
sc=new(); s=sc.fresing; s.background="SKY"; a=B._model_box(sc); print("  machine box",[np.round(v,2).tolist() for v in a],"root",[round(v,2) for v in B.root_object().location])
maker_workshop.new_from(sc,W.rectangle(24,16,eaves=6,name="Hall",roof="flat")); a=B._model_box(sc); print("  with a workshop round it",[np.round(v,2).tolist() for v in a],"model roots",[r.name for r in build.model_roots(sc)])
B.ensure(sc,s,replace=True); print("  after 'Fit': root",[round(v,2) for v in B.root_object().location])
