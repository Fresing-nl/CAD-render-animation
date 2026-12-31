"""A train on the vehicle page (task 0905g): put together, changed, thrown by its use, saved, ready ones; standing wagons."""
import json

import pytest

pytest.importorskip("bpy")

from fresing_render.core.vehicles import combination as C, consist as T, own as OW, page as PG, picture as P, spec as SP, train_row as R, train_uses as U  # noqa: E402


def names(p):
    return [R.name_of(p.whole, a, b) for a, b in R.groups(p.whole)]


def goods(*items):
    return R.of(T.new(*(items or ("electric", ("container_60", 5), ("unit", "container_90")))))


def test_one_vehicle_is_as_it_was_and_a_train_comes_back_from_its_text():
    one = R.made(R.item("rail_electric"))
    assert R.KEY not in one and C.row(one) == [one] and C.placed(one) == [(one, 0.0, False)]
    w = goods()
    assert len(C.row(w)) == 8 and all(R.KEY not in q for q in C.row(w)) and C.alone(w) == C.row(w)[0]
    assert R.made(R.cars(w)) == w
    assert SP.read(SP.write(w)) == w                                      # as a project or a file keeps it
    assert json.loads(SP.write(w))["design"] == "rail_electric"          # an app that does not know the word opens the first one


def test_every_vehicle_stands_its_length_behind_the_one_before():
    row = R.row_of(goods())
    got = C.placed(goods())
    for a, b, (_s, x, _t), (_q, y, _u) in zip(row.cars, row.cars[1:], got, got[1:]):
        assert x - y == pytest.approx((a.lay.length + b.lay.length) / 2, abs=1e-3)
    assert C.size(goods())[0] == pytest.approx(row.length)


def test_a_train_that_does_not_hold_together_is_said():
    bad = R.made([*R.item("rail_electric"), *R.item("unit:regional")])
    assert "do not couple" in SP.problems(bad)[0]
    assert SP.problems({**goods(), R.KEY: "no"}) == ["The other vehicles of this train cannot be read"]


def test_the_list_counts_what_is_alike():
    p = PG.Page(goods())
    assert names(p) == ["Electric, four axles", "5 x Container wagon, 60 ft", "Container wagon, 90 ft in two halves"]
    p.count(1, 12)
    p.count(13, 3)
    assert names(p)[1:] == ["12 x Container wagon, 60 ft", "3 x Container wagon, 90 ft in two halves"] and len(p.row) == 19 and not SP.problems(p.whole)
    seeds = [q["seed"] for q in p.row]
    assert len(set(seeds[6:13])) == 7                                     # the new ones have numbers of their own
    p.count(13, 1)
    p.count(1, 2)
    assert len(p.row) == 5
    assert p.back() and len(p.row) == 15


def test_a_train_in_one_piece_gets_another_length_and_keeps_its_paint():
    p = PG.Page(R.made(R.item("unit:regional")))
    assert R.lengths(p.whole, 0) == [3, 4]
    p.set_paint(scheme="one", c1="RAL 6018")
    assert {q["paint"]["c1"] for q in p.row} == {"RAL 6018"}             # one paint from end to end
    p.count(0, 4)
    assert len(p.row) == 4 and {q["paint"]["c1"] for q in p.row} == {"RAL 6018"} and not SP.problems(p.whole)


def test_couple_uncouple_turn():
    p = PG.Page(R.made(R.item("rail_electric")))
    assert p.couple("rail_container_60", 4) and p.at == 1 and p.couple("rail_container_40") and names(p)[-1] == "Container wagon, 40 ft"
    before = p.whole
    assert not p.couple("unit:regional") and "do not couple" in p.said[0] and p.whole == before
    p.look_at(0)
    assert p.couple("rail_coach") and names(p)[1] == "Coach"              # behind the line that is chosen
    p.uncouple(1)
    assert p.whole == before
    p.turn(0)
    assert C.placed(p.whole)[0][2] and p.whole["design"] == "rail_electric"
    p.uncouple(0)
    assert names(p)[0].startswith("4 x")


def test_a_change_goes_to_all_alike_or_to_one():
    p = PG.Page(goods())
    p.look_at(2)
    p.set_paint(scheme="one", c1="RAL 5010")
    assert [q["paint"].get("c1") for q in p.row[1:6]] == ["RAL 5010"] * 5 and p.row[0]["paint"] != p.row[2]["paint"]
    p.alike = False
    p.set_paint(scheme="one", c1="RAL 6005")
    assert [q["paint"].get("c1") for q in p.row[1:6]].count("RAL 6005") == 1
    p.alike = True
    assert p.choose("number", "33 84 4556 001-0")
    got = [q.get("number") for q in p.row[1:6]]
    assert len(set(got)) == 5                                             # a number counts up, no two the same


