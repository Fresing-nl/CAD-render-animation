"""Task 0481a: the side panel's look – step bars, function rows, the open function's frame, the fold rows, one function
open at a time, the safe way back. Pure Python first (core/side_look.py), then the Blender side (bpy module)."""
import numpy as np
import pytest

from fresing_render.core import colours
from fresing_render.core import side_look as L

DARK = (48, 48, 48)                  # Blender Dark's side panel (#303030)
LIGHT = (235, 235, 235)              # Blender Light's (regions.sidebars.back, measured in 5.2.3: #EBEBEB)
MID = (128, 128, 128)


# ---------------------------------------------------------------------------
# the markers
# ---------------------------------------------------------------------------

def test_markers_stay_apart_from_every_colour_the_app_draws():
    others = dict(colours.MARKERS)
    for key, _t, h, _tip in colours.PRESETS:
        s = colours.shades(h)
        for f in ("base", "fill", "line", "rider", "icon"):
            others[f"{key}.{f}"] = colours.rgb(getattr(s, f))
    assert L.marker_clashes(others) == []


def test_every_side_marker_is_in_the_colour_list():
    """colours.safe() nudges the app colour off every marker it knows: ours must be among them."""
    known = {tuple(v) for v in colours.MARKERS.values()}
    assert all(tuple(m) in known for m in L.MARKS.values())


def test_a_shade_never_lands_on_a_marker():
    for h in ("#FF0080", "#0080FF", "#8000FF", "#80FF00", "#FF8000", "#00FF80"):
        s = colours.shades(h)
        for f in ("base", "fill", "line", "rider", "icon"):
            c = colours.rgb(getattr(s, f))
            for m in L.MARKS.values():
                assert max(abs(c[i] - m[i]) for i in range(3)) > 2 * L.TOL, (h, f, m)


# ---------------------------------------------------------------------------
# the colours: amounts relative to the theme's ground (Lead's addition, 6 Dec)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("ground", [DARK, LIGHT, MID, (0, 0, 0), (255, 255, 255)])
def test_the_rows_differ_from_the_ground(ground):
    lk = L.look(ground)
    assert lk.bar != 0 and lk.row != 0 and lk.bar != lk.row
    bar = tuple(min(255, max(0, v + lk.bar)) for v in ground)
    row = tuple(min(255, max(0, v + lk.row)) for v in ground)
    assert bar != tuple(ground) and row != tuple(ground) and bar != row
    assert max(abs(a - b) for a, b in zip(lk.frame, ground)) >= L.FRAME_STEP - 1
    assert max(abs(a - b) for a, b in zip(lk.dash, ground)) >= L.FRAME_STEP


def test_dark_ground_gives_the_owners_picks():
    lk = L.look(DARK)
    assert lk.bar == L.LIGHTER and lk.row == -L.DARKER                  # lighter bars, darker function rows
    assert lk.frame == (87, 87, 87) and lk.dash == (133, 133, 133)
    assert L.look((48 / 255, 48 / 255, 48 / 255, 0.0)) == lk           # Blender's floats, alpha left out


def test_blender_light_ground():
    lk = L.look(LIGHT)
    assert lk.bar == L.LIGHTER and lk.row == -L.DARKER                 # still room above it: lighter bars
    assert L.look((250, 250, 250)).bar == -L.LIGHTER                   # no room above 255: the bar goes darker
    assert lk.bar != lk.row
    assert all(f < g for f, g in zip(lk.frame, LIGHT))                 # frame and dashes darker on a light ground
    assert all(d < g for d, g in zip(lk.dash, LIGHT))


def test_mid_grey_ground():
    lk = L.look(MID)
    assert lk.bar == L.LIGHTER and lk.row == -L.DARKER
    assert lk.frame != MID and lk.dash != MID and lk.frame != lk.dash


# ---------------------------------------------------------------------------
# finding the markers and planning the drawing (synthetic panels)
# ---------------------------------------------------------------------------

