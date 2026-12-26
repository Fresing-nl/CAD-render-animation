"""Task 0624c: what the view tools for mezzanines, stairs and floor markings work out (core/workshop_mezz_view.py) –
pure Python, no Blender.

    ~/venv/bin/python -m pytest -q tests/test_workshop_mezz_view.py
"""

from __future__ import annotations

import math

import pytest

from fresing_render.core import workshop as W
from fresing_render.core import workshop_marks as MK
from fresing_render.core import workshop_mezz as MZ
from fresing_render.core import workshop_mezz_view as V


def _ws():
    return W.example()                       # hall 26 x 22 (pitched), shop 14 x 22 (flat); walls 0.3 m


def _with(ws, d):
    d = dict(d, id=d.get("id", MZ.new_id(ws)), rails=d.get("rails", "free"))
    ws.mezzanines = list(ws.mezzanines) + [d]
    return d


def _codes(ws):
    return [p.code for p in MZ.check(ws, W._Topo(ws)) if p.where[0] == "mezzanine"]


# ---------------------------------------------------------------------------------------------------------- snaps

def test_corners_catch_on_the_rooms_inner_faces_never_on_the_wall_centre():
    s = V.Snapper(_ws())
    c = s.snap((0.4, 0.3), 0.5)
    assert c.kind == "face corner" and c.point == pytest.approx((0.15, 0.15))
    f = s.snap((10.0, 21.6), 0.5)
    assert f.kind == "face" and f.point == pytest.approx((10.0, 21.85)) and f.along == pytest.approx((-1.0, 0.0))


def test_a_point_that_catches_nothing_lands_on_whole_5_cm_and_ctrl_keeps_it_as_it_is():
    s = V.Snapper(_ws())
    n = s.snap((7.123, 9.877), 0.2)
    assert n.kind == "none" and n.point == pytest.approx((7.1, 9.9))
    assert V.NoSnap.snap((7.123, 9.877), 0.2).point == (7.123, 9.877)


def test_columns_and_other_decks_catch_and_the_dragged_deck_is_left_out():
    ws = _ws()
    ws.columns.append(W.Column("c9", 12.0, 9.0))
    d = _with(ws, {"x": 6.0, "y": 6.0, "length": 4.0, "depth": 2.0, "turn": None, "deck": 3.0, "stairs": []})
    s = V.Snapper(ws)
    assert s.snap((12.1, 9.1), 0.3).kind == "column"
    assert s.snap((8.05, 7.0), 0.3).kind == "deck"
    assert V.Snapper(ws, skip=d["id"]).snap((8.05, 7.0), 0.3).kind == "none"


def test_plan_lines_catch_with_their_direction():
    s = V.Snapper(_ws(), [("A", 5.0, 5.0, 9.0, 8.0)])
    hit = s.snap((6.05, 5.7), 0.2)
    assert hit.kind == "line" and hit.along == pytest.approx((0.8, 0.6))


# ------------------------------------------------------------------------------------------------- Draw mezzanine

def test_two_corners_make_a_mezzanine_along_the_ridge_with_a_stair_that_fits():
    ws = _ws()
    rid, s = V.from_corners(ws, (0.15, 16.85), (14.15, 21.85))
    assert rid == "hall"
    assert s["turn"] is None and (s["length"], s["depth"]) == pytest.approx((14.0, 5.0))
    assert (s["x"], s["y"]) == pytest.approx((7.15, 19.35))
    assert s["stairs"] and s["stairs"][0]["edge"] == "front"      # the back and left edges stand against walls
    _with(ws, dict(s))
    assert not [c for c in _codes(ws) if c in V.STAIR_CODES + ("mezz_wall", "mezz_head", "mezz_room")]


def test_corners_clicked_the_other_way_round_give_the_same_deck():
    ws = _ws()
    a = V.from_corners(ws, (0.15, 16.85), (14.15, 21.85))
    b = V.from_corners(ws, (14.15, 21.85), (0.15, 16.85))
    assert a[1]["x"] == b[1]["x"] and a[1]["length"] == b[1]["length"] and a[1]["depth"] == b[1]["depth"]


