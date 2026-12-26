"""Study 0756 part B: a building on a slope – pictures of today's rule (0630a) and of the proposed ones.
Blender as a Python module (Cycles on the processor). Run on the study branch:

    PYTHONPATH=. ~/venv/bin/python tasks/0756/slopes.py <out dir> [--variant today|proposed] [--kinds shed,house,hall]
                                                         [--slopes 2,5,10,20] [--samples 12]

The ground rises along +y (away from the camera) by the slope; the building's front (its doors) looks down the slope;
the camera stands low at the front left, so the side shows how floor and ground meet. Writes <kind>_<slope>_<variant>.png
and numbers_<variant>.json (level, cut / fill, deepest, the plinth seen, render time).
"""
import json
import math
import os
import sys
import time

import bpy
import numpy as np
import fresing_render
from fresing_render.core import terrain as T
from fresing_render.core import workshop as W
from fresing_render.core import workshop_site as S

out = sys.argv[1]
os.makedirs(out, exist_ok=True)


def arg(name, default):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


VARIANT = arg("--variant", "today")
KINDS = arg("--kinds", "shed,house,hall").split(",")
SLOPES = [float(s) for s in arg("--slopes", "2,5,10,20").split(",")]
SAMPLES = int(arg("--samples", "12"))
VIEW = arg("--view", "low")
fresing_render.register()
from fresing_render.blender import maker_terrain, maker_workshop as MW, workspaces  # noqa: E402

maker_terrain.register()
if VARIANT == "proposed":
    from fresing_render.core import site_ground as G  # noqa: E402  (the study's prototype)


def site_after(scene, ws, names):
    t = maker_terrain.current(scene)
    if t is not None and ws is not None:
        if VARIANT == "proposed":
            G.sync(t, ws, shared=False)
        else:
            S.sync(t, ws)
        maker_terrain.update(scene)


MW.AFTER.append(site_after)


def add_parts(sc, ws, t, method):
    """The proposed rules' own parts: the plinth / cellar wall down to the ground (stepped, cellar, pad) or the posts."""
    b = S.buildings(ws)[0]
    mat = bpy.data.materials.new("plinth")
    mat.diffuse_color = (0.55, 0.55, 0.53, 1)
    mat.use_nodes = True
    mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.42, 0.42, 0.40, 1)
    if method == "posts":
        verts, faces = [], []
        for x, y, z0, z1 in G.posts(t, b, b.level):
            h = G.POST_SIZE / 2
            k = len(verts)
            for zz in (z0, z1):
                verts += [(x - h, y - h, zz), (x + h, y - h, zz), (x + h, y + h, zz), (x - h, y + h, zz)]
            faces += [(k, k + 1, k + 5, k + 4), (k + 1, k + 2, k + 6, k + 5), (k + 2, k + 3, k + 7, k + 6),
                      (k + 3, k, k + 4, k + 7)]
    else:
        V, Q = G.skirt(t, b, b.level)
        verts, faces = [tuple(v) for v in V], [tuple(int(i) for i in q) for q in Q]
    me = bpy.data.meshes.new("skirt")
    me.from_pydata(verts, [], faces)
    me.materials.append(mat)
    ob = bpy.data.objects.new("FR 0756 " + method, me)
    sc.collection.objects.link(ob)
KIND = [""]

SIZES = {   # kind: (width, depth, eaves, roof, pitch, camera distance)
    "shed": (4.0, 3.0, 2.4, "mono", 8.0, 13.0),
    "house": (10.0, 9.0, 3.0, "pitched", 35.0, 26.0),
    "hall": (30.0, 20.0, 7.0, "pitched", 10.0, 62.0),
}


def workshop(kind):
    w, d, eaves, roof, pitch, _cam = SIZES[kind]
    ws = W.rectangle(w, d, eaves, roof, pitch, name=kind.capitalize())
    b = S.buildings(ws)[0]
    S.move_building(ws, b, -w / 2, -d / 2)
    if kind == "house":
        ws.add_opening("wBC", d * 0.5, "window", width=1.2, height=1.1, sill=0.9)
    return ws


