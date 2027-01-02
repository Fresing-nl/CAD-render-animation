"""Render a side-by-side study with the same mesh and material as Life."""
from pathlib import Path
import sys
import bpy
from mathutils import Vector

root = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(root), str(root/"tools")]
import machine_sheet as stage
from fresing_render.blender import life
from fresing_render.core.life_herd import shape, LOOK, REST, RISE

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.samples = 5
sc.cycles.use_denoising = False
sc.cycles.max_bounces = 2
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = "JPEG"
cam, sun = stage.stage(sc, grey=True)
sun.rotation_euler = (.82, -.42, .15)
sc.render.resolution_x, sc.render.resolution_y = 1400, 470
sc.render.image_settings.quality = 94
mat = life.material()
animals = [(LOOK, "cow", -3.2, -.36), (0, "cow", .2, 0), (REST, "cow", 3.1, -.4)]
if "walk" in sys.argv:
    animals = [(40003, "cow", -3.2, 0), (RISE+36, "cow", 0, 0), (40024, "cow", 3.15, -.5)]
if "flock" in sys.argv:
    animals = [(LOOK, "horse", -3.2, -.18), (LOOK, "sheep", -.47, -.55), (3, "sheep", 1.3, .25), (LOOK, "dog", 3.35, -.15)]
for code, key, x, turn in animals:
    col = life.shapes(key, [shape(code, False, key)], mat)
    ob = col.objects[0]
    sc.collection.objects.link(ob)
    ob.location.x, ob.rotation_euler.z = x, turn
cam.location = (1,-10,2.1)
cam.rotation_euler = (Vector((.18,0,.92))-cam.location).to_track_quat("-Z","Y").to_euler()
cam.data.lens = 35
sc.render.filepath = str(Path(sys.argv[1]).resolve())
bpy.ops.render.render(write_still=True)
