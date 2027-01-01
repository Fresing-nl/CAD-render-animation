"""What hangs on the truck's loader crane lies free of its booms: folded, over the bed and at work, every size (task 0883j);
the five large ones in ``test_truck_cranes_free_large.py``."""
from __future__ import annotations

SECS = 1038      # until a run has recorded it (task 1022)

import itertools
import random

import pytest

bpy = pytest.importorskip("bpy")

from fresing_render.core.vehicles import kit                                              # noqa: E402
import crane_free                                                                         # noqa: E402
from fresing_render.core.vehicles.cranes import _numbers as N                              # noqa: E402
from test_truck_cranes import SIZES, drawn, values                                        # noqa: E402

SPLIT_FROM = "test_truck_cranes"  # a lane run that picks that file picks this one too


# --------------------------------------------------------------------------- what hangs on the boom lies free (the owner's remark, 25 Dec 2026)
def nearest(v, level="near", what="hung"):
    return [x for x in crane_free.clearance(v, level, *crane_free.drawn(v, level, what)) if x[0] < .02]


def test_the_measurement_sees_a_hook_in_the_boom():
    v = values(size="l")
    hung, rest = crane_free.drawn(v)
    boom = next(p for p in rest if p.name == "EXTENSION 1")
    hook = next(p for p in hung if p.name == "CRANE HOOK")
    there = hook.moved(t=(boom.V.min(0) + boom.V.max(0)) / 2 - (hook.V.min(0) + hook.V.max(0)) / 2)
    assert crane_free.clearance(None, hung=[there], rest=[boom])[0][0] < .008
    a, b = kit.rbox("A", "steel", (1, .1, .1), (0, 0, 0), 0, 0), kit.rbox("B", "steel", (.1, 1, .1), (0, 0, .15), 0, 0)
    assert crane_free.clearance(None, hung=[a], rest=[b])[0][0] == pytest.approx(.05, abs=1e-3)


def stowed(size):
    """Folded and over the bed, with few and with many extensions, with and without a jib: hook, rope block or rotator (block, shackle, swivel, latch) at
    least 20 mm from every boom, hose and rod, but what holds it."""
    for own in itertools.product(("folded", "bed"), ("hook", "winch", "grab"), ("none", "jib"), (2, 3, 5, 8)):
        v = values(size=size, **dict(zip(("pose", "tool", "jib", "extensions"), own)))
        assert nearest(v) == [], own
    for tool, n in itertools.product(("fork", "clamshell"), (2, 5, 8)):
        assert nearest(values(size=size, pose="bed", tool=tool, extensions=n)) == [], (tool, n)
    for control in ("levers", "seat"):
        for own in ({}, {"jib": "jib", "tool": "winch"}, {"pose": "bed"}):
            assert nearest(values(size=size, control=control, **own)) == [], (control, own)
    assert nearest(values(size=size), "close") == [] and nearest(values(size=size, tool="winch"), "close") == []


def jib(size):
    for own in itertools.product(("folded", "bed"), ("hook", "winch", "grab"), (2, 5, 8)):
        v = values(size=size, jib="jib", **dict(zip(("pose", "tool", "extensions"), own)))
        assert nearest(v, what="jib") == [], own


def at_work(size):
    rnd = random.Random(int(N.SIZES[size].s * 100))
    for i in range(40):
        own = dict(tool=rnd.choice(("hook", "winch", "grab", "fork", "clamshell")), jib=rnd.choice(("none", "jib")), extensions=rnd.randint(2, 8),
                   reach=rnd.uniform(2, 20), lift=rnd.uniform(0, 14), turn=rnd.uniform(-105, 105))
        assert nearest(values(rnd.choice(("behind_cab", "middle", "rear")), size=size, pose="work", **own)) == [], own


def test_what_holds_it():
    """A peg goes through the stowed hook's bend; the rotator lies in two arms."""
    for size in SIZES:
        for own in ({}, {"tool": "winch"}, {"pose": "bed", "jib": "jib"}, {"jib": "jib", "tool": "winch"}):
            hung, rest = crane_free.drawn(values(size=size, **own))
            hooks, pegs = [p for p in hung if p.name == "CRANE HOOK"], [p for p in rest if p.name == "HOOK PEG"]
            assert len(hooks) == len(pegs) >= 1, (size, own)
            for peg in pegs:                                              # in the bend: the peg's middle inside the hook's box, touching no iron
                m = (peg.V.min(0) + peg.V.max(0)) / 2
                assert any(((h.V.min(0) - .05 <= m) & (m <= h.V.max(0) + .05)).all() for h in hooks), (size, own)
                got = crane_free.clearance(None, hung=hooks, rest=[peg.moved(name="A PEG")], far=.15)
                assert got and .001 < got[0][0] < .06 + .04 * N.SIZES[size].s, (size, own, got)
        assert {"TOOL HOLDER", "HOLDER STRAP"} <= {p.name for p in drawn(values(size=size, tool="grab")).parts}


@pytest.mark.parametrize("size", SIZES[:5])
def test_the_stowed_hook_lies_free(size):
    stowed(size)


@pytest.mark.parametrize("size", SIZES[:5])
def test_the_jib_lies_free_beside_the_boom(size):
    jib(size)


@pytest.mark.parametrize("size", SIZES[:5])
def test_at_work_nothing_hangs_in_the_boom(size):
    at_work(size)
