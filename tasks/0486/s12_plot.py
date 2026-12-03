import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
P = np.load("moving_end_frame.npy")
seg = np.linalg.norm(np.diff(P, axis=0), axis=1); cum = np.r_[0, np.cumsum(seg)]
for h in (0.05, 0.12, 0.25):
    m = np.arange(0, cum[-1], h); R = np.array([np.interp(m, cum, P[:, k]) for k in range(3)]).T
    v = np.diff(R, axis=0); u = v / np.linalg.norm(v, axis=1)[:, None]
    ang = np.degrees(np.arccos(np.clip((u[1:] * u[:-1]).sum(1), -1, 1)))
    j = np.argmax(ang); print(f"resampled every {h*1000:.0f} mm: worst turn {ang[j]:.1f}° at {m[j+1]:.2f} m from the start, point {np.round(R[j+1],2)}; radius there ≈ {h/np.radians(max(ang[j],1e-9)):.3f} m")
fig, ax = plt.subplots(1, 2, figsize=(9, 3.2))
on = P[:, 2] < -14.9
ax[0].plot(P[:, 0], P[:, 1], "-", lw=1); ax[0].plot(P[on, 0], P[on, 1], ".", ms=2, color="r"); ax[0].set_aspect("equal"); ax[0].set_title("top view (red: on the seabed)", fontsize=8)
ax[0].set_xlim(-8, 2); ax[0].set_ylim(-2, 2)
ax[1].plot(cum, P[:, 2]); ax[1].set_xlim(0, 15); ax[1].set_title("height along the cable (first 15 m)", fontsize=8)
for a in ax: a.tick_params(labelsize=7)
fig.tight_layout(); fig.savefig("moving_end_fold.png", dpi=90)
