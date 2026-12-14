"""Task 0572a: lead motions made of lead motions (core/lead_motions.py, no Blender) – child rows (part of the child's
range, backwards), the later-wins rule with its overlap / jump sentences and "Put it after", loops and depth, the
buttons' maths (All at once, One after another by own time / pauses / overlap, natural seconds, Add pause), the
children's positions, stops, the way back, Show in the menu, Record, saving, and the machine-free Sequence + events for
task 0573. The cases of study 0572's prototype (tasks/0572/test_lead_compose.py) moved over, plus the brief's."""

import math
import random
import time

import pytest

from fresing_render.core import lead_motions as L

R, C, LIN = L.Row, L.ChildRow, "LINEAR"


def crane():
    """An invented truck crane's lead motions (the test crane's kind of joints; metres and radians)."""
    lib = {
        "Outriggers": L.LeadMotion("Outriggers", [R("Outrigger", 0.0, 1.2, 0, 60, LIN),
                                                  R("Jack", 0.0, 0.4, 50, 100, LIN)], 6.0),
        "Boom up": L.LeadMotion("Boom up", [R("Boom luff", 0.0, 0.9, 0, 100, LIN)], 5.0),
        "Boom out": L.LeadMotion("Boom out", [R("Boom extend", 0.0, 6.0, 0, 100, LIN)], 8.0),
        "Slew to work": L.LeadMotion("Slew to work", [R("Slew", 0.0, math.pi / 2, 0, 100, LIN)], 4.0),
    }
    # the owner's example (7 Dec 19:46): M1 0–75 %, M2 25–50 %, M3 75–100 %
    lib["Set up for work"] = L.LeadMotion("Set up for work", [
        C("Outriggers", 0, 75), C("Boom up", 25, 50), C("Slew to work", 75, 100)], 10.0)
    return lib


def close(a, b, tol=1e-9):
    assert set(a) == set(b), (a, b)
    for k in a:
        assert abs(a[k] - b[k]) <= tol, (k, a[k], b[k])


def three():
    return L.LeadMotion("S", [C("Outriggers"), C("Boom up"), C("Slew to work")])


# ---------------------------------------------------------------------------
# today's answers stay
# ---------------------------------------------------------------------------

def _today_values(lm, pct):                      # core/lead_motions.values as it was before task 0572a (227ab68)
    out = {}
    for r in sorted(lm.rows, key=lambda r: L.window(r)[0]):
        if r.joint in out and L.window(r)[0] > pct + 1e-9:
            continue
        out[r.joint] = L.value(r, pct)
    return out


def test_joint_rows_only_is_todays_values_bit_for_bit():
    rnd = random.Random(1)
    for _ in range(200):
        rows = [R(rnd.choice("ABC"), rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(0, 100), rnd.uniform(0, 100),
                  rnd.choice(L.EASINGS)) for _ in range(rnd.randint(1, 6))]
        lm = L.LeadMotion("x", rows)
        for p in (0, 3.3, 25, 50, 77.7, 100):
            want = _today_values(lm, p)
            assert L.values(lm, p) == want                    # no lib: exactly today's
            assert L.values(lm, p, {}) == want                # a lib changes nothing without child rows
            assert L.values(lm.rows, p) == want               # a bare list of rows as before


def test_child_rows_without_a_lib_are_left_out_and_nothing_breaks():
    m = L.LeadMotion("M", [C("Boom up"), R("Hook", 0.0, 1.0, easing=LIN)])
    assert L.values(m, 50) == {"Hook": 0.5}
    assert L.joints_of(m) == ["Hook"]
    assert L.end_labels(m, lambda j, v: f"{v}") == ("0 %", "100 %")


# ---------------------------------------------------------------------------
# child rows and the rule
# ---------------------------------------------------------------------------

