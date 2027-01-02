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
        assert not SP.problems(sp) and not train_row.pulls(sp) and train_row.row_of(sp).power > 0, name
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


def test_equipment_per_line_and_everywhere():
    from fresing_render.core import rail_country as C, rail_net as N, rail_side as S, rail_wire as W, rail_wire_parts as P
    from fresing_render.core.vehicles.city_fleet import for_line
    net = N.Net("GB", tuple(N.Track(str(i), ((0, i*20), (100, i*20)), use=use) for i, use in enumerate(("metro", "tram", "metro"))))
    n = C.changed(net, "0", False, "FR", "keep")
    assert n.tracks[1:] == net.tracks[1:]
    w = N.work(N.from_text(N.to_text(n)))
    o = W.Overhead(w, W.Wire())
    assert len(o.third) == 2 and P.KIND["tyre_strip"] in P.third(o).arrays()["kind"]
    n = C.changed(n, "0", True, "JP", "lyre")
    assert [t.fleet for t in n.tracks] == ["lyre", "", "lyre"]
    assert not W.Overhead(N.work(n), W.Wire()).third
    assert for_line(n.country, n.tracks[1], "tram").name == "Chime"
    for country in C.COUNTRIES:
        local = C.changed(n, "0", True, country, "")
        b = S.Beside(N.work(local), S.Side(longs=(S.Long("p", "platform", "0", 8, 92, 1),)))
        assert b.strips[0].high == for_line(country, None, "metro").floor


def test_buttons_in_the_registered_app():
    import bpy
    import fresing_render
    from fresing_render.blender import ops_maker_rails as op, rails, rail_beside, rail_side
    from fresing_render.core import rail_net as N
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    try:
        bpy.ops.wm.read_homefile(use_empty=True)
        scene = bpy.context.scene
        rails.put(scene, N.Net("NL", (N.Track("m", ((0, 0), (80, 0)), use="metro"),)))
        op.pick(scene, "m")
        mk = scene.fresing.maker
        mk.rail_equipment = "FR"
        mk.rail_fleet_metro = "petal"
        assert bpy.ops.fresing.rail_equip() == {"FINISHED"}
        assert rails.net(scene).track("m").fleet == "petal"
        assert rail_side.choices(scene) and rail_beside.choices(scene)
        mk.rail_equipment = mk.rail_fleet_metro = "auto"
        assert bpy.ops.fresing.rail_equip(all_lines=True) == {"FINISHED"}
        assert not rails.net(scene).track("m").style and not rails.net(scene).track("m").fleet
    finally:
        op.FORM.update(style="keep", metro="keep")
        bpy.ops.wm.read_homefile(use_empty=True)
        if mine:
            fresing_render.unregister()
