"""0865a: the reviewer's own second look at findings of the cores part, written apart from the helper's scripts.
1 floaters + current: the water's upward speed at the surface must be the speed the surface goes up for a mark that drifts
  with the current (kinematic condition). 2 jack-up legs. 3 an own kind saved and read back."""
import os, sys, math, tempfile, json
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *[".."] * 4)); sys.path[:0] = [R]
import numpy as np
from fresing_render.core import floaters as F, sea as S, hull_read as H, vessel_kinds as K
c, k, a = 1.0, 2 * math.pi / 12, 0.2; w0 = math.sqrt(9.81 * k)
h = lambda x, t: a * np.sin(k * (x - c * t) - w0 * t)                              # a wave that rides on moving water
def fn(x, y, t): s = h(x, t); return s, s * w0, 0 * s, k
sea = F.Sea(S.as_drawn([(1e-9, 1., 0., k, .3, w0)], current=(c, 0.)), more=(fn,))
worst = [0, 0]
for t in np.arange(0, 6, .1):
    x = np.array([3.0 + c * t]); u = np.zeros(1); v, _ = sea.below(u, sea.surface(x, u, t)[3])
    true = (h(x + c * .01, t + .01) - h(x - c * .01, t - .01)) / .02
    worst = [max(worst[0], abs(v[0, 2] - true[0])), max(worst[1], abs(true[0]))]
print(f"1  current 1 m/s: upward speed off by {worst[0]:.3f} m/s of at most {worst[1]:.3f}")
def box(lo, hi):
    p = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])], float)
    t = [(0,1,3),(0,3,2),(4,6,7),(4,7,5),(0,4,5),(0,5,1),(2,3,7),(2,7,6),(0,2,6),(0,6,4),(1,5,7),(1,7,3)]; return p, np.array(t)
def join(*b):
    P, T, n = [], [], 0
    for p, t in b: P.append(p); T.append(t + n); n += len(p)
    return np.vstack(P), np.vstack(T)
for top in (12, 20, 30, 40):
    legs = [box((x - 2, y - 2, -30), (x + 2, y + 2, 9 + top)) for x in (-55, 55) for y in (-15, 15)]
    g = K.from_model(*join(box((-67, -20, 0), (67, 20, 9)), *legs)); q = g.kind
    print(f"2  legs to {top} m over deck: water at z {g.z:.2f} (her bottom is 0), {q.weight:.0f} t; problems {K.problems(q)}")
g = K.from_model(*join(box((-30, -8, 0), (30, 8, 4)), box((-28, -.4, -1), (-22, .4, .5))), z=2.0); q = g.kind
q2, notes = K.load(K.save(tempfile.mkdtemp(), q))
print(f"3  pontoon with a skeg: {q.weight:.0f} t, water she pushes away {q.water() if callable(q.water) else q.water:.0f}, problems {K.problems(q)} -> saved, loaded: {q2.water() if callable(q2.water) else q2.water:.0f} t of water, {notes}, {K.problems(q2)}")
