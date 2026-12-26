"""Task 0631c: the Outdoor tab's Water step (blender/ops_maker_water.py, ui_maker_water.py) – the plain functions the
tools, the page and tests share (draw a pond, draw a river, fill a lake, a level, the picked body's fields, Remove),
the refusals in words on the message row, the page drawn in Simple and More, and the two click tools driven with
made-up events (clicks, Enter, Backspace, Esc, Ctrl+Z passed or swallowed, ONE undo step per body). The real app's
clicks: ``tools/ui_test_maker_water.py``. Blender as a Python module.

    ~/venv/bin/python -m pytest -q tests/test_maker_water_step.py
"""

from __future__ import annotations

from types import SimpleNamespace

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.core import water as W  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def registered():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    MT().register()
    MWt().register()
    yield
    MWt().unregister()
    MT().unregister()
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


def MT():
    from fresing_render.blender import maker_terrain
    return maker_terrain


def MWt():
    from fresing_render.blender import maker_water
    return maker_water


def OW():
    from fresing_render.blender import ops_maker_water
    return ops_maker_water


def _scene():
    from fresing_render.blender import panel_cache, workspaces
    bpy.ops.wm.read_homefile(use_empty=True)
    workspaces.use_all(bpy.context.scene)
    MT().forget()
    MWt().forget()
    panel_cache.drop()
    OW().say("")
    return bpy.context.scene


def _ground():
    """The test terrain (hills, 120 m at 0.5 m) with a hollow dug east of the machine; (scene, t, middle)."""
    sc = _scene()
    t = MT().set_up_test(sc)
    cx, cy = MT()._middle(t)
    for _ in range(4):
        t.dab("lower", cx + 32.0, cy - 30.0, 14.0, 0.6)
    MT().update(sc)
    return sc, t, (cx, cy)


def _hilltop(t):
    """The highest point of the ground: no hollow there."""
    j, i = np.unravel_index(int(np.argmax(t.h)), t.h.shape)
    return t.origin[0] + i * t.step, t.origin[1] + j * t.step


def _pond_outline(cx, cy):
    px, py = cx - 30.0, cy - 30.0
    return [(px - 8, py - 4), (px + 6, py - 6), (px + 9, py + 4), (px, py + 9), (px - 9, py + 5)]


# --------------------------------------------------------------------------------------------------------------------
# the plain functions

def test_draw_a_pond_picks_it_and_draws_it():
    sc, t, (cx, cy) = _ground()
    want = W.pond_level(t, _pond_outline(cx, cy))           # read before it digs the ground
    sid = OW().draw_pond(sc, _pond_outline(cx, cy))
    st = t.stamp(sid)
    assert sid == "pond 1" and isinstance(st, W.Pond) and st.dig
    assert sc.fresing.maker.water_pick == sid and OW().picked(sc) is st
    assert abs(st.level - want) < 1e-3
    assert sid in MWt().objects(sc) and len(MWt().objects(sc)[sid].data.vertices) > 0
    assert OW().counts(sc) == "1 pond"


def test_a_pond_closing_on_its_first_point_counts_once_and_needs_three_points():
    sc, t, (cx, cy) = _ground()
    pts = _pond_outline(cx, cy)
    sid = OW().draw_pond(sc, pts + [pts[0]])
    assert len(t.stamp(sid).outline) == len(pts)
    with pytest.raises(W.WaterError, match="at least 3 points"):
        OW().draw_pond(sc, pts[:2])


def test_leave_the_ground_as_it_is():
    sc, t, (cx, cy) = _ground()
    before = t.h.copy()
    sid = OW().draw_pond(sc, _pond_outline(cx, cy), dig=False)
    assert t.stamp(sid).dig is False
    assert np.array_equal(t.h, before)