def test_another_coupling_in_the_middle_is_refused():
    p = PG.Page(goods())
    p.look_at(1)
    p.alike = False
    before = p.whole
    f = SP.field_of(p.sp, "rear")
    other = next(i for i in f.ids() if p.why_not("rear", i))
    assert not p.choose("rear", other) and p.said and p.whole == before


def test_a_pick_takes_the_place_of_its_line():
    p = PG.Page(goods())
    p.look_at(3)
    p.pick_design("rail_container_40")
    assert names(p)[1] == "5 x Container wagon, 40 ft"
    p.look_at(0)
    p.pick_design("rail_electric_nose")
    assert names(p)[0].startswith("Electric, sloping nose") and len(p.row) == 8
    q = PG.Page(R.made(R.item("rail_electric")))
    q.pick_design("unit:double_deck")
    assert len(q.row) == 6


def test_the_type_is_on_the_page_and_on_no_street():
    from fresing_render.core.vehicles import many as M
    assert "rail" in PG.types() and "rail" not in M.groups()
    with pytest.raises(ValueError):
        SP.random_spec(1, {"group": "rail"})
    p = PG.Page(PG.first("van"))
    p.use = "container"
    p.pick_group("rail")
    assert p.train and len(p.row) > 1 and p.use == ""
    p.pick_group("van")
    assert not p.train and R.KEY not in p.whole


def test_on_offer_is_what_is_drawn():
    got = R.on_offer()
    assert "electric" in got["starts"] and "container_60" in got["starts"] and "regional" in got["units"]
    assert not {"container_80_half", "regional_mid"} & set(got["starts"])   # they never stand alone
    for what, *_ in R.picks():
        sp = R.made(R.item(what))
        assert not SP.problems(sp), what


@pytest.mark.parametrize("u", [u.id for u in U.USES])
def test_random_by_use(u):
    if U.why_not(U.use(u)):
        with pytest.raises(ValueError, match="not drawn yet"):
            U.random_train(1, u)
        return
    seen = set()
    for s in range(25):
        w = U.random_train(s, u)
        assert w == U.random_train(s, u) and not SP.problems(w) and not R.pulls(w)
        row = R.row_of(w)
        assert row.length <= U.LONGEST and len(row.cars) <= R.MOST and row.power > 0
        seen.add(C.title(w))
    assert len(seen) > (1 if u in ("metro", "fast") else 2)


def test_random_on_the_page_and_a_group_of_it():
    p = PG.Page(goods())
    p.use = "night"
    p.random(5)
    assert any(q["design"] == "rail_sleeper" for q in p.row)
    n = len(p.row)
    p.random(6, PG.PAINT)
    assert len(p.row) == n and p.row[0]["design"].startswith("rail_electric")
    p.choose("state", "HAZARD")
    assert {q["state"] for q in p.row} == {"HAZARD"}


def test_twelve_ready_trains():
    assert len(U.READY) == 12 and len({r[0] for r in U.READY}) == 12
    got = U.ready()
    assert len(got) >= 6
    for i, _n, sp in got:
        assert not SP.problems(sp) and not R.pulls(sp) and R.row_of(sp).power > 0, i
    assert {i for i, _n, _s in got} <= {i for i, _n, _s in OW.ready("rail")}


def test_saved_as_mine_and_read_back(tmp_path):
    w = goods("electric", ("container_60", 3), ("unit", "container_90"))
    w = R.made([{**c, "v": {**c["v"], "paint": {"scheme": "company", "c1": "RAL 5010", "c2": "RAL 9010", "kit": f"Kit {k % 2}"}}} for k, c in enumerate(R.cars(w))])
    assert OW.kits_of(w) == ["Kit 0", "Kit 1"]
    path = OW.save(w, str(tmp_path), "My train", "0.2.1")
    assert OW.load(path, "0.2.1") == w
    other = OW.with_kits(w, {"Kit 1": "Mine"})
    assert OW.kits_of(other) == ["Kit 0", "Mine"] and other["design"] == w["design"]
    d = json.loads(open(path, encoding="utf-8").read())
    d["vehicle"][R.KEY] = d["vehicle"][R.KEY].replace("rail_container_60", "rail_nothing")
    with pytest.raises(OW.OwnError):
        OW.read(json.dumps(d))
    d["vehicle"][R.KEY] = 7
    with pytest.raises(OW.OwnError):
        OW.read(json.dumps(d))


