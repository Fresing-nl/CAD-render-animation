"""Study 0532: import the invented lay line and set it up as one cable (or two), Build, measure, check.

    ~/venv/bin/python tasks/0532/run_line.py <lay_line.step> <out folder> [one|two]   -> <out>/line_<route>.json + .blend
"""
import json
import os
import sys
import time

import bpy
import addon_utils
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..")))
sys.path.insert(0, HERE)
import fresing_render  # noqa: E402
from fresing_render.blender import paths, paths_sea, spool, tracks  # noqa: E402
import lay_set_up as L  # noqa: E402

step, out = sys.argv[1], sys.argv[2]
route = sys.argv[3] if len(sys.argv) > 3 else "one"
os.makedirs(out, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
sc = bpy.context.scene
sc.fresing.out_folder = out
t0 = time.perf_counter()
assert bpy.ops.fresing.import_step(filepath=step, quality="draft") == {"FINISHED"}
res = {"import_s": time.perf_counter() - t0, "objects": len(sc.objects)}
r = L.set_up(sc, route=route)
res.update(r)
L.update()
for name in r["cables"]:
    it = paths.find(sc, name)
    res.setdefault("cable", {})[name] = {"length": it.length, "contacts": [(c.name, c.kind, round(c.radius, 4)) for c in it.contacts],
                                          "a_kind": it.a_kind, "b_kind": it.b_kind, "problem": it.problem, "moving": it.moving}
res["sea_numbers_pose"] = paths_sea.numbers(sc, paths.find(sc, r["cables"][-1]))
for s in sc.fresing.spools:
    res.setdefault("spool", {})[s.name] = {"kind": s.kind, "cable": s.cable, "layers": s.layers, "layer": s.layer,
                                           "on_spool": s.on_spool, "capacity": s.capacity, "problem": s.problem,
                                           "r1": s.r1, "pitch": s.pitch}
b = L.build_lay(sc)
res.update(b)
res["frames"] = sc.frame_end - sc.frame_start + 1
res["playback_ms"] = L.playback_ms(sc)
res["playback_ms_2"] = L.playback_ms(sc)
for name in r["cables"]:
    it = paths.find(sc, name)
    res["cable"][name]["problem_after"] = it.problem
sc.frame_set(sc.frame_end)
res["sea_numbers_end"] = paths_sea.numbers(sc, paths.find(sc, r["cables"][-1]))
for s in sc.fresing.spools:
    res["spool"][s.name]["problem_after"] = s.problem
import checks as K  # noqa: E402
where = {"deck_z": 2.5, "water_z": 0.0}
for f in (sc.frame_start, sc.frame_end):
    sc.frame_set(f)
    for name in r["cables"]:
        res.setdefault("bends", {}).setdefault(name, {})[f] = K.smallest_bends(sc, paths.find(sc, name), where)
    res.setdefault("rope_meets_cable", {})[f] = K.rope_meets_cable(sc, paths.find(sc, r["cables"][0]))
try:
    res["pads"] = K.pads_vs_cable(sc, paths.find(sc, r["cables"][-1]))
except Exception as exc:  # noqa: BLE001
    res["pads"] = repr(exc)
res["marks"] = K.marks(sc, r["cables"])
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, f"line_{route}.blend"))
with open(os.path.join(out, f"line_{route}.json"), "w") as f:
    json.dump(res, f, indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o))
print(json.dumps(res, indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o))[:6000])
