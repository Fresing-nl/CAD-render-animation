"""Task 0860d: the loose things of a workshop as objects in the scene (``blender/maker_workshop_things.py``) – made from the rows,
read back when the user moved, turned, copied or deleted one, kept when the workshop is made again. Blender as a Python module.

    ~/venv/bin/python -m pytest -q tests/test_maker_things.py
"""

from __future__ import annotations

SECS = 203      # until a run has recorded it (task 1022)

import copy
import math
import time

import pytest

bpy = pytest.importorskip("bpy")

import steady  # noqa: E402
from mathutils import Matrix  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.core import workshop_gen as G  # noqa: E402
from fresing_render.core import workshop_presets as P  # noqa: E402
from fresing_render.core import workshop_things as T  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def registered():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    yield
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


def mod(name):
    import importlib
    return importlib.import_module("fresing_render.blender." + name)


MT = mod("maker_workshop_things")
MW = mod("maker_workshop")


def scene():
    bpy.ops.wm.read_homefile(use_empty=True)
    mod("workspaces").use_all(bpy.context.scene)
    MW.forget()
    return bpy.context.scene


def made(kind="machine", size="M", n=4):
    sc = scene()
    MW.new_from(sc, G.make(kind, size, n).ws)
    return sc


def rows(sc):
    return MW.get(sc).more[T.KEY]


def of(sc, qid):
    return next(ob for ob in MT.objects(sc) if MT._record(ob)["row"]["id"] == qid)


