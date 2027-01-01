"""Task 0836g in Blender: placing, changing in place, sets, the quay's plain vehicles, the page's buttons, the drag, undo-free helpers."""
import json
import math

import bpy
import numpy as np
import pytest
from mathutils import Vector

import fresing_render
from fresing_render.blender import ground_drag, lamps, ops_vehicles as O, vehicle_hold as H, vehicle_pictures as VP, vehicle_sets as T, vehicles as B
from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import many as M, page as PG, spec as S

ops = bpy.ops.fresing


@pytest.fixture(scope="module")
def shapes(tmp_path_factory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    B.FOLDER[0] = str(tmp_path_factory.mktemp("vehicles"))
    yield
    B.FOLDER[0] = None
    fresing_render.unregister()


@pytest.fixture
def scene(shapes):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    O.PAGE.update(page=None, many="")
    O.PAGE.pop("turn", None)
    return bpy.context.scene


def curtain(**kw):
    return {**PG.sample(V.design("semi_curtain_long")), **kw}


def slab(scene, x, y, z, size=60.0, tilt=0.0):
    bpy.ops.mesh.primitive_plane_add(size=size, location=(x, y, z), rotation=(0, -tilt, 0))
    return bpy.context.object


def queue(scene, n=3, seed=2, **kw):
    return T.make(scene, M.ask(way="QUEUE", seed=seed, number=n, only=("trailer",), line=((-100.0 * n, 0.0), (0.0, 0.0)), **kw))


def lowest(root):
    bpy.context.view_layer.update()
    return [root.matrix_world @ Vector((*p, 0.0)) for p in T.feet(B.spec(root))]


def test_it_stands_on_a_slope_with_its_wheels(scene):
    slab(scene, 0, 0, 2.0, 200, math.radians(4))
    r = T.put(scene, curtain(), 5, 0, 0.5, 2.3)
    for p in lowest(r):
        assert p.z == pytest.approx(2.0 + p.x * math.tan(math.radians(4)), abs=.03)


def test_change_keeps_place_direction_lamps_and_plate(scene):
    slab(scene, 0, 0, 1.0, 100)
    r = T.put(scene, curtain(state="PARKED"), 4, 3, 0.8, 1.0)
    bpy.context.view_layer.update()
    was, sp = r.matrix_world.copy(), B.spec(r)
    n, words = T.change_all(scene, [(r, PG.sample(V.design("semi_tank_silo")))])
    bpy.context.view_layer.update()
    assert (n, words) == (1, []) and B.spec(r)["design"] == "semi_tank_silo"
    assert max(abs(a - b) for u, v in zip(was, r.matrix_world) for a, b in zip(u, v)) < .02
    assert lamps.state_of(r) == "PARKED" and B.spec(r).get("plate") == sp.get("plate")
    assert "Silo" in r.name
    r.name = "Our tanker"
    T.change_all(scene, [(r, curtain())])
    assert r.name == "Our tanker"


def test_only_the_changed_vehicle_gets_new_lights(scene):
    a, b = T.put(scene, curtain(), 0, 0), T.put(scene, curtain(), 0, 20)
    lights = {o.name for o in b.children if lamps.LIGHT in o}
    T.change_all(scene, [(a, PG.sample(V.design("semi_box_long")))])
    assert lights and lights == {o.name for o in b.children if lamps.LIGHT in o}
    assert any(lamps.LIGHT in o for o in a.children)


def test_shuffle_leaves_what_was_changed_moved_or_deleted(scene):
    sid, n, _w = queue(scene, 5)
    got = T.members(scene, sid)
    assert n == len(got) == 5
    changed, moved, dead, *rest = got
    T.change_all(scene, [(changed, PG.sample(V.design("semi_tank_fuel")))])
    moved.location.y += 3.0
    text, where, i = changed[B.TEXT], tuple(moved.location), T.by(dead)[1]
    B.remove(scene, dead)
    before = {o.name: o[B.TEXT] for o in rest}
    T.shuffle(scene, sid)
    left = T.members(scene, sid)
    assert changed in left and changed[B.TEXT] == text and moved in left and tuple(moved.location) == where
    assert i not in [T.by(o)[1] for o in left]
    assert {o[B.TEXT] for o in left if o not in (changed, moved)} != set(before.values())
    assert T.remove_set(scene, sid) == len(left) and not B.vehicles(scene) and not T.sets(scene)
    assert not [o for o in bpy.data.objects if lamps.LIGHT in o or lamps.GLOW in o]


def test_a_set_never_stands_in_something(scene):
    bpy.ops.mesh.primitive_cube_add(size=3, location=(8.75, 5, 1.5))
    a = M.ask(way="BAYS", seed=1, filled=1.0, only=("trailer",), line=((0.0, 0.0), (35.0, 0.0)))
    _sid, n, words = T.make(scene, a)
    assert n < 10 and "something stands there" in " ".join(words)
    for r in B.vehicles(scene):
        q = T._outline(r)
        assert not M.touch(q, np.array([(7.25, 3.5), (10.25, 3.5), (10.25, 6.5), (7.25, 6.5)]))


def test_the_ways_that_are_not_there_say_so(scene):
    assert "road" in T.why_not(scene, "ROAD") and "quay" in T.why_not(scene, "QUAY") and not T.why_not(scene, "QUEUE")
    with pytest.raises(RuntimeError, match="road"):
        ops.veh_many(way="ROAD", only={"trailer"})
    with pytest.raises(ValueError):
        T.swap_quay(scene)


# ---- the page's buttons
def test_the_page_as_the_buttons_use_it(scene):
    O.open_page(group="trailer")
    assert ops.veh_pick(design="semi_flat_long") == {"FINISHED"}
    assert ops.veh_paint(which="c1", colour="RAL 2004") == {"FINISHED"}
    assert O.page().sp["paint"]["c1"] == "RAL 2004"
    wm = bpy.context.window_manager
    wm.fr_v_c1_ral = "5010"
    assert O.page().sp["paint"]["c1"] == "RAL 5010"
    wm.fr_v_c1_ral = "nonsense"
    assert "no colour" in O.page().said[0]
    wm.fr_v_dirt = 60
    assert O.page().sp["dirt"] == .6
    ops.veh_lock(name="paint")
    ops.veh_random()
    assert O.page().sp["paint"]["c1"] == "RAL 5010"
    assert not B.vehicles(scene)                                        # nothing in the project before the click


def test_numbers_of_a_truck_are_sliders(scene):
    O.PAGE["page"] = PG.Page(PG.sample(V.design("truck_long_round")))
    O.ready()
    wm = bpy.context.window_manager
    f = S.field_of(O.page().sp, "wheelbase")
    auto = wm.fr_vn_wheelbase
    assert f.lo < auto < f.hi                                            # automatic: the slider says what it is
    wm.fr_vn_wheelbase = auto + 2 * f.step
    assert O.page().sp["wheelbase"] == pytest.approx(auto + 2 * f.step)
    ops.veh_set(path="wheelbase", act="AUTO")
    assert O.page().sp.get("wheelbase") is None


def test_change_several_only_what_was_chosen(scene):
    a, b = T.put(scene, curtain(), 0, 0), T.put(scene, PG.sample(V.design("semi_box_long")), 0, 10)
    O.open_page([a, b])
    ops.veh_paint(scheme="one")
    ops.veh_paint(which="c1", colour="RAL 6018")
    assert ops.veh_page(change=True) == {"FINISHED"}
    assert [B.spec(r)["design"] for r in (a, b)] == ["semi_curtain_long", "semi_box_long"]
    assert {B.spec(r)["paint"]["c1"] for r in (a, b)} == {"RAL 6018"}
    O.open_page([a, b])
    ops.veh_page(change=True, each=True)
    assert B.spec(a) != B.spec(b)


def test_a_click_puts_it_on_the_ground_and_beside_a_road_on_its_lane(scene):
    slab(scene, 0, 0, 0.5, 100)
    h = H.Hold(scene, curtain())
    h.aim((0, -30, 30.5), (0, 1, -1))
    assert h.at == pytest.approx((0, 0, .5), abs=1e-3)
    h.rotate(15)
    h.aim((0, -30, 30.5), (0, 1, -1))
    r = h.put(scene)
    bpy.context.view_layer.update()
    assert T.heading_of(r) == pytest.approx(math.radians(15), abs=1e-4) and r.matrix_world.translation.z == pytest.approx(.5, abs=1e-3)
    h.turned, h.lanes = False, [("r", M.Line([(-50, 1), (50, 1)]))]
    h.aim((0, -30, 30.5), (0, 1, -1))
    assert h.heading == pytest.approx(0, abs=1e-6) and h.place[1] == pytest.approx(1)
    h.aim((0, 0, 5), (0, 0, 1))                                         # the sky
    assert h.frame is None


def test_two_clicks_make_bays(scene):
    h = H.LineHold(scene, M.ask(way="BAYS", only=("trailer",), filled=1.0))
    h.aim((0, 0, 30), (0, 0, -1))
    assert not h.click() and not h.click()                              # the same place twice is no line
    h.aim((21, 0, 30), (0, 0, -1))
    assert len(h.outlines()) == 6 and h.click()
    _sid, n, _w = T.make(scene, h.wishes(scene))
    assert 0 < n <= 6


def test_a_vehicle_is_dragged_as_a_prop_and_stands_on_its_wheels(scene):
    r = T.put(scene, curtain(), 0, 0)
    slab(scene, 60, 0, 1.0, 40)
    bpy.context.view_layer.update()
    r.select_set(True)
    bpy.context.view_layer.objects.active = r
    assert ground_drag.what_moves(bpy.context)[0] == [r]
    ground_drag.drag_to(scene, [r], 60, 0, "", 5.0)
    assert r.matrix_world.translation.z == pytest.approx(1.0, abs=.01)


@pytest.mark.parametrize("kind", ("bus", "truck", "van", "trailer_car", "forklift"))
def test_a_dragged_vehicle_stands_on_the_road_not_on_its_lowest_corner(scene, kind):
    """Task 0888d: its tyres go up to 12 mm into the road; the drag took their lowest point for its feet and set it down that much too high."""
    d = next(d for d in V.designs_of(kind, False) if d.frame is not None)
    r = T.put(scene, V.new(kind, design=d.id), 0, 0)
    slab(scene, 60, 0, 1.0, 40)
    bpy.context.view_layer.update()
    ground_drag.drag_to(scene, [r], 60, 0, "", 5.0)
    assert r.matrix_world.translation.z == pytest.approx(1.0, abs=.001)


def test_the_newest_shape_only_when_asked(scene):
    r = T.put(scene, curtain(), 0, 0)
    sp = B.spec(r)
    r[B.TEXT] = S.write({**sp, "made": sp["made"] + "x" if isinstance(sp["made"], str) else -1})
    assert O.is_old(B.spec(r))
    r.select_set(True)
    bpy.context.view_layer.objects.active = r
    assert ops.veh_newest() == {"FINISHED"} and not O.is_old(B.spec(r))
    with pytest.raises(RuntimeError):
        r.select_set(False)
        ops.veh_state(state="HAZARD")


def test_pictures_are_made_and_kept(scene, tmp_path):
    was, VP.FOLDER[0] = VP.FOLDER[0], str(tmp_path)
    try:
        sp = curtain()
        VP.ask(sp)
        VP.work_all(30)
        assert len(list(tmp_path.glob("**/*.png"))) == 1 and not VP.failed(sp)
    finally:
        VP.FOLDER[0] = was


def test_the_tours_vehicles(scene):
    got = O.set_up_test(scene)
    assert not O.faults(scene) and got["n"] == 4 and json.loads(scene.objects[got["changed"]][T.BY])[0] == got["set"]


def test_along_a_real_road_each_on_its_lane_and_on_the_ground(scene):
    from fresing_render.blender import maker_terrain, ops_maker_roads
    maker_terrain.set_up_test(scene)
    assert T.why_not(scene, "ROAD")
    ops_maker_roads.draw(scene, "road", [(-90, -28), (-30, -20), (30, -24), (90, -14)])
    assert not T.why_not(scene, "ROAD")
    sid, n, _w = T.make(scene, M.ask(way="ROAD", seed=5, gap=30.0, only=("trailer",)))
    bpy.context.view_layer.update()
    rows = T.members(scene, sid)
    assert len(rows) == n >= 4
    for r in rows:
        p = r.matrix_world.translation
        line, s = T.near_lane(scene, p.x, p.y)
        (x, y), (x1, y1) = line.at(s), line.at(s + 1.0)
        assert math.hypot(p.x - x, p.y - y) < .6, r.name
        assert math.cos(T.heading_of(r) - math.atan2(y1 - y, x1 - x)) > .97, r.name      # driving the lane's way
        assert abs(p.z) < 1.5, r.name


def test_on_the_real_quay_parked_with_lamps_off(scene):
    scene.fresing.background = "QUAY"
    assert not T.why_not(scene, "QUAY")
    sid, n, _w = T.make(scene, M.ask(way="QUAY", seed=5, filled=.9, only=("trailer",)))
    bpy.context.view_layer.update()
    rows = T.members(scene, sid)
    assert len(rows) == n >= 5
    xs = sorted(r.matrix_world.translation.x for r in rows)
    assert min(b - a for a, b in zip(xs, xs[1:], strict=False)) > 2.55          # nobody stands in another
    assert all(abs(abs(math.degrees(T.heading_of(r))) - 90) < 5 for r in rows)


def test_a_truck_with_its_trailer_is_one_thing(scene):
    """0884c + 0836g: hung together they are machines on their axles – a path takes the truck, once, not as a vehicle too."""
    from fresing_render.blender import ground_drag, ops_drive, vehicle_combos
    truck = B.add(scene, S.new("truck", body="tractor"), (0, 0, 0), 0.0, "Truck", parts=True)
    trailer = B.add(scene, S.new("semi_curtain"), (-25, 0, 0), 0.0, "Trailer", parts=True)
    bpy.context.view_layer.update()
    vehicle_combos.couple(scene, truck, trailer)
    bpy.context.view_layer.update()
    truck = bpy.data.objects["Truck"]
    for o in bpy.context.selected_objects:
        o.select_set(False)
    truck.select_set(True)
    assert ground_drag.what_moves(bpy.context)[0] == [truck]
    assert ops_drive.thing_from_selection(bpy.context)[0] == truck
    # its joints belong to its shape: another shape and Remove say so, its paint can be changed
    joints, key = len(scene.fresing.joints), S.shape_key(B.spec(truck))
    n, words = T.change_all(scene, [(truck, PG.another(B.spec(truck), 6, {"group"}))])
    assert n == 0 and "on its axles" in words[0] and S.shape_key(B.spec(truck)) == key and len(scene.fresing.joints) == joints
    at = truck.matrix_world.translation.copy()
    n, words = T.change_all(scene, [(truck, {**B.spec(truck), "paint": {"scheme": "one", "c1": "RAL 3020"}})])
    assert n == 1 and not words and B.spec(truck)["paint"]["c1"] == "RAL 3020" and (truck.matrix_world.translation - at).length < 1e-4
    assert ops.veh_remove() == {"CANCELLED"} and bpy.data.objects.get("Truck") is truck


def test_a_transporter_that_drives_is_changed_and_removed_as_one(scene):
    """Task 0889c met 0836g on main: Change… made it one that does not drive, Remove left its row and its table behind."""
    from fresing_render.blender import transporter as TR
    it, other = TR.add(scene, lines=4), TR.add(scene, lines=4, at=(0, 20, 0))
    root = it.top
    n, words = T.change_all(scene, [(root, S.change(B.spec(root), lines=6))])
    assert (n, words) == (1, []) and TR.part_of(root, "wheels") is not None and len(TR.machine(root)[1].places) == 12
    text = root[B.TEXT]
    n, words = T.change_all(scene, [(root, curtain())])
    assert n == 0 and "it drives" in words[0] and root[B.TEXT] == text and TR.part_of(root, "wheels") is not None
    left = other.top
    for o in scene.objects:
        o.select_set(o == root)
    bpy.context.view_layer.objects.active = root
    assert O.remove_selected(bpy.context) == 1
    assert [q.top for q in scene.fresing.transporters] == [left] and B.vehicles(scene) == [left]
    assert len([o for o in bpy.data.objects if TR.TABLE in o]) == 1


def test_assets_scroll_moves_visible_vehicles_ahead_of_waiting_pictures(monkeypatch):
    from types import SimpleNamespace
    from fresing_render.blender import ui_asset_picker as picker

    # A previous page is still waiting. Scroll by two rows of pictures, names and badges.
    pending = [("live", {}, "", True, "", None), ("previous", {}, "", False, "", None)]
    monkeypatch.setitem(VP.S, "todo", pending)
    monkeypatch.setattr(VP, "_start", lambda: None)
    monkeypatch.setattr(VP, "folder", lambda: "")
    monkeypatch.setattr(VP.vehicle_ahead, "folder", lambda: "")
    monkeypatch.setattr(VP, "_key", lambda sp, *args: sp["id"])
    from fresing_render.blender import ops_truck_page
    monkeypatch.setattr(ops_truck_page, "of_code", lambda code: {"id": code})
    rows = [SimpleNamespace(code=str(i)) for i in range(10)]
    for row in rows:
        VP.ask({"id": row.code})
    region = SimpleNamespace(height=170, view2d=SimpleNamespace(region_to_view=lambda x, y: (0, y - 550)))
    picker._vehicles_first(rows, region, 2, 5, 1)
    order = [job[0] for job in VP.S["todo"]]
    assert order[:3] == ["live", "4", "5"]
    assert order.index("4") < order.index("previous") and sorted(order) == sorted(["live", "previous", *(r.code for r in rows)])
