"""Task 0629c: the Outdoor tab's Roads step (blender/ops_maker_roads.py, maker_roads_view.py, ui_maker_roads.py) – the
plain functions the tool, the view, the page and tests share (draw, extend, a point moved / put in / deleted, an end
that joins and lets go, a height pinned, the picked road's fields), refusals that leave everything as it was, the page in
Simple and More, the draw tool and a held point driven with made-up events (ONE undo step per edit), the roads fitted
again inside a brush stroke, the Map's shapes. The real app's clicks: ``tools/ui_test_maker_roads.py``.

    ~/venv/bin/python -m pytest -q tests/test_maker_roads_step.py
"""

from __future__ import annotations

from types import SimpleNamespace

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.core import roads as R  # noqa: E402
from fresing_render.core import terrain as T  # noqa: E402
from test_maker_water_step import _Ev, _Layout  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def registered():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    MT().register()
    MR().register()
    yield
    MR().unregister()
    MT().unregister()
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


def MT():
    from fresing_render.blender import maker_terrain
    return maker_terrain


def MR():
    from fresing_render.blender import maker_roads
    return maker_roads


def OR():
    from fresing_render.blender import ops_maker_roads
    return ops_maker_roads


def RV():
    from fresing_render.blender import maker_roads_view
    return maker_roads_view


@pytest.fixture
def ground():
    """The test terrain with nothing on it: (scene, terrain, a function that puts points round the machine)."""
    from fresing_render.blender import panel_cache, workspaces
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    workspaces.use_all(sc)
    MT().forget()
    MR().forget()
    panel_cache.drop()
    OR().say("")
    t = MT().set_up_test(sc)
    sc.fresing.maker.tab = "OUTDOOR"
    return sc, t, lambda *pts: MR()._rel(t, pts)


def _street(sc, rel):
    return OR().draw(sc, "street", rel((-54, -22), (0, -25), (54, -22)))


def _state(sc):
    t = MT().current(sc)
    return OR().snapshot(sc), t.h.copy()


def _same(a, b):
    return a[0] == b[0] and np.array_equal(a[1], b[1])


@pytest.fixture
def pushes(monkeypatch):
    from fresing_render.blender import ops_panels
    out = []
    monkeypatch.setattr(ops_panels, "undo_step", out.append)
    return out


# ------------------------------------------------------------------------------------------------------- the changes

def test_a_road_drawn_joined_dragged_off_and_removed(ground):
    sc, t, rel = ground
    main = _street(sc, rel)
    assert OR().picked(sc).id == main and len(MR().ribbons(sc)) == 1
    side = OR().draw(sc, "lane", rel((10, -54), (8, -40), (5, -26)), end=main)
    r = OR().road(sc, side)
    assert r.joins == ("", main) and f"joins {main}" in OR().label(r)
    # slid along the main road it stays joined; pulled well off it lets go
    OR().shift(sc, side, 2, rel((12, -25))[0])
    assert OR().road(sc, side).joins == ("", main)
    assert abs(OR().road(sc, side).points[-1][0] - rel((12, -25))[0][0]) < 0.5
    off = rel((12, -36))[0]
    OR().shift(sc, side, 2, off)
    r = OR().road(sc, side)
    assert r.joins == ("", "") and r.points[-1] == pytest.approx(off) and not r.pins
    # dropped on it again: joined again
    OR().shift(sc, side, 2, rel((5, -25))[0])
    assert OR().road(sc, side).joins == ("", main)
    OR().remove(sc, main)
    assert OR().road(sc, side).joins == ("", "") and len(MR().ribbons(sc)) == 1


def test_a_drags_way_does_not_matter_only_where_it_ends(ground):
    """Over another road and back again: the same road and ground as never having gone there."""
    sc, t, rel = ground
    main = _street(sc, rel)
    side = OR().draw(sc, "lane", rel((10, -54), (8, -44), (5, -36)))
    snap, was = OR().snapshot(sc), _state(sc)
    OR().shift(sc, side, 2, rel((5, -25))[0], snap=snap)
    assert OR().road(sc, side).joins[1] == main
    OR().shift(sc, side, 2, snap[side]["points"][2], snap=snap)
    assert _same(_state(sc), was)
    # the main road dragged takes the side road along; put back, all is as it was
    OR().shift(sc, side, 2, rel((5, -25))[0])
    snap, was = OR().snapshot(sc), _state(sc)
    OR().shift(sc, main, 1, rel((0, -31))[0], snap=snap)
    assert OR().road(sc, side).points[-1] != snap[side]["points"][-1]
    OR().put_back(sc, snap)
    assert _same(_state(sc), was)


def test_a_refused_drag_says_why_and_changes_nothing(ground):
    sc, t, rel = ground
    main = _street(sc, rel)
    side = OR().draw(sc, "lane", rel((-30, -54), (-20, -50), (5, -42)))
    was = _state(sc)
    with pytest.raises(T.TerrainError, match="too short for the crossing"):
        OR().shift(sc, side, 2, rel((5, -16))[0])                       # just over the street: no room for a crossing's arm
    assert _same(_state(sc), was)
    assert OR().road(sc, main) is not None


