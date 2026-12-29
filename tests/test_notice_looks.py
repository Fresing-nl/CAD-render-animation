"""0994h – hand calculations for wear, finishing, welds, lamps, colours and decals."""

import numpy as np
import pytest

from fresing_render.core import brand, callouts, colours, condition, decal_geometry, finish_layout, lamps, look_adjust, weld_symbols


def test_dirt_band_on_a_short_machine():
    # A half-metre machine fits six times into the 3 m reference height.
    assert condition.dirt_scale(0.5) == 6
    assert condition.dirt_scale(6) == 1
    assert condition.dirt_scale(0.05) == 40  # 60 would exceed the cap


def test_wear_on_the_web_page():
    # Brown = .4 * (.30 + .18 + .34 + .12 + .30) = .496, or 4 eighths.
    # Pale = .30 * .5 = 3 twentieths. Metal left = 1 - .7/2.
    # Gloss lost = .5 + 1.3 * .15 = .695.
    wear = dict(dirt=0.4, dust=0.4, rust=0.4, streak=0.4, grease=0.4, fade=0.5)
    assert condition.average(wear) == pytest.approx((0.5, 0.15, 0.65, 0.695))
    # Fully worn, brown stops at .75 and the gloss loss at 1.
    assert condition.average(dict.fromkeys(wear, 1)) == pytest.approx((0.75, 0.3, 0.475, 1))


def test_half_dirty_material():
    # Halfway to shiny takes .43 to .23. Dirt then covers half with roughness .85.
    assert look_adjust.roughness(0.43, 0.5, 0.5) == pytest.approx((0.23 + 0.85) / 2)
    assert look_adjust.metallic(0.6, 0, 0.5) == pytest.approx(0.3)
    # Half dirt covers 42.5% with linear brown, leaving 57.5% white.
    expected = [0.575 + channel * 0.425 for channel in (0.045, 0.036, 0.027)]
    assert look_adjust.colour((1, 1, 1), 0.5) == pytest.approx(expected)
    assert look_adjust.coat(0.8, 0.3) == 0.8


def test_caption_and_label_sizes_in_pixels():
    size = (2000, 1000)
    caption = finish_layout.caption("Test", size)
    # Centred, with a margin of 1.2% of the width.
    assert (caption.x, caption.margin) == pytest.approx((1000, 24))
    draw = callouts.LabelDraw("A\nB", (10, 10), callouts.Box(100, 100, 120, 80), 1)
    edge, line, text = finish_layout.labels(brand.Finishing(label_px=40), size, [draw])
    # Line width is .28% of the height. Dot sizes are multiples of that width.
    assert (line.width, line.dot, edge.dot) == pytest.approx((2.8, 2.8 * 1.7, 2.8 * 2.6))
    assert text.margin == pytest.approx(0.45 * 40)
    # A tall logo must fit entirely inside 35% of 1002 px = 350.7 px.
    assert finish_layout.end_logo_box(2000, 1002, 100, 200)[3] == 350


def test_seam_lengths_and_closed_weld_spacing():
    # A 50 mm difference exceeds the 10% allowance on 200 mm.
    seams = [weld_symbols.Seam("FILLET", length) for length in (0.2, 0.15)]
    assert not weld_symbols.both_sides(weld_symbols.Weld(number=1, seams=seams))
    # Three pitches round a 450 mm loop give 150 - 50 = 100 mm clear.
    assert weld_symbols.intermittent_text(0.45, 0.05, 0.14, True) == "3 × 50 (100)"
    # Two pitches in 201 mm leave only 0.5 mm each, below the 1 mm minimum.
    assert weld_symbols.intermittent_text(0.201, 0.1, 0.103, True) == ""


def test_indicator_at_half_brightness():
    assert lamps.level_now(0.4, None) == 0.4
    # Halfway from 1.25 to 1.75 Hz. With zero seed instead, 0.535 cycles
    # falls halfway through the 7% fade after the 50% on period.
    assert lamps.rate("INDICATOR", 0.5) == 1.5
    assert lamps.blink("INDICATOR", 0.535 / 1.25, 0) == pytest.approx(0.5)


