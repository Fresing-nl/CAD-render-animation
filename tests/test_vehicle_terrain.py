"""Vehicles on the terrain and along its roads (task 0847d), in Blender without a window: the fine ground is drawn as it is felt,
kept through save, load and undo's refill, the brush page's strokes, a drive along a road that follows it, bumps, the ford."""

SECS = 74      # until a run has recorded it (task 1022)

import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import (animation, build, drive as DR, drive_road as RW, terrain_marks as GM,  # noqa: E402
                                    maker_roads as MR, maker_terrain as MT, ops_drive_road as OR, ops_maker_roads as OMR,
                                    surroundings, vehicle_terrain as VT, workspaces)
from fresing_render.blender import tour  # noqa: E402, F401 - before a file of its sets
from fresing_render.blender.tour_sets import vehicle_road as T  # noqa: E402
from fresing_render.core import drive as D  # noqa: E402
from fresing_render.core import terrain_marks as G  # noqa: E402
from fresing_render.core import terrain as TT  # noqa: E402

DATA = os.path.join(os.path.dirname(__file__), "data")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def empty(size=64.0):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    scene = bpy.context.scene
    t = MT.make(scene, size, size, 0.5)
    if t.stamp(MT.PAD) is not None:
        t.remove_stamp(MT.PAD)
        MT._put_meta(MT.collection(scene), t)
        MT.update(scene)
    return scene


def with_model(step):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, step + ".step"), quality="draft") == {"FINISHED"}
    scene = bpy.context.scene
    workspaces.switch(scene, "All functions")
    return scene, build.model_roots(scene)[0]


def drawn(scene, x, y):
    """The highest ground over a place, as Blender has it."""
    dg = bpy.context.evaluated_depsgraph_get()
    ok, p, _n, _i, ob, _m = scene.ray_cast(dg, (x, y, 100.0), (0, 0, -1))
    return (p.z, ob) if ok else (None, None)


def points(scene):
    return {k: (len(o.data.vertices), round(float(np.sum([v.co.z for v in o.data.vertices])), 3)) for k, o in VT.patches(scene).items()}


def test_strokes_of_the_page_are_drawn_as_deep_as_they_say_and_filled_up_again():
    scene = empty()
    mk = scene.fresing.maker
    before = {o.name for o in scene.objects}
    mk.marks_tool, mk.marks_reach, mk.marks_size, mk.marks_hole_depth = "HOLES", 0.5, 0.8, 0.1
    assert "pothole" in GM.stroke(scene, [(5.0, 5.0)])
    x, y = np.meshgrid(np.arange(4.6, 5.4, 0.05), np.arange(4.6, 5.4, 0.05))
    bpy.context.view_layer.update()
    z = [drawn(scene, a, b)[0] for a, b in zip(x.ravel() + 0.01, y.ravel() + 0.013)]
    t = MT.current(scene)
    want = VT.Feel(t)(x.ravel() + 0.01, y.ravel() + 0.013)
    assert abs(min(z) - float(t.height(np.array([5.0]), np.array([5.0]))[0]) + 0.1) < 0.01
    off = np.abs(np.array(z) - want)                                  # (between two of its points a steep wall is a facet)
    assert np.median(off) < 0.003 and off.max() < 0.02
    mk.marks_tool, mk.marks_rut_depth = "RUTS", 0.12
    GM.stroke(scene, [(-15.0, -10.0), (0.0, -8.0), (10.0, -12.0)])
    bpy.context.view_layer.update()
    over = [drawn(scene, -5.0, y) for y in np.arange(-11.0, -6.0, 0.05)]
    assert sum(ob.get(VT.TAG) is not None for _z, ob in over) >= 14                 # both tracks, drawn fine
    level = float(MT.current(scene).height(np.array([-5.0]), np.array([-8.6]))[0])
    assert 0.09 < level - min(z for z, _ob in over) < 0.15
    mk.marks_tool, mk.marks_reach = "FILL", 25.0
    GM.stroke(scene, [(0.0, 0.0)])
    assert G.of(MT.current(scene)) == [] and not VT.patches(scene) and {o.name for o in scene.objects} == before
    with pytest.raises(TT.TerrainError, match="no pothole"):
        GM.stroke(scene, [(0.0, 0.0)])


def test_a_stroke_on_a_paved_yard_or_beside_the_ground_is_refused_in_words():
    from fresing_render.blender import maker_site
    scene = empty()
    maker_site.draw_yard(scene, [(-10, -10), (10, -10), (10, 10), (-10, 10)], "asphalt")
    n = len(MT.current(scene).stamps)
    with pytest.raises(TT.TerrainError, match="paved yard"):
        VT.add_holes(scene, [(0.0, 0.0)], 1.0, 0.6, 0.08)
    with pytest.raises(TT.TerrainError, match="beside"):
        VT.add_ruts(scene, [(500.0, 0.0), (510.0, 0.0)], 1.8, 0.3, 0.1)
    assert len(MT.current(scene).stamps) == n


