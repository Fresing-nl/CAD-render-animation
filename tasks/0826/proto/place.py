"""The app's own places for the vehicles: the quay (task 0638) and a road on the terrain (task 0629). Prototype, task 0826."""
import os, sys
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, REPO)
import bpy, addon_utils


def app():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    import fresing_render
    fresing_render.register()
    return bpy.context.scene


def quay(sun=None, turn=None):
    sc = app()
    s = sc.fresing
    bpy.ops.fresing.import_step(filepath=os.path.join(REPO, "fresing_render/data/test_crane_a.step"), quality="draft")
    s.use_gpu = False
    s.background = "QUAY"
    if sun is not None: s.sun_elevation = sun
    if turn is not None: s.sun_rotation = turn
    from fresing_render.blender import surroundings as SB
    SB.ensure(sc, s, replace=True)
    return sc


def road():
    sc = app()
    from fresing_render.blender import maker_roads, maker_scatter
    maker_roads.set_up_test(sc)
    return sc
