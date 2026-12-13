"""C2 (0405): the sea's mesh ends at SEA_RADIUS = 20 km from the camera. The world's sky goes on only to SKY_BELOW
(0.5 deg under the horizontal). A camera higher than ~145 m sees the sea's far edge LOWER than 0.5 deg: between
the sky's end and the sea's edge the world's grey ground shows (the band 0405 wanted to remove).
The task's own test (test_sea_horizon.py) only tries 2 / 14 / 28 / 60 m.
Run: ~/venv/bin/python tasks/0666/proofs/C/c2_horizon_high_camera.py"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../../tests"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../.."))
import numpy as np
import bpy, addon_utils
import fresing_render
fresing_render.register()
import test_sea_cutaway as C
import test_sea_horizon as H
from fresing_render.core import sea as sea_core

sky_end = math.degrees(math.asin(sea_core.SKY_BELOW))
for height in (60.0, 120.0, 150.0, 200.0, 240.0):
    sc = C.scene.__wrapped__() if hasattr(C.scene, "__wrapped__") else None
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    root = bpy.data.objects.new("Invented vessel", None); sc.collection.objects.link(root)
    root["fr_root"] = True; root["fr_kind"] = "assembly"
    ob = bpy.data.objects.new("Hull", C._hull()); sc.collection.objects.link(ob)
    ob.parent = root; ob["fr_kind"] = "part"; ob["fr_uid"] = "hull"
    bpy.context.view_layer.update()
    sc.fresing.background = "SEA"; sc.fresing.water_level = C.WATER
    H._sea_scene(sc)
    sea = H._sea()
    at = (123.3, -40.7, sea.matrix_world.translation.z + height)
    H._camera(sc, at, (0.0, 0.0, sea.matrix_world.translation.z))
    H._horizon_only(sea)
    co, made = H._drawn()
    o = sea.matrix_world.translation
    dist = np.hypot(co[:, 0] + o.x - at[0], co[:, 1] + o.y - at[1])
    far = dist > 1000.0
    edge = math.degrees(math.atan(((height - co[far, 2]) / dist[far]).min()))
    true = math.degrees(math.sqrt(2 * height / sea_core.EARTH_RADIUS))
    band = max(0.0, edge - sky_end)
    print(f"camera {height:5.0f} m: sea edge {edge:.3f} deg below, true horizon {true:.3f}, sky ends {sky_end:.3f}"
          f" -> ground band {band:.3f} deg" + ("  <-- GREY BAND" if band > 0 else ""))
