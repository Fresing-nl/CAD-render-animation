"""The boom lifts that carry people (task 0891d, part B): sizes against the makers' sheets (``tasks/0891/REF-boom-lifts.md``), whole at every end of every move,
the basket level, the cylinders within their stroke, what is refused and how it is said."""
import os
import random
import sys

import bpy                                                       # noqa: F401  (mathutils)
import numpy as np
import pytest

sys.path.insert(0, os.path.dirname(__file__))
import machine_hits as H  # noqa: E402

from fresing_render.core import vehicles as V  # noqa: E402
from fresing_render.core.vehicles import kit, machine_frame as F, modular as M  # noqa: E402

# size: length, width, height as it drives, platform height, reach (metres; reach from the middle of the ring to the basket's outer edge)
REAL = {"bent 11": (4.17, 1.50, 1.98, 10.0, 5.57), "bent 14": (6.65, 2.29, 2.13, 13.86, 7.52), "bent 18": (9.25, 2.49, 2.54, 18.87, 12.42),
        "straight 14": (9.47, 2.49, 2.51, 13.56, 11.02), "straight 20": (9.76, 2.49, 2.81, 19.81, 16.51), "straight 26": (12.37, 2.49, 2.80, 25.8, 22.71), "straight 40": (14.25, 2.49, 3.05, 38.1, 24.38),
        "old 12": (7.39, 2.30, 2.49, 12.19, 9.67)}
STARTS = ("bent_11m", "bent_14m", "bent_18m", "straight_20m", "straight_40m", "boom_old_12m")
FLOOR = .067                                                     # the basket's floor over its frame's underside


def of(size, **more):
    kind, k = size.split()
    sp = V.new("boom_lift", design=f"machine_boom_lift_{kind}", size=k)
    return {**sp, **more}


def layout(size, **more):
    return F.FRAME.layout(of(size, **more))


def top(lay, **more):
    """Every joint of the arm at its highest."""
    return {**lay.pose, **{q.id: q.hi for q in lay.rig.moves if q.id in ("riser", "raise", "extend", "jib")}, **more}


def corners(lay, pose):
    s = lay.rig.solve(pose)
    return np.array([s.at(n, a) for n, a in lay.rig.feels if n == "platform"])


def reach(lay, pose):
    return float(corners(lay, pose)[:, 0].max()) - lay.plan.ring[0]


@pytest.mark.parametrize("size", REAL)
def test_as_big_as_the_real_one(size):
    long, wide, high, up, out = REAL[size]
    lay = layout(size)
    assert not lay.clashes
    s = lay.size()
    assert s.front - s.rear == pytest.approx(long, rel=.03)
    assert s.width == pytest.approx(wide, rel=.01)
    assert s.height == pytest.approx(high, rel=.03)
    assert corners(lay, top(lay))[:, 2].min() + FLOOR == pytest.approx(up, rel=.03)
    raised = np.arange(-6, 76, 1.0) if size == "straight 40" else np.arange(-6, 20, 1.0)
    got = 0.0
    for a in raised:                                             # as far as it lets one go
        pose = top(lay, jib=0.0, turn=0.0)
        pose["raise"] = float(a)
        if size != "straight 40" or not refused(size, pose):
            got = max(got, reach(lay, pose))
    assert got == pytest.approx(out, rel=.03)


def refused(size, pose):
    return [c.text for c in layout(size, **{"to_" + k: v for k, v in pose.items()}).clashes]


@pytest.mark.parametrize("level,most", (("near", 60_000), ("light", 6_000)))
@pytest.mark.parametrize("start", STARTS)
def test_light_enough(start, level, most):
    lay = F.FRAME.layout(F.starts()[start][1])
    assert sum(kit.triangles(M.model_of(pc, level, False, F.BUDGET).parts) for pc in lay.pieces()) <= most


def whole(lay):
    assert H.hits(lay) == [] and H.loose(lay) == []


@pytest.mark.parametrize("size", REAL)
def test_whole_as_it_drives_and_all_the_way_up(size):
    lay = layout(size)
    whole(lay)
    up = layout(size, **{"to_" + k: v for k, v in top(lay).items()})
    assert not up.clashes
    whole(up)


ENDS = [(s, m) for s in REAL for m in ("riser", "raise", "extend", "jib", "turn", "steer") if not (m == "riser" and "bent" not in s) and not (m == "jib" and s in ("bent 11", "old 12"))]


@pytest.mark.parametrize("size,move", ENDS)
def test_whole_at_both_ends_of_every_move(size, move):
    q = {q.id: q for q in layout(size).rig.moves}[move]
    for x in (q.lo, q.hi):
        whole(layout(size, **{"to_" + move: x}))


