"""The dumped case without Blender: ``make(pkl)`` -> patch, bodies(frame). python case.py <pkl> <seconds> <out.png>"""
import sys, pickle, math, time, numpy as np, flowpatch as FP
from pic import *
import os
for kv in filter(None, os.environ.get('SETT', '').split(',')):
    k, v = kv.split('='); setattr(FP, k, float(v))


def make(path, cls=None):
    d = pickle.load(open(path, 'rb'))
    p = (cls or FP.Patch)(d['x0'], d['y0'], d['dx'], d['bed'], d['surf'], fps=d['fps'], manning=.035, psi=d.get('psi_'))
    if d.get('psi_') is None:
        p.u0, p.v0 = d['u0'], d['v0']; p.u, p.v = p.u0.copy(), p.v0.copy(); p._hold()
        p.uc = p.vc = None
    B = [FP.Body(P, n, w) for n, w, P in d['bodies']]
    path = d['path']
    def at(f):
        f = max(min(f, max(path)), d['start']); m = path[f]; l = path.get(f - 1, m)
        return [(b, M, ((M[0, 3] - L[0, 3]) * d['fps'], (M[1, 3] - L[1, 3]) * d['fps'])) for b, M, L in zip(B, m, l)]
    return p, at


if __name__ == '__main__':
    p, at = make(sys.argv[1]); t = time.time()
    n = int(float(sys.argv[2]) * p.fps); mv = 'wheels' in sys.argv[1]
    for k in range(n):
        p.frame(at(k if mv else 1))
        if k % 24 == 23: 
            d = (p.surface() - p.app) * (p.h > .02); print(k + 1, 'd %.2f %.2f u %.1f sub %d foam %.3f drops %d' % (d.min(), d.max(), np.hypot(p.uc, p.vc).max(), p.nsub, p.foam.mean(), len(p.drops.r)))
    s = p.surface(); wet = p.h > .01
    d = (s - p.app) * wet
    c = np.stack([128 + d * 300, 128 + 0 * d, 128 - d * 300], -1); c[~wet] = 60; c[p.Tw > .02] = (240, 240, 60)
    u = np.hypot(p.uc, p.vc) * wet; fr = u / np.sqrt(9.81 * np.maximum(p.h, .02))
    e = np.stack([fr * 100, fr * 100, (fr > 1) * 200.], -1)
    png(sys.argv[3], np.concatenate([np.concatenate([shade(np.where(wet, s, p.b0), p.dx, p.Tw, p.foam), c[::-1]], 1), np.concatenate([np.repeat(p.foam[::-1, :, None] * 255, 3, 2), e[::-1]], 1)], 0))
    print('s', round(time.time() - t, 1))
