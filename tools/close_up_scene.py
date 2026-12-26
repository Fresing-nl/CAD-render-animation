#!/usr/bin/env python3
"""One whole scene with Close-up forms (task 0918): the test crane in the factory hall, a tool trolley beside it with a shackle
on its mat, a second trolley further away – the same picture with "Nothing better than Normal" and with Close-up.

    ~/venv/bin/python tools/close_up_scene.py <out folder> [--quick] [--only normal|close] [--eevee]"""

from __future__ import annotations

import argparse
import math
import os
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]


def build(bpy):
    """The scene with its camera; the two trolleys and the shackle."""
    import addon_utils
    from mathutils import Matrix, Vector

    import close_up_pictures
    from fresing_render.blender import surroundings as sur
    from fresing_render.blender import tour
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    scene = tour._fresh(tour.SETS["props"].models, "/tmp")
    b = tour.Build(scene, "/tmp", "0")
    tour._look("PRODUCT")
    tour._surround(b, "FACTORY")
    scene = bpy.context.scene
    bpy.context.view_layer.update()
    from fresing_render.blender import build as _build
    mn, mx = (Vector(v) for v in _build.world_bounds([o for r in _build.model_roots(scene) for o in r.children_recursive
                                                      if o.type == "MESH"]))
    near, far = sur.add_prop(scene, "TOOL_TROLLEY"), sur.add_prop(scene, "TOOL_TROLLEY")
    z = near.location.z
    near.location = (mx.x + 0.55, mn.y - 0.2, z)
    near.rotation_euler = (0, 0, math.radians(18))
    far.location = (mx.x + 1.6, mx.y + 2.2, z)
    shackle = close_up_pictures._shackle(scene)
    lie = Matrix.Translation(near.location + Vector((-0.02, -0.03, 0.0))) @ Matrix.Rotation(math.radians(35), 4, "Z") @ Matrix.Rotation(
        math.radians(90), 4, "X")
    shackle.matrix_world = lie
    bpy.context.view_layer.update()
    low = min((shackle.matrix_world @ v.co).z for v in shackle.data.vertices)
    top = max((near.matrix_world @ v.co).z for v in near.data.vertices if abs(v.co.x) < 0.2)
    shackle.location.z += top - low
    cam = bpy.data.objects.new("near camera", bpy.data.cameras.new("near camera"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.data.lens, cam.data.clip_start = 22, 0.02
    aim = near.location + Vector((-0.52, 0.2, 0.84))
    cam.location = near.location + Vector((0.62, -1.18, 1.38))
    cam.rotation_euler = (aim - cam.location).to_track_quat("-Z", "Y").to_euler()
    return scene, near, far, shackle


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out")
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--eevee", action="store_true")
    ap.add_argument("--only", default="normal,close")
    a = ap.parse_args()
    import bpy

    import fresing_render
    fresing_render.register()
    from fresing_render.blender import render
    os.makedirs(a.out, exist_ok=True)
    scene, *_things = build(bpy)
    s = scene.fresing
    s.use_gpu = False
    s.out_format = "custom" if "custom" in [i.identifier for i in s.bl_rna.properties["out_format"].enum_items] else s.out_format
    s.out_custom_w, s.out_custom_h = (640, 360) if a.quick else (1920, 1080)
    for level in a.only.split(","):
        s.close_best = "CLOSE" if level == "close" else "NORMAL"
        final, target, _device = render.prepare_still(scene, s, "final")
        if a.eevee:
            scene.render.engine = "BLENDER_EEVEE"
        else:
            scene.cycles.samples = 24 if a.quick else 128
        from fresing_render.blender import close_up
        t0 = time.time()
        scene.render.filepath = os.path.join(a.out, f"scene-{level}.png")
        print(level, len(close_up.forms()), "forms", scene.render.resolution_x, scene.render.resolution_y, flush=True)
        bpy.ops.render.render(write_still=True)
        close_up.drop()
        print(f"{level}: rendered in {time.time() - t0:.0f} s", flush=True)


if __name__ == "__main__":
    main()
