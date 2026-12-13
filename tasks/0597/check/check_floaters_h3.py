"""Independent check, floaters claim (h), part 3: the mean wave push on a HELD container, term by term.

The container (10 t, as drift.py: heading 0, water read in mode "body", North Sea type without its current, no wind,
no Stokes term) is held by a soft spring in x and y (natural period 60 s – far from the waves' periods), so it does
not drift away: spring stiffness x mean offset over minutes 3-10 = the mean push of the waves. Variants switch terms
off. A push of F newtons lets the free container drift at about sqrt(2 F / (rho Cd A)).
"""
import json
import math
import os
import sys
from dataclasses import replace

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "floaters"))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))
import floaters2 as F  # noqa: E402
from fresing_render.core import sea as S, sea_types as T  # noqa: E402

LOADED = dict(size=(6.06, 2.44, 2.59), mass=12300.0, cg_z=-0.645)
spec = replace(T.type_spec("NORTH_SEA"), current=(0.0, 0.0))
print("North Sea type:", spec)
drawn = S.drawn(spec)
rows = np.array([tuple(r) for r in drawn.rows])
om = np.array([S.row_omega(r) for r in drawn.rows])
# what the sea itself says: Stokes drift at the surface, and the rows' mean direction weighted by a^2 omega k
st = (rows[:, 0] ** 2 * om * rows[:, 3])
print("Stokes drift at the surface m/s:", float((st * rows[:, 1]).sum()), float((st * rows[:, 2]).sum()))
_forces = F.forces
out = {"stokes_surface_m_s": [float((st * rows[:, 1]).sum()), float((st * rows[:, 2]).sum())]}
names = sys.argv[1:] or ["all", "no_drag", "no_drag_no_dampers", "drag_only_sideways", "fix"]
for name in names:
    b = F.make_bodies([LOADED])
    damping = "new"
    F.forces = _forces
    if name in ("no_drag", "no_drag_no_dampers"):
        b.cd[:] = 0.0
    if name in ("no_drag_no_dampers", "no_dampers"):
        b.b1[:] = 0.0
        b.b2[:] = 0.0
        b.bh[:] = 0.0
    if name == "fix":
        def f3(*a, **k):
            o = list(_forces(*a, **k))
            Fv = o[0].copy()
            Fv[:, 2] += F.RHO * o[2] * o[6][:, 2]
            o[0] = Fv
            return tuple(o)
        F.forces = f3
    dr = drawn
    if name in ("long_rows", "short_rows"):          # only the rows of 4.5 s and longer / shorter than 4.5 s
        keep = [r for r in drawn.rows if (2 * math.pi / S.row_omega(r) >= 4.5) == (name == "long_rows")]
        dr = S.as_drawn(keep, lam=drawn.lam, depth=drawn.depth)
        ra = np.array([tuple(r) for r in keep])
        print(name, "rows", len(keep), "Hs %.2f m" % (4 * math.sqrt((0.5 * ra[:, 0] ** 2).sum())),
              "mean direction of a^2 k (deg): %.1f" % math.degrees(math.atan2((ra[:, 0] ** 2 * ra[:, 3] * ra[:, 2]).sum(),
                                                                             (ra[:, 0] ** 2 * ra[:, 3] * ra[:, 1]).sum())))
    w = F.Water(dr, "body", stokes=False)
    s = F.start_state(b, np.zeros((1, 2)), water=w)
    m = b.mass[0] * 1.5
    kspring = m * (2 * math.pi / 60.0) ** 2
    dt, t = 1 / 60, 0.0
    steps = int(600 / dt)
    xs = np.empty((steps, 2))
    for i in range(steps):
        s, info = F.step(b, s, w, t, dt, damping=damping)
        s.vel[:, :2] -= dt * (kspring * s.pos[:, :2] + 0.3 * 2 * math.sqrt(kspring * m) * s.vel[:, :2] * 0.0) / m
        t = (i + 1) * dt
        xs[i] = s.pos[0, :2]
    F.forces = _forces
    mean = xs[steps * 3 // 10:].mean(0)
    Fm = kspring * mean
    sx, sy, sz = LOADED["size"]
    draught = LOADED["mass"] / (F.RHO * sx * sy)
    out[name] = {"mean_offset_m": mean.tolist(), "mean_push_N": Fm.tolist(), "push_N": float(np.hypot(*Fm)),
                 "push_direction_deg": float(np.degrees(np.arctan2(Fm[1], Fm[0]))),
                 "offset_range_m": [float(xs[:, 0].min()), float(xs[:, 0].max())],
                 "free_drift_that_push_gives_m_s (beam on / end on)": [
                     float(math.sqrt(2 * np.hypot(*Fm) / (F.RHO * 1.0 * sx * draught))),
                     float(math.sqrt(2 * np.hypot(*Fm) / (F.RHO * 1.0 * sy * draught)))]}
    print(name, json.dumps(out[name]), flush=True)
json.dump(out, open(os.path.join(HERE, "out_floaters_h3_%s.json" % "_".join(names)), "w"), indent=1)
