"""Independent check, floaters claims (g) energy in a regular wave and (h) why the wave-only drift is ~9x Stokes.

Regular waves (one row, no crest push, deep water, running +x), the 20 ft container with 10 t beam on. Per variant:
heave and roll amplitude per minute over 10 minutes (does it grow?), the mean drift speed over minutes 2-10, and the
mean horizontal force that drift needs. Variants switch ONE force term off (by changing the body's numbers or by
wrapping floaters2.forces – floaters2.py itself is not edited).
usage: check_floaters_gh.py regular [periods…] | irregular [variant numbers 0…6]
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "floaters"))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))
import floaters2 as F  # noqa: E402
from fresing_render.core import sea as S, sea_types as T  # noqa: E402

LOADED = dict(size=(6.06, 2.44, 2.59), mass=12300.0, cg_z=-0.645)
PALLET = dict(size=(1.2, 0.8, 0.144), mass=25.0)
_forces = F.forces
FIX = "FIX TRIED: + displaced water x the water's up-down acceleration (pressure falls off with depth)"


def variant(name, spec):
    """(bodies, damping, restore) of one variant."""
    b = F.make_bodies([spec])
    F.forces = _forces
    damping = "new"
    if name == "no heave damping":
        b.bh[:] = 0.0
    elif name == "no roll/pitch damping":
        b.b1[:] = 0.0
        b.b2[:] = 0.0
    elif name == "no heave + no roll/pitch damping":
        damping = "none"
    elif name == "no patch drag":
        b.cd[:] = 0.0
    elif name == "no added-mass push by the water's acceleration":
        def f2(*a, **k):
            out = list(_forces(*a, **k))
            out[6] = np.zeros_like(out[6])
            return tuple(out)
        F.forces = f2
    elif name == "nothing that takes energy (no damping, no drag)":
        b.cd[:] = 0.0
        damping = "none"
    elif name == "FIX TRIED: + displaced water x the water's up-down acceleration (pressure falls off with depth)":
        # floaters2 takes the pressure as rho g (eta - z) all the way down. Under a wave it falls off with depth; to
        # first order that is one more up-down force: (displaced water's mass) x (the water's own up-down acceleration)
        def f3(*a, **k):
            out = list(_forces(*a, **k))
            Fv = out[0].copy()
            Fv[:, 2] += F.RHO * out[2] * out[6][:, 2]
            out[0] = Fv
            return tuple(out)
        F.forces = f3
    return b, damping


def one(drawn, spec, name, seconds=600.0, yaw=math.pi / 2, mode="plain"):
    b, damping = variant(name, spec)
    w = F.Water(drawn, mode, stokes=False)
    s = F.start_state(b, np.zeros((1, 2)), yaw=np.array([yaw]), water=w)
    P, R, s = F.run(b, s, w, seconds, damping=damping, with_hits=False)
    F.forces = _forces
    roll = np.degrees(F.euler_of(R[:, 0])[0])
    z = P[:, 0, 2]
    per_min = lambda v: [round(float(np.ptp(v[i * 1800:(i + 1) * 1800]) / 2), 3) for i in range(int(seconds // 60))]
    i0 = 120 * 30
    drift = (P[-1, 0, :2] - P[i0, 0, :2]) / (seconds - 120.0)
    # the last-4-minutes drift too: has it settled?
    drift2 = (P[-1, 0, :2] - P[-7200, 0, :2]) / 240.0
    sx, sy, sz = spec["size"]
    draught = spec["mass"] / (F.RHO * sx * sy)
    yaw_end = float(np.degrees(F.euler_of(R[-1:, 0])[2][0]))
    return {"heave_amp_per_min_m": per_min(z), "roll_amp_per_min_deg": per_min(roll),
            "drift_m_s": [round(float(drift[0]), 4), round(float(drift[1]), 4)],
            "drift_last_4_min_m_s": round(float(drift2[0]), 4), "yaw_end_deg": round(yaw_end, 1),
            "finite": bool(np.isfinite(P).all()),
            # the drag a steady drift of that speed meets, beam on: 0.5 rho Cd (length x draught) U^2
            "force_for_that_drift_N": round(0.5 * F.RHO * float(b.cd[0]) * sx * draught * float(drift[0]) ** 2, 1)}


def regular():
    out = {}
    names = ["all terms", "no heave damping", "no roll/pitch damping", "no heave + no roll/pitch damping",
             "no patch drag", "no added-mass push by the water's acceleration",
             "nothing that takes energy (no damping, no drag)", FIX]
    which = sys.argv[2:] or ["2.55", "3.0", "3.96", "6.0", "9.0"]
    for T_w, amp in ((2.55, 0.05), (3.0, 0.07), (3.96, 0.12), (6.0, 0.5), (9.0, 1.0)):
        if str(T_w) not in which:
            continue
        om = 2 * math.pi / T_w
        k = om * om / F.G
        drawn = S.as_drawn([(amp, 1.0, 0.0, k, 0.3, om)])
        key = f"T {T_w} s, amplitude {amp} m (steepness ak {amp * k:.3f})"
        out[key] = {"stokes_surface_drift_m_s": round(amp * amp * om * k, 4),
                    "limit_total_reflection_N (rho g a^2 L / 2, L = 6.06 m)": round(0.5 * F.RHO * F.G * amp * amp * 6.06, 1),
                    "limit_point_absorber_heave_N (rho g a^2 / 4k)": round(F.RHO * F.G * amp * amp / (4 * k), 1)}
        for name in names:
            if name not in ("all terms", FIX) and T_w not in (2.55, 3.96, 6.0):
                continue
            out[key][name] = one(drawn, LOADED, name)
            print(key, "|", name, json.dumps(out[key][name]), flush=True)
    json.dump(out, open(os.path.join(HERE, "out_floaters_gh_regular_%s.json" % "_".join(which)), "w"), indent=1)


def irregular():
    out = {}
    from dataclasses import replace
    spec = replace(T.type_spec("NORTH_SEA"), current=(0.0, 0.0))
    drawn = S.drawn(spec)
    names = ["all terms", "no heave damping", "no roll/pitch damping", "no heave + no roll/pitch damping",
             "no added-mass push by the water's acceleration", FIX, "long"]
    pick = [names[int(i)] for i in sys.argv[2:]] or names
    for name in pick:
        if name == "long":
            continue
        out[name] = one(drawn, LOADED, name, yaw=0.0, mode="body")       # as drift.py: yaw 0, mode "body"
        print(name, json.dumps(out[name]), flush=True)
    tag = "_".join(sys.argv[2:]) or "all"
    if "long" not in pick:
        json.dump(out, open(os.path.join(HERE, "out_floaters_gh_irregular_%s.json" % tag), "w"), indent=1)
        return
    # the same sea with its short rows (period < 4.5 s) taken out: is the drift made by the short waves?
    rows = [r for r in drawn.rows if 2 * math.pi / S.row_omega(r) >= 4.5]
    long = S.as_drawn(rows, lam=drawn.lam, depth=drawn.depth)
    hs_long = 4 * math.sqrt(sum(0.5 * r[0] ** 2 for r in rows))
    out["all terms, only the rows of 4.5 s and longer"] = one(long, LOADED, "all terms", yaw=0.0, mode="body")
    out["all terms, only the rows of 4.5 s and longer"]["hs_m"] = hs_long
    out["all terms, only the rows of 4.5 s and longer"]["rows"] = len(rows)
    print(json.dumps(out["all terms, only the rows of 4.5 s and longer"]), flush=True)
    json.dump(out, open(os.path.join(HERE, "out_floaters_gh_irregular_%s.json" % tag), "w"), indent=1)


if __name__ == "__main__":
    {"regular": regular, "irregular": irregular}[sys.argv[1]]()
