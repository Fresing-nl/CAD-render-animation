"""Task 0774: the helper's tool layer (core/helper_tools.py) – no Blender, no model, no network.

The 30 requests of study 0750 are replayed from tests/data/helper/asks.json against a fake project
(tests/helper_fake.py); each must give the expected cards or refusals. Then the gate (No AI, Text only + a picture
tool, the Client view + a changing tool), the four traps study 0750 found, the arguments and the proposal hand-over.
"""
from __future__ import annotations

import json
import math
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import helper_fake as HF  # noqa: E402
from fresing_render.core import helper_tools as H  # noqa: E402

ASKS = HF.load("asks.json")


# ------------------------------------------------------------------------------------------------ the 30 requests
@pytest.mark.parametrize("req", ASKS["requests"], ids=lambda r: f"ask{r['id']:02d}")
def test_recorded_request(req):
    s, rows = HF.replay(req, ASKS["sequences"])
    problems = [f"call {i + 1} {c[0]}: {p}" for i, (c, _out, p) in enumerate(rows) if p]
    assert not problems, "\n".join(problems)
    got = [[p["thing"], p["field"]] for p in s.sink.all()]
    assert got == req["proposals"], f"request {req['id']}: proposals {got}"
    assert all(c["state"] == "accepted" for c in s.sink.cards.values())


def test_thirty_requests_and_every_tool_used():
    reqs = ASKS["requests"]
    assert [r["id"] for r in reqs] == list(range(1, 31))
    used = {c[0] for r in reqs for c in HF.expand(r["calls"], ASKS["sequences"])}
    missing = {t.name for t in H.TOOLS} - used - {"list_notes", "note", "card_state", "view_picture", "film_still",
                                                   "propose_fix", "answer_note", "add_parts_to_joint"}
    assert not missing, missing        # the tools no request reaches have their own tests below


def test_request_11_keeps_the_users_stops():
    s, _rows = HF.replay(ASKS["requests"][10], ASKS["sequences"])
    j = s.project.joints()[0]
    assert [round(math.degrees(x), 3) for x in j["limits"]] == [-2.0, 37.0]


# ------------------------------------------------------------------------------------------------ the gate
def test_no_ai_refuses_every_call_with_one_sentence():
    s = HF.session(ai_level=H.NO_AI)
    for t in H.TOOLS:
        out = s.call(t.name, {})
        assert "No AI" in out["refused"], t.name
    assert len({e["out"]["refused"] for e in s.log}) == 1
    assert H.offered(H.NO_AI, False) == []
    assert not s.sink.cards


def test_text_only_refuses_the_picture_tools():
    s = HF.session(ai_level=H.TEXT)
    pics = [t for t in H.TOOLS if t.level == H.PICTURES]
    assert {t.name for t in pics} == {"view_picture", "film_still"}
    out = s.call("view_picture", {})
    assert "Text only" in out["refused"] and "picture" in out["refused"]
    assert "Text only" in s.call("film_still", {"animation": "x", "seconds": 1})["refused"]
    assert not {t.name for t in pics} & {t.name for t in H.offered(H.TEXT, False)}
    s2 = HF.session(ai_level=H.PICTURES)
    assert s2.call("view_picture", {})["picture"] == "png"


def test_client_view_gets_the_reading_tools_only():
    s = HF.session(client_view=True)
    reads = {t.name for t in H.TOOLS if t.kind == H.READ}
    assert {t.name for t in H.offered(H.TEXT, True)} == reads - {"view_picture", "film_still"}
    assert {t.name for t in H.offered(H.PICTURES, True)} == reads
    for t in H.TOOLS:
        if t.kind != H.READ:
            gate = H.allowed(t, H.TEXT, True)
            assert not gate.ok and "Client view" in gate.why, t.name
    out = s.call("hide_parts", {"parts": ["COVER"]})
    assert "Client view" in out["refused"] and "Unlock" in out["refused"]
    assert "Client view" in s.call("set_joint", {"joint": "Boom", "value": 1})["refused"]   # a test move moves
    assert not s.sink.cards
    assert "parts" in s.call("model_summary", {})


def test_unknown_ai_level_refuses():
    assert not H.allowed("model_summary", "maybe", False).ok