def test_a_first_corner_on_a_slanted_line_turns_the_deck_along_it():
    ws = _ws()
    u = (0.8, 0.6)
    a = (6.0, 6.0)
    b = (a[0] + 5 * u[0] - 3 * u[1], a[1] + 5 * u[1] + 3 * u[0])
    _rid, s = V.from_corners(ws, a, b, along=u)
    assert s["turn"] == pytest.approx(math.degrees(math.atan2(0.6, 0.8)), abs=1e-3)
    assert (s["length"], s["depth"]) == pytest.approx((5.0, 3.0))
    pts, size = V.outline(ws, a, b, along=u)
    assert size == pytest.approx((5.0, 3.0)) and pts[2] == b


def test_a_wall_along_the_rooms_own_directions_keeps_the_deck_on_the_ridge():
    _rid, s = V.from_corners(_ws(), (2.0, 2.0), (8.0, 6.0), along=(0.0, -1.0))
    assert s["turn"] is None and (s["length"], s["depth"]) == pytest.approx((6.0, 4.0))


def test_a_deck_outside_the_rooms_or_too_small_is_refused_in_words():
    with pytest.raises(W.WorkshopError, match="in a room"):
        V.from_corners(_ws(), (50.0, 50.0), (55.0, 53.0))
    with pytest.raises(W.WorkshopError, match="at least 1 m"):
        V.from_corners(_ws(), (2.0, 2.0), (8.0, 2.5))


def test_the_deck_is_as_high_as_the_roof_leaves_head_room_for():
    ws = _ws()
    ws.room("shop").eaves = 4.5                                     # flat: 4.5 m to the roof's underside
    _rid, s = V.from_corners(ws, (27.0, 2.0), (33.0, 6.0))
    _with(ws, dict(s))
    assert s["deck"] < 3.2 and s["deck"] >= MZ.DECK_RANGE[0]
    assert "mezz_head" not in _codes(ws) and "stair_head" not in _codes(ws)


def test_a_deck_where_no_stair_fits_has_none_and_says_so():
    ws = _ws()
    _rid, s = V.from_corners(ws, (26.15, 0.15), (39.85, 21.0))       # the whole shop but a 0.85 m strip
    assert s["stairs"] == []
    _with(ws, dict(s))
    assert "no_stair" in _codes(ws)


# ------------------------------------------------------------------------------------------------------ Add stair

def _deck(ws):
    _rid, s = V.from_corners(ws, (0.15, 16.85), (14.15, 21.85))
    return _with(ws, dict(s, stairs=[]))


def test_the_nearest_edge_takes_the_stair_its_middle_on_whole_0_1_m():
    ws = _ws()
    d = _deck(ws)
    pl = V.stair_at(ws, (5.03, 16.7), 0.4)
    assert pl.mid == d["id"] and pl.stair == {"edge": "front", "at": pytest.approx(-2.1), "width": 1.0, "run": "out"}
    assert pl.why == "" and len(pl.loops) == 1 and len(pl.loops[0]) == 4


def test_a_stair_into_the_wall_is_red_with_the_reason():
    ws = _ws()
    _deck(ws)
    pl = V.stair_at(ws, (5.0, 21.8), 0.4)
    assert pl.stair["edge"] == "back" and "runs into the wall from" in pl.why


def test_a_stair_along_the_edge_has_its_landing_and_stays_on_the_edge():
    ws = _ws()
    _deck(ws)
    pl = V.stair_at(ws, (14.2, 16.8), 0.4, run="left")
    assert len(pl.loops) == 2                                         # flight and landing
    half = 7.0
    assert abs(pl.stair["at"]) + pl.stair["width"] / 2 <= half + 1e-9