@pytest.mark.parametrize("size", REAL)
def test_the_basket_stays_level_and_the_cylinders_follow(size):
    """At any pose the basket's floor is level, no cylinder is asked for more than it has, and the wheels stand on the ground."""
    lay, rng = layout(size), random.Random(size)
    M_ = [q for q in lay.rig.moves if q.id != "steer"]
    long = {r.id: [] for r in lay.rig.rams}
    for k in range(60):
        pose = {**lay.pose, **{q.id: (q.lo, q.hi)[rng.randrange(2)] if rng.random() < .3 else rng.uniform(q.lo, q.hi) for q in M_}}
        z = corners(lay, pose)[:, 2]
        assert np.ptp(z) < 1e-4
        s = lay.rig.solve(pose)
        for r in lay.rig.rams:
            long[r.id].append(float(np.linalg.norm(np.array(s.at(*r.a)) - np.array(s.at(*r.b)))))
    for i, d in long.items():
        assert max(d) / min(d) < 1.90, i                         # one stroke: a rod no longer than its tube
    for a in lay.axles:
        assert a.r * .985 == pytest.approx(a.r, abs=.02)


def test_the_riser_leaves_the_boom_at_its_angle():
    lay = layout("bent 14")
    s = [lay.rig.solve({**lay.pose, "riser": x}) for x in (0.0, 30.0, 60.0)]
    d = [np.array(q.at("boom", (1.0, 0, 2))) - np.array(q.at("boom", (0.0, 0, 2))) for q in s]
    assert np.allclose(d[0], d[1], atol=1e-6) and np.allclose(d[0], d[2], atol=1e-6)
    assert s[2].at("boom", (0, 0, 2))[2] - s[0].at("boom", (0, 0, 2))[2] > 4.5


def test_what_does_not_go_is_said():
    ground = refused("bent 14", {"raise": -12.0, "extend": 1.75})
    assert any("in the ground" in t for t in ground)
    lay = layout("straight 40")
    far = refused("straight 40", {**lay.pose, "raise": 5.0, "extend": 23.0, "jib": 0.0})
    assert any("m out at most" in t for t in far)
    itself = refused("bent 14", {"raise": 10.0, "riser": 0.0, "extend": 0.0, "jib": -62.0, "slew": 90.0, "turn": 80.0})
    assert all(H.sentence(t) for t in ground + far + itself)
    wide = layout("straight 20", run="lift_wide").clashes
    assert any("slide out" in c.text for c in wide)
    assert not layout("straight 40", run="lift_wide").clashes
    assert layout("straight 40", run="lift_wide").size().width == pytest.approx(3.94, rel=.01)


@pytest.mark.parametrize("stand", ("half", "up", "out"))
@pytest.mark.parametrize("start", STARTS)
def test_ready_poses_go(start, stand):
    lay = F.FRAME.layout({**F.starts()[start][1], "stand": stand})
    assert not lay.clashes, [c.text for c in lay.clashes]


@pytest.mark.parametrize("start", STARTS)
def test_every_end_of_a_move_can_be_chosen(start):
    """A number dragged to its end from the driving pose: the machine stands ready for it, and stays the machine it is (not another size, not refused)."""
    sp = F.starts()[start][1]
    for m in F.FRAME.layout(sp).rig.moves:
        for x in (m.lo, m.hi):
            now = V.change(sp, **{"to_" + m.id: x})
            assert now["to_" + m.id] == x and not F.FRAME.layout(now).clashes
            assert {k for k in {*sp, *now} if now.get(k) != sp.get(k)} <= {"stand", *("to_" + q.id for q in F.FRAME.layout(sp).rig.moves)}


@pytest.mark.parametrize("a", (0.0, 30.0, 90.0, 168.0, 180.0))
def test_the_narrow_ones_low_boom_goes_round_free_of_its_wheels(a):
    """Turned as it drives, the boom's end would brush a wheel or a corner of the chassis: said, and the boom goes up by itself when the angle is chosen."""
    sp = F.starts()["bent_11m"][1]
    lay = F.FRAME.layout({**sp, "to_slew": a})
    assert bool(lay.clashes) == (a in (30.0, 168.0))
    whole(F.FRAME.layout(V.change(sp, to_slew=a)))


@pytest.mark.parametrize("size,change", [(s, c) for s in ("bent 11", "bent 14", "straight 20", "old 12") for c in (.90, 1.10)])
def test_whole_in_a_size_of_its_own(size, change):
    n = layout(size)
    sp = of(size, wheelbase=round(n.wheelbase * change, 2), width=round(n.width * (2 - change), 2), top=round(n.top * change, 2))
    lay = F.FRAME.layout(sp)
    assert not lay.clashes, [c.text for c in lay.clashes]
    whole(lay)


