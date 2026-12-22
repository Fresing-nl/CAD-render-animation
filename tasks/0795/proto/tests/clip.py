# clip.py <scene> <kind> <first> <last> <outdir> <samples> [part n]   a clip of the Live level in Cycles
import sys,os,time,math; sys.path.insert(0,os.environ.get('PROTO','/tmp/claude-0/s/422581138469/scratchpad/dev'))
import bpy,numpy as np, soil_live as SL, demo_scene as D
which,kind,a,b,out,sam=sys.argv[1:7]; a,b,sam=int(a),int(b),int(sam); step=int(os.environ.get("STEP","1")); part=int(os.environ.get("PART","0"))
sea=os.environ.get("SEA")=="1"; os.makedirs(out,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
d=D.set_up(sc,which,kind,use_app=False,frames=170,speed=0.75); D.key_plain(sc,d,which=which); sc.frame_set(1)
lv=SL.start(sc,d['tools'],kind=kind,base=D.hills,press=d['press'],rect=(-12,-12,17,12),material=SL.sand_material(kind))
lv.read_path(sc); D.light(sc)
(D.under_water(sc,d) if sea else None)
x=d['length']*.6
if sea: D.camera(sc,(x-0.7,-0.05,0.1),(x+1.9,-4.4,1.9),34)
elif which=='trencher': D.camera(sc,(x-0.55,-0.15,0.05),(x-4.3,-3.0,2.0),38)
else: D.camera(sc,(x-1.2,-0.75,0.15),(x-4.7,-3.0,1.35),36)
r=sc.render; r.engine='CYCLES'; sc.cycles.samples=sam; sc.cycles.use_denoising=True; sc.cycles.device='CPU'; sc.cycles.max_bounces=4; sc.cycles.volume_bounces=0
r.resolution_x,r.resolution_y=[int(v) for v in os.environ.get("RES","960x540").split("x")]; r.image_settings.file_format='PNG'; r.threads_mode='FIXED'; r.threads=int(os.environ.get("THR","2")); r.use_persistent_data=False
for f in range(a+part,b+1,step):
    p=os.path.join(out,"%04d.png"%f)
    if os.path.exists(p): continue
    t=time.time(); sc.frame_set(f)
    if sea: D.cloud(sc,d,f)
    t1=time.time(); r.filepath=p; bpy.ops.render.render(write_still=True); print(which,kind,f,"sim %.2f render %.1f"%(t1-t,time.time()-t1),flush=True)
