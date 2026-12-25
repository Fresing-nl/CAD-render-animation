"""The loader cranes on the truck (task 0883j): every size in every pose stays inside what it asks for, reaches what was asked, and its cylinders and
links can be that long. Measured on the drawn shapes."""
from __future__ import annotations

import itertools
import math
import random

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

from fresing_render.core import vehicles as V                                              # noqa: E402
from fresing_render.core.vehicles import kit, looks, modular, truck_frame as F            # noqa: E402
from fresing_render.core.vehicles.cranes import _numbers as N, _shape, loader              # noqa: E402

M = loader.MODULE
SIZES = list(N.ON_TRUCKS)


def values(at="behind_cab", frame_z=1.03, **own):
    return modular.values(M, {**{f.id: modular.first(f) for f in M.fields}, **own}, {"frame_z": frame_z, "crane_at": at})


def drawn(v, level="near"):
    with kit.at_level(level):
        return M.make(v.at(level, False))


def ends(m):
    P = np.concatenate([p.V for p in m.parts])
    return P.min(0), P.max(0)


SOME = ({}, {"jib": "jib"}, {"control": "seat"}, {"control": "levers"}, {"tool": "winch"}, {"tool": "grab"}, {"extensions": 8}, {"extensions": 2}, {"jib": "jib", "tool": "clamshell", "control": "seat"})


@pytest.mark.parametrize("size", SIZES)
def test_folded_it_stays_in_its_room(size):
    for own in SOME:
        v = values(size=size, **own)
        lo, hi = ends(drawn(v))
        assert hi[0] <= .005 and -lo[0] <= M.room(v) + .03, (own, lo, hi, M.room(v))         # its room along the frame
        assert max(-lo[1], hi[1]) <= 1.285, (own, lo, hi)                                    # 2.55 m, a hose's width more
        assert hi[2] <= M.high(v) + .03, (own, hi, M.high(v))
        assert lo[2] >= -.43                                                                 # (its studs hold round the frame)


@pytest.mark.parametrize("size", SIZES)
def test_over_the_bed(size):
    """Behind the cab it lies backwards and leaves the cab free, at the rear forwards; it drives like that, so its height counts."""
    for own in ({}, {"tool": "fork"}, {"extensions": 8}):
        v = values(size=size, pose="bed", **own)
        lo, hi = ends(drawn(v))
        assert hi[0] <= .02 and lo[0] < -3.5 and hi[2] <= M.high(v) + .05, (own, lo, hi, M.high(v))
        assert ends(drawn(values("rear", size=size, pose="bed", **own)))[1][0] > 2.5


def test_the_size_decides():
    """Room, weight, height and the truck's axles grow with the size; more extensions, a jib and a seat weigh and take more."""
    vs = [values(size=i) for i in SIZES]
    for f in (M.room, M.mass, M.high):
        got = [f(v) for v in vs]
        assert got == sorted(got) and got[0] < got[-1]
    assert [M.axles(v) for v in vs] == [N.SIZES[i].axles for i in SIZES] and M.axles(vs[-1]) == 5
    a = values(size="m")
    assert M.mass(values(size="m", extensions=8)) > M.mass(a) > M.mass(values(size="m", extensions=2))
    assert M.mass(values(size="m", jib="jib")) > M.mass(a) and M.room(values(size="m", jib="jib")) > M.room(a)
    assert M.room(values(size="m", control="seat")) > M.room(a)
    sp = V.change(V.new("truck", design="truck_site"), body="flat", axles="4x2", crane="loader", crane_size="s")
    with pytest.raises(ValueError, match="at least 3 axles"):
        V.change(sp, axles="4x2", crane_size="l")
    lay = [F.FRAME.layout(V.change(sp, axles="8x4", crane_size=i)) for i in ("s", "xl")]
    assert lay[1].body_front < lay[0].body_front - .8                                        # the bed starts further back


@pytest.mark.parametrize("size", SIZES)
def test_at_work_the_hook_is_where_it_was_asked(size):
    S = N.SIZES[size]
    n = S.usual
    far = N.longest(S, n) + S.main
    for reach in (round(far * .45 * 2) / 2, round(far * .7 * 2) / 2):
        for lift in (1.0, 5.0):
            v = values(size=size, pose="work", reach=reach, lift=lift, turn=40)
            p = N.plan(v)
            assert abs(p.tip[0] - reach) < .26 and abs(p.tip[1] + v.frame_z - N.hang(v) - lift) < 1.01, (reach, lift, p.tip)
            assert p.legs == "down" and abs(sum(p.out) + S.outer - math.dist(p.p2, p.tip)) < .01
            lo, _hi = ends(drawn(v))
            assert abs(lo[2] + v.frame_z) < .02                                              # its legs stand on the road