def test_the_owners_example():
    lib = crane()
    s = lib["Set up for work"]
    close(L.values(s, 0, lib), {"Outrigger": 0, "Jack": 0, "Boom luff": 0, "Slew": 0})
    close(L.values(s, 30, lib), {"Outrigger": 1.2 * 40 / 60, "Jack": 0, "Boom luff": 0.9 * 0.2, "Slew": 0})
    close(L.values(s, 60, lib), {"Outrigger": 1.2, "Jack": 0.4 * 30 / 50, "Boom luff": 0.9, "Slew": 0})
    close(L.values(s, 87.5, lib), {"Outrigger": 1.2, "Jack": 0.4, "Boom luff": 0.9, "Slew": math.pi / 4})
    close(L.values(s, 100, lib), {"Outrigger": 1.2, "Jack": 0.4, "Boom luff": 0.9, "Slew": math.pi / 2})
    assert L.problems(s, lib) == [] and L.warnings(s, lib) == []
    assert L.joints_of(s, lib) == ["Outrigger", "Jack", "Boom luff", "Slew"]


def test_lib_may_be_a_dict_a_list_or_a_function():
    lib = crane()
    s = lib["Set up for work"]
    want = L.values(s, 40, lib)
    close(L.values(s, 40, list(lib.values())), want, 0)
    close(L.values(s, 40, lib.get), want, 0)

    def broken(name):
        raise KeyError(name)
    assert L.values(s, 40, broken) == {}                   # a lookup that fails: skipped, never an error


def test_all_at_once_is_every_child_at_the_same_position():
    lib = crane()
    s = three()
    L.set_windows(s, L.all_at_once(s))
    for p in (0, 10, 45, 99, 100):
        want = {}
        for n in ("Outriggers", "Boom up", "Slew to work"):
            want.update(L.values(lib[n], p))
        close(L.values(s, p, lib), want)


def test_one_after_another_equal_by_time_pauses_and_overlap():
    lib = crane()
    s = three()
    assert L.one_after_another(s, lib, by_time=False) == [(0, 33.333), (33.333, 66.667), (66.667, 100)]
    w = L.one_after_another(s, lib)                       # by time is the default: 6 s, 5 s, 4 s → 40 / 33.3 / 26.7 %
    assert w == [(0, 40), (40, 73.333), (73.333, 100)]
    L.set_windows(s, w)
    assert L.natural_seconds(s, lib) == pytest.approx(15.0)     # each child at its own pace: 6 + 5 + 4 s
    w = L.one_after_another(s, lib, by_time=False, pauses=5)
    assert w == [(0, 30), (35, 65), (70, 100)]
    L.set_windows(s, w)
    assert L.pauses(s) == [(30, 35), (65, 70)]
    assert L.one_after_another(s, lib, by_time=False, pauses={0: 10}) == [(0, 30), (40, 70), (70, 100)]
    w = L.one_after_another(s, lib, by_time=False, overlap=10)  # as stage_windows' overlap
    assert w[0][1] > w[1][0] and w[0][0] == 0 and w[-1][1] == 100
    part = L.LeadMotion("P", [C("Outriggers", child_to=50), C("Boom up")])     # half of 6 s and 5 s → 3 : 5
    assert L.one_after_another(part, lib) == [(0, 37.5), (37.5, 100)]
    assert L.one_after_another(L.LeadMotion("E", []), lib) == []


def test_add_pause_and_put_it_after():
    lib = crane()
    s = three()
    L.set_windows(s, L.one_after_another(s, lib, by_time=False))
    w = L.add_pause(s, 0, 10)
    assert w == [(0, 30), (40, 70), (70, 100)]
    L.set_windows(s, w)
    assert L.pauses(s) == [(30, 40)]
    clash = L.LeadMotion("Clash", [C("Boom up", 0, 60), C("Boom up", 40, 80, 100, 0)])
    assert L.put_after(clash, 0, 1) == [(0, 60), (60, 100)]
    L.set_windows(clash, L.put_after(clash, 0, 1))
    assert L.overlaps(clash, lib) == []


def test_a_child_partly_and_backwards():
    lib = crane()
    part = L.LeadMotion("Boom part", [C("Boom up", 0, 100, 0, 60)])
    close(L.values(part, 100, lib), {"Boom luff": 0.9 * 0.6})
    close(L.values(part, 50, lib), {"Boom luff": 0.9 * 0.3})
    back = L.LeadMotion("Boom down", [C("Boom up", 0, 100, 100, 0)])
    for p in (0, 25, 100):
        close(L.values(back, p, lib), L.values(lib["Boom up"], 100 - p))


