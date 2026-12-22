"""0829a: the page (0735) at a frame of a rough sea, hidden names, share bars, an exploded-by-hand change. Run: ~/venv/bin/python p1_page.py"""
import os, sys, tempfile, json
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *[".."] * 4)); sys.path[:0] = [R, R + "/tests"]
os.environ["FRESING_LIFTING_UNDERSTOOD"] = "1"
import numpy as np, bpy, fresing_render
fresing_render.register()
import test_lifting_rigging as T, test_lifting_at_sea as A, lifting_page_scenes as L, test_web3d_lifting as P
from fresing_render.core import web3d_lead as lead
T.OUT = tempfile.mkdtemp(); step = L.make_step(tempfile.mkdtemp())
def cmp(what, sea):
    sc, ld, sl = L.MAKERS[what](step)
    if sea: A.sea_on(sc, "SEA"); sc.fresing.sea_state = "ROUGH"; A.update(); sc.frame_set(37); A.update()
    L.set_slider(sc, sl, 0.0); m = P.export(sc, tempfile.mkdtemp(), hide_names=True)
    gear = L.gear(sc); nodes = [P.node_of(m, o) for o in gear]
    print(what, "at sea, frame 37" if sea else "still", "gear", len(gear), "not on the page:", [o.name for o, n in zip(gear, nodes) if n is None])
    ms = m["st"]["lead"]["motions"] if m["st"].get("lead") else []
    print("   sliders on the page:", [x["name"] for x in ms], "| result line:", m["out"]["text"][:260])
    if ms:
        k = [x["name"] for x in ms].index(sl) if sl in [x["name"] for x in ms] else 0
        for p in (0., 20., 60., 100.):
            L.set_slider(sc, sl, p); worst = (0, "")
            got = lead.page_places(m["doc"], m["binary"], m["st"]["lead"], nodes, [(k, p)])
            for o, n, M in zip(gear, nodes, got):
                pts = P.mesh_of(m, n)[1]; W = np.array(o.matrix_world)
                worst = max(worst, (float(np.linalg.norm(P.put(M, pts) - P.put(W, pts), axis=1).max() * 1000), o.name))
            print(f"   {p:5.0f} %: worst gear point {worst[0]:.2f} mm ({worst[1]})")
    page = open(m["out"]["html"], encoding="utf-8").read(); txt = json.dumps(m["doc"]) + json.dumps(m["st"])
    names = {l.name for l in __import__("fresing_render.blender.lifting", fromlist=["x"]).plan(sc).loads} | {c.name for c in __import__("fresing_render.blender.lifting", fromlist=["x"]).plan(sc).cranes}
    print("   names hidden for the client; still in the file:", sorted(n for n in names if n in txt), "| cards of the gear:", sorted({m["doc"]["nodes"][n].get("extras", {}).get("fr_card", m["doc"]["nodes"][n].get("name", "")) for n in nodes if n is not None})[:8])
    return sc, m, sl
for w, s in (("points", True), ("wraps", True)): cmp(w, s)
sc, m, sl = cmp("two_cranes", False)
from fresing_render.blender import lifting_multi as ML, lifting_multi_table as MT, lifting as BL
print("page bars:", json.dumps(m["st"]["lead"].get("lifts"))[:900])
it = ML.lifts(sc)[0]; e = m["st"]["lead"]["lifts"][0]
sc2, ld, sl2 = L.MAKERS["points"](step) if False else (sc, None, None)
W = 0.0
for p in range(0, 101, 5):
    L.set_slider(sc, sl, float(p)); page = [round(float(np.interp(p, e["x"], t)), 2) for t in e["t"]]
    # by hand: total carried = load + spreader once lifted; the app's read-out beside it
    ro = MT.readout(sc, it, float(p))
    if p % 20 == 0: print(f"   {p:3d} %: page t {page} sum {sum(page):.2f} | app {ro}")
