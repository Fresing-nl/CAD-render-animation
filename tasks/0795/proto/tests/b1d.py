import sys,time;sys.path.insert(0,'/tmp/claude-0/s/422581138469/scratchpad/dev')
import bpy,numpy as np, soil, soil_live as SL, tools_shapes as TS
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene; sc.render.fps=25; sc.frame_start=1; sc.frame_end=100
v,f=TS.plough(); me=bpy.data.meshes.new('PLOUGH'); me.from_pydata(v.tolist(),[],f.tolist()); ob=bpy.data.objects.new('PLOUGH',me); sc.collection.objects.link(ob)
def key(x,z,fr): ob.location=(x,0,z); ob.keyframe_insert('location',frame=fr)
key(0,1.0,1); key(0.3,0,25); key(3,0,100)
sc.frame_set(1)
lv=SL.start(sc,[ob],material=SL.sand_material())
def st(): return {k:(a.tobytes(),b.tobytes()) for k,(a,b) in lv.field.tiles.items()}
for fr in range(1,101): sc.frame_set(fr)
print('no path',lv.summary(), 'ms',np.median(SL.LOG['ms']),'sim',np.median(SL.LOG['sim']),'draw',np.median(SL.LOG['draw']))
lv.read_path(sc); sc.frame_set(100); A=st()
sc.frame_set(40); B=st(); sc.frame_set(100); print('scrub same',st()==A)
lv.marks={};lv.frame=None; sc.frame_set(40); print('fresh 40 same',st()==B); sc.frame_set(77); sc.frame_set(100); print('same via other way',st()==A)
print(lv.summary())
ob.location; 
for fc in ob.animation_data.action.layers[0].strips[0].channelbags[0].fcurves:
    if fc.array_index==1: fc.keyframe_points[2].co.y=0.8; fc.update()
sc.frame_set(90); print('stale',lv.path is None); print('first changed',lv.read_path(sc), lv.summary()); sc.frame_set(90); print(lv.summary())
# drag
sc.frame_set(100); n=len(SL.LOG['ms'])
B=st()
for i in range(20):
    ob.location=(3+0.05*i,0.8,0); bpy.context.view_layer.update()
print('drag changed',st()!=B,'steps',len(SL.LOG['ms'])-n, np.median(SL.LOG['ms'][n:]))
sc.frame_set(99); sc.frame_set(100); print('drag gone after frame change', st()==B, lv.path is None)
# is what is drawn what the sim holds?
lv=list(SL.LIVE.values())[0]
bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); bad=0
for key,slot in lv.shown.items():
    ev=bpy.data.objects[lv.tiles[slot]].evaluated_get(dg); z=np.empty(len(ev.data.vertices)*3,np.float32); ev.data.vertices.foreach_get("co",z)
    want=lv._tile_arrays(*key)[:,0]; got=z.reshape(-1,3)[:SL.N**2,2]
    bad=max(bad,float(np.abs(got-want).max()))
print("drawn = worked out, worst mm",bad*1000,"tiles",len(lv.shown),"polys ground",len(bpy.data.objects[lv.ground].evaluated_get(dg).data.polygons),"attrs",[a.name for a in ev.data.attributes], "mats",len(ev.data.materials))