def test_overlap_warns_and_the_later_row_has_the_joint():
    lib = crane()
    lib["Boom part"] = L.LeadMotion("Boom part", [R("Boom luff", 0.0, 0.3, 0, 100, LIN)])
    s = L.LeadMotion("Clash", [C("Boom up", 0, 60), C("Boom part", 40, 100)])
    ov = L.overlaps(s, lib)
    assert [tuple(o[:7]) for o in ov] == [("Boom luff", "Boom up", "Boom part", 40, 60, 0, 1)]
    assert ov[0].text == ("“Boom up” and “Boom part” both move Boom luff between 40 % and 60 %: from 40 % the later bar "
                          "(“Boom part”) has it.")
    # before 40 %: Boom up; from 40 %: Boom part (rule 2) – so the boom jumps from 0.6 to 0.0
    assert L.values(s, 39.9, lib)["Boom luff"] == pytest.approx(0.9 * 39.9 / 60)
    assert L.values(s, 40, lib)["Boom luff"] == pytest.approx(0.0)
    j = L.jumps(s, lib)
    assert len(j) == 1 and (j[0].joint, j[0].at, j[0].row, j[0].index) == ("Boom luff", 40, "Boom part", 1)
    assert j[0].by == pytest.approx(-0.6, abs=1e-5)
    assert j[0].text == "Boom luff jumps at 40 % (by −0.6): “Boom part” starts it from another place."
    deg = L.jumps(s, lib, unit_of=lambda jn, v: f"{math.degrees(v):.1f}°")[0].text
    assert deg == "Boom luff jumps at 40 % (by −34.4°): “Boom part” starts it from another place."
    assert L.warnings(s, lib) == [ov[0].text, j[0].text]
    assert L.problems(s, lib) == []                        # the rows themselves are fine


def test_two_bars_of_one_child_overlapping():
    lib = crane()
    s = L.LeadMotion("Twice", [C("Boom up", 0, 60), C("Boom up", 50, 100, 100, 0)])
    assert L.overlaps(s, lib)[0].text.startswith("Two “Boom up” bars both move Boom luff between 50 % and 60 %")


def test_no_overlap_the_joint_holds_its_last_value():
    lib = crane()
    s = L.LeadMotion("Up, wait, down", [C("Boom up", 0, 40), C("Boom up", 60, 100, 100, 0)])
    assert L.overlaps(s, lib) == [] and L.jumps(s, lib) == []
    for p in (40, 50, 59.99):
        assert L.values(s, p, lib)["Boom luff"] == pytest.approx(0.9)     # holds the end of the row that moved it
    assert L.values(s, 80, lib)["Boom luff"] == pytest.approx(0.45)
    assert L.values(s, 100, lib)["Boom luff"] == pytest.approx(0.0)
    assert L.pauses(s) == [(40, 60)]
    # a second row that starts elsewhere than the joint stands: one jump, said where
    s2 = L.LeadMotion("Up then part", [C("Boom up", 0, 40), C("Boom up", 60, 100, 20, 50)])
    j = L.jumps(s2, lib)
    assert [(x.joint, x.at) for x in j] == [("Boom luff", 60)] and j[0].by == pytest.approx(0.18 - 0.9)


def test_a_joint_row_beside_children():
    lib = crane()
    s = L.LeadMotion("Mixed", [C("Outriggers", 0, 50), R("Hook", 0.0, -3.0, 50, 100, LIN)])
    close(L.values(s, 75, lib), {"Outrigger": 1.2, "Jack": 0.4, "Hook": -1.5})
    assert L.joints_of(s, lib) == ["Outrigger", "Jack", "Hook"]


# ---------------------------------------------------------------------------
# nesting, loops, depth
# ---------------------------------------------------------------------------