def test_far_from_every_edge_nothing_is_pointed_at():
    ws = _ws()
    _deck(ws)
    assert V.stair_at(ws, (20.0, 5.0), 0.4) is None


def test_the_stair_a_tool_shows_is_the_one_the_check_then_accepts():
    ws = _ws()
    d = _deck(ws)
    pl = V.stair_at(ws, (8.0, 16.9), 0.4)
    d["stairs"].append(pl.stair)
    assert not [c for c in _codes(ws) if c in V.STAIR_CODES]


# ------------------------------------------------------------------------------------------------- Draw marking

def test_a_walkway_chain_ends_open_with_its_points():
    ch = V.MarkChain("walkway")
    for p in ((2.0, 3.0), (20.0, 3.0), (20.0, 10.0)):
        assert ch.click(p, 0.3) == "added"
    kind, pts, settings = ch.result()
    assert kind == "walkway" and pts == [[2.0, 3.0], [20.0, 3.0], [20.0, 10.0]] and settings == {}
    assert MK.Mark({"id": "mk1", "kind": kind, "points": pts, **settings}).ok


def test_a_click_on_the_first_point_closes_and_a_zone_needs_three():
    ch = V.MarkChain("zone")
    ch.click((1.0, 1.0), 0.3)
    ch.click((5.0, 1.0), 0.3)
    assert not ch.ready() and ch.click((1.1, 1.0), 0.3) == "added"     # two points: no closing yet
    ch.back()
    ch.click((5.0, 4.0), 0.3)
    assert ch.click((1.1, 1.1), 0.3) == "closed" and ch.ready()
    assert ch.result()[2] == {}                                       # a zone is closed by its kind
    line = V.MarkChain("line")
    for p in ((1.0, 1.0), (5.0, 1.0), (5.0, 4.0)):
        line.click(p, 0.3)
    assert line.click((1.0, 1.1), 0.3) == "closed" and line.result()[2] == {"closed": True}


def test_the_last_point_again_ends_the_chain_once_it_has_enough_points():
    ch = V.MarkChain("line")
    ch.click((1.0, 1.0), 0.3)
    assert ch.click((1.1, 1.0), 0.3).startswith("refused") and len(ch.points) == 1
    ch.click((5.0, 1.0), 0.3)
    assert ch.click((5.1, 1.0), 0.3) == "ended" and len(ch.points) == 2


def test_a_walkway_shows_its_two_edges():
    paths = V.mark_paths("walkway", [(0.0, 0.0), (10.0, 0.0)], False, width=1.2, line=0.1)
    assert len(paths) == 3
    ys = sorted(round(p[0][1], 3) for p in paths[1:])
    assert ys == [-0.65, 0.65]


# ------------------------------------------------------------------------------------------- drag a mezzanine

def test_the_deck_under_the_mouse_is_found_and_follows_on_whole_5_cm():
    ws = _ws()
    d = _with(ws, {"x": 10.0, "y": 10.0, "length": 4.0, "depth": 2.0, "turn": None, "deck": 3.0, "stairs": []})
    assert V.deck_at(ws, (11.0, 10.5)) == d["id"] and V.deck_at(ws, (15.0, 15.0)) == ""
    x, y, caught = V.dragged(ws, d["id"], (11.0, 10.5), (13.03, 9.98), 0.2)
    assert (x, y) == pytest.approx((12.05, 9.5)) and caught is None


def test_a_dragged_deck_catches_flush_on_a_wall_face():
    ws = _ws()
    d = _with(ws, {"x": 10.0, "y": 10.0, "length": 4.0, "depth": 2.0, "turn": None, "deck": 3.0, "stairs": []})
    snap = V.Snapper(ws, skip=d["id"])
    x, y, caught = V.dragged(ws, d["id"], (10.0, 10.0), (10.0, 20.7), 0.3, snap)
    assert caught is not None and caught.kind in ("face", "face corner")
    assert y + 1.0 == pytest.approx(21.85)                            # the back edge on the wall's face
