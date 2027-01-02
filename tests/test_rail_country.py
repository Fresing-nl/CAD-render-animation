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


def test_sixteen_whole_trains_save_load_and_fit_their_running_gear():
    from fresing_render.core.vehicles import city_fleet as CF, train_uses, train_row
    ready = {i[5:]: sp for i, n, sp in train_uses.ready() if i.startswith("city_")}
    assert ready.keys() == CF.FLEETS.keys()
    for use in ("metro", "tram"):
        assert len({f.name for f in CF.FLEETS.values() if f.use == use}) == 8
    for name, sp in ready.items():
        f = CF.FLEETS[name]
        assert not SP.problems(sp) and not train_row.pulls(sp), name
        cars = train_row.row_of(SP.read(SP.write(sp))).cars
        assert len(cars) == f.bodies
        assert sum(c.sp[end].startswith("cab") for c in cars for end in ("head", "tail")) == f.cabs
        assert all(abs(c.lay.wide - f.wide) < .001 and c.lay.floor == f.floor for c in cars)
        assert any(p.module.id == "pantograph" for c in cars for p in c.lay.pieces()) == (f.power == "wire"), name
        assert all(c.sp["body_trim"] == f.trim and c.sp["paint"] == sp["paint"] for c in cars)


def test_random_uses_the_line_or_city_and_ignores_an_unrelated_pick():
    from fresing_render.core import rail_net as N
    from fresing_render.core.vehicles import train_uses
    chosen = N.Track("a", use="metro", fleet="petal")
    for seed in range(5):
        for use, pick, trim in (("metro", chosen, "plum"), ("tram", chosen, "lagoon"), ("metro", None, "lagoon")):
            sp = train_uses.random_train(seed, use, ("NL", pick))
            assert sp["body_trim"] == trim
