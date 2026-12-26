#!/usr/bin/env python3
"""The pictures a Close-up form is judged by (task 0918): one thing at Normal and at Close-up, side by side, from 1 m and 3 m,
in its materials and grey – and the numbers.

    ~/venv/bin/python tools/close_up_pictures.py <what> <out folder> [--quick] [--grey] [--far 3] [--at 1]

``what``: ``TOOL_TROLLEY`` (a prop) or ``shackle``. Another kind: add a maker to ``WHAT`` – it puts one drawn object in the
scene (as the app draws it, with its mark) and returns it."""

from __future__ import annotations

import argparse
import math
import os
import sys
import time

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))


def _prop(kind):
    def make(scene):
        from fresing_render.blender import surroundings as sur
        return sur.add_prop(scene, kind)
    return make


def _shackle(scene):
    import bpy
    import numpy as np

    from fresing_render.blender import gear_looks
    from fresing_render.core import lifting_gear as LG
    from fresing_render.core import lifting_shapes as SH
    r = LG.shackle_numbers(12.0)
    m = SH.shackle(*(r[k] / 1000 for k in ("pin", "inside_width", "inside_length", "bow")))
    ob = bpy.data.objects.new("Shackle", gear_looks.mesh("Shackle", m, np.eye(4), "shackle"))
    scene.collection.objects.link(ob)
    return ob


WHAT = {"TOOL_TROLLEY": _prop("TOOL_TROLLEY"), "shackle": _shackle}
FROM = {"TOOL_TROLLEY": (-0.62, -1.0, 0.42), "shackle": (0.45, -1.0, 0.35)}


def studio(scene) -> None:
    """A workshop's light: a large lamp above, a window from the side, a concrete floor."""
    import bpy
    for name, at, size, power, turn in (("top", (0.6, -1.2, 3.2), 2.2, 95, (0.3, 0.15, 0)), ("window", (-3.2, -1.4, 1.6), 1.8, 85, (0, -1.25, 0.35)),
                                        ("back", (1.6, 2.6, 2.4), 1.2, 45, (-0.95, 0.2, 0))):
        L = bpy.data.lights.new(name, "AREA")
        L.size, L.energy = size, power
        o = bpy.data.objects.new(name, L)
        o.location, o.rotation_euler = at, turn
        scene.collection.objects.link(o)
    w = scene.world or bpy.data.worlds.new("w")
    scene.world = w
    next(n for n in w.node_tree.nodes if n.type == "BACKGROUND").inputs[0].default_value = (0.18, 0.19, 0.21, 1)


def floor(scene, z: float) -> None:
    import bpy

    from fresing_render.blender import surroundings as sur
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, z))
    m = bpy.data.materials.new("floor")
    t = sur._NT(m)
    n = sur._noise(t, 3.0, 8.0, 0.7, sur._coords(t))
    s = sur._principled(t, sur._mix_color(t, sur._ramp(t, n, 0, 1), (0.21, 0.2, 0.19), (0.31, 0.3, 0.285)), sur._ramp(t, n, 0.4, 0.7))
    sur._output(t, s, False, False)
    bpy.context.object.data.materials.append(m)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=sorted(WHAT))
    ap.add_argument("out")
    ap.add_argument("--quick", action="store_true", help="small and grainy, for the one who draws it")
    ap.add_argument("--only", default="", help="e.g. 1,1grey,3,3grey")
    ap.add_argument("--wear", type=float, default=None, help="0 brand new … 1 as worn as it gets; none: as the app shows it")
    a = ap.parse_args()
    import bpy
    import numpy as np
    from mathutils import Vector

    import fresing_render
    fresing_render.register()
    from fresing_render.blender import close_up
    os.makedirs(a.out, exist_ok=True)
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    scene = bpy.context.scene
    ob = WHAT[a.what](scene)
    ob.location = (0, 0, 0)
    if a.wear is not None:
        from fresing_render.core import condition
        for k, v in condition.vectors(dict.fromkeys(condition.KEYS, a.wear)).items():
            ob[k] = v
    bpy.context.view_layer.update()
    P = np.array([v.co for v in ob.data.vertices])
    lo, hi = P.min(0), P.max(0)
    floor(scene, lo[2] if hi[2] - lo[2] > 0.5 else lo[2] - 0.0)
    studio(scene)
    mid, high = Vector((lo + hi) / 2), float(np.linalg.norm(hi - lo))
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    r = scene.render
    r.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 24 if a.quick else 64
    scene.cycles.use_denoising = True
    scene.view_settings.view_transform = "AgX"
    r.resolution_x, r.resolution_y = (640, 720) if a.quick else (1000, 1120)
    r.resolution_percentage = 100
    grey = bpy.data.materials.new("grey")
    b = next(n for n in grey.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (0.4, 0.4, 0.4, 1), 0.45
    want = [w for w in (a.only or "1,1grey,3,3grey").split(",") if w]
    for w in want:
        d = float(w.replace("grey", ""))
        to = Vector(FROM[a.what]).normalized()
        cam.location = mid + to * (d + (0.35 if high > 0.5 else 0.0))
        aim = mid + (Vector((-0.03, 0, 0.16)) if d < 2 and high > 0.5 else Vector())
        cam.rotation_euler = (aim - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.data.clip_start = 0.01
        cam.data.lens = 36 if d < 2 and high > 0.5 else 36 / (2 * math.tan(0.5 * 1.25 * high / d))
        scene.view_layers[0].material_override = grey if "grey" in w else None
        for level in ("normal", "close") if a.wear is None else ("close",):
            ob.fresing_detail = level.upper()
            t0 = time.time()
            n = close_up.still(scene, (3840, 2160))
            t1 = time.time()
            tris = sum(close_up._triangles(f.data) for f in close_up.forms().values())
            r.filepath = os.path.join(a.out, f"{a.what.lower()}-{w}m-{level}{'' if a.wear is None else f'-{a.wear:g}'}.png")
            bpy.ops.render.render(write_still=True)
            close_up.drop()
            print(f"{w} {level}: {n} forms, {tris:,} triangles, made in {t1 - t0:.2f} s, rendered in {time.time() - t1:.1f} s", flush=True)


if __name__ == "__main__":
    main()
