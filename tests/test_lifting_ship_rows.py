"""Task 0858e in Blender: the ship's six rows of 8 Lifting plan – when they are there, the study's example, what keeps a row from
green, the worst moment of a path, the clearance with the rope the winch pays out, Cancel, the plan sheet."""

from __future__ import annotations

import math

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import sea_winch_scenes as W  # noqa: E402
from ship_rows_scenes import SR, box_on, by, study  # noqa: E402,F401
from test_sling_steel_app import library as steel_library  # noqa: E402,F401
from test_lifting_sea import registered  # noqa: E402,F401
from fresing_render.core import lifting as L, lifting_path as P, lifting_ship as K  # noqa: E402

IDS = ["C11", "C12", "C13", "C14", "C15", "C16"]


def live(sc, ld=None):
    from fresing_render.blender import lifting_path as LP
    return by(LP.live_rows(sc, W.crane(sc), ld, force=True))


# ---- when they are there ---------------------------------------------------------------------------------------------

def test_only_a_crane_that_moves_with_a_ship_has_them(SR):
    """Vessel motion off, a crane on the quay: the rows of before, to the last digit, and no result keeps a word of it."""
    from fresing_render.blender import lifting_path as LP, vessel_motion as VM
    sc = W.on_deck()
    c, ld = W.crane(sc), box_on(sc)
    assert set(IDS) < set(live(sc, ld))
    VM.settings(sc).enabled = False
    VM.changed(sc)
    W.update()
    a = W.film(sc, 3.0, [(W.P, "Slew", 0.5, 2.0, 20.0)])
    LP.use_animation(sc, a.name)
    LP.check(sc, c, ld)                                          # (the film is built once: both look at the same one)
    with pytest.MonkeyPatch.context() as mp:                     # the plan without this module
        mp.setattr(SR, "stand", lambda *_a: None)
        LP.forget()
        was = [r.to_dict() for r in LP.live_rows(sc, c, ld, force=True)]
        old = LP.check(sc, c, ld, build=False)
    LP.forget()
    assert SR.stand(sc, c) is None and SR.live_key(sc, c) == ()
    now = [r.to_dict() for r in LP.live_rows(sc, c, ld, force=True)]
    new = LP.check(sc, c, ld, build=False)
    assert was == now and not {r["id"] for r in now} & set(IDS)
    assert old["rows"] == new["rows"] and old["moments"] == new["moments"] and old["key"] == new["key"] and "ship" not in new
    assert "Vessel motion is off" in SR.line(sc, c)              # (she stands on a ship: said, once)
    assert SR.sheet(sc, c, ld, LP.rows(sc)) is None


def test_a_crane_that_stands_still_beside_the_sea(SR):
    from fresing_render.blender import vessel_motion as VM
    sc = W.on_deck()
    c = W.crane(sc)
    assert SR.stand(sc, c).why == ""
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(SR.WS, "_stands", lambda j: (VM.rig_of(c.root), "STILL"))
        assert SR.stand(sc, c) is None
        mp.setattr(SR.WS, "_stands", lambda j: (None, "floats by itself"))
        rows = SR.live_rows(sc, c, None, force=True)
        assert [r.id for r in rows] == IDS and {r.status for r in rows} == {L.NOT_CHECKED}
        assert all("floats by itself" in r.words for r in rows)


# ---- the study's example ---------------------------------------------------------------------------------------------

def test_the_studys_rough_example_in_the_app_and_on_the_sheet(SR):
    """Study 0616: the boom's end ±2.17 m, Active leaves ±0.15 m – within 2 %. Passive: the study let the unit begin at rest and
    left the first 30 s out (±0.38 m, 82 % taken out); ten minutes of sea before the ten that count make it ±0.41 m (81 %)."""
    from test_lifting_ship import UNIT, cv95, lift
    unit = K.work_out(K.still(cv95()), lift(mode=K.PASSIVE, unit=UNIT)).left
    with study() as (sc, c, _by, look_at):
        for mode, left in (("PASSIVE", unit), ("ACTIVE", 0.150)):
            W.mode(sc, mode)
            rows, how = look_at()
            r = by(rows)
            assert r["C14"].measure == pytest.approx(left, rel=0.02), mode
            assert 1.0 - r["C14"].measure / 2.17 == pytest.approx(0.822 if mode == "PASSIVE" else 0.933, rel=0.02)
            assert f"±{left:.2f} m" in r["C14"].value
            assert "±2.1" in how["C14"] and f"±{left:.2f} m" in how["C14"]
        assert r["C13"].use == pytest.approx(1.50 / 2.0, rel=0.02)


