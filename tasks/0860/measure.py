"""Task 0860a: many numbers per kind through the generator – every check of the app and a builder's own (tests/
workshop_gen_checks.py) on each –, what was left out and why, and the time one takes. No Blender.

    ~/venv/bin/python tasks/0860/measure.py                    # 2,000 numbers per kind, on 4 cores (~1.5 min)
    ~/venv/bin/python tasks/0860/measure.py --numbers 500 --fixed      # … with random wishes of the user on top
"""

from __future__ import annotations

import argparse
import collections
import multiprocessing
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))

from workshop_gen_checks import run  # noqa: E402

from fresing_render.core import workshop_kinds as K  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--numbers", type=int, default=2000)
    ap.add_argument("--kinds", default=",".join(K.ORDER))
    ap.add_argument("--fixed", action="store_true")
    a = ap.parse_args()
    step = max(1, a.numbers // 8)
    jobs = [(k, i, min(i + step, a.numbers), a.fixed) for k in a.kinds.split(",") for i in range(0, a.numbers, step)]
    with multiprocessing.Pool(4) as pool:
        got = pool.map(run, jobs, chunksize=1)
    wrong = 0
    for kind in a.kinds.split(","):
        rows = [g for g in got if g["kind"] == kind]
        bad, left = sum((g["bad"] for g in rows), collections.Counter()), sum((g["left"] for g in rows),
                                                                             collections.Counter())
        wrong += sum(bad.values())
        print(f"{kind}: {sum(bad.values())} problems · left out {dict(left)} · looks "
              f"{dict(sum((g['looks'] for g in rows), collections.Counter()))} · {sum(g['total'] for g in rows) / a.numbers * 1000:.1f}"
              f" ms each, the slowest {max(g['slow'] for g in rows) * 1000:.1f} ms")
        seen = {}
        for g in rows:
            for k, v in g["ex"].items():
                seen.setdefault(k, v)
        for k, v in sorted(seen.items()):
            print(f"    {k}{' x' + str(bad[k]) if k in bad else ''}: {v}")
    print("problems in all:", wrong)
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
