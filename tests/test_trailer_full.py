"""Both review configurations, including the actual moving pieces (1042a)."""

SECS = 25      # until a run has recorded it (task 1022)
import math

import bpy  # noqa: F401
import numpy as np
import pytest

from fresing_render.core import build_check, vehicles as V
from fresing_render.core.vehicles import spec, trailer_frame as F
from fresing_render.core.vehicles.parts import opened


def sample(low):
    sp = V.new("semi_low", design="semi_low_deep") if low else V.new("semi_curtain", design="semi_curtain_long")
    choices = (dict(front="goose_off", steered=3) if low else
               dict(body_roof="slide", body_height=2.70, left=("side_guard",), right=("side_guard",), under=("air_tanks", "spare_wheel", "pallet_box")))
    for name, value in choices.items():
        sp = V.change(sp, **{name: value})
    return sp


@pytest.mark.parametrize("low", [False, True])
def test_direct_full_request_and_reactions(low):
    sp = sample(low)
    assert not spec.is_full(sp)
    assert spec.is_full(V.change(sp, quality="full"))
    for load in (0, 20):
        q = F.FRAME.layout(V.change(sp, quality="full", weight=load))
        pitch = 1.36 if low else 1.31
        assert np.allclose(np.diff(q.at.axles), [pitch, pitch], atol=.0001)
        assert q.width == pytest.approx(2.74 if low else 2.55, rel=.02)
        assert q.floor == pytest.approx(.375 if low else 1.27, rel=.02)
        assert q.on_axles + q.on_pin == pytest.approx(q.empty + load, abs=.11)
        assert 0 < q.on_axles <= q.can
        assert 0 < q.on_pin <= (30 if low else 12)
        assert q.empty == pytest.approx(16.50 if low else 5.94, rel=.02)
        assert q.empty == F.FRAME.layout(V.change(sp, weight=load)).empty
        # Balance at the fifth wheel. Empty mass centred between pin and tail,
        # payload at the centre of the well or full-length floor.
        arm = 12.41 if low else 7.63
        assert q.at.axles[1] == pytest.approx(arm)
        moment = q.empty * q.rear / 2 + load * (6.375 if low else 5.20)
        assert q.on_axles == pytest.approx(moment / arm, abs=.051)
        # Centred load. Projection stays inside the pin/tyres triangle even
        # at full suspension travel, including a conservative 4 m CG height.
        from fresing_render.core.vehicle_moves import AIR_DOWN, AIR_UP
        for rise in np.linspace(-AIR_DOWN, AIR_UP, 25):
            tilt = math.asin(rise / arm)
            cg = moment / (q.empty + load)
            assert 0 < cg * math.cos(tilt) - 4.0 * math.sin(tilt) < arm
        if low:
            assert q.neck - q.front_d == pytest.approx(3.75, rel=.02)
            assert q.bed == pytest.approx(7.55, rel=.02)
        else:
            assert q.bed_long == pytest.approx(13.62, rel=.02)
            assert q.size().height == pytest.approx(4., rel=.02)


def opened_spec(sp, low):
    return V.change(sp, **(dict(detach=100, locker=100) if low else
                           dict(slide_left=100, slide_right=100, swing_posts=100, slide_roof=100, unlatch=100, pallet_left=100, pallet_right=100)))


@pytest.fixture(scope="module", params=[False, True], ids=("curtain", "low"))
def rig(request):
    low = request.param
    sp = V.change(sample(low), quality="full")
    return low, sp, F.make(sp, "full", True)


def test_open_and_closed_and_split_agree(rig):
    low, sp, m = rig
    for target in (sp, opened_spec(sp, low)):
        ready = F.make(target, "full")
        assert not build_check.check(ready, "full")
        pieces = opened(m.parts, m.doors, F.pose(target))
        assert len(pieces) == len(ready.parts)
        for a, b in zip(pieces, ready.parts):
            assert a.name == b.name and np.allclose(a.V, b.V, atol=.00005), (a.name, a.node, b.node)


