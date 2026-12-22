"""A wheel (r 0.55 m, 0.36 m wide) through still water 10, 30, 60 cm deep: how high, how much spray. python fording.py"""
import json, numpy as np, flowpatch as FP, shapes
from check_known import flat
for h in (.1, .3, .6):
    for U in (1.5, 3., 6.):
        p = flat(256, 128, .05, h); b = FP.Body(shapes.wheel(.55, .36, .02), 'w', .55)
        up = dn = 0; nd = 0; V = p.volume()
        for f in range(int(8 / U * 24)):
            x = 2 + U * f / 24; a = f / 24 * U / .55; c, s = np.cos(a), np.sin(a)
            M = np.array([[c, 0, s, x], [0, 1, 0, 3.2], [-s, 0, c, .55 - h], [0, 0, 0, 1.]])
            p.frame([(b, M, (U, 0))])
            if x > 5:
                d = np.where(p.Tw > 0, 0, p.surface() - p.s0); up, dn, nd = max(up, d.max()), min(dn, d.min()), max(nd, len(p.drops.r))
        print(json.dumps(dict(depth_cm=h * 100, speed=U, v2_2g_cm=round(U * U / .1962, 1), bow_wave_cm=round(float(up) * 100, 1), hollow_behind_cm=round(float(dn) * 100, 1), drops=nd, steps=p.nsub)), flush=True)