def _panel(h=400, w=260, ground=DARK):
    px = np.zeros((h, w, 4), np.uint8)
    px[:, :, :3] = ground
    px[:, :, 3] = 255
    return px


def _mark(px, kind, x, y, w=4, h=12):
    px[y:y + h, x:x + w, :3] = L.MARKS[kind]


def test_find_all_finds_each_marker_top_first():
    px = _panel()
    _mark(px, "step", 10, 360)
    _mark(px, "fn", 20, 320)
    _mark(px, "fn", 20, 280)
    _mark(px, "fold", 30, 240)
    _mark(px, "end", 30, 200, h=4)
    found = L.find_all(px)
    assert len(found["step"]) == 1 and len(found["fold"]) == 1 and len(found["end"]) == 1
    assert [m[1] for m in found["fn"]] == [320, 280]                    # top of the screen first (y up)
    assert L.count(found) == 5
    assert L.left_over(px) > 0


def test_nothing_found_on_a_plain_panel_or_on_the_app_colour():
    px = _panel()
    px[100:120, 10:200, :3] = colours.rgb(colours.shades("#479B29").line)
    px[150:170, 10:200, :3] = (255, 255, 255)
    assert L.count(L.find_all(px)) == 0
    assert L.left_over(px) == 0


def test_plan_bars_rows_and_covers():
    px = _panel()
    _mark(px, "step", 10, 360)
    _mark(px, "fn", 20, 320)
    found = L.find_all(px)
    rects, rows = L.plan(px, found, 260, 1.0, L.look(DARK))
    kinds = [r.kind for r in rects]
    assert kinds.count("bar") == 1 and kinds.count("row") == 1 and kinds.count("cover") == 2
    assert kinds.count("edge") == 1 and "line" not in kinds and "dash" not in kinds
    bar = next(r for r in rects if r.kind == "bar")
    assert bar.blend == "ADD" and bar.x1 == 260 - L.RIGHT_UI           # stops before the scroll bar
    assert next(r for r in rects if r.kind == "row").blend == "SUB"
    edge = next(r for r in rects if r.kind == "edge")
    assert edge.rgba[:3] == pytest.approx(tuple(v / 255 for v in (145, 195, 127)))
    assert [r.kind for r in rows] == ["step", "fn"]
    assert kinds.index("cover") > kinds.index("row") < kinds.index("edge")   # rows, then covers, then lines


def test_plan_on_a_white_ground_darkens_the_bar():
    px = _panel(ground=(250, 250, 250))
    _mark(px, "step", 10, 360)
    rects, _rows = L.plan(px, L.find_all(px), 260, 1.0, L.look((250, 250, 250)))
    assert next(r for r in rects if r.kind == "bar").blend == "SUB"


def _framed(px, lk, x0, top, bottom, x1=240):
    """An open function's frame: its outline in the frame colour, from ``top`` down to ``bottom``."""
    px[bottom:top + 1, x0, :3] = lk.frame
    px[bottom:top + 1, x1, :3] = lk.frame
    px[top, x0:x1 + 1, :3] = lk.frame
    px[bottom, x0:x1 + 1, :3] = lk.frame


def test_an_open_function_gets_its_green_line_down_the_frame():
    lk = L.look(DARK)
    px = _panel()
    _framed(px, lk, 12, 340, 150)
    _mark(px, "fn", 22, 324)
    rects, rows = L.plan(px, L.find_all(px), 260, 1.0, lk)
    assert "row" not in [r.kind for r in rects]                          # an open function: framed, not shaded
    line = next(r for r in rects if r.kind == "line")
    assert line.x0 == 12 and line.y0 == 150 + 3                          # down the frame's left edge to its bottom
    assert rows[0].delta == 0


def test_a_fold_dash_stops_at_its_end_marker():
    lk = L.look(DARK)
    px = _panel()
    _mark(px, "fold", 30, 300)
    _mark(px, "end", 30, 220, h=4)
    rects, _ = L.plan(px, L.find_all(px), 260, 1.0, lk)
    dashes = [r for r in rects if r.kind == "dash"]
    assert dashes and min(r.y0 for r in dashes) >= 223 + 2
    assert max(r.y1 for r in dashes) <= 300


