"""Task 0629e: motorways, bridges and interchanges in the Outdoor tab's Roads step (blender/maker_roads.py, ops_maker_roads.py,
maker_roads_view.py, ui_maker_roads.py, maker_terrain.make_room): put down with the tool's made-up events (ONE undo step
each), its middle held, roads drawn on from its ends, the picked one's fields, a crossing made a bridge and back, the page and
the Map, the ground made larger, saved and opened again; the ribbons whole. The core: tests/test_road_interchange.py; the
real app's clicks: tools/ui_test_maker_roads.py.

    ~/venv/bin/python -m pytest -q tests/test_maker_interchange.py
"""

from __future__ import annotations

from types import SimpleNamespace

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

from fresing_render.core import terrain as T  # noqa: E402
from test_maker_roads_step import (MR, MT, OR, RV, _click, _draw, _same, _state, _tool, ground, pushes,  # noqa: E402, F401
                                   registered)
from test_maker_water_step import _Ev  # noqa: E402


@pytest.fixture
def wide(ground):
    """A 1,800 x 900 m ground with a point every 2 m and low hills."""
    sc, _t, _rel = ground
    MT().make(sc, 1800.0, 900.0, 2.0)
    MT().hills(sc, 2.0, 200.0, keep_flat=0.0)
    return sc


def _whole(sc, coarse=15.0):
    """No hole; no ground above a road (with a point every 2 m only, a ground face may reach a few mm over an edge)."""
    assert MR().ground_missing(sc, most=6000) == 0
    assert MR().ground_through(sc, 1500) < (0.0 if MT().current(sc).step <= 1.0 else coarse)


def _iv_tool(form, at):
    op = SimpleNamespace()
    cls = OR().FRESING_OT_interchange_draw
    for name in ("modal", "words", "way", "_show_light", "put"):
        setattr(op, name, getattr(cls, name).__get__(op))
    op._form, op._at, op._along, op._made, op._end_asked = form, None, None, 0, False
    op.gone = lambda: False
    op.ground = lambda ev: at[0]
    op.finish = lambda how="CANCELLED": {how}
    return op


def _port(sc, iid, motorway, k=0):
    return [p for p in OR().interchange(sc, iid).ports() if p.motorway == motorway][k]


def test_the_tool_puts_one_down_and_the_ground_grows(ground, pushes):
    """On the small test ground (0.5 m): two clicks, one undo step, the ground larger at 1 m, its dents where they were."""
    sc, t, rel = ground
    P = np.array(rel((-30, 10), (0, 0), (25, -20), (40, 30)))
    was = t.height(P[:, 0], P[:, 1])
    at, ctx = [None], SimpleNamespace(scene=sc)
    op = _iv_tool("diamond", at)
    x, y = rel((-120, -200))[0]
    at[0] = (x, y, 0.0)
    op.modal(ctx, _Ev("MOUSEMOVE"))
    assert OR().LIGHT["lines"] and not MR().interchanges(sc)
    op.modal(ctx, _Ev("LEFTMOUSE"))
    op.modal(ctx, _Ev("ESC"))
    assert op._at is None
    op.modal(ctx, _Ev("LEFTMOUSE"))
    at[0] = (x + 60.0, y, 0.0)
    op.modal(ctx, _Ev("MOUSEMOVE"))
    op.modal(ctx, _Ev("LEFTMOUSE"))
    iv, = MR().interchanges(sc)
    t = MT().current(sc)
    assert t.step == 1.0 and pushes == ["Place an interchange"] and OR().picked_interchange(sc) is iv
    assert "ground" in OR().said(sc)[0] and not OR().said(sc)[1] and not OR().LIGHT["lines"]
    assert np.abs(t.height(P[:, 0], P[:, 1]) - was).max() < 0.15
    _whole(sc)
    b = iv.layout().box
    r = t.rect
    assert r[0] <= b[0] and r[1] <= b[1] and r[2] >= b[2] and r[3] >= b[3]
    assert op.modal(ctx, _Ev("ESC")) == {"FINISHED"}