def test_a_point_put_in_and_deleted_and_pinned(ground):
    sc, t, rel = ground
    rid = OR().draw(sc, "yard", rel((-50, 40), (50, 44)))
    OR().shift(sc, rid, 1, rel((0, 46))[0], new=True)
    r = OR().road(sc, rid)
    assert len(r.points) == 3 and r.points[1] == pytest.approx(rel((0, 46))[0]) and r.follow
    z = OR().height_at(r, 1)
    assert OR().toggle_pin(sc, rid, 1) is True
    r = OR().road(sc, rid)
    assert dict(r.pins)[1] == pytest.approx(z, abs=2e-3) and not r.follow
    assert OR().height_at(r, 1) == pytest.approx(z, abs=0.01)
    # a point put in before a pinned one: the pin stays with its point
    OR().shift(sc, rid, 1, rel((-25, 42))[0], new=True)
    assert dict(OR().road(sc, rid).pins) == {2: pytest.approx(z, abs=2e-3)}
    assert OR().toggle_pin(sc, rid, 2) is False and not OR().road(sc, rid).pins
    OR().delete_point(sc, rid, 1)
    assert len(OR().road(sc, rid).points) == 3


# --------------------------------------------------------------------------------------------------------- the fields

def test_the_fields_read_and_change_the_picked_road(ground):
    sc, t, rel = ground
    mk = sc.fresing.maker
    assert mk.road_width == 6.0                                     # nothing picked: the default, and no fault
    mk.road_width = 9.0
    rid = OR().draw(sc, "yard", rel((-50, 40), (0, 46), (50, 44)))
    assert [i.identifier for i in mk.bl_rna.properties["road_kind"].enum_items] == list(R.KIND_ORDER)
    assert [i.identifier for i in mk.bl_rna.properties["road_markings"].enum_items] == list(R.MARKINGS)
    assert mk.road_kind == "yard" and mk.road_width == 6.0 and mk.road_markings == "none" and not mk.road_kerb
    mk.road_width = 8.0
    mk.road_markings = "edges_centre"
    mk.road_kerb = True
    r = OR().road(sc, rid)
    assert (r.width, r.markings, r.kerb_h, r.walk) == (8.0, "edges_centre", OR().KERB_H, OR().WALK)
    mk.road_kind = "street"
    r = OR().road(sc, rid)
    assert (r.kind, r.width, r.markings, r.cycle) == ("street", 6.5, "none", True)     # (Dutch: cycle lanes)
    mk.road_kerb = False
    r = OR().road(sc, rid)
    assert r.kerb_h == 0 and r.shoulder >= OR().SHOULDER
    mk.road_point = 99                                              # beyond the last: the last
    assert OR().point_of(sc, r) == 2
    mk.road_point = 2
    z = mk.road_height
    mk.road_height = z + 0.6
    r = OR().road(sc, rid)
    assert dict(r.pins)[1] == pytest.approx(z + 0.6, abs=2e-3) and not mk.road_follow
    assert mk.road_height == pytest.approx(z + 0.6, abs=0.02)
    mk.road_kind = "farm"                                           # painted: its ribbon goes
    assert not MR().ribbons(sc)
    assert OR().said(sc) == ("", False)


def test_a_refused_field_is_said_on_the_message_row(ground):
    sc, t, rel = ground
    main = _street(sc, rel)
    side = OR().draw(sc, "lane", rel((10, -54), (5, -26)), end=main)
    was = _state(sc)
    sc.fresing.maker.road_point = 2
    sc.fresing.maker.road_height = 9.0                              # a joined end has the main road's height
    text, bad = OR().said(sc)
    assert bad and main in text and _same(_state(sc), was)
    assert OR().picked(sc).id == side


# ----------------------------------------------------------------------------------------------------------- the page

def _draw(sc):
    from fresing_render.blender import ui_maker_outdoor
    out, errors = [], []
    ui_maker_outdoor.draw(_Layout(out, errors),
                          SimpleNamespace(scene=sc, region=None, preferences=bpy.context.preferences))
    assert not errors, errors
    return out


