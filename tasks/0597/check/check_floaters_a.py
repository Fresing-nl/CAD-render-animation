"""Independent check of tasks/0597/floaters/floaters2.py – claims (a) to (d). Run from the repository root:
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 taskset -c 1 ~/venv/bin/python tasks/0597/check/check_floaters_a.py
"""
import json
import math
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "floaters"))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))
import floaters2 as F  # noqa: E402
from fresing_render.core import sea as S, sea_types as T  # noqa: E402

OUT = {}
CONTAINER = dict(size=(6.06, 2.44, 2.59), mass=2300.0)
LOADED = dict(size=(6.06, 2.44, 2.59), mass=12300.0, cg_z=-0.645)
PALLET = dict(size=(1.2, 0.8, 0.144), mass=25.0)
PERSON = dict(size=(1.75, 0.45, 0.25), mass=85.0, cg_z=-0.03)
BUOY = dict(size=(1.6, 1.6, 2.2), mass=900.0, cg_z=-0.7)
KINDS = [CONTAINER, LOADED, PALLET, PERSON, BUOY]


def mix(n, spacing, seed):
    specs = [dict(KINDS[(i * 3 + 1) % 5], uid=1000 - i) for i in range(n)]       # ids NOT in batch order
    b = F.make_bodies(specs)
    r = np.random.default_rng(seed)
    xy = np.column_stack([np.arange(n) * spacing + r.uniform(-2, 2, n), r.uniform(-200, 200, n)])
    return b, xy, r.uniform(-3, 3, n), r.uniform(-0.2, 0.2, n)


# ---- (a) same inputs, same bits; and across a fresh Water object / a fresh process ---------------------------------
def claim_a():
    res = {}
    for mode in ("exact", "body", "plain"):
        b, xy, yaw, roll = mix(12, 4.0, 11)                 # close: they hit
        xy[:, 1] *= 0.01
        drawn = S.drawn(T.type_spec("STORM"))
        keys = []
        for rep in range(2):
            w = F.Water(drawn, mode, wind=(12.0, 3.0))      # a fresh Water each time
            s = F.start_state(b, xy, yaw=yaw, roll=roll, water=w)
            log = []
            P, R, s2 = F.run(b, s, w, 5.0, log=log)
            keys.append((P, R, len(log)))
        res[mode] = {"identical": bool(np.array_equal(keys[0][0], keys[1][0]) and np.array_equal(keys[0][1], keys[1][1])),
                     "hits": keys[0][2], "sum": float(keys[0][0].sum())}
    return res


# ---- (b) one alone = one among 99 others far away ------------------------------------------------------------------
def claim_b():
    res = {}
    for mode in ("exact", "body"):
        for label, tid in (("north_sea", "NORTH_SEA"), ("storm", "STORM")):
            n = 100
            b, xy, yaw, roll = mix(n, 60.0, 23)             # 60 m apart along x, +-200 m in y: no hits
            drawn = S.drawn(T.type_spec(tid))
            w = F.Water(drawn, mode, wind=(9.0, -2.0))
            t, x, y, psi = F.straight_track(-100.0, 300.0, 0.3, 8.0, 30.0)
            ves = [F.Vessel(F.hull_outline(32.0, 12.5), t, x, y, psi, 32.0)]
            s = F.start_state(b, xy, yaw=yaw, roll=roll, water=w)
            log = []
            P, R, _ = F.run(b, s.copy(), w, 6.0, vessels=ves, log=log)
            worst = 0.0
            same = True
            for idx in ([0], [17], [42], [63], [99], [3, 50], list(range(31, 38))):
                Pc, Rc, _ = F.run(b.take(idx), s.take(idx), w, 6.0, vessels=ves)
                same &= bool(np.array_equal(P[:, idx], Pc) and np.array_equal(R[:, idx], Rc))
                worst = max(worst, float(np.abs(P[:, idx] - Pc).max()), float(np.abs(R[:, idx] - Rc).max()))
            res[f"{mode}/{label}"] = {"bit_identical": same, "largest_difference": worst, "hits_in_batch": len(log),
                                      "moved_m_max": float(np.abs(P[-1] - P[0]).max())}
    return res


