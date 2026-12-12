"""Prep 0628: plants and rocks in Blender – costs on this machine. Blender 5.2.3 as a Python module (the venv's bpy),
Cycles on the processor. Run from the repository's root on the prep branch:

    ~/venv/bin/python tasks/0628_prep/measure_blender.py instances --kind tree --n 10000
    ~/venv/bin/python tasks/0628_prep/measure_blender.py dab
    ~/venv/bin/python tasks/0628_prep/measure_blender.py save
    ~/venv/bin/python tasks/0628_prep/measure_blender.py picture --out tasks/0628_prep/img/site.jpg

Each writes its numbers to tasks/0628_prep/data/<mode>[_<kind>_<n>].json. ``instances`` makes N plants of one kind
on a 260 m site (a test-only kind with a smaller cell, so N fits), then: the view's evaluation (every point as the light
version, as the 3D view shows them while painting), a camera move with culling, and a render 960 x 540 / 16 samples
(culled, detailed within LOD), with Cycles' peak memory.
"""
import argparse
import dataclasses
import json
import os
import sys
import time

sys.path.insert(0, os.getcwd())
import bpy                                    # noqa: E402
import numpy as np                            # noqa: E402

from fresing_render.blender import maker_scatter as MS   # noqa: E402
from fresing_render.blender import maker_terrain as MT   # noqa: E402
from fresing_render.core import scatter as S            # noqa: E402
from fresing_render.core import terrain as T            # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
PEAK = {"mb": 0.0}


def _stats(stats):
    for part in stats.split("|"):                 # "Mem: 123M | Sample 3/16": Cycles' memory, the largest seen
        part = part.strip()
        if part.startswith("Mem:"):
            try:
                v = part[4:].strip()
                PEAK["mb"] = max(PEAK["mb"], float(v[:-1]) * (1024.0 if v.endswith("G") else 1.0))
            except ValueError:
                pass


def scene_base(size=260.0):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    t = MT.make(sc, size, size)
    MS.register_hook()
    t.hills()
    MT.update(sc)
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.lens = 35.0
    h = float(t.height(0.0, -40.0)) + 1.7
    cam.location = (0.0, -40.0, h)
    cam.rotation_euler = (1.50, 0.0, 0.0)            # eye height, looking north over the site
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 4.0
    sun.rotation_euler = (0.7, 0.2, 0.6)
    sc.collection.objects.link(sun)
    w = bpy.data.worlds.new("World")
    w.color = (0.45, 0.6, 0.85)
    sc.world = w
    r = sc.render
    r.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 16
    sc.cycles.use_denoising = False
    r.resolution_x, r.resolution_y, r.resolution_percentage = 960, 540, 100
    return sc, t, cam


def timed(f, n=3):
    out = []
    for _ in range(n):
        a = time.perf_counter()
        f()
        out.append(time.perf_counter() - a)
    return round(min(out) * 1000.0, 1)


def instance_count():
    dg = bpy.context.evaluated_depsgraph_get()
    return sum(1 for i in dg.object_instances if i.is_instance)


def render(path=None):
    PEAK["mb"] = 0.0
    bpy.app.handlers.render_stats.append(_stats)
    a = time.perf_counter()
    if path:
        bpy.context.scene.render.filepath = path
        bpy.context.scene.render.image_settings.file_format = "JPEG"
        bpy.ops.render.render(write_still=True)
    else:
        bpy.ops.render.render()
    s = time.perf_counter() - a
    bpy.app.handlers.render_stats.remove(_stats)
    return round(s, 1), PEAK["mb"]


