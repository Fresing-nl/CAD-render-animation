"""A bus in the app's own paint: its colours, its wear and its dirt, on the stage of ``tools/vehicle_sheet.py`` (task 0888d; ``tools/bus_sheet.py`` shows the shape in plain colours).

    ~/venv/bin/python tools/bus_painted.py "old_city|l1|11.2,6.4,1.75 -1.30,.25,1.50 40 .60" /tmp/look/worn.jpg --width 900 --samples 24
    ~/venv/bin/python tools/bus_painted.py "old_city|l1|…" … --paint "scheme=line c1=RAL_1014 c2=RAL_3004 c3=RAL_3003 wear=worn" --dirt .4       (without --paint: what the app gives it)"""
from __future__ import annotations

import argparse
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]


def main(argv=None):
    a = argparse.ArgumentParser()
    a.add_argument("bus")
    a.add_argument("out")
    a.add_argument("--width", type=int, default=1100)
    a.add_argument("--samples", type=int, default=48)
    a.add_argument("--paint", default="")
    a.add_argument("--dirt", type=float, default=None)
    a.add_argument("--seed", type=int, default=0)
    q = a.parse_args(argv)
    import bpy
    from mathutils import Matrix, Vector

    import bus_sheet
    import vehicle_sheet
    from fresing_render.blender import vehicles as B
    B.FOLDER[0] = ""                                                  # never an older shape from the cache
    kind, size, cam = q.bus.split("|")
    sp = {**bus_sheet.spec_of(kind, size), "seed": q.seed}
    if q.paint:
        sp["paint"] = {k: v.replace("_", " ") if k != "scheme" else v for k, v in (w.split("=") for w in q.paint.split())}
    from fresing_render.core.vehicles.paint import WEAR
    wear = WEAR.get(sp["paint"].get("wear"))
    sp["dirt"] = q.dirt if q.dirt is not None else wear[1] if wear else .1
    at, aim, lens, shape = cam.split()
    at, aim = (Vector([float(n) for n in p.split(",")]) for p in (at, aim))
    bpy.ops.wm.read_factory_settings(use_empty=True)                  # without the cube Blender starts with
    scene = bpy.context.scene
    eye, sun = vehicle_sheet._stage(scene)
    r, c = scene.render, scene.cycles
    r.engine, c.samples, c.use_denoising = "CYCLES", q.samples, True
    r.resolution_x, r.resolution_y, r.resolution_percentage = q.width, round(q.width * float(shape)), 100
    r.image_settings.file_format, r.image_settings.quality = "JPEG", 90
    ob = B.add(scene, sp, (0, 0, 0), lights=False)
    B.set_level(ob, "NEAR")
    eye.data.lens = float(lens)
    eye.matrix_world = Matrix.Translation(at) @ (at - aim).to_track_quat("Z", "Y").to_matrix().to_4x4()
    side = Vector((at.x, at.y, 0)).normalized()
    sun.matrix_world = (Matrix.Rotation(math.radians(38), 3, "Z") @ side + Vector((0, 0, .95))).to_track_quat("Z", "Y").to_matrix().to_4x4()
    r.filepath = os.path.abspath(q.out)
    bpy.ops.render.render(write_still=True)
    print("ready", q.out, sp["paint"], sp.get("dirt"))


if __name__ == "__main__":
    main()
