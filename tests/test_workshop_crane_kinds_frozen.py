"""Task 0831a: the jib and gantry cranes of 0626a stay as they were – their choices as a project stores them, parts,
triangles, bounds and joints are those the version before made (written with ``python
tests/test_workshop_crane_kinds_frozen.py`` from the code before task 0831a). The overhead crane of 0617:
``test_workshop_crane_kinds.test_an_overhead_crane_stays_the_same``."""
import json
import os

import numpy as np
import pytest

from fresing_render.core import workshop_crane as wc

FROZEN = os.path.join(os.path.dirname(__file__), "data", "workshop_crane_frozen_kinds.json")
#: as a project of 0626a stored them: no choice of 0831a in them
CRANES = (
    dict(kind="JIB_PILLAR", capacity_t=0.25, reach=3.0, height=2.6, hook_low=0.5, girders=1, name="A"),
    dict(kind="JIB_PILLAR", capacity_t=1.0, reach=4.0, height=3.2, hook_low=0.5, girders=1, name="A"),
    dict(kind="JIB_PILLAR", capacity_t=4.0, reach=8.0, height=6.0, hook_low=0.8, girders=1, name="A", control="RADIO"),
    dict(kind="JIB_WALL", capacity_t=0.5, reach=4.0, height=3.2, hook_low=0.5, girders=1, name="A", slew_from=-90.0,
         slew_to=90.0),
    dict(kind="JIB_WALL", capacity_t=2.0, reach=6.0, height=4.0, hook_low=0.8, girders=1, name="A", slew_from=-60.0,
         slew_to=90.0, bracket_on="walls"),
    dict(kind="GANTRY", capacity_t=2.0, span=6.0, height=4.0, length=12.0, girders=1, name="A"),
    dict(kind="GANTRY", capacity_t=10.0, span=12.0, height=6.0, length=24.0, girders=2, name="A", cant_high=2.5),
    dict(kind="GANTRY", capacity_t=20.0, span=16.0, height=8.0, length=30.0, girders=2, name="A", travel="TYRES"),
    dict(kind="SEMI_GANTRY", capacity_t=5.0, span=10.0, rail_z=5.5, length=24.0, girders=1, name="A"),
    dict(kind="SEMI_GANTRY", capacity_t=16.0, span=14.0, rail_z=7.0, length=24.0, girders=2, name="A", supports="COLUMNS"),
)


def made(choices):
    c = wc.fitted(wc.Crane.from_data(choices))
    return {"data": c.to_data(),
            "joints": [[j["key"], j["name"], j["kind"], j["moves"], j["on"], *j["origin"], *j["direction"], *j["limits"]]
                       for j in wc.rig(c)],
            "parts": {f"{k}/{p.name}": [p.triangles, len(p.mesh.v), *np.concatenate(p.bounds()).tolist(),
                                        *np.abs(p.mesh.v).mean(axis=0).tolist()] for k, ps in wc.parts(c).items() for p in ps},
            "looks": {f"{k}/{p.name}": p.looks for k, ps in wc.parts(c).items() for p in ps}}


@pytest.mark.parametrize("i", range(len(CRANES)))
def test_a_jib_or_gantry_crane_made_before_stays_the_same(i):
    with open(FROZEN, encoding="utf-8") as fh:
        w = json.load(fh)[i]
    n = made(CRANES[i])
    assert n["data"] == w["data"] and n["looks"] == w["looks"]
    assert len(n["joints"]) == len(w["joints"])
    for a, b in zip(n["joints"], w["joints"]):
        assert a[:5] == b[:5] and a[5:] == pytest.approx(b[5:], abs=1e-9)
    assert list(n["parts"]) == list(w["parts"])
    for name, row in w["parts"].items():
        assert n["parts"][name][:2] == row[:2], name
        assert n["parts"][name][2:] == pytest.approx(row[2:], abs=1e-6), name


if __name__ == "__main__":
    with open(FROZEN, "w", encoding="utf-8") as fh:
        json.dump([made(x) for x in CRANES], fh, indent=0, sort_keys=False)
