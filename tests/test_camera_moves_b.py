"""Fly-over, Follow, Focus pull and the arc that keeps the machine in the picture (task 0854e), without Blender: on the
crane (8 m), a machine of 3 m and a ship of 130 m, in every picture shape. The checks project the corners themselves."""

import itertools
import math

import numpy as np
import pytest
from test_camera_moves import CRANE, PART, PICTURES, SHIP, corners, outside, pictured, thing

from fresing_render.core import camera_moves as M

SMALL = thing(3.0, "cube")
THINGS = {"crane": CRANE, "small": SMALL, "ship": SHIP}
each = pytest.mark.parametrize("S", THINGS.values(), ids=THINGS)
picture = pytest.mark.parametrize("aspect", PICTURES.values(), ids=PICTURES)


def piece(S, lo, hi):
    return M.Subject(S.lo + S.size * lo, S.lo + S.size * hi, ground=S.ground)


def one(f, i):
    return M.Frames(*[getattr(f, k)[i:i + 1] for k in ("t", "pos", "aim", "right", "up", "forward", "lens", "focus")])


def way(p):
    return float(np.linalg.norm(np.diff(p, axis=0), axis=1).sum())


def turning(S, P, degrees=35.0, fps=25.0):
    """A part that stands 0.4 s, turns ``degrees`` round the model's end in 3 s and stands 1.6 s: its middle per picture."""
    a = np.radians(np.r_[np.zeros(10), np.linspace(0.0, degrees, 75), np.full(40, degrees)])
    c = np.array([S.lo[0], S.centre[1]])
    x, y = P.centre[:2] - c
    return np.c_[c[0] + np.cos(a) * x - np.sin(a) * y, c[1] + np.sin(a) * x + np.cos(a) * y, np.full(len(a), P.centre[2])]


# ---------------------------------------------------------------------------
# Fly-over
# ---------------------------------------------------------------------------

@each
@picture
@pytest.mark.parametrize("flight", ["DOWN", "LEVEL"])
def test_a_fly_over_goes_over_the_whole_model_and_never_into_it(S, aspect, flight):
    m = M.make(M.Choices(kind="FLY_OVER", flight=flight), S, aspect=aspect)
    f = m.sample(25.0)
    assert outside(f.pos, S) and f.pos[:, 2].min() > S.hi[2]                       # over it, all the way
    assert np.abs(pictured(one(f, 0), corners(S), aspect)).max() <= 1.0            # all of it at the start
    n = int(np.argmax(S.size[:2]))                                                  # along its longer side
    assert f.pos[0, n] < S.lo[n] or f.pos[0, n] > S.hi[n]
    assert abs(f.pos[-1, n] - f.pos[0, n]) > 0.9 * S.size[n]
    assert np.ptp(f.pos[:, 1 - n]) < 1e-9 * S.size[n]
    drop = f.pos[0, 2] - f.pos[-1, 2]
    assert drop > 0.05 * S.size[2] if flight == "DOWN" else abs(drop) < 1e-9
    assert (f.up[:, 2] > 0.2).all()                                                 # the picture never turns over
    a, sign = f.aim[-1], np.sign(f.pos[-1, n] - f.pos[0, n])                         # … and looks at its far end
    assert (a >= S.lo).all() and (a <= S.hi).all() and (a - S.centre)[n] * sign > 0.6 * S.half[n]
    assert [x.code for x in m.notes] == ["OVER"]


def test_a_fly_over_follows_the_long_side_and_the_side_you_ask_for():
    along_y = M.Subject((0, 0, 0), (14, 120, 20))
    f = M.make(M.Choices(kind="FLY_OVER"), along_y).sample(10.0)
    assert np.ptp(f.pos[:, 1]) > 110 and np.ptp(f.pos[:, 0]) < 1e-6
    f = M.make(M.Choices(kind="FLY_OVER", side=0.0), SHIP).sample(10.0)
    assert f.pos[0, 0] > SHIP.hi[0] and f.pos[-1, 0] < f.pos[0, 0]


