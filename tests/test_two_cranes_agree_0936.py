"""Task 0936: two cranes, the sea and slewing – the panel, Check, the sheets and the film say the same number, or "out of date".
Each test repeats one finding of ``tasks/0933/b/REVIEW-2nd.md`` (its number in the name). Every crane, ship and load is invented."""

from __future__ import annotations

import math
import re

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import multi_sea_scenes as M  # noqa: E402
import sea_winch_scenes as W  # noqa: E402
from test_lifting_sea import registered  # noqa: E402,F401


def heavier(sc, tonnes=5.6):
    from fresing_render.blender import lifting
    ld = next(x for x in lifting.plan(sc).loads if x.name == "Beam")
    ld.mass_t = tonnes
    W.update()
    return ld


# ---- 2 · the sheet ---------------------------------------------------------------------------------------------------

def test_2_the_sheet_prints_the_use_at_sea():
    from fresing_render.blender import lifting_multi as ML, lifting_multi_plan as MP
    from fresing_render.core import lifting_multi_sheet as S
    sc, it = M.example(True, "OFF")
    heavier(sc)
    ck = ML.check(sc, it)
    d = MP.data(sc, it, views=False)
    for r in it.cranes:
        k = r.crane
        sea = next(x for x in ck.rows[k] if x.id == "SEA")
        i = next(n for n, x in enumerate(d.worst[k]) if x.id == "SEA")
        cells = dict(zip([t for t, _w in S.WORST_COLS], S.worst_rows(d, k)[i]))
        print(k, cells, sea.words)
        assert cells["Use of chart"] == f"{sea.use * 100:.0f} %" and cells["Use of chart"] in sea.words
        assert cells["Share"] == cells["Worst value"] == S.t_text(sea.measure)
        assert S.STILL_SEA in " ".join(S.texts(S.crane_pdf(d, k)))


# ---- 3 · the share bars ----------------------------------------------------------------------------------------------

@pytest.mark.parametrize("what", ["hs", "counterweight", "outriggers", "mass", "contingency", "hook"])
def test_3_what_the_bars_are_made_from_makes_them_again(what):
    from fresing_render.blender import lifting, lifting_multi_table as T
    sc, it = M.example(True, "OFF")
    c = M.cranes(sc, it)[0]
    ld = next(x for x in lifting.plan(sc).loads if x.name == "Beam")
    T.refresh_if_stale(sc, it)
    was = T.readout(sc, it, 50.0)
    assert not T.stale(sc, it)
    if what == "hs":
        c.hs = 1.2
    elif what == "counterweight":
        c.counterweight = 1.0
    elif what == "outriggers":
        c.spread_from_pose, c.outriggers = False, 1.0
    elif what == "mass":
        ld.mass_t = 3.0
    elif what == "contingency":
        ld.contingency = 1.3
    else:
        c.hook_fixed = True
    if what != "hook":                                        # (this crane has no such hook: the project itself is not worked out)
        W.update()
    assert T.stale(sc, it), what
    if what != "hs":
        return
    assert T.refresh_if_stale(sc, it)
    now = T.readout(sc, it, 50.0)
    print(was, now)
    T.forget(it.uid)
    T.refresh_if_stale(sc, it)
    for a, b in zip(now, T.readout(sc, it, 50.0)):
        assert a[0] == b[0] and a[4] == b[4] and a[1:4] == pytest.approx(b[1:4], abs=1e-3)
    assert now[0][2] > 1.0 > was[0][2] and now[0][4] == "red"
    c.hs = 2.1
    T.refresh_if_stale(sc, it)
    assert math.isnan(T.readout(sc, it, 50.0)[0][2])


# ---- 4 · a slew step -------------------------------------------------------------------------------------------------

def slew_step(use_from, now=0.0, start=0.0):
    from fresing_render.blender import deck_example as DE, lifting_deck as LD
    sc = W.on_deck()
    c = W.crane(sc)
    DE.set_to(sc, c, Slew=now)
    a = W.film(sc, 6.0, [(W.P, "Slew", 1.0, 4.0, 60.0)])
    b = a.blocks[-1]
    b.use_from, b.from_angle = use_from, math.radians(start)
    here, there = LD.angle(sc, c, 0.0), LD.angle(sc, c, 60.0)
    mid = (here + 0.55 * (there - here)) % 360.0
    LD.add_area(sc, c, "Mast", mid - 5.0, mid + 5.0)
    W.update()
    return sc, a, b


