"""C3 (0405): the drawn waves (and the dense rings) are now centred on the CAMERA and fade out between near and
1.6 x near from it (near = max(40, 5 x the model's size)). A camera farther than that from the vessel (a long shot)
sees the vessel on geometrically flat water – while vessel motion still heaves / pitches / rolls it.
Before 0405 the waves were centred on the machine. Run: ~/venv/bin/python tasks/0666/proofs/C/c3_waves_flat_at_ship_far_camera.py"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../../tests"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../.."))
import numpy as np
import bpy, addon_utils
import fresing_render
fresing_render.register()
import test_sea_cutaway as C
import test_sea_horizon as H


def setup():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    root = bpy.data.objects.new("Invented vessel", None); sc.collection.objects.link(root)
    root["fr_root"] = True; root["fr_kind"] = "assembly"
    ob = bpy.data.objects.new("Hull", C._hull()); sc.collection.objects.link(ob)
    ob.parent = root; ob["fr_kind"] = "part"; ob["fr_uid"] = "hull"
    bpy.context.view_layer.update()
    s = sc.fresing
    s.background = "SEA"; s.water_level = C.WATER
    s.env_detail = "DETAILED"; s.sea_moving = True
    s.sea.type = "NORTH_SEA"
    C._apply(sc)
    return sc


for dist in (100.0, 400.0, 700.0, 1500.0):
    sc = setup()
    sea = H._sea()
    o = sea.matrix_world.translation
    hull_c = np.array([30.0, 0.0])
    H._camera(sc, (hull_c[0] + dist, hull_c[1], o.z + 30.0), (hull_c[0], hull_c[1], o.z))
    co, made = H._drawn()
    xy = co[:, :2] + np.array([o.x, o.y])
    near = np.hypot(xy[:, 0] - hull_c[0], xy[:, 1] - hull_c[1]) < 80.0
    z = co[near, 2]
    print(f"camera {dist:6.0f} m from the hull: {near.sum():6d} sea points within 80 m of the hull, "
          f"wave height there: std {z.std():.3f} m, range {np.ptp(z) if len(z) else 0:.2f} m")
