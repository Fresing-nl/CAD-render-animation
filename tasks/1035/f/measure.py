"""Repeat the 1 km² test from the repo root with the test venv (Linux)."""

import json
import resource
import sys
import time
from pathlib import Path

from plots import rect

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import make_test_places as places

from fresing_render.core import mapdata, place_fit, place_forecourt, real_place


def peak():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024


def town():
    # Regular blocks, street edge three metres from the centre.
    m = places.Map(44)
    lots = []
    for j in range(-4, 5):
        y = j * 105
        m.way([(-510, y), (510, y)], highway="residential", width=6)
        for i in range(-20, 20):
            for side in (-1, 1):
                x = i * 24

                def points(ring, x=x, y=y, side=side):
                    return [(x + u, y + side * (v + 3)) for u, v in ring]

                building = points(rect(5, 11, 14, 10))
                key = m.area(building, building="house")
                lots.append(
                    {
                        "id": str(key),
                        "plot": points(rect(0, 0, 24, 36)),
                        "building": building,
                        "street": points([(0, 0), (24, 0)]),
                        "door": points([(8, 11)])[0],
                        "garage": points([(16, 11)])[0],
                    }
                )
    data = mapdata.read(json.dumps(m.data()).encode())
    start = time.perf_counter()
    ready = place_fit.work_out(lambda: real_place.make(data, places.LAT, places.LON, 1000), country="NL")
    mid = time.perf_counter()
    before = peak()
    plans = [place_forecourt.build(lot, country="NL", detail="normal") for lot in lots]
    end = time.perf_counter()
    assert ready and all(not p["left_out"] for p in plans)
    print(len(plans), "plots", sum(len(p["pieces"]) for p in plans), "pieces")
    print("seconds", mid - start, end - start, (end - start) / (mid - start))
    print("peak MiB", before, peak(), peak() / before)


if __name__ == "__main__":
    town()