def test_vertical_strip_lamp():
    lamp = lamps.Lamp("Test", "indicator", (0, 0, 1), w=0.08, h=0.32)
    # Radius is half the width. The straight section runs vertically
    # for 320 - 80 = 240 mm. Bowl depth is 55% of the width.
    assert (lamp.radius, lamp.strip, lamp.depth) == pytest.approx((0.04, -0.12, 0.044))


def test_neutral_lab_lightness_and_distance():
    # Neutral colours have a* and b* near zero (rounded XYZ coefficients).
    # Black and reference white are 100 lightness units apart.
    assert colours._lab("#FFFFFF") == pytest.approx((100, 0, 0), abs=0.02)
    assert colours.delta_e("#FFFFFF", "#000000") == pytest.approx(100, abs=0.01)
    # At 8/255 both sRGB and Lab are in their linear regions.
    lightness = 116 * 7.787 * (8 / 255 / 12.92)
    assert colours._lab("#080808") == pytest.approx((lightness, 0, 0), abs=0.01)


def test_colour_blind_preview_of_primary_colours():
    # A pure primary picks one matrix column. Negative light clips to black.
    # Protanopia red gives .152286 red and -.003882 blue.
    red = round(255 * (1.055 * 0.152286 ** (1 / 2.4) - 0.055))
    preview = colours.rgb(colours.cvd("#FF0000", "protanopia"))
    assert (preview[0], preview[2]) == (red, 0)
    # Green contributes -.048116 to blue.
    assert colours.rgb(colours.cvd("#00FF00", "protanopia"))[2] == 0
    # Blue contributes -.204868 or -.227968 to red.
    for kind in ("protanopia", "deuteranopia"):
        assert colours.rgb(colours.cvd("#0000FF", kind))[0] == 0


def test_decal_ignores_an_up_hint_almost_normal_to_the_face():
    # Only 1/sqrt(101) of the hint lies in the face, below 15%.
    _, up = decal_geometry.upright_axes((0, 0, 1), (1, 0, 10), (0, 1, 0))
    np.testing.assert_allclose(up, [0, 1, 0])
    # A half turn takes both coordinates to their negatives.
    np.testing.assert_allclose(decal_geometry.rotate2([1, 2], np.pi), [-1, -2])


def test_decal_on_an_offset_cylinder():
    # Radius 2 about the vertical through (3, 4). From +X to +Y is
    # a quarter circumference, and the second point is 1 m higher.
    cylinder = dict(centre=np.array([3, 4, 0]), axis=np.array([0, 0, 1]))
    frame = decal_geometry.frame((5, 4, 1), (1, 0, 0), (0, 0, 1), cylinder)
    xy, _ = decal_geometry.chart([[3, 6, 2]], frame)
    np.testing.assert_allclose(xy, [[np.pi, 1]])


@pytest.mark.parametrize("transpose", [False, True])
def test_decal_shrinks_for_a_notch_a_quarter_along_the_edge(transpose):
    # A 4 m square with a notch from x=.8 to 1.2, .1 m deep.
    # Swap axes to put the same notch on the left edge.
    triangles = []
    for left, right, bottom in [(0, 0.8, 0), (0.8, 1.2, 0.1), (1.2, 4, 0)]:
        a, b = (left, bottom, 0), (right, bottom, 0)
        c, d = (right, 4, 0), (left, 4, 0)
        triangles.extend([(a, b, c), (a, c, d)])
    points = np.array(triangles)
    if transpose:
        points = points[:, ::-1, :][:, :, [1, 0, 2]]
    normal = (0, 0, 1)
    frame = decal_geometry.frame((0, 0, 0), normal, (0, 1, 0))
    normals = np.broadcast_to(normal, points.shape)
    _, width, height = decal_geometry.fit_to_face(points, normals, frame, margin=1)
    # A 5% reduction leaves exactly .1 m on each side.
    assert (width, height) == pytest.approx((3.8, 3.8))