def instances(a):
    base = {"tree": "broadleaf", "rock": "boulder", "bush": "bush"}[a.kind]
    k0 = S.KINDS[base]
    side = 10 * T.TILE * T.STEP                   # Terrain.new(260 m) covers 10 x 10 tiles of 32 m
    cell = (side * side / max(a.n, 1)) ** 0.5
    test = dataclasses.replace(k0, id="test_" + a.kind, cell=cell, grows={g: 1.0 for g in T.KINDS},
                               up_min=0.0, reach=0.0)
    S.KINDS[test.id] = test
    MS.MAKERS[test.id] = MS.MAKERS[base]
    sc, t, cam = scene_base()
    res = {"kind": a.kind, "asked": a.n, "cell_m": round(cell, 3), "machine": "web machine, 4 cores, no graphics card"}
    if a.n:
        ly = MS.add_layer(sc, test.id)
        t.channels[ly.channel][:] = 1.0
        t.touch()
        a0 = time.perf_counter()
        MT.update(sc)
        res["points_made_s"] = round(time.perf_counter() - a0, 3)
        res["points"] = MS.live(sc).count(ly.id)
        ob = MS.layer_object(sc, ly.id)
        mod = ob.modifiers[0]
    bpy.context.view_layer.update()
    # the view: every point, light version (the 3D view while painting)
    if a.n:
        def view_eval():
            ob.update_tag()
            bpy.context.view_layer.update()
        res["view_all_light_eval_ms"] = timed(view_eval)
        res["view_instances"] = instance_count()
        MS.set_input(mod, "Cull in view", True)
        ob.update_tag()

        def cam_move():
            cam.location.x += 0.01
            bpy.context.view_layer.update()
        res["camera_move_culled_eval_ms"] = timed(cam_move)
        res["culled_instances"] = instance_count()
        MS.set_input(mod, "Cull in view", False)
        if not a.cull:
            MS.set_input(mod, "Cull", False)
            res["no_cull"] = True
        ob.update_tag()
        bpy.context.view_layer.update()
    res["render_s"], res["render_cycles_mem_mb"] = render(a.out)
    import resource
    res["blender_peak_rss_mb"] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0)
    tag = f"instances_{a.kind}_{a.n}" + ("" if a.cull else "_nocull")
    json.dump(res, open(os.path.join(HERE, "data", tag + ".json"), "w"), indent=1)
    print(json.dumps(res, indent=1))


def _paint_site(sc, t):
    ids = {}
    for kind in ("broadleaf", "conifer", "bush", "boulder", "stones"):
        ids[kind] = MS.add_layer(sc, kind).id
    h = 120.0
    strokes = (("broadleaf", 18.0, [(-h, h), (h, h)]), ("broadleaf", 18.0, [(-h, -h), (-h, h)]),
               ("conifer", 16.0, [(h, -h), (h, h)]), ("bush", 8.0, [(-60, 12), (-30, 20), (-28, 40)]),
               ("bush", 7.0, [(22, 62), (8, 88), (-36, 64)]), ("boulder", 9.0, [(-62, 58), (-48, 68)]),
               ("stones", 6.0, [(-40, 60), (40, 60)]))
    for kind, r, path in strokes:
        st = T.Stroke(lambda x, y, p, lid=ids[kind], r=r: MS.paint(sc, lid, x, y, r), r)
        for (x0, y0), (x1, y1) in zip(path, path[1:]):
            for k in range(41):
                st.to(x0 + (x1 - x0) * k / 40, y0 + (y1 - y0) * k / 40)
    return ids


def dab(a):
    sc, t, cam = scene_base()
    ids = _paint_site(sc, t)
    sc_l = MS.live(sc)
    res = {"counts": {k: sc_l.count(v) for k, v in ids.items()}}
    bpy.context.view_layer.update()
    for r in (3.0, 8.0, 25.0):
        def one():
            MS.paint(sc, ids["bush"], 40.0, 30.0, r)
            bpy.context.view_layer.update()
        res[f"paint_bush_dab_r{r:g}_ms"] = timed(one, 5)
        res[f"  core_ms_r{r:g}"] = round(MS.TIMES["core"] * 1000, 2)
        res[f"  write_ms_r{r:g}"] = round(MS.TIMES["write"] * 1000, 2)

        def raise_():
            t.dab("raise", 40.0, 30.0, r, 0.01)
            MT.update(sc)
            bpy.context.view_layer.update()
        res[f"raise_dab_with_plants_r{r:g}_ms"] = timed(raise_, 5)
    json.dump(res, open(os.path.join(HERE, "data", "dab.json"), "w"), indent=1)
    print(json.dumps(res, indent=1))


