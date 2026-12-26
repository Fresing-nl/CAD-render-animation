import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
import numpy as np
from fresing_render.core import spool as S
import chk, dataclasses
# the test drum's numbers as the app has them (s5): d 20 mm, r1 160.3 mm, a ±0.2, pitch 1.06 d
base = dict(kind="DRUM", d=0.02, r1=0.16031549870967865, a_lo=-0.2, a_hi=0.2, pitch=0.0212, groove="LEBUS", layers=8)
for climb in (math.pi/2,):
    sp = S.Spool(**base, climb=climb)
    path = S.wind(sp)
    L, phi, a, r, k = chk.sample(S, path, sp.d / 32)
    P = np.asarray(S.xyz(phi, a, r), float)
    v = np.diff(P, axis=0); ln = np.linalg.norm(v, axis=1); u = v / ln[:, None]
    ang = np.degrees(np.arccos(np.clip((u[1:] * u[:-1]).sum(1), -1, 1))) - np.degrees(ln[1:] / r[1:-1])
    fl = np.minimum(a[1:-1] - sp.a_lo, sp.a_hi - a[1:-1]) < 1.5 * sp.d
    for name, m in (("near flange (climb)", fl), ("away from flange", ~fl)):
        j = np.argmax(np.where(m, ang, -1))
        print(name, "max corner", round(float(ang[j]), 1), "deg at L", round(float(L[j+1]), 3), "layer", int(k[j+1]) + 1,
              "a", round(float(a[j+1]), 4), "phase", round(float(np.degrees(np.mod(phi[j+1], math.pi))), 1))
    # per layer away from flange
    print("  per layer away from flange:", {int(kk)+1: round(float(ang[(~fl) & (k[1:-1]==kk)].max()),1) for kk in np.unique(k)})
