"""The detailed ocean floor (task 0805): its rules without Blender, and the made floor – the clear ways, 500 m of lay
without a jump, the same every time, off = as before."""

import json
import math

import numpy as np
import pytest

from fresing_render.core import ocean_floor as F


# ---- without Blender ------------------------------------------------------------------------------------------------


def test_the_light_goes_down_with_the_depth_red_first():
    assert F.bed_light(0.0) == pytest.approx((1, 1, 1))
    rows = [F.bed_light(d) for d in (2, 5, 15, 30, 100)]
    for a, b in zip(rows, rows[1:]):
        assert all(x >= y for x, y in zip(a, b))
    assert all(r[0] < min(r[1:]) for r in rows)
    assert F.bed_light(15, 5)[1] < F.bed_light(15, 30)[1]                # murky water: darker


def test_how_much_goes_from_nothing_to_more_than_the_floors_own():
    for f in F.FLOORS.values():
        for kind in ("pebbles", "shells", "stones", "boulders"):
            assert F.share(kind, f, 0) == 0
            assert F.share(kind, f, 0.5) == pytest.approx(min(getattr(f, kind), 0.95))
            assert F.share(kind, f, 0.5) <= F.share(kind, f, 1) <= 0.95


def test_each_plant_has_its_own_depth():
    grows = {d: [p for p in F.PLANTS if F.plant_share(p, d) > 0] for d in (6, 15, 25, 60)}
    assert grows == {6: list(F.PLANTS), 15: ["kelp", "bush", "red"], 25: ["red"], 60: []}
    assert F.plant_share("kelp", 5, 0) == 0


def test_window_holds_the_box_with_a_margin():
    box = {"origin": (3.0, -2.0), "dir": (-0.6, 0.8), "length": 40.0, "width": 20.0}
    x, y, sx, sy = F.window(box, 15.0)
    u, v = np.array((-0.6, 0.8)), np.array((-0.8, -0.6))
    for a in (0, 40):
        for b in (-10, 10):
            p = np.array((3.0, -2.0)) + a * u + b * v
            assert abs(p[0] - x) <= sx / 2 - F.margin(15) + 1e-6 and abs(p[1] - y) <= sy / 2 - F.margin(15) + 1e-6
    for view in (False, True):
        st = F.step(900.0, 400.0, view)
        assert 900 * 400 / st ** 2 <= F.MAX_POINTS[view] * 1.001


def test_ways():
    w = F.cable_way((1, 2, -15), (-2, 0, 0), 0.12, 50, 0.3)
    p = np.array(w.points)
    assert np.ptp(p[:, 0]) == pytest.approx(100) and np.ptp(p[:, 1]) == pytest.approx(2 * (0.84 + 0.3))
    assert F.inside([(1, 2), (40, 2.5)], w.points) and not F.inside([(1, 3.5)], w.points)
    a = np.linspace(0, 2 * math.pi, 40, endpoint=False)
    ring = np.column_stack([np.cos(a), np.sin(a)]) * 3
    pile = F.part_way(ring, below=10)
    assert F.inside(ring, pile.points) and 0.5 < pile.scour <= 1.0 and pile.reach > 5
    assert F.part_way(ring, below=0.0).scour == 0                        # it only stands on the bed
    moving = F.part_way(ring, 10, (1, 0, 0), 60)
    assert moving.scour == 0 and np.ptp(np.array(moving.points)[:, 0]) > 120
    bolt = F.part_way([(0.1, 0.1), (0.2, 0.1), (0.2, 0.2)], 0.0)
    assert F.merged([bolt, pile]) == [pile]
    assert len(F.merged([F.part_way(ring + (10 * i, 0), 0) for i in range(300)])) == 200


@pytest.mark.parametrize("pts", ([(1, 1)], [(1, 1), (2, 1)], [(0, 0), (1, 0), (2, 0), (3, 0)]))
def test_a_way_of_a_point_or_a_line_is_a_real_outline(pts):
    h = F.hull(pts)
    x, y = h[:, 0], h[:, 1]
    assert len(h) >= 3 and 0.5 * np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y) > 1e-5


