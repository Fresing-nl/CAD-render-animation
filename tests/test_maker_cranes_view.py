"""Task 0623c: the workshop's cranes in the maker's view – the live corner drag holds them and they follow once at
the release (``maker_cranes.HOLD`` in ``ops_maker_workshop._Drag``), a click inside a runway's area picks its crane
("crane k1"), the runways drawn (``maker_workshop_draw.crane_shapes``) and *Lift and move* (``fresing.ws_crane_lead``:
from the room's largest door to over the machine, the hook at its highest on the way, no part of the crane through the
machine). Blender as a Python module; the modal tools themselves run in the real app (0623d's test).

    ~/venv/bin/python -m pytest -q -s tests/test_maker_cranes_view.py
"""

from __future__ import annotations

import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.core import workshop as W  # noqa: E402
from fresing_render.core import workshop_crane as C  # noqa: E402

MILL = os.path.join(os.path.dirname(fresing_render.__file__), "data", "test_mill.step")


@pytest.fixture(scope="module", autouse=True)
def registered():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    yield
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


def _mods():
    from fresing_render.blender import (maker_cranes, maker_workshop, maker_workshop_draw, ops_maker_workshop,
                                        workshop_crane)
    return maker_workshop, maker_cranes, workshop_crane, ops_maker_workshop, maker_workshop_draw


def _empty():
    from fresing_render.blender import workspaces
    MW, MC, _WC, _O, DR = _mods()
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    workspaces.use_all(sc)
    MW.forget()
    DR.release(everything=True)
    MC.HOLD[0] = 0
    return sc


def _hall(w=30.0, d=18.0, eaves=8.0, doors=True):
    MW = _mods()[0]
    sc = _empty()
    ws = W.rectangle(w, d, eaves=eaves, roof="pitched", pitch=8)
    ws.rooms[0].columns = "walls"
    if not doors:
        ws.openings = []
    MW.new_from(sc, ws)
    return sc


def _far_corners(sc):
    ws = _mods()[0].get(sc)
    xs = sorted({p[0] for p in ws.nodes.values()})
    return [k for k, p in ws.nodes.items() if abs(p[0] - xs[-1]) < 1e-6]


def _shown(root) -> bool:
    return all(not c.hide_viewport for c in root.users_collection)


# ------------------------------------------------------------------------------------------- the live corner drag

def test_a_live_corner_drag_holds_the_cranes_and_they_follow_at_the_release():
    MW, MC, WC, O, _DR = _mods()
    sc = _hall()
    MC.add(sc, "r1", capacity_t=10, girders=2)
    root = MC.roots(sc)["k1"]
    c0 = WC.crane_of(root)
    joints = [j.name for j in sc.fresing.joints]
    a, b = _far_corners(sc)
    # the first corner: while the walls follow the mouse the crane is left as it stands (no remake, not hidden)
    drag = O._Drag(sc, a)
    assert drag.live and MC.HOLD[0] == 1
    x, y = MW.get(sc).nodes[a]
    for k in range(1, 7):
        drag.move((x + 1.0 * k, y), 0.05, snap=False)
        assert MW.get(sc).nodes[a][0] == pytest.approx(x + 1.0 * k)
        assert WC.crane_of(root).to_data() == c0.to_data() and _shown(root)
    assert MC.PENDING[0]
    assert drag.commit()
    assert MC.HOLD[0] == 0 and not MC.PENDING[0]
    # one corner out: no rectangle where the bridge sweeps – the crane is hidden (kept), said in words
    assert O.TIMES["cranes"].get("hidden") == 1 and not _shown(root)
    assert any("rectangle" in p for p in MW.problems(sc))
    # the second corner: the hall is a rectangle again, the crane comes back 6 m longer, its joints kept
    drag = O._Drag(sc, b)
    x, y = MW.get(sc).nodes[b]
    drag.move((x + 6.0, y), 0.05, snap=False)
    assert MC.HOLD[0] == 1 and not _shown(root)
    assert drag.commit()
    root = MC.roots(sc)["k1"]
    assert MC.HOLD[0] == 0 and _shown(root) and O.TIMES["cranes"]["remade"] == 1
    assert WC.crane_of(root).length == pytest.approx(c0.length + 6.0, abs=1e-3)
    assert [j.name for j in sc.fresing.joints] == joints


