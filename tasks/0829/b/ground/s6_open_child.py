"""Real Blender, today's app: opens the older project, edits, undo / redo, save, reopen."""
import sys, os, collections
A=sys.argv[sys.argv.index("--")+1:]; sys.path.insert(0,A[0])
import bpy, numpy as np, fresing_render; fresing_render.register()
from fresing_render.blender import maker_terrain as M, maker_scatter as MS, surroundings as B
def st(tag):
    sc=bpy.context.scene; s=sc.fresing; W=np.load(A[1]+".npz"); same=True; n={}
    for ly in MS.layers(sc):
        P=MS.layer_points(sc,ly.id); n[ly.kind]=len(next(iter(P.values()))); same&=all(np.array_equal(W[ly.id+"_"+k],v) for k,v in P.items())
    dg=bpy.context.evaluated_depsgraph_get(); dg.update(); inst=collections.Counter(i.object.name.rsplit(" ",1)[0] for i in dg.object_instances if i.is_instance)
    empty=[me.name for me in MS._shape_meshes() if not len(me.vertices)]
    print("STATE",tag,"| bg",s.background,"look",s.env_look,s.is_property_set("env_look"),"env objects",len(B._objects(sc)),"| same places",same,n,"| shapes empty",len(empty),"of",len(MS._shape_meshes()),"| instances",dict(inst.most_common(8)),flush=True)
bpy.ops.wm.open_mainfile(filepath=A[1]); st("opened")
bpy.ops.ed.undo_push(message="opened"); bpy.context.scene.fresing.exposure=.3; bpy.ops.ed.undo_push(message="edit"); st("edit")
bpy.ops.ed.undo(); st("undo"); bpy.ops.ed.redo(); st("redo"); bpy.ops.ed.undo(); 
sc=bpy.context.scene; MS.paint(sc,MS.layers(sc)[0].id,20,20,8); bpy.ops.ed.undo_push(message="paint"); st("painted (places differ)"); bpy.ops.ed.undo(); st("undo paint")
p=A[1].replace(".blend","_new.blend"); bpy.ops.wm.save_as_mainfile(filepath=p); st("saved"); print("SIZE old",os.path.getsize(A[1])//1024,"kB new",os.path.getsize(p)//1024,"kB"); bpy.ops.wm.open_mainfile(filepath=p); st("reopened")
print("own material kept", bpy.data.materials.get("My own") is not None, "leftovers", [m.name for m in bpy.data.meshes if m.users==0][:5], "DONE")