def triangles(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    return sum(len(p.vertices) - 2 for p in ob.evaluated_get(dg).data.polygons)


def test_one_object_per_row_where_the_row_says():
    sc = made()
    ws = MW.get(sc)
    got = {MT._record(ob)["row"]["id"]: ob for ob in MT.objects(sc)}
    assert set(got) == {q["id"] for q in rows(sc)} and len(got) > 8
    for q in rows(sc):
        m = got[q["id"]].matrix_basis
        assert math.dist(m.translation[:2], (q["x"], q["y"])) < 0.06
        assert m.translation.z == pytest.approx(MW.FLOOR_LIFT, abs=1e-6)
        assert abs((math.degrees(m.to_euler().z) - q["turn"] + 180) % 360 - 180) < 4.5
    assert MT.current(sc) == rows(sc) and not G.changed(ws)


def test_nothing_changes_while_nothing_is_touched():
    sc = made()
    was, text = copy.deepcopy(rows(sc)), sc.fresing.maker.workshop
    names = {ob.name: ob.data.name for ob in MT.objects(sc)}
    MW.build(sc)
    MT.take_over(sc)
    assert rows(sc) == was and sc.fresing.maker.workshop == text
    assert {ob.name: ob.data.name for ob in MT.objects(sc)} == names


def test_a_moved_turned_and_deleted_thing_is_the_users():
    sc = made()
    a, b, c = (q["id"] for q in rows(sc)[:3])
    n = len(rows(sc))
    ob = of(sc, a)
    look = MT._record(ob)["look"]
    ob.matrix_basis = Matrix.Translation((11.0, 7.0, MW.FLOOR_LIFT)) @ Matrix.Rotation(math.radians(200), 4, "Z")
    bpy.data.objects.remove(of(sc, b))
    now = {q["id"]: q for q in MT.current(sc)}
    assert b not in now and len(now) == n - 1 and now[c] == rows(sc)[2]
    q = now[a]
    assert (q["x"], q["y"], q["turn"]) == pytest.approx((11.0, 7.0, 200.0), abs=1e-3)
    assert q["hand"] and q["in"] and q["look"] == look and not {"up", "tilt", "size", "z"} & set(q)
    assert rows(sc)[0]["id"] == a and "hand" not in rows(sc)[0], "nothing is written by looking"
    MW.build(sc)                                       # Rebuild all: it stays there, and the settings know it
    assert MT.current(sc) == rows(sc) and next(r for r in rows(sc) if r["id"] == a) == q
    assert (of(sc, a).matrix_basis.translation - ob.matrix_basis.translation).length < 1e-5
    assert G.changed(MW.get(sc)) == {"things"}


def test_a_thing_on_another_leaning_and_scaled_comes_back_the_same():
    sc = made()
    a = rows(sc)[0]["id"]
    m = Matrix.Translation((9.0, 6.0, 1.234)) @ Matrix.Rotation(0.3, 4, "X") @ Matrix.Rotation(1.1, 4, "Z") @ Matrix.Diagonal((1.2, 1.0, 0.8, 1.0))
    of(sc, a).matrix_basis = m
    MW.build(sc)
    q = next(r for r in rows(sc) if r["id"] == a)
    assert q["up"] == pytest.approx(1.233, abs=1e-4) and q["size"] == pytest.approx([1.2, 1.0, 0.8], abs=1e-4) and "tilt" in q
    back = MT.matrix(q, MT._levels(MW.get(sc)), 0)
    assert max(abs(back[i][j] - m[i][j]) for i in range(4) for j in range(4)) < 1e-4


def test_copies_are_things_of_their_own():
    sc = made()
    a, n = of(sc, rows(sc)[0]["id"]), len(rows(sc))
    for k, own_mesh in enumerate((False, True)):
        ob = a.copy()
        if own_mesh:
            ob.data = a.data.copy()
        MT.collection(sc).objects.link(ob)
        ob.matrix_basis = Matrix.Translation((3.0 * k + 8, 8, MW.FLOOR_LIFT))
    MT.take_over(sc)
    assert len(rows(sc)) == n + 2 == len({q["id"] for q in rows(sc)}) == len(MT.objects(sc))
    assert rows(sc)[0] == MT._record(a)["row"] and "hand" not in rows(sc)[0]
    assert [q.get("hand") for q in rows(sc)[-2:]] == [True, True]
    assert len({ob.data for ob in MT.objects(sc) if MT._record(ob)["row"]["kind"] == rows(sc)[0]["kind"]
                and MT._record(ob)["look"] == MT._record(a)["look"]}) == 1


@pytest.mark.parametrize("what", ("things", "everything", "looks"))
def test_again_keeps_what_the_user_put_down(what):
    sc = made()
    a = rows(sc)[0]["id"]
    ob = of(sc, a)
    ob.matrix_basis = Matrix.Translation((12.0, 9.0, MW.FLOOR_LIFT)) @ Matrix.Rotation(1.0, 4, "Z")
    MW.new_from(sc, G.again(MW.get(sc), what).ws)             # 0860b's button, also when it forgets to ask ``current``
    mine = [q for q in rows(sc) if q.get("hand")]
    assert len(mine) == 1 and (mine[0]["x"], mine[0]["y"]) == pytest.approx((12.0, 9.0), abs=1e-3)
    assert len(MT.objects(sc)) == len(T.rows(MW.get(sc)))
    MW.new_from(sc, G.make("small", "S", 1).ws) if what == "looks" else None


def test_another_workshop_takes_nothing_over():
    sc = made()
    of(sc, rows(sc)[0]["id"]).matrix_basis.translation.x += 0
    of(sc, rows(sc)[0]["id"]).matrix_basis = Matrix.Translation((12.0, 9.0, 0))
    MW.new_from(sc, P.placed(G.make("small", "M", 5).ws, to=(80.0, 0.0)))
    assert not [q for q in rows(sc) if q.get("hand")] and len(MT.objects(sc)) == len(rows(sc))
    MW.remove(sc)
    assert MT.objects(sc) == [] and MT.collection(sc) is None and not [m for m in bpy.data.meshes if m.name.startswith("FR workshop thing ")]


def test_they_ride_with_the_building_and_its_floor():
    sc = made("small", "M", 4)
    MS = mod("maker_site")
    a = rows(sc)[0]["id"]
    of(sc, a).matrix_basis = Matrix.Translation((4.0, 4.0, MW.FLOOR_LIFT))
    before = {MT._record(ob)["row"]["id"]: ob.matrix_basis.translation.copy() for ob in MT.objects(sc)}
    b = MS.S.buildings(MW.get(sc))[0]
    MS.move(sc, b.id, 7.0, -2.0, 0.0)
    for ob in MT.objects(sc):
        d = ob.matrix_basis.translation - before[MT._record(ob)["row"]["id"]]
        assert tuple(d)[:2] == pytest.approx((7.0, -2.0), abs=2e-3)
    ws = MW.copy(sc)
    for r in ws.rooms:
        r.level = 0.75
    MW.new_from(sc, ws)
    assert all(ob.matrix_basis.translation.z == pytest.approx(0.75 + MW.FLOOR_LIFT, abs=1e-5) for ob in MT.objects(sc))


def test_added_by_hand_and_said_when_in_the_way():
    sc = made()
    for kind in T.KINDS:
        ob = MT.add(sc, kind, 15.0, 10.0)
        assert ob is not None and MT.is_thing(ob)
    n = len(rows(sc))
    assert len(MT.objects(sc)) == n and MT.current(sc) == rows(sc)
    of(sc, rows(sc)[-1]["id"]).matrix_basis = Matrix.Translation((0.0, 8.0, 0.0))
    MW.build(sc)
    assert any("you put down now stands in a wall" in p for p in MW.problems(sc)), MW.problems(sc)


def test_a_prop_to_drag_and_no_part_of_a_model():
    sc = made()
    ob = MT.objects(sc)[0]
    bpy.context.view_layer.update()
    GD = mod("ground_drag")
    assert GD.is_prop(ob)
    assert not set(MT.objects(sc)) & set(mod("build").iter_parts(sc)), "in the clash check, the tree or the sorting"
    assert ob not in mod("surroundings").props(sc), "Remove props and the framing leave them alone"


def test_near_and_far_and_the_goods():
    sc = made("warehouse", "S", 6)
    rack = next(ob for ob in MT.objects(sc) if MT._record(ob)["row"]["kind"] == "racking")
    d = MT._record(rack)
    q = d["row"]
    goods = T.rack_loads(q["length"], q["depth"], q["levels"], q["load"], d["look"])

    def count():
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        return [i.object.data.name for i in dg.object_instances if i.is_instance and i.parent and i.parent.original == rack]
    sc.fresing.props_detail = "DETAILED"
    near, names = triangles(rack), count()
    assert len(names) == len(goods) and not any(n.endswith("far") for n in names)
    sc.fresing.props_detail = "LIGHT"
    far, names = triangles(rack), count()
    assert len(names) == len(goods) and all(n.endswith("far") for n in names)
    assert 0 < far == near, "the steel has one level"
    sc = made()
    ob = next(o for o in MT.objects(sc) if MT._record(o)["row"]["kind"] == "workbench")
    sc.fresing.props_detail = "DETAILED"
    near = triangles(ob)
    sc.fresing.props_detail = "LIGHT"
    assert 0 < triangles(ob) < near * 0.5


def test_the_web_page_takes_one_level_and_names_the_goods():
    sc = made("warehouse", "S", 6)
    bpy.context.view_layer.update()
    assert set(MT.WEB_PARTS(sc)) == set(MT.objects(sc)) and MT.WEB_LEFT(sc) == ["the goods on the racks"]
    assert MT.WEB_LEFT(made("small", "S", 2)) == []


def test_sixty_things_are_made_in_half_a_second():
    sc = scene()
    ws = G.make("fabrication", "L", 5).ws
    MW.new_from(sc, ws)
    extra = [{**q, "id": f"t{900 + i}", "hand": True, "x": q["x"] + 0.3, "look": i} for i, q in enumerate(rows(sc))]
    ws.more[T.KEY] = (rows(sc) + extra)[:60]
    assert len(T.rows(ws)) >= 54

    def once():
        MT.remove_all(sc)
        t = time.thread_time()
        MT._sync(sc, ws)
        return time.thread_time() - t
    assert steady.scaled(min(once() for _ in range(3)), steady.yard()) < 0.5


def test_a_click_on_the_goods_is_a_click_on_the_rack():
    sc = made("warehouse", "S", 6)
    rack = next(ob for ob in MT.objects(sc) if MT._record(ob)["row"]["kind"] == "racking")
    d = MT._record(rack)
    q = d["row"]
    x, y, z, _t, _w = T.rack_loads(q["length"], q["depth"], q["levels"], q["load"], d["look"])[0]
    at = rack.matrix_basis @ Matrix.Translation((x, y, z + 0.08)).translation       # the pallet itself
    out = rack.matrix_basis.to_3x3().col[1] * (1 if y > 0 else -1)
    bpy.context.view_layer.update()
    hit = sc.ray_cast(bpy.context.evaluated_depsgraph_get(), at + out * 1.2, -out)
    assert hit[0] and hit[4].original == rack
