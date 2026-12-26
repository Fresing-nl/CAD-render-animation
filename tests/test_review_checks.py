"""Task 0778 (review RV2): the motion checks' rules and words, without Blender (``core/review_checks.py``). The checks
on real projects: test_review_motions.py."""
import math

import pytest

from fresing_render.core import review_checks as C
from fresing_render.core import review_store as S

rad = math.radians


def test_a_check_is_one_of_seven_kinds_at_one_of_three_levels():
    assert C.IDS == ("left_behind", "limits", "clash_on_the_way", "rod_stroke", "against", "way_round",
                     "nothing_moves")
    assert C.LEVELS == ("fine", "look", "problem")
    with pytest.raises(ValueError):
        C.check("score", C.FINE, "x")
    with pytest.raises(ValueError):
        C.check("limits", "red", "x")
    assert C.worst([C.fine("limits", "a"), C.check("limits", C.LOOK, "b")]) == C.LOOK
    assert C.worst([]) == C.FINE


def test_two_numbers_that_differ_are_never_printed_the_same():
    assert C.show_pair("ROTATE", rad(34.96), rad(35)) == ("34.96°", "35°")
    assert C.show_pair("SLIDE", 0.12, 0.12) == ("120 mm", "120 mm")
    a, b = C.show_pair("SLIDE", 0.1200001, 0.12)
    assert a != b
    said = C.limits_wanted("Boom", "ROTATE", True, 0.0, rad(34.96), [("the step 'Up'", rad(35), None)])
    assert said and "35°" in said[0]["says"] and "34.96°" in said[0]["says"]


def test_left_behind_is_0593s_rule():
    before = {"WHEEL": 0.01, "FAR": 0.5, "COVER": 0.1}
    after = {"WHEEL": 0.6, "FAR": 5.0, "COVER": 0.35}
    assert C.left_behind_names(before, after) == ["WHEEL"]          # COVER: 0.35 < 3 x 0.1 + 0.1 = 0.4
    c = C.left_behind("Trolley", before, after, {"WHEEL": "Front wheel"})
    assert c["level"] == C.PROBLEM and c["says"] == "Left behind: 'Front wheel' stays where it was when 'Trolley' moves"
    assert C.left_behind("Trolley", {"A": 0.01}, {"A": 0.02})["level"] == C.FINE


def test_limits_wrong_way_round_the_same_and_beyond():
    assert "wrong way round" in C.limits_settings("Boom", "ROTATE", True, rad(40), rad(10))[0]["says"]
    assert "the same" in C.limits_settings("X", "SLIDE", True, 0.1, 0.1)[0]["says"]
    beyond = C.limits_settings("Boom", "ROTATE", True, 0.0, rad(40), rad(50))
    assert beyond[0]["level"] == C.LOOK and "stands at 50°, beyond its limits (0° … 40°)" in beyond[0]["says"]
    assert C.limits_settings("Boom", "ROTATE", False, rad(40), rad(10)) == []
    assert C.limits_wanted("Y", "SLIDE", True, 0.0, 0.04, [("the program (line 12)", 0.25, None)])[0]["says"] == \
        "Limit too small: the program (line 12) takes 'Y' to 250 mm, its limit stops it at 40 mm"


def test_the_level_rule_inside_the_film_a_problem_beyond_it_to_look_at():
    c = C.check("rod_stroke", C.PROBLEM, "Rod past its stroke")
    assert C.inside(rad(30), (0.0, rad(35)), rad(80))
    assert not C.inside(rad(70), (0.0, rad(35)), rad(80))
    b = C.beyond(c, "ROTATE", (0.0, rad(35)))
    assert b["level"] == C.LOOK and "only beyond what the film and the lead motions use (0° … 35°)" in b["says"]
    assert c["level"] == C.PROBLEM                                    # the original is left as it was


def test_against_steps_and_a_follower():
    ws = [("Boom", "'Up' (step 1)", 0.0, 3.0), ("Boom", "'Down' (step 2)", 1.0, 2.0), ("Trolley", "'Out'", 0.0, 3.0)]
    said = C.against_steps(ws)
    assert len(said) == 1 and "both move 'Boom' between 1 s and 2 s" in said[0]["says"]
    assert C.against_steps([("Boom", "a", 0.0, 1.0), ("Boom", "b", 1.0, 2.0)]) == []          # one after the other
    f = C.against_follower("the step 'Out'", "Trolley", "Boom")
    assert f["level"] == C.PROBLEM and "follows 'Boom'" in f["says"]