def test_saved_opened_and_refilled_it_is_the_same(tmp_path):
    scene = empty()
    VT.add_ruts(scene, [(-15.0, 0.0), (15.0, 3.0)], 1.8, 0.35, 0.1, seed=1)
    VT.add_holes(scene, [(0.0, 10.0)], 2.0, 0.7, 0.08, seed=2)
    was, names = points(scene), sorted(o.name for o in scene.objects)
    assert was and all(n for n, _z in was.values())
    path = str(tmp_path / "marks.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    assert points(scene) == was                                      # emptied for the file, filled again after it
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.open_mainfile(filepath=path)
    MT.refill_empty() if hasattr(MT, "refill_empty") else None
    scene = bpy.context.scene
    VT.refill()
    assert points(scene) == was and sorted(o.name for o in scene.objects) == names


def test_a_brush_over_a_rut_moves_it_along_and_makes_no_datablock():
    scene = empty()
    VT.add_ruts(scene, [(-15.0, 0.0), (15.0, 0.0)], 0.0, 0.4, 0.1, seed=1)
    t, n = MT.current(scene), len(bpy.data.meshes)
    a = drawn(scene, 2.0, 0.0)[0]
    t.dab("raise", 2.0, 0.0, 8.0, 0.5)
    MT.update(scene)
    bpy.context.view_layer.update()
    b, ob = drawn(scene, 2.0, 0.0)
    assert b - a > 0.2 and ob.get(VT.TAG) is not None and len(bpy.data.meshes) == n


def test_a_drive_along_a_road_follows_it_until_a_point_is_dragged():
    scene, root = with_model("test_car")
    from fresing_render.blender import ops_vehicle_rig
    ops_vehicle_rig.example(scene, root)
    t = MT.make(scene, 128.0, 128.0, 0.5)
    t.remove_stamp(MT.PAD)
    MT._put_meta(MT.collection(scene), t)
    MT.update(scene)
    a = OMR.draw(scene, "street", ((-55.0, -30.0), (0.0, -32.0), (55.0, -30.0)))
    b = OMR.draw(scene, "street", ((10.0, -60.0), (11.0, -31.0), (8.0, 50.0)))
    tool = OR.Tool(scene, root, at=(-45.0, -32.0, 0.0))
    assert tool.words()[1].startswith("Crossing")
    tool.take(next(i for i, e in enumerate(tool.way.exits) if e.words == f"left – {b}"))
    with pytest.raises(ValueError, match="last road"):
        tool.stop_at(-20.0, -32.5)
    assert tool.back() and tool.route["turns"] == []
    tool.take(next(i for i, e in enumerate(tool.way.exits) if e.words == f"left – {b}"))
    item = tool.done()
    d = DR.read(item)
    assert d.kind == "car" and abs(item.speed - 30 / 3.6) < 1e-3 and a in RW.words(item) and b in RW.words(item)
    d.pieces[0].speed_keys = np.array([[1.0, 3.0]])
    s0 = float(D.curve_of(d.pieces[0]).at_to_s(np.array([1.0]))[0]) / D.curve_of(d.pieces[0]).length
    DR.write(scene, item, d)
    first = np.array(d.pieces[0].points[0])
    MR.drag_point(scene, a, 0, (-55.0, -26.0))
    d = DR.read(item)
    p = d.pieces[0]
    assert p.points[0][1] - first[1] > 1.5
    cv = D.curve_of(p)
    assert abs(float(cv.at_to_s(p.speed_keys[:, 0])[0]) / cv.length - s0) < 0.01 and p.speed_keys[0, 1] == 3.0
    MR.remove(scene, b)                                             # its last road is gone: said, the path stays
    assert b in RW.words(item) and np.allclose(DR.read(item).pieces[0].points, p.points)
    d = D.from_data(D.to_data(DR.read(item)))
    d.pieces[0].points[1] += 0.5
    DR.write(scene, item, d)
    assert RW.words(item) == ""
    MR.drag_point(scene, a, 0, (-55.0, -30.0))
    assert RW.route_of(DR.read(item)) is None and np.allclose(DR.read(item).pieces[0].points, d.pieces[0].points)


def test_a_speed_bump_lies_square_on_every_lane():
    scene = empty(128.0)
    OMR.draw(scene, "street", ((-55.0, -20.0), (55.0, 20.0)))
    obs = RW.put_bumps(scene, (0.0, 0.0))
    assert len(obs) == 2 and all(o[surroundings.PROP_TAG] == "SPEED_BUMP" for o in obs)
    bpy.context.view_layer.update()
    r = MR.roads(scene)[0]
    for o in obs:
        along = np.array(o.matrix_world.col[1][:2])
        assert abs(np.degrees(np.arctan2(along[1], along[0])) - 20.0) < 1.5
        _s, off, _a, _n = r.locate(np.array([o.matrix_world.translation.x]), np.array([o.matrix_world.translation.y]))
        assert abs(abs(off[0]) - r.width / 4) < 0.05
    with pytest.raises(ValueError, match="no road"):
        RW.put_bumps(scene, (0.0, 40.0))


def tyres_off_the_red(scene):
    """Both straights of the street drive (28 Dec 2026: the car drove on the cycle strip): no tyre on the red, picture by picture."""
    from fresing_render.blender import vehicle_ride as RD, vehicle_rig as VR
    from fresing_render.core import roads as R, vehicle_rig as V
    rig = VR.rigs(scene)[0]
    ride, sp = RD.LAST[rig.uid][1], VR.spec(rig)
    n, seen = len(ride.pitch) - ride.tail, set()
    for _i, _s, d in V.stations(sp):
        c = V.centre(d)
        xy = (ride.place[:n] @ np.array([c[0], c[1], 0.0, 1.0]))[:, :2]
        for r in MR.roads(scene):
            s, o, _a, near = r.locate(xy[:, 0], xy[:, 1])
            assert R.cycle_strips(r) == (1.75, 1.75)
            far = np.min([np.abs(s - R._pin_s(r, int(k[0]))) for k in r.nodes], axis=0) > 16.0             # beside the crossing
            o = np.abs(o[near & far & (np.abs(o) < r.half)])
            if len(o):
                seen.add(r.id)
                assert o.max() + 0.12 <= r.half - 1.75, (r.id, float(o.max()))                            # (half a tyre: 0.1 m)
    assert len(seen) == 2


@pytest.mark.parametrize("key", ["car", "truck"])
def test_the_site_every_wheel_stands_on_the_ground_as_it_is_drawn(key):
    scene, root = with_model("test_" + key)
    T.site(scene)
    x, y = (30.0, 10.0) if key == "car" else (-44.0, 34.0)
    root.location = (x, y, float(MT.current(scene).height(np.array([x]), np.array([y]))[0]) + 0.1)
    bpy.context.view_layer.update()
    for name, a in T.set_up(scene, *((root, None) if key == "car" else (None, root))).items():
        info = animation.bake(scene, a)
        assert not info["warnings"], info["warnings"]
        assert "wheels" in T.check(scene, "Test " + key, 0.02)
        if name == "street":
            tyres_off_the_red(scene)
            assert any("bends slow it down" in w for w in info["notes"])        # braking for the corner is told, no warning
        if name == "track":
            assert any("goes through water up to" in w for w in info["notes"]) and "mm of water" in T.check_ford(scene)
        n = len(bpy.data.objects)
        key_of = {k: o[VT.KEY] for k, o in VT.patches(scene).items()}
        animation.bake(scene, a)                                    # built again: nothing new, nothing written again
        assert len(bpy.data.objects) == n and VT.STATS["tiles"] == 0
        assert {k: o[VT.KEY] for k, o in VT.patches(scene).items()} == key_of
        animation.clear_keys(scene)


def test_mud_takes_a_bend_slower_than_asphalt():
    scene = empty()
    t = MT.current(scene)
    slot = {s.kind: i for i, s in enumerate(t.slots)}
    t.paint_dab(slot["mud"], 0.0, 0.0, 10.0, 1.0)
    from fresing_render.blender import ground_drag
    g = ground_drag.Ground(scene)
    x, y = np.array([0.0, 25.0]), np.zeros(2)
    got = VT.grip(g, x, y, t.height(x, y))
    assert got[0] < 0.7 * got[1] <= 1.0
    assert VT.grip(g, x, y, t.height(x, y) + 5.0).tolist() == [1.0, 1.0]        # a bridge over it is not mud


def test_a_terrain_taken_away_leaves_nothing_of_the_fine_ground():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    MT.make(scene, 64.0, 64.0, 0.5)
    MT.remove(scene)
    left = [len(getattr(bpy.data, k)) for k in ("objects", "meshes", "collections", "materials")]
    MT.make(scene, 64.0, 64.0, 0.5)
    VT.add_holes(scene, [(20.0, 20.0)], 1.0, 0.6, 0.08)
    assert VT.patches(scene)
    MT.remove(scene)
    assert [len(getattr(bpy.data, k)) for k in ("objects", "meshes", "collections", "materials")] == left


def test_speed_bumps_reach_both_motorway_carriageways():
    """The hard shoulders and median are outside the lanes (1036c)."""
    from fresing_render.core import roads as R
    scene = empty(128.0)
    OMR.draw(scene, "motorway", ((-55.0, 0.0), (55.0, 0.0)))
    road = MR.roads(scene)[0]
    bumps = RW.put_bumps(scene, (0.0, -8.0))
    bpy.context.view_layer.update()
    assert sorted(ob.matrix_world.translation.y for ob in bumps) == pytest.approx(
        sorted(R.lane_offset(road, lane) for lane in (-2, -1, 1, 2)))