def test_esc_during_a_live_drag_leaves_the_crane_as_it_was():
    MW, MC, WC, O, _DR = _mods()
    sc = _hall()
    MC.add(sc, "r1")
    root = MC.roots(sc)["k1"]
    c0 = WC.crane_of(root).to_data()
    text = MW.state(sc).workshop
    a = _far_corners(sc)[0]
    drag = O._Drag(sc, a)
    x, y = MW.get(sc).nodes[a]
    drag.move((x + 3.0, y), 0.05, snap=False)
    drag.cancel()
    assert MC.HOLD[0] == 0 and not MC.PENDING[0]
    assert MW.state(sc).workshop == text and WC.crane_of(root).to_data() == c0 and _shown(root)
    drag.cancel()                                             # (twice: the hold is never taken down twice)
    assert MC.HOLD[0] == 0
    # put down where it was: nothing changes, the hold goes too
    drag = O._Drag(sc, a)
    assert MC.HOLD[0] == 1
    assert not drag.commit()
    assert MC.HOLD[0] == 0


def test_a_drag_in_a_big_file_holds_nothing_and_the_crane_follows_at_the_release(monkeypatch):
    MW, MC, WC, O, DR = _mods()
    sc = _hall()
    MC.add(sc, "r1")
    a, b = _far_corners(sc)
    monkeypatch.setattr(O, "LIVE_LIMIT", 0)
    length = WC.crane_of(MC.roots(sc)["k1"]).length
    for k in (a, b):
        drag = O._Drag(sc, k)
        assert not drag.live and MC.HOLD[0] == 0
        x, y = MW.get(sc).nodes[k]
        drag.move((x + 4.0, y), 0.05, snap=False)
        assert DR.DRAW["outline"]
        assert drag.commit()
    assert WC.crane_of(MC.roots(sc)["k1"]).length == pytest.approx(length + 4.0, abs=1e-3)


def test_a_failed_release_still_takes_the_hold_down(monkeypatch):
    MW, MC, _WC, O, _DR = _mods()
    sc = _hall()
    MC.add(sc, "r1")
    a = _far_corners(sc)[0]
    drag = O._Drag(sc, a)
    x, y = MW.get(sc).nodes[a]
    drag.move((x + 1.0, y), 0.05, snap=False)
    monkeypatch.setattr(O, "LIVE_LIMIT", 0)
    drag.live = False

    def boom(*_a, **_k):
        raise W.WorkshopError("no")
    monkeypatch.setattr(MW, "move_corner", boom)
    with pytest.raises(W.WorkshopError):
        drag.commit()
    assert MC.HOLD[0] == 0


# ------------------------------------------------------------------------------------------------- pick and drawing

def test_a_click_in_a_runways_area_picks_its_crane():
    MW, MC, WC, O, DR = _mods()
    sc = _hall(w=40.0)
    kid = MC.add(sc, "r1", capacity_t=10, girders=2)
    MC.add_second(sc, kid, capacity_t=5, girders=1, name="Crane B")
    st = MW.state(sc)
    rs = MC.roots(sc)
    near, far = WC.hook_point(sc, rs["k1"]), WC.hook_point(sc, rs["k1.2"])
    assert O._pick(sc, (near.x + 0.5, near.y), 0.3) == "crane k1"
    assert O._pick(sc, (far.x - 0.5, far.y), 0.3) == "crane k1.2" and st.pick == "crane k1.2"
    assert MC.picked(sc)[0] == "k1.2" and MC.picked(sc)[1].crane.name == "Crane B"
    words = O._picked_words(sc)
    assert words.startswith("The crane \"Crane B\": 5 t") and "span" in words
    assert DR.pick_shapes(sc) and len(DR.pick_shapes(sc)[0]) == 4
    # a corner, a wall and a column still win over the crane under them
    ws = MW.get(sc)
    k0 = next(iter(ws.nodes))
    assert O._pick(sc, ws.nodes[k0], 0.3) == f"corner {k0}"
    # outside every runway (in the room, beyond the rails' area): the room
    area = MC.placed(sc)[0].area
    ys = sorted(p[1] for p in area)
    assert O._pick(sc, (20.0, ys[0] - 0.2), 0.05).startswith("room ")
    # the view's runways: two rails (one runway), one area – also while nothing is picked, when the page holds it
    rails, areas = DR.crane_shapes(sc)
    assert len(rails) == 2 and len(areas) == 1
    st.pick = ""
    assert not DR.cranes_shown(sc)
    DR.cranes_step(True)
    assert DR.cranes_shown(sc) and DR.active()
    DR.cranes_step(False)
    assert not DR.cranes_shown(sc) and not DR.active()
    st.pick = "crane k1"
    assert DR.cranes_shown(sc)


