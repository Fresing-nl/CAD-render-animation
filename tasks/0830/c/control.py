"""Task 0830c, the worker's control: can the job be done on the customer's STEP at all? (Blender as a module, the clicks
a user makes as rays.)   cd <the tag's worktree>; ~/venv/bin/python <this> <Workboat.step> <out folder>"""
import os
import sys

import bpy
import addon_utils
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.getcwd())
import fresing_render  # noqa: E402
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
from fresing_render.blender import paths, drawn, hover, joints, paths_sea, spool  # noqa: E402
from fresing_render.blender.lessons import lay  # noqa: E402
sc = bpy.context.scene
sc.fresing.out_folder = sys.argv[2]
print(bpy.ops.fresing.import_step(filepath=sys.argv[1], quality="draft"))


def cast(o, d):
    bpy.context.view_layer.update()
    r = hover.cast(sc, bpy.context.evaluated_depsgraph_get(), Vector(o) * 0.001, Vector(d).normalized())
    print("  hit", r[0] and r[0].name, [round(1000 * v) for v in r[2]] if r[0] else "")
    return r


def draw(label, rays, end=None, **kw):
    got = [cast(*r) for r in rays]
    e = drawn.spot(*cast(*end)) if end else None
    try:
        it, notes = paths.draw_cable(sc, drawn.spot(*got[0]), [(g[0], np.array(g[2]), False) for g in got[1:]], e, name=label, **kw)
        it = paths.find(sc, label)
        print("RESULT", label, "drawn; problem:", repr(it.problem), "contacts:", [c.name for c in it.contacts], notes)
        return it.name
    except Exception as exc:                    # noqa: BLE001
        print("RESULT", label, type(exc).__name__, exc)


Y = 3700.0
hoist = [((12500.0, Y, 2700.0), (0.0, 0.0, 1.0)), ((6500.0, Y, 2700.0), (0.0, 0.0, 1.0)),
         ((3500.0, Y, 7150.0), (0.0, 0.0, -1.0))]
for wind in (True,):
    for start, z in (("top", ((12500.0, Y, 4000.0), (0.0, 0.0, -1.0))), ("under", None)):
        name = draw(f"Hoist {start} {wind}", [z or hoist[0]] + hoist[1:], ((3250.0, Y, 5000.0), (0.0, 0.0, -1.0)),
                    look="ROPE", diameter=0.024, wind=wind)
        if name and not (start == "under" and wind):
            paths.remove(sc, paths.index_of(sc, paths.find(sc, name)))
pump = next(o for o in sc.objects if o.name.startswith("PUMP UNIT"))
j = joints.create(sc, "SLIDE", [pump], Vector((3.25, 3.7, 3.4)), Vector((0, 0, 1)), name="Load")
for it in list(sc.fresing.cables):
    print("tight", it.name, paths.set_keep_tight(sc, it, True))
for v in (0.0, 1.5):
    jj = next(x for x in sc.fresing.joints if x.name == "Load")
    joints.set_value(jj, v)
    bpy.context.view_layer.update(); bpy.context.view_layer.update()
    for it in sc.fresing.cables:
        cj = next((x for x in sc.fresing.joints if x.name == it.joint), None)
        print("load", v, it.name, "paid out", cj and joints.get_value(cj), "problem", it.problem)
draw("Lay", [r for r, _ in (lay.CLICKS if hasattr(lay, "CLICKS") else [])], look="POWER", diameter=0.12, wind=True)
it = paths.find(sc, "Lay")
if it is not None:
    it.sea_depth, it.sea_layback = 25.0, 35.0
    print("sea", paths_sea.add_sea_end(sc, it))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(sys.argv[2], "control.blend"))
