"""A machine on its legs (task 0908a): it stands on any ground, reaches a place with its bucket and walks – every foot on the ground, none that slides."""
import math

import numpy as np
import pytest

pytest.importorskip("bpy")

import machine_hits as H                                                 # noqa: E402
from fresing_render.core.vehicles import machine_frame as F, machine_stand as MS      # noqa: E402

DIGGER = F.starts()["digger_22t"][1]
WALKER = F.starts()["walker_14t"][1]
M = MS.Legged(WALKER)


def tan(a):
    return math.tan(math.radians(a))


def slope(a, way=0.0):
    return lambda x, y: (x * math.cos(math.radians(way)) + y * math.sin(math.radians(way))) * tan(a)


def low(ground, g, pose, matrix, foot=False) -> float:
    """How far a wheel, or the foot when it is out, is above the ground: looked at every quarter degree round its tyre."""
    if foot:
        P = g.sole(pose["to_lift_" + g.id], pose.get("to_side_" + g.id, M.side(g)), pose["to_foot_" + g.id])
    else:
        P = g.tyre(pose["to_lift_" + g.id], pose.get("to_side_" + g.id, M.side(g)), pose.get("to_turn_" + g.id, M.turn(g)), np.linspace(-90, 90, 721))
    W = P @ matrix[:3, :3].T + matrix[:3, 3]
    return float((W[:, 2] - MS.heights(ground, W[:, 0], W[:, 1])).min())


def held(ground, S):
    for g, f in zip(M.legs, S.feet):
        d = low(ground, g, S.pose, S.matrix(), f.on == "foot")
        assert not g.foot or low(ground, g, S.pose, S.matrix(), True) > -.010, (g.id, f)       # and no foot in the ground beside its wheel
        assert low(ground, g, S.pose, S.matrix()) > -.010
        assert d > -.010 and (not f.on or d < .010), (g.id, f, d)


# --------------------------------------------------------------------------------------------- standing
@pytest.mark.parametrize("way, level", ((0, 20), (90, 40), (180, 28), (45, 20)))
def test_level_on_a_slope(way, level):
    for a in (0, level / 2, level):
        S = MS.stand(WALKER, slope(a, way))
        held(slope(a, way), S)
        assert S.level and S.lean < .05 and all(f.on for f in S.feet) and S.words == [], (a, S.words)


@pytest.mark.parametrize("way", (0, 90))
def test_too_steep_is_said_with_its_numbers(way):
    S = MS.stand(WALKER, slope(52, way))
    held(slope(52, way), S)
    assert not S.level and S.lean > 1 and any("52°" in t and "level up to" in t for t in S.words) and all(H.sentence(t) for t in S.words)


def test_one_leg_over_a_ditch():
    for deep in (1.2, 5.0):
        g = lambda x, y: np.where((x > 1.5) & (y > 0), -deep, 0.0)     # noqa: E731,B023
        S = MS.stand(WALKER, g)
        held(g, S)
        assert sum(1 for f in S.feet if f.on) >= 3 and (S.level or S.words)


def test_random_slopes_and_ditches():
    r = np.random.default_rng(12)
    for _n in range(12):
        a, way, x0, wide, deep, turn = r.uniform(0, 50), r.uniform(0, 360), r.uniform(-4, 4), r.uniform(.3, 2.5), r.uniform(0, 3), r.uniform(0, 180)
        s = slope(a, way)
        g = lambda x, y: s(x, y) - np.where(np.abs(x * math.cos(turn) + y * math.sin(turn) - x0) < wide / 2, deep, 0.0)      # noqa: E731,B023
        S = MS.stand(WALKER, g, heading=float(r.uniform(-180, 180)))
        held(g, S)
        assert all(H.sentence(t) for t in S.words) and (S.level or S.words)


def test_a_machine_without_legs_leans_with_the_ground():
    S = MS.stand(DIGGER, slope(15))
    assert abs(S.lean - 15) < 1.5 and S.pose == {}


def test_no_ground_is_said():
    S = MS.stand(WALKER, lambda x, y: np.full(np.shape(x), np.nan))
    assert S.words and all(H.sentence(t) for t in S.words)