def said(sc, a, b):
    from fresing_render.blender.steps import joint as J
    return J._no_go(sc, a, b, sc.fresing.joints[b.joint])


@pytest.mark.parametrize("use_from,now,start,passes", [
    (True, 0.0, 0.0, True), (False, 0.0, 0.0, True),
    (True, 0.0, 50.0, True), (True, 50.0, 0.0, False),      # From where it is: the joint counts, not the number of the field
    (False, 50.0, 0.0, True), (False, 0.0, 50.0, False)])
def test_4_a_slew_step_names_the_area_it_passes(use_from, now, start, passes):
    sc, a, b = slew_step(use_from, now, start)
    got = said(sc, a, b)
    assert ("Mast" in got) == passes, got
    W.bake(sc, a)
    from fresing_render.blender import lifting_deck as LD
    seen = [f for f in range(1, sc.frame_end + 1) if sc.frame_set(f) or "Mast" in LD.joint_state(sc, b.joint)]
    assert bool(seen) == passes
    assert said(sc, a, b) == got                               # a built film says the same at any frame


def test_4_it_starts_where_the_steps_before_leave_it():
    """An earlier step that is switched off does not count; one through a lead motion does; nor does a later one."""
    from fresing_render.blender import lead_motions
    sc, a, b = slew_step(True)
    first = a.blocks.add()
    first.kind, first.joint, first.start, first.duration, first.to_angle = "JOINT", a.blocks[1].joint, 0.0, 0.5, math.radians(50.0)
    b = a.blocks[1]
    assert said(sc, a, b) == ""
    first.enabled = False
    assert "Mast" in said(sc, a, b)
    lm = sc.fresing.lead_motions.add()
    lm.name = "Turn"
    r = lm.rows.add()
    r.joint, r.v0, r.v1, r.start, r.end = b.joint, 0.0, math.radians(50.0), 0.0, 100.0
    first.enabled, first.kind, first.lead = True, "LEAD", lm.name
    first.lead_use_from, first.lead_from, first.lead_to = False, 0.0, 100.0
    assert lead_motions.find(sc, "Turn") is not None
    assert said(sc, a, b) == ""


# ---- 5 · the winch's line --------------------------------------------------------------------------------------------

def hook_way(sc, it, frames):
    """{crane: (n,)}: the hooks' heights as Blender shows them."""
    from fresing_render.blender import winch_sea as WS
    js = {c.name: WS.hoist(sc, c) for c in M.cranes(sc, it)}
    out = {k: [] for k in js}
    for f in frames:
        sc.frame_set(f)
        for k, j in js.items():
            out[k].append(j.motion.matrix_world.translation.z)
    return {k: np.array(v) for k, v in out.items()}


@pytest.mark.parametrize("ashore", [False, True])
def test_5_the_winch_line_says_what_the_hooks_do_in_the_film(ashore):
    from fresing_render.blender import animation, vessel_motion as VM, winch_sea as WS
    sc, it = M.example(ashore, "ACTIVE")
    M.build(sc, it)
    ship = [c for c in M.cranes(sc, it) if c.sea_mode != "OFF"]
    said = {c.name: WS._NUMBERS[WS._names(sc, c)][1] for c in ship}
    lines = {c.name: WS.line(sc, c)[0] for c in ship}
    hangs = {r["crane"]: r["works"] for r in WS.LAST}
    frames = range(1, sc.frame_end + 1)
    sea = hook_way(sc, it, frames)
    animation.clear_keys(sc)
    for c in ship:
        c.sea_mode = "OFF"
    VM.settings(sc).enabled = False
    VM.changed(sc)
    M.quiet(sc)
    from fresing_render.blender import animation as A
    A.bake(sc, sc.fresing.animations[-1])
    still = hook_way(sc, it, frames)
    for k, n in said.items():
        at = hangs[k][1:-1]
        d = (sea[k] - still[k])[at]
        want = float(np.abs([d.max() - d.mean(), d.min() - d.mean()]).max())
        print(k, lines[k], "drawn ±", round(want, 4), at.sum(), "frames")
        assert n.hook == pytest.approx(want, abs=0.002)
        assert f"±{want:.2f}" in lines[k] or abs(n.hook - want) < 0.002
        assert ("while the load hangs" in lines[k]) == (not at.all())


# ---- 8 · the ship starts to move after Build -------------------------------------------------------------------------

