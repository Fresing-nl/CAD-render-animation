"""Close views in Real place, using the same mesh keys as the Blender reload path."""
import numpy as np
import pytest

from fresing_render.core import green_kinds as kinds, green_plan as green, plant_sets

SECS = 6


def plant(name, level="near", month=6, variant=0, role="herbs"):
    row = green._appearance(dict(plant=name, variant=variant, month=month, role=role), level)
    return green.shape(green.from_key(green.shape_key(row)))


def test_hedge_winter():
    for name in ("holly", "yew", "laurel", "norway_spruce", "box_hedge", "ivy"):
        assert plant_sets.plants()[name].cycle == "evergreen"
        assert all(kinds.season(name, m)[0] != "bare" for m in range(1, 13))
        assert any(mat.startswith(("leaf", "needle")) for mat in plant(name, month=1).m)
    assert kinds.season("beech", 1)[0] == "bare"


@pytest.mark.parametrize("name,detail", [
    ("oxeye", "flower_disk"), ("poppy", "flower_eye"), ("nettle", "leaf_nettle"),
    ("bramble", "leaf_bramble"), ("fern", "leaf_fern"), ("litter", "leaf_fallen"),
    ("hay_tuft", "seed_husk"), ("mown", "grass_blade"), ("trodden", "grass_blade"),
    ("moss_mat", "moss_tip"), ("fallen_limb", "wood_break"), ("reed", "seed_husk")])
def test_shared_shapes(name, detail):
    b = plant(name)
    v, corners, sizes, mats, indices, shade = b.arrays()
    assert detail in mats and 0 < b.tris < 100_000
    assert np.isfinite(v).all() and 0 <= corners.min() <= corners.max() < len(v)
    assert sizes.sum() == len(corners) and len(indices) == len(sizes) == len(shade)
    assert set(mats) <= set(plant_sets.mats()) | set(plant_sets.OWN_MATS)
    assert np.array_equal(v, plant(name).verts())
    assert not np.array_equal(v, plant(name, variant=1).verts())
    assert plant(name, "far").tris <= 1500


def test_seeds_cut_turf_and_spent_flowers():
    for name in ("poppy", "oxeye"):
        assert not any(m.startswith(("flower_", "petal_")) for m in plant(name, month=9).m)
        assert "seed_husk" in plant(name, month=9).m
    assert plant("trodden").verts()[:, 2].max() < plant("mown").verts()[:, 2].max()
    assert "seed_husk" not in plant("mown").m


def test_wood_edge_and_near_window():
    import test_green_plan as garden
    from fresing_render.core import green_edge, place_land

    pl, m = garden.plot(natural="wood", species="Fagus sylvatica")
    patches = green.plan(pl, m)
    t = pl.terrain
    by_role = {p["role"]: p for p in patches}
    assert {"wood_edge", "thicket", "saplings", "beech"} <= by_role.keys()
    assert by_role["saplings"]["layers"][0]["mix"] == {"beech": 1.}
    focus = (0., -38.)
    mask = place_land.mask(t, by_role["wood_edge"])
    lines = list(green_edge.strips(t, mask, focus))
    assert lines
    for line in lines:
        d = np.diff(line, axis=0)
        assert np.linalg.norm(d, axis=1).max() < .16
        assert ((d[1:]*d[:-1]).sum(axis=1) > 0).all()
    rows = green.near_window(t, patches, focus)
    assert rows and len({p["id"] for p in rows}) == len(rows)
    assert {p["lod"] for p in rows} == {"DETAILED", "LIGHT"}
    assert {"fern", "litter", "moss_mat"} <= {p["plant"] for p in rows}
    keys = [p["id"] for p in rows if "/fringe/" in p["id"]]
    result = green.near_window(t, patches, focus, {keys[0]: None})
    assert {p["id"] for p in rows} - {p["id"] for p in result} == {keys[0]}


def test_age_and_branching():
    young = plant("beech", role="young", month=1)
    old = plant("beech", role="trees", month=1)
    for tree in (young, old):
        assert "leaf_beech" not in tree.m
        assert np.isfinite(tree.verts()).all()
        assert tree.tris < 600_000
    assert not np.array_equal(old.verts(), young.verts())


def test_wind_at_the_foot_and_tip():
    import bpy
    from fresing_render.blender import green_wind, maker_world_parts
    from fresing_render.core import weather
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    p = green.from_key("green:oxeye:0:DETAILED:low:6")
    p.update(role="herbs", size=[.03, .03, .6], turn=.3, place=[1., 2., 0.])
    list(maker_world_parts._plants(sc.collection, [p]))
    ob = sc.objects["FR place Seasonal plants"]
    green_wind.bind(sc, ob)

    def displacement(speed, frame):
        for ch, f in [("wind", speed), ("wind_x", 1.), ("wind_y", 0.)]:
            sc[weather.prop(ch)] = float(f)
        sc.update_tag()
        sc.frame_set(frame)
        m, = [d.matrix_world.copy() for d in bpy.context.evaluated_depsgraph_get().object_instances
              if d.is_instance]
        assert list(m.translation) == pytest.approx(p["place"])
        return m.col[2].x

    assert displacement(0, 1) == 0
    values = [displacement(4, i) for i in range(2, 27)]
    assert min(values) > 0 and np.ptp(values) > .01
    assert np.abs(np.diff(values)).max() < .015
    assert displacement(0, 27) == 0
    assert green_wind.flexibility(dict(p, plant="fallen_limb")) == 0
