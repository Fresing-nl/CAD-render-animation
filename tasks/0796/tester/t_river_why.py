"""Why the empty patch leaves the app's river: the hold is worked out at dt = 1 ms, the steps are ~5 ms."""
from t_river import *
def go(p, n=72):
    for _ in range(n): p.frame()
    e = np.abs(p.surface() - p.app); r = []
    for lo in (0, .05, .1, .2, .4):
        m = (p.h0 > lo); r.append(f">{lo}m: {e[m].max()*1e3:.2f}")
    sp = np.hypot(p.uc - .5 * (p.u0[:, 1:] + p.u0[:, :-1]), p.vc - .5 * (p.v0[1:] + p.v0[:-1]))[p.h0 > .1].max()
    return "surface off (mm) where depth " + " ".join(r) + f"; speed off (depth > .1) {sp:.3f} m/s; foam max {p.foam.max():.3f}, cells foam>.05 {(p.foam>.05).sum()}"
def hold_at(p, dt):
    p.h, p.u, p.v = p.h0.copy(), p.u0.copy(), p.v0.copy(); p.fh[:] = p.fu[:] = p.fv[:] = 0
    h, u, v = p._step(dt, hold=False)
    p.fh, p.fu, p.fv = (p.h0 - h) / F(dt), (p.u0 - u) / F(dt), (p.v0 - v) / F(dt)
for path in sys.argv[1:]:
    print(os.path.basename(path), "app speeds: max u0 %.2f" % 0, flush=True)
    d, p = load(path); print(" as it is           ", go(p)); n = p.nsub
    d, p = load(path, waves=False); print(" short waves off    ", go(p))
    d, p = load(path); hold_at(p, 1 / p.fps / n); print(f" hold at the real dt (1/{n} frame)", go(p), "nsub", p.nsub, flush=True)
    dd = FP.DD; FP.DD = 0.; d, p = load(path); print(" DD = 0             ", go(p)); FP.DD = dd
