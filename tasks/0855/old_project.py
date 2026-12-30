"""Task 0855a: does a project saved by an older app (0.2.700) look the same in this one? Run by hand.

  python old_project.py make <folder of that app's source> <out>     three projects and their pictures, by that app
  python old_project.py look <folder of an app's source> <out> <tag>  opens them in this app, renders, says the difference
Each in a process of its own; 320 x 180, draft, on the processor.
"""

import os
import sys

import numpy as np

mode, source, out = sys.argv[1:4]
tag = sys.argv[4] if mode == "look" else "made"
sys.path.insert(0, source)
import bpy  # noqa: E402

import addon_utils  # noqa: E402  (after bpy)

HERE = os.path.dirname(os.path.abspath(__file__))
CRANE = os.path.join(HERE, "..", "..", "tests", "data", "test_crane_a.step")
CASES = ("studio", "sun", "weather")

bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
import fresing_render  # noqa: E402

fresing_render.register()
from fresing_render.blender import render  # noqa: E402


def picture(scene, path):
    s = scene.fresing
    s.out_format, s.out_custom_w, s.out_custom_h, s.use_gpu = "custom", 320, 180, False
    render.render_still(scene, s, "draft", filepath=path)


def pixels(path):
    img = bpy.data.images.load(path)
    px = np.empty(len(img.pixels), np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    return px * 255.0


for case in CASES:
    blend, made = (os.path.join(out, case + end) for end in (".blend", "_made.png"))
    if mode == "make":
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s = bpy.context.scene.fresing
        bpy.ops.fresing.import_step(filepath=os.path.abspath(CRANE), quality="draft")
        if case != "studio":
            s.background = "SKY"
        if case == "weather":
            s.weather.hour, s.weather.enabled = 12.0, True
        bpy.ops.wm.save_as_mainfile(filepath=blend)
        picture(bpy.context.scene, made)
        continue
    bpy.ops.wm.open_mainfile(filepath=blend)
    sc = bpy.context.scene
    s, v = sc.fresing, sc.view_settings
    mine = os.path.join(out, f"{case}_{tag}.png")
    picture(sc, mine)
    d = np.abs(pixels(mine) - pixels(made))
    print(f"RESULT {tag} {case}: light {s.lighting}, exposure {s.exposure}, new colours "
          f"{getattr(s, 'true_colours', '-')}, view {v.view_transform} / {v.look}; pixels differ at most {d.max():.0f} "
          f"of 255, mean {d.mean():.4f}")
