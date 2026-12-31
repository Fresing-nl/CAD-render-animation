"""Task 1018a: the styles as data – every file in the folder is whole, a wrong one is said in plain words – and rows,
streets and blocks. No Blender. A new style needs no change here: it is tried by itself."""

from __future__ import annotations

import copy
import json
import math

import pytest

from fresing_render.core import building as B
from fresing_render.core import building_check as C
from fresing_render.core import building_gen as G
from fresing_render.core import building_kinds as K
from fresing_render.core import building_rows as R
from fresing_render.core import building_shape as S
from fresing_render.core import building_styles as ST

STYLES = ST.ids()


# ---- the files

@pytest.mark.parametrize("style", [ST.BASE, *STYLES])
def test_a_style_is_whole(style):
    d = ST.raw(style)
    assert ST.problems(d) == []
    assert d["sources"] and all(isinstance(s, str) and len(s) > 20 for s in d["sources"])
    assert set(d["never_beside"] if style != ST.BASE else []) <= set(STYLES)


def test_the_kinds_are_whole():
    for k, v in K.KINDS.items():
        assert ST.spec_problems(v, k, set(B.LETTERS)) == []
    assert set(K.LEAST) == set(K.KINDS)


@pytest.mark.parametrize("style", STYLES)
def test_a_style_builds_every_kind_without_a_fault(style):
    for k in K.kinds(style):
        for n in range(40):
            b = G.make(k, n, style)
            assert C.check(b) == [], (k, n)
            for slot, look in b.looks.items():
                assert ST.look_problem(slot, look) == ""


def test_the_first_two_styles_have_nothing_in_common():
    a, b = G.make("row", 5, "nl_thirties"), G.make("row", 5, "it_old_town")
    assert all(a.looks[s] != b.looks[s] for s in ("wall", "roof", "trim", "base", "rail", "gutter"))
    assert a.parts[0].roof.pitch > 2 * b.parts[0].roof.pitch
    assert ST.piece(a, "W")["leaves"] != ST.piece(b, "W")["leaves"]
    assert "box" in ST.piece(G.make("semi", 1, "nl_thirties"), "e") and ST.piece(b, "W")["shutters"] != "none"


def broken(**change) -> list:
    d = copy.deepcopy(ST.raw("nl_thirties"))
    for path, v in change.items():
        *way, last = path.split("__")
        at = d
        for w in way:
            at = at[int(w) if w.isdigit() else w]
        at[last] = v
    return ST.problems(d)


@pytest.mark.parametrize("change, words", [
    ({"windows": 1}, "'windows' is unknown at the top"), ({"id": "Neat Style"}, "small letters"), ({"places": ["Holland"]}, "country codes"),
    ({"openings__W__leafs": 2}, "'leafs' is unknown"), ({"openings__W__w": "wide"}, "a number, or two"), ({"openings__z": {"w": 1}}, "needs kind, w, h and sill"),
    ({"openings__W__lintel": "wood"}, "'wood' is unknown"), ({"openings__e__box__form": "triangle"}, "'triangle' is unknown"),
    ({"details__eaves": "big"}, "'big' is unknown"), ({"colours__0__wall": "brick"}, "has no colour"), ({"colours__0__wall": "gold red"}, "'gold' is unknown"),
    ({"colours__0__wall": "limewash #D9A441"}, "is no colour"), ({"colours": []}, "a list of colour sets"), ({"kinds__castle": {}}, "no kind 'castle'"),
    ({"kinds__row__roofs": {"onion": 1}}, "'onion' is unknown"), ({"kinds__row__rows": [{"put": "Q"}]}, "puts 'Q'"),
    ({"kinds__row__rows": [{"put": "W", "at": "left"}]}, "'left' is unknown"), ({"life": {"dragon": 1}}, "'dragon' is unknown"),
    ({"settings": ["moon"]}, "'moon' is unknown"), ({"years": [1940, 1920]}, "the least and the most")])
def test_a_wrong_style_is_said(change, words):
    assert any(words in x for x in broken(**change)), broken(**change)


def test_a_new_kind_and_a_new_version_come_with_the_style(monkeypatch):
    d = copy.deepcopy(ST.raw("nl_thirties"))
    d["version"], d["name"] = 2, "Dutch, the thirties, better"
    d["kinds"]["windmill"] = {"like": "church", "shape": "octagon", "w": [8, 9], "taper": [0.6, 0.65], "h": [11, 13], "roofs": {"spire": 1}, "pitch": [40, 45],
                              "without": ["tower", "choir"]}
    old = G.make("row", 3, "nl_thirties")
    monkeypatch.setattr(ST, "_raw", {**ST._files(), ("nl_thirties", 2): d})
    monkeypatch.setattr(ST, "_got", {})
    monkeypatch.setattr(K, "_got", {})
    assert ST.problems(d) == [] and ST.newest("nl_thirties") == 2
    mill = G.make("windmill", 4, "nl_thirties")
    assert mill.made["style_version"] == 2 and len(mill.parts) == 1 and len(mill.parts[0].outline) == 8 and mill.parts[0].taper < 0.7
    assert C.check(mill) == []
    assert B.to_data(G.make("row", 3, "nl_thirties", style_version=1)) == B.to_data(old)
    assert G.again(old).made["style_version"] == 1                        # a building keeps the version it was made with


