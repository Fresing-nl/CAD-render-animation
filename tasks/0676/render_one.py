"""Task 0676: render one picture with the app's defaults – as a user gets it – and print one RESULT line.

Blender 5.2.3 as a Python module (the web machine's venv), Cycles on the processor (4 cores, no graphics card).
Nothing in ``fresing_render/`` changes: a fix is a function in ``fixes.py`` applied to the scene before the render
(``--fix name``, several allowed).

    # a test-tour set's start view (the project as the tour build saved it, its own camera)
    ~/venv/bin/python tasks/0676/render_one.py --blend <set.blend> --size qhd --quality final --out x.png
    # a fresh import of a test model, one click on a background, the import's own ISO camera
    ~/venv/bin/python tasks/0676/render_one.py --model test_crane_a.step --kind SKY --size qhd --out x.png
"""
from __future__ import annotations

import argparse
import json
import os
import resource
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, REPO)
sys.path.insert(0, HERE)

import bpy  # noqa: E402
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402

DATA = os.path.join(REPO, "fresing_render", "data")


def start():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()


def fresh(model: str):
    from fresing_render.importer.runner import is_mesh
    path = model if os.path.isabs(model) else os.path.join(DATA, model)
    op = bpy.ops.fresing.import_mesh if is_mesh(path) else bpy.ops.fresing.import_step
    kw = {} if is_mesh(path) else {"quality": "normal"}
    res = op(filepath=path, **kw)
    assert res == {"FINISHED"}, res
    bpy.context.view_layer.update()
    return bpy.context.scene


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--blend")
    ap.add_argument("--model")
    ap.add_argument("--kind", default="")
    ap.add_argument("--look", default="")
    ap.add_argument("--size", default="qhd", help="preview / hd / qhd / 4k, or WxH")
    ap.add_argument("--quality", default="final")
    ap.add_argument("--samples", type=int, default=0, help="cap the samples (a survey run); 0 = the quality's own")
    ap.add_argument("--fix", action="append", default=[])
    ap.add_argument("--out", required=True)
    ap.add_argument("--label", default="")
    a = ap.parse_args()
    start()
    t0 = time.time()
    if a.blend:
        bpy.ops.wm.open_mainfile(filepath=a.blend, load_ui=False)
        scene = bpy.context.scene
    else:
        scene = fresh(a.model)
    s = scene.fresing
    if a.look:
        assert bpy.ops.fresing.light_look(look=a.look) == {"FINISHED"}
    if a.kind:
        s.background = a.kind
    bpy.context.view_layer.update()
    if "x" in a.size:                       # an exact size, e.g. 1280x720 (the app's Custom size)
        w, h = (int(v) for v in a.size.split("x"))
        s.out_format, s.out_custom_w, s.out_custom_h = "custom", w, h
    else:
        s.out_resolution = a.size
    s.use_gpu = False
    if scene.frame_current != scene.frame_start:
        scene.frame_set(scene.frame_start)
    import fixes
    for f in a.fix:
        getattr(fixes, f)(scene)
    if a.samples:
        from fresing_render.blender import render
        q = render.QUALITY[a.quality]
        render.QUALITY[a.quality] = (min(q[0], a.samples), q[1], q[2])
    from fresing_render.blender import render
    prep = time.time() - t0
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    res = render.render_still(scene, s, a.quality, filepath=os.path.abspath(a.out), watermark=False)
    c = scene.cycles
    out = {"label": a.label or os.path.basename(a.out), "out": a.out, "seconds": res["seconds"], "prep": round(prep, 1),
           "size": res["size"], "device": res["device"], "samples": c.samples, "threshold": c.adaptive_threshold,
           "background": s.background, "lighting": s.lighting, "fix": a.fix, "camera": scene.camera.name,
           "lens": round(scene.camera.data.lens, 1), "peak_mb": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024}
    print("RESULT " + json.dumps(out), flush=True)


main()
