"""Wave drift without current or wind (round 2): is it near what real waves give?

Two ways, as the independent checker measured them (tasks/0597/check/check_floaters_gh.py and _h3.py, same set-ups,
re-done here so their output stays in this folder):

* ``regular <T:a> ...`` – one regular wave (period T s, amplitude a m, deep water), the loaded container beam on, free
  (drift speed after the first 60 s) and held by a soft spring of 60 s period (the mean pull = the mean drift
  force); the pallet and the buoy free. Yardsticks: the Stokes surface drift a^2 omega k (m/s) and a wall that
  reflects the whole wave, rho g a^2 L / 2 (N).
* ``northsea`` – the North Sea type with its current and wind taken away: the container held (mean push) and the
  container, pallet and buoy free for 10 minutes (drift speed after the first 2 minutes).

``variant=<name>``: ``all`` (the solver as it is), ``nodrag`` (no patch drag). Writes results/drift_check_<what>.json
(merged with what is there). Run one piece at a time (each <= 3 min on one core).
"""

import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))
import floaters2 as F  # noqa: E402
from fresing_render.core import sea as S, sea_types as T  # noqa: E402

LOADED = dict(size=(6.06, 2.44, 2.59), mass=12300.0, cg_z=-0.645)
PALLET = dict(size=(1.2, 0.8, 0.144), mass=25.0)
BUOY = dict(size=(1.6, 1.6, 2.2), mass=900.0, cg_z=-0.7, cd=0.8)
OUT = os.path.join(HERE, "results")


def bodies(spec, variant):
    b = F.make_bodies([spec], n=int(os.environ.get("FR_PATCHES", "3")))
    if variant == "nodrag":
        b.cd[:] = 0.0
    if variant == "nodampers":
        b.b1[:] = 0.0
        b.b2[:] = 0.0
        b.bh[:] = 0.0
    if variant == "absdamp":                  # roll / pitch / heave damping against the body's own motion (not the water's)
        if not getattr(F, "_orig_forces", None):
            F._orig_forces = F.forces

            def f(*a, **k):
                o = list(F._orig_forces(*a, **k))
                o[4] = np.zeros_like(o[4])
                o[5] = np.zeros_like(o[5])
                return tuple(o)
            F.forces = f
    if variant == "heave2":
        b.bh[:] *= 2.0
    return b


def free(w, spec, seconds, yaw, variant, skip):
    b = bodies(spec, variant)
    s = F.start_state(b, np.zeros((1, 2)), yaw=np.array([yaw]), water=w)
    P, R, s = F.run(b, s, w, seconds, with_hits=False)
    i0 = int(skip * 30)
    d = (P[-1, 0, :2] - P[i0, 0, :2]) / (seconds - skip)
    z = P[:, 0, 2]
    roll = np.degrees(F.euler_of(R[:, 0])[0])
    yaw_end = float(np.degrees(F.euler_of(R[-1:, 0])[2][0]))
    return {"drift_m_s": [round(float(d[0]), 4), round(float(d[1]), 4)], "speed_m_s": round(float(np.hypot(*d)), 4),
            "heave_amp_last_min_m": round(float(np.ptp(z[-1800:]) / 2), 4),
            "roll_amp_last_min_deg": round(float(np.ptp(roll[-1800:]) / 2), 2), "heading_end_deg": round(yaw_end, 1)}


def held(w, spec, seconds, yaw, variant):
    """Mean push (N) on a body held by a soft spring of 60 s period (the checker's set-up)."""
    b = bodies(spec, variant)
    s = F.start_state(b, np.zeros((1, 2)), yaw=np.array([yaw]), water=w)
    m = b.mass[0] * 1.5
    ks = m * (2 * math.pi / 60.0) ** 2
    dt, t = 1 / 60, 0.0
    n = int(seconds / dt)
    xs = np.empty((n, 2))
    for i in range(n):
        s, _ = F.step(b, s, w, t, dt)
        s.vel[:, :2] -= dt * ks * s.pos[:, :2] / m
        t = (i + 1) * dt
        xs[i] = s.pos[0, :2]
    mean = xs[n * 3 // 10:].mean(0)
    Fm = ks * mean
    return {"mean_push_N": [round(float(Fm[0]), 1), round(float(Fm[1]), 1)], "push_N": round(float(np.hypot(*Fm)), 1)}


def save(name, data):
    p = os.path.join(OUT, "drift_check_%s.json" % name)
    old = json.load(open(p)) if os.path.exists(p) else {}
    old.update(data)
    json.dump(old, open(p, "w"), indent=1)


def regular(args, variant):
    out = {}
    for a in args:
        T_w, amp = (float(v) for v in a.split(":"))
        om = 2 * math.pi / T_w
        k = om * om / F.G
        w = F.Water(S.as_drawn([(amp, 1.0, 0.0, k, 0.3, om)]), "plain")
        key = "%s | T %.2f s, a %.2f m" % (variant, T_w, amp)
        r = {"stokes_surface_m_s": round(amp * amp * om * k, 4),
             "wall_limit_N (rho g a^2 L/2, L 6.06 m)": round(0.5 * F.RHO * F.G * amp * amp * 6.06, 1),
             "container_free_beam_on": free(w, LOADED, 420.0, math.pi / 2, variant, 60.0),
             "container_held_beam_on": held(w, LOADED, 420.0, math.pi / 2, variant),
             "pallet_free": free(w, PALLET, 300.0, 0.0, variant, 60.0),
             "buoy_free": free(w, BUOY, 300.0, 0.0, variant, 60.0)}
        print(key, json.dumps(r), flush=True)
        out[key] = r
    save("regular", out)


def northsea(variant, which):
    spec = T.type_spec("NORTH_SEA")
    spec = spec.__class__(**{**spec.__dict__, "current": (0.0, 0.0)})
    drawn = S.drawn(spec)
    if variant.startswith(("long", "short")):          # only the rows longer / shorter than the period named
        cut = float(variant.lstrip("longshort"))
        keep = [r for r in drawn.rows if (2 * math.pi / S.row_omega(r) >= cut) == variant.startswith("long")]
        drawn = S.as_drawn(keep, lam=drawn.lam, depth=drawn.depth)
    w = F.Water(drawn, "body")
    rows = np.array([tuple(r) for r in drawn.rows])
    om = np.array([S.row_omega(r) for r in drawn.rows])
    st = rows[:, 0] ** 2 * om * rows[:, 3]
    out = {"stokes_surface_m_s": round(float(np.hypot((st * rows[:, 1]).sum(), (st * rows[:, 2]).sum())), 4)}
    if "held" in which:
        out["container_held_heading_0"] = held(w, LOADED, 600.0, 0.0, variant)
    for name, spec_b in (("container", LOADED), ("pallet", PALLET), ("buoy", BUOY)):
        if name in which:
            out[name + "_free"] = free(w, spec_b, 600.0, 0.0, variant, 120.0)
    print(variant, json.dumps(out), flush=True)
    save("northsea", {variant + " | " + ",".join(which): out})


if __name__ == "__main__":
    args = sys.argv[1:]
    variant = "all"
    for a in list(args):
        if a.startswith("variant="):
            variant = a.split("=")[1]
            args.remove(a)
    if args[0] == "regular":
        regular(args[1:], variant)
    else:
        northsea(variant, args[1:] or ["held", "container", "pallet", "buoy"])
