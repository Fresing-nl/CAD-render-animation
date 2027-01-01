"""Task 0838d: what a vessel's raised water costs – a frame change and a small render without and with her waves in the mesh, her
hollow and her spray (a ship has only the waves).

    ~/venv/bin/python tasks/0838/fast_cost.py <work> <rib|crew|coaster|tanker|bulk|barge> <knots> [levels fewer in the view] [renders]   (one JSON line; about a minute)
"""
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fast_pictures as FP  # noqa: E402

S2 = FP.S2


def frames(sc, n=16):
    out = []
    for f in range(300, 300 + n):
        t = time.perf_counter()
        sc.frame_set(f)
        out.append(1000 * (time.perf_counter() - t))
    return round(float(np.median(out)), 1)


def main(work, kind, knots, less="", renders="2"):
    import bpy
    from fresing_render.blender import wake_fast as WF
    if less:
        WF.VIEW_LESS = int(less)
    sc = FP.scene(work, kind, knots)
    FP.look(sc, "behind")
    from fresing_render.blender import wake_waves as WW
    sprays = WF._sprays()
    sea = next(o for o in bpy.data.objects if o.type == "MESH" and o.modifiers.get("Horizon"))
    S2.cycles(sc, 640, 360, 16)

    def show(waves, shape):
        for name, on in ((WW.MOD, waves), (WF.MOD, shape)):
            if sea.modifiers.get(name) is not None:
                sea.modifiers[name].show_viewport = sea.modifiers[name].show_render = on
        for o in sprays:
            o.hide_viewport = o.hide_render = not shape
        bpy.context.view_layer.update()
    out = {"kind": kind, "knots": float(knots), "less": WF.VIEW_LESS}
    for _round in range(3):
        for name, on in (("none", (False, False)), ("waves", (True, False)), ("all", (True, True))):
            show(*on)
            out.setdefault("frame_ms_" + name, []).append(frames(sc))
    for _round in range(int(renders)):
        for name, on in (("none", (False, False)), ("all", (True, True))):
            show(*on)
            out.setdefault("render_s_" + name, []).append(S2.render(sc, os.path.join(work, "p", "cost.jpg")))
    dg = bpy.context.evaluated_depsgraph_get()
    out["points"] = len(sea.evaluated_get(dg).data.vertices)
    print(json.dumps(out), flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