def test_the_plan_the_view_asks_is_kept_per_settings_text():
    MW, MC, _WC, _O, _DR = _mods()
    sc = _hall()
    MC.add(sc, "r1")
    a = MC.placed(sc)
    assert MC.placed(sc) is a
    MW.set_room(sc, "r1", eaves=9.0)
    b = MC.placed(sc)
    assert b is not a and b[0].crane.rail_z > a[0].crane.rail_z + 0.9


# ------------------------------------------------------------------------------------------------- Lift and move

@pytest.fixture(scope="module")
def mill_hall(tmp_path_factory):
    MW, MC, _WC, _O, _DR = _mods()
    _empty()
    assert bpy.ops.fresing.import_step(filepath=MILL, quality="draft") == {"FINISHED"}
    sc = bpy.context.scene
    MW.set_up_test(sc, str(tmp_path_factory.mktemp("ws")))
    MC.add(sc, MW.get(sc).rooms[0].id, capacity_t=10, girders=2)
    return sc


def _crane_moving(WC, root):
    return [ob for k, ob in WC.objects(root).items()
            if k.split("/")[0] in ("bridge", "trolley", "hook", "rope") and ob.type == "MESH" and len(ob.data.vertices)]


def _box(ob):
    from fresing_render.blender import logic
    m = np.array(logic.world(ob))
    if ob.type == "MESH" and ob.data.shape_keys is None and not ob.modifiers:
        v = np.array(ob.bound_box) @ m[:3, :3].T + m[:3, 3]
    else:
        dg = bpy.context.evaluated_depsgraph_get()
        me = ob.evaluated_get(dg).to_mesh()
        co = np.empty(len(me.vertices) * 3)
        me.vertices.foreach_get("co", co)
        ob.evaluated_get(dg).to_mesh_clear()
        v = co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
    return v.min(0), v.max(0)


def test_lift_and_move_from_the_door_to_over_the_machine(mill_hall):
    from fresing_render.blender import joints
    from fresing_render.blender import lead_motions as LM
    sc = mill_hall
    MW, MC, WC, _O, _DR = _mods()
    root = MC.roots(sc)["k1"]
    pick, place, words = MC.lift_points(sc, "k1")
    assert "largest door" in words and "over the machine" in words
    lo, hi = MC._machine_box(sc)
    assert place.x == pytest.approx((lo[0] + hi[0]) / 2) and place.z == pytest.approx(hi[2] + MC.PLACE_ABOVE)
    assert abs(lo[2]) < 1e-5 and pick.z == pytest.approx(lo[2], abs=1e-5)       # the hall's floor is at the mill's feet
    # the pick lies inside the room, just in from the roller door
    info = W.layout(MW.get(sc))[0]
    assert MC._inside((pick.x, pick.y), info.outline)
    door = next(o for o in MW.get(sc).openings if o.kind == "roller")
    spec = W.opening_spec(MW.get(sc), door.id)
    assert np.hypot(pick.x - spec["centre"][0], pick.y - spec["centre"][1]) == pytest.approx(
        spec["thickness"] / 2 + MC.DOOR_IN, abs=1e-6)
    # no crane picked, one crane in the hall: the button takes it; one undo step (an UNDO operator)
    MW.state(sc).pick = ""
    n = len(sc.fresing.lead_motions)
    assert bpy.ops.fresing.ws_crane_lead() == {"FINISHED"}
    assert "UNDO" in bpy.types.FRESING_OT_ws_crane_lead.bl_options
    assert len(sc.fresing.lead_motions) == n + 1
    lm = sc.fresing.lead_motions[-1]
    names = {k: WC.joint(sc, root, k).name for k in ("bridge", "trolley", "hoist")}
    rows = [(r.joint, round(r.v0, 4), round(r.v1, 4)) for r in lm.rows]
    assert [r[0] for r in rows] == [names["hoist"], names["bridge"], names["trolley"], names["hoist"]]
    assert rows[0][2] == 0.0 and rows[3][1] == 0.0                   # the hook travels at its highest
    s = C.sizes(WC.crane_of(root))
    assert rows[0][1] == pytest.approx(s.limits["hoist"][1], abs=1e-3)   # from the floor (as low as it goes)
    # at the end the hook's seat is over the machine's middle, PLACE_ABOVE over its top
    lm.position = 100.0
    bpy.context.view_layer.update()
    hp = WC.hook_point(sc, root)
    assert hp.x == pytest.approx(place.x, abs=0.01) and hp.y == pytest.approx(place.y, abs=0.01)
    assert hp.z == pytest.approx(place.z, abs=0.01)
    # nothing of the moving crane (bridge, trolley, hook block, rope) comes into the machine's box on the way
    from fresing_render.blender import tree_maps
    maps = tree_maps.Maps()                                   # the machine's parts (not the doors' or the crane's)
    parts = [ob for r in MW.machine_roots(sc) for ob in maps.children_recursive(r)
             if ob.type == "MESH" and len(ob.data.vertices)]
    assert len(parts) > 20
    boxes = [_box(ob) for ob in parts]
    worst = 1e9
    for pct in np.linspace(0.0, 100.0, 21):
        lm.position = float(pct)
        bpy.context.view_layer.update()
        for ob in _crane_moving(WC, root):
            a0, a1 = _box(ob)
            for b0, b1 in boxes:
                if (a0[:2] < b1[:2]).all() and (b0[:2] < a1[:2]).all() and a0[2] - b1[2] < worst:
                    worst = a0[2] - b1[2]
    assert worst >= 0.2, worst
    lm.position = 0.0
    joints.get_value(WC.joint(sc, root, "bridge"))


