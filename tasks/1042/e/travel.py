"""Run from the repository root with the project's Python, optionally naming one machine.

The work movements take a full 25 by 25 grid for stroke and a 25-station
sweep for the 1023g geometry checker. Stepping by seven visits all stations
of the second control exactly once, with different intermediate settings.
"""
import itertools
from pathlib import Path
import sys

import bpy  # noqa: F401 - initialise mathutils
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from fresing_render.core import build_check  # noqa: E402
from fresing_render.core.vehicles import machine_frame  # noqa: E402


def measure(sp):
    rig = machine_frame.FRAME.layout(sp).rig
    spans = rig.sizes()
    ranges = {ram.id: [] for ram in rig.rams}
    for a, b in itertools.combinations(rig.moves, 2):
        for x, y in itertools.product(np.linspace(a.lo, a.hi, 25), np.linspace(b.lo, b.hi, 25)):
            pose = rig.solve({a.id: x, b.id: y})
            for ram in rig.rams:
                ranges[ram.id].append(np.linalg.norm(pose.at(*ram.b) - pose.at(*ram.a)))
    for ram in rig.rams:
        lengths = ranges[ram.id]
        lo, hi = spans[ram.id]
        print(ram.id, 'mm', np.round(1000 * np.array([lo, min(lengths), max(lengths), hi]), 2),
              len(rig.tubes(ram)) - 1, 'stages', flush=True)
        assert lo <= min(lengths) <= max(lengths) <= hi


def sweep(sp):
    limits, make, rules = build_check.prepare(sp, 'full')
    rig = machine_frame.FRAME.layout(sp).rig
    jobs = list(itertools.combinations([m.id for m in rig.moves], 2))
    jobs.extend([('service_l', 'service_r'), ('door_fl', 'fan_guard'), ('seat_runner', 'seat_lift')])
    if sp['kind'] == 'bulldozer':
        jobs.extend([('battery_lid', 'tank_lid'), ('door_fr', 'door_fl'), ('fan_guard', 'rip')])
    found = 0
    for a, b in jobs:
        counts = {}
        for i in range(25):
            p = {k: float(np.linspace(*limits[k], 25)[j]) for k, j in [(a, i), (b, (i*7) % 25)]}
            parts, ropes = make(p)
            opened = {k for k, v in p.items() if v}
            for fault in build_check.inspect(parts, detailed=True, opened=opened, ropes=ropes, **rules):
                what = (fault.kind, fault.names)
                if what not in counts:
                    print(p, what, fault.point, flush=True)
                counts[what] = counts.get(what, 0) + 1
                found += 1
        print(a, b, counts, flush=True)
    return found


if __name__ == '__main__':
    failures = 0
    for kind, key in [('wheel_loader', 'loader_20t'), ('bulldozer', 'dozer_19t')]:
        if len(sys.argv) > 1 and kind not in sys.argv[1:]:
            continue
        spec = {**machine_frame.starts(kind)[key][1], 'quality': 'full'}
        print(key, flush=True)
        measure(spec)
        failures += sweep(spec)
    sys.exit(bool(failures))
