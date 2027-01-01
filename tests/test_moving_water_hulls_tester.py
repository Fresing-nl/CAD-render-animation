"""Task 0862e, tried by someone who did not write it: hulls that broke the moving water, and cheap checks that held."""

from __future__ import annotations

SECS = 170      # until a run has recorded it (task 1022)

import math

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
from mathutils import Matrix  # noqa: E402

from fresing_render.core import moving_water_hulls as H  # noqa: E402

from test_moving_water import flat  # noqa: E402
from test_moving_water_hulls import barge as core_barge, sail, way  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def registered():
    import fresing_render
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    yield
    from fresing_render.blender import moving_water as MW
    MW.forget()
    fresing_render.unregister()


def scene_with_river():
    from fresing_render.blender import moving_water as MW, moving_water_harbour as MB
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MW.forget()
    scene = bpy.context.scene
    MB.river(scene)
    scene.frame_start, scene.frame_end = 1, 20
    return scene, MW, MB


def planned(scene, MW, ob, body="HULL"):
    """The windows laid (no water worked out). -> (the first hull's ``Part``, the area)"""
    bpy.context.view_layer.update()
    assert MW.add(scene, [ob])
    scene.fresing.moving_water.parts[0].body = body
    MW.plan(scene, read=True)
    rt = MW.runtime(scene)
    assert len(rt.areas) == 1, (rt.why, rt.left)
    return next(p for p in rt.parts if p.size is not None), rt.areas[0]


def displaced(area, part) -> float:
    d = part.thing.dip(area.patch, part.thing.place(part.at(0)))
    return float(d.T.sum()) * area.patch.dx ** 2


def plain(scene, MB, V, Q, at=(0.0, -5.0)):
    ob = MB._object(scene, "Plain", V, Q, MB._paint("Plain", (0.1, 0.1, 0.1)))
    ob.location = (*at, MB.LEVEL)
    return ob


# ---- the water behind her ------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("v", (3.0, 4.0))
def test_no_pit_behind_her_stern(v):
    """24 x 6 m, 1.1 m deep in 3 m of water. At 4 m/s the water behind her stood 1.3 m low, deeper than her own draught, for good."""
    p = flat(140, 60, 0.5, 3.0)
    sail(p, core_barge(), way(v, 10, 15, 15.0))
    low = float((p.surface() - p.s0)[(p.Tw < 0.02) & (p.h > 0.05)].min())
    print(f"{v} m/s: lowest water {low:.2f} m, v2/2g {v * v / 19.62:.2f}")
    assert low > -1.3 * v * v / 19.62


# ---- her shape -----------------------------------------------------------------------------------------------------------

def test_a_mirrored_half_hull_with_auto_smooth_is_a_whole_hull():
    """Blender's own Shade Auto Smooth is a nodes modifier: with one on her, her Mirror was left out as well."""
    scene, MW, MB = scene_with_river()
    V = [(x, y, z) for z in (-1.1, 1.0) for x, y in ((-12, -3), (12, -3), (12, 0), (-12, 0))]
    half = plain(scene, MB, V, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (3, 0, 4, 7)])
    half.modifiers.new("Mirror", "MIRROR").use_axis = (False, True, False)
    g = bpy.data.node_groups.new("Smooth by Angle", "GeometryNodeTree")
    for way_ in ("INPUT", "OUTPUT"):
        g.interface.new_socket("Geometry", in_out=way_, socket_type="NodeSocketGeometry")
    g.links.new(g.nodes.new("NodeGroupInput").outputs[0], g.nodes.new("NodeGroupOutput").inputs[0])
    half.modifiers.new("Smooth by Angle", "NODES").node_group = g
    p, a = planned(scene, MW, half)
    assert p.size.beam == pytest.approx(6.0, abs=0.1) and displaced(a, p) == pytest.approx(24 * 6 * 1.1, rel=0.05)


