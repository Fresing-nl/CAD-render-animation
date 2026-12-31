"""A small repeatable ground benchmark. Venv Python, close.py OUTPUT CHECKOUT."""

import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

root = Path(sys.argv[2]).resolve()
sys.path.insert(0, str(root))
import fresing_render
from fresing_render.blender import ground_pieces, maker_terrain, weather_look
from fresing_render.core import roads, terrain

assert Path(fresing_render.__file__).resolve().is_relative_to(root)
assert bpy.app.background and not bpy.data.filepath
bank = sys.argv[3:] == ["bank"]
out = Path(sys.argv[1]).resolve()
out.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
fresing_render.register()
s = bpy.context.scene
t = terrain.Terrain.new(48, 48, 0.5)
x, y = t.grid(t.whole())
t.base[:] = -0.053 * np.exp(-((x - 3.5) ** 2 / 2.5 + (y - 1) ** 2 / 1.6)) + 0.013 * np.sin(x * 1.6) * np.cos(y * 0.8)
t.paint[:] = 0
which = np.where(x < -3, 4, np.where(x < 2, 0, np.where(x < 7, 6, 2)))
for k in range(8):
    t.paint[k] = which == k
t.add_stamp(roads.new("track", ((-20.0, -15.0), (-7.0, -11.0), (0.0, -9.0), (5.0, -4.0), (20.0, -4.0)), width=3.6))
t.refresh_all()
maker_terrain.make(s, made=t)
if bank:
    from fresing_render.blender import maker_water
    from fresing_render.core.water import Pond

    maker_water.add(s, Pond(outline=((2.9, -2.0), (6.0, -1.5), (7.0, 2.0), (3.0, 3.0)), level=-0.16, bank=3.0, depth=0.45))
    from fresing_render.core.workshop_site import BuildingStamp

    # Place the coloured wall's footprint after the workshop synchronises its buildings.
    t = maker_terrain.current(s)
    stamp = BuildingStamp(polys=(((-9, 5.25), (11, 5.25), (11, 6.75), (-9, 6.75)),), z=0.0, slot=4)
    t.add_stamp(stamp)
    maker_terrain.update(s)
w = s.world = bpy.data.worlds.new("Sky")
w.use_nodes = True
w.node_tree.nodes.get("Background").inputs[0].default_value = (0.61, 0.76, 0.97, 1.0)
sun = bpy.data.lights.new("Sun", "SUN")
sun.energy = 4
ob = bpy.data.objects.new("Sun", sun)
s.collection.objects.link(ob)
ob.rotation_euler = (0.82, -0.53, 0.2)
for i in range(-4, 6):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(i * 2, 6.0, 1.75))
    ob = bpy.context.object
    ob.scale = (1.92, 1.5, 3.5)
    m = bpy.data.materials.new("Paint")
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (
        (0.39, 0.13, 0.057, 1.0) if i % 2 else (0.075, 0.125, 0.18, 1.0)
    )
    ob.data.materials.append(m)
cam = s.camera = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
s.collection.objects.link(cam)
cam.data.lens = 34
s.render.engine = "CYCLES"
s.cycles.samples = 6
s.cycles.use_denoising = True
s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = 640, 360, 100
s.render.use_persistent_data = True
s.render.image_settings.file_format = "PNG"
s.render.threads_mode = "FIXED"
s.render.threads = 1
views = [
    ((-4.0, -12.0, 1.65), (1.0, -8.0, -0.1)),
    ((-3.8, -0.8, 0.75), (-2.4, 1.8, 0)),
    ((3.1, -1.7, 0.64), (3.68, 1.2, 0.0)),
    ((8.0, -2.0, 1.4), (4.0, 0.25, 0.0)),
]
if bank:
    views = [((3.95, -2.95, 0.63), (2.9, -0.1, -0.14)), ((-7.0, 3.52, 0.66), (-4.0, 5.25, 0.02))]
    s.cycles.samples = 4
ground_pieces.ready(s)
if bank:
    assert t.stamp(stamp.id) is not None
for wet in (0.0,) if bank else (0.0, 0.95):
    if wet:
        s["fr_wx_wet"] = wet
        weather_look.node_group(True, False)
        for mat in bpy.data.materials:
            if mat.get(weather_look.TERRAIN_MAT):
                weather_look.wrap(mat)
    for i, (eye, aim) in enumerate(views):
        cam.location = eye
        cam.rotation_euler = (Vector(aim) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
        prefix = "bank" if bank else "wet" if wet else "dry"
        s.render.filepath = str(out / f"{prefix}{i}.png")
        start, wall = time.process_time(), time.perf_counter()
        bpy.ops.render.render(write_still=True)
        print(
            "TIME",
            wet,
            i,
            time.process_time() - start,
            time.perf_counter() - wall,
            sum("fr_ground_tile" in im for im in bpy.data.images),
            len(bpy.data.images),
            flush=True,
        )
fresing_render.unregister()
