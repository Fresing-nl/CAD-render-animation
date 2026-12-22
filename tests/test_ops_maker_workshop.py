"""Task 0620b: the Workshop tab's tools and buttons (blender/ops_maker_workshop.py, maker_workshop_draw.py) in Blender
as a Python module – what can be run without a window: the corner drag (made again while the mouse moves in a small
file, drawn as outlines and made once at the release in a big one – and what each step costs with 25,000 objects),
Esc putting a corner back exactly, the pick, the walls following the plan when it is moved / turned / scaled (DESIGN
R4) but not when another plan is loaded, the plan's preview outlines, and the page's buttons (Walls from layer
replace / add, Doors from layer, Rebuild all, Remove, Remove the workshop). The modal tools themselves run in the
real app: ``tools/ui_test_maker_workshop.py``.

    ~/venv/bin/python -m pytest -q -s tests/test_ops_maker_workshop.py
"""

from __future__ import annotations

import json
import math
import os
import time

import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.core import workshop as W  # noqa: E402

NUMBERS: dict = {}


@pytest.fixture(scope="module", autouse=True)
def registered():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    yield
    out = os.environ.get("FR_WS_TOOLS_NUMBERS")
    if out:
        with open(out, "w") as f:
            json.dump(NUMBERS, f, indent=1, sort_keys=True)
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


def _mods():
    from fresing_render.blender import maker_plan, maker_workshop, maker_workshop_draw, ops_maker_workshop
    return maker_plan, maker_workshop, maker_workshop_draw, ops_maker_workshop


def _scene():
    from fresing_render.blender import workspaces
    _MP, MW, DR, _O = _mods()
    bpy.ops.wm.read_homefile(use_empty=True)
    workspaces.use_all(bpy.context.scene)
    MW.forget()
    DR.release(everything=True)
    return bpy.context.scene


def _hall(tmp_path):
    """The made-up 40.3 x 22.3 m hall's DXF under the floor, its walls from A-WALL."""
    MP, MW, _DR, _O = _mods()
    sc = _scene()
    MP.set_up_test(sc, str(tmp_path), "DXF", in_picture=False)
    MW.from_layer(sc, "A-WALL", eaves=7.0, roof="pitched")
    return sc


def _corners(sc) -> dict:
    return {k: tuple(v) for k, v in _mods()[1].get(sc).nodes.items()}


def _fresh_meshes(sc) -> bool:
    """The workshop as it stands is a fresh build of its stored settings (vertex for vertex)."""
    from tests.test_maker_workshop import _same_as_fresh
    _same_as_fresh(sc, "after the tool")
    return True


# -------------------------------------------------------------------------------------------------- the corner drag

def test_a_corner_dragged_in_a_small_file_is_made_again_as_the_mouse_moves():
    _MP, MW, DR, O = _mods()
    sc = _scene()
    MW.new_from(sc, W.example())
    text = MW.state(sc).workshop
    drag = O._Drag(sc, "B")
    assert drag.live
    drag.move((26.7, 0.4), 0.05)
    assert MW.state(sc).workshop != text and MW.get(sc).nodes["B"] == pytest.approx((26.7, 0.0))  # square to A
    drag.move((27.3, 0.0), 0.05)
    assert drag.commit()
    assert MW.get(sc).nodes["B"] == pytest.approx((27.3, 0.0))
    assert _fresh_meshes(sc)


def test_esc_puts_a_dragged_corner_back_exactly():
    _MP, MW, DR, O = _mods()
    sc = _scene()
    MW.new_from(sc, W.example())
    text = MW.state(sc).workshop
    drag = O._Drag(sc, "B")
    drag.move((30.0, 3.0), 0.05, snap=False)
    assert MW.state(sc).workshop != text
    drag.cancel()
    assert MW.state(sc).workshop == text
    assert _fresh_meshes(sc)


