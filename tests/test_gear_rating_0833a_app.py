"""Task 0833a in the app (Blender as a Python module): the Lifting gear window, the sheet's gear list and the plan give
one answer for one load – and never an old one. The findings of study 0829 with their numbers, 240 random loads and
sets, and what changes after Put on the load."""

from __future__ import annotations

import json
import math
import random

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import test_lifting_rigging as T  # noqa: E402
import test_lifting_wrap_rigging as WR  # noqa: E402

from fresing_render.core import gear_points as GP  # noqa: E402
from fresing_render.core import lifting_set as LS  # noqa: E402

registered = T.registered
model = WR.model
G = 9.80665


def _m():
    from fresing_render.blender import gear_nodes as GN, gear_rating as RT, gear_window as GW, lifting as BL
    from fresing_render.blender import lifting_plan as PL, lifting_rig as RG
    return GN, RT, GW, BL, PL, RG


def _box(mass, g, at, size=(2.4, 1.6, 1.0), contingency=1.0, axis=(0.0, 1.0, 0.0), crane=True, cog=None):
    """A box load with the set ``g``, its points picked at ``at`` (x, y on the box's top)."""
    from mathutils import Vector
    GN, _RT, GW, BL, _PL, RG = _m()
    sc = T._new(None)
    c = T._crane(sc, "AT-100", (1.0, 12.0, 0.0)) if crane else None
    ld = BL.new_box(sc, size, mass, location=(6.0, 0.0, 0.0), name="Box")
    bpy.context.view_layer.update()
    sc.fresing.lifting.load_index = len(sc.fresing.lifting.loads) - 1
    ld.contingency = contingency
    if cog is not None:
        BL.ensure_marker(sc, ld).location = Vector((cog[0], cog[1], size[2] / 2))
    GW.set_load(ld)
    _set(ld, g, at, size, axis)
    return sc, c, ld


def _set(ld, g, at, size, axis=(0.0, 1.0, 0.0)):
    from mathutils import Vector
    GN, _RT, GW, _BL, _PL, RG = _m()
    ld.points.clear()
    GN.set_graph(ld, g)
    for i, (nid, (x, y)) in enumerate(zip(GP.numbered(GN.graph(ld)), at)):
        RG.add_point(ld.id_data, ld, ld.box, np.array(ld.box.matrix_world @ Vector((x, y, size[2]))))
        p = ld.points[len(ld.points) - 1]
        p.node, p.hole, p.plate = nid, 0.040, 0.020
        p.axis = axis[i] if isinstance(axis, list) else axis
    bpy.context.view_layer.update()


def _two_slings(wll=5.0, shackle=8.5, length=1.42):
    g = LS.Graph()
    h = g.add("crane_hook")
    for i in range(2):
        x, b, e = g.add("round_sling", wll=wll, length=length), g.add("shackle", wll=shackle, pin_d=0.03), g.add("lift_point")
        g.link(h, x, i)
        g.link(x, b)
        g.link(b, e)
    return g


def _window(ld):
    """(the hardest use the canvas shows, the summary's state, the summary)"""
    GN = _m()[0]
    GN.solve(GN.graph(ld), ld)
    g = GN.graph(ld)
    # (the spreader's own top slings are no item of the set: the summary line says them, in the window and on the sheet)
    uses = [u for n, (_s, u) in GN.STATE["res"].items() if u is not None and g.node(n) and g.kind(n) != "crane_hook"]
    return max(uses, default=0.0), GN.STATE["summary_state"], GN.STATE["summary"]


def _list(ld):
    gr = _m()[4].gear_of(ld)
    return max((i.use for i in gr.items if i.use is not None), default=0.0), gr


def _plan(ld):
    r = _m()[5].result(ld)
    return max((c["use"] for c in r["checks"] if c["use"] is not None), default=0.0), r


def _hang(sc, c, ld):
    T._above(sc, c, ld, 6.0)
    _m()[5].hang(sc, c, ld)


# ---------------------------------------------------------------------------------------------------------------------
# the findings

def test_contingency_counts_in_all_three(registered):
    """Finding 1: 6 t × 1.3 = 7.8 t on two 5 t slings. By hand each leg pulls 3.9 t / cos β = 5.57 t on the hook: 111 %.
    Before: 86 % in the window and the list, 111 % in the plan."""
    _GN, _RT, GW, _BL, _PL, _RG = _m()
    sc, c, ld = _box(6.0, _two_slings(), ((-1.0, 0.0), (1.0, 0.0)), contingency=1.3)
    GW.put_on(bpy.context, ld)
    assert GW.put_words(ld)[0] == ["The set carries 7.00 t – less than the load's 7.80 t (6 t × 1.3)", "bad"] or \
        tuple(GW.put_words(ld)[0]) == ("The set carries 7.00 t – less than the load's 7.80 t (6 t × 1.3)", "bad")
    use, state, text = _window(ld)
    assert round(use * 100) == 111 and state == "bad" and "load 7.8 t (6 t × 1.3)" in text
    _hang(sc, c, ld)
    leg = _plan(ld)[1]["legs"][0]
    assert leg["force"] / G == pytest.approx(7800 / 2 / math.cos(math.radians(leg["angle"])), rel=1e-3)
    use, state, _t = _window(ld)
    assert [round(x * 100) for x in (use, _list(ld)[0], _plan(ld)[0])] == [111, 111, 111] and state == "bad"
    assert _list(ld)[1].over


