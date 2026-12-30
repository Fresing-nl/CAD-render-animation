"""Task 1021a: what the independent tester broke in the changes to a real place, each with the case that broke it."""

import json
import math

import pytest
import steady
import world_help as H

from fresing_render.core import helper_tools as HT, mapdata, real_place, workshop as W, world_edits as WE

WT = HT.family("world")
SEEN = {"why": "seen", "source": "photo", "sure": "likely"}


@pytest.fixture(scope="module")
def village():
    return H.place("village")


@pytest.fixture(scope="module")
def book(village):
    return village[2]


def _row(b, piece, field, to, **k):
    return WE.make_row(b, None, piece, field, to, "seen", "photo", "likely", **k)


def _session(book, layer=None, **k):
    return WT.WorldSession(book, layer or WE.Layer(), HT.MemorySink(), HT.Run("x", id="r-1"), **k)


def _accept(s, *cards):
    for c in cards or list(s.sink.cards):
        if s.sink.cards[c]["state"].startswith("waiting"):
            WT.accept(s.layer, s.sink.cards[c]["proposals"], s.run.id)
            s.sink.accept(c)


def _make(data, side=600.0, known=None):
    m = mapdata.read(json.dumps(data).encode())
    pl = real_place.make(m, H.made.LAT, H.made.LON, side, step=1.0)
    return pl, m, WE.catalogue(pl, m, known)


