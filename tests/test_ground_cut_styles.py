"""Ready-made grounds and styles of marks in the cut ground, in Blender (task 0869b, round 2)."""

import os

import bpy
import numpy as np
import pytest

import test_ground_cut_app as T
from test_ground_cut_app import registered, sc  # noqa: F401 – the fixtures
from fresing_render.blender import (ground_cut as C, ground_cut_draw as D, ground_cut_example as X, ground_cut_marks as M,
                                    ground_cut_styles as ST, maker_terrain)
from fresing_render.core import ground_marks as GM

SPLIT_FROM = "test_ground_cut_app"


@pytest.fixture()
def cut(sc):  # noqa: F811
    X.add_joints(sc)
    X.make_ground(sc, lambda: maker_terrain.set_up_test(sc))
    X.set_up(sc)
    T.film(sc)
    sc.frame_set(48)
    return sc


def pieces(sc) -> dict:  # noqa: F811
    """{(mark, colour): its points as (metres to the reader's right, metres up, how far in front)} of the still shapes."""
    me = C.part(sc, C.MARKS).data
    n = len(me.vertices)
    p, k, u = np.empty(3 * n, np.float32), np.empty(n, np.float32), np.empty(n, np.float32)
    me.attributes["gm_p"].data.foreach_get("vector", p)
    me.attributes["gm_k"].data.foreach_get("value", k)
    me.attributes["gm_u"].data.foreach_get("value", u)
    p = p.reshape(-1, 3)
    out = {}
    for f in me.polygons:
        i = list(f.vertices)
        out.setdefault((int(k[i[0]]), f.material_index), []).append(np.stack([p[i, 0], p[i, 2] - p[i, 1], u[i]], 1))
    return out


def test_every_ready_ground_and_style_has_its_picture():
    for ident in [g.id for g in C.G.GROUNDS] + list(GM.STYLES):
        assert 5_000 < os.path.getsize(os.path.join(ST.TILES, ident + ".png")) < 60_000


def test_a_ready_ground_is_put_in_and_recognised(sc):  # noqa: F811
    s = C.settings(sc)
    assert ST.ground_now(sc) == ""
    for g in C.G.GROUNDS:
        assert bpy.ops.fresing.ground_ready(ground=g.id) == {"FINISHED"}
        assert ST.ground_now(sc) == g.id and s.borders == g.borders
        assert C.layer_names(sc) == [n or C.G.BY_ID[k].name for k, _t, n, _c in g.layers]
    s.layers[0].name = "My own"
    assert ST.ground_now(sc) == "" and C.layer_names(sc)[0] == "My own"
    assert bpy.ops.fresing.ground_ready(ground="BEACH") == {"FINISHED"} and ST.ground_now(sc) == "BEACH"


def test_borders_change_the_face(cut):
    s = C.settings(cut)
    m = next(m for m in bpy.data.materials if m.get(D.TAG) == cut.name)
    keys = set()
    for how in ("STRAIGHT", "WAVY", "UNEVEN"):
        s.borders = how
        keys.add(m["fr_cut_key"])
    assert len(keys) == 3


def test_a_style_changes_the_look_and_not_what_is_shown(cut):
    s = C.settings(cut)
    s.thicks, s.staff, s.mark_side = True, False, "RIGHT"
    for k, (_n, _a, v) in GM.STYLES.items():
        assert bpy.ops.fresing.ground_style(style=k) == {"FINISHED"} and ST.style_now(cut) == k
        assert (s.thicks, s.staff, s.mark_side) == (True, False, "RIGHT")
        ob = C.part(cut, C.MARKS)
        got = [tuple(m.node_tree.nodes["fr_mark"].inputs["Color"].default_value)[:3] for m in ob.data.materials[:3]]
        want = M.colours(cut)
        assert all(g == pytest.approx(w, abs=1e-5) for g, w in zip(got, want))
        assert len(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices) > 300


def test_the_brand_kits_colours_follow(cut):
    ST.use_style(cut, "BRAND")
    cut.fresing.brand_color1, cut.fresing.brand_color2 = (0.3, 0.0, 0.1), (0.9, 0.8, 0.1)
    ob = C.part(cut, C.MARKS)
    look = [tuple(m.node_tree.nodes["fr_mark"].inputs["Color"].default_value)[:3] for m in ob.data.materials[:3]]
    assert look[M.BEHIND] == pytest.approx((0.3, 0.0, 0.1)) and look[M.TEXT] == pytest.approx((0.9, 0.8, 0.1))
    ST.use_style(cut, "TECH")
    cut.fresing.brand_color1 = (0.0, 0.5, 0.0)
    assert ob.data.materials[M.BEHIND].node_tree.nodes["fr_mark"].inputs["Color"].default_value[1] == pytest.approx(GM.WHITE[1])


