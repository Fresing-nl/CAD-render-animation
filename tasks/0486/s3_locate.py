import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
import numpy as np
from fresing_render.core import spool as S
import chk

def corners(path, step, thr):
    L, phi, a, r, k = chk.sample(S, path, step)
    P = np.asarray(S.xyz(phi, a, r), float)
    v = np.diff(P, axis=0); ln = np.linalg.norm(v, axis=1); u = v / ln[:, None]
    ang = np.degrees(np.arccos(np.clip((u[1:] * u[:-1]).sum(1), -1, 1)))
    own = np.degrees(ln[1:] / r[1:-1])
    exc = ang - own
    idx = np.where(exc > thr)[0]
    return L, phi, a, r, k, exc, idx

d = 0.064
for groove in ("SPIRAL", "LEBUS"):
    for layers in (3, 8):
        pitch = 1.06 * d; width = 4 * pitch + d
        sp = S.Spool("DRUM", d, r1=8 * d, a_lo=-width / 2, a_hi=width / 2, pitch=pitch, groove=groove, layers=layers)
        path = S.wind(sp)
        for step in (d / 8, d / 32):
            L, phi, a, r, k, exc, idx = corners(path, step, 1.0)
            near_flange = np.minimum(a[idx + 1] - sp.a_lo, sp.a_hi - a[idx + 1]) < 0.75 * d
            print(groove, layers, f"step d/{d/step:.0f}", "corners>1°:", len(idx), "max", round(exc.max(), 2),
                  "near flange", int(near_flange.sum()), "max away from flange",
                  round(float(exc[idx][~near_flange].max()) if (~near_flange).any() else 0, 2),
                  "per layer max", {int(kk): round(float(exc[idx][k[idx+1] == kk].max()), 1) for kk in np.unique(k[idx + 1])})
        # gaps per layer
        Ls, phis, as_, rs, ks = chk.sample(S, path, d / 8)
        P = np.asarray(S.xyz(phis, as_, rs), float)
        turns = np.cumsum(np.r_[0.0, np.abs(np.diff(phis))]) / (2 * math.pi)
        g = chk.closest(P, turns, d) / d
        bad = g < 0.99
        print("   gaps<0.99d:", int(bad.sum()), "layers", sorted(set(ks[bad].tolist())),
              "near flange", int((np.minimum(as_[bad] - sp.a_lo, sp.a_hi - as_[bad]) < 1.5 * d).sum()),
              "min", round(g.min(), 4))