def render(sc, path, cam_d, target_z):
    from mathutils import Vector
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    cam.data.lens = 35
    cam.location = ((-1.05 * cam_d, -0.42 * cam_d, target_z + 0.12 * cam_d) if VIEW == "side" else
                    (-0.55 * cam_d, -1.0 * cam_d, target_z + 0.10 * cam_d))   # "low": from the low side
    d = Vector((0.0, 0.0, target_z + 0.5)) - cam.location
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 3.5
    sun.rotation_euler = (math.radians(48), 0, math.radians(-35))
    sc.collection.objects.link(sun)
    world = bpy.data.worlds.new("w")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.68, 0.85, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.9
    sc.world = world
    sc.render.engine = "CYCLES"
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = 560, 340
    sc.render.filepath = path
    t0 = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    return time.perf_counter() - t0


N = {}
for kind in KINDS:
    for slope in SLOPES:
        KIND[0] = kind
        bpy.ops.wm.read_homefile(use_empty=True)
        sc = bpy.context.scene
        workspaces.use_all(sc)
        maker_terrain.forget()
        size = SIZES[kind][5] * 2.2
        t = maker_terrain.make(sc, size, size, 0.25 if kind == "shed" else 0.5, centre=(0.0, 0.0))
        X = t.rect[0] + np.arange(t.shape[1]) * t.step
        Y = t.rect[1] + np.arange(t.shape[0]) * t.step
        if t.stamp("pad") is not None:
            t.remove_stamp("pad")
        t.base[:] = (slope / 100.0 * Y)[:, None] + 0.0 * X[None, :]
        t.refresh_all()          # (touch only marks tiles: the heights must be worked out again)
        ws = workshop(kind)
        b = S.buildings(ws)[0]
        f = S.fit_level(t, b)
        S.set_level(ws, b, f.level)
        if VARIANT == "proposed":
            plan = G.choose(t, b, kind)
            S.set_level(ws, b, plan.level)
            f.level = plan.level
            b = S.buildings(ws)[0]
        sc.fresing.maker.detail = "FULL"
        MW.new_from(sc, ws)
        maker_terrain.take_the_floor(sc) if hasattr(maker_terrain, "take_the_floor") else None
        row = {"level": round(f.level, 3), "cut_m3": round(f.cut, 1), "fill_m3": round(f.fill, 1),
               "deepest": round(f.deepest, 2), "words": f.words}
        if VARIANT == "proposed":
            row["method"] = G.LAST.get("method")
            row["words"] = G.LAST.get("words", row["words"])
            add_parts(sc, ws, t, G.LAST.get("method"))
        # how much plinth shows: the floor's top minus the ground at the wall's outer face, low and high side
        th = t.h
        half = b.wall_half
        w, d = SIZES[kind][0], SIZES[kind][1]
        lo = float(t.height(np.array([0.0]), np.array([-d / 2 - half - 0.05]))[0]) if hasattr(t, "height") else None
        hi = float(t.height(np.array([0.0]), np.array([d / 2 + half + 0.05]))[0]) if hasattr(t, "height") else None
        if lo is not None:
            row["plinth_front_m"] = round(f.level - lo, 2)
            row["plinth_back_m"] = round(f.level - hi, 2)
        path = os.path.join(out, f"{kind}_{int(slope)}_{VARIANT}_{VIEW}.png")
        row["render_s"] = round(render(sc, path, SIZES[kind][5], f.level), 1)
        N[f"{kind}_{int(slope)}"] = row
        print(kind, slope, row, flush=True)
with open(os.path.join(out, f"numbers_{VARIANT}.json"), "w") as fh:
    json.dump(N, fh, indent=1)