def test_a_corner_put_down_where_it_was_changes_nothing():
    _MP, MW, DR, O = _mods()
    sc = _scene()
    MW.new_from(sc, W.example())
    text = MW.state(sc).workshop
    drag = O._Drag(sc, "B")
    drag.move((28.0, 0.0), 0.05)
    drag.move((26.0, 0.0), 0.05)
    assert not drag.commit()
    assert MW.state(sc).workshop == text


def test_a_corner_dragged_in_a_big_file_is_drawn_and_made_once_at_the_release(monkeypatch):
    """With 25,000 other objects (DESIGN §4): while the mouse moves only the outlines are worked out – nothing in the
    project changes –, the walls are made once at the release. Numbers for the report."""
    _MP, MW, DR, O = _mods()
    sc = _scene()
    me = bpy.data.meshes.new("tri")
    me.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [(0, 1, 2)])
    coll = bpy.data.collections.new("many")
    for i in range(25000):
        coll.objects.link(bpy.data.objects.new(f"o{i}", me))
    sc.collection.children.link(coll)
    MW.new_from(sc, W.example())
    bpy.context.view_layer.update()
    text = MW.state(sc).workshop
    drag = O._Drag(sc, "B")
    assert not drag.live
    steps = []
    for k in range(20):
        t0 = time.perf_counter()
        drag.move((26.0 + 0.1 * (k + 1), 0.0), 0.05)
        steps.append(time.perf_counter() - t0)
    assert MW.state(sc).workshop == text and DR.DRAW["outline"]
    t0 = time.perf_counter()
    assert drag.commit()
    bpy.context.view_layer.update()
    release = time.perf_counter() - t0
    assert MW.get(sc).nodes["B"] == pytest.approx((28.0, 0.0)) and not DR.DRAW["outline"]
    # the same steps made live, for comparison (what the small-file way would cost here)
    monkeypatch.setattr(O, "LIVE_LIMIT", 10 ** 9)
    drag = O._Drag(sc, "B")
    live = []
    for k in range(3):
        t0 = time.perf_counter()
        drag.move((28.0 + 0.1 * (k + 1), 0.0), 0.05)
        bpy.context.view_layer.update()
        live.append(time.perf_counter() - t0)
    drag.cancel()
    NUMBERS["drag_25k"] = dict(outline_step_ms=[round(t * 1000, 2) for t in steps[:5]],
                               outline_step_max_ms=round(max(steps) * 1000, 2), release_with_update_s=round(release, 3),
                               live_step_with_update_s=[round(t, 3) for t in live])
    print("\ncorner drag with 25,000 objects:", NUMBERS["drag_25k"])
    assert max(steps) < 0.05                                   # a drawing step stays far below a frame
    assert _fresh_meshes(sc)


# ----------------------------------------------------------------------------------------------------------- pick

def test_a_click_picks_corner_wall_opening_column_and_room():
    _MP, MW, DR, O = _mods()
    sc = _scene()
    MW.new_from(sc, W.example())
    ws = MW.get(sc)
    st = MW.state(sc)
    assert O._pick(sc, ws.nodes["B"], 0.3) == "corner B"
    w = ws.wall("wAB")
    assert O._pick(sc, (13.0, 0.05), 0.3).startswith("wall ")
    o = ws.openings[0]
    spec = W.opening_spec(ws, o.id)
    assert O._pick(sc, spec["centre"], 0.3) == f"opening {o.id}"
    cid = MW.add_column(sc, 5.0, 5.0)
    assert O._pick(sc, (5.1, 5.0), 0.1) == f"column {cid}"
    room = O._pick(sc, (20.0, 12.0), 0.3)
    assert room.startswith("room ") and st.pick == room
    assert O._pick(sc, (500.0, 500.0), 0.3) == "" and st.pick == ""
    assert w.a == "A"
    for text in ("corner B", f"opening {o.id}", room, f"column {cid}", "wall wAB"):
        st.pick = text
        assert DR.pick_shapes(sc), text                       # the view can show it
        assert O._picked_words(sc) != "Nothing picked"


# ------------------------------------------------------------------------------------------- the walls follow the plan

