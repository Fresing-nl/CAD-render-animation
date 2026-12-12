"""Task 0604a (Lifting W3 P0; study 0504, the owner's pick 3): "Over the balance point" in plain Python –
``core/lifting_wrap.balance`` moves one sling round a part along the part until the load hangs level. The test loads
are made from numbers (0602's own test pipe), nothing of any real lift."""

import numpy as np
import pytest

from fresing_render.core import lifting_wrap as W

from test_lifting_wrap import pipe


def _choke(name, V, T, x, r=0.305):
    return W.End(name, V, T, np.array([x, 0.0, 2 * r]), W.round_sling(2.0, 5.0), node="n" + name)


def _pitch(ends, m, cog, hook, axis=(1.0, 0.0, 0.0)):
    res = W.solve([W._fresh(e) for e in ends], m, cog, hook)
    assert not res.problems
    return W.pitch_of(res.hang.poses[0], axis)


def test_one_choke_goes_under_the_balance_point():
    V, T, m, cog = pipe(length=3.0)
    cog = cog + np.array([0.25, 0.0, 0.0])               # the balance point 0.25 m off the middle
    e = _choke("A", V, T, -0.4)
    hook = np.array([cog[0], 0.0, 5.0])
    assert abs(_pitch([e], m, cog, hook)) > 5.0          # put 0.65 m away from it: the pipe hangs steeply
    s, left = W.balance([e], m, cog, hook)
    assert s == pytest.approx(0.65, abs=0.03) and left < W.LEVEL
    moved = W._fresh(e, e.spot + np.array([s, 0.0, 0.0]))
    assert abs(_pitch([moved], m, cog, hook)) < W.LEVEL
    assert e.sec is None and e.held is None              # the ends handed in are left as they were


def test_two_chokes_level_by_moving_the_last():
    V, T, m, cog = pipe(length=3.0)
    a, b = _choke("A", V, T, -1.0), _choke("B", V, T, 0.7)
    hook = np.array([0.0, 0.0, 5.0])
    before = _pitch([a, b], m, cog, hook)
    assert abs(before) > 1.0                             # 0.3 m off the balance line: the pipe hangs tilted
    s, left = W.balance([a, b], m, cog, hook)
    assert left < W.LEVEL
    assert s == pytest.approx(0.3, abs=0.03)             # B goes to x = 1.0, as far from the middle as A
    b2 = W._fresh(b, b.spot + np.array([s, 0.0, 0.0]))
    assert abs(_pitch([a, b2], m, cog, hook)) < W.LEVEL


def test_moving_the_first_end_works_too():
    V, T, m, cog = pipe(length=3.0)
    a, b = _choke("A", V, T, -1.2), _choke("B", V, T, 1.0)
    hook = np.array([0.0, 0.0, 5.0])
    s, left = W.balance([a, b], m, cog, hook, index=0)
    assert left < W.LEVEL and s == pytest.approx(0.2, abs=0.03)


def test_an_end_that_cannot_level_the_load_says_so():
    V, T, m, cog = pipe(length=3.0)
    cog = cog + np.array([1.3, 0.0, 0.0])                # the balance point 0.2 m from the pipe's end
    a, b = _choke("A", V, T, -1.2), _choke("B", V, T, 0.0)
    hook = np.array([cog[0], 0.0, 5.0])
    with pytest.raises(W.WrapError) as err:
        W.balance([a, b], m, cog, hook, index=0)          # A would have to go 2.6 m along, past the pipe's end
    words = str(err.value)
    assert words.startswith("Sling A") and any(w in words for w in ("leave the part", "cannot level",
                                                                    "does not change")), words
    assert "safe" not in words.lower()


def test_no_ends_is_said():
    with pytest.raises(W.WrapError, match="No sling round a part"):
        W.balance([], 100.0, (0, 0, 0), (0, 0, 5))
