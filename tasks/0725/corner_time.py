"""Task 0725: a workshop corner move timed on a big project (0669's ``a_workshop`` action, row "move a corner"),
in a background Blender – the same calls: the Simple page's Make round the model, then a corner moved 0.5 m, each
followed by a scene update.

    BLENDER_USER_RESOURCES=<settings with the app> blender -b <ship.blend> --python tasks/0725/corner_time.py -- <out.json>
"""
import importlib
import json
import math
import statistics
import sys
import time

import addon_utils
import bpy

argv = sys.argv[sys.argv.index("--") + 1:]
mod = next(m for m in addon_utils.modules() if m.__name__.endswith("fresing_render"))
addon_utils.enable(mod.__name__, default_set=True)
P = mod.__name__


def m(name):
    return importlib.import_module(P + "." + name)


sc = bpy.context.scene
build = m("blender.build")
MS, MW = m("blender.maker_simple"), m("blender.maker_workshop")
parts = list(build.iter_parts(sc))
mn, mx = build.world_bounds(parts)
w = math.ceil(float(mx[0] - mn[0]) + 20.0)
d = math.ceil(float(mx[1] - mn[1]) + 20.0)
eaves = max(12.0, math.ceil(float(mx[2] - mn[2]) + 4.0))


def update():
    bpy.context.view_layer.update()


t = time.perf_counter()
line = MS.make(sc, float(w), float(d), float(eaves))
update()
make_s = time.perf_counter() - t
nid = sorted(MW.get(sc).nodes)[0]
runs = []
for rep in range(5):
    x, y = MW.get(sc).nodes[nid]
    t = time.perf_counter()
    MW.move_corner(sc, nid, x - 0.5, y - 0.5)
    t1 = time.perf_counter()
    update()
    runs.append((t1 - t, time.perf_counter() - t))
img = bpy.data.images.get("FR_ws floor wear")
out = {"version": getattr(mod, "bl_info", {}).get("version") or str(m("blender").__package__),
       "objects": len(sc.objects), "hall m": [w, d, eaves], "make s": round(make_s, 2),
       "corner s (call)": [round(a, 3) for a, _ in runs], "corner s (call + update)": [round(b, 3) for _, b in runs],
       "median s": round(statistics.median(b for _, b in runs), 3),
       "picture": list(img.size) if img else None}
print(json.dumps(out))
with open(argv[0], "w") as f:
    json.dump(out, f)