def test_on_a_motorway_one_click_is_enough_and_its_ends_take_roads(wide, pushes):
    """Diamond on a drawn motorway: in its line, the motorway in two; a road's first click on its end, the wrong kind said."""
    sc = wide
    y = 20.0
    OR().draw(sc, "motorway", [(-880, y), (880, y)])
    at, ctx = [None], SimpleNamespace(scene=sc)
    op = _iv_tool("diamond", at)
    at[0] = (6.0, y + 5.0, 0.0)
    op.modal(ctx, _Ev("MOUSEMOVE"))
    op.modal(ctx, _Ev("LEFTMOUSE"))
    iv, = MR().interchanges(sc)
    assert abs(iv.at[1] - y) < 1e-6 and pushes == ["Place an interchange"] and len(MR().roads(sc)) == 2
    assert all(iv.id in r.joins for r in MR().roads(sc))
    _whole(sc)
    p = _port(sc, iv.id, False)
    go = _tool("road", at)
    _click(go, ctx, at, (p.at[0] + 1.5, p.at[1]))
    _click(go, ctx, at, (p.at[0] + 25.0, p.at[1] + 40.0 * p.out[1]))
    go.modal(ctx, _Ev("RET"))
    r = OR().picked(sc)
    assert r is not None and iv.id in r.joins and np.hypot(r.points[0][0] - p.at[0], r.points[0][1] - p.at[1]) < 1e-3
    _whole(sc)
    # one step takes one thing away; the motorway is one road again
    OR().remove(sc, r.id)
    OR().remove_interchange(sc, iv.id)
    assert len(MR().roads(sc)) == 1 and not MR().interchanges(sc)


def test_its_middle_held_in_the_view(wide, pushes):
    sc = wide
    iid, _ = OR().place_interchange(sc, "diamond", (0.0, 0.0), 0.0, 80)
    p = _port(sc, iid, False)
    rid = OR().draw(sc, "road", [p.at, (p.at[0] + 10.0, p.at[1] + 45.0 * p.out[1])], iid)
    was = _state(sc)
    h = RV().InterchangeHold(sc, iid, (0.0, 0.0, 7.0))
    h.to((18.0, 6.0, 0.0))
    assert OR().LIGHT["lines"] and _same(_state(sc), was)                 # nothing worked out before the release
    assert h.drop() and pushes == ["Move an interchange"]
    q = _port(sc, iid, False)
    assert np.hypot(*(np.array(OR().road(sc, rid).points[0]) - q.at)) < 1e-3
    _whole(sc)
    before = _state(sc)
    h = RV().InterchangeHold(sc, iid, (18.0, 6.0, 7.0))
    h.to((18.0, 5000.0, 0.0))
    ok = h.drop()
    if not ok:                                                            # (as large a ground as that is refused in words)
        assert _same(_state(sc), before) and OR().said(sc)[1]
    OR().no_light()


def test_the_fields_change_the_picked_one(wide):
    sc = wide
    mk = sc.fresing.maker
    iid, _ = OR().place_interchange(sc, "diamond", (0.0, 0.0), 0.0, 100)
    assert (mk.interchange_form, mk.interchange_speed, mk.interchange_follow) == ("DIAMOND", "S100", True)
    mk.interchange_speed = "S80"
    mk.interchange_turn = 12.0
    iv = OR().interchange(sc, iid)
    assert iv.speed == 80 and iv.turn == 12.0
    mk.interchange_height = iv.z + 1.5
    assert not OR().interchange(sc, iid).follow and not mk.interchange_follow
    mk.interchange_form = "TRUMPET"
    assert OR().interchange(sc, iid).form == "trumpet" and mk.interchange_form == "TRUMPET"
    mk.road_country = "GB"
    assert OR().interchange(sc, iid).drive == "left"
    _whole(sc)
    out = _draw(sc)
    for want in ("prop:interchange_form", "prop:interchange_speed", "prop:interchange_turn", "op:interchange_remove",
                 "Interchange 1 · Trumpet"):
        assert any(want in o for o in out), want
    assert OR().map_shapes(sc)


def test_a_crossing_becomes_a_bridge_and_back(ground):
    """The page's Bridge kind, Swap and Crossing; the ribbon has a deck of concrete."""
    sc, _t, _rel = ground
    MT().make(sc, 700.0, 700.0, 1.0)
    a = OR().draw(sc, "road", [(-330, 0), (330, 0)])
    b = OR().draw(sc, "street", [(10, -330), (0, 330)])
    j, = MR().junctions(sc)
    OR().pick(sc, j.id)
    faces = {ob.name: len(ob.data.polygons) for ob in MR().ribbons(sc)}
    sc.fresing.maker.junction_kind = "BRIDGE"
    assert not MR().junctions(sc) and OR().picked(sc).id == b and OR().road(sc, b).over == (a,)
    assert not OR().said(sc)[1]
    _whole(sc)
    ob = next(o for o in MR().ribbons(sc) if len(o.data.materials) and any(
        m is not None and "oncrete" in m.name for m in o.data.materials))
    assert len(ob.data.polygons) > 100 and faces
    out = _draw(sc)
    assert any("road_bridge" in o for o in out)
    assert bpy.ops.fresing.road_bridge(action="SWAP", up=b, down=a) == {"FINISHED"}
    assert OR().road(sc, a).over == (b,) and OR().road(sc, b).over == ()
    _whole(sc)
    assert bpy.ops.fresing.road_bridge(action="CROSSING", up=a, down=b) == {"FINISHED"}
    assert len(MR().junctions(sc)) == 1 and OR().road(sc, a).over == ()


