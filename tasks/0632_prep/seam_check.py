"""Prep 0632: a photo ground across a tile border and across the picture's own repeat line, top-down at 1 cm
a pixel. Needs Poly Haven's forrest_ground_01 1k maps in $SRC (CC0, downloaded by hand).
    OUT=<folder> SRC=<folder> ~/venv/bin/python tasks/0632_prep/seam_check.py all|colour
"""
import os, sys, math
import bpy, numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
OUT = os.environ.get("OUT", "/tmp")
import fresing_render
fresing_render.register()
from fresing_render.blender import maker_terrain as MT, ground_photo as GPB, texture_material, workspaces
from fresing_render.core import texture_maps as TM
MT.register()
bpy.ops.wm.read_homefile(use_empty=True)
sc = bpy.context.scene; workspaces.use_all(sc)
t = MT.make(sc, 60.0, 60.0, 0.5)
MT.update(sc)
SRC = os.environ.get("SRC", "")
files = [os.path.join(SRC, f) for f in sorted(os.listdir(SRC))]
VARIANT = sys.argv[-1]
maps = TM.recognise(files)
if VARIANT == "colour":
    maps = {"colour": maps["colour"]}
mat = texture_material.build("FRM forest", maps, 2.0); mat.use_fake_user = True
pm = sc.fresing.project_materials.add(); pm.name, pm.blend_mat = "own:libforest", mat.name
GPB.BREAKER["on"] = False
MT.set_look(sc, 0, "own:libforest")
print("tiles at", sorted({tuple(ob.location) for ob in MT.tiles(sc)})[:6])
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); sun.data.energy = 3
sun.rotation_euler = (math.radians(40), 0, 0.5); sc.collection.objects.link(sun)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = "ORTHO"; cam.data.ortho_scale = 4; cam.location = (0, 0.3, 10)
sc.render.engine = "CYCLES"; sc.cycles.samples = 16; sc.cycles.use_denoising = False
sc.render.resolution_x, sc.render.resolution_y = 400, 400
sc.render.filepath = OUT + f"/seam_{VARIANT}.png"
bpy.ops.render.render(write_still=True)
img = bpy.data.images.load(sc.render.filepath); px = np.array(img.pixels[:]).reshape(400, 400, 4)[..., :3].mean(axis=2)
col = px.mean(axis=0); row = px.mean(axis=1); print("rows 222..238 (y=0 near 230):", row[222:239].round(3))
print(VARIANT, "column means near x=0 (cols 195..205):", col[193:208].round(3))
