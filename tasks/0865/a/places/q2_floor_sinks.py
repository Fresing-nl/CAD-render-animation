"""Drive a vehicle with Forward, then pick a background / a floor: does the ground still touch the tyres?"""
from common import *
from fresing_render.blender import world
def low(rig):
    up(); return min(float((np.array([v.co for v in o.data.vertices]) @ np.array(o.matrix_world)[:3, :3].T + np.array(o.matrix_world)[:3, 3])[:, 2].min()) for o in VR.parts_below(rig.top))
def ground(sc):
    r = SU.root_object()
    if r is not None and r.get("fr_kind"): return float(r.location.z)
    f = [o for o in bpy.data.objects if "floor" in o.name.lower() and o.type == "MESH" and not o.hide_render]; return max((float(o.matrix_world.translation.z) for o in f), default=None)
for name, body in (("test_car.step", "Body"), ("test_truck.step", "Cab")):
    sc = fresh(name); s = sc.fresing; rig = car(sc, body); r = VR.spec(rig)["axles"][0]["sides"]["L"]["wheel"].get("r")
    print(name, "wheel radius", r, "bounds z", round(float(logic.cached_bounds(sc)[0][2]), 3))
    for d in (0.0, 0.25, 1.0, 2.0, 5.0, 20.0):
        rig.forward = d; up(); row = []
        for bg in ("GROUND_SHADOW", "QUAY", "SKY", "FACTORY"):
            try:
                if bg == "GROUND_SHADOW": s.background = [e.identifier for e in s.bl_rna.properties["background"].enum_items][0]; s.floor = [e.identifier for e in s.bl_rna.properties["floor"].enum_items if e.identifier != "NONE"][0]
                else: s.background = bg
                up(); g = ground(sc); row.append(f"{bg if bg != 'GROUND_SHADOW' else s.background + '+' + s.floor}: ground {g:.3f}, tyres {low(rig)-g:+.3f} m above it")
            except Exception as e: row.append(f"{bg}: {type(e).__name__} {str(e)[:80]}")
        print("  Forward", d, "|", " | ".join(row), "| bounds z", round(float(logic.cached_bounds(sc)[0][2]), 3))
