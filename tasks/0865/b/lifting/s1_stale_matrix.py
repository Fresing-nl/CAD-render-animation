"""After Check along the path: which later changes leave the check 'still valid'? For each: does LP.stale say so, and would a new check give another answer?"""
import os, sys; R=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),*[".."]*4)); sys.path[:0]=[R,R+"/tests"]
import bpy, addon_utils, numpy as np, time, math
addon_utils.enable("cycles", default_set=True)
import fresing_render; fresing_render.register()
import test_lifting_rigging as T, test_lifting_zones_app as ZA
BL,RG,LP,LZ=ZA._mods()
up=lambda: bpy.context.view_layer.update()
sc,c,ld=ZA._skid_on_at40(); L=BL.plan(sc)
hook=BL.hook_world(sc,c); assert LP.propose(sc,point=(hook[0]+3.0,hook[1]-5.0,0.0)).ok
d=BL.place(bpy.context, os.path.join(T.DATA,"lifting","AT-40"),(hook[0]+16,hook[1]-5,0),0.0); BL.apply_pose(sc,d,"Set up"); L.crane_index=[x.name for x in L.cranes].index(c.name); up()
def rows(): return {r["id"]:(r["status"], None if r.get("use") is None else round(r["use"],3), r["value"]) for r in LP.result(sc)["rows"]}
def check(): LP.check(sc,c,ld); return rows()
t=time.time(); base=check(); print("check s",round(time.time()-t,1)); print("base",base); print("stale after check:",LP.stale(sc), "hang stale", RG.stale(sc,ld), flush=True)
from fresing_render.blender import joints
def trial(name,do,undo):
    keep=L.path_result; do(); up(); st=LP.stale(sc); hs=RG.stale(sc,ld)
    try: new=check(); diff={k:(base.get(k),new.get(k)) for k in set(base)|set(new) if base.get(k)!=new.get(k)}
    except Exception as e: diff=repr(e)
    undo(); up(); L.path_result=keep
    print(f"{name}: check out of date={st}, hang out of date={hs}; a new check differs: {diff}",flush=True)
def setter(o,a,v):
    old=getattr(o,a); old=tuple(old) if hasattr(old,"__len__") and not isinstance(old,str) else old
    return lambda: setattr(o,a,v), lambda: setattr(o,a,old)
trial("mass 9 t",*setter(ld,"mass_t",9.0))
trial("contingency 1.5",*setter(ld,"contingency",1.5))
trial("leg length of the load 2 m",*setter(ld,"leg_length",2.2))
trial("leg length of point 1",*setter(ld.points[0],"length",3.0))
trial("leg mode",*setter(ld,"leg_mode",[e.identifier for e in ld.bl_rna.properties["leg_mode"].enum_items if e.identifier!=ld.leg_mode][0]))
trial("counterweight",*setter(c,"counterweight",0.0))
trial("allowable ground",*setter(L,"allowable_kpa",20.0))
js=[j for j in sc.fresing.joints if j.name.startswith(BL.prefix(d))]; print([ (j.name,j.kind) for j in js])
old=BL.values(sc,d); 
nv=dict(old); nv["Slew"]=old["Slew"]+180
trial("the other crane's boom swung round",lambda: BL.set_values(sc,d,{"Slew":nv["Slew"]}),lambda: BL.set_values(sc,d,{"Slew":old["Slew"]}))
nv90=old["Slew"]+90
trial("the other crane's boom 90",lambda: BL.set_values(sc,d,{"Slew":nv90}),lambda: BL.set_values(sc,d,{"Slew":old["Slew"]}))
mk=BL.ensure_marker(sc,ld)
def mv(): mk.location.x+=0.5
def mb(): mk.location.x-=0.5
trial("CoG 0.5 m",mv,mb)
