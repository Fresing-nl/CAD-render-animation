"""Task 0675: how far today's smooth path (core/camera_path.Path) through a few points of an exact arc leaves it,
and how many points today's "Make it a curve" (core/camera_path.fit) picks for an orbit.

    ~/venv/bin/python tasks/0675/stray.py   ->  tasks/0675/results/stray.json
No Blender. The model: the test crane's box (8 x 3 x 3.2 m) and the invented ship's (130 x 29 x 38 m)."""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import moves as M  # noqa: E402
from fresing_render.core import camera_path as P  # noqa: E402

out = {}
for key, box, ground in (("crane", ((0, 0, 0), (8, 3, 3.18)), 0.0), ("ship", ((0, -14.7, -0.3), (130, 14.4, 37.8)), 6.0)):
    S = M.Subject(np.array(box, float), ground=ground)
    rows = M.stray_table(S)
    fits = []
    for turn in (90, 180, 360):
        mv = M.orbit(S, turn)
        smp = np.array([mv.place(u) for u in np.linspace(0, 1, 151)])
        closed = P.is_loop(smp)
        idx, worst = P.fit_index(smp, closed=closed)
        r = float(np.linalg.norm(mv.place(0) - mv.aim(0)))
        # Make it a curve's points flown as today's Path: how far from the circle (share of the radius)?
        path = P.Path(smp[idx], closed=closed)
        dev = np.abs(np.linalg.norm(path.dense[:, :2] - mv.aim(0)[:2], axis=1) - np.linalg.norm(smp[0, :2] - mv.aim(0)[:2]))
        fits.append(dict(turn=turn, closed=closed, points=len(idx), worst_m=round(worst, 3),
                         radius_m=round(r, 2), off_circle_pct=round(100 * float(dev.max()) / r, 2)))
    out[key] = {"stray": rows, "make_it_a_curve": fits}
os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
json.dump(out, open(os.path.join(HERE, "results", "stray.json"), "w"), indent=1)
for k, v in out.items():
    print(k, v["make_it_a_curve"])
    print([ (r["move"], r["points"], r["stray_pct"]) for r in v["stray"] if r["points"] in (4, 7, 13)])
