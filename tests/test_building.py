"""Task 1018a: the form of a building, its roofs, its numbers and what a hand changes. No Blender."""

from __future__ import annotations

import json
import math
import os
from pathlib import Path

import pytest

from fresing_render.core import building as B
from fresing_render.core import building_check as C
from fresing_render.core import building_gen as G
from fresing_render.core import building_kinds as K
from fresing_render.core import building_life as L
from fresing_render.core import building_roof as BR
from fresing_render.core import building_shape as S
from fresing_render.core import building_styles as ST
from tests import steady

GOLDEN = Path(__file__).parent / "data" / "building_golden.json"
STYLES = ST.ids()
SHAPES = {
    "L": [(0, 0), (12, 0), (12, 8), (6, 8), (6, 16), (0, 16)],
    "T": [(0, 0), (18, 0), (18, 8), (12, 8), (12, 17), (6, 17), (6, 8), (0, 8)],
    "U": [(0, 0), (24, 0), (24, 18), (17, 18), (17, 9), (7, 9), (7, 18), (0, 18)],
    "skewed": [(0, 0), (13, 2), (11, 12), (-1, 10)],
}


def data(b) -> dict:
    return json.loads(json.dumps(B.to_data(b)))


def seen(faces) -> float:
    return sum(C._seen(f.points) for f in faces if f.kind != "gable")


# ---- the form

@pytest.mark.parametrize("style", STYLES)
def test_every_kind_to_data_and_back(style):
    for k in K.kinds(style):
        for n in range(6):
            b = G.make(k, n, style)
            d = data(b)
            assert B.to_data(B.from_data(d)) == d
            assert C.check(B.from_data(d)) == []


def test_a_house_is_small():
    sizes = [len(json.dumps(B.to_data(G.make("row", n, "nl_thirties")), separators=(",", ":"))) for n in range(50)]
    assert sum(sizes) / 50 < 1700


def test_later_keys_are_kept_and_a_later_format_is_said():
    d = data(G.make("row", 1, "nl_thirties"))
    d["rooms"] = {"a": 1}
    assert B.to_data(B.from_data(d))["rooms"] == {"a": 1}
    d["format"] = B.FORMAT + 1
    with pytest.raises(B.BuildingError, match="newer version"):
        B.from_data(d)


def test_windows_stand_where_the_letters_say():
    b = B.Building(openings={"W": B.Opening("window", 1.0, 1.4, 0.9), "S": B.Opening("shop", 1.0, 2.5, 0.0, 0.8)},
                   parts=[B.Part("main", S.rect(0, 0, 9.6, 8), heights=[4, 3], base=0.5,
                                 walls=[B.Wall("front", ["SS", "W-W"], margin=0.3)] + [B.Wall() for _ in range(3)])])
    got = B.openings(b, b.parts[0], 0)
    assert [(o.letter, o.storey, o.bay) for o in got] == [("S", 0, 0), ("S", 0, 1), ("W", 1, 0), ("W", 1, 2)]
    assert got[0].u1 - got[0].u0 == pytest.approx(0.8 * 4.5)
    assert got[2].u0 == pytest.approx(0.3 + 1.5 - 0.5) and got[2].z0 == pytest.approx(0.5 + 4 + 0.9)
    assert got[3].slot("main", 0) == "main/0/1/2"


# ---- roofs

@pytest.mark.parametrize("roof", [k for k in B.ROOFS if k != "flat"])
def test_a_roof_covers_its_outline_once(roof):
    for o in (S.rect(0, 0, 9, 14), *SHAPES.values()):
        p = B.Part("main", o, roof=B.Roof(roof, 40, cut=0.6 if roof == "halfhip" else 1.5, pitch2=20))
        if len(o) == 4:
            p.roof.ends = [0, 2] if roof in ("gable", "barrel") else []
            p.roof.halves = [0, 2] if roof == "halfhip" else []
        faces = B.roof_faces(p)
        assert faces, (roof, o)
        assert seen(faces) == pytest.approx(S.area(o), rel=1e-3)
        assert min(z for f in faces for *_xy, z in f.points) == pytest.approx(B.eaves(p), abs=1e-6)


def test_a_gable_roof_has_its_height():
    p = B.Part("main", S.rect(0, 0, 8, 12), roof=B.Roof("gable", 45, [0, 2]))
    assert B.roof_height(p) == pytest.approx(4.0)
    p.roof.pitch = 60
    assert B.roof_height(p) == pytest.approx(4 * math.tan(math.radians(60)))


