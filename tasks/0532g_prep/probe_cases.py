"""Prep 0532g probe 6, one case per run: how far the vessel must go on while the quadrant goes down (AHEAD=…), the line with
its four tensioner tracks (TRACKS=1), and today's plain lay as the yardstick (PLAIN=1). One JSON line."""
import os, sys, time, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene as S
import numpy as np, bpy
sc = S.start(); made = S.set_up(sc)
if not os.environ.get("PLAIN"): S.animate(sc, made)
from fresing_render.blender import paths, joints, paths_sea
if os.environ.get("PLAIN"):
    a = sc.fresing.animations[sc.fresing.animations_index]; a.blocks[0].duration = 26.0
keep = {}; o = paths._draw; spent = [0.0]
def draw(scene, item, rel, first, ref=None):
    t = time.perf_counter(); r = o(scene, item, rel, first, ref); spent[0] += time.perf_counter() - t
    if first is not None: keep["res"] = paths._STATE["drawn"][item.name][2]
    return r
paths._draw = draw
t = time.perf_counter(); bpy.ops.fresing.anim_build(); t = time.perf_counter() - t
r = keep["res"]; m = r["scale"]; P, s, sea = r["points"] * m, r["s"] * m, r["sea"]
f0 = int(made.get("lower", 0) * 25); g = slice(f0, 510)
def far(a, b):
    A, d = a[:-1], a[1:] - a[:-1]; w = np.clip(((b[:, None] - A) * d).sum(2) / np.maximum((d * d).sum(1), 1e-18), 0, 1)
    return np.linalg.norm(b[:, None] - A - w[..., None] * d, axis=2).min(1).max()
st = [far(P[f], P[f + 1]) for f in range(f0, len(P) - 1)]
print("CASE " + json.dumps({"ahead": S.AHEAD, "tracks": os.environ.get("TRACKS"), "plain": os.environ.get("PLAIN"), "frames": len(P), "ok": int(r["ok"].sum()),
  "build_s": round(t, 2), "cable_s": round(spent[0], 2), "len_spread_mm": round(1000 * float(np.ptp((s[:, -1] - s[:, 0])[r["tail"] > 0])), 2) if "tail" in r else None,
  "layback_low": round(float(sea["layback"][g].min()), 2), "kinds": sorted(set(int(k) for k in sea["kind"][g])), "bottom_kN": [round(float(sea["bottom"][g].min()), 2), round(float(sea["bottom"][g].max()), 2)],
  "top_max": round(float(sea["top"][g].max()), 2), "a_min": round(float(sea["a"][g].min()), 2), "piled_end_m": round(float(sea["excess"][-1]), 2), "jump": [round(max(st), 3), int(np.argmax(st)) + f0 + 1], "problem": paths.find(sc, made["cable"]).problem[:120]}))
if os.environ.get("TRACKS"):
    print("grips", made["grips"], [(f, np.round(P[f, 0], 2).tolist()) for f in (75, 100, 150, 280)], "kink", float(np.max(r.get("grip_kink", 0))))
