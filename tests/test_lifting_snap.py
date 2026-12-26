"""Task 0479 (Lifting G1): putting a set on the load – ends to points, the shackle on the padeye (side angle → WLL
share), the smallest shackle that carries and fits, Level / Equal lengths and the hang (study 0458's numbers)."""

import math

import numpy as np
import pytest

from fresing_render.core import lifting_set as LS
from fresing_render.core import lifting_snap as SN

XY = [(-1.0, -0.6), (1.0, -0.6), (1.0, 0.6), (-1.0, 0.6)]
COG = np.array([0.25, 0.0, 0.3])


def skid(turned=False, dz=(0, 0, 0, 0), hole=0.024, plate=0.028, xy=XY):
    """The study's skid (2.0 x 1.2 m, 2.4 t, CoG 0.25 m off): padeyes welded along the long side (hole axis y), or
    turned to face the CoG."""
    out = []
    for (x, y), z in zip(xy, dz):
        ax = np.cross([-x, -y, 0.0], [0.0, 0.0, 1.0]) if turned else [0.0, 1.0, 0.0]
        out.append(SN.LiftPoint("?", [x, y, 0.55 + z], ax, hole, plate, rim=0.04))
    return out


def test_side_share_steps():
    assert SN.side_share(0) == 1.0 and SN.side_share(5) == 1.0
    assert SN.side_share(5.1) == 0.7 and SN.side_share(45) == 0.7
    assert SN.side_share(45.1) == 0.5 and SN.side_share(90) == 0.5
    assert SN.side_share(91) == 0.0


def test_a_library_shackle_brings_its_own_side_table():
    s = SN.Shackle.of_item({"format": "fresing-lifting-equipment", "kind": "shackle", "units": {"mass": "t",
                            "length": "m"}, "wll": 4.75, "rigging": {"pin": 22, "side_table": [[10, 1.0], [20, 0.85],
                                                                                              [30, 0.75], [45, 0.7],
                                                                                              [90, 0.5]]}})
    assert s.wll == pytest.approx(4750.0) and s.pin == pytest.approx(0.022)
    assert SN.side_share(16.2, s.side_table) == 0.85


def test_points_are_named_by_angle_round_the_cog():
    pts = SN.name_points(skid(), COG)
    # counter-clockwise from behind the CoG on the −x side
    assert [p.name for p in pts] == ["A", "B", "C", "D"]
    assert [tuple(p.centre[:2]) for p in pts] == [(-1.0, -0.6), (1.0, -0.6), (1.0, 0.6), (-1.0, 0.6)]


def test_swap_puts_an_end_on_another_point():
    pts = SN.name_points(skid(), COG)
    w = SN.assign(["e1", "e2", "e3", "e4"], pts, {"e1": "C"})
    assert w["e1"].name == "C" and w["e3"].name == "A"
    with pytest.raises(ValueError, match="pick which 4"):
        SN.assign(["e1", "e2", "e3", "e4"], pts[:3])
    with pytest.raises(ValueError, match="No lift point"):
        SN.assign(["e1", "e2", "e3", "e4"], pts, {"e1": "Q"})


def test_shackle_frame_pin_on_the_hole_axis_bow_toward_the_leg():
    p = SN.LiftPoint("A", [0, 0, 0], [0, 1, 0], 0.024, 0.028)
    s = SN.Shackle.of_wll(4.75)
    sn = SN.snap(p, s, [0.0, 0.0, 3.0])
    F = sn.frame
    assert np.allclose(F[:3, 0], [0, 1, 0]) and np.allclose(F[:3, 3], [0, 0, 0])
    assert np.allclose(F[:3, 2], [0, 0, 1])
    assert sn.side_angle == pytest.approx(0.0) and sn.share == 1.0
    assert np.allclose(sn.crown, [0, 0, s.inside])
    # the leg 30° out of the padeye's plane: side angle 30°, 70 %
    sn = SN.snap(p, s, [0.0, 3.0 * math.tan(math.radians(30)), 3.0])
    assert sn.side_angle == pytest.approx(30.0) and sn.share == 0.7


def test_turned_round_the_bow_goes_through_the_hole():
    p = SN.LiftPoint("A", [0, 0, 0], [0, 1, 0], 0.040, 0.028, pin_through=False)
    s = SN.Shackle.of_wll(4.75)
    sn = SN.snap(p, s, [0.0, 2.0, 2.0])                  # 45° out of the padeye's plane
    assert sn.side_angle == 0.0 and sn.share == 1.0 and sn.padeye_angle == pytest.approx(45.0)
    assert np.allclose(sn.frame[:3, 2], np.array([0, 1, 1]) / math.sqrt(2))


