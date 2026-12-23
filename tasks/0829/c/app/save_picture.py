"""0829c: a finished picture saved (a) onto a disk that gets full, (b) with Save picture… and a name typed without its
ending while that file is there. Usage: ~/venv/bin/python save_picture.py <folder on a small disk>  (blender as bpy)"""
import os, sys, tempfile
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), *[".."] * 4))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tests")]
import bpy
import fresing_render
bpy.ops.wm.read_factory_settings(use_empty=True)
fresing_render.register()
from fresing_render.blender import last_picture as LP, render as R, cameras
import numpy as np
small = sys.argv[1]
sc = bpy.context.scene
s = sc.fresing
sc.render.engine = "CYCLES"; sc.cycles.samples = 1; sc.cycles.device = "CPU"; sc.cycles.use_denoising = False
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 900, 700, 100
cam = bpy.data.objects.new("C", bpy.data.cameras.new("C")); sc.collection.objects.link(cam); sc.camera = cam
w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True       # noise: a picture that does not compress
nt = w.node_tree; t = nt.nodes.new("ShaderNodeTexWhiteNoise"); g = nt.nodes.new("ShaderNodeTexCoord")
nt.links.new(g.outputs["Generated"], t.inputs["Vector"]); nt.links.new(t.outputs["Color"], nt.nodes["Background"].inputs[0])
bpy.ops.render.render(scene=sc.name)

def readable(p):
    try:
        im = bpy.data.images.load(p, check_existing=False)
        n = im.size[0]
        px = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(px)
        bpy.data.images.remove(im)
        rows = px.reshape(-1, n, 4)[:, :, :3].max(axis=(1, 2))
        return f"{n} px wide, {int((rows > 0).sum())} of {len(rows)} rows hold a picture"
    except Exception as e:
        return f"cannot be opened ({e})"

for kind, back in (("PNG", "KEEP"), ("PNG", "COLOR"), ("JPEG", "KEEP")):
    s.out_file_type = kind
    rcp = R.recipe(sc, s); rcp["background"] = back; rcp["fin"] = None
    for old in os.listdir(small):
        os.remove(os.path.join(small, old))
    with open(os.path.join(small, "fill"), "wb") as f:              # what other programs left: ~400 KB free
        f.write(b"x" * (1100 * 1024))
    final = os.path.join(small, "Front" + R.ending(rcp))
    os.environ.pop("X", None)
    try:
        out, refused = R.save_picture(sc, rcp, final)
        there = os.path.exists(out)
        print(f"[0829c] full disk, {kind} {back}: says saved to {out} (refused: {refused!r}); size {os.path.getsize(out) if there else None}; {readable(out)}")
    except Exception as e:
        print(f"[0829c] full disk, {kind} {back}: not saved: {e!r}; left there: {[(n, os.path.getsize(os.path.join(small, n))) for n in os.listdir(small)]}")

# (c) the earlier picture of that name, when the new save is refused half way
s.out_file_type = "PNG"
for old in os.listdir(small):
    os.remove(os.path.join(small, old))
rcp = R.recipe(sc, s); rcp["background"] = "COLOR"; rcp["fin"] = None
final = os.path.join(small, "Front.png")
good = bpy.data.images.new("good", 200, 150); good.filepath_raw = final; good.file_format = "PNG"; good.save()
was = os.path.getsize(final); print("[0829c] earlier Front.png:", was, "bytes;", readable(final))
with open(os.path.join(small, "fill"), "wb") as f:
    f.write(b"x" * (1100 * 1024))
try:
    out, refused = R.save_picture(sc, rcp, final)
    print("[0829c] new save went to", out, "because", refused)
except Exception as e:
    print("[0829c] new save refused:", repr(e))
print("[0829c] earlier Front.png now:", os.path.getsize(final) if os.path.exists(final) else "gone", ";", readable(final))

# (b)
d = tempfile.mkdtemp()
old = os.path.join(d, "Front.png")
with open(old, "wb") as f:
    f.write(b"the customer's approved picture")
LP.COUNT[LP.uid(sc)] = 1
s.out_file_type = "PNG"
LP.ended(sc, "unsaved", "Not saved: test", recipe=dict(R.recipe(sc, s), fin=None, background="KEEP"), final=os.path.join(d, "x.png"))
LP.COUNT[LP.uid(sc)] = 1
r = bpy.ops.fresing.save_picture("EXEC_DEFAULT", filepath=os.path.join(d, "Front"))
print("[0829c] Save picture… with the name 'Front' while Front.png is there:", r, "| Front.png is now", os.path.getsize(old), "bytes (was 31); files:", os.listdir(d))