def _free(book, n):
    rules, out = WE.Rules(book), []
    for k in range(400):
        q = (-300.0 + 7.3 * (k % 40), 200.0 + 6.1 * (k // 40))
        if not rules.why_not_thing("CONTAINER", *q):
            out.append(q)
        if len(out) == n:
            return out
    raise AssertionError("no free places")


# ------------------------------------------------------------------------------------------------- the user's own things

def test_an_ai_cannot_move_take_or_change_what_the_user_put(book):
    (a, b, c) = _free(book, 3)
    L = WE.Layer()
    thing = L.hand(book, "thing/a", "put", {"what": "PALLET", "x": a[0], "y": a[1]}).piece
    fence = L.hand(book, "fence/a", "put", {"style": "mesh", "points": [[b[0], b[1]], [b[0] + 2, b[1]]]}).piece
    s = _session(book, L)
    for name, args in (("world_take_away", {"pieces": [thing]}), ("world_move", {"thing": thing, "x": c[0], "y": c[1]}),
                       ("world_set_fence", {"piece": fence, "style": "hedge"}), ("world_take_away", {"pieces": [fence]})):
        assert "by hand" in s.call(name, {**args, **SEEN})["refused"], name
    r, = L.add([WE.make_row(book, WE.lay(book, L), thing, "gone", True)], "z")         # and from a file neither
    laid = WE.lay(book, L)
    assert laid.states[r.no].state == "covered" and [t.name for t in laid.things] == [thing] and laid.fences[0].fence["style"] == "mesh"
    L.hand(book, "thing/b", "put", {"what": "PALLET", "x": c[0], "y": c[1]})
    assert len(WE.lay(book, L).things) == 2


def test_the_users_trees_along_a_street_stand_before_an_ais_things(book):
    s = max((p for p in book if p.kind == "street"), key=lambda p: p.size[0])
    L = WE.Layer()
    L.hand(book, s.name, "along", {"thing": "TREE", "every": 15})
    trees = [(t.x, t.y) for t in WE.lay(book, L).things]
    rows = L.add([_row(book, f"thing/x{k}", "put", {"what": "BUSH", "x": x, "y": y}) for k, (x, y) in enumerate(trees[:9])], "a")
    laid = WE.lay(book, L)
    assert [(t.x, t.y) for t in laid.things] == trees and all(laid.states[r.no].state == "aside" for r in rows)


# --------------------------------------------------------------------------------------------------- cards in any order

def test_cards_accepted_in_another_order_speak_of_the_same_things(book):
    a, b, c = _free(book, 3)
    for order in (("card-2", "card-3"), ("card-2", "card-3", "card-1"), ("card-3", "card-1", "card-2")):
        s = _session(book)
        s.call("world_put", {"what": "PALLET", "x": a[0], "y": a[1], **SEEN})
        s.call("world_put", {"what": "PERSON", "x": b[0], "y": b[1], **SEEN})
        pallet = WE.lay(book, s.layer, s._waiting()).things[0].name
        s.call("world_move", {"thing": pallet, "x": c[0], "y": c[1], **SEEN})
        if "card-1" not in order:
            s.sink.skip("card-1")
        _accept(s, *order)
        got = {t.what: (t.x, t.y) for t in WE.lay(book, s.layer).things}
        assert got["PERSON"] == b and got.get("PALLET", c) == c and ("PALLET" in got) == ("card-1" in order), order


def test_waiting_and_accepted_rows_keep_apart(book):
    p, q = H.houses(book)[:2]
    s = _session(book)
    s.call("world_change_building", {"pieces": [p.name], "walls": "brick red", "care": "old", **SEEN})
    s.call("world_change_building", {"pieces": [q.name], "storeys": 4, "care": "old", **SEEN})
    _accept(s, "card-2")
    got = s.call("world_changes")["changes"]
    assert sorted(e["state"] for e in got) == ["laid", "laid", "waiting on a card", "waiting on a card"]
    card = s.sink.cards["card-2"]["proposals"]
    assert WT.accept(s.layer, card, "r-1") == [1, 2] and len(s.layer) == 2                     # the same card twice is one


# ------------------------------------------------------------------------------------ the place counts more than the number

def _terrace():
    m = H.made._new(3)
    m.street([(-250, 0), (250, 6)], "residential", name="East Street")
    m.street([(0, 3), (0, 250)], "residential", name="North Street")
    for k in range(10):
        x = -200 + 6 * k
        m.area([(x, 12), (x + 6, 12), (x + 6, 21), (x, 21)], building="terrace")
    return m.data()


@pytest.mark.parametrize("how", ["swapped", "one further", "streets", "all"])
def test_numbers_that_go_to_a_neighbour_take_no_name_with_them(how):
    data = _terrace()
    _pl, _m, before = _make(data)
    ways = {e["id"]: e for e in data["elements"] if e["type"] == "way"}
    if how == "swapped":
        ways[5]["id"], ways[6]["id"] = 6, 5
    elif how == "streets":
        ways[1]["id"], ways[2]["id"] = 2, 1
    else:
        for i in range(3 if how == "one further" else 1, 13):
            ways[i]["id"] = i + 1
        ways[12]["id"] = 3 if how == "one further" else 13
    _pl, _m, now = _make(data, known=before)
    assert {p.name: p.at for p in now} == {p.name: p.at for p in before}


def test_a_reloaded_book_is_the_same_to_the_last_number(book):
    again = WE.Book.from_text(book.to_text())
    for n, p in book.pieces.items():
        q = again.pieces[n]
        assert all((a == b).all() for a, b in zip(p.shape, q.shape, strict=True)) and p.walls == q.walls and p.at == q.at, n


def test_a_street_that_lies_elsewhere_keeps_no_change_silently(book):
    s = max((p for p in book if p.kind == "street"), key=lambda p: p.size[0])
    L = WE.Layer()
    r, = L.add([_row(book, s.name, "surface", "concrete")], "a")
    now = WE.Book.from_text(book.to_text())
    now.pieces[s.name].at = (s.at[0], s.at[1] + s.size[0])
    assert "from where it stood" in WE.lay(now, L).states[r.no].words


def test_two_walls_that_look_the_same_way_are_told_apart_by_where_they_lie():
    def data(d, turn=0.0):
        m = H.made._new(3)
        m.street([(-250, -20), (250, -20)], "residential", name="East Street")
        c, s = math.cos(turn), math.sin(turn)
        m.area([(c * x - s * y, s * x + c * y) for x, y in ((0, 0), (8 + d, 0), (8 + d, 5), (15.7, 5), (15.7, 14), (0, 14))], building="house")
        return m.data()
    _pl, _m, one = _make(data(0.0))
    p = next(p for p in one if p.kind == "building")
    south = [w for w in p.walls if abs(w[1] - 180) < 5]
    assert len(south) == 2
    for d, turn in ((-0.3, 0.0), (0.1, 0.0), (0.0, 0.011), (-0.3, -0.011)):              # the longer of the two changes; turned by 0.6°
        _pl, _m, two = _make(data(d, turn), known=one)
        q = two.piece(p.name)
        for w in south:
            L = WE.Layer()
            L.add([_row(one, p.name, "windows", ["W"], wall=w[0])], "a")
            laid = WE.lay(two, L)
            got, = laid.changed[p.name]["windows"]
            y = next((z[2][1] + z[3][1]) / 2 for z in q.walls if z[0] == got)
            assert abs(y - (w[2][1] + w[3][1]) / 2) < 1.0, (d, turn, w[0], got, laid.aside)


# ------------------------------------------------------------------------------------------------------ rows and rules

@pytest.mark.parametrize("field,to", [("storeys", 2), ("pitch", 30), ("walls", "brick red"), ("roof", "hip"), ("kind", "semi"), ("care", "old"), ("gone", True)])
@pytest.mark.parametrize("was", ["abc", 5, [1], {"a": 1}, True])
def test_a_list_that_lies_about_what_was_there_breaks_nothing(book, field, to, was):
    p = H.houses(book)[0]
    d = {"piece": p.name, "field": field, "to": to, "was": was, "base": [was, "map"]}
    text = {"fresing": "changes to a place", "format": 1, "place": {"lat": book.lat, "lon": book.lon}, "rows": [d]}
    got = WE.read_file(json.dumps(text).encode(), book)
    s = _session(book)
    s.layer.add([*got.rows, WE.read_row(d)], "a")
    s.layer = WE.Layer.from_data(s.layer.to_data())
    assert s.call("world_changes")["found"] == 1 + len(got.rows) and "changes" in s.call("world_piece", {"piece": p.name})


def test_the_trial_knows_what_was_taken_away_and_where_the_doors_are_now(book):
    p = H.houses(book)[0]
    s = _session(book)
    s.call("world_take_away", {"pieces": [p.name], **SEEN})
    _accept(s)
    assert "card" in s.call("world_put", {"what": "PALLET", "x": p.at[0], "y": p.at[1], **SEEN})
    wall = next(w for w in p.walls if w[0] == p.front[0])
    laid = WE.lay(book, WE.Layer(), [WE.Row(1, "a", p.name, "windows", ["D----"], wall=wall[0])])
    was, now = WE.Rules(book).ways[0][p.name][0], laid.rules.ways[0][p.name][0]
    assert math.dist(was[0], now[0]) > 2
    for (a, b), free, taken in ((was, laid.rules, WE.Rules(book)), (now, WE.Rules(book), laid.rules)):
        at = (a + 0.55 * (b - a)).tolist()
        assert "front door" in taken.why_not_thing("PERSON", *at) and free.why_not_thing("PERSON", *at) == ""


def test_every_door_that_is_drawn_is_kept_free(village):
    import copy
    pl, book = copy.deepcopy(village[0]), village[2]
    houses = [p for p in H.houses(book) if math.dist(*next(w for w in p.walls if w[0] == p.front[0])[2:]) > 7][:12]
    L = WE.Layer()
    for k, p in enumerate(houses):
        f = p.front[0]
        L.add([_row(book, p.name, "shop", True, wall=f) if k % 3 == 0 else _row(book, p.name, "windows", ["DW-WD"], wall=f)], "a")
    laid = WE.lay(book, L)
    assert laid.count()["laid"] >= 9
    WE.write(laid, pl)
    ws, seen = pl.workshop, 0
    walls = {w.id: w for w in ws.walls}
    for o in ws.openings:
        if o.kind != "door":
            continue
        w = walls[o.wall]
        a, b = ws.nodes[w.a], ws.nodes[w.b]
        t = o.at / math.dist(a, b)
        at = (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]))
        assert min(math.dist(at, q[0]) for ways in laid.rules.ways[0].values() for q in ways) < 0.15
        seen += 1
    assert seen >= 14