def save(a):
    sc, t, cam = scene_base()
    ids = _paint_site(sc, t)
    # many: every layer everywhere (the worst project)
    for lid in ids.values():
        t.channels[S.PREFIX + lid][:] = T.snap_channel(np.full(t.shape, 1.0))
    t.touch()
    MT.update(sc)
    res = {"points": {k: MS.live(sc).count(v) for k, v in ids.items()}}
    d = "/tmp/fr0628"
    os.makedirs(d, exist_ok=True)
    p1 = os.path.join(d, "with_points.blend")
    MT.save_pre()
    bpy.ops.wm.save_as_mainfile(filepath=p1, compress=False)
    res["project_with_points_mb"] = round(os.path.getsize(p1) / 1e6, 2)
    MS.empty_all(sc)
    p2 = os.path.join(d, "points_emptied.blend")
    bpy.ops.wm.save_as_mainfile(filepath=p2, compress=False)
    res["project_points_emptied_mb"] = round(os.path.getsize(p2) / 1e6, 2)
    MT.save_post()
    a0 = time.perf_counter()
    live = MS.live(sc)
    live.tiles.clear()
    live.update(MT.current(sc))
    a1 = time.perf_counter()
    for lid in ids.values():
        MS.write(sc, lid)
    res["remake_points_after_open_s"] = round(a1 - a0, 3)
    res["write_point_meshes_s"] = round(time.perf_counter() - a1, 3)
    json.dump(res, open(os.path.join(HERE, "data", "save.json"), "w"), indent=1)
    print(json.dumps(res, indent=1))


def grass(a):
    """Grass painted on a 60 x 30 m strip in front of the camera: clumps seen, the evaluation after a camera move
    (the grass is made again), a render, and whether a clump stays where it was when the camera moves."""
    sc, t, cam = scene_base()
    ly = MS.add_grass(sc, density=a.n / 1000.0 if a.n != 10000 else 40.0)
    ob = MS.layer_object(sc, ly.id)
    for x in range(-30, 31, 2):
        for y in range(-38, -8, 2):
            t.channel_dab(ly.channel, float(x), float(y), 2.5, 1.0)
    MT.update(sc)
    bpy.context.view_layer.update()
    res = {"density_per_m2": 40.0, "painted_m2": 60 * 30}

    def eval_():
        ob.update_tag()
        bpy.context.view_layer.update()
    res["eval_ms"] = timed(eval_)
    res["clumps"] = instance_count()

    def where():
        dg = bpy.context.evaluated_depsgraph_get()
        return {tuple(round(v, 4) for v in i.matrix_world.translation) for i in dg.object_instances if i.is_instance}
    p0 = where()

    def cam_move():
        cam.location.x += 0.05
        bpy.context.view_layer.update()
    res["camera_move_eval_ms"] = timed(cam_move)
    p1 = where()
    both = len(p0 & p1)
    res["clumps_kept_after_move"] = both
    res["clumps_before"], res["clumps_after"] = len(p0), len(p1)
    res["render_s"], res["render_cycles_mem_mb"] = render(a.out)
    import resource
    res["blender_peak_rss_mb"] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0)
    json.dump(res, open(os.path.join(HERE, "data", "grass.json"), "w"), indent=1)
    print(json.dumps(res, indent=1))


def picture(a):
    sc, t, cam = scene_base()
    t.paint_dab(1, 0.0, -30.0, 6.0)
    _paint_site(sc, t)
    MT.update(sc)
    sc.cycles.samples = a.samples
    res = {}
    res["render_s"], res["render_cycles_mem_mb"] = render(os.path.abspath(a.out))
    res["instances_seen"] = instance_count()
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode")
    ap.add_argument("--kind", default="tree")
    ap.add_argument("--n", type=int, default=10000)
    ap.add_argument("--out", default=None)
    ap.add_argument("--samples", type=int, default=32)
    ap.add_argument("--cull", type=int, default=1)
    args = ap.parse_args(sys.argv[1:] if "--" not in sys.argv else sys.argv[sys.argv.index("--") + 1:])
    os.makedirs(os.path.join(HERE, "data"), exist_ok=True)
    {"instances": instances, "dab": dab, "save": save, "picture": picture, "grass": grass}[args.mode](args)
