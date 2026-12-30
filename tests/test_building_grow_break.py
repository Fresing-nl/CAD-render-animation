"""1018i · Independent checks of additions, with no placement or collision code from the maker.

    ~/venv/bin/python tests/test_building_grow_break.py --count 20000 --workers 4

Each kind and style gets an equal share to within one case. A failure prints the inputs.
The short pytest run includes the same first cases from every group.
"""

import argparse
import json
import math
import random
import sys
import traceback
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fresing_render.core import building as B  # noqa: E402
from fresing_render.core import building_check as C  # noqa: E402
from fresing_render.core import building_gen as G  # noqa: E402
from fresing_render.core import building_grow as H  # noqa: E402
from fresing_render.core import building_kinds as K  # noqa: E402

GROUPS = list(product(K.KINDS, ("nl_thirties", "it_old_town")))
SEED = 101801


def _area(ring):
    return abs(sum(a[0] * b[1] - a[1] * b[0] for a, b in zip(ring[-1:] + ring[:-1], ring))) / 2


def _clip_area(ring, rectangle):
    """Clip against the four half planes of a CCW test plot. Catches narrow strips between sample points."""
    for a, b in zip(rectangle[-1:] + rectangle[:-1], rectangle):
        if not ring:
            return 0
        dx, dy = b[0] - a[0], b[1] - a[1]
        cut = []
        p = ring[-1]
        prev = dx * (p[1] - a[1]) - dy * (p[0] - a[0])
        for x, y in ring:
            here = dx * (y - a[1]) - dy * (x - a[0])
            if (prev < 0) != (here < 0):
                t = prev / (prev - here)
                cut.append((p[0] + t * (x - p[0]), p[1] + t * (y - p[1])))
            if here >= 0:
                cut.append((x, y))
            p, prev = (x, y), here
        ring = cut
    return _area(ring)


def _rect(x, y, w, d):
    return [(x, y), (x + w, y), (x + w, y + d), (x, y + d)]


def test_a_narrow_crossing_without_a_single_corner_inside():
    drive = _rect(2, -1, 0.04, 5)
    assert _clip_area(_rect(0, 0, 5, 2), drive) == pytest.approx(0.08)
    assert _clip_area(_rect(0, 0, 2, 2), drive) == 0


def _check_fit(house, part):
    """Look along actual openings into a solid addition, including returns around corners."""
    top = part.base + sum(part.heights) + part.knee
    faces = B.roof_faces(part)
    assert faces, part.id
    covered = sum(_area(f.points) for f in faces if f.kind != "gable")
    assert covered == pytest.approx(_area(part.outline), abs=0.01), (part.id, "roof")
    if part.body == "posts" or part.on:
        return
    contact = False
    for other in house.parts:
        if other is part or other.on:
            continue
        for i, (a, b) in enumerate(B.wall_edges(other)):
            span = math.dist(a, b)
            dx, dy = (b[0] - a[0]) / span, (b[1] - a[1]) / span
            local = [((x - a[0]) * dx + (y - a[1]) * dy, (x - a[0]) * dy - (y - a[1]) * dx)
                     for x, y in part.outline]
            # Count a shared edge even when a file rounded the vertices to millimetres.
            for p, q in zip(local[-1:] + local[:-1], local):
                if max(abs(p[1]), abs(q[1])) < 0.002 and min(span, max(p[0], q[0])) - max(0, min(p[0], q[0])) > 0.02:
                    contact = True
            if min(y for x, y in local) > 0.08 or max(y for x, y in local) < 0:
                continue
            for o in B.openings(house, other, i):
                if min(o.z1, top) - max(o.z0, part.base) > 0.02:
                    clearance = _rect(o.u0 + 0.02, 0.002, o.u1 - o.u0 - 0.04, 0.075)
                    assert _clip_area(local, clearance) < 0.0001, (part.id, "blocks", o.slot(other.id, i))
    assert contact, (part.id, "detached")


def test_judge_spots_an_extension_that_covers_a_window_and_one_detached_by_a_gap():
    front = B.Part(outline=_rect(0, 0, 5, 6), walls=[B.Wall(), B.Wall(), B.Wall(rows=["W"]), B.Wall()])
    addition = B.Part(id="rear", outline=_rect(1, 6, 3, 3))
    b = B.Building(parts=[front, addition], openings={"W": B.Opening()})
    with pytest.raises(AssertionError, match="blocks"):
        _check_fit(b, addition)
    front.walls[2].rows = []
    _check_fit(b, addition)
    addition.outline = _rect(1, 6.05, 3, 3)
    with pytest.raises(AssertionError, match="detached"):
        _check_fit(b, addition)


def _counts(faults):
    return Counter((f.code, f.grave, f.where, f.text) for f in faults)


