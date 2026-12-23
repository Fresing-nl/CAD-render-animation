"""The 3D page of a vehicle: Steer, a wheel up / down and the roll on sliders – the page's places against the app's (test_car, test_truck). <file>"""
from common import *
import test_web3d_lifting as P
from fresing_render.core import web3d_lead as lead, lead_motions as lm
from fresing_render.blender import lead_motions as LM
def go(path, name, body, driven=0.0, vessel=False):
    sc = fresh(path)
    if vessel: sc.fresing.background = "DECK"; sc.fresing.sea_state = "ROUGH"; sc.fresing.vessel.enabled = True; up()
    rig = car(sc, body); js = VR.joints_of(sc, rig); n = {k: j.name for k, j in js.items()}
    if driven: joints.set_value(js["steer"], .25); rig.forward = driven; up()
    js0 = {j.name: joints.get_value(j) for j in js.values()}
    LM.add(sc, "Steer", [lm.Row(n["steer"], -.5, .5, easing="LINEAR")]); LM.add(sc, "Left up", [lm.Row(n["1L.travel"], -.05, .05, easing="LINEAR")])
    LM.add(sc, "Right down", [lm.Row(n["1R.travel"], .05, -.05, easing="LINEAR")])
    LM.add(sc, "Roll", [lm.Row(n[k], 0, 6.0, easing="LINEAR") for k in n if k.endswith(".roll")])
    LM.add(sc, "Rear", [lm.Row(n["2L.travel"], -.05, .05, easing="LINEAR")])
    t = time.time(); m = P.export(sc, tempfile.mkdtemp(), animation=False); print(f"{name}: export {time.time()-t:.0f} s;", m["out"]["text"][:200])
    b = m["st"]["lead"]; ms = [x["name"] for x in b["motions"]]; obs = [o for o in VR.parts_below(rig.top)]; nodes = [P.node_of(m, o) for o in obs]
    print("   not on the page:", [o.name for o, k in zip(obs, nodes) if k is None])
    for moves in ([("Steer", 100)], [("Left up", 100)], [("Steer", 0), ("Left up", 100)], [("Steer", 100), ("Left up", 0), ("Right down", 100), ("Roll", 60)], [("Roll", 100), ("Rear", 100), ("Steer", 80), ("Left up", 90)]):
        if True:
            for x, p in moves: LM.apply(sc, sc.fresing.lead_motions[x], float(p), refresh=True)
            up(); got = lead.page_places(m["doc"], m["binary"], b, nodes, [(ms.index(x), float(p)) for x, p in moves]); w = []
            for o, k, M in zip(obs, nodes, got):
                pts = P.mesh_of(m, k)[1]; W = np.array(o.matrix_world); w.append((float(np.linalg.norm(P.put(M, pts) - P.put(W, pts), axis=1).max() * 1000), o.get(build.PROP_NAME)))
            w.sort(reverse=True); print("  ", moves, "worst mm:", [(round(a, 2), c) for a, c in w[:4]])
        for j in js.values():
            if not j.follows: joints.set_value(j, js0[j.name])
        for x in sc.fresing.lead_motions: x["position"] = 0.0
        up()
go("test_car.step", "car", "Body"); go("test_truck.step", "truck", "Cab"); go("test_car.step", "car driven 4 m, on a rough ship", "Body", 4.0, True)
