"""Task 0631b: the water in the scene measured on the test site (``maker_terrain.set_up_test`` +
``maker_water.set_up_test``): render with water ≤ 1.3 x without, a dab away from water, a stroke in the lake, the
closures of the ground's material, and the pictures for the lead (pond, lake, river, a beach on the sea). Blender 5.2.3
as a Python module (the venv's bpy), Cycles on the processor. From the repository's root:

    ~/venv/bin/python tasks/0631/measure_scene.py time        # -> tasks/0631/scene_numbers.json
    ~/venv/bin/python tasks/0631/measure_scene.py picture     # -> tasks/0631/img/*.jpg (1280 x 720, 48 samples)
"""
import json
import os
import platform
import sys
import time

sys.path.insert(0, os.getcwd())
import bpy                                    # noqa: E402
import numpy as np                            # noqa: E402
from mathutils import Vector                  # noqa: E402

import fresing_render                         # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))


def mods():
    from fresing_render.blender import maker_terrain as MT
    from fresing_render.blender import maker_water as MW
    from fresing_render.blender import ops_maker_terrain as OT
    return MT, MW, OT


def light(sc, size=(960, 540), samples=16, denoise=False):
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 2.2
    sun.data.angle = 0.02
    sun.rotation_euler = (0.85, 0.15, 2.4)
    sc.collection.objects.link(sun)
    if sc.world is None:
        w = bpy.data.worlds.new("World")
        w.use_nodes = True
        nt = w.node_tree
        sky = nt.nodes.new("ShaderNodeTexSky")
        bg = nt.nodes["Background"]
        nt.links.new(sky.outputs[0], bg.inputs[0])
        bg.inputs[1].default_value = 0.10
        sc.world = w
    rr = sc.render
    rr.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = denoise
    sc.cycles.transparent_max_bounces = 16
    rr.resolution_x, rr.resolution_y, rr.resolution_percentage = size[0], size[1], 100
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.view_settings.exposure = -0.6


def camera(sc, eye, at, lens=28.0):
    cam = sc.camera
    if cam is None:
        cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
        sc.collection.objects.link(cam)
        sc.camera = cam
    cam.data.lens = lens
    cam.data.clip_end = 2000.0
    eye, at = Vector(eye), Vector(at)
    cam.matrix_world = (eye - at).to_track_quat("Z", "Y").to_matrix().to_4x4()
    cam.location = eye


def site():
    MT, MW, _OT = mods()
    from fresing_render.blender import workspaces
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    workspaces.use_all(sc)
    MT.forget()
    MW.forget()
    MT.set_up_test(sc)
    t = MW.set_up_test(sc)
    return sc, t


def render(sc, path=None):
    a = time.perf_counter()
    if path:
        sc.render.filepath = path
        sc.render.image_settings.file_format = "JPEG"
        bpy.ops.render.render(write_still=True)
    else:
        bpy.ops.render.render()
    return time.perf_counter() - a


def closures(nt) -> int:
    n = 0
    for nd in nt.nodes:
        if nd.bl_idname == "ShaderNodeGroup" and nd.node_tree is not None:
            n += closures(nd.node_tree)
        elif nd.bl_idname.startswith("ShaderNodeBsdf") or nd.bl_idname in ("ShaderNodeMixShader", "ShaderNodeAddShader",
                                                                             "ShaderNodeEmission"):
            n += 1
    return n


def overview(sc, t):
    MT, _MW, _OT = mods()
    cx, cy = MT._middle(t)
    camera(sc, (cx - 6.0, cy - 66.0, float(t.height(cx - 6.0, cy - 58.0)) + 16.0), (cx, cy - 8.0, -1.0), lens=24.0)


def wet_off(sc, on: bool, kept: dict):
    """The tiles' fr_wet taken off (kept aside) or put back."""
    MT, MW, _OT = mods()
    for ob in MT.tiles(sc):
        me = ob.data
        if not on:
            at = me.attributes.get(MW.WET)
            if at is not None:
                a = np.zeros(len(me.vertices), np.float32)
                at.data.foreach_get("value", a)
                kept[ob.name] = a
                me.attributes.remove(at)
        elif ob.name in kept:
            at = me.attributes.new(MW.WET, "FLOAT", "POINT")
            at.data.foreach_set("value", kept[ob.name])
        me.update()


