"""Task 0532d piece E (independent tests, written from DESIGN.md section 5 and the Lead's review Q3 / Q4): the sea
cut-away grown so a camera sees the hanging cable and the touch-down – ``core/sea_cut_fit.fit`` / ``seen_share``.
Plain Python, no Blender.

The rule (DESIGN 5): a point under water is seen from a camera above the water when the straight line between them
crosses the water's surface inside the box. The fit keeps today's box and grows it sideways and aft – never forward
under the hull, never smaller – until every crossing lies ``margin`` inside; at most 4 x today's width and length (a
camera almost at the water: the box stops and says so with ``capped``).

The line below is the test lay line's shape as measured in the prep (`tasks/0532d_prep/results_today.json`): the box
starts 3 m before the hang-off and runs aft (world -x), 49.5 x 24 m; the cable hangs from just under the water at the
stern to the touch-down 30 m aft at 20 m of water, then 5 m more lies on the seabed.
"""
import math

import numpy as np
import pytest

from fresing_render.core import sea_cut_fit as CF

BOX = {"origin": (2.4, 0.0), "dir": (-1.0, 0.0), "length": 49.5, "width": 24.0}
WATER = 0.0


def _cable(waterline=WATER):
    """The hanging cable (a catenary-like curve), the touch-down and 5 m of laid cable beyond it (world m)."""
    t = np.linspace(0.0, 1.0, 60)
    x = -0.6 - 30.0 * t
    z = -0.5 - 19.5 * (1.0 - (1.0 - t) ** 2)          # steep at the hang-off, flat at the touch-down
    hang = np.stack([x, np.zeros_like(x), z], 1)
    laid = np.stack([np.linspace(-30.6, -35.6, 11), np.zeros(11), np.full(11, -20.0)], 1)
    pts = np.vstack([hang, laid])
    pts[:, 2] += waterline
    return pts


CABLE = _cable()
TDP = np.array([[-30.6, 0.0, -20.0]])

# the prep's cameras (DESIGN "What was measured") and more
TOUR = np.array([-36.4, -32.1, 28.9])        # paths_sea.view_matrix: the tour's and the PC check's
SIDE = np.array([-15.6, -40.0, 15.0])        # beside, 40 m out, 15 m up
AFT_SIDE = np.array([-25.0, 25.0, 8.0])      # aft-side, 8 m up
OTHER_SIDE = np.array([-15.0, 30.0, 20.0])   # the other side, 20 m up
ABOVE = np.array([-15.0, 0.0, 60.0])         # straight above the cable's middle
FAR_AFT = np.array([-120.0, 0.0, 20.0])      # far aft, looking back at the stern
LOW = np.array([-15.6, -60.0, 0.05])         # 60 m out, 5 cm above the water
UNDER = np.array([-15.0, -10.0, -5.0])       # under water
REACHABLE = [TOUR, SIDE, AFT_SIDE, OTHER_SIDE, ABOVE, FAR_AFT]


def corners(box):
    o, u, v = CF.frame(box)
    out = []
    for a in (0.0, float(box["length"])):
        for b in (-0.5 * float(box["width"]), 0.5 * float(box["width"])):
            out.append(o + u * a + v * b)
    return np.array(out)


def inside(box, xy, tol=1e-6):
    o, u, v = CF.frame(box)
    d = np.asarray(xy, float) - o
    a, b = d @ u, d @ v
    return (a >= -tol) & (a <= box["length"] + tol) & (np.abs(b) <= 0.5 * box["width"] + tol)


def never_smaller_never_forward(old, new):
    """The new box holds the old one whole, its front edge stays where it was, its direction is the same."""
    assert new["length"] >= old["length"] - 1e-9 and new["width"] >= old["width"] - 1e-9
    assert inside(new, corners(old), tol=1e-6).all(), (old, new)
    o0, u0, _v0 = CF.frame(old)
    o1, u1, _v1 = CF.frame(new)
    assert np.allclose(u0, u1, atol=1e-12)
    assert float((o1 - o0) @ u0) == pytest.approx(0.0, abs=1e-9), "the box moved forward or aft"


# ---------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("cam", REACHABLE, ids=["tour", "side", "aft_side", "other_side", "above", "far_aft"])
def test_a_reachable_camera_sees_all_of_the_hanging_cable_and_the_touch_down_after_the_fit(cam):
    fitted = CF.fit(BOX, [cam], CABLE, WATER)
    assert not fitted["capped"], fitted
    assert CF.seen_share(fitted, [cam], CABLE, WATER) == 1.0
    assert CF.seen_share(fitted, [cam], TDP, WATER) == 1.0
    never_smaller_never_forward(BOX, fitted)
    assert fitted["length"] <= 4 * BOX["length"] and fitted["width"] <= 4 * BOX["width"]


