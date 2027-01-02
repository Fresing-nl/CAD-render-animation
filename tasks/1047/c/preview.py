"""Fixed-camera study. Render the set once in Cycles. Sample the live Blender instances for every frame."""
import ctypes as C
from pathlib import Path
import subprocess

import bpy
import numpy as np
from PIL import Image


def movie(scene, work, shot):
    lib = work/"preview.so"
    subprocess.run(["g++", "-shared", "-fPIC", "-O3", str(Path(__file__).with_name("swim.cpp")), "-o", str(lib)], check=True)
    raster = C.CDLL(str(lib))
    w, h = 1536, 864
    plate = np.asarray(Image.open(work/(shot+"-base.jpg")).resize((w, h)), float)
    scene.frame_set(1)
    camera = scene.camera
    lens = camera.data.lens*w/36.
    cam = np.ascontiguousarray(camera.matrix_world.inverted(), np.float32)
    y, x = np.indices((h, w))
    rays = np.stack(((x-w*.5)/lens, (h*.5-y)/lens, -np.ones_like(x)), -1) @ np.array(camera.matrix_world)[:3, :3].T
    depth = -camera.location.z/np.minimum(rays[:, :, 2], -.001)
    if shot == "pile":
        dx, dy = rays[:, :, 0], rays[:, :, 1]
        a = dx*dx+dy*dy
        d = (5*dy)**2-a*(25-.565**2)
        depth = np.where(d < 0, depth, (5*dy-np.sqrt(np.maximum(0, d)))/a)
    fog = np.exp(-.137*np.maximum(depth-1.6, 0))
    water = np.array([13, 79, 84])
    plate = water+(plate*[.85, .96, .95]-water)*fog[:, :, None]
    plate *= (1-.105*((x/w-.5)**2+(y/h-.5)**2)*2)[:, :, None]
    plate = np.ascontiguousarray(plate, np.uint8)
    depth = np.ascontiguousarray(depth, np.float32)
    out = np.empty((h//2, w//2, 3), np.uint8)
    cache = {}

    def ptr(a):
        assert a.flags.c_contiguous
        return C.c_void_p(a.ctypes.data)

    def geometry(ob):
        if ob.name not in cache:
            me = ob.data
            me.calc_loop_triangles()
            def get(items, attr, size, dtype=np.float32):
                data = np.empty(len(items)*size, dtype)
                items.foreach_get(attr, data)
                return data.reshape(-1, size)
            data = np.hstack([get(me.vertices, "co", 3), get(me.vertices, "normal", 3),
                              get(me.attributes["col"].data, "color", 4)])
            cache[ob.name] = data, get(me.loop_triangles, "vertices", 3, np.int32)
        return cache[ob.name]

    args = ["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "768x432",
            "-framerate", "24", "-i", "-", "-c:v", "libx264", "-crf", "15", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart", str(work/(shot+".mp4"))]
    with subprocess.Popen(args, stdin=subprocess.PIPE) as encoder:
        for i in range(240):
            scene.frame_set(i+1)
            raster.start(w, h, ptr(plate), ptr(depth))
            for ins in bpy.context.evaluated_depsgraph_get().object_instances:
                if not ins.is_instance:
                    continue
                ob = ins.object
                data, tri = geometry(ob)
                transform = np.ascontiguousarray(ins.matrix_world, np.float32)
                mode = 3 if "sand" in ob.name else 1 if "Plaice" in ob.name else 0
                for flag in ([2, 1] if mode == 1 else [mode]):
                    raster.draw(len(data), ptr(data), len(tri), ptr(tri), ptr(transform), ptr(cam), C.c_float(lens), flag)
            raster.resolve(ptr(out))
            if i in (0, 100, 150):
                Image.fromarray(out).save(work/f"{shot}-preview{i}.jpg", quality=94)
            encoder.stdin.write(out.tobytes())
        encoder.stdin.close()
        assert encoder.wait() == 0
