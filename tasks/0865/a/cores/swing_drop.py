"""0803a's swinging load -> let go into 0840a's sea: the load on a pendulum from a hook that slews, let go at 5 s at 24 / 25 / 60 fps;
the hang keys are per film frame, the bodies' steps 1/60 s: `held` reads them linearly. Also picking up again and starting mid-film."""
from _here import say
import inspect, math
import numpy as np
from fresing_render.core import swing as W, floaters as F, sea as S, sea_types as ST
say(inspect.signature(W.solve))
b = F.Bodies([{"name": "C", "size": (6.06, 2.44, 2.59), "mass": 12300, "cg": (0, 0, -0.645)}]); water = F.Sea(S.drawn(ST.type_spec(list(ST.TYPES)[0])))
L, ends = 20.0, {}
for fps in (24.0, 25.0, 60.0):
    n = int(20 * fps) + 1; t = np.arange(n) / fps
    s = np.clip(t / 8, 0, 1); ang = (3 * s ** 2 - 2 * s ** 3) * 1.2
    pivot = np.column_stack([30 * np.cos(ang), 30 * np.sin(ang), np.full(n, 24.0)])
    d = W.shown(W.solve(pivot, L, fps, W.STYLES["LIVELY"]), W.STYLES["LIVELY"]); p = pivot + d * L; v = np.gradient(p, 1 / fps, axis=0)
    def held(q):
        if q > 5.0 + 1e-9: return None
        at = lambda a: np.array([[np.interp(q, t, a[:, i]) for i in range(3)]])
        return np.array([0]), at(p), np.eye(3)[None], at(v), np.zeros((1, 3))
    sim = F.Sim(b, water); s0 = sim.start(p[:1, :2], z=p[:1, 2]); P, R, e = sim.run(s0, n - 1, fps, held=held)
    i = int(round(5 * fps)); say(f"fps {fps}: swing up to {math.degrees(np.arccos(np.clip(-d[:, 2], -1, 1)).max()):.2f} deg; let go at {P[i, 0].round(2)} v {v[i].round(2)}, one frame later {((P[i + 1, 0] - P[i, 0]) * fps).round(2)}; ends {P[-1, 0].round(2)}, turned {np.degrees(np.array(F.euler(R[-1])))[:, 0].round(1) if np.array(F.euler(R[-1])).ndim > 1 else 0}")
    # started again in the middle from the kept state
    st = None
    for f, s1 in enumerate(sim.frames(s0, int(10 * fps), fps, held=held)): pass
    P2, _, _ = sim.run(s1, int(10 * fps), fps, t=10.0, held=held); say("    run on from 10 s against in one go:", np.abs(P2[:, 0] - P[int(10 * fps):, 0]).max())
