"""A cable on a moving part (test_moving.step, the tour's set): every frame - the worst corner in the drawn cable
(beyond its own bend), points under the seabed, the largest per-frame jump of the hang at fixed lengths from the end."""
from h import *
from fresing_render.blender import paths, paths_sea, animation, cameras
sc = fresh("test_moving.step"); s = sc.fresing
s.background, s.env_detail, s.sea_state = "SEA", "SIMPLE", "CALM"
s.water_level = 2.0; s.sea_depth = 15.0; upd()
made = paths.set_up_moving_model(sc)
a = s.animations[made["animation"]]; sc.camera = cameras.add_camera(sc, "ISO", 30.0, "v")

def corners(P):
    v = np.diff(P, axis=0); ln = np.linalg.norm(v, axis=1); k = ln > 1e-6
    u = v[k] / ln[k, None]
    return np.degrees(np.arccos(np.clip((u[1:] * u[:-1]).sum(1), -1, 1))), ln[k]

def run(tag):
    t = time.perf_counter(); info = animation.bake(sc, a); tb = time.perf_counter() - t
    worst_c = (0, 0, 0); under = 0.0; jump = (0, 0)
    prev = None
    for f in range(sc.frame_start, sc.frame_end + 1):
        sc.frame_set(f)
        it = paths.find(sc, made["cable"])
        P = np.asarray(paths.shape_now(sc, it), float)
        ang, ln = corners(P)
        j = int(np.argmax(ang))
        if ang[j] > worst_c[0]: worst_c = (float(ang[j]), f, float(ln[j]))
        bedz = -sc.fresing.sea_depth + 0.0  # world: water level 2 m? measured below via numbers
        # resample from the cable's END backwards (end lies on the seabed)
        Q = P[::-1]; seg = np.linalg.norm(np.diff(Q, axis=0), axis=1); cum = np.r_[0, np.cumsum(seg)]
        marks = np.arange(0, min(cum[-1], 60), 2.0)
        R = np.array([np.interp(marks, cum, Q[:, k]) for k in range(3)]).T
        if prev is not None and len(prev) == len(R):
            dmax = float(np.linalg.norm(R - prev, axis=1).max())
            if dmax > jump[0]: jump = (dmax, f)
        prev = R
        zmin = P[:, 2].min()
        under = min(under, zmin)
    print(f"{tag}: build {tb:.2f}s warnings {info['warnings'][:2]} | worst turn between neighbours {worst_c[0]:.1f}° at frame {worst_c[1]} "
          f"(seg {worst_c[2]*1000:.0f} mm) | lowest point z {under:.2f} m | biggest per-frame move of a point 0..60 m from the end {jump[0]:.3f} m at frame {jump[1]}", flush=True)
run("as set up")
s.vessel.enabled = True; s.sea_state = "ROUGH"; upd()
run("vessel motion ROUGH")
