"""Fingerprints of closed bodies made from the old quick choices (task 0893a): what such a truck looked like before must stay so. Not a test itself.

``tests/data/truck_bodies_quick.json`` was written with the code of ``main`` before this task landed (0.2.705; its side doors, which turned inwards through the wall, put right
first): ``PYTHONPATH=<that tree> python tests/truck_body_prints.py <file>``."""
from __future__ import annotations

import itertools
import json
import sys


def cases():
    for look, door, rear, op in itertools.product(("smooth", "posts", "ribbed"), ("none", "right", "both"), ("double", "roller"), ("closed", "all")):
        yield "box", {"look": look, "side_door": door, "rear": rear, "open": op}, {}
    for look, door, unit, op in itertools.product(("smooth", "steel"), ("none", "right", "both"), ("front", "under"), ("closed", "rear")):
        yield "reefer", {"look": look, "side_door": door, "unit": unit, "open": op, "cargo": "pallets"}, {}
    for over, look, doors, op in itertools.product(("no", "yes"), ("smooth", "band"), ("none", "one", "two"), ("closed", "all")):
        yield "furniture", {"over": over, "look": look, "side_doors": doors, "open": op, "cargo": "household"}, {"cab_roof": 2.7, "frame_z": .95}


def prints(level="near") -> dict:
    import bpy                                                       # noqa: F401
    import numpy as np
    from fresing_render.core.vehicles import kit, modular, truck_frame as F
    out = {}
    for i, own, facts in cases():
        m = F.module("body", i)
        for L in (m.length[3], m.length[0]):
            v = modular.values(m, own, {"bed": L, **facts})
            v = modular.Values(m, {**v._got, "length": L})
            with kit.at_level(level):
                parts = m.make(v.at(level, False)).parts
            V = np.concatenate([p.V for p in parts])
            out[f"{i} {L:g} {' '.join(own.values())}"] = [len(parts), sum(len(p.T) for p in parts), *(round(float(q), 1) for q in (np.abs(V).sum(0)))]
    return out


if __name__ == "__main__":
    with open(sys.argv[1], "w", encoding="utf-8") as f:
        json.dump(prints(), f, indent=0)
