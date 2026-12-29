"""Fingerprints of the open and tipping bodies in every choice they had before task 0893c: a truck saved then must look the same. Not a test itself.

``tests/data/truck_bodies_open.json`` was written with the code of ``main`` before 0893c landed (0.2.713). The timber body is not in it: its logs are drawn anew.
It adds up the triangles' corners, so a second point for the shine changes nothing."""
from __future__ import annotations

import json
import sys

OLD = {
    "flat": {"look": ("wood", "alu", "steel"), "head": ("boards", "mesh", "low", "none"), "width": (2.3, 2.55, 3.5), "cargo": ("empty", "pallets", "drums", "pipes")},
    "drop_side": {"look": ("alu", "paint", "wood"), "side_height": (.4, 1.0), "stakes": ("low", "tall"), "sides": ("closed", "left", "open"), "cargo": ("empty", "sand", "gravel", "pallets", "pipes")},
    "tipper": {"shape": ("square", "half_round", "insulated"), "height": (.6, 1.8), "look": ("ribs", "smooth"), "cover": ("none", "tarp"), "pose": ("rest", "up"), "cargo": ("empty", "sand", "gravel", "asphalt")},
    "tipper_three": {"look": ("steel", "alu"), "height": (.6, 1.2), "pose": ("rest", "rear", "left", "right"), "cargo": ("empty", "sand", "gravel", "soil")},
    "hook_lift": {"kind": ("open", "closed", "none"), "height": (.6, 2.2), "pose": ("rest", "setting"), "angle": (24.0, 42.0), "doors": ("closed", "open"), "cargo": ("empty", "rubble", "soil", "gravel")},
    "skip_loader": {"kind": ("open", "lid", "stack", "none"), "pose": ("rest", "setting"), "cargo": ("empty", "rubble", "soil", "sand")},
    "container": {"kind": ("c20", "high", "none"), "doors": ("closed", "open")},
    "swap": {"kind": ("box", "curtain", "none"), "legs": ("folded", "down"), "doors": ("closed", "open")},
    "beavertail": {"look": ("wood", "steel"), "width": (2.5, 3.0), "ramps": ("up", "down")},
    "long_goods": {"look": ("wood", "steel", "paint"), "post_height": (.8, 1.8), "cargo": ("empty", "pipes", "beams", "bars")}}
FACTS = {"frame_z": .95, "cab_roof": 3.0}


def cases():
    """(body, its choices): as it came, every choice by itself, and with the load or the position that shows it."""
    for i, own in OLD.items():
        yield i, {}
        for n, xs in own.items():
            for x in xs:
                yield i, {n: x}
                for more in ({"cargo": own["cargo"][1]},) if "cargo" in own and n != "cargo" else ():
                    yield i, {n: x, **more}
                for more in ({"pose": own["pose"][1]},) if "pose" in own and n != "pose" else ():
                    yield i, {n: x, **more}


def prints(level="near") -> dict:
    import bpy                                                       # noqa: F401
    import numpy as np
    from fresing_render.core.vehicles import kit, modular, truck_frame as F
    out = {}
    for i, own in cases():
        m = F.module("body", i)
        for L in (m.length[3], m.length[0]):
            v = modular.values(m, own, {"bed": L, **FACTS})
            v = modular.Values(m, {**v._got, "length": L})
            with kit.at_level(level):
                parts = m.make(v.at(level, False)).parts
            P = np.concatenate([p.V[p.T].reshape(-1, 3) for p in parts])
            out[f"{i} {L:g} " + " ".join(f"{a}={b}" for a, b in own.items())] = [len(parts), len(P) // 3, *(round(float(q), 1) for q in np.abs(P).sum(0)), round(float(m.high(v)), 3), round(float(m.width(v)), 3), round(float(m.reach(v)), 3)]
    return out


if __name__ == "__main__":
    with open(sys.argv[1], "w", encoding="utf-8") as f:
        json.dump(prints(), f, indent=0)