def test_overlapping_ponds_are_refused_in_words():
    sc, t, (cx, cy) = _ground()
    OW().draw_pond(sc, _pond_outline(cx, cy))
    with pytest.raises(W.WaterError, match="overlaps"):
        OW().draw_pond(sc, [(x + 2.0, y) for x, y in _pond_outline(cx, cy)])
    assert [b.id for b in OW().bodies(sc)] == ["pond 1"]


def test_draw_a_river_never_runs_uphill_and_ends_in_its_lake():
    sc, t, (cx, cy) = _ground()
    lake = OW().fill_lake(sc, cx + 32.0, cy - 30.0)
    lk = t.stamp(lake)
    pts = [(cx - 50.0, cy + 10.0), (cx - 10.0, cy + 5.0), (cx + 20.0, cy - 20.0), (cx + 32.0, cy - 30.0)]
    rid = OW().draw_river(sc, pts)
    r = t.stamp(rid)
    assert rid == "river 1" and sc.fresing.maker.water_pick == rid
    lv = np.asarray(r.levels)
    assert np.all(np.diff(lv) <= 1e-6)
    assert r.into == lake and abs(r.meets - lk.level) < 1e-6
    assert "River 1 ·" in OW().label(r) and "falls" in OW().label(r)


def test_fill_a_lake_in_a_hollow_and_refuse_on_a_hill():
    sc, t, (cx, cy) = _ground()
    sid = OW().fill_lake(sc, cx + 32.0, cy - 30.0)
    st = t.stamp(sid)
    lo, hi = W.spill_level(t, cx + 32.0, cy - 30.0)
    assert lo < st.level < hi and abs(st.level - (lo + OW().FILL * (hi - lo))) < 2e-3
    w = MWt().water(sc)
    assert w.body(sid) is not None and w.body(sid).wet.any()
    with pytest.raises(W.WaterError, match="no hollow"):
        OW().fill_lake(sc, *_hilltop(t))


def test_set_a_lakes_level_and_its_river_follows():
    sc, t, (cx, cy) = _ground()
    lake = OW().fill_lake(sc, cx + 32.0, cy - 30.0)
    rid = OW().draw_river(sc, [(cx - 50.0, cy + 10.0), (cx + 20.0, cy - 20.0), (cx + 32.0, cy - 30.0)])
    lv0 = t.stamp(lake).level
    OW().set_level(sc, lake, lv0 - 0.3)
    assert abs(t.stamp(lake).level - (lv0 - 0.3)) < 1e-6
    assert abs(t.stamp(rid).meets - (lv0 - 0.3)) < 1e-6


def test_a_rivers_level_moves_its_whole_profile():
    sc, t, (cx, cy) = _ground()
    rid = OW().draw_river(sc, [(cx - 50.0, cy + 30.0), (cx, cy + 40.0), (cx + 50.0, cy + 30.0)])
    r = t.stamp(rid)
    lv0 = np.asarray(r.levels)
    OW().set_level(sc, rid, float(lv0[0]) + 0.5)
    assert np.allclose(np.asarray(t.stamp(rid).levels), lv0 + 0.5, atol=1e-3)


def test_the_fields_read_and_write_the_picked_body():
    sc, t, (cx, cy) = _ground()
    mk = sc.fresing.maker
    assert mk.water_level == 0.0                           # nothing picked: the defaults, nothing written
    sid = OW().draw_pond(sc, _pond_outline(cx, cy))
    st = t.stamp(sid)
    assert abs(mk.water_level - st.level) < 1e-4 and abs(mk.water_depth - st.depth) < 1e-4
    mk.water_depth = 0.8
    mk.water_bank = 2.0
    mk.water_dig = False
    st = t.stamp(sid)
    assert (round(st.depth, 4), st.bank, st.dig) == (0.8, 2.0, False)
    lv0 = float(st.level)
    mk.water_level = lv0 + 0.2
    assert abs(t.stamp(sid).level - (lv0 + 0.2)) < 1e-4
    assert OW().SAID["text"] == ""