def test_the_prep_measured_cameras_did_not_see_the_touch_down_through_todays_box():
    for cam in (TOUR, SIDE, AFT_SIDE, OTHER_SIDE):
        assert CF.seen_share(BOX, [cam], TDP, WATER) == 0.0, cam
        assert CF.seen_share(BOX, [cam], CABLE, WATER) < 1.0, cam


def test_a_camera_straight_above_needs_no_bigger_box():
    assert CF.seen_share(BOX, [ABOVE], CABLE, WATER) == 1.0
    fitted = CF.fit(BOX, [ABOVE], CABLE, WATER)
    assert fitted["length"] == pytest.approx(BOX["length"]) and fitted["width"] == pytest.approx(BOX["width"])
    assert not fitted["capped"]


def test_every_crossing_lies_the_margin_inside_the_fitted_box():
    for cam in (SIDE, FAR_AFT, AFT_SIDE):
        fitted = CF.fit(BOX, [cam], CABLE, WATER, margin=2.0)
        q = CF.crossings(cam, CABLE, WATER)
        o, u, v = CF.frame(fitted)
        d = q - o
        a, b = d @ u, d @ v
        assert (a >= -1e-9).all()
        assert (fitted["length"] - a >= 2.0 - 1e-9).all()
        assert (0.5 * fitted["width"] - np.abs(b) >= 2.0 - 1e-9).all()


def test_the_far_aft_camera_lengthens_the_box_aft_only():
    fitted = CF.fit(BOX, [FAR_AFT], CABLE, WATER)
    assert fitted["length"] > BOX["length"] + 1.0
    never_smaller_never_forward(BOX, fitted)


def test_one_box_for_several_cameras_sees_from_each():
    fitted = CF.fit(BOX, REACHABLE, CABLE, WATER)
    assert not fitted["capped"]
    assert CF.seen_share(fitted, REACHABLE, CABLE, WATER) == 1.0
    for cam in REACHABLE:
        assert CF.seen_share(fitted, [cam], CABLE, WATER) == 1.0
        one = CF.fit(BOX, [cam], CABLE, WATER)
        # the box for all holds each camera's own box
        assert inside(fitted, corners(one), tol=1e-6).all()


def test_a_camera_almost_at_the_water_is_capped_at_four_times_and_says_so():
    fitted = CF.fit(BOX, [LOW], CABLE, WATER)
    assert fitted["capped"] is True
    assert fitted["width"] <= 4 * BOX["width"] + 1e-9
    assert fitted["length"] <= 4 * BOX["length"] + 1e-9
    never_smaller_never_forward(BOX, fitted)
    assert CF.seen_share(fitted, [LOW], CABLE, WATER) < 1.0      # partly hidden: the panel says the camera is too low
    # a camera a hair above the water: the box still stops at 4 x and nothing turns into inf / nan
    hair = CF.fit(BOX, [np.array([-15.6, -60.0, 1e-5])], CABLE, WATER)
    assert hair["capped"] and all(math.isfinite(hair[k]) for k in ("length", "width"))
    assert all(math.isfinite(x) for x in hair["origin"])


def test_a_camera_under_water_keeps_todays_box():
    fitted = CF.fit(BOX, [UNDER], CABLE, WATER)
    assert fitted["length"] == BOX["length"] and fitted["width"] == BOX["width"]
    assert tuple(fitted["origin"]) == tuple(BOX["origin"]) and not fitted["capped"]
    assert CF.seen_share(fitted, [UNDER], CABLE, WATER) == 0.0


def test_no_camera_keeps_todays_box():
    fitted = CF.fit(BOX, [], CABLE, WATER)
    assert fitted["length"] == BOX["length"] and fitted["width"] == BOX["width"] and not fitted["capped"]


def test_a_camera_ahead_of_the_stern_never_grows_the_box_forward_under_the_hull():
    """A camera above the deck ahead of the stern: the lines to the cable near the stern cross the water ahead of the
    box's front edge (under the hull). The box never grows there (DESIGN 5)."""
    ahead = np.array([20.0, 0.0, 5.0])
    fitted = CF.fit(BOX, [ahead], CABLE, WATER)
    never_smaller_never_forward(BOX, fitted)
    q = CF.crossings(ahead, CABLE, WATER)
    o, u, _v = CF.frame(BOX)
    assert ((q - o) @ u < 0.0).any()                    # some lines do cross under the hull …
    assert CF.seen_share(fitted, [ahead], CABLE, WATER) < 1.0   # … and stay hidden