def test_a_basket_is_rated_at_its_own_angle(model):
    """Finding 2: the 1.15 t pipe in one basket, a 0.75 t web sling with its legs between 7° and 45°: EN 1492-1's factor
    is 1.4, not 2.0, so it may carry 1.05 t: 110 %. Before: 77 % and a tick in the window."""
    _GN, _RT, GW, _BL, _PL, RG = _m()
    g = LS.round_part_set(1, "web_sling", hitch="basket", wll=0.75, length=2.4, wraps=1)
    sc, c, ld, _pipe = WR._pipe_on_at40(model, g, xs=(0.0,), contingency=1.0, hang=False)
    GW.set_load(ld)
    put = GW.put_on(bpy.context, ld)
    assert put.rating.rating == pytest.approx(1.4 * 750.0) and put.blocked
    stored = GW._put(ld)
    assert list(stored["factors"].values()) == [pytest.approx(1.4)] and stored["angles"]
    use, state, _t = _window(ld)
    assert use == pytest.approx(1150 / 1050, abs=2e-3) and state == "bad"
    RG.hang(sc, c, ld)
    assert [round(x * 100) for x in (_window(ld)[0], _list(ld)[0], _plan(ld)[0])] == [110, 110, 110]


def test_a_tight_choke_and_a_steep_basket_are_not_greener_than_the_plan(model, monkeypatch):
    """The cases study 0829 suspected: a basket on a short sling (legs near 45°, over it: factor 1.0), a choke whose
    choke angle is under 120°, one or two slings, with and without contingency."""
    from fresing_render.blender import lifting_wrap as LWB
    from fresing_render.core import lifting_wrap as LWC
    real = LWC.choke_share
    _GN, RT, GW, _BL, _PL, RG = _m()
    g = LS.round_part_set(1, "round_sling", hitch="choke", wll=1.0, length=3.0)
    sc, c, ld, pipe = WR._pipe_on_at40(model, g, xs=(0.0,), contingency=1.0, hang=False)
    GW.set_load(ld)
    from mathutils import Vector
    bb = np.array([pipe.matrix_world @ Vector(c_) for c_ in pipe.bound_box])
    y, top = float(bb[:, 1].mean()), float(bb[:, 2].max())
    assert (real(120.0), real(100.0), real(85.0)) == (1.0, 0.87, 0.74)     # ASME B30.9
    seen, tried = set(), 0
    for n, hitch, kind, wll, length, cont, tight in [
            (1, "basket", "round_sling", 1.0, 2.38, 1.0, None), (1, "basket", "round_sling", 0.75, 2.45, 1.2, None),
            (1, "choke", "web_sling", 1.0, 2.05, 1.0, None), (1, "choke", "round_sling", 1.5, 6.0, 1.3, None),
            (2, "choke", "round_sling", 1.0, 3.2, 1.1, None), (2, "choke", "web_sling", 1.0, 5.0, 1.0, None),
            (2, "basket", "round_sling", 0.5, 4.1, 1.25, None), (2, "basket", "web_sling", 0.5, 6.0, 1.0, None),
            (1, "choke", "round_sling", 1.5, 3.0, 1.0, 100.0), (1, "choke", "round_sling", 2.0, 4.0, 1.2, 85.0),
            (2, "choke", "round_sling", 1.0, 5.0, 1.0, 100.0)]:
        if ld.rig_state != "NONE":
            GW.take_off(sc, ld)
        ld.contingency = cont
        ld.wraps.clear()
        g = LS.round_part_set(n, kind, hitch=hitch, wll=wll, length=length)
        # (round this pipe every choke balances near 120°: a tighter one is given to the rating as the solver would)
        monkeypatch.setattr(LWC, "choke_share", lambda a, tight=tight: real(tight if tight is not None else a))
        RT.forget()
        _m()[0].set_graph(ld, g)
        for nid, x in zip(LWB.end_ids(_m()[0].graph(ld)), (0.0,) if n == 1 else (-1.2, 1.2)):
            LWB.pick_ray(sc, ld, nid, (x, y, top + 0.3), (0.0, 0.0, -1.0))
        try:
            h, used = RG.solve(sc, c, ld)
        except ValueError as exc:                       # the sling is too short to go round
            print("refused:", hitch, length, exc)
            continue
        r = RG.results(sc, h, used, ld)
        plan = max(x["use"] for x in r["checks"])
        use, state, text = _window(ld)
        tried += 1
        seen.add((hitch, round(r["wraps"][0]["factor"], 2)))
        if not _m()[0].STATE["summary"].startswith("Rating "):       # legs over 60°: not rated at all, red
            assert state == "bad" and _list(ld)[1].problem, text
            continue
        assert use >= plan - 5e-3, (hitch, kind, wll, length, text, r["wraps"][0]["words"])
        assert _list(ld)[0] == pytest.approx(use, abs=1e-6)
        assert not (state == "ok" and any(x["status"] == "red" for x in r["checks"])), text
    assert tried >= 9 and len(seen) >= 4 and {("choke", 0.7), ("choke", 0.59)} <= seen, seen


