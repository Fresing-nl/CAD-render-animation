"""60 s of the rock in the river, and the wheels: books of the water, negative depths, runaway speeds, calm or not, frames' time.
python t_long.py <pkl> <seconds>"""
from t_river import *
d, p = load(sys.argv[1]); sec = float(sys.argv[2]); fps = d["fps"]
B = [FP.Body(P, n, w) for n, w, P in d["bodies"]]; path = d["path"]; last = max(path)
def at(f):
    f = max(min(f, last), d["start"]); m = path[f]; l = path.get(f - 1, m)
    return [(b, A, ((A[0, 3] - L[0, 3]) * fps, (A[1, 3] - L[1, 3]) * fps)) for b, A, L in zip(B, m, l)]
V0 = p.volume(); hold = [0.]; edge = [0.]; neg = [0.]; st = p._step
def step(dt, **k):   # the books: what the hold adds in cells, what the outermost edges carry
    hh, uu, vv = p.h, p.u, p.v; a = p.dx ** 2; r = st(dt, **k)
    edge[0] += dt * p.dx * float((uu[:, 0] * hh[:, 0]).sum() - (uu[:, -1] * hh[:, -1]).sum() + (vv[0] * hh[0]).sum() - (vv[-1] * hh[-1]).sum())
    hold[0] += r[0].sum(dtype=np.float64) * a - hh.sum(dtype=np.float64) * a
    neg[0] = min(neg[0], float(r[0].min())); return r
p._step = step; ts = []; calm = 0; best = 0; prev = p.surface(); um = 0; amp = []
for k in range(int(sec * fps)):
    t = time.perf_counter(); p.frame(at(k)); ts.append(time.perf_counter() - t); s = p.surface()
    q = float(np.abs(s - prev).max()); amp.append(q); calm = calm + 1 if q < .01 else 0; best = max(best, calm); prev = s; um = max(um, float(np.hypot(p.uc, p.vc).max()))
    if (k + 1) % int(sec * fps / 5) == 0:
        print(f"{(k+1)/fps:.0f} s: V {p.volume()-V0:+.3f} of {V0:.1f} m3 | border ring {p.border:+.3f} | edges {edge[0]:+.3f} | the step besides edges (hold) {hold[0]-edge[0]:+.3f} | spray {-(p.drops.volume()+p.drops.lost):+.4f} | umax so far {um:.1f} | hmin {neg[0]:.1e} | sub {p.nsub} | drops {len(p.drops.r)} foam {p.foam.mean():.3f}", flush=True)
print(f"ms per frame median {1e3*np.median(ts):.0f} max {1e3*max(ts):.0f}; picture-to-picture change median {1e3*np.median(amp):.1f} mm; longest run of pictures under live.py's calm limit (1 cm): {best} (72 needed)")