def test_the_way_round_from_names_roles_and_steps():
    assert C.way_in_words("Boom goes up") == C.UP
    assert C.way_in_words("Trolley out") == C.OUT
    assert C.way_in_words("Boom up and down") == ""                   # two promises that disagree: none
    for text, way in {"Giek omhoog": C.UP, "Giek gaat naar beneden": C.DOWN, "Ausleger hoch": C.UP, "nach unten": C.DOWN,
                      "Teleskop ausfahren": C.OUT, "Telescoop uit": C.OUT, "Boom back up": C.UP, "Boom up again": C.UP,
                      "Boom goes up to 35°": C.UP, "Boom down with the hook up": C.DOWN, "Trolley in": C.IN,
                      "Hold down lever": "", "Pick up arm": "", "Picking up": "", "Set up slide": "", "Setting up": "",
                      "Shut down lever": "", "Keep the boom up": "", "Slew with boom up": "", "From up to low": "",
                      "Trolley in the cradle": "", "Giek omhoog en omlaag": "", "Trolley in and out": "", "Set-up": "",
                      "Boom": "", "": ""}.items():
        assert C.way_in_words(text) == way, text
    name = C.way_round("Boom down", [(C.BY_NAME, C.DOWN, None, 1)], C.way_done((0.0, 0.0, 0.2), 0.1))
    assert [c["level"] for c in name] == [C.LOOK]                     # a joint's name: only to look at (owner, 22 Dec)
    assert C.ROLE_WAYS["luff"] == C.UP and C.ROLE_WAYS["telescope"] == C.OUT
    down = C.way_done((0.0, 0.0, -0.2), -0.1)
    said = C.way_round("Boom", [("the step 'Boom goes up' of 'Film'", C.UP, None, 1)], down)
    assert said[0]["says"] == "The wrong way round: the step 'Boom goes up' of 'Film' should go up, but 'Boom' goes down"
    # a step that takes the joint towards − and says "down" agrees with a + that lifts
    up = C.way_done((0.0, 0.0, 0.2), 0.1)
    assert C.way_round("Boom", [("the step 'Boom down'", C.DOWN, None, -1)], up) == []
    assert C.plus_words("ROTATE", (0.0, 0.0, 0.2), 0.0) == "+ lifts"


def test_the_rod_inside_past_and_pushed_in():
    assert C.rod_stroke("Lift", 0.5, [(0.0, 0.1), (1.0, 0.45)])["level"] == C.FINE
    past = C.rod_stroke("Lift", 0.5, [(0.0, 0.1), (rad(60), 0.62)], "Boom")
    assert past["level"] == C.PROBLEM and past["says"] == ("Rod past its stroke: 'Lift' has to come out 620 mm when "
                                                           "'Boom' is at 60°, its stroke is 500 mm – the rod leaves "
                                                           "the barrel")
    assert "pushed in too far" in C.rod_stroke("Lift", 0.5, [(0.0, -0.03)])["says"]


def test_clashes_count_only_what_goes_deeper_than_at_the_start():
    rows = [("pin", "bore", 0.1, 0.0021, 0.002),        # a pin in its bore: as deep as at the start
            ("boom", "base", 0.2, 0.004, 0.0), ("base", "boom", 0.3, 0.009, 0.0)]
    hits = C.clash_rows(rows)
    assert len(hits) == 1 and hits[0][:2] == ("base", "boom") and abs(hits[0][3] - 0.009) < 1e-12
    c = C.clash_on_the_way("Boom", "ROTATE", rows, 5, {"boom": "BOOM", "base": "BASE"})
    assert c["level"] == C.PROBLEM and "'BASE' goes 9 mm into 'BOOM'" in c["says"]
    assert C.clash_on_the_way("Boom", "ROTATE", rows[:1], 5)["level"] == C.FINE


def test_several_remarks_of_one_kind_become_one_line():
    cs = [C.fine("limits", "ok"), C.check("limits", C.PROBLEM, "a"), C.check("limits", C.PROBLEM, "b"),
          C.check("limits", C.PROBLEM, "c"), C.fine("way_round", "fine")]
    m = C.merged(cs)
    assert [c["id"] for c in m] == ["limits", "way_round"]
    assert m[0]["says"] == "a – and 2 more remarks like it" and m[0]["numbers"]["more"] == ["b", "c"]