def test_nesting_two_levels():
    lib = crane()
    lib["Rig up"] = L.LeadMotion("Rig up", [C("Set up for work", 0, 80), C("Boom out", 80, 100)])
    r = lib["Rig up"]
    close(L.values(r, 40, lib), L.values(lib["Set up for work"], 50, lib) | {"Boom extend": 0.0})
    close(L.values(r, 90, lib), L.values(lib["Set up for work"], 100, lib) | {"Boom extend": 3.0})
    assert L.children_of(r, lib) == ["Set up for work", "Outriggers", "Boom up", "Slew to work", "Boom out"]
    assert L.used_in("Boom up", lib) == ["Set up for work", "Rig up"]
    assert L.used_in("Boom up", list(lib.values())) == ["Set up for work", "Rig up"]
    assert L.used_in("Rig up", lib) == []
    assert L.problems(r, lib) == []


def test_child_positions_follow_nested():
    lib = crane()
    lib["Rig up"] = L.LeadMotion("Rig up", [C("Set up for work", 0, 80), C("Boom out", 80, 100, 100, 0)])
    pos = L.child_positions(lib["Rig up"], 40, lib)                  # Set up for work at 50 %
    assert pos == pytest.approx({"Set up for work": 50.0, "Outriggers": 50 / 75 * 100, "Boom up": 100.0,
                                 "Slew to work": 0.0, "Boom out": 100.0})
    # a child on two rows: the later-wins rule, as for a joint
    s = L.LeadMotion("Up, wait, down", [C("Boom up", 0, 40), C("Boom up", 60, 100, 100, 0)])
    assert [L.child_positions(s, p, lib)["Boom up"] for p in (20, 50, 80)] == pytest.approx([50, 100, 50])
    # the child's own values at the position given = what the parent sets
    for p in (10, 33, 70):
        cp = L.child_positions(lib["Set up for work"], p, lib)
        want = {}
        for n in ("Outriggers", "Boom up", "Slew to work"):
            want.update(L.values(lib[n], cp[n]))
        close(L.values(lib["Set up for work"], p, lib), want)


def test_a_loop_is_refused_with_words_and_never_hangs():
    lib = crane()
    ok, why = L.can_hold("Outriggers", "Set up for work", lib)
    assert not ok and why == ("“Set up for work” already runs “Outriggers” (Set up for work › Outriggers): "
                              "a lead motion cannot end up running itself.")
    assert L.can_hold("Boom up", "Boom up", lib) == (False, "“Boom up” cannot run itself.")
    assert L.can_hold("Boom out", "Set up for work", lib) == (True, "")
    assert L.can_hold("Boom out", "Nothing", lib) == (False, "There is no lead motion “Nothing”.")
    lib["Rig up"] = L.LeadMotion("Rig up", [C("Set up for work")])
    ok, why = L.can_hold("Boom up", "Rig up", lib)                    # the chain is named
    assert not ok and "(Rig up › Set up for work › Boom up)" in why
    # a file that holds a loop anyway (made by hand): values skip it, nothing hangs – task 0695: the whole loop is
    # left out (both its rows say so), so Set up for work no longer plays Outriggers (it ran it, Outriggers runs it)
    lib["Outriggers"].rows.append(C("Set up for work", 0, 100))
    t = time.perf_counter()
    v = L.values(lib["Set up for work"], 50, lib)
    assert set(v) == {"Boom luff", "Slew"}
    assert L.joints_of(lib["Set up for work"], lib) == ["Boom luff", "Slew"]
    assert set(L.child_positions(lib["Set up for work"], 50, lib)) == {"Boom up", "Slew to work"}
    assert set(L.values(lib["Outriggers"], 50, lib)) == {"Outrigger", "Jack"}     # its own rows only
    assert any("cannot end up running itself" in w for w in L.problems(lib["Set up for work"], lib))
    L.warnings(lib["Rig up"], lib)
    L.natural_seconds(lib["Rig up"], lib)
    assert time.perf_counter() - t < 5


