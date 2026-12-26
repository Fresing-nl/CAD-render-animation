"""Prep 0579b – measurements (bpy as a module, the web machine; no graphics card).

    ~/venv/bin/python tasks/0579b_prep/measure.py <scratch folder>

1. one frame of a video as a picture: (a) a helper IMAGE texture's ``image_user.frame_current`` + ``evaluate`` →
   ``Image.pixels``; (b) an 8 x 8 compositor render with an Image node at the frame (works, but replaces the user's
   Render Result); (c) ``Image.gl_load(frame=)`` – crashes Blender as a module (no GPU): not run, noted.
2. the carrier at the 100 MB limit: pack, save (plain / compressed), open, bytes out, write, memory.
Writes ``tasks/0579b_prep/results/measure.json``.
"""
import hashlib
import json
import os
import resource
import sys
import time

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "0579"))
from make_test_video import read_code  # noqa: E402

VIDEO = os.path.join(HERE, "..", "0579", "hmi_720p25.mp4")
OUT = sys.argv[-1]
RES = {}


def rss():
    return round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024)


def code(im):
    w, h = im.size
    a = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(a)
    return read_code(a.reshape(h, w, 4)[::-1, :, :3])


# 1a texture evaluate
img = bpy.data.images.load(VIDEO, check_existing=False)
tex = bpy.data.textures.new("still", "IMAGE")
tex.image = img
tex.image_user.frame_start, tex.image_user.frame_duration = 1, img.frame_duration
rows = []
for f in (0, 40, 299, 7, 150):
    t = time.perf_counter()
    tex.image_user.frame_current = f + 1
    tex.evaluate((0.5, 0.5, 0.0))
    got = code(img)
    rows.append({"frame": f, "read": got, "ms": round((time.perf_counter() - t) * 1000, 1)})
RES["still_texture_evaluate"] = rows
# 1b compositor render 8 x 8
sc = bpy.data.scenes.new("still")
sc.render.engine = "CYCLES"
sc.cycles.samples = 1
sc.render.resolution_x = sc.render.resolution_y = 8
ng = bpy.data.node_groups.new("still", "CompositorNodeTree")
sc.compositing_node_group = ng
n = ng.nodes.new("CompositorNodeImage")
img2 = bpy.data.images.load(VIDEO, check_existing=False)
n.image = img2
v = ng.nodes.new("CompositorNodeViewer")
ng.links.new(n.outputs["Image"], v.inputs[0])
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
sc.collection.objects.link(cam)
sc.camera = cam
rows = []
for f in (0, 40, 299, 7):
    n.frame_offset, n.frame_start, n.frame_duration = f, 1, img2.frame_duration
    t = time.perf_counter()
    bpy.ops.render.render(scene=sc.name)
    rows.append({"frame": f, "read": code(img2), "ms": round((time.perf_counter() - t) * 1000, 1)})
RES["still_compositor_8px"] = rows
RES["still_gl_load"] = "Image.gl_load(frame=) segfaults in Blender as a Python module (no GPU) – not usable"

# 2 carrier at 100 MB
size = 100 * 1024 * 1024
data = os.urandom(size)
rss0 = rss()
t = time.perf_counter()
im = bpy.data.images.new("FR video 100MB", 1, 1)
im.source = "FILE"
im.pack(data=data, data_len=len(data))
im.use_fake_user = True
r = {"pack_s": round(time.perf_counter() - t, 3), "rss_before_mb": rss0, "rss_after_pack_mb": rss()}
sha = hashlib.sha256(data).hexdigest()
del data
for comp in (False, True):
    p = os.path.join(OUT, f"carrier_{'c' if comp else 'p'}.blend")
    t = time.perf_counter()
    bpy.ops.wm.save_as_mainfile(filepath=p, compress=comp, copy=True)
    r[f"save_{'compressed' if comp else 'plain'}_s"] = round(time.perf_counter() - t, 3)
    r[f"file_{'compressed' if comp else 'plain'}_mb"] = round(os.path.getsize(p) / 1e6, 1)
t = time.perf_counter()
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, "carrier_c.blend"))
r["open_s"] = round(time.perf_counter() - t, 3)
im = bpy.data.images["FR video 100MB"]
t = time.perf_counter()
with open(os.path.join(OUT, "out.bin"), "wb") as f:
    f.write(im.packed_file.data)
r["write_out_s"] = round(time.perf_counter() - t, 3)
with open(os.path.join(OUT, "out.bin"), "rb") as f:
    r["same_bytes"] = hashlib.sha256(f.read()).hexdigest() == sha
r["rss_after_open_and_write_mb"] = rss()
RES["carrier_100mb"] = r
RES["machine"] = "Claude Code on the web, 4 cores, bpy 5.2.3 as a module, disk writes cached"
with open(os.path.join(HERE, "results", "measure.json"), "w") as f:
    json.dump(RES, f, indent=1)
print(json.dumps(RES, indent=1))
