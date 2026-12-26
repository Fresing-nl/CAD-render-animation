"""0667 cranes: hand numbers for two invented multi-crane lifts (core only, plain Python, no Blender).

Case A: a 20 t beam 12 m long (lift points at x = -6 and +6 m, 1 m above the CoG) with its balance point 2 m off
centre (CoG at x = +2): two CC-300 at (-6, -12) and (6, -12). Lever rule: hook at -6 carries 20 x 4/12 = 6.667 t,
hook at +6 20 x 8/12 = 13.333 t.
Case B: a 30 t skid on three cranes, lift points (0,0), (10,0), (4,6), CoG (5,2): f3 = W x 2/6 = 10 t,
f2 = (5W - 4 f3)/10 = 11 t, f1 = 9 t.
Run: ~/venv/bin/python tasks/0667/cranes/proofs/hand_cases.py
"""
import math
import os
import sys

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
sys.path.insert(0, ROOT)
from fresing_render.core import lifting as L  # noqa: E402
from fresing_render.core import lifting_multi as MM  # noqa: E402
from fresing_render.core import units as ut  # noqa: E402

LIB = os.path.join(ROOT, "fresing_render", "data", "lifting")


def crane(key, item, place, heading=90.0, limit=0.75):
    return MM.Crane.from_item(key, os.path.join(LIB, item), place=place, heading=heading, limit=limit, limit_by="Hand")


def report(lift, poses, p_list, hand):
    pr = MM.propose(lift, poses)
    print("  propose problems:", pr.problems, "rope", round(pr.rope_deg, 2))
    for p in p_list:
        m = lift.moment(p)
        mx = lift.moment(p, exact=True)
        print(f"  at {p:5.1f} % ({m.method}): resting {m.resting:8.1f} kg, tilt {m.tilt:.3f} deg")
        for c in lift.cranes:
            k = c.key
            ro = c.readout(m.values[k], m.share[k])
            r_hand = None
            # chart use by hand: gross / capacity at the next longer radius
            cap = L.lookup(ro.chart, ro.radius).capacity if ro.chart is not None else None
            gross_hand = m.share[k] + c.plan.hook_block_kg
            use_hand = gross_hand / cap if cap else None
            tand = m.row(k, "TANDEM")
            # the rope's off-plumb angle by hand: the legs' pull from the lift point to the hook
            print(f"    {k}: share live {m.share[k]:9.1f} exact {mx.share[k]:9.1f} plan "
                  f"{(m.plan_share or {}).get(k, float('nan')):9.1f} kg (hand {hand[k]:9.1f}); angle "
                  f"{m.angle[k]:.2f} deg; radius {ro.radius:.3f} m, cap {cap} kg, gross {ro.gross:.1f} "
                  f"(hand {gross_hand:.1f}), use {ro.use:.4f} (hand {use_hand:.4f}); TANDEM '{tand.value}' "
                  f"use {tand.use:.4f} (hand {use_hand / 0.75:.4f})")
            # rope angle by hand from the hook and the lift points of this crane
            pts = [h for h in lift.holds if h.crane == k]
            pull = np.zeros(3)
            for h in pts:
                M = m.poses[0]
                q = (M @ np.r_[np.asarray(h.point, float), 1.0])[:3]
                d = m.hooks[k] - q
                pull += d / np.linalg.norm(d)
            ang = math.degrees(math.atan2(math.hypot(pull[0], pull[1]), pull[2]))
            print(f"       rope off plumb by hand (unit-sum of legs, equal tension assumed) {ang:.2f} deg")
    return pr


