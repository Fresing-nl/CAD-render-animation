"""Task 0784: the shot proposals on one test model – rules, framing, times; --render <dir>: small Cycles pictures.

usage: ~/venv/bin/python tasks/0784/shots.py <model> [--rounds 8] [--render <dir>] [--light]"""
import argparse
import json
import os
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)
import bpy  # noqa: E402
import addon_utils  # noqa: E402
import numpy as np  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import cameras, shot_proposals as SP  # noqa: E402
from fresing_render.core import shot_rules as R  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("model")
ap.add_argument("--rounds", type=int, default=8)
ap.add_argument("--render", default="")
ap.add_argument("--light", action="store_true")
a = ap.parse_args()

bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
sc = bpy.context.scene
bpy.ops.fresing.import_step(filepath=os.path.join(ROOT, "tests", "data", f"test_{a.model}.step"), quality="normal")
t0 = time.perf_counter()
read = SP.Reading(sc)
out = {"model": a.model, "parts": len(read.parts), "size": [round(x, 2) for x in read.model.size],
       "shape": read.model.shape, "use": read.model.use, "paint": read.model.paint, "motion": read.motion}
breaks, alike, fills = [], 0, []
for r in range(a.rounds):
    cams = SP.propose(sc, read=read)
    if r == 0:
        out["first_s"] = round(time.perf_counter() - t0, 2)
    mid = (read.lo + read.hi) / 2
    views = []
    for c in cams:
        sh, m = SP.shot_of(c)
        b = R.check(sh, m)
        if sh.kind != "detail":
            fr = SP.shares(sc, c, read.points)
            b += R.check_framing(fr)
            fills.append(round(max(fr[:2]), 3))
            at = mid
            z = (c.location.z - read.lo[2]) / read.model.height
            lo, hi = R.height_band(m)
            if not lo - .02 <= z <= hi + .02:
                b.append(f"S2 real {z:.2f} wanted {sh.height_share}")
        else:
            at = np.array(cameras.focus_marker(c).matrix_world.translation)
        views.append(SP.view_of(c, at))
        breaks += [(r, c.name, x) for x in b]
    for i, j in ((0, 1), (0, 2), (1, 2)):
        if not R.differ(views[i], views[j]):
            d = np.degrees(np.arccos(np.clip(views[i][0] @ views[j][0], -1, 1)))
            print("ALIKE", a.model, r, i, j, round(d), [round(v[1], 1) for v in views], [SP.shot_of(c)[0].azimuth for c in cams])
    alike += sum(not R.differ(views[i], views[j]) for i, j in ((0, 1), (0, 2), (1, 2)))
    if a.render and r == 0:
        sc.render.engine = "CYCLES"
        sc.cycles.samples = 24
        sc.cycles.use_denoising = True
        sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 640, 360, 100
        for k, c in enumerate(cams, 1):
            sc.camera = c
            if a.light:
                bpy.ops.fresing.shot_light()
            sc.render.image_settings.file_format = "JPEG"
            sc.render.filepath = os.path.join(a.render, f"{a.model}{'_light' if a.light else ''}_{k}.jpg")
            bpy.ops.render.render(write_still=True)
            sh = SP.shot_of(c)[0]
            out[f"shot{k}"] = [c.name, R.shot_words(sh), R.light_words(sh)]
if os.environ.get("PAINT"):
    from fresing_render.blender import build
    for g in sc.fresing.groups:
        print("GROUP", g.name, g.material, g.color, [n for n, o in zip(read.names, read.parts) if o.get(build.PROP_GROUP) == g.name][:8])
out.update(breaks=breaks, alike=alike, fill=[min(fills), max(fills)])
print("RESULT", json.dumps(out, ensure_ascii=False))