def test_what_fits_where():
    assert ST.fitting("row", "NL", 1934)[0][0] == "nl_thirties" and ST.fitting("row", "NL-NH")
    assert not any(i == "nl_thirties" for i, _s in ST.fitting("row", "IT")) and not any(i == "nl_thirties" for i, _s in ST.fitting("row", "NL", 1990))
    assert not ST.stand_together("nl_thirties", "it_old_town") and not ST.stand_together("it_old_town", "nl_thirties")


def test_a_kind_the_style_does_not_know_keeps_its_own_shape():
    for n in range(20):
        b = G.make("petrol", n, "it_old_town")
        assert b.parts[0].roof.type == "flat" and "limewash" not in b.looks["wall"] and ST.piece(b, "W").get("shutters", "none") == "none"


# ---- rows, streets, blocks

def frame(b, q) -> list:
    return S.in_frame(q, b.at, b.turn)


def sound(bs) -> None:
    """No fault, no house in another, and no window into a neighbour's wall."""
    shapes = [B.outline(b) for b in bs]
    for i, b in enumerate(bs):
        near = []
        for j, x in enumerate(bs):
            if i != j and math.dist(b.at, x.at) < 90:
                near += [(frame(b, q), B.eaves(p) + x.level - b.level) for q, p in zip(shapes[j], [p for p in x.parts if not p.on])]
        assert C.check(b, near) == [], (i, b.kind, b.made["number"])


@pytest.mark.parametrize("style", STYLES)
@pytest.mark.parametrize("kind", ["row", "semi", "shop"])
def test_a_row(style, kind):
    s = K.spec(kind, style)
    for n in range(8):
        bs = R.row(n, kind, style)
        lo, hi = G._pair(s["group"])
        assert lo <= len(bs) <= hi
        sound(bs)
        for a, b in zip(bs, bs[1:]):
            assert any(w.role == "party" for w in a.parts[0].walls)
            wide = max(x for p in a.parts for x, _y in p.outline)
            assert b.at[0] == pytest.approx(a.at[0] + wide)
            if not s["alike"]:
                assert a.looks["wall"] != b.looks["wall"] or len({str(c["wall"]) for c in s["colours"]}) < 3
        if s["alike"]:
            assert len({b.looks["wall"] for b in bs}) == 1 and len({b.parts[0].roof.pitch for b in bs}) == 1
            assert len({b.made["number"] for b in bs}) == len(bs)


def test_a_row_of_many_differs_only_in_what_is_each_ones_own():
    bs = R.row(11, "row", "nl_thirties", count=20)
    assert len({b.looks["door"] for b in bs}) > 1 and len({b.care for b in bs}) > 1
    assert len({str(sorted(b.parts[0].walls[0].rows)) for b in bs[1:-1]}) <= 2                     # as drawn, and turned round


def test_a_street():
    for n in range(4):
        path = [(0, 0), (90, 5), (140, 60), (135, 130)]
        s = R.street(path, n, kinds={"row": 3, "semi": 1, "detached": 1}, place="NL", year=1934, setting="town")
        assert len(s.buildings) > 20 and s.left_out == []
        sound(s.buildings)
        for b in s.buildings:
            for q in B.outline(b):
                assert min(S.to_edge(c, *e)[0] for c in q for e in zip(path, path[1:])) > 4.4       # off the road
            front = S.in_world([(0, 0), (0, -30)], b.at, b.turn)
            assert min(S.to_edge(front[1], *e)[0] for e in zip(path, path[1:])) < 30                # it looks at the road
        assert [B.to_data(b) for b in s.buildings] == [B.to_data(b) for b in R.street(path, n, kinds={"row": 3, "semi": 1, "detached": 1},
                                                                                     place="NL", year=1934, setting="town").buildings]


def test_a_street_of_an_old_town_is_closed():
    """The rows stand against each other: no window in the walls where two of them meet."""
    for n in range(4):
        bs = R.street([(0, 0), (70, 0), (110, 30)], n, kinds={"row": 2, "shop": 1}, styles="it_old_town", width=7).buildings
        assert len(bs) > 18
        sound(bs)


