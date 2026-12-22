"""Where a picture's time goes, processor only, the rock's river: python split.py <cells in m>"""
import sys, json, time, numpy as np, scenes, live
dx = float(sys.argv[1]); sc, W, i = scenes.rock(dx); p = W.p; T = {}
def wrap(o, n):
    f = getattr(o, n)
    def g(*a, **k):
        t = time.perf_counter(); r = f(*a, **k); T.setdefault(n if o is not p.waves else 'waves', []).append(time.perf_counter() - t); return r
    setattr(o, n, g)
for n in ('raster', '_run', '_surface', 'frame'): wrap(p, n)
wrap(p.waves, 'frame'); wrap(W, 'picture'); wrap(W, 'show')
for f in range(2, 2 + int(sys.argv[2])): sc.frame_set(f)
print('SPLIT', json.dumps(dict(cells=[p.nx, p.ny], steps=p.nsub, kept_mb_per_frame=round(sum(v.nbytes for v in W.seen[2].values() if hasattr(v, 'nbytes')) / 1e6, 2), full_mb=round(sum(v.nbytes for v in p.state().values() if hasattr(v, 'nbytes')) / 1e6, 2), **{k + '_ms': round(1e3 * float(np.median(v)), 1) for k, v in T.items()})))