@pytest.mark.parametrize("name,words", [
    ("delete_parts", "Nothing is deleted"), ("save_project", "never saves"), ("send_email", "never sends"),
    ("upload_youtube", "never sends or uploads"), ("unlock_client_view", "Unlock"), ("run_python", "script"),
    ("start_queue", "never starts a render"), ("open_file", "never opens"), ("make_coffee", "Use only the tools")])
def test_never_offered_tools_are_refused_with_the_list_sentence(name, words):
    s = HF.session()
    out = s.call(name, {})
    assert words.lower() in out["refused"].lower()
    assert f"no tool '{name}'" in out["refused"]


# ------------------------------------------------------------------------------------------------ the four traps
def _boom(s, **kw):
    out = s.call("add_joint", dict(name="Boom", kind="ROTATE", parts=["BOOM.ASM"], axis="pin:BOOM.PIN", plus="up", **kw))
    HF.accept_all(s, out)
    return out


def test_trap1_a_fix_sentence_per_kind_of_part():
    s = HF.session()
    _boom(s)
    out = s.call("set_joint", {"joint": "Boom", "value": 30})
    assert out["left_behind"] == ["HYDRAULIC CYLINDER.ROD", "TROLLEY.ASM"]
    rod, trolley = out["fix"]
    assert "add_cylinder" in rod and "add_parts_to_joint" in rod and rod.index("add_cylinder") < rod.index("not with")
    assert "rides_on 'Boom'" in trolley
    # a plain part names add_parts_to_joint; a cylinder part is refused there
    parts = {p["name"]: p for p in s.project.parts()}
    assert H.part_kind(parts["BOOM.LUFF.PIN"], parts) == "part"
    assert "add_parts_to_joint" in H.fix_sentence("BOOM.LUFF.PIN", "part", "Boom")
    assert H.part_kind(parts["HYDRAULIC CYLINDER.BARREL"], parts) == "cylinder"
    assert H.part_kind(parts["ISO 4017 M30 x 120 - 8.8 HDG"], parts) == "fastener"
    out = s.call("add_parts_to_joint", {"joint": "Boom", "parts": ["HYDRAULIC CYLINDER.ROD"]})
    assert "add_cylinder" in out["refused"]
    # a joint on BOOM alone leaves its luffing pin behind: the plain part's sentence
    s2 = HF.session()
    HF.accept_all(s2, s2.call("add_joint", dict(name="B", kind="ROTATE", parts=["BOOM"], axis="pin:BOOM.PIN",
                                                 plus="up")))
    out = s2.call("set_joint", {"joint": "B", "value": 10})
    assert "BOOM.LUFF.PIN" in out["left_behind"]
    pin_fix = out["fix"][out["left_behind"].index("BOOM.LUFF.PIN")]
    assert pin_fix.startswith("BOOM.LUFF.PIN should move with 'B': add it with add_parts_to_joint")
    HF.accept_all(s2, s2.call("add_parts_to_joint", {"joint": "B", "parts": ["BOOM.LUFF.PIN"]}))
    assert "BOOM.LUFF.PIN" not in s2.call("set_joint", {"joint": "B", "value": 10})["left_behind"]


def test_trap2_away_from_a_part():
    s = HF.session()
    out = s.call("add_joint", dict(name="Trolley", kind="SLIDE", parts=["TROLLEY.ASM"], axis="along:BOOM", plus="out"))
    assert "away:BOOM.PIN" in out["refused"]
    out = s.call("add_joint", dict(name="Trolley", kind="SLIDE", parts=["TROLLEY.ASM"], axis="along:BOOM",
                                   plus="away:BOOM.PIN", low=0, high=1750))
    spec = s.sink.cards[out["card"]]["proposals"][0]["value"]
    assert spec["plus"] == "away:BOOM.PIN"
    assert "nothing" not in json.dumps(out)
    assert "No part named 'TIP'" in s.call("add_joint", dict(name="T2", kind="SLIDE", parts=["TROLLEY.ASM"],
                                                              axis="along:BOOM", plus="away:TIP"))["refused"]
    assert "for a slide" in s.call("add_joint", dict(name="T3", kind="ROTATE", parts=["TROLLEY.ASM"],
                                                      axis="pin:BOOM.PIN", plus="away:BOOM.PIN"))["refused"]
    # with the boom's own joint there, 'out' is judged from it and says so
    s2 = HF.session()
    _boom(s2)
    out = s2.call("add_joint", dict(name="Trolley", kind="SLIDE", parts=["TROLLEY.ASM"], axis="along:BOOM", plus="out"))
    assert s2.sink.cards[out["card"]]["proposals"][0]["value"]["rides_on"] == "Boom"
    assert "judged from joint 'Boom'" in out["notes"][0]


