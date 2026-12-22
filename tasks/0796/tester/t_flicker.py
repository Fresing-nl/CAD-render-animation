"""Where does standing water round standing rocks jump from picture to picture? python t_flicker.py <pkl>"""
from t_river import *
d, p = load(sys.argv[1]); B = [FP.Body(P, n, w) for n, w, P in d["bodies"]]; m = d["path"][1]; b = [(q, A, (0, 0)) for q, A in zip(B, m)]
for _ in range(24 * 10): p.frame(b)
S = [];
for _ in range(48): p.frame(b); s = p.h + p.B; S.append(np.where(p.h > .004, s, np.nan).copy())
S = np.array(S); D = np.abs(np.diff(S, axis=0)); D[~np.isfinite(D)] = 0; mx = np.median(D, 0); T = p.Tw > .02; g = T.copy()
for _ in range(2): a = g.copy(); a[1:] |= g[:-1]; a[:-1] |= g[1:]; a[:, 1:] |= g[:, :-1]; a[:, :-1] |= g[:, 1:]; g = a
bank = p.h0 < .05
for n, q in (("on the things", T), ("within 2 cells of them", g & ~T), ("banks (app water < 5 cm)", bank & ~g), ("open water", ~g & ~bank)):
    alt = S[2:][:, q] - 2 * S[1:-1][:, q] + S[:-2][:, q]
    print(f"{n:28s} cells {q.sum():6d}; jump every picture > 1 cm in {(mx[q] > .01).sum():4d} cells, > 5 cm in {(mx[q] > .05).sum()}; largest single jump {1e3*D[:, q].max():.0f} mm; wet/dry flips per cell-picture {np.mean(np.isnan(S[1:][:, q]) != np.isnan(S[:-1][:, q])):.4f}")
j, i = np.unravel_index(np.where(~T, mx, 0).argmax(), mx.shape); print("worst cell off the things", j, i, "depth now", p.h[j, i], "its surface in 8 pictures (mm from the first):", np.round(1e3 * (S[-8:, j, i] - S[-8, j, i])), "speed", round(float(np.hypot(p.uc[j, i], p.vc[j, i])), 2))