@pytest.mark.parametrize("mode", ["SIMPLE", "MORE"])
def test_the_page_draws_the_roads_step(ground, mode):
    sc, t, rel = ground
    sc.fresing.maker.mode = mode
    out = _draw(sc)
    assert "Add road" in out and "Roads – a later update" not in " ".join(out) and "prop:road_kind" not in out
    main = _street(sc, rel)
    side = OR().draw(sc, "lane", rel((10, -54), (5, -26)), end=main)
    out = _draw(sc)
    for want in ("op:road_pick", "op:road_remove", "op:road_pin", "op:road_point_remove", "prop:road_kind",
                 "prop:road_width", "prop:road_kerb", "prop:road_markings", "prop:road_follow", "prop:road_point",
                 "prop:road_height"):
        assert any(o.startswith(want) for o in out), want             # (a length may be drawn by its unit's twin)
    more = [any(o.startswith(w) for o in out) for w in ("prop:road_kerb_h", "prop:road_walk")]
    assert more == [mode == "MORE"] * 2
    assert any(o.startswith(side) and main in o for o in out)
    from fresing_render.blender import ui_maker_roads
    long = "A bend 13 m along is tighter than a street with kerbs and pavements should be (6.0 m; 15 m or more) and more"
    a, b = ui_maker_roads.two_rows(long)
    assert max(len(a), len(b)) <= 44 and long.startswith(a) and b.endswith("…")
    # the message rows are always there: a state that comes and goes never moves the page
    n = len(out)
    OR().say("Something was said", bad=True)
    assert len(_draw(sc)) == n


def test_the_buttons_run(ground):
    sc, t, rel = ground
    a = OR().draw(sc, "yard", rel((-50, 40), (0, 46), (50, 44)))
    b = _street(sc, rel)
    assert bpy.ops.fresing.road_pick(rid=a) == {"FINISHED"} and OR().picked(sc).id == a
    sc.fresing.maker.road_point = 2
    assert bpy.ops.fresing.road_pin() == {"FINISHED"} and 1 in dict(OR().road(sc, a).pins)
    assert "Follow the ground is off" in OR().said(sc)[0]
    assert bpy.ops.fresing.road_point_remove() == {"FINISHED"} and len(OR().road(sc, a).points) == 2
    with pytest.raises(RuntimeError, match="two points at least"):
        bpy.ops.fresing.road_point_remove()
    assert bpy.ops.fresing.road_remove() == {"FINISHED"} and OR().road(sc, a) is None and OR().road(sc, b) is not None
    assert not bpy.ops.fresing.road_remove.poll()


# ------------------------------------------------------------------------------------------------------ the draw tool

def _tool(kind, at):
    """The draw tool with the ground under the mouse ``at[0]`` (set by the test); the rest is the real modal."""
    op = SimpleNamespace()
    cls = OR().FRESING_OT_road_draw
    for name in ("modal", "other_kind", "_bad", "_here", "click", "done", "back", "drop", "_show_light", "_stop"):
        setattr(op, name, getattr(cls, name).__get__(op))
    op._kind, op._pts, op._from, op._rid, op._made, op._end_asked = kind, [], "", "", 0, False
    op._snaps = []
    op.gone = lambda: False
    op.ground = lambda ev: at[0]
    op.finish = lambda how="CANCELLED": {how}
    return op


def _click(op, ctx, at, p):
    at[0] = (*p, 0.0)
    op.modal(ctx, _Ev("MOUSEMOVE"))
    return op.modal(ctx, _Ev("LEFTMOUSE"))


def test_the_draw_tool_makes_the_road_as_you_click_with_one_step(ground, pushes):
    sc, t, rel = ground
    at, ctx = [None], SimpleNamespace(scene=sc)
    op = _tool("street", at)
    p = rel((-54, -22), (0, -25), (30, -40), (54, -22))
    _click(op, ctx, at, p[0])
    assert not MR().roads(sc) and OR().LIGHT["dots"]
    _click(op, ctx, at, p[1])
    assert len(MR().roads(sc)) == 1 and len(MR().ribbons(sc)) == 1       # it stands from the second click on
    _click(op, ctx, at, p[2])
    assert len(MR().roads(sc)[0].points) == 3
    assert op.modal(ctx, _Ev("Z", ctrl=True)) == {"RUNNING_MODAL"}        # swallowed while it is half drawn
    op.modal(ctx, _Ev("BACK_SPACE"))
    assert len(MR().roads(sc)[0].points) == 2 and not pushes
    op.other_kind(sc, "road")                                             # another kind picked meanwhile
    assert MR().roads(sc)[0].kind == "road"
    _click(op, ctx, at, p[3])
    op.modal(ctx, _Ev("RET"))
    assert pushes == ["Draw a road"] and OR().picked(sc) is MR().roads(sc)[0]
    assert OR().said(sc)[0].startswith("Made: ")
    assert op.modal(ctx, _Ev("Z", ctrl=True)) == {"PASS_THROUGH"}
    # a second road that ends on the first one: joined there, finished by that click
    q = rel((10, -54), (6, -26))
    _click(op, ctx, at, q[0])
    _click(op, ctx, at, q[1])
    main, side = MR().roads(sc)
    assert side.joins == ("", main.id) and pushes == ["Draw a road"] * 2 and not op._pts
    assert op.modal(ctx, _Ev("ESC")) == {"FINISHED"}


