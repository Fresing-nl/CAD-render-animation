"""Regional trains and lines (1045)."""
import pytest

pytest.importorskip("bpy")
from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import spec as SP


def test_six_interiors_available_in_both_bodies():
    for name in ("metro_mid", "tram_old"):
        sp = V.new(V.design("rail_" + name).kind, design="rail_" + name)
        field = SP.field_of(sp, "body_trim")
        assert field and len(field.options) == 7


def test_load_tyres_turn_but_guide_rollers_steer():
    from city_pieces import drawn, new
    sp = new("rail_metro_end", gear_running="rubber")
    for key, name, count in (("metro", "GUIDE ROLLER", 4), ("wheelset", "LOAD TYRE", 2)):
        parts = next(m.parts for p, m in drawn(sp, key) if p.module.role != "end")
        assert sum(p.name == name for p in parts) == count
        assert not any(p.name == name for _, m in drawn(new("rail_metro_end"), key) for p in m.parts)


def test_trim_reaches_fabric_poles_floor_laminate_and_light():
    from city_pieces import drawn, new
    from fresing_render.core.vehicles.looks.saloon import TRIMS
    sp = new("rail_metro_mid", body_trim="fern", body_people="none")
    m = drawn(sp, "metro_car", level="full")[0][1]
    assert {f"room_{role}_fern" for role in ("cloth", "post", "floor", "wall")} <= {p.mat for p in m.parts}
    assert {q.colour for q in m.lamps if q.kind == "inside"} == {TRIMS["fern"][-1]}
