"""Task 0860h, round 2: the things of a yard, a quay and a field (core/yard_goods.py) and what stands for a vehicle in a plan (core/area_work.py).

    ~/venv/bin/python -m pytest -q tests/test_yard_goods.py
"""

SECS = 28      # until a run has recorded it (task 1022)
import numpy as np
import pytest

pytest.importorskip("bpy")

from fresing_render.core import area_gen as G
from fresing_render.core import area_work as WK  # noqa: E402
from fresing_render.core import yard_goods as Y  # noqa: E402


@pytest.mark.parametrize("part", range(4))
def test_every_thing_fits_the_size_the_plans_go_by(part):
    for i in sorted(Y.GOODS)[part::4]:
        g = Y.GOODS[i]
        for seed in range(g.seeds):
            parts = Y.draw(i, seed)
            V = np.concatenate([p.V for p in parts])
            assert np.isfinite(V).all() and len(V) > 3, i
            lo, hi = V.min(0), V.max(0)
            if i == "portal_crane":                        # (its jib reaches over the water; plans go by its feet)
                assert -hi[1] < 0 and hi[0] - lo[0] <= g.size[0] + .02
                continue
            assert max(-lo[0], hi[0]) <= g.size[0] / 2 + .02 and max(-lo[1], hi[1]) <= g.size[1] / 2 + .02, (i, seed, lo, hi, g.size)
            assert hi[2] <= g.size[2] + .02 and lo[2] >= -.3 and lo[2] < .01, (i, seed, lo, hi)


def test_there_are_many_and_each_seed_is_another_one():
    assert len([g for g in Y.GOODS.values() if g.family != "ground"]) >= 120
    for i in ("pallets_high", "tarp_heap", "scrap"):
        g = Y.GOODS[i]
        got = {np.concatenate([p.V for p in Y.draw(i, k)]).round(3).tobytes() for k in range(g.seeds)}
        assert len(got) == g.seeds > 1, i


def test_every_pool_names_things_there_are():
    for pools in (WK.POOLS, WK.WALL, WK.EDGE):
        for key, row in pools.items():
            assert isinstance(row, tuple) and set(row) <= set(Y.GOODS), key


def test_a_thing_has_a_material_for_every_part():
    from fresing_render.blender import yard_goods as B
    assert {p.mat for i, g in Y.GOODS.items() for p in Y.draw(i, 0)} <= set(B.LOOKS)


def test_a_vehicles_place_in_a_plan_is_as_big_as_the_vehicle():
    from fresing_render.blender import maker_area_use as U
    from fresing_render.core.vehicles import spec as SP
    for what, (front, rear, half) in WK.VEHICLES.items():
        for seed in (0, 1):
            f, b, w = [], [], []
            for sp, x, y, _t in U.specs({"vehicles": [{"what": what, "x": 0.0, "y": 0.0, "turn": 0.0, "seed": seed}]}):
                size = SP.design_of(sp).size(sp)
                assert abs(y) < 1e-6
                f, b, w = f + [x + size.front], b + [x + size.rear], w + [size.width / 2]
            assert front - .35 <= max(f) <= front + .06 and rear - .1 <= min(b) <= rear + .8 and half - .25 <= max(w) <= half + .1, (what, seed, max(f), min(b), max(w))


def test_nothing_stacked_hangs_in_the_air_or_sinks_in():
    for i, g in Y.GOODS.items():
        for seed in range(g.seeds if g.stack > 1 else 0):
            top = Y.measured(i, seed)[1][2]
            assert abs(top - Y.tall(i, seed)) < .02, (i, seed, top, Y.tall(i, seed))


def test_every_upper_thing_of_a_plan_stands_on_one_below_it():
    seen, low = 0, 0
    for kind in G.KINDS:
        for n in range(1, 25):
            goods = G.make(kind, "SML"[n % 3], n).data["goods"]
            for t in goods:
                if t["z"] > .02:
                    under = [abs(o["z"] + Y.tall(o["good"], o["seed"]) - t["z"]) for o in goods
                             if o["z"] < t["z"] and abs(o["x"] - t["x"]) < 1 and abs(o["y"] - t["y"]) < 1]
                    assert under and min(under) < .03, (kind, n, t)
                    seen += 1
                    low += Y.tall(t["good"], t["seed"]) < Y.GOODS[t["good"]].size[2] - .05
    assert seen > 200 and low > 5, (seen, low)
