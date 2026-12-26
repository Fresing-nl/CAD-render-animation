"""Task 0475: hover ms a mouse move before (Blender's whole-scene ray) and after (part boxes) on a big model.

    ~/venv/bin/python tasks/0475/measure_hover.py <model.step> <out.json> [--merge LEVEL]

Blender as a Python module with the app registered: imports the STEP at Normal into an empty project (as the owner
does), then 40 rays as a person's mouse makes them (0468's ``hover_boxes.py``: from round the model through a part's
middle; the first 8 at the part named in ``HUB`` when there is one), each asked both ways – ``scene.ray_cast`` and
``hover.ray`` through the boxes – and the whole hover (``hover.look``) the new way. Same object, polygon and point?
"""
import json
import math
import os
import random
import sys
import tempfile
import time

import bpy
import addon_utils  # noqa: E402 (after bpy)
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
import fresing_render  # noqa: E402
from fresing_render.blender import build, hover, import_settings as IS, ops_import  # noqa: E402

HUB = "WHEEL HUB WH-800"


def main(argv):
    step, out = os.path.abspath(argv[0]), os.path.abspath(argv[1])
    merge = int(argv[argv.index("--merge") + 1]) if "--merge" in argv else 0
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    ops_import.use_cache_root(tempfile.mkdtemp(prefix="fr0475_"))
    sc = bpy.context.scene
    sc.fresing.out_folder = tempfile.mkdtemp(prefix="fr0475o_")
    if merge:
        data = IS.defaults()
        data.update({"picked": [], "paint_look_changed": False, "merge": True, "merge_level": merge})
        data["leave"] = IS.leave_of(data)
        IS.PENDING[IS.path_key(step)] = data
    t0 = time.time()
    assert bpy.ops.fresing.import_step(filepath=step, quality="normal") == {"FINISHED"}
    bpy.context.view_layer.update()
    res = {"model": os.path.basename(step), "merge": merge, "import s": round(time.time() - t0, 1),
           "objects": len(bpy.data.objects)}
    parts = list(build.iter_parts(sc))
    res["parts"] = len(parts)
    dg = bpy.context.evaluated_depsgraph_get()
    hover.stale()
    t0 = time.perf_counter()
    idx = hover.box_index(sc, dg, build_now=True)
    res["boxes: first make s"] = round(time.perf_counter() - t0, 3)
    hover.stale()
    t0 = time.perf_counter()
    idx = hover.box_index(sc, dg, build_now=True)
    res["boxes: make again s (mesh boxes kept)"] = round(time.perf_counter() - t0, 3)
    res["boxes: objects / loose"] = [len(idx.objs), len(idx.loose)]
    rnd = random.Random(3)
    hub = next((o for o in parts if o.get(build.PROP_NAME) == HUB), parts[0])
    rays = []
    for k in range(40):
        target = (hub if k < 8 else rnd.choice(parts)).matrix_world.translation
        a = rnd.uniform(0, 2 * math.pi)
        eye = target + Vector((math.cos(a), math.sin(a), 0.7)).normalized() * rnd.uniform(4.0, 40.0)
        rays.append((eye, (target - eye).normalized()))
    for o, d in rays[:2]:                       # the first rays make Blender's own trees: not counted
        sc.ray_cast(dg, o, d)
        idx.ray(dg, o, d)
    t_scene, t_box, t_look, same, fb = [], [], [], 0, 0
    for o, d in rays:
        t0 = time.perf_counter()
        a = sc.ray_cast(dg, o, d)
        t_scene.append(time.perf_counter() - t0)
        t0 = time.perf_counter()
        b = idx.ray(dg, o, d)
        t_box.append(time.perf_counter() - t0)
        if b is None:
            fb += 1
            continue
        an = getattr(a[4], "original", a[4]).name if a[0] else None
        bn = b[4].name if b[0] else None
        ok = an == bn and (not a[0] or (Vector(a[1]) - b[1]).length < 1e-4)
        same += ok
        if ok and a[0] and a[3] != b[3]:
            res["same point, the triangle next to it (ray on an edge)"] = \
                res.get("same point, the triangle next to it (ray on an edge)", 0) + 1
        if not ok:
            ta = (Vector(a[1]) - o).length if a[0] else None
            tb = (b[1] - o).length if b[0] else None
            res.setdefault("different", []).append([an, a[3], ta, bn, b[3], tb])
        t0 = time.perf_counter()
        hover.look(sc, dg, o, d)
        t_look.append(time.perf_counter() - t0)
    st = hover.stats()
    res.update({
        "rays": len(rays),
        "before: scene.ray_cast ms mean / max": [round(1000 * np.mean(t_scene), 2), round(1000 * max(t_scene), 2)],
        "after: boxes ray ms mean / max": [round(1000 * np.mean(t_box), 2), round(1000 * max(t_box), 2)],
        "after: whole hover (look) ms mean / max": [round(1000 * np.mean(t_look), 2), round(1000 * max(t_look), 2)],
        "same object and point": f"{same} of {len(rays) - fb}",
        "sent to Blender's ray (instance near)": fb,
        "hover stats": st,
    })
    print("HOVER0475", json.dumps(res), flush=True)
    with open(out, "w") as fh:
        json.dump(res, fh, indent=1)


main(sys.argv[1:])