def test_the_draw_tool_makes_a_crossing_and_drops_with_esc(ground, pushes):
    sc, t, rel = ground
    _street(sc, rel)
    was = _state(sc)
    at, ctx = [None], SimpleNamespace(scene=sc)
    op = _tool("lane", at)
    p = rel((10, -54), (10, -45), (10, -17), (10, -4))
    _click(op, ctx, at, p[0])
    op.modal(ctx, _Ev("RET"))                                             # one point: not yet
    assert len(op._pts) == 1
    _click(op, ctx, at, p[1])
    before = _state(sc)
    _click(op, ctx, at, p[2])                                             # too little road past the street
    assert len(op._pts) == 2 and "too short" in OR().said(sc)[0] and OR().said(sc)[1] and _same(_state(sc), before)
    _click(op, ctx, at, p[3])                                             # enough: the crossing is there
    assert [j.id for j in MR().junctions(sc)] == ["Crossing 1"] and len(MR().ribbons(sc)) == 3
    op.modal(ctx, _Ev("BACK_SPACE"))                                      # taken back: the crossing too
    assert _same(_state(sc), before) and len(op._pts) == 2 and len(MR().ribbons(sc)) == 2
    _click(op, ctx, at, p[3])
    assert op.modal(ctx, _Ev("ESC")) == {"RUNNING_MODAL"}
    assert _same(_state(sc), was) and len(MR().ribbons(sc)) == 1 and pushes == ["Road dropped"]
    assert op.modal(ctx, _Ev("ESC")) == {"CANCELLED"}


def test_a_road_that_starts_on_another_joins_it_and_another_tool_keeps_it(ground, pushes):
    sc, t, rel = ground
    main = _street(sc, rel)
    at, ctx = [None], SimpleNamespace(scene=sc)
    op = _tool("lane", at)
    for p in rel((6, -26), (10, -45)):
        _click(op, ctx, at, p)
    op._end_asked = True                                                  # another tool was started
    assert op.modal(ctx, _Ev("MOUSEMOVE")) == {"FINISHED"}
    assert MR().roads(sc)[1].joins == (main, "") and pushes == ["Draw a road"]


def test_a_tool_that_was_replaced_leaves_the_new_ones_lines(monkeypatch):
    """The old tool's end came after the new one's start and wiped its lines (seen from 0631c on)."""
    from fresing_render.blender import ops_maker_water as OW
    new = SimpleNamespace(bl_idname="new")
    monkeypatch.setitem(OW._TOOL, "op", new)
    monkeypatch.setitem(OW._TOOL, "line", [1, 2])
    old = SimpleNamespace()
    assert OW._WaterTool.finish(old, "FINISHED") == {"FINISHED"}
    assert OW._TOOL["op"] is new and OW._TOOL["line"] == [1, 2]


# ------------------------------------------------------------------------------------------------ a point held in the view

def test_a_held_point_follows_and_is_one_step(ground, pushes):
    sc, t, rel = ground
    main = _street(sc, rel)
    r = OR().road(sc, main)
    h = RV().Hold(sc, main, 1, r.points[1], r.points[1])
    was = _state(sc)
    h.to(rel((0, -29))[0])
    assert OR().LIGHT["road"] is not None and h.due(h.at)
    h.follow()
    assert OR().road(sc, main).points[1] == pytest.approx(rel((0, -29))[0]) and not pushes
    h.cost = 1.0                                                          # a slow ground: only when the mouse rests
    h.to(rel((0, -30))[0])
    assert not h.due(h.at + 0.05) and h.due(h.at + RV().REST + 0.01)
    assert h.drop() and pushes == ["Move a road point"]
    assert OR().road(sc, main).points[1] == pytest.approx(rel((0, -30))[0])
    # Esc: as it was
    h = RV().Hold(sc, main, 1, OR().road(sc, main).points[1], rel((0, -30))[0])
    before = _state(sc)
    h.to(rel((0, -40))[0])
    h.follow()
    h.back()
    assert _same(_state(sc), before) and pushes[1:] == ["Road put back"] and not _same(before, was)
    OR().no_light()


def test_a_refused_release_puts_the_road_back_in_words(ground, pushes):
    sc, t, rel = ground
    _street(sc, rel)
    side = OR().draw(sc, "lane", rel((-30, -54), (-20, -50), (5, -42)))
    was = _state(sc)
    h = RV().Hold(sc, side, 2, OR().road(sc, side).points[2], OR().road(sc, side).points[2])
    h.to(rel((5, -16))[0])                                                # over the street, with no room for its arm
    assert not h.drop() and _same(_state(sc), was)
    assert OR().said(sc)[1] and "too short" in OR().said(sc)[0] and OR().LIGHT["bad"]
    OR().no_light()


