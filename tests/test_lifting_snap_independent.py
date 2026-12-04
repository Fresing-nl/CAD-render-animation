"""Independent tests of core/lifting_snap.py (task 0479), worked out by hand from the brief and study 0458.

Rules from the brief: points named A, B, C … by angle round the CoG seen from above, counter-clockwise from −180°;
the shackle's pin on the hole axis, the bow turned in the padeye plane towards the leg; side angle =
asin(|leg · axis|); share ≤5° 100 %, ≤45° 70 %, ≤90° 50 %, beyond 0; pin_through False: side angle 0. Smallest
shackle that carries (WLL x share ≥ force) and fits: pin ≤ hole, hole − pin ≤ max(3 mm, 6 % of pin), plate ≤ jaw,
plate ≥ 75 % of jaw, else words with "bushing or cheek plates".
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from fresing_render.core import lifting_set as LS
from fresing_render.core import lifting_snap as SN

Y = np.array([0.0, 1.0, 0.0])
SKID = [(1.0, 0.6), (-1.0, 0.6), (-1.0, -0.6), (1.0, -0.6)]   # given in a scrambled order on purpose
COG = np.array([0.25, 0.0, 0.3])
MASS = 2400.0


def _pt(c, axis=Y, hole=0.024, plate=0.028, pin_through=True, name="p"):
    return SN.LiftPoint(name, np.asarray(c, float), np.asarray(axis, float), hole, plate, pin_through=pin_through)


def _skid(turned=False):
    out = []
    for x, y in SKID:
        axis = np.cross([-x, -y, 0.0], [0.0, 0.0, 1.0]) if turned else Y
        axis = axis / np.linalg.norm(axis)
        out.append(_pt((x, y, 0.55), axis=axis))
    return out


def _deg(a, b):
    return math.degrees(math.acos(max(-1.0, min(1.0, float(np.dot(a, b) / np.linalg.norm(a) / np.linalg.norm(b))))))


# ---------------------------------------------------------------- side share

@pytest.mark.parametrize("ang, want", [(0.0, 1.0), (5.0, 1.0), (5.2, 0.7), (30.0, 0.7), (45.0, 0.7), (45.5, 0.5),
                                       (89.9, 0.5), (90.0, 0.5), (91.0, 0.0)])
def test_snap_ind_side_share(ang, want):
    assert SN.side_share(ang) == pytest.approx(want)


# ---------------------------------------------------------------- names

def test_snap_ind_names_ccw_from_minus_x():
    # CoG at 0: (-1,0) is at -180 deg -> A; (0,-1) -90 -> B; (1,0) 0 -> C; (0,1) 90 -> D
    pts = [_pt((0, 1, 0)), _pt((1, 0, 0)), _pt((-1, 0, 0)), _pt((0, -1, 0))]
    out = SN.name_points(pts, np.zeros(3))
    by_name = {p.name: tuple(np.round(p.centre[:2], 6)) for p in out}
    assert by_name == {"A": (-1, 0), "B": (0, -1), "C": (1, 0), "D": (0, 1)}
    assert [p.name for p in out] == ["A", "B", "C", "D"]


def test_snap_ind_names_just_either_side_of_minus_x():
    # (-1, -0.01): angle -179.4 -> first; (-1, +0.01): +179.4 -> last
    pts = [_pt((-1, 0.01, 0)), _pt((0, -1, 0)), _pt((-1, -0.01, 0))]
    out = SN.name_points(pts, np.zeros(3))
    names = {round(float(p.centre[1]), 3): p.name for p in out if p.centre[0] < 0}
    assert names[-0.01] == "A" and names[0.01] == "C"


def test_snap_ind_names_round_the_cog_not_the_origin():
    # CoG (0.25, 0): (-1,-0.6) at atan2(-0.6,-1.25) = -154 -> A; (1,-0.6) atan2(-0.6,0.75) = -38.7 -> B;
    # (1,0.6) +38.7 -> C; (-1,0.6) +154 -> D
    out = SN.name_points(_skid(), COG)
    got = {p.name: tuple(p.centre[:2]) for p in out}
    assert got == {"A": (-1.0, -0.6), "B": (1.0, -0.6), "C": (1.0, 0.6), "D": (-1.0, 0.6)}


def test_snap_ind_assign_swap():
    pts = SN.name_points(_skid(), COG)
    ends = ["e1", "e2", "e3", "e4"]
    plain = SN.assign(ends, pts)
    assert [plain[e].name for e in ends] == ["A", "B", "C", "D"]
    sw = SN.assign(ends, pts, swap={"e1": "C"})
    # e1 goes onto C, the end that had C (e3) onto e1's old point A
    assert sw["e1"].name == "C" and sw["e3"].name == "A"
    assert sw["e2"].name == "B" and sw["e4"].name == "D"


# ---------------------------------------------------------------- one shackle on one point

def test_snap_ind_pin_on_hole_axis_and_bow_towards_leg():
    p = _pt((0.3, 0.2, 0.5))
    s = SN.Shackle.of_wll(4.75)
    sn = SN.snap(p, s, np.array([1.3, 0.2, 1.5]))   # leg up at 45 deg in the padeye plane (x-z)
    f = np.asarray(sn.frame)
    # x = pin axis = hole axis (either sign); origin on the hole's middle line
    assert abs(abs(float(np.dot(f[:3, 0], Y))) - 1.0) < 1e-9
    off = f[:3, 3] - p.centre
    assert np.linalg.norm(off - np.dot(off, Y) * Y) < 1e-9
    # z towards the leg: (1, 0, 1)/sqrt 2
    assert _deg(f[:3, 2], [1, 0, 1]) < 0.01
    # a right-handed frame
    assert np.linalg.det(f[:3, :3]) == pytest.approx(1.0, abs=1e-9)
    assert sn.side_angle == pytest.approx(0.0, abs=1e-6) and sn.share == pytest.approx(1.0)


@pytest.mark.parametrize("ang, share", [(10.0, 0.7), (4.0, 1.0), (50.0, 0.5), (45.0, 0.7)])
def test_snap_ind_side_angle_out_of_plane(ang, share):
    # leg direction (0, sin a, cos a): out of the x-z padeye plane by a -> asin(|d . y|) = a
    p = _pt((0, 0, 0))
    a = math.radians(ang)
    sn = SN.snap(p, SN.Shackle.of_wll(4.75), np.array([0.0, math.sin(a), math.cos(a)]) * 2.0)
    assert sn.side_angle == pytest.approx(ang, abs=1e-6)
    assert sn.share == pytest.approx(share)


def test_snap_ind_bow_through_hole_no_side_angle():
    p = _pt((0, 0, 0), pin_through=False)
    sn = SN.snap(p, SN.Shackle.of_wll(4.75), np.array([0.0, 1.0, 1.0]))   # 45 deg out of the plane
    assert sn.side_angle == pytest.approx(0.0, abs=1e-9)
    assert sn.share == pytest.approx(1.0)


def test_snap_ind_crown_inside_length_from_pin():
    s = SN.Shackle.of_wll(4.75)
    sn = SN.snap(_pt((0, 0, 0)), s, np.array([0.0, 0.0, 2.0]))
    # crown straight above the pin, one inside length (83.3 mm) up (allow up to + the pin's radius)
    d = np.asarray(sn.crown)
    assert abs(d[0]) < 1e-9 and abs(d[1]) < 1e-9
    assert s.inside - 1e-6 <= d[2] <= s.inside + s.pin / 2 + 1e-6


# ---------------------------------------------------------------- fit

def test_snap_ind_fit_clean_4_75t_on_24_28():
    # pin 21.4 <= 24, 24 - 21.4 = 2.6 <= 3, plate 28 <= jaw 34.2, 28 >= 0.75 x 34.2 = 25.7
    assert SN.fit_words(_pt((0, 0, 0)), SN.Shackle.of_wll(4.75)) == []


def test_snap_ind_fit_pin_too_big_red():
    # 6.5 t pin 25 mm in a 24 mm hole: cannot go on
    words = SN.fit_words(_pt((0, 0, 0)), SN.Shackle.of_wll(6.5))
    assert any(st == "red" for st, _ in words)


def test_snap_ind_fit_plate_wider_than_jaw_red():
    words = SN.fit_words(_pt((0, 0, 0), hole=0.024, plate=0.040), SN.Shackle.of_wll(4.75))
    assert any(st == "red" for st, _ in words)


def test_snap_ind_fit_loose_by_3mm_rule():
    s = SN.Shackle.of_wll(4.75)   # pin 21.4 mm: limit max(3, 0.06 x 21.4 = 1.28) = 3 mm
    assert SN.fit_words(_pt((0, 0, 0), hole=0.0214 + 0.0029), s) == []
    words = SN.fit_words(_pt((0, 0, 0), hole=0.0214 + 0.0035), s)
    assert words and all(st == "amber" for st, _ in words)


def test_snap_ind_fit_loose_by_6_percent_rule():
    s = SN.Shackle.of_wll(55.0)   # pin 72.7 mm: limit 0.06 x 72.7 = 4.36 mm (> 3)
    plate = 0.9 * s.jaw
    assert SN.fit_words(_pt((0, 0, 0), hole=s.pin + 0.0040, plate=plate), s) == []
    assert SN.fit_words(_pt((0, 0, 0), hole=s.pin + 0.0050, plate=plate), s)


def test_snap_ind_best_shackle_study_870kg():
    sh, words = SN.best_shackle(_pt((0, 0, 0)), 870.0)
    assert sh is not None and sh.wll == pytest.approx(4750.0)
    assert words == []


def test_snap_ind_best_shackle_side_share_raises_size():
    # hole 30 mm, plate 38: 6.5 t pin 25 (loose 5 > 3), 8.5 t pin 28.6 (loose 1.4 ok, jaw 45.7, 38 >= 34.3 ok)
    # 8.5 t carries 8500 x 0.5 = 4250 kg at 50 deg; 5000 kg at 50 deg needs WLL >= 10000 -> 12 t pin 33.9 > 30:
    # none fits cleanly -> None or a shackle with words
    p = _pt((0, 0, 0), hole=0.030, plate=0.038)
    a = math.radians(50)
    sh0, w0 = SN.best_shackle(p, 4000.0)
    assert sh0 is not None and sh0.wll == pytest.approx(8500.0) and w0 == []
    sh1, w1 = SN.best_shackle(p, 5000.0, toward=np.array([0.0, math.sin(a), math.cos(a)]))
    assert w1, "5000 kg at 50 deg cannot be carried by a shackle that fits"


def test_snap_ind_best_shackle_too_heavy_for_hole():
    sh, words = SN.best_shackle(_pt((0, 0, 0)), 6000.0)
    assert sh is None
    assert words and any("bushing or cheek plates" in w for w in words)


def test_snap_ind_best_shackle_thin_plate_words():
    sh, words = SN.best_shackle(_pt((0, 0, 0), plate=0.010), 870.0)
    assert any("bushing or cheek plates" in w for w in words)


# ---------------------------------------------------------------- lengths

def test_snap_ind_round_up_whole_links():
    # 2.5 - k x 0.03 >= 2.31 -> k <= 6.33 -> k = 6 -> 2.32
    assert SN.round_up(2.31, 2.5, pitch=0.03) == pytest.approx(2.32, abs=1e-9)
    # exactly 6 links off: stays 2.32 (no extra link for rounding noise)
    assert SN.round_up(2.5 - 6 * 0.03, 2.5, pitch=0.03) == pytest.approx(2.32, abs=1e-9)
    assert SN.round_up(2.5, 2.5, pitch=0.03) == pytest.approx(2.5, abs=1e-9)
    # never shorter than needed
    for need in np.linspace(1.0, 2.5, 37):
        got = SN.round_up(float(need), 2.5, pitch=0.03)
        assert got >= need - 1e-9 and got - need < 0.03 + 1e-9


def test_snap_ind_round_up_sling_steps():
    assert SN.round_up(1.234, 2.0, step=0.25) == pytest.approx(1.25, abs=1e-9)
    assert SN.round_up(1.234, 2.0) == pytest.approx(1.234, abs=1e-12)


# ---------------------------------------------------------------- the study's skid

def test_snap_ind_study_equal_tilt_and_names():
    g = LS.template("4 legs", length=1.9)
    pl = SN.place(g, _skid(), MASS, COG, mode="equal")
    assert pl.tilt == pytest.approx(7.7, abs=0.3)
    assert sorted(pl.ends.values()) == ["A", "B", "C", "D"]
    assert all(L == pytest.approx(1.9, abs=1e-9) for L in pl.lengths)
    # vertical force balance: sum F_i cos(angle_i) = 2400 x g
    fz = sum(leg.force * math.cos(math.radians(leg.angle)) for leg in pl.hang.legs)
    assert fz == pytest.approx(MASS * 9.80665, rel=2e-3)
    # moments: the CoG under the hook in the hang
    assert pl.hang.cogs[0][0] == pytest.approx(pl.hook[0], abs=1e-3)
    assert pl.hang.cogs[0][1] == pytest.approx(pl.hook[1], abs=1e-3)


def test_snap_ind_study_equal_side_angles_welded_padeyes():
    # Hole axes along y; in the hang each leg 1.9 m runs |dy| = 0.6 m sideways (the tilt is about y, so y offsets
    # stay): side angle = asin(0.6 / 1.9) = 18.4 deg at every point; the study: 16–18 deg.
    g = LS.template("4 legs", length=1.9)
    pl = SN.place(g, _skid(), MASS, COG, mode="equal")
    for leg in pl.hang.legs:
        d = np.asarray(leg.top) - np.asarray(leg.bottom)
        hand = math.degrees(math.asin(abs(d[1]) / np.linalg.norm(d)))
        assert hand == pytest.approx(18.4, abs=0.6)
    for name, sn in pl.snaps.items():
        assert 15.5 <= sn.side_angle <= 19.0, (name, sn.side_angle)
        assert sn.share == pytest.approx(0.7)


def test_snap_ind_study_turned_padeyes_small_side_angles():
    g = LS.template("4 legs", length=1.9)
    # the study's 3–4° are for the load hanging level (Level); with Equal the load tilts 7.7° and the side angle is
    # read as it hangs (the author's fix of finding 5), so it differs there (worker, after the tester's report)
    pl = SN.place(g, _skid(turned=True), MASS, COG, mode="level")
    for name, sn in pl.snaps.items():
        assert 2.0 <= sn.side_angle <= 5.0, (name, sn.side_angle)
        assert sn.share == pytest.approx(1.0)


def test_snap_ind_study_level_hangs_level():
    g = LS.template("4 legs", length=1.9)
    pl = SN.place(g, _skid(), MASS, COG, mode="level")
    assert abs(pl.tilt) < 0.2
    # every leg >= hook-to-crown and < that + one pitch (0.03 m), never longer than the 1.9 m chain
    for end, L in zip(pl.legs, pl.lengths):
        name = pl.ends[end] if end in pl.ends else None
        assert L <= 1.9 + 1e-9
    crowns = {n: np.asarray(s.crown) for n, s in pl.snaps.items()}
    hook = np.asarray(pl.hook)
    need = sorted(float(np.linalg.norm(hook - c)) for c in crowns.values())
    got = sorted(pl.lengths)
    for n_, g_ in zip(need, got):
        # 0.1 mm: the crowns are read as the load hangs, the lengths were worked out at rest (worker)
        assert n_ - 1e-4 <= g_ < n_ + 0.03 + 1e-6
    # the hook over the CoG
    assert hook[0] == pytest.approx(COG[0], abs=1e-6) and hook[1] == pytest.approx(COG[1], abs=1e-6)


def test_snap_ind_pick_shackles_study():
    # each point carries at most ~2400 x 1.5 / 4 ... the 24 mm hole only takes a 4.75 t cleanly
    g = LS.template("4 legs", length=1.9)
    pl = SN.place(g, _skid(), MASS, COG, mode="level", pick_shackles=True)
    for name, sh in pl.shackles.items():
        assert sh.wll == pytest.approx(4750.0), name


def test_snap_ind_place_refuses_wrong_point_count():
    g = LS.template("4 legs")
    with pytest.raises(ValueError):
        SN.place(g, _skid()[:3], MASS, COG)


def test_snap_ind_place_two_legs_symmetric_forces():
    # 2-leg set, points (+-1, 0, 0), CoG (0,0,-0.2) under the middle, legs 2.5 m equal:
    # hook height above the points sqrt(2.5^2 - 1^2) = 2.291; each crown ~0.083 m higher -> angle ~ asin(1/2.5)
    # Each leg carries 1000 x g / 2 / cos(beta) with beta ~ 23.6 deg -> ~5352 N
    g = LS.template("2 legs", length=2.5)
    pts = [_pt((1, 0, 0), axis=(1.0, 0.0, 0.0) if False else Y), _pt((-1, 0, 0))]
    pl = SN.place(g, pts, 1000.0, np.array([0.0, 0.0, -0.2]), mode="equal")
    f = [leg.force for leg in pl.hang.legs]
    assert f[0] == pytest.approx(f[1], rel=1e-3)
    beta = pl.hang.legs[0].angle
    assert f[0] == pytest.approx(1000 * 9.80665 / 2 / math.cos(math.radians(beta)), rel=2e-3)
    assert abs(pl.tilt) < 0.05
