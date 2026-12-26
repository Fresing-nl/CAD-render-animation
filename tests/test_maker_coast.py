"""Task 0873a: the beach in the scene (blender/maker_coast.py, ops_maker_coast.py) – the Outdoor tab's own data and nothing
else, the sea at the chosen level, the machine half in the water, changed by hand afterwards, saved and opened again,
taken away with everything put back.

    ~/venv/bin/python -m pytest -q tests/test_maker_coast.py
"""

import json
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
import steady  # noqa: E402
from fresing_render.blender import (build, ground_drag, maker_coast as MC, maker_roads, maker_scatter as MS,  # noqa: E402
                                    maker_terrain as MT, maker_water as MW, ops_maker_terrain as OT, surroundings as SU)
from fresing_render.core import coast as C  # noqa: E402
from fresing_render.core import terrain as T  # noqa: E402

DATA = os.path.join(os.path.dirname(__file__), "data")
SMALL = {"along": 100.0, "sea": 60.0, "bars": 0}


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def fresh(step="test_crane_a"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    if step:
        assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, step + ".step"), quality="draft") == {"FINISHED"}
    return bpy.context.scene


def sea_z(scene):
    bpy.context.view_layer.update()
    return SU.waterline(scene)


@pytest.fixture(scope="module")
def made():
    """The test beach (the tour's): the crane in the water. Read only."""
    scene = fresh()
    MC.set_up_test(scene)
    return scene


def test_the_tours_beach(made):
    assert "bed and sea bed join" in MC.check_test(made)


def test_it_is_the_outdoor_tabs_own_data(made):
    t, c = MT.current(made), MC.current(made)
    assert isinstance(t, T.Terrain) and len(MT.tiles(made)) == len(t.tile_ids())
    X, Y = t.grid(t.whole())
    assert np.allclose(t.base, c.height(X, Y), atol=1e-3)
    assert {s.KIND for s in t.stamps} == {"road"}                       # the track; the level spot went with the machine
    assert [(r.kind, r.joins) for r in maker_roads.R.roads(t)] == [("farm", ("", "")), ("track", (MC.FARM_ID, ""))]
    assert [ly.kind for ly in MS.layers(made)] == ["grass", "bush"]
    assert MS.live(made).region == "dunes"
    assert made.fresing.background == "SEA" and made.fresing.floor == "NONE"
    # nothing of it is a part, and only the part of the coast beyond the ground is an object of its own
    ob = MC.beyond_object(made)
    assert "fr_kind" not in ob and ob.hide_select and ob not in list(build.iter_parts(made))


def test_heights_are_asked_the_same_way_on_both_sides_of_the_water(made):
    t, c = MT.current(made), MC.current(made)
    y = np.arange(-30.0, 200.0, 7.3)
    ray = [t.ray((3.0, float(v), 50.0), (0.0, 0.0, -1.0))[2] for v in y]
    assert np.allclose(ray, t.height(np.full(len(y), 3.0), y), atol=0.02)
    assert min(ray) < c.world() - 1.5 < c.world() < max(ray)
    root = build.model_roots(made)[0]
    sink, gap = ground_drag.stands(made, root)
    assert sink < 0.01 and abs(gap) < 0.01


def test_the_view_and_the_render_have_one_water_line(made):
    """The sea is one object with one place; the shore's waves count from the same height."""
    z = sea_z(made)
    seas = [o for o in bpy.data.objects if o.get(SU.TAG) == "sea"]
    assert len(seas) == 1 and not seas[0].hide_render and not seas[0].hide_viewport
    assert z == pytest.approx(MC.current(made).world(), abs=1e-3) and MW.sea_level(made) == pytest.approx(z)


def test_the_falling_tide_wets_the_ground_and_what_lies_beyond(made):
    t, c = MT.current(made), MC.current(made)
    ty = int(np.floor((c.dry + 0.8 * c.wet - c.stand) / (T.TILE * t.step)))
    ob = next(o for o in MT.tiles(made) if tuple(o[MT.TAG]) == (0, ty))
    a = np.empty(len(ob.data.vertices), np.float32)
    ob.data.attributes[MW.WET].data.foreach_get("value", a)
    assert a.max() > 0.9
    me = MC.beyond_object(made).data
    w, co = np.empty(len(me.vertices), np.float32), np.empty(len(me.vertices) * 3, np.float32)
    me.attributes[MW.WET].data.foreach_get("value", w)
    me.vertices.foreach_get("co", co)
    z = co[2::3]
    assert w[z < c.world() - 0.2].min() > 0.99 and w[z > c.world() + 2.0].max() == 0.0


