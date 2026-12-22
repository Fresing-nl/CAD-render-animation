"""shared set-up of the review scripts (task 0829b, workshop part): nothing of the app is changed"""
import os, sys, tempfile, traceback, json, math
os.environ.setdefault("BLENDER_USER_RESOURCES", tempfile.mkdtemp(prefix="r0829_"))
os.environ["FRESING_NO_WELCOME"] = "1"; os.environ["FRESING_NO_USAGE"] = "1"
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../..")))
import bpy, numpy as np
def app():
    import fresing_render
    if not hasattr(bpy.types.Scene, "fresing"): fresing_render.register()
    from fresing_render.blender import workspaces, maker_workshop as MW
    bpy.ops.wm.read_homefile(use_empty=True); workspaces.use_all(bpy.context.scene); MW.forget()
    return bpy.context.scene
def machine(sc, x=0, y=0):
    """the smallest thing the app takes for an imported machine: the crane test model, moved by its root"""
    import tests.conftest  # noqa
