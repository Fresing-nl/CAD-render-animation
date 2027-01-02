"""1054m. Make the shared, disposable project once in a fresh 5.2.3 process."""
import math
import sys
from pathlib import Path

import bpy
import numpy as np


def details(scene, z):
    def colour(name, rgb):
        mat = bpy.data.materials.new(name)
        mat.diffuse_color = (*rgb, 1)
        mat.use_nodes = True
        node = mat.node_tree.nodes.get("Principled BSDF")
        node.inputs["Base Color"].default_value = (*rgb, 1)
        if name == "Safety yellow":
            node.inputs["Emission Color"].default_value = (*rgb, 1)
            node.inputs["Emission Strength"].default_value = .45
        return mat

    dark = colour("Graphite", (.025, .04, .06))
    yellow = colour("Safety yellow", (1, .52, .015))
    red = colour("Red rubber", (.75, .035, .012))

    def add(data, mat):
        obj = bpy.data.objects.new(data.name, data)
        scene.collection.objects.link(obj)
        obj.location.z = z
        data.materials.append(mat)
        return obj

    def tube(name, points, radius, mat):
        c = bpy.data.curves.new(name, "CURVE")
        c.dimensions = '3D'
        c.bevel_depth = radius
        s = c.splines.new('POLY')
        s.points.add(len(points) - 1)
        for p, xyz in zip(s.points, points):
            p.co = (*xyz, 1)
        add(c, mat)

    for i, size in enumerate((.003, .005, .008)):
        tube("Thin wire", [(x, 0, 1.1 + .21*i + .012*x*x) for x in np.linspace(-4, 4, 61)], size, dark)
    for x in (-4, -2, 0, 2, 4):
        tube("Post", [(x, 0, -3), (x, 0, 1.9 if abs(x) == 4 else .74)], .045, dark)
    for h in (.18, .72):
        tube("Rail", [(-4, 0, h), (4, 0, h)], .045, yellow)
    tube("Hose", [(2.1 + 1.5*t, -.12, .78 - 1.8*math.sin(math.pi*t)**.55)
                  for t in np.linspace(0, 1, 101)], .065, red)
    board = bpy.data.meshes.new("Plate")
    board.from_pydata([(-1.3, -.10, .12), (1.3, -.10, .12), (1.3, -.10, .78), (-1.3, -.10, .78)], [], [(0, 1, 2, 3)])
    add(board, dark)
    label = bpy.data.curves.new("Small text", 'FONT')
    label.body = "FRESING    1054 M    /    0123456789"
    label.align_x = label.align_y = 'CENTER'
    label.size = .13
    obj = add(label, yellow)
    obj.location = (0, -.13, z + .45)
    obj.rotation_euler.x = math.pi / 2


def make(app, village, path):
    from importlib import import_module
    mp = import_module(app + ".blender.make_place")
    terrain = import_module(app + ".blender.maker_terrain")
    data, place, store = [import_module(app + ".core." + k) for k in ("mapdata", "real_place", "place_store")]
    scene = bpy.context.scene
    for obj in list(scene.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    square = store.Square.of(44., -30., 1000.)
    # Same made-up map as test_make_place. No downloads or outside files.
    grid = terrain.T.Terrain.new(1000., 1000., 2.)
    x, y = grid.grid(grid.whole())
    ground = 62 + .035*y + .8*np.sin(x/61 + .7)*np.sin(y/47)
    mp.make_now(scene, lambda: place.make(data.read(village), 44., -30., 1000., step=2., ground=ground), square)
    z = float(terrain.current(scene).height(0., 0.)) + 2.4
    details(scene, z)
    scene["trial_target"] = z + .55
    scene["trial_count"] = len(scene.objects)
    scene.fresing.use_gpu = True
    bpy.context.view_layer.update()
    print("Village", len(scene.objects), "objects, target", scene["trial_target"], flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True, check_existing=False)


if __name__ == "__main__":
    if bpy.app.version != (5, 2, 3):
        raise RuntimeError("Make the shared project in Blender 5.2.3")
    if "--" in sys.argv:
        make("bl_ext.user_default.fresing_render", *map(Path, sys.argv[sys.argv.index("--")+1:]))
    else:  # Linux build and tests with bpy
        root = Path(__file__).resolve().parents[2]
        sys.path.insert(0, str(root))
        import fresing_render
        bpy.ops.wm.read_factory_settings(use_empty=True)
        fresing_render.register()
        make("fresing_render", root/"tests/data/place/village.json", Path(sys.argv[1]).resolve())
