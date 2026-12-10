"""Prep 0403 – a roll damping that grows with the roll (equivalent linearisation), throw-away.

Real roll damping is not linear: bilge keels and eddies damp a large roll much more than a small one (ITTC 2011,
"Numerical estimation of roll damping", 7.5-02-07-04.5: the equivalent linear damping grows with the roll amplitude).
Here: zeta = ZETA0 + C * roll_sig (rad), roll_sig = 2 x the standard deviation of the roll, solved by a few fixed-point
steps (the motion is linear in each step). With C = 0 this is today's 0.03.

Run from the repository root: ~/venv/bin/python tasks/0403_prep/proto/roll_damping.py
"""
from __future__ import annotations

import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..", "..")))

import numpy as np  # noqa: E402

import motion_spec as P  # noqa: E402
from fresing_render.core import sea as S  # noqa: E402
from fresing_render.core import sea_types as T  # noqa: E402
from fresing_render.core import vessel_motion as V  # noqa: E402

ZETA0 = 0.03


def roll_sig(m, g):
    t = np.arange(0.0, 600.0, 0.1)
    r = m.roll.value(t) * g["roll"]
    return 2.0 * float(np.std(r))


def solve(rows, length, beam, g, c, steps=6):
    z = ZETA0
    for _ in range(steps):
        m = P.raw_rows(rows, length, beam, roll_damping=z)
        z_new = ZETA0 + c * roll_sig(m, g)
        if abs(z_new - z) < 1e-4:
            break
        z = 0.5 * (z + z_new)
    return P.raw_rows(rows, length, beam, roll_damping=z), z


def main():
    out = {}
    for c in (0.0, 0.5, 1.0, 1.5):
        g0 = P.gains()
        # the gains are taken again with this damping rule on the reference sea (Rough + its swell, 124 m, Bow)
        own = V.waves_from_tuples(S.of_state("ROUGH")) + V.swell("ROUGH", "BOW")
        rows_ref = [w.as_tuple() for w in own]
        m_ref, z_ref = solve(rows_ref, *P.REF, g0, c)
        meas = V.measure(m_ref, 600, 0.05)
        g = dict(g0)
        g["roll"] = V.TARGETS["ROUGH"]["roll"] / meas["roll"]
        m_ref, z_ref = solve(rows_ref, *P.REF, g, c)
        g["roll"] = V.TARGETS["ROUGH"]["roll"] / V.measure(m_ref, 600, 0.05)["roll"]
        own_c = [w.as_tuple() for w in V.waves_from_tuples(S.of_state("CALM")) + V.swell("CALM", "BOW")]
        mc, zc = solve(own_c, *P.REF, g, c)
        calm = V.measure(mc, 600, 0.05)["roll"] * g["roll"]
        line = {"roll_gain": round(g["roll"], 3), "zeta_rough": round(z_ref, 3), "calm_roll": round(calm, 2)}
        for tid in ("NORTH_SEA", "ATLANTIC", "STORM", "SEVERE_STORM", "GLASSY"):
            for h, deg in (("BOW", 45.0), ("BEAM", 90.0)):
                rows = S.sines(P.turned(tid, deg))
                m, z = solve(rows, *P.REF, g, c)
                line[f"{tid}_{h}"] = (round(V.measure(m, 600, 0.05)["roll"] * g["roll"], 1), round(z, 3))
        out[str(c)] = line
        print(c, line)
    with open(os.path.join(HERE, "..", "results", "roll_damping.json"), "w") as f:
        json.dump(out, f, indent=1)


if __name__ == "__main__":
    main()
