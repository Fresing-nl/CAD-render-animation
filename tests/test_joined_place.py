"""1035z – the same invented map with and without the new passes."""

SECS = 73      # until a run has recorded it (task 1022)
import sys
import numpy as np
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tasks/1035/z"))
import views
from fresing_render.core import place_details as D, place_fit


def test_replacements_are_independent():
    def make():
        return views.square('bridge', 240)
    rd = place_fit.work_out(make, details=D.Options(frozenset(D.PARTS)))
    assert rd.details.bridges and rd.details.green and rd.details.reaches
    assert any(p.kind == "way" for p in rd.details.meshes)
    assert not set(rd.extras.bridges).intersection(rd.pieces)
    off = place_fit.work_out(make, details=D.Options(frozenset({"ways"})))
    assert not off.details.bridges and not off.details.green and not off.details.reaches
    assert set(off.extras.bridges).issubset(off.pieces)
    assert any(p.kind == "way" for p in off.details.meshes)


def test_mixed_map_and_stable_rows():
    from fresing_render.core import place_store
    pl = views.square("whole",1000)
    k = place_store.Kept(place_store.Square.of(pl.lat,pl.lon,1000), pl.raw.map, pl.terrain.base)
    assert set(D.PARTS)-D.available(k) == {"far", "moor"}
    assert D.available(k) is D.available(k)
    e = views.square("park",240)
    park = place_store.Kept(place_store.Square.of(e.lat,e.lon,240),e.raw.map,e.terrain.base)
    assert {"green","ways","waters","outlines"} <= D.available(park)
    assert not D.available(park).intersection({"bridges","mountains","climbs","worship","canals"})


def test_bridge_is_not_a_machine_and_remake_cleans_up():
    import bpy
    import fresing_render
    from fresing_render.core import place_store
    import pytest
    from fresing_render.blender import bridge_pieces, make_place, maker_world_parts, place_changes, place_far, surroundings_first
    from fresing_render.core import place_far as far
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    try:
        scene = bpy.context.scene
        mk = scene.fresing.maker
        assert maker_world_parts.options(mk).enabled == D.DEFAULTS == frozenset(D.PARTS) - {"moor", "ways", "rivers"}
        mk.place_detail_rivers = mk.place_detail_ways = True
        square = place_store.Square.of(views.sample.LAT, views.sample.LON, 160)
        mk.place_detail_green = False
        mk.place_detail_wear = False
        mk.place_gardens = False
        make_place.make_now(scene, lambda: views.square("bridge", 160), square, far=(far.Invented(), False))
        distant = place_far.collection(scene)
        assert distant and distant not in list(place_changes.collections(scene))
        assert place_far.remove(scene) and place_far.EMPTY in distant
        assert distant not in list(place_changes.collections(scene)) and not make_place.changes(scene)
        original = make_place.made(scene)["detail_objects"]["original"]
        assert set(original) == set(maker_world_parts._objects(scene))
        root, = bridge_pieces.roots(scene)
        assert abs(root.location.x) < .1 and abs(root.location.y) < .1
        assert root not in surroundings_first.machines(scene)
        assert maker_world_parts.collection(scene) is not None
        objects = maker_world_parts._objects(scene)
        paths = [k for k in objects if "cycle" in k or k.startswith("way/")]
        assert paths
        key = paths[0]
        objects[key].location.z += 2
        old = objects[key].location.z
        water = next(k for k in objects if k.startswith("river "))
        bpy.data.objects.remove(objects[water],do_unlink=True)
        mk.place_detail_bridges = False
        with pytest.raises(make_place.PlaceRefused, match="Make the place"):
            make_place.make_now(scene, lambda: views.square("bridge", 160), square)
        make_place.make_now(scene, lambda: views.square("bridge", 160), square, approved=make_place._stamp(scene))
        assert set(make_place.made(scene)["detail_objects"]["edits"]) == {key, water}
        redrawn = maker_world_parts._objects(scene)
        assert redrawn[key].location.z == old and water not in redrawn
        assert not bridge_pieces.roots(scene)
        assert [c for c in bpy.data.collections if place_far.EMPTY not in c and c.get(maker_world_parts.TAG)] == [
            maker_world_parts.collection(scene)]
        assert not make_place.changes(scene)
    finally:
        fresing_render.unregister()


