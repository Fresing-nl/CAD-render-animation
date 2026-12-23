"""A passing ship's wave (`more`) in a sea with a current. In water that moves evenly everything must happen as in still water, only
carried along: roll, pitch and heave ranges may not change with the current. The same wave as a sea row keeps to that; as `more` not.
Convention: FLOAT-API `more` = height and the water's level speed a w0 sin(..), w0^2 = 9.81 k; seen from the fixed ground its phase
runs at w0 + k c (it rides on the water, as core/wake's shift_at does)."""
from _here import say
import math
import numpy as np
from fresing_render.core import floaters as F, sea as S
b = F.Bodies([{"name": "C", "size": (6.06, 2.44, 2.59), "mass": 12300, "cg": (0, 0, -0.645)}])
lam, a = 12.0, 0.2; k = 2 * math.pi / lam; w0 = math.sqrt(9.81 * k)
for c in (0.0, 0.5, 1.0, 1.5, -1.0):
    w = w0 + k * c
    def fn(x, y, t):
        s = a * np.sin(k * x + .3 - w * t); return s, s * w0, 0 * s, k
    flat = S.as_drawn([(1e-9, 1., 0., k, .3, w)], current=(c, 0.))
    for name, sea in (("row ", F.Sea(S.as_drawn([(a, 1., 0., k, .3, w)], current=(c, 0.)))), ("more", F.Sea(flat, more=(fn,)))):
        x, y, u = np.array([0.0]), np.zeros(1), np.array([1.0]); vel, acc = sea.below(u, sea.surface(x, y, 2.0)[3])
        sim = F.Sim(b, sea); P, R, _ = sim.run(sim.start([[0, 0]], yaw=1.2), 1500, 25.0); e = np.degrees(np.array(F.euler(R[:, 0])))
        say(f"current {c:4.1f} {name}: water 1 m down at t = 2 s: up {vel[0, 2]:6.3f} m/s, acceleration {acc[0].round(3)}; the container over 60 s: heave {np.ptp(P[300:, 0, 2]):.2f} m, roll {np.ptp(e[0][300:]):.1f}, pitch {np.ptp(e[1][300:]):.1f} deg, went {P[-1, 0, 0] - P[0, 0, 0]:.1f} m")