# ---- never green without its numbers ---------------------------------------------------------------------------------

def test_what_is_not_entered_is_grey_and_says_where(SR):
    sc = W.on_deck("CALM")
    c, ld = W.crane(sc), None
    ld = box_on(sc)
    W.mode(sc, "ACTIVE")
    r = live(sc, ld)
    assert r["C14"].status == r["C15"].status == L.NOT_CHECKED
    assert "Limits at sea" in r["C14"].words and "Limits at sea" in r["C15"].words
    c.sea_allowed, c.sea_daf = 1.0, 1.5
    r = live(sc, ld)
    assert r["C14"].status == L.OK and r["C15"].status == L.OK
    lean = c.winch.off_lead
    c.winch.off_lead = 0.0
    r = live(sc, ld)
    if SR.WS is not None and lean > 0:
        assert r["C12"].status != L.OK and "Winch and leads" in r["C12"].words
    c.winch.off_lead = lean
    c.winch.speed = 0.0
    r = live(sc, ld)
    assert r["C13"].status == r["C14"].status == L.NOT_CHECKED and "rope speed" in r["C13"].words.lower()


def test_the_chart_is_read_for_the_sea_of_the_scene(SR):
    from fresing_render.blender import vessel_motion as VM
    sc = W.on_deck("CALM")
    c, ld = W.crane(sc), box_on(sc)
    hs = SR.sea(sc).hs
    assert 0.5 < hs < 1.6
    r = live(sc, ld)
    assert r["C11"].status != L.NOT_CHECKED and r["C1"].status != L.OK and "still water" in r["C1"].words
    c.hs = max(0.1, hs - 0.4)                                    # lower than the sea: the sea's counts, and it is said
    low = live(sc, ld)
    assert low["C11"].use == r["C11"].use and "the sea of the scene has" in low["C11"].words and low["C1"].status != L.OK
    c.hs = 1.5
    if hs < 1.45:
        high = live(sc, ld)
        assert high["C11"].use >= r["C11"].use and "entered at Waves, Hs" in high["C11"].words
    VM.settings(sc).strength = 50.0                              # half of the motion is no answer for this sea
    VM.changed(sc)
    W.update()
    half = live(sc, ld)
    assert all(half[k].status != L.OK for k in IDS) and "50 %" in half["C16"].words


# ---- along the path --------------------------------------------------------------------------------------------------

@pytest.fixture
def path(SR):
    from fresing_render.blender import lifting_path as LP
    sc = W.on_deck()
    c, ld = W.crane(sc), box_on(sc, hoist=3000.0)
    c.sea_allowed, c.sea_daf = 0.3, 1.3
    W.mode(sc, "ACTIVE")
    a = W.film(sc, 4.0, [(W.P, "Slew", 0.5, 2.0, 25.0), (W.P, "Hoist", 2.5, 1.5, -1500.0)])
    LP.use_animation(sc, a.name)
    return sc, c, ld, a, LP