def test_water_level_after_the_machine_went_into_the_sea():
    scene = fresh()
    c = C.Coast(**SMALL)
    MC.make(scene, c)
    assert sea_z(scene) == pytest.approx(c.world(), abs=1e-3)
    MC.put_machine(scene, "IN_WATER")
    assert sea_z(scene) == pytest.approx(c.world(), abs=1e-3)
    for tide, level, want in (("HIGH", 0, 1.0), ("LOW", 0, -0.7), ("TYPED", 0.25, 0.25)):
        z = MC.set_water(scene, tide, level)
        assert z == pytest.approx(want - c.zero) and sea_z(scene) == pytest.approx(z, abs=1e-3)
        assert SU.seabed_z(scene) == pytest.approx(float(MT.current(scene).h[-1].min()), abs=2e-3)
    assert MC.current(scene).tide == "TYPED"
    # made again: the beach stays where it was, it does not follow the machine into the sea
    x, y = MC.current(scene).at
    MC.make(scene, C.Coast(**SMALL, seed=8))
    assert MC.current(scene).at == (x, y) and len(MS.layers(scene)) == 2
    MC.put_machine(scene, "DRY")
    root = build.model_roots(scene)[0]
    assert ground_drag.stands(scene, root)[0] < 0.01


def test_changed_by_hand_saved_and_opened(tmp_path):
    scene = fresh()
    MC.make(scene, C.Coast(**SMALL))
    t = MT.current(scene)
    x0, y0, x1, _y1 = t.rect
    was = float(t.height(x0, y0 + 20.0))
    OT.brush_stroke(scene, [(x0 + 1.0, y0 + 15.0), (x0 + 1.0, y0 + 25.0)], brush="RAISE", radius=6.0, strength=1.0)
    now = float(t.height(x0, y0 + 20.0))
    assert now > was + 0.3
    me = MC.beyond_object(scene).data

    def beyond_at(m):
        a = np.empty(len(m.vertices) * 3, np.float32)
        m.vertices.foreach_get("co", a)
        a = a.reshape(-1, 3)
        return float(a[np.abs(a[:, :2] - (x0, y0 + 20.0)).sum(1).argmin(), 2])
    assert beyond_at(me) == pytest.approx(now, abs=2e-3)                 # what lies beyond follows the edge
    n, name = len(me.vertices), me.name
    path = str(tmp_path / "beach.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path, compress=False)
    assert len(MC.beyond_object(scene).data.vertices) == n                # filled again after the save
    copy = str(tmp_path / "copy.blend")
    bpy.ops.wm.save_as_mainfile(filepath=copy, copy=True, compress=False)
    with bpy.data.libraries.load(copy, link=True) as (src, dst):
        dst.meshes = [name]
    assert len(dst.meshes[0].vertices) == 0                               # the file holds none of it
    bpy.data.libraries.remove(dst.meshes[0].library)
    base = t.base.copy()
    bpy.ops.wm.open_mainfile(filepath=path)
    scene = bpy.context.scene
    t = MT.current(scene)
    assert np.allclose(t.base, base, atol=2e-3)
    assert MC.current(scene) == C.Coast.from_data(json.loads(MT.collection(scene)[MC.DATA])["coast"])
    me = MC.beyond_object(scene).data
    assert len(me.vertices) == n and beyond_at(me) == pytest.approx(now, abs=2e-3)
    assert sea_z(scene) == pytest.approx(MC.current(scene).world(), abs=1e-3)


def test_remove_puts_the_background_back():
    scene = fresh()
    s = scene.fresing
    s.background, s.floor = "COLOR", "SHADOW"
    before = (s.background, s.floor, round(s.water_level, 3), round(s.sea_depth, 3))
    MC.make(scene, C.Coast(**SMALL))
    meshes = [o.data.name for o in (MC.beyond_object(scene),)]
    assert bpy.ops.fresing.terrain_remove() == {"FINISHED"}
    assert (s.background, s.floor, round(s.water_level, 3), round(s.sea_depth, 3)) == before
    assert not any(m in bpy.data.meshes for m in meshes) and MC.current(scene) is None
    assert not any(c.name.startswith(MC.COLL) for c in bpy.data.collections)
    assert not any(m.name.startswith(MT.MAT) for m in bpy.data.materials)


def test_a_plain_terrain_after_a_beach_is_a_plain_terrain():
    scene = fresh()
    MC.make(scene, C.Coast(**SMALL))
    MT.make(scene, 60.0, 60.0, 1.0)
    assert MC.current(scene) is None and MC.beyond_object(scene) is None
    assert MT.current(scene).stamp(MT.PAD).slot == 4


def test_the_buttons():
    scene = fresh()
    ops = bpy.ops.fresing
    assert not ops.coast_water.poll() and not ops.coast_machine.poll()
    assert ops.coast_make(dunes="HIGH", along=100.0, sea=60.0, bars=0, tide="HIGH", seed=3) == {"FINISHED"}
    c = MC.current(scene)
    assert (c.dunes, c.tide, c.seed, c.bars) == ("HIGH", "HIGH", 3, 0)
    assert ops.coast_water(tide="LOW") == {"FINISHED"} and sea_z(scene) == pytest.approx(c.world(-0.7), abs=1e-3)
    for where in ("INLAND", "WATER_LINE", "IN_WATER", "DRY"):
        assert ops.coast_machine(where=where) == {"FINISHED"}
    assert ground_drag.stands(scene, build.model_roots(scene)[0])[0] < 0.01


def test_the_sea_bed_and_the_detailed_floor_stay_under_the_ground():
    """The detailed ocean floor (0805) is drawn in the sea's cut-away only: it does not join the beach, and is said."""
    scene = fresh()
    notes = MC.make(scene, C.Coast(**SMALL))
    assert not any("ocean floor" in n for n in notes)
    s = scene.fresing
    s.sea_cutaway, s.sea_floor = True, True
    assert any("detailed ocean floor" in n for n in MC.make(scene, C.Coast(**SMALL)))
    bpy.context.view_layer.update()
    ob = next(o for o in bpy.data.objects if o.get(SU.TAG) == "seabed")
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = ev.to_mesh()
    top = max((ev.matrix_world @ v.co).z for v in me.vertices)
    ev.to_mesh_clear()
    t = MT.current(scene)
    x0, y0, x1, _y1 = t.rect
    y = np.arange(y0, 60.0, 1.0)
    assert top < float(t.height(np.zeros(len(y)), y).min()) + 2.0
    assert top < float(t.h[: t.h.shape[0] // 2].min())


@pytest.mark.parametrize("up, spot", [(0.4, 0.4), (5.0, 0.0)])
def test_the_level_spot_lies_at_the_machines_own_height(up, spot):
    """Task 0834c's rule on the beach: the ground comes to the machine – but never as a hill of metres."""
    scene = fresh()
    root = build.model_roots(scene)[0]
    root.location.z += up
    bpy.context.view_layer.update()
    low = MT._pad_z(scene, None)
    assert abs(low - up) < 0.01
    notes = MC.make(scene, C.Coast(**SMALL))
    t = MT.current(scene)
    pad, c = t.stamp(MT.PAD), MC.current(scene)
    assert abs(pad.z - spot) < 0.01
    assert abs(float(t.height(np.array([c.at[0]]), np.array([c.at[1]]))[0]) - spot) < 0.02
    assert any("Dry beach puts it on the sand" in n for n in notes) == (spot != low and up > MC.MOUND)


def test_without_a_machine():
    scene = fresh(None)
    assert bpy.ops.fresing.coast_make(along=100.0, sea=60.0, bars=0, plants=False, entrance=False, gap=False, beyond=False) == {"FINISHED"}
    c = MC.current(scene)
    assert sea_z(scene) == pytest.approx(c.world(), abs=1e-3)
    assert [s.id for s in MT.current(scene).stamps] == [MC.FARM_ID] and not MS.layers(scene) and MC.beyond_object(scene) is None
    with pytest.raises(RuntimeError, match="no machine"):
        bpy.ops.fresing.coast_machine(where="DRY")


def test_the_users_own_plants_stay():
    scene = fresh()
    MC.make(scene, C.Coast(**SMALL))
    mine = MS.add_layer(scene, "boulder", name="My stones").id
    MC.make(scene, C.Coast(**SMALL, seed=2))
    names = [ly.name for ly in MS.layers(scene)]
    assert sorted(names) == sorted(["My stones", C.GRASS_LAYER, C.BUSH_LAYER]) and mine in [ly.id for ly in MS.layers(scene)]


def test_choices_that_cannot_be_read_are_no_beach():
    scene = fresh(None)
    MC.make(scene, C.Coast(**SMALL))
    coll = MT.collection(scene)
    for text in ("{", "[]", '{"coast": {"dunes": "x"}}', '{"coast": 3}'):
        coll[MC.DATA] = text
        assert MC.current(scene) is None
        assert not MC.refresh(scene)


def test_a_full_kilometre_is_made_quickly():
    """10 s in the brief; 8.2 s on the clock of the web machine."""
    scene = fresh()
    mark = steady.start(steady.own_cpu)
    MC.make(scene, C.Coast(dunes="HIGH", bars=3, sea=760.0, along=1000.0))
    assert steady.since(mark) < 12.0
    x0, y0, x1, y1 = MT.current(scene).rect
    assert x1 - x0 >= 1000 and y1 - y0 >= 1000
