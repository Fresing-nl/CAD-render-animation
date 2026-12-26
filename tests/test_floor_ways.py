"""The ocean floor makes room again (task 0866c, review 0865a findings 4 and 5): a part put down, moved or taken away, a part
that goes over the bed in the film, the cable as Build laid it on a moving ship."""

import json
import math
import tempfile

import numpy as np
import pytest

from fresing_render.core import ocean_floor as F


def _square(x, y, r=1.0):
    return np.array([(x - r, y - r), (x + r, y - r), (x + r, y + r), (x - r, y + r)], float)


def _covered(p, ways):
    return any(F.inside([p], w) for w in ways)


# ---- without Blender ------------------------------------------------------------------------------------------------


def test_a_quick_outline_is_the_true_one():
    p = np.random.default_rng(3).normal(size=(5000, 2)) * (8.0, 3.0)
    full, quick = F.hull(p), F.outline(p)
    assert F.inside(quick, full) and F.inside(full, F.grown(quick, F.PART_WAY)) and len(quick) <= 64


def test_a_way_covers_all_a_part_passes_and_little_more():
    straight = F.swept([_square(x, 0.0) for x in np.linspace(0, 30, 40)])
    assert len(straight) == 1 and F.area(straight[0]) == pytest.approx(2 * 32)
    a = np.linspace(0, math.pi, 60)
    bend = np.column_stack([15 * np.cos(a), 15 * np.sin(a)])
    ways = F.swept([_square(*p) for p in bend])
    assert 1 < len(ways) < 30
    for p, q in zip(bend, bend[1:]):
        for t in (0.0, 0.5):
            m = p + (q - p) * t
            assert all(_covered(m + d, ways) for d in ((0.95, 0.95), (-0.95, 0.95), (0.95, -0.95), (-0.95, -0.95)))
    assert not _covered((0.0, 5.0), ways)                             # the middle of the bend keeps its stones


def test_no_way_is_dropped_past_the_limit():
    rng = np.random.default_rng(1)
    ways = [F.Way(tuple(map(tuple, _square(*rng.uniform(-40, 40, 2), rng.uniform(0.05, 0.6))))) for _ in range(300)]
    got = F.merged(ways, 40)
    assert len(got) <= 40
    for w in ways:
        assert any(F.inside(np.array(w.points) * 0.999 + np.mean(w.points, 0) * 0.001, o.points) for o in got)
    assert F.merged([]) == []


# ---- in Blender ------------------------------------------------------------------------------------------------------

bpy = pytest.importorskip("bpy")

from mathutils import Matrix, Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

from test_ocean_floor import _pile  # noqa: E402
from test_sea_cutaway import _apply, _env, addon, scene  # noqa: E402,F401
from fresing_render.blender import animation, build, floor_ways, joints, ocean_floor, place, surroundings, vessel_motion  # noqa: E402


def _render_flags():
    """The tests look at what a render draws, not at the 3D view's lighter floor."""
    for g in bpy.data.node_groups:
        for n in [n for n in g.nodes if n.bl_idname == "GeometryNodeIsViewport"]:
            f = g.nodes.new("FunctionNodeInputBool")
            f.boolean = False
            for to in [k.to_socket for k in n.outputs[0].links]:
                g.links.new(f.outputs[0], to)


@pytest.fixture()
def bed(scene):                                                       # noqa: F811
    floor_ways.forget()
    s = scene.fresing
    s.sea_depth, s.sea_clarity, s.sea_cutaway = 7.0, 10.0, True
    s.sea_cut_length, s.sea_cut_width = 40.0, 20.0
    s.sea_floor, s.sea_floor_kind, s.sea_floor_much, s.sea_floor_left = True, "BOULDERS", 1.0, True
    _apply(scene)
    _render_flags()
    return scene


def _stands():
    """[(name of the shape, 4 x 4)] of what is big enough to see stand in a part."""
    bpy.context.view_layer.update()
    return [(i.object.name, np.array(i.matrix_world)) for i in bpy.context.evaluated_depsgraph_get().object_instances
            if i.is_instance and i.object.name.startswith("FR floor") and i.object.name.split()[2] in
            ("rock", "kelp", "bush", "red", "turf", "left")]


