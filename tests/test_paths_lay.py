"""Task 0532b: a lay line drawn with plain clicks – one cable from a carousel through its loading arm's guide, two
tensioners, two deck rollers and a stern chute into the sea (test_lay.step, tools/make_test_lay.py,
``paths.set_up_lay_line``) – and the three faults of study 0532 that refused such a route:

F1  a free end after a chute hung on the chute's bow side, and a flip moved the cable to the chute's other side too;
F2  a roller exactly in line with its neighbours (−0.1 / 0 / +0.1 mm) was refused as "more than 350° round contact N";
F3  a start clicked just past a drum's underside wound the long way round (or was refused).
"""
import math
import os
import sys

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tools"))
import fresing_render  # noqa: E402
import make_test_lay as maker  # noqa: E402
from fresing_render.blender import animation, build, flex, joints, paths, paths_sea, spool  # noqa: E402
from fresing_render.core import paths as P  # noqa: E402

STEP = os.path.join(HERE, "data", "test_lay.step")
Y = np.array([0.0, 1.0, 0.0])
X = np.array([1.0, 0.0, 0.0])
MM = 0.001


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def load(folder):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    flex.forget()
    paths.forget()
    sc = bpy.context.scene
    sc.fresing.out_folder = folder
    assert bpy.ops.fresing.import_step(filepath=STEP, quality="draft") == {"FINISHED"}
    bpy.context.view_layer.update()
    return sc


# ---------------------------------------------------------------------------------------------------------------------
# F2 – a roller exactly in line
# ---------------------------------------------------------------------------------------------------------------------

def _highway(dz):
    """Three rollers under a straight cable at z = 0 from x 0 to 8: the middle one ``dz`` m lower than in line."""
    r = 0.16
    out = []
    for x, d in ((2.0, 0.0), (4.0, dz), (6.0, 0.0)):
        c = np.array([x, 0.0, -r - d])
        out.append(P.Wheel(c, Y, r, P._side(c + (0.0, 0.0, r), c, Y, X) or 1))
    return out


@pytest.mark.parametrize("dz", [-1e-4, 0.0, 1e-4])
def test_f2_a_roller_in_line_is_lifted_never_refused(dz):
    ws = _highway(dz)
    got = P.solve(np.zeros(3), ws, np.array([8.0, 0.0, 0.0]), held=True, ease=8, lift_near=True)
    assert got.ok, got.problem
    assert "350" not in got.problem
    assert np.degrees(got.wrap).max() < 0.01                    # nothing to bend round: a straight
    assert np.allclose(got.points[:, 2], 0.0, atol=2e-4)
    if dz:
        assert len(got.lifted) >= 1                             # the roller(s) the cable does not touch


def test_f2_before_the_fix_the_same_highway_was_refused():
    """The faults the switch fixes: without ``lift_near`` (as every route was solved before) ±0.1 mm is refused."""
    for dz in (-1e-4, 1e-4):
        got = P.solve(np.zeros(3), _highway(dz), np.array([8.0, 0.0, 0.0]), held=True, ease=8)
        assert not got.ok and "more than 350°" in got.problem


def test_f2_a_real_bend_stays_a_bend():
    """``lift_near`` changes nothing for a route that was drawn before: a sheave above the line is gone round."""
    c = np.array([4.0, 0.0, 0.5])
    w = [P.Wheel(c, Y, 0.3, P._side(c + (0.0, 0.0, 0.3), c, Y, X) or 1)]
    a = P.solve(np.zeros(3), w, np.array([8.0, 0.0, 0.0]), held=True)
    b = P.solve(np.zeros(3), w, np.array([8.0, 0.0, 0.0]), held=True, lift_near=True)
    assert a.ok and b.ok and len(b.lifted) == 0
    assert np.allclose(a.points, b.points) and math.degrees(b.wrap[0]) > 20.0


# ---------------------------------------------------------------------------------------------------------------------
# F3 – a start just past a drum's underside
# ---------------------------------------------------------------------------------------------------------------------

def _f3_rows(angle):
    """A drum (axis Y, centre z 1, r 0.5) clicked ``angle`` rad past its bottom, a sheave level with it 6 m aft."""
    drum = {"centre": np.array([0.0, 0.0, 1.0]), "axis": Y, "radius": 0.5, "hit": np.array([0.0, 0.0, 0.5]),
            "flip": False}
    sheave = {"centre": np.array([-6.0, 0.0, 1.0]), "axis": Y, "radius": 0.5, "hit": np.array([-6.0, 0.0, 0.5]),
              "flip": False}
    start = np.array([0.5 * math.sin(angle), 0.0, 1.0 - 0.5 * math.cos(angle)])
    return start, [drum, sheave], np.array([-6.5, 0.0, 3.0])


