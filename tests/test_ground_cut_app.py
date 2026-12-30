"""Task 0869b: the look into the ground in the app (``blender/ground_cut.py`` …) on the invented cable trencher."""

import importlib.util
import math
import os
import sys

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
import fresing_render  # noqa: E402
from fresing_render.blender import (animation, ground_cut as C, ground_cut_draw as D, ground_cut_example as X,  # noqa: E402
                                    maker_terrain, ops_ground_cut, ops_soil, soil, surroundings, world)

MODEL = os.path.join(HERE, "data", X.MODEL)
named = X.named


@pytest.fixture(scope="module", autouse=True)
def registered():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture
def sc(tmp_path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path)
    assert bpy.ops.fresing.import_step(filepath=MODEL, quality="draft") == {"FINISHED"}
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    cam.location, sc.camera = (-2.0, -10.0, 5.0), cam
    bpy.context.view_layer.update()
    return sc


def numbers(sc) -> dict:
    me = C.part(sc, C.LINE).evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    return dict(zip(D.NUMS, (a.value for a in me.attributes["gc_num"].data)))


def drawn(ob) -> dict:
    """What a surface looks like now: its points in the world, along / beside the line, which are cut face."""
    me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    n = len(me.vertices)
    co = np.empty(n * 3, np.float32)
    me.vertices.foreach_get("co", co)
    M = np.array(ob.matrix_world)
    out = {"p": co.reshape(-1, 3).astype(float) @ M[:3, :3].T + M[:3, 3], "faces": len(me.polygons),
           "f": [list(f.vertices) for f in me.polygons]}
    if "gc_top" in me.attributes:
        t = np.empty(n, np.float32)
        me.attributes["gc_top"].data.foreach_get("value", t)
        face = [f.vertices[:] for f in me.polygons if f.material_index == len(me.materials) - 1]
        k = np.zeros(n, bool)                                                     # the points of the cut face
        k[[v for f in face for v in f]] = True
        out["top"], out["face"] = t, k
    return out


def film(sc, seconds=2.0):
    a = X.add_animation(sc, seconds)
    got = animation.bake(sc, a)
    soil.prepare(sc)
    return got["warnings"]


def inside(sc, p, spare=0.0):
    """Which world points lie in the opening now."""
    q = C._PLANS[sc.session_uid].line.to_su(p[:, :2])
    n = numbers(sc)
    return (q[:, 0] > n["s0"] + spare) & (q[:, 0] < n["s1"] - spare) & (q[:, 1] > n["back"] + spare) & (q[:, 1] < n["front"] - spare)


def flat_faces_inside(sc, ob, spare=0.03) -> int:
    d = drawn(ob)
    mid = np.array([d["p"][f].mean(0) for f in d["f"]])
    tall = np.array([np.ptp(d["p"][f][:, 2]) for f in d["f"]])
    return int((inside(sc, mid, spare) & (tall < 0.3)).sum())


def doubled(sc, ob, most=0.02) -> float:
    """Metres of the back edge where more than one wall of this surface stands (they show darker in water)."""
    me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    p, back, runs = C._PLANS[sc.session_uid], numbers(sc)["back"], []
    d = drawn(ob)
    for f in me.polygons:
        if f.material_index != len(me.materials) - 1 or "face" not in d:
            continue
        su = p.line.to_su(d["p"][list(f.vertices)][:, :2])
        if np.abs(su[:, 1] - back).max() < most:
            runs.append((su[:, 0].min(), su[:, 0].max()))
    runs.sort()
    end, twice = -1e9, 0.0
    for a, b in runs:
        twice += max(0.0, min(b, end) - a)
        end = max(end, b)
    return float(twice)