def test_land_meets_the_new_surfaces():
    for name in ("bore", "pass", "canal", "chapel"):
        rd = place_fit.work_out(lambda: views.square(name,240),details=D.Options())
        d = rd.details
        assert all(np.isfinite(p.vertices).all() for p in d.meshes)
        if name in ("bore", "pass"):
            assert d.t.channels["fr_road_openings"].any()
            assert any(p.kind == ("tunnel" if name == "bore" else "climb") for p in d.meshes)
        elif name == "canal":
            assert d.canals and any(p.body in d.canals for p in d.meshes)
            assert all(abs(p["place"][0]) > 9 for p in d.green)
        else:
            assert d.houses and d.doors
            chapel, = (h for h in rd.place.raw.houses if D.sacred(h.thing.tags))
            front = d.doors[chapel.thing.id]
            assert abs(front[1]+4) < .02
            assert any(p.kind == "drive" for p in d.meshes)


def test_relief_without_a_rock_wall():
    import test_place_extras_break as maps
    draw,ground = maps.N.MAPS["slope"]
    rd = place_fit.work_out(lambda:maps.N.make(draw,ground),details=D.Options())
    assert np.isfinite(rd.place.terrain.h).all()


def test_seasonal_shape_refills_after_save_and_panel_rows_do_not_move(tmp_path):
    import bpy
    import fresing_render
    from unittest.mock import MagicMock
    from fresing_render.blender import maker_scatter, maker_world_parts, ui_real_place
    from fresing_render.core import green_plan, place_store
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    try:
        scene = bpy.context.scene
        mk = scene.fresing.maker
        pl = views.square("park", 240)
        k = place_store.Kept(place_store.Square.of(pl.lat,pl.lon,240),pl.raw.map,pl.terrain.base)
        rows = []
        for enabled in (True,False):
            mk.place_detail_green = enabled
            layout = MagicMock()
            ui_real_place._make(layout,bpy.context,MagicMock(),mk,{"sure":[]},k,True,False,False)
            rows.append([a.args[1] for a in layout.grid_flow.return_value.prop.call_args_list])
        assert rows[0] == rows[1] and "place_detail_green" in rows[0] and "place_detail_far" not in rows[0]
        row = green_plan.from_key("green:beech:1:FAR:trees:10")
        row.update(turn=.2,place=[0,0,0],size=[1,1,7])
        list(maker_world_parts._plants(scene.collection,[row]))
        key = green_plan.shape_key(row)

        def shape():
            return next(m for m in bpy.data.meshes if m.get(maker_scatter.SHAPE_KEY)==key)

        n = len(shape().vertices)
        path = str(tmp_path/"trees.blend")
        bpy.ops.wm.save_as_mainfile(filepath=path,copy=True)
        assert len(shape().vertices)==n>0
        bpy.ops.wm.open_mainfile(filepath=path,load_ui=False)
        maker_scatter.fill_shapes()
        assert len(shape().vertices)==n
    finally:
        fresing_render.unregister()


def test_moor_brook_is_a_separate_choice():
    from fresing_render.core import mapdata, place_store, water, water_kinds
    import json
    sample = views.sample

    def make():
        m = sample._new(35)
        m.way([(0, -100), (0, 100)], waterway="stream", width=4, ground="peat")
        m.way([(30, -100), (30, 100)], waterway="stream", width=4)
        return views.real_place.make(mapdata.read(json.dumps(m.data()).encode()), sample.LAT, sample.LON, 160, step=1)

    pl = make()
    k = place_store.Kept(place_store.Square.of(pl.lat, pl.lon, 160), pl.raw.map, pl.terrain.base)
    assert {"moor", "rivers", "waters"} <= D.available(k)
    for enabled, expected in ((D.DEFAULTS, ["RIVER", "RIVER"]), (D.DEFAULTS | {"moor"}, ["PEAT", "RIVER"])):
        rd = place_fit.work_out(make, details=D.Options(enabled))
        rivers = [st for st in rd.place.terrain.stamps if isinstance(st, water.River)]
        assert sorted(water_kinds.read(st.look).kind for st in rivers) == expected
        assert not rd.details.reaches


