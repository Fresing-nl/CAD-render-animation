"""Rebuild the invented review scenes with Blender's Python. Run from the repository root."""

import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path.cwd()))
from fresing_render.blender import buildings
from fresing_render.core.building_kinds import worship as W

HERE = Path(__file__).parent
scene = bpy.context.scene


def obj(name, data, at):
    ob = bpy.data.objects.new(name, data)
    scene.collection.objects.link(ob)
    ob.location = at
    return ob


def plain(name, color):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*color, 1)
    m.diffuse_color = (*color, 1)
    return m


def slab(x, y, w, d, z, mat):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, z - 0.1))
    ob = bpy.context.object
    ob.dimensions = (w, d, 0.2)
    ob.data.materials.append(mat)


def start(night=False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    global scene
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.render.resolution_percentage = 100
    scene.render.resolution_x = 680
    scene.render.resolution_y = 540
    scene.cycles.samples = 2
    scene.render.use_persistent_data = True
    scene.cycles.max_bounces = 2
    scene.cycles.use_denoising = True
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 86
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    world = scene.world = bpy.data.worlds.new("Sky")
    world.use_nodes = True
    t = world.node_tree
    bg = t.nodes["Background"]
    bg.inputs[0].default_value = (0.45, 0.64, 0.92, 1)
    bg.inputs[1].default_value = 0.13 if night else 0.85
    sun = bpy.data.lights.new("Afternoon", "SUN")
    sun.energy = 0.28 if night else 4.1
    sun.angle = 0.12
    obj("Sun", sun, (0, 0, 0)).rotation_euler = Vector((0.56, 1, -1.15)).to_track_quat("-Z", "Y").to_euler()
    data = bpy.data.cameras.new("Street")
    scene.camera = obj("Camera", data, (0, 0, 0))
    slab(0, 0, 800, 800, -0.018, plain("Green", (0.14, 0.20, 0.073)))


def put(d, at=(0, 0, 0), grey=False):
    mesh = buildings.mesh("Outside", d.mesh, d.number)
    if grey:
        mat = plain("Plaster", (0.53, 0.53, 0.53))
        for i in range(len(mesh.materials)):
            mesh.materials[i] = mat
    else:
        W.apply_glass(d, mesh, lambda n: bpy.data.materials.get(n) or bpy.data.materials.new(n))
    return obj("Outside", mesh, at)


def shoot(name, eye, target, lens=42, shift=0):
    cam = scene.camera
    cam.location = eye
    cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    cam.data.shift_y = shift
    scene.render.filepath = str(HERE / (name + ".jpg"))
    bpy.ops.render.render(write_still=True)


def view(kind, night=False, detail=False):
    start(night)
    s = W.TYPES[kind]
    d = W.draw(kind, night=night)
    put(d)
    m = plain("Paving", (0.36, 0.315, 0.255))
    slab(0, -2, 2.7, 7, 0.004, m)
    slab(0, -6, 350, 4.6, 0.001, plain("Lane", (0.15, 0.14, 0.133)))
    h = d.mesh.V[:, 2].max()
    size = max(h * 1.72, s.width * 1.45, s.depth * 1.15)
    target = (0, s.depth * 0.37, h * 0.46)
    eye = (0.47 * size, target[1] - size, 1.65)
    # Fit the complete silhouette, including a tower that stands forward of the long axis.
    rotation = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y")
    pts = (d.mesh.V - np.array(eye)) @ np.array(rotation.to_matrix())
    u, v = (pts[:, :2] / -pts[:, 2:]).T
    lens = min(30 / np.ptp(u), 23 / np.ptp(v))
    scene.camera.data.shift_x = float((u.max() + u.min()) * 0.5 * lens / 36)
    if not detail:
        shoot(kind + ("-night" if night else ""), eye, target, lens, float((v.max() + v.min()) * 0.5 * lens / 36))
    scene.camera.data.shift_x = 0
    if night:
        shoot("night-detail", (13, -13, 6), (0, 0, 13), 30)
        return
    y = {"steeple": -2.36, "hall": s.depth * 0.15, "pagoda": s.depth * 0.15, "stave": 0}.get(kind, 0)
    if kind in (
        "alpine",
        "parish",
        "gothic",
        "timber",
        "russian",
        "mosque",
        "maghreb",
        "egypt",
        "synagogue",
        "cascade",
        "cathedral",
    ):
        # Stand 3 m from a facade detail instead of showing the same door in every photograph.
        x, z = {
            "parish": (0, 8.6),
            "alpine": (0, 2.35),
            "gothic": (0, 2.4),
            "timber": (0, 2.3),
            "russian": (5.5, 4.7),
            "mosque": (5, 3.6),
            "maghreb": (6, 4.3),
            "egypt": (5, 4.9),
            "synagogue": (0, 8.5),
            "cascade": (5.4, 4.5),
            "cathedral": (-5.4, 4.1),
        }[kind]
        shoot(kind + "-close", (x + 0.9, -2.86, z - 0.6), (x, 0, z), 18)
    elif kind == "bell_wall":
        shoot(kind + "-close", (1, y - 2.85, 7), (0, y, 7.3), 16)
    elif kind in (
        "hall",
        "pagoda",
        "hindu",
        "greek",
        "concrete",
        "baroque",
    ):
        shoot(kind + "-close", (1.1, y - 2.8, 1.65), (0, y, 2.96), 13)
    else:
        shoot(kind + "-close", (1.1, y - 2.8, 1.65), (0, y, 1.92), 17)


def village(kind, style):
    from fresing_render.core import building_draw as draw
    from fresing_render.core import building_gen

    start()
    s = W.TYPES[kind]
    d = W.draw(kind, yard=True, seed=12)
    put(d)
    slab(0, -15, 400, 5.7, 0.009, plain("Village road", (0.104, 0.095, 0.086)))
    for i in range(10):
        house = building_gen.make("detached", 30 + i, style)
        house_mesh = draw.draw(house, "light").whole()
        low, high = house_mesh.V.min(0), house_mesh.V.max(0)
        x = (-1) ** i * (s.width / 2 + 12 + (high[0] - low[0]) / 2)
        y = -10 + i // 2 * 22
        obj("House", buildings.mesh("House", house_mesh), (x - (low[0] + high[0]) / 2, y - low[1], 0))
    h = max(d.mesh.V[:, 2])
    shoot(kind + "-village", (-0.56 * h - 2, -38, 1.67), (0, 5, h * 0.39), 30)
    if kind == "brick":
        shoot("thirty", (18, -19, 30), (0, 8, 7.8), 26)
        shoot("above", (8, -10, 79), (0, 6, 0), 34)


def extra():
    for key, style in (
        ("brick", "nl_thirties"),
        ("timber", "plain"),
        ("greek", "it_old_town"),
        ("mosque", "es_andalucia"),
    ):
        village(key, style)
    start()
    put(W.draw("cathedral"), grey=True)
    shoot("grey", (62, -90, 26), (0, 25, 30), 32)
    view("cathedral", True)
    start()
    # Sister buildings with different measured tower positions, drawn from the k contract.
    from fresing_render.core.building_shape import rect

    for side in (-1, 1):
        parts = [
            {"id": "hall", "outline": rect(-5, 0, 5, 21), "role": "nave", "height": 12, "roof": "gabled"},
            {
                "id": "tower",
                "outline": rect(7 * side - 2, 4, 7 * side + 2, 8),
                "role": "tower",
                "height": 23 + 4 * side,
                "roof": "spire",
                "rise": 7,
            },
        ]
        put(W.draw("brick", parts=parts), (side * 13, 0, 0))
    shoot("mapped", (8, -52, 17), (0, 6, 10), 40)


if __name__ == "__main__":
    for key in sys.argv[1:] or W.TYPES:
        if key == "extra":
            extra()
        elif key.endswith("-close"):
            view(key[:-6], detail=True)
        else:
            view(key)
