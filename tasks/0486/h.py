"""Task 0486 harness: the app registered in Blender-as-module, a test model imported as a user does."""
import os, sys, time, math, json
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)
os.environ.setdefault("FRESING_WORKSPACE_START", "All functions")
os.environ.setdefault("FRESING_NO_USAGE", "1")
os.environ.setdefault("FRESING_NO_WELCOME", "1")
import numpy as np
import bpy, addon_utils
import fresing_render
from fresing_render.blender import ops_import
DATA = os.path.join(ROOT, "tests", "data")
WORK = os.environ.get("W486", "/tmp/claude-0/s/w486")
os.makedirs(WORK, exist_ok=True)
_reg = False

def start():
    global _reg
    if not _reg:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        addon_utils.enable("cycles", default_set=True)
        fresing_render.register()
        ops_import.use_cache_root(os.path.join(WORK, "cache"))
        _reg = True

def fresh(step, quality="draft"):
    start()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    sc.fresing.out_folder = os.path.join(WORK, "out")
    p = step if os.path.isabs(step) else os.path.join(DATA, step)
    r = bpy.ops.fresing.import_step(filepath=p, quality=quality)
    assert r == {"FINISHED"}, (r, sc.fresing.last_message)
    bpy.context.view_layer.update()
    return bpy.context.scene

def upd():
    bpy.context.view_layer.update()

def part(sc, name, n=0):
    from fresing_render.blender import build
    obs = [o for o in sc.objects if o.get(build.PROP_NAME) == name]
    return obs[n] if obs else None

def frame_cost(sc, frames=40, reps=2, start=None):
    """best of reps x frames: ms per frame_set"""
    f0 = sc.frame_start if start is None else start
    best = 1e9
    for _ in range(reps):
        t = time.perf_counter()
        for f in range(f0, f0 + frames):
            sc.frame_set(f)
        best = min(best, (time.perf_counter() - t) / frames * 1000)
    return best