def test_the_study_skid_side_angles_welded_and_turned():
    g = LS.template("4 legs", length=2.075, shackle=4.75)
    welded = SN.place(g, skid(False), 2400, COG)
    turned = SN.place(g, skid(True), 2400, COG)
    a = sorted(round(s.side_angle, 1) for s in welded.snaps.values())
    b = sorted(round(s.side_angle, 1) for s in turned.snaps.values())
    assert 16.0 <= a[0] and a[-1] <= 18.5                  # study 0458: 16–18°
    assert 3.0 <= b[0] and b[-1] <= 4.0                    # turned to the CoG: 3–4°
    assert all(s.share == 0.7 for s in welded.snaps.values())
    assert SN.PADEYE_NOTE in welded.notes


def test_level_lengths_hang_level_equal_lengths_tilt():
    g = LS.template("4 legs", length=1.9, shackle=4.75)
    eq = SN.place(g, skid(True), 2400, COG, mode="equal")
    lv = SN.place(g, skid(True), 2400, COG, mode="level")
    assert eq.tilt == pytest.approx(7.7, abs=0.2)          # study 0458: 7.7°
    assert lv.tilt < 0.25                                  # … → ~0.2° with lengths in whole links
    assert eq.lengths == [1.9] * 4
    pitch = 0.030                                          # 10 mm chain: 3 d
    for L in lv.lengths:
        k = (1.9 - L) / pitch
        assert abs(k - round(k)) < 1e-6 and L <= 1.9 + 1e-9
    assert lv.slack() == []


def test_level_rounds_up_never_down():
    assert SN.round_up(1.633, 1.9, pitch=0.03) == pytest.approx(1.66)
    assert SN.round_up(1.633, 1.9, step=0.1) == pytest.approx(1.7)
    assert SN.round_up(1.633, 1.9) == 1.633
    assert SN.round_up(1.95, 1.9, pitch=0.03) == pytest.approx(1.9)   # longer than the chain: the whole chain


def test_the_smallest_shackle_that_carries_and_fits():
    p = SN.LiftPoint("A", [0, 0, 0], [0, 1, 0], 0.024, 0.028)
    s, w = SN.best_shackle(p, 870.0)
    assert s.wll == pytest.approx(4750.0) and w == []     # study 0458: the 4.75 t one, picked by the padeye
    s, w = SN.best_shackle(p, 6000.0)
    assert s is None or s.wll >= 6000.0
    assert w and ("bushing" in " ".join(w) or "carries" in " ".join(w))
    tiny = SN.LiftPoint("B", [0, 0, 0], [0, 1, 0], 0.012, 0.060)
    s, w = SN.best_shackle(tiny, 500.0)
    assert s is None and "bushing or cheek plates" in w[0]


def test_fit_words():
    s = SN.Shackle.of_wll(4.75)
    assert SN.fit_words(SN.LiftPoint("A", [0, 0, 0], [0, 1, 0], s.pin + 0.001, 0.9 * s.jaw), s) == []
    w = SN.fit_words(SN.LiftPoint("A", [0, 0, 0], [0, 1, 0], s.pin - 0.002, 0.9 * s.jaw), s)
    assert w[0][0] == "red" and "does not go through" in w[0][1]
    w = SN.fit_words(SN.LiftPoint("A", [0, 0, 0], [0, 1, 0], s.pin + 0.010, 0.9 * s.jaw), s)
    assert w[0][0] == "amber" and "loose" in w[0][1]
    w = SN.fit_words(SN.LiftPoint("A", [0, 0, 0], [0, 1, 0], s.pin + 0.001, 0.5 * s.jaw), s)
    assert w[0][0] == "amber" and "cheek plates" in w[0][1]
    w = SN.fit_words(SN.LiftPoint("A", [0, 0, 0], [0, 1, 0], s.pin + 0.001, 1.2 * s.jaw), s)
    assert w[0][0] == "red" and "thicker than the jaw" in w[0][1]


def test_pick_shackles_puts_the_smallest_that_fits_on_each_point():
    g = LS.template("4 legs", length=2.075, shackle=17.0)
    p = SN.place(g, skid(True), 2400, COG, pick_shackles=True)
    assert {round(s.wll) for s in p.shackles.values()} == {4750}
    assert p.rating.rating > 2400