def test_a_roof_round_a_yard():
    p = B.Part("main", S.rect(0, 0, 40, 30), [S.cw(S.rect(10, 10, 30, 20))], roof=B.Roof("hip", 35))
    assert seen(B.roof_faces(p)) == pytest.approx(40 * 30 - 200, rel=1e-4)
    assert B.roof_height(p) == pytest.approx(5 * math.tan(math.radians(35)), rel=1e-3)


def test_a_spire_ends_in_one_point():
    for ring in (S.rect(0, 0, 4, 5), S.ring(0, 0, 3, 16)):
        faces = B.roof_faces(B.Part("tower", ring, roof=B.Roof("spire", 70)))
        assert len(faces) == len(ring) and len({f.points[2] for f in faces}) == 1


def test_height_at():
    p = B.Part("main", S.rect(0, 0, 10, 10), heights=[3], roof=B.Roof("hip", 45))
    assert BR.height_at(B.roof_faces(p), 2, 5) == pytest.approx(5.0)


# ---- the number

def _golden() -> dict:
    out = {}
    for st in ("nl_thirties", "it_old_town"):
        for k in K.KINDS:
            out[f"{k} {st} 217"] = B.to_data(G.make(k, 217, st))
    for name, o in SHAPES.items():
        out[f"detached {name}"] = B.to_data(G.make("detached", 5, "nl_thirties", outline=o, fronts=[0]))
    out["turned"] = B.to_data(G.make("semi", 9, "nl_thirties", mirror=True))
    out["wishes"] = B.to_data(G.make("shop", 9, "it_old_town", fixed={"storeys": 5, "roof": "hip", "year": 1800}))
    return out


def test_the_same_number_is_the_same_building_for_ever():
    """The first release that shows buildings makes this file final: from then on it only grows. Until then a better rule
    may write it again: FRESING_WRITE_GOLDEN=1."""
    now = json.loads(json.dumps(_golden()))
    if os.environ.get("FRESING_WRITE_GOLDEN"):
        GOLDEN.write_text(json.dumps(now, ensure_ascii=False, separators=(",", ":")).replace('},"', '},\n"') + "\n", encoding="utf-8")
    kept = json.loads(GOLDEN.read_text(encoding="utf-8"))
    assert set(kept) == set(now)
    assert [k for k in kept if kept[k] != now[k]] == []


def test_other_numbers_are_other_buildings():
    for st in STYLES:
        for k in ("row", "detached", "shop", "flats", "church", "farm"):
            got = {json.dumps({**B.to_data(G.make(k, n, st)), "name": "", "made": 0}) for n in range(60)}
            assert len(got) == 60, (st, k)


def test_10_000_buildings_in_20_seconds():
    kinds = list(K.KINDS)

    def work():
        for n in range(400):
            G.make(kinds[n % len(kinds)], n, STYLES[n % len(STYLES)])
    work()
    t, y = steady.best(work, 3)
    assert steady.scaled(t, y) * 25 < 20


# ---- wishes and hands

def test_wishes_hold():
    for n in range(30):
        b = G.make("row", n, "nl_thirties", fixed={"storeys": 4, "w": 5.4, "d": 9.0, "roof": "flat", "year": 1931, "care": "old"})
        assert len(b.parts[0].heights) == 4 and b.parts[0].roof.type == "flat" and (b.year, b.care) == (1931, "old")
        assert b.parts[0].outline[2] == (5.4, 9.0)


@pytest.mark.parametrize("bad, words", [({"storeys": 0}, "from 1 to 40"), ({"storeys": 2.5}, "whole"), ({"roof": "onion"}, "flat"),
                                        ({"colour": 1}, "cannot be fixed"), ({"w": True}, "width")])
def test_a_wrong_wish_is_said(bad, words):
    with pytest.raises(B.BuildingError, match=words):
        G.make("row", 1, "nl_thirties", fixed=bad)


def test_a_wish_in_one_group_leaves_the_others():
    a, b = G.make("detached", 8, "nl_thirties"), G.make("detached", 8, "nl_thirties", fixed={"pitch": 47.0})
    assert a.looks == b.looks and a.openings == b.openings and [w.rows for w in a.parts[0].walls] == [w.rows for w in b.parts[0].walls]