def test_f3_a_click_under_a_drum_winds_under():
    start, rows, end = _f3_rows(0.05)                           # a little before the bottom: plainly under
    under, sides, _a = paths._route(start, rows, end, True)
    for angle in (0.0, -2e-4, -0.01):                           # at the bottom and a hair past it
        start, rows, end = _f3_rows(angle)
        got, got_sides, a = paths._route(start, rows, end, True)
        assert got.ok
        assert got_sides[0] == sides[0], angle                  # the same way round as a plain "under"
        assert math.degrees(got.wrap[0]) < 30.0, (angle, math.degrees(got.wrap[0]))


def test_f3_without_turning_back_it_went_the_long_way(monkeypatch):
    monkeypatch.setattr(paths, "BACK", (0.0,))
    start, rows, end = _f3_rows(-2e-4)
    got, _sides, _a = paths._route(start, rows, end, True)
    assert math.degrees(got.wrap[0]) > 180.0                   # the fault: over the top of the drum


# ---------------------------------------------------------------------------------------------------------------------
# F1 – a free end after the chute
# ---------------------------------------------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def plain(tmp_path_factory):
    sc = load(str(tmp_path_factory.mktemp("lay_f1")))
    start, wheels = paths.lay_clicks(sc)
    return sc, start, wheels


def test_f1_a_free_end_after_the_chute_hangs_aft(plain):
    sc, start, wheels = plain
    chute_x = maker.NUMBERS["chute_centre"][0] * MM
    path, rows, _on = paths._lay(sc, start, [wheels[0], wheels[-1]], None, 0.06)
    end = path.points[-1]
    assert end[0] < chute_x - 0.9 * maker.CHUTE_R * MM          # aft of the chute, over the transom
    assert end[2] < maker.NUMBERS["chute_centre"][2] * MM       # hanging down
    assert 80.0 < math.degrees(path.wrap[-1]) < 100.0           # over the chute's top and down: a quarter turn


def test_f1_flip_flips_only_the_chute(plain):
    sc, start, wheels = plain
    path, rows, _on = paths._lay(sc, start, [wheels[0], wheels[-1]], None, 0.06)
    flipped, frows, _on = paths._lay(sc, start, [wheels[0], (wheels[-1][0], wheels[-1][1], True)], None, 0.06)
    assert flipped.ok
    assert frows[-1]["side"] == -rows[-1]["side"]               # the chute is passed on its other side
    chute_x = maker.NUMBERS["chute_centre"][0] * MM
    assert flipped.points[-1][0] > chute_x                      # … and the end hangs on that side
    assert np.allclose(flipped.points[0], path.points[0])       # the start stays where it was clicked


# ---------------------------------------------------------------------------------------------------------------------
# the whole line, by plain clicks
# ---------------------------------------------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def line(tmp_path_factory):
    sc = load(str(tmp_path_factory.mktemp("lay_line")))
    made = paths.set_up_lay_line(sc)
    return sc, made


def test_the_clicks_give_one_cable_from_the_carousel_to_the_sea(line):
    sc, made = line
    it = paths.find(sc, made["cable"])
    assert [c.name for c in it.contacts] == ["GUIDE SHEAVE"] + ["CABLE ROLLER"] * 4 + ["DECK ROLLER"] * 2 + [
        "STERN CHUTE"]
    assert it.a_kind == "SPOOL" and it.b_kind == "SEA"
    assert paths_sea.without_default_mbr([it.problem] if it.problem else []) == []      # no refusal, no fault
    assert "25.78 m" in made["notes"][0]                        # drawn from the carousel to the chute's free end
    assert it.length > 100.0                                     # … and on into 20 m of water and over the seabed
    assert any("Carousel turn" in n for n in made["notes"])     # the carousel got its joint from its assembly
    sp = spool.find(sc, made["spools"][0])
    assert sp.kind == "CAROUSEL" and sp.problem == ""
    assert [f.joint for f in sp.followers] == [made["arm"]]      # the loading arm follows the turn paid out
    assert sp.layer == 4 and 200.0 < sp.on_spool < 300.0         # the 4th (top) layer, partly paid out


def test_the_sea_numbers_are_the_study_s(line):
    sc, made = line
    n = paths_sea.numbers(sc, paths.find(sc, made["cable"]))
    assert n["layback"] == pytest.approx(30.0, abs=0.05)
    assert n["hang_off"] == "STERN CHUTE"
    assert n["top"] == pytest.approx(6.46, abs=0.02) and n["bottom"] == pytest.approx(3.04, abs=0.02)