def _tree(co, faces):
    return BVHTree.FromPolygons(np.asarray(co).tolist(), faces)


def _in(ob, things, shapes={}) -> int:                                # noqa: B006 - kept over the calls on purpose
    """How many things go through this part."""
    m = np.array(ob.matrix_world)
    v = np.array([p.co for p in ob.data.vertices]) @ m[:3, :3].T + m[:3, 3]
    tree, lo, hi, n = _tree(v, [p.vertices[:] for p in ob.data.polygons]), v.min(0), v.max(0), 0
    for name, w in things:
        if np.any(w[:2, 3] < lo[:2] - 3) or np.any(w[:2, 3] > hi[:2] + 3):
            continue
        me = bpy.data.objects[name].data
        if name not in shapes:
            shapes[name] = np.array([p.co for p in me.vertices]), [p.vertices[:] for p in me.polygons]
        co = shapes[name][0] @ w[:3, :3].T + w[:3, 3]
        n += bool(tree.overlap(_tree(co, shapes[name][1])))
    return n


def _keys(things):
    return {(n, *np.round(m[:3, 3], 3)) for n, m in things}


def _block(sc, x, y, name="Block", size=(2.0, 1.2, 0.9), over=0.0):
    """A box on the seabed; a part of the invented vessel."""
    z = surroundings.seabed_z(sc) + over
    a, b, c = size
    v = [(i * a / 2, j * b / 2, k * c) for k in (0, 1) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    ob.parent = bpy.data.objects["Invented vessel"]
    ob[build.PROP_KIND], ob[build.PROP_UID], ob[build.PROP_NAME] = "part", name, name
    ob.matrix_world = Matrix.Translation((x, y, z))
    bpy.context.view_layer.update()
    for key in (build.PROP_CAD_BASIS, build.PROP_REST_BASIS):
        build.set_mat(ob, key, ob.matrix_basis)
    return ob


def _middle():
    return np.array(bpy.data.objects[ocean_floor.WAYS]["fr_floor_centre"])[:2]


def test_a_part_put_down_clears_its_place_and_gives_it_back(bed):
    x, y = _middle()
    before = _stands()
    ob = _block(bed, x, y, size=(6.0, 4.0, 0.9))
    assert _in(ob, before) > 3                                        # (the fault: it stood among them)
    place.move(bed, [ob], Matrix.Translation((1.0, 0.5, 0.0)))
    there = _stands()
    assert _in(ob, there) == 0 and len(there) < len(before)
    # what lies away from it did not change at all
    far = {k for k in _keys(before) if max(abs(k[1] - x - 1), abs(k[2] - y - 0.5)) > 9.0}
    assert len(far) > 300 and far <= _keys(there)
    place.move(bed, [ob], Matrix.Translation((9.0, -4.0, 0.0)))
    assert _in(ob, _stands()) == 0
    place.move(bed, [ob], Matrix.Translation((0.0, 0.0, 60.0)))       # taken away: the same stones are back
    assert _keys(_stands()) == _keys(before)


def test_a_part_that_hangs_low_has_no_boulder_in_it(bed):
    x, y = _middle()
    before, n = _stands(), 0
    for k in range(6):
        ob = _block(bed, x - 8 + 3 * k, y - 4 + 1.5 * k, name=f"Low {k}", size=(2.5, 1.4, 0.5), over=0.45)
        n += _in(ob, before)
    assert n > 0
    floor_ways.touch(bed)
    things = _stands()
    assert all(_in(bpy.data.objects[f"Low {k}"], things) == 0 for k in range(6))


@pytest.mark.parametrize("kind,depth", [("SAND", 6), ("GRAVEL", 6), ("BOULDERS", 6), ("MUD", 6), ("ROCK", 6), ("BOULDERS", 25)])
def test_nothing_is_taller_than_said(bed, kind, depth):
    s = bed.fresing
    s.sea_floor_kind, s.sea_depth = kind, depth
    _apply(bed)
    _render_flags()
    top, z = 0.0, surroundings.seabed_z(bed)
    corners = {}
    for name, m in _stands():
        if name not in corners:
            corners[name] = np.array([p.co for p in bpy.data.objects[name].data.vertices])
        if len(corners[name]):
            top = max(top, float((corners[name] @ m[2, :3]).max() + m[2, 3] - z))
    say = F.tallest(F.FLOORS[kind], depth, 1.0, True)
    assert top <= say + 0.02 and say < top + 1.0, (top, say)


def test_the_answer_is_kept_until_something_near_the_bed_moves(bed, monkeypatch):
    x, y = _middle()
    ob = _block(bed, x, y)
    high = _block(bed, x, y, name="High", over=30.0)
    looked = []
    real = floor_ways._standing
    monkeypatch.setattr(floor_ways, "_standing", lambda *a: looked.append(1) or real(*a))
    assert ocean_floor.refresh_ways(bed) and len(looked) >= 1
    looked.clear()
    place.move(bed, [high], Matrix.Translation((5.0, 0.0, 0.0)))
    assert not looked and not ocean_floor.refresh_ways(bed)
    place.move(bed, [ob], Matrix.Translation((5.0, 0.0, 0.0)))
    assert looked


def test_a_pile_keeps_its_hollow(bed):
    x, y = _middle()
    _pile(bed, x, y)
    floor_ways.touch(bed)
    got = json.loads(bpy.data.objects[ocean_floor.WAYS]["fr_floor_parts"])
    assert any(scour > 0.5 for _p, scour, _r in got)


def _film(sc, ob, way, seconds=4.0):
    joints.create(sc, "SLIDE", [ob], ob.matrix_world.translation, Vector((1, 0, 0)), name="Plough")
    bpy.ops.fresing.anim_add()
    a = animation.active(sc)
    b = a.blocks.add()
    b.kind, b.joint, b.start, b.duration = "JOINT", "Plough", 0.0, seconds
    b.use_from, b.to_dist = True, way
    animation.bake(sc, a)


def test_a_part_that_goes_over_the_bed_in_the_film_has_its_whole_way(bed):
    x, y = _middle()
    ob = _block(bed, x - 8.0, y)
    before = _stands()
    _film(bed, ob, 14.0)
    first, hit = _keys(_stands()), 0
    for f in np.linspace(bed.frame_start, bed.frame_end, 9).astype(int):
        bed.frame_set(int(f))
        things = _stands()
        assert _keys(things) == first                                 # nothing comes or goes while it plays
        assert _in(ob, things) == 0, f
        hit += _in(ob, before)
        ocean_floor.refresh_ways(bed)                                 # (what a render at this frame asks)
        assert _keys(_stands()) == first
    assert hit > 5 and ob.matrix_world.translation.x == pytest.approx(x + 6.0, abs=0.01)
    ways = [np.array(p) for p, _s, _r in json.loads(bpy.data.objects[ocean_floor.WAYS]["fr_floor_parts"])]
    assert len(ways) == 1 and np.ptp(ways[0], axis=0) == pytest.approx((16.5, 1.7), abs=0.15)
    # another floor while it is built: its way is free there too
    bed.fresing.sea_floor_shuffle = 5
    _apply(bed)
    _render_flags()
    bed.frame_set((bed.frame_start + bed.frame_end) // 2)
    assert _in(ob, _stands()) == 0
    # Stop: the stones along the way are back
    bed.fresing.sea_floor_shuffle = 0
    _apply(bed)
    _render_flags()
    animation.clear_keys(bed)
    joints.set_value(bed.fresing.joints["Plough"], 0.0)
    bpy.context.view_layer.update()
    ocean_floor.refresh_ways(bed)
    after = _stands()
    assert _in(ob, after) == 0 and len(first) < len(after) < len(before)


def test_a_short_dip_to_the_bed_in_a_long_film_is_seen(bed):
    x, y = _middle()
    ob = _block(bed, x, y, over=9.0)
    joints.create(bed, "SLIDE", [ob], ob.matrix_world.translation, Vector((0, 0, 1)), name="Dip")
    bpy.ops.fresing.anim_add()
    a = animation.active(bed)
    for start, to in ((30.7, -9.0), (31.3, 0.0), (130.0, 0.5)):
        b = a.blocks.add()
        b.kind, b.joint, b.start, b.duration, b.use_from, b.to_dist = "JOINT", "Dip", start, 0.5, True, to
    animation.bake(bed, a)
    assert (bed.frame_end - bed.frame_start) / floor_ways.COARSE > 40
    bed.frame_set(int(31.25 * bed.render.fps) + 1)
    assert ob.matrix_world.translation.z == pytest.approx(surroundings.seabed_z(bed), abs=0.01) and _in(ob, _stands()) == 0


def test_a_part_hidden_in_the_view_and_a_moving_ship_are_read_right(bed):
    bed.fresing.vessel.enabled = True                                 # the ship rides the waves: the part's own place counts
    bpy.context.view_layer.update()
    x, y = _middle()
    with vessel_motion.at_rest(bed):
        ob = _block(bed, x, y)
    got = []
    for f in (1, 40, 75):
        bed.frame_set(f)
        got.append(np.array(ob.matrix_world))
        ocean_floor.refresh_ways(bed)
        p = np.array(json.loads(bpy.data.objects[ocean_floor.WAYS]["fr_floor_parts"])[0][0])
        assert (p.min(0) + p.max(0)) / 2 == pytest.approx((x, y), abs=5e-3)
    assert np.abs(got[1] - got[2]).max() > 0.01                       # (she does move)
    ob.hide_viewport = True                                           # out of the view, still in a render
    ocean_floor.refresh_ways(bed)
    assert bpy.data.objects[ocean_floor.WAYS]["fr_floor_parts"] != "[]"
    ob.hide_render = True
    ocean_floor.refresh_ways(bed)
    assert bpy.data.objects[ocean_floor.WAYS]["fr_floor_parts"] == "[]"


def test_an_opened_film_keeps_the_ways_it_was_saved_with(bed, tmp_path):
    x, y = _middle()
    _film(bed, _block(bed, x - 8.0, y), 14.0)
    was = bpy.data.objects[ocean_floor.WAYS]["fr_floor_parts"]
    path = str(tmp_path / "film.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    assert floor_ways._film(sc) is None and not ocean_floor.refresh_ways(sc)
    sc.fresing.sea_floor_shuffle = 2                                  # made again: the film is read then
    _apply(sc)
    now = bpy.data.objects[ocean_floor.WAYS]["fr_floor_parts"]
    assert np.allclose(json.loads(now)[0][0], json.loads(was)[0][0], atol=0.01)


def test_the_cables_way_fits_a_ship_that_moves():
    """Finding 5: 2.12 m wide with the ship moving while the laid cable strayed 2.05 m from its middle."""
    import second_end_job as J
    from fresing_render.blender import paths
    floor_ways.forget()
    sc = J.start(tempfile.mkdtemp())
    made = J.line(sc, depth=20.0)
    J.fasten(sc, made)
    bpy.ops.fresing.anim_add()
    J.animate(sc, made)
    s = sc.fresing
    s.background, s.sea_depth, s.sea_cutaway = "SEA", 20.0, True
    s.sea_floor, s.sea_floor_kind, s.vessel.enabled = True, "BOULDERS", True
    bpy.context.view_layer.update()
    J.build(sc, made)
    it = J.cable(sc, made)
    ways = [w[0] for w in json.loads(bpy.data.objects[ocean_floor.WAYS]["fr_floor_sig"])]
    z = surroundings.seabed_z(sc)
    for f in np.linspace(sc.frame_start, sc.frame_end, 12).astype(int):
        sc.frame_set(int(f))
        line = np.array(paths.shape_now(sc, it), float)
        low = line[line[:, 2] < z + 0.7]
        side = 0.5 * float(it.diameter) + 0.5                         # the cable and half a metre beside it
        for d in ((0, side), (0, -side), (side, 0), (-side, 0)):
            assert all(_covered(p, ways) for p in low[::7, :2] + d if abs(p[0]) < 60), f