# ---- (c) momentum in floater <-> floater hits ------------------------------------------------------------------------
def claim_c():
    res = {}
    # 1. their definition: sum (m + added mass) v before and after ONE hits() call, a crowd of 80 thrown together
    r = np.random.default_rng(4)
    n = 80
    specs = [dict(KINDS[i % 5], uid=i) for i in range(n)]
    b = F.make_bodies(specs)
    xy = r.uniform(-14, 14, (n, 2))
    s = F.start_state(b, xy, yaw=r.uniform(-3, 3, n))
    s.vel[:, :2] = r.uniform(-2, 2, (n, 2))
    s.wb[:, 2] = r.uniform(-0.5, 0.5, n)
    m = b.mass + F.CA_SIDE * F.RHO * b.v_still
    log = []
    before = (m[:, None] * s.vel[:, :2]).sum(0)
    s2 = F.hits(b, s, 0.0, log=log)
    after = (m[:, None] * s2.vel[:, :2]).sum(0)
    scale = np.abs(m[:, None] * s.vel[:, :2]).sum()
    res["one_call_80_bodies"] = {"pair_hits": len(log), "relative_change": float(np.abs(after - before).max() / scale)}
    # 2. the plain momentum (mass x velocity, no added mass): is THAT kept? (a loaded container hits a pallet)
    b = F.make_bodies([dict(LOADED, uid=1), dict(PALLET, uid=2)])
    s = F.start_state(b, np.array([[0.0, 0.0], [3.5, 0.0]]))
    s.vel[:, 0] = [1.0, -1.0]
    s2 = F.hits(b, s, 0.0)
    pm0, pm1 = (b.mass * s.vel[:, 0]).sum(), (b.mass * s2.vel[:, 0]).sum()
    res["plain_mass_momentum"] = {"before": float(pm0), "after": float(pm1), "relative_change": float((pm1 - pm0) / abs(pm0))}
    # 3. over a whole run on flat water (drag and pressure act too): momentum with the step's own wet volume – how much
    # does each hits() call change sum(m_eff v)? (run() hands hits the step's v_wet)
    n = 30
    b = F.make_bodies([dict(KINDS[i % 5], uid=i) for i in range(n)])
    s = F.start_state(b, r.uniform(-12, 12, (n, 2)), yaw=r.uniform(-3, 3, n))
    s.vel[:, :2] = r.uniform(-1.5, 1.5, (n, 2))
    w = F.FlatWater()
    worst, nh, t = 0.0, 0, 0.0
    ang0 = None
    for k in range(600):
        s, info = F.step(b, s, w, t, 1 / 60)
        t += 1 / 60
        me = b.mass + F.CA_SIDE * F.RHO * info["v_wet"]
        p0 = (me[:, None] * s.vel[:, :2]).sum(0)
        log = []
        s = F.hits(b, s, t, v_wet=info["v_wet"], log=log)
        p1 = (me[:, None] * s.vel[:, :2]).sum(0)
        if log:
            nh += len(log)
            worst = max(worst, float(np.abs(p1 - p0).max() / np.abs(me[:, None] * s.vel[:, :2]).sum()))
    res["run_10s_30_bodies"] = {"pair_hits": nh, "largest_relative_change_in_a_hits_call": worst,
                                "finite": bool(np.isfinite(s.pos).all())}
    # 4. angular momentum about the origin of a two-body hit (z): L = sum m_eff (r x v) + Izz wz
    b = F.make_bodies([dict(LOADED, uid=1), dict(CONTAINER, uid=2)])
    s = F.start_state(b, np.array([[0.0, 0.0], [4.0, 1.9]]), yaw=np.array([0.3, 1.2]))
    s.vel[:, 0] = [1.0, -1.5]
    m = b.mass + F.CA_SIDE * F.RHO * b.v_still
    Izz = b.inertia[:, 2] * (1 + F.CA_TURN)

    def L(st):
        wz = np.einsum("ni,ni->n", st.R[:, 2, :], st.wb)
        return float((m * (st.pos[:, 0] * st.vel[:, 1] - st.pos[:, 1] * st.vel[:, 0])).sum() + (Izz * wz).sum())
    log = []
    s2 = F.hits(b, s, 0.0, log=log)
    # positions are pushed apart inside hits(): take L with the positions AFTER the push for both
    s1 = s2.copy()
    s1.vel, s1.wb = s.vel.copy(), s.wb.copy()
    res["angular_momentum_two_bodies"] = {"hits": len(log), "before": L(s1), "after": L(s2)}
    # 5. degenerate: two bodies at the very same place and heading
    b = F.make_bodies([dict(PALLET, uid=1), dict(PALLET, uid=2)])
    s = F.start_state(b, np.zeros((2, 2)))
    s.vel[:, 0] = [0.5, -0.5]
    s2 = F.hits(b, s, 0.0)
    res["same_place"] = {"finite": bool(np.isfinite(s2.pos).all() and np.isfinite(s2.vel).all()),
                         "pos": s2.pos[:, :2].tolist(), "vel": s2.vel[:, :2].tolist()}
    return res