def test_the_walls_follow_the_plan_moved_turned_and_scaled(tmp_path):
    MP, MW, DR, O = _mods()
    sc = _hall(tmp_path)
    ws = MW.get(sc)
    a = _corners(sc)
    MP.move_to(sc, 2.0, -1.0)                                   # Move (the click stores it like this)
    b = _corners(sc)
    assert all(b[k] == pytest.approx((a[k][0] + 2.0, a[k][1] - 1.0)) for k in a)
    c = MP.centre(sc)
    MP.turn_by(sc, math.radians(90.0), c)                       # Turn
    d = _corners(sc)
    assert all(d[k] == pytest.approx((c[0] - (b[k][1] - c[1]), c[1] + (b[k][0] - c[0]))) for k in a)
    p0 = next(iter(d.values()))
    far = max(d.values(), key=lambda q: math.dist(q, p0))
    was = math.dist(p0, far)
    MP.set_scale(sc, p0, far, was * 1.5, straighten=False)     # Set the scale: the walls grow with the plan
    e = _corners(sc)
    assert math.dist(e[next(iter(d))], p0) < 1e-6
    assert math.dist(p0, e[[k for k, v in d.items() if v == far][0]]) == pytest.approx(was * 1.5)
    assert [w.thickness for w in MW.get(sc).walls] == [w.thickness for w in ws.walls]
    # the plan's lines still lie on the walls' faces
    from fresing_render.core import workshop_trace as T
    traced = T.walls_from_layer(MP.floor_lines(sc), layer="A-WALL")
    assert sorted(round(x, 3) for p in traced.nodes for x in p) == \
        sorted(round(x, 3) for p in MW.get(sc).nodes.values() for x in p)
    assert _fresh_meshes(sc)


def test_another_plan_loaded_leaves_the_walls_where_they_are(tmp_path):
    MP, MW, DR, O = _mods()
    sc = _hall(tmp_path)
    a = _corners(sc)
    MP.load(sc, MP.write_test_hall(str(tmp_path), "PDF"))
    assert _corners(sc) == a


def test_the_plan_moved_by_the_mouse_shows_the_walls_where_they_will_go(tmp_path):
    from fresing_render.core import plan as P
    MP, MW, DR, O = _mods()
    sc = _hall(tmp_path)
    was = MP.placement(sc)
    MP.apply_place(sc, P.Placement(was.unit_m, was.turn, was.x + 3.0, was.y))   # Move while the mouse moves
    assert DR.DRAW["plan"] and DR.active()
    xs = [p[0] for q in DR.DRAW["plan"] for p in q]
    walls_x = [p[0] for q in __import__("fresing_render.core.workshop_draw", fromlist=["x"]).outlines(MW.get(sc))
               for p in q]
    assert min(xs) == pytest.approx(min(walls_x) + 3.0)
    MP.apply_place(sc)                                          # Esc: back at its stored place
    assert not DR.DRAW["plan"] and not DR.active()


def test_no_workshop_the_plan_moves_alone(tmp_path):
    MP, MW, DR, O = _mods()
    sc = _scene()
    MP.set_up_test(sc, str(tmp_path), "DXF", in_picture=False)
    MP.move_to(sc, 1.0, 1.0)
    assert not MW.has_workshop(sc)


# ---------------------------------------------------------------------------------------------- the page's buttons

