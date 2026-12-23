"""Use this set-up on…: the same roller over the cable (upside down) turns the wrong way. Hand calculation: a cable that
runs +X at 1 m drags the roller's touching point 1 m along +X; roller radius 0.1 m -> 10 rad."""
from models import *
sc = fresh(cage()); root = build.model_roots(sc)[0]
src = named(sc,"GUIDE.ASM","UNDER 1")[0]
tree = logic.cached_tree(sc); rol = lambda i: next(o for o in tree.descendants(named(sc,"GUIDE.ASM",i)[0]) if o.get(build.PROP_NAME)=="GUIDE ROLLER")
joints.create(sc,"SLIDE",[],Vector((0,0,0)),Vector((1,0,0)),name="Cable",base=root,allow_empty=True,stack=False)
joints.create(sc,"ROTATE",[rol("UNDER 1")],Vector((0,0,-0.12)),Vector((0,1,0)),name="Roller")
joints.set_follows(sc, joints.find(sc,"Roller"),"Cable",ratio=10.0)     # under: its top moves +X when turning +Y
f=same_setup.find(sc,src); r=same_setup.apply(sc,src,[d["name"] for d in f["same"]]); print(same_setup.summary(r))
tr={i:rol(i).name for i in ("UNDER 1","OVER","UNDER 2")}
up(); M0={i:bpy.data.objects[n].matrix_world.copy() for i,n in tr.items()}
joints.set_value(joints.find(sc,"Cable"),0.01); up()
for i,n in tr.items():
    M=bpy.data.objects[n].matrix_world; cx={"UNDER 1":0,"OVER":0,"UNDER 2":1.0}[i]; z=-0.02 if i!="OVER" else 0.02
    p=Vector((cx,0,z)); q=M@M0[i].inverted()@p
    print(i,"cable runs +10 mm, the roller's touching point moves x",round((q.x-p.x)*1000,2),"mm")
