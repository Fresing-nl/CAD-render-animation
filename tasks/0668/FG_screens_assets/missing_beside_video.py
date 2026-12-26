"""0668 F: a project whose screen video is kept beside it (above 100 MB) opened where that video is missing (a
client's PC, the folder not sent along): what does a render show on the screen? bpy module, Cycles CPU, 24 x 24 px.
Run: ~/venv/bin/python tasks/0668/FG_screens_assets/missing_beside_video.py"""
import os, sys, tempfile, shutil
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, ROOT)
import numpy as np
import bpy, addon_utils
from mathutils import Vector
import fresing_render
from fresing_render.blender import build, ops_import, screens, ops_screen_video as sv
tmp = tempfile.mkdtemp()
ops_import._ROOT_OVERRIDE[:] = [os.path.join(tmp, "cache")]
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
assert bpy.ops.fresing.import_step(filepath=os.path.join(ROOT, "tests/data/test_decals_a.step"), quality="draft") == {"FINISHED"}
sc = bpy.context.scene
panel = next(o for o in build.iter_parts(sc) if o[build.PROP_NAME] == "PANEL")
screens.INSIDE_MAX = 1000                          # as the tests do: the video counts as "above 100 MB"
it = screens.add(panel, 5, (0.2, 0.15, 0.01), (0, 0, 1))
key = it.key
os.makedirs(os.path.join(tmp, "project"))
blend = os.path.join(tmp, "project", "Mill.blend")
bpy.ops.wm.save_as_mainfile(filepath=blend)
assert bpy.ops.fresing.screen_beside(key=key, filepath=os.path.join(ROOT, "tests/data/hmi_720p25.mp4")) == {"FINISHED"}
ob = screens.objects_of(screens.find(key)[1])[0]
bpy.context.view_layer.update()
c = sum((ob.matrix_world @ Vector(v) for v in ob.bound_box), Vector()) / 8
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
sc.collection.objects.link(cam)
cam.location = c + Vector((0, 0, 0.25))
cam.rotation_euler = (0, 0, 0)
cam.data.lens = 120
sc.camera = cam
r = sc.render
r.engine = "CYCLES"; sc.cycles.samples = 1; sc.cycles.use_denoising = False
r.resolution_x = r.resolution_y = 24; r.resolution_percentage = 100
r.image_settings.file_format = "PNG"
bpy.ops.wm.save_mainfile()

def centre_pixel(tag):
    sc = bpy.context.scene
    sc.frame_set(10)
    out = os.path.join(tmp, tag + ".png")
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(out)
    px = np.array(im.pixels[:]).reshape(24, 24, 4)[12, 12, :3]
    print(f"{tag}: centre pixel rgb {np.round(px, 2).tolist()}")

centre_pixel("video there")
shutil.rmtree(os.path.join(tmp, "project", "Mill screens"))
bpy.ops.wm.open_mainfile(filepath=blend)
it = screens.find(key)[1]
print("missing() lists it:", [i.key for _p, i in sv.missing(bpy.context.scene)] == [key],
      "| movie still set:", it.movie is not None, "| movie has data:", it.movie.has_data if it.movie else None)
centre_pixel("video missing")