@pytest.mark.parametrize("n", [2, 3])
def test_two_and_three_points(n):
    xy = [(-1.0, 0.0), (1.0, 0.0)] if n == 2 else [(-1.0, -0.6), (1.0, -0.6), (0.0, 0.8)]
    pts = skid(True, xy=xy)
    g = LS.template("2 legs" if n == 2 else "4 legs", length=2.0, shackle=4.75)
    if n == 3:
        g.remove(LS.ends_of(g)[-1]["id"])
        g.remove([x["id"] for x in g.nodes if x["kind"] == "shackle"][-1])
        g.remove([x["id"] for x in g.nodes if x["kind"] == "chain"][-1])
    cog = np.array([0.0, 0.0, 0.3])
    p = SN.place(g, pts, 1500, cog)
    assert len(p.snaps) == n and p.tilt < 1.0 and p.hang.ok


def test_points_at_different_heights():
    g = LS.template("4 legs", length=2.075, shackle=4.75)
    p = SN.place(g, skid(True, dz=(0.0, 0.0, 0.4, 0.4)), 2400, COG)
    assert p.tilt < 0.5
    assert p.lengths[2] < p.lengths[1]                     # the high side gets the shorter legs


def test_input_is_per_point_not_per_object():
    """Task 0341 keeps one object per sub-assembly: two padeyes of ONE merged object each carry their own hole Ø and
    plate thickness – the snap reads the point's numbers, never an object's."""
    pts = skid(True)
    pts[0].hole, pts[0].plate = 0.040, 0.050             # a heavier padeye welded on the same frame
    g = LS.template("4 legs", length=2.075, shackle=4.75)
    p = SN.place(g, pts, 2400, COG)
    a = p.snaps["A"].fit
    assert any(st == "red" and "thicker than the jaw" in w for st, w in a)
    assert p.snaps["B"].fit == []


def test_a_spreader_set_and_its_bottom_padeyes_as_points():
    g = LS.template("spreader", length=1.5)
    with pytest.raises(ValueError, match="place_spreader"):
        SN.place(g, skid(), 2400, COG)
    p = SN.place_spreader(g, skid(), 2400, COG)
    assert set(p.ends.values()) == {"A", "B", "C", "D"}
    drops = [lg for lg in p.hang.legs if not lg.at_hook]
    assert len(drops) == 4 and all(lg.angle < 1.0 for lg in drops)     # drops hang straight down
    assert all(s.side_angle < 1.0 for s in p.snaps.values())
    assert p.rating.rating == pytest.approx(2 * 3150.0)
    pose = np.eye(4)
    pose[:3, 3] = [0.0, 0.0, 3.0]
    pts = SN.spreader_points([[-1, 0, 0], [1, 0, 0]], pose, 0.03, 0.03)
    assert np.allclose(pts[1].centre, [1, 0, 3]) and pts[0].name == "S1"


def test_a_set_that_cannot_be_placed_says_why():
    g = LS.template("4 legs")
    with pytest.raises(ValueError, match="pick 4 points"):
        SN.place(g, skid()[:3], 2400, COG)
    with pytest.raises(ValueError, match="level or equal"):
        SN.place(g, skid(), 2400, COG, mode="tight")
    with pytest.raises(ValueError, match="longer legs"):
        SN.place(LS.template("4 legs", length=0.5), skid(), 2400, COG)


def test_a_frame_hung_by_two_legs_is_placed():
    """Task 0545: the legs above a frame are its top slings – their own lengths, their angles in the rating."""
    g = LS.template("frame on 2 legs", length=1.5)
    p = SN.place_spreader(g, skid(), 2400, COG)
    assert set(p.ends.values()) == {"A", "B", "C", "D"}
    tops = [lg for lg in p.hang.legs if lg.at_hook]
    assert len(tops) == 2 and all(abs(lg.length - 1.5) < 1e-9 for lg in tops)
    uppers = [k["from"] for k in LS.ins_in_order(g, next(n["id"] for n in g.nodes if n["kind"] == "spreader"))]
    assert p.rating.rating is not None and any(row.node in uppers and row.use for row in p.rating.rows)
    assert p.rating.groups[0][2] == pytest.approx(max(lg.angle for lg in tops), abs=1e-6)
