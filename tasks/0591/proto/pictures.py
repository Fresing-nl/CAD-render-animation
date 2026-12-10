"""Task 0591 prototype (branch only): pictures of the baked robot cell – Cycles on the processor.

* ``robot_cell_2560.png`` – one frame of the program (the block carried along the track), the tool point's whole path
  drawn as a thin orange line, 2560 x 1440;
* ``robot_cell_crop.png`` – a 100 % crop round the gripper;
* ``robot_strip.png`` – six moments of the cycle side by side (small);
* ``robot_cycle.mp4`` / ``.gif`` – the whole cycle, small.
"""
from __future__ import annotations

import math
import os
import subprocess
import time

import numpy as np

MM = 0.001


def _mat(bpy, name, rgb, emit=0.0, rough=0.5):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    if emit:
        b.inputs["Emission Color"].default_value = (*rgb, 1)
        b.inputs["Emission Strength"].default_value = emit
    return m


def stage(bpy, sc, plan, tcp):
    from mathutils import Vector
    # (the floor is the app's own "FR Floor", made by the import)
    # the tool point's path
    cu = bpy.data.curves.new("TCP path", "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = 0.003
    sp = cu.splines.new("POLY")
    ts = np.linspace(0, plan.duration, 1200)
    _q, _e, _g, T, _w = plan.sample(ts)
    pts = T[:, :3, 3] * MM
    sp.points.add(len(pts) - 1)
    sp.points.foreach_set("co", np.c_[pts, np.ones(len(pts))].ravel().tolist())
    ob = bpy.data.objects.new("TCP path", cu)
    sc.collection.objects.link(ob)
    cu.materials.append(_mat(bpy, "path", (1.0, 0.45, 0.05), emit=3.0))
    # light: sky + a sun + a soft key light
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.6, 0.66, 1)
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.55
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 3.0
    sun.data.angle = math.radians(8)
    sun.rotation_euler = (math.radians(50), math.radians(10), math.radians(35))
    sc.collection.objects.link(sun)
    key = bpy.data.objects.new("key", bpy.data.lights.new("key", "AREA"))
    key.data.energy = 700
    key.data.size = 3
    key.location = (2.5, -3.0, 4.0)
    key.rotation_euler = (math.radians(40), 0, math.radians(30))
    sc.collection.objects.link(key)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.lens = 35
    cam.location = Vector((3.55, -2.75, 2.2))
    d = Vector((1.3, 0.5, 0.9)) - cam.location
    cam.rotation_mode = "QUATERNION"
    cam.rotation_quaternion = d.to_track_quat("-Z", "Y")
    r = sc.render
    r.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.use_denoising = True
    sc.view_settings.view_transform = "AgX"
    return cam


def render(bpy, sc, path, w, h, samples, frame):
    sc.frame_set(frame)
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.resolution_percentage = 100
    sc.cycles.samples = samples
    sc.render.filepath = path
    t0 = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    return time.perf_counter() - t0


def make(bpy, sc, by, plan, tcp, times, a):
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector
    cam = stage(bpy, sc, plan, tcp)
    out = a.out
    log = {}
    f_mid = int(np.searchsorted(times, 4.0)) + 1          # the block carried, the track running
    if a.pictures:
        log["still_2560_s"] = render(bpy, sc, os.path.join(out, "robot_cell_2560.png"), 2560, 1440, a.samples, f_mid)
        g = Vector(np.array(by["GRIPPER BODY"].matrix_world.translation))
        # the gripper's middle in the picture
        sc.frame_set(f_mid)
        bpy.context.view_layer.update()
        gw = Vector((tcp[f_mid - 1, :3, 3] * MM).tolist())
        uv = world_to_camera_view(sc, cam, gw)
        cx, cy = int(uv.x * 2560), int((1 - uv.y) * 1440)
        x0, y0 = max(0, cx - 500), max(0, cy - 330)
        subprocess.run(["convert", os.path.join(out, "robot_cell_2560.png"), "-crop", f"1000x660+{x0}+{y0}", "+repage",
                        os.path.join(out, "robot_cell_crop.png")], check=True)
        del g
        tiles = []
        for k, t in enumerate((0.3, 1.8, 3.2, 5.0, 6.9, 8.6)):
            f = int(np.searchsorted(times, t)) + 1
            pth = os.path.join(out, f"strip_{k}.png")
            log[f"strip_{k}_s"] = render(bpy, sc, pth, 640, 360, 24, f)
            subprocess.run(["convert", pth, "-gravity", "NorthWest", "-pointsize", "22", "-fill", "white",
                            "-annotate", "+12+8", f"{t:.1f} s", pth], check=True)
            tiles.append(pth)
        subprocess.run(["convert", *tiles[:3], "+append", os.path.join(out, "_row1.png")], check=True)
        subprocess.run(["convert", *tiles[3:], "+append", os.path.join(out, "_row2.png")], check=True)
        subprocess.run(["convert", os.path.join(out, "_row1.png"), os.path.join(out, "_row2.png"), "-append",
                        os.path.join(out, "robot_strip.png")], check=True)
        for f in tiles + [os.path.join(out, "_row1.png"), os.path.join(out, "_row2.png")]:
            os.remove(f)
    if a.gif:
        frames_dir = os.path.join(out, "_frames")
        os.makedirs(frames_dir, exist_ok=True)
        t0 = time.perf_counter()
        n = 0
        for f in range(1, len(times) + 1, 2):
            render(bpy, sc, os.path.join(frames_dir, f"f{n:04d}.png"), 480, 270, 8, f)
            n += 1
        log["gif_frames"] = n
        log["gif_s_per_frame"] = (time.perf_counter() - t0) / n
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "12.5", "-i",
                        os.path.join(frames_dir, "f%04d.png"), "-pix_fmt", "yuv420p", "-vf", "fps=12.5",
                        os.path.join(out, "robot_cycle.mp4")], check=True)
        subprocess.run(["convert", "-delay", "8", "-loop", "0", os.path.join(frames_dir, "f*.png"), "-layers", "Optimize",
                        "-colors", "96", os.path.join(out, "robot_cycle.gif")], check=True)
    import json
    with open(os.path.join(out, "picture_times.json"), "w") as fh:
        json.dump(log, fh, indent=1)
    print(log)