def test_the_fit_never_shrinks_a_bigger_box():
    big = dict(BOX, length=120.0, width=80.0)
    fitted = CF.fit(big, [SIDE, AFT_SIDE], CABLE, WATER)
    assert fitted["length"] == pytest.approx(120.0) and fitted["width"] == pytest.approx(80.0)
    never_smaller_never_forward(big, fitted)


def test_a_direction_not_of_unit_length_gives_the_same_box():
    long = dict(BOX, dir=(-7.0, 0.0))
    a = CF.fit(BOX, [SIDE], CABLE, WATER)
    b = CF.fit(long, [SIDE], CABLE, WATER)
    assert b["length"] == pytest.approx(a["length"]) and b["width"] == pytest.approx(a["width"])
    assert np.allclose(b["origin"], a["origin"]) and np.allclose(b["dir"], a["dir"])
    assert float(np.linalg.norm(b["dir"])) == pytest.approx(1.0)


def test_a_box_turned_in_the_world_fits_the_same():
    """The vessel heading north-east instead of along -x: the box, cable and camera turned together give the same
    box turned."""
    ang = math.radians(37.0)
    R = np.array([[math.cos(ang), -math.sin(ang)], [math.sin(ang), math.cos(ang)]])

    def turn2(p):
        return tuple(R @ np.asarray(p, float))

    def turn3(p):
        p = np.asarray(p, float).reshape(-1, 3).copy()
        p[:, :2] = p[:, :2] @ R.T
        return p
    box_t = dict(BOX, origin=turn2(BOX["origin"]), dir=turn2(BOX["dir"]))
    a = CF.fit(BOX, [SIDE], CABLE, WATER)
    b = CF.fit(box_t, [turn3(SIDE)[0]], turn3(CABLE), WATER)
    assert b["length"] == pytest.approx(a["length"]) and b["width"] == pytest.approx(a["width"])
    assert np.allclose(b["origin"], turn2(a["origin"]), atol=1e-9)
    assert CF.seen_share(b, [turn3(SIDE)[0]], turn3(CABLE), WATER) == 1.0


def test_the_waterline_moves_everything_with_it():
    up = 1.75
    a = CF.fit(BOX, [SIDE], CABLE, WATER)
    b = CF.fit(BOX, [SIDE + np.array([0.0, 0.0, up])], _cable(up), up)
    for k in ("length", "width"):
        assert b[k] == pytest.approx(a[k])
    assert np.allclose(a["origin"], b["origin"])


def test_points_above_the_water_are_left_out():
    """The cable between the hang-off and the water lies in the air: nothing to see through the water."""
    dry = np.array([[0.5, 0.0, 2.0], [0.0, 0.0, 1.0], [-200.0, 300.0, 0.5]])
    fitted = CF.fit(BOX, [SIDE], np.vstack([dry, CABLE]), WATER)
    alone = CF.fit(BOX, [SIDE], CABLE, WATER)
    assert fitted == alone
    assert CF.seen_share(BOX, [SIDE], dry, WATER) == 1.0         # nothing under water: nothing hidden


def test_random_cameras_aft_and_beside_are_seen_whole_or_capped():
    """Cameras anywhere aft of the box's front edge, above the water: either every point is seen, or the box stopped at
    4 x and says ``capped``. Never smaller, never forward."""
    rng = np.random.default_rng(532)
    for _ in range(300):
        cam = np.array([rng.uniform(-150.0, 2.4), rng.uniform(-120.0, 120.0), rng.uniform(0.2, 80.0)])
        fitted = CF.fit(BOX, [cam], CABLE, WATER)
        never_smaller_never_forward(BOX, fitted)
        assert fitted["length"] <= 4 * BOX["length"] + 1e-9 and fitted["width"] <= 4 * BOX["width"] + 1e-9
        if not fitted["capped"]:
            assert CF.seen_share(fitted, [cam], CABLE, WATER) == 1.0, cam
        # the fit of a fitted box changes nothing (Build twice gives one box)
        again = CF.fit(fitted, [cam], CABLE, WATER, most=math.inf)
        if not fitted["capped"]:
            assert again["length"] == pytest.approx(fitted["length"]) and again["width"] == pytest.approx(
                fitted["width"]), cam


@pytest.mark.xfail(strict=True, reason="core/sea_cut_fit.seen returns an empty array (not n x False) for a camera under "
                   "the water: its answers no longer line up with the points (minor: seen_share guards it today)")
def test_seen_says_one_answer_per_point_under_water():
    """``seen``'s docstring: "(n,) bool for the points under water" – also from a camera that cannot see them."""
    n = int((CABLE[:, 2] < WATER).sum())
    assert CF.seen(BOX, SIDE, CABLE, WATER).shape == (n,)
    got = CF.seen(BOX, UNDER, CABLE, WATER)
    assert got.shape == (n,) and not got.any()
