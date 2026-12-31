"""Task 0905h, after its independent check: seats and people in metro cars and trams at the level "Full" – nothing in the air, room for the knees, nobody where a camera stands."""
import numpy as np
import pytest
from test_saloon import F, V, body, plan_of

SPLIT_FROM = "test_saloon"


@pytest.mark.parametrize("design", ("rail_metro_mid", "rail_tram_end", "rail_tram_short"))
def test_nobody_sits_in_the_air_or_where_a_camera_stands(design):
    """The low trams' seats beside the aisle, and the feet of who sits there, stood 345 mm over the floor; the metro's camera "At the door" stood in a passenger."""
    from fresing_render.core.vehicles.trains._city import placed
    from fresing_render.core.vehicles.trains.saloon.eyes import places
    m, P, _p = body(design, body_people="many")
    skin = [p.V for p in m.parts if p.name.startswith("PERSON")] or [np.zeros((0, 3))]
    for e in places(P):
        near = np.linalg.norm(np.concatenate(skin) - np.array(e.at), axis=1)
        assert not len(near) or near.min() > .12, (e.id, near.min())
    ground = [p.V[p.T] for p in m.parts if p.name in ("ROOM FLOOR", "ROOM WHEEL BOX")]
    ground = np.concatenate(ground)
    for x, y, z, _w in placed(P, P.v).legs:
        lo, hi = ground[:, :, :2].min(1), ground[:, :, :2].max(1)
        under = ((lo <= [x, y]) & (hi >= [x, y])).all(1) & (np.abs(ground[:, :, 2].max(1) - z) < .012)
        assert under.any(), (x, y, z)


@pytest.mark.parametrize("design,kind", [(d, k) for d in ("rail_metro_mid", "rail_metro_tube", "rail_tram_end", "rail_tram_mid", "rail_tram_short", "rail_tram_old") for k in ("across", "mixed", "rows") if k != "rows" or "tram" in d])
def test_seats_leave_room_for_knees(design, kind):
    """Groups of four stood 0.12 m apart in the short trams; a row stuck out of the car's end."""
    from fresing_render.core.vehicles.trains._city import placed
    sp = V.new(V.design(design).kind, design=design, seed=2, body_inside=kind)
    P = plan_of(sp)[0]
    seats = placed(P, P.v).seats
    for x, y, _z, way in seats:
        assert abs(x + .75 * way) < P.L, (x, way)
        for x1, y1, _z1, way1 in seats:
            if abs(y - y1) < .1 and (x1 - x) * way > .05:
                assert (x1 - x) * way > (1.28 if way1 != way else .70) or way1 == -way and (x1 - x) * way < 0, (x, x1)


def test_the_round_tunnel_metros_floor_is_open_over_its_wheels():
    """Its underside ran through springs and wheels; the car lies on its springs through a beam."""
    for level in ("full", "close"):
        sp = V.new("rail_metro", design="rail_metro_tube", seed=2)
        ps = F.FRAME.layout(sp).pieces()
        b, g = next(p for p in ps if p.kind == "body"), next(p for p in ps if p.kind == "bogie")
        q = np.concatenate([p.V[p.T] for p in b.module.make.__wrapped__(b.v.at(level, False)).parts if p.name == "UNDER FLOOR"]) + np.array(b.at)
        for ax in g.v.axles_x:
            low = q[(q[:, :, 0].min(1) < g.at[0] + ax) & (q[:, :, 0].max(1) > g.at[0] + ax) & (q[:, :, 1].max(1) > g.v.gauge / 2)]
            assert not len(low) or low[:, :, 2].min() > 2 * g.v.wheel_r - .06, level
    beam = max(p.V[:, 2].max() for p in g.module.make.__wrapped__(g.v.at("full", False)).parts if p.name == "CAR BEARER")
    assert abs(beam - (b.v.floor - .046)) < .012, beam


@pytest.mark.parametrize("design", ("rail_metro_mid", "rail_tram_mid", "rail_tram_old"))
def test_every_leg_carries_a_seat(design):
    """In the place for a wheelchair the seats were left out and their leg stayed."""
    m, _P, _p = body(design, body_inside="across")
    pans = np.concatenate([p.V for p in m.parts if p.name == "ROOM SEAT SHELL"])
    feet = [p.V for p in m.parts if p.name == "ROOM SEAT LEG"]
    for x, y in {(round(float(a), 1), round(float(b), 1)) for q in feet for a, b, _c in q}:
        assert np.hypot(pans[:, 0] - x, pans[:, 1] - y).min() < .16, (x, y)