def test_a_fold_dash_never_runs_past_the_next_function():
    lk = L.look(DARK)
    px = _panel()
    _mark(px, "fold", 30, 300)                                         # no end found (scrolled away)
    _mark(px, "fn", 20, 200)
    rects, _ = L.plan(px, L.find_all(px), 260, 1.0, lk)
    dashes = [r for r in rects if r.kind == "dash"]
    assert dashes and min(r.y0 for r in dashes) >= 211 + 6


def test_nested_folds_pair_with_their_own_ends():
    found = {k: [] for k in L.MARKS}
    found["fold"] = [(30, 300, 33, 311), (40, 260, 43, 271)]
    found["end"] = [(40, 230, 43, 233), (30, 200, 33, 203)]
    pairs = dict((f[1], e[1] if e else None) for f, e in L._pair_folds(found))
    assert pairs == {260: 230, 300: 200}


def test_function_with_sub_functions_draws_its_line_to_the_next_row():
    lk = L.look(DARK)
    px = _panel()
    _framed(px, lk, 12, 340, 300)
    _mark(px, "fnk", 22, 324)
    _mark(px, "fn", 22, 200)
    rects, _ = L.plan(px, L.find_all(px), 260, 1.0, lk)
    line = next(r for r in rects if r.kind == "line")
    assert line.y0 > 211 and line.y0 < 300                             # past its frame, down to the next function


def test_frame_of_misses_a_closed_function():
    px = _panel()
    assert L.frame_of(px, 22, 330, L.look(DARK).frame) is None


def test_scale_makes_everything_bigger():
    lk = L.look(DARK)
    px = _panel(w=400)
    _mark(px, "step", 15, 360, w=6, h=18)
    a, _ = L.plan(px, L.find_all(px), 400, 1.0, lk)
    b, _ = L.plan(px, L.find_all(px), 400, 1.5, lk)
    ha = next(r for r in a if r.kind == "bar")
    hb = next(r for r in b if r.kind == "bar")
    assert (hb.y1 - hb.y0) > (ha.y1 - ha.y0)


# ---------------------------------------------------------------------------
# one function open at a time, the state's room
# ---------------------------------------------------------------------------

PARENT = {"S4": "", "J": "S4", "C": "S4", "P": "S4", "Jx": "J", "S5": "", "Cam": "S5"}


def test_one_open_folds_the_other_functions_of_the_step():
    assert sorted(L.one_open("C", PARENT, 1)) == ["J", "P"]
    assert L.one_open("Jx", PARENT, 2) == []                           # a sub-function: the others keep their fold
    assert L.one_open("S4", PARENT, 0) == []                           # a step: the other steps stay
    assert L.one_open("Cam", PARENT, 1) == []                          # alone in its step


def test_title_room():
    assert L.title_room(292, 1.0, 120, boxed=False) > L.title_room(292, 1.0, 120, boxed=True)
    assert L.title_room(292, 1.0, 120, False) > L.title_room(292, 1.0, 160, False)


# ---------------------------------------------------------------------------
# the Blender side
# ---------------------------------------------------------------------------

def _bpy():
    return pytest.importorskip("bpy")


@pytest.fixture(scope="module")
def addon():
    _bpy()
    import addon_utils

    import fresing_render
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def _fns(step):
    from fresing_render.blender import panels
    return [n for n, p in panels.PARENT.items() if p == step and panels.role(n) == "fn"]


def test_opening_a_function_folds_its_siblings(addon, monkeypatch):
    from fresing_render.blender import panels, side_look
    monkeypatch.setattr(side_look, "one_open", lambda: True)
    a, b = _fns("FRESING_PT_motion")[:2]
    panels.OPEN.clear()
    panels.set_open("FRESING_PT_motion")
    panels.set_open(a)
    panels.set_open(b)
    assert b in panels.OPEN and a not in panels.OPEN and "FRESING_PT_motion" in panels.OPEN