def timings():
    MT, MW, OT = mods()
    res = {"machine": f"web machine, {os.cpu_count()} cores, {platform.processor() or platform.machine()}, "
                      "Cycles on the processor (no graphics card)",
           "picture": "960 x 540, 16 samples, no denoising; best of 2 after a warm-up"}
    a = time.perf_counter()
    sc, t = site()
    res["site_s"] = round(time.perf_counter() - a, 3)
    res["water_refresh_s"] = round(MW.TIMES.get("refresh", 0.0), 3)
    res["material_s"] = round(MW.TIMES.get("material", 0.0), 3)
    res["bodies"] = {b.id: int(len(MW.objects(sc)[b.id].data.vertices)) for b in MW.water(sc).bodies}
    a = time.perf_counter()
    res["second_refresh_bodies"] = MW.refresh(sc)
    res["second_refresh_ms"] = round((time.perf_counter() - a) * 1000, 2)

    # a dab far from water (tile 32..64 m) while stroking: with the hook and without it; then the stroke's end
    hooks = list(MT.AFTER_UPDATE)
    per = {}
    for name, keep in (("without_hook", [h for h in hooks if h is not MW.on_tiles]), ("with_hook", hooks)):
        MT.AFTER_UPDATE[:] = keep
        best = []
        for k in range(15):
            OT._TOOL["stroking"] = True
            try:
                a = time.perf_counter()
                t.dab("raise", 50.0 + 0.1 * k, 50.0, 3.0, 0.05)
                MT.update(sc)
                best.append(time.perf_counter() - a)
            finally:
                OT._TOOL["stroking"] = False
        per[name] = round(min(best) * 1000, 2)
    MT.AFTER_UPDATE[:] = hooks
    res["dab_far_ms"] = per
    a = time.perf_counter()
    for fn in OT.STROKE_END:
        fn(sc)
    res["stroke_end_far_ms"] = round((time.perf_counter() - a) * 1000, 1)
    res["stroke_end_far_written"] = dict(MW.STATS)
    # a stroke in the lake: an island; drawn at the stroke's end
    sx, sy = t.stamp("lake 1").seed
    OT._TOOL["stroking"] = True
    try:
        for k in range(5):
            t.dab("raise", sx + 5.0 + 0.3 * k, sy, 2.0, 1.0)
            MT.update(sc)
    finally:
        OT._TOOL["stroking"] = False
    a = time.perf_counter()
    for fn in OT.STROKE_END:
        fn(sc)
    res["stroke_end_lake_ms"] = round((time.perf_counter() - a) * 1000, 1)
    res["stroke_end_lake_written"] = dict(MW.STATS)

    # renders: the site with its water and wet band, and the same ground without them
    sc, t = site()
    light(sc)
    overview(sc, t)
    mat = MT.tiles(sc)[0].data.materials[0]
    res["ground_closures"] = closures(mat.node_tree)
    from fresing_render.blender import ground_looks as GL
    groups = [n.node_tree for n in mat.node_tree.nodes if n.bl_idname == "ShaderNodeGroup"]
    res["groups_with_band"] = sum(1 for g in groups if g.nodes.get(GL.WET_NODE) is not None)
    kept = {}
    times = {}
    for name in ("without", "with"):
        on = name == "with"
        for ob in MW.objects(sc).values():
            ob.hide_render = not on
        wet_off(sc, on, kept)
        render(sc)
        times[name] = round(min(render(sc), render(sc)), 2)
        print(name, times[name], flush=True)
    res["render_s"] = times
    res["ratio"] = round(times["with"] / times["without"], 3)
    with open(os.path.join(HERE, "scene_numbers.json"), "w") as f:
        json.dump(res, f, indent=1)
    print(json.dumps(res, indent=1))


def look_at_body(sc, t, bid, back=22.0, up=6.0, side=0.0, lens=28.0):
    MW = mods()[1]
    b = MW.water(sc).body(bid)
    x0, y0, x1, y1 = t.win_rect(b.win)
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    ex, ey = mx + side, my - back
    z = float(t.height(ex, ey))
    camera(sc, (ex, ey, z + up), (mx, my, float(b.level if b.level is not None else t.height(mx, my))), lens=lens)


def beach():
    """The sea background and a 1:14 beach with no pond: the run-up band from ``water.shore``."""
    MT, MW, _OT = mods()
    from fresing_render.blender import workspaces, world
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    workspaces.use_all(sc)
    MT.forget()
    MW.forget()
    s = sc.fresing
    s.background = "SEA"
    s.water_level = -2.0
    world.apply(sc, s)
    bpy.context.view_layer.update()
    t = MT.make(sc, 192.0, 128.0, 0.5, centre=(-50.0, 0.0))
    X, Y = t.grid(t.whole())
    b = np.where(X > -20.0, 0.0, (X + 20.0) / 14.0)
    t.base[:] = (b + 0.25 * np.sin(Y / 9.0) * (X < -20)).astype(np.float32)
    t.refresh_all()
    MT.update(sc)
    sh = MW.shore(sc, t)
    camera(sc, (-28.0, -34.0, 4.0), (-60.0, -6.0, -1.5), lens=30.0)
    return sc, sh


def pictures():
    os.makedirs(os.path.join(HERE, "img"), exist_ok=True)
    sc, t = site()
    light(sc, (1280, 720), 48, True)
    out = {}
    for name, bid, kw in (("pond", "pond 1", dict(back=16.0, up=4.0, side=-4.0)),
                          ("lake", "lake 1", dict(back=20.0, up=5.0, side=6.0)),
                          ("river", "river 1", dict(back=16.0, up=5.0, side=-10.0, lens=24.0))):
        look_at_body(sc, t, bid, **kw)
        out[name] = round(render(sc, os.path.join(HERE, "img", f"water_{name}.jpg")), 1)
        print(name, out[name], flush=True)
    overview(sc, t)
    out["site"] = round(render(sc, os.path.join(HERE, "img", "water_site.jpg")), 1)
    sc, sh = beach()
    light(sc, (1280, 720), 48, True)
    out["beach"] = round(render(sc, os.path.join(HERE, "img", "water_beach.jpg")), 1)
    out["beach_band_m"] = round(float(sh.setup + sh.r2), 3)
    print(json.dumps(out), flush=True)


fresing_render.register()
_MT, _MW, _OT = mods()
_MT.register()
_MW.register()
if (sys.argv[1] if len(sys.argv) > 1 else "time") == "time":
    timings()
else:
    pictures()
