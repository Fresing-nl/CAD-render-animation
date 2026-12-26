"""0835b item 4: do video, queue frame, 3D page's file writer, project save/backup, "also" copy say saved on a full disk?"""
import os, sys, shutil
R=os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); sys.path[:0]=[R]
import bpy, addon_utils, numpy as np, fresing_render
bpy.ops.wm.read_factory_settings(use_empty=True); addon_utils.enable("cycles"); fresing_render.register()
from fresing_render.blender import queue as Q, backups as B, render as RR
small=sys.argv[1]; tmp=sys.argv[2]
def fill(kb):
    for n in os.listdir(small):
        p=os.path.join(small,n); shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)
    open(os.path.join(small,"fill"),"wb").write(b"x"*(shutil.disk_usage(small).free-kb*1024))
def say(*a): print("[0835b]",*a,flush=True)
# video: 40 noise frames elsewhere, the mp4 made in a frames folder on the small disk
rng=np.random.default_rng(1)
fr=os.path.join(tmp,"frames"); os.makedirs(fr,exist_ok=True)
for i in range(1,41):
    im=bpy.data.images.new("n",320,240); im.pixels.foreach_set(rng.random(320*240*4,dtype=np.float32)); im.filepath_raw=os.path.join(fr,f"frame_{i:04d}.png"); im.file_format="PNG"; im.save(); bpy.data.images.remove(im)
good=Q.encode_mp4(fr,os.path.join(tmp,"good.mp4"),320,240,25,last=40); say("video with room:",os.path.getsize(good))
fill(300)
f2=os.path.join(small,"f"); os.makedirs(f2); old=os.path.join(small,"film.mp4"); open(old,"wb").write(b"old")
for i in range(1,41): os.symlink(os.path.join(fr,f"frame_{i:04d}.png"),os.path.join(f2,f"frame_{i:04d}.png"))
try:
    out=Q.encode_mp4(f2,os.path.join(small,"film.mp4"),320,240,25,last=40); data=open(out,"rb").read()
    say("video on a full disk: says made; bytes",len(data),"index (moov) in it:",b"moov" in data)
except BaseException as e: say("video on a full disk: refused:",repr(e)[:200],"left:",sorted(os.listdir(small)),"older one:",open(old,"rb").read())
# a queued frame
sc=bpy.context.scene; sc.render.engine="CYCLES"; sc.cycles.samples=1; sc.cycles.use_denoising=False
sc.render.resolution_x,sc.render.resolution_y=600,400
c=bpy.data.objects.new("C",bpy.data.cameras.new("C")); sc.collection.objects.link(c); sc.camera=c
w=sc.world=bpy.data.worlds.new("W"); nt=w.node_tree; a=nt.nodes.new("ShaderNodeTexWhiteNoise"); g=nt.nodes.new("ShaderNodeTexCoord")
nt.links.new(g.outputs["Generated"],a.inputs["Vector"]); nt.links.new(a.outputs["Color"],next(n for n in nt.nodes if n.type=="BACKGROUND").inputs[0])
sc.render.image_settings.color_depth="8"
fill(200); f=os.path.join(small,"frame_0001.png")
try:
    Q._render_frame(sc,{"composite":False,"color":(0,0,0)},1,f)
    try: RR.picture_file.check(f); ok="whole"
    except Exception as e: ok=repr(e)
    say("queue frame: counted as done; bytes",os.path.getsize(f),ok)
except BaseException as e: say("queue frame: refused:",repr(e)[:200],"left:",sorted(os.listdir(small)))
# project copy (backup)
bpy.data.meshes.new("big").vertices.add(200000); bpy.data.meshes["big"].use_fake_user=True
bpy.data.meshes["big"].vertices.foreach_set("co",rng.random(600000,dtype=np.float32))
fill(300); p=os.path.join(small,"b.blend")
try:
    B.write_copy(p); say("backup: says written; bytes",os.path.getsize(p) if os.path.exists(p) else None)
except BaseException as e: say("backup: refused:",repr(e)[:200],"left:",os.listdir(small))
try: say("backup.make checks room first:", B.core.FREE_FACTOR)
except Exception as e: pass
# Python writers (3D page, zip, also-copy): short write raises?
fill(100)
try:
    with open(os.path.join(small,"x.part"),"wb") as fh: fh.write(b"y"*400000)
    say("python write: silent")
except OSError as e: say("python write (3D page, zip, copy) raises:",e)
