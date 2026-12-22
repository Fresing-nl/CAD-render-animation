import os, sys, math
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../.."))
sys.path[:0] = [REPO, os.path.join(REPO, "tests"), os.path.join(REPO, "tools")]
TMP = "/tmp/claude-0/s/023091025020/scratchpad/motion"
os.environ.setdefault("FRESING_CACHE", TMP + "/cache")
os.environ.setdefault("FRESING_NO_USAGE", "1")
import bpy, addon_utils
from mathutils import Vector, Matrix
import fresing_render
from fresing_render.blender import build, joints, logic, workspaces, same_setup, auto_joints, animation
_on = [False]
def data(n): return os.path.join(REPO, "tests/data", n)
def fresh(path, quality="draft", **kw):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    if not _on[0]:
        fresing_render.register(); _on[0] = True
    assert bpy.ops.fresing.import_step(filepath=path if os.path.isabs(path) else data(path), quality=quality, **kw) == {"FINISHED"}
    sc = bpy.context.scene
    workspaces.switch(sc, "All functions")
    return sc
def up(): bpy.context.view_layer.update(); bpy.context.view_layer.update()
def named(sc, name, inst=""):
    return [o for o in sc.objects if o.get(build.PROP_NAME) == name and (not inst or o.get(build.PROP_INSTANCE) == inst)]
def axis(j):
    up(); m = j.frame.matrix_world
    return m.translation.copy(), (m.to_3x3() @ Vector((0, 0, 1))).normalized()
def r3(v): return tuple(round(float(x), 4) for x in v)
