"""Prep 0532g probe 3: posing the prototype – the quadrant comes up under the cable, the end runs, is held, goes down."""
import os, sys, math, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene as S
import numpy as np, bpy
sc = S.start()
made = S.set_up(sc)
from fresing_render.blender import paths, second_end, spool, joints, paths_sea
name = made["cable"]; it = lambda: paths.find(sc, name)
def show(tag):
    i = it(); slots = paths._inputs_of(i)[1]
    r = paths._solve_item(sc, i, paths._rel_now(i, slots)[None])
    sea = r["sea"]; sc_ = r["scale"]
    print(tag, {"ok": bool(r["ok"][0]), "hang": i.contacts[paths._wheel_indices(i)[int(sea["hang"][0])]].name,
      "wrap": np.round(np.degrees(r["wrap"][0]), 1).tolist(), "len": round(float(r["length"][0]*sc_), 3),
      "tail": round(float(r.get("tail",[0])[0]*sc_),3), "start": np.round(r["points"][0,0]*sc_,3).tolist(),
      "tdp": np.round(sea["tdp"][0],2).tolist(), "layback": round(float(sea["layback"][0]),2), "top": round(float(sea["top"][0]),2),
      "kind": int(sea["kind"][0]), "laid": round(float(sea["laid"][0]),2), "excess": round(float(sea["excess"][0]),2),"problem": i.problem[:110], "n": r["s"].shape[1], "why": dict(r["problems"])})
    return r
J = made["joint"]
sp = next(s for s in sc.fresing.spools if s.cable == name)
print("wound", sp.wound, [c.name+":"+c.kind for c in it().contacts])
show("stowed")
S.pose(sc, across=2.0, aft=4.2, up=-3.5); show("aft, below")
for up in (-3, -2.5, -2, -1.5, -1, -.5, 0): S.pose(sc, up=up); show(f"up {up}")
second_end.comes_off(sc, it(), 5.0); show("off set")
S.pose(sc, **{J: 5.0}); show("pay 5"); 
S.pose(sc, **{J: 15.0}); show("pay 15")
