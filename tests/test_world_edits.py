"""Task 1021a: the changes lie as a layer over the place – laid, covered, taken back, kept aside – and as a file."""

import copy
import json
import math
import random

import pytest
import steady
import world_help as H

from fresing_render.core import mapdata, place_fit, real_place, workshop as W, world_edits as WE


@pytest.fixture(scope="module")
def village():
    return H.place("village")


@pytest.fixture()
def book(village):
    return village[2]


def _row(b, piece, field, to, **k):
    return WE.make_row(b, None, piece, field, to, "seen", "photo", "likely", **k)


def _state(b, layer, r):
    return WE.lay(b, layer).states[r.no]


# ---------------------------------------------------------------------------------------------------------- the layer

def test_the_later_change_lies_over_the_earlier_and_the_users_own_over_both(book):
    p = H.houses(book)[0]
    L = WE.Layer()
    a, = L.add([_row(book, p.name, "walls", "brick red")], "r1")
    b, = L.add([_row(book, p.name, "walls", "brick yellow")], "r2")
    assert WE.lay(book, L).values(p.name)["walls"] == "brick yellow" and _state(book, L, a).state == "covered"
    mine = L.hand(book, p.name, "walls", "limewash white")
    c, = L.add([_row(book, p.name, "walls", "brick dark")], "r3")            # later than the user's: still under it
    laid = WE.lay(book, L)
    assert laid.values(p.name)["walls"] == "limewash white"
    assert [laid.states[r.no].state for r in (a, b, mine, c)] == ["covered", "covered", "laid", "covered"]
    assert "yourself" in laid.states[c.no].words
    L.take_back(nos=[mine.no])
    assert WE.lay(book, L).values(p.name)["walls"] == "brick dark"
    L.take_back(run="r3")
    L.take_back(run="r2")
    assert WE.lay(book, L).values(p.name)["walls"] == "brick red"
    L.take_back(run="r1")
    assert WE.lay(book, L).values(p.name) == p.values                        # nothing left of it
    assert len(L.put_back([b.no])) == 1 and WE.lay(book, L).values(p.name)["walls"] == "brick yellow"


def test_taken_back_by_run_by_kind_by_piece_one_by_one(book):
    p, q = H.houses(book)[:2]
    s = p.street
    L = WE.Layer()
    L.add([_row(book, p.name, "storeys", 3), _row(book, q.name, "storeys", 3), _row(book, s, "surface", "concrete")], "a")
    L.add([_row(book, p.name, "year", 1930), _row(book, q.name, "care", "old")], "b")
    L.hand(book, p.name, "walls", "brick red")
    assert L.take_back() == []                                               # nothing named: nothing taken back
    assert [r.piece for r in L.take_back(kind="street")] == [s]
    assert [r.field for r in L.take_back(piece=q.name, run="b")] == ["care"]
    assert len(L.take_back(piece=p.name, by="ai")) == 2
    assert WE.lay(book, L).values(p.name)["walls"] == "brick red"
    assert len(L.take_back(run="a")) == 1 and len(L.take_back(run="a")) == 0


def test_to_data_and_back(book):
    p = H.houses(book)[0]
    L = WE.Layer()
    L.add([_row(book, p.name, "windows", ["WDW"], wall=p.front[0]), _row(book, "thing/x", "put", {"what": "PALLET", "x": 1, "y": 2}),
           _row(book, p.street, "along", {"thing": "TREE", "every": 12})], "a", {"ask": "make it nice\x00", "helper": "mcp:x"})
    L.hand(book, p.name, "roof", "hip")
    d = json.loads(json.dumps(L.to_data()))
    back = WE.Layer.from_data(d)
    assert json.loads(json.dumps(back.to_data())) == d and not back.notes and back.runs["a"]["ask"] == "make it nice"
    assert WE.lay(book, back).values(p.name) == WE.lay(book, L).values(p.name)
    d["rows"][0]["field"] = "colour of the cat"
    d["rows"].append("nonsense")
    back = WE.Layer.from_data(d)
    assert len(back.rows) == 3 and len(back.notes) == 2
    with pytest.raises(WE.EditError, match="newer"):
        WE.Layer.from_data({"v": 99, "rows": []})
    with pytest.raises(WE.EditError, match="damaged"):
        WE.Layer.from_data([1])


