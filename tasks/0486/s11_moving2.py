from h import *
from fresing_render.blender import paths, paths_sea, animation, cameras
sc = fresh("test_moving.step"); s = sc.fresing
s.background, s.env_detail, s.sea_state = "SEA", "SIMPLE", "CALM"
s.water_level = 2.0; s.sea_depth = 15.0; upd()
made = paths.set_up_moving_model(sc)
a = s.animations[made["animation"]]; sc.camera = cameras.add_camera(sc, "ISO", 30.0, "v")
info = animation.bake(sc, a)
print("frames", sc.frame_start, sc.frame_end, "let go at s", paths.MOVING_LET_GO)
for f in (250, 270, 281, 290, sc.frame_end):
    sc.frame_set(f)
    it = paths.find(sc, made["cable"])
    P = np.asarray(paths.shape_now(sc, it), float)
    v = np.diff(P, axis=0); ln = np.linalg.norm(v, axis=1); k = ln > 1e-6
    u = v[k] / ln[k, None]; idx = np.where(k)[0]
    ang = np.degrees(np.arccos(np.clip((u[1:] * u[:-1]).sum(1), -1, 1)))
    big = np.where(ang > 20)[0]
    cum = np.r_[0, np.cumsum(ln)]
    print(f"frame {f}: n {len(P)} length {cum[-1]:.2f}; turns >20°:",
          [(int(idx[b+1]), round(float(ang[b]), 1), round(float(cum[idx[b+1]]), 2), np.round(P[idx[b+1]], 2).tolist()) for b in big][:6],
          "| hang:", paths_sea.numbers(sc, it).get("hang_off", ""), "| seabed z?", round(float(P[:, 2].min()), 3))
# the warning: build again at the last frame without changing anything, then after a sea-state change
sc.frame_set(sc.frame_end)
print("re-Build unchanged:", animation.bake(sc, a)["warnings"])
sc.frame_set(sc.frame_end)
s.sea_state = "ROUGH"; upd()
print("re-Build after sea ROUGH (no vessel motion):", animation.bake(sc, a)["warnings"])
sc.frame_set(sc.frame_end)
s.vessel.enabled = True; upd()
print("re-Build after vessel motion on:", animation.bake(sc, a)["warnings"])
sc.frame_set(sc.frame_start)
s.vessel.strength = 150; upd()
print("re-Build after strength 150 at frame 1:", animation.bake(sc, a)["warnings"])
sc.frame_set(sc.frame_end)
it = paths.find(sc, made["cable"])
P = np.asarray(paths.shape_now(sc, it), float)
np.save(os.path.join(os.path.dirname(__file__), "moving_end_frame.npy"), P)
ln = np.linalg.norm(np.diff(P, axis=0), axis=1)
print("segments: <1mm", int((ln < 1e-3).sum()), "of", len(ln), "; points 40..60 seg mm", np.round(ln[40:60]*1000, 1).tolist())
print("points 50..60", np.round(P[50:60], 3).tolist())
print("diameter", it.diameter, "min bend", getattr(it, 'mbr', None), [p for p in dir(it) if 'bend' in p or 'mbr' in p])