def test_trap2b_leaving_the_rail_is_said():
    s = HF.session()
    HF.accept_all(s, s.call("add_joint", dict(name="Trolley", kind="SLIDE", parts=["TROLLEY.ASM"], axis="along:BOOM",
                                              plus="any", low=0, high=1750)))
    s.project.off_rail = {"joint": "Trolley", "part": "BOOM", "by_mm": 245}
    out = s.call("set_joint", {"joint": "Trolley", "value": 1000})
    assert "left BOOM by 245 mm" in out["off_rail"]


def test_trap3_add_cylinder_keeps_the_tighter_limit():
    s = HF.session()
    _boom(s, low=-2, high=37)
    out = s.call("add_cylinder", {"name": "Luffing cylinder", "barrel": "HYDRAULIC CYLINDER.BARREL",
                                  "rod": "HYDRAULIC CYLINDER.ROD", "barrel_pin": "PEDESTAL.LUFF.PIN",
                                  "rod_pin": "BOOM.LUFF.PIN"})
    props = s.sink.cards[out["card"]]["proposals"]
    assert [(p["thing"], p["field"]) for p in props] == [("Luffing cylinder", ""), ("Boom", "rot_min")]
    assert math.isclose(math.degrees(props[1]["value"]), -1.5)
    assert "user's -2° is beyond it" in props[1]["why"]
    assert "highest 37° (the user's stop, inside the stroke)" in out["text"]
    assert "lowest -1.5° (the stroke)" in out["text"]
    HF.accept_all(s, out)
    lo, hi = s.project.joints()[0]["limits"]
    assert (round(math.degrees(lo), 3), round(math.degrees(hi), 3)) == (-1.5, 37.0)
    # nothing set by the user: both stroke ends are proposed
    s2 = HF.session()
    _boom(s2)
    out = s2.call("add_cylinder", {"name": "C", "barrel": "HYDRAULIC CYLINDER.BARREL", "rod": "HYDRAULIC CYLINDER.ROD",
                                   "barrel_pin": "PEDESTAL.LUFF.PIN", "rod_pin": "BOOM.LUFF.PIN"})
    assert [p["field"] for p in s2.sink.cards[out["card"]]["proposals"]] == ["", "rot_min", "rot_max"]


def test_trap4_a_part_that_sits_on_a_sub_assembly_nothing_moves():
    s = HF.session("gantry")
    out = s.call("add_joint", dict(name="Y axis", kind="SLIDE", parts=["X.ASM", "Z.ASM", "CAROUSEL.ASM"], axis="y",
                                   plus="any"))
    assert out["notes"] == ["X.ASM sits on Y.ASM, which no joint moves yet. Right if only X.ASM moves on this axis; if "
                            "all of Y.ASM should move, put the joint on Y.ASM instead."]
    # the right joint first, then the carriage on it: no note
    s2 = HF.session("gantry")
    out = s2.call("add_joint", dict(name="Y", kind="SLIDE", parts=["Y.ASM"], axis="y", plus="any"))
    assert "notes" not in out
    HF.accept_all(s2, out)
    assert "notes" not in s2.call("add_joint", dict(name="X", kind="SLIDE", parts=["X.ASM"], axis="x", plus="any",
                                                    rides_on="Y"))


def test_a_step_past_the_limits_is_refused_and_a_test_move_stops_there():
    s = HF.session()
    _boom(s, low=-2, high=37)
    HF.accept_all(s, s.call("new_animation", {"name": "A"}))
    out = s.call("add_joint_step", {"animation": "A", "joint": "Boom", "to": 80, "seconds": 4})
    assert "-2 to 37°" in out["refused"]
    out = s.call("set_joint", {"joint": "Boom", "value": 80})
    assert "stopped at 37°" in out["limited"]


def test_fasteners_found_by_kind_in_three_languages():
    s = HF.session()
    for w in ("bolts", "bouten", "Schrauben", "screw"):
        names = {p["name"] for p in s.call("find_parts", {"words": w})["parts"]}
        assert names == {"ISO 4017 M30 x 120 - 8.8 HDG", "ISO 4762 M24 x 60 - 12.9"}, w
    assert s.call("find_parts", {"words": "nut"})["found"] == 0