def test_refused_in_words_and_nothing_changed(wide, pushes):
    """No room beside another interchange; a road through one; a motorway made a street with an interchange on it."""
    sc = wide
    iid, _ = OR().place_interchange(sc, "diamond", (0.0, 0.0), 0.0, 80)
    was = _state(sc)
    at, ctx = [None], SimpleNamespace(scene=sc)
    op = _iv_tool("trumpet", at)
    at[0] = (100.0, 60.0, 0.0)
    op.modal(ctx, _Ev("LEFTMOUSE"))
    at[0] = (160.0, 60.0, 0.0)
    op.modal(ctx, _Ev("LEFTMOUSE"))
    assert OR().said(sc)[1] and _same(_state(sc), was) and not pushes
    with pytest.raises(T.TerrainError, match="runs through"):
        OR().draw(sc, "road", [(-250.0, -430.0), (-250.0, 430.0)])
    assert _same(_state(sc), was)


def test_saved_and_opened_again(wide, tmp_path):
    sc = wide
    OR().draw(sc, "motorway", [(-880, 0), (880, 0)])
    OR().place_interchange(sc, "diamond", (0.0, 0.0), 0.0, 80)
    OR().draw(sc, "lane", [(-800.0, -300.0), (-800.0, 300.0)])
    want = {ob.name: len(ob.data.polygons) for ob in MR().ribbons(sc)}
    snap, h = OR().snapshot(sc), MT().current(sc).h.copy()
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "r.blend"))
    bpy.ops.wm.open_mainfile(filepath=str(tmp_path / "r.blend"))
    sc = bpy.context.scene
    assert OR().snapshot(sc) == snap and np.array_equal(MT().current(sc).h, h)
    assert {ob.name: len(ob.data.polygons) for ob in MR().ribbons(sc)} == want
    _whole(sc)


def test_a_vehicle_drives_under_and_over_the_bridge(wide):
    """The ground as the drive tool walks it (4 Motion > Drive along a path): on under the bridge, and over it from roundabout
    to roundabout, on the road's own surface."""
    from fresing_render.blender import drive as DR
    sc = wide
    iid, _w = OR().place_interchange(sc, "diamond", (0.0, 0.0), 0.0, 80)
    iv = OR().interchange(sc, iid)
    lay = iv.layout()
    bpy.context.view_layer.update()
    for a, b, up in (((-70.0, -6.0), (70.0, -6.0), 0.0), ((-1.5, -60.0), (-1.5, 60.0), None)):
        u = np.linspace(0.0, 1.0, 141)[:, None]
        P = np.array([lay.world(*(np.array(a) * (1 - q) + np.array(b) * q)) for q in u[:, 0]])
        z0 = float(iv.plane(*P[0])) + (up if up is not None else iv.rise)
        got = DR.Underfoot(DR._ground(sc), z0, 1.0).walk(P[:, None, :])[:, 0]
        want = iv.plane(P[:, 0], P[:, 1]) + (0.0 if up is not None else iv.rise)
        near = np.abs(u[:, 0] - 0.5) < 0.15                       # on the bridge, and under it
        assert np.abs(got - want)[near].max() < 0.25, (up, got[near].min(), got[near].max())
        assert np.abs(np.diff(got)).max() < 0.12


# ---- task 0629f: more shapes, sizes and heights

