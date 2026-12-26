"""Task 0579 step 1: how Blender 5.2.3 plays a movie on a surface – measured in bpy (the venv's module, Cycles CPU).

One plane 16:9 with an emission material whose Image Texture holds the test video (make_test_video.py), an
orthographic camera that sees exactly the plane, 320 x 180 renders. Each render is read back to the video frame it
shows by the code strip (make_test_video.read_code). Cases:

  map        scene frame -> video frame for frame_start / frame_offset / frame_duration / cyclic / auto refresh
  keys       frame_offset keyed (pause = linear keys, go on = constant) – the screen's start / pause / go on
  fps        a 30 / 60 fps video in a 25 fps film: 1:1 (slower) and with keys that map by time
  seek       frames rendered in a shuffled order (scrubbing backwards) – the right frame every time?
  ends       before the start and after the end: first frame / last frame / loop / black?
  driver     a simple-expression driver on frame_offset (scripts-off safe?)
  cost       render time per frame: a still PNG against 720p / 1080p / 4K video, one and four screens; memory
  missing    the file is gone: what renders

    ~/venv/bin/python tasks/0579/exp_playback.py <video dir> <out dir> [cases…]
"""
from __future__ import annotations

import json
import os
import random
import resource
import sys
import time

import bpy
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(__file__))
import make_test_video as mtv  # noqa: E402

VID, OUT = sys.argv[1], sys.argv[2]
CASES = sys.argv[3:] or ["map", "keys", "fps", "seek", "ends", "driver", "cost", "missing", "sequence"]
os.makedirs(OUT, exist_ok=True)
RES = {}


def rss_mb():
    with open("/proc/self/status") as f:
        for ln in f:
            if ln.startswith("VmRSS"):
                return int(ln.split()[1]) / 1024
    return 0.0


def fresh(fps=25):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 1
    sc.cycles.use_denoising = False
    sc.cycles.max_bounces = 0
    sc.render.resolution_x, sc.render.resolution_y = 320, 180
    sc.render.resolution_percentage = 100
    sc.render.fps = fps
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "Standard"
    sc.frame_start, sc.frame_end = 1, 400
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 1.6
    cam.location = (0, 0, 5)
    sc.collection.objects.link(cam)
    sc.camera = cam
    return sc


