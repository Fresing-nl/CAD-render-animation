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
    """The app's test terrain with its three roads and trees; the roads' middle lines go along as text (x, y, z, heading)."""
    import json
    import numpy as np
    sc = app()
    from fresing_render.blender import maker_roads, maker_scatter as MS
    maker_roads.set_up_test(sc)
    for kind, spots in (("broadleaf", ((-46, 60, 14), (-20, 58, 9), (12, 62, 12), (40, 58, 10), (-58, 4, 12), (50, -6, 9), (-30, -58, 10), (20, -58, 12))),
                        ("conifer", ((-2, 60, 8), (30, 62, 9), (56, 44, 8))), ("bush", ((-40, 48, 4), (-10, 52, 5), (24, 54, 4))),
                        ("grass", ((0, 40, 30), (-30, 40, 26), (30, 40, 26), (0, -34, 30), (-30, -34, 26), (30, -34, 26)))):
        i = MS.add_layer(sc, kind).id
        for x, y, r in spots: MS.paint(sc, i, x, y, r)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    out = {}
    for r in maker_roads.roads(sc):
        ln, pts = r.line(), []
        n = int(ln.length // 1)
        for s in range(n + 1):
            x, y = np.asarray(ln.at(np.array([float(s)]))[0], float).ravel()[:2].tolist()
            ok, p, *_ = sc.ray_cast(dg, (x, y, 50), (0, 0, -1))
            pts.append((x, y, p.z if ok else 0.0))
        out[r.id] = pts
    sc["lines"] = json.dumps(out)
    return sc
