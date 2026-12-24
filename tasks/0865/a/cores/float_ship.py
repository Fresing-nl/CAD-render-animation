"""(1) one wave in a CURRENT: as a sea row and as `more` (a passing ship's wave rides on the water) must move a body alike.
(2) a tug sails past a floating container on a 0839a track: her waves from core/wake as `more`; height at the box = the wake's; finite, no jump, same twice."""
from _here import say
import math, time
import numpy as np
from fresing_render.core import floaters as F, sea as S, wake, vessel_kinds as vk
from fresing_render.core.vessel_track import Point, sail
b = F.Bodies([{"name": "C", "size": (6.06, 2.44, 2.59), "mass": 12300, "cg": (0, 0, -0.645)}])
for cur in ((0.0, 0.0), (1.5, 0.0), (-1.5, 0.0)):
    lam, a = 30.0, 0.5; k = 2 * math.pi / lam; w0 = math.sqrt(9.81 * k); w = w0 + k * cur[0]
    A = F.Sea(S.as_drawn([(a, 1.0, 0.0, k, 0.3, w)], current=cur))
    def fn(x, y, t):
        s = a * np.sin(k * x + 0.3 - w * t); return s, s * w0, 0 * s, k
    B = F.Sea(S.as_drawn([(1e-9, 1.0, 0.0, k, 0.3, w)], current=cur), more=(fn,))
    out = []
    for sea in (A, B):
        sim = F.Sim(b, sea); P, R, s = sim.run(sim.start([[0, 0]], yaw=0.4), 750, 25.0); out.append((P[:, 0], np.degrees(np.array(F.euler(R[:, 0])))))
    (p, e), (q, f) = out
    say(f"current {cur[0]:4.1f}: way {p[-1, 0] - p[0, 0]:.2f} / {q[-1, 0] - q[0, 0]:.2f} m; heave range {np.ptp(p[:, 2]):.2f} / {np.ptp(q[:, 2]):.2f}; pitch range {np.ptp(e[1]):.1f} / {np.ptp(f[1]):.1f}; heave off {np.abs(p[:, 2] - q[:, 2]).max():.3f}")
k = [q for q in vk.KINDS if q.key == "TUG"][0]; hull = wake.Hull(length=k.lwl, hb=k.bwl / 2)
trip = sail([Point(-150, -30, speed=6.0), Point(250, -30, speed=6.0)], vk.ship(k), begins="sailing", ends="sailing")
T = np.arange(0, trip.seconds, .04); tr = trip.track(T); p = wake.passages(wake.track(tr.t, tr.x, tr.y, tr.psi, tr.u, tr.v), hull)
def ship(x, y, t):
    def h(xx, yy): return wake.fields(p, xx, yy, t, hull)["kelvin"]
    e = 0.1; z = h(x, y); gx, gy = (h(x + e, y) - z) / e, (h(x, y + e) - z) / e
    kk = 9.81 / 36.0; g = np.hypot(gx, gy) + 1e-9
    return z, 6.0 * z * kk, 0 * z, kk
sim = F.Sim(b, F.Sea(more=(ship,))); t0 = time.time()
P, R, s = sim.run(sim.start([[0, 0]]), 1000, 25.0); el = time.time() - t0
h = np.array([ship(np.array([0.0]), np.array([0.0]), t)[0][0] for t in np.arange(1001) / 25])
say(f"tug at 6 m/s passes 30 m off: water at the box {h.min():.2f} .. {h.max():.2f} m, the box {np.ptp(P[:, 0, 2]):.2f} m, step in height per frame at most {np.abs(np.diff(h)).max():.3f} m, clamped {sim.clamped}, 40 s of film in {el:.1f} s, box ends at {P[-1, 0].round(2)}")