# --------------------------------------------------------------------------------------------- reaching
def test_the_solver_knows_the_arm_as_the_machine_has_it():
    r = np.random.default_rng(5)
    for arm, size, more in (("digger", "22", {"tilt": "rotor_two", "tool": "ditch"}), ("digger_shovel", "50", {}), ("digger_tele", "22", {}), ("digger_swing", "8", {}), ("digger_high", "50", {})):
        a = MS.Arm({**DIGGER, "arm": arm, "size": size, **more})
        for _n in range(10):
            x = r.uniform(a.lo, a.hi)
            assert np.allclose(a.lay.rig.solve({**a.lay.pose, **dict(zip(a.ids, x))}).M[a.node], a.solve(x), atol=1e-9)


def test_a_bank_is_pulled_smooth_without_a_jump():
    """The ditch bucket's edge along a bank of 1 : 2 beside the machine, all the way up it."""
    sp, b, was = {**DIGGER, "tilt": "rotor_two", "tool": "ditch"}, None, None
    for k in range(40):
        y = 2.7 + .06 * k
        R = MS.reach(sp, (5.5, y, -(y - 2) / 2), edge=(1, 0, 0), into=(0, -.45, -.89), before=b)
        assert R.off < .002 and R.turned < 1.0 and R.words == [] and not R.anew, (k, R)
        if was is not None:
            assert max(abs(R.pose[q] - was[q]) for q in was) < 5.0
        b = was = R.pose
    a = MS.Arm(sp)
    p, edge, _d = a.state(a.solve(np.array([b["to_" + i] for i in a.ids])))
    assert np.linalg.norm(p - (5.5, y, -(y - 2) / 2)) < .002 and abs(edge[0]) > .999


def test_what_it_can_reach_it_finds():
    sp = {**DIGGER, "tilt": "rotor_two", "tool": "ditch"}
    a, r = MS.Arm(sp), np.random.default_rng(3)
    for _n in range(30):
        p, y, _d = a.state(a.solve(r.uniform(a.lo * .9, a.hi * .9)))
        R = MS.reach(sp, p, edge=y)
        assert R.off < .01 and R.turned < 1.0


def test_too_far_and_the_wrong_way_are_said():
    far = MS.reach(DIGGER, (20, 0, 0))
    assert far.off > 5 and "m away" in far.words[0] and "At its end" in far.words[0]
    turned = MS.reach(DIGGER, (6, 0, .2), edge=(1, 0, 0))             # without a tiltrotator the edge lies across, whatever one does
    assert turned.words and "° off" in turned.words[0]
    for R in (far, turned, MS.reach(DIGGER, (math.nan, 0, 0)), MS.reach(DIGGER, (6, 0, 0), edge=(0, 0, 0))):
        assert R.words and all(H.sentence(t) for t in R.words)


def test_in_the_world_when_it_stands_somewhere():
    S = MS.stand(WALKER, slope(15, 90), at=(3, 4), heading=70)
    spot = np.array(S.place) + MS.turned(70, 0, 0) @ (3.4, .5, .3)
    R = MS.reach(WALKER, spot, stands=S)
    a = MS.Arm(WALKER)
    p = a.state(a.solve(np.array([R.pose["to_" + i] for i in a.ids])))[0]
    assert R.off < .002 and np.linalg.norm(S.matrix()[:3, :3] @ p + S.place - spot) < .002


# --------------------------------------------------------------------------------------------- walking
WAYS = {"flat": lambda x, y: 0.0 * x, "30 up": lambda x, y: np.maximum(0, x - 5) * tan(30), "40 up": lambda x, y: np.maximum(0, x - 6) * tan(40),
        "35 down": lambda x, y: -np.clip(x - 5, 0, 12) * tan(35), "25 across": lambda x, y: y * tan(25), "ditch of 2 m": lambda x, y: np.where(np.abs(x - 10) < 1, -4.0, 0.0),
        "bumps": lambda x, y: .15 * np.sin(1.1 * x + .7 * y) + .1 * np.sin(2.1 * y + x), "a step of 0.9 m": lambda x, y: np.where(x > 9, .9, 0.0)}


