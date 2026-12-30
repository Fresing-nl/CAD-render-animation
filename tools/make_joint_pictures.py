"""The six little pictures of 4 Motion > Joints > More kinds… (task 0857c), rendered from the made-up test model
``tests/data/test_ready_joints.step`` (tools/make_test_ready_joints.py): the moving part in the app's colour, arrows for its
ways to move.

    ~/venv/bin/python tools/make_joint_pictures.py [<folder>]      (about 20 s; default fresing_render/data/joint_kinds)
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import fresing_render  # noqa: E402
from fresing_render.blender import build  # noqa: E402

SIZE = 256
C, S = math.cos(math.radians(20)), math.sin(math.radians(20))
B = Vector((math.cos(math.radians(25)), math.sin(math.radians(25)), 0))
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
# kind: (moving parts, looked at (mm), how wide (mm), from where, arrows)
# arrow: ("turn", middle, axis, radius, from, to) or ("slide", from, to)
SHOTS = {
    "ball": (("HOOK",), (0, 0, 375), 230, (-0.75, -1.0, 0.25),
             [("turn", (0, 0, 300), Z, 62, 200, 335), ("turn", (0, 0, 400), Y, 98, 55, 125)]),
    "universal": (("SHAFT A", "CROSS", "SHAFT B"), (610, 15, 305), 330, (-0.35, -1.0, 0.75),
                  [("turn", (480, 0, 300), X, 42, -60, 150), ("turn", tuple(Vector((600, 0, 300)) + B * 125), B, 42, -60, 150)]),
    "screw": (("SPINDLE", "NUT"), (1115, 0, 155), 300, (-0.45, -1.0, 0.6),
              [("turn", (1010, 0, 150), X, 34, -60, 150), ("slide", (1075, -40, 210), (1185, -40, 210))]),
    "cylindrical": (("QUILL",), (1500, 0, 320), 300, (-0.7, -1.0, 0.45),
                    [("turn", (1500, 0, 425), Z, 36, 190, 380), ("slide", (1570, -40, 330), (1570, -40, 440))]),
    "flat": (("PLATE",), (1905, 0, 130), 250, (-0.6, -1.0, 0.85),
             [("slide", (1935, -65, 165), (2005, -65, 165)), ("slide", (1835, 20, 165), (1835, 90, 165)),
              ("turn", (1900, 0, 170), Z, 45, 190, 350)]),
    "slot": (("LEVER",), (2390, 0, 205), 240, (-0.15, -1.0, 0.3),
             [("slide", (2350 - 30 * S, -40, 205 + 30 * C), (2350 - 30 * S + 100 * C, -40, 205 + 30 * C + 100 * S)),
              ("turn", (2379, -40, 187), -Y, 40, 200, 340)]),
}


def paint(name, rgb, metal, rough, glow=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*rgb, 1)
    p.inputs["Metallic"].default_value, p.inputs["Roughness"].default_value = metal, rough
    if glow:
        p.inputs["Emission Color"].default_value, p.inputs["Emission Strength"].default_value = (*rgb, 1), glow
    return m


def line(points, mat, r=2.6):
    cu = bpy.data.curves.new("arrow", "CURVE")
    cu.dimensions, cu.bevel_depth, cu.use_fill_caps = "3D", r / 1000, True
    sp = cu.splines.new("POLY")
    sp.points.add(len(points) - 1)
    for p, q in zip(sp.points, points):
        p.co = (*(q / 1000), 1)
    ob = bpy.data.objects.new("arrow", cu)
    bpy.context.scene.collection.objects.link(ob)
    cu.materials.append(mat)
    return ob


def tip(at, way, mat):
    me = bpy.data.meshes.new("tip")
    n, r, h = 24, 0.0085, 0.02
    ring = [(r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n), 0) for k in range(n)]
    me.from_pydata([*ring, (0, 0, h)], [], [tuple(range(n))[::-1], *[(k, (k + 1) % n, n) for k in range(n)]])
    me.materials.append(mat)
    ob = bpy.data.objects.new("tip", me)
    ob.matrix_world = Matrix.Translation(at / 1000) @ way.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
    bpy.context.scene.collection.objects.link(ob)
    return ob


def arrow(a, mat):
    if a[0] == "slide":
        p, q = Vector(a[1]), Vector(a[2])
        d = (q - p).normalized()
        pts, ends = [p, q], [(q, d), (p, -d)]
    else:
        _t, m, axis, r, a0, a1 = a
        m, axis = Vector(m), Vector(axis).normalized()
        u = (Z if abs(axis.z) < 0.9 else X)
        u = (u - axis * u.dot(axis)).normalized()
        v = axis.cross(u)
        at = lambda t: m + (u * math.cos(t) + v * math.sin(t)) * r                              # noqa: E731
        way = lambda t: v * math.cos(t) - u * math.sin(t)                                       # noqa: E731
        t0, t1 = math.radians(a0), math.radians(a1)
        pts = [at(t0 + (t1 - t0) * k / 40) for k in range(41)]
        ends = [(at(t1), way(t1)), (at(t0), -way(t0))]
    return [line(pts, mat), *(tip(p, d, mat) for p, d in ends)]


def main(folder):
    os.makedirs(folder, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    bpy.ops.fresing.import_step(filepath=os.path.join(HERE, "..", "tests", "data", "test_ready_joints.step"), quality="fine")
    sc = bpy.context.scene
    still, moves, ink = paint("still", (0.42, 0.45, 0.48), 0.2, 0.45), paint("moves", (0.9, 0.28, 0.03), 0.1, 0.35), \
        paint("ink", (0.02, 0.33, 0.85), 0.0, 0.5, 0.35)
    parts = {o.get(build.PROP_NAME): o for o in sc.objects if o.get(build.PROP_KIND) == "part"}
    for o in sc.objects:
        if o.type in {"LIGHT", "CAMERA"} or (o.type == "MESH" and o.get(build.PROP_KIND) != "part"):
            o.hide_render = True
    w = bpy.data.worlds.new("w")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.8, 0.85, 0.9, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.55
    sc.world = w
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy, sun.data.angle = 3.2, 0.25
    sun.rotation_euler = (math.radians(40), math.radians(-25), 0)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.type = "ORTHO"
    sc.collection.objects.link(sun)
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.device = 96, False, "CPU"
    sc.render.film_transparent = True
    sc.render.resolution_x = sc.render.resolution_y = SIZE
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format, sc.render.image_settings.color_mode = "PNG", "RGBA"
    sc.render.image_settings.compression = 100
    sc.view_settings.view_transform = "Standard"
    for kind, (movers, at, wide, way, arrows) in SHOTS.items():
        for n, o in parts.items():
            o.hide_render = n != "BENCH" and n not in movers
            o.data.materials.clear()
            o.data.materials.append(moves if n in movers else still)
        made = [x for a in arrows for x in arrow(a, ink)]
        d = Vector(way).normalized()
        cam.location = Vector(at) / 1000 + d * 3
        cam.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
        cam.data.ortho_scale = wide / 1000
        sc.render.filepath = os.path.join(folder, kind + ".png")
        bpy.ops.render.render(write_still=True)
        for x in made:
            bpy.data.objects.remove(x)
    fresing_render.unregister()


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "fresing_render", "data", "joint_kinds"))
