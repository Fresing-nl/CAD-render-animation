"""Task 0486 (after the findings): where the Lebus sink comes from - the nearest point of the worst one."""
import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
import numpy as np
from fresing_render.core import spool as S
import chk
d = 0.064; pitch = 1.06 * d; width = 12 * pitch + d
sp = S.Spool("DRUM", d, r1=8 * d, a_lo=-width / 2, a_hi=width / 2, pitch=pitch, groove="LEBUS", layers=8)
path = S.wind(sp)
L, phi, a, r, k = chk.sample(S, path, d / 16)
P = np.asarray(S.xyz(phi, a, r), float)
turns = np.cumsum(np.r_[0.0, np.abs(np.diff(phi))]) / (2 * math.pi)
g = chk.closest(P, turns, d)
for lay in (2, 4, 7):
    sel = np.where(k == lay)[0]
    i = sel[np.argmin(g[sel])]
    D = np.linalg.norm(P - P[i], axis=1); D[np.abs(turns - turns[i]) < 0.75] = np.inf
    j = int(np.argmin(D))
    # same-angle partner on the layer below (meridional plane)
    below = np.where(k == lay - 1)[0]
    dphi = (phi[below] - phi[i] + math.pi) % (2 * math.pi) - math.pi
    near = below[np.abs(dphi) < 1e-3]
    mer = np.min(np.hypot(r[near] - r[i], a[near] - a[i])) / d if len(near) else float("nan")
    slope = np.gradient(r, phi)
    print(f"layer {lay+1}: gap {g[i]/d:.3f} d at phase {math.degrees((phi[i]-sp.crossover_at)%math.pi):.1f}°; "
          f"nearest on layer {k[j]+1}, {math.degrees(abs((phi[j]-phi[i]+math.pi)%(2*math.pi)-math.pi)):.1f}° of turn away; "
          f"same-angle (meridional) gap {mer:.3f} d; radius slope there: this layer {slope[i]*1000/ d:.0f}, "
          f"layer below {slope[j]*1000/d:.0f} (d/1000 per rad)")
