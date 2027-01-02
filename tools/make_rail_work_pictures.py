"""The small pictures of what a railway track can lie on, in or between, on the Outdoor tab (task 0904g): ``fresing_render/data/rail_works/<kind>.jpg``, one per kind
in ``core/rail_work_kinds.KINDS`` and ``mouth_<mouth>.jpg`` for every way a tunnel begins, rendered from the app's own ones. Run again when a kind is new or looks different::

    ~/venv/bin/python tools/make_rail_work_pictures.py [kind … | fits] [--out <folder>] [--size 240x180] [--samples 48] [--grey]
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


def dip(deep, half, soft=4):
    """A valley ``deep`` m deep, ``half`` m from its middle to where its side is half down."""
    return lambda x, y: -deep * np.exp(-0.7 * (np.asarray(x) / half) ** soft)


def hill(x, y):
    return 17.0 * np.exp(-(x / 45.0) ** 4) * np.clip(1.0 - (np.abs(y) / 80.0) ** 3, 0.0, 1.0)


MOUTH_EYE = {"wings": (-64.0, -5.5, 3.6), "cover": (-70.0, -13.0, 9.0), "gallery": (-72.0, -5.5, 3.6), "hood": (-70.0, -10.0, 5.0), "ramp": (-72.0, -4.8, 8.5)}


def _low(up):
    return lambda x, y: np.full(np.shape(x), -up)


VIEWS = {
    "concrete": (valley, (34.0, -34.0, -2.0), (4.0, 0.0, -2.6), 30, {}),
    "beams": (_low(5.6), (20.0, -23.0, -3.6), (1.0, 0.0, -0.6), 28, {"stretch": (-28.0, 28.0)}),
    "girder": (valley, (30.0, -21.0, -1.0), (6.0, 0.0, -1.2), 30, {}),
    "half_through": (_low(5.0), (10.5, -24.0, -2.8), (-0.5, 0.0, 0.0), 27, {"stretch": (-14.0, 14.0), "span": 28.0, "look": "blue"}),
    "truss": (valley, (52.0, -30.0, 2.5), (16.0, 0.0, 1.8), 28, {"span": 80.0}),
    "warren": (dip(6.0, 46.0, 6), (56.0, -34.0, 0.5), (8.0, 0.0, 2.2), 27, {"stretch": (-40.0, 40.0), "span": 80.0, "look": "grey"}),
    "whipple": (dip(6.0, 46.0, 6), (40., -58., 5.), (2., 0., 4.), 31, {"stretch": (-40., 40.), "span": 80., "look": "green"}),
    "howe": (dip(6.0, 46.0, 6), (40., -58., 5.), (2., 0., 4.), 31, {"stretch": (-40., 40.), "span": 80., "look": "rust"}),
    "lattice": (dip(6.0, 46.0, 6), (40., -58., 5.), (2., 0., 4.), 31, {"stretch": (-40., 40.), "span": 80., "look": "blue"}),
    "camel": (dip(6.0, 46.0, 6), (40., -58., 5.), (2., 0., 4.), 31, {"stretch": (-40., 40.), "span": 80., "look": "red"}),
    "k_frame": (dip(6.0, 46.0, 6), (40., -58., 5.), (2., 0., 4.), 31, {"stretch": (-40., 40.), "span": 80., "look": "grey"}),
    "bow": (dip(6.0, 46.0, 6), (56.0, -36.0, 0.5), (6.0, 0.0, 4.2), 26, {"stretch": (-40.0, 40.0), "span": 80.0, "look": "red"}),
    "steel_arch": (dip(8.0, 64.0, 6), (76.0, -48.0, 0.0), (6.0, 0.0, 7.0), 24, {"stretch": (-58.0, 58.0), "span": 116.0}),
    "concrete_arch": (dip(26.0, 46.0, 4), (58.0, -54.0, -2.0), (2.0, 0.0, -9.0), 26, {"stretch": (-50.0, 50.0)}),
    "stone_arch": (dip(8.0, 28.0), (27.0, -24.0, -3.4), (1.0, 0.0, -2.6), 28, {"stretch": (-25.0, 25.0)}),
    "brick_arch": (_low(6.8), (9.0, -20.0, -4.6), (0.0, 0.0, -2.0), 28, {"stretch": (-13.0, 13.0), "span": 12.0}),
    "viaduct": (dip(20.0, 60.0), (54.0, -46.0, -9.0), (-2.0, 0.0, -7.5), 25, {"stretch": (-70.0, 70.0)}),
    "stayed": (dip(9.0, 100.0, 8), (100.0, -72.0, 2.0), (-8.0, 0.0, 12.0), 22, {"stretch": (-105.0, 105.0)}),
    "lift": (dip(7.0, 42.0, 6), (46.0, -36.0, 0.5), (2.0, 0.0, 9.0), 22, {"stretch": (-36.0, 36.0), "span": 44.0}),
    "swing": (dip(6.0, 32.0, 6), (32.0, -24.0, -0.5), (1.0, 0.0, -0.4), 27, {"stretch": (-27.0, 27.0)}),
    "trestle": (dip(11.0, 34.0), (27.0, -25.0, -4.0), (-1.0, 0.0, -3.6), 26, {}),
    "culvert": (_low(3.4), (6.0, -20.0, -1.6), (0.0, -6.0, -1.7), 30, {}),
    "tunnel": (hill, (-70.0, -7.5, 4.0), (-45.0, 0.0, 4.6), 26, {"look": "stone"}),
    "wall": (hill, (-52.0, -1.0, 6.5), (-24.0, 1.0, 4.0), 26, {"look": "brick"}),
    "bank": (hill, (-56.0, -3.0, 6.0), (-24.0, 4.0, 4.0), 26, {"span": 30.0}),
    "pit": (None, (-14.6, -1.9, 2.2), (-10.2, 0.05, -0.55), 26, {}),
    "stands": (None, (-13.0, -7.0, 1.9), (-9.2, -3.9, 0.35), 30, {}),
    "craneway": (None, (-41.6, -6.0, 1.7), (-34.0, -1.6, -0.2), 26, {"span": 8.0}),
    **{"mouth_" + m: (hill, MOUTH_EYE.get(m, (-60.0, -6.0, 3.4)), (-44.0, 0.0, 4.4), 26,
                      {"mouth": m, "look": m if m in ("stone", "brick") else "concrete"}) for m in ("wings", "stone", "brick", "rock", "hood", "cover", "gallery", "ramp")},
}
ALONE = ("k_frame", "camel", "lattice", "howe", "whipple", "steel_arch", "stayed", "viaduct", "warren", "bow", "concrete_arch")          # longer than the others: a wider piece of land


def scene_of(kind, more=None):
    """A new scene with one kind, for the pictures here and those of the guide."""
    from fresing_render.blender import maker_rail_works as K
    from fresing_render.blender import maker_rails, maker_terrain, world
    from fresing_render.core import rail_draw as D
    ground, _eye, _at, _lens, settings = VIEWS[kind]
    scene = bpy.context.scene
    if ground is not None:
        t = maker_terrain.make(scene, 260.0 if kind not in ALONE else 340.0, 150.0, 0.5)
        X, Y = t.grid(t.whole())
        t.base[...] = ground(X, Y)
        for s in list(t.stamps):
            t.remove_stamp(s.id)
        t.refresh_all()
        maker_terrain.update(scene)
        up = 1.4 if ground not in (hill, ) else 0.7
        half = 125.0 if kind not in ALONE else 165.0
        ids = maker_rails.draw(scene, [(-half, -2.0), (half, -2.0)], D.Want("main", count=2))
        n = maker_rails.kept(scene)
        maker_rails.apply(scene, n.put(D.replace(n.track(ids[0]), heights=((0.0, up), (2 * half, up)), follow=False)), ids)
        at = half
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
    want = {**settings, **(more or {})}
    if "stretch" in want:
        want["stretch"] = tuple(at + v for v in want["stretch"])
    wid, _said = K.add(scene, "tunnel" if kind.startswith("mouth_") else kind, ids[0], at, lift=False, **want)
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
    if argv == ["fits"]:
        return four(out)
    fresing_render.register()
    from fresing_render.blender import rails
    from fresing_render.core import rail_work_kinds as WK
    for kind in argv or [*WK.KINDS, *("mouth_" + m for m in WK.MOUTHS)]:
        bpy.ops.wm.read_homefile(use_empty=True)
        scene = bpy.context.scene
        scene_of(kind)
        light(scene, "tunnel" if kind.startswith("mouth_") else kind)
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


def four(folder, names=("concrete", "stone_arch", "truss", "tunnel")):
    """``fits.jpg``: four of them in one picture, for the choice that leaves it to the app."""
    from PIL import Image
    pics = [Image.open(os.path.join(folder, n + ".jpg")) for n in names]
    w, h = pics[0].size
    out = Image.new("RGB", (w, h), (30, 30, 30))
    for i, p in enumerate(pics):
        out.paste(p.resize((w // 2 - 1, h // 2 - 1), Image.LANCZOS), ((i % 2) * (w // 2 + 1), (i // 2) * (h // 2 + 1)))
    out.save(os.path.join(folder, "fits.jpg"), quality=90)


if __name__ == "__main__":
    main(sys.argv[1:])