def test_a_container_does_not_stand_on_a_pavement():
    _pl, _m, b = _make(_terrace())
    s = next(p for p in b if p.words.startswith("North"))
    rules = WE.Rules(b)
    x, y = s.at
    edge = s.refs["outer"] / 2
    for off in (0.5, s.refs["wide"] / 2 + 1.3, edge + 1.0):
        assert "street" in rules.why_not_thing("CONTAINER", x + off, y, 90.0), off
    assert rules.why_not_thing("CONTAINER", x + edge + 1.6, y, 90.0) == ""


def test_the_users_own_fault_opens_no_door_for_an_ai(book):
    p = next(p for p in H.houses(book) if p.values["roof"] == "gable")
    with pytest.raises(WE.EditError, match="flat roofs only"):
        WE.Layer().hand(book, p.name, "roof_look", "gravel grey")
    with pytest.raises(WE.EditError, match="steep"):
        WE.Layer().hand(book, p.name, "pitch", 60.0)
    L = WE.Layer()
    L.add([WE.make_row(book, None, p.name, "roof_look", "gravel grey", "", "hand", "sure", "hand")], "hand")            # (as the tab had it)
    a, b = L.add([_row(book, p.name, "windows", ["W"] * 9, wall=p.front[0]), _row(book, p.name, "pitch", 59)], "a")
    laid = WE.lay(book, L)
    assert laid.values(p.name)["roof_look"] == "gravel grey" and laid.states[a.no].state == laid.states[b.no].state == "aside"