def test_from_the_base_outwards():
    order = C.base_outwards(["Trolley", "Hook", "Boom", "Slew"],
                            {"Trolley": "Boom", "Boom": "Slew", "Hook": "Trolley", "Slew": ""},
                            {"Hook": ""}, {"Boom": {"c": ["Luff cyl"], "m": []}}, ["Loose"])
    assert [n for _k, n, _d in order] == ["Slew", "Boom", "Luff cyl", "Trolley", "Hook", "Loose"]
    assert [d for _k, _n, d in order][:5] == [0, 1, 1, 2, 3]
    # a follower comes after its leader, wherever it is in the list
    order = C.base_outwards(["B", "A"], {"A": "", "B": ""}, {"B": "A"})
    assert order == [("joint", "A", 0), ("coupling", "B", 0)]
    # a loop (never made by the app) is still listed once
    order = C.base_outwards(["A", "B"], {"A": "B", "B": "A"}, {})
    assert sorted(n for _k, n, _d in order) == ["A", "B"]


def test_a_remark_is_said_once_at_its_root():
    rod = C.check("rod_stroke", C.PROBLEM, "Rod past its stroke")
    lim = C.check("limits", C.PROBLEM, "Limit too small")
    res = [{"step": {"kind": "joint", "name": "Boom", "words": 'joint "Boom"', "below": []}, "checks": [rod, lim]},
           {"step": {"kind": "cylinder", "name": "Cyl", "words": 'cylinder "Cyl"', "below": ["Boom"]},
            "checks": [rod]},
           {"step": {"kind": "joint", "name": "Trolley", "words": 'joint "Trolley"', "below": ["Boom"]},
            "checks": [C.check("way_round", C.PROBLEM, "The wrong way round")]}]
    out = C.said_once(res)
    assert out[0]["checks"][0]["level"] == C.PROBLEM
    assert out[1]["checks"][0]["level"] == C.FINE and out[1]["checks"][0]["says"].startswith('Said at the joint "Boom"')
    assert out[2]["checks"][0]["says"].endswith("look at 'Boom' first: it carries this one and has a problem too")
    assert C.summary(out).startswith("3 motions")


def test_the_print_says_why_a_mark_fell():
    a = C.print_of({"kind": "joint", "axis": [1.0, 0.0], "limits": [True, 0.0, 0.6]})
    assert C.print_of({"kind": "joint", "axis": [1.0, 0.0], "limits": [True, 0.0, 0.6]}) == a
    b = C.print_of({"kind": "joint", "axis": [1.0, 0.0], "limits": [True, 0.0, 0.5]})
    assert a["print"] != b["print"] and C.why_fell(a["parts"], b["parts"]) == ["its limits changed"]
    # below the print's step (1e-5) a number is the same: float32 noise never makes a mark fall
    c = C.print_of({"kind": "joint", "axis": [1.0 + 1e-9, 0.0], "limits": [True, 0.0, 0.6]})
    assert c == a


def test_a_check_line_fits_the_review_folder(tmp_path):
    st = S.Store(str(tmp_path / "x_review"), {"id": "w-0778abcd", "name": "Reviewer"})
    st.make()
    thing = {"kind": "joint", "id": "j-1234abcd", "name": "Boom"}
    many = [C.check("limits", C.PROBLEM, f"remark {i}", (), {"more": [f"r{k}" for k in range(30)], "deep": {"a": [1, 2]}})
            for i in range(80)]
    body = C.check_body(thing, many, C.print_of({"kind": "joint", "limits": [1]}), 12.34, True)
    st.append("check", C.about(thing, "c"), body)
    ln = [x for x in st.lines() if x.get("e") == "check"][0]
    assert ln["id"] == "c-joint-j-1234abcd" and ln["level"] == C.PROBLEM and len(ln["checks"]) <= 64
    one = [c for c in ln["checks"] if c["says"] == "remark 0"][0]
    assert one["numbers"]["more"].startswith("r0 | r1") and "deep" not in one["numbers"]
    assert len(C.about({"kind": "step", "name": "x" * 200, "in": {"id": "a" * 40}}, "m")) <= 64