def test_a_piece_that_is_gone_or_is_another_now_is_kept_aside_and_named(book):
    ps = H.houses(book)
    p, q, r = ps[0], ps[1], ps[2]
    L = WE.Layer()
    a, b, c = L.add([_row(book, x.name, "walls", "brick red") for x in (p, q, r)], "a")
    now = WE.Book.from_text(book.to_text())
    now.gone[p.name] = now.pieces.pop(p.name)
    now.pieces[q.name].at = (q.at[0] + 60, q.at[1])
    now.pieces[r.name].area *= 4
    laid = WE.lay(now, L)
    assert [laid.states[x.no].state for x in (a, b, c)] == ["aside"] * 3
    words = [laid.states[x.no].words for x in (a, b, c)]
    assert "no longer there" in words[0] and p.name in words[0] and "60 m from where" in words[1] and "much bigger" in words[2]
    assert len(laid.aside) == 3 and not laid.changed.get(q.name)
    assert WE.lay(book, L).count()["laid"] == 3                              # the piece is back: so is the change


def test_what_the_map_says_since_then_goes_before_an_ais_guess_not_before_the_user(book):
    p = next(p for p in H.houses(book) if p.sources["storeys"] == "guess")
    L = WE.Layer()
    a, = L.add([_row(book, p.name, "storeys", 4)], "a")
    now = WE.Book.from_text(book.to_text())
    now.pieces[p.name].values["storeys"], now.pieces[p.name].sources["storeys"] = 3, "map"
    laid = WE.lay(now, L)
    assert laid.states[a.no].state == "aside" and "the map now says it itself" in laid.states[a.no].words and laid.values(p.name)["storeys"] == 3
    L.hand(book, p.name, "storeys", 5)
    assert WE.lay(now, L).values(p.name)["storeys"] == 5


def test_a_change_that_cannot_be_falls_back_to_the_one_under_it(book):
    p = next(p for p in H.houses(book) if p.values["roof"] != "flat")
    L = WE.Layer()
    good, = L.add([_row(book, p.name, "roof_look", "slate dark")], "a")
    bad, = L.add([_row(book, p.name, "roof_look", "gravel grey")], "b")
    laid = WE.lay(book, L)
    assert laid.values(p.name)["roof_look"] == "slate dark" and laid.states[bad.no].state == "aside" and laid.states[good.no].state == "laid"
    L.hand(book, p.name, "roof", "flat")                                    # now the slate cannot lie there: the user's roof stays
    laid = WE.lay(book, L)
    assert laid.values(p.name)["roof"] == "flat" and laid.states[good.no].state == "covered" and laid.states[bad.no].state == "laid"


def test_taken_away_covers_the_rest_but_never_what_the_user_made(book):
    p, q = H.houses(book)[:2]
    L = WE.Layer()
    w, g = L.add([_row(book, p.name, "walls", "brick red"), _row(book, p.name, "gone", True)], "a")
    laid = WE.lay(book, L)
    assert p.name in laid.gone and laid.states[w.no].state == "covered"
    L.hand(book, p.name, "care", "new")
    laid = WE.lay(book, L)
    assert p.name not in laid.gone and laid.states[g.no].state == "covered" and laid.states[w.no].state == "laid"


