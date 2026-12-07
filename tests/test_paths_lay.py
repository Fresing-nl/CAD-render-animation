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
    assert n["top"] == pytest.approx(6.12, abs=0.02) and n["bottom"] == pytest.approx(3.04, abs=0.02)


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
