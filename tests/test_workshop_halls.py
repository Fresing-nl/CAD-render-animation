"""Task 0860b: several generated halls on one site (``core/workshop_halls``) – taken out, put back, what was changed by
hand in words, where a hall stands round a machine. Pure Python.

    ~/venv/bin/python -m pytest -q tests/test_workshop_halls.py
"""

from __future__ import annotations

import json
import math

import pytest

from fresing_render.core import workshop as W
from fresing_render.core import workshop_gen as G
from fresing_render.core import workshop_halls as H
from fresing_render.core import workshop_kinds as K
from fresing_render.core import workshop_presets as P
from fresing_render.core import workshop_site as S


def data(ws):
    return json.loads(json.dumps(W.to_data(ws)))


def site(*halls):
    ws = W.Workshop(name="Workshop")
    for made in halls:
        ws, _h = H.put(ws, H.places(ws, made.ws)[0])
    return ws


def one(kind="machine", size="M", n=4, **kw):
    return G.make(kind, size, n, **kw)


@pytest.mark.parametrize("kind", K.ORDER)
def test_three_halls_of_a_kind_each_with_its_number(kind):
    ws = site(*(one(kind, "S", n) for n in (11, 12, 13)))
    hs = H.halls(ws)
    assert [h.rec["seed"] for h in hs] == [11, 12, 13]
    assert len({h.id for h in hs}) == 3 and len(S.buildings(ws)) == 3
    assert not [p for p in W.check(ws) if p.stops]
    ids = [q["id"] for q in ws.more["things"]]
    assert len(ids) == len(set(ids)) == sum(len(one(kind, "S", n).ws.more["things"]) for n in (11, 12, 13))
    for h in hs:
        sub, rest = H.pull(ws, h)
        assert H.changed(sub) == (set(), [])
        assert len(H.halls(rest)) == 2 and len(S.buildings(rest)) == 2
        fresh = G.make(kind, "S", h.rec["seed"]).ws
        assert {w.id for w in sub.walls} == {w.id for w in fresh.walls}
        assert {o.id for o in sub.openings} == {o.id for o in fresh.openings}


def test_a_hall_goes_through_the_file_and_stays_itself():
    ws = W.from_data(data(site(one(n=4), one("warehouse", "S", 7))))
    for h in H.halls(ws):
        assert H.changed(H.pull(ws, h)[0]) == (set(), [])


def test_nothing_is_changed_by_a_look():
    ws = site(one(n=4), one("small", "M", 7))
    before = data(ws)
    for h in H.halls(ws):
        H.pull(ws, h)
    H.put(ws, H.places(ws, one("shed").ws)[2])
    assert data(ws) == before


def test_again_on_the_second_hall_leaves_the_others():
    ws = site(one(n=4), one("small", "M", 7), one("shed", "M", 1))
    others = [data(H.pull(ws, h)[0]) for h in H.halls(ws) if h.rec["seed"] != 7]
    for _i in range(10):
        h = next(q for q in H.halls(ws) if q.rec["kind"] == "small")
        sub, rest = H.pull(ws, h)
        ws, now = H.put(rest, G.again(sub).ws)
        assert now.rec["seed"] == h.rec["seed"] + 1
        assert math.dist(now.building.middle, h.building.middle) < 0.01
    assert [data(H.pull(ws, q)[0]) for q in H.halls(ws) if q.rec["kind"] != "small"] == others
    assert len(H._rows(ws)) == 2                           # no old record is left behind


def test_moved_and_turned_on_the_site_is_no_change():
    ws = site(one(n=4), one("fabrication", "S", 7))
    for h in H.halls(ws):
        S.move_building(ws, h.building, 40.0, 90.0, 35.0)
        h = H.hall_of(ws, h.id)
        sub, _rest = H.pull(ws, h)
        assert H.changed(sub) == (set(), [])
        inside = H.pull(ws, h)[0]
        polys = [p for b in S.buildings(inside) for p in b.polys]
        assert all(any(W._point_in(p, q["x"], q["y"]) for p in polys) for q in inside.more["things"])


def test_a_removed_hall_takes_its_number_and_things_along():
    ws = site(one(n=4), one("small", "M", 7))
    for left in (1, 0):
        H.remove(ws, H.halls(ws)[0].building)
        assert len(H.halls(ws)) == left == len(S.buildings(ws))
    assert G.KEY not in ws.more and H.KEY not in ws.more and "things" not in ws.more and not ws.cranes
    S.add_building(ws, "store", (0.0, 0.0), 0.0, 0.0, "Store")
    assert H.halls(ws) == []


def change(edit, n=4, kind="machine"):
    """The words after ``edit`` on a hall that is the second one of its site."""
    ws = site(one("shed"), one(kind, "M", n))
    h = H.halls(ws)[1]
    edit(ws, h)
    return H.changed(H.pull(ws, H.hall_of(ws, h.id))[0])


