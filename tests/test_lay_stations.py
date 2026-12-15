"""Task 0532d piece E (independent tests, written from the brief's Lead's review / Done when and DESIGN.md sections 1–4,
"What was measured"): the bend and the pull at every station along a cable, on the public test models.

- the lay line (`tests/data/test_lay.step`, `paths.set_up_lay_line`): the stations in order from the carousel's inner
  turns to the touch-down, each one's bend and pull as the prep measured them (the top tension is 0693's exact 6.46 kN),
  the warning with the default MBR (10 x Ø = 1.2 m) and with a typed MBR, the 0.5 % tolerance, the spool's inner turns
  checked, ``along_info`` written at Build;
- the lay line with its two tensioners gripping (``tracks=True``, back tension 2 kN): each grip's share, the label
  fields grip1 / held1 …;
- the moving-part model (`tests/data/test_moving.step`, `paths.set_up_moving_model`): a station under the MBR only in a
  part of the animation (the touch-down), heights per moment;
- the lay line with vessel motion on (Open sea, Rough): heights and pulls per moment;
- the spooling model (`tests/data/test_spool.step`): a CAD rope on its kind's rule does not check its drum.

Only one model is loaded at a time (``model()``); the tests are ordered so each one is loaded once.
"""
import math
import os
import sys

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
pytest.importorskip("OCP")
import addon_utils  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fresing_render  # noqa: E402
from fresing_render.blender import (animation, cable_mark, flex, grips, lay_stations, paths, paths_sea,  # noqa: E402
                                    spool)
from fresing_render.core import callouts  # noqa: E402
from fresing_render.core import lay_line as L  # noqa: E402

DATA = os.path.join(HERE, "data")
G = 9.81
TOL = 0.05                                     # kN / m: the brief's ±0.05


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture(scope="module")
def folder(tmp_path_factory):
    return tmp_path_factory.mktemp("lay_stations")


def update():
    bpy.context.view_layer.update()
    bpy.context.view_layer.update()


_CUR = {"key": None, "made": None}


def _import(folder, step):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    flex.forget()
    paths.forget()
    lay_stations.forget()
    sc = bpy.context.scene
    sc.fresing.out_folder = str(folder)
    assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, step), quality="draft") == {"FINISHED"}
    update()
    return sc


def model(folder, key):
    """(scene, what was made) of one set-up; loaded again only when another one was loaded in between."""
    if _CUR["key"] == key:
        return bpy.context.scene, _CUR["made"]
    sub = folder / key
    sub.mkdir(exist_ok=True)
    if key in ("lay", "grips", "vessel"):
        sc = _import(sub, "test_lay.step")
        made = paths.set_up_lay_line(sc, sea=True, tracks=(key == "grips"))
        update()
        if key == "vessel":
            from fresing_render.blender import vessel_motion, world
            s = sc.fresing
            s.background, s.sea_state, s.env_detail = "SEA", "ROUGH", "SIMPLE"
            s.vessel.enabled = True
            world.apply(sc, s)
            vessel_motion.sync(sc)
            update()
    elif key == "moving":
        sc = _import(sub, "test_moving.step")
        made = paths.set_up_moving_model(sc, with_let_go=False)
        made["animation"] = paths.MOVING_ANIMATION
        made["cable"] = paths.MOVING_CABLE
        update()
    elif key == "spool":
        sc = _import(sub, "test_spool.step")
        made = spool.set_up_test_model(sc)
        update()
    else:
        raise KeyError(key)
    _CUR.update(key=key, made=made)
    return sc, made


def cable(sc, made):
    return paths.find(sc, made["cable"])


def rows_now(sc, it):
    row = lay_stations.now(sc, it)
    assert row is not None, "no stations"
    return row["stations"]


def build(sc, made):
    r = animation.bake(sc, sc.fresing.animations[made["animation"]])
    assert paths._baked(sc)
    return r


def table(sc, it):
    """The kept table of the last solve (Build: every moment)."""
    return lay_stations._STATE["now"][paths._k(sc, it)]


