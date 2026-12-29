"""Ready-made camera moves (task 0854a): every move keeps what it looks at in the picture, out of its box and above the
ground, on things of 0.2 m, 8 m and 130 m in every picture shape; the arcs are true arcs; the pace, the shake, the words
for what cannot be done; "Move to" as an arc. The checks project the corners themselves (not with the module's sums)."""

import dataclasses
import itertools
import json
import math
import os

import numpy as np
import pytest
import steady

from fresing_render.core import camera_moves as M
from fresing_render.core import camera_path

HERE = os.path.dirname(os.path.abspath(__file__))
SIZES = (0.2, 8.0, 130.0)
SHAPES = {"wide": (1.0, 0.25, 0.3), "tall": (0.2, 0.2, 1.0), "flat": (1.0, 0.8, 0.05), "cube": (1.0, 1.0, 1.0),
          "deep": (0.1, 1.0, 0.2)}
PICTURES = {"16:9": 16 / 9, "1:1": 1.0, "9:16": 9 / 16}
CRANE = M.Subject((0, 0, 0), (8, 3, 3.18))
SHIP = M.Subject((0, -14.7, -0.3), (130, 14.4, 37.8), ground=M.ground_of(-0.3, 37.8, water=6.0))
PART = M.Subject((6, 1, 1), (7, 2, 2), ground=0.0)
# task 0854e's three show it another way on purpose (a Fly-over leaves the model behind it, a Focus pull shows two parts):
# their own rules stand in tests/test_camera_moves_b.py
WHOLE = [k for k in M.KINDS if k not in ("FLY_OVER", "FOLLOW", "FOCUS_PULL")]


def thing(size, shape, at=(0.0, 0.0, 0.0)):
    lo = np.array(at, float)
    return M.Subject(lo, lo + np.array(SHAPES[shape]) * size)


def part_of(S):
    return M.Subject(S.lo + S.size * [0.7, 0.1, 0.6], S.lo + S.size * [0.85, 0.35, 0.85], ground=S.ground)


def corners(S):
    return np.array(list(itertools.product(*zip(S.lo, S.hi))))


def pictured(frames, points, aspect):
    """n x points x 2: where points are drawn, -1 … 1 = the picture; NaN behind the camera (a plain pinhole)."""
    inv = np.linalg.inv(frames.matrices())
    p = np.einsum("nij,kj->nki", inv, np.c_[points, np.ones(len(points))])
    z = np.where(p[..., 2] < 0, -p[..., 2], np.nan)
    long_side = 18.0 / frames.lens[:, None]
    tx, ty = (long_side, long_side / aspect) if aspect >= 1 else (long_side * aspect, long_side)
    return np.stack((p[..., 0] / z / tx, p[..., 1] / z / ty), axis=-1)


def outside(pos, S):
    return ((pos < S.lo) | (pos > S.hi)).any(axis=1).all()


def every_choice(kind):
    keys = [k for k in kind.options if k in M.OPTIONS and k not in ("pace", "way")]
    for picks in itertools.product(*[[i[0] for i in M.OPTIONS[k].items] for k in keys]):
        for turn in kind.turns or (None,):
            yield M.Choices(kind=kind.id, turn=turn, seconds=4.0, **dict(zip(keys, picks)))


# ---------------------------------------------------------------------------
# the rules every move keeps
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("kind", WHOLE)
def test_in_the_picture_out_of_the_box_above_the_ground(kind):
    """Every move with every choice, three sizes, five shapes, three pictures, the model and a part of it."""
    k = M.KINDS[kind]
    done = 0
    for size, shape, aspect in itertools.product(SIZES, SHAPES, PICTURES.values()):
        S = thing(size, shape)
        for part in (None, part_of(S)) if k.part else (None,):
            T = part or S
            for c in every_choice(k):
                m = M.make(c, S, part, aspect)
                f = m.sample(30.0)
                what = (kind, size, shape, aspect, part is not None, c)
                assert outside(f.pos, T), what
                assert f.pos[:, 2].min() >= S.low - 1e-9 * size, what
                xy = np.abs(pictured(f, corners(T), aspect))
                if kind == "SLIDE" and c.look == "AHEAD":            # (says so; its middle stays in)
                    assert "PASSES" in [n.code for n in m.notes], what
                    xy = np.abs(pictured(f, T.centre[None], aspect))
                assert xy.max() <= 1.0 + 1e-6, what                  # (a NaN – behind the camera – fails too)
                assert "LEAVES" not in [n.code for n in m.notes], what
                done += 1
    assert done >= 45