def screen(sc, path, name="screen", x=0.0, y=0.0, w=1.6, h=0.9, source=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(name="UVMap")
    for li, (u, v) in zip(range(4), [(0, 0), (1, 0), (1, 1), (0, 1)]):
        uv.data[li].uv = (u, v)
    ob = bpy.data.objects.new(name, me)
    ob.location = (x, y, 0)
    sc.collection.objects.link(ob)
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.name = "Movie"
    tex.interpolation = "Closest"
    img = bpy.data.images.load(path, check_existing=True)
    if source:
        img.source = source
    tex.image = img
    iu = tex.image_user
    iu.frame_duration = img.frame_duration
    iu.frame_start = 1
    iu.frame_offset = 0
    nt.links.new(tex.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    me.materials.append(mat)
    return ob, tex


def shot(sc, f, tag="r", crop=None):
    sc.frame_set(f)
    p = os.path.join(OUT, "tmp", f"{tag}.png")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    sc.render.filepath = p
    t = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    dt = time.perf_counter() - t
    a = np.asarray(Image.open(p).convert("RGB"))
    if crop:
        a = a[crop[1]:crop[3], crop[0]:crop[2]]
    try:
        return mtv.read_code(a), dt, a
    except Exception:
        return None, dt, a


def code(sc, f, **k):
    return shot(sc, f, **k)[0]


def v(name):
    return os.path.join(VID, name)


if "map" in CASES:
    r = {}
    for auto in (False, True):
        sc = fresh()
        ob, tex = screen(sc, v("hmi_720p25.mp4"))
        tex.image_user.use_auto_refresh = auto
        r[f"plain auto={auto}"] = {f: code(sc, f) for f in (1, 2, 10, 50)}
    sc = fresh()
    ob, tex = screen(sc, v("hmi_720p25.mp4"))
    tex.image_user.frame_start = 20
    r["frame_start=20"] = {f: code(sc, f) for f in (1, 19, 20, 21, 60)}
    tex.image_user.frame_start = 1
    tex.image_user.frame_offset = 30
    r["frame_offset=30"] = {f: code(sc, f) for f in (1, 2, 50)}
    RES["map"] = r
    print("map", r, flush=True)

if "keys" in CASES:
    # play from 0:00 at frame 1; pause at frame 26 (video 1 s) for 25 frames; go on at 51; jump to 0:08 at frame 76
    sc = fresh()
    ob, tex = screen(sc, v("hmi_720p25.mp4"))
    nt = tex.id_data
    path = 'nodes["Movie"].image_user.frame_offset'
    iu = tex.image_user

    def key(f, off, interp):
        iu.frame_offset = off
        nt.keyframe_insert(path, frame=f)
        fc = nt.animation_data.action.fcurves.find(path) if hasattr(nt.animation_data.action, "fcurves") else None
        return fc

    key(1, 0, "CONSTANT")
    key(26, 0, "LINEAR")      # pause starts: offset falls by one per frame
    key(51, -25, "CONSTANT")  # go on: offset held
    key(75, -25, "CONSTANT")
    key(76, 125, "CONSTANT")  # jump: video frame 200 (8 s) at scene frame 76
    # interpolation per key
    ad = nt.animation_data
    fcs = []
    act = ad.action
    if hasattr(act, "fcurves"):
        fcs = list(act.fcurves)
    else:  # 5.x layered actions
        for layer in act.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    fcs += list(cb.fcurves)
    fc = [c for c in fcs if c.data_path == path][0]
    want = {1: "CONSTANT", 26: "LINEAR", 51: "CONSTANT", 75: "CONSTANT", 76: "CONSTANT"}
    for kp in fc.keyframe_points:
        kp.interpolation = want[int(round(kp.co[0]))]
    frames = [1, 10, 25, 26, 27, 40, 50, 51, 52, 60, 75, 76, 77, 90]
    got = {f: code(sc, f) for f in frames}
    expect = {1: 0, 10: 9, 25: 24, 26: 25, 27: 25, 40: 25, 50: 25, 51: 25, 52: 26, 60: 34, 75: 49, 76: 200,
              77: 201, 90: 214}
    RES["keys"] = {"got": got, "expect": expect, "ok": got == expect, "action": type(act).__name__,
                   "slot": bool(getattr(ad, "action_slot", None))}
    print("keys", RES["keys"], flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "tmp", "keys.blend"))

if "driver" in CASES:
    sc = fresh()
    ob, tex = screen(sc, v("hmi_720p25.mp4"))
    nt = tex.id_data
    fc = nt.driver_add('nodes["Movie"].image_user.frame_offset')
    d = fc.driver
    d.type = "SCRIPTED"
    var = d.variables.new()
    var.name = "p"
    var.type = "SINGLE_PROP"
    var.targets[0].id_type = "OBJECT"
    var.targets[0].id = ob
    var.targets[0].data_path = '["fr_play"]'
    ob["fr_play"] = 40.0
    d.expression = "p - frame"
    got = {f: code(sc, f) for f in (1, 10, 30)}
    RES["driver"] = {"simple": d.is_simple_expression, "got": got,
                     "note": "offset = p - frame holds the video at frame p (a pause by a driver)"}
    print("driver", RES["driver"], flush=True)

if "fps" in CASES:
    r = {}
    for name in ("hmi_720p30.mp4", "hmi_720p60.mp4"):
        sc = fresh(25)
        ob, tex = screen(sc, v(name))
        img = tex.image
        r[name] = {"image.fps": getattr(img, "fps", None), "frame_duration": img.frame_duration,
                   "plain": {f: code(sc, f) for f in (1, 26, 51)}}
        # by time: offset(f) = (f-1) * (vfps/25 - 1), linear keys from frame 1 to 301
        vf = 30 if "30" in name else 60
        nt = tex.id_data
        path = 'nodes["Movie"].image_user.frame_offset'
        tex.image_user.frame_offset = 0
        nt.keyframe_insert(path, frame=1)
        tex.image_user.frame_offset = int(round(300 * (vf / 25 - 1)))
        nt.keyframe_insert(path, frame=301)
        act = nt.animation_data.action
        fcs = []
        for layer in act.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    fcs += list(cb.fcurves)
        for kp in fcs[0].keyframe_points:
            kp.interpolation = "LINEAR"
        r[name]["by_time"] = {f: (code(sc, f), round((f - 1) * vf / 25, 2)) for f in (1, 26, 51, 76)}
    RES["fps"] = r
    print("fps", r, flush=True)

if "seek" in CASES:
    sc = fresh()
    ob, tex = screen(sc, v("hmi_720p25.mp4"))
    rnd = random.Random(5)
    fr = [rnd.randint(1, 300) for _ in range(20)] + list(range(120, 100, -3))
    bad = []
    for f in fr:
        c = code(sc, f)
        if c != f - 1:
            bad.append((f, c))
    RES["seek"] = {"frames": len(fr), "wrong": bad}
    print("seek", RES["seek"], flush=True)

if "ends" in CASES:
    r = {}
    for cyc in (False, True):
        sc = fresh()
        ob, tex = screen(sc, v("hmi_720p25.mp4"))
        tex.image_user.frame_start = 11
        tex.image_user.use_cyclic = cyc
        res = {}
        for f in (1, 10, 11, 310, 311, 320):
            c, dt, a = shot(sc, f)
            res[f] = c if c is not None else f"mean {a.mean():.1f}"
        r[f"cyclic={cyc}"] = res
    RES["ends"] = r
    print("ends", r, flush=True)

if "sequence" in CASES:
    sc = fresh()
    seq = os.path.join(VID, "hmi_720p25_frames", "0000.png")
    if os.path.exists(seq):
        ob, tex = screen(sc, seq, source="SEQUENCE")
        tex.image_user.frame_duration = 300
        RES["sequence"] = {f: code(sc, f) for f in (1, 50, 200)}
        print("sequence", RES["sequence"], flush=True)

if "missing" in CASES:
    import shutil
    tmp = os.path.join(OUT, "tmp", "gone.mp4")
    shutil.copy(v("hmi_720p25.mp4"), tmp)
    sc = fresh()
    ob, tex = screen(sc, tmp)
    c1 = code(sc, 5)
    img = tex.image
    os.remove(tmp)
    img.reload()
    c, dt, a = shot(sc, 6)
    RES["missing"] = {"before": c1, "after_code": c, "mean_rgb": [round(float(x), 1) for x in a.reshape(-1, 3).mean(0)],
                      "has_data": img.has_data}
    print("missing", RES["missing"], flush=True)

if "cost" in CASES:
    r = {}
    still = os.path.join(VID, "hmi_720p25_frames", "0075.png")
    setups = [("still png", [still], None), ("720p", ["hmi_720p25.mp4"], None), ("1080p", ["hmi_1080p25.mp4"], None),
              ("4K", ["hmi_2160p25.mp4"], None), ("4 x 1080p", ["hmi_1080p25.mp4"] * 4, None),
              ("4 x 1080p, 4 files", ["hmi_1080p25.mp4", "hmi_1080p25_b.mp4", "hmi_1080p25_c.mp4",
                                       "hmi_1080p25_d.mp4"], None)]
    for label, files, _ in setups:
        files = [f if os.path.isabs(f) else v(f) for f in files]
        if not all(os.path.exists(f) for f in files):
            continue
        sc = fresh()
        sc.cycles.samples = 1
        sc.render.resolution_x, sc.render.resolution_y = 640, 360
        for k, f in enumerate(files):
            if len(files) == 1:
                screen(sc, f, name=f"s{k}")
            else:
                ob, tex = screen(sc, f, name=f"s{k}", x=(k % 2 - 0.5) * 0.8, y=(k // 2 - 0.5) * 0.45, w=0.78, h=0.44)
                tex.image_user.frame_offset = 7 * k
        m0 = rss_mb()
        shot(sc, 1)
        times = []
        for f in range(2, 42):
            times.append(shot(sc, f)[1])
        ts = sorted(times)
        r[label] = {"median_s": round(ts[len(ts) // 2], 3), "max_s": round(ts[-1], 3), "rss_mb": round(rss_mb()),
                    "rss_growth_mb": round(rss_mb() - m0)}
        print("cost", label, r[label], flush=True)
    RES["cost"] = r
    RES["cpu"] = open("/proc/cpuinfo").read().split("model name")[1].split("\n")[0].strip(": ")
    RES["threads"] = os.cpu_count()

with open(os.path.join(OUT, "exp_playback_" + "_".join(CASES) + ".json"), "w") as f:
    json.dump(RES, f, indent=1, default=str)
print("done")
