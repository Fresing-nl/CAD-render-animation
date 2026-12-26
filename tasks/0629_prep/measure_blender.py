"""Prep 0629: roads in Blender – a picture and the costs on this machine. Blender 5.2.3 as a Python module (the venv's
bpy), Cycles on the processor. Run from the repository's root on the prep branch ``prep/0629-roads``:

    ~/venv/bin/python tasks/0629_prep/measure_blender.py [--out tasks/0629_prep/img/roads.jpg] [--samples 32]

A 260 m site with hills: a street (kerbs, pavements, a centre line) with a side street joined to it, a country road
(edge lines + centre dashes) and a gravel track painted into the ground. Measured: the ribbons' write, the tiles'
hidden faces (``fr_hide`` + the "FR terrain hole" modifier), a point dragged (core + tiles + ribbon), the view's
evaluation, the render. Numbers to tasks/0629_prep/data/blender.json.
"""
import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.getcwd())
import bpy                                    # noqa: E402
import numpy as np                            # noqa: E402
from mathutils import Vector                  # noqa: E402

from fresing_render.blender import maker_roads as MR     # noqa: E402
from fresing_render.blender import maker_terrain as MT   # noqa: E402
from fresing_render.core import roads as R              # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
STREET = [(-125, -52), (-80, -42), (-40, -26), (-14, -18), (14, -16), (40, -24), (70, -40), (125, -48)]
SIDE = [(2, -10), (6, 25), (22, 60), (30, 120)]
ROAD = [(-125, 70), (-60, 85), (0, 70), (60, 95), (125, 85)]
TRACK = [(-120, -110), (-60, -85), (-10, -100), (50, -120)]


def look(cam, eye, at):
    cam.location = eye
    cam.rotation_euler = (Vector(at) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()


def ms(f, n=3):
    best = 1e9
    for _ in range(n):
        a = time.perf_counter()
        f()
        best = min(best, time.perf_counter() - a)
    return round(best * 1000.0, 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(HERE, "img", "roads.jpg"))
    ap.add_argument("--samples", type=int, default=32)
    a = ap.parse_args()
    out = {}
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    t = MT.make(sc, 260, 260)
    MR.register_hook()
    t.hills(amp=10, scale=70, seed=3, keep_flat=25)
    MT.update(sc)

    a0 = time.perf_counter()
    for kind, pts, rid in (("street", STREET, "street"), ("street", SIDE, "side"), ("road", ROAD, "road"),
                           ("track", TRACK, "track")):
        R.add(t, R.new(kind, pts, id=rid))
    R.join(t, "side", 0, "street")
    out["core_add_4_roads_ms"] = round((time.perf_counter() - a0) * 1000, 1)
    MT._put_meta(MT.collection(sc), t)
    a0 = time.perf_counter()
    out["tiles_written"] = MT.update(sc)          # tiles + hook: hidden faces + the ribbons on them
    out["tiles_update_with_hook_ms"] = round((time.perf_counter() - a0) * 1000, 1)
    out["ribbons_write_all_ms"] = ms(lambda: MR.write_roads(sc))
    obs = [ob for ob in MR._coll(sc).objects]
    out["ribbons"] = {ob.name: {"verts": len(ob.data.vertices), "faces": len(ob.data.polygons)} for ob in obs}
    hidden = 0
    for ob in MT.tiles(sc):
        at = ob.data.attributes.get(MR.HIDE)
        if at is not None:
            v = np.zeros(len(ob.data.polygons), bool)
            at.data.foreach_get("value", v)
            hidden += int(v.sum())
    out["tile_faces_hidden"] = hidden
    out["problems"] = {r.id: R.problems(t, r) for r in R.roads(t)}

    # a point of the street dragged: the core's move (refit), the tiles it marks, the hook (holes + ribbons)
    pts = list(STREET)
    def drag(k=[0]):
        k[0] += 1
        pts[2] = (-40, -26 + (2 if k[0] % 2 else -2))
        R.move(t, "street", points=tuple(pts))
        MT.update(sc)
    out["drag_point_ms"] = ms(drag)

    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.lens = 28.0
    eye = (-28.0, -48.0, float(t.height_fine(np.array([-28.0]), np.array([-48.0]))[0]) + 7.0)
    tgt = (8.0, -12.0, float(t.height_fine(np.array([8.0]), np.array([-12.0]))[0]))
    look(cam, eye, tgt)
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 3.0
    sun.data.angle = 0.02
    sun.rotation_euler = (0.85, 0.15, 2.2)
    sc.collection.objects.link(sun)
    w = bpy.data.worlds.new("World")
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    sky = w.node_tree.nodes.new("ShaderNodeTexSky")
    w.node_tree.links.new(sky.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = 0.12
    sc.world = w
    r = sc.render
    r.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = a.samples
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1280, 720, 100
    def evaluate():
        bpy.context.view_layer.update()
        bpy.context.evaluated_depsgraph_get()
    out["view_update_ms"] = ms(evaluate)
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    r.filepath = a.out
    r.image_settings.file_format = "JPEG"
    a0 = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    out["render_1280x720_s"] = round(time.perf_counter() - a0, 1)
    out["samples"] = a.samples
    out["machine"] = f"{os.cpu_count()}-core web machine, no graphics card, Blender {bpy.app.version_string} (bpy)"
    os.makedirs(os.path.join(HERE, "data"), exist_ok=True)
    with open(os.path.join(HERE, "data", "blender.json"), "w") as f:
        json.dump(out, f, indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