def test_the_worst_moment_of_a_path_is_that_of_every_frame(path, SR):
    """Each row against the sums of ``core/lifting_ship`` at every single frame of the film, one after the other."""
    sc, c, ld, a, LP = path
    out = LP.check(sc, c, ld)
    r = by(LP.rows(sc))
    st = SR.stand(sc, c)
    look = SR.Look(sc, c, ld, st)
    at, _k, (f0, f1) = LP.reader(sc, c)
    with SR.WS.slack(sc):
        tips, hooks, _x = SR.WS._film_places(sc, [st.joint], int(f1))[st.joint.name]
    fps = 25.0
    speed = np.abs(np.gradient(np.linalg.norm(tips - hooks, axis=1))) * fps
    most = {k: -1.0 for k in IDS}
    lifts = [look.lift(at(float(f)), tips[f - 1], hooks[f - 1], speed[f - 1]) for f in range(1, int(f1) + 1, 4)] + [
        look.lift(at(r[k].t), tips[int(r[k].t) - 1], hooks[int(r[k].t) - 1], speed[int(r[k].t) - 1]) for k in ("C12", "C13", "C14")]
    for x in lifts:
        for q in K.rows(look.deck, x, limits=look.limits):
            if q.use is not None:
                most[q.check] = max(most[q.check], q.use)
    for k in ("C12", "C13", "C14", "C15"):
        assert r[k].use == pytest.approx(most[k], rel=1e-3), k
    assert out["ship"]["poses"] >= 60 and set(out["ship"]["how"]) == set(IDS)
    assert not LP.stale(sc)
    for name, v in (("sea_allowed", 0.1), ("sea_daf", 1.1), ("sea_stiffness", 90.0), ("hs", 1.0)):
        was = getattr(c, name)
        setattr(c, name, v)
        assert LP.stale(sc), name
        setattr(c, name, was)
        assert not LP.stale(sc), name


def test_a_path_checked_before_these_rows_asks_once_more(path):
    import json
    sc, c, ld, a, LP = path
    LP.check(sc, c, ld)
    d = json.loads(sc.fresing.lifting.path_result)
    # A result from before the full search has the same inputs but no sea check revision.
    key = json.loads(d["key"])
    key.remove("1013a")
    sc.fresing.lifting.path_result = json.dumps(dict(d, key=json.dumps(key)))
    assert LP.stale(sc)
    d["sees"] = 2
    sc.fresing.lifting.path_result = json.dumps(d)
    assert LP.stale(sc) and LP.older_words(sc) == LP.OLDER_SHIP_WORDS


def test_the_clearance_goes_with_the_hook_the_winch_moves(path):
    """The lowest place of the load over the deck at every frame: as Blender shows it."""
    from fresing_render.blender import lifting, winch_sea as WS
    sc, c, ld, a, LP = path
    LP.check(sc, c, ld)
    j = W.hoist(sc)
    n = j.name[len(lifting.prefix(c)):]
    rope = WS.rope(sc, c)
    off = []
    for f in (1, 20, 55, 90):
        sc.frame_set(f)
        W.update()
        v = lifting.values(sc, c)
        assert WS.with_rope(sc, c, v)[n] == pytest.approx(v[n] + rope(f / 25.0), abs=0.5)
        hook = np.array(lifting.to_world(c, lifting.rig_of(c).hook(WS.with_rope(sc, c, v))))
        up = np.array(c.root.matrix_world)[:3, 2]
        off.append(float((hook - np.array(j.motion.matrix_world.translation)) @ up))
    assert np.ptp(off) < 8e-3 and max(abs(rope(f / 25.0)) for f in range(1, 100)) > 100.0
    words = by(LP.rows(sc))["CLR"].words
    assert LP.SEA.WINCH not in words and "on Off" not in words


def test_cancel_keeps_the_still_lift_and_says_the_rest(path, SR):
    sc, c, ld, a, LP = path
    gen = LP.check_steps(sc, c, ld)
    share = [next(gen)]
    first = by(LP.rows(sc))
    assert all(first[k].status == L.NOT_CHECKED and "not looked at yet" in first[k].words for k in IDS)
    assert first["CLR"].status != L.OK and "are not looked at yet" in first["CLR"].words
    kept = sc.fresing.lifting.path_result
    gen.close()
    assert sc.fresing.lifting.path_result == kept and P.worst_of(LP.rows(sc)) != L.OK
    gen = LP.check_steps(sc, c, ld)
    try:
        while True:
            share.append(next(gen))
    except StopIteration as stop:
        out = stop.value
    assert share[1:] == sorted(share[1:]) and 0.0 <= min(share) and max(share) <= 1.0 and len(share) > 10
    assert [r["id"] for r in out["rows"]][-6:] == IDS


