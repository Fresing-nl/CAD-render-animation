"""Task 1021a: the tools an AI gets for a real place – the gate, the arguments, the rules, the cards, the limits."""

import json
import math

import pytest
import world_help as H

from fresing_render.core import helper_tools as HT, world_edits as WE

WT = HT.family("world")
SEEN = {"why": "seen", "source": "photo", "sure": "likely"}
USUAL = {"why": "usual here", "source": "usual", "sure": "guess"}


@pytest.fixture(scope="module")
def book():
    return H.place("village")[2]


@pytest.fixture()
def s(book):
    return WT.WorldSession(book, WE.Layer(), HT.MemorySink(), HT.Run("make it better", id="r-1"))


def _accept(s):
    for c, card in s.sink.cards.items():
        if card["state"].startswith("waiting"):
            WT.accept(s.layer, card["proposals"], s.run.id, {"ask": s.run.ask})
            s.sink.accept(c)


def test_every_tool_is_there_and_strict(s):
    s.ai_level = HT.PICTURES
    assert len(WT.TOOLS) == 21 and {t.kind for t in WT.TOOLS} == {HT.READ, HT.CHANGE}
    assert not set(WT.BY_NAME) & set(HT.BY_NAME)
    for t in WT.TOOLS:
        assert callable(getattr(s, "t_" + t.name)) and 40 < len(t.description) < 500, t.name
        assert t.schema["additionalProperties"] is False
        assert "nonsense" in s.call(t.name, {"nonsense": 1})["refused"] or "missing" in s.call(t.name, {"nonsense": 1})["refused"]
        if t.kind == HT.CHANGE:
            assert "why" in t.schema["required"]
    assert s.sink.cards == {} and "There is no tool" in s.call("delete_everything", {})["refused"]
    for bad in (None, 5, ["world_near"], {}):
        assert "refused" in s.call(bad, {})
    for bad in ([], "x", 5):
        assert "refused" in s.call("world_summary", bad)


def test_the_gate(book):
    def session(level, client=False):
        return WT.WorldSession(book, WE.Layer(), HT.MemorySink(), HT.Run("x"), level, client, look=lambda *a: {"picture": a})
    assert "No AI" in session(HT.NO_AI).call("world_summary")["refused"]
    assert "picture" in session(HT.TEXT).call("world_look", {"x": 0, "y": 0, "direction": 0})["refused"]
    assert session(HT.PICTURES).call("world_look", {"x": 0, "y": 0, "direction": 370})["picture"][3] == 10
    assert "lock" in session(HT.TEXT, True).call("world_put", {"what": "PALLET", "x": 0, "y": 0, **SEEN})["refused"]
    assert "holds" in session(HT.TEXT, True).call("world_summary")
    assert WT.offered(HT.NO_AI, False) == [] == WT.offered(HT.TEXT, False, has_place=False)
    assert "world_look" not in [t.name for t in WT.offered(HT.TEXT, False)] and len(WT.offered(HT.PICTURES, False)) == 21
    s = WT.WorldSession(None, None, HT.MemorySink(), HT.Run("x"))
    assert "no real place" in s.call("world_summary")["refused"]


def test_looking_gives_names_and_says_known_or_guess(s, book):
    p = H.houses(book)[0]
    near = s.call("world_near", {"x": p.at[0], "y": p.at[1], "radius": 40, "kind": "building"})
    assert near["pieces"][0]["name"] == p.name and "(known)" in near["pieces"][0]["values"]["kind"] and "(guess)" in near["pieces"][0]["values"]["walls"]
    one = s.call("world_piece", {"piece": p.name})
    assert [w["wall"] for w in one["walls"]] == [w[0] for w in p.walls] and sum(w["faces_street"] for w in one["walls"]) == 1
    row = s.call("world_along", {"street": p.street})
    assert p.name in [e["name"] for e in row["along"]] or row["next"]
    assert {"value": "gable", "is": "gable"} in s.call("world_choices", {"field": "roof", "piece": p.name})["choices"]
    assert "no piece" in s.call("world_piece", {"piece": "building/w1x"})["refused"]
    json.dumps(s.log)                                                      # everything is plain data