# ---- (d) at rest on flat water; hydrostatic draught -------------------------------------------------------------------
def claim_d():
    res = {}
    extra = {"cube 1 m 500 kg": dict(size=(1.0, 1.0, 1.0), mass=500.0),
             "nearly sinking (97 % of its volume)": dict(size=(2.0, 1.0, 0.5), mass=0.97 * 1025.0),
             "top-heavy drum (GM < 0)": dict(size=(0.6, 0.6, 1.5), mass=300.0, cg_z=0.3),
             "plank on edge": dict(size=(3.0, 0.05, 0.3), mass=25.0)}
    kinds = {"container empty": CONTAINER, "container 10 t": LOADED, "pallet": PALLET, "person": PERSON, "buoy": BUOY}
    kinds.update(extra)
    for name, spec in kinds.items():
        b = F.make_bodies([spec])
        s = F.start_state(b, np.zeros((1, 2)))
        P, R, s2 = F.run(b, s.copy(), F.FlatWater(), 120.0, with_hits=False)
        Fz, Mb, v_wet, *_ = F.forces(b, s2, F.FlatWater(), 0.0)
        roll, pitch, yaw = (float(np.degrees(a[0])) for a in F.euler_of(s2.R))
        res[name] = {"moved_m_max": float(np.abs(P - s.pos[None]).max()),
                     "turned_max": float(np.abs(R - s.R[None]).max()),
                     "displaced_water_over_weight": float(F.RHO * v_wet[0] / b.mass[0]),
                     "end_speed_m_s": float(np.abs(s2.vel).max()), "end_roll_pitch_deg": [roll, pitch]}
        # dropped 0.3 m high, 25 degrees roll, 10 degrees pitch: where does it end after 3 minutes?
        s = F.start_state(b, np.zeros((1, 2)))
        s.R = F.rot_zyx(np.array([math.radians(25.0)]), np.array([math.radians(10.0)]), np.array([0.4]))
        s.pos[:, 2] += 0.3
        P, R, s2 = F.run(b, s, F.FlatWater(), 180.0, with_hits=False)
        Fz, Mb, v_wet, *_ = F.forces(b, s2, F.FlatWater(), 0.0)
        roll, pitch, yaw = (float(np.degrees(a[0])) for a in F.euler_of(s2.R))
        res[name]["dropped"] = {"displaced_water_over_weight": float(F.RHO * v_wet[0] / b.mass[0]),
                                "end_speed_m_s": float(np.abs(s2.vel).max()),
                                "end_roll_pitch_deg": [roll, pitch], "finite": bool(np.isfinite(P).all()),
                                "z_range_last_30s_m": float(np.ptp(P[-900:, 0, 2])),
                                "drifted_xy_m": float(np.hypot(*(P[-1, 0, :2] - P[0, 0, :2])))}
    return res


if __name__ == "__main__":
    for name, fn in (("a_bit_identical", claim_a), ("b_no_cross_talk", claim_b), ("c_momentum", claim_c),
                     ("d_rest_and_draught", claim_d)):
        t0 = time.perf_counter()
        OUT[name] = fn()
        OUT[name]["_seconds"] = round(time.perf_counter() - t0, 1)
        print(name, json.dumps(OUT[name], indent=1, default=float), flush=True)
    json.dump(OUT, open(os.path.join(HERE, "out_floaters_a.json"), "w"), indent=1, default=float)
