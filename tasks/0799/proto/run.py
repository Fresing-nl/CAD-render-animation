"""Study 0799: one case, measured inside a real Blender with a window (big.py = the ideas).

  blender -p 0 0 1920 1080 --app-template fresing_render <project with a model>.blend --python run.py -- \
      <out folder> <site m> <plants> [cycles] [eevee] [quick]
Writes <out>/<site>_<plants>.json and pictures. Then Blender closes."""
import json
import math
import os
import platform
import statistics
import sys
import time
import traceback

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import big  # noqa: E402

A = sys.argv[sys.argv.index("--") + 1:]
OUT, SITE, PLANTS, FLAGS = A[0], float(A[1]), int(A[2]), set(A[3:])
TAG = f"{SITE:g}m_{PLANTS // 1000}k"
BOX = 3.0 if "quick" in FLAGS else 10.0                             # s at most per way of drawing
LIMIT = 170.0 if "kit" in FLAGS else 1e9                             # s for a whole case on the owner's PC
CLEAR = 75.0                                                        # m round the machine without plants
RES = {"site_m": SITE, "asked": PLANTS, "blender": bpy.app.version_string, "cpu": platform.processor(), "ways": {}}


def app():
    import importlib
    base = next(m[: -len(".core.scatter")] for m in list(sys.modules) if m.endswith(".core.scatter"))
    return [importlib.import_module(base + n) for n in (".blender.maker_scatter", ".blender.maker_terrain",
                                                         ".core.scatter", ".core.terrain", ".blender.build")]


def ram():
    """This program's memory now, MB."""
    if os.path.isfile("/proc/self/statm"):
        return round(int(open("/proc/self/statm").read().split()[1]) * os.sysconf("SC_PAGE_SIZE") / 1048576)
    import ctypes
    import ctypes.wintypes as w

    class P(ctypes.Structure):
        _fields_ = [("cb", w.DWORD), ("pf", w.DWORD)] + [(n, ctypes.c_size_t) for n in "abcdefgh"]
    p = P()
    p.cb = ctypes.sizeof(P)
    fn = ctypes.windll.psapi.GetProcessMemoryInfo
    fn.argtypes = [w.HANDLE, ctypes.POINTER(P), w.DWORD]
    k = ctypes.windll.kernel32.GetCurrentProcess
    k.restype = w.HANDLE
    fn(k(), ctypes.byref(p), p.cb)
    return round(p.b / 1048576)


def view3d():
    best = None
    for win in bpy.context.window_manager.windows:
        for a in win.screen.areas:
            for r in a.regions:
                if a.type == "VIEW_3D" and r.type == "WINDOW" and (best is None or r.width * r.height > best[3]):
                    best = (win, a, r, r.width * r.height)
    return best[:3]


def on_draw():
    import gpu
    gpu.state.active_framebuffer_get().read_color(0, 0, 1, 1, 4, 0, "UBYTE")        # wait for the finished picture


def look(rv, eye, yaw, pitch):
    from mathutils import Euler, Vector
    q = Euler((math.radians(90 + pitch), 0, math.radians(yaw))).to_quaternion()
    rv.view_perspective, rv.view_rotation, rv.view_distance = "PERSP", q, 10.0
    rv.view_location = Vector(eye) + q @ Vector((0, 0, -10.0))


def draw(w, a, r):
    with bpy.context.temp_override(window=w, area=a, region=r):
        t = time.perf_counter()
        bpy.ops.wm.redraw_timer(type="DRAW", iterations=1)
        return (time.perf_counter() - t) * 1000.0


def turning(w, a, r, eye, yaw, pitch, n=40):
    rv = a.spaces.active.region_3d
    look(rv, eye, yaw, pitch)
    first = draw(w, a, r)
    draw(w, a, r)
    ms, t0 = [], time.perf_counter()
    for k in range(n):
        look(rv, eye, yaw + 3.0 * (k % 20 - 10), pitch)
        ms.append(draw(w, a, r))
        if time.perf_counter() - t0 > BOX and k >= 3:
            break
    look(rv, eye, yaw, pitch)
    draw(w, a, r)
    m = statistics.median(ms)
    return {"first_ms": round(first), "ms": round(m, 1), "per_s": round(1000 / m, 2), "pictures": len(ms)}