def walked(ground, W):
    """Every standing foot within 10 mm of the ground, also halfway between two rows; none slides; the bucket stays where it holds."""
    a, u = MS.Arm(WALKER), None
    for r0, r1 in zip(W.rows, W.rows[1:]):
        u = np.array([math.cos(math.radians(r0.heading)), math.sin(math.radians(r0.heading)), 0.0])
        for t in (0.0, .5):
            pose = {k: r0.pose[k] * (1 - t) + r1.pose[k] * t for k in r0.pose}
            T = np.eye(4)
            T[:3, :3] = MS.turned(r0.heading, r0.pitch * (1 - t) + r1.pitch * t, r0.roll * (1 - t) + r1.roll * t)
            T[:3, 3] = np.array(r0.place) * (1 - t) + np.array(r1.place) * t
            for g in M.legs:
                d = low(ground, g, pose, T)
                assert d > -.010 and (not g.foot or low(ground, g, pose, T, True) > -.010), (r0.t, r0.what, g.id, d)
                if g.id in r0.down and (t == 0 or g.id in r1.down):
                    assert d < .010, (r0.t, r0.what, g.id, d)
            if r0.bucket and (t == 0 or r1.bucket):
                p = a.state(a.solve(np.array([pose["to_" + i] for i in a.ids])))[0]
                assert np.linalg.norm(T[:3, :3] @ p + T[:3, 3] - r0.at) < .010
        for g in M.legs:
            if g.id in r0.down and g.id in r1.down:
                d = np.subtract(*(r.matrix()[:3, :3] @ g.wheel(r.pose["to_lift_" + g.id], r.pose["to_side_" + g.id]) + r.place for r in (r1, r0)))
                assert abs(d @ np.cross((0, 0, 1), u)) < .002           # not sideways, and along it rolls
                assert abs(math.radians(r1.wheels[g.id] - r0.wheels[g.id]) * g.r - math.copysign(np.linalg.norm(d), d @ u)) < .002
        assert len(r0.down) >= 2 and (len(r0.down) == 4 or r0.bucket)   # with two legs up its bucket holds it
        assert r1.t >= r0.t


@pytest.mark.parametrize("way", WAYS)
def test_it_comes_there(way):
    W = MS.steps(WALKER, (0, 0), (20, 0), WAYS[way])
    assert W.why == "" and all(H.sentence(t) for t in W.words), W.why
    assert np.allclose(W.rows[-1].middle, (20, 0), atol=.001)
    walked(WAYS[way], W)
    did = {r.what for r in W.rows}
    if way in ("flat", "bumps"):
        assert did == {"stands", "rolls"}
    else:
        assert "bucket set in the ground" in did and any("legs up" in t or "lets it down" in t for t in did)


def test_thirty_metres_up_a_slope_on_its_side():
    g = slope(33, 120)
    W = MS.steps(WALKER, (2, 1), (2 + 30 * math.cos(2), 1 + 30 * math.sin(2)), g)
    assert W.why == "", W.why
    walked(g, W)


def test_one_step_goes_in_the_order_the_machine_does_it():
    what = [r.what for r in MS.steps(WALKER, (0, 0), (12, 0), WAYS["40 up"]).rows]
    i = [what.index(t) for t in ("bucket set in the ground", "front legs up", "the arm pulls", "front legs down", "bucket out of the ground")]
    assert i == sorted(i)


def test_where_it_does_not_come_it_says_why():
    wide = MS.steps(WALKER, (0, 0), (20, 0), lambda x, y: np.where(np.abs(x - 10) < 2.5, -4.0, 0.0))
    assert "2." in wide.why and "one pull" in wide.why and 0 < wide.rows[-1].middle[0] < 8
    wall = MS.steps(WALKER, (0, 0), (20, 0), lambda x, y: np.where(x > 9, 4.0, 0.0))
    here = MS.steps(WALKER, (0, 0), (0, 0), WAYS["flat"])
    tracks = MS.steps(DIGGER, (0, 0), (20, 0), WAYS["flat"])
    nothing = MS.steps(WALKER, (0, 0), (math.nan, 0), WAYS["flat"])
    for W in (wide, wall, here, tracks, nothing):
        assert W.why and H.sentence(W.why), W.why