def test_too_deep_is_refused_and_a_5th_level_skipped():
    lib = {"L0": L.LeadMotion("L0", [R("J", 0, 1)])}
    for k in range(1, 4):
        lib[f"L{k}"] = L.LeadMotion(f"L{k}", [C(f"L{k-1}")])
    assert L.values(lib["L3"], 50, lib) == {"J": pytest.approx(0.5)}  # four inside each other: still played
    assert L.problems(lib["L3"], lib) == []
    lib["L4"] = L.LeadMotion("L4", [])
    ok, why = L.can_hold("L4", "L3", lib)
    assert not ok and why == "Too deep: “L3” would make 5 lead motions inside each other – at most 4."
    lib["L4"].rows.append(C("L3"))                                     # made anyway (by hand): the 5th is skipped
    assert L.values(lib["L4"], 50, lib) == {}
    assert L.problems(lib["L4"], lib) == [why]
    # a lead motion that sits under others counts its levels above too
    lib2 = {k: v for k, v in lib.items() if k != "L4"}
    lib2["X"] = L.LeadMotion("X", [R("K", 0, 1)])
    assert L.can_hold("L1", "X", lib2) == (True, "")                  # L3 › L2 › L1 › X = 4
    assert L.can_hold("L0", "X", lib2)[0] is False                    # L3 › L2 › L1 › L0 › X = 5
    assert L.can_hold("X", "L0", lib2) == (True, "")                  # X › L0 = 2


def test_a_missing_child_says_so_and_is_skipped():
    lib = crane()
    s = lib.pop("Set up for work")
    del lib["Boom up"]
    assert L.problems(s, lib) == ["“Boom up” is no longer there – pick another lead motion or remove the bar."]
    assert "Boom luff" not in L.values(s, 50, lib)


# ---------------------------------------------------------------------------
# the existing helpers with a lib
# ---------------------------------------------------------------------------

def test_position_of_start_from_and_samples_with_a_lib():
    lib = crane()
    s = lib["Set up for work"]
    cur = L.values(s, 62.0, lib)
    assert L.position_of(s, cur, lib=lib) == pytest.approx(62.0, abs=1e-3)
    p, off = L.start_from(s, cur, lib=lib)
    assert p == pytest.approx(62.0, abs=1e-3) and off == {}
    sm = L.samples(s, 5, lib)
    assert sm["Slew"] == pytest.approx([0, 0, 0, 0, math.pi / 2])
    assert L.step_values(s, 0, 100, LIN, 0.875, lib) == pytest.approx(L.values(s, 87.5, lib))
    assert L.step_values_from(s, 0, 100, LIN, 1.0, {"Slew": 0.1}, lib) == pytest.approx(L.values(s, 100, lib))
    assert L._spans(s, lib) == pytest.approx({"Outrigger": 1.2, "Jack": 0.4, "Boom luff": 0.9, "Slew": math.pi / 2})


# ---------------------------------------------------------------------------
# the way back, stops, the menu, Record
# ---------------------------------------------------------------------------

def test_way_back_is_the_same_way_reversed():
    lib = crane()
    s = lib["Set up for work"]
    s.rows[1].easing = "EASE_IN"
    lib["Outriggers"].rows[0].easing = "SMOOTH"
    s.stops = [L.Stop("Transport", 40.0)]
    back = L.way_back(s)
    assert back.name == "Set up for work – back" and L.way_back(s, "Pack up").name == "Pack up"
    assert [(x.name, x.at) for x in back.stops] == [("Transport", 60.0)]
    assert back.rows[1].easing == "EASE_OUT" and s.rows[1].easing == "EASE_IN"        # the original untouched
    for p in (0, 12.5, 30, 50, 66, 75, 90, 100):
        close(L.values(back, p, lib), L.values(s, 100 - p, lib), 1e-9)
    j = L.LeadMotion("j", [R("A", 0, 1, 10, 70, "EASE_OUT")])
    for p in (0, 20, 55, 100):
        close(L.values(L.way_back(j), p), L.values(j, 100 - p), 1e-12)


def test_stops():
    lib = crane()
    s = lib["Set up for work"]
    st = L.stops_at_bar_ends(s)
    assert [(x.name, x.at) for x in st] == [("Start", 0), ("After Boom up", 50), ("After Outriggers", 75),
                                             ("End", 100)]
    s.stops = st
    assert L.stop_named(s, "After Outriggers").at == 75 and L.stop_named(s, "Nowhere") is None
    assert L.seconds_to(s, 0, 75) == pytest.approx(7.5)
    L.set_windows(s, L.one_after_another(s, lib))                       # bars move, the stops stay (the user's marks)
    assert [x.at for x in s.stops] == [0, 50, 75, 100]
    twice = L.LeadMotion("T", [C("Boom up", 0, 30), C("Boom up", 50, 70, 100, 0)])
    assert [x.name for x in L.stops_at_bar_ends(twice)] == ["Start", "After Boom up", "After Boom up (2)", "End"]