def case_a():
    print("Case A: 20 t beam, 12 m, balance point 2 m off centre, two CC-300")
    load = MM.Load("Beam", 20000.0, (2.0, 0.0, 0.0),
                   supports=[MM.Support((-6.0, 0.0, -0.5), "end 1"), MM.Support((6.0, 0.0, -0.5), "end 2")])
    c1 = crane("C1", "CC-300", (-6.0, -12.0))
    c2 = crane("C2", "CC-300", (6.0, -12.0))
    holds = [MM.Hold("C1", (-6.0, 0.0, 1.0), 5.0, "lug 1"), MM.Hold("C2", (6.0, 0.0, 1.0), 5.0, "lug 2")]
    lift = MM.Lift("A", load, [c1, c2], holds, plumb_limit=2.0, plumb_by="Hand", apart_m=3.0, apart_by="Hand")
    f, _w = MM.plumb_shares(20000.0, (2.0, 0.0), [(-6.0, 0.0), (6.0, 0.0)])
    print("  plumb_shares:", [round(x, 1) for x in f], "(hand 6666.7, 13333.3)")
    report(lift, MM.tandem_poses(lift, lift_by=2.0, travel=(0.0, 3.0)), (30.0, 50.0, 70.0),
           {"C1": 20000 * 4 / 12, "C2": 20000 * 8 / 12})
    return lift


def case_b():
    print("Case B: 30 t skid on three cranes")
    load = MM.Load("Skid", 30000.0, (5.0, 2.0, 0.0),
                   supports=[MM.Support((0.0, 0.0, -0.5)), MM.Support((10.0, 0.0, -0.5)), MM.Support((4.0, 6.0, -0.5))])
    c1 = crane("K1", "CC-300", (0.0, -12.0), 90.0)
    c2 = crane("K2", "CC-300", (14.0, -10.0), 90.0)
    c3 = crane("K3", "CC-300", (4.0, 18.0), -90.0)
    holds = [MM.Hold("K1", (0.0, 0.0, 1.0), 5.0), MM.Hold("K2", (10.0, 0.0, 1.0), 5.0), MM.Hold("K3", (4.0, 6.0, 1.0), 5.0)]
    lift = MM.Lift("B", load, [c1, c2, c3], holds, plumb_limit=2.0, plumb_by="Hand")
    f, _w = MM.plumb_shares(30000.0, (5.0, 2.0), [(0, 0), (10, 0), (4, 6)])
    print("  plumb_shares:", [round(x, 1) for x in f], "(hand 9000, 11000, 10000)")
    report(lift, MM.tandem_poses(lift, lift_by=1.5), (50.0,), {"K1": 9000.0, "K2": 11000.0, "K3": 10000.0})
    return lift


if __name__ == "__main__":
    ut.set_choice("metric") if hasattr(ut, "set_choice") else None
    case_a()
    case_b()


