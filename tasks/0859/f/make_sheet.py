"""The picture sheets of task 0859f: every kind small, usual and large, and the usual one beside a person 1 m and 10 m away.

    ~/venv/bin/python tasks/0859/f/make_sheet.py <out dir> [kind id …] [--quick] [--one]     (--one: only the usual, close)

``--train``: a motor, a gearbox and a running chain put together. Two or three programs at a time: give each its own kinds. ImageMagick puts the pictures together."""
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

# kind: (small, usual, large) – typed as a user would, "" = as it starts
SIZES = {"motor": ("71 foot", "112M foot", "315L both"), "gearbox_worm": ("63, 20:1", "", "315, 50:1"),
         "gearbox_line": ("80, 5:1, motor 71", "", "280, 63:1, motor 225"), "coupling": ("LM1 14 x 19", "", "LM12 100 x 120"),
         "shaft": ("20 x 200", "", "120 x 2500"), "rack": ("m1.5 20 x 200", "", "m12 24 x 2000"),
         "bearing": ("6200", "", "6340"), "bearing_housed": ("UCFL 204", "", "UCF 220"),
         "hydraulic_cylinder": ("25/12 x 100", "", "200/140 x 1500, 900 out, balls"), "chain": ("05B 15:30", "", "32B 17:38"),
         "vbelt": ("SPZ 71:140", "", "SPC 250:500"), "toothbelt": ("3M 20:40", "", "14M 32:64")}


def scene_new():
    if not hasattr(bpy.types.Scene, "fresing"):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        addon_utils.enable("cycles", default_set=True)
        fresing_render.register()
    else:
        bpy.ops.wm.read_homefile(use_empty=True, use_factory_startup=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.device = (12 if "--quick" in sys.argv else 48), True, "CPU"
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
    s = k.read(text, k.start).s if text else dict(k.start)
    root = parts.make(sc, kind, s)
    if kind in ("shaft", "hydraulic_cylinder"):                          # long ones lie down
        root.matrix_world = Matrix.Rotation(math.radians(90), 4, "Y")
    if kind in ("chain", "vbelt", "toothbelt"):                          # and these stand up
        root.matrix_world = Matrix.Rotation(math.radians(90), 4, "X")
    lo, hi = box_of(root)
    root.matrix_world = Matrix.Translation((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z + 1e-4)) @ root.matrix_world
    return root, k.text(s), sum(len(o.data.polygons) for o in root.children_recursive if o.type == "MESH")


def train(out, size):
    """Put together by ``blender/parts_drives``: motor, gearbox, a running chain, its second sprocket on a shaft in two bearings."""
    from fresing_render.blender import parts_drives as D
    sc = scene_new()
    motor = parts.make(sc, "motor", {"h": 112, "core": "M"}, at=(0, 0, 0.02))
    box = parts.make(sc, "gearbox_line", {"a": 132, "i": 10})
    D.put(sc, box, motor)
    chain = parts.make(sc, "chain", {"size": "10B", "z1": 19, "z2": 38, "centre": 420, "bore2": 40})
    D.put(sc, chain, box)
    D.run(sc, chain)
    shaft = parts.make(sc, "shaft", {"d": 40, "length": 420})
    D.put(sc, shaft, chain, "start", "bore 2")
    for text in ("start", "end"):
        b = parts.make(sc, "bearing_housed", {"d": 40})
        D.put(sc, b, shaft, "", text)
    bpy.context.view_layer.update()
    p = surroundings.add_prop(sc, "PERSON")
    p.matrix_world = Matrix.Translation((-0.35, 0.75, 0)) @ Matrix.Rotation(math.radians(25), 4, "Z")
    c = Vector((0.45, 0, 0.13))
    for i, (d, lens) in enumerate((((0.95, -1.1, 0.6), 58), ((2.0, -3.0, 1.2), 40))):
        shoot(sc, c + Vector(d), c + Vector((0, 0, 0.6 * i)), lens, f"{out}/_t{i}.png", size)
    subprocess.run(["convert", f"{out}/_t0.png", f"{out}/_t1.png", "+append", "-quality", "86", f"{out}/drive-train.jpg"], check=True)
    for i in (0, 1):
        os.remove(f"{out}/_t{i}.png")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    out = os.path.abspath(args[0])
    os.makedirs(out, exist_ok=True)
    size = (420, 315) if "--quick" in sys.argv else (640, 480)
    if "--train" in sys.argv:
        return train(out, size)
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
            shoot(sc, c + d * r * 3.6, c, 50, f"{out}/_{kind}_{i}.png", size)
            made.append((f"{out}/_{kind}_{i}.png", f"{('small', 'usual', 'large')[i]}: {name}  ({n:,} triangles)"))
            if i == 1 and "--one" not in sys.argv:
                p = surroundings.add_prop(sc, "PERSON")
                p.matrix_world = Matrix.Translation((lo.x - 0.45, hi.y + 0.25, 0)) @ Matrix.Rotation(math.radians(25), 4, "Z")
                for dist, lens in ((1.0, 28), (10.0, 85)):
                    eye = Vector((c.x + 0.35 * dist, lo.y - 0.80 * dist, hi.z + 0.45 if dist < 2 else 1.6))
                    at = Vector((c.x - 0.12, c.y, c.z + 0.05 if dist < 2 else 0.9))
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