def test_a_refused_field_says_why_and_changes_nothing():
    sc, t, (cx, cy) = _ground()
    OW().draw_pond(sc, _pond_outline(cx, cy))
    rid = OW().draw_river(sc, [(cx - 50.0, cy + 30.0), (cx + 50.0, cy + 30.0)])
    assert sc.fresing.maker.water_pick == rid
    w0 = t.stamp(rid).width
    OW().field_set(sc, "width", 5000.0)                     # above WIDTH_MAX: refused by the core in words
    assert t.stamp(rid).width == w0
    assert OW().SAID["bad"] and "width" in OW().SAID["text"].lower()


def test_remove_takes_it_away_and_unpicks_it():
    sc, t, (cx, cy) = _ground()
    sid = OW().draw_pond(sc, _pond_outline(cx, cy))
    OW().remove(sc, sid)
    assert t.stamp(sid) is None and sc.fresing.maker.water_pick == "" and sid not in MWt().objects(sc)
    assert OW().picked(sc) is None


def test_the_operators_pick_and_remove():
    sc, t, (cx, cy) = _ground()
    a = OW().draw_pond(sc, _pond_outline(cx, cy))
    b = OW().fill_lake(sc, cx + 32.0, cy - 30.0)
    assert bpy.ops.fresing.water_pick(sid=a) == {"FINISHED"} and sc.fresing.maker.water_pick == a
    assert bpy.ops.fresing.water_remove() == {"FINISHED"}
    assert [x.id for x in OW().bodies(sc)] == [b]
    assert not bpy.ops.fresing.water_remove.poll()


def test_the_dragged_level_follows_the_ground_and_a_lake_stays_under_its_spill():
    sc, t, (cx, cy) = _ground()
    sid = OW().fill_lake(sc, cx + 32.0, cy - 30.0)
    st = t.stamp(sid)
    lo, hi = W.spill_level(t, *st.seed)
    x, y = cx + 32.0 + 10.0, cy - 30.0
    z = float(t.height(x, y))
    got = OW().dragged_level(t, st, x, y, (lo, hi))
    assert abs(got - min(max(round(z, 2), lo + 0.01), hi - OW().SPILL_MARGIN)) < 1e-6
    assert OW().dragged_level(t, st, cx - 55.0, cy + 55.0, (lo, hi)) <= hi - OW().SPILL_MARGIN + 1e-4
    assert OW().dragged_level(t, st, cx + 32.0, cy - 30.0, (lo, hi)) >= lo + 0.01 - 1e-9


def test_the_sea_line():
    sc = _scene()
    words, has = OW().sea_words(sc)
    assert has == (MWt().sea_level(sc) is not None) and "Background & surroundings" in words
    if not has:
        assert words.startswith("No sea")


# --------------------------------------------------------------------------------------------------------------------
# the page

_ICONS = None


def _icons():
    global _ICONS
    if _ICONS is None:
        _ICONS = set(bpy.types.UILayout.bl_rna.functions["label"].parameters["icon"].enum_items.keys())
    return _ICONS


class _Layout:
    """Writes down what is drawn and checks every setting, operator, option and icon."""

    def __init__(self, out, errors):
        self._out, self._errors = out, errors

    def __getattr__(self, name):
        if name.startswith("_"):
            raise AttributeError(name)

        def call(*args, **kw):
            icon = kw.get("icon")
            if icon and icon not in _icons():
                self._errors.append(f"no icon {icon}")
            if kw.get("text"):
                self._out.append(kw["text"])
            if name == "prop":
                data, prop = args[0], args[1]
                if prop not in data.bl_rna.properties:
                    self._errors.append(f"no setting {prop}")
                self._out.append("prop:" + prop)
            if name == "operator":
                mod, op = args[0].split(".")
                try:
                    rna = getattr(getattr(bpy.ops, mod), op).get_rna_type()
                except (AttributeError, KeyError):
                    self._errors.append(f"no operator {args[0]}")
                    return _Layout(self._out, self._errors)
                self._out.append("op:" + op)
                errors = self._errors

                class Props:
                    def __setattr__(self, k, v):
                        if k not in rna.properties:
                            errors.append(f"{args[0]} has no option {k}")
                return Props()
            return _Layout(self._out, self._errors)
        return call


