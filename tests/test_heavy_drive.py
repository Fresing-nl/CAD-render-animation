"""How a modular transporter drives, steers and levels (task 0889c): core/heavy_drive.py, heavy_bed.py, heavy_ride.py – no scene."""
import math

import bpy  # noqa: F401 - the vehicles' kit needs Blender's mathutils
import numpy as np
import pytest

from fresing_render.core import drive as D
from fresing_render.core import drive_models as M
from fresing_render.core import drive_plan as PL
from fresing_render.core import heavy_bed as B
from fresing_render.core import heavy_drive as H
from fresing_render.core import heavy_ride as R
from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import spmt
from fresing_render.core.vehicles import spmt_frame as F

PIVOTS = {"up": (.105, -.235), "lo": (.2989, -1.21), "hinge": (.6, -.905)}
WAY = np.array([(0, 0), (25, 0), (45, 12), (50, 35)], float)


def machine(**k):
    if k.get("trains") == "one":
        lay = F.FRAME.layout(V.new("spmt", **{"lines": 12, **k}))
        return R.Machine.of(lay, PIVOTS)
    lay = F.FRAME.layout(V.new("spmt", **{**dict(lines=12, trains="two", beside="apart", gap=1.9), **k}))
    return R.Machine.of(lay, PIVOTS)


def drive(m, pieces, cruise=.7):
    t = PL.plan(D.Drive(H.KIND, pieces=pieces), m.model(), 25.0, cruise=cruise)
    return t, H.calm(t.x, t.y, t.heading)


def piece(program="along", way=WAY, **k):
    return D.Piece(points=np.array(way, float), extra={"program": program}, **k)


@pytest.mark.parametrize("program", list(H.PROGRAMS))
def test_every_program_rolls_without_sliding(program):
    m = machine()
    t, (x, y, h) = drive(m, [piece(program)])
    r = R.ride(m, x, y, h, 1.5)
    assert r.slide < .5
    assert np.degrees(np.abs(r.turn)).max() <= 135.6
    go = np.hypot(np.diff(x), np.diff(y)) > 1e-3
    way = np.unwrap(np.arctan2(np.diff(y), np.diff(x)))[go]
    off = np.degrees((h[1:][go] - way + math.pi) % (2 * math.pi) - math.pi)
    if program == "crab":
        assert np.ptp(h) < 1e-6
    if program == "along":
        assert np.abs(off).max() < 1.5
    if program in ("side_l", "side_r"):
        assert np.abs(np.abs(off) - 90).max() < 1.5
    assert np.hypot(x[-1] - 50, y[-1] - 35) < .01


def test_the_rear_is_held_straight():
    m = machine()
    _t, (x, y, h) = drive(m, [piece("held")])
    r = R.ride(m, x, y, h, 1.5)
    back, front = m.places[:, 0] < m.places[:, 0].min() + .1, m.places[:, 0] > m.places[:, 0].max() - .1
    assert np.degrees(np.abs(r.turn[:, back])).max() < .5 * np.degrees(np.abs(r.turn[:, front])).max()


def test_the_wheels_turn_before_it_drives_off_in_another_program():
    m = machine()
    t, (x, y, h) = drive(m, [piece("along", [(0, 0), (12, 0)]), piece("side_l", [(12, 0), (12, 12)])])
    r = R.ride(m, x, y, h, 1.5)
    moved = np.hypot(np.diff(x), np.diff(y)) > 1e-4
    quick = np.degrees(np.abs(np.diff(r.turn, axis=0))).max(1)
    assert quick[~moved].sum() > 85                                     # it turned over while it stood …
    assert quick[moved].max() * 25 < 2                                  # … and only then drove off
    assert quick.max() * 25 < 13
    assert r.slide < .5


def test_on_the_spot_every_pair_goes_round_the_middle():
    m = machine()
    spin = D.Piece(kind="spin", heading_keys=np.array([(0, 0), (60, math.pi / 2)]), seconds=60)
    t, (x, y, h) = drive(m, [spin])
    r = R.ride(m, x, y, h, 1.5)
    assert np.ptp(x) < 1e-6 and abs(np.degrees(h[-1] - h[0]) - 90) < .1 and r.slide < .5


def test_an_arm_that_swings_through_does_not_slide():
    """At mid height the axle stands right under its turntable; a bump takes it from one side to the other (it slid 0.69 degrees)."""
    m = machine(lines=20)
    _t, (x, y, h) = drive(m, [piece()])
    bumps = lambda xy, z: (.08 * np.sin(xy[:, 0] * .8) * np.cos(xy[:, 1] * .5), np.zeros(len(xy), int))
    r = R.ride(m, x, y, h, m.t.mid, ground=bumps)
    assert np.ptp(r.bed.pairs) > .1 and r.slide < .5
    assert np.hypot(r.bed.a, r.bed.b).max() == 0


def test_a_bend_that_is_too_tight_is_said():
    m = machine(lines=20)
    t, _ = drive(m, [piece("along", [(0, 0), (6, 0), (6, 6)])])
    assert any("so tight" in q for q in t.notes)


def ramp(at=20.0, long=25.0, up=1.25):
    return lambda xy, z: (np.interp(xy[:, 0], [at, at + long], [0, up]), np.zeros(len(xy), int))