def test_a_wood_that_became_a_yard_is_treated_as_what_it_is(book):
    now = WE.Book.from_text(book.to_text())
    w = next(p for p in now if p.kind == "trees" and not p.refs.get("row"))
    L = WE.Layer()
    r, = L.add([_row(book, w.name, "gone", True)], "a")
    w.kind = "yard"
    assert "is a" in WE.lay(now, L).states[r.no].words and "now" in WE.lay(now, L).states[r.no].words
    s = _session(now)
    assert "card" in s.call("world_set_ground", {"pieces": [w.name], "wear": 0.4, **SEEN})
    assert "this tool is for" in s.call("world_take_away", {"pieces": [w.name], **SEEN})["refused"]


# --------------------------------------------------------------------------------------------- the user's work in the tabs

def test_what_the_user_does_in_the_tabs_is_a_row_or_is_named(village):
    import copy
    pl, m, book = copy.deepcopy(village[0]), village[1], village[2]
    p = next(p for p in H.houses(book) if p.sources["storeys"] == "map")
    q = next(q for q in H.houses(book) if q.name != p.name)
    room = {r.id: r for r in pl.workshop.rooms}
    room[p.refs["rooms"][0]].eaves = 12.0
    r = room[q.refs["rooms"][0]]
    wall = next(w for w in pl.workshop.walls if {w.a, w.b} == set(r.nodes[:2]))
    pl.workshop.add_opening(wall.id, 3.0, "window", width=1.0, height=1.0, sill=1.0)
    now = WE.catalogue(pl, m, book)
    rows = WE.hand_changes(book, now)
    assert {(e.piece, e.field) for e in rows} == {(p.name, "eaves"), (p.name, "storeys")}
    L = WE.Layer()
    L.add(rows, "hand")
    assert WE.lay(book, L).values(p.name)["eaves"] == 12.0
    assert [n for n, w in WE.hand_notes(book, now)] == [q.name]
    fresh = copy.deepcopy(village[0])
    WE.write(WE.lay(book, L), fresh)
    assert {r.id: r for r in fresh.workshop.rooms}[p.refs["rooms"][0]].eaves == 12.0 and not W.check(fresh.workshop)


def test_the_height_the_user_set_is_not_an_ais_to_change(book):
    p = H.houses(book)[0]
    with pytest.raises(WE.EditError, match="user's own"):
        _row(book, p.name, "eaves", 9.0)
    L = WE.Layer()
    ai, = L.add([_row(book, p.name, "storeys", 5)], "a")
    L.hand(book, p.name, "eaves", 7.0)
    laid = WE.lay(book, L)
    assert laid.values(p.name)["eaves"] == 7.0 and laid.values(p.name)["storeys"] == p.values["storeys"] and laid.states[ai.no].state == "covered"
    assert "by hand" in _session(book, L).call("world_change_building", {"pieces": [p.name], "storeys": 4, **SEEN})["refused"]
    L.hand(book, p.name, "storeys", 3)                                                         # the user's own later word
    assert WE.lay(book, L).values(p.name)["eaves"] == pytest.approx(3 * p.refs["floor"] + 0.3, abs=0.01)


