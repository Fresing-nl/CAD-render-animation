"""Task 1021a: every piece of a place has a name that lasts."""

import math

import pytest
import world_help as H

from fresing_render.core import world_edits as WE

SIX = ("village", "port", "industrial", "river", "coast", "farmland")


@pytest.fixture(scope="module")
def village():
    return H.place("village")


@pytest.mark.parametrize("name", SIX)
def test_names_stay_under_200_small_changes_of_the_map(name):
    """Nodes moved, houses taken away and added, numbers of the map changed, streets split and renamed, the file in another
    order: what was there before keeps its name, five "Make again" of 40 changes each."""
    c = H.Changing(name, seed=7)
    _pl, m, book = c.book()
    first = c.truth(m, book)
    before, checked, lost = first, 0, []
    for _round in range(5):
        for _k in range(40):
            c.change()
        _pl, m, book = c.book(book)
        now = c.truth(m, book)
        for key, names in before.items():
            if key not in now:
                continue
            checked += 1
            if not names & now[key]:
                lost.append((key, names, now[key]))
        before = now
        assert len({p.name for p in book}) == len(book)
    # a street of the map may join another one or be cut out: a piece of it keeps the name; everything else always
    assert not [e for e in lost if e[0][0] != "street"], lost[:5]
    assert len([e for e in lost if e[0][0] == "street"]) <= 2, lost[:5]
    assert checked > 100
    still = [k for k in first if k in now and k[0] == "building"]
    assert still and all(first[k] & now[k] for k in still)          # also from the very first to the last


def test_a_name_says_what_and_which(village):
    _pl, _m, b = village
    for p in b:
        assert WE.NAME.fullmatch(p.name), p.name
        assert p.name.split("/")[0] == p.kind and p.words and b.piece(p.name) is p
    assert WE.say(b).startswith("301 buildings, 13 streets")


def test_the_same_map_gives_the_same_names_and_the_book_comes_back(village):
    pl, m, b = village
    again = WE.catalogue(pl, m)
    assert [p.name for p in again] == [p.name for p in b]
    assert [p.name for p in WE.catalogue(pl, m, b)] == [p.name for p in b]
    text = b.to_text()
    back = WE.Book.from_text(text)
    assert back.to_text() == text and len(text) < 60_000
    p, q = b.pieces["building/w19"], back.pieces["building/w19"]
    assert (p.values, p.walls, p.front, p.at) == (q.values, q.walls, q.front, q.at)
    assert [e[1].name for e in back.near(0, 0, 60)] == [e[1].name for e in b.near(0, 0, 60)]


def test_a_neighbour_taken_away_leaves_the_others_their_names(village):
    _pl, _m, b = village
    c = H.Changing("village")
    gone = next(p for p in H.houses(b) if len(b.near(*p.at, 25, ("building",))) >= 3)
    c.ways.pop(int(gone.name.split("/w")[1]))
    _pl2, _m2, now = c.book(b)
    assert gone.name not in now.pieces and gone.name in now.gone
    assert {p.name for p in b if p.kind == "building"} - {gone.name} == {p.name for p in now if p.kind == "building"}
    _pl3, _m3, back = H.Changing("village").book(now)      # it comes back: its old name
    assert gone.name in back.pieces and gone.name not in back.gone


def test_two_alike_on_one_place_are_told_apart_or_said():
    c = H.Changing("farmland")
    w = next(w for w in c.ways.values() if "building" in w.get("tags", {}))
    i = c._id()
    c.ways[i] = {**w, "id": i, "tags": {**w["tags"], H.TRUTH: "twin"}}
    _pl, m, b = c.book()
    names = [p.name for p in b if p.kind == "building"]
    assert len(names) == len(set(names))
    _pl, _m, again = c.book(b)
    assert [p.name for p in again if p.kind == "building"] and set(names) == {p.name for p in again if p.kind == "building"}


def test_another_place_does_not_inherit_names(village):
    pl, m, b = village
    far = WE.Book.from_text(b.to_text())
    far.lat += 0.01
    far.pieces["building/w19"].name = "building/w777"
    assert "building/w777" not in WE.catalogue(pl, m, far).pieces


def test_damaged_books_say_so(village):
    text = village[2].to_text()
    for bad in ("", "x", text[:50], text[:-9], "A" * 400, text.replace(text[100:140], "A" * 40)):
        with pytest.raises(WE.NameError_, match="damaged|newer"):
            WE.Book.from_text(bad)


def test_what_stands_near_and_along(village):
    b = village[2]
    p = H.houses(b)[0]
    assert b.near(*p.at, 30)[0][1] is p and b.near(*p.at, 30)[0][0] == 0.0
    ds = [d for d, q in b.near(*p.at, 80, ("building",))]
    assert ds == sorted(ds)
    row = b.along(p.street)
    assert p in [e[3] for e in row] and [e[0] for e in row] == sorted(e[0] for e in row)
    assert {e[1] for e in row} == {"left", "right"}


def test_a_wall_is_named_by_where_it_looks(village):
    b = village[2]
    for p in H.houses(b)[:40]:
        for name, face, a, c in p.walls:
            assert name.startswith(str(face))
            mx, my = (a[0] + c[0]) / 2, (a[1] + c[1]) / 2
            out = (mx + 0.3 * math.sin(math.radians(face)), my + 0.3 * math.cos(math.radians(face)))
            assert b.distance(p, *out) > 0.1                # the outer side lies outside
        assert p.front[0] in [w[0] for w in p.walls] and p.front[1] in b.pieces
