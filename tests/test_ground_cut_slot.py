"""Task 0925: the look into the ground beside the deep, narrow slot of task 0920 (``test_slot_box.step``): the right machine, the right
depth with a boom that slides out, a seabed whose hole stays, a number on the depth line."""

import os
from types import SimpleNamespace

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
import fresing_render  # noqa: E402
from fresing_render.blender import (animation, build, ground_cut as C, ground_cut_draw as D, ground_cut_marks as K,  # noqa: E402
                                    joints, slot_example as X, soil, surroundings)

DEEP = {**X.SHORT, "water": False, "depths": ((0.02, 0.55, 10.2, X.SLIDE),)}


@pytest.fixture(scope="module")
def film(tmp_path_factory):
    """The slot digger goes down to 10 m on the beach at the water line, its boom slides out 3.8 m; saved, opened by every test."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    assert bpy.ops.fresing.import_step(filepath=os.path.join(HERE, "data", X.MODEL), quality="draft") == {"FINISHED"}
    sc = bpy.context.scene
    got = X.set_up(sc, **DEEP)
    animation.bake(sc, got["animation"])
    path = str(tmp_path_factory.mktemp("slot") / "slot.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    yield path
    fresing_render.unregister()


def opened(path):
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    sc.fresing.ground_cut.open = 100.0
    return sc


def go(sc, frame):
    """A picture without the live ground (worked out by its own tests)."""
    soil._STATE["guard"] += 1
    try:
        sc.frame_set(int(frame))
    finally:
        soil._STATE["guard"] -= 1


def drawn(ob):
    me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    M = np.array(ob.matrix_world)
    return me, co.reshape(-1, 3).astype(float) @ M[:3, :3].T + M[:3, 3]


def rows(sc):
    me, _p = drawn(C.part(sc, C.LINE))
    num = dict(zip(D.NUMS, (a.value for a in me.attributes["gc_num"].data)))
    a, n = int(num["first"]), int(num["stations"])
    return num, {k: np.array([v.value for v in me.attributes[k].data[a:a + n]]) for k in ("gc_at", "gc_top", "gc_low", "gc_dug")}


def test_the_machine_that_drives_and_the_slots_real_bottom(film, tmp_path):
    sc = opened(film)
    sc.fresing.ground_cut.on = True
    p = C._PLANS[sc.session_uid]
    root = build.model_roots(sc)[0]
    assert C.machine(sc) == root and p.follow == root                              # (it was the boom)
    assert p.deep == pytest.approx(10.2, abs=0.35)                                  # (6.4 m: the boom at its shortest)
    assert p.slide is not None and p.slide.far == pytest.approx(X.SLIDE, abs=0.01)
    # in every picture the nose digs as deep as the live ground's own shapes stand, and the opening goes along with the machine
    soil.prepare(sc)
    run, was, places = soil.run_of(sc), None, []
    nose = [n for n, sh in enumerate(run.shapes) if sh.slide is not None]
    for f in np.linspace(sc.frame_start, sc.frame_end, 9).astype(int):
        go(sc, f)
        num, row = rows(sc)
        q = p.line.to_su(np.array(root.matrix_world.translation[:2])[None])[0]
        places.append(num["s0"] - q[0])
        low = min(float((run.shapes[n].verts @ M[:3, :3].T + M[:3, 3])[:, 2].min()) for n in nose
                  for M in [run.film.path[f - run.first][n]])
        here = float(row["gc_dug"][np.abs(row["gc_at"] - num["tool"]) < 0.8].min())
        if low < float(np.interp(num["tool"], row["gc_at"], row["gc_top"])) - 0.3:
            assert here == pytest.approx(low, abs=0.12), f
            was = f
    assert was is not None and np.ptp(places) < 1.0                                    # (it turns in the bend; the boom swings 5 m)
    keep = rows(sc)
    # saved and opened again it is the same, also before anything is worked out anew
    path = str(tmp_path / "again.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    for solve in (False, True):
        if solve:
            C.refresh(sc)
        go(sc, sc.frame_end)
        num, row = rows(sc)
        assert num["s0"] == pytest.approx(keep[0]["s0"], abs=0.01) and np.allclose(row["gc_dug"], keep[1]["gc_dug"], atol=0.01)


def test_by_hand_the_slot_follows_the_boom_as_it_slides_out(film):
    sc = opened(film)
    animation.clear_keys(sc)
    joints.set_value(joints.find(sc, "Boom"), 0.75)                                # (down first: the cut asks which point is lowest)
    bpy.context.view_layer.update()
    sc.fresing.ground_cut.on = True
    assert C._PLANS[sc.session_uid].by_hand
    deep = []
    for out in (0.0, X.SLIDE):
        joints.set_value(joints.find(sc, "Boom length"), out)
        bpy.context.view_layer.update()
        num, row = rows(sc)
        deep.append(float((row["gc_top"] - row["gc_dug"]).max()))
    assert deep[1] - deep[0] == pytest.approx(X.SLIDE * np.sin(0.75), abs=0.25)


def test_the_seabeds_hole_stays_in_every_picture(film):
    """It lies under the whole beach, one face 4 km wide: in 13 of 28 pictures it covered the cut from 2 m down."""
    sc = opened(film)
    sc.fresing.soil.show = False
    sc.fresing.ground_cut.on = True
    bed = next(o for o in surroundings.seabed_objects() if o.get(surroundings.TAG) == "seabed")
    assert dict((ob.name, how) for ob, how in C.surfaces(sc))[bed.name] == "LEVEL"
    line, inv = C._PLANS[sc.session_uid].line, bed.matrix_world.inverted()
    z = bed.matrix_world.translation.z
    for f in np.linspace(sc.frame_start, sc.frame_end, 40).astype(int):
        go(sc, f)
        num, _row = rows(sc)
        assert num["away"]
        told = drawn(C.part(sc, C.LINE))[0].attributes["gc_ends"].data
        ends = {name: np.array(told[k].vector) for k, name in enumerate(D.ENDS)}
        ev = bed.evaluated_get(bpy.context.evaluated_depsgraph_get())

        def there(s, u):
            x, y = line.at([s], [u])[0]
            return ev.ray_cast(inv @ type(bed.location)((x, y, z + 1.0)), (0.0, 0.0, -1.0), distance=2.0)[0]
        for s in np.linspace(num["s0"] + 0.1, num["s1"] - 0.1, 7):
            for u in (0.03, 1.0, 5.0, 10.0):                                        # (its ends run straight on to the viewer)
                x, y = line.at([s], [num["back"] + u])[0]
                if min((np.array([x, y, 0.0]) - ends[f"at{k}"]) @ ends[f"in{k}"] for k in (0, 1)) > 0.05:
                    assert not there(s, num["back"] + u), (f, s, u)
                else:
                    assert s < num["s0"] + 0.2 or s > num["s1"] - 0.2, (f, s, u)
            assert there(s, num["back"] - 0.05), f
        assert there(num["s0"] - 0.1, num["back"] + 2.0) and there(num["s1"] + 0.1, num["back"] + 2.0), f


def test_the_depth_line_has_its_number(film):
    """In a project that never had a text there is no font yet: the plate stood there empty."""
    sc = opened(film)
    assert not len(bpy.data.fonts)
    s = sc.fresing.ground_cut
    s.plate = "PLATE"
    s.on = True
    go(sc, sc.frame_end)
    ob = C.part(sc, C.MARKS)
    text = {}
    for mark in (True, False):
        s.mark = mark
        go(sc, sc.frame_end)
        me, _p = drawn(ob)
        k = np.empty(len(me.polygons), np.int32)
        me.polygons.foreach_get("material_index", k)
        text[mark] = int((k == K.TEXT).sum())
    assert text[True] > text[False] + 30


def test_the_opening_has_its_sides_in_a_bend_seen_from_its_inside(film):
    """All the ground in front taken away, the camera on the inner side of the bend: the ways to the viewer meet a few metres
    out, and one looked through the hole of a missing side wall under the ground."""
    from mathutils import Matrix, Vector

    from fresing_render.blender import cameras
    sc = opened(film)
    sc.fresing.background = "SKY"
    s = sc.fresing.ground_cut
    s.front, s.length, s.shift = "AWAY", 26.0, 4.0
    cam = cameras.add_camera(sc, "FRONT", 28.0, "cut")
    sc.camera = cam
    seen = []
    for hand in (1.0, -1.0):
        go(sc, sc.frame_end)
        d = X.named(sc, "BOX").matrix_world.to_3x3().col[0].copy()
        d.z = 0.0
        d.normalize()
        nose = X.named(sc, "NOSE WHEEL")
        look = nose.matrix_world @ (sum((Vector(c) for c in nose.bound_box), Vector()) / 8.0) - 3.0 * d
        look.z += 6.0
        eye = look + 34.0 * hand * Vector((-d.y, d.x, 0.0)) + Vector((0.0, 0.0, 14.0))
        cam.matrix_world = Matrix.LocRotScale(eye, (look - eye).to_track_quat("-Z", "Y"), None)
        s.on = False
        s.on = True
        for f in np.linspace(sc.frame_start, sc.frame_end, 7).astype(int)[1:]:
            go(sc, f)
            dg = bpy.context.evaluated_depsgraph_get()
            line, num = C._PLANS[sc.session_uid].line, rows(sc)[0]
            # the opening is open: from the camera one sees the cut face
            for part in (0.3, 0.7):
                x, y = line.at([num["s0"] + part * (num["s1"] - num["s0"])], [num["back"]])[0]
                q = Vector((x, y, look.z - 7.5)) - eye
                ob = sc.ray_cast(dg, eye, q.normalized())
                assert ob[0] and (ob[1] - eye).length > q.length - 6.0, (hand, f, part)
            tr, br, bl, tl = [cam.matrix_world @ v for v in cam.data.view_frame(scene=sc)]
            for v in np.linspace(0.0, 1.0, 25):
                for u in np.linspace(0.0, 1.0, 40):
                    way = (tl.lerp(tr, u).lerp(bl.lerp(br, u), v) - eye).normalized()
                    if way.z < -0.05:
                        hit = sc.ray_cast(dg, eye, way)
                        seen.append(bool(hit[0]) and hit[1].z > -40.0)
    assert len(seen) > 5000 and sum(not q for q in seen) == 0


def _face_gaps(p, num, got, co):
    """(pieces, gaps, end) of a water's face along the cut: where from s0 to its end no piece of it stands."""
    su = p.line.to_su(co[:, :2])
    end, gaps, wall = num["s0"], [], []
    n = np.empty(3 * len(got.polygons), np.float32)
    got.polygons.foreach_get("normal", n)
    for i in np.nonzero(np.abs(n.reshape(-1, 3)[:, 2]) < 0.3)[0]:
        v = su[list(got.polygons[int(i)].vertices)]
        if np.abs(v[:, 1] - num["back"]).max() < 0.05:
            wall.append((v[:, 0].min(), v[:, 0].max()))
    for lo, hi in sorted(wall):
        if lo > end + 0.03:
            gaps.append((round(float(end - num["s0"]), 2), round(float(lo - num["s0"]), 2)))
        end = max(end, hi)
    return len(wall), gaps, end


