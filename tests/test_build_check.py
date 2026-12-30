"""The maker's check (1023a), in metres, before merging the parts."""
import bpy  # noqa: F401 – mathutils
import numpy as np
import pytest

from fresing_render.core import build_check as check
from fresing_render.core.vehicles import kit


def box(name, centre, size=(1, 1, 1), node="body"):
    return kit.rbox(name, "steel", size, centre, 0, 0, node)


def test_real_depth_and_allowed_pair():
    a = box("A", (0, 0, .5))
    b = box("B", (.92, 0, .5))
    fault, = check.inspect([a, b])
    assert fault.depth == pytest.approx(.08, abs=.0001)
    assert fault.area == pytest.approx(1)
    assert .42 < fault.point[0] < .5
    assert not check.inspect([a, b], allowed={("B", "A"): "seat in the foundation"})
    with pytest.raises(ValueError):
        check.inspect([a, b], allowed={("B", "A"): ""})
    assert not check.inspect([a, b.moved(t=(.08, 0, 0))])


def test_boxes_are_not_enough():
    a = box("A", (0, 0, .5), (2, .15, 1))
    c = 2 ** -.5
    a = a.moved([[c, -c, 0], [c, c, 0], [0, 0, 1]])
    assert not check.inspect([a, a.moved(t=(0, .35, 0), name="B")])
    assert check.inspect([a, a.moved(t=(0, .05, 0), name="B")])


def test_open_pipe_and_support():
    pipe = kit.tube("PIPE", "steel", [(0, 0, .5), (0, .3, .7), (0, 1, .5)], .02)
    a, b = [box("WALL", (0, y, .5), (1, .1, 1)) for y in (-.05, 1.05)]
    assert not check.inspect([a, pipe, b])
    end, = check.inspect([a, pipe, b.moved(t=(0, .08, 0))])
    assert end.kind == "loose end" and np.allclose(end.point, (0, 1, .5))
    free, = check.inspect([a.moved(t=(0, 0, .08))])
    assert free.kind == "unsupported"


def test_access_needs_a_landing():
    ladder = box("LADDER", (0, 0, 1), (.1, .5, 2))
    platform = box("PLATFORM", (.55, 0, 1.95), (1, 1, .1))
    assert not check.inspect([ladder, platform])
    assert "short ladder" in {f.kind for f in check.inspect([ladder, platform.moved(t=(0, 0, .6))])}
    door = box("DOOR", (0, 0, 2), (.05, .9, 2))
    assert "no floor" in {f.kind for f in check.inspect([door])}
    assert not check.inspect([door, platform.moved(t=(-.025, 0, -1))])


def test_mirrored_joined_pipes_have_four_ends():
    a = kit.tube("PIPE", "steel", [(0, 1, 1), (0, 2, 1)], .02, 5)
    assert len(check.inspect([kit.join([a, a.moved(t=(0, 2, 0))]).mirrored()])) == 4


def test_only_meet_with_two_controls():
    from fresing_render.core.boats.model import Model, Move
    m = Model([box("A", (-2, 0, .5), node="x"), box("B", (0, -2, .5), node="y")],
              moves={"x": Move((0, 0, 0), (1, 0, 0), "slide", 0, 4),
                     "y": Move((0, 0, 0), (0, 1, 0), "slide", 0, 4)})
    moves = check.joints(m)
    states = list(check.poses({k: (q.lo, q.hi) for k, q in moves.items()}))
    assert len(states) == 35
    assert [s for s in states if check.inspect(check.posed(m.parts, moves, s))] == [{"x": 2, "y": 2}]
    assert m.parts[0].V[:, 0].mean() == -2


def test_nested_turn_and_slide():
    m = kit.Model([box("A", (1, 0, .5), node="handle")], doors={
        "door": kit.Door((0, 0, 0), "z", 90),
        "handle": kit.Door((0, 0, 0), "slide", (2, 0, 0), "door")})
    p, = check.posed(m.parts, check.joints(m), {"door": 90, "handle": .5})
    assert np.allclose(p.V.mean(0), (0, 2, .5))