def test_a_spreader_counts_for_the_slings_above_it(registered):
    """Finding 3 in the app: a 350 kg frame on two 3.15 t chain legs, 4.6 t below: the window and the list count 4.95 t
    on them, as the plan's C2 row."""
    _GN, _RT, GW, _BL, _PL, _RG = _m()
    at = ((-1.0, -0.6), (1.0, -0.6), (1.0, 0.6), (-1.0, 0.6))
    sc, c, ld = _box(4.6, LS.template("frame on 2 legs", shackle=None), at)
    GW.put_on(bpy.context, ld)
    use, _s, _t = _window(ld)
    g = _m()[0].graph(ld)
    top = [n["id"] for n in g.nodes if n["kind"] == "chain" and g.kind(g.children(n["id"])[0]) == "spreader"]
    got = [_m()[0].STATE["res"][x][1] for x in top]
    assert min(got) >= 4950 / 1.4 / 3150 - 1e-6
    _hang(sc, c, ld)
    c2 = next(x for x in _plan(ld)[1]["checks"] if x["check"] == "C2")
    assert _window(ld)[0] >= c2["use"] - 1e-3 and _list(ld)[0] >= c2["use"] - 1e-3


def test_a_shackle_pulled_sideways_lowers_the_window_and_the_list(registered):
    """Finding 4: 3.6 t on two 4.75 t shackles whose pins lie along the legs' lean (about 42° out of their plane: 70 %,
    the shackle makers' table). By hand 4.75 × 0.7 = 3.325 t, and Put on said so; the window said 6.65 t and a tick."""
    _GN, _RT, GW, _BL, _PL, _RG = _m()
    _sc, _c, ld = _box(3.6, _two_slings(shackle=4.75), ((-1.0, 0.0), (1.0, 0.0)), axis=(1.0, 0.0, 0.0))
    GW.put_on(bpy.context, ld)
    assert GW._put(ld)["rating"] == pytest.approx(0.7 * 4750.0)
    use, state, text = _window(ld)
    assert state == "bad" and text.startswith("Rating 3.33 t") and use == pytest.approx(3600 / 3325, abs=1e-3)
    assert _list(ld)[0] == pytest.approx(use) and _list(ld)[1].summary == text


# ---------------------------------------------------------------------------------------------------------------------
# never an old tick

def test_a_changed_load_never_keeps_its_tick(registered):
    """Finding 5: 3 t, put on, a tick; then the mass is typed as 12 t with the window closed. Before: the tick and "load
    3 t" stayed until something in the set changed."""
    from mathutils import Vector
    GN, RT, GW, BL, _PL, _RG = _m()
    sc, _c, ld = _box(3.0, _two_slings(), ((-1.0, 0.0), (1.0, 0.0)))
    GW.put_on(bpy.context, ld)
    assert GN.summary_now()[1:] == ("CHECKMARK", False) and GW.put_current(ld)
    ld.mass_t = 12.0
    assert GN.STATE["summary_state"] == "bad" and "load 12 t" in GN.summary_now()[0]
    assert GW.put_words(ld) == [GW.OLD_PUT] and GW.state_of(ld) != "ok"
    ld.mass_t = 3.0
    assert GN.summary_now()[1:] == ("CHECKMARK", False) and GW.put_current(ld)
    ld.contingency = 2.0                                # 6 t on 7 t: amber
    assert GN.summary_now()[1:] == ("ERROR", False) and "(3 t × 2)" in GN.summary_now()[0]
    ld.contingency = 1.0
    # the CoG pulled to one side: nothing of the app is told – the drawing notices, shows no tick, and it is worked out
    before = GN.STATE["summary"]
    BL.ensure_marker(sc, ld).location = Vector((0.9, 0.0, 0.5))
    bpy.context.view_layer.update()
    assert not RT.fresh()
    text, icon, _alert = GN.summary_now()
    assert icon != "CHECKMARK" and text != before and "Not checked" in text
    RT._TIMER["at"] = 0.0                               # (the mouse has rested)
    RT.settle()
    assert RT.fresh() and GN.summary_now()[0] != before
    assert GW.put_words(ld) == [GW.OLD_PUT]
    # the "3 / 4 legs" rule is part of it too
    k = RT.key(ld)
    ld.leg_mode = "EQUALISED"
    assert not RT.same(k, RT.key(ld)) and RT.fresh()