def test_coarse_water_has_its_whole_face_in_the_bend(film):
    """Cells 0.44 m wide on the slot's bend: the points put on the edge lay up to 2.4 cm beside it and 1.6 m of the water's face was
    missing – in rendered pictures only, whose sea has other cells than the view's."""
    sc = opened(film)
    sc.fresing.ground_cut.on = True
    p = C._PLANS[sc.session_uid]
    n, size = 160, 0.44
    x0, y0 = p.line.at([p.about], [0.0])[0]
    a = (np.arange(n + 1) - 0.5 * n) * size
    X_, Y_ = np.meshgrid(a, a)
    i = (np.arange(n)[:, None] * (n + 1) + np.arange(n)[None]).ravel()
    sheets = []
    for k in range(5):                                                             # (which cells go wrong is a matter of where they lie)
        c, w = np.cos(0.31 * k), np.sin(0.31 * k)
        pts = np.stack([x0 + X_ * c - Y_ * w, y0 + X_ * w + Y_ * c, 0.0 * X_ + 3.0], -1).reshape(-1, 3)
        me = bpy.data.meshes.new("water")
        me.from_pydata(pts.tolist(), [], np.stack([i, i + 1, i + n + 2, i + n + 1], 1).tolist())
        ob = bpy.data.objects.new("water", me)
        sc.collection.objects.link(ob)
        C._open_mod(ob, "WATER", C.part(sc, C.LINE), D.water_material(7.0))
        sheets.append(ob)
    for f in np.linspace(sc.frame_start, sc.frame_end, 4).astype(int):
        go(sc, f)
        num = rows(sc)[0]
        for ob in sheets:
            got, co = drawn(ob)
            wall, gaps, end = _face_gaps(p, num, got, co)
            assert wall > 20 and not gaps and end > num["s1"] - 0.03, (f, gaps, end - num["s1"])