def test_a_change_while_the_check_runs_leaves_it_out_of_date(path):
    """The rows are those of the lift at the start; what the user changes meanwhile makes them old, never quietly right."""
    sc, c, ld, a, LP = path
    gen = LP.check_steps(sc, c, ld)
    for _ in range(4):
        next(gen)
    c.sea_allowed = 0.05
    with pytest.raises(StopIteration):
        while True:
            next(gen)
    assert LP.stale(sc)


def test_the_sheet_has_the_ship_the_winch_and_what_is_left_out(path, SR, tmp_path):
    pdfium = pytest.importorskip("pypdfium2")
    from fresing_render.blender import lifting_plan as PL
    sc, c, ld, a, LP = path
    c.use_range, c.range_first, c.range_last = True, math.radians(20.0), math.radians(300.0)
    x = c.areas.add()
    x.name, x.first, x.last = "Over the deckhouse", math.radians(150.0), math.radians(200.0)
    LP.check(sc, c, ld)
    got = PL.write_pdf(sc, str(tmp_path / "plan.pdf"), with_picture=False)
    doc = pdfium.PdfDocument(got["path"])
    text = " ".join(" ".join(p.get_textpage().get_text_range() for p in doc).split())
    for w in ("Chart at sea", "Rope lean", "Winch speed", "Left at the hook", "Peak weight", "Load's swing",
              "10 minutes of that sea", f"Hs {SR.sea(sc).hs:.2f} m", "splash zone", "Active, holds still against the seabed", "±0.30 m",
              "Over the deckhouse", "Outside the slew range"):
        assert w in text, w
    said = " ".join([r.words for r in LP.rows(sc)] + [x for row in SR.sheet(sc, c, ld, LP.rows(sc))["rows"] for x in row])
    for w in L.FORBIDDEN_WORDS:
        assert f" {w} " not in f" {said.lower()} " and f" {w} " not in f" {SR.AT_SEA.lower()} ", w
    st, _w = PL.steps(sc, c, ld)
    from fresing_render.core import lifting_drawing as LD
    dxf = LD.to_dxf(LD.plan_view(st[0], (180.0, 150.0)))
    assert dxf.count("SECTORS") >= 5 and "Over the deckhouse" in dxf


def test_a_passive_heave_unit_in_the_gear_is_never_green(SR):
    """How the load moves under it is not worked out: the weight for a moment stays grey."""
    sc = W.on_deck("CALM")
    c, ld = W.crane(sc), box_on(sc)
    c.sea_allowed, c.sea_daf = 1.0, 1.5
    assert live(sc, ld)["C15"].status == L.OK
    with pytest.MonkeyPatch.context() as mp:
        from fresing_render.blender import lifting_inhook as IH
        from fresing_render.blender import lifting_path as LP
        mp.setattr(IH, "heave_unit", lambda *_a: (object(), 1.0))
        LP.forget()                                             # (in the app the gear's own result changes with it)
        r = live(sc, ld)
    LP.forget()
    assert r["C15"].status == L.NOT_CHECKED and "heave unit" in r["C15"].words and "above the passive heave unit" in r["C14"].words


def test_a_lift_on_two_cranes_has_its_own_check(SR):
    sc = W.on_deck()
    c, ld = W.crane(sc), box_on(sc)
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(SR, "shared", lambda *_a: True)
        assert SR.live_rows(sc, c, ld, force=True) == []


def test_ships_of_the_list_and_a_crane_moved_to_another_one(SR):
    """Two vessels of the list, one turned: the rows are those of the ship the crane stands on now, turned as she lies, and an old
    check of the path is out of date."""
    from fresing_render.blender import build, lifting_deck as LDK
    from test_lifting_sea_sail import fleet
    sc, a, b, quay, ua, ub = fleet()
    c = W.crane(sc)
    st = SR.stand(sc, c)
    assert (st.uid, st.why) == (ua, "")
    first = by(SR.live_rows(sc, c, None, force=True))
    key = SR.live_key(sc, c)
    before = SR.sea(sc, st.ship)
    a.rotation_euler.z += math.radians(90.0)                    # she lies across: the waves meet her from another side
    W.update()
    turned = by(SR.live_rows(sc, W.crane(sc), None, force=True))
    now = SR.sea(sc, SR.stand(sc, W.crane(sc)).ship)
    print(before.words, "|", now.words, "|", first["C14"].value, turned["C14"].value)
    assert now.waves != before.waves and turned["C14"].measure != pytest.approx(first["C14"].measure, rel=0.02)
    c = W.crane(sc)
    deck = max((o for o in build.iter_parts(sc) if build.model_root_of(o) == b), key=lambda o: o.dimensions.x)
    LDK.stand_on(sc, c, deck)
    W.update()
    c = W.crane(sc)
    assert SR.stand(sc, c).uid == ub and SR.live_key(sc, c) != key
    second = by(SR.live_rows(sc, c, None, force=True))
    assert set(second) == set(IDS) and second["C14"].measure != pytest.approx(turned["C14"].measure, rel=0.02)
    assert "Anna" not in " ".join(r.words for r in second.values())


