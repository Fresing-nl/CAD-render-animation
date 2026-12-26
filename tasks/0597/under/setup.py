"""Task 0597 piece U: the app's own scene (test model + today's sea) built from Python, as tasks/0404/pictures.py does.

    from setup import build
    scene, info = build(work, model="test_thrusters.step", sea="NORTH_SEA", w=640, h=360, samples=16, threads=1)

Nothing of the app is changed: the scene is made by the app's own functions; the under-water prototype
(``underwater.py``) adds its objects and node patches afterwards, at run time.
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, ROOT)

import bpy  # noqa: E402,I001
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402

_REGISTERED = []


def build(work, model="test_thrusters.step", sea="NORTH_SEA", w=640, h=360, samples=16, threads=1,
          depth=14.0, clarity=12.0, quality="LOW", water=5.15):
    os.makedirs(work, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    if not _REGISTERED:
        fresing_render.register()
        _REGISTERED.append(1)
    from fresing_render.blender import ops_import, sea_settings, world
    ops_import._ROOT_OVERRIDE[:] = [os.path.join(work, "cache")]
    bpy.ops.wm.read_homefile(use_empty=True)
    step = os.path.join(ROOT, "fresing_render", "data", model)
    assert bpy.ops.fresing.import_step(filepath=step, quality="normal") == {"FINISHED"}
    scene = bpy.context.scene
    s = scene.fresing
    s.env_detail, s.background = "DETAILED", "SEA"
    s.sea_moving = s.sea_foam = True
    s.use_gpu = False
    sea_settings.apply_type(scene, sea)
    s.water_level = water                 # the test vessel floats: waterline at world z = 0 (draft 2.5 m)
    s.sea_depth = depth
    s.sea_clarity = clarity
    s.sea.quality = quality
    world.apply(scene, s)
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.resolution_percentage = 100
    scene.render.threads_mode = "FIXED"
    scene.render.threads = threads
    st = scene.render.image_settings
    st.file_format, st.quality = "JPEG", 90
    return scene
