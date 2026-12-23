"""A vehicle with a pose / saved scene / lead motion / pasted in another project / model update while driven / used by Place / hidden wheel / removed wheel."""
from common import *
from fresing_render.blender import clip_file, ops_copy, lead_motions as LM
from fresing_render.core import lead_motions as lm
def st(sc, tag): up(); print(f"{tag}:", [(r.name, VR.why_not(sc, r) or "ok", "forward", round(r.forward, 3), "away", VR.is_away(r), "top", np.round(r.top.matrix_world.translation, 3).tolist()) for r in sc.fresing.vehicle_rigs], "joints", len(sc.fresing.joints), "|", sc.fresing.last_message[:150])
sc = fresh(); rig = car(sc); js = lambda r=None: VR.joints_of(sc, r or sc.fresing.vehicle_rigs[0]); R = lambda k=0: sc.fresing.vehicle_rigs[k]
print("== Place after driving"); joints.set_value(js()["steer"], .3); R().forward = 3.0; st(sc, "driven 3 m")
root = build.model_root_of(R().top); L = local(sc, R()); place.move(sc, [root], Matrix.Translation((10, 0, 0)) @ Matrix.Rotation(1.0, 4, "Z"))
st(sc, "placed"); print("  own places kept", round(off(L, local(sc, R())) * 1000, 3), "mm"); a = R().top.matrix_world.copy(); R().forward = 4.0; st(sc, "1 m further"); print("  went", round((R().top.matrix_world.translation - a.translation).length, 3), "m"); VR.back_to_start(sc, R()); st(sc, "back to start")
print("== saved scene / pose"); sc = fresh(); rig = car(sc); joints.set_value(js()["steer"], .3); R().forward = 3.0; up(); A = places(sc, R())
states.save_shot(sc, "Away"); print("  saved scenes", [x.name for x in sc.fresing.shots])
R().forward = 0.0; VR.back_to_start(sc, R()); joints.set_value(js()["steer"], 0.0)
if len(sc.fresing.shots): print("  notes", states.apply_shot(sc, "Away")); st(sc, "saved scene used"); print("  against the saved", round(off(A, places(sc, R())), 3), "m")
print("== hidden wheel"); sc = fresh(); rig = car(sc); w = part(sc, "Front L Tyre"); logic.set_hidden_many([w], True); up(); joints.set_value(js()["steer"], .3); R().forward = 3.0; up(); H = np.array(logic.world(w)); logic.set_hidden_many([w], False); up(); V1 = np.array(w.matrix_world)
sc = fresh(); rig = car(sc); joints.set_value(js()["steer"], .3); R().forward = 3.0; up(); print("  hidden while driving vs never hidden", round(np.abs(np.array(part(sc, "Front L Tyre").matrix_world) - V1).max() * 1000, 3), "mm; while hidden", round(np.abs(H - V1).max() * 1000, 3))
print("== copied, pasted in another project"); r = build.model_root_of(R().top); print(bpy.ops.fresing.copy(names=r.name)); sc = fresh("test_truck.step"); t = car(sc, "Cab"); print(bpy.ops.fresing.paste(open_place=False)); st(sc, "pasted beside a truck")
k = next((i for i, x in enumerate(sc.fresing.vehicle_rigs) if "car" in x.name.lower()), None)
if k is not None and not VR.why_not(sc, R(k)): a = R(k).top.matrix_world.translation.copy(); T0 = places(sc, R(0)); R(k).forward = R(k).forward + 2; up(); print("  car went", round((R(k).top.matrix_world.translation - a).length, 3), "m, truck moved", round(off(T0, places(sc, R(0))), 6))
print("== model update of a driven car, same file"); sc = fresh(); rig = car(sc); joints.set_value(js()["steer"], .3); R().forward = 3.0; up(); A = places(sc, R()); root = build.model_root_of(R().top)
res = reimport.update_model(bpy.context, root, root["fr_cache"]); st(sc, "updated"); B = places(sc, R()); print("  places", round(off(A, B) * 1000, 3), "mm of", len(set(A) & set(B)), "parts"); R().forward = 5; up(); VR.back_to_start(sc, R()); st(sc, "back to start")
