"""Measure the ten orders with the project's bpy Python. Add --compare for the slower stock checks."""
from collections import Counter
from functools import lru_cache
from pathlib import Path
import sys

import bpy  # noqa: F401

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from examples import EXAMPLES, truck
from fresing_render.core import build_check
from fresing_render.core.vehicles import kit, modular, spec, truck_frame


@lru_cache(None)
def original(kind, size, drive):
    sp = spec.new("truck", design="truck_"+kind, quality="full", seed=3)
    return findings(spec.change(sp, cab=size, drive=drive, cab_load="few"))


def findings(sp):
    return Counter((row.kind, row.names) for row in build_check.check(sp, "full"))


def count(sp, cache):
    layout = truck_frame.FRAME.layout(sp)
    assert not layout.inner[1], layout.inner[1]
    result = Counter()
    for piece in modular.pieces_at(layout, "full"):
        if piece.key not in cache:
            model = modular.model_of(piece, "full", True, truck_frame.BUDGET)
            if piece.kind == "cab":
                assert sum(p.name == "DOOR CARD" for p in model.parts) == 2
            cache[piece.key] = kit.triangles(model.parts)
        result[piece.kind] += cache[piece.key]
    return result["inside"], result["behind"], sum(result.values())


def main():
    cache = {}
    for i, row in enumerate(EXAMPLES):
        sp = truck(i)
        inside, behind, total = count(sp, cache)
        print(i+1, inside, behind, total, flush=True)
        assert inside <= 350000 and behind <= 250000 and total <= 1500000
        if "--compare" in sys.argv:
            kind, size, drive = row.split()[:3]
            base = original(kind, size, "standard" if drive == "left" else drive)
            current = findings(sp)
            print("Stock", sum(base.values()), "fitted", sum(current.values()), "added", current-base, flush=True)
            assert not current-base


if __name__ == "__main__":
    main()