def test_another_load_never_shows_the_last_one_s_numbers(registered):
    GN, _RT, GW, BL, _PL, _RG = _m()
    sc, _c, ld = _box(3.0, _two_slings(), ((-1.0, 0.0), (1.0, 0.0)))
    GW.put_on(bpy.context, ld)
    first = ld.name
    two = BL.new_box(sc, (1.0, 1.0, 1.0), 30.0, location=(20.0, 0.0, 0.0), name="Heavy")
    GN.set_graph(two, _two_slings())
    GW.set_load(two)
    assert "load 30 t" in GN.STATE["summary"] and GN.STATE["summary_state"] == "bad"
    GW.set_load(sc.fresing.lifting.loads[first])
    assert "load 3 t" in GN.STATE["summary"] and GN.STATE["summary_state"] == "ok"


def test_an_undrawn_set_has_no_tick(registered):
    """Before the points are picked nobody knows the legs' angles: the numbers at 30° are said to be that, without a tick
    or a green dot – but red stays red."""
    GN, _RT, GW, _BL, _PL, _RG = _m()
    _sc, _c, ld = _box(1.0, _two_slings(), ())
    use, state, text = _window(ld)
    assert 0 < use < 0.8 and state == "" and "legs taken at 30°" in text
    assert all(s == "idle" for s, _u in GN.STATE["res"].values())
    assert "legs taken at 30°" in _list(ld)[1].summary
    ld.mass_t = 20.0
    assert GN.STATE["summary_state"] == "bad"


def test_what_cannot_be_checked_is_said(registered):
    """A shackle without a WLL; two hooks on one load."""
    GN, RT, GW, _BL, _PL, _RG = _m()
    g = _two_slings()
    del next(n for n in g.nodes if n["kind"] == "shackle")["wll"]
    _sc, _c, ld = _box(2.0, g, ((-1.0, 0.0), (1.0, 0.0)))
    GW.put_on(bpy.context, ld)
    _u, state, text = _window(ld)
    assert state == "" and "Not checked: the shackle" in text and "has no WLL" in text
    assert _list(ld)[1].summary == text
    assert any("has no WLL" in w for w, _s in GW.put_words(ld))
    g = LS.Graph()
    for _i in range(2):
        h, s, e = g.add("crane_hook"), g.add("round_sling", wll=5.0, length=3.0), g.add("lift_point")
        g.link(h, s)
        g.link(s, e)
    GN.set_graph(ld, g)
    GN.solve(GN.graph(ld), ld)
    assert GN.STATE["summary"].startswith(RT.SEVERAL) and GN.STATE["summary_state"] != "ok"
    assert _list(ld)[1].problem == RT.SEVERAL


# ---------------------------------------------------------------------------------------------------------------------
# what the independent tester found (green ticks a hand calculation calls red)

def _quad(wll, length):
    g = LS.Graph()
    q = g.add("quad_set", wll=50.0)
    g.link(g.add("crane_hook"), q)
    for i in range(4):
        a, e = g.add("round_sling", wll=wll, length=length), g.add("lift_point")
        g.link(q, a, i)
        g.link(a, e)
    return g


QUAD_AT = ((-1.0, -0.6), (-1.0, 0.6), (1.0, 0.6), (1.0, -0.6))


def test_a_cog_moved_while_the_load_hangs(registered):
    """5 t on two 4.5 t legs of 3 m, the CoG moved from the middle to 1.05 m of 1.1 m: the near leg carries nearly all of
    it, 103 %. The plan's stamp does not see the CoG, so the old pulls stood with a tick (79 %)."""
    from mathutils import Vector
    GN, RT, GW, BL, _PL, _RG = _m()
    sc, c, ld = _box(5.0, _two_slings(wll=4.5, shackle=8.5, length=3.0), ((-1.1, 0.0), (1.1, 0.0)))
    GW.put_on(bpy.context, ld)
    _hang(sc, c, ld)
    BL.ensure_marker(sc, ld).location = Vector((1.05, 0.0, 0.5))
    bpy.context.view_layer.update()
    use, state, text = _window(ld)
    assert use > 1.0 and state == "bad", text
    assert _list(ld)[1].over


def test_a_library_spreader_weighs_its_tonnes_at_rest(registered):
    """LF-20 (1.4 t) hung by its own 3 m top slings, 2.3 t on four 1.7 t slings: (2300 + 1400) / 2 / cos β on 1.7 t =
    119 %. ``place_spreader`` read the library's 1.4 t as 1.4 kg."""
    from fresing_render.core import lifting_snap as SN
    g = LS.Graph()
    sp = g.add("spreader", ref="builtin:LF-20", top_length=3.0)
    g.link(g.add("crane_hook"), sp)
    eyes = LS.spreader_bottom(g.node(sp))
    for i in range(4):
        a, e = g.add("round_sling", wll=1.7, length=1.5), g.add("lift_point")
        g.link(sp, a, i)
        g.link(a, e)
    at = [(float(p[0]), float(p[1])) for p in eyes[:4]]
    size = (2.2 * max(abs(x) for x, _y in at), 2.2 * max(abs(y) for _x, y in at), 1.0)
    _sc, _c, ld = _box(2.3, g, at, size=size, crane=False)
    hang = _m()[1].place(ld, _m()[0].graph(ld), 2300.0).hang
    top = [lg for lg in hang.legs if lg.at_hook]
    up = sum(lg.force * math.cos(math.radians(lg.angle)) for lg in top) / G
    assert up == pytest.approx(2300 + 1400, rel=5e-3)
    _use, state, text = _window(ld)
    assert state == "bad" and "own top slings" in text
    assert SN is not None


