"""The picture sheets of task 0859d: every kind small, usual and large, and the usual one beside a person 1 m and 10 m away.

    ~/venv/bin/python tasks/0859/d/make_sheet.py <out dir> [kind id …] [--quick] [--one]     (--one: only the usual)

Two or three programs at a time: give each its own kinds. ImageMagick puts the pictures together."""
import math
import os
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, ROOT)
import bpy  # noqa: E402
import addon_utils  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import build, logic, parts, props_scale, surroundings  # noqa: E402,F401
from fresing_render.core import parts as core  # noqa: E402

# kind: (small, usual, large) – typed as a user would, "" = as it starts; or the settings themselves
SIZES = {"angle": ("30 x 30 x 3 x 500", "", "200 x 200 x 20 x 3000"), "channel": ("80 x 500", "", "400 x 3000"),
         "flat": ("20 x 5 x 500", "", {"b": 200, "t": 20, "cut1": 45, "cut2": -45}), "tube": ("40 x 40 x 2 x 500", "", {"cut1": 45, "cut2": 45}),
         "round_tube": ("26.9 x 500", "", "323.9 x 3000"), "column": ("HEA 100 x 1500", "", "HEB 300 x 5000"), "plate": ("100 x 100 x 6", "", "600 x 500 x 30"),
         "handrail": ({"length": 1000, "rise": 600, "toe": False}, "", {"length": 4000, "more": [[2500, 1500, 0], [0, 3000, 1500]]}),
         "stairs": ("800 x 800", "", {"height": 5000, "width": 1000, "treads": "chequer"}), "ladder": ("1500", "", "9 m"),
         "grating": ("400 x 300 x 25 x 2", "", "3000 x 1000 x 40 x 3"), "walkway": ("1200 x 600 x 120", "", "8 m x 1200 x 240"),
         "cable_tray": ({"length": 1000, "width": 100, "side": 35, "cables": 3, "thick": 12}, "",
                        {"length": 4000, "width": 400, "side": 110, "holds": "ceiling", "cables": 14, "more": [[0, 3000, 0]]}),
         "fence": ("1500 x 1400", "", {"length": 6000, "height": 2300, "at": 2000, "door": "right", "more": [[0, 4000, 0], [-6000, 0, 0]]})}


def scene_new():
    if not hasattr(bpy.types.Scene, "fresing"):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        addon_utils.enable("cycles", default_set=True)
        fresing_render.register()
    else:
        bpy.ops.wm.read_homefile(use_empty=True, use_factory_startup=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.device = (12 if "--quick" in sys.argv else 16), True, "CPU"
    sc.view_settings.view_transform = "AgX"
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.75, 0.8, 0.88, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.7
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy, sun.data.angle = 3.2, 0.15
    sun.rotation_euler = (math.radians(48), math.radians(8), math.radians(35))
    sc.collection.objects.link(sun)
    me = bpy.data.meshes.new("floor")
    me.from_pydata([(-60, -60, 0), (60, -60, 0), (60, 60, 0), (-60, 60, 0)], [], [(0, 1, 2, 3)])
    fl = bpy.data.objects.new("floor", me)
    mat = bpy.data.materials.new("floor")
    mat.use_nodes = True
    mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.42, 0.42, 0.42, 1)
    mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.6
    me.materials.append(mat)
    sc.collection.objects.link(fl)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.clip_start, cam.data.clip_end = 0.005, 500
    sc.collection.objects.link(cam)
    sc.camera = cam
    return sc


def box_of(root):
    bpy.context.view_layer.update()
    p = [o.matrix_world @ Vector(c) for o in root.children_recursive if o.type == "MESH" for c in o.bound_box]
    return Vector(map(min, zip(*p))), Vector(map(max, zip(*p)))


def shoot(sc, eye, at, lens, path, size):
    sc.camera.matrix_world = Matrix.Translation(eye) @ (Vector(at) - Vector(eye)).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    sc.camera.data.lens = lens
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = *size, 100
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def put(sc, kind, text):
    k = core.get(kind)
    s = k.settle({**k.start, **text}).s if isinstance(text, dict) else k.read(text, k.start).s if text else dict(k.start)
    root = parts.make(sc, kind, s)
    if kind in ("angle", "channel", "flat", "tube", "round_tube"):       # bars lie down
        root.matrix_world = Matrix.Rotation(math.radians(90), 4, "Y")
    lo, hi = box_of(root)
    root.matrix_world = Matrix.Translation((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z + 1e-4 + (1.0 if kind == "cable_tray" and s["holds"] != "ceiling" else 0))) @ root.matrix_world
    return root, k.text(s), sum(len(o.data.polygons) for o in root.children_recursive if o.type == "MESH")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    out = os.path.abspath(args[0])
    os.makedirs(out, exist_ok=True)
    size = (420, 315) if "--quick" in sys.argv else (640, 480)
    for kind in args[1:] or SIZES:
        made = []
        for i, text in enumerate(SIZES[kind]):
            if "--one" in sys.argv and i != 1:
                continue
            sc = scene_new()
            root, name, n = put(sc, kind, text)
            lo, hi = box_of(root)
            c, r = (lo + hi) / 2, (hi - lo).length / 2
            d = Vector((0.62, -0.72, 0.42)).normalized()
            shoot(sc, c + d * r * 3.6, c, 50 if hi.z - lo.z < 1.4 * r else 42, f"{out}/_{kind}_{i}.png", size)
            made.append((f"{out}/_{kind}_{i}.png", f"{('small', 'usual', 'large')[i]}: {name}  ({n:,} triangles)"))
            if i == 1 and "--one" not in sys.argv:
                p = surroundings.add_prop(sc, "PERSON")
                p.matrix_world = Matrix.Translation((lo.x - 0.35, hi.y + 0.3, 0)) @ Matrix.Rotation(math.radians(25), 4, "Z")
                for dist, lens in ((1.0, 20), (10.0, 85)):
                    eye = Vector((lo.x + 0.25 * (hi.x - lo.x) + 0.35 * dist, lo.y - 0.9 * dist, 1.6))
                    at = Vector((lo.x + 0.2 * min(hi.x - lo.x, 3) + (0.0 if dist < 2 else 0.5), hi.y, min(max(c.z, 0.5), 1.1)))
                    shoot(sc, eye, at, lens, f"{out}/_{kind}_p{int(dist)}.png", size)
                    made.append((f"{out}/_{kind}_p{int(dist)}.png", f"usual, {int(dist)} m away, beside a person of 1.75 m"))
        cmd = ["montage", "-background", "white", "-font", "DejaVu-Sans", "-pointsize", "15"]
        for f, t in made:
            cmd += ["-label", t, f]
        subprocess.run([*cmd, "-tile", f"{min(3, len(made))}x", "-geometry", "+4+4", "-quality", "86", f"{out}/{kind}.jpg"], check=True)
        for f, _t in made:
            os.remove(f)
        print(kind, "done", flush=True)


main()