# ---------------------------------------------------------------------------
# Follow
# ---------------------------------------------------------------------------

@each
@pytest.mark.parametrize("where", ["SIDE", "BEHIND"])
def test_a_follow_is_steady_and_above_the_ground(S, where):
    """Study 0854's fault: the old ride along swung 7.9 m for the part's 2.7 m and ended under the floor."""
    P = piece(S, [0.8, 0.35, 0.6], [0.95, 0.65, 0.8])
    track = turning(S, P)
    for lag, height, aspect in itertools.product(("LITTLE", "SOFT", "LOOSE"), ("EYE", "MIDDLE", "HIGH"), PICTURES.values()):
        m = M.make(M.Choices(kind="FOLLOW", where=where, lag=lag, height=height), S, P, aspect)
        f = M.follow(m, track, 25.0)
        assert way(f.pos) < 1.15 * way(track), (lag, height, aspect)
        assert f.pos[:, 2].min() >= S.low - 1e-9
        for i in range(0, len(f), 6):
            assert np.abs(pictured(one(f, i), corners(P) + track[i] - track[0], aspect)).max() <= 0.95, (lag, height, i)
    # nothing jumps: no step in the speed of more than a few hundredths of the way
    jerk = np.linalg.norm(np.diff(f.pos, 2, axis=0), axis=1).max()
    assert jerk < 0.15 * np.linalg.norm(np.diff(track, axis=0), axis=1).max()


def test_a_follow_is_late_by_its_lag_and_catches_up():
    P = piece(CRANE, [0.4, 0.4, 0.4], [0.5, 0.5, 0.5])
    x = np.r_[np.linspace(0, 2.0, 100), np.full(100, 2.0)]                 # 0.5 m/s, then it stands
    track = P.centre + np.c_[x, 0 * x, 0 * x]
    behind = []
    for lag, s in (("LITTLE", 0.25), ("SOFT", 0.6), ("LOOSE", 1.2)):
        f = M.follow(M.make(M.Choices(kind="FOLLOW", lag=lag), CRANE, P), track, 25.0)
        off = (track - f.pos)[:, 0] - (track - f.pos)[-1, 0]
        assert off[80] == pytest.approx(0.5 * s, rel=0.12)
        behind.append(off[80])
        assert abs(off[-1]) < 1e-6 and off.min() > -1e-6                    # it never swings over
    assert behind == sorted(behind)


def test_a_follow_behind_stays_behind_through_a_bend():
    """A vehicle that drives a quarter circle: the camera ends up behind it again."""
    P = M.Subject((-2, -1, 0), (2, 1, 1.5))
    a = np.radians(np.r_[np.linspace(0, 90, 150), np.full(1, 90)])
    straight = np.linspace(0, 40, 150)
    x, y = 15 * np.sin(a), 15 * (1 - np.cos(a))
    track = np.c_[np.r_[x, np.full(150, x[-1])], np.r_[y, y[-1] + straight], np.zeros(301)] + P.centre
    S = M.Subject((-60, -60, 0), (60, 60, 5))
    f = M.follow(M.make(M.Choices(kind="FOLLOW", where="BEHIND"), S, P), track, 25.0)
    back = f.pos - track
    assert back[0, 0] < 0 and abs(back[0, 1]) < 0.3 * abs(back[0, 0])
    assert back[-1, 1] < 0 and abs(back[-1, 0]) < 0.3 * abs(back[-1, 1])
    assert f.pos[:, 2].min() > 0.0


def test_a_follow_stays_over_the_hills():
    P = piece(CRANE, [0.4, 0.4, 0.1], [0.5, 0.5, 0.2])
    track = P.centre + np.c_[np.linspace(0, 30, 200), np.zeros(200), np.zeros(200)]

    def hill(x, y):
        return 6.0 * np.exp(-((np.asarray(x) - 20.0) / 5.0) ** 2)
    f = M.follow(M.make(M.Choices(kind="FOLLOW"), CRANE, P), track, 25.0, ground=hill)
    assert (f.pos[:, 2] >= hill(f.pos[:, 0], f.pos[:, 1]) - 1e-9).all()
    assert np.abs(np.diff(f.pos[:, 2], 2)).max() < 0.02


