import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "0486"))
import numpy as np
from fresing_render.core import spool as S
import chk
d = 0.064; pitch = 1.06 * d; width = 12 * pitch + d
cross = float(sys.argv[1]) if len(sys.argv) > 1 else 35
sp = S.Spool("DRUM", d, r1=8 * d, a_lo=-width / 2, a_hi=width / 2, pitch=pitch, groove="LEBUS", layers=8, crossover=math.radians(cross))
path = S.wind(sp)
print("pieces", len(path.L0))
L, phi, a, r, k = chk.sample(S, path, d / 16)
P = np.asarray(S.xyz(phi, a, r), float)
turns = np.cumsum(np.r_[0.0, np.abs(np.diff(phi))]) / (2 * math.pi)
g = chk.closest(P, turns, d)
i_ = np.clip(np.searchsorted(path.L1, L, side="right"), 0, len(path.L1) - 1)
kind = path.kind[i_]
for lay in (2, 4, 7):
    sel = np.where((k == lay) & (kind != S.CLIMB))[0]
    i = sel[np.argmin(g[sel])]
    D = np.linalg.norm(P - P[i], axis=1); D[np.abs(turns - turns[i]) < 0.75] = np.inf
    j = int(np.argmin(D))
    print(f"layer {lay+1}: gap {g[i]/d:.4f} d at phase {math.degrees((phi[i]-sp.crossover_at)%math.pi):.1f}° a {a[i]/d:.2f}d kind {kind[i]}; nearest layer {k[j]+1} kind {kind[j]}, "
          f"{math.degrees(abs((phi[j]-phi[i]+math.pi)%(2*math.pi)-math.pi)):.1f}° away, da {(a[j]-a[i])/d:.3f} d dr {(r[j]-r[i])/d:.3f} d")
v = np.diff(P, axis=0); ln = np.linalg.norm(v, axis=1); u = v / ln[:, None]
ang = np.degrees(np.arccos(np.clip((u[1:] * u[:-1]).sum(1), -1, 1))) - np.degrees(ln[1:] / r[1:-1])
for lay in (1, 4, 7):
    sel = np.where((k[1:-1] == lay) & (kind[1:-1] != S.CLIMB) & (kind[:-2] != S.CLIMB) & (kind[2:] != S.CLIMB))[0]
    j = sel[np.argmax(ang[sel])]
    print(f"corner layer {lay+1}: {ang[j]:.1f}° phase {math.degrees((phi[j+1]-sp.crossover_at)%math.pi):.1f} kind {kind[j+1]} a {a[j+1]/d:.2f}d r {r[j+1]/d:.3f}d; neighbours r",
          np.round(r[j-3:j+5]/d, 4))
