"""Task 0814: bushes, trees and grass that look real – every leaf sits on a twig in every kind, shape and version; the
light version is the same plant (outline, leaf area) and never a ball; kinds differ; the foot of a trunk is wide; a
file from before gets the new shapes and keeps its places; the colour is the plant's own, whatever the camera shows.

    ~/venv/bin/python -m pytest -q tests/test_plants_real_0814.py
"""

from __future__ import annotations

import numpy as np
import pytest

from fresing_render.core import plant_shapes as P
from fresing_render.core import scatter as S

LEAFY = [(k, v) for k in ("bush", "broadleaf", "conifer") for v in range(S.KINDS[k].variants)]


def _leaf_faces(b):
    """(points, one face per leaf half / needle, that face's first and last corner – a leaf's foot is one of them –, its
    length) of a shape."""
    V = b.verts()
    names = sorted({m for m in b.m if m.startswith(("leaf", "needles"))})
    F = np.concatenate([f for f in b.of(*names)])
    ends = V[F[:, 0]], V[F[:, -1]]
    length = np.linalg.norm(V[F].max(1) - V[F].min(1), axis=1)
    return V, F, ends, length


def _wood_points(b, gap=0.012):
    """Points along the edges of the wood that is drawn, ``gap`` m apart at most."""
    V = b.verts()
    out = []
    for f in b.of("bark", "bark_red", "bark_birch", "bark_pine"):
        for i in range(f.shape[1]):
            a, c = V[f[:, i]], V[f[:, (i + 1) % f.shape[1]]]
            n = np.ceil(np.linalg.norm(c - a, axis=1) / gap).astype(int) + 1
            k = np.repeat(np.arange(len(a)), n)
            t = (np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n)) / np.repeat(np.maximum(n - 1, 1), n)
            out.append(a[k] + (c - a)[k] * t[:, None])
    return np.concatenate(out)


@pytest.mark.parametrize("lod", ["DETAILED", "LIGHT"])
@pytest.mark.parametrize("kind,variant", LEAFY)
def test_no_leaf_is_further_from_a_twig_than_its_own_length(kind, variant, lod):
    """The owner's fault: leaves hanging loose in the air (840 strewn round six straight twigs)."""
    pytest.importorskip("bpy")
    from mathutils import kdtree
    b = P.shape(kind, variant, lod)
    _V, F, ends, length = _leaf_faces(b)
    assert len(F) > 800
    rng = np.random.default_rng(1)
    pick = rng.choice(len(F), min(4000, len(F)), replace=False)
    W = _wood_points(b, 0.02 if kind == "bush" else 0.05)
    # only wood near the picked leaves matters: a tree of all of it, thinned to one point a small cube
    size = 0.01 if kind == "bush" else 0.025
    W = W[np.unique(np.floor(W / size).astype(np.int64), axis=0, return_index=True)[1]]
    tree = kdtree.KDTree(len(W))
    for i, w in enumerate(W.tolist()):
        tree.insert(w, i)
    tree.balance()
    d = np.min([[tree.find(p)[2] for p in e[pick].tolist()] for e in ends], axis=0)
    over = d > length[pick]
    assert not over.any(), f"{over.sum()} leaves loose, the worst {d[over].max():.3f} m from a twig"


@pytest.mark.parametrize("kind,variant", LEAFY)
def test_the_light_version_is_the_same_plant(kind, variant):
    """The same height and width, most of the leaf area (its fewer leaves hide each
    other less: the picture is as full, measured 0.98-1.09), leaves all over – no ball, no cone."""
    a, b = P.shape(kind, variant, "DETAILED"), P.shape(kind, variant, "LIGHT")
    area = []
    for x in (a, b):
        V = x.verts()
        F = _leaf_faces(x)[1]
        q = V[F]
        area.append(0.5 * np.linalg.norm(np.cross(q[:, 2] - q[:, 0], q[:, -1] - q[:, 1]), axis=1).sum())
    assert 0.70 < area[1] / area[0] < 1.2, area
    A, B = a.verts(), b.verts()
    tall = np.ptp(A[:, 2])
    assert np.abs(A.max(0) - B.max(0)).max() < 0.06 * tall and np.abs(A.min(0) - B.min(0)).max() < 0.06 * tall
    assert b.tris < (0.3 if kind == "bush" else 0.55) * a.tris


def test_kinds_differ_and_reach_the_ground():
    height, width = [], []
    for v in range(3):
        V = P.shape("bush", v).verts()
        low = V[V[:, 2] < 0.15]
        assert np.hypot(low[:, 0], low[:, 1]).max() > 0.3                   # leaves down to the ground
        assert V[:, 2].min() > -0.2
        height.append(V[:, 2].max())
        width.append(np.percentile(np.hypot(V[:, 0], V[:, 1]), 95) * 2)
    round_, upright, low = (h / w for h, w in zip(height, width))
    assert upright > 1.2 * round_ and low < 0.75 * round_
    mats = {tuple(sorted(set(P.shape(k, v).m))) for k, v in LEAFY}
    assert len(mats) == 3 + 3 + 2


@pytest.mark.parametrize("kind,variant", [(k, v) for k, v in LEAFY if k != "bush"])
def test_a_trunk_widens_at_its_foot(kind, variant):
    b = P.shape(kind, variant)
    V = b.verts()[np.unique(np.concatenate([f.ravel() for f in b.of("bark", "bark_birch", "bark_pine")]))]

    def radius(z, near):
        s = V[(np.abs(V[:, 2] - z) < near) & (np.hypot(V[:, 0], V[:, 1]) < 0.6)]
        r = np.hypot(*(s[:, :2] - np.median(s[:, :2], axis=0)).T)
        return np.sort(r)[:12].mean()               # the trunk's own ring: a low branch's points lie further out
    assert radius(0.0, 0.06) > 1.3 * radius(1.2, 0.36)