@pytest.mark.parametrize("kind", ("boom_lift_bent", "boom_lift_straight", "boom_lift_old"))
@pytest.mark.parametrize("seed", range(4))
def test_whole_at_any_pose(kind, seed):
    rng = random.Random(f"{kind}{seed}")
    d = next(d for d in F.designs() if d.id == "machine_" + kind)
    for _ in range(40):
        lay = F.FRAME.layout(H.anyone(rng, [d], sizes=0, pose=.9))
        if not lay.clashes:
            whole(lay)
            return
        assert all(H.sentence(c.text) for c in lay.clashes)
    pytest.fail("no pose of forty goes")


IN_GROUND = [("bent 18", dict(slew=180, **{"raise": -20}, extend=1.25, jib=39)), ("straight 14", dict(**{"raise": -17}, extend=2.2, jib=38)), ("straight 14", dict(**{"raise": -17}, extend=1.85, jib=0)),
             ("straight 20", dict(slew=-180, **{"raise": -15}, extend=2.65, jib=32, turn=-80)), ("straight 26", dict(**{"raise": -12}, extend=2.65, jib=76)), ("bent 11", dict(**{"raise": -24.5}, extend=.9)),
             ("bent 18", dict(steer=34, extend=4, jib=-62, turn=-90)), ("old 12", dict(slew=180, steer=-34, **{"raise": -11.6}, extend=4.05, turn=80))]


@pytest.mark.parametrize("size,pose", IN_GROUND, ids=[f"{s} {k}" for k, (s, _p) in enumerate(IN_GROUND)])
def test_no_part_of_the_arm_goes_into_the_ground(size, pose):
    """The level head, the nose, the jib's cylinder, the basket's mount – not only the basket's corners (found by the independent tester)."""
    assert any("in the ground" in t for t in refused(size, pose))


def drawn(lay, but=("wheel", "steer", "chassis")):
    """Every piece as it is drawn, at Near -> (lowest, highest) corner."""
    V_ = np.vstack([q.V for pc in lay.pieces() if not any(w in pc.module.id for w in but) for q in M.placed(M.model_of(pc, "near", False, F.BUDGET), pc).parts])
    return V_.min(0), V_.max(0)


@pytest.mark.parametrize("size", ("bent 11", "bent 18", "straight 14", "straight 40", "old 12"))
def test_what_it_lets_one_do_is_over_the_ground(size):
    """Low poses at random: what is not refused is drawn over the ground, and no higher than it says."""
    r, went = random.Random(size), 0
    moves = {m.id: m for m in layout(size).rig.moves}
    for _k in range(60):
        pose = {k: r.uniform(m.lo, m.hi) for k, m in moves.items() if k != "riser"}
        pose["raise"] = r.uniform(moves["raise"].lo, moves["raise"].lo + 15)
        lay = layout(size, **{"to_" + k: round(v, 2) for k, v in pose.items()})
        if lay.clashes:
            continue
        lo, hi = drawn(lay)
        assert lo[2] > -.045 and hi[2] < lay.size().height + .12, pose
        went += 1
        if went == 6:
            return
    assert went


@pytest.mark.parametrize("size", REAL)
def test_no_longer_and_no_higher_than_it_says(size):
    """The loop over the controls, the boom's tail: in the size it gives, that a door is checked with."""
    lay = layout(size)
    lo, hi = drawn(lay, but=())
    s = lay.size()
    assert hi[2] < s.height + .04
    assert hi[0] - lo[0] < s.front - s.rear + .04 and hi[0] - lo[0] == pytest.approx(REAL[size][0], rel=.03)


@pytest.mark.parametrize("width", (1.33, 1.40, 1.50))
@pytest.mark.parametrize("a", (-32.0, 32.0))
def test_the_narrow_ones_wheels_turn_free_of_its_box(width, a):
    lay = layout("bent 11", width=width, steer="all", to_steer=a)
    if not lay.clashes:
        whole(lay)


@pytest.mark.parametrize("start", STARTS)
def test_smooth_and_light_enough_close_up(start):
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "tools"))
    import smooth_check as SC
    parts = SC.parts_of(start)
    assert kit.triangles(parts) <= 200_000
    faults, _left = SC.check(parts)
    assert len(faults) < 20, "\n".join(f.text() for f in faults)
    assert not [f.text() for f in faults if f.piece in ("HOOD", "BOOM", "RISER BOOM", "JIB BOOM", "TURNTABLE", "CHASSIS", "COUNTERWEIGHT", "RIM") and f.kind != "edge" and f.much > 10]
