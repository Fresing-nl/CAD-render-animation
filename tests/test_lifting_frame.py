"""Task 0858b: an A-frame without Blender – its rig from a file, what the tilt does to the hook, its load per tilt, Hook to here;
charts with wave heights; the slew range and no-go areas (``core/lifting_frame.py``, ``core/lifting_deck.py``). The first numbers
are those of study 0858 (hinges at the edge, winch 18.700 m from the sheave)."""

from __future__ import annotations

import json
import math
import os

import numpy as np
import pytest

from fresing_render.core import lifting, lifting_deck as D, lifting_frame as F, lifting_library as LL, lifting_reach as LR
from fresing_render.core import lifting_setup as LS, lifting_ship as K

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fresing_render", "data", "deck_cranes")


def file(name="TEST A-FRAME") -> dict:
    with open(os.path.join(DATA, name, name + ".json"), encoding="utf-8") as fh:
        return json.load(fh)


def test_the_file_is_read_and_has_no_red_problem():
    for n in ("TEST A-FRAME", "TEST PEDESTAL CRANE"):
        it = LL.from_data(file(n))
        assert it.ok, it.problems
        assert not [p for p in LS.check(file(n)) if p.severity == lifting.RED]
        assert [p.step for p in LS.check(file(n)) if p.severity == lifting.AMBER] == ["stands"]


def by_hand(tilt: float) -> tuple[float, float]:
    """(sheave out, sheave up) from its drawing: 900 mm out and 7,700 mm up from the hinge."""
    a = math.radians(tilt)
    return 900 * math.cos(a) + 7700 * math.sin(a), 7700 * math.cos(a) - 900 * math.sin(a)


@pytest.mark.parametrize("tilt", [-25.0, -10.0, 0.0, 12.5, 45.0])
def test_the_hook_goes_where_the_rope_lets_it(tilt):
    data = file()
    x, z = by_hand(tilt)
    # the rope from the drum at (-9000, 900) to the sheave; two falls hang on it
    rope = math.hypot(x + 9000, z + 600 - 900) - math.hypot(900 + 9000, 7700 + 600 - 900)
    still, held = F.FrameRig(data, hold=False), F.FrameRig(data, hold=True)
    v = {"Tilt": tilt, "Hoist": 3000.0}
    r, h = still.radius_height(v)
    assert r == pytest.approx(x / 1000, abs=5e-6)
    assert h == pytest.approx((6223 + (z - 7700) + rope / 2 - 3000) / 1000, abs=5e-6)
    assert held.radius_height(v) == pytest.approx((x / 1000, 3.223), abs=5e-6)          # its height is kept
    # the winch lets out what the sheave's height and the rope's run take
    assert held.rope_for_hold(0.0, tilt) == pytest.approx((2 * (z - 7700) + rope) / 1000, abs=5e-6)


def test_the_payout_table_is_the_exact_way():
    rig = F.FrameRig(file(), hold=False)
    x, y = rig.payout_table()
    q = np.linspace(-25, 45, 999)
    assert np.abs(np.interp(q, x, y) - rig.payout(q)).max() < 0.2                        # mm


def test_loads_per_tilt_take_the_lower_row_and_end_where_the_table_ends():
    t = F.tables_of(file())
    assert F.rated(t, 0.0).capacity == 20000 and F.rated(t, 0.0, moving=True).capacity == 12000
    assert F.rated(t, 10.0).capacity == 18000 and F.rated(t, 30.0, True).capacity == 6000
    assert F.rated(t, 45.5).capacity is None and "ends at 45" in F.rated(t, 45.5).note
    assert F.rated(t, 0.0, False, hs=1.0).capacity == 14000                              # the next higher wave height
    got = F.rated(t, 0.0, False, hs=1.6)
    assert got.capacity is None and "1.5" in got.note


def test_hook_to_here_tilts_or_says_why_not():
    rig = F.FrameRig(file())
    ans = LR.hook_to(rig, (4000.0, 0.0, -2000.0), {"Tilt": 0.0, "Hoist": 0.0})
    assert ans.ok and ans.error_mm < 0.01
    assert rig.hook(ans.values) == pytest.approx((4000.0, 0.0, -2000.0), abs=0.01)
    far = LR.hook_to(rig, (9000.0, 0.0, 0.0), {})
    assert not far.ok and "Out of reach" in far.reason
    side = LR.hook_to(rig, (4000.0, 500.0, 0.0), {})
    assert not side.ok and "does not slew" in side.reason


def test_a_table_pasted_and_refused_in_words():
    got, bad = F.csv_tables("tilt;still;moving\n-10;5;3\n0;5,5;\nHs 2 m\n0;4;2\n", "t")
    assert not bad and [t.get("hs") for t in got] == [None, 2.0] and got[0]["still"] == [5.0, 5.5]
    for text, word in (("0;5;6", "more while tilting"), ("10;5\n0;5", "rise"), ("0;abc", "numbers"), ("", "empty"),
                       ("0;5\nHs 1 m\n0;6", "calmer")):
        assert word in " ".join(F.csv_tables(text, "t")[1]), text


CHART = "radius; still water; Hs 1.0 m; Hs 1.5 m\n5; 5; 4; 3\n10; 2; 1.5; 1\n"