def test_grass_differs_and_has_dry_blades():
    tall = [P.shape("grass", v).verts()[:, 2].max() for v in range(S.KINDS["grass"].variants)]
    assert max(tall) > 1.8 * min(tall)
    dry = [float((P.shape("grass", v).arrays()[5] < P.DRY_GRASS).mean()) for v in range(S.KINDS["grass"].variants)]
    assert min(dry) < 0.15 and 0.25 < max(dry) < 0.9


# ------------------------------------------------------------------------------------------------ in Blender


@pytest.fixture(scope="module")
def blender():
    bpy = pytest.importorskip("bpy")
    import fresing_render
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    yield bpy
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


def _site(bpy):
    from fresing_render.blender import maker_scatter as MS, maker_terrain as M, workspaces
    bpy.ops.wm.read_homefile(use_empty=True)
    workspaces.use_all(bpy.context.scene)
    M.forget()
    MS.forget()
    M.make(bpy.context.scene, 100.0, 100.0, 0.5)
    return bpy.context.scene, MS


def test_an_older_file_keeps_its_places_and_gets_todays_shapes(blender, tmp_path):
    bpy = blender
    sc, MS = _site(bpy)
    bush, grass = MS.add_layer(sc, "bush").id, MS.add_layer(sc, "grass").id
    MS.paint(sc, bush, 0.0, 0.0, 25.0)
    want = {k: v.copy() for k, v in MS.layer_points(sc, bush).items()}
    # the file as an older app leaves it: three shapes a kind, its version 1, plain materials, the old node groups
    root = next(c for c in bpy.data.collections if c.get(MS.SHAPES_TAG) is not None)
    root[MS.SHAPES_TAG] = 1
    for col in root.children:
        for ob in sorted(col.objects, key=lambda o: o.name)[3:]:
            bpy.data.meshes.remove(ob.data)
    for m in bpy.data.materials:
        if m.name.startswith("FR plant "):
            del m["fr_version"]
            m.node_tree.nodes.clear()
    for n in (MS.GROUP, MS.GRASS_GROUP):
        bpy.data.node_groups[n]["fr_version"] = 1
    mod = MS.layer_object(sc, bush).modifiers[MS.MOD]
    MS.set_input(mod, "LOD", 35.0)
    MS.set_view(sc, cull_in_view=True)
    path = str(tmp_path / "older.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    got = MS.layer_points(sc, bush)
    assert all(np.array_equal(want[k], got[k]) for k in want)
    for col in MS.kind_sources(sc, "bush"):
        assert len(col.objects) == S.KINDS["bush"].variants and all(len(o.data.vertices) for o in col.objects)
    assert len(MS.grass_clumps(sc).objects) == S.KINDS["grass"].variants
    mod = MS.layer_object(sc, bush).modifiers[MS.MOD]
    assert MS.get_input(mod, "LOD") == S.KINDS["bush"].lod and MS.get_input(mod, "Cull in view") is True
    assert MS.get_input(MS.layer_object(sc, grass).modifiers[MS.GRASS_MOD], "Terrain") is not None
    assert all(len(m.node_tree.nodes) > 3 for m in bpy.data.materials if m.name.startswith("FR plant leaf"))
    root = next(c for c in bpy.data.collections if c.get(MS.SHAPES_TAG) is not None)
    assert root[MS.SHAPES_TAG] == MS.SHAPES_VERSION and MS.renew_shapes() == 0


def test_a_plants_colour_is_its_own_and_reaches_the_material(blender):
    """The copies carry ``fr_yaw`` (the materials' chance number), the shapes' faces ``fr_leaf``."""
    bpy = blender
    sc, MS = _site(bpy)
    ly = MS.add_layer(sc, "bush")
    MS.paint(sc, ly.id, 0.0, 0.0, 25.0)
    g = MS.add_layer(sc, "grass")
    MS.paint(sc, g.id, 0.0, 0.0, 40.0)
    cam = bpy.data.objects.new("C", bpy.data.cameras.new("C"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.location, cam.rotation_euler = (0.0, -10.0, 2.0), (1.4, 0.0, 0.0)
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    for lid, names in ((ly.id, ("fr_yaw",)), (g.id, ("fr_yaw", "fr_dry"))):
        geo = MS.layer_object(sc, lid).evaluated_get(dg).evaluated_geometry()
        pc = geo.instances_pointcloud()
        for n in names:
            a = np.zeros(len(pc.attributes[n].data))
            pc.attributes[n].data.foreach_get("value", a)
            assert len(a) > 10 and np.ptp(a) > 0.2, n
    me = MS.kind_sources(sc, "bush")[0].objects[0].data
    a = np.zeros(len(me.polygons))
    me.attributes[MS.LEAF_ATTR].data.foreach_get("value", a)
    assert np.ptp(a) > 0.9
    m = bpy.data.materials["FR plant leaf_hawthorn"]
    kinds = {(n.attribute_type, n.attribute_name) for n in m.node_tree.nodes if n.bl_idname == "ShaderNodeAttribute"}
    assert ("INSTANCER", "fr_yaw") in kinds and ("GEOMETRY", MS.LEAF_ATTR) in kinds