def test_shapes_are_whole_and_the_same_every_time():
    a, b = F.shapes(), F.shapes()
    for group, bufs in a.items():
        assert len(bufs) == F.VARIANTS.get(group, len(F.LEFT))
        for m, n in zip(bufs, b[group]):
            v = m.verts()
            assert np.array_equal(v, n.verts()) and np.isfinite(v).all() and len(m.f) == len(m.m) > 5
            assert max(max(f) for f in m.f) < len(v)
            if group == "left":
                assert np.hypot(v[:, 0], v[:, 1]).max() <= F.LEFT_REACH


def test_stones_differ_and_none_like_its_neighbour():
    n = F.VARIANTS["rock"]
    assert all((3 * i + 5 * j) % n for i in (-1, 0, 1) for j in (-1, 0, 1) if (i, j) != (0, 0))
    assert all((3 * i + 5 * j) % len(F.LEFT) for i in (-1, 0, 1) for j in (-1, 0, 1) if (i, j) != (0, 0))
    assert set(F.ROCKS) == {"round", "sharp", "slab", "broken"}
    tops = []
    for i in range(n):
        v = F.stone(i).verts()
        assert np.ptp(v[:, :2], axis=0).max() == pytest.approx(1.0) and np.hypot(v[:, 0], v[:, 1]).max() < 0.7
        assert v[:, 2].min() <= -0.119                                 # its foot is in the ground
        tops.append(v[:, 2].max())
        feet = F.feet(i)
        assert len(feet) == F.FEET and all(np.linalg.norm(v - p, axis=1).min() < 0.02 for p in feet)
    assert max(tops) > 2.5 * min(tops)


def test_small_things_come_in_many_shapes():
    """Task 0805, round 3: pebbles, shells, wood and weed, worm casts and what people left, none a copy of another."""
    s = F.shapes()
    assert {k: len(s[k]) for k in ("pebble", "shell", "litter", "casts")} == {"pebble": 12, "shell": 5, "litter": 5, "casts": 2}
    assert len(s["left"]) == len(F.LEFT) == 12
    for k in ("pebble", "shell", "litter", "casts", "left"):
        size = [tuple(np.ptp(b.verts(), axis=0).round(2)) for b in s[k]]
        assert len(set(size)) == len(size), k
    assert len(ocean_floor.PEBBLE) >= 8
    flat = [np.ptp(b.verts()[:, 2]) for b in s["pebble"]]
    assert max(flat) > 3 * min(flat)
    assert F.level(0.5) == pytest.approx(0.5) and F.level(0.1) > F.level(0.3) and F.level(0.0) > 1


def test_plants_lean_with_the_current():
    for p in ("kelp", "bush", "red"):
        for b in F.shapes()[p]:
            v = b.verts()
            top = v[v[:, 2] > 0.6 * v[:, 2].max()]                       # (bushes spread all round; their tops bend over)
            assert top[:, 0].mean() > 0.03 and np.hypot(v[:, 0], v[:, 1]).max() < 1.25 and v[:, 2].min() > -0.3, p


# ---- in Blender ------------------------------------------------------------------------------------------------------

bpy = pytest.importorskip("bpy")

from test_sea_cutaway import _apply, _env, addon, scene  # noqa: E402,F401
from test_sea_view_cut import _inside, _world  # noqa: E402
from fresing_render.blender import ocean_floor, paths_sea, surroundings  # noqa: E402

BOX = {"along": 40.0, "wide": 20.0}


