"""Real Blender in the background: undo / redo after a preset over a workshop with a mezzanine, markings, crane, doors"""
import os,sys; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from _c import *
sc0=app()
import hashlib
from fresing_render.core import workshop as W, workshop_presets as P
from fresing_render.blender import maker_workshop as MW, maker_presets as MS, ops_maker_presets as OP, maker_cranes as MC, maker_doors as MD
S=lambda:bpy.context.scene
def pic():
    sc=S(); h={}
    for n,o in MW.objects(sc).items():
        co=np.zeros(len(o.data.vertices)*3,np.float32); o.data.vertices.foreach_get("co",co); h[n]=(hashlib.md5(co.round(4).tobytes()).hexdigest()[:8],tuple(m.name if m else None for m in o.data.materials))
    c=MD.collection(sc,make=False); d=sorted((o.name,tuple(round(x,3) for x in o.matrix_world.translation)) for o in c.objects) if c else []
    ok=all(o==bpy.data.objects.get(o.name) for col in bpy.data.collections for o in col.objects) and all(o.data is None or o.data.name in getattr(bpy.data,{"MESH":"meshes","CURVE":"curves","LIGHT":"lights","POINTCLOUD":"pointclouds","FONT":"curves"}.get(o.type,"meshes")) for o in bpy.data.objects)
    return {"parts":h,"doors":d,"cranes":sorted(MC.roots(sc)),"text":hashlib.md5(sc.fresing.maker.workshop.encode()).hexdigest()[:8],"joints":len(sc.fresing.joints)},ok
bpy.ops.ed.undo_push(message="empty")
st=[]
def step(name,fn):
    r=fn(); bpy.ops.ed.undo_push(message=name); p,ok=pic(); st.append((name,p)); print("DO",name,r if isinstance(r,(str,set)) else "","parts",len(p["parts"]),"doors",len(p["doors"]),"cranes",p["cranes"],"joints",p["joints"],flush=True)
d=tempfile.mkdtemp()
step("hall",lambda:MS.use(S(),P.builtin("ASSEMBLY",size=(30,20,9))))
from fresing_render.blender import maker_simple
step("crane",lambda:maker_simple._crane(S()))
step("mezz",lambda:MW.add_mezzanine(S()))
step("mark",lambda:MW.add_marking(S(),"walkway",[[-10,0],[5,0]]))
step("save",lambda:MS.save(S(),"Mine",d))
step("saw",lambda:MW.set_room(S(),"r1",roof="sawtooth",pitch=20.0,steel="rafters"))
step("env",lambda:str(len(MS.environment_copy(S(),"e")[1])) if False else (MS._remove(MS.environment_copy(S(),"e")[1]) or "copied and removed"))
step("add saved",lambda:MS.use(S(),P.read(os.path.join(d,"Mine.frsurr")),how="add",where="beside"))
step("replace",lambda:MS.use(S(),P.builtin("CNC",size=(24,16,7))))
def cmp(tag,i):
    p,ok=pic(); w=st[i][1]; print(tag,"->",st[i][0],"same:",{k:p[k]==w[k] for k in w},"pointers ok",ok,flush=True)
for rnd in range(2):
    for i in range(len(st)-2,-1,-1): bpy.ops.ed.undo(); cmp("UNDO",i)
    for i in range(1,len(st)): bpy.ops.ed.redo(); cmp("REDO",i)
print("DONE")