def _station_tops():
    """Where the cable's middle must pass (world, m): over each cable roller and the chute's top."""
    z = maker.LINE_Z * MM
    out = [np.array([x * MM, 0.0, z]) for x in maker.NUMBERS["tensioner_rollers_x"]]
    out.append(np.array([maker.NUMBERS["chute_centre"][0] * MM, 0.0, z]))
    return out


def _off(pts, p):
    """How far ``p`` lies from the polyline ``pts`` (straights are drawn with their two ends only)."""
    a, b = pts[:-1], pts[1:]
    ab = b - a
    t = np.clip(np.einsum("ij,ij->i", p - a, ab) / np.maximum(np.einsum("ij,ij->i", ab, ab), 1e-18), 0.0, 1.0)
    return float(np.linalg.norm(a + ab * t[:, None] - p, axis=1).min())


def test_build_lays_it_and_the_cable_keeps_its_stations(line):
    sc, made = line
    r = animation.bake(sc, sc.fresing.animations[made["animation"]])
    warnings = paths_sea.without_default_mbr(r.get("warnings", []))
    assert warnings == [], warnings
    it = paths.find(sc, made["cable"])
    sp = spool.find(sc, made["spools"][0])
    rope = sp.owner
    arm0 = None
    for f in (sc.frame_start, sc.frame_end):
        sc.frame_set(f)
        line_now = paths.shape_now(sc, it)
        assert len(line_now) and np.isfinite(line_now).all()
        for p in _station_tops():
            assert _off(line_now, p) < 0.002, (f, p, _off(line_now, p))
        dg = bpy.context.evaluated_depsgraph_get()
        me = rope.evaluated_get(dg).data
        co = np.array([rope.matrix_world @ v.co for v in me.vertices])
        gap = np.linalg.norm(co - line_now[0], axis=1).min()
        assert gap < 0.06 + 1e-3, (f, gap)                     # the free cable starts where the wound rope ends
        arm = joints.get_value(joints.find(sc, made["arm"]))
        if arm0 is None:
            arm0 = arm
    assert joints.get_value(joints.find(sc, made["joint"])) == pytest.approx(2.0, abs=1e-3)   # 12 m/min for 10 s
    assert arm != pytest.approx(arm0, abs=1e-5)                 # the loading arm swung with the turn paid out


# ---------------------------------------------------------------------------------------------------------------------
# task 0715 (study 0665 F1 rows 1–4, 23): a lay route an engineer can click
# ---------------------------------------------------------------------------------------------------------------------

from fresing_render.blender import drawn, hover, ops_drawn  # noqa: E402
from mathutils import Vector  # noqa: E402


def _cast(sc, o, d):
    dg = bpy.context.evaluated_depsgraph_get()
    return hover.cast(sc, dg, Vector(o), Vector(d).normalized())


def _pick(start, wheels, idx):
    """The clicks of tasks/0665/repeat_route_clicks.py by their index in ``paths.LAY_CLICKS`` (0 = the start)."""
    return start, [wheels[i - 1] for i in idx[1:]]


@pytest.fixture(scope="module")
def routes(tmp_path_factory):
    sc = load(str(tmp_path_factory.mktemp("lay_0715")))
    start, wheels = paths.lay_clicks(sc)
    return sc, start, wheels


def test_row1_skipping_the_tensioner_is_refused_naming_it_and_the_next_click(routes):
    """0665 F1 row 1: coil → sheave → (no tensioner rollers) → deck rollers → chute ran through the tensioner's track
    and came back from the read-back as "77.9 mm beside the cable … 24.40 m from its start"; one deck roller less was
    even drawn – through the track. Now both are refused before anything is made, saying what to click."""
    sc, start, wheels = routes
    for idx in ([0, 1, 6, 7, 8], [0, 1, 7, 8]):
        s, ws = _pick(start, wheels, idx)
        why = paths.check_route(sc, s, ws, None, 0.12)
        assert "into 'TRACK PAD" in why and "'TENSIONER'" in why, why
        assert "after 'GUIDE SHEAVE'" in why and "Backspace" in why
        assert "one click on the tensioner takes them all" in why
        n = len(sc.fresing.cables)
        with pytest.raises(paths.PathError, match="TENSIONER"):
            paths.draw_cable(sc, s, ws, None, name="T skip", diameter=0.12)
        assert len(sc.fresing.cables) == n                     # nothing left behind


