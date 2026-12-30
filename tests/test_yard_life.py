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
    assert len(p["things"]) > 4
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
