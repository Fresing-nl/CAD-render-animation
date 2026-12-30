"""A train of the vehicle page in the scene (task 0905g): put down as one, on the ground and on the rails, read back, changed in place, its lamps; wagons left in a yard."""
import math

import bpy
import pytest

from fresing_render.blender import ops_vehicles as O, rails, vehicle_hold as VH, vehicle_rail as VR, vehicle_sets as T, vehicle_trains as VT, vehicles as B
from fresing_render.core import lamps, rail_make as RK, rail_net as RN
from fresing_render.core.vehicles import combination as C, consist as K, many as M, page as PG, spec as SP, train_row as R

from test_vehicle_sets import scene, shapes, slab  # noqa: F401  (fixtures)

ops = bpy.ops.fresing


def train(*items):
    return R.of(K.new(*(items or ("electric", ("container_60", 3), ("unit", "container_90")))))


def tracks(scene):  # noqa: F811
    net = RN.Net().put(RN.Track("t1", ((0.0, 0.0), (900.0, 0.0)), use="main"))
    net = RK.yard(net, "t1", 100.0, 3, 160.0)[0]
    rails.put(scene, net)
    return rails.worked(scene)


def gaps(tops):
    return [(VR._faces(a)[1] - VR._faces(b)[0]).length for a, b in zip(tops, tops[1:])]


def test_put_down_as_one_and_read_back(scene):  # noqa: F811
    w = train()
    tops = VR.put(scene, w, 4.0, 3.0, .5)
    assert len(tops) == 6 and tops[0].matrix_world.translation[:] == pytest.approx((4, 3, 0), abs=.02)
    assert max(gaps(tops)) < .01
    got, at, names = VT.read(scene, tops[4])
    assert got == w and at == 4 and names == [o.name for o in tops]
    again = VR.put(scene, w, 4.0, 9.0, .5)                                # a second one is another train
    assert VR.those(scene, again[2]) == again and VR.those(scene, tops[2]) == tops


def test_one_that_was_moved_away_is_no_longer_of_it(scene):  # noqa: F811
    tops = VR.put(scene, train(), 0, 0)
    tops[4].location.y += 8
    bpy.context.view_layer.update()
    assert VR.those(scene, tops[0]) == tops[:4] and VR.those(scene, tops[4]) == [tops[4]] and VR.those(scene, tops[5]) == [tops[5]]


def test_lamps_white_in_front_red_at_the_rear(scene):  # noqa: F811
    tops = VR.put(scene, train(("unit", "regional")), 0, 0)
    on = [{fn for fn in lamps.FUNCTIONS if float(o.get(lamps.prop(fn), 0) or 0) > .5} for o in tops]
    assert "low" in on[0] and not on[1] & {"low", "fogf", "reverse", "stop"} and on[2] & {"reverse", "fogf", "stop", "low"}
    T.set_state(scene, tops, "OFF")
    assert not any(float(o.get(lamps.prop(fn), 0) or 0) for o in tops for fn in ("low", "fogf", "reverse", "stop"))
    T.set_state(scene, [tops[0]], "AUTO")
    assert float(tops[0][lamps.prop("low")]) == 1.0 and not float(tops[2].get(lamps.prop("stop"), 0))


def test_near_a_track_it_stands_on_the_rails(scene):  # noqa: F811
    net = tracks(scene)
    tops = VR.put(scene, train(), 500.0, 1.2, .1)
    z = float(net.tracks["t1"].at([500.0]).mid[0][2])
    for o in tops:
        assert abs(o.matrix_world.translation.y) < 1e-3 and o.matrix_world.translation.z == pytest.approx(z, abs=1e-3)
    assert max(gaps(tops)) < .02
    h = VH.Hold(scene, train())
    h.aim((500.0, 1.0, 50.0), (0, 0, -1))
    assert h.words.startswith("On the rails") and h.over == 0
    looks = h.frames[0][0, 0]
    h.rotate(15)
    h.aim((500.0, 1.0, 50.0), (0, 0, -1))
    assert h.frames[0][0, 0] == pytest.approx(-looks, abs=1e-6)          # R turns it round
    h.aim((20.0, 0.0, 50.0), (0, 0, -1))
    h2 = VH.Hold(scene, train())
    h2.aim((20.0, 0.0, 50.0), (0, 0, -1))
    assert h2.over < .05                                                  # by itself it looks the way that has room


def test_it_curves_into_a_yard_and_stays_coupled(scene):  # noqa: F811
    net = tracks(scene)
    y = next(t for t in net.tracks.values() if t.use.id == "yard")
    p = y.at([y.lead[0] + 30.0]).mid[0]
    tops = VR.put(scene, train(), float(p[0]), float(p[1]), 0.0)
    turn = [math.atan2(o.matrix_world[1][0], o.matrix_world[0][0]) for o in tops]
    assert max(turn) - min(turn) > .02 and max(gaps(tops)) < .1
    assert VR.those(scene, tops[3]) == tops


@pytest.mark.parametrize("on", ("ground", "rails"))
def test_changed_in_place(scene, on):  # noqa: F811
    y = 0.0
    if on == "rails":
        tracks(scene)
    tops = VR.put(scene, train(), 500.0, y, 0.0)
    front = VR._faces(tops[0])[0].copy()
    wagon = tops[3].name
    whole, at, names = VR.read(scene, tops[0])
    p = PG.Page(whole)
    p.couple("rail_container_40", 2)                                      # behind the locomotive
    n, said = VT.change(scene, names, p.whole)
    now = VR.those(scene, scene.objects[names[0]])
    assert n == 8 and not said and len(now) == 8 and max(gaps(now)) < .02
    assert (VR._faces(now[0])[0] - front).length < .01 and now[5].name == wagon      # the wagons that were there stay the same objects
    whole, _at, names = VR.read(scene, now[0])
    p = PG.Page(whole)
    p.uncouple(0)                                                         # another first one: the front stays
    VT.change(scene, names, p.whole)
    now = VR.those(scene, scene.objects[names[2]])
    assert len(now) == 7 and (VR._faces(now[0])[0] - front).length < .01
    assert len(B.vehicles(scene)) == 7


