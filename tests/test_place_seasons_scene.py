"""1037k – changing the shared date in an invented Real place."""
import json

import bpy
import numpy as np

from test_make_place import app, TP  # noqa: F401
from fresing_render.blender import make_place, maker_terrain, maker_water, maker_scatter, maker_world_parts
from fresing_render.blender import place_seasons as seasons
from fresing_render.core import mapdata, place_store, real_place


def test_season_is_an_overlay(tmp_path):
    sc = bpy.context.scene
    w = sc.fresing.weather
    w.real_month = "1"
    assert seasons.CROWN not in sc
    assert maker_world_parts.options(sc.fresing.maker).month == 1
    m = TP.Map(22)
    m.area(m.box(12, 12, 26, 22), landuse="forest", leaf_type="broadleaved")
    m.area(TP.ring(-15, -12, 9), natural="water", water="pond")
    data = mapdata.read(json.dumps(m.data()).encode())
    sq = place_store.Square.of(TP.LAT, TP.LON, 100)
    made = make_place.make_now(sc, lambda: real_place.make(data, TP.LAT, TP.LON, 100, step=1.), sq)
    assert not [s for s in made["warnings"] if "Seasons" in s]
    t = maker_terrain.current(sc)
    paint = t.paint.copy()
    assert sc[seasons.CROWN][0] == 0
    assert make_place.changes(sc) == []
    buds = next(o.modifiers[seasons.BUDS] for mod, key, col in seasons._sources(sc)
                for o in col.objects if seasons.BUDS in o.modifiers)
    water = next(iter(maker_water.objects(sc).values()))
    level = water.modifiers[seasons.LEVEL]
    high = maker_scatter.get_input(level, "Rise")
    assert high > 0 and not maker_scatter.get_input(buds, "Leaves")
    winter = tuple(sc[seasons.CLIMATE])
    w.real_month = "7"
    assert maker_scatter.get_input(level, "Rise") < high
    assert maker_scatter.get_input(buds, "Leaves") == 1
    assert make_place.changes(sc) == []
    assert np.array_equal(t.paint, paint)
    bpy.ops.mesh.primitive_cube_add()
    own = bpy.context.object
    own.data.materials.append(maker_terrain.tiles(sc)[0].data.materials[0])
    w.real_month = "1"
    assert seasons.OWN not in own and not own.modifiers
    assert tuple(sc[seasons.CLIMATE]) == winter
    path = str(tmp_path / "year.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    assert tuple(sc[seasons.CLIMATE]) == winter
    sc.fresing.weather.real_month = "5"
    assert sc[seasons.CROWN][0] > .8
    # Without the new Make mark, even a change to the sun leaves the map alone.
    del maker_terrain.collection(sc)[seasons.SITE]
    sc.fresing.weather.real_month = "1"
    assert sc[seasons.CROWN][0] > .8
