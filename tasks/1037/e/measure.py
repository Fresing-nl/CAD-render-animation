"""Run from the root with PYTHONPATH=.:tests. Pass a number of repeats for Normal."""

import statistics
import sys
import time
from collections import Counter
from contextlib import ExitStack
from unittest.mock import patch

from test_closed_more import body, kit, truck

CASES = dict(
    race_team=dict(open="set", length=9.0, cargo="cars"),
    car_box=dict(open="rear", cargo="cars", hold="straps"),
    parcel=dict(open="all", cargo="parcels"),
    catering=dict(open="all", cargo="trolleys"),
    horse_box=dict(open="all"),
    livestock=dict(open="rear"),
    food_truck=dict(open="all", gas="yes"),
    stage=dict(open="set"),
    mobile_room=dict(open="set"),
    money=dict(open="all"),
    reefer=dict(open="rear", meat="yes"),
    beverage=dict(open="all", cargo="crates"),
    curtain=dict(open="all", cargo="pallets"),
    box=dict(open="rear", cargo="cages", rails="two", lights="strip"),
)


EXTRAS = {
    "library": ("mobile_room", dict(open="set", use="library", slide="yes")),
    "clinic": ("mobile_room", dict(open="set", use="clinic", slide="yes")),
    "nets": ("car_box", dict(open="rear", cargo="cars", hold="nets")),
    "large": ("race_team", dict(open="set", length=9.6, cargo="cars")),
}


def run(repeats):
    """Count each placed mesh once, before either budget pass. Time Normal with one warmup."""
    counts, extras = Counter(), Counter()

    def observe(fn):
        def count(parts, *args, **kw):
            if not raw:
                raw.append(kit.triangles(parts))
                if level == "close":
                    uses.update(p.name for p in parts)
            return fn(parts, *args, **kw)

        return count

    with ExitStack() as stack:
        stack.enter_context(patch.object(kit, "within", observe(kit.within)))
        try:
            from fresing_render.core.vehicles import interior_wheels
        except ImportError:
            pass  # before 1037e
        else:
            stack.enter_context(patch.object(interior_wheels, "preserve_tread", observe(interior_wheels.preserve_tread)))
        cases = {k: (k, v) for k, v in CASES.items()}
        for key, (name, spec) in (cases | EXTRAS).items():
            uses = extras if key in EXTRAS else counts
            sp = truck(name, **spec)
            out = []
            for level in ("close", "near"):
                raw, times = [], []
                for _ in range(1 if level == "close" else repeats + 1):
                    start = time.process_time()
                    model = body(sp, level)
                    times.append(1000 * (time.process_time() - start))
                out.extend([raw[0], kit.triangles(model.parts)])
            print(key, *out, round(statistics.median(times[1:]), 2), flush=True)
        for key in sorted(set(counts) | set(extras)):
            print("|", key, "|", counts[key], "|", extras[key], "|")


def time_normal(repeats):
    """Time the body at Normal without geometry inspection or counting."""
    cases = {k: (k, v) for k, v in CASES.items()}
    for key, (name, spec) in (cases | EXTRAS).items():
        sp = truck(name, **spec)
        model = body(sp, "near")
        times = []
        for _ in range(repeats):
            start = time.perf_counter()
            model = body(sp, "near")
            times.append(1000 * (time.perf_counter() - start))
        print(key, kit.triangles(model.parts), round(statistics.median(times), 2), flush=True)


if __name__ == "__main__":
    if "--normal" in sys.argv:
        time_normal(7)
    else:
        run(int(sys.argv[1]) if len(sys.argv) > 1 else 7)
