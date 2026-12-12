"""Task 0549a (prep prototype): one place for the app's colours – Dark exactly as today, Light reads."""
import random

import pytest

from fresing_render.core import colours as C
from fresing_render.core import ui_colours as U

GROUNDS = {"dark": U.DARK, "light": U.LIGHT, "mid": U.MID, "light 3D view": U.LIGHT_VIEW}


def _colours():
    rnd = random.Random(549)
    return [h for _k, _t, h, _tip in C.PRESETS] + [C.hexc([rnd.randrange(256) for _ in range(3)]) for _ in range(60)]


@pytest.mark.parametrize("c", _colours())
def test_dark_is_todays_numbers(c):
    assert U.shades(c, U.DARK) == C.shades(c)


def test_dark_palette_keeps_todays_constants():
    p = U.palette(U.DARK)
    assert p.ink == (225, 225, 225, 255) and p.mark == "reversed" and p.under is None
    assert p.tick == (0.36, 0.74, 0.22) and p.dim == (0.102, 0.125, 0.153)
    assert p.meaning == C.MEANING
    own = U.Box(*[(0.1, 0.2, 0.3, 1.0)] * 6)
    assert p.box(own) is own                                  # an own box keeps its constants in Dark


@pytest.mark.parametrize("name", ["dark", "light", "light 3D view"])
@pytest.mark.parametrize("key", [k for k, *_ in C.PRESETS])
def test_every_preset_reads(name, key):
    g = GROUNDS[name]
    assert U.problems(U.palette(g, C.BY_KEY[key][1])) == []


@pytest.mark.parametrize("c", _colours())
def test_any_colour_reads_on_light(c):
    s = U.shades(c, U.LIGHT)
    assert C.contrast(s.line, U.LIGHT.panel) >= 3.0 and C.contrast(s.line, U.LIGHT.row) >= 3.0
    assert C.contrast(s.icon, U.LIGHT.button) >= 3.0
    assert all(C.is_safe(getattr(s, n)) for n in ("base", "fill", "line", "rider", "icon"))


def test_light_keeps_the_hue():
    import colorsys
    for _k, _t, h, _tip in C.PRESETS:
        a = colorsys.rgb_to_hls(*C.floats(h))[0]
        b = colorsys.rgb_to_hls(*C.floats(U.shades(h, U.LIGHT).line))[0]
        assert min(abs(a - b), 1 - abs(a - b)) < 0.03


def test_light_ground_choices():
    p = U.palette(U.LIGHT)
    assert p.mark == "colour" and p.ink[:3] == (26, 26, 26) and p.under is None   # Blender Light's 3D view is mid grey
    assert U.palette(U.LIGHT_VIEW).under == U.UNDER                              # an own light 3D view: under-lines
    assert p.dim == U.DIM_LIGHT


def test_the_check_finds_a_poor_mode():
    poor = U.Ground(panel="#7A7A7A", text="#E6E6E6", button="#808080")           # white text on mid grey
    assert U.problems(U.palette(poor))


def test_meaning_colours_on_a_light_panel_are_the_studys():
    want = {"clash red": "#C00900", "warning amber": "#845203", "error red": "#BD1918", "picking magenta": "#B3008B",
            "measuring blue": "#006585", "joint arrow yellow": "#765900"}
    got = U.palette(U.LIGHT).meaning
    for name, c in want.items():
        assert C.same(got[name], c), (name, got[name], c)


def test_the_row_is_side_looks():
    assert U.DARK.row == C.ROW_DARK


def test_sheet_fades_and_text_on_the_time_line():
    today = (0.23, 0.24, 0.25, 0.68)
    assert U.sheet(U.DARK, today) is today
    light = U.sheet(U.LIGHT, today)
    assert light[3] == 0.68 and C.same(C.hexc(C.rgb(light[:3])), U.LIGHT.view3d)
    white = (1.0, 1.0, 1.0, 0.95)
    assert U.on_ground_text(U.DARK, white) is white and U.on_ground_text(U.LIGHT, white) is white   # #6B6B6B: 5.4
    assert U.on_ground_text(U.Ground(timeline="#C8C8C8"), white)[:3] == (0.0, 0.0, 0.0)
