"""1015e. Verify working space using the exported polygons."""
import json

import pytest
from manifold3d import CrossSection, FillRule

from fresing_render.core import yard_life as yards


PLOT = [(0, 0), (74, 0), (74, 48), (0, 48)]


@pytest.mark.parametrize("work", list(yards.WORK))
def test_yards(work):
    p = yards.yard(PLOT, work=work, number=83, swept=[([(8, 0), (8, 48)], 5)],
                   rails=[([(0, 4), (74, 4)], 2)])
    assert json.dumps(p, allow_nan=False)
    assert len(p["things"]) >= 4  # bulk can be just two heaps and the forgotten pair on 0.35 ha
    assert any("forgotten" in t["why"] for t in p["things"])
    assert {"aisle", "rail", "swept"} <= {z["kind"] for z in p["zones"]}
    occupied = CrossSection()
    for z in p["zones"]:
        occupied += CrossSection(z["rings"], FillRule.EvenOdd)
    for t in p["things"]:
        shape = CrossSection([t["outline"]])
        assert (shape ^ occupied).area() < 1e-6
        occupied += shape


def test_rebuild():
    p = yards.yard(PLOT)
    assert p == yards.yard(PLOT)
    t = p["things"][0]
    assert not any(o["id"] == t["id"] for o in yards.yard(PLOT, edits={t["id"]: None})["things"])
    assert not yards.yard(PLOT, amount=0)["things"]
    assert len(yards.yard(PLOT, amount=.5)["things"]) < len(p["things"])


def test_blocked_access_and_quay():
    # A full wall just inside the entrance separates every row from the gate.
    p = yards.yard(PLOT, blocked=[[(0, 3.2), (74, 3.2), (74, 4), (0, 4)]])
    assert not any(t["id"].startswith("row/") for t in p["things"])
    p = yards.yard(PLOT, work="quay")
    assert any(z["kind"] == "coping" for z in p["zones"])
    assert min(y for t in p["things"] for x, y in t["outline"]) >= 4


def test_stock_by_trade_and_occupancy():
    outside = [(0, 0), (100, 0), (100, 100), (0, 100)]
    p = yards.yard(outside, work="timber")
    assert 25 <= sum(t["kind"] == "timber_bundle" for t in p["things"]) <= 55
    p = yards.yard(outside, work="containers")
    assert sum(t["size"][0]*t["size"][1] for t in p["things"]) <= 5000
    assert all(1 <= t["tiers"] <= 4 for t in p["things"] if t["id"].startswith("row/"))