def test_on_a_terrain_with_the_film(sc):
    X.add_joints(sc)
    X.make_ground(sc, lambda: maker_terrain.set_up_test(sc))
    X.set_up(sc)
    assert film(sc) == []
    p = C._PLANS[sc.session_uid]
    assert p.kind == "TERRAIN" and p.deep == pytest.approx(-X.FOOT, abs=0.05)
    assert {"CHAIN", "CABLE 1", "CABLE GUIDE"} <= {q[3] for q in p.found}
    sc.frame_set(1)
    n = numbers(sc)
    assert n["s1"] - n["s0"] < 0.01                                            # shut at the start of the film …
    sc.frame_set(48)
    n = numbers(sc)
    assert n["s1"] - n["s0"] == pytest.approx(11.0, abs=0.01)                    # … and open at its end
    tiles = [ob for ob in maker_terrain.tiles(sc) if ob.modifiers.get(D.MOD)]
    assert tiles and sum(flat_faces_inside(sc, ob) for ob in tiles) == 0
    assert all(ob.modifiers[-1].name == D.MOD for ob in tiles)
    # the face stands behind the chain, the guide and every cable
    d = np.concatenate([q["p"][q["face"]] for q in map(drawn, tiles) if "top" in q])
    u = p.line.to_su(d[:, :2])[:, 1]
    assert u.min() >= n["back"] - 1e-3 and n["back"] < min(q[0] for q in p.found) - 0.05
    # it reaches down to the opening's bottom
    assert d[:, 2].min() == pytest.approx(-C.pit(sc, p), abs=0.05)


def test_it_goes_along_with_the_machine_and_shuts(sc):
    X.add_joints(sc)
    world.apply(sc, sc.fresing)
    X.set_up(sc)
    film(sc)
    sc.frame_set(30)
    a = numbers(sc)
    sc.frame_set(50)
    b = numbers(sc)
    x = named(sc, "TRENCHER.ASM").matrix_world.translation.x
    sc.frame_set(30)
    assert b["s0"] - a["s0"] == pytest.approx(x - named(sc, "TRENCHER.ASM").matrix_world.translation.x, abs=0.01)
    s = C.settings(sc)
    s.on = False
    assert C.home(sc, new=False) is None
    assert not any(ob.modifiers.get(D.MOD) for ob in sc.objects)
    assert named(sc, "CHAIN") == s.digger                                      # the choices stay
    s.on = True
    assert C.part(sc, C.LINE, new=False) is not None


def test_a_big_floor_is_cut_exactly(sc):
    """A floor of one face: what is gone is exactly the opening."""
    X.add_joints(sc)
    world.apply(sc, sc.fresing)
    X.set_up(sc)
    said = film(sc)
    assert len(said) == 1 and "The floor lies at the machine's lowest point" in said[0]      # (nothing is dug there: it says so)
    sc.frame_set(50)
    n = numbers(sc)
    for ob in soil_draw_floors(sc):
        me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
        k = ob.matrix_world.to_scale()
        flat = sum(f.area for f in me.polygons if abs(f.normal.z) > 0.9) * k.x * k.y
        whole = sum(f.area for f in ob.data.polygons) * k.x * k.y
        assert whole - flat == pytest.approx((n["s1"] - n["s0"]) * (n["front"] - n["back"]), rel=0.01)


def soil_draw_floors(sc):
    from fresing_render.blender import soil_draw
    obs = [ob for ob in soil_draw._floors(sc) if ob.modifiers.get(D.MOD) and len(ob.data.polygons) < 50]
    assert obs
    return obs


def test_live_ground_without_a_gap(sc):
    """The live tiles are cut along the same edge: their pieces of the face meet, also where a tile ends near a corner (the
    first version pulled a tile's border into the corner)."""
    X.add_joints(sc)
    ops_soil.tick(sc, [named(sc, "TRACK L"), named(sc, "TRACK R")], press=True)
    ops_soil.tick(sc, [named(sc, "CHAIN")])
    X.set_up(sc)
    film(sc)
    line = C._PLANS[sc.session_uid].line
    for f in (30, 41, 50):
        sc.frame_set(f)
        n = numbers(sc)
        tops = []
        for ob, how in C.surfaces(sc):
            if not isinstance(ob.get(C.soil_draw.TAG), int) or ob.modifiers.get(D.MOD) is None:
                continue
            assert ob.modifiers[-1].name == D.MOD
            d = drawn(ob)
            if "top" not in d:
                continue
            k = d["face"] & (np.abs(d["p"][:, 2] - d["top"]) < 1e-5)
            q = line.to_su(d["p"][k][:, :2])
            row = np.sort(np.unique(q[np.abs(q[:, 1] - n["back"]) < 1e-3][:, 0].round(3)))
            if len(row) > 1:
                tops.append(row)
                assert np.diff(row).max() < 0.12, (ob.name, f)
        assert len(tops) > 2
        tops.sort(key=lambda r: r[0])
        for a, b in zip(tops, tops[1:]):
            assert b[0] - a[-1] < 0.06, f


