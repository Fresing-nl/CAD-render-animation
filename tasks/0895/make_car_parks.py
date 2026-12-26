"""Car parks of task 0895c from above, with a few vehicles driven in by core/park_plan.py.

    ~/venv/bin/python tasks/0895/make_car_parks.py <out folder> [name …]
"""

import sys
import time
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt                                                                    # noqa: E402
from matplotlib.patches import Polygon                                                             # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1]), str(HERE.parents[1] / "tests")]
import make_drawings as D                                                                          # noqa: E402
from fresing_render.core import car_parks as C, park_plan as K, park_slots as P                    # noqa: E402

SPECS = {
    "yard90": ({}, ("car", "Car"), ("A10", "B12", "C5", "D20")),
    "yard60": ({"angle": 60, "length": 70, "width": 36}, ("car", "Car"), ("A8", "B8", "C5", "D3")),
    "yard45": ({"angle": 45, "length": 60, "width": 14}, ("car", "Car"), ("A6", "A9")),
    "kerb": ({"angle": 0, "length": 70, "width": 9}, ("car", "Car"), ("A3", "B6")),
    "outline": (C.from_outline([(0, 0), (70, 10), (75, 50), (30, 62), (-5, 35)]), ("car", "Car"), ("A8", "C5", "D6")),
    "trucks": ({"use": "truck", "angle": 45, "length": 110, "width": 45}, ("truck", "Truck, two axles"), ("A3", "A8")),
    "straight": ({"kind": "storeys"}, ("car", "Car"), ("0A5", "1C7", "2D4", "2A2")),
    "round": ({"kind": "storeys", "ramp": "round"}, ("car", "Car"), ("0A5", "1C7", "2B4", "2C9")),
    "own": ({"kind": "own", "length": 60, "width": 17, "holes": [[[0, 5], [3, 5], [3, 8], [0, 8]]]}, ("car", "Car"), ("A5", "B9")),
}


def run(name, out):
    spec, (kind, preset), ids = SPECS[name]
    p = C.plan(spec)
    bad = p.site.check()
    # one after another from the same spot outside: every one alone, so none waits in another's way
    x, y = p.gate["at"]
    ix, iy = p.gate["in"]
    import math
    far = C.OUT + (12 if kind == "truck" else 4)
    lane = next(q for q in p.site.lanes if q.id == "way in")
    a, b = lane.points[0], lane.points[1]
    d = math.dist(a[:2], b[:2])
    ux, uy = (b[0] - a[0]) / d, (b[1] - a[1]) / d
    start = (a[0] - ux * (far - C.OUT), a[1] - uy * (far - C.OUT), math.atan2(uy, ux))
    plans = []
    for i in ids:
        t = time.time()
        q = K.load(p.site, [P.vehicle(i, kind, preset, at=start)], {i: K.Wish(i)})
        plans.append(q)
        print(name, i, "refused: " + str(q.refused) if q.refused else "in", f"{time.time() - t:.1f} s", flush=True)
    print(name, p.words(), bad, p.notes, flush=True)
    fig, ax = plt.subplots(figsize=(13, 9))
    ax.add_patch(Polygon(p.outline, fc="#d9d9d6", ec="#555", zorder=0))
    for k, q in enumerate(plans):
        D.above(ax, q, start=False)
    for q in p.islands:
        ax.add_patch(Polygon(q, fc="#a9cf9a", ec="#486", zorder=4))
    for kind_, q, z in p.paint:
        if kind_ in ("accessible", "charging") and z == 0:
            ax.add_patch(Polygon(q, fc={"accessible": "#5b8def", "charging": "#59c08a"}[kind_], alpha=0.5, zorder=2))
        elif kind_ == "arrow":
            (ax_, ay), h, _s = q
            ax.annotate("", (ax_ + math.cos(h), ay + math.sin(h)), (ax_ - math.cos(h), ay - math.sin(h)), arrowprops={"arrowstyle": "->"}, zorder=7)
    ax.set_aspect("equal")
    ax.autoscale_view()
    fig.savefig(Path(out) / f"{name}.png", dpi=60, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor

    names = sys.argv[2:] or list(SPECS)
    with ProcessPoolExecutor(4) as pool:
        jobs = {n: pool.submit(run, n, sys.argv[1]) for n in names}
        for n, j in jobs.items():
            if j.exception():
                print(n, "ERROR", type(j.exception()).__name__, j.exception())
