"""Task 0819: 0799's table again – how long one picture of the 3D view takes in the real Blender, today's way ("all": every
plant its own copy) and with the squares, on the same site.

  BLENDER_USER_RESOURCES=<settings with the app> xvfb-run -a -s "-screen 0 1920x1200x24" blender -p 0 0 1920 1080
      --app-template fresing_render <machine.blend> --python tasks/0819/bench_view.py -- <out> <site m> <plants>
Writes <out>/view_<site>_<plants>.json and pictures (stand = 8 m above the ground beside the machine, high = from above)."""
import dataclasses
import importlib
import json
import math
import os
import statistics
import sys
import time
import traceback

import bpy
import numpy as np

A = sys.argv[sys.argv.index("--") + 1:]
OUT, SITE, PLANTS, FLAGS = A[0], float(A[1]), int(A[2]), set(A[3:])
TAG = f"view_{SITE:g}_{PLANTS // 1000}k"
BOX, CLEAR = 7.0, 75.0
RES = {"site_m": SITE, "asked": PLANTS, "ways": {}}


def ram():
    return round(int(open("/proc/self/statm").read().split()[1]) * os.sysconf("SC_PAGE_SIZE") / 1048576)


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
    r.tag_redraw()
    with bpy.context.temp_override(window=w, area=a, region=r):
        t = time.perf_counter()
        bpy.ops.wm.redraw_timer(type="DRAW", iterations=1)
        return (time.perf_counter() - t) * 1000.0


def turning(w, a, r, eye, yaw, pitch):
    rv = a.spaces.active.region_3d
    look(rv, eye, yaw, pitch)
    first = draw(w, a, r)
    draw(w, a, r)
    ms, t0 = [], time.perf_counter()
    for k in range(40):
        look(rv, eye, yaw + 3.0 * (k % 20 - 10), pitch)
        ms.append(draw(w, a, r))
        if time.perf_counter() - t0 > BOX and k >= 3:
            break
    look(rv, eye, yaw, pitch)
    draw(w, a, r)
    return {"first_ms": round(first), "ms": round(statistics.median(ms)), "pictures": len(ms)}


def shot(w, a, r, name):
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
    """As 0799: two layers so dense that there are as many plants as asked."""
    ids, side = [], t.rect[2] - t.rect[0]
    for base, share in (("broadleaf", 0.4), ("bush", 0.6)):
        cell = math.sqrt((side * side - math.pi * CLEAR ** 2) / (PLANTS * share))
        S.KINDS[base] = dataclasses.replace(S.KINDS[base], cell=cell, up_min=0.0, reach=2.0, grows={g: 1.0 for g in (
            "grass", "mud", "sand", "gravel", "rock", "snow", "asphalt", "concrete")})
        ids.append(MS.add_layer(scene, base).id)
        X, Y = t.grid(t._all())
        cx, cy = (t.rect[0] + t.rect[2]) / 2, (t.rect[1] + t.rect[3]) / 2
        t.channels[S.PREFIX + ids[-1]][:] = (np.hypot(X - cx, Y - cy) > CLEAR).astype(np.float32)
    t.touch()
    t0 = time.perf_counter()
    MT.update(scene)
    RES["plants_worked_out_s"] = round(time.perf_counter() - t0, 2)
    return ids