def test_a_hull_without_bottom_plates_is_a_closed_hull():
    """Sides, ends and a deck, open below (a model made for pictures): the water stood in her as high as outside."""
    scene, MW, MB = scene_with_river()
    V, Q = MB.barge_mesh(hold=False)
    p, a = planned(scene, MW, plain(scene, MB, V, [q for q in Q if q != (2, 3, 9, 8)]))
    assert displaced(a, p) == pytest.approx(144, rel=0.15)


def test_a_box_that_was_scaled_has_its_real_size():
    """A 1 m cube scaled to 24 x 6 x 2.1 m counted as 24 m broad and 12 m deep: 1 m cells, and always "a harbour" in the sea."""
    scene, MW, MB = scene_with_river()
    V = [(x, y, z) for z in (-0.5, 0.5) for x, y in ((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5))]
    ob = plain(scene, MB, V, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    ob.scale = (24.0, 6.0, 2.1)
    p, a = planned(scene, MW, ob)
    assert (p.size.length, p.size.beam) == (pytest.approx(24.0, abs=0.1), pytest.approx(6.0, abs=0.1))
    assert -p.thing.keel < 2.2 and a.patch.dx < 0.4


def test_a_crane_on_her_deck_does_not_make_her_broader():
    scene, MW, MB = scene_with_river()
    hull = MB.barge(scene, (0.0, -5.0, MB.LEVEL), 0.0)
    bpy.context.view_layer.update()
    steel = hull.data.materials[0]
    MB._box(scene, "Mast", (-1, -1, 1), (1, 1, 12), steel, hull)
    MB._box(scene, "Boom", (-1, -1, 11), (1, 30, 12), steel, hull)
    p, a = planned(scene, MW, hull)
    assert p.size.beam == pytest.approx(6.0, abs=0.1) and a.patch.dx < 0.4


def test_the_glow_of_a_boat_s_lamps_is_no_hull():
    from fresing_render.blender import boats
    from fresing_render.core import boats as CB
    scene, MW, MB = scene_with_river()
    boat = boats.add(scene, CB.new("small"), (0.0, -5.0, MB.LEVEL), 0.0, lights=False)
    planned(scene, MW, boat)
    w = next(iter(MW.runtime(scene).hulls.values()))
    assert not [o.name for o in w.parts if "glow" in o.name]


# ---- the same water whatever is shown and whatever was there before ----------------------------------------------------

def keyed(ob, path, index, values):
    for f, v in values:
        getattr(ob, path)[index] = v
        ob.keyframe_insert(path, index=index, frame=f)


def looks(scene, MW, frames) -> int:
    out = set()
    for f in frames:
        scene.frame_set(f)
        out.add(MW._look(scene, MW.runtime(scene))[3])
    return len(out)


def test_a_rudder_that_turns_by_its_own_keys_is_not_a_new_hull_at_every_picture():
    """Every picture laid and read everything again: 4.5 s a picture."""
    scene, MW, MB = scene_with_river()
    hull = MB.barge(scene, (0.0, -5.0, MB.LEVEL), 0.0, hold=False)
    bpy.context.view_layer.update()
    rudder = MB._box(scene, "Rudder", (-0.6, -0.1, -1.6), (0.6, 0.1, -0.2), hull.data.materials[0], hull)
    rudder.location.x = -11
    keyed(rudder, "rotation_euler", 2, ((1, 0.0), (20, 1.2)))
    planned(scene, MW, hull)
    assert looks(scene, MW, (1, 7, 13)) == 1


def test_a_hull_that_capsizes_stays_the_same_hull():
    """Past 45 degrees another of her axes pointed up: a new shape, everything laid and read again (6 - 10 s in one picture)."""
    scene, MW, MB = scene_with_river()
    hull = MB.barge(scene, (0.0, -5.0, MB.LEVEL), 0.0)
    keyed(hull, "rotation_euler", 0, ((1, 0.0), (20, math.pi)))
    planned(scene, MW, hull)
    assert looks(scene, MW, (1, 10, 20)) == 1


def test_a_second_hull_taken_away_leaves_no_coarse_cells_behind():
    scene, MW, MB = scene_with_river()
    a = MB.barge(scene, (-20.0, 0.0, MB.LEVEL), 0.0, "One")
    bpy.context.view_layer.update()
    _p, area = planned(scene, MW, a)
    before = area.patch.dx
    b = MB.barge(scene, (20.0, 8.0, MB.LEVEL), 0.0, "Two")
    bpy.context.view_layer.update()
    assert MW.add(scene, [b])
    MW.plan(scene, read=True)
    assert MW.runtime(scene).areas[0].patch.dx > before
    bpy.data.objects.remove(b)
    MW.plan(scene, read=True)
    assert MW.runtime(scene).areas[0].patch.dx == before


# ---- what held -----------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("how", ("mirrored", "millimetres, y up", "under an empty", "loose plates"))
def test_a_hull_made_another_way_is_the_same_hull(how):
    scene, MW, MB = scene_with_river()
    V, Q = MB.barge_mesh(hold=False)
    if how == "loose plates":
        ob = bpy.data.objects.new("Plates", None)
        scene.collection.objects.link(ob)
        for i, q in enumerate(Q):
            MB._object(scene, f"Plate {i}", [V[k] for k in q], [tuple(range(len(q)))], MB._paint("Plain", (0.1, 0.1, 0.1)), ob)
        ob.location = (0.0, -5.0, MB.LEVEL)
    else:
        ob = plain(scene, MB, V, Q)
    if how == "mirrored":
        ob.scale = (-1, 1, 1)
    elif how == "millimetres, y up":
        ob.data.transform(Matrix.Scale(1000, 4) @ Matrix.Rotation(-math.pi / 2, 4, "X"))
        ob.scale, ob.rotation_euler = (0.001,) * 3, (math.pi / 2, 0, 0)
    elif how == "under an empty":
        up = bpy.data.objects.new("Up", None)
        scene.collection.objects.link(up)
        up.location, up.rotation_euler = ob.location, (0, 0, 0.3)
        ob.parent, ob.location = up, (0, 0, 0)
    p, a = planned(scene, MW, ob)
    assert (p.size.length, p.size.beam) == (pytest.approx(24, abs=0.1), pytest.approx(6, abs=0.1))
    assert displaced(a, p) == pytest.approx(144, rel=0.08)


def test_a_new_name_lays_nothing_again_and_a_deleted_hull_gives_the_river_back():
    from fresing_render.blender import maker_water
    scene, MW, MB = scene_with_river()
    hull = MB.barge(scene, (0.0, -5.0, MB.LEVEL), 0.0)
    whole = len(maker_water.objects(scene)["river 1"].data.polygons)
    planned(scene, MW, hull)
    laid = MW.STATS["laid"]
    hull.name = "Another name"
    MW.plan(scene, read=True)
    assert MW.STATS["laid"] == laid and MW.words_for(scene, hull)[0] == "The hull of 'Another name' moves River 1"
    bpy.data.objects.remove(hull)
    MW.plan(scene, read=True)
    assert not MW.runtime(scene).areas and len(maker_water.objects(scene)["river 1"].data.polygons) == whole


def test_the_window_jumps_with_a_hull_that_is_put_elsewhere():
    """From one end of her way to the other between two pictures: sound, and the app's water all round the window."""
    p = flat(240, 60, 0.5, 4.0)
    g = H.going(type(p))(p, (110, 60), 6.0)
    sail(g, core_barge(), [np.array(Matrix.Translation((x, 15, 0))) for x in [20.0] * 12 + [95.0] * 12])
    assert g.o[1] > 100 and np.isfinite(g.h).all() and np.isfinite(g.u).all()
    out, (j, i) = H.paste(g, g.picture()), g.corners()
    d = np.abs(out["z"] - p._corners(p.app))
    d[j.start + 1:j.stop - 1, i.start + 1:i.stop - 1] = 0
    assert d.max() < 1e-5