def test_x_and_right_click_only_on_a_point(ground, pushes):
    sc, t, rel = ground
    rid = OR().draw(sc, "yard", rel((-50, 40), (0, 46), (50, 44)))
    RV().STATE["hover"] = None
    assert RV().on_point(sc, "DELETE") is False and not pushes             # not on a point: the key is Blender's / the app's
    RV().STATE["hover"] = ("point", 1)
    assert RV().on_point(sc, "PIN") and 1 in dict(OR().road(sc, rid).pins)
    RV().STATE["hover"] = ("point", 1)
    assert RV().on_point(sc, "DELETE") and len(OR().road(sc, rid).points) == 2
    assert pushes == ["Pin a road's height", "Delete a road point"]
    RV().STATE["hover"] = None


# ------------------------------------------------------------------------------ crossings and roundabouts (task 0629d)

def _crossing(sc, rel):
    main = _street(sc, rel)
    side = OR().draw(sc, "road", rel((8, -54), (4, -26), (10, 4)))
    j, = MR().junctions(sc)
    return main, side, j


def test_a_crossing_is_listed_picked_and_becomes_a_roundabout(ground):
    sc, t, rel = ground
    mk = sc.fresing.maker
    main, side, j = _crossing(sc, rel)
    assert OR().label(j) == f"Crossing 1 · {main}, {side}" and OR().picked(sc).id == side
    assert len(MR().ribbons(sc)) == 3 and MR().ground_missing(sc) == 0 and MR().ground_through(sc) < 0
    assert bpy.ops.fresing.road_pick(rid="Crossing 1") == {"FINISHED"}
    assert OR().picked(sc) is None and OR().picked_junction(sc).id == "Crossing 1"
    assert not bpy.ops.fresing.roundabout_remove.poll() and not bpy.ops.fresing.road_remove.poll()
    for mode in ("SIMPLE", "MORE"):
        mk.mode = mode
        out = _draw(sc)
        assert any(o.startswith("prop:junction_kind") for o in out) and any(o.startswith("prop:junction_stops") for o in out)
        assert any(o.startswith("prop:junction_corner") for o in out) == (mode == "MORE")
        assert not any(o.startswith("prop:road_kind") for o in out)
    mk.junction_stops = "SIDE"
    assert MR().junctions(sc)[0].stops == "side"
    mk.junction_kind = "ROUNDABOUT"
    j, = MR().junctions(sc)
    assert j.id == "Roundabout 1" == mk.road_pick and OR().label(j).endswith("4 arms") and mk.junction_kind == "ROUNDABOUT"
    assert MR().ground_missing(sc) == 0 and MR().ground_through(sc) < 0
    assert mk.junction_size == pytest.approx(2 * j.radius)
    mk.junction_size = 32.0
    mk.junction_splitters = False
    mk.junction_height = z = mk.junction_height + 0.5
    j, = MR().junctions(sc)
    assert j.radius == 16.0 and not j.splitters and j.z == pytest.approx(z, abs=2e-3) and not mk.junction_follow
    was = _state(sc)
    mk.junction_ring = 15.0                                               # no room for the island
    assert OR().said(sc)[1] and "island" in OR().said(sc)[0] and _same(_state(sc), was)
    assert any(o.startswith("prop:junction_splitters") for o in _draw(sc))
    assert bpy.ops.fresing.roundabout_remove() == {"FINISHED"}
    assert MR().junctions(sc)[0].kind == "crossing" and mk.road_pick == "Crossing 1"
    OR().remove(sc, side)
    assert not MR().junctions(sc) and len(MR().ribbons(sc)) == 1


def test_the_country_of_the_roads(ground):
    """The Country list: what new roads get, every road and junction changed at once, plain again; the junction's ticks."""
    sc, t, rel = ground
    mk = sc.fresing.maker
    assert mk.road_country == "NL" and any(o.startswith("prop:road_country") for o in _draw(sc))
    mk.road_country = "GB"                                               # before there is a road: for the first one
    a = OR().draw(sc, "street", rel((-60, -34), (0, -33), (60, -34)))
    assert OR().road(sc, a).drive == "left" and mk.road_country == "GB"
    OR().draw(sc, "street", rel((0, -63), (0, -33), (4, 8)))
    j, = MR().junctions(sc)
    assert (j.country, j.stops, j.signs) == ("GB", "side", True)
    bpy.ops.fresing.road_pick(rid=j.id)
    out = _draw(sc)
    assert all(any(o.startswith(f"prop:junction_{k}") for o in out) for k in ("cycle", "zebra", "signs"))
    mk.road_country = "NL"
    assert all(r.country == "NL" and r.drive == "right" and r.cycle for r in MR().roads(sc))
    assert mk.junction_cycle and MR().junctions(sc)[0].geo().paths
    ob = MR()._ribbon_map(MR().collection(sc))[j.id]
    me = ob.data
    assert len(me.materials) == 9 and {p.material_index for p in me.polygons} >= {0, 1, 2, 3, 4, 7, 8}
    assert me.attributes[MR().COLOUR].data_type == "FLOAT_COLOR" and me.validate() is False
    assert MR().ground_missing(sc) == 0 and MR().ground_through(sc) < 0 and MR().seam_step(sc) < 1.0
    mk.junction_cycle = False
    assert not MR().junctions(sc)[0].geo().paths and not OR().said(sc)[1]
    mk.junction_kind = "ROUNDABOUT"
    j, = MR().junctions(sc)
    assert j.apron == 1.5 and mk.junction_plants and MR().ground_missing(sc) == 0 and MR().ground_through(sc) < 0
    mk.junction_plants = False
    assert MR().junctions(sc)[0].planting == "none"
    mk.road_country = "PLAIN"
    j, = MR().junctions(sc)
    assert (j.country, j.signs, j.apron) == ("", False, 0.0) and not any(r.cycle for r in MR().roads(sc))
    OR().draw(sc, "road", rel((-60, 40), (60, 44)))                       # roads that are plain stay plain
    assert {r.country for r in MR().roads(sc)} == {""}


