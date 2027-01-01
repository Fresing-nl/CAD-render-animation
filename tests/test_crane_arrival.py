"""An all-terrain crane drives onto site (task 0847f) without Blender: the way in, the order of the set-up, room for the wheels."""

SECS = 2      # until a run has recorded it (task 1022)

import math

import numpy as np
import pytest

from fresing_render.core import crane_arrival as A

ROLE = {"luff": "Luff", "slew": "Slew", "tele": "Telescope", "hoist": "Hoist"}
WORK = {"Outriggers": 772.5, "Jacks": 372.0, "Luff": 60.0, "Telescope": 3866.7, "Hoist": 13551.7}


@pytest.mark.parametrize("side,first", [("LEFT", -math.pi / 2), ("RIGHT", math.pi / 2), ("BEHIND", 0.0)])
@pytest.mark.parametrize("heading", [0.0, 2.1])
def test_the_way_ends_where_it_stands_looking_its_way(side, first, heading):
    P = np.array(A.way((5.0, -3.0), heading, side, 25.0, 10.0, 6.0))
    c, s = math.cos(heading), math.sin(heading)
    q = (P - (5.0, -3.0)) @ np.array([[c, -s], [s, c]])                # in the crane's own directions
    assert np.allclose(q[-1], 0.0) and abs(q[-2, 1]) < 1e-9 and q[-2, 0] < -2.0          # straight in, from behind it
    way = q[1] - q[0]
    assert math.remainder(math.atan2(way[1], way[0]) - first, 2 * math.pi) == pytest.approx(0.0, abs=1e-6)
    if side != "BEHIND":                                               # it comes across from the side it says
        assert np.sign(q[0, 1]) == (1 if side == "LEFT" else -1) and abs(q[0, 1]) > 25.0
    d = np.diff(q, axis=0)
    turns = np.abs(np.diff(np.unwrap(np.arctan2(d[:, 1], d[:, 0]))))
    assert turns.max(initial=0.0) < math.radians(30)


def test_the_bend_is_one_it_can_drive():
    assert A.radius(1 / 8.0, 1.0, 9.0, 1.0) == pytest.approx(10.0)            # the tightest it can, with room
    assert A.radius(1 / 8.0, 1.0, 1.0, 5.0) == pytest.approx(31.25)           # fast: wide
    slow = A.radius(1 / 8.0, 0.01, 9.0, 1.0)                                  # a slow steering wheel: a long way in
    assert slow > 12.0 and slow == pytest.approx(1.25 * math.sqrt(1 / (0.01 * 0.35 * math.pi / 2 / 0.65)))


def test_the_order_of_the_set_up():
    got = A.set_up(WORK, ROLE)
    assert [s.word for s in got] == ["Legs out", "Jacks down", "Boom up", "Boom out", "Hook down"]
    assert [s.beside for s in got] == [False] * 4 + [True] and got[-1].seconds == got[-2].seconds
    assert {s.joint: s.value for s in got} == WORK
    assert all(A.LEAST <= s.seconds <= A.MOST for s in got) and {s.word for s in got} <= set(A.STEP_WORDS)


def test_a_tied_hook_is_let_go_before_the_boom_moves():
    tie = A.Tie("Hook tie", 100.0, 80.0, 1320.0)
    got = A.set_up(WORK, ROLE, start={"Hoist": 640.0, "Hook tie": 100.0}, tie=tie)
    assert [s.word for s in got] == ["Legs out", "Jacks down", "Hook lowered", "Sling slack", "Hook let go", "Hook up again", "Boom up",
                                     "Boom out", "Hook down"]
    assert [(s.joint, s.value) for s in got[2:6]] == [("Hoist", 1320.0), ("Hook tie", 80.0), ("Hook tie", 0.0), ("Hoist", 0.0)]
    assert got[3].beside and got[3].seconds == got[2].seconds and not got[4].beside
    assert {s.word for s in got} <= set(A.STEP_WORDS)
    low = A.set_up(WORK, ROLE, start={"Hoist": 0.0, "Hook tie": 100.0}, tie=A.Tie("Hook tie", 100.0, 80.0, 0.0))    # it hangs low already
    assert [s.word for s in low[2:4]] == ["Hook let go", "Boom up"] and {s.joint: s.value for s in low} == {**WORK, "Hook tie": 0.0}


def test_a_low_boom_goes_up_before_it_turns():
    got = A.set_up(dict(WORK, Luff=10.0, Slew=90.0), ROLE)
    assert [(s.word, s.value) for s in got[2:5]] == [("Boom up", A.CLEAR), ("Turns round", 90.0), ("Boom down again", 10.0)]
    assert [s.word for s in A.set_up({"Outriggers": 5.0, "Jacks": 5.0}, ROLE)] == ["Legs out", "Jacks down"]


def test_what_stays_gets_no_step():
    got = A.set_up(dict(WORK, Hoist=800.0), ROLE, start={"Hoist": 800.0})      # a hook without rope
    assert "Hook down" not in [s.word for s in got] and not got[-1].beside
    got = A.set_up(dict(WORK, Telescope=0.0), ROLE)
    assert got[-1].word == "Hook down" and not got[-1].beside
    assert A.ready_to_lift(WORK) and not A.ready_to_lift(dict(WORK, Jacks=0.0)) and not A.ready_to_lift({})