def test_show_in_the_menu():
    lib = crane()
    assert all(m.in_menu for m in lib.values())
    lib["Boom out"].in_menu = False
    names = [(n, m.seconds) for n, m in lib.items()]
    assert L.show_every_function(names) == L.show_every_function(names, leave_out=())       # today's answer
    plan = L.show_every_function(names, leave_out=L.not_in_menu(lib.values()))
    assert [x[0] for x in plan[::2]] == ["Outriggers", "Boom up", "Slew to work", "Set up for work"]


def test_from_recording():
    ev = [(0.0, "Outriggers", 0), (1.0, "Outriggers", 50), (3.0, "Outriggers", 100),
          (3.0, "Boom up", 0), (5.0, "Boom up", 100), (7.0, "Slew to work", 0), (8.0, "Slew to work", 100)]
    rows = L.from_recording(ev)
    assert [(r.child, r.start, r.end, r.child_from, r.child_to, r.easing) for r in rows] == [
        ("Outriggers", 0, 37.5, 0, 100, LIN), ("Boom up", 37.5, 62.5, 0, 100, LIN),
        ("Slew to work", 87.5, 100, 0, 100, LIN)]
    assert L.pauses(L.LeadMotion("rec", rows)) == [(62.5, 87.5)]
    # Record ran 10 s: the wait before the first drag and after the last are pauses too
    rows = L.from_recording([(e[0] + 1.0, e[1], e[2]) for e in ev], seconds=10.0)
    assert [(r.start, r.end) for r in rows] == [(10, 40), (40, 60), (80, 90)]
    # a slider dragged out, then back (from when it turned): two bars; a wait of 0.1 s is no pause, one of 1 s is
    rows = L.from_recording([(0, "Boom up", 0), (2, "Boom up", 100), (2.1, "Boom out", 0), (4, "Boom out", 100),
                             (5, "Boom up", 100), (6, "Boom up", 30)])
    assert [(r.child, r.start, r.end, r.child_from, r.child_to) for r in rows] == [
        ("Boom up", 0, 33.333, 0, 100), ("Boom out", 33.333, 66.667, 0, 100), ("Boom up", 83.333, 100, 100, 30)]
    assert L.pauses(L.LeadMotion("rec", rows)) == [(66.667, 83.333)]
    assert L.from_recording([]) == [] and L.from_recording([(0, "Boom up", 20), (1, "Boom up", 20)]) == []


# ---------------------------------------------------------------------------
# saving
# ---------------------------------------------------------------------------

def test_to_data_from_data_old_and_new():
    old = L.LeadMotion("Boom", [R("Boom luff", 0.0, 0.9, 10, 90, "EASE_IN", 2)], 5.0, "up")
    d = L.to_data(old)
    assert d == {"name": "Boom", "seconds": 5.0, "description": "up",
                 "rows": [{"joint": "Boom luff", "v0": 0.0, "v1": 0.9, "start": 10, "end": 90, "easing": "EASE_IN",
                           "stage": 2}]}                               # exactly today's data
    back = L.from_data(d)
    assert back == old and back.stops == [] and back.in_menu is True
    new = L.LeadMotion("Set up", [C("Outriggers", 0, 75, 0, 100), C("Boom up", 25, 50, 100, 20, "SMOOTH", 2),
                                  R("Hook", 0.0, -1.0)], 10.0, "", [L.Stop("Half", 50.0)], False)
    d = L.to_data(new)
    assert d["rows"][1] == {"kind": "LEAD", "child": "Boom up", "from": 100.0, "to": 20.0, "start": 25, "end": 50,
                            "easing": "SMOOTH", "stage": 2}
    assert d["stops"] == [{"name": "Half", "at": 50.0}] and d["in_menu"] is False
    assert L.from_data(d) == new
    seq = L.Sequence("T", [C(("Crane 1", "Boom up"), 0, 60)])
    import json
    back = L.from_data(json.loads(json.dumps(L.to_data(seq))))
    assert back.rows[0].child == ("Crane 1", "Boom up")