def test_a_view_names_the_houses_and_only_the_walls_it_sees(s, book):
    p = H.houses(book)[0]
    _n, face, a, b = next(w for w in p.walls if w[0] == p.front[0])
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    x, y = mx + 7 * math.sin(math.radians(face)), my + 7 * math.cos(math.radians(face))
    seen = s.call("world_in_view", {"x": x, "y": y, "direction": (face + 180) % 360, "angle": 70})["seen"]
    e = next(e for e in seen if e["name"] == p.name)
    assert p.front[0] in [w["wall"] for w in e["walls_seen"]] and len(e["walls_seen"]) <= 2 and e["share_of_picture"] > 0.4
    away = s.call("world_in_view", {"x": x, "y": y, "direction": face, "angle": 70})["seen"]
    assert p.name not in [e["name"] for e in away]


def test_a_change_is_a_card_and_becomes_rows_only_when_accepted(s, book):
    p = H.houses(book)[0]
    out = s.call("world_change_building", {"pieces": [p.name], "walls": "brick red", "care": "old", **SEEN})
    assert out["state"] == "waiting for the user" and len(out["proposed"]) == 2 and len(s.layer) == 0
    assert "already" in s.call("world_change_building", {"pieces": [p.name], "walls": "brick red", **SEEN})["refused"]
    props = s.sink.all()
    assert all(tuple(q) == HT.PROPOSAL_KEYS and q["value"]["make"] == "world_edits" and "seen on a photo, likely" in q["why"] for q in props)
    assert s.call("world_changes", {"run": "this"})["changes"][0]["state"] == "waiting on a card"
    _accept(s)
    assert len(s.layer) == 2 and s.layer.rows[0].run == "r-1" and WE.lay(book, s.layer).values(p.name)["walls"] == "brick red"
    assert s.call("world_changes", {"run": "this"})["changes"][0]["state"] == "laid"
    out = s.call("world_take_back", {"run": "this", "why": "wrong"})
    assert "2 changes" in out["proposed"][0]
    _accept(s)
    assert WE.lay(book, s.layer).count() == {"laid": 0, "covered": 0, "aside": 0, "off": 2}


def test_a_refusal_says_why_and_what_would_fit(s, book):
    p = next(p for p in H.houses(book) if p.values["roof"] != "flat")
    say = lambda n, **a: s.call(n, {**a, **SEEN})["refused"]                # noqa: E731
    assert "flat roofs only" in say("world_change_building", pieces=[p.name], roof_look="gravel grey")
    assert "Free near there: (" in say("world_put", what="PALLET", x=p.at[0], y=p.at[1])
    assert p.front[0] in say("world_set_windows", piece=p.name, wall="1", rows=["W"])
    assert "letters fit" in say("world_set_windows", piece=p.name, wall=p.front[0], rows=["W" * 60])
    assert "ground floor" in say("world_set_windows", piece=p.name, wall=p.front[0], rows=["W", "D"])
    assert "There is no thing 'UNICORN'" in say("world_put", what="UNICORN", x=0, y=0)
    assert "world_near" in say("world_take_away", pieces=["building/w123456"])
    assert "both" in say("world_set_street", street=p.street, thing="TREE")
    assert "at least one value" in say("world_change_building", pieces=[p.name])
    assert "street" in say("world_change_building", pieces=[p.street], walls="brick red")
    assert "One photo" in say("world_change_building", pieces=[q.name for q in H.houses(book)[:9]], walls="brick red")
    assert "single houses" in say("world_change_many", street=p.street, walls="brick red")
    assert "'why'" in s.call("world_take_away", {"pieces": [p.name], **SEEN, "why": " \u202e "})["refused"]
    assert s.sink.cards == {}


def test_the_same_for_a_whole_street_is_one_card_and_leaves_what_a_photo_showed(s, book):
    p = H.houses(book)[0]
    n = len([q for q in book if q.kind == "building" and q.street == p.street and q.values["walls"] != "brick yellow"])
    s.call("world_change_building", {"pieces": [p.name], "walls": "brick red", **SEEN})
    s.call("world_change_many", {"street": p.street, "walls": "brick yellow", **USUAL})
    assert len(s.sink.cards) == 2 and len(s.sink.cards["card-2"]["proposals"]) == n - 1
    _accept(s)
    laid = WE.lay(book, s.layer)
    assert laid.values(p.name)["walls"] == "brick red" and laid.count()["laid"] == n
    assert "at most 200" in s.call("world_change_many", {"x": 0, "y": 0, "radius": 400, "walls": "brick red", **USUAL})["refused"]


