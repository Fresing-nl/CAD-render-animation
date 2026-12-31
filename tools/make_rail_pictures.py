"""The small pictures of the kinds of railway track on the Outdoor tab (task 0904c): ``fresing_render/data/rail_kinds/<kind>.jpg``, one per kind in
``core/rail_types.TYPES``, rendered from the app's own tracks. Run again when a kind is new or looks different::

    ~/venv/bin/python tools/make_rail_pictures.py [kind …] [--out <folder>]
"""

import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

import fresing_render  # noqa: E402

SIZE = (240, 180)


def main(argv):
    out = os.path.join(REPO, "fresing_render", "data", "rail_kinds")
    if "--out" in argv:
        i = argv.index("--out")
        out = argv[i + 1]
        del argv[i:i + 2]
    os.makedirs(out, exist_ok=True)
    fresing_render.register()
    bpy.ops.wm.read_homefile(use_empty=True)
    from fresing_render.blender import maker_rails, maker_terrain
    from fresing_render.core import rail_draw as D
    from fresing_render.core import rail_offer as O
    from fresing_render.core import rail_types as T
    scene = bpy.context.scene
    maker_terrain.make(scene, 60.0, 60.0, 0.5)
    world = bpy.data.worlds.new("w")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.75, 0.85, 1.0, 1.0)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.9
    scene.world = world
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy, sun.data.angle, sun.rotation_euler = 3.5, 0.02, (0.75, 0.35, 0.4)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    for ob in (sun, cam):
        scene.collection.objects.link(ob)
    scene.camera = cam
    r = scene.render
    r.engine = "CYCLES"
    scene.cycles.samples, scene.cycles.use_denoising = 48, True
    scene.view_settings.view_transform = "AgX"
    r.resolution_x, r.resolution_y, r.resolution_percentage = *SIZE, 100
    r.image_settings.file_format, r.image_settings.quality = "JPEG", 88
    for kind in argv or list(T.TYPES):
        use = next(g.use for g in O.GROUPS.values() if kind in g.types)
        base = maker_rails.snapshot(scene)
        ids = maker_rails.draw(scene, [(-28.0, 0.0), (28.0, 0.0)], D.Want(use, kind))
        w = maker_rails.worked(scene).tracks[ids[0]]
        k = max(w.gauge, 1.1) / 1.435
        z = float(w.height(28.0)[0])
        cam.location = (-3.0 * k, -2.9 * k, z + 2.1 * k)
        cam.rotation_euler = (Vector((0.35 * k, 0.15 * k, z - 0.25)) - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = 32
        r.filepath = os.path.join(out, kind + ".jpg")
        bpy.ops.render.render(write_still=True)
        maker_rails.put_back(scene, base)


if __name__ == "__main__":
    main(sys.argv[1:])
