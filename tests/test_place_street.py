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


def mapped(draw, **options):
    from test_nasty_maps import answer
    data = answer(draw)
    return street.build(make(data), source=data, **options)


def test_map_wins_and_unavailable_assets_stay_out():
    def draw(m):
        m.street([(-150, 0), (150, 0)], "residential", lit="no", parking__both="no", maxspeed="30")
        m.node((-53, 3.25), highway="street_lamp", height="6")
        m.node((51, -3.1), highway="bus_stop", shelter="yes")
        m.node((-80, -4.5), amenity="bicycle_parking")
        m.node((-90, 4.5), amenity="bench")
        m.node((-111, -4), barrier="bollard")
    plan = mapped(draw)
    lamp, = [p for p in of(plan, "lamp") if p["source"] == "sure"]
    assert lamp["source"] == "sure" and lamp["size"][2] == 6
    assert lamp["place"][:2] == pytest.approx([-53, 3.25], abs=0.002)
    assert any(p["source"] == "sure" for p in of(plan, "bollard"))
    assert not of(plan, "car")
    assert not set(plan["wanted"]).intersection(p["kind"] for p in plan["pieces"])
    assert {q["kind"] for q in plan["requests"]} >= {"shelter", "stop_flag", "speed", "cycle_stand", "bench"}
    assert all(not (43 < p["place"][0] < 59 and -6 < p["place"][1] < 0) for p in plan["pieces"])


def test_sides_by_class_and_light_tags():
    def draw(m):
        m.street([(-170, 0), (170, 0)], "primary", sidewalk="both")
        m.street([(-170, 45), (170, 45)], "residential", lit="no")
        m.street([(-170, -45), (170, -45)], "motorway")
    lamps = of(mapped(draw), "lamp")
    assert len(lamps) >= 16
    assert all(abs(q["place"][1]) < 6 and q["size"][2] == 10 for q in lamps)
    assert sum(q["place"][1] > 0 for q in lamps) == len(lamps)/2


def test_time_quarter_density_and_no_parking_on_a_narrow_street():
    pl = straight()
    def cars(hour, quarter, amount="usual"):
        return len(of(street.build(pl, hour=hour, quarter=quarter, amount=amount), "car"))
    assert cars(2, "residential") > cars(12, "residential") > cars(2, "industrial")
    assert cars(9, "industrial") > cars(2, "industrial")
    assert cars(12, "centre", "few") < cars(12, "centre", "many")
    assert not of(street.build(straight(width="4.3")), "car")


def test_marked_bays_are_on_the_legal_side_and_follow_the_local_direction():
    def draw(m):
        m.street([(-170, 0), (170, 0)], "residential", parking__left="lane", parking__right="no")
    for country, sign in [("GB", 1), ("NL", -1)]:
        plan = mapped(draw, country=country)
        bays = of(plan, "bay")
        assert len(bays) > len(of(plan, "car")) > 2
        for p in bays + of(plan, "car"):
            assert p["place"][1] > 0 and math.cos(p["turn"])*sign > 0.99
            assert p["place"][1] + p["size"][1]/2 < 2.75
            if p["kind"] == "car":
                assert any(p["place"] == b["place"] for b in bays)


@pytest.mark.parametrize("country,kind", [("US", "stop"), ("NL", "give")])
def test_control_faces_incoming_driver_and_triangle_has_no_pieces(country, kind):
    def draw(m):
        m.street([(-150, 0), (0, 0), (150, 0)], "secondary", sidewalk="both")
        m.street([(0, 0), (0, 150)], "residential")
    plan = mapped(draw, country=country)
    sign, = of(plan, kind)
    mark, = of(plan, kind+"_line")
    assert math.sin(sign["turn"]) > 0.99 and sign["place"][0] < -2.75
    assert -2.75 < mark["place"][0] < 0
    assert any(q["kind"] == "name" and q["source"] == "guess" for q in plan["requests"])
    for p in plan["pieces"]:
        x, y, z = p["place"]
        assert y < 0 or abs(x)/35 + y/9.7 > 1


def test_no_corner_of_a_piece_in_a_drive_swept_way_or_dropped_kerb():
    def draw(m):
        m.street([(-175, 0), (175, 0)], "residential")
        m.street([(-90, -15), (-90, 15)], "service", service="driveway", width="9")
        m.node((90, 2.75), kerb="lowered")
        for x in (-90, 0, 90):
            m.node((x, 3.4), highway="street_lamp")
    hi = np.array([4.0, 4.0])
    leg = drive_swept.Leg(False, 0, 1, 26, np.array([0, 26]), np.array([[0, -13], [0, 13]]),
                          np.full(2, math.pi/2), hi, -hi, hi/2, -hi/2)
    plan = mapped(draw, swept=[drive_swept.Swept([leg])])
    assert {q["why"] for q in plan["left"]} >= {"drive or path", "lowered kerb", "swept way"}
    assert plan["pieces"]
    for p in plan["pieces"]:
        x, y = p["place"][:2]
        extent = (abs(math.cos(p["turn"]))*p["size"][0] + abs(math.sin(p["turn"]))*p["size"][1])/2
        assert abs(x) > 4+extent and abs(x+90) > 4.5+extent


