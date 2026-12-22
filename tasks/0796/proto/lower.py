"""A hook block (0.4 x 0.3 x 0.6 m) lowered into a still pond 1.2 m deep at 0.5 m/s and lifted out; a 10 cm cable drawn through at 1 m/s."""
import json, sys, numpy as np, flowpatch as FP, shapes
from check_known import flat
from try1 import M
from pic import *
p = flat(160, 160, .05, 1.2); b = FP.Body(shapes.box(.4, .3, 0, .6, .02)); V = p.volume(); z = zl = .3; out = []; S = []
for f in range(24 * 6):
    t = f / 24; z = .3 - .5 * t if t < 2 else (-.7 if t < 3 else min(-.7 + .5 * (t - 3), .6)); p.frame([(b, M(4, 4, z), (0, 0, abs(z - zl) * 24))]); zl = z
    s = np.where(p.Tw > 0, 0, p.surface() - p.s0); out.append((s.max(), s.min(), len(p.drops.r)))
    if f in (30, 60, 110): S.append(shade(s, .05, p.Tw, p.foam, gain=14))
o = np.array(out); print(json.dumps(dict(case='hook block', up_cm=round(float(o[:, 0].max()) * 100, 1), down_cm=round(float(o[:, 1].min()) * 100, 1), drops=int(o[:, 2].max()), at_end_cm=round(float(np.abs(s).max()) * 100, 2), water_change_litres=round((p.volume() - V) * 1000, 2), through_border_litres=round(p.border * 1000, 2))))
p = flat(200, 120, .05, 1.2); b = FP.Body(shapes.cylinder(.05, -2, 1, .008)); h = 0
for f in range(24 * 6):
    p.frame([(b, M(2 + f / 24, 3), (1, 0))]); s = np.where(p.Tw > 0, 0, p.surface() - p.s0); h = max(h, float(np.abs(s).max()))
print(json.dumps(dict(case='cable 10 cm', largest_cm=round(h * 100, 1))))
S.append(shade(s, .05, p.Tw, p.foam, gain=14)[:, :160]); m = min(x.shape[0] for x in S); png(sys.argv[1], np.repeat(np.repeat(np.concatenate([x[:m] for x in S], 1), 2, 0), 2, 1))