def test_things_and_fences_stand_only_where_they_may(book):
    p = H.houses(book)[0]
    rules = WE.Rules(book)
    door, edge = rules.ways[0][p.name][0]
    mid = (np_ := (door + edge) / 2).tolist()
    on_road = (edge + (edge - door) / math.dist(edge, door) * 2.5).tolist()
    free = rules.free_near("PALLET", *p.at)
    assert free is not None and rules.why_not_thing("PALLET", *free) == ""
    for at, word in ((p.at, "in House"), (mid, "front door"), (on_road, "street"), ((9999, 0), "outside")):
        assert word in rules.why_not_thing("PALLET", *at), (at, rules.why_not_thing("PALLET", *at))
    L = WE.Layer()
    a, b, c = L.add([_row(book, f"thing/t{k}", "put", {"what": "PALLET", "x": x, "y": y}) for k, (x, y) in enumerate((free, free, p.at))], "a")
    laid = WE.lay(book, L)
    assert [laid.states[r.no].state for r in (a, b, c)] == ["laid", "aside", "aside"] and "another thing" in laid.states[b.no].words
    m, = L.add([_row_on(laid, a.piece, "at", list(p.at))], "a")            # moved into a house: stays where it was
    laid = WE.lay(book, L)
    assert laid.states[m.no].state == "aside" and laid.things[0].x == free[0]
    # a fence across the way to a door: only with a gate
    d = (edge - door) / math.dist(edge, door)
    across = [(np_ + k * 3 * d[::-1] * (1, -1)).round(2).tolist() for k in (-1, 1)]
    why = rules.why_not_fence(across)
    assert "needs a gate at 3.0 m" in why, why
    assert rules.why_not_fence(across, [[3.0, 1.6]]) == ""
    assert "street" in rules.why_not_fence([mid, (edge + d * 9).tolist()])
    f, = L.add([_row(book, "fence/x", "put", {"style": "mesh", "points": across, "gates": [[3.0, 1.6]]})], "a")
    assert WE.lay(book, L).states[f.no].state == "laid"


def _row_on(laid, piece, field, to):
    return WE.make_row(laid.book, laid, piece, field, to, "x", "asked", "sure")


def test_things_along_a_street_leave_the_doors_free(book):
    s = max((p for p in book if p.kind == "street"), key=lambda p: p.size[0])
    L = WE.Layer()
    r, = L.add([_row(book, s.name, "along", {"thing": "TREE", "every": 10.0, "side": "left"})], "a")
    laid = WE.lay(book, L)
    assert 20 < len(laid.things) <= s.size[0] / 10 and laid.states[r.no].state == "laid" and "place" in laid.states[r.no].words
    rules = WE.Rules(book)
    assert all(rules.why_not_thing("TREE", t.x, t.y, t.turn) == "" for t in laid.things)
    A, B = s.segments()
    for t in laid.things:                                                  # all on the left
        d, on = WE_to(np_xy(t), A, B)
        i = int(d.argmin())
        v, w = B[i] - A[i], np_xy(t) - on[i]
        assert v[0] * w[1] - v[1] * w[0] > 0
    assert [(t.name, t.x) for t in WE.lay(book, L).things] == [(t.name, t.x) for t in laid.things]


def np_xy(t):
    import numpy as np
    return np.array([t.x, t.y])


def WE_to(p, A, B):
    from fresing_render.core.world_names import to_segments
    return to_segments(p, A, B)


# ------------------------------------------------------------------------------------------------------ on the place