def test_a_reversed_way_and_a_change_of_tags_in_one_run():
    def draw(m):
        m.street([(-175, 0), (0, 0)], "residential", name="Oak", parking__both="no", lit="no")
        m.street([(175, 0), (0, 0)], "residential", name="Oak", parking__left="lane", parking__right="no", lit="yes")
    plan = mapped(draw)
    assert of(plan, "bay") and of(plan, "lamp")
    for p in of(plan, "bay") + of(plan, "car"):
        assert p["place"][0] > 0 and p["place"][1] < 0
    assert all(p["place"][0] > 0 for p in of(plan, "lamp"))


def test_workshop_door_is_kept_clear_even_if_the_map_wants_a_lamp():
    from test_nasty_maps import answer
    def draw(m):
        m.street([(-175, 0), (175, 0)], "residential")
        m.node((41, 3.2), highway="street_lamp")
        m.node((-41, 3.2), highway="street_lamp")
        m.area([(34, 10), (64, 10), (64, 22), (34, 22)], building="house")
    data = answer(draw)
    pl = make(data)
    ws = pl.workshop
    wall = min(ws.walls, key=lambda w: ws.nodes[w.a][1]+ws.nodes[w.b][1])
    ws.openings.append(workshop.Opening("door", wall.id, abs(ws.nodes[wall.a][0]-41), width=3))
    plan = street.build(pl, source=data)
    lamp, = [p for p in of(plan, "lamp") if p["source"] == "sure"]
    assert lamp["place"][0] < 0 and plan["left"][0]["why"] == "doorway"
    assert all(p["place"][1] < 0 or abs(p["place"][0]-41) > 1.5 for p in plan["pieces"])


def test_same_edge_with_and_without_existing_fitted_controls():
    from fresing_render.core import place_crossings
    def draw(m):
        m.street([(-150, 0), (0, 0), (150, 0)], "residential", name="A")
        m.street([(0, 0), (0, 150)], "residential", name="B")
    pl = make(draw)
    assert of(street.build(pl), "give")
    place_crossings.build(pl.terrain, pl.crossings, "NL")
    assert not of(street.build(pl), "give")


def test_patch_does_not_change_the_callers_data_and_moved_piece_reserves_space():
    pl = straight()
    a, b = of(street.build(pl), "lamp")[:2]
    edits = {a["id"]: {"place": b["place"].copy(), "turn": 0.1}}
    pieces = street.plan(pl, edits=edits)
    moved, = [p for p in pieces if p["id"] == a["id"]]
    assert moved["turn"] == 0.1 and moved["place"] == b["place"]
    assert not any(p["id"] == b["id"] for p in pieces)
    moved["place"][0] += 1
    assert edits[a["id"]]["place"] == b["place"]


def test_a_mapped_control_wins_and_a_stop_without_shelter_stays_that_way():
    def draw(m):
        m.street([(-150, 0), (0, 0), (150, 0)], "secondary", sidewalk="both")
        m.street([(0, 0), (0, 150)], "residential")
        m.node((0, 12), highway="stop")
        m.node((3.2, 55), highway="bus_stop", shelter="no")
    plan = mapped(draw, country="NL")
    sign, = of(plan, "stop")
    assert sign["source"] == "sure" and math.sin(sign["turn"]) > 0.99
    assert of(plan, "stop_line") and not of(plan, "give")
    assert not any(q["kind"] == "shelter" for q in plan["requests"])


def test_a_flooded_verge_and_a_reserved_polygon():
    pl = straight()
    pl.sea = 1.0
    assert not street.plan(pl)
    pl.sea = None
    pieces = street.plan(pl, keep_clear=[[(-150, -11), (20, -11), (20, 11), (-150, 11)]])
    assert pieces and all(not -150 < p["place"][0] < 20 for p in pieces)


def test_user_edit_cannot_reopen_a_closed_access_strip():
    pl = straight()
    lamp = of(street.build(pl), "lamp")[0]
    reserved = [[(-5, -12), (-5, 12), (5, 12), (5, -12)]]
    edits = {lamp["id"]: dict(lamp, place=[0, 7, 0])}
    result = street.build(pl, edits=edits, keep_clear=reserved)
    assert not any(p["id"] == lamp["id"] for p in result["pieces"])
    assert {"id": lamp["id"], "why": "reserved"} in result["left"]
    assert edits[lamp["id"]] in street.plan(pl, edits=edits)