@pytest.mark.parametrize("mode", ["OFF", "ACTIVE"])
def test_8_the_sea_switched_on_after_build_asks_for_a_new_one(mode):
    from fresing_render.blender import animation, lifting_multi_sea as MS, vessel_motion as VM
    sc, it = M.example(True, mode)
    VM.settings(sc).enabled = False
    VM.changed(sc)
    M.quiet(sc)
    M.build(sc, it)
    W.update()
    assert not sc.get(animation.STALE) and MS.up_to_date(sc)
    VM.settings(sc).enabled = True
    VM.changed(sc)
    W.update()
    assert animation.is_stale(sc) if hasattr(animation, "is_stale") else sc.get(animation.STALE)
    assert not MS.up_to_date(sc)
    M.build(sc, it)
    W.update()
    assert MS.up_to_date(sc) and not sc.get(animation.STALE)
    assert np.abs(M.look(sc, it, range(100, 241, 7))["leg"]).max() < M.NEAR


# ---- 10 · an A-frame beside the mouse --------------------------------------------------------------------------------

def test_10_an_a_frame_that_reaches_gives_its_load():
    from fresing_render.core import lift_place, lifting, lifting_frame as F, lifting_path as P
    from test_lifting_frame import file

    def spot(kg, hs=None, tilting=True):
        c = P.Checks(file(), F.tables_of(file()), P.Plan(load_kg=kg, contingency=1.0, hs=hs, tilting=tilting))
        v = {"Tilt": 0.0, "Hoist": 3000.0}
        return lift_place.at_point(c, v, (900.0, 0.0, 3223.0)), c.use(v)[1]
    s, row = spot(13000.0)
    text = [t for t, _ in lift_place.words(s)]
    print(text)
    assert text[1:] == ["capacity 12.0 t", "use 108 %"] and lift_place.words(s)[-1][1] == lifting.RED == row.status
    s, row = spot(4000.0, 1.0)
    assert lift_place.words(s)[-1] == ("use 50 %", lifting.OK) and s.use == row.use
    s, _row = spot(4000.0, 9.0)
    assert s.why == lift_place.NO_CAPACITY


# ---- the smaller points ----------------------------------------------------------------------------------------------

def test_the_wave_column_that_is_used_is_named():
    from fresing_render.blender import lifting_multi as ML
    sc, it = M.example(True, "OFF")
    c = M.cranes(sc, it)[0]
    c.hs = 1.2
    row = next(r for r in ML.check(sc, it).rows[c.name] if r.id == "SEA")
    print(row.words)
    assert "for waves of 1.5 m" in row.words and "1.2 m" not in row.words


@pytest.mark.parametrize("mode", ["OFF", "ACTIVE"])
def test_one_motion_of_the_hooks_everywhere(mode):
    from fresing_render.blender import lifting_multi as ML, lifting_multi_plan as MP, lifting_multi_sea as MS
    from fresing_render.core import lifting_multi_sheet as S
    sc, it = M.example(True, mode)
    for at in (0.0, 50.0, 80.0):
        M.slide(sc, it, at)
        ck = ML.check(sc, it)
        d = MP.data(sc, it, views=False)
        every = [MS.line(sc, it)[0]] + [r.words for v in ck.rows.values() for r in v if r.id == "BETWEEN"] + \
            [t for t in d.words if "against each other" in t]
        two = {tuple(re.findall(r"±\S+ m", t)) for t in every}
        assert len(every) == 4 and len(two) == 1, (at, two)
        short = MS.line(sc, it, short=True)[0]
        assert "half way" in every[0] and re.findall(r"± (\S+) m", short)
        assert "half way" in " ".join(S.texts(S.combined_pdf(d)))


def test_0961_between_samples_no_bar_hides_red():
    from fresing_render.blender import lifting_multi as ML, lifting_multi_table as T
    sc, it = M.example(True, "OFF")
    heavier(sc)
    T.refresh_if_stale(sc, it)
    lift = ML.core_lift(sc, it)
    missed = []
    for p in (1.67, 98.33, *np.linspace(.125, 99.875, 200)):
        m = lift.moment(p, exact=True)
        bars = T.readout(sc, it, p)
        assert len(bars) == len(lift.cranes)
        for k, _, use, _, status in bars:
            if (T._status(m, k) == "red" or use > 1) and status != "red":
                missed.append((p, k, use, status, T._use(m, k)))
    assert not missed, missed