def test_a_follow_without_a_part_asks_for_one():
    assert "PICK" in [n.code for n in M.make(M.Choices(kind="FOLLOW"), CRANE).notes]


# ---------------------------------------------------------------------------
# Focus pull
# ---------------------------------------------------------------------------

@each
@picture
def test_a_focus_pull_shows_both_parts_and_a_blur_you_see(S, aspect):
    near, far = piece(S, [0.7, 0.05, 0.5], [0.85, 0.3, 0.8]), piece(S, [0.1, 0.65, 0.2], [0.25, 0.95, 0.5])
    for when, share in (("EARLY", 0.25), ("MIDDLE", 0.5), ("LATE", 0.75)):
        m = M.make(M.Choices(kind="FOCUS_PULL", when=when, seconds=5.0), S, near, aspect, other=far)
        assert not m.notes, m.notes
        f = m.sample(25.0)
        assert outside(f.pos, near) and outside(f.pos, far) and f.pos[:, 2].min() >= S.low - 1e-9
        assert np.abs(pictured(f, corners(near), aspect)).max() <= 1.0
        assert np.abs(pictured(f, far.centre[None], aspect)).max() <= 0.85
        a, b = (np.einsum("ij,ij->i", p.centre - f.pos, f.forward) for p in (near, far))
        assert f.sharp[0] == pytest.approx(a[0]) and f.sharp[-1] == pytest.approx(b[-1]) and b[-1] > a[-1]
        half = np.interp(0.5, (1 / a - 1 / f.sharp) / (1 / a - 1 / b), f.t)
        assert half == pytest.approx(5.0 * share, abs=0.1)
        assert (np.diff(f.sharp) > -1e-3 * a[0]).all()
        # the blur of the one that is not sharp, in a picture 1920 wide (thin lens)
        fl, (n, w) = f.lens[0] / 1000, (a[0], b[0])
        assert fl * fl * (w - n) / (m.pull.fstop * w * (n - fl)) / 0.036 * 1920 >= 9.0


def test_a_focus_pull_from_the_side_you_say():
    near, far = piece(CRANE, [0.7, 0.05, 0.5], [0.85, 0.3, 0.8]), piece(CRANE, [0.1, 0.65, 0.2], [0.25, 0.95, 0.5])
    for side in (-90.0, -30.0, 20.0):
        f = M.make(M.Choices(kind="FOCUS_PULL", side=side), CRANE, near, other=far).sample(5.0)
        assert M.side_of(f.pos[0], near.centre) == pytest.approx(side, abs=1e-6)
        assert np.abs(pictured(f, corners(near), 16 / 9)).max() <= 1.0


def test_a_focus_pull_says_when_it_cannot():
    codes = [n.code for n in M.make(M.Choices(kind="FOCUS_PULL"), CRANE).notes]
    assert codes[0] == "PICK"
    P = piece(CRANE, [0.4] * 3, [0.6] * 3)
    codes = [n.code for n in M.make(M.Choices(kind="FOCUS_PULL"), CRANE, P, other=piece(CRANE, [0.41] * 3, [0.59] * 3)).notes]
    assert "NO_PULL" in codes


# ---------------------------------------------------------------------------
# "Move to" as an arc
# ---------------------------------------------------------------------------

