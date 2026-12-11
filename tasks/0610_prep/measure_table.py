"""Prep 0610: what the load's table (the played hang at the proposal's keys + every 1 %) costs for lifts that need the
3-D hang – 0609's upending column (two cranes, a tilting load) and its three-crane case. Plain Python, no Blender.
Run on the prep branch (it needs 0609's core): ~/venv/bin/python tasks/0610_prep/measure_table.py"""
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tests")]
import numpy as np  # noqa: E402
import test_lifting_multi as T  # noqa: E402
from fresing_render.core import lifting_multi as MM  # noqa: E402


def samples(lift, pr, step):
    xs = set(np.round(np.arange(0.0, 100.0 + 1e-9, step), 6).tolist())
    for ks in pr.keys.values():
        xs.update(round(float(k), 6) for k in ks)
    return sorted(x for x in xs if 0.0 <= x <= 100.0)


def run(name, lift, poses):
    t0 = time.perf_counter()
    pr = MM.propose(lift, poses)
    tp = time.perf_counter() - t0
    for step in (1.0, 2.0):
        xs = samples(lift, pr, step)
        t0 = time.perf_counter()
        Ms = [lift.moment(x).poses[0] for x in xs]
        tt = time.perf_counter() - t0
        # how far the straight-line table is from the hang half way between samples
        worst = 0.0
        for a, b, Ma, Mb in zip(xs, xs[1:], Ms, Ms[1:]):
            mid = lift.moment(0.5 * (a + b)).poses[0]
            worst = max(worst, float(np.linalg.norm(0.5 * (Ma[:3, 3] + Mb[:3, 3]) - mid[:3, 3])))
        print(f"{name}: propose {tp:.2f} s; table every {step:g} %: {len(xs)} samples {tt:.2f} s "
              f"({tt / len(xs) * 1000:.0f} ms each, method {lift.moment(50.0).method}); "
              f"half way between samples ≤ {worst * 1000:.1f} mm")


lift = T.column()
run("Upend column (CC-300 + AT-100)", lift, T.upend(lift) if hasattr(T, "upend") else
    MM.upend_poses(lift, "Crane 1", "Crane 2", move=-14.5, lift_off=0.5, set_down=1.2, foot=(0.0, 0.0, 1.5)))

corners = [(x, y, 0.0) for x in (-5, 5) for y in (-2.5, 2.5)]
load = MM.Load("Deck module", 30000.0, (0.0, 0.0, 1.0),
               supports=[MM.Support(c) for c in corners] + [MM.Support(c, at="end") for c in corners])
cs = [T.crane("Crane A", "CC-300", (-6.0, -16.0), 0.75, "J. Smit"),
      T.crane("Crane B", "AT-100", (9.0, -11.0), 0.75, "J. Smit"),
      T.crane("Crane C", "AT-100", (2.0, 13.0), 0.75, "J. Smit")]
holds = [MM.Hold("Crane A", (-5.0, -2.0, 2.0), 6.0), MM.Hold("Crane B", (5.0, -2.0, 2.0), 6.0),
         MM.Hold("Crane C", (1.0, 2.5, 2.0), 6.0)]
lift = MM.Lift("Module on three cranes", load, cs, holds)
run("Module on three cranes", lift, MM.tandem_poses(lift, lift_by=1.0, travel=(2.0, 1.0), turn_deg=10.0))

feet = [(x, y, 0.0) for x in (-3, 3) for y in (-1, 1)]
load = MM.Load("Tank", 16000.0, (0.0, 0.0, 1.0), supports=[MM.Support(c) for c in feet])
beam = T.LH.Body(2000.0, (0.0, 0.0, 6.0), "spreader beam")
cs = [T.crane("Crane 1", "AT-100", (-6.0, -11.0), 0.75, "J. Smit"),
      T.crane("Crane 2", "AT-100", (6.0, -11.0), 0.75, "J. Smit")]
holds = [MM.Hold("Crane 1", (-4.0, 0.0, 6.2), 4.0, body=1), MM.Hold("Crane 2", (4.0, 0.0, 6.2), 4.0, body=1)]
links = [MM.Link((1, (-3.0, 0.0, 5.8)), (0, (-3.0, 0.0, 2.0)), 3.8, "sling 1"),
         MM.Link((1, (3.0, 0.0, 5.8)), (0, (3.0, 0.0, 2.0)), 3.8, "sling 2")]
lift = MM.Lift("Tank under a spreader", load, cs, holds, spreaders=[beam], links=links)
run("Tank under a spreader", lift, MM.tandem_poses(lift, lift_by=1.0, travel=(0.0, 3.0)))