def test_row1_the_same_wheel_twice_is_refused_saying_so(routes):
    sc, start, wheels = routes
    s, ws = _pick(start, wheels, [0, 1, 2, 3, 4, 5, 6, 7, 8, 8])
    why = paths.check_route(sc, s, ws, None, 0.12)
    assert "'STERN CHUTE' was clicked twice in a row" in why and "Backspace" in why, why


def test_row1_before_the_fix_the_route_through_the_tensioner_was_drawn(routes, monkeypatch):
    """The fault: without the check for parts nobody clicked, one deck roller less ran through the tensioner's track
    and was drawn as a good cable."""
    sc, start, wheels = routes
    monkeypatch.setattr(paths, "cuts_into", lambda *a, **k: None)
    s, ws = _pick(start, wheels, [0, 1, 7, 8])
    assert paths.check_route(sc, s, ws, None, 0.12) == ""


def test_row1_a_refused_read_back_names_the_clicks_around_it():
    """The read-back's own refusal ("'a bend' and 'a bend' overlap … 24.4 m from its start") is said between the
    user's clicks, with what to do, and keeps its own words at the end."""
    class _Path:
        s = np.array([0.0, 5.0, 10.0, 20.0, 30.0])
        first = np.array([1, 3])

    class _Ob:
        def __init__(self, name):
            self.name = name

        def get(self, key, default=None):
            return default

    rows = [{"part": _Ob("GUIDE SHEAVE")}, {"part": _Ob("STERN CHUTE")}]
    why = paths._read_back_words("'a bend' and 'a bend' overlap, 12.0 m from its start", _Path, rows, "COIL")
    assert why.startswith("The route cannot be drawn 7.0 m after 'GUIDE SHEAVE', before 'STERN CHUTE':"), why
    assert "click each roller or sheave" in why and why.endswith("overlap, 12.0 m from its start)")
    flipped = [rows[0], {"part": _Ob("STERN CHUTE"), "flip": True}]
    twice = paths._read_back_words("'STERN CHUTE' and 'STERN CHUTE' overlap", _Path, flipped, "COIL")
    assert "'STERN CHUTE' was clicked twice in a row" in twice
    # task 0762: clicked once – it is not said that it was clicked twice
    once = paths._read_back_words("'STERN CHUTE' and 'STERN CHUTE' overlap", _Path, rows, "COIL")
    assert "clicked twice" not in once and "two pieces of 'STERN CHUTE'" in once, once


def test_row2_one_click_on_the_tensioner_takes_its_cable_rollers(routes):
    """0665 F1 row 2: the rollers between a tensioner's tracks could not be clicked (the tracks hide them). A click on
    any part of the tensioner (its frame, a track pad) takes them, in the order the cable meets them."""
    sc, start, wheels = routes
    for name in ("BASE FRAME", "TRACK PAD.010"):
        got = drawn.tensioner_rollers(sc, sc.objects[name], np.array([18.2, 0.0, 3.06]), 0.06)
        assert [o.name for o, _h in got] == ["CABLE ROLLER.001", "CABLE ROLLER"], name
        assert np.allclose([h[2] for _o, h in got], maker.LINE_Z * MM - 0.06, atol=0.005)   # tops: under the line
    back = drawn.tensioner_rollers(sc, sc.objects["BASE FRAME"], np.array([6.0, 0.0, 4.5]), 0.06)
    assert [o.name for o, _h in back] == ["CABLE ROLLER", "CABLE ROLLER.001"]          # coming from aft
    clicks = [(start["part"].name, 0, tuple(start["hit"]), (0.0, 0.0, 1.0))] * 2
    ob, i, loc, n = _cast(sc, (12.8, 3.0, 4.0), (0.0, -1.0, 0.0))
    assert ob.name == "BASE FRAME"
    what, words, tens = ops_drawn.click_does(sc, clicks, ob, i, loc, n)
    assert what == "tensioner" and "cable rollers between the tracks of 'TENSIONER'" in words
    assert drawn.tensioner_rollers(sc, sc.objects["DECK ROLLER"], np.zeros(3), 0.06) == []   # not in a tensioner


def test_row1_the_route_with_the_tensioner_clicked_once_draws(routes):
    """Coil → sheave → one click on each tensioner → deck rollers → chute: drawn, as with every roller clicked."""
    sc, start, wheels = routes
    before = np.asarray(wheels[0][1], dtype=float)
    ws = [wheels[0]]
    for frame in ("BASE FRAME", "BASE FRAME.001"):
        got = drawn.tensioner_rollers(sc, sc.objects[frame], before, 0.06)
        assert len(got) == 2, frame
        ws += [(o, np.asarray(h, dtype=float), False) for o, h in got]
        before = ws[-1][1]
    ws += wheels[5:]
    assert paths.check_route(sc, start, ws, None, 0.12) == ""


