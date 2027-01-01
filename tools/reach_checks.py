"""1042d · Reproduce the two reference poses, static moment estimates and service checks.

Run with Blender's Python. This is a check on a 3D model, never a lift plan.
Sources, reference axles and guessed masses are in tasks/1042/d/REF.md and ENGINEERING.md.
"""
import argparse
import math
from pathlib import Path
import sys

import bpy  # noqa: F401
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fresing_render.core import build_check as check
from fresing_render.core.vehicles import kit, machine_frame as frame


def reactions(base, mass, moment, load, reach):
    """Metres, tonnes. Reaction at the driven end and at the opposite end for a stacker."""
    rear = (moment - reach*load) / base
    return tuple(round(x, 3) for x in (mass+load-rear, rear))


def truck(lay):
    x = lay.plan.face + .6
    base = lay.wheelbase
    travel = next(m.hi for m in lay.rig.moves if m.id == "reach")
    moving = (2.125-1.035)*base/travel - 1.6
    print("Moving mass", moving)
    for dx in (0, travel):
        moment = 2.366*base - moving*dx
        print("Truck at", dx, "empty / laden (load wheels, steer wheel)", reactions(base, 3.87, moment, 0, x+dx),
              reactions(base, 3.87, moment, 1.6, x+dx), "static balance", moment/(x+dx))


def stacker(lay):
    rig = lay.rig

    def head(angle, out=0.):
        return rig.solve({"raise": angle, "extend": out}).at("hang", rig.nodes["hang"].at)[0]

    base, rest = lay.wheelbase, head(25)
    out = next(m.hi for m in rig.moves if m.id == "extend")
    x = 2.50 + lay.tyre["tyre_r"]
    low, high = 0., 65.
    for _ in range(24):
        angle = (low + high)/2
        if head(angle, out) > x:
            low = angle
        else:
            high = angle
    pose = rig.solve({"raise": angle, "extend": out})
    lock = "lock_left_front"
    print("First row", angle, out, "lock", pose.at(lock, rig.nodes[lock].at)[2],
          "boom", max(pose.at(*p)[2] for p in rig.marks))
    for angle, load in ((25, 0), (45, 45)):
        x = head(angle)
        print("Stacker", angle, x, reactions(base, 73, 35*base - 13*(x-rest), load, x))
    for d, rating in zip((2.50, 3.815, 6.315), (45, 33, 17)):
        x = d + lay.tyre["tyre_r"]
        out = (x-rest)/math.cos(math.radians(25))
        assert abs(head(25, out)-x) < 1e-6 and 0 <= out <= next(m.hi for m in rig.moves if m.id == "extend")
        moment = 35*base - 13*(x-rest)
        print("At 25 degrees", x, out, "balance", moment/x, "at rating", reactions(base, 73, moment, rating, x))
    print("Stock geometry at maximum steering", lay.turns_to(), rig.solve({"steer": lay.turns_to()}).value)


def check_positions(sp, positions):
    limits, at, rules = check.prepare(sp, "full")
    failed = 0
    for pose in positions:
        assert all(limits[k][0] <= v <= limits[k][1] for k, v in pose.items())
        parts, ropes = at(pose)
        faults = check.inspect(parts, ropes=ropes, detailed=True, **rules)
        print("Full", pose, kit.triangles(parts), len(faults), "faults")
        failed += len(faults)
        for fault in faults:
            print(fault)
    return failed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mesh", action="store_true", help="also check Full parts at rest and in service")
    args = parser.parse_args()
    failed = 0
    for kind in ("reach_stacker", "reach_truck"):
        sp = next(iter(frame.starts(kind).values()))[1]
        lay = frame.FRAME.layout(sp)
        print(kind, lay.plan, lay.rig.sizes())
        if kind == "reach_truck":
            truck(lay)
            poses = [{}, dict(battery=50, service=50), dict(battery=100, service=100),
                     dict(tilt=4, side=.05, lift=7, reach=.577)]
        else:
            stacker(lay)
            poses = [{}, dict(steer=lay.turns_to()), dict(steer=-lay.turns_to()),
                     dict(cab=50, service=50, door_fl=25), dict(cab=100, service=100, door_fl=50),
                     {"raise": 65, "extend": 7.50, "long": 11.985}]
        if args.mesh:
            failed += check_positions(sp, poses)
            for level in ("light", "near", "close", "full"):
                model = frame.make(sp, level)
                points = np.concatenate([p.V for p in model.parts])
                print(kind, level, kit.triangles(model.parts), points.min(0), points.max(0))
    return int(failed > 0)


if __name__ == "__main__":
    raise SystemExit(main())
