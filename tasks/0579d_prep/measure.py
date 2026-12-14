"""Prep 0579d: what the Screen step costs (bpy as a module, the web machine's 4 cores). Run from the repository root on
the branch prep/0579d-screen-step:  ~/venv/bin/python tasks/0579d_prep/measure.py"""
import json
import os
import sys
import tempfile
import time

import faulthandler
faulthandler.enable()
faulthandler.dump_traceback_later(int(os.environ.get("FR_HANG", "0")) or 10**6, exit=True)
import bpy
import addon_utils

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
import fresing_render  # noqa: E402
from fresing_render.blender import animation, build, ops_import, screens  # noqa: E402

ops_import._ROOT_OVERRIDE[:] = [tempfile.mkdtemp()]
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
VIDEO = os.path.join(ROOT, "tests", "data", "hmi_720p25.mp4")
out = {}
CASES = [tuple(map(int, c.split("x"))) for c in sys.argv[1:]] or [(1, 0), (1, 10), (1, 60), (8, 10), (8, 60)]
for n_screens, n_steps in CASES:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    bpy.ops.fresing.import_step(filepath=os.path.join(ROOT, "tests", "data", "test_decals_a.step"), quality="draft")
    sc = bpy.context.scene
    p = next(o for o in build.iter_parts(sc) if o[build.PROP_NAME] == "PANEL")
    its = []
    for i in range(n_screens):
        it = screens.add(p, 5, (0.2, 0.15, 0.01), (0, 0, 1), video=VIDEO, only_copy=False)
        its.append(it.key)            # keys, never the items: the list grows (CLAUDE.md section 8)
    a = sc.fresing.animations.add()
    a.name, a.fps = "T", "25"
    do = ("PLAY", "PAUSE", "GO_ON", "STANDBY", "PLAY", "OFF")
    for key in its:
        for k in range(n_steps):
            b = a.blocks.add()
            b.kind, b.start_rule, b.start, b.duration = "SCREEN", "AT", 0.4 * k + 0.1, 0.0
            b.scr_key, b.scr_do, b.scr_at = key, do[k % len(do)], 1.0
    t = time.perf_counter()
    animation.bake(sc, a)
    build_s = time.perf_counter() - t
    from fresing_render.blender import screen_step
    blocks = [b for b in a.blocks if b.kind == "SCREEN"]
    t = time.perf_counter()
    screen_step.bake_all(sc, a, blocks, [])
    keys_s = time.perf_counter() - t
    first = screens.find(its[0])[1]
    t = time.perf_counter()
    for _ in range(20):
        screens.shows(sc, first, 37)
    shows_ms = (time.perf_counter() - t) / 20 * 1000
    t = time.perf_counter()
    animation.clear_keys(sc, forget=True)
    stop_s = time.perf_counter() - t
    out[f"{n_screens} screens x {n_steps} steps"] = dict(build_s=round(build_s, 3), screen_keys_s=round(keys_s, 4),
                                                         one_shows_ms=round(shows_ms, 3), stop_s=round(stop_s, 3))
    print(list(out.items())[-1])
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "numbers.json"), "w"), indent=1)
