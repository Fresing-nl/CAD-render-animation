"""A truck with its trailers from the vehicle page in the scene (task 0884m): put down coupled, read back, changed in place, saved and opened."""
import bpy
import pytest

from fresing_render.blender import ops_vehicles as O, vehicle_combos as VC, vehicle_sets as T, vehicle_trains as VT, vehicles as B
from fresing_render.core.vehicles import combination as C, page as PG, spec as SP

from test_vehicle_sets import scene, shapes, slab  # noqa: F401  (fixtures)

ops = bpy.ops.fresing


def whole(t="semi_curtain_long", d="truck_long_round"):
    p = PG.Page(PG.sample(SP.design(d)))
    assert p.hang(1, PG.sample(SP.design(t))), p.said
    return p.whole


def cars(scene):  # noqa: F811
    return B.vehicles(scene)


def coupled(scene, n=1):  # noqa: F811
    return len(cars(scene)) == n + 1 and len(VC.living(scene)) == n


def same(a, b):
    return [SP.shape_key(x) for x in C.row(a)] == [SP.shape_key(x) for x in C.row(b)]


def test_put_down_coupled_and_read_back(scene):  # noqa: F811
    w = whole()
    root = VT.put(scene, w, 3.0, 2.0, .6)
    assert coupled(scene) and root.matrix_world.translation.xy[:] == pytest.approx((3, 2), abs=.02)
    row = VT.those(scene, root)
    assert VT.those(scene, row[1]) == row and [B.spec(o)["kind"] for o in row][0] == "truck"
    dx = C.apart(w)[1][1]
    p = root.matrix_world.inverted() @ row[1].matrix_world.translation
    assert p.x == pytest.approx(dx, abs=.03) and abs(p.y) < .02                     # straight behind it, where the page's picture has it
    for o, at in ((row[0], 0), (row[1], 1)):
        got, i, names = VT.read(scene, o)
        assert i == at and same(got, w) and names == [q.name for q in row] and "trailer" not in B.spec(o)


def test_on_a_slope(scene):  # noqa: F811
    slab(scene, 0, 0, 0, size=80, tilt=.05)
    bpy.context.view_layer.update()
    VT.put(scene, whole(), 0, 0)
    assert coupled(scene)
    zs = [min((o.matrix_world @ v.co).z for v in o.data.vertices) for r in cars(scene) for o in [r, *r.children_recursive] if o.type == "MESH" and len(o.data.vertices)]
    assert min(zs) > -3


def test_only_the_paint_is_changed_where_they_stand(scene):  # noqa: F811
    root = VT.put(scene, whole(), 0, 0)
    w, _at, names = VT.read(scene, root)
    p = PG.Page(w)
    p.hang(1, p.row[1])
    p.same_paint(True)
    p.look_at(0)
    p.set_paint(scheme="one", c1="RAL 3020")
    n, said = VT.change(scene, names, p.whole)
    assert n == 2 and not said and coupled(scene) and [B.spec(scene.objects[i])["paint"]["c1"] for i in names] == ["RAL 3020"] * 2
    assert C.runs_on(C.row(VT.read(scene, scene.objects[names[0]])[0])[1])


def test_another_trailer_none_and_one_again(scene):  # noqa: F811
    w = whole()
    root = VT.put(scene, w, 4, 0, .3)
    at = root.matrix_world.copy()
    names = VT.read(scene, root)[2]
    VT.change(scene, names, whole("semi_low_ramps"))
    assert coupled(scene) and {B.spec(o)["design"] for o in cars(scene)} == {"truck_long_round", "semi_low_ramps"}
    lead = next(o for o in cars(scene) if B.spec(o)["kind"] == "truck")
    assert (lead.matrix_world.translation - at.translation).length < .05
    names = VT.read(scene, lead)[2]
    assert any("goes" in t for t in VT.lost(scene, names, C.alone(w)))
    VT.change(scene, names, C.alone(w))
    assert len(cars(scene)) == 1 and not VC.living(scene)
    VT.change(scene, [cars(scene)[0].name], w)
    assert coupled(scene) and same(VT.read(scene, cars(scene)[0])[0], w)


def test_what_drives_keeps_its_shape(scene, monkeypatch):  # noqa: F811
    from types import SimpleNamespace

    from fresing_render.blender import drive
    w = whole()
    root = VT.put(scene, w, 0, 0)
    names = VT.read(scene, root)[2]
    monkeypatch.setattr(drive, "items", lambda s: [SimpleNamespace(thing=scene.objects[names[0]])])
    n, said = VT.change(scene, names, whole("semi_flat_long"))
    assert n == 0 and "drives along a path" in said[0] and same(VT.read(scene, root)[0], w)
    red = C.settled({**w, "dirt": .8})
    assert not VT.why_not(scene, names, red)


def test_the_page_opens_from_either_and_places_the_row(scene):  # noqa: F811
    root = VT.put(scene, whole(), 0, 0)
    trailer = VT.those(scene, root)[1]
    O.open_page([trailer])
    p = O.page()
    assert p.at == 1 and len(p.row) == 2 and len(p.change) == 1 and p.group == "trailer"
    O.open_page([root, trailer])                                                    # both selected: still one combination
    assert O.page().at == 0 and len(O.page().row) == 2 and len(O.page().change) == 1
    other = T.put(scene, C.alone(whole()), 0, 12)
    O.open_page([root, other])                                                      # two that have nothing to do with each other
    assert O.page().one and len(O.page().row) == 1


