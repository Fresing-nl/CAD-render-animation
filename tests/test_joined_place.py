"""1035z – the same invented map with and without the new passes."""

SECS = 110      # until a run has recorded it (task 1022)
import sys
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
    from fresing_render.blender import bridge_pieces, make_place, maker_world_parts, surroundings_first
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    try:
        scene = bpy.context.scene
        mk = scene.fresing.maker
        assert maker_world_parts.options(mk).enabled == frozenset(D.PARTS)
        mk.place_detail_green = False
        mk.place_gardens = False
        make_place.make_now(scene,lambda:views.square("bridge",160))
        root, = bridge_pieces.roots(scene)
        assert abs(root.location.x) < .1 and abs(root.location.y) < .1
        assert root not in surroundings_first.machines(scene)
        assert maker_world_parts.collection(scene) is not None
        mk.place_detail_bridges = False
        make_place.make_now(scene,lambda:views.square("bridge",160))
        assert not bridge_pieces.roots(scene)
        assert len([c for c in bpy.data.collections if c.get(maker_world_parts.TAG)]) == 1
        assert not make_place.changes(scene)
    finally:
        fresing_render.unregister()
