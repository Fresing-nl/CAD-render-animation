"""Task 0477a: the app colour and the highlight colour – shades, contrast, the marker guards, presets (no Blender)."""

import pytest

from fresing_render.core import colours as C
from fresing_render.core import make_icons


def test_the_presets_are_the_owners_four_with_fresing_green_first():
    assert [k for k, *_ in C.PRESETS] == ["green", "blue", "violet", "blender"]
    assert C.PRESETS[0][2] == C.DEFAULT == "#479B29"
    assert C.BY_KEY["blue"][1] == "#3D8BEB" and C.BY_KEY["violet"][1] == "#8E6FD1"
    assert C.BY_KEY["blender"][1] == "#4772B3"                    # Blender's own accent


@pytest.mark.parametrize("key", [k for k, *_ in C.PRESETS])
def test_every_preset_reads_on_the_dark_panel_and_under_white_text(key):
    s = C.shades(C.BY_KEY[key][1])
    assert C.contrast(s.fill, C.WHITE) >= 4.5                    # white text on a main button
    assert C.contrast(s.line, C.ROW_DARK) >= 6.0                 # arrows / lines on the darker rows
    assert C.contrast(s.icon, C.PANEL) >= 4.5                    # Make's icon detail on the panel
    assert C.luminance(s.rider) > C.luminance(s.base)            # the riders' shade is lighter
    assert not C.warnings(C.BY_KEY[key][1])                      # none looks like a meaning colour
    for name in ("base", "fill", "line", "rider", "icon"):
        assert C.is_safe(getattr(s, name)), (key, name)


def test_the_study_numbers_of_fresing_green():
    s = C.shades("#479B29")
    assert s.fill == "#3C8323" and s.line == "#91C37F"           # study 0477's table
    assert C.shades("#4772B3").fill == "#4772B3"                 # Blender blue needs no darker shade


@pytest.mark.parametrize("colour", ["#000000", "#FFFFFF", "#101010", "#F0F0F0", "#FFFF00", "#00FFFF", "#FF00FF",
                                    "#1E9C9F", "#202060", "#E69F00", "#7F7F7F"])
def test_any_colour_gives_shades_that_read(colour):
    s = C.shades(colour)
    assert C.contrast(s.fill, C.WHITE) >= 4.5                    # measured after the nudge off the markers
    assert C.contrast(s.line, C.ROW_DARK) >= 6.0
    for name in ("base", "fill", "line", "rider", "icon"):
        assert C.is_safe(getattr(s, name)), (colour, name)


def test_a_colour_equal_to_a_marker_is_nudged_off_it():
    for name, m in C.MARKERS.items():
        h = C.hexc(m)
        assert C.near_marker(h) == name
        out = C.safe(h)
        assert C.is_safe(out), (name, out)
        assert max(abs(a - b) for a, b in zip(C.rgb(out), m)) <= 64      # the same colour family, not another colour


def test_a_teal_like_the_greyed_header_marker_is_nudged():
    assert C.greyed_like("#1E9C9F")                              # study 0477: taken for the cyan header marker
    assert C.is_safe(C.safe("#1E9C9F"))
    assert C.is_safe(C.shades("#1E9C9F").base)


def test_meaning_colours_give_a_red_line_and_colour_blindness_a_grey_note():
    assert any("error red" in w for w in C.warnings("#D93A2B"))
    assert any("clash red" in w for w in C.warnings("#FF1408"))
    assert not C.warnings("#3D8BEB")
    assert any("colour blindness" in n for n in C.notes("#479B29"))      # Fresing Green near clash red (study)
    assert not any("colour blindness" in n for n in C.notes("#3D8BEB"))  # Blue: the colour-blind safe one
    assert any("Dark on the dark panel" in n for n in C.notes("#202060"))


def test_colour_values_both_ways():
    assert C.rgb("#479b29") == (71, 155, 41) and C.hexc((71, 155, 41)) == "#479B29"
    assert C.hexc(C.rgb(C.floats("#479B29"))) == "#479B29"
    assert C.same((0.278, 0.608, 0.161), "#479B29")
    with pytest.raises(ValueError):
        C.rgb("green")
    assert C.preset_of("#3d8beb") == "blue" and C.preset_of("#123456") == ""
    assert C.title_of("#479B29") == "Fresing Green" and C.title_of("#123456") == "Own colour #123456"


def test_a_set_up_files_colour_as_hex_or_list():
    assert C.company({"app_colour": "#3D8BEB"}, "app_colour") == C.floats("#3D8BEB")
    assert C.company({"app_colour": [0.1, 0.2, 0.3]}, "app_colour") == C.floats((0.1, 0.2, 0.3))
    assert C.company({"app_colour": "blue"}, "app_colour") is None
    assert C.company({}, "app_colour") is None and C.company(None, "x") is None


def test_make_icons_take_the_accent_as_an_argument():
    coords, cols = make_icons.icon("still")
    assert bytes(make_icons.ACCENT) in cols
    _c2, cols2 = make_icons.icon("still", accent=(10, 20, 30))
    assert bytes(make_icons.ACCENT) not in cols2 and bytes((10, 20, 30, 255)) in cols2
    assert len(cols2) == len(cols)
    for key in make_icons.KEYS:                                  # every icon has its coloured detail
        assert bytes((10, 20, 30, 255)) in make_icons.icon(key, accent=(10, 20, 30))[1]


def _greyed_marker(v):
    """``highlight.find_marks``' own greyed test on one pixel (two channels within 6, 40 above the third)."""
    for m in ((255, 0, 255), (255, 255, 0), (0, 255, 255)):
        hi = [i for i in range(3) if m[i] == 255]
        lo = m.index(0)
        if abs(v[hi[0]] - v[hi[1]]) <= 6 and min(v[hi[0]], v[hi[1]]) - v[lo] >= 40:
            return True
    return False


@pytest.mark.parametrize("colour", [k[2] for k in C.PRESETS] + ["#FF00FF", "#1E9C9F", "#00FFFF", "#FFFF00",
                                                                 "#CC00D4", "#187F89", "#E0E0F0", "#40C0C8"])
def test_no_blend_of_a_shade_with_the_grey_panel_looks_like_a_greyed_marker(colour):
    # task 0477a's real-app marker check: the edges of a magenta / teal row (blends with the panel's grey and white
    # text) were taken for the greyed button / header marker
    s = C.shades(colour)
    for name in ("base", "fill", "line", "rider", "icon"):
        v = C.rgb(getattr(s, name))
        for g in range(0, 256, 17):
            for k in range(0, 21):
                t = k / 20
                px = tuple(round(a * (1 - t) + g * t) for a in v)
                assert not _greyed_marker(px), (colour, name, g, t, px)