@pytest.mark.parametrize("kind", WHOLE)
def test_fills_the_picture(kind):
    """In is not enough: somewhere on the way the model comes near the picture's edge."""
    for S, aspect in itertools.product((CRANE, SHIP), PICTURES.values()):
        m = M.make(M.Choices(kind=kind), S, None, aspect)
        assert m.reach().max() > 0.88, (kind, aspect, m.reach().max())


@pytest.mark.parametrize("kind", list(M.KINDS))
def test_same_choices_same_move_bit_for_bit(kind):
    for shake in ("NONE", "HANDHELD"):
        c = M.Choices(kind=kind, shake=shake, seed=4)
        a, b = (M.make(dataclasses.replace(c), M.Subject((0, 0, 0), (8, 3, 3.18)), M.Subject((6, 1, 1), (7, 2, 2)))
                for _ in range(2))
        assert a.sample(50.0).matrices().tobytes() == b.sample(50.0).matrices().tobytes()
        whole = a.sample(50.0)
        for i in (0, 7, len(whole) // 2, len(whole) - 1):            # one moment is that picture
            assert np.allclose(a.at(whole.t[i]).matrices()[0], whole.matrices()[i], rtol=0, atol=1e-12)


@pytest.mark.parametrize("kind", [k for k in M.KINDS if k != "LOOP"])
def test_starts_and_stops_without_a_jump(kind):
    """No speed at both ends, and nowhere a step in the speed (place and view)."""
    m = M.make(M.Choices(kind=kind), CRANE, PART if M.KINDS[kind].part else None)
    f = m.sample(100.0)
    for way in (f.pos, f.forward * m.distance):
        v = np.linalg.norm(np.diff(way, axis=0), axis=1)
        if v.max() < 1e-9:
            continue
        assert v[0] < 0.02 * v.max() and v[-1] < 0.02 * v.max()
        steps = np.linalg.norm(np.diff(way, 2, axis=0), axis=1)
        assert steps.max() < 0.03 * v.max()
    # before the start and after the end it stands still
    assert np.array_equal(m.at(-1.0).pos, m.at(0.0).pos) and np.array_equal(m.at(99.0).pos, m.at(m.seconds).pos)


def test_a_model_far_from_the_origin_gets_the_same_move():
    far = np.array([4000.0, -2500.0, 60.0])
    for kind in M.KINDS:
        c = M.Choices(kind=kind)
        a = M.make(c, CRANE, PART).sample(10.0)
        b = M.make(c, M.Subject(CRANE.lo + far, CRANE.hi + far), M.Subject(PART.lo + far, PART.hi + far, 60.0)).sample(10.0)
        assert np.allclose(a.pos + far, b.pos, atol=1e-6) and np.allclose(a.forward, b.forward, atol=1e-7), kind


def test_the_size_scales_the_move():
    """The same picture of a thing ten times as large (away from the rules in metres: the eye, the lowest place)."""
    big = M.Subject((0, 0, 0), (80, 30, 31.8))
    for kind in ("ORBIT", "LOOP", "PUSH_IN", "SLIDE", "TOP_DOWN"):
        a, b = (M.make(M.Choices(kind=kind, seconds=5.0), s) for s in (CRANE, big))
        assert np.allclose(a.sample(5.0).pos * 10, b.sample(5.0).pos, rtol=1e-7, atol=1e-6), kind


# ---------------------------------------------------------------------------
# move by move
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("turn", [90.0, 180.0, 360.0])
@pytest.mark.parametrize("S", [CRANE, SHIP], ids=["crane", "ship"])
def test_orbit_is_a_true_circle(S, turn):
    m = M.make(M.Choices(turn=turn), S)
    f = m.sample(50.0)
    r = np.linalg.norm(f.pos - S.centre, axis=1)
    assert np.ptp(r) < 1e-9 * r[0] and np.ptp(f.pos[:, 2]) < 1e-9 * r[0]
    a = np.unwrap(np.arctan2(*(f.pos - S.centre)[:, 1::-1].T))
    assert math.degrees(a[-1] - a[0]) == pytest.approx(turn, abs=1e-6)
    assert math.degrees(math.asin((f.pos[0, 2] - S.centre[2]) / r[0])) == pytest.approx(20.0)


def test_orbit_choices():
    right, left = (M.make(M.Choices(way=w), CRANE).sample(25.0) for w in ("RIGHT", "LEFT"))
    assert ((right.pos[40] - right.pos[30]) @ right.right[30]) > 0 > ((left.pos[40] - left.pos[30]) @ left.right[30])
    near, normal, far = (M.make(M.Choices(distance=d), CRANE).distance for d in ("CLOSE", "NORMAL", "ROOMY"))
    assert near < normal < far
    eye, middle, high = (M.make(M.Choices(height=h), CRANE).at(0).pos[0, 2] for h in ("EYE", "MIDDLE", "HIGH"))
    assert eye == pytest.approx(1.7) and eye < middle < high
    # round a part: its own middle and its own size
    m = M.make(M.Choices(), CRANE, PART)
    assert np.allclose(m.sample(10.0).aim, PART.centre) and m.distance < 6.0
    assert M.make(M.Choices(side=30.0), CRANE).at(0).pos[0, 1] > CRANE.centre[1]


def test_loop_runs_on_without_a_jump():
    for shake in ("NONE", "WALK"):
        m = M.make(M.Choices(kind="LOOP", shake=shake), CRANE)
        f = m.sample(25.0)
        assert len(f) == round(m.seconds * 25)                       # the last picture is not the first once more
        pos, view = np.vstack([f.pos, f.pos[:2]]), np.vstack([f.forward, f.forward[:2]])
        v = np.linalg.norm(np.diff(pos, axis=0), axis=1)
        assert np.ptp(v) < 1e-6 * v[0]                               # an even speed, over the seam too
        turn = np.linalg.norm(np.diff(view, 2, axis=0), axis=1)
        assert turn[-2:].max() <= turn[:-2].max() * 1.05
    m = M.make(M.Choices(kind="LOOP"), CRANE)
    assert np.allclose(m.at(m.seconds + 1.0).pos, m.at(1.0).pos)


def test_push_in_and_pull_out():
    S, P = CRANE, PART
    m = M.make(M.Choices(kind="PUSH_IN", closeness="CLOSE"), S, P)
    f = m.sample(25.0)
    assert np.allclose(f.aim[0], S.centre) and np.allclose(f.aim[-1], P.centre)
    whole = np.abs(pictured(f, corners(S), 16 / 9)).max(axis=(1, 2))
    part = np.ptp(pictured(f, corners(P), 16 / 9)[..., 1], axis=1)
    assert whole[0] <= 1.0 < whole[-1]                               # from the whole model …
    assert (np.diff(part) > -1e-9).all() and part[-1] > 2 * part[0]  # … the part grows all the way
    line = np.cross(f.pos - f.pos[0], f.pos[-1] - f.pos[0])
    assert np.abs(line).max() < 1e-9                                 # a straight line
    ends = [np.linalg.norm(M.make(M.Choices(kind="PUSH_IN", closeness=c), S, P).at(99).pos[0] - P.centre)
            for c in ("LITTLE", "HALF", "CLOSE")]
    assert ends[0] > ends[1] > ends[2]
    back = M.make(M.Choices(kind="PULL_OUT", closeness="CLOSE"), S, P).sample(25.0)
    assert np.allclose(back.pos[::-1], f.pos, atol=1e-9)
    # without a part: closer to the model itself
    m = M.make(M.Choices(kind="PUSH_IN"), S)
    assert m.reach()[0] < 0.75 and m.reach()[-1] == pytest.approx(1 / 1.04, abs=1e-6)


def test_crane_up_and_down():
    f = M.make(M.Choices(kind="CRANE_UP"), CRANE).sample(25.0)
    assert f.pos[0, 2] == pytest.approx(1.7) and (np.diff(f.pos[:, 2]) >= 0).all() and f.pos[-1, 2] > 2 * 3.18 - 1e-9
    assert f.forward[-1, 2] < -0.2 < f.forward[0, 2]                 # tilts down as it rises
    tops = [M.make(M.Choices(kind="CRANE_UP", rise=r), CRANE).at(99).pos[0, 2] for r in ("LITTLE", "ABOVE", "DRONE")]
    assert 3.18 < tops[0] < tops[1] < tops[2]
    assert np.allclose(M.make(M.Choices(kind="CRANE_DOWN"), CRANE).sample(25.0).pos[::-1], f.pos, atol=1e-9)
    for size, shape in itertools.product(SIZES, SHAPES):             # up is up beside a flat thing too
        z = M.make(M.Choices(kind="CRANE_UP", rise="LITTLE"), thing(size, shape)).sample(5.0).pos[:, 2]
        assert z[-1] > z[0] + 0.05 * size, (size, shape)


def test_hero_is_low_and_wide():
    for S, z in ((CRANE, 1.7), (SHIP, 7.7)):
        m = M.make(M.Choices(kind="HERO"), S)
        f = m.sample(25.0)
        assert np.allclose(f.pos[:, 2], z) and (f.lens == 24.0).all()
        r = np.linalg.norm((f.pos - S.centre)[:, :2], axis=1)
        assert np.ptp(r) < 1e-9 * r[0]
        # nearer than the same arc with the Orbit's lens
        assert r[0] < M.make(M.Choices(kind="HERO", lens=40.0), S).distance


def test_slide_is_a_straight_track():
    m = M.make(M.Choices(kind="SLIDE"), CRANE)
    f = m.sample(25.0)
    d = f.pos - f.pos[0]
    assert np.abs(d[:, 1:]).max() < 1e-9 and (np.diff(d[:, 0]) >= 0).all()
    assert np.allclose(f.aim, CRANE.centre)
    held = M.make(M.Choices(kind="SLIDE", look="AHEAD"), CRANE)
    assert np.ptp(held.sample(25.0).forward, axis=0).max() < 1e-12
    short, long_ = (np.ptp(M.make(M.Choices(kind="SLIDE", travel=t, look="AHEAD"), CRANE).sample(5.0).pos[:, 0])
                    for t in ("HALF", "WHOLE"))
    assert short < long_


def test_top_down_starts_as_a_plan():
    for ends, az in (("FRONT", -90.0), ("CORNER", -60.0), ("SIDE", 0.0)):
        m = M.make(M.Choices(kind="TOP_DOWN", ends=ends), CRANE)
        f = m.sample(50.0)
        assert np.allclose(f.forward[0], (0, 0, -1), atol=1e-12)     # straight down, not nearly
        a = math.radians(az)
        assert np.allclose(f.up[0], (-math.cos(a), -math.sin(a), 0), atol=1e-12)
        assert np.allclose(f.right, f.right[0], atol=1e-12)          # one upright arc: the picture never turns
        r = np.linalg.norm(f.pos - CRANE.centre, axis=1)
        assert np.ptp(r) < 1e-9 * r[0]                               # the model does not grow half way
        assert -f.forward[-1, 2] == pytest.approx(math.sin(math.radians(10.0)))
        up = M.make(M.Choices(kind="TOP_UP", ends=ends), CRANE).sample(50.0)
        assert np.allclose(up.pos[::-1], f.pos, atol=1e-9)


# ---------------------------------------------------------------------------
# the ground, the pace, the words
# ---------------------------------------------------------------------------

def test_ground_of():
    assert M.ground_of(0.5, 3.0) == 0.5                              # nothing known: its lowest point
    assert M.ground_of(-6.0, 30.0, water=0.0) == 0.0                 # a ship's keel is under water
    assert M.ground_of(-6.0, 30.0, floor=3.0, water=0.0) == 3.0      # at the quay: the quay
    assert M.ground_of(10.0, 14.0, floor=0.0) == 0.0                 # hanging in a hall: the hall's floor
    assert M.ground_of(-40.0, -38.0, floor=-40.5, water=0.0) == -40.5    # on the seabed: filmed under water


def test_the_ship_is_seen_from_above_the_water():
    """Study 0675: an eye-level orbit from the model's lowest point went under water."""
    for kind in M.KINDS:
        z = M.make(M.Choices(kind=kind, height="EYE"), SHIP).sample(20.0).pos[:, 2]
        assert z.min() >= 6.3 - 1e-9, kind
    assert M.make(M.Choices(height="EYE"), SHIP).at(0).pos[0, 2] == pytest.approx(7.7)
    # most of it under the ground: steeper, not under it
    pile = M.Subject((0, 0, -60), (8, 8, 20), ground=0.0)
    for kind in M.KINDS:
        m = M.make(M.Choices(kind=kind), pile)
        assert m.sample(20.0).pos[:, 2].min() >= 0.3 - 1e-9, kind
        assert kind not in WHOLE or m.reach().max() <= 1.0 + 1e-9, kind


def test_pace():
    assert M.make(M.Choices(), M.Subject((0, 0, 0), (3, 2, 2))).seconds == 6.0
    assert M.make(M.Choices(), CRANE).seconds == 6.6                 # study 0675's numbers
    assert M.make(M.Choices(), SHIP).seconds == pytest.approx(8.5, abs=0.11)
    assert M.seconds_for(300.0, 6.0) / M.seconds_for(30.0, 6.0) == pytest.approx(1.5 / 1.25)
    quick, calm = (M.make(M.Choices(pace=p), CRANE).seconds for p in ("QUICK", "CALM"))
    assert quick < 6.6 < calm
    assert M.make(M.Choices(turn=360.0), CRANE).seconds > M.make(M.Choices(), CRANE).seconds
    assert M.make(M.Choices(seconds=3.25), CRANE).seconds == 3.25
    assert M.make(M.Choices(), SHIP, PART).seconds == 6.0            # round a small part of a big ship: the part's pace


def codes(*a, **k):
    m = M.make(*a, **k)
    for n in m.notes:
        assert n.text.endswith(".") and len(n.text) < 200
    return {n.code for n in m.notes}


def test_what_cannot_be_done_is_said():
    assert codes(M.Choices(), CRANE) == set()
    assert codes(M.Choices(height="EYE"), thing(0.2, "cube")) == {"SMALL"}
    assert codes(M.Choices(kind="SLIDE", look="AHEAD"), CRANE) == {"PASSES"}
    high = M.Subject((60, 0, 35), (61, 1, 36), ground=6.0)
    assert "FAR" in codes(M.Choices(height="EYE"), SHIP, high)
    inside = M.Subject((60, 0, 10), (61, 1, 11), ground=6.0)
    assert codes(M.Choices(kind="PUSH_IN", closeness="CLOSE"), SHIP, inside) == {"AMONG"}
    assert "SAME_SIZE" in codes(M.Choices(kind="PUSH_IN"), CRANE, M.Subject((0.1, 0, 0), (8, 3, 3.1)))
    assert "UNDER" in codes(M.Choices(), SHIP, M.Subject((60, 0, 0), (61, 1, 1), ground=6.0))


def test_wrong_input_is_refused_in_words():
    for c in (M.Choices(kind="ZOOM"), M.Choices(height="ROOF"), M.Choices(shake="QUAKE"), M.Choices(motion="FAST"),
              M.Choices(pace="SLOW")):
        with pytest.raises(ValueError, match="is not one of"):
            M.make(c, CRANE)
    with pytest.raises(ValueError, match="size could not be read"):
        M.Subject((0, 0, 0), (1, math.nan, 1))
    with pytest.raises(ValueError, match="picture's shape"):
        M.make(M.Choices(), CRANE, aspect=0.0)
    m = M.make(M.Choices(), M.Subject((1, 1, 1), (1, 1, 1)))         # a point: a camera close to it, no crash
    assert np.isfinite(m.sample(10.0).matrices()).all()


def test_the_panel_can_draw_every_choice():
    for k in M.KINDS.values():
        assert k.label and k.about and set(k.options) <= set(M.OPTIONS) | {"turn"}
        assert ("turn" in k.options) == bool(k.turns) and (not k.turns or k.turn in k.turns)
    for o in M.OPTIONS.values():
        assert o.default in [i[0] for i in o.items] and getattr(M.Choices(), o.key) == o.default


def test_facing_and_side_of():
    assert M.facing(CRANE, PART) == -50.0
    assert M.facing(CRANE, M.Subject((0, 2.5, 1), (0.5, 3, 2))) == 130.0
    m = M.make(M.Choices(side=33.0), CRANE)
    assert M.side_of(m.at(0).pos[0], CRANE.centre) == pytest.approx(33.0)


# ---------------------------------------------------------------------------
# shake
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("kind", list(M.SHAKES))
def test_shake_is_a_small_turn(kind):
    s = M.SHAKES[kind]
    t = np.linspace(0, 20, 2001)
    a = np.degrees(M.shake_at(kind, t, 20.0))
    assert 0.3 * s.turn < np.abs(a).max() <= s.turn + 1e-9
    assert np.abs(a[[0, -1]]).max() == 0.0 and np.abs(np.diff(a, axis=0))[[0, -1]].max() < 0.01 * s.turn
    assert np.array_equal(a, np.degrees(M.shake_at(kind, t, 20.0)))
    assert not np.allclose(a, np.degrees(M.shake_at(kind, t, 20.0, seed=2)))
    assert np.allclose(np.degrees(M.shake_at(kind, t, 20.0, strength=2.0)), 2 * a)
    for size in SIZES:                                               # the same turn at every size, the place untouched
        S = thing(size, "wide")
        still, shaken = (M.make(M.Choices(kind="PUSH_IN", shake=k, seconds=8.0), S) for k in ("NONE", kind))
        f = shaken.sample(25.0)
        plain = dataclasses.replace(shaken, choices=still.choices).sample(25.0)
        assert np.array_equal(f.pos, plain.pos)
        off = np.degrees(np.arccos(np.clip((f.forward * plain.forward).sum(axis=1), -1, 1)))
        assert 0.2 * s.turn < off.max() < 1.5 * s.turn
        assert np.abs(np.einsum("nij,nik->njk", f.matrices()[:, :3, :3], f.matrices()[:, :3, :3]) - np.eye(3)).max() < 1e-12


def test_shaken_the_subject_stays_in_the_picture():
    for kind, shake, aspect in itertools.product(WHOLE, M.SHAKES, PICTURES.values()):
        for seed in (1, 2):
            m = M.make(M.Choices(kind=kind, shake=shake, distance="CLOSE", seed=seed), CRANE, aspect=aspect)
            assert np.abs(pictured(m.sample(25.0), corners(CRANE), aspect)).max() <= 1.0, (kind, shake, aspect)


# ---------------------------------------------------------------------------
# many points, a curve from a move, Blender's camera, the time it takes
# ---------------------------------------------------------------------------

def test_part_corners_give_a_tighter_picture():
    """A crane leaves most of its box empty: with its parts' corners the camera comes closer, and all are still in."""
    rng = np.random.default_rng(3)
    boom = np.c_[np.linspace(0, 8, 400), 1.5 + rng.normal(0, 0.1, 400), np.linspace(0, 6, 400)]
    foot = rng.random((400, 3)) * [2, 3, 1]
    pts = np.vstack([boom, foot])
    S = M.Subject(pts.min(axis=0), pts.max(axis=0), points=pts)
    box = M.Subject(S.lo, S.hi)
    for kind in WHOLE:
        c = M.Choices(kind=kind, height="EYE")
        m, whole = M.make(c, S), M.make(c, box)
        assert np.abs(pictured(m.sample(25.0), pts, 16 / 9)).max() <= 1.0, kind
        assert m.distance <= whole.distance * (1 + 1e-9), kind
        assert outside(m.sample(25.0).pos, S), kind
    assert M.make(M.Choices(), S).distance < 0.97 * M.make(M.Choices(), box).distance


def test_no_stray_from_the_arc():
    """The prototype's numbers (``tasks/0675/results/stray.json``) or better: the move itself is exact; a curve through
    13 of its places strays no more than the prototype's did."""
    with open(os.path.join(HERE, "..", "tasks", "0675", "results", "stray.json"), encoding="utf-8") as fh:
        was = {r["move"]: r["stray_pct"] for r in json.load(fh)["crane"]["stray"] if r["points"] == 13}
    for name, c in (("Orbit 90°", M.Choices(turn=90.0)), ("Orbit 180°", M.Choices(turn=180.0)),
                    ("Orbit 360° (closed loop)", M.Choices(kind="LOOP")), ("Top-down to side", M.Choices(kind="TOP_DOWN"))):
        m = M.make(c, CRANE)
        pts, way = m.places(13)
        assert np.allclose(np.linalg.norm(way, axis=1), 1.0)
        assert np.abs(((pts - CRANE.centre) * way).sum(axis=1)).max() < 1e-4 * m.distance     # along the arc
        curve = camera_path.Path(pts, closed=m.closed).dense
        exact = m.path(np.linspace(0, 1, 1441))[0] + m.origin
        off = max(np.linalg.norm(exact - q, axis=1).min() for q in curve[::7])
        assert 100 * off / m.distance <= was[name] + 0.02, name


def test_blender_draws_it_where_the_move_says():
    """The matrices and the lens in Blender's own camera: the corners land where this file's pinhole puts them."""
    bpy = pytest.importorskip("bpy")
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Matrix, Vector
    scene = bpy.data.scenes.new("moves")
    data = bpy.data.cameras.new("moves")
    cam = bpy.data.objects.new("moves", data)
    scene.collection.objects.link(cam)
    try:
        for (w, h), kind in itertools.product(((1600, 900), (900, 1600)), ("ORBIT", "TOP_DOWN", "HERO")):
            scene.render.resolution_x, scene.render.resolution_y = w, h
            f = M.make(M.Choices(kind=kind, shake="WALK"), CRANE, aspect=w / h).at(1.3)
            data.lens = float(f.lens[0])
            cam.matrix_world = Matrix(f.matrices()[0].tolist())
            want = pictured(f, corners(CRANE), w / h)[0]
            got = np.array([world_to_camera_view(scene, cam, Vector(p))[:2] for p in corners(CRANE)]) * 2 - 1
            assert np.allclose(got, want, atol=1e-4), (kind, w, h)
    finally:
        bpy.data.objects.remove(cam)
        bpy.data.cameras.remove(data)
        bpy.data.scenes.remove(scene)


def test_quick_enough_for_a_slider():
    """One moment under 1 ms, a move of 10 s at 50 pictures a second – placed and worked out – under 50 ms."""
    moves = [M.make(M.Choices(kind=k, shake="HANDHELD"), SHIP, PART) for k in M.KINDS]

    def moments():
        for m in moves:
            for i in range(40):
                m.at(0.1 * i)
    t, y = steady.best(moments)
    assert steady.scaled(t, y) / (40 * len(moves)) < 0.001

    def whole():
        for k in M.KINDS:
            for h in ("EYE", "MIDDLE"):
                assert len(M.make(M.Choices(kind=k, height=h, seconds=10.0, shake="HANDHELD"), SHIP, PART).sample(50.0)) >= 500
    t, y = steady.best(whole)
    assert steady.scaled(t, y) / (2 * len(M.KINDS)) < 0.050


# ---------------------------------------------------------------------------
# "Move to" as an arc
# ---------------------------------------------------------------------------

def camera(pos, aim, up=(0, 0, 1)):
    pos, aim = np.array(pos, float), np.array(aim, float)
    f = (aim - pos) / np.linalg.norm(aim - pos)
    r = np.cross(f, up)
    r /= np.linalg.norm(r)
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = r, np.cross(r, f), -f, pos
    return m


def grown(pos, middle):
    """The model's size in the picture along a way, as a share of its larger end."""
    s = 1.0 / np.linalg.norm(pos - middle, axis=1)
    return s.max() / max(s[0], s[-1])


@pytest.mark.parametrize("S", [CRANE, SHIP], ids=["crane", "ship"])
def test_from_the_top_to_the_side_as_an_arc(S):
    d = 2.2 * S.radius
    top = camera(S.centre + [0, 0, d], S.centre, up=(0, 1, 0))
    for az in (-90.0, -60.0, 0.0, 40.0):
        a = math.radians(az)
        side = camera(S.centre + d * np.array([math.cos(a), math.sin(a), 0.15]), S.centre)
        for one, two in ((top, side), (side, top)):
            m = M.swing(one, two, S.centre, box=S)
            f = m.sample(25.0)
            straight = one[:3, 3] + (two[:3, 3] - one[:3, 3]) * np.linspace(0, 1, 101)[:, None]
            assert grown(straight, S.centre) > 1.3                   # today: 1.4 times as large half way
            assert grown(f.pos, S.centre) < 1.0 + 1e-9
            assert np.allclose(f.matrices()[0], one, atol=1e-9) and np.allclose(f.matrices()[-1], two, atol=1e-9)
            assert np.abs(f.right[:, 2]).max() < 1e-9                # the horizon stays level
            assert np.allclose(f.aim, S.centre, atol=1e-9)
            assert m.notes == ()


def test_swing_keeps_lens_lean_and_different_aims():
    lean = camera((20, -5, 6), (3, 1, 2))
    c, s = math.cos(0.3), math.sin(0.3)
    lean[:3, :2] = lean[:3, :2] @ np.array([[c, -s], [s, c]])
    b = camera((-4, 14, 3), (5, 1, 1))
    m = M.swing(lean, b, CRANE.centre, lens=(35.0, 80.0), box=CRANE)
    f = m.sample(25.0)
    assert np.allclose(f.matrices()[0], lean, atol=1e-9) and np.allclose(f.matrices()[-1], b, atol=1e-9)
    assert f.lens[0] == pytest.approx(35.0) and f.lens[-1] == pytest.approx(80.0) and (np.diff(f.lens) >= 0).all()
    assert np.linalg.norm(np.diff(f.pos, 2, axis=0), axis=1).max() < 0.1 * np.linalg.norm(np.diff(f.pos, axis=0), axis=1).max()


def test_swing_goes_round_the_model_and_over_the_ground():
    # from near the bow to near the side of the long ship: an even swing would cut through it
    a = camera((133, 0, 20), SHIP.centre)
    b = camera((65, -22, 20), SHIP.centre)
    bare = M.swing(a, b, SHIP.centre).sample(50.0)
    assert not outside(bare.pos, SHIP)
    m = M.swing(a, b, SHIP.centre, box=SHIP)
    f = m.sample(50.0)
    assert outside(f.pos, SHIP) or [n.code for n in m.notes] == ["THROUGH"]
    assert np.allclose(f.pos[[0, -1]], [a[:3, 3], b[:3, 3]], atol=1e-9)
    rng = np.random.default_rng(11)
    said = 0
    for _ in range(300):
        az, el = rng.uniform(-math.pi, math.pi, 2), rng.uniform(0.02, 1.5, 2)
        cams = []
        for i in (0, 1):
            d = np.array([math.cos(el[i]) * math.cos(az[i]), math.cos(el[i]) * math.sin(az[i]), math.sin(el[i])])
            cams.append(camera(SHIP.centre + d * rng.uniform(0.7, 3.0) * SHIP.radius, SHIP.centre + rng.uniform(-8, 8, 3)))
        if not all(outside(c[None, :3, 3], SHIP) and c[2, 3] > SHIP.low for c in cams):
            continue
        m = M.swing(*cams, SHIP.centre, box=SHIP)
        f = m.sample(50.0)
        assert f.pos[:, 2].min() >= SHIP.low - 1e-6
        if m.notes:
            said += 1
        else:
            assert outside(f.pos, SHIP)
        assert np.isfinite(f.matrices()).all()
    assert said < 30
