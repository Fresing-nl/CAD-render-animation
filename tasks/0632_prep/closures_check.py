"""Prep 0632: does the terrain material's 'closures exceeded 96 > 64' warning change a picture? Each patch
rendered with all 8 slots vs a material built only up to its slot (bpy module, Cycles CPU).
    OUT=<folder> ~/venv/bin/python tasks/0632_prep/closures_check.py
"""
import os, sys, math
import bpy, numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
OUT = os.environ.get("OUT", "/tmp")
import fresing_render
fresing_render.register()
from fresing_render.blender import maker_terrain as MT, ground_looks as BG, workspaces
MT.register()
bpy.ops.wm.read_homefile(use_empty=True)
sc = bpy.context.scene; workspaces.use_all(sc)
t = MT.make(sc, 40.0, 40.0, 0.5)
X = {k: -17.5 + k * 5 for k in range(1, 8)}
for k, x in X.items():
    t.paint_dab(k, x, 0, 2.2, edge_noise=0.0, hardness=1.0)
MT.update(sc)
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); sun.data.energy = 3
sun.rotation_euler = (math.radians(40), 0, 0.5); sc.collection.objects.link(sun)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = "ORTHO"; cam.data.ortho_scale = 42; cam.location = (0, 0, 30)
sc.render.engine = "CYCLES"; sc.cycles.samples = 16; sc.cycles.use_denoising = False; sc.cycles.seed = 1
sc.render.resolution_x, sc.render.resolution_y = 420, 100
mat = MT.tiles(sc)[0].data.materials[0]
def patch(name, k):
    sc.render.filepath = OUT + f"/{name}.png"
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(sc.render.filepath); px = np.array(img.pixels[:]).reshape(100, 420, 4)
    c = int(210 + X[k] * 10)
    return px[44:56, c - 6:c + 6, :3].mean(axis=(0, 1)).round(3)
for k in (1, 3, 5, 7):
    BG.material(t, mat)                       # all 8
    a = patch("full", k)
    mat[BG.MAT_KEY] = ""
    BG.material(t, mat, slots=k + 1)          # only slots 0 … k
    b = patch(f"upto{k}", k)
    mat[BG.MAT_KEY] = ""
    print(f"slot {k} {t.slots[k].kind}: 8 slots {tuple(a)}  vs  {k + 1} slots {tuple(b)}", flush=True)
