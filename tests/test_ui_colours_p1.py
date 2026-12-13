"""Task 0549a2: the own boxes (hub_progress, place_popups), the Set-up tick and the lesson's dim sheet ask ui_colours."""

import pytest

bpy = pytest.importorskip("bpy")

from fresing_render.blender import highlight, hub_progress, place_popups, ui_colours, ui_setup  # noqa: E402
from fresing_render.core import colours as C  # noqa: E402
from fresing_render.core import ui_colours as U  # noqa: E402


def use(monkeypatch, ground):
    monkeypatch.setattr(ui_colours, "palette", lambda: U.palette(ground))


@pytest.mark.parametrize("mod", [hub_progress, place_popups])
def test_dark_box_is_todays_constants(monkeypatch, mod):
    use(monkeypatch, U.DARK)
    b = mod._box()
    assert b.bg is mod.BG and b.edge is mod.EDGE and b.text is mod.TEXT
    assert b.grey is mod.GREY and b.btn is mod.BTN and b.btn_hover is mod.BTN_HOVER


@pytest.mark.parametrize("mod", [hub_progress, place_popups])
def test_light_box_reads(monkeypatch, mod):
    use(monkeypatch, U.LIGHT)
    b = mod._box()
    bg = C.hexc(C.rgb(b.bg[:3]))
    assert C.contrast(C.hexc(C.rgb(b.text[:3])), bg) >= 4.5
    assert C.contrast(C.hexc(C.rgb(b.grey[:3])), bg) >= 4.5
    assert b.bg[3] == mod.BG[3]


@pytest.mark.parametrize("mod", [hub_progress, place_popups])
def test_box_without_a_theme_is_todays_constants(monkeypatch, mod):
    def boom():
        raise RuntimeError("no theme")
    monkeypatch.setattr(ui_colours, "palette", boom)
    b = mod._box()
    assert b.bg is mod.BG and b.text is mod.TEXT


def test_tick_colour(monkeypatch):
    use(monkeypatch, U.DARK)
    assert ui_setup._tick_colour() is U.TICK_DARK or ui_setup._tick_colour() == ui_setup.GREEN
    use(monkeypatch, U.LIGHT)
    t = ui_setup._tick_colour()
    assert C.contrast(C.hexc(C.rgb(t)), U.LIGHT.panel) >= 3.0


def test_tick_pixels_follow_the_colour():
    dark = ui_setup._tick_pixels(8)
    other = ui_setup._tick_pixels(8, (0.1, 0.3, 0.1))
    assert dark != other
    assert dark == ui_setup._tick_pixels(8, ui_setup.GREEN)


def test_dim_sheet_colour(monkeypatch):
    use(monkeypatch, U.DARK)
    assert tuple(highlight._dim_rgb()) == tuple(highlight.CHARCOAL)
    use(monkeypatch, U.LIGHT)
    assert highlight._dim_rgb() == U.DIM_LIGHT
