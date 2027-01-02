"""1052b. Test the evaluated faces, not just the selection saved in the file."""
import bpy
import numpy as np
import pytest

from fresing_render.blender import ground_drag, make_place as MP, maker_terrain as MT, place_far
from fresing_render.blender import vehicle_terrain, web3d_around, lifting_around
from fresing_render.core import mapdata, place_store, real_place, terrain
from fresing_render.core import place_far as far
from fresing_render.core.place_outline import ring
from test_make_place import app, scene  # noqa: F401
from test_place_outline import CIRCLE, INLET, HAND

SECS = 103    # until a run has recorded it (task 1022)
Q = place_store.Square.of(51, 4, 200)


def patch():
    t = terrain.Terrain.new(200, 200, 1.)
    x, y = t.grid(t.whole())
    return real_place.make(mapdata.MapData(), 51, 4, 200, ground=.25*x + .15*y)


def choose(shape):
    scene().fresing.maker["place_shape"] = shape.to_json() if shape else ""


def area(objects):
    dg = bpy.context.evaluated_depsgraph_get()
    return sum(tr.area * abs(tr.normal.z) for ob in objects for tr in ob.evaluated_get(dg).data.loop_triangles)


def test_cut_survives_undo_reopen_and_removal(tmp_path):
    sc = scene()
    MP.make_now(sc, patch, Q)
    assert not MP.changes(sc)
    bpy.ops.ed.undo_push(message="Old square")
    choose(INLET)
    assert MP.changes(sc)
    MP.make_now(sc, patch, Q, approved=MP._stamp(sc), far=(far.Invented(), False))
    bpy.ops.ed.undo_push(message="Seven corners")
    assert place_far.stands(sc)
    assert not MP.changes(sc)
    def check():
        sc = scene()
        assert MT.current(sc).outline == INLET
        inner = area(MT.tiles(sc))
        assert inner == pytest.approx(INLET.area_m2(), abs=.01)
        edge = [o for o in place_far.collection(sc).objects if o.name.startswith("FR far edge")]
        outer = area(edge)
        dg = bpy.context.evaluated_depsgraph_get()
        for ob in edge:
            me = ob.evaluated_get(dg).data
            if len(me.polygons):
                assert "fr_fine" in me.attributes
                assert not any(a.name.startswith("fr_tc_") for a in me.attributes)
        assert inner+outer == pytest.approx(256**2, abs=.01)
    check()
    assert bpy.ops.ed.undo() == {"FINISHED"}
    assert MT.current(scene()).outline is None
    assert area(MT.tiles(scene())) == pytest.approx(256**2)
    assert bpy.ops.ed.redo() == {"FINISHED"}
    check()
    path = str(tmp_path / "cut.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    check()
    assert place_far.remove(scene())
    assert area(MT.tiles(scene())) == pytest.approx(INLET.area_m2(), abs=.01)
    assert not MP.changes(scene())


def test_ground_users():
    sc = scene()
    for shape in (CIRCLE, HAND):
        choose(shape)
        MP.make_now(sc, patch, Q, approved=MP._stamp(sc))
        t = MT.current(sc)
        assert t.outline == shape
        assert area(MT.tiles(sc)) == pytest.approx(abs(real_place.P.area(ring(shape))), abs=.01)
        x, y = np.array([0., 80.]), np.array([0., 80.])
        g = ground_drag.Ground(sc, [], only=[])
        assert list(g.under(np.column_stack((x, y)), 100)[1]) == [-1, -2]
        assert list(np.isfinite(vehicle_terrain.Feel(t)(x, y))) == [True, False]
        tile = next(o for o in MT.tiles(sc) if tuple(o[MT.TAG]) == (1,1))
        page = web3d_around.Around.__new__(web3d_around.Around)
        page.ids = []
        assert not page._cut([tile])
        around = lifting_around.Around.__new__(lifting_around.Around)
        around._dg = None
        around.box = ((65,65,-100), (120,120,100))
        assert not around._object(tile)


def test_shape_replacement_keeps_work_inside():
    from test_place_outline import village
    from test_world_ai import book, offer, P, workspaces, helper, H, ai_level, review_things
    sc = scene()
    workspaces.use_all(sc)
    review_things._WHO.update(id="w-1052abcd", name="Test")
    ai_level.write(H.TEXT, False, "")
    MP.make_now(sc, village, Q)
    ses = helper.session(sc, H.Run("Village"))
    houses = sorted([p for p in book() if p.kind == "building"], key=lambda p: np.hypot(*p.at[:2]))
    kept, removed = offer(ses, houses[0]), offer(ses, houses[-1])
    t = MT.current(sc)
    t.dab("raise", 0, 0, 4, amount=2.)
    MT.update(sc)
    choose(CIRCLE)
    with pytest.raises(MP.PlaceRefused, match="outline"):
        MP.make_now(sc, village, Q)
    assert len(P.waiting()) == 2
    MP.make_now(sc, village, Q, approved=MP._stamp(sc))
    assert MT.current(sc).base[128,128] == pytest.approx(2)
    assert [c["id"] for c in P.waiting()] == [kept]
    assert P.S["cards"][removed]["state"] != P.WAITING
    P.accept(sc, kept)
    assert book().piece(houses[0].name).values["walls"] == "brick red"