def set_mbr(sc, made, mbr):
    it = cable(sc, made)
    it.mbr = float(mbr)
    update()
    paths.changed(sc, cable(sc, made))
    update()
    return cable(sc, made)


def low_names(it):
    return [(x["kind"], x["name"]) for x in lay_stations.along_info(it).get("low", [])]


def cable_warnings(r, name):
    return [w for w in r.get("warnings", []) if w.startswith(f"Cable '{name}'")]


# =====================================================================================================================
# the lay line: stations, bends, pulls (live)
# =====================================================================================================================

LAY_ORDER = [("SPOOL", "Carousel"), ("SHEAVE", "GUIDE SHEAVE"), ("SHEAVE", "CABLE ROLLER"),
             ("ROLLER", "CABLE ROLLER"), ("ROLLER", "CABLE ROLLER"), ("ROLLER", "CABLE ROLLER"),
             ("ROLLER", "DECK ROLLER"), ("ROLLER", "DECK ROLLER"), ("CHUTE", "STERN CHUTE"),
             ("HANG", "STERN CHUTE"), ("TDP", "Touch-down")]


def test_every_station_from_the_carousels_inner_turns_to_the_touch_down(folder):
    sc, made = model(folder, "lay")
    rows = rows_now(sc, cable(sc, made))
    assert [(r["kind"], r["name"]) for r in rows] == LAY_ORDER
    assert rows[0]["label"] == "the inner turns on 'Carousel'"
    assert rows[-2]["label"] == "where it leaves 'STERN CHUTE'" and rows[-1]["label"] == "the touch-down"


@pytest.mark.xfail(strict=True, reason="lay_stations._sea_stations gives the hang-off AND the touch-down s = item.length "
                   "(the whole cable, 119.5 m with 60 m laid; ~0 at the first live solve, before the length is known): "
                   "the touch-down is not a hanging length past the hang-off")
def test_the_stations_distance_along_the_cable_grows_to_the_touch_down(folder):
    """DESIGN 1: stations "in order from the start", ``s`` = m along the cable from its start (the red mark is put at
    a station's ``s`` along the drawn cable, ``cable_mark.place``). The hang-off lies a few metres past the chute, the
    touch-down a hanging length (~40 m) further."""
    sc, made = model(folder, "lay")
    it = cable(sc, made)
    paths.changed(sc, it)                                        # (a second live solve: the cable's length is known)
    update()
    rows = rows_now(sc, cable(sc, made))
    s = [r["s"] for r in rows]
    assert all(b >= a - 1e-6 for a, b in zip(s, s[1:])), s
    hanging = paths_sea.numbers(sc, cable(sc, made))["hanging"]
    assert s[-1] - s[-2] == pytest.approx(hanging, rel=0.05), (s[-2], s[-1], hanging)


def test_the_bend_at_every_station_as_measured(folder):
    sc, made = model(folder, "lay")
    rows = rows_now(sc, cable(sc, made))
    want = {0: 1.06, 1: 0.80, 2: 0.16, 8: 3.00, 10: 22.6}
    for i, r in enumerate(rows):
        if i in want:
            assert r["r"] == pytest.approx(want[i], abs=TOL), (i, r)
        else:                                                    # rollers and the hang-off: the cable runs straight
            assert r["r"] is None and not r["low"], (i, r)
    # with the default MBR 1.2 m: the three tight places are low, the chute and the touch-down not
    assert [r["low"] for r in rows] == [True, True, True] + [False] * 8


def test_the_pull_at_every_station_and_todays_top_and_bottom(folder):
    sc, made = model(folder, "lay")
    it = cable(sc, made)
    rows = rows_now(sc, it)
    n = paths_sea.numbers(sc, it)
    assert n["top"] == pytest.approx(6.46, abs=0.005) and n["bottom"] == pytest.approx(3.04, abs=0.005)
    assert rows[0]["pull"] == pytest.approx(6.48, abs=TOL)       # the start (the carousel holds it)
    assert rows[8]["pull"] == pytest.approx(6.83, abs=TOL)       # the chute's top
    assert rows[9]["pull"] == pytest.approx(n["top"], abs=1e-6)  # the hang-off = today's top, unchanged
    assert rows[10]["pull"] == pytest.approx(n["bottom"], abs=1e-6)
    for r in rows:
        assert r["pull"] is not None and math.isfinite(r["pull"]), r


