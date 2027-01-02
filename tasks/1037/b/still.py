"""A thin line on the paint at the highest mesh hit, without run-up. The same close camera as the film."""
import sys
from pathlib import Path

import bpy
import numpy as np

import measure
from clip import CLOSE
from measure import scenes


def mark(scene, hull, x, peak, z):
    from mathutils import Vector

    line = bpy.data.curves.new("Highest water", "CURVE")
    line.dimensions = "3D"
    line.bevel_depth = 0.008
    spline = line.splines.new("POLY")
    spline.points.add(len(x) - 1)
    inv = hull.matrix_world.inverted()
    for a, b, point in zip(x, peak + z, spline.points):
        ok, p, _, _ = hull.ray_cast(inv @ Vector((a, 45, b)), (0, -1, 0))
        assert ok
        q = hull.matrix_world @ p
        point.co = (q.x, q.y + 0.012, q.z, 1)
    m = bpy.data.materials.new("Guide")
    m.use_nodes = True
    emission = m.node_tree.nodes.new("ShaderNodeEmission")
    emission.inputs["Color"].default_value = (1, 0.58, 0.01, 1)
    emission.inputs["Strength"].default_value = 2
    m.node_tree.links.new(emission.outputs[0], m.node_tree.nodes["Material Output"].inputs[0])
    line.materials.append(m)
    ob = bpy.data.objects.new("Highest water", line)
    ob.visible_shadow = ob.visible_glossy = False
    scene.collection.objects.link(ob)


def still(folder):
    scenes.fresing_render.register()
    bpy.ops.wm.open_mainfile(filepath=str(folder / "before.blend"))
    scene = bpy.context.scene
    measure.E.sync(scene)
    sea = next(o for o in scene.objects if o.get(measure.SU.TAG) == "sea")
    hull = scenes._hull_box(scene)
    x = np.arange(-8, 13, 0.0625)
    peak = np.full_like(x, -np.inf)
    for f in range(1, 202):
        if f == 151:
            scenes._camera(scene, *CLOSE)
        scene.frame_set(f)
        peak = np.maximum(peak, measure.sample(sea, x, np.full_like(x, 28.25)))
    mark(scene, hull, x, peak, sea.matrix_world.translation.z)
    scene.render.resolution_x, scene.render.resolution_y = 1200, 675
    scene.render.image_settings.quality = 90
    scene.cycles.samples = 8
    scene.render.filepath = str(folder / "highest.jpg")
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    still(Path(sys.argv[1]).resolve())