def _pile(sc, x, y, r=1.5, top=8.0, bottom=-30.0):
    """A round part from above the water into the bed."""
    a = np.linspace(0, 2 * math.pi, 24, endpoint=False)
    v = [(x + r * math.cos(k), y + r * math.sin(k), z) for z in (bottom, top) for k in a]
    f = [(i, (i + 1) % 24, 24 + (i + 1) % 24, 24 + i) for i in range(24)]
    me = bpy.data.meshes.new("Pile")
    me.from_pydata(v, [], f)
    ob = bpy.data.objects.new("Pile", me)
    sc.collection.objects.link(ob)
    ob.parent = bpy.data.objects["Invented vessel"]
    ob["fr_kind"], ob["fr_uid"] = "part", "pile"
    bpy.context.view_layer.update()
    return ob


@pytest.fixture()
def bed(scene, monkeypatch):                                          # noqa: F811
    """The invented vessel over a detailed floor, with the empty the ground slides with."""
    ob = bpy.data.objects.new(paths_sea.BED, None)
    scene.collection.objects.link(ob)
    monkeypatch.setattr(paths_sea, "bed", lambda *_a, **_k: ob)
    monkeypatch.setattr(paths_sea, "sea_cables", lambda *_a: [])
    monkeypatch.setattr(ocean_floor, "_cable_ways", lambda sc, length, z: [F.cable_way((-20, 1), (-1, 0), 0.12, length)])
    s = scene.fresing
    s.sea_depth, s.sea_clarity = 12.0, 10.0
    s.sea_cut_length, s.sea_cut_width = BOX["along"], BOX["wide"]
    s.sea_cutaway = True
    s.sea_floor, s.sea_floor_kind, s.sea_floor_much = True, "BOULDERS", 0.8
    _apply(scene)
    for n in [n for g in bpy.data.node_groups for n in g.nodes if n.bl_idname == "GeometryNodeIsViewport"]:
        ng = n.id_data                                                 # the tests look at what a render draws
        flag = ng.nodes.new("FunctionNodeInputBool")
        flag.boolean = False
        for to in [k.to_socket for k in n.outputs[0].links]:
            ng.links.new(flag.outputs[0], to)
    return ob


def _things():
    """{shape's kind: (n x 3 places in the world, n scales)} of all that lies on the bed."""
    bpy.context.view_layer.update()
    out = {}
    for i in bpy.context.evaluated_depsgraph_get().object_instances:
        if i.is_instance and i.object.name.startswith("FR floor"):
            m = np.array(i.matrix_world)
            out.setdefault(i.object.name.split()[2], []).append((*m[:3, 3], np.linalg.norm(m[:3, 0])))
    return {k: np.array(v) for k, v in out.items()}


def _ground():
    """{(x, y) rounded, in the seabed's coordinates: height} of the ground's points in the box, and their places."""
    ob = _env("seabed")[0]
    bpy.context.view_layer.update()
    p, _f = _world(ob)
    at = np.array(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world.translation)
    box = json.loads(surroundings.root_object()["fr_seacut_box"])
    p = p[_inside(p, box, 0.5)]
    return {(round(x, 2), round(y, 2)): z for x, y, z in (p - at).tolist()}, p


def test_ground_and_things_slide_through_without_a_jump(bed):
    a, _p = _ground()
    ta = _things()
    bed.location.x = -7.37
    b, _p = _ground()
    tb = _things()
    both = set(a) & set(b)
    assert len(both) > 0.5 * len(a) > 500                               # the same points of the ground, further aft
    assert max(abs(a[k] - b[k]) for k in both) < 0.002
    assert np.std(list(a.values())) > 0.02                              # ... which is no flat plate
    # every big stone inside the box is still there, 7.37 m further aft, as big
    box = json.loads(surroundings.root_object()["fr_seacut_box"])
    old = ta["rock"][ta["rock"][:, 3] > 0.3] - (7.37, 0, 0, 0)
    old = old[_inside(old[:, :3], box)]
    assert len(old) > 10
    for row in old:
        off = np.abs(tb["rock"] - row)                                  # (its size within 2 %: at the box's end it still grows)
        assert np.maximum(off[:, :3].max(axis=1), 0.15 * off[:, 3] / row[3]).min() < 0.003


