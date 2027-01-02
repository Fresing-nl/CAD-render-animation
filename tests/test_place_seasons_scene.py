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
    # Undo can bring back a removed collection without its parent. Retire a
    # source in place and leave its original shape meshes with the active layer.
    root = maker_scatter._sources_root(sc)
    old = bpy.data.collections.new("Unused winter shapes")
    root.children.link(old)
    old[seasons.OWN] = 1.
    old[maker_scatter.MIX_TAG] = "unused"
    old.objects.link(own.copy())
    maker_scatter._drop_unused()
    assert old.name in root.children and maker_scatter.SEASON_EMPTY in old and not old.objects
    assert seasons.OWN not in old and maker_scatter.MIX_TAG not in old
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


def test_make_panel_uses_the_sun_month_even_before_fetch():
    from unittest.mock import MagicMock
    from fresing_render.blender import ui_real_place

    sc = bpy.context.scene
    col = MagicMock()
    ui_real_place._make(col, bpy.context, MagicMock(), sc.fresing.maker, {"sure": []},
                        None, False, False, False)
    months = [(call.args[0], call.args[1]) for call in col.prop.call_args_list if "month" in call.args[1]]
    assert months == [(sc.fresing.weather, "real_month")]