def _door(ws, h, kind="window"):
    return next(o for o in ws.openings if o.wall in h.building.walls and (o.kind == "window") == (kind == "window"))


def test_the_words_of_what_was_changed():
    def move(ws, h):
        _door(ws, h, "door").at += 0.25
    assert change(move) == ({"shape"}, ["moved a door"])

    def wider(ws, h):
        _door(ws, h).width += 0.1
    assert change(wider) == ({"shape"}, ["changed a window"])

    def two(ws, h):
        a = [o for o in ws.openings if o.wall in h.building.walls and o.kind == "window"][:2]
        ws.openings = [o for o in ws.openings if o not in a]
    assert change(two) == ({"shape"}, ["took out 2 windows"])

    def look(ws, h):
        ws.room(h.building.rooms[0]).floor = "tiles"
    assert change(look) == ({"looks"}, ["picked other looks"])

    def roof(ws, h):
        ws.room(h.ids["r1"]).eaves += 0.5
    assert change(roof) == ({"shape"}, ["changed the roof or the height"])

    def thing(ws, h):
        next(q for q in ws.more["things"] if q["id"] in h.ids.values())["x"] += 0.4
    assert change(thing) == ({"things"}, ["moved the things inside"])

    def crane(ws, h):
        ws.cranes = [c for c in ws.cranes if c["room"] not in h.building.rooms]
    assert change(crane) == ({"shape"}, ["took out a crane"])

    def wall(ws, h):
        x, y = ws.nodes[h.ids["C"]]
        ws.nodes[h.ids["C"]] = (x + 1.0, y)
    assert "moved a wall" in change(wall)[1]


def test_a_room_drawn_in_it():
    def room(ws, h):
        n1 = ws.split_wall(h.ids["wAB"], 6.0)
        wcd = ws.wall(h.ids["wCD"])
        n2 = ws.split_wall(wcd.id, math.dist(ws.nodes[wcd.a], ws.nodes[wcd.b]) - 6.0)
        ws.add_wall(n1, n2, 0.15)
        ws.sync_rooms()
    groups, words = change(room)
    assert "shape" in groups and "added a room" in words


def test_no_room_is_said_and_nothing_goes():
    ws = site(one(n=4), one("small", "M", 7))
    big = G.make("warehouse", "L", 1).ws
    at = H.halls(ws)[1].building.middle
    sub, rest = H.pull(ws, H.halls(ws)[1])
    with pytest.raises(H.HallError, match="stand on the Hall"):
        H.put(rest, G._moved(big, P.main_room_middle(big), 0.0, at))


def test_a_damaged_row_is_no_hall():
    ws = site(one(n=4), one("small", "M", 7))
    for bad in (None, 3, {"ids": 4}, {"ids": {"wAB": 3}}, {"generated": {}, "ids": {"wAB": "wAB"}}):
        ws.more[H.KEY] = [bad]
        assert len(H.halls(ws)) == 1
    ws.more[H.KEY] = "x"
    assert len(H.halls(ws)) == 1


BOX = (4.0, 2.0, 9.0, 5.0, 2.0)                             # x0, y0, x1, y1, height


def test_the_free_floor_lies_under_the_machine():
    for kind in K.ORDER:
        ws = H.round_machine(one(kind, "L", 3).ws, BOX)
        s = G.spot(ws)
        assert (s["x"], s["y"]) == pytest.approx((6.5, 3.5), abs=0.002)
    long = (0.0, 0.0, 3.0, 11.0, 2.0)                       # longer along y: a quarter turn
    s = G.spot(H.round_machine(one("machine", "M", 1).ws, long))
    assert abs(s["turn"]) == pytest.approx(90.0) and H.fits(s, long)


def test_again_shifts_the_hall_only_as_far_as_the_machine_needs():
    ws = H.round_machine(one("machine", "M", 1).ws, BOX)
    assert data(H.keep_round(ws, BOX)) == data(ws)
    away = (BOX[0] + 6.0, BOX[1], BOX[2] + 6.0, BOX[3], 2.0)
    s = G.spot(H.keep_round(ws, away))
    assert H.fits(s, away) and away[2] <= s["x"] + s["length"] / 2 + 0.01
    assert s["x"] - G.spot(ws)["x"] == pytest.approx(11.0 + 4.0 - (6.5 + 7.2), abs=0.01)


def test_what_a_wish_starts_from():
    for kind in K.ORDER:
        for n in range(1, 30):
            made = one(kind, "M", n)
            got = H.came(made.ws)
            held = {k: v for k, v in got.items() if not (k == "roof_lights" and got["roof"] in ("flat", "sawtooth"))}
            _keep, said = G.wishes(kind, held)
            assert not said or kind == "shed", (kind, n, [q.sentence() for q in said])
            assert got["length"] == pytest.approx(math.dist(made.ws.nodes["A"], made.ws.nodes["B"]))
