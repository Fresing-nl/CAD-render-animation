"""0840a's bodies on 0842a's coast: Sea(sea.drawn(spec), floor=the terrain) has no way to be told the shore's maps. How far is the
water a floating box feels from the water that shore.Maps.height says must be drawn, in front of a 1:30 beach (waves to +x)?"""
from _here import say
import math, time
import numpy as np
from fresing_render.core import shore as Q, terrain as T, sea as S, floaters as F
t = T.Terrain.new(512, 256, step=2.0); ny, nx = t.shape
X, Y = np.meshgrid(t.origin[0] + np.arange(nx) * 2.0, t.origin[1] + np.arange(ny) * 2.0)
t.base[:] = np.clip((X - 100.0) / 30.0, -30, 4); t.refresh_all()
spec = S.Spec(hs=1.5, tp=7.0, toward=0.0)
t0 = time.time(); m = Q.make(t, 0.0, spec); say("maps made in", round(time.time() - t0, 1), "s")
w = F.Sea(S.drawn(spec), floor=lambda x, y: np.clip((x - 100.0) / 30.0, -30, 4))
b = F.Bodies([{"name": "C", "size": (6.06, 2.44, 2.59), "mass": 4000, "cg": (0, 0, 0)}])
tt = np.arange(0, 60, .25)
for x in (-240.0, -100.0, 0.0, 40.0, 70.0, 85.0):
    px, py = np.array([x]), np.array([0.0])
    a = np.array([w.surface(px, py, q)[0][0] for q in tt]); c = np.array([float(np.asarray(m.height(px, py, q)).ravel()[0]) for q in tt])
    say(f"x {x:6.0f} depth {-(x - 100) / 30:5.1f} m: the box's water 4 std {4 * a.std():.2f} m, the drawn 4 std {4 * c.std():.2f} m, apart up to {np.abs(a - c).max():.2f} m")
sim = F.Sim(b, w); worst = 0
for s in sim.frames(sim.start([[70.0, 0.0]]), 750, 25.0): worst = max(worst, 0)
say("box put at x = 70 ends at", s.pos[0].round(2), "ground there", round((s.pos[0, 0] - 100) / 30, 2), "clamped", sim.clamped)