def measure():
    base = next(m[: -len(".core.scatter")] for m in list(sys.modules) if m.endswith(".core.scatter"))
    MS, MT, S, build = [importlib.import_module(base + n) for n in (".blender.maker_scatter", ".blender.maker_terrain",
                                                                    ".core.scatter", ".blender.build")]
    try:
        MV = importlib.import_module(base + ".blender.maker_scatter_view")
    except ImportError:
        MV = None
    scene = bpy.context.scene
    RES["parts"] = len(list(build.iter_parts(scene)))
    w, a, r = view3d()
    sp = a.spaces.active
    sp.shading.type, sp.clip_end, sp.lens = "SOLID", 30000.0, 35.0
    sp.shading.color_type, sp.shading.show_object_outline = "MATERIAL", False
    RES["view_px"] = [r.width, r.height]
    small = SITE < 500
    t = MT.make(scene, SITE, SITE, 0.5 if small else 2.0)
    x0, y0, x1, y1 = t.rect
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    t.hills(amp=7.0 if small else 45.0, scale=70.0 if small else 450.0, keep_flat=30.0 if small else 70.0, centre=(cx, cy))
    MT.update(scene)
    gz = float(t.height(np.array([cx]), np.array([cy - 60.0]))[0])
    eyes = {"stand": ((cx, cy - 65.0, gz + 8.0), 0.0, 0.0),
            "high": ((cx, cy - 0.35 * SITE, gz + (70.0 if small else 260.0)), 0.0, -20.0)}
    bpy.context.view_layer.update()
    RES["ways"]["no plants"] = {n: turning(w, a, r, *v) for n, v in eyes.items()} | {"ram_mb": ram()}
    save()
    if MV is not None:
        MV.FORCE = False
    ids = set_layers(S, MS, MT, scene, t)
    RES["plants"] = sum(MS.count(scene, i) for i in ids)
    ref = {}
    tries = next((f[7:].split(",") for f in FLAGS if f.startswith("points=")), None)    # squares only, each VIEW_POINTS
    for way in [f"squares {p}" for p in tries] if tries else ("today", "squares") if MV is not None else ("today",):
        d = RES["ways"][way] = {}
        if way.startswith("squares"):
            if tries:
                MV.C.VIEW_POINTS = float(way.split()[1])
                if MV.GROUP in bpy.data.node_groups:
                    bpy.data.node_groups[MV.GROUP]["fr_version"] = 0
                    MV.node_group()
            t0 = time.perf_counter()
            MV.FORCE = None if "auto" in FLAGS else True
            MV.sync(scene)
            RES["squares_made_s"], RES["squares"] = round(time.perf_counter() - t0, 2), len(MV.squares(scene))
        for name, (eye, yaw, pitch) in eyes.items():
            look(sp.region_3d, eye, yaw, pitch)
            draw(w, a, r)
            up = {}
            if way.startswith("squares"):
                t0 = time.perf_counter()
                n = MV.settle(scene)
                bpy.context.view_layer.update()
                up = {"settle_ms": round((time.perf_counter() - t0) * 1000), "squares_again": n}
                look(sp.region_3d, (eye[0] + 25.0, eye[1] + 5.0, eye[2]), yaw, pitch)
                draw(w, a, r)
                t0 = time.perf_counter()
                n = MV.settle(scene)
                bpy.context.view_layer.update()
                up |= {"walk_25m_ms": round((time.perf_counter() - t0) * 1000), "walk_squares": n}
                look(sp.region_3d, eye, yaw, pitch)
                draw(w, a, r)
                MV.settle(scene)
                dg = bpy.context.evaluated_depsgraph_get()
                up["faces"] = sum(len(o.evaluated_get(dg).data.polygons) for o in MV.squares(scene).values())
            d[name] = turning(w, a, r, eye, yaw, pitch) | up
            px = shot(w, a, r, f"{name}_{way}")
            if way == "today":
                ref[name] = px
            elif name in ref:
                e = np.abs(px - ref[name]).max(2)
                d[name]["picture_changed_pct"] = round(100.0 * float((e > 8 / 255).mean()), 2)
                d[name]["mean_today_now"] = [round(float(p.mean()), 4) for p in (ref[name], px)]
            save()
        d["ram_mb"] = ram()


def save():
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, TAG + ".json"), "w", encoding="utf-8") as fh:
        json.dump(RES, fh, indent=1)


def go():
    h = bpy.types.SpaceView3D.draw_handler_add(on_draw, (), "WINDOW", "POST_PIXEL")
    t0 = time.perf_counter()
    try:
        measure()
    except Exception:  # noqa: BLE001
        RES["error"] = traceback.format_exc()
        traceback.print_exc()
    RES["whole_case_s"] = round(time.perf_counter() - t0, 1)
    save()
    bpy.types.SpaceView3D.draw_handler_remove(h, "WINDOW")
    sys.stdout.flush()
    os._exit(0)


bpy.app.timers.register(go, first_interval=4.0)