def test_a_picture_shows_the_chosen_one_and_its_neighbours():
    w = goods()
    assert [c["v"]["design"] for c in R.cars(R.window(w, 0))][0] == "rail_electric" and len(R.cars(R.window(w, 7))) == 3
    assert P.key(w) != P.key(R.turn(w, 0)) and P.key(R.window(w, 3)) != P.key(w)


def test_wagons_for_a_siding():
    for what in U.CUTS:
        for s in range(8):
            w = U.cut(s, 90.0, what)
            assert w is not None and not SP.problems(w) and R.row_of(w).length <= 90.0
    assert U.cut(1, 5.0) is None


def _net():
    from fresing_render.core import rail_make as RK, rail_net as RN
    net = RN.Net().put(RN.Track("t1", ((0.0, 0.0), (900.0, 0.0)), use="main"))
    return RN.work(RK.yard(net, "t1", 100.0, 4, 220.0)[0])


def test_a_train_on_the_net_stands_on_its_rails():
    import numpy as np
    from fresing_render.core.vehicles import rail_stand as RS
    net = _net()
    w = goods()
    places, over = RS.on_track(net, w, "t1", 400.0, 1)
    assert over == 0 and len(places) == 8
    assert all(abs(m[1, 3]) < 1e-3 for m in places) and all(a[0, 3] > b[0, 3] for a, b in zip(places, places[1:]))
    flat = [m[0, 3] for m in RS.on_ground(w)]
    assert np.allclose([places[0][0, 3] - m[0, 3] for m in places], [-x for x in flat], atol=1e-3)      # straight: as on the ground
    back, _o = RS.on_track(net, w, "t1", 400.0, -1)
    assert back[1][0, 3] > back[0][0, 3]
    _p, over = RS.on_track(net, w, "t1", 50.0, 1)
    assert over > 50
    got = RS.front(net, w, 300.0, .8, 3.1)
    assert got[0] == "t1" and got[2] == -1
    assert RS.front(net, w, 300.0, 90.0, 0.0) is None


def test_wagons_stand_on_the_yard_and_not_through_each_other():
    from fresing_render.core.vehicles import many as M, rail_stand as RS
    net = _net()
    lines = RS.sidings(net)
    assert len(lines) == 4
    a = M.ask(way="TRACKS", seed=3, filled=1.0)
    got, words = M.plan(a, {"tracks": lines})
    assert len(got) >= 15 and not words, words                          # nothing left out
    assert [p.spec for p in got] == [p.spec for p in M.plan(a, {"tracks": lines})[0]]
    assert {p.i // 10000 for p in got} == {0, 1, 2, 3} and all(p.spec["state"] == "OFF" for p in got)
    for t in net.tracks.values():
        if t.use.id == "yard":
            on = [p for p in got if RS.nearest(net, p.x, p.y, 1.0)[0] == t.id]
            assert on
    few, _w = M.plan({**a, "filled": .5}, {"tracks": lines})
    assert len({p.i // 10000 for p in few}) == 2


def test_wagons_in_rows_on_the_ground():
    import math
    from fresing_render.core.vehicles import many as M, rail_stand as RS
    a = M.ask(way="YARD", seed=5, filled=1.0, tracks=3, wagons="container")
    got, _w = M.plan(a, {"tracks": RS.beside((0, 0), (0, 150), 3, 5.0)})
    assert {round(p.x, 3) for p in got} == {0.0, -5.0, -10.0} and all(0 < p.y < 150 for p in got)
    assert all(abs(abs(math.sin(p.heading)) - 1) < 1e-9 for p in got)
    assert M.read(M.write(a)) == a
    assert M.plan(a, {"tracks": RS.beside((0, 0), (3, 0), 3, 5.0)})[0] == []


def test_wagons_are_left_only_where_no_train_runs_through():
    """A "side" line is a branch line with trains at 80 km/h, no siding; every kind of track named here exists."""
    from fresing_render.core.rail_types import USES
    from fresing_render.core.vehicles import rail_stand as RS
    assert set(RS.USES) <= set(USES) and all(USES[u].speed <= 40 for u in RS.USES)