def test_row3_a_flat_face_says_it_ends_the_cable_and_a_roller_end_is_the_roller(routes):
    """0665 F1 row 3: a click on a flat face ended the route without warning (a deck roller's end cap, meant as the
    roller). The hover says what a click does; a flat end of a roller is that roller, on the side clicked."""
    sc, start, wheels = routes
    clicks = [(start["part"].name, 0, tuple(start["hit"]), (0.0, 0.0, 1.0))] * 2
    ob, i, loc, n = _cast(sc, (16.0, 0.0, 8.0), (0.0, 0.0, -1.0))
    assert ob.name == "HULL"
    what, words, _x = ops_drawn.click_does(sc, clicks, ob, i, loc, n)
    assert what == "end" and "ENDS the cable" in words
    ob = sc.objects["DECK ROLLER"]                          # its end cap (its stand hides it from a ray)
    w = ob.matrix_world
    cap = [p for p in ob.data.polygons if (w.to_3x3() @ p.normal)[1] > 0.99 and (w @ p.center)[2] > 4.3]
    assert cap
    i, loc, n = cap[0].index, tuple(w @ cap[0].center), (0.0, 1.0, 0.0)
    what, words, rim = ops_drawn.click_does(sc, clicks, ob, i, loc, n)
    assert what == "wheel" and "'DECK ROLLER'" in words
    assert rim[2] > 4.29 and abs(rim[1]) < 0.01               # its top, at its middle
    assert drawn.end_cap_hit(sc.objects["DECK ROLLER"], np.array([6.0, 0.3, 4.29])) is None   # on its axis: no side
    assert drawn.end_cap_hit(sc.objects["HULL"], np.array([16.0, 0.0, 2.5])) is None


def test_row4_the_whole_refusal_is_kept_for_the_panel(routes):
    """0665 F1 row 4: the left panel cut the refusal after a few words. Cables and paths shows it whole while it is
    the newest message."""
    sc, _s, _w = routes
    ops_drawn.NOTICE["text"] = "Not drawn yet: The cable would run 11 mm into 'TRACK PAD' – a long sentence"
    sc.fresing.last_message = ops_drawn.NOTICE["text"]
    assert ops_drawn.notice(sc) == ops_drawn.NOTICE["text"]
    sc.fresing.last_message = "Something newer"
    assert ops_drawn.notice(sc) == ""
    ops_drawn.NOTICE["text"] = ""


class _R:
    def __init__(self, kind, x, y, w, h):
        self.type, self.x, self.y, self.width, self.height = kind, x, y, w, h


class _Ev:
    def __init__(self, x, y):
        self.mouse_x, self.mouse_y = x, y


def _ctx(gizmo=True):
    from types import SimpleNamespace as NS
    area = NS(type="VIEW_3D", regions=[_R("WINDOW", 0, 0, 1000, 800), _R("TOOLS", 0, 0, 200, 800),
                                       _R("UI", 760, 0, 240, 800), _R("HEADER", 0, 776, 1000, 24)])
    space = NS(type="VIEW_3D", show_gizmo=gizmo, show_gizmo_navigate=gizmo)
    prefs = NS(system=NS(ui_scale=1.0), view=NS(gizmo_size_navigate_v3d=80))
    return NS(area=area, space_data=space, preferences=prefs)


def test_row23_only_a_click_on_the_model_s_picture_is_the_pick_s():
    """0665 F1 row 23: a click on the navigation gizmo or the left panel was taken as "Missed the model". Those pass on
    to Blender now; a click in the view's picture is the pick's."""
    c = _ctx()
    assert ops_drawn.in_view(c, _Ev(500, 400))                 # the model's picture
    assert not ops_drawn.in_view(c, _Ev(100, 400))             # the left panel (toolbar region)
    assert not ops_drawn.in_view(c, _Ev(900, 400))             # the side panel
    assert not ops_drawn.in_view(c, _Ev(500, 790))             # the header (the View menu)
    assert not ops_drawn.in_view(c, _Ev(720, 740))             # the navigation gizmo beside the side panel
    assert not ops_drawn.in_view(c, _Ev(1200, 400))            # another area
    assert ops_drawn.in_view(_ctx(gizmo=False), _Ev(720, 740))   # no gizmo shown: the picture