def test_only_paint_leaves_every_one_where_it_was(scene):  # noqa: F811
    tracks(scene)
    tops = VR.put(scene, train(), 500.0, 0.0, 0.0)
    was = [o.matrix_world.copy() for o in tops]
    whole, _at, names = VR.read(scene, tops[0])
    p = PG.Page(whole)
    p.look_at(1)
    p.set_paint(scheme="one", c1="RAL 5010")
    n, said = VT.change(scene, names, p.whole)
    bpy.context.view_layer.update()
    assert n == 6 and not said
    assert all((a.translation - scene.objects[k].matrix_world.translation).length < 1e-6 for a, k in zip(was, names))
    assert B.spec(scene.objects[names[2]])["paint"]["c1"] == "RAL 5010"


def test_a_truck_becomes_a_train_and_back(scene):  # noqa: F811
    root = T.put(scene, PG.sample(SP.design("truck_town")), 0, 0)
    n, _w = VT.change(scene, [root.name], train())
    tops = [o for o in B.vehicles(scene)]
    assert n == 6 and len(tops) == 6 and all(VR.is_rail(o) for o in tops)
    row = VR.those(scene, tops[0])
    VT.change(scene, [o.name for o in row], PG.sample(SP.design("truck_town")))
    assert [B.spec(o)["kind"] for o in B.vehicles(scene)] == ["truck"]


def test_page_place_change_remove_and_undo_words(scene):  # noqa: F811
    p = O.open_page(group="rail")
    assert p.train and len(p.row) > 1
    p.put(train())
    h = VH.Hold(scene, dict(p.whole))
    h.aim((10.0, 5.0, 20.0), (0, 0, -1))
    root = h.put(scene)
    row = VR.those(scene, root)
    assert len(row) == 6 and [B.spec(o)["seed"] for o in row] != [q["seed"] for q in p.row]
    for o in bpy.context.selected_objects:
        o.select_set(False)
    row[2].select_set(True)
    bpy.context.view_layer.objects.active = row[2]
    assert ops.veh_train_select() == {"FINISHED"} and len(O.selected(bpy.context)) == 6
    p = O.open_page(O.selected(bpy.context))
    assert len(p.change) == 1 and p.at == 2 and len(p.row) == 6 and len(O.PAGE["placed"]) == 6
    p.uncouple(4)
    assert ops.veh_page(change=True) == {"FINISHED"}
    assert len(B.vehicles(scene)) == 4
    ops.veh_train_select()
    assert ops.veh_another() == {"FINISHED"}
    tops = B.vehicles(scene)
    assert len(VR.those(scene, tops[0])) == len(tops)


def test_buttons_of_the_page(scene):  # noqa: F811
    p = O.open_page(group="rail")
    p.put(train())
    assert ops.veh_row(at=1) == {"FINISHED"} and ops.veh_couple(what="rail_container_40") == {"FINISHED"} and len(p.row) == 7
    bpy.context.window_manager.fr_v_count = 4
    assert len(p.row) == 10
    ops.veh_alike(on=False)
    assert not p.alike
    ops.veh_turn(at=0)
    ops.veh_uncouple(at=0)
    assert len(p.row) == 9
    ops.veh_pick(design="unit:regional")
    ops.veh_wish(which="use", value="night")
    ops.veh_random()
    assert any(q["design"] == "rail_sleeper" for q in p.row)
    from fresing_render.blender import ops_truck_page as TP
    for i in TP.ready_items("own"):
        assert i.code


@pytest.mark.parametrize("way", ("YARD", "TRACKS"))
def test_wagons_left_in_a_yard(scene, way):  # noqa: F811
    assert "no railway track" in T.why_not(scene, "TRACKS")
    net = tracks(scene)
    assert T.why_not(scene, "TRACKS") == ""
    a = M.ask(way=way, seed=4, filled=1.0, tracks=2, wagons="container", line=((0.0, -30.0), (120.0, -30.0)) if way == "YARD" else ())
    sid, n, _words = T.make(scene, a)
    got = T.members(scene, sid)
    assert n == len(got) >= 6
    from fresing_render.core.vehicles import rail_stand as RS
    for o in got:
        p = o.matrix_world.translation
        if way == "TRACKS":
            t, _m, d = RS.nearest(net, p.x, p.y, 1.0)
            assert net.tracks[t].use.id == "yard" and d < .15                    # (the middle line in steps of 4 m)
        else:
            assert p.y == pytest.approx(-30, abs=1e-3) or p.y == pytest.approx(-25.5, abs=1e-3)
    assert not T.hands_on(scene, got)
    _sid, m, _w = T.shuffle(scene, sid)
    assert m and len(T.members(scene, sid)) == m
    assert ops.veh_another.poll() in (True, False)


def test_the_round_of_the_pc_check(scene, tmp_path):  # noqa: F811
    said = VR.trial(scene, str(tmp_path))
    assert "sorts of trains" in said


def test_names_of_its_own():
    assert SP.read(SP.write(train())) == train() and C.title(train()).startswith("Electric")