@each
@picture
def test_an_arc_between_the_standard_views_keeps_all_of_it_in_the_picture(S, aspect):
    """Study 0854: from the front to the top the machine reached 1.4 times the picture on the way."""
    views = [(az, el) for az in (-90, 90, 180, 0) for el in (0,)] + [(-90, 89.9), (-55, 30), (-125, 30), (55, 30), (125, 30)]
    ends = []
    for az, el in views:
        m = M.make(M.Choices(kind="ORBIT", turn=5.0, side=float(az)), S, aspect=aspect)
        d = float(np.linalg.norm(m.at(0).pos[0] - S.centre)) * 1.1
        a, e = math.radians(az), math.radians(el)
        back = np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])
        up = np.array([0.0, 0.0, 1.0]) if el < 80 else -np.array([math.cos(a), math.sin(a), 0.0])
        r = np.cross(-back, up)
        r /= np.linalg.norm(r)
        mat = np.eye(4)
        mat[:3, 0], mat[:3, 1], mat[:3, 2], mat[:3, 3] = r, np.cross(r, -back), back, S.centre + back * d
        ends.append((mat, m.at(0).lens[0]))
    for (A, la), (B, lb) in itertools.permutations(ends, 2):
        m = M.swing(A, B, S.centre, lens=(la, lb), box=S, aspect=aspect, seconds=2.0)
        f = m.sample(12.0)
        got = np.abs(pictured(f, corners(S), aspect)).max(axis=(1, 2))
        assert got.max() <= max(1.0, got[0], got[-1]) + 1e-6, (got.max(), got[0], got[-1])


def test_shake_leaves_the_matrices_alone_without_a_turn():
    mats = np.random.default_rng(3).normal(size=(4, 4, 4))
    assert np.allclose(np.asarray(M.shaken(mats, np.zeros((4, 3))))[:, :3, 3], mats[:, :3, 3])


# ---------------------------------------------------------------------------
# numbers instead of words (the panel's sliders)
# ---------------------------------------------------------------------------

def test_a_words_number_is_the_word():
    """The slider standing on a word's own number gives that word's move, bit for bit."""
    for kind in M.KINDS.values():
        for key in (k for k in kind.options if k in M.LIMITS):
            for word, _l, _a, value in M.OPTIONS[key].items:
                if value is None:                                    # (a person's eye is no angle)
                    continue
                lo, hi = M.LIMITS[key]
                assert lo <= value <= hi, (key, word)
                a, b = (M.make(M.Choices(kind=kind.id, **{key: v}), CRANE, PART if kind.part else None,
                               other=M.Subject((0, 0, 0), (1, 1, 1), ground=0.0) if kind.id == "FOCUS_PULL" else None)
                        for v in (word, value))
                assert a.seconds == b.seconds
                assert a.sample(25.0).matrices().tobytes() == b.sample(25.0).matrices().tobytes(), (kind.id, key, word)


@pytest.mark.parametrize("kind", ["ORBIT", "LOOP", "PUSH_IN", "PULL_OUT", "CRANE_UP", "CRANE_DOWN", "HERO", "SLIDE",
                                  "TOP_DOWN", "TOP_UP"])
def test_sliders_at_their_ends_keep_the_rules(kind):
    """The least, the most and past them: in the picture, out of the machine, above the ground – 3 m, crane, ship."""
    k = M.KINDS[kind]
    keys = [x for x in k.options if x in M.LIMITS]
    for S in (M.Subject((0, 0, 0), (3, 2, 1.5)), CRANE, SHIP):
        for ends in itertools.product(*[(*M.LIMITS[x], 1e6) for x in keys]):
            c = M.Choices(kind=kind, **dict(zip(keys, ends)))
            m = M.make(c, S)
            f = m.sample(5.0)
            assert m.reach().max() <= 1.0 + 1e-6, c
            assert f.pos[:, 2].min() >= S.low - 1e-6, c
            assert ((f.pos < S.lo) | (f.pos > S.hi)).any(axis=1).all(), c
            assert 0.0 < m.seconds < 200.0


def test_shake_speed():
    """Twice as quick is the same shake in half the time; 1 is the shake as it was, to the last bit."""
    t = np.linspace(2.0, 8.0, 400)
    for kind in M.SHAKES:
        assert M.shake_at(kind, t, 100.0).tobytes() == M.shake_at(kind, t, 100.0, speed=1.0).tobytes()
        assert np.allclose(M.shake_at(kind, t, 100.0, speed=2.0), M.shake_at(kind, 2.0 * t, 100.0), atol=1e-12)
        ends = M.shake_at(kind, [0.0, 7.0], 7.0, loop=True, speed=1.7)
        assert np.allclose(ends[0], ends[1], atol=1e-9)              # a Loop still closes