# ------------------------------------------------------------------------------------------------ hand-over
def test_a_change_hands_over_a_card_and_changes_nothing():
    s = HF.session()
    out = s.call("hide_parts", {"parts": ["COVER"]})
    assert out["state"] == "waiting for the user" and out["card"] == "card-1"
    assert s.project.hidden == set()
    assert s.call("card_state", {"card": out["card"]})["state"] == "waiting for the user"
    (p,) = s.sink.cards["card-1"]["proposals"]
    assert tuple(p) == H.PROPOSAL_KEYS == ("title", "thing", "field", "value", "why")
    assert s.sink.cards["card-1"]["helper"] == "mcp:test"
    s.sink.skip("card-1")
    assert s.call("card_state", {"card": "card-1"})["state"] == "skipped"
    assert s.call("card_state", {"card": "card-9"})["state"] == "no such card"


def test_proposals_are_plain_and_titled_with_units():
    s = HF.session()
    out = _boom(s, low=-2, high=37)
    props = s.sink.cards[out["card"]]["proposals"]
    assert props[1]["title"] == "'Boom': lowest -2°" and math.isclose(props[1]["value"], math.radians(-2))
    s2 = HF.session("gantry")
    out = s2.call("add_joint", dict(name="Z", kind="SLIDE", parts=["Z.ASM"], axis="z", plus="up", low=-100, high=0))
    assert s2.sink.cards[out["card"]]["proposals"][1]["title"] == "'Z': lowest -100 mm"
    assert s2.sink.cards[out["card"]]["proposals"][1]["value"] == -0.1
    with pytest.raises(ValueError):
        H.proposal("x", "y", "f", float("nan"), "")
    with pytest.raises(ValueError):
        H.MemorySink().propose(H.Run("x"), [{"title": "a", "thing": "b", "field": "", "value": 1, "why": "", "before": 0}])


def test_note_tools():
    s = HF.session()
    assert s.call("list_notes", {"state": "open"})["notes"][0]["id"] == "n-1"
    assert s.call("note", {"id": "n-1"})["text"]
    assert "No note" in s.call("note", {"id": "n-9"})["refused"]
    out = s.call("answer_note", {"note": "n-1", "what": "fix", "who": "ai"})
    p = s.sink.cards[out["card"]]["proposals"][0]
    assert p["field"] == "answer" and p["value"]["what"] == "fix" and "person gives" in out["text"]
    assert "reason" in s.call("answer_note", {"note": "n-1", "what": "ignore"})["refused"]
    out = s.call("propose_fix", {"note": "n-1", "records": [
        {"thing": "Boom", "field": "rot_max", "value": 30, "unit": "deg", "why": "slower"},
        {"thing": "Hook step", "field": "duration", "value": 4, "unit": "s"}]})
    ps = s.sink.cards[out["card"]]["proposals"]
    assert math.isclose(ps[0]["value"], math.radians(30)) and ps[0]["title"] == "Boom: rot_max 30°"
    assert ps[1]["why"] == "for note n-1" and ps[1]["value"] == 4
    assert "not" in s.call("propose_fix", {"note": "n-1", "records": [{"thing": "B", "field": "f",
                                                                       "value": float("inf")}]})["refused"]
    assert s.call("list_changes", {"state": "waiting"}) == {"changes": []}


# ------------------------------------------------------------------------------------------------ arguments
@pytest.mark.parametrize("args,words", [
    ({"joint": "Boom"}, "'value' is missing"),
    ({"joint": "Boom", "value": 1, "extra": 2}, "no argument 'extra'"),
    ({"joint": "Boom", "value": "30"}, "must be number"),
    ({"joint": "Boom", "value": float("nan")}, "plain number"),
    ({"joint": "Boom", "value": float("inf")}, "plain number"),
    ({"joint": "Bo\x07om", "value": 1}, "control character"),
    ({"joint": "B" * 500, "value": 1}, "longer than"),
    ({"joint": "Boom", "value": True}, "must be number"),
])
def test_arguments_are_checked_strictly(args, words):
    s = HF.session()
    _boom(s)
    assert words in s.call("set_joint", args)["refused"]


