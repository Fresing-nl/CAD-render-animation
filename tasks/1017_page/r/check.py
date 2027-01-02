"""Measure every fitted order. Run with the project's bpy Python. --compare checks the pictured truck."""
from collections import Counter
from dataclasses import replace
from pathlib import Path
import sys

import bpy  # noqa: F401

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from fresing_render.core import build_check
from fresing_render.core.vehicles import cab_kit, cab_sets, kit, modular, spec, truck_frame


def measure(sp, cache):
    totals = Counter()
    lay = truck_frame.FRAME.layout(sp)
    assert not lay.inner[1] and not lay.clashes
    for p in modular.pieces_at(lay, "full"):
        if "--inside" in sys.argv and p.kind != "inside":
            continue
        # The dye layer only adds material attributes after triangulation.
        key = replace(p, v=modular.Values(p.module, {k: v for k, v in p.v._got.items() if k != "cab_dyes"})).key
        if key not in cache:
            cache[key] = kit.triangles(modular.model_of(p, "full", True, truck_frame.BUDGET).parts)
        totals[p.kind] += cache[key]
    return totals["inside"], totals["behind"], sum(totals.values())


def sweep():
    cache = {}
    maxima = (0, 0, 0)
    n = 0
    for kind, cab in cab_kit.cabs().items():
        for size in cab.sizes:
            for hand in ("standard", "right"):
                sp = spec.new("truck", design="truck_"+kind, cab="sleeper" if size.id == "sleeper_low" else size.id,
                              quality="full", drive=hand, seed=3)
                for key in cab_sets.SETS:
                    order, _ = cab_sets.apply(sp, key)
                    counts = measure(order, cache)
                    assert all(v <= limit for v, limit in zip(counts, (350000, 250000, 1500000))), (order, counts)
                    maxima = tuple(map(max, maxima, counts))
                    n += 1
                print(kind, size.id, hand, n, maxima, flush=True)


def compare():
    def rows(sp):
        return Counter((r.kind, r.names) for r in build_check.check(sp, "full"))
    sp = spec.new("truck", design="truck_long_square", cab="high", quality="full", seed=3)
    base = rows(sp)
    for key in cab_sets.SETS:
        more = rows(cab_sets.apply(sp, key)[0])-base
        print(key, more, flush=True)
        assert not more


if __name__ == "__main__":
    compare() if "--compare" in sys.argv else sweep()