def _data(b):
    return json.dumps(B.to_data(b), allow_nan=False, sort_keys=True)


def _case(b, options, plots, extra, counts):
    before = _data(b) if extra else None
    house = H.grow(b, **options)
    assert house is not b
    assert (house.year, house.kind, house.style) == (b.year, b.kind, b.style)
    old = _counts(C.check(b))
    counts["base faults"] += old.total()
    new = _counts(C.check(house)) - old
    assert not new, new
    faults = H.check(house)
    if not old:
        assert not faults, faults
    ids = set()
    year = b.year
    for item in H.items(house):
        key = item["id"]
        assert key and key not in ids, key
        ids.add(key)
        assert year <= item["year"] <= options["until"], (key, year, item["year"])
        year = item["year"]
        assert item["family"] and isinstance(item["detail"], dict), key
        assert -1 <= item["wall"] < len(house.parts[0].walls), key
        assert math.isfinite(item["z0"]) and math.isfinite(item["z1"]) and item["z1"] > item["z0"], key
        ring = item["outline"]
        assert len(ring) >= 3 and _area(ring) > 1e-8, (key, ring)
        for plot in plots:
            assert _clip_area(ring, plot) < 1e-6, (key, "outside plot", ring, plot)
        if item.get("part"):
            assert B.part(house, item["part"]) is not None, key
    counts["items"] += len(ids)
    counts["with growth"] += bool(ids)
    for part in house.parts:
        if B.part(b, part.id) is None:
            counts["new parts"] += 1
            _check_fit(house, part)
            for plot in plots:
                assert _clip_area(part.outline, plot) < 1e-6, (part.id, "outside plot")
    if extra:
        assert _data(b) == before, "changed input"
        saved = _data(house)
        assert saved == _data(H.grow(b, **options)), "same number drew differently"
        loaded = B.from_data(json.loads(saved))
        assert saved == _data(loaded), "save and reload"
        if ids and not plots:
            key = sorted(ids)[-1]
            changed = H.change(loaded, key, None)
            assert key not in {x["id"] for x in H.items(changed)}, key
            again = H.again(B.from_data(json.loads(_data(changed))))
            assert key not in {x["id"] for x in H.items(again)}, (key, "returned after Again")
            counts["removals"] += 1


def _run(job):
    index, n = job
    kind, style = GROUPS[index]
    rng = random.Random(SEED + index)
    counts = Counter()
    failures = []
    for i in range(n):
        number = rng.randrange(999_999_999)
        make = {"mirror": bool(i % 2)}
        options = {"country": "NL" if style.startswith("nl") else "IT", "until": 2026}
        if i % 5 == 3:
            make["fixed"] = {"year": rng.randrange(1900, 2027)}
        try:
            b = G.make(kind, number, style, **make)
            plots = []
            if i % 3 == 1:
                # Streets and back plots sometimes leave a strip narrower than a rain pipe.
                x, y = zip(*(pt for p in b.parts for pt in p.outline))
                width = max(x) - min(x) + 32
                front = _rect(min(x) - 16, min(y) - 8 - rng.choice([0, 0.03, 0.5, 1.5]), width, 8)
                rear = _rect(min(x) - 16, max(y) + rng.choice([0.01, 1, 2.5]), width, 12)
                plots = [front, rear]
                options.update(streets=[front], neighbours=[(rear, 8)] if i % 2 else [rear])
                counts["restricted sites"] += 1
            _case(b, options, plots, i % 17 < 2, counts)
        except Exception as exc:  # Keep going so the count includes every attempted case.
            counts["failed"] += 1
            if len(failures) < 3:
                last = traceback.extract_tb(exc.__traceback__)[-1]
                failures.append(f"{kind} {number} {style} {make} {options} at {last.name}:{last.lineno} {exc!r}")
        counts["tried"] += 1
    return counts, failures


@pytest.mark.parametrize("index", range(len(GROUPS)), ids=["-".join(group) for group in GROUPS])
def test_growth_by_chance(index):
    counts, failures = _run((index, 3))
    assert counts["tried"] == 3
    assert not failures, failures


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--count", type=int, default=20000)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    if args.count < len(GROUPS):
        parser.error("Choose at least one case per group.")
    each, remainder = divmod(args.count, len(GROUPS))
    jobs = [(i, each + int(i < remainder)) for i in range(len(GROUPS))]
    total = Counter()
    with ProcessPoolExecutor(args.workers) as pool:
        for group, (counts, failures) in zip(GROUPS, pool.map(_run, jobs)):
            total.update(counts)
            print(*group, dict(counts), flush=True)
            for message in failures:
                print(message, flush=True)
    print("Seed", SEED, "totals", dict(total))
    assert total["tried"] == args.count and not total["failed"]
    assert total["items"] and total["new parts"], "No exercise of the new geometry"