def test_a_crane_on_a_ship_that_sails_is_grey(SR):
    from test_lifting_sea_sail import fleet
    sc, *_ = fleet(line=True)
    r = by(SR.live_rows(sc, W.crane(sc), None, force=True))
    assert {x.status for x in r.values()} <= {L.NOT_CHECKED, L.RED, L.AMBER} and "She sails in the film" in r["C14"].words


def test_a_project_opened_again_keeps_the_rows(SR, tmp_path):
    from fresing_render.blender import lifting_path as LP
    sc = W.on_deck()
    c, ld = W.crane(sc), box_on(sc, hoist=3000.0)
    c.sea_allowed, c.sea_daf, c.sea_stiffness = 0.3, 1.3, 400.0
    W.mode(sc, "ACTIVE")
    a = W.film(sc, 3.0, [(W.P, "Slew", 0.5, 2.0, 15.0)])
    LP.use_animation(sc, a.name)
    LP.check(sc, c, ld)
    was, live_was = [r.to_dict() for r in LP.rows(sc)], [r.to_dict() for r in LP.live_rows(sc, c, ld, force=True)]
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "ship.blend"), check_existing=False)
    bpy.ops.wm.open_mainfile(filepath=str(tmp_path / "ship.blend"))
    sc = bpy.context.scene
    c = W.crane(sc)
    W.update()
    assert (c.sea_allowed, c.sea_daf, c.sea_stiffness) == (pytest.approx(0.3), pytest.approx(1.3), 400.0)
    assert [r.to_dict() for r in LP.rows(sc)] == was and not LP.stale(sc)
    live_now = [r.to_dict() for r in LP.live_rows(sc, c, sc.fresing.lifting.loads[0], force=True)]
    assert [r["status"] for r in live_now] == [r["status"] for r in live_was]
    for x, y in zip(live_now, live_was):
        assert x["use"] == (None if y["use"] is None else pytest.approx(y["use"], rel=1e-3)), x["id"]


def test_the_units_of_the_project_are_in_the_rows(SR):
    from fresing_render.core import units
    from units_feet import FEET
    sc = W.on_deck()
    c = W.crane(sc)
    c.sea_allowed = 0.3
    assert by(SR.live_rows(sc, c, None, force=True))["C14"].value.endswith(" m")
    old = units.current()
    try:
        units.set_current(FEET)
        assert by(SR.live_rows(sc, c, None, force=True))["C14"].value.endswith(" ft")
    finally:
        units.set_current(old)


def test_a_heavier_load_another_sea_is_seen_at_once(SR):
    """The rows of the pose are kept while nothing changes; the load's mass, the counterweight's chart, the sea are changes."""
    from fresing_render.blender import vessel_motion as VM
    sc = W.on_deck("CALM")
    c, ld = W.crane(sc), box_on(sc)
    n = SR.STATS["live"]
    a = live(sc, ld)
    live(sc, ld)
    assert SR.STATS["live"] == n + 1
    ld.mass_t = 1.0
    b = live(sc, ld)
    assert b["C11"].use > a["C11"].use * 1.3
    sc.fresing.sea_state = "ROUGH"
    VM.changed(sc)
    W.update()
    assert live(sc, ld)["C14"].measure > 2.0 * b["C14"].measure