def test_what_the_user_set_by_hand_is_left(s, book):
    p = H.houses(book)[0]
    s.layer.hand(book, p.name, "walls", "limewash white")
    assert "by hand" in s.call("world_change_building", {"pieces": [p.name], "walls": "brick red", **SEEN})["refused"]
    assert "by hand" in s.call("world_take_away", {"pieces": [p.name], **SEEN})["refused"]
    assert "only the user" in s.call("world_take_back", {"piece": p.name, "why": "x"})["refused"]


def test_a_thing_is_put_moved_turned_and_taken_away(s, book):
    p = H.houses(book)[0]
    rules = WE.Rules(book)
    x, y = next(q for k in range(60) if (q := rules.free_near("PALLET", p.at[0] + 3 + k, p.at[1] + 9, 30)) and not rules.why_not_thing("PALLET", *q))
    s.call("world_put", {"what": "PALLET", "x": x, "y": y, **USUAL})
    _accept(s)
    name = WE.lay(book, s.layer).things[0].name
    assert name == "thing/r-1.1" and s.call("world_near", {"x": x, "y": y, "radius": 3})["pieces"][-1]["name"] == name
    assert "Free near" in s.call("world_move", {"thing": name, "x": p.at[0], "y": p.at[1], **USUAL})["refused"]
    s.call("world_move", {"thing": name, "turn": 30, **USUAL})
    _accept(s)
    assert WE.lay(book, s.layer).things[0].turn == 30
    s.call("world_take_away", {"pieces": [name], **USUAL})
    _accept(s)
    assert WE.lay(book, s.layer).things == []


def test_a_run_has_limits_and_a_loop_ends(book):
    p, q, *_r = H.houses(book)
    s = WT.WorldSession(book, WE.Layer(), HT.MemorySink(), HT.Run("x"), HT.PICTURES, limits=WT.Limits(changes=5, calls=40, pictures=2, rounds=2),
                        look=lambda *a: {"ok": 1})
    assert "5 changes in 2 rounds" in s.limits.words()
    for k in range(3):
        assert "refused" not in s.call("world_near", {"x": 0, "y": 0, "radius": 50})
    assert "exactly this" in s.call("world_near", {"x": 0, "y": 0, "radius": 50})["refused"]
    looks = [s.call("world_look", {"x": k, "y": 0, "direction": 0}) for k in range(3)]
    assert "limit" in looks[2]["refused"] and "refused" not in looks[1]
    for k in range(4):
        assert "card" in s.call("world_change_building", {"pieces": [p.name], "walls": ("brick red", "brick yellow")[k % 2], **SEEN, "why": f"n{k}"})
    assert "4 times" in s.call("world_change_building", {"pieces": [p.name], "walls": "brick red", **SEEN})["refused"]
    assert "may still make 1 change" in s.call("world_change_building", {"pieces": [q.name], "walls": "brick red", "care": "old", **SEEN})["refused"]
    s.call("world_check")
    assert "card" in s.call("world_change_building", {"pieces": [q.name], "care": "old", **SEEN})
    s.call("world_check")
    assert "2 times" in s.call("world_change_building", {"pieces": [q.name], "care": "new", **SEEN})["refused"]
    while "refused" not in (out := s.call("world_changes")):
        pass
    assert "40 questions" in out["refused"]


def test_the_world_check_has_an_empty_stand_in(s, book):
    assert s.call("world_check")["count"] == 0 and "not in the app yet" in s.call("world_check")["note"]
    s.check = lambda: ["House 2 stands in a street"]
    assert s.call("world_check")["found"] == ["House 2 stands in a street"]


def test_a_card_from_elsewhere_is_not_accepted_as_changes():
    for bad in ({}, {"value": 1}, {"value": {"make": "joint"}}, {"value": {"make": "world_edits", "rows": [{"piece": "building/w1", "field": "care", "to": "old",
                                                                                                      "by": "hand", "source": "hand"}]}}):
        with pytest.raises(WE.EditError):
            WT.accept(WE.Layer(), [bad])