def case_a_hangs():
    """Case A with fixed hooks: (1) both hooks 1 m outside the lift points, CoG in the middle (symmetric beam):
    rope angle asin(1/5) = 11.537 deg, share W/2 each, tilt 0. (2) the 2 m-off-centre beam tilted 5 deg, hooks
    plumb over the turned lift points: lever rule on the turned points (hand 6.521 / 13.479 t), tilt 5.000 deg."""
    print("Case A hangs (fixed hooks):")
    for cog_x in (0.0,):
        load = MM.Load("Beam", 20000.0, (cog_x, 0.0, 0.0))
        c1 = crane("C1", "CC-300", (-6.0, -12.0))
        c2 = crane("C2", "CC-300", (6.0, -12.0))
        holds = [MM.Hold("C1", (-6.0, 0.0, 1.0), 5.0), MM.Hold("C2", (6.0, 0.0, 1.0), 5.0)]
        lift = MM.Lift("A1", load, [c1, c2], holds)
        v = math.sqrt(25.0 - 1.0)
        hooks = {"C1": np.array([-7.0, 0.0, 3.0 + v]), "C2": np.array([7.0, 0.0, 3.0 + v])}
        pl, M, _n = lift.planar(hooks)
        h = lift.hang(hooks)
        print(f"  (1) planar: share {pl.share_a:.1f}/{pl.share_b:.1f} kg, angle {pl.angle_a:.3f}/{pl.angle_b:.3f} deg,"
              f" load z {M[2, 3]:.4f} (hand 3.0000), tilt {math.degrees(math.acos(M[2, 2])):.3f}; hand 10000/10000, "
              f"11.537 deg")
        print(f"      3-D: legs {[round(lg.force / 9.80665, 1) for lg in h.legs]} kg tension (hand 10000/cos = "
              f"{10000 / math.cos(math.asin(0.2)):.1f})")
    load = MM.Load("Beam", 20000.0, (2.0, 0.0, 0.0))
    c1 = crane("C1", "CC-300", (-6.0, -12.0))
    c2 = crane("C2", "CC-300", (6.0, -12.0))
    holds = [MM.Hold("C1", (-6.0, 0.0, 1.0), 5.0), MM.Hold("C2", (6.0, 0.0, 1.0), 5.0)]
    lift = MM.Lift("A2", load, [c1, c2], holds)
    th = math.radians(5.0)
    c, s = math.cos(th), math.sin(th)

    def rot(x, z):                 # turned about y so that +x rises
        return x * c - z * s, x * s + z * c
    x1, z1 = rot(-6.0, 1.0)
    x2, z2 = rot(6.0, 1.0)
    xg, _zg = rot(2.0, 0.0)
    f2 = 20000.0 * (xg - x1) / (x2 - x1)
    hooks = {"C1": np.array([x1, 0.0, z1 + 5.0]), "C2": np.array([x2, 0.0, z2 + 5.0])}
    pl, M, _n = lift.planar(hooks, guess=5.0)
    tilt = math.degrees(math.acos(max(-1, min(1, M[2, 2]))))
    print(f"  (2) planar: share {pl.share_a:.1f}/{pl.share_b:.1f} kg (hand {20000 - f2:.1f}/{f2:.1f}), angle "
          f"{pl.angle_a:.3f}/{pl.angle_b:.3f} (hand 0/0), tilt {tilt:.3f} deg (hand 5.000)")
    pl0, M0, _ = lift.planar(hooks)
    print(f"      planar with no guess: share {pl0.share_a:.1f}/{pl0.share_b:.1f}, tilt "
          f"{math.degrees(math.acos(max(-1, min(1, M0[2, 2])))):.3f}")


def imperial_words():
    """The rows' words in imperial (units.set_current(IMPERIAL_CHOICE)): 6.667 t = 14,698 lb; 13.333 t = 29,395 lb."""
    print("Imperial words, case A at 50 %:")
    ut.set_current(ut.IMPERIAL_CHOICE)
    try:
        load = MM.Load("Beam", 20000.0, (2.0, 0.0, 0.0),
                       supports=[MM.Support((-6.0, 0.0, -0.5)), MM.Support((6.0, 0.0, -0.5))])
        c1 = crane("C1", "CC-300", (-6.0, -12.0))
        c2 = crane("C2", "CC-300", (6.0, -12.0))
        holds = [MM.Hold("C1", (-6.0, 0.0, 1.0), 5.0), MM.Hold("C2", (6.0, 0.0, 1.0), 5.0)]
        lift = MM.Lift("A", load, [c1, c2], holds, plumb_limit=2.0, plumb_by="Hand", apart_m=3.0, apart_by="Hand")
        MM.propose(lift, MM.tandem_poses(lift, lift_by=2.0, travel=(0.0, 3.0)))
        m = lift.moment(50.0)
        for k in ("C1", "C2"):
            for cid in ("TANDEM", "PLUMB", "APART"):
                print("   ", m.row(k, cid).words)
        ck = lift.check()
        for b in ck.bands:
            print("    band:", b.words)
        for w in lift.sheet_words():
            print("    sheet:", w)
        print(f"    hand: {6666.667 / 0.45359237:.0f} lb, {13333.333 / 0.45359237:.0f} lb")
    finally:
        ut.set_current(ut.METRIC_CHOICE)


if __name__ == "__main__":
    case_a_hangs()
    imperial_words()
