"""0994b – hand checks for track, train and map calculations."""

import math

import numpy as np
import pytest
from pytest import approx

from fresing_render.core import coast, geo, mapdata, real_place, real_shapes
from fresing_render.core import rail_drive, rail_points, rail_pose, rail_types


def test_tight_curve_and_transition_set_by_missing_cant():
    # 7.1 * 60² / 140 = 183 mm, capped for the radius at (140 - 50) / 1.5.
    assert rail_types.cant_for(140, 60) == 60
    # At 80 km/h on 400 m, equilibrium is 11.8 * 80² / 400 = 188.8 mm.
    # Missing 148.8 mm needs 4 * 80 * .1488 = 47.616 m, longer than the 32 m cant ramp.
    assert rail_types.ramp_for(80, 40, 400) == 48


def test_turnout_tangents_and_clearance():
    # A 5:12:13 triangle gives tan(half angle) = 5 / (13 + 12) = 1/5.
    # At R=20 the tangent is 4 m. Half the gauge needs 5 m, plus 2 m clear.
    short = rail_types.Points("short", "Short", n=12 / 5, r=20)
    assert rail_points.sizes(short, gauge=2) == approx((4, 4 + 5 + 2, 11 - 8))
    # At R=100 the two tangents alone take 40 m.
    long = rail_types.Points("long", "Long", n=12 / 5, r=100)
    assert rail_points.sizes(long, gauge=2) == approx((20, 40, 0))
    diamond = rail_types.Points("cross", "Cross", shape="diamond", long=18)
    assert rail_points.sizes(diamond) == (9, 18, 0)


def test_right_half_of_a_wye():
    row = rail_types.Points("fork", "Fork", shape="wye", n=9, r=190)
    # Half angle and twice the radius give the full arc length, negative bend to the right.
    arc = rail_points.branch_pieces(row, -1, share=0.5)[0]
    assert arc == approx((190 * math.atan(1 / 9), -1 / 380, -1 / 380))


def test_turnout_speed_at_a_five_kmh_boundary():
    # 45 km/h is 12.5 m/s. At the limit v² / r = 0.65 m/s².
    radius = 12.5**2 / 0.65
    assert rail_points.branch_speed(radius) == 45
    assert rail_points.branch_speed(radius - 1) == 40


def test_goods_train_braking_and_power_on_a_grade():
    train = rail_pose.Train([], length=200, mass=500, pull=300, power=2000)
    # 500 t costs .015 m/s² plus half the maximum .05 penalty.
    assert rail_drive.braking(train) == approx(0.42 - 0.015 - 0.025)
    # At 20 m/s (72 km/h) power limits pull to 100 kN. Using 80% gives 80/500 m/s².
    # Resistance in per mille: 2 rolling, 1.5552 air, 3 curve, 5 uphill.
    expected = (0.16 - 9.81 * 0.0115552) / 1.06
    assert rail_drive.pulling(train, 20, held=3, climb=0.005) == approx(expected)


def test_unpowered_train_at_half_the_usual_pull():
    train = rail_pose.Train([], length=20, mass=40, sort="coaches")
    # 60% of the coaches' 0.5 m/s² at the usual 80% setting, halved at 40%.
    assert rail_drive.pulling(train, 10, 0, 0, share=0.4) == approx(0.15)


def test_house_bounds_on_a_diagonal_street():
    # Axes (4, 3)/5 and (-3, 4)/5. Start at (1, 7), i.e. (5, 5) in those axes.
    # Add 10 m along the street and 5 m across it.
    outline = np.array([(1, 7), (9, 13), (6, 17), (-2, 11)])
    assert real_shapes.box_of(outline) == approx((0.8, 0.6, 5, 5, 15, 10))


def test_map_margin_on_all_four_corners(monkeypatch):
    # 64 half-metre cells per tile. Half spans 70 and 110 round up to 96 and 128.
    assert real_place.rect_of(140, 220, step=0.5) == (-96, -128, 96, 128)
    # Use a rotated grid so each corner sets a different extreme.
    def rotated(self, x, y):
        return (x + y) / 100000, (x - y) / 100000

    monkeypatch.setattr(geo.Local, "ll", rotated)
    extent = (96 + 30 + 128 + 30) / 100000
    assert real_place.box_of(0, 0, 140, 220, step=0.5, margin=30) == approx(
        (-extent, -extent, extent, extent))


def test_map_warnings_report_decimal_megabytes(monkeypatch):
    monkeypatch.setattr(mapdata, "FILE_MOST", 1_000_000)
    with pytest.raises(mapdata.MapError, match=r"2 MB.*1 MB"):
        mapdata.read(b" " * 2_000_000)
    half = b'{"elements":[]}'.ljust(500_001)
    with pytest.raises(mapdata.MapError, match=r"together.*1 MB"):
        mapdata.read(half, half)


def test_box_short_of_the_pole():
    # 0.01 degree left (over 1100 m). The half diagonal is only 500 m.
    west, south, east, north = geo.box_around(89.99, 0, 800, 600)
    assert west < 0 < east and south < 89.99 < north < 90


def test_box_area_at_sixty_degrees():
    # WGS84 at 60° N, about 55.8 km per degree east and 111.4 km per degree north.
    width, height, area = geo.box_size(10, 59.995, 10.01, 60.005)
    assert width == approx(558, abs=1)
    assert height == approx(1114, abs=1)
    assert area == approx(0.558 * 1.114, abs=0.002)


def test_beach_in_scene_and_at_sea_level():
    beach = coast.Coast(at=(10, 20), width=140, slope=40, along=250, sea=250, land=100, dunes="LOW")
    # Wet 1.7 * 40 = 68 m. The machine stands 45% of 72 m from the dune foot.
    foot = 20 - 0.45 * 72
    assert beach.rect == approx((10 - 125, foot - 75 - 100, 10 + 125, foot + 140 + 250))
    # Water end y = 377.6 rounds up to 12 tiles of 32 m.
    assert beach.outer == approx(384 - foot)
    # Machine height above mean sea level is 3 - 45% of the 2 m fall.
    assert beach.tide_of(-1) == approx(3 - 0.45 * 2 - 1)