def _draw(sc):
    from fresing_render.blender import ui_maker_outdoor
    out, errors = [], []
    ctx = SimpleNamespace(scene=sc, region=None, preferences=bpy.context.preferences)
    ui_maker_outdoor.draw(_Layout(out, errors), ctx)
    assert not errors, errors
    return out


@pytest.mark.parametrize("mode", ["SIMPLE", "MORE"])
def test_the_page_draws_the_water_step(mode):
    sc, t, (cx, cy) = _ground()
    sc.fresing.maker.mode = mode
    text = " | ".join(_draw(sc))
    assert "7  Water" in text or "Water" in text
    assert "op:water_draw" in text and "Background & surroundings" in text and "No problems" in text
    assert "Water – a later update" not in text and "Roads – a later update" not in text
    OW().draw_pond(sc, _pond_outline(cx, cy))
    OW().fill_lake(sc, cx + 32.0, cy - 30.0)
    out = _draw(sc)
    text = " | ".join(out)
    assert "Pond 1 · level" in text and "Lake 1 · level" in text and "op:water_remove" in text
    assert "prop:water_level_u" in out or "prop:water_level" in out
    if mode == "MORE":
        assert "op:water_level_drag" in out


def test_the_message_row_is_always_drawn():
    sc, t, (cx, cy) = _ground()
    n0 = len(_draw(sc))
    OW().say("something went wrong", bad=True)
    n1 = len(_draw(sc))
    OW().say("")
    assert n0 == n1


def test_every_water_operator_and_field_has_a_tooltip():
    for op in ("water_draw", "water_level_drag", "water_pick", "water_remove"):
        rna = getattr(bpy.ops.fresing, op).get_rna_type()
        assert len(rna.description) > 30, op
        for p in rna.properties:
            if p.identifier != "rna_type":
                assert p.description, f"{op}.{p.identifier}"
    props = type(bpy.context.scene.fresing.maker).bl_rna.properties
    for k in ("water_pick", "water_level", "water_depth", "water_width", "water_bank", "water_berm", "water_dig"):
        assert len(props[k].description) > 20, k


# --------------------------------------------------------------------------------------------------------------------
# the tools, with made-up events (no window: the ground under the "mouse" is handed in)

class _Ev(SimpleNamespace):
    def __init__(self, type, value="PRESS", ctrl=False, oskey=False, **kw):
        super().__init__(type=type, value=value, ctrl=ctrl, oskey=oskey, mouse_x=0, mouse_y=0, **kw)


def _tool(kind, ground):
    """A ``water_draw`` tool whose ground under the mouse is ``ground[0]`` (set by the test) – the rest is the real
    modal."""
    op = SimpleNamespace()
    cls = OW().FRESING_OT_water_draw
    for name in ("modal", "_make", "_show", "finish", "pixels"):
        setattr(op, name, getattr(cls, name).__get__(op))
    op.kind, op._pts, op._made, op._end_asked = kind, [], 0, False
    op.gone = lambda: False
    op.ground = lambda ev: ground[0]
    op.pixels = lambda a, b: float(np.hypot(a[0] - b[0], a[1] - b[1])) * 10.0     # 10 px a metre
    op.report = lambda *a: None
    return op