def test_500_m_of_lay_never_repeats_and_is_the_same_twice(bed):
    seen, first = [], None
    for k in range(6):
        bed.location.x = -100.0 * k
        h, p = _ground()
        t = _things()["rock"]
        assert len(h) > 1500 and np.isfinite(p).all()                   # no hole: the ground is there all the way
        assert abs(p[:, 2] - bed.matrix_world.translation.z).max() < 60
        big = t[t[:, 3] > 0.7]
        seen.append(big[np.lexsort(big[:, :2].T)])
        first = first if first is not None else (h, t)
    for i in range(6):
        for j in range(i):                                             # another picture every 100 m
            n = min(len(seen[i]), len(seen[j]))
            near = sum(np.abs(seen[j][:, :2] - r[:2]).max(axis=1).min() < 0.05 for r in seen[i])
            assert n > 5 and near <= 1
    bed.location.x = 0.0
    h, _p = _ground()
    assert h == first[0] and np.array_equal(_things()["rock"], first[1])


def test_nothing_on_the_cables_way(bed):
    for x in (0.0, -55.5, -499.9):
        bed.location.x = x
        h, p = _ground()
        z0 = _env("seabed")[0].evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world.translation.z
        on = np.abs(p[:, 1] - 1.0) < 0.84
        assert on.sum() > 50 and np.abs(p[on, 2] - z0).max() < 1e-4      # flat where the cable lies
        for kind, t in _things().items():
            half = 0.5 * t[:, 3] if kind not in ("left", *F.PLANTS) else 0.0
            if kind in ("kelp", "bush", "red"):                          # as far as it can bend over
                half = 1.2 * t[:, 3]
            assert (np.abs(t[:, 1] - 1.0) - half > 0.84 - 0.01).all(), kind


def test_plants_stand_on_stones_in_their_depth(bed, scene):                          # noqa: F811
    s = scene.fresing
    for depth, kinds in ((6.0, set(F.PLANTS)), (45.0, set())):
        s.sea_depth = depth
        _apply(scene)
        t = _things()
        assert set(t) & set(F.PLANTS) == kinds
        for k in kinds:
            assert len({n for n in np.round(t[k][:, 3], 3)}) > 2         # not one size
            d = [(np.hypot(*(t["rock"][:, :2] - p[:2]).T) - 0.62 * t["rock"][:, 3]).min() for p in t[k]]
            assert max(d) < 0.02, k


def test_a_pile_stands_in_its_hollow_and_nothing_stands_in_it(bed, scene):          # noqa: F811
    _pile(scene, -15.0, -6.0)
    paths = paths_sea.bed()
    assert paths.animation_data is None                                # the ground stands still
    scene.fresing.sea_floor_much = 1.0
    _apply(scene)
    ways = json.loads(_env("floor_ways")[0]["fr_floor_sig"])
    assert max(w[1] for w in ways) > 0.5                               # a scour hollow
    t = _things()["rock"]
    d = np.hypot(t[:, 0] + 15, t[:, 1] + 6)
    assert (d - 0.5 * t[:, 3] > 1.5).all()


def test_the_five_floors_differ_and_nothing_much_is_bare(bed, scene):               # noqa: F811
    stones = {}
    for kind in F.FLOORS:
        scene.fresing.sea_floor_kind = kind
        _apply(scene)
        t = _things().get("rock", np.zeros((0, 4)))
        stones[kind] = int((t[:, 3] > 0.12).sum())
        assert _env("seabed")[0].data.materials[0] == ocean_floor.ground_material(kind)
    assert stones["MUD"] < stones["SAND"] < stones["ROCK"] < stones["GRAVEL"]
    scene.fresing.sea_floor_much = 0.0
    _apply(scene)
    assert not {k for k, v in _things().items() if (v[:, 3] > 0.01).any()}
    scene.fresing.sea_floor_left = True
    _apply(scene)
    assert len(_things()["left"]) > 3