def test_changes_by_hand_survive_again_and_are_named():
    b = G.make("row", 217, "nl_thirties")
    b = G.change(b, "main/0/1/0", "B")
    b = G.change(b, "looks/wall", "brick yellow")
    b = G.change(b, "openings/W/head", "round")
    b = G.change(b, "things/main/0/1/1", "awning")
    b = G.change(b, "storeys", 3)
    assert len(b.parts[0].heights) == 3 and b.parts[0].walls[0].rows[1][0] == "B"
    for _ in range(5):
        b = G.again(b)
    assert b.made["number"] == 222 and b.looks["wall"] == "brick yellow" and b.openings["W"].words["head"] == "round"
    assert len(b.parts[0].heights) == 3
    assert "Front, 1st floor, bay 1: balcony door" in G.said(b) and "Looks wall: brick yellow" in G.said(b)
    assert any(t.what == "awning" and t.slot == "main/0/1/1" for t in L.things(b)) or "things/main/0/1/1" in b.dropped
    assert C.check(b) == []


def test_a_change_that_no_longer_fits_is_kept_and_comes_back():
    b = G.change(G.make("row", 3, "nl_thirties", fixed={"storeys": 3}), "main/0/2/0", "B")
    low = G.change(b, "storeys", 2)
    assert low.edits == {} and low.dropped == {"main/0/2/0": "B"}
    assert G.said(low) == ["No longer fits: Front, 2nd floor, bay 1: balcony door"]
    assert G.change(low, "storeys", 3).edits == {"main/0/2/0": "B"}


@pytest.mark.parametrize("path, value", [("main/0/9/0", "W"), ("main/9/0/0", "W"), ("main/0/0/99", "W"), ("main/0/0/0", "?"), ("nothing", 1),
                                         ("looks/wall", "gold"), ("openings/W/head", "star"), ("main/roof/overhang", "far"),
                                         ("plot/fence", "moat"), ("things/main/0/0/0", "ghost"), (7, 1), ("main/walls", [])])
def test_a_wrong_change_is_said(path, value):
    with pytest.raises(B.BuildingError):
        G.change(G.make("row", 1, "nl_thirties"), path, value)


def test_turned_round_is_the_mirror_image():
    for k in ("semi", "row", "detached", "station", "farm"):
        for n in range(12):
            a, b = G.make(k, n, "nl_thirties"), G.make(k, n, "nl_thirties", mirror=True)
            wide = max(x for p in a.parts for x, _y in p.outline)
            assert C.check(b) == [], (k, n)
            for p, q in zip(a.parts, b.parts):
                assert {(round(wide - x, 3), y) for x, y in p.outline} == set(q.outline)
                front = S.length(B.wall_edges(a.parts[0])[0])
                one = sorted((o.z0, front - o.u0) for o in B.openings(a, a.parts[0], 0))
                assert [v for q_ in one for v in q_] == pytest.approx([v for o in sorted((o.z0, o.u1) for o in B.openings(b, b.parts[0], 0)) for v in o],
                                                                  abs=0.01)
                assert B.roof_height(p) == pytest.approx(B.roof_height(q), abs=0.01)


# ---- a given outline

@pytest.mark.parametrize("name", SHAPES)
def test_any_outline(name):
    for st in STYLES:
        for k in ("detached", "shop", "flats", "school", "farm", "office"):
            for n in range(4):
                b = G.make(k, n, st, outline=SHAPES[name], fronts=[0])
                assert C.check(b) == [], (k, n, st)


@pytest.mark.parametrize("outline, words", [([(0, 0), (1, 0)], "corners"), ([(0, 0), (9, 9), (9, 0), (0, 9)], "crosses|area"),
                                            (S.rect(0, 0, 30, 2), "too thin"), (S.rect(0, 0, 3, 3), "too small"), ("house", "no list"),
                                            (S.rect(1e6, 0, 1e6 + 9, 9), "too far")])
def test_what_cannot_be_built_on_is_said(outline, words):
    with pytest.raises(B.BuildingError, match=words):
        G.make("detached", 1, "nl_thirties", outline=outline)