@pytest.mark.parametrize("floor", ("terrain", "ocean floor"))
def test_what_lies_loose_goes_with_the_ground(sc, floor):
    """Task 0861c: the crumbs of the live ground, and the shells and stones of the detailed ocean floor, do not hang in the
    air over the opening."""
    if floor == "ocean floor":
        fs = sc.fresing
        fs.background, fs.sea_depth, fs.sea_cutaway = "SEA", 9.0, True
        fs.sea_floor, fs.sea_floor_kind, fs.sea_floor_much = True, "GRAVEL", 0.8
        for _ in range(2):
            world.apply(sc, fs)
            bpy.context.view_layer.update()
            fs.water_level += 9.0 - surroundings.waterline(sc)
        world.apply(sc, fs)
    X.add_joints(sc)
    ops_soil.tick(sc, [named(sc, "TRACK L"), named(sc, "TRACK R")], press=True)
    ops_soil.tick(sc, [named(sc, "CHAIN")])
    X.set_up(sc)
    film(sc)
    sc.frame_set(50)
    n, line = numbers(sc), C._PLANS[sc.session_uid].line
    loose = [ob for ob, how in C.surfaces(sc) if how == "PIECES"]
    loose = [ob for ob in loose if len(ob.modifiers)]                 # (no ocean floor: its finds are an empty object)
    assert loose and all(ob.modifiers[-1].name == D.MOD for ob in loose), [(ob.name, [m.name for m in ob.modifiers]) for ob in loose]
    for g in [n for g in bpy.data.node_groups for n in g.nodes if n.bl_idname == "GeometryNodeIsViewport"]:
        flag = g.id_data.nodes.new("FunctionNodeInputBool")           # (the floor's trees draw what a render sees)
        flag.boolean = False
        for to in [k.to_socket for k in g.outputs[0].links]:
            g.id_data.links.new(flag.outputs[0], to)
    was = [ob.hide_viewport for ob in loose]
    for ob in loose:
        ob.hide_viewport = False                                      # (some are shown in renders only)
    seen, over = {}, []
    for i in bpy.context.evaluated_depsgraph_get().object_instances:
        if not i.is_instance or i.parent is None or i.parent.original not in loose:
            continue
        seen[i.parent.name] = seen.get(i.parent.name, 0) + 1
        s, u = line.to_su(np.array(i.matrix_world.translation[:2])[None])[0]
        if n["s0"] + 0.02 < s < n["s1"] - 0.02 and n["back"] + 0.02 < u < n["front"] - 0.02:
            over.append((i.parent.name, round(float(s), 2), round(float(u), 2)))
    for ob, hidden in zip(loose, was):
        ob.hide_viewport = hidden
    assert len(seen) == (3 if floor == "ocean floor" else 1) and min(seen.values()) > 5 and not over, (seen, len(over), over[:4])


def test_the_depth_line_follows(sc):
    """The number is the depth: a cable 0.3 m higher makes it 0.3 m less."""
    X.add_joints(sc)
    X.make_ground(sc, lambda: maker_terrain.set_up_test(sc))
    X.set_up(sc)
    film(sc)
    sc.frame_set(48)

    def lengths():
        ob = C.part(sc, C.MARKS)
        me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
        z = np.array([v.co.z for v in me.vertices])
        return z.min(), z.max()
    lo, hi = lengths()
    assert hi - lo > 2.0
    s = C.settings(sc)
    s.staff = s.names = False
    lo, hi = lengths()
    a = hi - lo
    assert a == pytest.approx(1.82, abs=0.1)
    for v in named(sc, "CABLE 1").data.vertices:
        v.co.z += 0.3 / named(sc, "CABLE 1").matrix_world.to_scale().z
    named(sc, "CABLE 1").data.update()
    bpy.context.view_layer.update()
    lo, hi = lengths()
    assert a - (hi - lo) == pytest.approx(0.3, abs=0.02)


def test_without_live_ground_or_a_machine(sc):
    """A line between two places, a slot of a given size, no film."""
    world.apply(sc, sc.fresing)
    s = C.settings(sc)
    s.where, s.slot = "LINE", "TYPED"
    s.start, s.end = (0.0, 6.0), (20.0, 6.0)
    s.slot_deep, s.slot_wide, s.length = 1.2, 0.5, 8.0
    s.on = True
    p = C._PLANS[sc.session_uid]
    assert p.deep == pytest.approx(1.2) and p.words == ()
    n = numbers(sc)
    assert n["s1"] - n["s0"] == pytest.approx(8.0, abs=0.01)
    s.open = 25.0
    bpy.context.view_layer.update()
    n = numbers(sc)
    assert 0.5 < n["s1"] - n["s0"] < 7.5
    s.end = s.start
    assert "no length" in " ".join(C.said(sc))


