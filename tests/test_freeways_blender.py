"""Realistic take-apart (task 0480i) in Blender as a Python module: the kind REALISTIC on the spindle unit – each piece
its own way and window, the slider, Keep in place, "Leaves together with…", Save + reopen, the helpers giving the same
answer, Cancel ending them. Model: ``test_sequence.step`` (the spindle unit)."""

import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import freeways, import_settings as IS, ops_import, xviews  # noqa: E402
from fresing_render.core import freeways_pool  # noqa: E402

HERE = os.path.dirname(__file__)
SEQ = os.path.join(HERE, "data", "test_sequence.step")


@pytest.fixture(scope="module", autouse=True)
def addon(tmp_path_factory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    ops_import.use_cache_root(str(tmp_path_factory.mktemp("cache")))
    yield
    ops_import.use_cache_root(None)
    fresing_render.unregister()


def load():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    IS.PENDING.clear()
    xviews._on_load()
    sc = bpy.context.scene
    assert bpy.ops.fresing.import_step(filepath=SEQ, quality="draft") == {"FINISHED"}
    return sc


def ob(sc, name):
    return next(o for o in sc.objects if o.get("fr_name") == name)


def places(sc):
    bpy.context.view_layer.update()
    return {o.get("fr_uid"): np.array(o.matrix_world) for o in sc.objects if o.get("fr_kind") in ("part", "assembly")}


def moved(a, b, uid, tol=1e-6):
    return float(np.abs(a[uid] - b[uid]).max()) > tol


def realistic(sc):
    unit = ob(sc, "SPINDLE.UNIT")
    v = sc.fresing.exploded_views.add()
    v.name, v.target, v.kind, v.spread = "Take apart", unit["fr_uid"], "REALISTIC", 1.0
    xviews._S["quiet"] = True
    sc.fresing.exploded_views_index = len(sc.fresing.exploded_views) - 1
    xviews._S["quiet"] = False
    return v


def pieces_by_name(sc, v):
    res = freeways.result(sc, v)
    meta = freeways._C["meta"]
    out = {}
    for a in res.answers:
        out.setdefault(meta.names[a.uid], []).append(a)
    return out


def test_kind_is_appended_with_its_own_number_and_old_numbers_stay():
    from fresing_render.blender import props
    items = {k: n for k, _l, _t, n in props._xv_kinds()}
    assert items["REALISTIC"] == 6
    assert [items[k] for k in ("STACK", "RADIAL", "LEVELS", "X", "Y", "Z")] == [0, 1, 2, 3, 4, 5]


def test_spindle_each_piece_its_way_and_window_slider_and_reopen(tmp_path):
    sc = load()
    cad = places(sc)
    v = realistic(sc)
    assert bpy.ops.fresing.xv_explode() == {"FINISHED"}
    st = freeways.STATS
    assert st["pieces"] == 12 and st["stays"] == 0 and st["out"] == 11 and st["rounds"] >= 4
    by = pieces_by_name(sc, v)
    bolts = [a for k, al in by.items() if k.startswith("ISO 4762") for a in al]
    assert len(bolts) == 4
    for a in bolts:                                          # fasteners first, head first along their axes
        assert a.round == 0 and a.window[0] == 0.0 and "head first" in a.text
    housing = by["HOUSING"][0]
    assert housing.status == "base"
    pulley, shaft = by["PULLEY"][0], by["SHAFT"][0]
    assert 0 < pulley.round < shaft.round                    # the pulley before the shaft it sits on
    assert pulley.window[0] >= bolts[0].window[1] - 1e-9
    # every piece out at 100 %, the housing stays
    full = places(sc)
    unit = ob(sc, "SPINDLE.UNIT")
    meta = freeways._C["meta"]
    for a in freeways.result(sc, v).answers:
        for uid in meta.members[a.uid]:
            assert moved(full, cad, uid) == (a.status == "out"), meta.names[a.uid]
    # the slider: 0 % = CAD; at the end of the bolts' window the bolts are out and the pulley still in place
    xviews.state().shown = 0.0
    assert not any(moved(places(sc), cad, u) for u in cad)
    pul = ob(sc, "PULLEY")
    bolt_uid = meta.members[bolts[0].uid][0]
    end = bolts[0].window[1]
    xviews.state().shown = end * 100.0
    now = places(sc)
    assert np.allclose(now[bolt_uid], full[bolt_uid], atol=1e-6)
    assert not moved(now, cad, pul["fr_uid"])
    # halfway through the pulley's window: halfway along its way
    lo, hi = pulley.window
    xviews.state().shown = (lo + hi) * 50.0
    now = places(sc)
    half = now[pul["fr_uid"]][:3, 3] - cad[pul["fr_uid"]][:3, 3]
    whole = full[pul["fr_uid"]][:3, 3] - cad[pul["fr_uid"]][:3, 3]
    assert np.allclose(half, whole * 0.5, atol=1e-6)
    assert abs(xviews.share_of(sc, pul["fr_uid"], (lo + hi) / 2) - 0.5) < 1e-9
    assert xviews.window_of(sc, pul["fr_uid"]) == pytest.approx(pulley.window)
    # the window's words
    a, name, blockers = freeways.answer_of(sc, v, pul["fr_uid"])
    assert "along its round axis" in freeways.words(a, name, blockers) and "% of the slider" in \
        freeways.words(a, name, blockers)
    assert "out in" in freeways.summary(sc, v)
    xviews.state().shown = 100.0
    # Save + reopen: the kind and nothing derived is kept; Explode works it out again, the same places
    path = str(tmp_path / "realistic.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    assert [x.kind for x in sc.fresing.exploded_views] == ["REALISTIC"]
    # task 0551b: shown at save = shown at load, the free ways worked out again – the same places
    shown = places(sc)
    assert all(not moved(shown, full, u, 1e-5) for u in full)
    xviews.reset(sc)
    assert not any(moved(places(sc), cad, u) for u in cad)
    xviews.explode(sc, sc.fresing.exploded_views[0])
    again = places(sc)
    assert all(not moved(again, full, u, 1e-5) for u in full)


def test_keep_in_place_and_a_move_win_and_the_spread_only_changes_distances():
    sc = load()
    cad = places(sc)
    v = realistic(sc)
    xviews.explode(sc, v)
    cov = ob(sc, "COVER")
    xviews.state().current = cov["fr_uid"]
    assert bpy.ops.fresing.xv_keep() == {"FINISHED"}
    xviews.explode(sc, v)
    now = places(sc)
    assert not moved(now, cad, cov["fr_uid"])
    by = pieces_by_name(sc, v)
    assert by["COVER"][0].status == "keep"
    # what the cover holds in has no way out now – it stays, and says what blocks it
    stays = [a for al in by.values() for a in al if a.status == "stays"]
    assert stays and all(a.blocked_by for a in stays)
    for a in stays:
        a2, name, blockers = freeways.answer_of(sc, v, freeways._C["meta"].members[a.uid][0])
        assert "no way out – stays" in freeways.words(a2, name, blockers)
    # the spread: the same ways and windows, other distances
    before = {a.uid: (a.window, a.text, a.distance) for al in by.values() for a in al if a.status == "out"}
    v.spread = 2.0
    xviews.explode(sc, v)
    after = {a.uid: (a.window, a.text, a.distance) for al in pieces_by_name(sc, v).values() for a in al
             if a.status == "out"}
    assert before.keys() == after.keys()
    assert all(before[k][:2] == after[k][:2] and after[k][2] > before[k][2] for k in before)


def test_leaves_together_with_and_on_its_own_again():
    sc = load()
    v = realistic(sc)
    xviews.explode(sc, v)
    nut, pul = ob(sc, "SKF KM 5 Locknut M25x1.5"), ob(sc, "PULLEY")
    freeways.set_together(sc, v, nut["fr_uid"], pul["fr_uid"])
    rows = {r.uid: r for r in v.parts}
    assert rows[nut["fr_uid"]].together == rows[pul["fr_uid"]].together == pul["fr_uid"]
    assert rows[nut["fr_uid"]].order_only and rows[pul["fr_uid"]].order_only
    xviews.explode(sc, v)
    assert xviews.window_of(sc, nut["fr_uid"]) == xviews.window_of(sc, pul["fr_uid"])
    o_nut = xviews.plan(sc)[nut["fr_uid"]][0]
    o_pul = xviews.plan(sc)[pul["fr_uid"]][0]
    assert (o_nut - o_pul).length < 1e-9                    # both parent to the unit: one offset
    assert freeways.together_text(sc, v, nut["fr_uid"]).startswith("Leaves with PULLEY")
    assert freeways.STATS["pieces"] == 11
    # order-only rows are not "moved by you"
    from fresing_render.core import xviews as X
    assert X.counts(xviews.rows_of(v)) == (0, 0)
    # Keep in place and back, Reset this part: the group stays
    xviews.state().current = nut["fr_uid"]
    assert bpy.ops.fresing.xv_keep() == {"FINISHED"}
    r = xviews.row_of(v, nut["fr_uid"])
    assert r.keep and not r.order_only and r.together == pul["fr_uid"]
    assert X.counts(xviews.rows_of(v)) == (0, 1)
    assert bpy.ops.fresing.xv_keep() == {"FINISHED"}
    r = xviews.row_of(v, nut["fr_uid"])
    assert not r.keep and r.order_only and r.together == pul["fr_uid"]
    assert bpy.ops.fresing.xv_reset_part() == {"FINISHED"}
    assert xviews.row_of(v, nut["fr_uid"]).together == pul["fr_uid"]
    freeways.set_together(sc, v, nut["fr_uid"], "ALONE")
    freeways.set_together(sc, v, pul["fr_uid"], "ALONE")
    assert len(v.parts) == 0
    xviews.explode(sc, v)
    assert freeways.STATS["pieces"] == 12


def test_a_typed_window_wins():
    sc = load()
    v = realistic(sc)
    xviews.explode(sc, v)
    pul = ob(sc, "PULLEY")
    st = xviews.state()
    st.current = pul["fr_uid"]
    st.win_from, st.win_to = 10.0, 30.0
    r = xviews.row_of(v, pul["fr_uid"])
    assert r.win_set and r.order_only
    assert xviews.window_of(sc, pul["fr_uid"]) == pytest.approx((0.1, 0.3))
    assert xviews.share_of(sc, pul["fr_uid"], 0.2) == pytest.approx(0.5)


def test_helpers_give_the_same_answer_and_cancel_ends_them(monkeypatch):
    sc = load()
    v = realistic(sc)
    alone = freeways.result(sc, v)
    want = {a.uid: (a.status, a.round, a.text, round(a.distance, 9)) for a in alone.answers}
    monkeypatch.setattr(freeways_pool, "MIN_PIECES", 1)
    monkeypatch.setattr(freeways_pool, "WAIT", True)
    freeways.forget()
    gen = freeways.steps(sc, v, helpers=2)
    while True:
        try:
            next(gen)
        except StopIteration as e:
            res = e.value
            break
    assert freeways.STATS["helpers"] >= 1 and res.stats["by_helpers"] >= 1 and not res.stats["pool_errors"]
    assert {a.uid: (a.status, a.round, a.text, round(a.distance, 9)) for a in res.answers} == want
    # Cancel: closing the steps closes the pool at once
    freeways.forget()
    job: dict = {}
    meta = freeways.read(sc, v)
    g = freeways_pool.solve_steps(meta.pieces, 1.0, helpers=2, pool_out=job)
    next(g)
    pool = job["pool"]
    procs = [h.proc for h in pool.helpers]
    g.close()
    assert "pool" not in job
    for p in procs:
        p.wait(timeout=10)
        assert p.poll() is not None


def test_a_step_plays_the_take_apart_round_by_round_also_when_another_view_is_shown():
    """0480f's step Explode to <view> on a realistic view: each piece moves in the frames of its own part of the step
    (the bolts first, the pulley after them), and the view does not have to be the one shown in the window."""
    from fresing_render.blender import animation
    sc = load()
    cad = places(sc)
    v = realistic(sc)
    xviews.explode(sc, v)
    full = places(sc)
    by = pieces_by_name(sc, v)
    meta = freeways._C["meta"]
    bolt_uid = meta.members[[a for k, al in by.items() if k.startswith("ISO 4762") for a in al][0].uid][0]
    pul = ob(sc, "PULLEY")["fr_uid"]
    bolt_end = by["PULLEY"][0].window[0]                     # the bolts are out before the pulley starts
    xviews.reset(sc)
    other = sc.fresing.exploded_views.add()                  # another view is the one shown in the window
    other.name, other.target, other.kind = "Stack", v.target, "STACK"
    xviews._S["quiet"] = True
    sc.fresing.exploded_views_index = len(sc.fresing.exploded_views) - 1
    xviews._S["quiet"] = False
    freeways.forget()
    a = sc.fresing.animations.add()
    a.name, a.tail = "Take apart", 0.0
    sc.fresing.animations_index = len(sc.fresing.animations) - 1
    b = a.blocks.add()
    b.kind, b.start, b.duration, b.xview, b.easing = "XVIEW", 0.0, 4.0, v.name, "LINEAR"
    res = animation.bake(sc, a)
    assert not res["warnings"], res["warnings"]
    f0, f1 = animation.frame_of(a, 0.0), animation.frame_of(a, 4.0)
    sc.frame_set(f0)
    assert not any(moved(places(sc), cad, u) for u in cad)
    sc.frame_set(f0 + round(bolt_end * (f1 - f0)))           # the bolts' part is over: out; the pulley not yet
    now = places(sc)
    assert np.allclose(now[bolt_uid], full[bolt_uid], atol=1e-5)
    assert not moved(now, cad, pul, 1e-5)
    sc.frame_set(f1)
    end = places(sc)
    assert all(not moved(end, full, u, 1e-5) for u in full)