def test_nothing_stands_on_what_is_kept_clear():
    pond = S.rect(20, 5, 50, 40)
    s = R.street([(0, 0), (80, 0)], 3, styles="nl_thirties", clear=[pond])
    assert s.buildings and not any(S.overlap(q, pond) for b in s.buildings for q in B.outline(b))


def test_the_styles_of_a_street():
    got = [R.choose_styles(n, {"nl_thirties": 1, "it_old_town": 1}, {"row": 1}) for n in range(20)]
    assert all(len(m) == 1 for m in got)                                 # these two never stand together
    assert all(sum(v for _i, v in m) == pytest.approx(1) for m in got)


@pytest.mark.parametrize("style", STYLES)
def test_a_city_block(style):
    for n, o in enumerate([S.rect(0, 0, 70, 55), [(0, 0), (80, 4), (74, 66), (-6, 58)], [(0, 0), (90, 0), (90, 80), (50, 80), (50, 60), (0, 60)]]):
        bs = R.block(o, n, kinds={"shop": 1}, style=style, chamfer=3.0 if n == 1 else 0.0)
        sound(bs)
        assert sum(b.made.get("fronts", [0]) != [0] for b in bs) == len(o)                           # a corner house at every corner
        corners = [b for b in bs if len(b.made["fronts"]) > 1]
        assert all(sum(w.role == "front" and any(set(r) - {"-"} for r in w.rows) for w in b.parts[0].walls) >= 2 for b in corners)
        front = sum(S.length(B.wall_edges(b.parts[0])[i]) for b in bs for i in b.made["fronts"])
        assert front == pytest.approx(sum(map(S.length, S.edges(o))), rel=0.03)                     # closed on every side


def test_a_block_that_is_too_small_is_said():
    with pytest.raises(B.BuildingError, match="too small|too narrow"):
        R.block(S.rect(0, 0, 22, 20), 1, style="it_old_town")


def test_a_house_of_a_row_made_again_keeps_its_place():
    b = R.row(4, "row", "nl_thirties", at=(100, 50), turn=30)[2]
    assert G.change(b, "name", "Mine").looks == b.looks == G.change(b, "storeys", 2).looks
    c = G.again(G.change(b, "main/0/1/0", "B"))
    assert (c.at, c.turn) == (b.at, b.turn) and c.parts[0].outline == b.parts[0].outline
    assert [w.role for w in c.parts[0].walls] == [w.role for w in b.parts[0].walls]
    assert json.dumps(B.to_data(c))


# ---- what the third style, written from the note alone, brought to light (task 1018a)

def test_a_pair_is_two_houses_turned_to_each_other():
    for n in range(30):
        bs = R.row(n, "semi", "gb_thirties", count=6)
        assert len(bs) == 2
        doors = [next(o for p in b.parts for i, w in enumerate(p.walls) if w.role == "front" for o in B.openings(b, p, i) if o.kind == "door") for b in bs]
        assert doors                                                       # every house has its door to the street
        for b in bs:                                                       # the floors of the gabled part lie level with the house's
            for p in b.parts:
                if p.id == "front_gable":
                    assert B.floors(p)[:2] == pytest.approx(B.floors(b.parts[0])[:2])


def test_a_shop_keeps_its_window_when_it_has_no_other_door():
    for style in STYLES:
        for n in range(30):
            for b in R.row(n, "shop", style):
                assert any(b.openings[c].kind == "shop" for c in b.parts[0].walls[0].rows[0] if c in b.openings), (style, n)


def test_a_part_with_looks_of_its_own_and_styles_as_a_list(monkeypatch):
    d = copy.deepcopy(ST.raw("gb_thirties"))
    d["version"] = 2
    part = d["kinds"]["detached"]["parts"][0]
    part["chance"], part["looks"] = 1, {"wall": "half_timber white black"}
    d["openings"]["e"]["box"].update(look="gable", roof="gable")
    d["openings"]["D"]["recess"] = 0.8
    assert ST.problems(d) == []
    monkeypatch.setattr(ST, "_raw", {**ST._files(), ("gb_thirties", 2): d})
    monkeypatch.setattr(ST, "_got", {})
    monkeypatch.setattr(K, "_got", {})
    b = G.make("detached", 1, "gb_thirties")
    assert next(p for p in b.parts if p.id == "front_gable").looks["wall"] == "half_timber white black"
    assert C.check(b) == [] and B.to_data(B.from_data(B.to_data(b))) == B.to_data(b)
    part["looks"] = {"wall": "half_timbre white"}
    assert ST.problems(d)
    assert R.street([(0, 0), (60, 0)], 2, styles=["nl_thirties"]).buildings
