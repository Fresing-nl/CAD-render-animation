"""Run in a plain Blender without the app and with scripts off:
blender -b --factory-startup --disable-autoexec x.blend --python plain_check.py -- points.json result.json
Every rod's two ends on every frame and half-way between frames, from what Blender draws."""
import json
import sys

import bpy
from mathutils import Vector

src, dst = sys.argv[sys.argv.index("--") + 1:][:2]
d = json.load(open(src))
sc = bpy.context.scene
assert not hasattr(sc, "fresing") and not bpy.app.autoexec_fail
res = {}
dist = {n: None for n, *_ in d["points"]}


def at(dg, p):
    return bpy.data.objects[p[0]].evaluated_get(dg).matrix_world @ Vector(p[1])


for half in (0, 1):
    for f in range(1, d["frames"] + 1 - half):
        sc.frame_set(f, subframe=0.5 * half)
        dg = bpy.context.evaluated_depsgraph_get()
        for n, a, b, ra, rb in d["points"]:
            A, B = at(dg, a), at(dg, b)
            r = res.setdefault(n, {"gap": [0, 0], "length": [[9e9, 0], [9e9, 0]]})
            if ra is None:
                r["gap"][half] = max(r["gap"][half], (A - B).length * 1e3)
                continue
            r["gap"][half] = max(r["gap"][half], (A - at(dg, ra)).length * 1e3, (B - at(dg, rb)).length * 1e3)
            L = (A - B).length * 1e3
            q = r["length"][half]
            q[0], q[1] = min(q[0], L), max(q[1], L)
json.dump(res, open(dst, "w"), indent=1)
for n, r in res.items():
    print("CHECK", n, "ends open mm: on frames %.5f, between frames %.4f" % tuple(r["gap"]),
          "length mm %.4f … %.4f" % tuple(r["length"][0]) if r["length"][0][1] else "")