def test_under_the_sea_water_and_ground_share_the_plane(sc):
    fs = sc.fresing
    X.add_joints(sc)
    fs.background, fs.sea_depth = "SEA", 9.0
    for _ in range(2):
        world.apply(sc, fs)
        bpy.context.view_layer.update()
        fs.water_level += 9.0 - surroundings.waterline(sc)
    world.apply(sc, fs)
    X.set_up(sc)
    film(sc)
    sc.frame_set(50)
    p = C._PLANS[sc.session_uid]
    assert p.kind == "SEABED" and C.in_front(sc) == "AWAY"
    n = numbers(sc)
    walls = {}
    for ob, how in C.surfaces(sc):
        if ob.modifiers.get(D.MOD) and not ob.hide_render and how in ("WATER", "COARSE", "LEVEL", "FINE"):
            d = drawn(ob)
            if "top" in d and d["face"].any():
                q = d["p"][d["face"]]
                su = p.line.to_su(q[:, :2])
                k = (su[:, 1] < n["back"] + 0.05)
                walls[how == "WATER"] = (q[k][:, 2].min(), q[k][:, 2].max(), su[k][:, 1].min(), su[k][:, 1].max())
                assert how == "COARSE" or flat_faces_inside(sc, ob, 0.05) == 0, ob.name      # (no water before the face)
    wet, dry = walls[True], walls[False]
    assert wet[1] == pytest.approx(9.0, abs=0.6) and wet[0] < dry[1] + 0.01 < wet[0] + 0.2      # no gap between them
    assert abs(wet[3] - dry[3]) < 0.03 and abs(wet[2] - dry[2]) < 0.03


def test_layers_list(sc):
    X.add_joints(sc)
    world.apply(sc, sc.fresing)
    X.set_up(sc)
    s = C.settings(sc)
    assert [k for k, _t, _c in C.layers(sc)] == [k for k, _t in C.G.LAYERS]
    assert bpy.ops.fresing.ground_cut_layer(do="USUAL") == {"FINISHED"}
    assert [it.kind for it in s.layers] == [k for k, _t in C.G.LAYERS]
    bpy.ops.fresing.ground_cut_layer(do="ADD")
    assert len(s.layers) == 5 and s.layers_index == 1
    bpy.ops.fresing.ground_cut_layer(do="ADD")
    assert len(s.layers) == 5
    bpy.ops.fresing.ground_cut_layer(do="DOWN")
    assert s.layers_index == 2
    bpy.ops.fresing.ground_cut_layer(do="REMOVE")
    assert len(s.layers) == 4
    m = next(m for m in bpy.data.materials if m.get(D.TAG) == sc.name)
    before = m["fr_cut_key"]
    s.layers[0].thick = 0.33
    assert m["fr_cut_key"] != before
    assert ops_ground_cut.give(sc, "MARK", named(sc, "CABLE 2")) and s.mark_part == named(sc, "CABLE 2")


def test_saved_and_opened_it_is_the_same(sc, tmp_path):
    X.add_joints(sc)
    world.apply(sc, sc.fresing)
    X.set_up(sc)
    film(sc)
    sc.frame_set(40)
    a = numbers(sc)
    f = str(tmp_path / "p.blend")
    bpy.ops.wm.save_as_mainfile(filepath=f)
    bpy.ops.wm.open_mainfile(filepath=f)
    sc = bpy.context.scene
    sc.frame_set(1)
    sc.frame_set(40)
    assert numbers(sc) == pytest.approx(a, abs=1e-4)


