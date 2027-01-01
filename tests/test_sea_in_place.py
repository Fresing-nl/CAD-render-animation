"""Task 0554: typing a sea's Hs or Tp is instant on big models; Hs and Tp up front.

Typing Hs took 3.0 / 4.2 / 14.1 s at 11k / 25k / 100k parts (task 0552): the waterline was read again from every part
(it is measured on a still sea – Hs never changes it), the world's nodes and the sea's objects were made again
(Blender rebuilds its relations for that: 1.5–1.9 s at 25k objects). Now the waterline is kept on the surroundings'
root, the world's nodes stay (``world.apply_sea``) and the sea's own objects keep their material and node groups,
which get the new numbers in place (``surroundings._sea_values``) – exactly what a fresh build gives.
"""
import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

from test_sea_change import _fresh, _sea_trees, _structure  # noqa: E402
from test_sea_cutaway import _apply, _env, addon, scene  # noqa: E402,F401
from fresing_render.blender import surroundings, ui_sea, world  # noqa: E402
from fresing_render.core import sea as sea_core  # noqa: E402
from fresing_render.core import sea_types as T  # noqa: E402


def _north_sea(scene, detailed=False):
    s = scene.fresing
    s.env_detail = "DETAILED" if detailed else "SIMPLE"
    s.sea_foam = True
    s.sea_moving = True
    s.sea.type = "NORTH_SEA"
    _apply(scene)
    return s


def _ids():
    return {k: sorted(x.name for x in getattr(bpy.data, k)) for k in ("objects", "meshes", "materials", "node_groups")}


def _pointers():
    out = {}
    for ob in surroundings._objects(bpy.context.scene):
        out[ob.get(surroundings.TAG)] = (ob.as_pointer(), ob.data.as_pointer() if ob.data else 0,
                                         tuple(m.as_pointer() for m in ob.data.materials) if ob.data else (),
                                         tuple(md.node_group.as_pointer() for md in ob.modifiers
                                               if md.type == "NODES" and md.node_group))
    return out


@pytest.mark.parametrize("detailed", [False, True])
def test_hs_and_tp_typed_read_no_part_and_keep_every_object(scene, detailed):
    s = _north_sea(scene, detailed)
    assert _env("hull_foam"), "the test vessel touches the water: hull foam"
    world_nodes = [n.as_pointer() for n in scene.world.node_tree.nodes]
    reads, in_place = surroundings.STATS["waterline reads"], surroundings.STATS["in place"]
    if detailed:
        # 1026e: the first Hs edit used to swap these two, even though the groups themselves stayed.
        from fresing_render.blender import wake_waves, water_edge
        mods = _env("sea")[0].modifiers
        assert 0 <= mods.find(wake_waves.MOD) < mods.find(water_edge.MOD)
    before, ids = _pointers(), _ids()
    for key, value in (("hs", 2.5), ("tp", 8.0), ("hs", 3.0), ("tp", 9.5)):
        setattr(s.sea, key, value)                     # (typed: the setting's own update builds the sea)
        bpy.context.view_layer.update()
        assert surroundings.STATS["waterline reads"] == reads, f"{key}: no part was read for the waterline"
        assert _pointers() == before, f"{key}: the same objects, meshes, materials and node groups"
        assert [n.as_pointer() for n in scene.world.node_tree.nodes] == world_nodes, "the world's nodes stay"
    assert surroundings.STATS["in place"] == in_place + 4
    new = _ids()
    assert len(new["objects"]) == len(ids["objects"]) and len(new["meshes"]) == len(ids["meshes"])
    assert len(new["materials"]) == len(ids["materials"]) and len(new["node_groups"]) == len(ids["node_groups"])
    from fresing_render.blender import sea_settings
    assert "Hs 3 m, Tp 9.5 s" in T.words(sea_settings.values(scene))


@pytest.mark.parametrize("detailed", [False, True])
def test_numbers_set_in_place_equal_a_fresh_build(scene, detailed):
    """Node for node (kinds, settings, every input's value, every link) and the hull foam's points: what the sea's
    numbers set in place give is what the sea made from nothing gives."""
    s = _north_sea(scene, detailed)
    s.sea.hs = 3.2
    s.sea.tp = 9.0
    s.sea.type = "BALTIC"                              # (another depth, colours, no swell: still in place)
    s.sea.hs = 1.4
    _apply(scene)
    kept = {k: _structure(t) for k, t in _sea_trees().items()}
    foam = _env("hull_foam")[0].data
    co = np.empty(len(foam.vertices) * 3, np.float32)
    foam.vertices.foreach_get("co", co)
    bed_z = _env("seabed")[0].location.z
    _fresh(scene)
    made = {k: _structure(t) for k, t in _sea_trees().items()}
    assert set(kept) == set(made)
    for k in kept:
        assert kept[k] == made[k], k
    foam = _env("hull_foam")[0].data
    co2 = np.empty(len(foam.vertices) * 3, np.float32)
    foam.vertices.foreach_get("co", co2)
    assert np.array_equal(co, co2)
    assert _env("seabed")[0].location.z == pytest.approx(bed_z)


