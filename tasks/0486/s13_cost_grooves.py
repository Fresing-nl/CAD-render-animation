from h import *
from fresing_render.blender import spool, paths, joints, animation, cameras
from fresing_render.core import spool as S
import chk
sc = fresh("test_spool.step"); made = spool.set_up_test_model(sc)
a = sc.fresing.animations[made["animation"]]; sc.camera = cameras.add_camera(sc, "ISO", 35.0, "v")
t = time.perf_counter(); info = animation.bake(sc, a); print("build", round(time.perf_counter() - t, 2), "s; warnings", info["warnings"][:2])
print("frames", sc.frame_start, sc.frame_end)
print("frame cost test_spool.step (best of 2 x 40), ms:", [round(frame_cost(sc, 40, 2, f0), 2) for f0 in (1, 100, 150)])
# read-back: the CAD leave point vs the path at L = wound
for name in ("Drum", "Carousel"):
    sp = spool.find(sc, name); path = spool.path_of(sc, sp)
    ph, aa, r, k = S.at(path, np.array([sp.wound]))
    c = chk.check(S, path)
    print(name, f"wound {sp.wound:.3f} m: at L=wound a {float(aa[0])*1000:.2f} mm r {float(r[0])*1000:.2f} mm layer {int(k[0])+1}; gap {c['gap_min_d']:.3f} d, corner {c['corner_excess_deg']:.1f}°, layers {path.layer_count}")
# Grooves changed after Build, at a frame in the middle
sc.frame_set(120); upd()
sp = spool.find(sc, "Drum"); it = paths.find(sc, sp.cable)
def leave_gap():
    sp_ = spool.find(sc, "Drum"); it_ = paths.find(sc, sp_.cable)
    P = np.asarray(paths.shape_now(sc, it_), float)
    pay = spool.payout(sc, sp_); Lv = float(sp_.wound) - pay
    rp = np.asarray(spool.rope_point(sc, sp_, np.array([Lv])), float).reshape(-1, 3)[0]
    # rope point is in the spool frame with phase, turned with the drum: world via the drum part's turn since CAD
    part = sp_.part
    F = np.asarray(spool.frame_cad(sc, sp_, {}), float)
    # the drum turned by its joint about F's z: rotate
    th = joints.get_value(joints.find(sc, sp_.joint))
    best = 1e9
    for sgn in (1, -1):
        c, s_ = math.cos(sgn * th), math.sin(sgn * th)
        Rz = np.array([[c, -s_, 0], [s_, c, 0], [0, 0, 1]])
        w = F[:3, :3] @ (Rz @ rp) + F[:3, 3]
        best = min(best, float(np.linalg.norm(w - P[0])))
    return best, pay, th
print("before change: gap rope end -> free cable start %.2f mm, payout %.2f m, drum %.1f°" % (lambda g: (g[0]*1000, g[1], math.degrees(g[2])))(leave_gap()))
nkeys = len(sc.animation_data.action.fcurves) if sc.animation_data and sc.animation_data.action else None
sp.groove = "LEBUS"; upd()
print("after Grooves -> Lebus at frame 120: built?", getattr(a, "built", None), "| status:", spool.status(sc, spool.find(sc, "Drum"))[0][:80], "| last message:", sc.fresing.last_message[:120])
for f in (120, 121, 160, 200):
    sc.frame_set(f); upd()
    g = leave_gap(); print(f"   frame {f}: gap rope end -> free cable start {g[0]*1000:.2f} mm, payout {g[1]:.2f} m, drum {math.degrees(g[2]):.1f}°")
print("frame cost after the change (ms):", round(frame_cost(sc, 40, 2, 100), 2))
t = time.perf_counter(); info = animation.bake(sc, a); print("re-build", round(time.perf_counter() - t, 2), "s", info["warnings"][:2])
for f in (120, 160, 200):
    sc.frame_set(f); upd(); g = leave_gap(); print(f"   rebuilt frame {f}: gap {g[0]*1000:.2f} mm")
print("frame cost Lebus built (ms):", round(frame_cost(sc, 40, 2, 100), 2))