def test_fold_lengths_and_pins():
    from fresing_render.core.vehicles.trailer_bodies import _sliding as S
    for n, span, pitch in ((24, 13.28, .076), (19, 13.31, .062)):
        for t in np.linspace(0, 1, 25):
            shift, angle = S.travel(span, n, pitch, t)
            assert shift + span * math.cos(math.radians(angle)) == pytest.approx(span)


def test_clearance_during_detachment(rig):
    low, sp, m = rig
    if not low:
        return
    names = {"NECK HOOK", "HOOK SHAFT", "SAFETY BOLT", "PARKING FOOT", "SHOE STEM", "SHOE GUIDE", "NECK CYLINDER",
             "LIFT PISTON", "LOADING RAMP", "DRY BREAK", "COUPLER", "RAMP PIN", "NECK ARM", "BOARD ARM", "MARKER ARM"}
    chosen = [p for p in m.parts if p.name in names]
    for v in np.linspace(0, 100, 25):
        shares = F.pose(V.change(sp, detach=round(v), locker=round(100 - v)))
        parts = opened(chosen, m.doors, shares)
        def end(name, axis=2, top=False):
            q = np.concatenate([p.V[:, axis] for p in parts if p.name == name])
            return q.max() if top else q.min()
        assert end("LOADING RAMP") >= -.0001
        assert end("LIFT PISTON", 2, True) - end("NECK CYLINDER") >= .08
        assert end("NECK CYLINDER", 2, True) - end("LIFT PISTON", 2, True) > .08
        assert end("SHOE STEM", 2, True) - end("SHOE GUIDE") >= .025
        assert end("DRY BREAK", 0) >= end("COUPLER", 0, True) - .0001
        if shares["pickup"]:
            assert end("SAFETY BOLT", 0) > end("HOOK SHAFT", 0, True)
            assert end("PARKING FOOT") == pytest.approx(0, abs=.0001)
        if shares["neck"]:
            assert end("NECK HOOK") > end("HOOK SHAFT", 2, True)
        if shares["loading"]:
            assert end("LOADING RAMP", 0, True) < end("NECK ARM", 0)
            assert end("BOARD ARM", 0) > end("NECK ARM", 0)
            assert end("MARKER ARM", 0) > end("NECK ARM", 0)


def test_steering_pins_and_end_stops():
    from fresing_render.core.vehicles.trailer_chassis import _detachable as D
    for degrees in np.linspace(-45., 45., 25):
        a = math.radians(degrees)
        for y in (-.335, .335):
            joint = (-y * math.sin(a), y * math.cos(a))
            assert math.hypot(*joint) == pytest.approx(.335)
            length = math.dist((1.13, y), joint)
            assert .77 + .08 < length < .70 + .77 - .08
        base, tip, gland, rod = D.slave(.747, degrees)
        assert math.dist((0., .747), tip) == pytest.approx(.31)
        assert math.dist(base, gland) == pytest.approx(.675)
        assert math.dist(rod, tip) == pytest.approx(.656)
        assert .675 + .08 < math.dist(base, tip) < .675 + .656 - .02


@pytest.mark.parametrize("angle", [-45, 45])
def test_tyre_clears_the_rear_guard_at_lock(angle):
    sp = V.change(sample(True), quality="full", lock_angle=angle)
    m = F.make(sp, "full")
    assert not build_check.check(m, "full")
    last = min(p.V[:, 0].min() for p in m.parts if p.name == "TYRE")
    guard = max(p.V[:, 0].max() for p in m.parts if p.name == "UNDERRUN BAR")
    assert last - guard > .035


def test_detaching_after_a_steering_check_centres_the_split_wheels():
    sp = V.change(sample(True), quality="full", lock_angle=45)
    assert F.rest(sp)["lock_angle"] == 45
    unhooked = V.change(sp, detach=100)
    assert not F.rest(unhooked).get("lock_angle")
