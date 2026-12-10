"""T: how many keys a travelling vessel needs (no Blender). A 124 m ship, North Sea, 10 kn, 90° turn; 60 s and 10 min
at 25 fps; per-frame keys vs keys thinned to 1 mm / 0.01°, and how far straight lines between keys stray at half frames
(motion blur samples between frames) against the motion worked out at 50 fps.
~/venv/bin/python tasks/0597/travel/measure_keys.py -> results/keys.json"""
import json, math, os
import numpy as np
from common import rows, psi_of, RESULTS, MACHINE, timed
import track as TR, travel, keys as K

R = rows("NORTH_SEA")
out = {"machine": MACHINE, "tolerance": "1 mm (places, heave), 0.01° (roll, pitch, heading)", "runs": {}}
for secs in (60.0, 600.0):
    for name, kind in (("turn 90° at 10 kn", "turn"), ("straight 10 kn, head sea", "straight"),
                       ("lying still (DP)", "still")):
        def make(fps):
            if kind == "turn":
                tr = TR.turn(10 * TR.KNOT, psi_of(0.0), psi_of(90.0), math.radians(1.0), 10.0, secs, fps)
            elif kind == "straight":
                tr = TR.straight(10 * TR.KNOT, psi_of(0.0), secs, fps)
            else:
                tr = TR.straight(0.0, psi_of(45.0), secs, fps)
            n = int(round(secs * fps)) + 1
            return TR.Track(*(getattr(tr, f)[:n] for f in ("t", "x", "y", "psi", "u", "v", "r")))
        tr, tr2 = make(25.0), make(50.0)
        info = {}
        h, r, p = travel.motion(R, tr, 124, 28, info=info)
        h2, r2, p2 = travel.motion(R, tr2, 124, 28, zeta=info["zeta"])
        ch, ch2 = K.channels(tr, h, r, p), K.channels(tr2, h2, r2, p2)
        res = {"frames": len(tr.t), "per_frame_keys_total": 6 * len(tr.t), "channels": {}}
        total = 0
        for c in ch:
            idx = K.thin(tr.t, ch[c], K.TOL[c])
            total += len(idx)
            half = tr2.t[1::2]                                 # the half frames
            exact = ch2[c][1::2]
            lin_thin = np.interp(half, tr.t[idx], ch[c][idx])
            lin_all = np.interp(half, tr.t, ch[c])
            unit = 1000.0 if c.startswith("loc") else 180 / math.pi
            res["channels"][c] = {"kept": int(len(idx)),
                                  "half_frame_error_thinned": round(float(np.max(np.abs(lin_thin - exact))) * unit, 4),
                                  "half_frame_error_every_frame": round(float(np.max(np.abs(lin_all - exact))) * unit, 4),
                                  "unit": "mm" if c.startswith("loc") else "deg"}
        res["thinned_keys_total"] = total
        res["thin_time_s"] = round(timed(lambda: [K.thin(tr.t, ch[c], K.TOL[c]) for c in ch], 3), 3)
        out["runs"][f"{secs:.0f} s, {name}"] = res
        print(secs, name, total, 6 * len(tr.t), {c: v["kept"] for c, v in res["channels"].items()})
json.dump(out, open(os.path.join(RESULTS, "keys.json"), "w"), indent=1)
