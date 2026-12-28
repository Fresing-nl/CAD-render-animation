"""Task 0858f, the sums (``core/lifting_multi_sea.py``): which winches go together, how two sides move against each other, the
load's pose from its hooks."""

from __future__ import annotations

import numpy as np
import pytest

from fresing_render.core import lifting as LP, lifting_multi as MM, lifting_multi_sea as S, lifting_ship as K


def who(name, side, mode="off", on="", on_name="the seabed"):
    return S.Who(name, side, {"": "land"}.get(side, side), mode, on, on_name)


@pytest.mark.parametrize("a, b, word", [
    (who("A", "Anna"), who("B", "Anna"), ""),
    (who("A", "Anna", K.ACTIVE), who("B", "Anna", K.ACTIVE), ""),
    (who("A", "Anna", K.ACTIVE), who("B", "Anna"), "B"),
    (who("A", "Anna", K.ACTIVE), who("B", "Anna", K.PASSIVE), "B"),
    (who("A", "Anna", K.ACTIVE), who("B", "Anna", K.ACTIVE, "Berta", "Berta"), "Berta"),
    (who("A", "Anna", K.ACTIVE), who("B", ""), ""),
])
def test_which_winches_go_together(a, b, word):
    got = S.agree([a, b])
    assert bool(got) == bool(word) and word in got
    assert not any(w in got.lower() for w in LP.FORBIDDEN_WORDS)


def test_only_a_winch_that_holds_against_the_other_side_counts():
    quay = who("Q", "")
    assert not S.held([who("A", "Anna"), quay])
    assert not S.held([who("A", "Anna", K.PASSIVE), quay])
    assert S.held([who("A", "Anna", K.ACTIVE), quay])
    assert not S.held([who("A", "Anna", K.ACTIVE, "Berta", "Berta"), quay])


def test_the_weaker_winch_counts():
    w = S.one_winch([K.Winch(speed=2.0, accel=1.0, delay=0.1, falls=1), K.Winch(speed=1.0, accel=3.0, delay=0.4, falls=1)])
    assert (w.speed, w.accel, w.delay) == (1.0, 1.0, 0.4)


def test_between_is_never_green():
    for held in (False, True):
        b = S.Between("A", "Q", "Anna", "land", 1.2, 0.3, 0.1, held, 10.0)
        r = S.between_row(b)
        assert r.status == (LP.AMBER if held else LP.RED)
        assert "1.20" in r.words and "0.30" in r.words


def test_the_modules_load_nothing_of_blender():
    import subprocess
    import sys
    code = "import sys; import fresing_render.core.lifting_multi_sea; print('bpy' in sys.modules)"
    assert subprocess.run([sys.executable, "-c", code], capture_output=True, text=True).stdout.strip() == "False"


def test_smooth_goes_through_its_points():
    x = np.linspace(0.0, 10.0, 21)
    v = np.sin(x)[:, None]
    assert np.allclose(S.smooth(x, v, x), v)


def test_no_sea_no_rows():
    assert {S.BETWEEN, S.SEA} <= set(MM.ORDER) and {S.BETWEEN, S.SEA} <= set(S.TITLES)