def test_the_pull_above_the_water_follows_the_height_alone(folder):
    """No friction (DESIGN 3): T - w g z is the same at every station above the water, w = the weight in air."""
    sc, made = model(folder, "lay")
    it = cable(sc, made)
    rows = rows_now(sc, it)
    w_air = paths_sea.dry_weight(it)
    assert w_air == pytest.approx(25.27, abs=0.01)
    hang = rows[9]
    for r in rows[:9]:
        assert r["z"] > 0.0
        want = hang["pull"] + w_air * G * (r["z"] - hang["z"]) / 1000.0
        assert r["pull"] == pytest.approx(want, abs=1e-4), r


def test_the_label_fields_of_the_lay_line(folder):
    sc, made = model(folder, "lay")
    it = cable(sc, made)
    v = lay_stations.values(sc, it)
    rows = rows_now(sc, it)
    assert v["start"] == pytest.approx(rows[0]["pull"])
    assert v["chute"] == pytest.approx(6.83, abs=TOL)
    assert v["bend"] == pytest.approx(0.16, abs=0.005) and v["bendat"] == "CABLE ROLLER"
    for k in range(1, 5):
        assert v[f"grip{k}"] is None and v[f"held{k}"] is None   # no tensioner grips
    n = paths_sea.numbers(sc, it)
    for key in ("start", "chute", "bend", "bendat", "grip1", "held1"):
        assert key in callouts.FIELDS and key in n, key
    text = callouts.fill("{start}|{chute}|{bendat}|{grip1}", n)
    parts = text.split("|")
    assert "6.5" in parts[0] and "6.8" in parts[1] and parts[2] == "CABLE ROLLER" and parts[3] == "–", text


def test_live_the_tightest_is_named_and_the_others_kept(folder):
    sc, made = model(folder, "lay")
    it = cable(sc, made)
    assert it.problem.startswith("bends tighter than its smallest bend at 'CABLE ROLLER'"), it.problem
    assert paths_sea.default_mbr_note(it.problem)
    info = lay_stations.along_info(it)
    assert info["default"] is True and info["mbr"] == pytest.approx(1.2, abs=1e-4)
    assert info["tightest"]["name"] == "CABLE ROLLER" and info["tightest"]["r"] == pytest.approx(0.16, abs=1e-3)
    assert low_names(it) == [("SPOOL", "Carousel"), ("SHEAVE", "GUIDE SHEAVE"), ("SHEAVE", "CABLE ROLLER")]


@pytest.mark.xfail(strict=True, reason="paths.draw_cable's notes are written before the spool takes the cable's start "
                   "(read_cad -> _note before spool.after_read): the notes a user gets after drawing the lay line name "
                   "only 'GUIDE SHEAVE' in the 'also' line, not the carousel's inner turns (a later solve does)")
def test_the_notes_after_drawing_name_the_carousels_inner_turns_too(folder):
    sc, made = model(folder, "lay")
    also = [x for x in made["notes"] if "also bends tighter" in x]
    assert len(also) == 1, made["notes"]
    assert "'Carousel'" in also[0] and also[0].find("'Carousel'") < also[0].find("'GUIDE SHEAVE'"), also


@pytest.mark.xfail(strict=True, reason="with a typed MBR the tightest's sentence (kinds.mbr_words: the Sizes unit, "
                   "'160 mm') and the 'also' line (lay_stations.notes -> offshore_units 'bend': 'R 0.8 m') say their "
                   "radii in two units one under the other")
def test_with_a_typed_mbr_the_tightest_and_the_also_line_say_one_unit(folder):
    import re
    sc, made = model(folder, "lay")
    try:
        it = set_mbr(sc, made, 0.9)
        notes = paths._rebuild(sc, it)
        bends = [x for x in notes if "smallest bend" in x]
        assert len(bends) == 2, notes
        units = [set(re.findall(r"\d(?:\.\d+)? ?(mm|m)\b", t)) for t in bends]
        assert units[0] == units[1], bends
    finally:
        set_mbr(sc, made, 0.0)


