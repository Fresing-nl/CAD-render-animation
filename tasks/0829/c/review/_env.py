"""Shared start of the 0829c review scripts: the app registered in Blender as a module, a tour set or an imported model saved in a temp folder."""
import os, sys, tempfile, traceback, math
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../.."))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tests")]
TMP = tempfile.mkdtemp(prefix="rv_", dir="/tmp/claude-0/s/023091025020/scratchpad/review")
os.environ.setdefault("BLENDER_USER_RESOURCES", os.path.join(TMP, "user"))
import bpy, addon_utils
import fresing_render
from fresing_render.blender import (animation, helper, joints, logic, ops_panels, tour, workspaces, review_marks as M, review_motions as RM,
    review_proposals as P, review_things as R, review_try as RT)
from fresing_render.core import helper_tools as H, review_store as RS, review_checks as C
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
STEPS = []
ops_panels.undo_step = STEPS.append
rad = math.radians

def make(set_id="crane", name="crane", keep_keys=False):
    folder = tempfile.mkdtemp(dir=TMP)
    ts = tour.SETS[set_id]
    sc = tour._fresh(ts.models, folder)
    ts.build(tour.Build(sc, folder, "0829"))
    if not keep_keys: animation.clear_keys(sc)
    bpy.context.view_layer.update()
    R.REMEMBER.clear(); R._WHO.clear(); R._WHO.update(id="w-0829abcd", name="Reviewer")
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(folder, name + ".blend"))
    M._clean(); STEPS.clear()
    return bpy.context.scene

def imported(path, quality="draft", name="m"):
    folder = tempfile.mkdtemp(dir=TMP)
    bpy.ops.wm.read_homefile(use_empty=True, load_ui=False)
    bpy.ops.fresing.import_step(filepath=path, quality=quality)
    workspaces.use_all(bpy.context.scene)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(folder, name + ".blend"))
    return bpy.context.scene

def ses(sc, level=H.EVERY_STEP, ask="test"):
    return helper.session(sc, H.Run(ask, helper="mcp:claude-desktop", level=level))

def head(t): print("\n==", t, flush=True)
def says(cs): return [f"{c['level']}: {c['id']}: {c['says']}" for c in cs]