def test_new_chain_size_counts_on_the_sea_chart_before_hanging_again(SR, steel_library, tmp_path):
    """Same 1 t wave chart, same pose. Two 2 m chains change from 2.2 to 80.28 kg/m."""
    import test_gear_rating_0833a_app as A
    import test_sling_steel_app as steel
    from test_lifting_0982 import _check
    from test_lifting_plan_app import _pdf_text
    from fresing_render.blender import deck_example as DE, lifting_path as LP
    _, _, GW, BL, PL, RG = A._m()
    table = steel._table()
    table["slings"]["chain"]["rows"].append(dict(grade=8, diameter=60, wll=112))
    steel.T._write(steel_library, table)
    BL.library(force=True)
    sc = W.on_deck("CALM")
    c = W.crane(sc)
    c.hs, c.sea_daf = 1.5, 1.5
    DE.set_to(sc, c, Slew=180., Main_boom=40., Knuckle=-45., Extension=1000., Hoist=1800.)
    BL.plan(sc).crane_index = list(BL.plan(sc).cranes).index(c)
    size = (1.6, 1., 1.)
    ld = BL.new_box(sc, size, 0.62, location=(1.90, -3.646, 0))
    W.update()
    GW.set_load(ld)
    g = A._two_slings(shackle=3.25, length=2)
    legs = [n for n in g.nodes if n["kind"] == "round_sling"]
    for n in legs:
        n.update(kind="chain", diameter=10, grade=8, wll=3.15)
    A._set(ld, g, [(-0.6, 0), (0.6, 0)], size)
    for n in legs:
        assert steel._pick(n["id"], diameter="10.0", grade="8") == {"FINISHED"}
    GW.put_on(bpy.context, ld)
    RG.hang(sc, c, ld)
    _check(sc, c)
    before = by(LP.live_rows(sc, c, ld, force=True))
    assert before["C11"].use == pytest.approx(0.7288)
    for n in legs:
        assert steel._pick(n["id"], diameter="60.0", grade="8") == {"FINISHED"}
    assert LP.stale(sc)
    after = by(LP.live_rows(sc, c, ld))
    forced = live(sc, ld)
    sheet = by(PL.info(sc, c, ld, "Now").rows)
    path = tmp_path / "lift.pdf"
    PL.write_pdf(sc, str(path), with_picture=False)
    text = _pdf_text(path.read_bytes())
    for rows in after, forced, sheet:
        assert rows["C1"].use == pytest.approx(1.04112)
        assert rows["C11"].use == pytest.approx(1.04112)
        assert rows["C11"].status == L.RED
    chart = text.split("(Chart at sea) Tj", 1)[1]
    assert "(104 %) Tj" in chart and "(73 %) Tj" not in chart


def test_calm_uses_the_next_column_even_within_five_centimetres(SR, tmp_path):
    from fresing_render.blender import lifting_plan as PL
    pdfium = pytest.importorskip("pypdfium2")
    sc = W.on_deck("CALM")
    c, ld = W.crane(sc), box_on(sc, mass=0.9)
    c.sea_daf = 1.5
    assert 1.02 < SR.sea(sc).hs < 1.03
    for hs in (1.0, 1.5, 1.03):
        c.hs = hs
        rows = live(sc, ld)
        assert rows["C1"].status == (L.NOT_CHECKED if hs == 1.0 else L.RED)
        assert rows["C11"].status == L.RED and rows["C11"].use == pytest.approx(1.03347, abs=0.0001)
    doc = pdfium.PdfDocument(PL.write_pdf(sc, str(tmp_path / "over.pdf"), with_picture=False)["path"])
    text = " ".join(" ".join(p.get_textpage().get_text_range() for p in doc).split())
    assert "Crane use red 103 %" in text and "Chart at sea red 103 %" in text
    assert "in waves of 1.03 m" in text and "Hs column 1.50 m" in text
    assert "0.90 t load + 0.03 t rigging + 0.10 t hook block" in text


