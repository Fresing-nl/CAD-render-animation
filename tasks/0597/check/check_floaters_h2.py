"""Independent check, floaters claim (h), part 2: WHICH force pushes the container along a regular wave?

My own step loop round floaters2.step: before every step the forces are read three ways (all, without the patches'
water drag, and the added-mass push) so the mean horizontal force of each term over the last 5 minutes is known, and
the power each damper takes (heave damper, roll damper, patch drag). A wave gives a body that takes power P from it a
push of P / c (c = the wave's speed) – the check: is (mean pressure push) x c = the power taken?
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
from fresing_render.core import sea as S  # noqa: E402

LOADED = dict(size=(6.06, 2.44, 2.59), mass=12300.0, cg_z=-0.645)
out = {}
for T_w, amp in ((6.0, 0.5), (3.96, 0.12), (2.55, 0.05)):
    om = 2 * math.pi / T_w
    k = om * om / F.G
    c = om / k
    w = F.Water(S.as_drawn([(amp, 1.0, 0.0, k, 0.3, om)]), "plain", stokes=False)
    b = F.make_bodies([LOADED])
    b0 = F.make_bodies([LOADED])
    b0.cd[:] = 0.0
    b0.cd_air[:] = 0.0
    s = F.start_state(b, np.zeros((1, 2)), yaw=np.array([math.pi / 2]), water=w)
    dt, t = 1 / 60, 0.0
    acc = {k_: 0.0 for k_ in ("Fx_all", "Fx_pressure", "Fx_drag", "Fx_push", "P_heave_damper", "P_roll_damper",
                              "P_drag", "n", "vx")}
    steps = int(600 / dt)
    for i in range(steps):
        Fa, Mb, v_wet, share, w_water, turn_b, ac = F.forces(b, s, w, t)
        Fp = F.forces(b0, s, w, t)[0]
        s2, info = F.step(b, s, w, t, dt, damping="new")
        if i >= steps // 2:
            push = F.CA_SIDE * F.RHO * v_wet[0] * ac[0, 0]
            m_up = b.mass[0] + F.CA_HEAVE * F.RHO * v_wet[0]
            # the heave damper: force -bh share (vz - w_water) on the new speed; power it takes = bh share (vz - w)^2
            vz = s2.vel[0, 2]
            rel = s2.wb[0, :2] - turn_b[0, :2]
            cc = (b.b1[0] + b.b2[0] * np.abs(rel)) * share[0]
            acc["Fx_all"] += Fa[0, 0]
            acc["Fx_pressure"] += Fp[0, 0]
            acc["Fx_drag"] += Fa[0, 0] - Fp[0, 0]
            acc["Fx_push"] += push
            acc["P_heave_damper"] += b.bh[0] * share[0] * (vz - w_water[0]) ** 2
            acc["P_roll_damper"] += float((cc * rel * rel).sum())
            # the patches' drag: the power it takes = - (drag force) . (body velocity - water velocity); here the simpler
            # bound: force difference dotted with the body's own velocity (work done ON the body by the drag, negative)
            acc["P_drag"] += -float(((Fa[0] - Fp[0]) * s.vel[0]).sum())
            acc["vx"] += s.vel[0, 0]
            acc["n"] += 1
        s = s2
        t = (i + 1) * dt
    n = acc.pop("n")
    r = {k_: v / n for k_, v in acc.items()}
    r["wave_speed_c_m_s"] = c
    r["pressure_push_x_c_W"] = r["Fx_pressure"] * c
    r["power_taken_by_dampers_W"] = r["P_heave_damper"] + r["P_roll_damper"]
    r["limit_total_reflection_N"] = 0.5 * F.RHO * F.G * amp * amp * 6.06
    r["limit_point_absorber_N"] = F.RHO * F.G * amp * amp / (4 * k)
    r["stokes_m_s"] = amp * amp * om * k
    out[f"T {T_w} s a {amp} m"] = {k_: round(float(v), 4) for k_, v in r.items()}
    print(f"T {T_w} s a {amp} m", json.dumps(out[f"T {T_w} s a {amp} m"], indent=1), flush=True)
json.dump(out, open(os.path.join(HERE, "out_floaters_h2.json"), "w"), indent=1)