def test_the_pages_buttons(scene):  # noqa: F811
    O.PAGE["page"] = PG.Page(PG.sample(SP.design("truck_long_round")))
    O.ready()
    assert ops.veh_hang(design="semi_tank_fuel") == {"FINISHED"}
    p = O.page()
    assert p.at == 1 and p.row[1]["design"] == "semi_tank_fuel"
    assert ops.veh_row(at=0) == {"FINISHED"} and p.at == 0
    ops.veh_random(at=1)
    assert p.at == 0 and p.whole["design"] == "truck_long_round" and len(p.row) == 2
    ops.veh_one_paint(on=True)
    assert C.runs_on(p.row[1])
    ops.veh_hold(at=1)
    was = C.alone(p.row[1])
    ops.veh_random(all=True)
    assert C.alone(p.row[1]) == was or C.runs_on(p.row[1])
    ops.veh_take_off(at=1)
    assert len(p.row) == 1
    from fresing_render.blender import ops_truck_row as R
    rows = R.trailers()
    assert len([1 for _n, _s, words in rows if "design" in words]) == 20
    ops.veh_back()
    assert len(p.row) == 2


def test_the_ready_combinations(scene):  # noqa: F811
    from fresing_render.core.vehicles import own as OW
    got = [(n, sp) for i, n, sp in OW.ready("truck") if i.startswith("combo_")]
    assert len(got) == 10
    for n, sp in got:
        assert len(C.row(sp)) == 2 and not SP.problems(sp) and C.settled(sp) == sp, n
    root = VT.put(scene, got[-1][1], 0, 0)                                          # the longest one, on its low loader
    assert coupled(scene) and root is not None


def test_it_is_there_after_saving(scene, tmp_path):  # noqa: F811
    w = whole()
    VT.put(scene, w, 0, 0)
    f = str(tmp_path / "a.blend")
    bpy.ops.wm.save_as_mainfile(filepath=f)
    bpy.ops.wm.open_mainfile(filepath=f)
    s = bpy.context.scene
    assert coupled(s) and same(VT.read(s, cars(s)[0])[0], w)


def test_a_saved_combination_is_listed_while_the_trailer_is_changed(scene, tmp_path, monkeypatch):  # noqa: F811
    """It was saved and "Mine" said 0: the page looked for trailers only."""
    from fresing_render.blender import ops_truck_page as T
    from fresing_render.core.vehicles import own as OW
    from types import SimpleNamespace
    w = whole()
    got = SimpleNamespace(sp=OW.load(OW.save(w, str(tmp_path), "Both")), name="Both")
    alone = SimpleNamespace(sp=PG.sample(SP.design("semi_tank_fuel")), name="A tank")
    monkeypatch.setitem(T.LIST, "rows", [alone, got])
    p = PG.Page(w, (), 1)
    assert p.group == "trailer" and [r.name for r in T.mine(p)] == ["Both", "A tank"] and T.types(p) == ["truck", "trailer"]
    p.look_at(0)
    assert [r.name for r in T.mine(p)] == ["Both"]


def standing(root):
    """{part: where it stands seen from its vehicle}"""
    bpy.context.view_layer.update()
    back = root.matrix_world.inverted()
    return {o[B.PART]: (back @ o.matrix_world).translation.copy() for o in root.children_recursive if o.get(B.PART)}


def test_every_part_stays_in_its_place_also_on_the_second_pair(scene):  # noqa: F811
    """The CAD place of a part was noted once per project, at its first joint: a pair put down later lost its wheels when its trailer was changed."""
    VT.put(scene, whole(), 0, 0)
    root = VT.put(scene, whole(), 30, 9, .5)
    was = standing(root)
    for t in ("semi_flat_long", "semi_curtain_long"):
        row, _said = VT.change(scene, VT.read(scene, root)[2], whole(t))
        root = VT.those(scene, next(o for o in cars(scene) if o.matrix_world.translation.x > 20))[0]
        now = standing(root)
        assert set(now) == set(was) and "wheel_fl" in now
        assert not {k: tuple(now[k]) for k in was if (now[k] - was[k]).length > .02}, t


def test_another_truck_has_its_own_axles_after_its_joints_are_gone(scene):  # noqa: F811
    from fresing_render.blender import vehicle_rig as VR
    VT.put(scene, whole(), 0, 0)
    root = VT.put(scene, whole(), 30, 9)
    row, _said = VT.change(scene, VT.read(scene, root)[2], whole(d="truck_site"))
    root = VT.those(scene, next(o for o in cars(scene) if o.matrix_world.translation.x > 20))[0]
    want = standing(root)
    VC.remove(scene, VC.living(scene)[-1])
    VR.take_off(scene, VR.of_top(scene, root))
    now = standing(root)
    assert not {k: (tuple(now[k]), tuple(want[k])) for k in want if (now[k] - want[k]).length > .02}