def test_with_the_setting_off_functions_stay_open(addon, monkeypatch):
    from fresing_render.blender import panels, side_look
    monkeypatch.setattr(side_look, "one_open", lambda: False)
    a, b = _fns("FRESING_PT_motion")[:2]
    panels.OPEN.clear()
    panels.set_open(a)
    panels.set_open(b)
    assert {a, b} <= panels.OPEN


def test_the_setting_is_on_by_default(addon):
    from fresing_render.blender import prefs
    p = prefs.get()
    if p is None:
        pytest.skip("no preferences in Blender as a module")
    assert p.side_one_open is True and p.side_lines is True


def test_roles_of_the_panels(addon):
    from fresing_render.blender import panels
    assert panels.role("FRESING_PT_motion") == "step"
    assert panels.role("FRESING_PT_cylinders") == "fn"
    assert panels.role("FRESING_PT_cnc_rotary") == "sub"
    assert panels.has_kids("FRESING_PT_cnc") and not panels.has_kids("FRESING_PT_cylinders")


def test_a_folds_state_is_kept_and_saved(addon):
    from fresing_render.blender import panels, ui
    ui.FOLDS.clear()
    assert ui.fold_is_open("fr_cylinder_setup", closed=True) is False
    assert ui.fold_is_open("fr_x", closed=False) is True
    ui.fold_set("fr_cylinder_setup", True)
    ui.fold_set("fr_x", False)
    panels.OPEN.clear()
    panels.OPEN.add("FRESING_PT_motion")
    text = panels.saved_text()
    assert "fold:fr_cylinder_setup=1" in text and "fold:fr_x=0" in text
    ui.FOLDS.clear()
    panels.OPEN.clear()
    panels.restore(text)
    assert ui.FOLDS == {"fr_cylinder_setup": True, "fr_x": False} and panels.OPEN == {"FRESING_PT_motion"}


def test_the_fold_toggle_flips_the_fold(addon):
    import bpy

    from fresing_render.blender import ui
    ui.FOLDS.clear()
    bpy.ops.fresing.fold_toggle(key="fr_cylinder_setup")
    assert ui.FOLDS["fr_cylinder_setup"] is True
    bpy.ops.fresing.fold_toggle(key="fr_cylinder_setup")
    assert ui.FOLDS["fr_cylinder_setup"] is False
    assert bpy.ops.fresing.fold_toggle.get_rna_type().description.startswith("Opens or closes")


def test_markers_stay_apart_from_the_lessons(addon):
    from fresing_render.blender import highlight
    assert L.marker_clashes({f"lesson {k}": v for k, v in highlight.MARKS.items()}) == []


def test_arrows_fall_back_to_blenders_own_without_a_screen(addon):
    from fresing_render.blender import side_look
    assert side_look.arrow_kw(True) == {"icon": "DOWNARROW_HLT"}
    assert side_look.arrow_kw(False, "step") == {"icon": "RIGHTARROW"}


def test_the_safe_way_back_prints_one_line(addon, capsys):
    from fresing_render.blender import side_look
    side_look.reset()
    side_look.off("a test")
    side_look.off("again")
    out = capsys.readouterr().out
    assert out.count("Fresing Render: side panel look off:") == 1 and "a test" in out
    assert side_look.is_off()
    side_look.reset()
    assert not side_look.is_off()


def test_arrow_pictures_carry_their_marker(addon):
    from fresing_render.blender import side_look
    img = side_look.arrow_image((145, 195, 127), down=False, mark=L.MARKS["step"], chevron=True)
    on = img[:, :, 3] == 255
    found = {tuple(int(v) for v in c) for c in img[:, :, :3][on]}
    assert tuple(L.MARKS["step"]) in found                              # the marker bar
    assert (145, 195, 127) in found                                    # the green chevron