def test_tunnel_paint_clears_the_shoulder_to_both_portals():
    from fresing_render.core import roads
    rd = place_fit.work_out(lambda: views.square("bore", 240), details=D.Options())
    t = rd.place.terrain
    assert len(roads.roads(t)) == 2
    for road in roads.roads(t):
        m = rd.ribbons[road.id]
        # Test both edges over whole metres and the gaps between mesh rows.
        for side in (-1, 1):
            edge = m["co"][np.isclose(m["uv"][:, 0], side * road.half)]
            inner = m["co"][np.isclose(m["uv"][:, 0], side * road.half / 2)]
            stripe = edge + (inner - edge) * (.30 / (road.half / 2))
            mid = (stripe[:-1] + stripe[1:]) / 2
            x, y, z = np.vstack([stripe, mid]).T
            before = (abs(x) > 43) & (abs(x) < 121)
            assert before.sum() > 100
            assert np.min((z - t.height(x, y))[before]) > 0
    white, = [p for p in rd.details.meshes if p.kind == "tunnel" and p.finishes == "white"]
    y = abs(white.vertices[:, 1])
    assert np.allclose(y[y > 1].min(), 3.5 - .30 - .075, atol=.002)
    assert np.allclose(y.max(), 3.5 - .30 + .075, atol=.002)


def test_narrower_bore_does_not_paint_a_second_pair_on_the_wide_road():
    from fresing_render.core import extra_pieces, tunnel_ways
    mouth = extra_pieces.TunnelMouth(points=((-20, 0), (0, 0)), levels=(0., 0.), look=(("width", 8.),))
    plan = tunnel_ways.build("narrow", [(0, 0, 0), (100, 0, 0)],
                             {"highway": "secondary", "tunnel": "yes", "width": "6"},
                             lambda x, y: np.zeros_like(x) + 32, mouths=(mouth, None))
    assert not plan.reason
    white, = [p for p in plan.parts if p.material == "white"]
    assert np.min(white.co[:, 0]) >= 0


def test_canal_houses_have_openings_and_only_one_shell():
    from fresing_render.core import workshop
    rd = place_fit.work_out(lambda: views.square("canal", 240), details=D.Options())
    d = rd.details
    ws = rd.place.workshop
    houses = rd.place.raw.houses
    assert len(houses) >= 8
    for h in houses:
        assert h.id not in d.hidden_parts() and h.thing.id not in d.houses
        nodes = ws.room(h.id).nodes
        walls = [rd.parts["wall " + w.id] for w in ws.walls if w.a in nodes and w.b in nodes]
        assert {"glass", "frame", "leaf", "reveal"} <= {k for wall in walls for k in wall.K}
        door, = [wall for wall in walls if "leaf" in wall.K]
        assert np.mean(door.V, axis=0)[0] < h.ring.mean(0)[0]
        assert d.doors[h.thing.id][0] < h.ring.mean(0)[0]
    rebuilt = workshop.parts(workshop.from_data(workshop.to_data(ws)), detail="simple")
    for name in rd.parts:
        assert rd.parts[name].K == rebuilt[name].K


def test_reopening_uses_the_details_at_make_not_the_current_ticks():
    import bpy
    import fresing_render
    import json
    from fresing_render.blender import make_place as mp, maker_terrain as mt
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    try:
        scene = bpy.context.scene
        mt.set_up_test(scene)
        mt.collection(scene)[mp.PART] = 1
        for saved in ({"square": None}, {"ground_details": ["seams", "far"]}):
            scene[mp.MADE] = json.dumps(saved)
            mt.forget()
            t = mt.current(scene)
            assert not t.detail_wear
            assert t.detail_seams == t.detail_far == ("ground_details" in saved)
            assert scene.fresing.maker.place_detail_wear
    finally:
        fresing_render.unregister()


def test_whole_square_has_mapped_neighbourhoods_in_all_four_quarters():
    pl = views.square("whole", 1000)
    centres = np.array([h.ring.mean(0) for h in pl.raw.houses])
    for sx in (-1, 1):
        for sy in (-1, 1):
            assert np.count_nonzero((centres[:, 0]*sx > 150) & (centres[:, 1]*sy > 100)) >= 8
    assert pl.counts["road_m"] > 4000