def test_the_sea_chart_includes_the_block_on_the_printed_plan(SR, tmp_path, monkeypatch):
    from dataclasses import replace
    from fresing_render.blender import lifting, lifting_plan as PL
    pdfium = pytest.importorskip("pypdfium2")
    sc = W.on_deck("CALM")
    c, ld = W.crane(sc), box_on(sc, mass=0.9)
    c.hs, c.sea_daf = 1.03, 1.5
    charts = [replace(q, includes_hook_block=True) for q in lifting.charts_of(c)]
    monkeypatch.setattr(lifting, "charts_of", lambda _c: charts)
    rows = live(sc, ld)
    doc = pdfium.PdfDocument(PL.write_pdf(sc, str(tmp_path / "sea.pdf"), with_picture=False)["path"])
    text = " ".join(" ".join(p.get_textpage().get_text_range() for p in doc).split())
    assert "0.90 t load + 0.03 t rigging" in text
    assert "+ 0.10 t hook block" not in text and "chart includes the hook block" in text
    assert "Chart at sea amber 93 % 0.93 t 1.00 t" in text
    assert "Hs 1.03 m" in text and "Hs column 1.50 m" in text
    assert rows["C11"].use == pytest.approx(0.93347, abs=0.0001)


def test_typed_chart_height_and_a_fraction_over_it(SR, monkeypatch):
    """Blender stores 1.10 just above 1.10. Only the exact entry belongs on that column."""
    from dataclasses import replace
    from fresing_render.blender import lifting
    sc = W.on_deck("CALM")
    c, ld = W.crane(sc), box_on(sc, mass=0.9)
    charts = [replace(q, config=dict(q.config, hs=1.1)) if q.config.get("hs") == 1.0 else q
              for q in lifting.charts_of(c) if q.config.get("hs", 0) <= 1.5]
    monkeypatch.setattr(lifting, "charts_of", lambda _c: charts)
    c.hs = 1.1
    assert live(sc, ld)["C11"].status == L.OK
    assert "Hs column 1.10 m" in SR.live_how()["C11"]
    c.hs = 1.10001
    rows = live(sc, ld)
    assert rows["C11"].status == L.RED
    assert rows["C1"].status != L.OK
    assert "Hs column 1.50 m" in SR.live_how()["C11"]
    c.hs = 1.50001
    row = live(sc, ld)["C11"]
    assert row.status == L.RED and row.use is None


def test_neighbouring_poses_on_different_chart_rows_are_both_checked(SR, monkeypatch):
    """Two tips round to the same millimetre. The second just crosses 11 m."""
    sc = W.on_deck("CALM")
    c, ld = W.crane(sc), box_on(sc, mass=0.9)
    c.hs = 1.5
    vals = SR.lifting.values(sc, c)
    look = SR.Look(sc, c, ld, SR.stand(sc, c))
    foot = look._foot(vals, np.zeros(3))
    tips = foot + np.array([[10.9999, 0, 10], [11.0001, 0, 10]])
    film = SR.Film(tips, tips - [0, 0, 5], np.zeros(2))
    monkeypatch.setattr(SR, "film", lambda *_: film)
    monkeypatch.setattr(SR, "ends", lambda *_: [])
    monkeypatch.setattr(look, "_charts_at", lambda _: [L.Chart([10, 11, 12], [2000, 1500, 900], {"hs": 1.5})])
    monkeypatch.setattr(SR, "Look", lambda *_: look)
    got = SR.SP.run(SR.along(sc, c, ld, None, lambda _: vals, 1, 2))
    row = by(got["rows"])["C11"]
    assert (got["poses"], row.t, row.status) == (2, 2, L.RED)


def test_the_chart_cache_keeps_both_sides_of_a_boom_or_tilt_step(SR):
    from types import SimpleNamespace
    look = SR.Look.__new__(SR.Look)
    look._sets, look.setup = {}, {}
    look.rig = SimpleNamespace(boom_length=float, jib_length=lambda: None)
    look.charts = [L.Chart([8, 12], [m, m], {"boom": b, "hs": 1.5}) for b, m in [(12, 1500), (15, 900)]]
    assert [look._charts_at(b)[0].capacity[0] for b in (12, 12.00001)] == [1500, 900]
    look.rig = SimpleNamespace(frame=True, boom_angle=float)
    look.charts = [SR.LF.Table(tilt=[0, 2], moving=[1500, 900], hs=1.5)]
    assert [look._charts_at(t)[0].capacity[0] for t in (0.0499, 0.0501)] == [1500, 900]