def test_the_pond_tool_clicks_backspace_close_and_one_undo_step(monkeypatch):
    sc, t, (cx, cy) = _ground()
    steps = []
    from fresing_render.blender import ops_panels
    monkeypatch.setattr(ops_panels, "undo_step", lambda m: steps.append(m))
    ground = [None]
    op = _tool("POND", ground)
    ctx = SimpleNamespace(scene=sc)
    pts = _pond_outline(cx, cy)
    for x, y in pts + [(cx, cy)]:                       # one point too many …
        ground[0] = (x, y, float(t.height(x, y)))
        assert op.modal(ctx, _Ev("LEFTMOUSE")) == {"RUNNING_MODAL"}
    assert op.modal(ctx, _Ev("Z", ctrl=True)) == {"RUNNING_MODAL"}       # Ctrl+Z swallowed while points are pending
    op.modal(ctx, _Ev("BACK_SPACE"))                    # … taken back
    assert op._pts == pts and not OW().bodies(sc) and steps == []
    ground[0] = (pts[0][0] + 0.5, pts[0][1], 0.0)       # 5 px from the first point: closes
    op.modal(ctx, _Ev("LEFTMOUSE"))
    assert [b.id for b in OW().bodies(sc)] == ["pond 1"] and steps == ["Draw a pond"] and op._pts == []
    assert op.modal(ctx, _Ev("Z", ctrl=True)) == {"PASS_THROUGH"}         # nothing pending: Blender's undo
    assert op.modal(ctx, _Ev("ESC")) == {"FINISHED"}


def test_the_river_tool_enter_ends_esc_drops(monkeypatch):
    sc, t, (cx, cy) = _ground()
    steps = []
    from fresing_render.blender import ops_panels
    monkeypatch.setattr(ops_panels, "undo_step", lambda m: steps.append(m))
    ground = [None]
    op = _tool("RIVER", ground)
    ctx = SimpleNamespace(scene=sc)
    ground[0] = (cx - 50.0, cy + 30.0, 0.0)
    op.modal(ctx, _Ev("LEFTMOUSE"))
    op.modal(ctx, _Ev("RET"))                           # one point: not yet
    assert not OW().bodies(sc)
    assert op.modal(ctx, _Ev("ESC")) == {"RUNNING_MODAL"} and op._pts == []    # the first Esc drops the points
    for x in (-50.0, 0.0, 50.0):
        ground[0] = (cx + x, cy + 30.0, 0.0)
        op.modal(ctx, _Ev("LEFTMOUSE"))
    op.modal(ctx, _Ev("RET"))
    assert [b.id for b in OW().bodies(sc)] == ["river 1"] and steps == ["Draw a river"]
    assert op.modal(ctx, _Ev("ESC")) == {"FINISHED"}


def test_the_lake_tool_one_click_and_a_refusal_keeps_the_tool(monkeypatch):
    sc, t, (cx, cy) = _ground()
    steps = []
    from fresing_render.blender import ops_panels
    monkeypatch.setattr(ops_panels, "undo_step", lambda m: steps.append(m))
    ground = [(*_hilltop(t), 0.0)]
    op = _tool("LAKE", ground)
    ctx = SimpleNamespace(scene=sc)
    assert op.modal(ctx, _Ev("LEFTMOUSE")) == {"RUNNING_MODAL"}
    assert not OW().bodies(sc) and OW().SAID["bad"] and "no hollow" in OW().SAID["text"] and steps == []
    ground[0] = (cx + 32.0, cy - 30.0, 0.0)
    op.modal(ctx, _Ev("LEFTMOUSE"))
    assert [b.id for b in OW().bodies(sc)] == ["lake 1"] and steps == ["Fill a lake"]


def test_a_click_off_the_ground_passes_to_the_page():
    sc, t, (cx, cy) = _ground()
    op = _tool("POND", [None])
    assert op.modal(SimpleNamespace(scene=sc), _Ev("LEFTMOUSE")) == {"PASS_THROUGH"}
    assert op.modal(SimpleNamespace(scene=sc), _Ev("MIDDLEMOUSE")) == {"PASS_THROUGH"}