def test_enums_names_and_never_guessing():
    s = HF.session()
    assert "must be one of" in s.call("light_look", {"look": "NEON"})["refused"]
    assert "must be one of" in s.call("set_look", {"parts": ["BOOM"], "material": "gold"})["refused"]
    assert "find_parts first" in s.call("hide_parts", {"parts": ["BOLTS"]})["refused"]
    assert "No joint named" in s.call("set_joint", {"joint": "Hoist", "value": 1})["refused"]
    assert "already a joint" in (_boom(s), s.call("add_joint", dict(name="Boom", kind="ROTATE", parts=["BOOM"],
                                                                   axis="pin:BOOM.PIN", plus="up")))[1]["refused"]
    assert "No saved scene" in s.call("queue_render", {"kind": "SCENE", "name": "Nope"})["refused"]
    HF.accept_all(s, s.call("new_animation", {"name": "A"}))
    assert "no steps" in s.call("build_animation", {"animation": "A"})["refused"]
    assert "Text only" not in s.call("surroundings", {"where": "FACTORY"}).get("refused", "")
    assert "no sky" in s.call("surroundings", {"where": "FACTORY", "sun_height": 20})["refused"]
    assert "RAL code" in s.call("set_look", {"parts": ["BOOM"], "material": "paint_gloss", "colour": "yellow"})["refused"]


def test_queue_builds_an_unbuilt_animation_first():
    s = HF.session()
    _boom(s)
    HF.accept_all(s, s.call("new_animation", {"name": "A"}))
    assert "no steps" in s.call("queue_render", {"kind": "ANIMATION", "name": "A"})["refused"]
    HF.accept_all(s, s.call("add_joint_step", {"animation": "A", "joint": "Boom", "to": 10, "seconds": 2}))
    out = s.call("queue_render", {"kind": "ANIMATION", "name": "A"})
    assert [p["field"] for p in s.sink.cards[out["card"]]["proposals"]] == ["built", ""]


def test_cylinder_only_in_the_cad_pose():
    s = HF.session()
    _boom(s)
    s.project.j[0]["value"] = 0.2
    out = s.call("add_cylinder", {"name": "C", "barrel": "HYDRAULIC CYLINDER.BARREL", "rod": "HYDRAULIC CYLINDER.ROD",
                                  "barrel_pin": "PEDESTAL.LUFF.PIN", "rod_pin": "BOOM.LUFF.PIN"})
    assert "back to 0" in out["refused"]


# ------------------------------------------------------------------------------------------------ levels, list
def test_run_levels():
    assert H.RUN_LEVELS[H.EVERY_STEP].words == "Every step"
    assert H.RUN_LEVELS[H.STOPS_IN_DOUBT].words == "Stops when in doubt"
    assert H.waits(H.EVERY_STEP) == (True, "Every step: waits for Accept")
    assert H.waits(H.STOPS_IN_DOUBT)[0] is False
    for kw in ("checks_say_something", "choose", "users_value"):
        assert H.waits(H.STOPS_IN_DOUBT, **{kw: True})[0] is True
    assert H.waits(H.STOPS_IN_DOUBT, always_ask=True)[1].startswith("always asks")
    with pytest.raises(ValueError):
        H.waits("sometimes")
    with pytest.raises(ValueError):
        H.Run("x", level="sometimes")


def test_tool_list_shape():
    names = [t.name for t in H.TOOLS]
    assert len(names) == len(set(names)) == 30
    for t in H.TOOLS:
        assert t.kind in (H.READ, H.TRY, H.CHANGE) and t.level in (H.TEXT, H.PICTURES)
        assert t.description and set(t.required) <= set(t.props)
        assert hasattr(H.Session, "t_" + t.name), t.name
        json.dumps(t.for_client())
        assert t.for_client()["inputSchema"]["additionalProperties"] is False
    assert {t.name for t in H.TOOLS if t.kind == H.TRY} == {"set_joint"}
    for n in ("list_changes", "list_notes", "note", "card_state"):
        assert H.BY_NAME[n].kind == H.READ
    for n in ("propose_fix", "answer_note"):
        assert H.BY_NAME[n].kind == H.CHANGE


def test_no_blender_and_no_network_import():
    src = open(H.__file__, encoding="utf-8").read()
    for word in ("import bpy", "from bpy", "import socket", "urllib", "http.client", "requests"):
        assert word not in src


def test_tools_md_names_every_tool():
    path = os.path.join(HF.REPO, "tasks", "0774", "TOOLS.md")
    text = open(path, encoding="utf-8").read()
    for t in H.TOOLS:
        assert f"`{t.name}`" in text, t.name