def test_the_spools_inner_turns_are_checked(folder):
    """Note n1: a typed MBR just over the carousel's inner turns (R 1.06) names them; just under it does not."""
    sc, made = model(folder, "lay")
    try:
        it = set_mbr(sc, made, 1.1)
        assert ("SPOOL", "Carousel") in low_names(it)
        it = set_mbr(sc, made, 1.0)
        assert low_names(it) == [("SHEAVE", "GUIDE SHEAVE"), ("SHEAVE", "CABLE ROLLER")]
        it = set_mbr(sc, made, 0.5)
        assert low_names(it) == [("SHEAVE", "CABLE ROLLER")]
        assert "CABLE ROLLER" in it.problem
        it = set_mbr(sc, made, 0.1)
        assert low_names(it) == [] and "smallest bend" not in it.problem, it.problem
    finally:
        set_mbr(sc, made, 0.0)


def test_the_half_percent_tolerance(folder):
    """A radius within 0.5 % of the MBR is not under it (the chute read from its mesh as R 2.9998 is not under a typed
    3 m); 1 % under is."""
    sc, made = model(folder, "lay")
    rows = rows_now(sc, cable(sc, made))
    r = rows[8]["r"]
    assert r == pytest.approx(3.0, abs=0.001)
    try:
        it = set_mbr(sc, made, 3.0)
        assert ("CHUTE", "STERN CHUTE") not in low_names(it)
        it = set_mbr(sc, made, r / (1.0 - 0.003))                  # the chute 0.3 % under
        assert ("CHUTE", "STERN CHUTE") not in low_names(it)
        assert not rows_now(sc, it)[8]["low"]
        it = set_mbr(sc, made, r / (1.0 - 0.01))                   # 1 % under
        assert ("CHUTE", "STERN CHUTE") in low_names(it)
        assert rows_now(sc, it)[8]["low"]
    finally:
        set_mbr(sc, made, 0.0)
    assert L.under(r, r / (1.0 - 0.003)) is False and L.under(r, r / (1.0 - 0.01)) is True


def test_build_with_the_default_mbr_names_the_tightest_then_one_also_line_in_order(folder):
    sc, made = model(folder, "lay")
    r = build(sc, made)
    got = cable_warnings(r, made["cable"])
    bends = [w for w in got if "smallest bend" in w]
    assert len(bends) == 2, got
    assert "at 'CABLE ROLLER'" in bends[0] and "also" not in bends[0], bends
    also = bends[1]
    assert "also bends tighter than its smallest bend" in also
    i_car, i_guide = also.find("'Carousel'"), also.find("'GUIDE SHEAVE'")
    assert 0 <= i_car < i_guide, also                       # in order along the cable
    assert "CABLE ROLLER" not in also and "STERN CHUTE" not in also and "touch-down" not in also
    # the 10 x Ø default's words are kept: a filter of the default leaves none of them
    assert [w for w in paths_sea.without_default_mbr(got) if "smallest bend" in w] == []
    # Build never refuses
    assert r.get("frames", 0) > 200 or paths._baked(sc)


def test_along_info_is_written_at_build_with_its_frames(folder):
    sc, made = model(folder, "lay")
    it = cable(sc, made)
    info = lay_stations.along_info(it)
    f0 = int(sc.frame_start)
    assert info["tightest"]["name"] == "CABLE ROLLER" and info["tightest"]["frame"] == f0, info
    assert [(x["name"], x["frame"]) for x in info["low"]] == [("Carousel", f0), ("GUIDE SHEAVE", f0),
                                                               ("CABLE ROLLER", f0)]
    assert it.problem_frame == f0
    # the Build's record stays over a frame change (the per-moment table is never saved)
    sc.frame_set(f0 + 100)
    update()
    assert lay_stations.along_info(cable(sc, made)) == info
    rows = rows_now(sc, cable(sc, made))
    assert rows[0]["r"] == pytest.approx(1.06, abs=TOL) and rows[9]["pull"] == pytest.approx(6.46, abs=TOL)


