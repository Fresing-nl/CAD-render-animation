"""The study's pictures: python pictures.py <what> <out> [w h spp]. Opens the saved quay / road scenes of place.py ($V_SCENES)."""
import os, sys, importlib, time, math, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
import kit, looks, scene, far
SC = os.environ.get("V_SCENES", "/tmp")
what, out = sys.argv[1], sys.argv[2]
w, h, spp = ([int(a) for a in sys.argv[3:6]] + [960, 540, 24][len(sys.argv[3:6]):])


def vehicle(mod, level="near", paint="white", **kw):
    m = importlib.import_module(mod)
    parts, S = m.build(near=level != "light", **kw)
    scene.AXLES[:] = m.AXLES
    c = looks.PAINT[paint]
    if level == "far":
        return scene.single(mod, far.mesh(mod + " far", parts, S, *m.FAR), c)
    return scene.build(mod + " " + level, parts, looks.material, paint=c)


def open_(name):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(SC, name + ".blend"))
    return bpy.context.scene


def ground(sc, x, y):
    dg = bpy.context.evaluated_depsgraph_get()
    ok, p, n, *_ = sc.ray_cast(dg, (x, y, 60), (0, 0, -1))
    return p, n


if __name__ == "__main__":
    t = time.time()
    if what == "levels":                                    # near, light, far beside each other in a plain place
        sc = scene.reset(); scene.studio(sc)
        for i, lv in enumerate(("near", "light", "far")):
            scene.put(vehicle("van", lv), -i * 3.4, 0, 0, 90 - 0); scene.put(vehicle("truck", lv), -i * 3.4 - 12, 0, 0, 90)
        for o in sc.objects:
            if o.type == "MESH" and "far" in o.name: print(o.name, len(o.data.polygons))
        scene.camera(sc, (4, 15, 4.0), (-9.3, -1, 1.2), 32)
    if what in ("quay", "quay_van", "quay_truck"):
        sc = open_("quay")
        for o in list(sc.objects):                              # the invented test crane stays out of the picture
            if o.name.split(".")[0] in ("BASE", "BOOM") or "crane" in o.name.lower(): o.hide_render = True
        scene.put(vehicle("van", paint="white"), -5.2, -9.6, 0, -52)
        scene.put(vehicle("truck", paint="blue"), -11.8, -4.6, 0, -58)
        e, to, l = {"quay": ((-1.7, -16.2, 1.62), (-7.0, -7.6, 1.32), 26)}[what]
        scene.camera(sc, e, to, l)
    if what == "road":
        sc = open_("road")
        import fresing_render.core.roads  # noqa
    print("made", round(time.time() - t, 1)); print("RENDER", what, round(scene.render(sc, out, w, h, spp), 1))
