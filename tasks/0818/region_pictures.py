"""The pictures of tasks 0818c: one region of the world round the test crane – trees in a row along a road, a wood behind, bushes,
grass and a shallow pond with what grows in the wet –, at eye height and from a crane.

    ~/venv/bin/python tasks/0818/region_pictures.py <region> <out folder> [--ground sand] [--samples 24] [--width 960]"""
import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("region")
ap.add_argument("out")
ap.add_argument("--ground", default="")
ap.add_argument("--samples", type=int, default=24)
ap.add_argument("--width", type=int, default=960)
a = ap.parse_args()

import fresing_render  # noqa: E402
fresing_render.register()
from fresing_render.blender import cameras, maker_scatter as MS, maker_terrain as MT  # noqa: E402
from fresing_render.blender import ops_maker_roads as OR, ops_maker_water as OW, surroundings, workspaces  # noqa: E402

bpy.ops.wm.read_homefile(use_empty=True)
sc = bpy.context.scene
workspaces.use_all(sc)
assert bpy.ops.fresing.import_step(filepath=str(ROOT / "tests/data/test_crane_a.step"), quality="draft") == {"FINISHED"}
sc = bpy.context.scene
t = MT.make(sc, 150.0, 150.0, 0.5)
MT.take_the_floor(sc)
x0, y0, x1, y1 = t.rect
cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
t.hills(amp=2.2, scale=38.0, seed=5, keep_flat=34.0, centre=(cx, cy))
MT.update(sc)
if a.ground:
    MT.set_kind(sc, 0, a.ground)
OR.draw(sc, "road", [(cx - 73, cy - 15), (cx - 20, cy - 15), (cx + 25, cy - 15), (cx + 73, cy - 13)])
pond = OW.draw_pond(sc, [(cx - 44, cy + 1), (cx - 28, cy - 5), (cx - 13, cy - 3), (cx - 11, cy + 8), (cx - 22, cy + 17), (cx - 42, cy + 15)])
OW.change(sc, pond, depth=0.6)
MS.set_region(sc, a.region)


def layer(kind, place, dabs, **own):
    ly = MS.add_layer(sc, kind, place=place, **own)
    for x, y, r in dabs:
        MS.paint(sc, ly.id, cx + x, cy + y, r)
    n = MS.count(sc, ly.id)
    print("LAYER", kind, place or "-", n, flush=True)
    return n


strip = lambda y, r, xs: [(x, y, r) for x in xs]  # noqa: E731
few = a.region == "steppe"                                  # trees only along the water
trees = layer("broadleaf", "wood", strip(27, 9, range(-66, -6, 6)) + strip(38, 8, range(-66, -30, 6)) if few else strip(31, 9, range(-66, 70, 7)) + strip(46, 11, range(-66, 70, 7)))
trees += layer("broadleaf", "road", [] if few else strip(3.0, 8.0, [*range(-70, -52, 5), *range(20, 72, 5)]))
trees += layer("broadleaf", "yard", [] if few else strip(17, 6, range(-6, 40, 5)))
trees += layer("broadleaf", "wet", strip(2, 8, range(-40, -12, 5)) + strip(10, 8, range(-40, -12, 5)))
layer("bush", "", (strip(32, 8, range(0, 64, 6)) if few else []) + strip(20, 3.2, range(-10, 48, 4)) + strip(-5, 2.0, [-9, -7, 11, 14]))
layer("bush", "wet", strip(-5, 2.5, [-36, -30, -20]))
layer("grass", "", strip(12, 14, range(-60, 62, 8)) + strip(24, 14, range(-60, 62, 8)) + strip(-7, 3, range(-60, 62, 3)), density=0.10 if a.ground == "sand" else 0.6)
layer("grass", "wet", strip(0, 3.0, range(-60, -45, 3)), density=0.6)
print("TREES", trees, flush=True)

p = surroundings.add_prop(sc, "PERSON")
at = lambda x, y, up=0.0: Vector((cx + x, cy + y, float(t.height_fine(np.array([cx + x]), np.array([cy + y]))[0]) + up))  # noqa: E731
p.location = at(5.5, -6.0)
sc.fresing.background = "SKY"
bpy.context.view_layer.update()
sc.render.engine = "CYCLES"
sc.cycles.device, sc.cycles.samples, sc.cycles.use_denoising = "CPU", a.samples, True
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = a.width, a.width * 9 // 16, 100
pts = np.array([(cx - 30, cy - 30, 0.0), (cx + 30, cy + 30, 6.0)])
os.makedirs(a.out, exist_ok=True)
for name, eye, to, lens in (("eye", at(-7, -24.5, 1.7), at(-9.5, 0, 4.9), 20.0), ("crane", at(-14, -58, 36.0), at(0, 8, 0), 28.0)):
    cam = cameras.add_camera(sc, "HIGH", lens, name, points=pts)
    cam.matrix_world = Matrix.LocRotScale(eye, (to - eye).to_track_quat("-Z", "Y"), None)
    sc.camera = cam
    bpy.context.view_layer.update()
    sc.render.filepath = os.path.abspath(os.path.join(a.out, f"{a.region}_{name}.png"))
    bpy.ops.render.render(write_still=True)
sys.stdout.flush()
os._exit(0)
