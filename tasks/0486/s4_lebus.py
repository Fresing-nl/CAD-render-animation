import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
import numpy as np
from fresing_render.core import spool as S
import chk
d = 0.064; pitch = 1.06 * d
for tpl, cross_deg in ((4, 35), (12, 35), (12, 30), (12, 40), (12, 20)):
    width = tpl * pitch + d
    sp = S.Spool("DRUM", d, r1=8 * d, a_lo=-width / 2, a_hi=width / 2, pitch=pitch, groove="LEBUS", layers=8,
                 crossover=math.radians(cross_deg))
    path = S.wind(sp)
    Ls, phis, as_, rs, ks = chk.sample(S, path, d / 8)
    P = np.asarray(S.xyz(phis, as_, rs), float)
    turns = np.cumsum(np.r_[0.0, np.abs(np.diff(phis))]) / (2 * math.pi)
    g = chk.closest(P, turns, d) / d
    ph = np.degrees(np.mod(phis - sp.crossover_at, math.pi))
    bad = g < 0.99
    per = {int(k)+1: round(float(g[ks == k].min()), 3) for k in np.unique(ks)}
    print(f"tpl {tpl} cross {cross_deg}°: min gap per layer {per}; bad phase (deg mod 180) range",
          (round(float(ph[bad].min()), 1), round(float(ph[bad].max()), 1)) if bad.any() else "-",
          "far from flange", int((np.minimum(as_[bad]-sp.a_lo, sp.a_hi-as_[bad]) > 1.5*d).sum()), "of", int(bad.sum()))
    # corners
    v = np.diff(P, axis=0); ln = np.linalg.norm(v, axis=1); u = v/ln[:,None]
    ang = np.degrees(np.arccos(np.clip((u[1:]*u[:-1]).sum(1), -1, 1))) - np.degrees(ln[1:]/rs[1:-1])
    big = ang > 3
    print("    corners>3°: phase", np.round(np.unique(np.round(ph[1:-1][big])), 0)[:20], "max per layer",
          {int(k)+1: round(float(ang[ks[1:-1]==k].max()),1) for k in np.unique(ks)})