def test_the_example_is_the_makers_model():
    spec = importlib.util.spec_from_file_location("maker", os.path.join(os.path.dirname(HERE), "tools", "make_test_ground_cut.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    assert X.PIN == tuple(v / 1000 for v in m.PIN) and X.FOOT == pytest.approx(m.FOOT / 1000, abs=1e-3)
    with open(MODEL, "rb") as a, open(os.path.join(os.path.dirname(HERE), "fresing_render", "data", X.MODEL), "rb") as b:
        assert a.read() == b.read()
    assert math.isclose(m.TILT, 58.0) and "ground_cut" in sys.modules[C.__name__].__name__



def test_a_halls_walls_stay_whole_above_the_ground(sc):
    """An opening that runs through a wall takes its foot, not the wall."""
    from fresing_render.blender import maker_workshop
    maker_workshop.set_up_test(sc, os.path.join(HERE, "data"))
    bpy.context.view_layer.update()
    s = C.settings(sc)
    s.where, s.slot, s.front, s.wide = "LINE", "TYPED", "PIT", 3.0
    s.start, s.end, s.length = (-60.0, 0.5), (60.0, 0.5), 110.0
    s.slot_deep, s.slot_wide = 1.0, 0.5
    s.on = True
    walls = [ob for ob in sc.objects if str(ob.get("fr_ws_part", "")).startswith("wall")]
    assert walls
    dg = bpy.context.evaluated_depsgraph_get()
    met = 0
    for ob in walls:
        raw = np.array([ob.matrix_world @ v.co for v in ob.data.vertices])
        now = np.array([ob.matrix_world @ v.co for v in ob.evaluated_get(dg).data.vertices])
        assert len(now) and now[:, 2].max() == pytest.approx(raw[:, 2].max(), abs=1e-3), ob.name
        area = [sum(f.area for f in me.polygons) for me in (ob.data, ob.evaluated_get(dg).data)]
        assert area[1] > area[0] - 14.0, ob.name
        met += ob.modifiers.get(D.MOD) is not None and abs(area[1] - area[0]) > 0.01
    assert met
    assert not any(ob.modifiers.get(D.MOD) for ob in sc.objects if str(ob.get("fr_ws_part", "")).startswith("lamp"))


def test_round_a_bend(sc):
    """The machine turns 90 degrees over 20 m: the opening bends along and stays behind the cable."""
    X.add_joints(sc)
    world.apply(sc, sc.fresing)
    X.set_up(sc)
    root = named(sc, "TRENCHER.ASM")
    while root.parent is not None:
        root = root.parent
    a = X.add_animation(sc, 2.0)
    animation.bake(sc, a)
    root.rotation_mode = "XYZ"
    home, r = root.location.copy(), 13.0
    for f in range(sc.frame_start, sc.frame_end + 1):
        t = math.pi / 2 * (f - sc.frame_start) / (sc.frame_end - sc.frame_start)
        root.location = home + type(home)((r * math.sin(t), r - r * math.cos(t), 0))
        root.rotation_euler = (0, 0, t)
        root.keyframe_insert("location", frame=f)
        root.keyframe_insert("rotation_euler", frame=f)
    C.refresh(sc)
    line = C._PLANS[sc.session_uid].line
    assert 8 < line.turned() < 20 and line.length > 25
    for f in (30, 45):
        sc.frame_set(f)
        n = numbers(sc)
        assert n["s1"] - n["s0"] == pytest.approx(11.0, abs=0.05)
        q = line.to_su(np.array(named(sc, "TRENCHER.ASM").matrix_world.translation[:2])[None])[0]
        assert n["s0"] - 3 < q[0] < n["s1"] + 6
        for ob in soil_draw_floors(sc):                                       # (all of it is gone, and nothing else)
            k = ob.matrix_world.to_scale()
            whole, left = (sum(f.area for f in me.polygons if abs(f.normal.z) > 0.9) * k.x * k.y
                           for me in (ob.data, ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data))
            wide = n["front"] - n["back"]
            assert whole - left == pytest.approx(11.0 * wide * (1 + 0.5 * (n["front"] + n["back"]) / line.turned()), rel=0.1) or \
                whole - left == pytest.approx(11.0 * wide * (1 - 0.5 * (n["front"] + n["back"]) / line.turned()), rel=0.1)


def test_plants_on_the_opening_go(sc):
    from fresing_render.blender import maker_scatter
    X.add_joints(sc)
    X.make_ground(sc, lambda: maker_scatter.set_up_test(sc))
    X.set_up(sc)
    assert film(sc) == []
    sc.frame_set(48)
    obs = [ob for ob, how in C.surfaces(sc) if how == "POINTS"]
    assert obs and all(ob.modifiers.get(D.MOD) for ob in obs if len(ob.data.vertices))
    dg = bpy.context.evaluated_depsgraph_get()
    n = numbers(sc)
    line = C._PLANS[sc.session_uid].line
    left = 0
    for i in dg.object_instances:                                             # (nothing grows in the air over the pit)
        if not i.is_instance or i.parent is None or i.parent.original not in obs:
            continue
        s, u = line.to_su(np.array(i.matrix_world.translation[:2])[None])[0]
        assert not (n["s0"] + 0.02 < s < n["s1"] - 0.02 and n["back"] + 0.02 < u < n["front"] - 0.02)
        left += 1
    for ob in obs:
        if ob.modifiers.get(D.MOD):
            ob.modifiers[D.MOD].show_viewport = False
    bpy.context.view_layer.update()
    n_all = sum(i.is_instance and i.parent is not None and i.parent.original in obs
                for i in bpy.context.evaluated_depsgraph_get().object_instances)
    assert 0.5 * n_all < left <= n_all, (left, n_all)                          # (task 0861c: and the others are still there)


def bare_edge(sc, tol=2e-3) -> list:
    """Where the opening's edge has no wall under it: (side, from, to) in metres, longer than ``tol``."""
    n, line = numbers(sc), C._PLANS[sc.session_uid].line
    ends = {"back": (n["s0"], n["s1"]), "front": (n["s0"], n["s1"]), "s0": (n["back"], n["front"]), "s1": (n["back"], n["front"])}
    rows = {k: [] for k in ends}
    for ob, how in C.surfaces(sc):
        if how != "FINE" or ob.modifiers.get(D.MOD) is None:
            continue
        d = drawn(ob)
        if "top" not in d or not d["face"].any():
            continue
        k = d["face"] & (np.abs(d["p"][:, 2] - d["top"]) < 1e-4)
        q = np.full((len(k), 2), np.nan)
        q[k] = line.to_su(d["p"][k][:, :2])
        for f in d["f"]:
            t = [v for v in f if k[v]]
            if len(t) != 2:
                continue
            a, b = q[t[0]], q[t[1]]
            for side, axis, at in (("back", 1, n["back"]), ("front", 1, n["front"]), ("s0", 0, n["s0"]), ("s1", 0, n["s1"])):
                if abs(a[axis] - at) < 2e-3 and abs(b[axis] - at) < 2e-3:
                    rows[side].append(sorted((a[1 - axis], b[1 - axis])))
    out = []
    for side, (lo, hi) in ends.items():
        x = lo
        for a, b in sorted(rows[side]):
            if a > x + tol and x < hi - tol:                          # (a hair past the end: hidden in the soil)
                out.append((side, round(float(x - lo), 3), round(float(a - lo), 3)))
            x = max(x, b)
        if x < hi - tol:
            out.append((side, round(float(x - lo), 3), round(float(hi - lo), 3)))
    return out


def test_the_whole_edge_has_a_wall(sc):
    """Found in the clip: in two of 126 pictures the back and the side wall left 3 cm open at their corner."""
    X.add_joints(sc)
    X.make_ground(sc, lambda: maker_terrain.set_up_test(sc))
    ops_soil.tick(sc, [named(sc, "TRACK L"), named(sc, "TRACK R")], press=True)
    ops_soil.tick(sc, [named(sc, "CHAIN")])
    X.set_up(sc)
    film(sc, 3.0)
    bad = {}
    for f in range(20, sc.frame_end + 1, 2):
        sc.frame_set(f)
        got = bare_edge(sc)
        if got:
            bad[f] = got
    assert not bad


def test_a_model_update_and_a_part_taken_away(sc):
    from fresing_render.blender import build, reimport, remove
    X.add_joints(sc)
    X.make_ground(sc, lambda: maker_terrain.set_up_test(sc))
    X.set_up(sc)
    film(sc)
    sc.frame_set(48)
    want = X.result(sc)
    root = build.model_roots(sc)[0]
    reimport.update_model(bpy.context, root, root["fr_cache"])
    s = C.settings(sc)
    assert (soil.shown_name(s.digger), soil.shown_name(s.mark_part)) == ("CHAIN", "CABLE 1")
    animation.bake(sc, sc.fresing.animations[0])
    sc.frame_set(48)
    got = X.result(sc)
    assert got["over"] == 0 and got["deep"] == pytest.approx(want["deep"], abs=0.01) and got["line"] == pytest.approx(want["line"], abs=0.02)
    animation.clear_keys(sc)
    remove.remove(sc, [named(sc, "CABLE 1")])                                   # (the line then goes down to the slot's bottom)
    assert s.on and C.part(sc, C.MARKS, new=False) is not None and X.result(sc)["over"] == 0
    remove.remove(sc, [build.model_roots(sc)[0]])
    assert s.on and C.digger(sc) is None                                       # nothing stops; the panel says what is missing


def test_the_panels_part_buttons_and_two_scenes(sc):
    X.add_joints(sc)
    world.apply(sc, sc.fresing)
    s = C.settings(sc)
    chain = named(sc, "CHAIN")
    for ob in sc.objects:
        ob.select_set(ob == chain)
    bpy.context.view_layer.objects.active = chain
    assert bpy.ops.fresing.ground_cut_pick(role="DIGGER") == {"FINISHED"} and s.digger == chain
    assert bpy.ops.fresing.ground_cut_pick(role="MARK") == {"FINISHED"} and s.mark_part == chain
    assert bpy.ops.fresing.ground_cut_clear(role="MARK") == {"FINISHED"} and s.mark_part is None
    s.on = True
    other = bpy.data.scenes.new("Other")
    assert C.home(other, new=False) is None and not C.wanted(other) and C.home(sc, new=False) is not None
    C.refresh(other)
    assert C.home(sc, new=False) is not None


def test_up_the_beach_no_piece_of_the_sea_stands_in_the_pit(sc):
    """The clip's beach (24 Dec 2026): the sea goes on under the sand, and at the pit's corner a shard of it stood before the
    face – its cells were pulled onto the edge there, not split on it."""
    from mathutils import Matrix

    from fresing_render.blender import build
    slope = 1 / 16.0
    t = maker_terrain.make(sc, 120, 90, 0.5)
    maker_terrain.take_the_floor(sc)
    t.stamps[:] = []
    x = (np.arange(t.shape[1]) + t.tiles[0] * 64) * t.step
    t.base[...] = (x * slope)[None, :]
    t._refresh(t._all())
    maker_terrain.update(sc)
    build.model_roots(sc)[0].matrix_world = Matrix.Rotation(-math.atan(slope), 4, "Y")
    bpy.context.view_layer.update()
    X.add_joints(sc)
    fs = sc.fresing
    fs.background, fs.sea_depth = "SEA", 9.0
    for _ in range(2):
        world.apply(sc, fs)
        bpy.context.view_layer.update()
        fs.water_level += 0.25 - surroundings.waterline(sc)
    world.apply(sc, fs)
    X.set_up(sc)
    film(sc)
    seen = 0
    for f in range(20, 52, 2):
        sc.frame_set(f)
        for ob, how in C.surfaces(sc):
            if how == "WATER" and ob.modifiers.get(D.MOD) and not ob.hide_render:
                seen += 1
                assert flat_faces_inside(sc, ob, 0.02) == 0, (f, ob.name)
            if how in ("WATER", "FINE") and ob.modifiers.get(D.MOD) and not ob.hide_render:
                assert doubled(sc, ob) < 0.01, (f, ob.name)
    assert seen >= 4


def test_a_part_can_be_picked_once_the_panel_was_drawn(tmp_path):
    """Review 0942a: the panel reads the empty field; from then on ``s["mark_part"] = ob`` is refused ("existing group"). Every role, on a new
    scene, picked again, let go, and after saving and opening."""
    from types import SimpleNamespace
    from fresing_render.blender import ui_ground_cut as U
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for n in range(2):
        bpy.ops.mesh.primitive_cube_add(location=(3.0 * n, 0.0, 0.0))
        bpy.context.object.name = f"Block {n}"

    class Layout:                                                       # takes whatever a panel does, and reads the fields it is given
        def __getattr__(self, name):
            return lambda *a, **k: ([getattr(a[0], a[1], None)] if name.startswith("prop") and len(a) > 1 and isinstance(a[1], str) else 0) and Layout()

        def __setattr__(self, name, value):
            pass
    for round_ in range(2):
        scene = bpy.context.scene
        s = scene.fresing.ground_cut
        s.on = True
        try:
            U.FRESING_PT_ground_cut.draw(SimpleNamespace(layout=Layout()), bpy.context)
        except Exception:  # noqa: BLE001 - (the stand-in is no real layout: what counts is that the fields were read)
            pass
        for role, (field, _w) in ops_ground_cut.ROLES.items():
            getattr(s, field)
            for n in (0, 1):
                ob = bpy.data.objects[f"Block {n}"]
                bpy.ops.object.select_all(action="DESELECT")
                ob.select_set(True)
                bpy.context.view_layer.objects.active = ob
                assert bpy.ops.fresing.ground_cut_pick(role=role) == {"FINISHED"} and getattr(s, field) == ob, (round_, role)
            C.carry_over(scene, ob, bpy.data.objects["Block 0"])
            assert getattr(s, field) == bpy.data.objects["Block 0"]
            assert bpy.ops.fresing.ground_cut_clear(role=role) == {"FINISHED"} and getattr(s, field) is None
        path = str(tmp_path / "picked.blend")
        bpy.ops.wm.save_as_mainfile(filepath=path)
        bpy.ops.wm.open_mainfile(filepath=path)


def test_the_cut_goes_down_with_a_tool_that_goes_down_slowly(sc):
    """The second AI's find (0976a): the chain sinks 2 mm a picture, and the cut and the depth line stood at the final depth from the
    first picture."""
    from fresing_render.blender import build, joints
    X.set_up_test(sc, 20)
    a = sc.fresing.animations[-1]
    m = X.named(sc, "CHAIN")
    joints.create(sc, "SLIDE", [m], m.matrix_world.translation, (0, 0, -1), name="Down")
    b = a.blocks[0]
    b.kind, b.joint, b.easing, b.use_from, b.to_dist = "JOINT", "Down", "LINEAR", True, 1.0
    a.blocks[1].start, a.blocks[1].duration = 0.0, 0.04
    s = sc.fresing.ground_cut
    s.mark, s["mark_at"], s["staff_at"], s.mark_part, s.deep_on, s["deep"] = True, 76.0, 12.0, None, True, 3.5
    animation.bake(sc, a)
    C.refresh(sc)
    got = []
    for f in (3, 126, 251, 376, 501):
        sc.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        me = m.evaluated_get(dg)
        z = min((me.matrix_world @ v.co).z for v in me.data.vertices)
        line = C.part(sc, C.LINE).evaluated_get(dg).data
        dug = [v.value for v in line.attributes["gc_dug"].data]
        num = numbers(sc)
        n, k = int(num["first"]), int(num["stations"])
        got.append((round(z, 3), round(min(dug[n:n + k]), 3), round(X.result(sc)["line"], 3)))
    assert all(abs(z - d) < 0.03 for z, d, _l in got), got
    assert got[-1][0] < got[0][0] - 0.9, got


def test_travelling_cut_on_the_return_leg(sc):
    """1006c – read the opening in the evaluated mesh, also going back beside the first leg."""
    from unittest.mock import patch

    from mathutils import Vector

    a = X.set_up_test(sc, 2.0)
    sc.fresing.ground_cut.length = 12.0
    a.blocks.remove(1)
    a.blocks[0].to_dist = 0.0
    animation.bake(sc, a)
    root = C.machine(sc)
    while root.parent is not None:
        root = root.parent
    home = root.location.copy()
    ends = np.array([(0, 0), (44, 0), (44, 40), (-28, 40), (-28, -5)])
    for i, (x, y) in enumerate(np.concatenate([np.linspace(u, v, 12, endpoint=False)
                                               for u, v in zip(ends, ends[1:])] + [ends[-1:]])):
        root.location = home + Vector((x, y, 0))
        root.keyframe_insert("location", frame=i + 1)
    # Check every picture from the poses already read to cut the slot.
    with patch.object(C, "_worlds", wraps=C._worlds) as read:
        assert not C.after_build(sc)
        assert read.call_count == 1
    p = C._PLANS[sc.session_uid]
    assert p.whole == pytest.approx(201, abs=0.1)
    for f in range(1, i + 2):
        sc.frame_set(f)
        n = numbers(sc)
        tip = np.array(p.tool.matrix_world @ Vector(p.tool_point))
        assert inside(sc, tip[None])[0], f
        assert np.linalg.norm(p.line.at(n["tool"])[0] - tip[:2]) < 0.03, f

    # No room behind the front of the opening. Build must name the first frame.
    sc.fresing.ground_cut.length = 0.2
    assert any("frame 1" in w and "Length" in w for w in C.after_build(sc))
    sc.fresing.ground_cut.window = "STAYS"
    assert not C.after_build(sc)