def test_build_with_a_typed_mbr_of_3_m_names_more_stations_in_order(folder):
    sc, made = model(folder, "lay")
    try:
        set_mbr(sc, made, 3.0)
        r = build(sc, made)
        got = [w for w in cable_warnings(r, made["cable"]) if "smallest bend" in w]
        assert len(got) == 2, got
        assert "'CABLE ROLLER'" in got[0]
        assert got[1].find("'Carousel'") < got[1].find("'GUIDE SHEAVE'") and got[1].find("'Carousel'") >= 0
        assert "STERN CHUTE" not in got[1]                      # (R 2.9998: within the tolerance)
        set_mbr(sc, made, 3.1)
        r = build(sc, made)
        got = [w for w in cable_warnings(r, made["cable"]) if "smallest bend" in w]
        also = got[1]
        order = [also.find(x) for x in ("'Carousel'", "'GUIDE SHEAVE'", "'STERN CHUTE'")]
        assert all(o >= 0 for o in order) and order == sorted(order), also
        assert low_names(cable(sc, made)) == [("SPOOL", "Carousel"), ("SHEAVE", "GUIDE SHEAVE"),
                                              ("SHEAVE", "CABLE ROLLER"), ("CHUTE", "STERN CHUTE")]
    finally:
        set_mbr(sc, made, 0.0)


def test_the_red_mark_sits_at_the_tightest_station(folder):
    """0550 row 18: the ring at the tightest station's place along the drawn cable (here the inlet roller, z 4.5)."""
    sc, made = model(folder, "lay")
    build(sc, made)
    it = cable(sc, made)
    rows = rows_now(sc, it)
    cable_mark.forget()
    cable_mark.note(it, rows)
    got = cable_mark.place(sc, it)
    assert got is not None
    p = np.array(got[0])
    line = paths.shape_now(sc, it)
    assert abs(p[2] - rows[2]["z"]) < 0.15, (p, rows[2]["z"])
    # nearer the inlet roller's place along the line than the guide sheave's or the chute's
    s_line = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
    k = int(np.argmin(np.linalg.norm(line - p, axis=1)))
    assert abs(s_line[k] - rows[2]["s"]) < 1.0, (s_line[k], rows[2]["s"])


# =====================================================================================================================
# two grips, back tension 2 kN (task 0532c's line)
# =====================================================================================================================

def _grip_rows(rows):
    return [r for r in rows if r["kind"] == "GRIP"]


def test_two_grips_share_the_drop_evenly_from_the_back_tension(folder):
    sc, made = model(folder, "grips")
    it = cable(sc, made)
    assert made["grips"] == ["Tensioner 1", "Tensioner 2"] and it.back_tension == pytest.approx(2.0)
    rows = rows_now(sc, it)
    g = _grip_rows(rows)
    assert [r["name"] for r in g] == ["Tensioner 1", "Tensioner 2"]
    w_air = paths_sea.dry_weight(it)
    n = paths_sea.numbers(sc, it)
    assert rows[0]["pull"] == pytest.approx(2.0, abs=1e-6)              # the back tension at the start of the line
    # between the start and the first grip: the back tension and the height alone
    first = rows.index(g[0])
    for r in rows[:first]:
        assert r["pull"] == pytest.approx(2.0 + w_air * G * (r["z"] - rows[0]["z"]) / 1000.0, abs=1e-4), r
    # each holds the same; together the whole step from the carousel side of the first to the sea side of the last
    assert g[0]["held"] == pytest.approx(g[1]["held"], abs=1e-9) and g[0]["held"] > 0.0
    carousel_side = rows[first - 1]["pull"] + w_air * G * (g[0]["z"] - rows[first - 1]["z"]) / 1000.0
    assert g[0]["pull"] == pytest.approx(carousel_side + g[0]["held"], abs=1e-4)
    assert g[1]["pull"] - g[0]["pull"] == pytest.approx(g[1]["held"], abs=1e-4)   # (both grips at one height)
    # the sea side of the last grip: the hang-off's pull and the height above it, unchanged by the grips
    hang = next(r for r in rows if r["kind"] == "HANG")
    assert g[1]["pull"] == pytest.approx(hang["pull"] + w_air * G * (g[1]["z"] - hang["z"]) / 1000.0, abs=1e-4)
    assert hang["pull"] == pytest.approx(n["top"], abs=1e-6) and n["top"] == pytest.approx(6.46, abs=0.005)
    v = lay_stations.values(sc, it)
    assert v["start"] == pytest.approx(2.0, abs=1e-6)
    assert (v["grip1"], v["held1"], v["grip2"], v["held2"]) == pytest.approx(
        (g[0]["pull"], g[0]["held"], g[1]["pull"], g[1]["held"]))
    assert v["grip3"] is None and v["held4"] is None