@pytest.mark.parametrize("kinds", (("street", "lane"), ("street", "street"), ("road", "yard"), ("lane", "track")))
def test_the_ground_never_shows_through_whatever_kinds_meet(ground, kinds):
    """A kerb that runs out in a corner, a bank behind a narrow shoulder, the island's mound: the 0.5 m ground stays under
    the ribbon, and there is no hole."""
    sc, t, rel = ground
    main, side, j = _crossing(sc, rel)
    OR().set_kind(sc, main, kinds[0])
    OR().set_kind(sc, side, kinds[1])
    for kind in ("crossing", "roundabout"):
        if kind == "roundabout":
            OR().change_junction(sc, MR().junctions(sc)[0].id, kind=kind)
        assert MR().ground_missing(sc) == 0 and MR().ground_through(sc, per_road=3000) < 0, kind


def test_the_crossings_own_point_moves_it_and_pins_it(ground):
    sc, t, rel = ground
    main, side, j = _crossing(sc, rel)
    r = OR().road(sc, side)
    i = r.points.index(tuple(j.at))
    assert not OR().pinned(sc, r, i)
    snap, was = OR().snapshot(sc), _state(sc)
    OR().shift(sc, side, i, rel((9, -29))[0], snap=snap)
    assert tuple(MR().junctions(sc)[0].at) == pytest.approx(rel((9, -29))[0]) and OR().road(sc, main).points[1] == \
        MR().junctions(sc)[0].at
    OR().shift(sc, side, i, snap[side]["points"][i], snap=snap)
    assert _same(_state(sc), was)
    assert OR().toggle_pin(sc, side, i) and not MR().junctions(sc)[0].follow and OR().road(sc, side).follow
    assert OR().toggle_pin(sc, side, i) is False and MR().junctions(sc)[0].follow


def test_a_drawn_road_ends_on_a_roundabout(ground, pushes):
    sc, t, rel = ground
    jid = OR().place_roundabout(sc, rel((0, -34))[0], 12.0)
    at, ctx = [None], SimpleNamespace(scene=sc)
    op = _tool("road", at)
    for p in rel((50, -36), (5, -31)):                                    # the second click on the ring: its middle
        _click(op, ctx, at, p)
    r, = MR().roads(sc)
    assert r.points[-1] == tuple(OR().junction(sc, jid).at) and pushes == ["Draw a road"] and not op._pts
    _click(op, ctx, at, rel((-3, -38))[0])                                # … and one that starts on it
    _click(op, ctx, at, rel((-50, -30))[0])
    op.modal(ctx, _Ev("RET"))
    assert MR().roads(sc)[1].points[0] == tuple(OR().junction(sc, jid).at)
    assert OR().label(OR().junction(sc, jid)).endswith("24.00 m · 2 arms")
    # its end pulled off the roundabout leaves it, dropped back on it is on it again
    OR().shift(sc, r.id, 1, rel((30, -36))[0])
    assert len(OR().J.members(MT().current(sc), OR().junction(sc, jid))) == 1
    OR().shift(sc, r.id, 1, rel((4, -36))[0])
    assert len(OR().J.members(MT().current(sc), OR().junction(sc, jid))) == 2


def _round_tool(at):
    op = SimpleNamespace()
    cls = OR().FRESING_OT_roundabout_draw
    for name in ("modal", "radius", "_show_light", "put"):
        setattr(op, name, getattr(cls, name).__get__(op))
    op.WORDS, op.SIZE, op._at, op._made, op._end_asked = cls.WORDS, cls.SIZE, None, 0, False
    op.gone, op.ground, op.finish = (lambda: False), (lambda ev: at[0]), (lambda how="CANCELLED": {how})
    return op