def test_off_is_the_plain_sand_and_leaves_nothing_behind(bed, scene):               # noqa: F811
    s = scene.fresing
    s.sea_floor = False
    s.env_detail = "DETAILED"
    _apply(scene)
    assert not _env("floor_ways") and bpy.data.collections.get(ocean_floor.SHAPES) is None
    assert not [o for o in bpy.data.objects if o.name.startswith("FR floor")]
    ob = _env("seabed")[0]
    assert not any(m.name == ocean_floor.MOD for m in ob.modifiers) and ob.data.attributes.get("fr_plain")
    assert "bed" not in json.loads(surroundings.root_object()["fr_key"])
    assert tuple(ob[ocean_floor.LIGHT]) == pytest.approx(F.bed_light(12, 10))      # but it no longer glows


@pytest.mark.parametrize("detail", ("SIMPLE", "DETAILED"))
def test_the_ground_cut_meets_the_floor(bed, scene, detail):                        # noqa: F811
    s = scene.fresing
    s.sea_state = "ROUGH"                                              # (the water's lower edge stays in waves)
    s.env_detail, s.sea_cut_ground, s.sea_floor_kind = detail, True, "ROCK"
    _apply(scene)
    box = json.loads(surroundings.root_object()["fr_seacut_box"])
    deps = bpy.context.evaluated_depsgraph_get()
    z0 = float(_env("seabed")[0].evaluated_get(deps).matrix_world.translation.z)
    from mathutils.bvhtree import BVHTree
    from fresing_render.blender import sea_view_cut
    _env("seabed")[0].modifiers[sea_view_cut.MOD].show_viewport = False              # (the 3D view's hole)
    bpy.context.view_layer.update()
    p, f = _world(_env("seabed")[0])
    ground = BVHTree.FromPolygons(p.tolist(), [x.tolist() for x in f])
    for role in ("soil", "sea_cut"):
        q, _f = _world(_env(role)[0])
        edge = q[(np.abs(q[:, 2] - z0) < 1.6) & ~_inside(q, box, 0.05) & _inside(q, box, -0.05)]
        assert len(edge) > 100, role
        gap = np.array([z - ground.ray_cast((x, y, z0 + 5.0), (0, 0, -1))[0].z for x, y, z in edge])
        assert np.abs(gap).max() < 0.12, role
        assert np.ptp(edge[:, 2]) > 0.2                                              # it follows, it is no straight line


def test_the_stones_stay_when_everything_is_made_again(bed, scene):                  # noqa: F811
    n = len(_things()["rock"])
    surroundings.root_object()["fr_key"] = ""                           # (another background and back, a model update)
    _apply(scene)
    assert len(_things()["rock"]) == n > 50
    scene.fresing.background = "COLOR"
    _apply(scene)
    assert not [o for o in bpy.data.objects if o.name.startswith("FR floor")]