@pytest.mark.xfail(strict=True, reason="two numbers for one grip: the Tensioners rows (grips.tensions -> core/grip."
                   "tension_steps, ui_paths.grip_lines) leave out the height term DESIGN 3 asks for, the stations "
                   "(lay_stations) count it – 4.23 vs 4.60 kN on Tensioner 1's sea side, 2.230 vs 2.239 kN held")
def test_the_tensioners_rows_and_the_stations_say_the_same_pull(folder):
    sc, made = model(folder, "grips")
    it = cable(sc, made)
    g = _grip_rows(rows_now(sc, it))
    steps = grips.tensions(sc, it)
    for r, (name, _carousel, sea, held) in zip(g, steps):
        assert name == r["name"]
        assert held == pytest.approx(r["held"], abs=1e-3)
        assert sea == pytest.approx(r["pull"], abs=1e-3)


def test_a_larger_back_tension_starts_the_line_higher_and_each_grip_holds_less(folder):
    sc, made = model(folder, "grips")
    before = _grip_rows(rows_now(sc, cable(sc, made)))
    it = cable(sc, made)
    try:
        it.back_tension = 3.0
        update()
        paths.changed(sc, cable(sc, made))
        rows = rows_now(sc, cable(sc, made))
        g = _grip_rows(rows)
        assert rows[0]["pull"] == pytest.approx(3.0, abs=1e-6)
        assert g[0]["held"] == pytest.approx(before[0]["held"] - 0.5, abs=1e-4)
        assert g[1]["pull"] == pytest.approx(before[1]["pull"], abs=1e-4)     # the sea side does not move
    finally:
        cable(sc, made).back_tension = 2.0
        update()
        paths.changed(sc, cable(sc, made))


@pytest.mark.xfail(strict=True, reason="lay_stations.stations makes a GRIP station of a grip contact that does not grip "
                   "(the else branch) and core/lay_line.pulls shares the drop over every GRIP station: Tensioner 1 "
                   "with 'Grips the cable' off still holds 2.24 kN")
def test_a_grip_that_lets_go_holds_nothing(folder):
    """A tensioner set not to grip (task 0532c: "Grips the cable" off) holds none of the pull: the other one holds it
    all, as the Tensioners rows say (``grips.tensions`` counts only the grips that grip)."""
    sc, made = model(folder, "grips")
    it = cable(sc, made)
    c1 = next(c for c in it.contacts if c.kind == "GRIP" and c.name == "Tensioner 1")
    try:
        c1.grips = False
        update()
        paths.changed(sc, cable(sc, made))
        update()
        it = cable(sc, made)
        g = {r["name"]: r for r in _grip_rows(rows_now(sc, it))}
        steps = grips.tensions(sc, it)
        assert [s[0] for s in steps] == ["Tensioner 2"]
        assert not g["Tensioner 1"]["held"], g["Tensioner 1"]
        assert g["Tensioner 2"]["held"] == pytest.approx(steps[0][3], abs=0.02)
    finally:
        c1 = next(c for c in cable(sc, made).contacts if c.kind == "GRIP" and c.name == "Tensioner 1")
        c1.grips = True
        update()
        paths.changed(sc, cable(sc, made))