def test_leg_lengths_typed_in_rigging_count(registered):
    """The Leg lengths of 8 Lifting plan > Rigging, which Hang on the hook takes: 1.05 m legs to points 1 m out stand at
    72° – not rated; at 1.35 m 48°, factor 1.0: 109 % of 5 t. Before: the set's own 1.8 m legs and a tick."""
    GN, _RT, GW, _BL, _PL, _RG = _m()
    _sc, _c, ld = _box(5.45, _two_slings(wll=5.0, shackle=8.5, length=1.8), ((-1.0, 0.0), (1.0, 0.0)))
    GW.put_on(bpy.context, ld)
    assert _window(ld)[1] == "ok" and GW.put_current(ld)
    for p in ld.points:
        p.length = 1.05
    use, state, text = _window(ld)
    assert state == "bad" and "Not checked: the legs' lengths" in text, text
    assert not GW.put_current(ld)
    for p in ld.points:
        p.length = 1.35
    use, state, text = _window(ld)
    assert use == pytest.approx(5450 / 5000, abs=2e-3) and state == "bad", text
    GW.put_on(bpy.context, ld)                          # the set's own again
    assert _window(ld)[1] == "ok"


def test_flatter_legs_on_the_hook_and_their_shackles(registered):
    """Hung with 1.375 m legs: over 45° (EN's factor 1.0) – 5.3 t on 5 t. And with 1.3 m legs the shackles' pins along the
    lean: over 45° out of their plane, 50 %: 3.1 t."""
    _GN, _RT, GW, _BL, _PL, _RG = _m()
    sc, c, ld = _box(5.3, _two_slings(wll=5.0, shackle=8.5, length=1.8), ((-1.0, 0.0), (1.0, 0.0)))
    GW.put_on(bpy.context, ld)
    for p in ld.points:
        p.length = 1.375
    _hang(sc, c, ld)
    use, state, text = _window(ld)
    assert use == pytest.approx(5300 / 5000, abs=2e-3) and state == "bad", text
    sc, c, ld = _box(3.1, _two_slings(wll=8.0, shackle=4.75, length=2.6), ((-1.0, 0.0), (1.0, 0.0)), axis=(1.0, 0.0, 0.0))
    GW.put_on(bpy.context, ld)
    for p in ld.points:
        p.length = 1.3
    _hang(sc, c, ld)
    use, state, text = _window(ld)
    assert use >= 2426 / (4750 * 0.5) - 5e-3 and state == "bad", text


def test_the_hook_s_own_wll_counts(registered):
    """12 t on a 10 t hook under slings for 28 t: 120 %, no tick."""
    GN, _RT, GW, _BL, _PL, _RG = _m()
    g = _two_slings(wll=20.0, shackle=20.0, length=2.0)
    g.starts()[0]["wll"] = 10.0
    _sc, _c, ld = _box(12.0, g, ((-1.0, 0.0), (1.0, 0.0)))
    GW.put_on(bpy.context, ld)
    _use, state, text = _window(ld)
    assert state == "bad" and "carries 12.00 t: 120 % of its WLL" in text, text
    assert _list(ld)[1].over and GW.state_of(ld) == "bad"


def test_a_removed_or_renamed_load_leaves_no_tick(registered):
    GN, RT, GW, BL, _PL, _RG = _m()
    sc, _c, ld = _box(3.0, _two_slings(), ((-1.0, 0.0), (1.0, 0.0)))
    GW.put_on(bpy.context, ld)
    assert GN.summary_now()[1] == "CHECKMARK"
    two = BL.new_box(sc, (1.0, 1.0, 1.0), 30.0, location=(20.0, 0.0, 0.0), name="Second")
    GN.set_graph(two, _two_slings())
    GW.set_load(sc.fresing.lifting.loads["Box"])
    GN.solve(GN.graph(sc.fresing.lifting.loads["Box"]), sc.fresing.lifting.loads["Box"])
    BL.remove_load(sc, sc.fresing.lifting.loads["Box"])
    assert not RT.fresh() and GN.summary_now()[1] != "CHECKMARK"
    RT._TIMER["at"] = 0.0
    RT.settle()
    assert "load 30 t" in GN.summary_now()[0] and GN.STATE["summary_state"] == "bad"


