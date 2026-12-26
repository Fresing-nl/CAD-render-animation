"""Task 0852e: the three proposals of one test model as pictures (before and after), with the machine open.

usage: ~/venv/bin/python tasks/0852/e_shots.py <mill_cabinet|crane_a|gantry> <out folder>"""
import os
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)
import math  # noqa: E402

import bpy  # noqa: E402
import addon_utils  # noqa: E402
from mathutils import Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import joints, lead_motions, shot_proposals as SP, tour  # noqa: E402
from fresing_render.core import lead_motions as LC, shot_rules as R  # noqa: E402

model, out = sys.argv[1:3]
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
sc = bpy.context.scene
bpy.ops.fresing.import_step(filepath=os.path.join(ROOT, "tests", "data", f"test_{model}.step"), quality="normal")
if model == "mill_cabinet":
    from fresing_render.blender.tour_sets import film_shots
    film_shots.set_up(sc)
elif model == "crane_a":
    boom = tour._boom_joint(sc)
    lead_motions.add(sc, "Boom up", rows=[LC.Row(boom.name, 0.0, math.radians(50))])
else:
    for name, asm, way, far in (("Along", "Y.ASM", (0, 1, 0), 0.4), ("Across", "X.ASM", (1, 0, 0), 0.5),
                                ("Down", "Z.ASM", (0, 0, -1), 0.05)):
        ob = tour._ob(sc, asm)
        joints.create(sc, "SLIDE", [ob], ob.matrix_world.translation.copy(), Vector(way), name=name)
        lead_motions.add(sc, name, rows=[LC.Row(name, 0.0, far)])
bpy.context.view_layer.update()
SP.forget()
t0 = time.perf_counter()
cams = SP.propose(sc)
print(f"PROPOSED {model} {time.perf_counter() - t0:.2f} s")
for lm in sc.fresing.lead_motions:
    lead_motions.apply(sc, lm, 100.0)
bpy.context.view_layer.update()
sc.render.engine = "CYCLES"
sc.cycles.samples, sc.cycles.use_denoising = 16, True
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 480, 270, int(os.environ.get("PCT", 100))
sc.render.image_settings.file_format = "JPEG"
os.makedirs(out, exist_ok=True)
for k, c in enumerate(cams, 1):
    sh = SP.shot_of(c)[0]
    print("SHOT", model, c.name, "|", R.shot_words(sh), "|", getattr(sh, "purpose", ""))
    sc.camera = c
    sc.render.filepath = os.path.join(out, f"{model}_{k}.jpg")
    bpy.ops.render.render(write_still=True)
