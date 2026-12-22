"""Prep 0532g probe 4: the whole animation built; prints the notes and what is right / wrong per frame."""
import os, sys, time, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene as S
import numpy as np, bpy
sc = S.start(); made = S.animate(sc, S.set_up(sc))
from fresing_render.blender import paths, second_end, spool, joints, animation
keep = {}
o = paths._draw
def draw(scene, item, rel, first, ref=None):
    r = o(scene, item, rel, first, ref)
    if first is not None: keep["res"] = paths._STATE["drawn"][item.name][2]
    return r
paths._draw = draw
t = time.perf_counter(); out = bpy.ops.fresing.anim_build(play=False) if "play" in bpy.ops.fresing.anim_build.get_rna_type().properties else bpy.ops.fresing.anim_build()
print("made", {k: v for k, v in made.items() if k != "notes"}, "build s", round(time.perf_counter() - t, 2), out)
r = keep["res"]; m = r["scale"]; P, s, tail = r["points"] * m, r["s"] * m, r["tail"] * m
F = len(P); print("frames", F, "points", P.shape[1], "ok", int(r["ok"].sum()))
print("problem:", paths.find(sc, made["cable"]).problem)
seg = np.linalg.norm(np.diff(P, axis=1), axis=2)
print("drawn length - s:", np.abs(seg.sum(1) - (s[:, -1] - s[:, 0])).max())
L = s[:, -1] - s[:, 0]
end = np.linalg.norm(np.diff(P[:, 0], axis=0), axis=1); 
print("biggest step of the end per frame", [(int(k) + 1, round(float(end[k]), 3)) for k in np.argsort(-end)[:6]])
def far(a, b):       # how far shape b is from shape a (points to polyline)
    A, B = a[:-1], a[1:]; d = B - A; w = np.clip(((b[:, None] - A) * d).sum(2) / np.maximum((d * d).sum(1), 1e-18), 0, 1)
    return np.linalg.norm(b[:, None] - A - w[..., None] * d, axis=2).min(1).max()
st = np.array([far(P[f], P[f + 1]) for f in range(F - 1)])
print("biggest jump of the shape", [(int(k) + 1, round(float(st[k]), 3)) for k in np.argsort(-st)[:10]])
w = [c.name for c in paths._wheels(paths.find(sc, made["cable"]))]
h = r["sea"]["hang"]
for f in ([0, 124, 299, 499, 509] + list(range(511, 560, 4)) + [F - 1] if len(sys.argv) > 1 else list(range(0, F, 25)) + [F - 1]):
    print(f + 1, "hang", w[h[f]], "len", round(float(L[f]), 2), "tail", round(float(tail[f]), 2), "end", np.round(P[f, 0], 2).tolist(), "layb", round(float(r["sea"]["layback"][f]), 1), "top", round(float(r["sea"]["top"][f]), 2), "kind", int(r["sea"]["kind"][f]), "laid", round(float(r["sea"]["laid"][f]), 1), "off", np.flatnonzero(r["released"][f]).tolist(), "wrap", np.round(np.degrees(r["wrap"][f]), 0).tolist())
np.savez_compressed("/tmp/claude-0/s/635499940336/scratchpad/res%s.npz" % os.environ.get("DEEP", ""), P=P, s=s, tail=tail)
bpy.ops.wm.save_as_mainfile(filepath="/tmp/claude-0/s/635499940336/scratchpad/second_end%s.blend" % os.environ.get("DEEP", ""))
