"""The small pictures of what a railway track can lie on, in or between, on the Outdoor tab (task 0904g): ``fresing_render/data/rail_works/<kind>.jpg``, one per kind
in ``core/rail_work_kinds.KINDS``, rendered from the app's own ones. Run again when a kind is new or looks different::

    ~/venv/bin/python tools/make_rail_work_pictures.py [kind …] [--out <folder>] [--size 240x180] [--samples 48] [--grey]
"""

import math
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402

import fresing_render  # noqa: E402


def option(argv, name, usual):
    if name not in argv:
        return usual
    i = argv.index(name)
    v = argv[i + 1]
    del argv[i:i + 2]
    return v


# kind: (the ground, the eye, what it looks at, lens, more settings)
def valley(x, y):
    return -8.0 * np.exp(-(x / 40.0) ** 4)


def hill(x, y):
    return 17.0 * np.exp(-(x / 45.0) ** 4) * np.clip(1.0 - (np.abs(y) / 80.0) ** 3, 0.0, 1.0)


VIEWS = {
    "concrete": (valley, (34.0, -34.0, -2.0), (4.0, 0.0, -2.6), 30, {}),
    "girder": (valley, (30.0, -21.0, -1.0), (6.0, 0.0, -1.2), 30, {}),
    "truss": (valley, (52.0, -30.0, 2.5), (16.0, 0.0, 1.8), 28, {"span": 80.0}),
    "tunnel": (hill, (-70.0, -7.5, 4.0), (-45.0, 0.0, 4.6), 26, {"look": "stone"}),
    "wall": (hill, (-52.0, -1.0, 6.5), (-24.0, 1.0, 4.0), 26, {"look": "brick"}),
    "bank": (hill, (-56.0, -3.0, 6.0), (-24.0, 4.0, 4.0), 26, {"span": 30.0}),
    "pit": (None, (-14.6, -1.9, 2.2), (-10.2, 0.05, -0.55), 26, {}),
    "stands": (None, (-13.0, -7.0, 1.9), (-9.2, -3.9, 0.35), 30, {}),
    "craneway": (None, (-41.6, -6.0, 1.7), (-34.0, -1.6, -0.2), 26, {"span": 8.0}),
}


def scene_of(kind, more=None):
    """A new scene with one kind, for the pictures here and those of the guide."""
    from fresing_render.blender import maker_rail_works as K
    from fresing_render.blender import maker_rails, maker_terrain, world
    from fresing_render.core import rail_draw as D
    ground, _eye, _at, _lens, settings = VIEWS[kind]
    scene = bpy.context.scene
    if ground is not None:
        t = maker_terrain.make(scene, 260.0, 150.0, 0.5)
        X, Y = t.grid(t.whole())
        t.base[...] = ground(X, Y)
        for s in list(t.stamps):
            t.remove_stamp(s.id)
        t.refresh_all()
        maker_terrain.update(scene)
        up = 1.4 if ground is valley else 0.7
        ids = maker_rails.draw(scene, [(-125.0, -2.0), (125.0, -2.0)], D.Want("main", count=2))
        n = maker_rails.kept(scene)
        maker_rails.apply(scene, n.put(D.replace(n.track(ids[0]), heights=((0.0, up), (250.0, up)), follow=False)), ids)
        at = 125.0
    else:
        me = bpy.data.meshes.new("floor")
        me.from_pydata([(-70, -70, 0), (70, -70, 0), (70, 70, 0), (-70, 70, 0)], [], [(0, 1, 2, 3)])
        ob = bpy.data.objects.new(world.FLOOR_NAME, me)
        scene.collection.objects.link(ob)
        m = bpy.data.materials.new("floor")
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (0.30, 0.31, 0.31, 1), 0.4
        me.materials.append(m)
        ids = maker_rails.draw(scene, [(-37.5, 0.0, 0.0), (37.5, 0.0, 0.0)], D.Want("port" if kind == "craneway" else "yard", "cast_in", floor=True))
        at = 37.5
    wid, _said = K.add(scene, kind, ids[0], at, lift=False, **{**settings, **(more or {})})
    if kind == "craneway":
        K.change(scene, wid, a=0.5, b=74.5)
    return wid


def main(argv):
    out = option(argv, "--out", os.path.join(REPO, "fresing_render", "data", "rail_works"))
    size = [int(v) for v in option(argv, "--size", "240x180").split("x")]
    samples = int(option(argv, "--samples", "48"))
    grey = "--grey" in argv
    argv = [a for a in argv if a != "--grey"]
    os.makedirs(out, exist_ok=True)
    fresing_render.register()
    from fresing_render.blender import rails
    from fresing_render.core import rail_work_kinds as WK
    for kind in argv or list(WK.KINDS):
        bpy.ops.wm.read_homefile(use_empty=True)
        scene = bpy.context.scene
        scene_of(kind)
        light(scene, kind)
        _g, eye, at, lens, _s = VIEWS[kind]
        cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
        scene.collection.objects.link(cam)
        scene.camera = cam
        cam.location, cam.data.lens, cam.data.clip_end = eye, lens, 4000.0
        cam.rotation_euler = (Vector(at) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
        r = scene.render
        r.engine = "CYCLES"
        scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.max_bounces = samples, True, 6
        scene.view_settings.view_transform = "AgX"
        r.resolution_x, r.resolution_y, r.resolution_percentage = *size, 100
        r.image_settings.file_format, r.image_settings.quality = "JPEG", 90
        if grey:
            m = bpy.data.materials.new("grey")
            m.use_nodes = True
            m.node_tree.nodes["Principled BSDF"].inputs[0].default_value = (0.5, 0.5, 0.5, 1)
            bpy.context.view_layer.material_override = m
        rails.sync_for_render(scene)
        r.filepath = os.path.join(os.path.abspath(out), kind + ("_grey" if grey else "") + ".jpg")
        bpy.ops.render.render(write_still=True)


def light(scene, kind):
    w = bpy.data.worlds.new("sky")
    w.use_nodes = True
    n = w.node_tree
    sky = n.nodes.new("ShaderNodeTexSky")
    az = {"wall": 200.0, "bank": 200.0, "tunnel": 235.0}.get(kind, 215.0)
    el = 42.0
    sky.sun_elevation, sky.sun_rotation, sky.sun_disc = math.radians(el), math.radians(az), False
    n.links.new(sky.outputs[0], n.nodes["Background"].inputs[0])
    n.nodes["Background"].inputs[1].default_value = 0.11
    scene.world = w
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy, sun.data.angle = 4.0, 0.01
    a, e = math.radians(az), math.radians(el)
    sun.rotation_euler = Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e))).to_track_quat("Z", "Y").to_euler()
    scene.collection.objects.link(sun)


if __name__ == "__main__":
    main(sys.argv[1:])