def test_two_pieces_in_one_leg_both_carry_its_pull(registered):
    """Sling – shackle – sling in each leg, 2.2 t with the CoG 0.1 m from one point: 2.12 t through that whole leg, on its
    2 t upper sling (or a 2 t shackle between) 106 %."""
    for up, mid in ((2.0, 20.0), (20.0, 2.0)):
        g = LS.Graph()
        h = g.add("crane_hook")
        for i in range(2):
            a, s, b, e = (g.add("round_sling", wll=up, length=1.0), g.add("shackle", wll=mid),
                          g.add("round_sling", wll=5.0 if up == 2.0 else 20.0, length=8.0), g.add("lift_point"))
            g.link(h, a, i)
            g.link(a, s)
            g.link(s, b)
            g.link(b, e)
        _sc, _c, ld = _box(2.2, g, ((-1.5, 0.0), (1.5, 0.0)), size=(3.6, 1.6, 1.0), cog=(1.4, 0.0), crane=False)
        use, state, text = _window(ld)
        assert use == pytest.approx(2.12 / 2.0, abs=0.01) and state == "bad", text


def test_the_cog_beside_the_middle_of_four_legs(registered):
    """The plan's "3 / 4 legs" rule takes the CoG in the middle; the window keeps its number and says the rest. By hand:
    4.2 t, the CoG halfway to a corner: the pair over that diagonal carries it alone 75 : 25 – 3.15 t / cos 10° on 3 t =
    107 %. Equalised and nearly over a corner the shares cannot be equal at all."""
    _GN, _RT, GW, _BL, _PL, _RG = _m()
    _sc, _c, ld = _box(4.2, _quad(3.0, 4.0), QUAD_AT, cog=(0.5, 0.3), crane=False)
    use, state, text = _window(ld)
    assert use < 0.8 and state == "bad" and "one leg can have to carry 3.20 t, 107 %" in text, text
    GW.put_on(bpy.context, ld)
    assert GW.state_of(ld) == "bad"
    _sc, _c, ld = _box(4.9, _quad(3.0, 4.0), QUAD_AT, cog=(0.8, 0.48), crane=False)
    ld.leg_mode = "EQUALISED"
    _use, state, text = _window(ld)
    assert state == "bad", text
    _sc, _c, ld = _box(3.0, _quad(3.0, 4.0), QUAD_AT, crane=False)       # in the middle: nothing to say, a tick
    assert _window(ld)[1] == "ok"


def _frame(eyes, drop, length, mass, up=None, up_length=3.0, shackle=None):
    """A frame over ``eyes`` with a sling (and shackle) at each, on four slings of WLL ``up`` or on its own."""
    g = LS.Graph()
    h = g.add("crane_hook")
    if up:
        top = [[-0.9, -0.5, 0.15], [0.9, 0.5, 0.15], [-0.9, 0.5, 0.15], [0.9, -0.5, 0.15]]
    else:
        top = [[0.0, 0.0, 0.15]]
    sp = g.add("spreader", wll=50.0, mass=mass, height=0.3, top=top, bottom=[[x, y, -0.15] for x, y in eyes],
               cog=[0.0, 0.0, 0.0])
    if up:
        for i in range(4):
            a = g.add("round_sling", wll=up, length=up_length)
            g.link(h, a, i)
            g.link(a, sp)
            g.links[-1]["in"] = i
    else:
        g.link(h, sp)
    for j in range(len(eyes)):
        a, e = g.add("round_sling", wll=drop, length=length), g.add("lift_point")
        g.link(sp, a, j)
        if shackle:
            s = g.add("shackle", wll=shackle)
            g.link(a, s)
            a = s
        g.link(a, e)
    return g


EYES = [(x, y) for x in (-0.6, 0.6) for y in (-0.6, 0.6)]
WIDE = [(x * 1.35 / 0.6, y) for x, y in EYES]


def test_leg_lengths_typed_under_a_spreader(registered):
    """Drops from eyes 0.6 m out to holes 1.35 m out, typed 0.9 m: asin(0.75 / 0.9) = 56.4°; two of four carry 1.8 t:
    3255 kg on 2.5 t = 130 %, as the plan's row once it hangs. Put on writes the set's own lengths again."""
    _GN, _RT, GW, _BL, _PL, _RG = _m()
    sc, c, ld = _box(3.6, _frame(EYES, 2.5, 2.4, 200.0, up=20.0), WIDE, size=(3.4, 1.6, 1.0))
    GW.put_on(bpy.context, ld)
    assert _window(ld)[1] == "ok"
    for p in ld.points:
        p.length = 0.9
    use, state, text = _window(ld)
    assert use == pytest.approx(1800 / math.cos(math.radians(56.44)) / 2500, abs=5e-3) and state == "bad", text
    _hang(sc, c, ld)
    assert _window(ld)[0] == pytest.approx(use, abs=5e-3)