def test_the_roundabout_tool(ground, pushes):
    sc, t, rel = ground
    main = _street(sc, rel)
    side = OR().draw(sc, "lane", rel((10, -54), (8, -40), (5, -26)), end=main)
    at, ctx = [None], SimpleNamespace(scene=sc)
    op = _round_tool(at)
    was = _state(sc)
    at[0] = (*rel((7, -28))[0], 0.0)                                      # beside the T-junction: it takes it
    op.modal(ctx, _Ev("MOUSEMOVE"))
    assert len(OR().LIGHT["rings"]) == 2 and _same(_state(sc), was)
    op.modal(ctx, _Ev("LEFTMOUSE"))
    assert op._at is not None and not MR().junctions(sc)
    assert op.modal(ctx, _Ev("Z", ctrl=True)) == {"RUNNING_MODAL"}
    op.modal(ctx, _Ev("ESC"))
    assert op._at is None and _same(_state(sc), was)
    op.modal(ctx, _Ev("LEFTMOUSE"))
    x, y = op._at
    at[0] = (x + 13.1, y, 0.0)
    op.modal(ctx, _Ev("MOUSEMOVE"))
    assert OR().LIGHT["rings"][0][2] == 13.0
    op.modal(ctx, _Ev("LEFTMOUSE"))
    j, = MR().junctions(sc)
    assert (j.kind, j.radius) == ("roundabout", 13.0) and pushes == ["Place a roundabout"]
    assert OR().label(j).endswith("3 arms") and OR().road(sc, side).joins == ("", "")
    assert OR().picked_junction(sc) is j and not OR().LIGHT["rings"]
    # on it again: refused in words, nothing changed, no step
    was = _state(sc)
    at[0] = (x + 1, y, 0.0)
    op.modal(ctx, _Ev("LEFTMOUSE"))
    op.modal(ctx, _Ev("RET"))
    assert OR().said(sc)[1] and "already" in OR().said(sc)[0] and _same(_state(sc), was) and len(pushes) == 1
    assert op.modal(ctx, _Ev("ESC")) == {"FINISHED"}


def test_its_middle_and_edge_held_in_the_view(ground, pushes):
    sc, t, rel = ground
    main, side, j = _crossing(sc, rel)
    OR().pick(sc, j.id)
    was = _state(sc)
    x, y = j.at
    h = RV().JunctionHold(sc, j.id, "middle", (x + 0.2, y, 0.0))
    h.to((x + 4.2, y + 1.0, 0.0))
    assert OR().LIGHT["rings"][0][:2] == pytest.approx((x + 4.0, y + 1.0)) and _same(_state(sc), was)
    h.follow()
    assert tuple(MR().junctions(sc)[0].at) == pytest.approx((x + 4.0, y + 1.0))
    h.back()
    assert _same(_state(sc), was) and pushes == ["Road put back"]
    jid = OR().change_junction(sc, j.id, kind="roundabout")
    j = OR().junction(sc, jid)
    h = RV().JunctionHold(sc, jid, "ring", (x + j.radius, y, 0.0))
    h.to((x + j.radius + 1.6, y, 0.0))
    was_r = h.size
    assert h.drop() and pushes[-1] == "Resize a roundabout"
    size = OR().junction(sc, jid).radius
    assert size == was_r + 1.5
    h = RV().JunctionHold(sc, jid, "ring", (x + size, y, 0.0))
    h.to((x + 58.0, y, 0.0))                                              # far too large for its roads
    before = _state(sc)
    assert not h.drop() and _same(_state(sc), before) and OR().said(sc)[1]
    RV().STATE["hover"] = ("middle", jid)
    OR().say("")
    assert RV().on_point(sc, "PIN") and not OR().junction(sc, jid).follow and "pinned" in OR().said(sc)[0]
    RV().STATE["hover"] = ("middle", jid)
    assert RV().on_point(sc, "DELETE") and MR().junctions(sc)[0].kind == "crossing"
    assert pushes[-2:] == ["Pin a junction's height", "Remove the roundabout"]
    RV().STATE["hover"] = None
    OR().no_light()


def test_the_map_shows_them_over_the_roads(ground):
    sc, t, rel = ground
    main, side, j = _crossing(sc, rel)
    assert len(OR().map_shapes(sc)) == 3
    OR().change_junction(sc, j.id, kind="roundabout")
    shapes = OR().map_shapes(sc)
    assert len(shapes) == 4 and shapes[-1][0] == OR().ISLAND


def test_saved_and_opened_again_with_a_roundabout(ground, tmp_path):
    sc, t, rel = ground
    main, side, j = _crossing(sc, rel)
    OR().change_junction(sc, j.id, kind="roundabout", radius=15.0)
    want = {ob.name: len(ob.data.polygons) for ob in MR().ribbons(sc)}
    snap = OR().snapshot(sc)
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "r.blend"))
    assert {ob.name: len(ob.data.polygons) for ob in MR().ribbons(sc)} == want
    bpy.ops.wm.open_mainfile(filepath=str(tmp_path / "r.blend"))
    sc = bpy.context.scene
    assert OR().snapshot(sc) == snap and {ob.name: len(ob.data.polygons) for ob in MR().ribbons(sc)} == want
    assert MR().ground_missing(sc) == 0