def test_a_ramp_the_load_stays_level_until_the_stroke_is_used_up():
    m = machine(lines=20)
    _t, (x, y, h) = drive(m, [piece("along", [(0, 0), (60, 0)])])
    low = R.ride(m, x, y, h, 1.5, ground=ramp(up=.5))
    assert np.hypot(low.bed.a, low.bed.b).max() == 0 and low.bed.hangs.max() < .001 and not low.said
    high = R.ride(m, x, y, h, 1.5, ground=ramp(), metres=x)
    assert np.hypot(high.bed.a, high.bed.b).max() == 0 and high.bed.hangs.max() > .1
    assert "runs out of stroke at" in high.said[0] and high.said[0].startswith("line ")
    free = R.ride(m, x, y, h, 1.5, ground=ramp(), most=.05)
    lean = np.hypot(free.bed.a, free.bed.b).max()
    assert 0 < lean <= .05 and free.bed.hangs.max() < .001 and not free.said


@pytest.mark.parametrize("most", [0.0, .02, .1])
def test_it_never_leans_more_than_allowed_and_no_wheel_goes_into_the_ground(most):
    rng = np.random.default_rng(3)
    t = spmt.TYPES["normal"]
    P = machine(lines=20).places
    n = 400
    for _ in range(6):
        k, a, ph = rng.uniform(.05, .6, (4, 2)), rng.uniform(0, .25, 4), rng.uniform(0, 6, 4)
        s = np.linspace(0, 12, n)[:, None]
        g = sum(a[i] * np.sin(k[i, 0] * (P[:, 0] + s) + k[i, 1] * P[:, 1] + ph[i]) for i in range(4))
        bed = B.level(g, P, t.low, t.high, 1.5, most=most)
        assert np.hypot(bed.a, bed.b).max() <= most + 1e-9
        over = bed.z[:, None] + bed.a[:, None] * P[:, 0] + bed.b[:, None] * P[:, 1] - g
        assert over.min() >= t.low - 1e-9
        assert np.abs(np.clip(over, t.low, t.high) - bed.pairs).max() < 1e-9


def test_the_asked_lean_is_kept():
    t = spmt.TYPES["normal"]
    P = machine().places
    bed = B.level(np.zeros((50, len(P))), P, t.low, t.high, 1.5, lean=(.02, -.03))
    assert np.allclose(bed.a, .02) and np.allclose(bed.b, -.03) and not bed.said


def test_the_least_lean_is_the_least():
    rng = np.random.default_rng(1)
    P = rng.uniform(-10, 10, (24, 2))
    a = np.linspace(0, 2 * math.pi, 73)[:-1]
    for _ in range(20):
        d = P @ rng.normal(0, .05, 2) + rng.normal(0, .02, 24)
        x = np.array(B.least_lean(P, d, .2))
        assert np.ptp(d - P @ x) <= .2 + 1e-6
        if np.hypot(*x) > 1e-6:                                         # nothing shorter does it
            ring = .98 * np.hypot(*x) * np.stack([np.cos(a), np.sin(a)], 1)
            assert min(np.ptp(d - P @ q) for q in ring) > .2 - 2e-3


def test_the_cylinder_stays_on_its_eyes():
    t = spmt.TYPES["normal"]
    heights = np.linspace(t.low, t.high, 9)
    got = B.linkage(t, heights, t.mid, PIVOTS)
    for h, x in zip(heights, got["x"]):
        assert abs(x - spmt.swing(t, h)[1]) < 1e-9
    assert np.all(np.diff(got["arm"]) < 0) and abs(got["arm"][4]) < 1e-9 and abs(got["barrel"][4]) < 1e-9


def test_a_wheel_is_on_an_edge_before_its_middle():
    s = np.linspace(0, 2, 401)[:, None]
    z = B.dilated((s > 1) * .1, s, .3675)
    first = float(s[np.argmax(z[:, 0] > .05), 0])
    assert .7 < first < .95 and abs(z[-1, 0] - .1) < 1e-9


def test_a_barge_goes_down_as_the_lines_come_on():
    m = machine()
    _t, (x, y, h) = drive(m, [piece("along", [(0, 0), (60, 0)])])
    deck = lambda xy, z: (np.zeros(len(xy)), np.where(xy[:, 0] > 25, 7, 0))
    barge = R.Afloat(B.Barge(60, 20, .3), (55, 0, 0), [7])
    r = R.ride(m, x, y, h, 1.5, ground=deck, afloat=barge)
    assert barge.down[0] == 0 and abs(barge.down[-1] + .3) < .02 and barge.long.max() > 0      # the near end goes down first
    assert np.hypot(r.bed.a, r.bed.b).max() == 0
    still = R.Afloat(B.Barge(60, 20, 0), (55, 0, 0), [7])
    R.ride(m, x, y, h, 1.5, ground=deck, afloat=still)
    assert np.abs(still.down).max() == 0


def test_two_under_one_load_keep_their_distance():
    m = machine(trains="one")
    _t, (x, y, h) = drive(m, [piece("along", [(0, 0), (40, 0), (70, 25), (70, 60)])])
    a, b, c = H.behind(x, y, h, 22.0)
    assert np.abs(np.hypot(x - a, y - b) - 22).max() < .02
    assert R.ride(m, *H.calm(a, b, c), 1.5).slide < .5


def test_the_kind_is_known_to_the_drive_tool():
    assert H.KIND in M.kinds() and H.KIND not in M.for_all() and "glide" in M.for_all()