# --------------------------------------------------------------------- task 0623d: the example of the tour / PC check

def test_the_example_stands_on_the_floor_and_its_check_finds_faults(mill_hall):
    MW, MC, WC, _O, _DR = _mods()
    sc = mill_hall
    lo, _hi = MC._machine_box(sc)
    assert abs(lo[2]) < 1e-4                                          # the mill's feet on the floor, not 0.9 m in it
    for e in list(MW.get(sc).cranes):
        MC.remove(sc, e["id"])
    r = MC.set_up_test(sc, "")
    assert "10 t crane with 2 girders" in MC.check_test(sc) and r["lead_motion"].position == 0.0
    keep = sc.camera
    cam = MC.test_camera(sc)
    bpy.context.view_layer.update()
    from bpy_extras.object_utils import world_to_camera_view
    r["lead_motion"].position = 100.0
    bpy.context.view_layer.update()
    u = world_to_camera_view(sc, cam, WC.hook_point(sc, MC.roots(sc)[r["crane"]]))
    assert 0.2 < u.x < 0.8 and 0.2 < u.y < 0.8 and u.z > 0.0          # the hook over the mill is in the picture
    MC.show_test(sc, False)
    assert all(c.hide_render for c in MC.roots(sc)[r["crane"]].users_collection)
    MC.show_test(sc, True)
    MC.set_crane(sc, r["crane"], 0, capacity_t=5.0)
    with pytest.raises(RuntimeError, match="10 t"):
        MC.check_test(sc)
    MC.set_crane(sc, r["crane"], 0, capacity_t=10.0)
    r["lead_motion"].rows[3].v1 = 1.0                                 # the hook comes down somewhere else
    with pytest.raises(RuntimeError, match="ends"):
        MC.check_test(sc)
    sc.camera = keep


def test_lift_and_move_words_when_nothing_fits():
    MW, MC, _WC, _O, _DR = _mods()
    sc = _hall(doors=False)
    with pytest.raises(MW.WorkshopError, match="no crane yet"):
        MC.lift_and_move(sc)
    assert bpy.ops.fresing.ws_crane_lead.poll() is False
    MC.add(sc, "r1")
    _pick, _place, words = MC.lift_points(sc, "k1")
    assert "no door" in words and "no machine" in words
    lm, _w = MC.lift_and_move(sc)
    assert len(lm.rows) == 4
    with pytest.raises(MW.WorkshopError, match="no crane"):
        MC.lift_points(sc, "k9")
    MC.add(sc, "r1")                                          # (a second runway in the same room: not one crane)
    if len([q for q in MC.placed(sc) if q.made]) > 1:
        MW.state(sc).pick = ""
        with pytest.raises(MW.WorkshopError, match="Pick a crane"):
            MC.lift_and_move(sc)
