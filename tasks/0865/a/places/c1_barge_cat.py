"""0804: several floating models of odd form – a barge and a catamaran beside the test ship, metric and imperial: how many belts, how wide, which end is the bow?"""
from common import *
from fresing_render.blender import world
from fresing_render.core import sea
def box(sc, model, name, x, y, sx, sy, z0=-1.5, z1=1.5):
    me = bpy.data.meshes.new(name); h = [(a * sx / 2, b * sy / 2) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; me.from_pydata([(a, b, z) for z in (z0, z1) for a, b in h], [], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); src = next(build.iter_parts(sc)); o[build.PROP_KIND] = "part"; o[build.PROP_UID] = name; o[build.PROP_NAME] = name; o.parent = model; o.matrix_world = Matrix.Translation((x, y, 0)); return o
def model(sc, name):
    r = bpy.data.objects.new(name, None); sc.collection.objects.link(r); r0 = build.model_roots(sc)[0]
    for k in (build.PROP_KIND,): r[k] = r0[k]
    r[build.PROP_NAME] = r[build.PROP_UID] = name; return r
for units in ("METRIC", "IMPERIAL"):
    sc = fresh("test_sea.step"); s = sc.fresing; sc.unit_settings.system = units; s.background = "SEA"; s.sea_state = "ROUGH"; s.weather.enabled = True; s.weather.vessel_speed = 10; world.apply(sc, s); up(); lev = SU.waterline(sc)
    for n, bits in (("BARGE", [(0, 40, 50, 14)]), ("CAT", [(0, 70, 20, 2), (0, 77, 20, 2)]), ("CAT bridged", [(0, 100, 20, 2), (0, 107, 20, 2), (0, 103.5, 18, 5.2)])):
        m = model(sc, n); [box(sc, m, f"{n} {i}", x, y, a, b, lev - 1.0 if n == "CAT bridged" and i == 2 and False else lev - 1.2, lev + 1.5) for i, (x, y, a, b) in enumerate(bits)]
    up(); s.sea_foam = False; up(); s.sea_foam = True; up(); world.apply(sc, s); up(); root = SU.root_object()
    print(units, "speed", s.weather.vessel_speed, "models", [r.name for r in build.model_roots(sc)], "bow", SU.bow_az(sc))
    for o in SU._waterlines(sc, s, "SEA", root, lev - root.location.z): L, B = np.ptp(o, axis=0); print("   outline", round(float(L), 1), "x", round(float(B), 1), "at y", round(float(o[:, 1].mean()), 1), "share", round(sea.hull_foam_share(L, B), 2))
