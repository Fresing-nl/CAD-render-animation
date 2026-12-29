"""Task 0857f, without Blender (``core/loop_choice.py``): which ties are one ring, which joints are worked out, what is said when
nothing fits, and the keys of a film between whose frames a tie may open 0.2 mm at most."""

import math

import numpy as np
import pytest

from fresing_render.core import loop_choice as C
from fresing_render.core.loops import Ball, Joint, OnLine, Rod, SetupError

import loops_models as M

X, Y, Z = M.X, M.Y, M.Z


def tied(tie, a, b):
    return C.Tied(tie, tuple(a), tuple(b))


def bars():
    """A four-bar with its coupler as a part, away from its dead points: (joints, ties)."""
    A = (.08 * math.cos(1.6), .08 * math.sin(1.6), 0.0)
    b = M.fourbar_exact(.30, .08, .25, .20, 1.6)[0]
    p = (.30 + .20 * math.cos(b), .20 * math.sin(b), 0.0)
    crank, rocker = Joint("Crank", "turn", "", (0, 0, 0), Z), Joint("Rocker", "turn", "", (.3, 0, 0), Z)
    coupler = Joint("Coupler", "turn", "Crank", A, Z)
    return [crank, coupler, rocker], [tied(OnLine("Pin", "Coupler", p, "Rocker", Z), ("Crank", "Coupler"), ("Rocker",))]


def test_ties_that_share_a_joint_are_one_ring():
    t = [tied(None, ("A", "B"), ("C",)), tied(None, ("X",), ("Y",)), tied(None, ("C", "D"), ()), tied(None, ("Y",), ("D",)),
         tied(None, ("M", "N"), ("M",))]
    assert C.rings(t[:3]) == [[0, 2], [1]]
    assert C.rings(t) == [[0, 1, 2, 3], [4]]                           # the fourth ties the two together


def test_what_carries_the_whole_ring_is_no_joint_of_it():
    t = [tied(None, ("Base", "A", "B"), ("Base", "C")), tied(None, ("Base", "A"), ("Base",))]
    assert C.chain(t) == ("A", "B", "C") and t[1].between == ["A"]


def test_the_joint_wanted_most_stays_the_users():
    J, T = bars()
    for name in ("Crank", "Rocker", "Coupler"):
        free = C.choose(J, T, [name])
        assert name not in free and len(free) == 2, (name, free)
    with pytest.raises(SetupError):
        C.choose(J, T, [], must=("Crank", "Rocker"))                    # one joint cannot close two ways


def test_a_tie_between_parts_that_do_not_move_is_said_by_name():
    J, _T = bars()
    with pytest.raises(SetupError) as why:
        C.choose(J, [tied(Rod("Stay", "Crank", (0, 0, 0), "Crank", (0, 1, 0)), ("Crank",), ("Crank",))], [])
    assert "'Stay' joins two parts that do not move against each other" in str(why.value)


def test_a_pin_in_a_flat_ring_holds_two_ways_and_a_leaning_one_three():
    J, T = bars()
    ball = Ball("Pin", "Coupler", T[0].tie.pa, "Rocker")
    assert isinstance(C.held(ball, J, Z), OnLine) and isinstance(C.held(ball, J), OnLine)
    J[2] = Joint("Rocker", "turn", "", (.3, 0, 0), (0, .3, 1))
    assert isinstance(C.held(ball, J, Z), Ball)


def test_a_fast_ring_gets_keys_between_the_frames_and_a_slow_one_none():
    J, T = bars()
    lp = C.loops_of(J, T, ["Coupler", "Rocker"])
    for turns, more in ((0.005, False), (0.5, True)):                    # turns per frame
        film = C.track(lp, {"Crank": lambda f, w=turns: 2 * math.pi * w * (f - 1)}, 9)
        assert (len(film.times) > 9) == more and film.open <= C.OPEN * 1.001 and not film.stops
        times = np.array(film.times)
        for t in np.arange(1.0, 9.0, 0.037):                            # as Blender draws it: straight between the keys
            v = {n: float(np.interp(t, times, film.rows[n])) for n in film.rows}
            assert C.gap(lp, {"Crank": 2 * math.pi * turns * (t - 1), **v}) < C.OPEN * 1.5


def test_a_stretch_where_nothing_moves_has_two_keys():
    got = C.thin([1, 2, 3, 4, 5, 6], [0, 0, 0, 1, 2, 2])
    assert got == [(1, 0), (3, 0), (4, 1), (5, 2), (6, 2)]