def test_written_onto_the_place_and_found_there_again(village):
    pl, m, book = copy.deepcopy(village[0]), village[1], village[2]
    ps = [p for p in H.houses(book) if p.values["roof"] in ("gable", "hip") and p.sources["storeys"] == "guess"]
    p, q, g = ps[0], ps[1], ps[2]
    s = max((x for x in book if x.kind == "street"), key=lambda x: x.size[0])
    wood, field = next(x for x in book if x.kind == "trees"), max((x for x in book if x.kind in ("ground", "yard")), key=lambda x: x.area)
    rules = WE.Rules(book)
    before = {"wood": pl.terrain.channels["s_woods"].sum(), "rooms": len(pl.workshop.rooms)}
    L = WE.Layer()
    L.add([_row(book, p.name, "storeys", 3), _row(book, p.name, "walls", "brick red"), _row(book, p.name, "roof_look", "slate dark"),
           _row(book, p.name, "windows", ["WDW", "WWW", "W-W"], wall=p.front[0]), _row(book, q.name, "roof", "flat"), _row(book, g.name, "gone", True),
           _row(book, s.name, "surface", "concrete"), _row(book, s.name, "markings", "none"), _row(book, wood.name, "density", 0.0),
           _row(book, field.name, "ground", "gravel"), _row(book, p.name, "year", 1931)], "a")
    laid = WE.lay(book, L)
    assert laid.count()["laid"] == len(L.rows), laid.aside
    got = WE.write(laid, pl)
    assert not got.done  # still pending until the place is fitted
    assert len(pl.workshop.openings) == 8
    assert not [o for o in pl.workshop.openings if o.height > 1.9 and o.kind != "door"]
    place_fit.dress(pl.workshop)
    assert not W.check(pl.workshop)
    after = WE.catalogue(pl, m, book)
    v = after.pieces[p.name].values
    assert (v["storeys"], v["walls"], v["roof_look"]) == (3, "brick red", "tiles_pan dark")     # (no slate in the workshop: the nearest)
    assert after.pieces[q.name].values["roof"] == "flat" and g.name in after.gone and len(pl.workshop.rooms) == before["rooms"] - 1
    assert after.pieces[s.name].values["surface"] == "concrete" and after.pieces[s.name].values["markings"] == "none"
    assert pl.terrain.channels["s_woods"].sum() < before["wood"]
    x, y = field.at
    assert not [st for st in pl.terrain.stamps if st.KIND == "building" and st.id == f"bld {g.refs['rooms'][0]}"]
    assert set(after.pieces) == set(book.pieces) - {g.name}                 # nobody else lost a name
    others = [n for n in after.pieces if n.startswith("building/") and n not in (p.name, q.name)]
    assert all(after.pieces[n].values == book.pieces[n].values for n in others)
    got.finish(place_fit.work_out(lambda: pl))
    assert got.waits == {"year": 1, "roof_look": 1} and got.done["windows"] == 1 and got.done["gone"] == 1
    after = WE.catalogue(pl, m, after)
    # what the user then does in the tabs becomes rows of their own hand
    room = next(r for r in pl.workshop.rooms if r.id == q.refs["rooms"][0])
    room.roof, room.pitch = "hipped", 30.0
    mine = WE.hand_changes(after, WE.catalogue(pl, m, after))
    assert {(r.piece, r.field) for r in mine} >= {(q.name, "roof")} and {r.piece for r in mine} == {q.name} and all(r.by == "hand" for r in mine)
    L.add(mine, "hand")
    assert WE.lay(book, L).values(q.name)["roof"] == "hip"
    assert rules is not None


def test_the_letters_stand_as_seen_from_outside(village):
    pl, book = copy.deepcopy(village[0]), village[2]
    p = next(p for p in H.houses(book) if math.dist(*p.walls[0][2:]) > 7)
    n, face, a, b = p.walls[0]
    L = WE.Layer()
    L.add([_row(book, p.name, "windows", ["D---"], wall=n)], "a")
    laid = WE.lay(book, L)
    if laid.aside:
        pytest.skip(laid.aside[0][1])
    WE.write(laid, pl)
    ws = pl.workshop
    o = next(o for o in ws.openings if o.kind == "door")
    w = next(w for w in ws.walls if w.id == o.wall)
    q0, q1 = ws.nodes[w.a], ws.nodes[w.b]
    t = o.at / math.dist(q0, q1)
    at = (q0[0] + t * (q1[0] - q0[0]), q0[1] + t * (q1[1] - q0[1]))
    out = (math.sin(math.radians(face)), math.cos(math.radians(face)))
    left = (-out[1] * -1, out[0] * -1)                                      # the viewer looks at -out; their left hand
    look = (-out[0], -out[1])
    left = (-look[1], look[0])
    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    assert (at[0] - mid[0]) * left[0] + (at[1] - mid[1]) * left[1] > 1.0


