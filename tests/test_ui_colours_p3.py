"""Task 0549a P3: the time line's step bars, the "Rest faded" sheet and the gear canvas ask ui_colours."""
from fresing_render.blender import anim_bars as AB
from fresing_render.blender import gear_nodes as GN
from fresing_render.core import colours as C
from fresing_render.core import part_show as PS
from fresing_render.core import ui_colours as U


def _hex(c):
    return C.hexc(C.rgb(c[:3]))


def test_dark_is_todays_values():
    k = AB.ink(U.DARK)
    assert k["name"] is AB.INK_NAME and k["handle"] is AB.INK_HANDLE and k["end"] is AB.INK_END
    assert k["outline"] is AB.INK_OUTLINE and k["hint"] is AB.INK_HINT
    assert U.sheet(U.DARK, PS.SHEET) is PS.SHEET
    assert GN.warn_inks((0.2, 0.2, 0.2)) == (GN.AMBER, GN.RED)
    assert GN.warn_inks((0.2, 0.2, 0.2))[0] is GN.AMBER
    assert U.box(U.DARK, GN.dark_box(GN.TIP_BG, GN.TIP_TEXT)).bg is GN.TIP_BG


def test_light_time_line_text_reads():
    k = AB.ink(U.LIGHT)
    for name in ("name", "hint"):
        assert C.contrast(_hex(k[name]), U.LIGHT.timeline) >= 4.5
        assert k[name][3] == getattr(AB, "INK_" + name.upper())[3]


def test_light_sheet_is_the_views_grey_with_todays_alpha():
    s = U.sheet(U.LIGHT, PS.SHEET)
    assert s[3] == PS.SHEET[3]
    assert _hex(s) == U.LIGHT.view3d or abs(C.contrast(_hex(s), U.LIGHT.view3d) - 1) < 0.02


def test_light_node_body_warnings_read_3_to_1():
    body = (0.78, 0.78, 0.78)
    amber, red = GN.warn_inks(body)
    for c in (amber, red):
        assert C.contrast(_hex(c), _hex(body)) >= 3.0


def test_light_tip_boxes_text_reads():
    for bg, tx in ((GN.TIP_BG, GN.TIP_TEXT), (GN.MSG_BG, GN.MSG_OK)):
        b = U.box(U.LIGHT, GN.dark_box(bg, tx), 0.95)
        assert C.contrast(_hex(b.text), _hex(b.bg)) >= 4.5
