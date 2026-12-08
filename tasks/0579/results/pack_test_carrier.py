import bpy, os, sys, hashlib, time
S="/tmp/claude-0/s/573057916755/scratchpad/pack"
mode=sys.argv[-1]
if mode=="make":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    res={}
    # carrier 1: an image datablock, source FILE, packed
    im=bpy.data.images.load(S+"/v.mp4"); im.source="FILE"; im.name="carrier_image"
    try: im.pack(); res["image"]=bool(im.packed_file)
    except Exception as e: res["image"]=str(e)[:60]
    # carrier 2: a sound datablock
    try:
        sd=bpy.data.sounds.load(S+"/v.mp4"); sd.name="carrier_sound"; sd.pack(); res["sound"]=bool(sd.packed_file)
    except Exception as e: res["sound"]=str(e)[:60]
    im.use_fake_user=True
    bpy.data.sounds["carrier_sound"].use_fake_user=True
    print("MADE",res); bpy.ops.wm.save_as_mainfile(filepath=S+"/c.blend"); print("BLEND", os.path.getsize(S+"/c.blend"))
else:
    t=time.perf_counter()
    bpy.ops.wm.open_mainfile(filepath=S+"/c.blend")
    src=hashlib.sha256(open(S+"/v.mp4","rb").read()).hexdigest()
    for kind,coll in (("image",bpy.data.images),("sound",bpy.data.sounds)):
        for d in coll:
            pf=d.packed_file
            if not pf: print("CARRIER",kind,"no packed data"); continue
            t=time.perf_counter(); b=bytes(pf.data); dt=time.perf_counter()-t
            print("CARRIER",kind,len(b),"same" if hashlib.sha256(b).hexdigest()==src else "DIFFERENT", f"{dt*1000:.0f} ms")