# =====================================================================================================================
# the moving-part model: a station under the MBR only in part of the animation, heights per moment
# =====================================================================================================================

def test_a_station_under_the_mbr_only_in_part_of_the_animation_names_its_first_frame(folder):
    sc, made = model(folder, "moving")
    r = build(sc, made)
    it = cable(sc, made)
    f0 = int(sc.frame_start)
    # independently: the touch-down's bend is the catenary's a, frame by frame (DESIGN 1)
    under = []
    for f in range(f0, int(sc.frame_end) + 1):
        sc.frame_set(f)
        n = paths_sea.numbers(sc, cable(sc, made))
        a = n.get("a")
        if a is not None and math.isfinite(a) and n.get("kind") in (0, 1) and L.under(a, 1.2):
            under.append(f)
    assert under and under[0] > f0 + 10, under[:5]              # not from the start: only in part of the lay
    assert len(under) < int(sc.frame_end) - f0
    info = lay_stations.along_info(cable(sc, made))
    tdp = [x for x in info["low"] if x["kind"] == "TDP"]
    assert len(tdp) == 1 and tdp[0]["frame"] == under[0], (tdp, under[:3])
    words = [w for w in cable_warnings(r, made["cable"]) if "touch-down" in w]
    assert words and f"at frame {under[0]}" in words[0], words


def test_heights_follow_each_moment(folder):
    """The start of the cable rides on the carrier (travel, tilt, lower): its station's height is its own at each
    frame – the seabed's coordinates, z 0 = the waterline."""
    sc, made = model(folder, "moving")
    if not paths._baked(sc):
        build(sc, made)
    zs = []
    for f in (int(sc.frame_start), 125, 225):
        sc.frame_set(f)
        update()
        it = cable(sc, made)
        rows = rows_now(sc, it)
        line = paths.shape_now(sc, it)
        assert rows[0]["kind"] == "START"
        assert rows[0]["z"] == pytest.approx(float(line[0][2]) - paths_sea.waterline(sc), abs=0.01), f
        zs.append(rows[0]["z"])
        tdp = next(r for r in rows if r["kind"] == "TDP")
        n = paths_sea.numbers(sc, it)
        assert tdp["pull"] == pytest.approx(n["bottom"], abs=1e-6)
        hang = next(r for r in rows if r["kind"] == "HANG")
        assert hang["pull"] == pytest.approx(n["top"], abs=1e-6)
    assert np.ptp(zs) > 1.0, zs


@pytest.mark.xfail(strict=True, reason="lay_stations._sea_stations names the hang-off once for the whole Build (the wheel "
                   "it leaves most often): at frame 1 the moving model's cable leaves the HORN, the row says 'SHEAVE' "
                   "(and values()['chute'] reads the SHEAVE's pull there)")
def test_the_hang_off_is_named_after_the_wheel_it_leaves_at_the_frame_shown(folder):
    """At the start of the animation the cable hangs off the HORN (the chute, before the hanger tilts)."""
    sc, made = model(folder, "moving")
    if not paths._baked(sc):
        build(sc, made)
    sc.frame_set(int(sc.frame_start))
    update()
    it = cable(sc, made)
    n = paths_sea.numbers(sc, it)
    rows = rows_now(sc, it)
    hang = next(r for r in rows if r["kind"] == "HANG")
    assert hang["label"] == f"where it leaves '{n['hang_off']}'", (hang["label"], n["hang_off"])


@pytest.mark.xfail(strict=True, reason="the touch-down station's s is item.length (lay_stations._sea_stations), so "
                   "cable_mark.place puts the ring at the end of the laid cable on the seabed – 66 m from the touch-down "
                   "on the moving model")
def test_the_red_mark_at_the_touch_down_when_it_is_the_tightest(folder):
    """0550 row 18: the ring stands at the tightest station – here the touch-down, at the frame it is tightest."""
    sc, made = model(folder, "moving")
    if not paths._baked(sc):
        build(sc, made)
    it = cable(sc, made)
    t = lay_stations.along_info(it)["tightest"]
    assert t["kind"] == "TDP", t
    sc.frame_set(int(t["frame"]))
    update()
    it = cable(sc, made)
    rows = rows_now(sc, it)
    cable_mark.forget()
    cable_mark.note(it, rows)
    got = cable_mark.place(sc, it)
    assert got is not None
    _top, tdp = paths_sea.tdp_world(sc, it)
    assert float(np.linalg.norm(np.array(got[0]) - np.array(tdp))) < 2.0, (got[0], tdp)


