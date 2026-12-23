"""Shortest repeat of v3: Steer and one wheel's travel together – the page against the app, per joint of the corner."""
from common import *
import test_web3d_lifting as P
from fresing_render.core import web3d_lead as lead, lead_motions as lm
from fresing_render.blender import lead_motions as LM
sc = fresh("test_car.step"); rig = car(sc); js = VR.joints_of(sc, rig); n = {k: j.name for k, j in js.items()}
LM.add(sc, "Steer", [lm.Row(n["steer"], 0, .5, easing="LINEAR")]); LM.add(sc, "Left up", [lm.Row(n["1L.travel"], 0, .05, easing="LINEAR")])
m = P.export(sc, tempfile.mkdtemp(), animation=False); b = m["st"]["lead"]; ms = [x["name"] for x in b["motions"]]
for i, j in enumerate(b["joints"]): print(i, {k: (v if not isinstance(v, list) or len(v) < 8 else f"[{len(v)}]") for k, v in j.items()})
obs = VR.parts_below(rig.top); nodes = [P.node_of(m, o) for o in obs]
for moves in ([("Steer", 100)], [("Left up", 100)], [("Steer", 50), ("Left up", 50)], [("Steer", 100), ("Left up", 100)], [("Left up", 100), ("Steer", 100)]):
    for x in sc.fresing.lead_motions: x["position"] = 0.0
    for j in js.values():
        if not j.follows: joints.set_value(j, 0.0)
    for x, p in moves: LM.apply(sc, sc.fresing.lead_motions[x], float(p), refresh=True)
    up(); got = lead.page_places(m["doc"], m["binary"], b, nodes, [(ms.index(x), float(p)) for x, p in moves]); w = []
    for o, k, M in zip(obs, nodes, got):
        pts = P.mesh_of(m, k)[1]; w.append((round(float(np.linalg.norm(P.put(M, pts) - P.put(np.array(o.matrix_world), pts), axis=1).max() * 1000), 2), o.get(build.PROP_NAME)))
    print(moves, "steer", round(joints.get_value(js["steer"]), 3), "travel", round(joints.get_value(js["1L.travel"]), 3), "worst mm", sorted(w, reverse=True)[:5])