# --------------------------------------------------------------------------------------------------- hostile and too much

def test_nothing_but_a_sentence_comes_out(book, tmp_path):
    s = _session(book)
    for name, args in (("world_near", {"x": 10 ** 400, "y": 0, "radius": 5}), ("world_make_again", {"piece": "building/w19", "number": 10 ** 400, **SEEN})):
        assert "too big" in s.call(name, args)["refused"]
    for bad in (None, 5, [None], ["x"], [{"value": {"make": "world_edits"}}], [{"value": {"make": "world_take_back", "numbers": [float("inf")]}}],
                [{"value": {"make": "world_take_back"}}], [{"value": {"make": "world_edits", "rows": 7}}]):
        with pytest.raises(WE.EditError):
            WT.accept(WE.Layer(), bad)
    p = H.houses(book)[0]
    with pytest.raises(WE.EditError):
        WE.Layer().add([_row(book, p.name, "care", "old")], "has space/")
    d = book.to_data()
    for bad in ({**d, "lat": 10 ** 400}, {**d, "rect": [10 ** 400] * 4}, {**d, "wet": [10 ** 7, 10 ** 7, ""]}):
        with pytest.raises(WE.NameError_):
            WE.Book.from_data(bad)
    with pytest.raises(WE.WorldFileError):
        WE.read_file("a\0b", book)
    with pytest.raises(WE.EditError) as e:
        WE.clean("building", "wa\u202els\x07", 1)
    assert "\u202e" not in str(e.value) and "\x07" not in str(e.value)
    assert WE.text("a\u00ad\u061c\ufff9\U000e0041b") == "a b"
    with pytest.raises(WE.EditError, match="run"):
        WE.read_row({"piece": p.name, "field": "care", "to": "old", "run": "hand"}, stranger=True)


def test_looking_that_was_refused_and_an_area_of_houses_count_right(book):
    p, area = H.houses(book)[0], max((q for q in book if q.kind in ("ground", "yard", "trees") and not q.refs.get("row")), key=lambda q: q.area)
    s = _session(book, ai_level=HT.PICTURES, limits=WT.Limits(rounds=1))
    s.call("world_change_building", {"pieces": [p.name], "care": "old", **SEEN})
    assert "refused" in s.call("world_look", {"x": 0, "y": 0, "direction": 0})
    assert "card" in s.call("world_change_building", {"pieces": [p.name], "year": 1900, **SEEN})
    assert "every house of an area counts" in s.call("world_make_again", {"piece": area.name, "number": 5, **SEEN})["refused"]
    s.limits = WT.Limits(changes=1000, rounds=1)
    before = s.used["changes"]
    s.call("world_make_again", {"piece": area.name, "number": 5, **SEEN})
    assert s.used["changes"] - before == 1 + len([q for q in book if q.kind == "building" and WE._covers(area, q.at)]) > 200


def test_things_along_every_street_do_not_hold_the_app_up():
    m = mapdata.read(json.dumps(H.made.big("town", 1000.0).data()).encode())
    pl = real_place.make(m, H.made.LAT, H.made.LON, 1000.0, step=1.0)
    b = WE.catalogue(pl, m)
    L = WE.Layer()
    for what, t in WE.THINGS.items():
        L.add([_row(b, p.name, "along", {"thing": what, "every": max(2.0, round(t.w + 0.3, 1))}) for p in b if p.kind == "street"], "a")
    assert len(L) > 700
    mark = steady.start()
    laid = WE.lay(b, L)
    first = steady.since(mark)
    mark = steady.start()
    WE.lay(b, L)
    again = steady.since(mark)
    assert first < 8.0 and again < 3.0, (first, again)
    assert any("the rest is left out" in s.words for s in laid.states.values())
    with pytest.raises(WE.EditError, match="too close"):
        _row(b, next(p.name for p in b if p.kind == "street"), "along", {"thing": "PERSON", "every": 1.0})