# =====================================================================================================================
# the lay line with vessel motion: heights and pulls per moment
# =====================================================================================================================

def test_with_vessel_motion_heights_and_pulls_change_per_moment(folder):
    sc, made = model(folder, "vessel")
    build(sc, made)
    it = cable(sc, made)
    tab = table(sc, it)
    F = len(tab["ok"])
    assert F > 200 and tab["pulls"] is not None
    st = tab["stations"]
    kinds = [x.kind for x in st]
    i_hang, i_tdp = kinds.index("HANG"), kinds.index("TDP")
    z_hang = st[i_hang].arr("z", F)
    assert np.ptp(z_hang) > 0.02, np.ptp(z_hang)               # the hang-off heaves with the vessel
    w_air = paths_sea.dry_weight(it)
    p0, ph = np.asarray(tab["pulls"][0]), np.asarray(tab["pulls"][i_hang])
    z0 = st[0].arr("z", F)
    ok = np.isfinite(p0) & np.isfinite(ph)
    assert ok.sum() > 0.9 * F
    assert np.allclose((p0 - ph)[ok], (w_air * G * (z0 - z_hang) / 1000.0)[ok], atol=1e-4)
    # the hang-off's height at a frame is where the hang-off is drawn then (seabed coordinates: z 0 = the waterline)
    for f in (int(sc.frame_start) + 30, int(sc.frame_start) + 170):
        sc.frame_set(f)
        update()
        it = cable(sc, made)
        rows = rows_now(sc, it)
        top, _tdp = paths_sea.tdp_world(sc, it)
        hang = rows[i_hang]
        assert hang["z"] == pytest.approx(float(top[2]) - paths_sea.waterline(sc), abs=0.02), (f, hang["z"], top)
        assert hang["pull"] == pytest.approx(paths_sea.numbers(sc, it)["top"], abs=1e-6)
        assert rows[i_tdp]["pull"] == pytest.approx(paths_sea.numbers(sc, it)["bottom"], abs=1e-6)


# =====================================================================================================================
# a CAD rope on its kind's rule: the model's own drum is not checked
# =====================================================================================================================

def test_a_cad_rope_on_its_kinds_rule_does_not_check_its_drum(folder):
    from fresing_render.blender import kinds
    sc, made = model(folder, "spool")
    it = sc.fresing.cables["Wire"]
    assert it.a_kind == "SPOOL"
    it.cable_kind = "ROPE"
    update()
    it = sc.fresing.cables["Wire"]
    it.size = "R64"                                     # a standard size far too thick for the model's own drum
    update()
    it = sc.fresing.cables["Wire"]
    paths.changed(sc, it)
    it = sc.fresing.cables["Wire"]
    assert kinds.mbr_by_rule(it)
    rows = rows_now(sc, it)
    assert rows[0]["kind"] == "SPOOL" and rows[0]["name"] == "Drum"
    assert rows[0]["r"] is not None and rows[0]["r"] < paths_sea.min_bend(it)
    assert rows[0]["checked"] is False and not rows[0]["low"]
    assert low_names(it) == [] and "smallest bend" not in it.problem, it.problem
    # a smallest bend typed by hand is the user's own number: the drum's inner turns are checked then
    it.mbr = 0.5
    update()
    it = sc.fresing.cables["Wire"]
    paths.changed(sc, it)
    it = sc.fresing.cables["Wire"]
    assert not kinds.mbr_by_rule(it)
    rows = rows_now(sc, it)
    assert rows[0]["checked"] is True and rows[0]["low"]
    assert ("SPOOL", "Drum") in low_names(it)
    assert "Drum" in it.problem or any(x["name"] == "Drum" for x in lay_stations.along_info(it)["low"])
