"""Cable into the sea (test_sea.step, the tour's set) with vessel motion: calm -> storm. Per frame: where the cable
leaves its last wheel, the drawn hang at fixed lengths from there, the touch-down; Build time."""
from h import *
from fresing_render.blender import paths, paths_sea, animation, joints, tour, cameras
sc = fresh("test_sea.step")
s = sc.fresing
s.background, s.env_detail, s.sea_state = "SEA", "SIMPLE", "CALM"
s.water_level = 2.0; s.sea_depth = 15.0; upd()
made = paths_sea.set_up_test_model(sc)
it = paths.find(sc, made["cable"]); print("cable", it.name, it.b_kind, "problem:", it.problem, made["animation"])
a = s.animations[made["animation"]]
sc.camera = cameras.add_camera(sc, "ISO", 30.0, "v")

def resample(P, s_marks):
    seg = np.linalg.norm(np.diff(P, axis=0), axis=1); cum = np.r_[0, np.cumsum(seg)]
    return np.array([np.interp(s_marks, cum, P[:, k]) for k in range(3)]).T, cum[-1]

def run(tag):
    t = time.perf_counter(); info = animation.bake(sc, a); tb = time.perf_counter() - t
    it_ = paths.find(sc, made["cable"])
    prev = None; worst = dict(leave=0, s5=0, s10=0, s20=0, horn=0); worst_f = {}
    tdx = []
    for f in range(sc.frame_start, sc.frame_end + 1):
        sc.frame_set(f)
        P = np.asarray(paths.shape_now(sc, it_), float)
        w = paths.wheels_now(sc, it_)[-1]
        c = np.asarray(w.centre, float); ax = np.asarray(w.axis, float)
        d = P - c; rad = np.linalg.norm(d - np.outer(d @ ax, ax), axis=1)
        on = np.where(np.abs(rad - w.radius) < 0.01)[0]
        i0 = int(on.max()) if len(on) else 0
        leave = P[i0]
        R, tot = resample(P[i0:], np.array([5.0, 10.0, 20.0]))
        n = paths_sea.numbers(sc, it_)
        tdx.append(n.get("layback", np.nan))
        if prev is not None:
            hm = float(np.linalg.norm(c - prev["c"]))
            for k, v in (("leave", np.linalg.norm(leave - prev["leave"])), ("s5", np.linalg.norm(R[0] - prev["R"][0])),
                         ("s10", np.linalg.norm(R[1] - prev["R"][1])), ("s20", np.linalg.norm(R[2] - prev["R"][2]))):
                ex = float(v) - hm
                if ex > worst[k]: worst[k] = ex; worst_f[k] = f
            worst["horn"] = max(worst["horn"], hm)
        prev = dict(c=c, leave=leave, R=R)
    print(f"{tag:22s} build {tb:5.2f}s warnings {len(info['warnings'])} {info['warnings'][:1]} | per-frame move beyond the horn's own "
          f"(m): leave {worst['leave']:.3f} s5 {worst['s5']:.3f} s10 {worst['s10']:.3f} s20 {worst['s20']:.3f} at {worst_f} | horn moves ≤{worst['horn']:.3f} m/frame "
          f"| layback {np.nanmin(tdx):.2f}..{np.nanmax(tdx):.2f} | status {paths.status(sc, it_)[0][:70]}", flush=True)

run("still, calm")
s.vessel.enabled = True; upd()
for st, bft in (("CALM", None), ("ROUGH", None), ("WIND", 8.0), ("WIND", 10.0), ("WIND", 12.0)):
    if bft is not None:
        s.weather.wind = bft
    s.sea_state = st; upd()
    run(f"vessel {st} {bft or ''}")
