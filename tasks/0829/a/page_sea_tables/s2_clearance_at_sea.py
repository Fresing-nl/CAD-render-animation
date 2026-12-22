"""0829a: 'Clearance' of a lift on a moving ship beside something that does not move (rough sea).
Run: ~/venv/bin/python s2_clearance_at_sea.py"""
import os, sys, tempfile, math
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *[".."] * 4)); sys.path[:0] = [R, R + "/tests"]
os.environ["FRESING_LIFTING_UNDERSTOOD"] = "1"
import numpy as np, bpy, fresing_render
from mathutils import Vector
from mathutils.bvhtree import BVHTree
fresing_render.register()
import test_lifting_rigging as T, test_lifting_at_sea as A
T.OUT = tempfile.mkdtemp()
from fresing_render.blender import lifting as BL, lifting_rig as RG, lifting_path as LP, lifting_plan as PL
sc = T._new(); c = T._crane(sc); ld = T._skid(sc)
T._above(sc, c, ld); RG.hang(sc, c, ld); A.update()
def clr():
    r = {x.id: x for x in LP.live_rows(sc, c, ld, force=True)}["CLR"]; return r.value, r.status, r.words
print("still, nothing near:", clr())
bg = sys.argv[1] if len(sys.argv) > 1 else "SEA"
A.sea_on(sc, bg); A.update(); print("at sea (calm), nothing added:", clr())
sc.fresing.sea_state = "ROUGH"; A.update(); sc.frame_set(1); A.update()
# a block of the user's own (it stands on the quay: it does not ride) 1.2 m beside the hung load
P = A.corners(ld); lo, hi = P.min(axis=0), P.max(axis=0)
me = bpy.data.meshes.new("Platform"); x0 = hi[0] + 1.6
me.from_pydata([(x, y, z) for z in (0, 12) for y in (lo[1] - 1, hi[1] + 1) for x in (x0, x0 + 1)], [], [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)])
ob = bpy.data.objects.new("Platform", me); sc.collection.objects.link(ob); A.update()
def true_gap():
    """my own: smallest x distance of any load point to the platform's face"""
    g = 1e9
    for o in A.ld_parts(ld):
        v = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", v)
        M = np.array(o.matrix_world); g = min(g, x0 - (v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3])[:, 0].max())
    return g
best = (9, 0)
app = {}
for f in range(1, 301):
    sc.frame_set(f); g = true_gap()
    if g < best[0]: best = (g, f)
    if f in (1, 37, 90, 151): A.update(); app[f] = (clr()[:2], round(true_gap(), 2))
print("frame: (the app's row, my own gap m):", app); print(f"own smallest gap over 12 s: {best[0]:.2f} m at frame {best[1]}")
# along a path: the hoist up 1 m in 12 s, checked
from fresing_render.blender import joints
def path_check(tag):
    sc.frame_set(1); A.update()
    LP.use_animation(sc, "Up"); res = LP.check(sc)
    row = next(r for r in res["rows"] if r["id"] == "CLR")
    print(f"{tag}: Check along the path ({res['evaluations']} moments, frames {res['frames']}): clearance {row['value']} {row['status']} at frame {row['t']:.0f}")
    live = {}
    for f in range(int(res["frames"][0]), int(res["frames"][1]) + 1, 4):
        sc.frame_set(f); A.update(); v = clr(); live[f] = (float(v[0].split()[0]), v[1])
    m = min(live, key=lambda f: live[f][0]); print(f"   the app's own row for the pose shown, over the same frames: worst {live[m]} at frame {m}")
    st = {}
    for f in (1, 2, 37, 1):
        sc.frame_set(f); A.update(); st[f] = LP.stale(sc)
    print("   results 'no longer fit' (stale) at frame:", st)
    return res
a = sc.fresing.animations.add(); a.name = "Up"
b = a.blocks.add(); b.kind = "JOINT"; b.joint = BL.prefix(c) + "Hoist"; b.start, b.duration = 0, 12
path_check("at sea")
sc.frame_set(37); A.update()
_s, w = PL.steps(sc, c, ld); inf = PL.info(sc, c, ld, w, _s); t = str(inf.lines) + str(inf.notes) + str([(r.title, r.words) for r in inf.rows])
print("sheet: 'Checked' line:", dict(inf.lines)["Checked"], "; words about the ship's motion / dynamic load:", [k for k in ("dynamic", "DAF", "ship", "motion", "sea ", "offshore", "wave") if k in t])
sc.fresing.vessel.enabled = False; A.update(); path_check("vessel motion off")