def shot(w, a, r, name):
    """The view's picture drawn off the screen, saved; returns it as an array."""
    import gpu
    sp, rv = a.spaces.active, a.spaces.active.region_3d
    off = gpu.types.GPUOffScreen(r.width, r.height)
    ov, sp.overlay.show_overlays = sp.overlay.show_overlays, False
    with bpy.context.temp_override(window=w, area=a, region=r):
        off.draw_view3d(bpy.context.scene, bpy.context.view_layer, sp, r, rv.view_matrix, rv.window_matrix,
                        do_color_management=True)
        buf = off.texture_color.read()
    buf.dimensions = r.width * r.height * 4
    px = np.array(buf, dtype=np.float32)
    px = px / 255.0 if px.max() > 1.5 else px
    off.free()
    sp.overlay.show_overlays = ov
    px[3::4] = 1.0
    im = bpy.data.images.new("shot", r.width, r.height)
    im.pixels.foreach_set(px)
    im.filepath_raw, im.file_format = os.path.join(OUT, f"{TAG}_{name}.png"), "PNG"
    im.save()
    bpy.data.images.remove(im)
    return px.reshape(r.height, r.width, 4)[:, :, :3].copy()


def set_layers(S, MS, MT, scene, t):
    import dataclasses
    out = []
    side = t.rect[2] - t.rect[0]
    for base, share, r in (("broadleaf", 0.4, 3.0), ("bush", 0.6, 0.8)):
        k = S.KINDS[base]
        cell = math.sqrt((side * side - math.pi * CLEAR ** 2) / (PLANTS * share))
        S.KINDS[base] = dataclasses.replace(k, cell=cell, grows={g: 1.0 for g in ("grass", "mud", "sand", "gravel",
                                            "rock", "snow", "asphalt", "concrete")}, up_min=0.0, reach=min(k.reach, 2.0))
        lid = MS.add_layer(scene, base).id
        X, Y = t.grid(t._all())                     # a clearing round the machine, as on a site
        cx, cy = (t.rect[0] + t.rect[2]) / 2, (t.rect[1] + t.rect[3]) / 2
        t.channels[S.PREFIX + lid][:] = (np.hypot(X - cx, Y - cy) > CLEAR).astype(np.float32)
        out.append((lid, k.height, r, base == "broadleaf"))
    t.touch()
    t0 = time.perf_counter()
    MT.update(scene)
    RES["plants_worked_out_s"] = round(time.perf_counter() - t0, 2)
    return [(lid, MS.live(scene).layer_points(lid), h, r, tree) for lid, h, r, tree in out]


def cycles(scene, eye, yaw, pitch, name):
    from mathutils import Euler
    cam = scene.camera
    cam.rotation_mode = "XYZ"
    cam.matrix_world.identity()
    cam.location, cam.rotation_euler = eye, Euler((math.radians(90 + pitch), 0, math.radians(yaw)))
    cam.data.lens, cam.data.clip_end = 35.0, 10000.0
    peak = {"m": 0.0}

    def st(s, *_):
        for q in str(s).split("|"):
            q = q.strip()
            if q.startswith("Mem:"):
                v = q[4:].split(",")[0].strip()
                try:
                    peak["m"] = max(peak["m"], float(v[:-1]) * (1024 if v[-1] == "G" else 1))
                except ValueError:
                    pass
    bpy.app.handlers.render_stats.append(st)
    scene.render.filepath = os.path.join(OUT, f"{TAG}_cycles_{name}.png")
    t = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    s = time.perf_counter() - t
    bpy.app.handlers.render_stats.remove(st)
    return {"s": round(s, 1), "mem_mb": round(peak["m"])}


