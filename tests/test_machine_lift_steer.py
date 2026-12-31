"""Task 0891d, round 2: how the boom lifts steer – wheel, knuckle and axle hang together at every angle, what steers goes through nothing, and nothing of it rolls with a wheel. (Driving, with the
rods taken along: ``test_machine_steering``.)"""
import numpy as np
import pytest

import test_machine_round2_tester as X
import test_machine_round2_tester_b  # noqa: F401  (tells the tools these kinds)

STEERED = (("bent_11m", ()), ("bent_14m", (("steer", "all"),)), ("bent_18m", (("steer", "all"),)), ("straight_20m", (("steer", "all"),)), ("straight_40m", ()), ("boom_old_12m", ()))
MEANT = ("STEERING", "TIE ROD", "KNUCKLE", "AXLE", "HUB")                       # joints between these are meant: a ball in its eye, a pin in its yoke


def solids(lay, pick):
    out = []
    for pc in lay.pieces():
        if pick(pc):
            out += [X.Bit(pc.node, p.name, p.mat, v, t) for p in X.M.placed(X.shape(pc, "near"), pc).parts if len(p.T) for v, t in X.cut(p.V, p.T)]
    return out


@pytest.mark.parametrize("start, own", STEERED)
def test_wheel_knuckle_and_axle_hang_together(start, own):
    """At both locks and straight on: the wheel's disc touches its knuckle, the knuckle touches the axle that does not turn."""
    for s in (0.0, .5, 1.0):
        lay = X.stood(start, own, (("steer", s),))
        knuckles = sorted({pc.node for pc in lay.pieces() if pc.node.startswith("knuckle_")})
        assert knuckles, start
        fixed = solids(lay, lambda pc: pc.module.id == "lift_chassis" or pc.module.id.startswith("steer_") and pc.node == "body")
        for k in knuckles:
            mine = solids(lay, lambda pc: pc.node == k)                                                                # noqa: B023
            wheel = solids(lay, lambda pc: pc.node == k.replace("knuckle", "wheel"))                                   # noqa: B023
            near = lambda A: min(X.gap([a], mine) for a in A)                                                          # noqa: E731, B023
            assert near([b for b in wheel if b.name in ("RIM", "WHEEL HUB")]) < .003, (start, s, k, "the wheel hangs on nothing")
            at = sum((b.lo + b.hi) / 2 for b in wheel) / len(wheel)
            close = [b for b in fixed if (np.abs(np.clip(at, b.lo, b.hi) - at) < .5).all()]
            assert near(close) < .003, (start, s, k, "the knuckle hangs on nothing")


@pytest.mark.parametrize("start, own", STEERED)
def test_what_steers_goes_through_nothing(start, own):
    for s in (0.0, .25, .75, 1.0):
        lay = X.stood(start, own, (("steer", s),))
        moving = solids(lay, lambda pc: pc.node.startswith(("knuckle_", "steer_")))
        other = solids(lay, lambda pc: pc.node.startswith("wheel_") or pc.module.id == "lift_chassis")
        d, words = X.deepest([a for a in moving if not a.name.startswith(MEANT)] or moving[:0], other)
        assert d < .002, (start, s, words)
        d, words = X.deepest([a for a in moving if a.name.startswith(("STEERING CYLINDER ROD", "TIE ROD"))], [b for b in other if not b.name.startswith(MEANT)])
        assert d < .002, (start, s, words)
        gear = solids(lay, lambda pc: pc.module.id.startswith("steer_") and not pc.node.startswith("wheel_"))              # all of it, its barrel too, in no tyre and no rim
        assert gear or start == "bent_11m", start
        d, words = X.deepest(gear, [b for b in other if b.name.startswith(("TYRE", "RIM"))])
        assert d < .002, (start, s, words)


@pytest.mark.parametrize("start", ("bent_11m", "bent_18m", "straight_20m", "boom_old_12m"))
def test_only_the_wheel_rolls(start):
    lay = X.stood(start)
    assert {pc.module.id for pc in lay.pieces() if pc.node.startswith("wheel_")} == {"lift_wheel"}


@pytest.mark.parametrize("start", ("straight_20m", "bent_14m"))
def test_four_steered_wheels_turn_as_one(start):
    """With every wheel steered: front and rear the other way round by the same angle, the inner ones more than the outer ones (a tie rod's linkage), none by more than 45 degrees."""
    lay = X.stood(start, (("steer", "all"),), (("steer", 1.0),))
    s = lay.rig.solve(lay.pose)
    a = {w: float(np.degrees(np.arctan2(*(s.M[f"knuckle_{w}"][:2, 0][::-1])))) for w in ("fl", "fr", "rl", "rr")}
    assert abs(a["fl"] + a["rl"]) < .2 and abs(a["fr"] + a["rr"]) < .2, a
    inner, outer = (abs(a["fl"]), abs(a["fr"])) if a["fl"] > 0 else (abs(a["fr"]), abs(a["fl"]))
    assert outer + 5 < inner < 45.6, a
