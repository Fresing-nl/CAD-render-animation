"""Task 0803a: the swinging load's pendulum against theory (core/swing.py, no Blender)."""
import math

import numpy as np
import pytest

from fresing_render.core import swing as S

G = S.G


def crossings(t, x):
    i = np.nonzero((x[:-1] < 0) & (x[1:] >= 0))[0]
    return t[i] - x[i] * (t[i + 1] - t[i]) / (x[i + 1] - x[i])


def free(L, deg, zeta, fps=60, seconds=60.0):
    n = int(seconds * fps) + 1
    a = math.radians(deg)
    u = S.solve(np.zeros((n, 3)), L, fps, S.Style(1.0, zeta), start=(math.sin(a), 0, -math.cos(a)))
    return np.arange(n) / fps, np.arcsin(u[:, 0])


def agm_period(L, deg):
    """The exact period of a pendulum let go at ``deg`` (arithmetic-geometric mean)."""
    a, b = 1.0, math.cos(math.radians(deg) / 2)
    for _ in range(8):
        a, b = (a + b) / 2, math.sqrt(a * b)
    return 2 * math.pi * math.sqrt(L / G) / a


@pytest.mark.parametrize("L", [2.0, 5.0, 20.0, 60.0])
@pytest.mark.parametrize("deg", [1.0, 8.0, 40.0])
def test_period(L, deg):
    t, x = free(L, deg, 0.0, seconds=max(60.0, 6 * 2 * math.pi * math.sqrt(L / G)))
    c = crossings(t, x)
    assert np.mean(np.diff(c)) == pytest.approx(agm_period(L, deg), rel=1e-4)
    assert abs(x).max() == pytest.approx(math.radians(deg), rel=1e-4)       # no energy made or lost


@pytest.mark.parametrize("name", ["CALM", "LIVELY"])
def test_damping(name):
    z = S.STYLES[name].zeta
    t, x = free(5.0, 1.0, z, fps=240)
    i = [k for k in range(1, len(x) - 1) if x[k] > x[k - 1] and x[k] >= x[k + 1]][:3]
    want = math.exp(-2 * math.pi * z / math.sqrt(1 - z * z))
    assert x[i[1]] / x[i[0]] == pytest.approx(want, rel=2e-3)
    assert t[i[1]] - t[i[0]] == pytest.approx(2 * math.pi * math.sqrt(5 / G) / math.sqrt(1 - z * z), abs=0.006)


def test_hoisting_changes_the_swing_as_theory_says():
    """Slowly shortened, the angle grows as L^(-3/4) (the pendulum's adiabatic invariant)."""
    fps, n = 60, 60 * 120 + 1
    t = np.arange(n) / fps
    L = 20 - 15 * (t / 120)
    a = math.radians(1.0)
    u = S.solve(np.zeros((n, 3)), L, fps, S.Style(1.0, 0.0), start=(math.sin(a), 0, -math.cos(a)))
    x = np.arcsin(u[:, 0])
    assert abs(x[-400:]).max() / a == pytest.approx((20 / 5) ** 0.75, rel=0.03)


def smooth(t, t0, T, d):
    p = np.clip((t - t0) / T, 0, 1)
    return d * p * p * (3 - 2 * p)


def test_a_small_push_is_exact():
    """Steady push a: the load leans atan(a / g); below half the limit nothing is held back."""
    fps, n = 30, 30 * 60 + 1
    t = np.arange(n) / fps
    a = 0.02 * G * math.tan(S.STYLES["LIVELY"].top)
    p = np.c_[0.5 * a * t ** 2, 0 * t, 0 * t]
    u = S.solve(p, 5.0, fps, S.STYLES["LIVELY"])
    assert S.angles(u)[-60] == pytest.approx(math.atan(a / G), rel=0.02)   # (the start still rings, 1.6 %)
    assert u[-60, 0] < 0                                                    # it lags behind


@pytest.mark.parametrize("ease", ["smooth", "linear"])
@pytest.mark.parametrize("name", ["CALM", "LIVELY"])
def test_frames_per_second_do_not_change_the_swing(ease, name):
    got = {}
    for fps in (24, 30, 60):
        t = np.arange(20 * fps + 1) / fps
        x = smooth(t, 1, 4, 5.0) if ease == "smooth" else 5.0 * np.clip((t - 1) / 4, 0, 1)
        u = S.solve(np.c_[x, 0 * t, 0 * t], 5.0 - smooth(t, 6, 3, 2.0), fps, S.STYLES[name])
        got[fps] = np.degrees(np.arcsin(u[:: fps // 6, 0]))                 # 6 moments a second, the same for all
    top = np.abs(got[60]).max()
    for fps in (24, 30):
        d = np.abs(got[fps] - got[60]).max()
        print(ease, name, fps, f"top {top:.2f} deg, off by {d:.4f} deg")
        assert d < 0.03 * top


def test_twice_the_same():
    t = np.arange(301) / 25
    p = np.c_[smooth(t, 1, 3, 4), smooth(t, 2, 3, 2), 0 * t]
    a, b = (S.solve(p, 6.0, 25, S.STYLES["CALM"]) for _ in range(2))
    assert np.array_equal(a, b)


def test_a_wild_film_stays_in_its_style():
    """60 m of boom slewed 90 degrees in 4 s, and 1 s starts and stops: never past the largest angle, comes to rest."""
    t = np.arange(30 * 40 + 1) / 30
    a = smooth(t, 1, 4, math.pi / 2)
    p = np.c_[60 * np.cos(a), 60 * np.sin(a), 0 * t + 40]
    for st in S.STYLES.values():
        u = S.shown(S.solve(p, 30.0, 30, st), st)
        assert np.isfinite(u).all() and S.angles(u).max() < st.top
    u = S.solve(np.c_[smooth(t, 1, 1, 6), 0 * t, 0 * t], 4.0, 30, S.STYLES["CALM"])
    assert S.angles(u).max() > math.radians(1.0) and S.angles(u)[30 * 20:].max() < math.radians(0.1)


def test_a_jump_starts_again():
    p = np.zeros((200, 3))
    p[100:, 0] = 8.0
    assert S.jumps(p, 25) == [100]
    assert S.angles(S.solve(p, 5.0, 25, S.STYLES["LIVELY"])).max() == 0


def test_guided_at_the_ground():
    z = np.r_[np.zeros(10), np.linspace(0, 5, 50), np.full(20, 5.0), np.linspace(5, 0.5, 40), np.full(10, 0.5)]
    # (0 is also the first sample of the way up, 0.5 the last of the way down)
    assert S.lows(z) == [(0, 10), (119, 129)]
    p = np.c_[0 * z, 0 * z, z]
    g = S.guided(p, [0, 10, 119, 129])
    assert g[0] == 1 and g[-1] == 1 and g[65] == 0 and ((g >= 0) & (g <= 1)).all()
    assert (np.diff(g[:60]) <= 0).all() and (np.diff(g[80:]) >= 0).all()


def test_let_go_sideways_too():
    """A load that stands on the ground at the start and is only slewed off is let go after a metre."""
    x = np.linspace(0, 6, 61)
    p = np.c_[x, 0 * x, 0 * x]
    assert S.lows(p[:, 2]) == [(0, 60)]
    g = S.guided(p, [0])
    assert g[0] == 1 and 0 < g[5] < 1 and not g[10:].any()


def test_the_hook_that_never_goes_down_has_one_low():
    assert S.lows(np.full(50, 3.0)) == [(0, 49)]
    assert S.lows(np.linspace(0, 1, 20))[0][0] == 0 and S.lows(np.linspace(1, 0, 20))[-1][1] == 19
