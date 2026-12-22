"""0829a: a lift plan with vessel motion on: do the numbers, the sheet and 'stale' know? Run: ~/venv/bin/python s1_sea_plan.py"""
import os, sys, tempfile
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *[".."] * 4)); sys.path[:0] = [R, R + "/tests"]
os.environ["FRESING_LIFTING_UNDERSTOOD"] = "1"
import numpy as np, bpy, fresing_render
fresing_render.register()
import test_lifting_rigging as T, test_lifting_at_sea as A
T.OUT = tempfile.mkdtemp()
from fresing_render.blender import lifting as BL, lifting_rig as RG, lifting_path as LP, lifting_plan as PL, vessel_motion as VM
def rows(sc, c, ld):
    r = LP.live_rows(sc, c, ld, force=True)
    return {x.id: (x.title, x.value, x.status, x.words) for x in r}
sc = T._new(); c = T._crane(sc); ld = T._skid(sc)
T._above(sc, c, ld); RG.hang(sc, c, ld); A.update()
still = rows(sc, c, ld); _s, w = PL.steps(sc, c, ld); i0 = PL.info(sc, c, ld, w, _s)
A.sea_on(sc, "SEA"); sc.fresing.sea_state = "ROUGH"; A.update()
sc.fresing.vessel.heading = "BEAM"
print("sea:", [(p, getattr(sc.fresing.vessel, p)) for p in ("vessel", "heading", "strength") if hasattr(sc.fresing.vessel, p)], "sea_state", sc.fresing.sea_state)
for f in A.FRAMES:
    sc.frame_set(f); A.update(); V = A.ship(sc)
    roll = np.degrees(np.arccos(min(1, V[2, 2]))); heave = V[2, 3]
    now = rows(sc, c, ld)
    print(f"frame {f}: tilt {roll:.2f} deg; rows that differ from the still sea:", {k: (still.get(k, ('',) * 4)[1:3], v[1:3]) for k, v in now.items() if still.get(k, ('',) * 4)[1:3] != v[1:3]}, "; rigging stale:", RG.stale(sc, ld))
_s, w = PL.steps(sc, c, ld); i1 = PL.info(sc, c, ld, w, _s)
print("== check rows still / at sea"); [print("  ", k, v[:3]) for k, v in now.items()]
print("== sheet lines that differ:", [(a, b) for a, b in zip(i0.lines, i1.lines) if a != b])
print("== notes that differ:", [n for n in i1.notes if n not in i0.notes])
txt = " ".join([str(i1.lines), str(i1.notes), str([(r.title, r.words) for r in i1.rows])]).lower()
print("== words on the whole sheet:", {k: k in txt for k in ("dynamic", "daf", "vessel", "sea", "motion", "offshore", "wave")})
# the hook's sideways / vertical acceleration of this vessel motion (own numbers: second difference of the hook's place)
fps = sc.render.fps; P = []
hook = ld.hang
for f in range(1, 402):
    sc.frame_set(f); P.append(np.array(hook.matrix_world.translation))
P = np.array(P); a = (P[2:] - 2 * P[1:-1] + P[:-2]) * fps ** 2
print(f"== hook over 16 s (own numbers): heave range {np.ptp(P[:,2]):.2f} m, vertical acceleration up to {abs(a[:,2]).max():.2f} m/s2 = {abs(a[:,2]).max()/9.81*100:.0f} % of g; sideways {np.linalg.norm(a[:,:2],axis=1).max():.2f} m/s2")
