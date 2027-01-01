"""Task 1035a: walls, stones, ice and their looks as objects in Blender (the bpy module)."""

SECS = 24      # until a run has recorded it (task 1022)
import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import mountain_places as P
from fresing_render.blender import mountain_pieces as MP
from fresing_render.core import mountain_kinds as MK
from fresing_render.core import mountain_shape as MS
from fresing_render.core import mountain_walls as MW


@pytest.fixture(scope="module")
def alps():
    pl = P.make("high_alps", 1, 2600.0, up=900.0)
    sh = MS.Shape(MS.Measured(pl.z, pl.x0, pl.y0, pl.step, pl.ice), "high_alps", pl.lat, 7.0)
    return sh, sh.square((-256, -256, 256, 256), 2.0)


@pytest.fixture(autouse=True)
def empty():
    bpy.ops.wm.read_factory_settings(use_empty=True)


@pytest.mark.parametrize("kind", list(MK.KINDS))
def test_every_kind_has_its_looks_without_a_broken_link(kind):
    for mat in (MP.material(kind), MP.material(kind, loose=True)):
        assert all(ln.is_valid for ln in mat.node_tree.links)
        out = next(n for n in mat.node_tree.nodes if n.type == "OUTPUT_MATERIAL")
        assert out.inputs["Surface"].is_linked
    ng = MP.group(kind)
    from fresing_render.blender import ground_looks as GL
    assert [i.name for i in ng.interface.items_tree] == [n for n, _k in (*GL.OUTS, *GL.FAR)]
    end = next(n for n in ng.nodes if n.type == "GROUP_OUTPUT")
    assert all(s.is_linked for s in end.inputs if s.name)
    assert MP.material(kind) is MP.material(kind) and MP.group(kind) is ng       # one per kind in a file


def test_a_wall_becomes_one_object_and_is_made_again_in_place(alps):
    sh, sq = alps
    m = MW.skin(sh, sq, MW.Fine(base=5.0))
    ob = MP.mesh("wall", m, "high_alps")
    assert len(ob.data.polygons) == m.triangles and not ob.data.validate()
    assert {MP.COVER, MP.WHITE, MP.TONE} <= {a.name for a in ob.data.attributes}
    before = len(bpy.data.meshes)
    again = MP.mesh("wall", m, "high_alps")
    assert again == ob and len(bpy.data.meshes) == before
    lo, hi = np.array(ob.bound_box).min(0), np.array(ob.bound_box).max(0)
    assert np.allclose(lo, m.v.min(0), atol=0.1) and np.allclose(hi, m.v.max(0), atol=0.1)


def test_stones_are_copies_that_cost_nothing(alps):
    sh, _sq = alps
    sq = sh.square((-704, -704, 704, 704), 4.0)
    s = MW.stones(sh, sq)
    ob = MP.stones("stones", s, "high_alps")
    dg = bpy.context.evaluated_depsgraph_get()
    got = [i.matrix_world.copy() for i in dg.object_instances if i.is_instance and i.parent and i.parent.original == ob]
    assert len(got) == len(s) > 3
    at = np.array(sorted(tuple(i.translation) for i in got))
    assert np.allclose(at, np.array(sorted(map(tuple, s.at.astype(np.float32)))), atol=0.01)
    size = sorted(i.to_scale().x for i in got)
    assert np.allclose(size, sorted(s.size), rtol=1e-3)
    assert MP.stones("none", s.some(slice(0, 0)), "high_alps") is None


def test_ice_has_crevasses_and_lies_over_the_lowered_ground():
    n = 60
    y, x = np.mgrid[:n, :n].astype(float)
    z = 3000.0 + 6.0 * y + 0.35 * np.maximum(np.abs(x - 30) - 8, 0) ** 2 + 55.0 * np.tanh((y - 30) / 3.0)     # a trough with a step in it
    m = MS.Measured(z, -900.0, -900.0, 30.0, np.abs(x - 30) < 9)                                              # what the map calls glacier
    sh = MS.Shape(m, "high_alps", 46.5, 8.0)
    sq = sh.square((-512, -512, 512, 512), 4.0)
    assert sq.cover["ice"].max() > 0.95 and sq.cover["ice"][:, 0].max() < 0.05
    ice = MW.glacier(sh, sq, 2.5)
    assert np.isfinite(ice.v).all() and ice.a["white"][:, 3].max() > 0.5
    # the ice tears over the step, not on the level
    torn = ice.a["white"][:, 3] > 0.5
    mid = np.abs(ice.v[:, 0]) < 120
    assert torn[mid & (np.abs(ice.v[:, 1]) < 90)].mean() > 3 * torn[mid & (np.abs(ice.v[:, 1]) > 300)].mean()
    # nowhere does the lowered ground come through
    g = MS.Measured(sq.h - ice.under, sq.rect[0], sq.rect[1], sq.step)
    in_ = sq.at(sq.cover["ice"], ice.v[:, 0], ice.v[:, 1]) > 0.98
    in_ &= np.abs(ice.v[:, :2]).max(1) < 512 - 10 * sq.step           # (along the square's edge its rim goes into the ground on purpose: no slit)
    assert in_.sum() > 100000
    low = ice.v[in_, 2] - g.grid(g.z, ice.v[in_, 0], ice.v[in_, 1], "line")
    assert (low > -0.2).mean() > 0.99
    MP.mesh("ice", ice, "high_alps")


def test_every_open_edge_of_the_glacier_runs_into_the_bank():
    y, x = np.mgrid[-10:11, -10:11]
    sh = MS.Shape(MS.Measured(2700. + y*.5, -300., -300., 30., x < 0), "glacial_valley")
    sq = sh.square((-160., -160., 160., 160.), 4.)
    ice = MW.glacier(sh, sq, 3.)
    pairs = np.concatenate([ice.f[:, [i, (i+1) % 3]] for i in range(3)])
    edges, count = np.unique(np.sort(pairs, axis=1), return_counts=True, axis=0)
    lip = ice.v[np.unique(edges[count == 1])]
    bed = sq.at(sq.h - ice.under, lip[:, 0], lip[:, 1])
    assert (lip[:, 2] < bed).all()
