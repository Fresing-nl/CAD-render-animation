"""How far from the thing the spouts of t_creep.py reach (up / down, mm), by distance from it."""
from t_util import *
def start(body, m, h, n=120, closed=True):
    p = flat(n, n, .05, h, closed=closed); p.Tw = p.raster([(body, m, (0, 0))]); p.T = p.soften(p.Tw); p.B = p.b0 + p.T
    p.h = np.maximum(p.s0 - p.B, 0).astype(F); return p
def go(v, body, z, h=.6):
    p = start(body, M(2.5, 3, z), h); r = {}
    for k in range(96):
        p.frame([(body, M(2.5 + v * k / 24, 3, z), (v, 0))]); s = p.surface(); q = p.Tw > 0; g = q.copy(); d = 0
        for n in (1, 3, 8):
            while d < n:
                a = g.copy(); a[1:] |= g[:-1]; a[:-1] |= g[1:]; a[:, 1:] |= g[:, :-1]; a[:, :-1] |= g[:, 1:]; g = a; d += 1
            m = ~g if n > 1 else ~q; r.setdefault(n, []).append((s[m].max() * 1e3, s[m].min() * 1e3))
    out = []
    for n, a in r.items():
        a = np.array(a); out.append(f"{'touching on' if n == 1 else f'> {n} cells away'}: up {a[:,0].max():.0f}, down {a[:,1].min():.0f}, pictures over 1 cm {100*np.mean(np.abs(a).max(1) > 10):.0f} %")
    return " | ".join(out)
for nm, b, z in (("pile 60 cm", FP.Body(shapes.cylinder(.3, -1, 1, .02)), 0), ("wheel", FP.Body(shapes.wheel(.4, .25, .02)), -.2)):
    for v in (.005, .02, .1): run(f"{nm}, {v*1e3:.0f} mm/s, still water", lambda: go(v, b, z))
