"""1035z – the same invented map with and without the new passes."""

SECS = 117      # until a run has recorded it (task 1022)
import sys
import numpy as np
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tasks/1035/z"))
import views
from fresing_render.core import place_details as D, place_fit


def test_replacements_are_independent():
    def make():
        return views.square('bridge', 240)
    rd = place_fit.work_out(make, details=D.Options())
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
    assert set(D.PARTS)-D.available(k) == {"far"}
    assert D.available(k) is D.available(k)
    e = views.square("park",240)
    park = place_store.Kept(place_store.Square.of(e.lat,e.lon,240),e.raw.map,e.terrain.base)
    assert {"green","ways","waters"} <= D.available(park)
    assert not D.available(park).intersection({"bridges","mountains","climbs","worship","outlines","canals"})


def test_bridge_is_not_a_machine_and_remake_cleans_up():
    import bpy
    import fresing_render
    from fresing_render.core import place_store
    from fresing_render.blender import bridge_pieces, make_place, maker_world_parts, surroundings_first
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    try:
        scene = bpy.context.scene
        mk = scene.fresing.maker
        assert maker_world_parts.options(mk).enabled == frozenset(D.PARTS)
        square = place_store.Square.of(views.sample.LAT, views.sample.LON, 160)
        mk.place_detail_green = False
        mk.place_detail_wear = False
        mk.place_gardens = False
        make_place.make_now(scene,lambda:views.square("bridge",160), square)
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
        make_place.make_now(scene,lambda:views.square("bridge",160), square)
        redrawn = maker_world_parts._objects(scene)
        assert redrawn[key].location.z == old and water not in redrawn
        assert not bridge_pieces.roots(scene)
        assert len([c for c in bpy.data.collections if c.get(maker_world_parts.TAG)]) == 1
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
            front, = d.doors.values()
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


def test_mapped_church_records_and_source_edits_in_the_joined_pass():
    from fresing_render.core.building_pieces.looks import choice
    from fresing_render.core import building_shape as shape

    def make():
        return views.square("chapel", 240)

    raw = make().raw.map
    outline = next(t for t in raw.of("building") if t.tags.get("building") == "church")
    tower = next(t for t in raw.of("building_part") if t.tags["building:part"] == "tower")
    edits = {tower.id: {"tags": {"height": "37"}, "move": [0, 1]}}
    options = D.Options(frozenset({"worship", "outlines"}), edits=edits,
                        building_records={outline.id: {"building:material": "brick", "colour": "#ba6541",
                                                       "style": "gothic", "height": "99"}})
    ready = place_fit.work_out(make, details=options)
    pack, _, drawn = ready.details.houses[outline.id]
    assert abs(pack.V[:, 2].max() - 37) < .001
    assert choice("wall", "brick #ba6541") in pack.looks
    assert any(slot.endswith("/cross") for slot in drawn.slots)
    assert any("guess" in msg.lower() and outline.id in msg for msg in ready.notes)
    assert shape.inside(ready.details.doors[outline.id], shape.rect(-12, -5, 12, 30))


def test_projected_tower_front_is_exposed_on_the_joined_square():
    from fresing_render.core import geo, real_parts

    square = views.square("whole", 1000)
    raw = square.raw.map
    outline = next(t for t in raw.of("building") if t.tags.get("building") == "church")
    b = real_parts.from_map(outline, raw.of("building_part"), geo.Local(square.lat, square.lon))
    info = b.more["real_parts"]
    nave = next(p for p in b.parts if info[p.id]["role"] == "nave")
    tower = next(p for p in b.parts if info[p.id]["role"] == "tower")
    # Latitude projection shifts the two ends of the same straight street front by < 1 mm.
    assert not nave.yards
    assert len(tower.outline) == 4
    blocked = info[tower.id]["blocked"]
    assert len(blocked) == 3
    from fresing_render.core.building_kinds import worship
    d = worship.draw(parts=b, solid=real_parts.solid)
    clock, = [name for name in d.slots if name.endswith("/clock")]
    face = clock.split("/")[-2]
    assert face not in blocked
    prefix = f'{info[tower.id]["source"]}/edge/{face}/'
    piers = [slot for slot in d.slots if slot.startswith(prefix) and slot.endswith("/buttress")]
    assert len(piers) == 2  # Corner piers only. The middle of the stage carries the dial.