def test_saved_crossings_without_seams_refill_their_original_meshes():
    """The three pieces are empty in a saved file. Refill as on 0.2.757."""
    from fresing_render.core import area_pieces, extra_pieces, roads, terrain
    t = terrain.Terrain.new(100, 100, 1)
    t.base[:] = 10
    t.detail_seams = False
    bridge = extra_pieces.Bridge(points=((-20, 0), (20, 0)), levels=(6., 6.))
    mouth = extra_pieces.TunnelMouth(points=((-20, 27), (20, 27)), levels=(5., 5.))
    quay = area_pieces.Quay(points=((-20, -25), (20, -25)))
    for piece in (bridge, mouth, quay, roads.Road(points=mouth.points, levels=mouth.levels, surface="ribbon")):
        t.add_stamp(piece)
    t.refresh_all()
    assert t.height(21., 27.) == 5.
    assert "road" not in extra_pieces.shape(t, mouth).looks
    assert "felt" not in extra_pieces.shape(t, bridge).looks
    assert [len(extra_pieces.shape(t, st).co) for st in (bridge, mouth, quay)] == [1088, 1420, 2026]


def test_make_grows_the_branches_once_per_variant(monkeypatch):
    import bpy
    from dataclasses import replace
    from types import SimpleNamespace
    from unittest.mock import Mock
    from fresing_render.blender import make_place, maker_scatter as ms
    from fresing_render.core import plant_shapes

    bpy.ops.wm.read_factory_settings(use_empty=True)
    monkeypatch.setitem(ms.S.KINDS, "bush", replace(ms.S.KINDS["bush"], variants=2))
    monkeypatch.setattr(ms, "_BUFS", {})
    monkeypatch.setattr(plant_shapes, "_LAST", {})
    tie = Mock(wraps=plant_shapes._tie)
    monkeypatch.setattr(plant_shapes, "_tie", tie)
    sc = SimpleNamespace(mix_of=lambda layer: None)
    scene = bpy.context.scene
    list(make_place._shapes(scene, ms, SimpleNamespace(kind="bush"), sc, "Plants", SimpleNamespace(now=0)))
    assert tie.call_count == 2
    for lod in ms.LODS:
        group = bpy.data.collections[ms._source_name("bush", lod)]
        assert [o.data[ms.SHAPE_KEY] for o in group.objects] == [f"bush:{lod}:0", f"bush:{lod}:1"]


def test_new_mapped_street_uses_numbered_fronts_and_keeps_each_garden_path(monkeypatch):
    from test_make_place import small
    from fresing_render.core import building_rows, extra_pieces, place_forecourt

    planned, lots = [], []
    finish, build = building_rows.finish_street, place_forecourt.build

    def street(out, *args, **kwargs):
        finish(out, *args, **kwargs)
        planned.extend(out.buildings)

    def approach(lot, **kwargs):
        result = build(lot, **kwargs)
        if lot.get("door_path"):
            lots.append(lot["id"])
            assert not any(p["kind"] == "walk" and p["guess"] for p in result["pieces"])
        return result

    monkeypatch.setattr(building_rows, "finish_street", street)
    monkeypatch.setattr(place_forecourt, "build", approach)
    rd = place_fit.work_out(lambda: small("village", 300), details=D.Options())
    assert planned and all(b.made["varied"] and b.more["opening_set"] and b.more["roof_set"] for b in planned)
    gardens = [g for g in rd.place.terrain.stamps if isinstance(g, extra_pieces.Garden)]
    assert lots and len(set(lots)) == len(lots)
    assert any(g.path and not g.edges and not g.shed for g in gardens)
    assert all(g.id in rd.pieces for g in gardens)


def test_a_hand_drawn_front_keeps_its_blank_bays_and_finish():
    from fresing_render.core import world_edits as we

    def make():
        return views.square("canal", 160)

    pl = make()
    book = we.catalogue(pl, pl.raw.map)
    house = next(p for p in book if p.kind == "building" and p.front)
    layer = we.Layer()
    layer.add([we.make_row(book, None, house.name, "walls", "brick red")], "ai")
    layer.hand(book, house.name, "walls", "brick brown")
    layer.hand(book, house.name, "windows", ["-D-"], house.front[0])
    laid = we.lay(book, layer)
    rd = place_fit.work_out(make, details=D.Options(), edits=lambda pl: we.write(laid, pl))
    ws = rd.place.workshop
    nodes = set(ws.room(house.refs["rooms"][0]).nodes)
    walls = [w for w in ws.walls if w.a in nodes and w.b in nodes]
    assert {w.material for w in walls} == {"brick brown"}
    edited, = {o.wall for o in ws.openings}
    assert [o.kind for o in ws.openings] == ["door", "window"]
    assert not next(w for w in walls if w.id == edited).more.get("place_bays")
    assert any(w.more.get("place_bays") for w in walls if w.id != edited)
