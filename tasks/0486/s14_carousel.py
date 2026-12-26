import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
import numpy as np
from fresing_render.core import spool as S
import chk
d = 0.04
sp = S.Spool("CAROUSEL", d, r_in=0.66, r_out=1.70, a_bot=0.14, a_top=1.0, layers=9)
path = S.wind(sp)
L, phi, a, r, k = chk.sample(S, path, d / 6)
P = np.asarray(S.xyz(phi, a, r), float)
turns = np.cumsum(np.r_[0.0, np.abs(np.diff(phi))]) / (2 * math.pi)
g = chk.closest(P, turns, d) / d
print("layers", path.layer_count, "total", round(path.total, 1))
for kk in np.unique(k):
    m = k == kk
    j = np.argmin(np.where(m, g, 9))
    print(f" layer {int(kk)+1}: min gap {g[j]:.3f} d at r {r[j]:.3f} (core {sp.r_in+d/2:.3f}, rim {sp.r_out-d/2:.3f}), height {a[j]:.4f}; heights of layer: {np.unique(np.round(a[m],4))[:4]}")
bad = g < 0.99
print("points < 0.99 d:", int(bad.sum()), "of", len(g), "; of them within 1.5 d of core/rim:",
      int(((r[bad] - sp.r_in < 1.5*d) | (sp.r_out - r[bad] < 1.5*d)).sum()))
