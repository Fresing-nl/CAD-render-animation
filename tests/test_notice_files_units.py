"""0994f – typed and stored units, old file defaults and printed plate dimensions."""

import math

import pytest

from fresing_render.core import outputs, print_plate, units

# One pound-force in newtons, one foot in metres.
LBF = 0.45359237 * 9.80665
FOOT = 12 * 0.0254


@pytest.mark.parametrize("kind,text,expected", [
    ("moment", "2 kN m", 2000),
    ("moment", "2 t m", 2000 * 9.80665),
    ("moment", "2 lbf ft", 2 * LBF * FOOT),
    ("moment", "2 kip ft", 2000 * LBF * FOOT),
    ("pressure", "2 t/m2", 2000 * 9.80665),
    ("pressure", "2 ksf", 2000 * LBF / FOOT**2),
    ("pressure", "2 bar", 200000),
    ("size", "250 microns", 250 / 10**6),
    ("distance", "250 mm", 0.25),
    ("volume", "125 mm3", 0.005**3),
    ("speed", "250 mm/s", 0.25),
    ("speed", "36 km/h", 36000 / 3600),
    ("speed", "120 ft/min", 2 * FOOT),
    ("sea_speed", "36 km/h", 36000 / 3600),
    ("sea_speed", "2 mph", 2 * 5280 * FOOT / 3600),
    ("feed", "600 mm/min", 0.6 / 60),
    ("feed", "120 m/min", 2),
    ("turning", "30 rpm", math.pi),
    ("turning", "90 deg/s", math.pi / 2),
])
def test_typed_value_in_si(kind, text, expected):
    assert units.read(text, kind, choice=units.METRIC_CHOICE) == pytest.approx(expected)


@pytest.mark.parametrize("kind,text,stored,expected", [
    ("distance", "250 m", "km", 0.25),
    ("force", "2 t", "kN", 2 * 9.80665),
    ("speed", "2 m/s", "mm/s", 2000),
    ("speed", "2 m/s", "m/min", 120),
    ("sea_speed", "2 m/s", "kn", 7200 / 1852),
    ("turning", "180 deg/s", "rpm", 30),
    ("turning", "30 rpm", "°/s", 180),
    ("angle", "1 rad", "deg", 180 / math.pi),
    ("angle", "1 rad", "°", 180 / math.pi),
    ("volume", "2 m3", "l", 2000),
    ("volume", "2 l", "cm³", 2000),
])
def test_value_written_to_a_non_si_setting(kind, text, stored, expected):
    assert units.read(text, kind, stored=stored, choice=units.METRIC_CHOICE) == pytest.approx(expected)


def test_power_display():
    assert units.show_fixed(1.5, "power", stored="MW", choice=units.METRIC_CHOICE) == "1500 kW"


def test_old_file_uses_the_supplied_default():
    assert outputs.judge(None, reads=3, default=3) == outputs.SAME
    assert outputs.judge(1, reads=3, default=3) == outputs.OLDER


def plate(texts=(), logo=None, trench=None, wall=1.2, height=5):
    notes = []
    (_, solid), = print_plate.base_plate((10, 20), (110, 80), {"letter": height}, texts, logo,
                                        wall, [], trench, notes)
    return solid, notes


def test_print_margin_and_floor_under_a_trench():
    # 8 mm border, three 1.2 mm walls high.
    solid, _ = plate()
    assert solid.bounding_box() == pytest.approx((2, 12, -3.6, 118, 88, 0))
    # Trench extends the footprint at both ends. Two walls remain below its 4 mm cut.
    solid, _ = plate(trench=((-5, 40), (120, 50), 4))
    assert solid.bounding_box() == pytest.approx((-13, 12, -6.4, 128, 88, 0))
    assert solid.volume() == pytest.approx(141 * 76 * 6.4 - 125 * 10 * 4)


def test_plate_reserves_a_strip_for_a_logo():
    solid, _ = plate(logo=[[True] * 8 for _ in range(8)])
    # At letter height 5, logo space adds 2.4 × 5 + 3 = 15 mm at the front.
    assert solid.bounding_box()[1] == pytest.approx(12 - 15)


def test_second_line_is_too_thin_but_first_is_printable():
    glyph = ([(0, 0), (1, 0), (1, 1), (0, 1)], [(0, 1, 2), (0, 2, 3)])
    solid, notes = plate([glyph, glyph], wall=1)
    # Subtitle height 62% of 5 = 3.1. Strokes 0.6 and 0.372 straddle half a wall.
    assert solid.bounding_box()[1] == pytest.approx(12 - 4 - 1.45 * (5 + 3.1))
    warning, = notes
    assert warning[0] == "thin" and "line 2" in warning[2] and "3.1 mm" in warning[2]
    # Below 2 mm the line is omitted entirely.
    solid, notes = plate([glyph], height=1.5)
    assert solid.bounding_box()[1] == pytest.approx(12)
    assert "no room for line 1" in notes[0][2]
