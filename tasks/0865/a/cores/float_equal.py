"""floaters against things worked out apart: (1) one plain wave given as a sea row and the same wave given as `more` (the way a
passing ship's waves come in) must move a body alike; (2) a current carries a light body at sea.current_vector's speed and way,
the same way core/wake shifts and core/vessel_track is carried; (3) the same film at 24/25/30/50/60 fps; same bits twice;
(4) started in the middle against run through; (5) release from a hook that moves at 1.5 m/s."""
from _here import say
import math, time
import numpy as np
from fresing_render.core import floaters as F, sea as S, sea_types as ST
box = {"name": "C", "size": (6.06, 2.44, 2.59), "mass": 12300, "cg": (0, 0, -0.645)}
b = F.Bodies([box])
def film(water, fps=30.0, secs=20.0, t0=0.0, xy=((0.0, 0.0),), s=None, held=None):
    sim = F.Sim(b, water); s = sim.start(np.array(xy), t=t0) if s is None else s
    return sim.run(s, int(round(secs * fps)), fps, t=t0, held=held)
for lam, a in ((60.0, 0.6), (15.0, 0.15)):
    k = 2 * math.pi / lam; w = math.sqrt(9.81 * k); th = 0.6; dx, dy = math.cos(th), math.sin(th)
    P1, R1, _ = film(F.Sea(S.as_drawn([(a, dx, dy, k, 0.3)])))
    def fn(x, y, t):
        s = a * np.sin(k * (dx * x + dy * y) + 0.3 - w * t); return s, s * w * dx, s * w * dy, k
    P2, R2, _ = film(F.Sea(more=(fn,)))
    e1, e2 = np.degrees(np.array(F.euler(R1[:, 0]))).T, np.degrees(np.array(F.euler(R2[:, 0]))).T
    say(f"wave {lam} m: row against more: place off {np.abs(P1 - P2).max(axis=(0, 1)).round(3)} m of {np.ptp(P1, axis=0)[0].round(2)}, angles off {np.abs(e1 - e2).max(0).round(2)} deg of {np.ptp(e1, axis=0).round(1)}")
spec = S.Spec(hs=0.02, tp=3.0, current=(1.2, 130.0)); cv = S.current_vector(spec)
P, R, s = film(F.Sea(S.drawn(spec)), secs=60)
v = (P[-1, 0, :2] - P[-601, 0, :2]) / 20.0
say("current", np.round(cv, 3), "body goes", v.round(3))
spec = ST.type_spec(list(ST.TYPES)[0]); water = F.Sea(S.drawn(spec))
ref, _, _ = film(water, 60.0, 30.0)
for fps in (24.0, 25.0, 30.0, 50.0, 12.0):
    P, _, _ = film(water, fps, 30.0); Q, _, _ = film(water, fps, 30.0)
    at = np.arange(len(P)) / fps; r = np.column_stack([np.interp(at, np.arange(len(ref)) / 60.0, ref[:, 0, i]) for i in range(3)])
    say(f"fps {fps}: against 60 fps after 10/20/30 s:", [np.abs(P[int(q * fps), 0] - r[int(q * fps)]).max().round(3) for q in (10, 20, 30)], "same twice", np.array_equal(P, Q))
# release: hangs 2 m over the water from a hook that goes +x at 1.5 m/s and down 0.5 m/s, let go at 3 s
H = lambda t: (np.array([0]), np.array([[1.5 * t, 0.0, 4.0 - 0.5 * t]]), np.eye(3)[None], np.array([[1.5, 0, -0.5]]), np.zeros((1, 3)))
still = F.Sea(); sim = F.Sim(b, still)
for how in ("index", "mask"):
    def held(t):
        if t > 3.0 + 1e-9: return None
        q = H(t); return (q[0] if how == "index" else np.array([True]),) + q[1:]
    P, R, s = sim.run(sim.start([[0, 0]], z=[4.0]), 300, 30.0, held=held)
    say("release", how, "place at 3.0 s", P[90, 0].round(3), "0.2 s later", P[96, 0].round(3), "free fall gives", np.round([4.5 + .3, 0, 2.5 - .1 - .5 * 9.81 * .04], 3), "end", P[-1, 0].round(2))
# in the water while held (awash), let go: no jump