def test_shackles_under_a_spreader_at_other_lengths(registered):
    """The same, 1.05 m: 45.6° out of the shackles' plane, share 50 % – 2 t / cos 45.6° on 4.75 t × 0.5 = 120 % or worse."""
    _GN, _RT, GW, _BL, _PL, _RG = _m()
    _sc, _c, ld = _box(4.0, _frame(EYES, 20.0, 2.4, 200.0, shackle=4.75), WIDE, size=(3.4, 1.6, 1.0), axis=(1.0, 0.0, 0.0))
    GW.put_on(bpy.context, ld)
    for p in ld.points:
        p.length = 1.05
    use, state, text = _window(ld)
    assert use >= 1.2 and state == "bad", text


def test_a_tilted_frame_on_four_slings(registered):
    """3.6 t + 350 kg, the CoG halfway to a corner: the frame tilts, two slings over the diagonal stand at 18.8° and 43.2°
    and hold it alone: 3950 · sin 43.2° / sin 62.0° = 3.06 t on 3 t = 102 %."""
    eyes = [(x, y) for x in (-1.0, 1.0) for y in (-0.6, 0.6)]
    _sc, _c, ld = _box(3.6, _frame(eyes, 20.0, 2.0, 350.0, up=3.0, up_length=2.0), eyes, cog=(0.5, 0.3), crane=False)
    _use, state, text = _window(ld)
    assert state == "bad" and "one leg can have to carry 3.05 t, 102 %" in text, text


def test_four_slings_round_a_part_with_the_cog_beside_the_middle(model):
    """Four chokes of 1.2 t at -1.4, 0.1, 0.5 and 1.4 m along the pipe, its CoG at 0.3 m, 1.15 t: A and C can carry it
    alone, C (0.3 + 1.4) / 1.9 = 89.5 % = 1.03 t on 1.2 x 0.8 = 0.96 t: over. Before: 76 % and a tick."""
    _GN, _RT, GW, BL, _PL, _RG = _m()
    g = LS.Graph()
    q = g.add("quad_set", wll=50.0)
    g.link(g.add("crane_hook"), q)
    for i in range(4):
        a = g.add("round_sling", wll=1.2, length=6.0)
        e = g.add("round_part", name="ABCD"[i], hitch="choke", wraps=1, turn=0.0, pads=False)
        g.link(q, a, i)
        g.link(a, e)
    sc, _c, ld, _pipe = WR._pipe_on_at40(model, g, xs=(-1.4, 0.1, 0.5, 1.4), contingency=1.0, hang=False)
    ld.mass_t = 1.15
    GW.set_load(ld)
    BL.ensure_marker(sc, ld)
    at = ld.marker.matrix_world.copy()
    at.translation.x += 0.3
    ld.marker.matrix_world = at
    bpy.context.view_layer.update()
    _use, state, text = _window(ld)
    assert state == "bad" and "one leg can have to carry 1.0" in text and " 10" in text.split("carry")[1], text


# ---------------------------------------------------------------------------------------------------------------------
# random loads and sets

def _random_case(rng):
    """(set, points on the box, box size, mass t, contingency, CoG, pin axes)."""
    size = (rng.uniform(1.6, 3.2), rng.uniform(1.0, 2.0), 1.0)
    n = rng.choice((2, 2, 3, 4, 4))
    fx, fy = size[0] * rng.uniform(0.25, 0.48), size[1] * rng.uniform(0.25, 0.48)
    at = {2: [(-fx, 0.0), (fx, 0.0)], 3: [(-fx, -fy), (fx, -fy), (0.0, fy)],
          4: [(-fx, -fy), (fx, -fy), (fx, fy), (-fx, fy)]}[n]
    how = rng.choice(("legs", "legs", "spreader", "frame"))
    g = LS.Graph()
    top = g.add("crane_hook")
    kind = rng.choice(("round_sling", "chain", "wire"))
    wll = rng.choice((2.0, 3.0, 5.0))
    length = rng.uniform(1.4, 4.0)
    if how != "legs":
        eyes = [[0.9 * x, 0.9 * y, -0.15] for x, y in at]
        sp = g.add("spreader", wll=rng.choice((5.0, 10.0)), mass=rng.choice((120.0, 350.0, 900.0)), height=0.3,
                   top=[[-0.6, 0.0, 0.25], [0.6, 0.0, 0.25]], bottom=eyes, cog=[0.0, 0.0, 0.0],
                   **({"top_length": rng.uniform(1.0, 3.0)} if how == "spreader" else {}))
        if how == "frame":
            tl = rng.uniform(1.0, 3.0)
            for i in range(2):
                u = g.add(kind, wll=wll, length=tl, diameter=16)
                g.link(top, u, i)
                g.link(u, sp)
                g.links[-1]["in"] = i
        else:
            g.link(top, sp)
        top = sp
    for i in range(n):
        a = g.add(kind, wll=wll, length=length, diameter=16)
        g.link(top, a, i)
        if rng.random() < 0.7:
            s = g.add("shackle", wll=rng.choice((3.25, 4.75, 8.5)))
            g.link(a, s)
            a = s
        e = g.add("lift_point")
        g.link(a, e)
    cog = (rng.uniform(-0.3, 0.3) * fx, 0.0 if n == 2 else rng.uniform(-0.3, 0.3) * fy)
    axes = [rng.choice(((0.0, 1.0, 0.0), (1.0, 0.0, 0.0), (0.7, 0.7, 0.0))) for _ in range(n)]
    return g, at, size, rng.uniform(0.5, 9.0), rng.choice((1.0, 1.1, 1.3)), cog, axes