def test_no_window_looks_into_a_neighbour():
    house = S.rect(0, 0, 8, 10)
    for n in range(40):
        near = [(S.rect(8, 0, 16, 10), 5.0), (S.rect(-9.2, 0, -1.2, 10), 0.0)]
        b = G.make("shop", n, "it_old_town", outline=house, fronts=[0], neighbours=near, fixed={"storeys": 4})
        assert C.check(b, near) == []
        assert b.parts[0].walls[1].role == "party" and not any(B.openings(b, b.parts[0], i) for i in (1, 3))


# ---- age, care, life

def test_life_belongs_to_the_number_and_the_care():
    b = G.make("flats", 12, "it_old_town")
    assert L.things(b) == L.things(B.from_data(data(b)))
    many = {c: sum(len([t for t in L.things(G.make("flats", n, "it_old_town", fixed={"care": c})) if t.what in ("boarded", "broken pane")])
                   for n in range(20)) for c in B.CARE}
    assert many["new"] == many["renovated"] == 0 < many["run down"]
    dirt = [L.wear(G.make("row", 4, "nl_thirties", fixed={"care": c}))["dirt"] for c in ("new", "lived in", "old", "run down")]
    assert dirt == sorted(dirt)


def test_everything_added_hangs_on_something_that_is_there():
    for k in K.KINDS:
        for n in range(15):
            b = G.make(k, n, "it_old_town", fixed={"care": "run down"})
            for t in L.things(b):
                p, *rest = t.slot.split("/")
                q = B.part(b, p)
                assert q is not None and 0 <= t.number < 1 and t.what in L.WHAT
                if len(rest) == 3:
                    assert t.slot in {o.slot(p, int(rest[0])) for o in B.openings(b, q, int(rest[0]))}


def test_behind_a_window():
    b = G.make("flats", 3, "nl_thirties")
    got = [L.behind(b, f"main/0/{s}/{k}") for s in range(3) for k in range(12)]
    assert len({g["curtain"] for g in got}) > 2 and any(g["lamp"] is None for g in got) and any(g["lamp"] for g in got)
    assert all(g["lamp"][0] < g["lamp"][1] for g in got if g["lamp"])


# ---- the check finds what is wrong

def _code(b, neighbours=()) -> set:
    return {f.code for f in C.check(b, neighbours) if f.grave}


def _row():
    return G.make("row", 217, "nl_thirties")


def test_the_check_says_what_is_wrong():
    b = _row()
    b.parts[0].walls[0].rows = ["W" * 9, "W" * 9]
    assert "wide" in _code(b)
    b = _row()
    b.openings["W"].h = 2.6
    assert "high" in _code(b)
    b = _row()
    for w in b.parts[0].walls:
        w.rows = [r.replace("D", "-").replace("X", "-") for r in w.rows]
    assert "door" in _code(b)
    b = _row()
    for w in b.parts[0].walls:
        w.rows = [w.rows[0], "-" * len(w.rows[1])] if w.rows else []
    assert "dark" in _code(b)
    b = _row()
    b.parts[0].outline = S.rect(0, 0, 2.2, 3.0)
    assert "stair" in _code(b)
    b = _row()
    b.parts[0].outline = [(0, 0), (5, 9), (5, 0), (0, 9)]
    assert _code(b) == {"outline"}
    b = _row()
    b.parts[0].roof.ends = [0, 1, 2, 3]
    assert "roof" in _code(b)
    b = _row()
    b.parts[0].walls[0].rows[1] = "D" + b.parts[0].walls[0].rows[1][1:]
    assert "air" in _code(b)
    b = _row()
    b.parts.append(B.Part("shed", S.rect(1, 1, 4, 4), walls=[]))
    assert "overlap" in _code(b)
    b = _row()
    b.parts[0].roof.dormers = [{"wall": 0, "at": 2.0, "w": 2.0, "h": 6.0, "form": "flat", "letter": "W"}]
    assert "dormer" in _code(b)
    assert _code(_row(), [S.rect(5, 0, 9, 9)]) >= {"neighbour"}


@pytest.mark.parametrize("what", [None, 7, "x", [], {}, {"parts": 5}, {"parts": [{}]}, {"parts": [{"outline": [[0, 0], [1, None], [1, 1]]}]},
                                  {"openings": {"W": ["window", float("nan"), 1, 1]}}])
def test_the_check_never_stops(what):
    got = C.check(what)
    assert got and all(isinstance(f.text, str) and f.text.endswith(".") for f in got)