def test_the_seas_face_has_no_hole_in_pictures_one_after_the_other(film):
    """The real sea with its waves, 40 pictures of the drive in a row: a black slot flashed up in the blue strip over the ground
    in one picture and was gone in the next (0920's clip under water, 28 Dec)."""
    sc = opened(film)
    g = sc.fresing.ground_cut
    g.on, g.front, g.length = True, "AWAY", 20.0
    p = C._PLANS[sc.session_uid]
    sea = sc.objects["FR Sea"]
    for f in range(sc.frame_end - 60, sc.frame_end - 20):
        go(sc, f)
        num = rows(sc)[0]
        wall, gaps, _end = _face_gaps(p, num, *drawn(sea))
        gaps = [q for q in gaps if q[0] > 0.0]                                     # (where the line starts it may be dry beach)
        assert wall > 10 and not gaps, (f, wall, gaps)


def test_no_splash_hangs_in_the_opening(film):
    """The drops of the moving water (task 0874; a chain that runs stirs the sea) hung in the opening, where the cut had taken the water
    away. Made while the cut is on, as the first picture with splash makes them."""
    from fresing_render.blender import moving_water as MW
    sc = opened(film)
    sc.fresing.ground_cut.on = True
    go(sc, sc.frame_end - 40)
    num, p = rows(sc)[0], C._PLANS[sc.session_uid]
    ob = MW._spray_object(sc)
    s = 0.5 * (num["s0"] + num["s1"])
    at = p.line.at(np.array([s]))
    at, side = at[0], p.line.left[p.line.piece(at)[0]]
    uv = [num["back"] + 0.5 * (1 if num["front"] > num["back"] else -1), num["back"] - 1.5 * (1 if num["front"] > num["back"] else -1)]
    X = np.zeros((2, 3), np.float32)
    for i, u in enumerate(uv):
        X[i, :2], X[i, 2] = at + u * side, 0.5
    # written by the app itself, in whatever form its drops have; asked is what is drawn (task 0862c: a mesh and points, no instances)
    splash = SimpleNamespace(pic={"spray": (X, np.tile(np.float32((0, 0, 1)), (2, 1)), np.full(2, 0.05, np.float32))})
    MW._write_spray(sc, SimpleNamespace(areas=[splash]))
    ob.data.update()

    def seen() -> dict:
        """How many of the drawn drops' points lie within 0.5 m of either drop: the large ones (mesh), the fine ones (points)."""
        bpy.context.view_layer.update()
        geo = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).evaluated_geometry()
        out = {}
        for kind, got in (("large", geo.mesh and geo.mesh.vertices), ("fine", geo.pointcloud and geo.pointcloud.points)):
            co = np.empty(len(got or ()) * 3, np.float32)
            if len(co):
                got.foreach_get("co", co)
            co = co.reshape(-1, 3) @ np.array(ob.matrix_world)[:3, :3].T + np.array(ob.matrix_world)[:3, 3]
            near = [int((np.linalg.norm(co - x, axis=1) < 0.5).sum()) for x in X]
            assert sum(near) == len(co), (kind, near, len(co))
            out[kind] = near
        return out
    cut = seen()
    ob.modifiers[D.MOD].show_viewport = False
    whole = seen()
    for kind in ("large", "fine"):
        assert whole[kind][0] > 0 and cut[kind] == [0, whole[kind][1]] and whole[kind][1] > 0, (kind, cut, whole)


def test_the_same_step_is_one_node(film):
    """Every node costs Blender more the bigger its tree is: the cut's tree with 1,370 nodes took 14 s to make at the first switching
    on, with every step made once (709) 4 s. Counted, not timed."""
    sc = opened(film)
    sc.fresing.ground_cut.on = True
    g = D.open_group()
    assert len(g.nodes) < 850, len(g.nodes)
    b = D.B(bpy.data.node_groups.new("Same step", "GeometryNodeTree"))
    x = b.new("GeometryNodeInputPosition").outputs[0]
    a = b.parts(x)[0]
    assert b.math("ADD", a, 1.0) == b.math("ADD", a, 1.0) != b.math("ADD", a, 2.0)
    assert b.named("a") == b.named("a") != b.named("a", "FLOAT_VECTOR")
    bpy.data.node_groups.remove(b.nodes.id_data)
