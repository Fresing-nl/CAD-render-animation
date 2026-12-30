"""1020b. All coordinates and all maps here are invented."""
import json
import math

import numpy as np
import pytest

from fresing_render.core import drive_swept, place_street as street, roads, workshop
from test_nasty_maps import make


def straight(**tags):
    return make(lambda m: m.street([(-175, 0), (175, 0)], "residential", name="A", **tags))


def of(plan, kind):
    return [p for p in plan["pieces"] if p["kind"] == kind]


def test_lamps_follow_kerbs_and_face_the_road():
    pl = straight()
    r, = roads.roads(pl.terrain)
    plan = street.build(pl, seed=18)
    assert plan == json.loads(json.dumps(street.build(pl, seed=18), allow_nan=False))
    lamps = of(plan, "lamp")
    assert 10 <= len(lamps) <= 15
    assert len({p["id"] for p in plan["pieces"]}) == len(plan["pieces"])
    for p in lamps:
        x, y, z = p["place"]
        assert r.half < abs(y) < r.edge
        assert y * math.sin(p["turn"]) < 0
        assert z == pytest.approx(roads.surface_z(r, x, y), abs=1e-5)
        assert p["source"] == "guess" and p["why"]
    assert np.allclose(np.diff(sorted(p["place"][0] for p in lamps)), 28, atol=0.01)


def test_user_changes_have_lasting_names():
    pl = straight()
    a, b = of(street.build(pl), "lamp")[:2]
    moved = dict(a, place=[0, -9, 0], turn=1.2)
    edits = {a["id"]: moved, b["id"]: None}
    for seed in [0, 3]:
        plan = street.build(pl, edits=edits, seed=seed)
        assert moved in plan["pieces"]
        assert b["id"] not in {p["id"] for p in plan["pieces"]}
        assert sum(p["id"] == a["id"] for p in plan["pieces"]) == 1
