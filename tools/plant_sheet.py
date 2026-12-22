"""A picture of plants of the world (task 0818a): each one near | light | far | in the 3D view, side by side, with a person of
1.75 m for the size – to judge a new kind (``tasks/0818/PLANT-API.md``).

    ~/venv/bin/python tools/plant_sheet.py <out.png> <plant ids …> [--width 1600] [--samples 32] [--shape 0] [--near]

``--near``: only the near version of each, in shapes 0 and 1 (many kinds in one picture)."""
from __future__ import annotations

import argparse
import math
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out")
    ap.add_argument("plants", nargs="+")
    ap.add_argument("--width", type=int, default=1600)
    ap.add_argument("--samples", type=int, default=32)
    ap.add_argument("--shape", type=int, default=0)
    ap.add_argument("--near", action="store_true")
    a = ap.parse_args()

    import bpy
    import numpy as np

    import fresing_render
    fresing_render.register()
    from fresing_render.blender import maker_scatter as MS
    from fresing_render.blender import props_scale
    from fresing_render.core import plant_sets
    known = plant_sets.plants()
    missing = [p for p in a.plants if p not in known]
    if missing:
        raise SystemExit(f"There is no plant {', '.join(missing)}. There are: {', '.join(sorted(known))}")
    sc = bpy.context.scene
    for o in list(sc.objects):
        bpy.data.objects.remove(o)
    sc.render.engine, sc.cycles.device, sc.cycles.samples, sc.cycles.use_denoising = "CYCLES", "CPU", a.samples, True
    world = bpy.data.worlds.new("sheet")
    sc.world = world
    sky = world.node_tree.nodes["Background"]
    sky.inputs[0].default_value, sky.inputs[1].default_value = (0.55, 0.68, 0.90, 1.0), 0.9

    def add(me, x):
        o = bpy.data.objects.new("sheet", me)
        o.location = (x, 0.0, 0.0)
        sc.collection.objects.link(o)
        return o
    sun = add(bpy.data.lights.new("sheet", "SUN"), 0.0)
    sun.data.energy, sun.data.angle, sun.rotation_euler = 4.0, 0.01, (0.85, 0.15, 0.5)
    person = props_scale.make_mesh("PERSON", "person")
    x = high = 0.0
    for name in a.plants:
        shapes = [plant_sets.shape(name, a.shape, lod) for lod in ("DETAILED", "LIGHT", "FAR", "VIEW")] if not a.near else \
            [plant_sets.shape(name, v, "DETAILED") for v in (0, 1)]
        V = shapes[0].verts()
        wide = max(float(np.ptp(V[:, 0])), float(np.ptp(V[:, 1])), 1.6) * 1.04
        for b in shapes:
            add(MS.mesh_from("sheet", b), x + wide / 2)
            x += wide
        add(person, x + 0.6)
        x += 1.6
        high = max(high, float(V[:, 2].max()))
    ground = bpy.data.meshes.new("sheet ground")
    ground.from_pydata([(-500, -200, 0), (1000, -200, 0), (1000, 600, 0), (-500, 600, 0)], [], [(0, 1, 2, 3)])
    soil = bpy.data.materials.new("sheet ground")
    soil.node_tree.nodes["Principled BSDF"].inputs[0].default_value = (0.32, 0.29, 0.23, 1.0)
    ground.materials.append(soil)
    add(ground, 0.0)
    cam = add(bpy.data.cameras.new("sheet"), x / 2)
    sc.camera, cam.data.lens, cam.data.clip_end = cam, 85.0, 5000.0
    cam.location = (x / 2, -max(x, high * 1.5) * 85 / 36 * 1.03, high * 0.5 + 0.3)
    cam.rotation_euler = (math.pi / 2, 0.0, 0.0)
    sc.render.resolution_x, sc.render.resolution_percentage = a.width, 100
    sc.render.resolution_y = int(a.width * min((high * 1.12 + 1) / x, 1.2))
    sc.view_settings.view_transform = "AgX"
    sc.render.filepath = os.path.abspath(a.out)
    bpy.ops.render.render(write_still=True)
    sys.stdout.flush()
    os._exit(0)


if __name__ == "__main__":
    main()