def test_walls_from_layer_replace_add_and_its_list_of_layers(tmp_path):
    MP, MW, DR, O = _mods()
    sc = _scene()
    assert not bpy.ops.fresing.ws_from_layer.poll()             # no plan: no layers
    MP.set_up_test(sc, str(tmp_path), "DXF", in_picture=False)
    names = [i[0] for i in O._layers(None, bpy.context)]
    assert "A-WALL" in names and "A-DOOR" in names
    assert O._likely(O._layers(None, bpy.context), "WALL") == "A-WALL"
    assert O._likely(O._layers(None, bpy.context), "DOOR") == "A-DOOR"
    assert bpy.ops.fresing.ws_from_layer(layer="A-WALL", how="REPLACE") == {"FINISHED"}
    assert len(MW.get(sc).walls) == 4
    MW.move_corner(sc, next(iter(MW.get(sc).nodes)), -3.0, -3.0)
    assert bpy.ops.fresing.ws_from_layer(layer="A-WALL", how="REPLACE") == {"FINISHED"}
    assert len(MW.get(sc).walls) == 4 and len(MW.get(sc).rooms) == 1
    assert bpy.ops.fresing.ws_from_layer(layer="A-WALL", how="ADD") == {"FINISHED"}
    assert len(MW.get(sc).walls) == 4                           # the same walls again: nothing doubled
    assert bpy.ops.fresing.ws_doors_from_layer(layer="A-DOOR") == {"FINISHED"}
    assert len(MW.get(sc).openings) == 1 and MW.get(sc).openings[0].kind == "roller"
    assert _fresh_meshes(sc)


def test_rebuild_remove_item_and_remove_the_workshop():
    _MP, MW, DR, O = _mods()
    sc = _scene()
    assert not bpy.ops.fresing.ws_rebuild.poll() and not bpy.ops.fresing.ws_remove.poll()
    MW.new_from(sc, W.example())
    obs = MW.objects(sc)
    bpy.data.objects.remove(next(iter(obs.values())))          # an object removed by hand
    assert bpy.ops.fresing.ws_rebuild() == {"FINISHED"}
    assert set(MW.objects(sc)) == set(obs)
    st = MW.state(sc)
    st.pick = "room " + MW.get(sc).rooms[0].id
    assert not bpy.ops.fresing.ws_remove_item.poll()           # a room is not removed (its walls are)
    o = MW.get(sc).openings[0].id
    st.pick = f"opening {o}"
    assert bpy.ops.fresing.ws_remove_item() == {"FINISHED"}
    assert o not in {x.id for x in MW.get(sc).openings} and st.pick == ""
    st.pick = "corner B"
    assert bpy.ops.fresing.ws_corner.poll() is not None
    assert bpy.ops.fresing.ws_remove_item() == {"FINISHED"} and "B" not in MW.get(sc).nodes
    assert _fresh_meshes(sc)
    assert bpy.ops.fresing.ws_remove() == {"FINISHED"}
    assert not MW.has_workshop(sc) and MW.collection(sc, make=False) is None


def test_the_tools_need_the_makers_window():
    """Without the Surroundings maker's window (Blender as a module has none) the tools say so and do nothing."""
    _MP, MW, DR, O = _mods()
    sc = _scene()
    MW.new_from(sc, W.example())
    for op in (bpy.ops.fresing.ws_draw, bpy.ops.fresing.ws_pick, bpy.ops.fresing.ws_opening,
               bpy.ops.fresing.ws_column):
        assert op("INVOKE_DEFAULT") in ({"CANCELLED"}, {"PASS_THROUGH"})   # (no window: passed on)
    assert not DR.active()


def test_every_tool_and_button_has_the_id_the_page_uses():
    from fresing_render.blender import ops_maker_workshop as O
    ids = {c.bl_idname for c in O.CLASSES}
    assert ids == {"fresing.ws_draw", "fresing.ws_pick", "fresing.ws_corner", "fresing.ws_opening",
                   "fresing.ws_column", "fresing.ws_from_layer", "fresing.ws_doors_from_layer", "fresing.ws_rebuild",
                   "fresing.ws_remove", "fresing.ws_remove_item", "fresing.ws_crane_lead", "fresing.ws_lamps_set"}
    for c in O.CLASSES:
        if c.bl_idname in ("fresing.ws_draw", "fresing.ws_pick", "fresing.ws_corner", "fresing.ws_opening",
                           "fresing.ws_column"):
            assert "UNDO" not in c.bl_options, c.bl_idname      # task 0565: the modals push their own steps
        assert not getattr(c, "fr_client_view", None)            # the Client view does not edit workshops
