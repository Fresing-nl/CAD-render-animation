"""Independent check, floaters claim (f): the container's roll on Beaufort 4, 0312's damping against the calibrated one,
with ANOTHER seed of the sea and a longer run.   usage: check_floaters_f.py <seed> <seconds>
Appends one line to out_floaters_f.jsonl.
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "floaters"))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))
import roll as RL  # noqa: E402  (their before() / after(): the same set-up, only the sea's seed and the length change)
import floaters2 as F2  # noqa: E402
from fresing_render.core import sea as S  # noqa: E402

seed, seconds = int(sys.argv[1]), float(sys.argv[2])
spec = S.from_wind(4.0, chop=0.5, seed=seed)
drawn = S.drawn(spec)


def st(r):
    r = np.asarray(r)
    r = r[900:]                                    # the first 30 s left out, as theirs
    halves = np.array_split(r, max(int(round(seconds / 600.0)), 1))
    return {"two_sigma_deg": float(2 * r.std()), "max_deg": float(np.abs(r).max()),
            "two_sigma_per_10_min": [round(float(2 * h.std()), 2) for h in halves]}


# the calibrated run, with the yaw too: does the container stay beam on?
b = RL.body(4.0)
s = F2.start_state(b, np.zeros((1, 2)), yaw=np.array([math.pi / 2]))
P, R, s = F2.run(b, s, F2.Water(drawn, "exact"), seconds, damping="new", with_hits=False)
roll, pitch, yaw = (np.degrees(a) for a in F2.euler_of(R[1:, 0]))
out = {"seed": seed, "seconds": seconds, "hs": spec.hs, "tp": spec.tp,
       "after_calibrated": st(roll), "yaw_deg_start_end_min_max": [90.0, float(yaw[-1]), float(yaw.min()), float(yaw.max())],
       "drift_m": [float(P[-1, 0, 0] - P[0, 0, 0]), float(P[-1, 0, 1] - P[0, 0, 1])],
       "before_0312": st(RL.before(drawn, seconds))}
print(json.dumps(out))
open(os.path.join(HERE, "out_floaters_f.jsonl"), "a").write(json.dumps(out) + "\n")