def test_a_place_no_crane_reaches_gives_the_nearest():
    p = N.plan(values(size="xs", pose="work", reach=24, lift=0))
    assert p.tip[0] < N.longest(N.SIZES["xs"], 2) + 2 and np.isfinite(p.tip).all()


@pytest.mark.parametrize("size", SIZES)
def test_cylinders_and_links_can_be_that_long(size):
    """A cylinder comes out by less than its own length, and the knuckle's links always meet."""
    S, k, rnd = N.SIZES[size], N.SIZES[size].s, random.Random(3)
    j = S.j                                                          # (the linkage's own size)
    foot = (S.foot * j, S.deep * k)
    shut = math.dist(foot, N.links(j, math.radians(N.FOLD))[2])
    seen = [N.plan(values(size=size)), N.plan(values(size=size, pose="bed"))]
    seen += [N.plan(values(size=size, pose="work", extensions=rnd.randint(2, 8), reach=rnd.uniform(3, 14), lift=rnd.uniform(0, 9))) for _ in range(25)]
    for p in seen:
        K, Q, J = N.links(j, p.rel)
        assert abs(math.dist(K, J) - j * N.L1) < 1e-6 and abs(math.dist(Q, J) - j * N.L2) < 1e-6
        assert .95 * shut <= math.dist(foot, J) <= 1.9 * shut
        assert math.radians(N.FOLD) - 1e-6 <= p.rel <= math.radians(N.OPEN) + 1e-6
        w = _shape.Work(values(size=size))
        w.p = p
        assert .97 * w.lift_shut() <= math.dist(*w.lift_pins()) <= 1.86 * w.lift_shut()


def test_every_level_has_the_same_size_and_few_triangles():
    for own in ({"size": "m"}, {"size": "l", "pose": "work", "tool": "grab"}, {"size": "xl", "pose": "bed", "jib": "jib"}):
        v, got = values(**own), []
        for level in ("close", "near", "light"):
            m = modular.model_of(modular.Piece(M, v, (0.0, 0.0, 0.0), kind="crane"), level, False, F.BUDGET)
            m.parts = [p for p in m.parts if p.name not in ("FRAME STUD", "STUD PLATE", "STUD NUT")]        # (under the frame, where traffic shows nothing)
            got.append(ends(m))
            assert {p.mat for p in m.parts} <= set(looks.KEYS)
            assert sum(len(p.T) for p in m.parts) <= F.BUDGET["crane"][("close", "near", "light").index(level)] * (1.5 if level == "light" else 1)
        for lo, hi in got[1:]:
            assert abs(lo - got[0][0]).max() < .16 and abs(hi - got[0][1]).max() < .16, own


@pytest.mark.parametrize("size", ("l", "xl"))
def test_with_everything_on_it_nothing_is_thinned(size):
    """Close-up keeps to its triangles by drawing fewer small things: thinned afterwards its round plates looked like domes."""
    for own in itertools.product(("none", "jib"), ("winch", "grab"), ("folded", "work")):
        v = values(size=size, extensions=8, control="seat", **dict(zip(("jib", "tool", "pose"), own)))
        assert kit.triangles(drawn(v, "close").parts) <= F.BUDGET["crane"][0], own


def test_tools_ride_on_the_bed():
    """Folded for the road only the rotator hangs on the boom; the grab or clamshell is there over the bed and at work, the long fork (it would
    reach the bed's floor) at work only."""
    for tool, name in (("grab", "GRAB CLAW"), ("fork", "FORK TINE"), ("clamshell", "GRAB SHELL")):
        for pose, there in (("folded", False), ("bed", tool != "fork"), ("work", True)):
            names = {p.name for p in drawn(values(size="l", tool=tool, pose=pose)).parts}
            assert "ROTATOR" in names and any(n.startswith(name) for n in names) == there, (tool, pose, sorted(names))


def test_legs():
    for legs, low, wide in (("up", -.41, 1.29), ("out", -.95, 3.2), ("down", -1.03, 3.4)):
        lo, hi = ends(drawn(values(size="m", legs=legs)))
        assert lo[2] >= low - .02 and hi[1] <= wide and (legs == "up") == (hi[1] < 1.3), (legs, lo, hi)


def test_behind_the_cab_it_does_not_turn_over_the_roof():
    a, b = (N.plan(values(size="m", pose="work", turn=t)).turn for t in (180, 105))
    assert a == b and N.plan(values("middle", size="m", pose="work", turn=180)).turn == pytest.approx(2 * math.pi)
