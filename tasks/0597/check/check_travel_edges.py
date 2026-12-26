"""Independent check of tasks/0597/travel: edge cases of travel.motion (crash / NaN / silent wrong answer)."""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "travel"))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))
import track as TR  # noqa: E402
import travel  # noqa: E402
from fresing_render.core import sea as S, sea_types as T  # noqa: E402

KN = 1852.0 / 3600.0
v = T.type_values("NORTH_SEA")
rows = S.sines(T.spec_of(v))
out = {}


def attempt(name, fn):
    try:
        r = fn()
        out[name] = r
    except Exception as e:                                               # noqa: BLE001
        out[name] = "ERROR " + type(e).__name__ + ": " + str(e)[:160]
    print(name, "->", json.dumps(out[name], default=float)[:400], flush=True)


def stats(h, r, p):
    return {"finite": bool(np.isfinite(h).all() and np.isfinite(r).all() and np.isfinite(p).all()),
            "peaks": [float(np.abs(h).max()), float(np.degrees(np.abs(r).max())), float(np.degrees(np.abs(p).max()))]}


for z in ("sea", "sliding", "run"):
    attempt(f"no rows (a flat sea), zeta {z}", lambda z=z: stats(*travel.motion([], TR.straight(5.0, 0.3, 20.0), 124, 28, zeta=z)))
attempt("one frame only", lambda: stats(*travel.motion(rows, TR.straight(5.0, 0.3, 0.0), 124, 28)))
attempt("two frames", lambda: stats(*travel.motion(rows, TR.straight(5.0, 0.3, 0.04), 124, 28)))
attempt("1 s clip, sea zeta", lambda: stats(*travel.motion(rows, TR.straight(5.0, 0.3, 1.0), 124, 28)))
attempt("tiny hull 1 x 0.3 m", lambda: stats(*travel.motion(rows, TR.straight(5.0, 0.3, 60.0), 1.0, 0.3)))
attempt("60 kn", lambda: stats(*travel.motion(rows, TR.straight(60 * KN, 0.0, 60.0), 124, 28)))


def uneven():
    # the same straight run sampled at uneven times: every second frame dropped in the second half
    tr = TR.straight(6.0, 2.5, 120.0, 25.0)
    keep = np.concatenate([np.arange(0, 1500), np.arange(1500, 3001, 2)])
    tu = TR.Track(*(getattr(tr, f)[keep] for f in ("t", "x", "y", "psi", "u", "v", "r")))
    h, r, p = travel.motion(rows, tr, 124, 28, zeta=0.06)
    hu, ru, pu = travel.motion(rows, tu, 124, 28, zeta=0.06)
    return {"note": "motion() takes the step from the first two frames only",
            "roll_diff_deg_first_half": float(np.degrees(np.abs(ru[:1500] - r[:1500]).max())),
            "roll_diff_deg_second_half(uneven)": float(np.degrees(np.abs(ru[1500:] - r[keep[1500:]]).max())),
            "pitch_diff_deg_second_half(uneven)": float(np.degrees(np.abs(pu[1500:] - p[keep[1500:]]).max())),
            "roll_peak_deg": float(np.degrees(np.abs(r).max())), "pitch_peak_deg": float(np.degrees(np.abs(p).max()))}


attempt("uneven frame times", uneven)


def clip_start():
    # the same run, but the clip starts 40 s later: the motion at the same moments must not depend on where it starts
    a = TR.straight(6.0, 2.5, 160.0, 25.0)
    b = TR.Track(*(getattr(a, f)[1000:] for f in ("t", "x", "y", "psi", "u", "v", "r")))
    ha, ra, pa = travel.motion(rows, a, 124, 28)
    hb, rb, pb = travel.motion(rows, b, 124, 28)
    return {"heave_mm": float(np.abs(ha[1000:] - hb).max() * 1000), "roll_deg": float(np.degrees(np.abs(ra[1000:] - rb).max())),
            "pitch_deg": float(np.degrees(np.abs(pa[1000:] - pb).max())), "roll_peak_deg": float(np.degrees(np.abs(ra).max()))}


attempt("straight clip starting 40 s later (same moments)", clip_start)


def clip_start_turn():
    a = TR.turn(10 * KN, 0.0, math.pi / 2, math.radians(1.5), 60.0, 120.0, 25.0)
    i0 = int(90 * 25)                                                 # the clip starts in the middle of the turn
    b = TR.Track(*(getattr(a, f)[i0:] for f in ("t", "x", "y", "psi", "u", "v", "r")))
    res = {}
    for z in ("sea", 0.06):
        ha, ra, pa = travel.motion(rows, a, 124, 28, zeta=z)
        hb, rb, pb = travel.motion(rows, b, 124, 28, zeta=z)
        d = np.degrees(np.abs(ra[i0:] - rb))
        dp = np.degrees(np.abs(pa[i0:] - pb))
        res[f"zeta {z}"] = {"roll_diff_deg_at_start": float(d[0]), "roll_diff_deg_max": float(d.max()),
                            "roll_diff_deg_after_60s": float(d[1500:].max()), "pitch_diff_deg_max": float(dp.max()),
                            "roll_peak_deg": float(np.degrees(np.abs(ra).max()))}
    return res


attempt("clip starting in the middle of a turn (same moments)", clip_start_turn)


def same_twice():
    tr = TR.turn(10 * KN, 0.3, 2.0, math.radians(2.0), 30.0, 60.0, 30.0)
    a = travel.motion(rows, tr, 124, 28)
    travel._STEP.clear()
    b = travel.motion(rows, tr, 124, 28)
    c = travel.motion(rows, tr, 124, 28, zeta="sliding")
    d = travel.motion(rows, tr, 124, 28, zeta="sliding")
    return {"sea_bit_identical": all(np.array_equal(x, y) for x, y in zip(a, b)),
            "sliding_bit_identical": all(np.array_equal(x, y) for x, y in zip(c, d))}


attempt("same inputs twice", same_twice)
json.dump(out, open(os.path.join(HERE, "out_travel_edges.json"), "w"), indent=1, default=float)
