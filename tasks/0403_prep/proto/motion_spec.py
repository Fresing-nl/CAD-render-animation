"""Prep 0403 – prototype (throw-away): vessel motion from a Spec's rows, ω per row, one fixed set of hull gains.

Run from the repository root:  ~/venv/bin/python tasks/0403_prep/proto/motion_spec.py
Writes tasks/0403_prep/results/motion_types.json and prints a table.

The idea: ``core/vessel_motion.raw`` is already a linear response (heave = the sea averaged over the hull, pitch / roll
= the best-fit plane's slopes through damped oscillators). Today each sea state is *scaled* to its table. The
scale factors of today's two tables on the 124 m reference hull are nearly the same (roll 0.63 / 0.50, pitch
0.64 / 0.47, heave 0.97 / 0.89): one fixed set of gains (Rough's) gives both tables back within their ranges. So for
a Spec the motion is raw(rows) x the fixed gains – no table, no added swell: it grows with Hs, follows Tp and the
heading by itself.
"""
from __future__ import annotations

import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..", "..")))

import numpy as np  # noqa: E402

from fresing_render.core import sea as S  # noqa: E402
from fresing_render.core import sea_types as T  # noqa: E402
from fresing_render.core import vessel_motion as V  # noqa: E402

REF = (124.0, 28.0)


def raw_rows(rows, length, beam, centre=(0.0, 0.0), roll_period=11.0, roll_damping=V.ROLL_DAMPING):
    """``V.raw`` for Spec rows: each row's own omega (depth + current: the frequency seen at the hull)."""
    L, B = max(length, 1.0) / 2, max(beam, 0.5) / 2
    heave, roll, pitch = V.Channel(), V.Channel(), V.Channel()
    cx, cy = centre
    for r in rows:
        amp, dx, dy, k, ph = r[:5]
        w = S.row_omega(r)
        kx, ky = k * dx, k * dy
        phi = kx * cx + ky * cy + ph
        sx, sy = float(V._sinc(kx * L)), float(V._sinc(ky * B))
        heave.terms.append((amp * sx * sy, w, phi))
        slope_x = amp * kx * float(V._slope_fit(kx * L)) * sy
        slope_y = amp * ky * float(V._slope_fit(ky * B)) * sx
        gp, lp = V.oscillator(w, V.PITCH_PERIOD, V.PITCH_DAMPING)
        pitch.terms.append((-slope_x * gp, w, phi + math.pi / 2 + lp))
        g, lag = V.oscillator(w, roll_period, roll_damping)
        roll.terms.append((slope_y * g, w, phi + math.pi / 2 + lag))
    return V.Motion(heave, roll, pitch)


def gains(length=REF[0], beam=REF[1], state="ROUGH"):
    """Today's scale factors of one table on the reference hull at the reference heading (the fixed gains)."""
    own = V.waves_from_tuples(S.of_state(state))
    return V.scales(state, own, length, beam)


def scaled(m, g):
    return V.Motion(m.heave.scaled(g["heave"]), m.roll.scaled(g["roll"]), m.pitch.scaled(g["pitch"]))


def turned(spec, from_deg):
    """The Spec with "Waves from" set (the swells turn with it, as the panel does)."""
    v = T.type_values(spec)
    v["from_deg"] = from_deg
    return T.spec_of(v, T.colours_of(spec))


def main():
    g = gains()
    out = {"gains": g, "types": {}}
    print("fixed gains (Rough, 124 m, Bow quarter):", {k: round(v, 3) for k, v in g.items()})
    for st in ("CALM", "ROUGH"):
        own = S.of_state(st)
        sw = [w.as_tuple() for w in V.swell(st, "BOW")]
        m = V.measure(scaled(V.raw(V.waves_from_tuples(own + sw), *REF), g), 600, 0.05)
        print(f"legacy {st:6s} fixed gains: roll {m['roll']:.2f} pitch {m['pitch']:.2f} heave {m['heave']:.2f}"
              f"   table {V.TABLE[st]['roll']} {V.TABLE[st]['pitch']} {V.TABLE[st]['heave']}")
    head = ("HEAD", 0.0), ("BOW", 45.0), ("BEAM", 90.0)
    print(f"{'type':22s} {'Hs':>5s} {'Tp':>5s} | " + " | ".join(f"{h:4s} roll pitch heave" for h, _ in head)
          + " | 64 m BOW")
    for tid in T.ORDER:
        sp0 = T.type_spec(tid)
        row = {"hs": S.hs_total(sp0), "tp": sp0.tp}
        cells = []
        for h, deg in head:
            sp = turned(tid, deg)
            rows = S.sines(sp)
            m = V.measure(scaled(raw_rows(rows, *REF), g), 600, 0.05)
            row[h] = {k: round(m[k], 3) for k in m}
            cells.append(f"     {m['roll']:4.1f} {m['pitch']:5.2f} {m['heave']:5.2f}")
        m64 = V.measure(scaled(raw_rows(S.sines(turned(tid, 45.0)), 64.0, 16.0), g), 600, 0.05)
        row["BOW_64"] = {k: round(m64[k], 3) for k in m64}
        out["types"][tid] = row
        print(f"{T.TYPES[tid].title[:22]:22s} {row['hs']:5.2f} {row['tp']:5.1f} |" + " |".join(cells)
              + f" | {m64['roll']:4.1f} {m64['pitch']:4.2f} {m64['heave']:4.2f}")
    path = os.path.join(HERE, "..", "results", "motion_types.json")
    with open(path, "w") as f:
        json.dump(out, f, indent=1)


if __name__ == "__main__":
    main()