# ------------------------------------------------------------------------------------------- the ground, the Map, undo

def test_a_stroke_beside_a_road_fits_it_again_inside_its_step(ground, pushes):
    sc, t, rel = ground
    from fresing_render.blender import ops_maker_terrain as OT
    assert OT.STROKE_END[0] is MR().stroke_end                             # before the water and the open ground
    rid = OR().draw(sc, "yard", rel((-50, 45), (50, 45)))
    lv = OR().road(sc, rid).levels
    x, y = rel((0, 45))[0]
    for _ in range(4):
        t.dab("raise", x, y, 14.0, 0.8)
    MT().update(sc)
    op = SimpleNamespace(_painter=SimpleNamespace(dabs=4))
    seen = []
    from fresing_render.blender import ops_panels
    ops_panels.undo_step = lambda m: seen.append(OR().road(sc, rid).levels)   # (pushes' monkeypatch puts it back)
    OT.FRESING_OT_terrain_brush._end_stroke(op, SimpleNamespace(scene=sc))
    assert len(seen) == 1 and seen[0] != lv and sum(seen[0]) > sum(lv) + 1.0
    # Follow the ground off: the road keeps its heights
    OR().set_follow(sc, rid, False)
    lv = OR().road(sc, rid).levels
    for _ in range(4):
        t.dab("raise", x, y, 14.0, 0.8)
    MT().update(sc)
    MR().stroke_end(sc)
    assert OR().road(sc, rid).levels == lv


def test_hills_take_the_roads_along(ground):
    sc, t, rel = ground
    rid = OR().draw(sc, "yard", rel((-50, 45), (50, 45)))
    lv = OR().road(sc, rid).levels
    assert bpy.ops.fresing.terrain_hills("EXEC_DEFAULT", height=8.0, spacing=50.0, seed=5) == {"FINISHED"}
    assert OR().road(sc, rid).levels != lv


def test_the_map_has_every_road_in_its_kinds_colour(ground):
    sc, t, rel = ground
    assert OR().map_shapes(sc) == []
    assert set(OR().MAP_COLOURS) == set(R.KIND_ORDER) and len(set(OR().MAP_COLOURS.values())) == len(R.KIND_ORDER)
    main = _street(sc, rel)
    OR().draw(sc, "farm", rel((-50, 45), (50, 45)))
    a, b = OR().map_shapes(sc)
    assert a[0] == OR().MAP_COLOURS["street"] and b[0] == OR().MAP_COLOURS["farm"]
    r = OR().road(sc, main)
    d = np.hypot(*(a[1] - a[2]).T)
    assert np.allclose(d, 2 * r.edge, atol=1e-6) and len(a[1]) > 50
    assert OR().map_shapes(sc) is OR().map_shapes(sc)                      # kept until the ground changes


def test_problems_are_said_and_kept(ground):
    sc, t, rel = ground
    rid = OR().draw(sc, "road", rel((-50, 40), (-20, 44), (-14, 20)))
    words = OR().problems(sc, OR().road(sc, rid))
    assert words and "tighter" in words[0] and OR().problems(sc, OR().road(sc, rid)) is words
    from fresing_render.blender import ui_maker_roads
    OR().say("")
    assert ui_maker_roads.message(sc, OR().road(sc, rid)) == (words[0], True)


def test_the_wheels_tracks_fade_out_at_a_junction():
    """The owner, 22 Dec 2026, second round: worn asphalt – the wheels' tracks run along the roads and round the ring, and
    are gone where a road meets its junction (else a line would show there)."""
    from fresing_render.blender import maker_roads as MR
    from fresing_render.blender import maker_terrain as MT
    from fresing_render.core import road_junctions as J
    from fresing_render.core import roads as R
    sc = bpy.context.scene
    if not MR.junctions(sc):
        MT.set_up_test(sc)
        MR.set_up_junctions(sc)
    t = MT.current(sc)
    js = {j.id: j for j in J.junctions(t)}
    seen = 0
    for ob in MR.ribbons(sc):
        a = ob.data.attributes[MR.WEAR]
        w = np.zeros(len(ob.data.vertices), np.float32)
        a.data.foreach_get("value", w)
        j = js.get(str(ob[MR.TAG]))
        if j is not None:
            ring = j.radius - 0.5 * j.ring if j.kind == "roundabout" else 0.0
            assert ob[MR.RING] == pytest.approx(ring) and np.all(w == (1.0 if ring else 0.0))
            continue
        road = t.stamp(ob[MR.TAG])
        assert ob[MR.RING] == 0.0 and w.max() > 0.5
        for i, _z, _gx, _gy, back, ahead, _fb, _fa in road.nodes:
            s = R._pin_s(road, int(i))
            for at in ([s - back] if back else []) + ([s + ahead] if ahead else []):
                assert MR._tracks(road, np.array([[0.0, at]]))[0] < 1e-6
                seen += 1
    assert seen >= 6