def test_1000_changes_over_a_square_kilometre_of_town_in_under_a_second():
    m = mapdata.read(json.dumps(H.made.big("town", 1000.0).data()).encode())
    pl = real_place.make(m, H.made.LAT, H.made.LON, 1000.0, step=1.0)
    b = WE.catalogue(pl, m)
    r, hs, ss = random.Random(3), H.houses(b), [p for p in b if p.kind == "street"]
    rows = []
    while len(rows) < 1000:
        p = r.choice(hs)
        f = r.choice(("storeys", "walls", "roof", "windows", "year", "put", "gone", "along"))
        if f == "along":
            p = r.choice(ss)
        to = {"storeys": 3, "walls": "brick yellow", "roof": "hip", "windows": ["WDW", "WWW"], "year": 1930, "gone": True,
              "along": {"thing": "TREE", "every": 15.0},
              "put": {"what": "PALLET", "x": p.at[0] + r.uniform(-12, 12), "y": p.at[1] + r.uniform(-12, 12)}}[f]
        rows.append(_row(b, p.name if f != "put" else f"thing/p{len(rows)}", f, to, wall=p.front[0] if f == "windows" else ""))
    L = WE.Layer()
    L.add(rows, "a")
    took, yard = steady.best(lambda: WE.lay(b, L), 3)
    assert len(b.pieces) > 1200 and WE.lay(b, L).count()["laid"] > 500
    assert steady.scaled(took, yard) < 1.0, f"{took:.2f} s"


# ------------------------------------------------------------------------------------------------- values from outside

@pytest.mark.parametrize("field,to,word", [
    ("storeys", 0, "1 … 40"), ("storeys", 2.5, "whole"), ("storeys", True, "number"), ("storeys", float("nan"), "number"), ("storeys", 10 ** 400, "number"),
    ("walls", "brick <b>", ""), ("walls", "gold", ""), ("walls", 5, ""), ("walls", "brick red red red", ""), ("roof", "onion", "no roof"), ("care", None, "no care"),
    ("pitch", -3, "1 … 60"), ("gone", "yes", "yes or no"), ("windows", ["WQW"], "Q"), ("windows", [], "rows"), ("windows", ["W" * 81], "80"),
    ("windows", "WDW", "rows"), ("surface", "asphalt", "no 'surface'"), ("colour", 1, "no 'colour'"), ("number", -1, "0 …"), (["a"], 1, "There is no")])
def test_what_is_no_value_is_refused_in_a_sentence(book, field, to, word):
    p = H.houses(book)[0]
    with pytest.raises(WE.EditError) as e:
        _row(book, p.name, field, to, wall=p.front[0] if field == "windows" else "")
    assert word in str(e.value) and len(str(e.value)) < 1200


# ------------------------------------------------------------------------------------------------------------- the file

def _file(book, rows=None):
    p, q = H.houses(book)[:2]
    L = WE.Layer()
    L.add(rows or [_row(book, p.name, "walls", "brick red"), _row(book, q.name, "storeys", 3)], "a")
    L.hand(book, p.name, "care", "new")
    return L, WE.file_text(book, L.rows, {"ask": "make it nice", "helper": "workbench"})


def test_the_list_as_a_file_and_back(book, tmp_path):
    L, _t = _file(book)
    f = tmp_path / "run.frworld"
    WE.write_file(f, book, L.rows, {"ask": "make it nice"})
    got = WE.read_file(f, book)
    assert [r.to_data() for r in got.rows] == [r.to_data() for r in L.rows if r.by == "ai"] and not got.aside and got.run == {"ask": "make it nice"}
    assert f.read_text(encoding="utf-8").count("\n") >= 3                   # a row a line: a person can read it


def test_a_short_list_an_ai_wrote_by_hand_is_taken(book):
    p = H.houses(book)[0]
    d = {"fresing": "changes to a place", "format": 1, "place": {"lat": book.lat, "lon": book.lon},
         "rows": [{"piece": p.name, "field": "walls", "to": "brick red", "why": "seen", "source": "photo", "sure": "likely"},
                  {"piece": "building/w999999", "field": "walls", "to": "brick red"},
                  {"piece": p.name, "field": "walls", "to": "brick red", "by": "hand", "source": "hand"},
                  {"piece": p.name, "field": "windows", "to": ["W"], "wall": "999"},
                  {"piece": "thing/a", "field": "put", "to": {"what": "PALLET", "x": 0, "y": 0}}, {"piece": "thing/a", "field": "turn", "to": 30}]}
    got = WE.read_file(json.dumps(d).encode(), book)
    assert [(r.piece, r.field) for r in got.rows] == [(p.name, "walls"), ("thing/a", "put"), ("thing/a", "turn")]
    assert got.rows[0].at and got.rows[0].base and got.rows[0].was
    assert [w for w, _y in got.aside] == ["row 2", "row 3", "row 4"] and "hand" in got.aside[1][1]
    L = WE.Layer()
    out = L.add(got.rows, "r9")
    assert out[1].piece == out[2].piece == f"thing/r9.{out[1].no}"