def test_a_saved_floor_changes_without_a_second_set_of_shapes(bed, scene, tmp_path):                 # noqa: F811
    def shapes():
        return sorted(o.name for o in bpy.data.objects if o.name.startswith("FR floor"))
    n = len(shapes())
    path = str(tmp_path / "floor.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    assert len(shapes()) == n > 10
    sc.fresing.sea_floor_kind = "SAND"
    _apply(sc)
    assert len(shapes()) == n and not [x for x in shapes() if x[-4] == "."]
    sc.fresing.sea_floor = False
    _apply(sc)
    assert not shapes() and not [c for c in bpy.data.collections if c.name.startswith(ocean_floor.SHAPES)]


def test_another_wave_height_leaves_the_floor_as_it_is(bed, scene):                 # noqa: F811
    s = scene.fresing
    s.sea.type = "NORTH_SEA"
    _apply(scene)
    ob, n = _env("stones")[0], surroundings.STATS["in place"]
    s.sea.hs = s.sea.hs * 1.3
    _apply(scene)
    assert surroundings.STATS["in place"] > n and _env("stones")[0] == ob and len(_things()["rock"]) > 50


def test_a_new_cable_clears_its_way_without_a_new_sea(bed, scene, monkeypatch):      # noqa: F811
    ob = _env("seabed")[0]
    monkeypatch.setattr(ocean_floor, "_cable_ways", lambda sc, length, z: [F.cable_way((-20, -5), (-1, 0), 0.3, length)])
    assert ocean_floor.refresh_ways(scene) and not ocean_floor.refresh_ways(scene)
    assert _env("seabed")[0] == ob
    t = _things()["rock"]
    assert (np.abs(t[:, 1] + 5.0) - 0.5 * t[:, 3] > 1.05 - 0.01).all()


def test_a_new_project_has_it_and_an_opened_one_keeps_its_plain_sand(tmp_path):
    from fresing_render.blender import sea_settings
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene.fresing
    assert not s.sea_floor                                             # what an older project's file reads as
    old = sea_settings._in_background
    try:
        sea_settings._in_background = lambda: False
        assert sea_settings.new_project() == 1 and s.sea_floor
        s.sea_floor = False
        bpy.context.scene["fr_format"] = 1
        assert sea_settings.new_project() == 0 and not s.sea_floor
    finally:
        sea_settings._in_background = old


def _counted(places, size=5.0, half=10.0):
    """How many lie in each ``size`` m square of the 20 x 20 m round the box's middle."""
    mid = np.median(places[:, :2], axis=0)
    q = np.floor((places[:, :2] - mid + half) / size).astype(int)
    n = int(2 * half / size)
    q = q[((q >= 0) & (q < n)).all(1)]
    return np.bincount(q[:, 0] * n + q[:, 1], minlength=n * n)


def _shaped(kinds):
    """(name of the shape, x, y, size) of every thing of these kinds."""
    bpy.context.view_layer.update()
    out = []
    for i in bpy.context.evaluated_depsgraph_get().object_instances:
        if i.is_instance and i.object.name.startswith("FR floor") and i.object.name.split()[2] in kinds:
            m = np.array(i.matrix_world)
            out.append((i.object.name, m[0, 3], m[1, 3], np.linalg.norm(m[:3, 0])))
    return out


def test_no_place_looks_like_the_next(bed, scene):                                  # noqa: F811
    """Task 0805, round 3 (the owner: "more varied"): neighbours differ, and the squares of 5 m differ – in what lies there and in
    the ground. Round 2: the number per square spread by 0.18, one colour everywhere."""
    scene.fresing.sea_floor_kind, scene.fresing.sea_floor_much = "GRAVEL", 0.5
    _apply(scene)
    things = _shaped(("rock", "pebble"))
    if len(things) < 300:                    # (small ones are made near the camera only)
        pytest.fail(f"only {len(things)} stones")
    xy = np.array([t[1:3] for t in things])
    alike = total = 0
    for i, t in enumerate(things[:1500]):
        d = np.hypot(*(xy - xy[i]).T)
        d[i] = 1e9
        for j in np.argsort(d)[:4]:
            total += 1
            alike += t[0] == things[j][0] and abs(np.log(max(t[3], 1e-6) / max(things[j][3], 1e-6))) < 0.15
    assert alike / total < 0.03
    n = _counted(xy)
    assert n.std() / n.mean() > 0.27, n
    # the ground: at least three kinds of it in the box, and none everywhere
    me = _env("seabed")[0].evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    share = []
    for a in (ocean_floor.PLACE, ocean_floor.MORE):
        v = np.empty(len(me.vertices) * 3, np.float32)
        me.attributes[a].data.foreach_get("vector", v)
        share += list(v.reshape(-1, 3).mean(0))[:3 if a == ocean_floor.PLACE else 1]
    assert sum(x > 0.02 for x in share) >= 3 and max(share) < 0.6, share


def test_how_much_lies_there_is_like_a_real_site(bed, scene):                       # noqa: F811
    """Round 4 (the owner: the amounts "more realistic"): surveys call 40 boulders on a hectare a boulder field; most things are
    small; some stones carry a stand of plants, others none; on the rock floor plants hold on to the rock itself."""
    s = scene.fresing
    s.sea_floor_much, hectare = 0.5, {}
    for kind in ("SAND", "GRAVEL", "BOULDERS", "ROCK"):
        s.sea_floor_kind = kind
        _apply(scene)
        t = _things()
        big = t["rock"][t["rock"][:, 3] > 0.5]
        lo, hi = t["rock"][:, :2].min(0), t["rock"][:, :2].max(0)
        hectare[kind] = len(big) / np.prod(hi - lo) * 1e4
        if kind == "BOULDERS":
            assert np.median(t["rock"][:, 3]) < 0.3
            tall = np.concatenate([t[p] for p in ("kelp", "bush") if p in t])
            on = [int((np.hypot(*(tall[:, :2] - r[:2]).T) < 0.62 * r[3]).sum()) for r in big]
            assert max(on) >= 8 and np.mean(np.array(on) <= 1) > 0.25, on
        if kind == "ROCK":
            tall = np.concatenate([t[p] for p in ("kelp", "bush") if p in t])
            free = [(np.hypot(*(t["rock"][:, :2] - p[:2]).T) - 0.62 * t["rock"][:, 3]).min() > 0.1 for p in tall]
            assert sum(free) > 10
    print(hectare)
    assert hectare["SAND"] < 30 < hectare["GRAVEL"] < 120 < hectare["BOULDERS"] < 900, hectare


def test_shuffle_lays_the_same_floor_out_in_another_way(bed, scene):                # noqa: F811
    a = _things()
    scene.fresing.sea_floor_shuffle = 5
    _apply(scene)
    b = _things()
    scene.fresing.sea_floor_shuffle = 0
    _apply(scene)
    c = _things()

    def places(t):
        return {(round(x, 2), round(y, 2)) for x, y in t["rock"][:, :2].tolist()}
    assert len(places(a) & places(b)) < 0.05 * len(places(a)) and places(a) == places(c)
    assert 0.5 < len(b["rock"]) / len(a["rock"]) < 2.0


def test_what_people_left_never_lies_on_top_of_each_other(bed, scene):              # noqa: F811
    scene.fresing.sea_floor_left = True
    _apply(scene)
    xy = _things()["left"][:, :2]
    d = np.hypot(*(xy[:, None] - xy[None]).transpose(2, 0, 1)) + 1e9 * np.eye(len(xy))
    assert len(xy) > 5 and d.min() > 3.4


def test_the_shapes_are_not_saved_but_there_again(bed, scene, tmp_path):            # noqa: F811
    """Their points are left out of the file (1.3 MB) and written again after the save and at opening."""
    def points():
        return {m.name: len(m.vertices) for m in bpy.data.meshes if "fr_floor_shape" in m}
    before = points()
    assert before and all(before[k] > 0 for k in before if "feet" not in k)
    path = str(tmp_path / "floor.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path, copy=True)
    assert points() == before
    with bpy.data.libraries.load(path, link=True) as (src, dst):
        dst.meshes = [m for m in src.meshes if m in before]
    linked = [m for m in dst.meshes if m is not None]
    assert linked and not any(len(m.vertices) for m in linked)
    bpy.data.libraries.remove(linked[0].library)
    bpy.ops.wm.open_mainfile(filepath=path)
    assert points() == before


def test_a_new_project_does_not_work_out_the_world(monkeypatch):
    """Its floor was switched on with the click's update: 0.6 s of sky at every new project (found by lessoni)."""
    from fresing_render.blender import sea_settings, world
    calls = []
    monkeypatch.setattr(world, "apply", lambda *a, **k: calls.append(a))
    bpy.ops.wm.read_homefile(use_empty=False)
    monkeypatch.setattr(sea_settings, "_in_background", lambda: False)               # (as in the app's window)
    s = bpy.context.scene.fresing
    live = s.live_update
    calls.clear()
    assert sea_settings.new_project() >= 1
    assert s.sea_floor and s.live_update == live and not calls