def test_a_chart_with_columns_per_wave_height():
    e = LL.chart_csv(CHART, "t", "m")
    assert e.ok and [c.config for c in e.charts] == [{}, {"hs": 1.0}, {"hs": 1.5}]
    pick = [LR.chart_for(e.charts, 7.0, {"hs": hs} if hs is not None else {})[0] for hs in (None, 0.4, 1.0, 1.2)]
    assert [c.capacity[0] for c in pick] == [5000, 4000, 4000, 3000]
    none, why = LR.chart_for(e.charts, 7.0, {"hs": 1.6})
    assert none is None and "Hs 1.5 m" in why
    bad = LL.chart_csv("radius; sea state 3\n5; 5\n", "t", "m")
    assert not bad.ok and len(bad.errors) == 1 and "wave height" in bad.errors[0].lower()


def test_a_chart_that_names_no_boom_counts_for_every_boom_and_says_so():
    e = LL.chart_csv("radius; capacity\n5; 5\n", "t", "m")
    c, why = LR.chart_for(e.charts, 12.0, {})
    assert c is not None and "names no boom length" in why
    e = LL.chart_csv("boom 10 m\n5; 5\n", "t", "m")
    assert LR.chart_for(e.charts, 12.0, {})[0] is None                                     # one that names it: as before


def test_no_go_areas_from_what_stands_there():
    def block(x0, x1, y0, y1, z1=10.0):
        p = np.array([(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (0.0, z1)], float)
        return np.array([p[[0, 1, 2]], p[[4, 5, 6]], p[[1, 3, 5]], p[[3, 5, 7]], p[[0, 2, 4]], p[[2, 6, 4]], p[[1, 2, 3]]])
    # the stern to +x (yaw 0), starboard +y (the bow at -x): a house 8 m towards the bow, 4 m wide
    areas, among = D.propose(np.array([0.0, 0.0, 3.0]), 0.0, 15.0, [("House", block(-12, -8, -2, 2)),
                                                                 ("Low hatch", block(5, 7, -1, 1, 2.0)),
                                                                 ("Far mast", block(-30, -29, 0, 1))])
    assert not among and [a.name for a in areas] == ["House"]
    half = math.degrees(math.atan2(2.0, 8.0))
    assert D.turn(areas[0].first) < 180 - half and D.turn(areas[0].last) > 180 + half
    assert D.turn(areas[0].last) - D.turn(areas[0].first) < 2 * half + 25                  # its margin is 1 m, not more
    s = K.Slewing(None, None, tuple(areas))
    assert "House" in D.state_words(s, 180.0) and D.state_words(s, 0.0) == ""
    assert "House" in D.way_words(s, 90.0, 270.0) and D.way_words(s, 90.0, -90.0) == ""     # over the bow, over the stern


def test_a_range_across_the_stern():
    s = K.Slewing(270.0, 90.0, ())
    for a, ok in ((0.0, True), (89.0, True), (-80.0, True), (180.0, False), (95.0, False)):
        assert (D.state_words(s, a) == "") is ok, a


def test_an_unknown_winch_number_stays_unknown():
    n = D.winch_numbers({"winch": {"speed": 1.0}})
    assert n["speed"] == 1.0 and n["accel"] is None and n["delay"] is None and not n["modes"]
    words = D.unknown_words(1.0, None, None, 2, None, 3.0)
    assert "acceleration" in words and "reaction" in words and "speed" not in words and "side" not in words.lower()


def test_two_pieces_of_one_thing_close_together_are_one_area():
    def post(deg):
        a = math.radians(deg)
        x, y = 8 * math.cos(a), 8 * math.sin(a)
        return np.array([[(x - 0.05, y, 0), (x + 0.05, y, 0), (x, y, 9)]], float)
    foot = np.array([0.0, 0.0, 3.0])
    w = 2 * math.degrees(math.asin(1 / 8))                                                # each with its margin of 1 m
    near = D.propose(foot, 0.0, 15.0, [("Frame", np.concatenate([post(40), post(40 + w + 10)]))])[0]
    far = D.propose(foot, 0.0, 15.0, [("Frame", np.concatenate([post(40), post(40 + w + 25)]))])[0]
    assert [a.name for a in near] == ["Frame"] and [a.name for a in far] == ["Frame 1", "Frame 2"]


def test_the_proposed_path_is_no_faster_than_the_real_frame_and_winch():
    """0856e's real speeds hold for an A-frame too: the tilt's, the hoist's, and the winch's while it pays out under Hold."""
    from fresing_render.core import lifting_path as P
    rig = F.FrameRig(file(), hold=True)
    tilt, hoist, pay = rig.role["tilt"], rig.role["hoist"], rig.payout_joint
    v0 = {tilt: 20.0, hoist: 4000.0}
    target = rig.hook({tilt: -20.0, hoist: 5000.0})
    free = P.propose(rig, file(), v0, target, 500.0)
    assert free.ok and any(tilt in st.values for st in free.steps)
    for speeds in ({tilt: 0.5}, {hoist: 20.0}, {pay: 15.0}, {tilt: 2.0, hoist: 50.0, pay: 40.0}):
        pr = P.propose(rig, file(), v0, target, 500.0, speeds=speeds)
        assert [st.values for st in pr.steps] == [st.values for st in free.steps]      # the same way, only slower
        assert sum(st.seconds for st in pr.steps) > sum(st.seconds for st in free.steps)
        now = dict(v0)
        for st in pr.steps:
            after = dict(now, **st.values)
            for n, sp in speeds.items():
                a, b = (rig.value_of(pay, now), rig.value_of(pay, after)) if n == pay else (now.get(n, 0.0), after.get(n, 0.0))
                assert abs(b - a) <= sp * st.seconds + 1e-6, (n, st.label)
            now = after
