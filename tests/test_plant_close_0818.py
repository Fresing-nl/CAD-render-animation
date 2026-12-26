"""The close-up form of the plants (task 0818c round 2): the same tree at the same place, within its triangles, every leaf on its
twig, roots and fallen leaves on the ground – and today's shapes untouched."""
import numpy as np
import pytest

from fresing_render.core import plant_close as C
from fresing_render.core import plant_sets as S

_MADE = {}


def made(name, v=0):
    if (name, v) not in _MADE:
        _MADE[name, v] = C.shape(name, v)
    return _MADE[name, v]


def leaf_points(b, mats):
    V = b.verts()
    return V[np.unique(np.concatenate([f.ravel() for f in b.of(*mats)]))]


@pytest.mark.parametrize("name", C.READY)
@pytest.mark.parametrize("v", range(4))
def test_within_its_triangles_and_whole(name, v):
    b = made(name, v)
    assert 200_000 < b.tris <= C.MOST == 600_000
    V = b.verts()
    assert np.isfinite(V).all()
    deep, tone = b.points()
    assert len(deep) == len(tone) == b.n and 0 <= deep.min() and deep.max() <= 1
    assert len(b.corners()) == sum(f.size for f, _m, _u in b._f)
    assert max(int(f.max()) for f, _m, _u in b._f) < b.n


@pytest.mark.parametrize("name", C.READY)
def test_the_same_tree_as_its_near_version(name):
    """Changing the level moves nothing: the trunk at breast height, the crown's outline and its top stay."""
    p = S.plants()[name]
    a, b = S.shape(name, 1, "DETAILED"), made(name, 1)
    bark, leaf = p.grow.get("bark", "bark_palm"), p.grow.get("mat", "leaf_palm")

    def stem(x):
        V = leaf_points(x, (bark,))
        V = V[np.abs(V[:, 2] - 1.4) < 0.45]
        return V[np.hypot(V[:, 0], V[:, 1]) < 3.0][:, :2]
    if name != "kapok":                                        # its buttresses reach over breast height
        assert np.abs(stem(a).mean(0) - stem(b).mean(0)).max() < 0.10
    A, B = leaf_points(a, (leaf,)), leaf_points(b, (leaf,))
    B = B[B[:, 2] > 1.0]                                       # without the fallen ones
    A = A[A[:, 2] > 1.0]
    size = np.ptp(A, 0)
    for q in (1, 99):                                          # its outline (its points lie closer where a person stands)
        assert np.abs(np.percentile(A, q, 0) - np.percentile(B, q, 0)).max() < 0.08 * size.max(), q
    assert abs(A[:, 2].max() - B[:, 2].max()) < 0.05 * size.max()


@pytest.mark.parametrize("name", ("umbrella_acacia", "river_red_gum"))
def test_every_leaf_sits_near_wood(name):
    import bpy  # noqa: F401  (brings mathutils)
    from mathutils.kdtree import KDTree
    b = made(name)
    p = S.plants()[name]
    W = leaf_points(b, (p.grow["bark"],))
    L = leaf_points(b, (p.grow["mat"],))
    L = L[L[:, 2] > 1.0]
    tree = KDTree(len(W))
    for i, w in enumerate(W):
        tree.insert(w, i)
    tree.balance()
    far = [tree.find(x)[2] for x in L[:: max(len(L) // 3000, 1)]]
    assert max(far) < 1.6 * p.grow.get("leaf", 0.1) * 1.4 + 0.10


@pytest.mark.parametrize("name", C.READY)
def test_roots_and_fallen_leaves_follow_the_ground(name):
    def slope(x, y):
        return 0.25 * np.asarray(x) + 0.05 * np.sin(np.asarray(y) * 2)
    b = C.shape(name, 0, slope)
    p = S.plants()[name]
    leaf = p.grow.get("mat", "leaf_palm")
    V = leaf_points(b, (leaf,))
    over = V[:, 2] - slope(V[:, 0], V[:, 1])
    fallen = over[over < 0.6]
    assert len(fallen) > 200
    assert fallen.min() > -0.01 and np.percentile(fallen, 90) < 0.25
    assert abs(made(name).tris - b.tris) < 100                   # the same plant, only settled


def test_no_two_leaves_alike_and_some_dry():
    b = made("river_red_gum")
    u = np.concatenate([u for f, m, u in b._f if m == "leaf_gum"])
    assert 0.01 < (u < C.DRY).mean() < 0.15
    assert np.unique(np.round(u, 4)).size > 2000


def test_the_same_every_time():
    a, b = C.shape("date_palm", 2), C.shape("date_palm", 2)
    assert np.array_equal(a.verts(), b.verts()) and np.array_equal(a.corners(), b.corners())


def test_words_for_what_there_is_not():
    with pytest.raises(C.CloseError, match="no plant"):
        C.shape("nothing")
    with pytest.raises(C.CloseError, match="has the shapes"):
        C.shape("kapok", 9)
    with pytest.raises(C.CloseError, match="no close-up form yet"):
        C.shape("agave")
    with pytest.raises(C.CloseError, match="several stems"):
        C.shape("banana")


def test_the_bark_has_depth():
    """The relief is in the shape: a gum's, an acacia's trunk is no smooth tube."""
    rng = np.random.default_rng(1)
    a, z = rng.uniform(0, 6.28, 4000), rng.uniform(1.0, 2.5, 4000)
    for name, least in (("umbrella_acacia", 0.010), ("coconut_palm", 0.006), ("kapok", 0.003)):
        c = C.numbers(name)
        h, deep, _t = C.relief(c, np.column_stack([0.2 * np.cos(a), 0.2 * np.sin(a), z]), z, 5, np.full(4000, 0.2), 0.16)
        assert np.ptp(h) > least and deep.max() > 0.6, name


def test_a_mesh_in_blender():
    import bpy
    from fresing_render.blender import plant_close as B
    me = B.mesh("coconut_palm", 0)
    try:
        assert len(me.polygons) == sum(len(f) for f, _m, _u in made("coconut_palm")._f)
        assert not me.validate()
        assert {"fr_uv", "fr_deep", "fr_tone", "fr_leaf"} <= set(me.attributes.keys())
        for m in me.materials:
            assert m.name.startswith("FR plant close ") and m.node_tree.nodes
            assert not any(n.bl_idname in ("ShaderNodeTexImage", "ShaderNodeScript") for n in m.node_tree.nodes)
    finally:
        bpy.data.meshes.remove(me)