# ---------------------------------------------------------------------------
# for 0573: a master slider over two cranes, events
# ---------------------------------------------------------------------------

def test_sequence_over_two_cranes_and_events():
    a, b = crane(), crane()
    look = L.machines_lib({"Crane 1": a, "Crane 2": b})
    seq = L.Sequence("Tandem lift", [C(("Crane 1", "Boom up"), 0, 60),
                                     C(("Crane 2", "Boom up"), 20, 100, 0, 50),
                                     C(("Crane 2", "Set up for work"), 0, 20)],
                     [L.Event(62.0, "Crane 2 carries"), L.Event(20.0, "Load off the ground")])
    v = L.values(seq, 60, look)
    assert v[("Crane 1", "Boom luff")] == pytest.approx(0.9)
    assert v[("Crane 2", "Boom luff")] == pytest.approx(0.9 * 0.25)   # same joint name, another crane: apart
    assert v[("Crane 2", "Outrigger")] == pytest.approx(1.2)
    # Crane 2's Boom luff is set by two rows: its set-up (0–20 %, ends at 0.9) then Boom up from 0 → a jump, said so
    j = L.jumps(seq, look)
    assert [(x.joint, x.at) for x in j] == [(("Crane 2", "Boom luff"), 20)]
    assert j[0].text == "Crane 2 › Boom luff jumps at 20 % (by −0.9): “Crane 2 › Boom up” starts it from another place."
    assert L.child_positions(seq, 60, look)[("Crane 2", "Outriggers")] == pytest.approx(100.0)
    assert L.state_at(seq.events, 61) == {"Load off the ground": True}
    assert [e.name for e in L.crossed(seq.events, 10, 70)] == ["Load off the ground", "Crane 2 carries"]
    assert [e.name for e in L.crossed(seq.events, 70, 10)] == ["Crane 2 carries", "Load off the ground"]
    assert L.can_hold("Tandem lift", ("Crane 2", "Set up for work"), look) == (True, "")


# ---------------------------------------------------------------------------
# the drag cost
# ---------------------------------------------------------------------------

def _ten():
    lib = {}
    rows = []
    for c in range(10):
        n = f"Function {c}"
        lib[n] = L.LeadMotion(n, [R(f"J{c}.{j}", 0.0, 1.0 + j, 10 * (j % 3), 100 - 10 * (j % 4), "SMOOTH")
                                  for j in range(10)], 4.0)
        rows.append(C(n))
    top = L.LeadMotion("Ten", rows)
    L.set_windows(top, L.one_after_another(top, lib, by_time=False, overlap=10))
    lib["Ten"] = top
    lib["Nested"] = L.LeadMotion("Nested", [C("Ten", 0, 50), C("Ten", 50, 100, 100, 0)])
    return lib


def _ms(f, n):
    t = time.perf_counter()
    for i in range(n):
        f(i)
    return (time.perf_counter() - t) / n * 1000


def test_drag_cost_10_children_x_10_joints():
    lib = _ten()
    for name in ("Ten", "Nested"):
        m = lib[name]
        ms = min(_ms(lambda i: L.values(m, (i * 0.25) % 100, lib), 200) for _ in range(3))
        assert ms < 5, (name, ms)                       # a drag step must stay far below a frame (~16 ms)
    ms = min(_ms(lambda i: (L.overlaps(lib["Ten"], lib), L.jumps(lib["Ten"], lib)), 5) for _ in range(2))
    assert ms < 200, ms                                 # only when a bar is let go


if __name__ == "__main__":                              # the numbers for the report
    lib = _ten()
    for name in ("Ten", "Nested"):
        m = lib[name]
        print(name, "values()", round(min(_ms(lambda i: L.values(m, (i * 0.25) % 100, lib), 400)
                                          for _ in range(5)), 3), "ms")
    print("overlaps + jumps", round(min(_ms(lambda i: (L.overlaps(lib["Ten"], lib), L.jumps(lib["Ten"], lib)), 20)
                                        for _ in range(3)), 2), "ms")
    print("warnings", round(_ms(lambda i: L.warnings(lib["Ten"], lib), 20), 2), "ms")
