"""Task 0989. Files that must reopen and heights that must say what was drawn."""

from types import SimpleNamespace

import numpy as np
import pytest

from fresing_render.core import real_houses as houses
from fresing_render.core import roads, terrain, workshop, workshop_presets as presets


@pytest.mark.parametrize("member", ["plan", "lines", "json", "picture"])
def test_too_large_keeps_original(tmp_path, monkeypatch, member):
    ws = workshop.rectangle(20, 15)
    path = presets.write(str(tmp_path / "hall"), ws, picture=False)
    before = (tmp_path / "hall.frsurr").read_bytes()
    assert presets.read(path).workshop
    limit = {"json": "MAX_JSON", "picture": "MAX_PICTURE"}.get(member, "MAX_PLAN")
    monkeypatch.setattr(presets, limit, 12)
    with pytest.raises(presets.PresetError, match="larger"):
        presets.write(path, ws, picture=member == "picture", plan={"file": "plan.dxf"},
                      plan_bytes=b"999\ncomment\n" * (2 if member == "plan" else 1),
                      plan_lines=np.zeros((2, 4)) if member == "lines" else None)
    assert (tmp_path / "hall.frsurr").read_bytes() == before


def test_adjacent_pins_report_actual_heights_after_reload():
    t = terrain.Terrain.new(128, 128, step=1)
    road = roads.new("road", [(x, 0) for x in (-50, 0, 1, 50)], pins=((1, 1.0), (2, 1.05)))
    roads.add(t, road)
    for ground in (t, terrain.Terrain.from_data(*t.to_data())):
        r = ground.stamp(road.id)
        z = roads.surface_z(r, 0, 0)
        if abs(z - 1) > 0.02:
            assert any("point 2" in w and f"{z:.2f} m" in w and "1.00 m" in w
                       for w in roads.problems(ground, r)), z


@pytest.mark.parametrize("kind", ["building", "tank"])
@pytest.mark.parametrize("value", ["1", "500", "10 ft", "3.048"])
def test_drawn_height_source(kind, value):
    thing = SimpleNamespace(id="a", kind=kind, what="warehouse" if kind == "building" else "silo",
                            tags={"height": value, "roof:shape": "flat"})
    h = houses.House(thing, np.array([[0., 0.], [20., 0.], [20., 10.], [0., 10.]]), "square", area=200)
    houses.height_of(h)
    _, shown, source, why = h.told[0]
    if value in ("10 ft", "3.048"):
        assert h.height == pytest.approx(3.048, abs=0.005) and source == "map"
    else:
        assert source != "map" and f"{value} m" in why and "drawn" in why, h.told
        assert shown == f"{h.height:.1f} m"


def test_plan_at_limit_round_trips(tmp_path, monkeypatch):
    ws = workshop.rectangle(20, 15)
    data = b"999\ncomment\n"
    monkeypatch.setattr(presets, "MAX_PLAN", len(data))
    path = presets.write(str(tmp_path / "hall"), ws, picture=False, plan={"file": "plan.dxf"}, plan_bytes=data)
    for name in ("plan.sub/plan.dxf", "plan.sub\\plan.dxf", "plan.\0.dxf"):
        with pytest.raises(presets.PresetError):
            presets.write(path, ws, picture=False, plan={"file": name}, plan_bytes=b"other")
    assert presets.read(path).plan_bytes == data
