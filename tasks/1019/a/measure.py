"""1019a local sweep. From the root with bpy, PYTHONPATH=. python tasks/1019/a/measure.py
Optional argument: directory with spec0.jsonl through spec2.jsonl, seeds i, i+3, ...
"""
from collections import Counter
import json
from pathlib import Path
import sys
import time

import bpy  # noqa: F401
from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import truck_frame as F, truck_rig, lines


def cases():
    cabs = ["truck_"+c.id for c in F.modules("cab")]
    for i in range(3):
        if len(sys.argv) > 1:
            with (Path(sys.argv[1])/f"spec{i}.jsonl").open() as f:
                for j, row in enumerate(f):
                    yield i+3*j, json.loads(row)
        else:
            for seed in range(i, 10000, 3):
                yield seed, V.random_spec(seed, {"design": cabs})


def sweep():
    seen, designs, engines, axles, kinds, failed = set(), Counter(), Counter(), Counter(), Counter(), Counter()
    start = time.monotonic()
    for seed, sp in cases():
        seen.add(seed)
        lay = F.FRAME.layout(sp)
        designs[sp["design"]] += 1
        engines[lay.drive.engine.id] += 1
        axles[sp["axles"]] += 1
        try:
            net = lines.truck(lay)
            kinds.update(line.kind for line in net.lines.values())
            problems = net.check()
            truck_rig.drive(lay, 1., -3 if seed % 2 else 1.)
        except Exception as e:
            problems = [repr(e)]
        for problem in problems:
            if not failed[problem]:
                print(seed, sp["design"], problem, flush=True)
            failed[problem] += 1
        if not len(seen) % 500:
            print(len(seen), round(time.monotonic()-start, 1), sum(failed.values()), flush=True)
    print(designs, engines, axles, kinds, sum(kinds.values()), failed, sep="\n")
    assert seen == set(range(10000)) and not failed


if __name__ == "__main__":
    sweep()