@pytest.mark.parametrize("seed", range(6))
def test_window_list_and_plan_on_random_loads(registered, seed, monkeypatch):
    """40 random loads a seed (240 in all): the list shows the window's numbers, and neither is greener than the plan's
    rows (each leg, shackle and spreader) nor than the hand calculation of each leg – its force in the plan's own hang –
    and of each shackle against that force and its side share; before Put on, after it, and hung on the hook."""
    from mathutils import Vector
    GN, RT, GW, BL, _PL, RG = _m()
    rng = random.Random(83300 + seed)
    sc, c, ld = _box(1.0, _two_slings(), ((-1.0, 0.0), (1.0, 0.0)))
    done = red = green = 0
    last = {}
    real = RT.place
    monkeypatch.setattr(RT, "place", lambda *a, **k: last.setdefault("placed", real(*a, **k)) if not k else real(*a, **k))
    while done < 40:
        g, at, size, mass, cont, cog, axes = _random_case(rng)
        if LS.problems(g, len(at), solving=True):
            continue
        # Task 0867: every property set below would rate the half-made set again (313 ratings for 40 cases, most of
        # the test's minutes). The window is asked afterwards.
        with monkeypatch.context() as held:
            held.setattr(RT, "again", lambda: None)
            ld.rig_state, ld.rig_result = "NONE", ""
            ld.box.data.clear_geometry()                    # the same box object with another size
            x, y, z = size[0] / 2, size[1] / 2, size[2]
            ld.box.data.from_pydata([(sx * x, sy * y, h) for h in (0.0, z) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))],
                                    [], [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
            ld.mass_t, ld.contingency = mass, cont
            BL.ensure_marker(sc, ld).location = Vector((cog[0], cog[1], 0.5))
            _set(ld, g, at, size, axes)
            for p in ld.points:
                p.length = 0.0                              # (as a hole just picked; else the last load's lengths count)
        last.clear()
        _window(ld)
        placed = last.get("placed")
        if placed is None:
            assert "not worked out on the load: " in GN.STATE["summary"] and GN.STATE["summary_state"] != "ok"
            continue                                    # a leg too short for this box: said, and no tick
        try:
            with monkeypatch.context() as held:
                held.setattr(RT, "again", lambda: None)
                for nid, L in zip(placed.ends, placed.lengths):
                    GW.point_of(ld, nid).length = float(L)
            h, used = RG.solve(sc, c, ld)
        except ValueError:
            continue                                    # Hang on the hook refuses it, in words
        done += 1
        r = RG.results(sc, h, used, ld)
        plan = max(x["use"] for x in r["checks"] if x["use"] is not None)
        reds = [x for x in r["checks"] if x["status"] == "red"]
        kg = mass * 1000.0 * cont
        for state in ("at rest", "on the hook"):
            if state == "on the hook":
                ld.rig_result, ld.rig_state = json.dumps(r), "HUNG"
                assert not RG.stale(sc, ld)
            use, look, text = _window(ld)
            got, gr = _list(ld)
            assert gr.problem or gr.summary == text, (gr.problem, text)
            if gr.problem:                              # not rated at all (a leg above 60°, …): red, no numbers
                assert look == "bad", text
                continue
            assert got == pytest.approx(use, abs=1e-6)
            if state == "on the hook":
                inp = RT.of(ld)
                rate = inp.rate()
                assert max([use] + [x.use for x in rate.rows if x.use is not None]) >= plan - 1e-3, (text, r["checks"])
                f = GN.graph(ld)
                name = {p.name: p.node for p in ld.points}
                for lg in r["legs"]:
                    if lg["at_hook"] and used.get("spreader") is not None:
                        continue
                    up = LS.path_up(f, name[lg["name"]])
                    leg = next(x for x in up if f.kind(x) in LS.SLINGS)
                    assert rate.row(leg).use >= lg["force"] / G / (f.node(leg)["wll"] * 1000.0) - 1e-3, text
                    sh = up[1] if f.kind(up[1]) == "shackle" else None
                    if sh is not None:
                        share = placed.snaps[placed.ends[up[0]]].share
                        assert rate.row(sh).use >= lg["force"] / G / (f.node(sh)["wll"] * 1000.0 * share) - 1e-3, text
                if reds:
                    assert look == "bad", (text, reds)
            red += look == "bad"
            green += look == "ok"
        assert kg > 0
    ld.rig_state = "NONE"
    assert red > 8 and green > 5, (red, green)