def test_a_moved_model_measures_the_waterline_again(scene):
    s = _north_sea(scene)
    reads = surroundings.STATS["waterline reads"]
    s.sea.hs = 2.0
    assert surroundings.STATS["waterline reads"] == reads
    hull_root = bpy.data.objects["Invented vessel"]
    hull_root.location.z -= 1.5                        # the ship lies deeper: another waterline
    bpy.context.view_layer.update()
    s.sea.hs = 2.2
    assert surroundings.STATS["waterline reads"] == reads + 1
    s.sea.tp = 7.0
    assert surroundings.STATS["waterline reads"] == reads + 1


def test_foam_off_and_on_builds_the_sea_again(scene):
    """Another set of objects (no hull foam) is no change of numbers: the sea is built again, as before."""
    s = _north_sea(scene)
    rebuilt = surroundings.STATS["rebuilt"]
    s.sea_foam = False
    _apply(scene)
    assert not _env("hull_foam") and surroundings.STATS["rebuilt"] == rebuilt + 1
    s.sea_foam = True
    _apply(scene)
    assert _env("hull_foam")


def test_hs_typed_sets_how_rough_and_the_line_shows_what_was_typed(scene):
    """0550 row 11: typed Hs 2.50 / Tp 8 read "Hs 2.6 m, Tp 7.9 s" and Bft stayed 5.0."""
    from fresing_render.blender import sea_settings
    s = _north_sea(scene)
    s.sea.hs = 2.5
    s.sea.tp = 8.0
    vals = sea_settings.values(scene)
    assert s.sea.beaufort == pytest.approx(T.beaufort_for(2.5, s.sea.fetch))
    assert s.sea.beaufort != pytest.approx(5.0)
    line = T.words(vals)
    assert "Hs 2.5 m, Tp 8 s" in line, line
    assert "with the swell Hs" in line                 # (the North Sea's old swell: the whole sea's Hs too)
    assert s.sea.state_code == sea_core.sea_state_code(sea_core.hs_total(sea_settings.spec(scene)))
    assert "your own Hs / Tp" in line                  # Tp 8 s is not the wind sea of that Bft over 150 km
    want = T.from_wind(s.sea.beaufort, s.sea.fetch)
    s.sea.tp = want["tp"]
    assert "your own" not in T.words(sea_settings.values(scene))


def test_hs_and_tp_are_up_front_and_each_type_names_its_numbers():
    assert T.SIMPLE[:3] == ("type", "hs", "tp")
    assert "hs" not in T.MORE and "tp" not in T.MORE
    assert T.typed(2.5) == "2.5" and T.typed(8.0) == "8" and T.typed(2.55) == "2.55"
    from fresing_render.blender import props
    for tid, title, tip, _n in props.SEA_TYPE_ITEMS[1:]:
        assert "Hs " in tip and "Tp " in tip and tip.startswith(T.TYPES[tid].what), title
    assert T.hs_tp_words("SEVERE_STORM").startswith("Hs 11.")


def test_old_projects_read_hs_and_tp_where_they_stood(scene):
    """Hs and Tp are get / set settings now, kept under their old names: a value stored before reads the same."""
    s = scene.fresing
    s.sea["hs"] = 1.75                                 # (as an older version stored it)
    s.sea["tp"] = 6.25
    assert s.sea.hs == pytest.approx(1.75) and s.sea.tp == pytest.approx(6.25)
    s.sea.hs = 25.0                                    # clamped like before
    assert s.sea.hs == pytest.approx(20.0)


def test_apply_sea_without_the_apps_world_builds_it(scene):
    scene.world = None
    world.apply_sea(scene, scene.fresing)
    assert scene.world is not None and scene.world.name == world.WORLD_NAME


def test_the_sea_says_which_depth_each_cable_uses(scene):
    s = scene.fresing
    assert ui_sea.cable_depth_words(scene) == ""
    cb = s.cables.add()
    cb.name = "Export"
    cb.b_kind = "SEA"
    assert ui_sea.cable_depth_words(scene) == "1 cable into the sea: on this seabed"
    cb.sea_depth = 15.0
    assert ui_sea.cable_depth_words(scene) == "Cable 'Export' lies at its own 15 m"
    assert "0 = the sea's own water depth" in type(cb).bl_rna.properties["sea_depth_m"].description