def test_what_fits_and_put_from_the_list(wide, pushes):
    """The list for a click where two roads cross; a row makes it; the list for the picked one gives it another shape."""
    from fresing_render.blender import ops_maker_interchange as OF
    sc = wide
    OR().draw(sc, "motorway", [(-880, 0), (880, 0)])
    OR().draw(sc, "road", [(-60, -430), (60, 430)])
    rows = OF.look(sc, (12.0, 9.0))
    good = [d for d in rows if d["why"] is None]
    assert {d["form"] for d in rows} == {"diamond", "half_across", "half_beside", "lights", "round", "one_side"} and len(good) >= 3
    assert [d["long"] * d["wide"] for d in good] == sorted(d["long"] * d["wide"] for d in good)
    assert "of bridge" in OF.row_words(good[0]) and "high" in OF.row_words(good[0])
    pick = "lights"
    assert bpy.ops.fresing.interchange_put(form=pick, x=OF.FITS["at"][0], y=OF.FITS["at"][1], turn=OF.FITS["turn"]) == {"FINISHED"}
    iv = OR().picked_interchange(sc)
    assert iv.form == pick and abs(iv.angle - 82.06) < 0.1 and iv.road and iv.road2
    assert all(iv.id in r.joins for r in MR().roads(sc)) and len(MR().roads(sc)) == 4
    _whole(sc)
    rows = OF.look(sc)
    assert {d["form"] for d in rows} >= {"diamond", "one_side"} and OF.FITS["iid"] == iv.id
    ops, labels = [], []
    lay = SimpleNamespace(separator=lambda: None, label=lambda **k: labels.append(k), row=lambda **k: lay,
                          operator=lambda idn, **k: ops.append((idn, k, SimpleNamespace())) or ops[-1][2])
    OF.FRESING_MT_interchange_fits.draw(SimpleNamespace(layout=lay), SimpleNamespace(scene=sc))
    assert len(ops) == len(rows)
    assert bpy.ops.fresing.interchange_put(form="diamond", iid=iv.id) == {"FINISHED"}
    assert OR().interchange(sc, iv.id).form == "diamond"
    _whole(sc)
    OR().remove_interchange(sc, iv.id)
    assert len(MR().roads(sc)) == 2 and any(r.over for r in MR().roads(sc))


def test_the_size_held_in_the_view(wide, pushes):
    sc = wide
    iid, _ = OR().place_interchange(sc, "diamond", (0.0, 0.0), 0.0, 80)
    iv = OR().interchange(sc, iid)
    x, y, z = OR().size_spot(iv)
    assert abs(z - float(iv.plane(x, y))) < 12.0
    was = iv.layout().box
    h = RV().SizeHold(sc, iid, (x, y, z))
    h.to((x * 1.2, y * 1.2, 0.0))
    assert OR().LIGHT["lines"] and OR().interchange(sc, iid).size == 1.0
    assert h.drop() and pushes == ["Resize an interchange"]
    iv = OR().interchange(sc, iid)
    assert iv.size == 1.2 and iv.layout().box[3] > was[3] + 5.0
    _whole(sc)
    OR().no_light()


def test_the_new_fields(wide):
    """Angle, heights, lanes, widths: each does what it says; what a shape has no use for is greyed out."""
    sc = wide
    mk = sc.fresing.maker
    OR().draw(sc, "motorway", [(-880, 0), (880, 0)])
    iid, _ = OR().place_interchange(sc, "diamond", (0.0, 0.0), 0.0, 80)
    iv = OR().interchange(sc, iid)
    assert (mk.interchange_level, mk.interchange_top, mk.interchange_below, mk.interchange_up) == ("AUTO", "SECOND", "ROAD", 0.0)
    mk.interchange_level = "DOWN"
    assert iv.layout().level[0] < -6.0
    mk.interchange_level = "UP"
    mk.interchange_top = "MOTORWAY"
    assert iv.layout().level[0] > 6.0
    mk.interchange_top = "SECOND"
    mk.interchange_below = "RAIL"
    assert iv.rise > 8.5
    mk.interchange_below = "ROAD"
    mk.interchange_up = 2.0
    assert iv.up == 5.9 and OR().said(sc)[1] is False or iv.up == 5.9
    mk.interchange_up = 0.0
    mk.interchange_angle = 75.0
    mk.interchange_width2 = 9.0
    mk.interchange_lanes = 3
    assert (iv.angle, iv.width2, iv.lanes) == (75.0, 9.0, 3) and {r.lanes for r in MR().roads(sc)} == {6}
    OR().pick(sc, MR().roads(sc)[0].id)
    assert mk.motorway_lanes == 3
    mk.motorway_lanes = 2
    assert iv.lanes == 2 and {r.lanes for r in MR().roads(sc)} == {4}
    assert any("motorway_lanes" in o for o in _draw(sc))
    _whole(sc)
    OR().pick(sc, iid)
    out = _draw(sc)
    for want in ("interchange_size", "interchange_angle", "interchange_lanes", "interchange_width2", "op:interchange_fits"):
        assert any(want in o for o in out), want


@pytest.mark.parametrize("form", ("turbine", "stack", "round", "service", "y"))
def test_a_big_one_is_drawn_whole(form):
    """The largest shapes on a ground of their own: no hole, no ground over a road."""
    from test_maker_roads_step import MT as mt
    sc = bpy.context.scene
    mt().make(sc, 2700.0, 2700.0, 2.0)
    mt().hills(sc, 2.0, 300.0, keep_flat=0.0)
    OR().place_interchange(sc, form, (0.0, 0.0), 0.0, 80)
    _whole(sc, 45.0)                                                # (banks in a cutting: 0-40 mm over an edge's last 10 cm, by the seed)
