"""0994e – dimensions, snap points, section limits and the parts list."""

import math

import pytest

from fresing_render.core import measure, parts_list, section


def test_skew_edges_have_a_common_perpendicular():
    # Directions (1,1,0) and (0,1,1). From the origin on a to (1,-1,1)
    # on b is perpendicular to both. The directions have cosine 1/2.
    a = measure.line((0, 0, 0), (-2, -2, 0), (2, 2, 0))
    b = measure.line((1, -1, 1), (1, -4, -2), (1, 2, 4))
    gap = measure.pair(a, b)
    assert gap.frm == pytest.approx((0, 0, 0))
    assert gap.to == pytest.approx((1, -1, 1))
    assert gap.dist == pytest.approx(math.sqrt(3))
    assert gap.angle == pytest.approx(60)
    assert "(or 120.00°)" in measure.measure("ANGLE", [a, b]).lines[1]


def test_right_angle_has_no_second_value_and_three_points_can_be_obtuse():
    o = (0, 0, 0)
    faces = [measure.flat(o, n) for n in [(1, 0, 0), (0, 1, 0)]]
    assert "(or" not in measure.measure("ANGLE", faces).lines[1]
    # The second arm points 45 degrees above negative X.
    assert measure.angle3((2, 0, 0), o, (-3, 3, 0)).angle == pytest.approx(135)


def test_quarter_circle_and_offset_parallel_bore():
    def rim(c, sweep):
        start = (c[0] + 0.02, c[1], c[2])
        return measure.circle(start, c, start, (0, 0, 1), sweep)

    arc = rim((0, 0, 0), math.pi / 2)
    circle = rim((0.03, 0.04, -0.12), math.tau)
    # Quarter circumference = 40π / 4 mm. Centre offset = 30-40-50 in XY, 120 along Z.
    r = measure.single(arc)
    assert r.extra["arc"] == pytest.approx(0.01 * math.pi)
    assert "Ø 40.00 mm" in r.lines[0]
    assert "90.00°" in r.lines[1] and "31.42 mm" in r.lines[1]
    assert "whole circle" in measure.single(circle).lines[1]
    assert "330.00°" in measure.single(rim((0, 0, 0), math.radians(330))).lines[1]
    assert measure.pair(arc, circle).lines[1] == "Across the axes 50.00 mm · along 120.00 mm"


def test_snap_at_double_scale():
    # A quarter along (60,80) from (10,20) is (25,40).
    # Offset (-12,9) is perpendicular, 15 px, inside the scaled 9 px limit.
    assert measure.seg_closest((13, 49), (10, 20), (70, 100)) == pytest.approx((15, 0.25))
    a, b = (1, 2, 3), (5, 6, 7)
    edge = measure.Candidate("edge", measure.line(a, a, b), segs=[((10, 20), (70, 100))],
                             world_segs=[(a, b)])
    picked, at = measure.choose([edge], (13, 49), scale=2)
    assert picked is edge and at == pytest.approx((2, 3, 4))
    # A corner 20 px away wins at 2 × 14 px.
    corner = measure.Candidate("corner", measure.point(a), screen=(25, 65))
    assert measure.choose([edge, corner], (13, 49), scale=2)[0] is corner


def test_cut_reaches_beyond_translated_model():
    # 5% of the longest side (20) adds 1. Cut x=5..10, y=2..7, z=4..26.
    centre, extent = section.box_default((1, 3, 5), (9, 11, 25), (1, -1, 0))
    assert centre == pytest.approx((7.5, 4.5, 15))
    assert extent == pytest.approx((5, 5, 22))


def test_mass_each_tolerates_half_a_part_per_million():
    # 0.00005 kg in 100 kg is half of the one-part-per-million allowance.
    row, = parts_list.rows([parts_list.Part("Plate", mass=m) for m in (100, 100.00005)])
    assert row.mass_each == 100
    assert row.mass_total == pytest.approx(200.00005, abs=1e-9)
