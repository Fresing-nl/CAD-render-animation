"""Run from the root with the project's Blender Python. Draw 60 random trucks with Full cabs."""
from collections import Counter
from pathlib import Path
import sys

import bpy  # noqa: F401
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]
from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import kit, spec, truck_frame as F
from test_truck_frame import in_one_place

CABS = [d.id for d in V.designs_of("truck", offered=False) if d.frame is not None]
BODIES = ("beverage", "curtain", "livestock", "reefer", "fire_engine", "fire_ladder",
          "fire_rescue", "fire_tank", "fire_command")
SETS = ("work", "comfort", "show")


def check(i):
    # Hold a body or crane for the first half so the new choices get a turn.
    hold = {"design": CABS}
    if i < 18:
        hold["body"] = BODIES[i % len(BODIES)]
    elif i < 30:
        hold["crane"] = "loader"
    seed = 1038 + i
    sp = V.random_spec(seed, hold)
    sp = V.change(dict(sp, quality="full"), cab_set=SETS[i % len(SETS)])
    assert spec.is_full(sp) and not V.problems(sp) and not spec.legal(sp), seed
    assert all(sp[k] == v for k, v in hold.items() if k != "design"), (seed, hold)
    text = V.write(sp)
    assert V.write(V.read(text)) == text
    lay = F.FRAME.layout(sp)
    assert lay.inner[0] and not lay.inner[1], (seed, lay.inner[1])
    assert V.value(sp, "cab_set") == SETS[i % len(SETS)]
    clashes = in_one_place(sp)
    assert not clashes, (seed, clashes)
    model = F.make(sp, "full", split=True)
    assert V.write(sp) == text and model.parts
    if "cab" in model.doors:
        for node in ("door_fl", "door_fr", "door_rl", "door_rr", "in_driver_seat.runner", "behind_roof.vent"):
            if node in model.doors:
                assert model.doors[node].on == "cab", (seed, node, model.doors[node])
    assert all(np.isfinite(p.V).all() for p in model.parts)
    print(seed, sp["design"], sp["body"], sp["crane"], SETS[i % len(SETS)], kit.triangles(model.parts), flush=True)
    return sp["design"], sp["body"], sp["crane"]


if __name__ == "__main__":
    rows = [check(i) for i in (map(int, sys.argv[1:]) if sys.argv[1:] else range(60))]
    for column in zip(*rows):
        print(Counter(column))