@pytest.mark.parametrize("make", [
    lambda t: b"", lambda t: b"\xff\xfe", lambda t: b"[" * 100_000, lambda t: b"null", lambda t: t[:-30].encode(), lambda t: b"PK\x03\x04",
    lambda t: t.replace('"format": 1', '"format": 1, "format": 1').encode(), lambda t: t.replace('"format": 1', '"format": NaN').encode(),
    lambda t: t.replace('"format": 1', '"format": 2').encode(), lambda t: t.replace('"format": 1', '"format": 1, "run_me": "x"').encode(),
    lambda t: t.replace("44.0", "45.0", 1).encode(), lambda t: t.replace('"rows": [', '"rows": [' + "1," * 5001).encode(), lambda t: b" " * 2_000_001,
    lambda t: t.replace('"format": 1', '"format": 1' + "0" * 5000).encode()])
def test_what_is_no_list_is_refused_in_a_sentence(book, make):
    with pytest.raises(WE.WorldFileError) as e:
        WE.read_file(make(_file(book)[1]), book)
    assert 10 < len(str(e.value)) < 200


def test_5000_rows_by_chance_never_crash_and_break_no_rule(village):
    """A list full of nonsense and half-sense: every row ends as laid, covered or aside with a reason; what is laid keeps the rules."""
    pl, _m, book = village
    r = random.Random(5)
    names = [*book.pieces, "building/w0", "thing/a", "fence/b", "x", "", None, 7, "street/../w1", "tree/trees:3,4"]
    junk = [None, True, -1, 0, 1, 3, 1e9, float("inf"), "", "W", "brick red", "gable", "flat", "hip", "TREE", ["WDW"], ["W-", "WW"], [1, 2], {"what": "PALLET", "x": 1, "y": 1},
            {"thing": "TREE", "every": 10}, {"points": [[0, 0], [5, 5]], "style": "mesh"}, "concrete", "old", "bush", 0.5, 45, 1930, [[[[[[1]]]]]], {"a": {"b": {}}}]
    rows = []
    for _k in range(5000):
        n = r.choice(names)
        p = book.pieces.get(n) if isinstance(n, str) else None
        # Outside lists cannot supply hand-only fields. Keep them among the junk, but
        # draw the potentially valid rows from fields a list can actually change.
        if p is None or r.random() < 0.2:
            f = r.choice([*WE.FIELDS, "nonsense"])
        else:
            f = r.choice([k for k, q in WE.FIELDS.items() if k not in WE.HAND_ONLY and p.kind in q.kinds] or ["gone"])
        rows.append({"piece": n, "field": f, "to": r.choice(junk), "wall": r.choice(("", p.walls[0][0] if p and p.walls else "174")), "why": "x" * r.randint(0, 400)})
    text = json.dumps({"fresing": "changes to a place", "format": 1, "place": {"lat": book.lat, "lon": book.lon}, "rows": rows}).replace("Infinity", "1e999")
    got = WE.read_file(text.encode(), book)
    assert len(got.rows) + len(got.aside) == 5000 and len(got.rows) > 100 and all(w for _r, w in got.aside)
    L = WE.Layer()
    L.add(got.rows, "junk")
    laid = WE.lay(book, L)
    assert set(laid.states) == {q.no for q in L.rows} and all(w for _q, w in laid.aside)
    rules = WE.Rules(book, laid.gone, laid.values)
    for n in laid.changed:
        p = book.piece(n)
        if p is not None and p.kind == "building" and n not in laid.gone:
            assert rules.building_fault(p, laid.values(n)) is None
    pl2 = copy.deepcopy(pl)
    WE.write(laid, pl2)
    place_fit.dress(pl2.workshop)
    assert not [q for q in W.check(pl2.workshop) if q.stops][:3]
    from map_faults import faults
    assert W.to_data(W.from_data(d := W.to_data(pl2.workshop))) == d
    assert faults(pl2) == faults(pl)
