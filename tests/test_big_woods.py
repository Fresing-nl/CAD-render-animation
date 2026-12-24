"""Task 0819: big woods – few plants stand for many far away (cover, chance without gaps, the same in the node groups as in
NumPy), the 3D view's squares (every plant once, near ones whole, only a painted square again, nothing in the saved file),
a small site drawn as ever.

    ~/venv/bin/python -m pytest -q tests/test_big_woods.py
"""
from __future__ import annotations

import math

import numpy as np
import pytest

from fresing_render.core import plant_sets as PS
from fresing_render.core import scatter as S
from fresing_render.core import scatter_cells as C


def _field(n=256, cell=9.0):
    i, j = np.meshgrid(np.arange(-n // 2, n // 2), np.arange(-n // 2, n // 2))
    return (i.ravel() + 0.5) * cell, (j.ravel() + 0.5) * cell


def test_one_of_four_stays_longest_everywhere():
    x, y = _field()
    r = C.rank(x, y, 9.0, 3)
    assert 0.0 <= r.min() and r.max() < 1.0
    for level in (1, 2, 3):
        stay = r < 0.25 ** level
        i, j = np.floor(x / 9.0).astype(int) >> level, np.floor(y / 9.0).astype(int) >> level
        blocks = np.unique(np.stack([i[stay], j[stay]], 1), axis=0)
        assert stay.sum() == len(blocks) == len(x) // 4 ** level             # one in every block: no gap, no clump
    first = (np.floor(x / 9.0).astype(int) & 1)[r < 0.25]
    assert 0.45 < first.mean() < 0.55                                       # drawn by chance: no rows
    some = slice(100, 300)
    assert np.array_equal(C.rank(x[some], y[some], 9.0, 3), r[some])        # a piece on its own gives the same


def test_the_wood_keeps_its_cover():
    x, y = _field()
    width = np.full(len(x), 6.0)
    begin, gone = C.distances(width, C.rank(x, y, 9.0))
    for d in (500.0, 2000.0, 3000.0, 5000.0, 9000.0, 20000.0):
        on, wider, left = C.shown(d, begin, gone)
        cover = float((on * (wider * left) ** 2).sum()) / len(x)
        assert 0.80 < cover < 1.05, (d, cover)
    assert C.shown(begin[0] * 0.99, begin, gone)[0].all()                   # nothing goes before its crown is that small
    assert C.shown(20000.0, begin, gone)[0].mean() < 0.03


def test_when_a_site_is_big():
    assert not C.is_big(C.BIG_PLANTS - 1, 5000.0) and not C.is_big(10 ** 6, 260.0) and C.is_big(100_000, 2000.0)


@pytest.mark.parametrize("name", [p for p in sorted(PS.plants()) if PS.plants()[p].kind != "grass"]
                         + ["broadleaf", "conifer", "bush", "boulder", "stones"])
def test_a_crown_is_as_large_as_what_it_stands_for(name):
    """The area seen from the side and from above, against the view shape's (its outline drawn on a grid)."""
    many = PS.plants()[name].shapes if name in PS.plants() else S.KINDS[name].variants
    got = []
    for v in range(0, many, 3):
        view = PS.shape(name, v, "VIEW")
        b, radius = C.crown(view)
        assert b.tris == 8 and radius > 0
        A, B = view.verts(), b.verts()
        assert abs(A[:, 2].max() - B[:, 2].max()) < 0.12 * np.ptp(A[:, 2])
        got.append([C.covers(q, s) for s in ((0, 2), (0, 1)) for q in (b, view)])
    side, side0, top, top0 = np.mean(got, 0)
    bare = name in ("dead_tree", "coconut_palm")                         # (thin arms: eight triangles cannot be that open)
    lo, hi = (0.45, 2.1) if bare else (0.55, 1.6)
    assert lo < side / side0 < hi and lo < top / top0 < hi, (side / side0, top / top0)


def test_which_squares_are_due():
    box = [(0, 0, 0, 100, 100, 10), (1000, 0, 0, 1100, 100, 10), (3000, 0, 0, 3100, 100, 10)]
    near, thin = np.full(3, 0.35), np.full(3, 1.5)
    never = C.due(box, (0, 0, 5), 1200.0, [(0, 0, 0)] * 3, [0, 0, 0], near, thin)
    assert (never > 1e5).all() and never[0] > never[1] > never[2]                         # the nearest first
    same = C.due(box, (0, 0, 5), 1200.0, [(0, 0, 5)] * 3, [1200.0] * 3, near, thin)
    assert (same == 0).all()
    walk = C.due(box, (12, 0, 5), 1200.0, [(0, 0, 5)] * 3, [1200.0] * 3, near, thin)
    assert walk[0] > C.MOVED and walk[1] == 0.0 and walk[2] < C.MOVED                     # far ones wait
    assert (C.due(box, (0, 0, 5), 2400.0, [(0, 0, 5)] * 3, [1200.0] * 3, near, thin)[0]) > C.MOVED


def test_as_many_squares_as_a_scene_bears():
    from fresing_render.core import terrain as T
    for side, step in ((260.0, 0.5), (1000.0, 1.0), (2000.0, 2.0), (5000.0, 2.0)):
        n = int(math.ceil(side / (T.TILE * step))) + 1
        t = type("T", (), {"tiles": (0, 0, n, n), "step": step})
        g = C.Grid.of(t)
        k = {g.of_tile((i, j)) for i in range(n) for j in range(n)}
        assert len(k) <= 500 and g.size == g.per * T.TILE * step


# ---------------------------------------------------------------------------------------------- in Blender

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def registered():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    yield
    V().FORCE = None
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


def V():
    from fresing_render.blender import maker_scatter_view
    return maker_scatter_view


def MS():
    from fresing_render.blender import maker_scatter
    return maker_scatter


def MT():
    from fresing_render.blender import maker_terrain
    return maker_terrain


@pytest.fixture
def site():
    """600 m of trees and bushes, painted by hand on the big way's switch: {"scene", "t", "ids"}."""
    bpy.ops.wm.read_homefile(use_empty=True)
    V().FORCE = None
    sc = bpy.context.scene
    t = MT().make(sc, 600.0, 600.0, 1.0)
    ids = [MS().add_layer(sc, k).id for k in ("broadleaf", "bush")]
    for lid in ids:
        t.channels[S.PREFIX + lid][:] = 1.0
    t.touch()
    MT().update(sc)
    yield {"scene": sc, "t": t, "ids": ids}
    V().FORCE = None


def _camera(sc, at, pitch=80.0):
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.location, cam.rotation_euler, cam.data.lens = at, (math.radians(pitch), 0.0, 0.0), 35.0
    return cam


def _copies(sc, lid) -> tuple:
    """(places, scales) of a layer's plants as the 3D view's depsgraph has them."""
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    got = [(tuple(d.matrix_world.translation), tuple(d.matrix_world.to_scale())) for d in dg.object_instances
           if d.is_instance and d.parent is not None and d.parent.original.get(MS().TAG) == lid]
    return np.array([g[0] for g in got]).reshape(-1, 3), np.abs(np.array([g[1] for g in got])).reshape(-1, 3)


def test_a_render_draws_what_numpy_says(site):
    """The group "FR scatter" with ``Big`` on, culled to a camera with a short lens on a small picture (so that a 600 m
    site is far enough for trees to thin out): which plants, how wide, those outside the picture too."""
    sc, lid = site["scene"], site["ids"][0]
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 160, 90, 100
    eye = np.array((0.0, -290.0, 30.0))
    _camera(sc, tuple(eye))
    MS().update_picture(sc)
    V().FORCE = True
    MS().set_view(sc, cull_in_view=True)                        # the 3D view shows what a render keeps
    assert not V().squares(sc)
    P, W = _copies(sc, lid)
    live = MS().live(sc)
    p = live.layer_points(lid)
    ly = live.layer(lid)
    begin, gone = V().thin(sc, live, ly, p)
    X = np.stack([p["x"], p["y"], p["z"]], 1)
    dist = np.linalg.norm(X - eye, axis=1) * MS().PICTURE / 160.0
    a = np.arctan2(np.abs(p["x"] - eye[0]), p["y"] - eye[1])    # well inside / well outside the picture's width
    half = math.atan(18.0 / 35.0)
    ins, outs = (a < half - 0.12) & (dist > 2500), (a > half + 0.35)
    outs &= (np.linalg.norm(X - eye, axis=1) > MS().RING + 2) & (np.abs(p["y"] - eye[1]) > 40)    # (level with the camera: seen)
    want = np.zeros(len(X), bool)
    wide = np.ones(len(X))
    for sel, k in ((ins, 1.0), (outs, C.AWAY)):
        on, wider, left = C.shown(dist[sel] * k, begin[sel], gone[sel])
        want[sel], wide[sel] = on, wider * left
    from mathutils import kdtree
    kd = kdtree.KDTree(len(P))
    for n, q in enumerate(P):
        kd.insert(q, n)
    kd.balance()
    hit = np.array([kd.find(q)[1:] for q in X])
    drawn = hit[:, 1] < 0.02
    sure = (ins | outs) & (np.abs(dist * np.where(outs, C.AWAY, 1.0) / gone - 1.0) > 1e-3)
    assert sure.sum() > 1000 and 0.05 < want[sure].mean() < 0.95
    assert np.array_equal(drawn[sure], want[sure])
    s = sure & want
    made = W[hit[s, 0].astype(int), 0]
    assert np.allclose(made, np.abs(p["scale"] * p["wide"])[s] * wide[s], rtol=2e-3, atol=1e-3)
    assert want[outs].mean() < 0.5 * want[ins].mean()                       # what nobody sees is thinned out more
    assert want[outs].sum() > 20                                            # … but it is there, for shadows


def _faces(sc) -> int:
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    return sum(len(ob.evaluated_get(dg).data.polygons) for ob in V().squares(sc).values())


def test_the_squares_show_every_plant_once(site):
    sc = site["scene"]
    V().FORCE = True
    assert V().sync(sc)
    assert len(V().squares(sc)) > 50
    eye, focal = (0.0, 0.0, 25.0), 1300.0
    V().settle(sc, eye, focal)
    want = 0
    live = MS().live(sc)
    for ly in live.layers:
        p = live.layer_points(ly.id)
        d = np.linalg.norm(np.stack([p["x"], p["y"], p["z"]], 1).astype(np.float32) - np.float32(eye), axis=1)
        own = 1 - C.OWN + np.float32(np.modf(np.float32(p["yaw"]) * np.float32(11.3))[0]) * 2 * C.OWN
        near = p["tall"] * S.KINDS[ly.kind].height * focal / d > own * C.NEAR_POINTS
        faces = np.array([len(PS.shape(ly.kind, v, "VIEW").arrays()[2]) for v in range(S.KINDS[ly.kind].variants)])
        begin, gone = V().thin(sc, live, ly, p)
        on = C.shown(d * C.FOCAL * C.VIEW_POINTS / C.LEAST_POINTS / focal, begin, gone)[0]
        want += int(faces[p["var"][near]].sum()) + 8 * int((on & ~near).sum())
        assert near.any() and (~near).any()
    assert abs(_faces(sc) - want) <= 60                                     # (a plant or two on the very limit: 32 bits)
    assert not len(_copies(sc, site["ids"][0])[0])                          # the layer itself draws nothing beside them
    # an eye that moves a little: a few squares, and the same picture as worked out from nothing
    n = V().settle(sc, (6.0, 0.0, 25.0), focal)
    assert 0 < n < len(V().squares(sc)) / 2
    assert V().settle(sc, (6.0, 0.0, 25.0), focal) == 0


def test_only_the_painted_square_is_written_again(site):
    sc = site["scene"]
    V().FORCE = True
    V().sync(sc)
    assert V().TIMES["squares_written"] > 50
    n = MS().count(sc, site["ids"][1])
    MT().current(sc).channel_dab(S.PREFIX + site["ids"][1], 100.0, 100.0, 5.0, 1.0, True)
    MT().update(sc)
    assert MS().count(sc, site["ids"][1]) < n
    assert 1 <= V().TIMES["squares_written"] <= 4
    total = sum(len(ob.data.vertices) for ob in V().squares(sc).values())
    assert total == sum(MS().count(sc, i) for i in site["ids"])
    # a layer switched off in the view is in no square
    from fresing_render.blender import ops_maker_scatter as P
    P.set_shown(sc, site["ids"][1], False)
    assert sum(len(ob.data.vertices) for ob in V().squares(sc).values()) == MS().count(sc, site["ids"][0])
    P.set_shown(sc, site["ids"][1], True)
    MS().set_view(sc, full_in_view=True)                                    # the plants themselves: no squares
    assert not V().squares(sc) and len(_copies(sc, site["ids"][0])[0]) == MS().count(sc, site["ids"][0])
    MS().set_view(sc, full_in_view=False)
    assert V().squares(sc)
    MS().remove_layer(sc, site["ids"][0])
    MS().remove_layer(sc, site["ids"][1])
    assert not any(len(ob.data.vertices) for ob in V().squares(sc).values())


def test_nothing_of_it_is_in_the_saved_project(site, tmp_path):
    sc = site["scene"]
    small, large = tmp_path / "small.blend", tmp_path / "large.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(small), copy=True, compress=True)
    V().FORCE = True
    V().sync(sc)
    for idb in V()._ours():
        idb.is_runtime_data = False                                         # as after an undo
    bpy.ops.wm.save_as_mainfile(filepath=str(large), compress=True)
    assert large.stat().st_size < small.stat().st_size + 20_000
    places = {k: len(ob.data.vertices) for k, ob in V().squares(sc).items()}
    V().FORCE = None
    bpy.ops.wm.open_mainfile(filepath=str(large))
    sc = bpy.context.scene
    assert not V()._ours() and not [o for o in bpy.data.objects if "woods" in o.name]
    assert not [c for c in bpy.data.collections if "woods" in c.name]
    assert len(_copies(sc, site["ids"][0])[0]) == MS().count(sc, site["ids"][0]) > 1000     # drawn as ever again
    V().FORCE = True
    bpy.ops.wm.open_mainfile(filepath=str(large))
    assert {k: len(ob.data.vertices) for k, ob in V().squares(bpy.context.scene).items()} == places


def test_a_small_site_has_none_of_it(site):
    sc = site["scene"]
    assert not V().big(sc) and not V()._ours()
    for ob in MS().layer_objects(sc).values():
        assert not MS().get_input(ob.modifiers[MS().MOD], "Big") and "fr_gone" not in ob.data.attributes
        assert not MS().get_input(ob.modifiers[MS().MOD], "Hide in view")


def test_a_render_in_the_background_makes_no_squares_until_quick_look(site):
    """Without a window the layers draw nothing in the view (memory), and Quick look's drawing gets its squares."""
    sc = site["scene"]
    cam = _camera(sc, (0.0, -200.0, 20.0))
    old = V().big
    V().big = lambda scene: True                                            # (``FORCE`` would stand for a window too)
    try:
        assert V().sync(sc) and not V().squares(sc) and not len(_copies(sc, site["ids"][0])[0])
        assert V().settle_camera(sc, 1280) == len(V().squares(sc)) > 50
        eyes = {tuple(V()._sock(ob.modifiers[V().MOD], "Eye").value) for ob in V().squares(sc).values()}
        assert eyes == {tuple(cam.location)} and _faces(sc) > 1000
    finally:
        V().big = old