def measure():
    import gpu
    MS, MT, S, T, build = app()
    scene = bpy.context.scene
    RES["renderer"] = gpu.platform.renderer_get()
    RES["parts"] = len(list(build.iter_parts(scene)))
    if not RES["parts"]:
        raise RuntimeError("the project with the machine did not open: 0 parts")
    w, a, r = view3d()
    sp = a.spaces.active
    sp.shading.type, sp.clip_end, sp.lens = "SOLID", 10000.0, 35.0
    sp.shading.color_type = "MATERIAL"
    sp.shading.show_object_outline = False
    RES["view_px"] = [r.width, r.height]
    t0 = time.perf_counter()
    small = SITE < 500
    t = MT.make(scene, SITE, SITE, 0.5 if small else 2.0)
    x0, y0, x1, y1 = t.rect
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    t.hills(amp=7.0 if small else 45.0, scale=70.0 if small else 450.0, keep_flat=30.0 if small else 70.0,
            centre=(cx, cy))
    MT.update(scene)
    RES["terrain_s"] = round(time.perf_counter() - t0, 2)
    gz = float(t.height(np.array([cx]), np.array([cy - 60.0]))[0])
    eyes = {"stand": ((cx, cy - 65.0, gz + 8.0), 0.0, 0.0),
            "high": ((cx, cy - 0.35 * SITE, gz + (70.0 if small else 260.0)), 0.0, -20.0)}
    bpy.context.view_layer.update()
    e = eyes["stand"]
    RES["ways"]["no plants"] = {n: turning(w, a, r, *v) for n, v in eyes.items()} | {"ram_mb": ram()}
    layers = set_layers(S, MS, MT, scene, t)
    RES["plants"] = int(sum(len(p["x"]) for _l, p, *_ in layers))
    b = None
    look(sp.region_3d, *e)
    draw(w, a, r)
    f = sp.region_3d.window_matrix[0][0] * r.width / 2
    RES["f_px"] = round(f)
    ref, began = {}, time.perf_counter()
    ways = (("today", (None, None)), ("A hills", (True, False)), ("B steps", (False, True)), ("A+B", (True, True)))
    for way, (hills, steps) in ways[::3] if "cycles" in FLAGS else ways:
        if time.perf_counter() - began > LIMIT:
            RES["stopped_early"] = f"before '{way}': the case took longer than {LIMIT:g} s"
            break
        d = RES["ways"][way] = {}
        if b is None and hills is not None:
            b = big.Big(scene, t, layers, 32.0 if small else 64.0, MS)
            RES["cells"], RES["cells_made_s"] = b.n, round(b.times["make_s"], 2)
        for name, (eye, yaw, pitch) in eyes.items():
            if hills is None:
                up = {}
            else:
                ms, tot = b.update(eye, f, hills, steps)
                eye2 = (eye[0] + 25.0, eye[1] + 5.0, eye[2])
                again = b.update(eye2, f, hills, steps)[0]
                b.update(eye, f, hills, steps)
                up = {"step_ms": round(again, 1), "near_mid_canopy_skipped": tot}
            d[name] = turning(w, a, r, eye, yaw, pitch) | up
            px = shot(w, a, r, f"{name}_{way.replace(' ', '_').replace('+', '')}")
            if way == "today":
                ref[name] = px
            else:                       # share of the picture's points that changed visibly (more than 8 of 255)
                d[name]["picture_changed_pct"] = round(100.0 * float((np.abs(px - ref[name]).max(2) > 8 / 255).mean()), 2)
            save()
        d["ram_mb"] = ram()
    if "eevee" in FLAGS and b is not None and time.perf_counter() - began < LIMIT:
        sp.shading.type = "MATERIAL"
        for way in ("today", "A+B", "today", "A+B"):            # the first round only prepares the shaders, 12 s each
            b.off() if way == "today" else b.update(e[0], f, True, True)
            t1 = time.perf_counter()
            while "material_preview" not in RES["ways"]["A+B"] and time.perf_counter() - t1 < 12.0:
                draw(w, a, r)
                time.sleep(0.05)
            RES["ways"][way]["material_preview"] = turning(w, a, r, *e)
            shot(w, a, r, "preview_" + way.replace("+", ""))
            save()
        sp.shading.type = "SOLID"
    if "cycles" in FLAGS:
        sp.shading.type = "WIREFRAME"
        c = scene.render
        c.engine, scene.cycles.samples, scene.cycles.use_denoising = "CYCLES", 16, False
        c.resolution_x, c.resolution_y, c.resolution_percentage = 960, 540, 100
        c.image_settings.file_format = "PNG"
        if scene.camera is None:
            scene.camera = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
            scene.collection.objects.link(scene.camera)
        RES["cycles"] = {}
        for way in ("today", "A+B"):
            if way == "today":
                b.off()
            else:
                b.update(e[0], 35.0 / 36.0 * 960, True, True)
            RES["cycles"][way] = cycles(scene, *e, way.replace("+", ""))
            save()
    if "size" in FLAGS:
        RES["project_mb_shapes_kept"] = project_mb()
        for me in bpy.data.meshes:
            if me.name[:2] in ("m.", "c.") or me.name in ("m", "c"):
                me.clear_geometry()
        RES["project_mb_shapes_emptied"] = project_mb()


def project_mb():
    p = os.path.join(OUT, TAG + "_size.blend")
    bpy.ops.wm.save_as_mainfile(filepath=p, copy=True, compress=True)
    n = os.path.getsize(p) / 1e6
    os.remove(p)
    return round(n, 1)


def save():
    with open(os.path.join(OUT, TAG + ".json"), "w", encoding="utf-8") as fh:
        json.dump(RES, fh, indent=1)


def go():
    h = bpy.types.SpaceView3D.draw_handler_add(on_draw, (), "WINDOW", "POST_PIXEL")
    os.makedirs(OUT, exist_ok=True)
    t0 = time.perf_counter()
    try:
        measure()
    except Exception:  # noqa: BLE001
        RES["error"] = traceback.format_exc().replace(os.path.expanduser("~"), "~")
        traceback.print_exc()
    RES["whole_case_s"] = round(time.perf_counter() - t0, 1)
    save()
    bpy.types.SpaceView3D.draw_handler_remove(h, "WINDOW")
    sys.stdout.flush()
    os._exit(0)                                  # nothing of the project is kept; no redraw of emptied shapes


bpy.app.timers.register(go, first_interval=4.0)