@pytest.mark.parametrize("style", list(GM.STYLES))
@pytest.mark.parametrize("side", ["LEFT", "RIGHT"])
def test_the_strip_and_the_numbers_stand_beside_each_other(cut, style, side):
    """Outside the numbers, then the scale, the strip of layers, the names: no letter lies on another part of it."""
    s = C.settings(cut)
    ST.use_ground(cut, "CLAY_COAST")
    s.thicks, s.mark_side = True, side
    ST.use_style(cut, style)
    got = pieces(cut)
    way = 1.0 if side == "LEFT" else -1.0
    x = np.concatenate([p[:, 0] * way for p in got[(M.STAFF, M.CORE)]])
    letters = np.concatenate([p[:, 0] * way for p in got[(M.STAFF, M.TEXT)]])
    assert not ((letters > x.min()) & (letters < x.max())).any()
    assert (letters < x.min()).any() and (letters > x.max()).any()
    if s.plate == "PLATE":                                                    # no plate lies on the next one
        size = 0.075 * C.pit(cut, C._PLANS[cut.session_uid]) * s.mark_size / 100.0
        rows = sorted({round(float(p[:, 1].mean()), 4) for p in got[(M.STAFF, M.BEHIND)]
                       if len(p) == 4 and np.ptp(p[:, 1]) > 1.2 * size and (p[:, 0] * way).min() > x.max()}, reverse=True)
        assert len(rows) == 4 and all(a - b > 1.23 * size for a, b in zip(rows, rows[1:]))


def test_which_marks_are_shown(cut):
    s = C.settings(cut)
    s.water_on, s.water = True, 0.8
    assert {k for k, _m in pieces(cut)} == {M.STAFF, M.DEPTH, M.WATER}
    s.water_mark = False
    assert M.WATER not in {k for k, _m in pieces(cut)}
    s.names = False
    assert (M.STAFF, M.CORE) not in pieces(cut)
    s.thicks = True
    assert (M.STAFF, M.CORE) in pieces(cut)
    s.thicks = s.staff = False
    assert M.STAFF not in {k for k, _m in pieces(cut)}


def test_the_side_is_the_pictures_side(cut):
    """Left is left for the one who looks, whichever side that is."""
    s = C.settings(cut)
    ob = C.part(cut, C.MARKS)
    s.mark = s.water_on = False
    for look in ("LEFT", "RIGHT"):
        s.side = look
        p = C._PLANS[cut.session_uid]
        near = p.line.at(np.array([p.about, p.about]), np.array([0.0, 1.0]))
        near = near[1] - near[0]
        right = np.array([-near[1], near[0]])
        n = T.numbers(cut)
        middle = float(p.line.at(np.array([0.5 * (n["s0"] + n["s1"])]))[0] @ right)
        for side, sign in (("LEFT", -1.0), ("RIGHT", 1.0)):
            s.mark_side = side
            me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
            assert sign * (np.array([v.co[:2] for v in me.vertices]) @ right - middle).mean() > 1.0, (look, side)


def test_save_my_style_and_use_it_in_the_next_project(cut, tmp_path, monkeypatch):
    from fresing_render.blender import locations
    from fresing_render.core import locations as L
    monkeypatch.setenv(locations.ENV, str(tmp_path / "config é" / L.STATE_FILE))
    monkeypatch.setattr(locations, "documents", lambda: str(tmp_path / "Docs ü"))
    locations.forget()
    try:
        s = C.settings(cut)
        ST.use_style(cut, "CLEAN")
        s.mark_size, s.text_colour, s.thicks, s.mark_side = 130.0, (0.2, 0.9, 0.4), True, "RIGHT"
        want = ST.values(cut)
        assert bpy.ops.fresing.ground_style_save(name="Tender films") == {"FINISHED"}
        (_key, name, path, _loc), = ST.saved()
        assert name == "Tender films" and path.endswith(GM.EXT)
        with pytest.raises(RuntimeError):
            bpy.ops.fresing.ground_style_save(name="a/b")
        other = bpy.data.scenes.new("Next project")
        assert ST.load(other, path) == []
        got = ST.values(other)
        assert all(got[k] == (pytest.approx(v, abs=1e-4) if GM.ALL[k] == "colour" else v) for k, v in want.items())
        assert bpy.ops.fresing.ground_style(style="BOLD") == {"FINISHED"}
        assert bpy.ops.fresing.ground_style_use(path=path) == {"FINISHED"} and s.mark_side == "RIGHT"
        with open(path, "wb") as f:
            f.write(b"\xff\xfe nothing")
        for bad in (path, str(tmp_path / "gone.frmarks")):
            with pytest.raises(RuntimeError):
                bpy.ops.fresing.ground_style_use(path=bad)
        assert s.mark_side == "RIGHT"
    finally:
        locations.forget()


def test_the_panel_draws_with_everything_open(cut):
    from test_blender import FakeLayout
    from fresing_render.blender import ui, ui_ground_cut as U
    s = C.settings(cut)
    errors = []
    was, ui._OPEN_FOLDS = ui._OPEN_FOLDS, True
    try:
        for ground in ("", "SEABED"):
            if ground:
                ST.use_ground(cut, ground)
            for where, plate, slot in (("WAY", "NONE", "DUG"), ("LINE", "PLATE", "TYPED")):
                s.where, s.plate, s.slot = where, plate, slot
                me = type("P", (), {"layout": FakeLayout(errors), **{k: getattr(U.FRESING_PT_ground_cut, k)
                                                                     for k in ("_part", "_tiles", "_marks", "_more", "_layers")}})()
                U.FRESING_PT_ground_cut.draw(me, bpy.context)
    finally:
        ui._OPEN_FOLDS = was
    assert errors == []
