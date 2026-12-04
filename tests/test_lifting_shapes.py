"""Task 0479 (Lifting G1): the gear's shapes from numbers – plain vertex / triangle lists, no Blender."""

import ast
import os

import numpy as np
import pytest

from fresing_render.core import lifting_shapes as SH

CORE = os.path.join(os.path.dirname(__file__), "..", "fresing_render", "core")
NEW = ("lifting_set.py", "lifting_snap.py", "lifting_shapes.py", "lifting_hoist.py", "lifting_gear.py",
       "lifting_library.py", "lifting_hang.py")


@pytest.mark.parametrize("name", NEW)
def test_no_blender_in_the_gear_core(name):
    tree = ast.parse(open(os.path.join(CORE, name), encoding="utf-8").read())
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            assert not any(a.name.split(".")[0] in ("bpy", "mathutils", "bmesh") for a in node.names)
        if isinstance(node, ast.ImportFrom):
            assert (node.module or "").split(".")[0] not in ("bpy", "mathutils", "bmesh")
            assert "blender" not in (node.module or "")


@pytest.mark.parametrize("name", list(SH.items()))
def test_every_item_is_a_valid_closed_mesh(name):
    m = SH.items()[name]
    assert m.verts.ndim == 2 and m.verts.shape[1] == 3 and np.isfinite(m.verts).all()
    assert m.tris.ndim == 2 and m.tris.shape[1] == 3 and m.tris.dtype.kind == "i"
    assert m.tris.min() >= 0 and m.tris.max() < len(m.verts)
    assert all(len(set(t)) == 3 for t in m.tris.tolist())          # no degenerate index triples
    assert 100 <= m.triangles <= 3000                               # light enough to instance by the hundred
    size = m.verts.max(0) - m.verts.min(0)
    assert size.max() < 1.5 and size.min() > 0.001                 # metres, a real item's size


def test_triangle_counts_are_stable():
    counts = {k: m.triangles for k, m in SH.items().items()}
    assert counts["chain link 10 mm"] == 352
    assert counts["bow shackle 4.75 t, safety pin"] == 1428
    assert counts["manual chain hoist CH-5"] == 612


def test_chain_link_proportions():
    d = 0.010
    m = SH.chain_link(d)
    size = m.verts.max(0) - m.verts.min(0)
    assert size[2] == pytest.approx(3.0 * d + 2 * d, rel=0.02)     # inside 3 d + the bar both ends
    assert size[0] == pytest.approx(1.35 * d + 2 * d, rel=0.02)
    assert np.allclose(m.points["top"], [0, 0, 1.5 * d])


def test_chain_along_one_link_per_pitch_alternating():
    d = 0.010
    Ms = SH.chain_along([0, 0, 0], [0, 0, -1.0], d)
    assert len(Ms) == int(1.0 / (3 * d))
    for a, b in zip(Ms, Ms[1:]):
        assert np.linalg.norm(b[:3, 3] - a[:3, 3]) == pytest.approx(3 * d)
        assert abs(float(a[:3, 0] @ b[:3, 0])) < 1e-9                # every other turned 90°
    moved = SH.chain_along([0, 0, 0], [0, 0, -1.0], d, phase=0.01)
    assert moved[0][2, 3] == pytest.approx(Ms[0][2, 3] - 0.01)
    assert SH.chain_along([0, 0, 0], [0, 0, 0], d) == []


def test_chain_tube_carries_along():
    m = SH.chain_tube(1.0, 0.010)
    assert m.attrs["along"].shape == (len(m.verts),)
    assert m.attrs["along"].min() == 0.0 and m.attrs["along"].max() == pytest.approx(1.0)


def test_shackle_points_and_styles():
    bow = SH.shackle_of(4.75, "bow", "safety")
    d = SH.shackle_of(4.75, "d", "screw")
    assert bow.triangles != d.triangles
    assert bow.verts[:, 0].max() - bow.verts[:, 0].min() > 0.02     # the pin spans the jaw along x
    assert bow.verts[:, 2].max() > 0.05                              # the bow's crown towards +z
    M = np.eye(4)
    M[:3, 3] = [1.0, 2.0, 3.0]
    moved = bow.moved(M)
    assert np.allclose(moved.verts - bow.verts, [1.0, 2.0, 3.0])


def test_bigger_numbers_bigger_shapes():
    small, big = SH.shackle_of(2.0), SH.shackle_of(17.0)
    assert np.ptp(big.verts, 0).max() > np.ptp(small.verts, 0).max()
    assert np.ptp(SH.hoist(0.90, 20.0).verts, 0)[2] > np.ptp(SH.hoist(0.27, 0.5).verts, 0)[2]
    assert np.ptp(SH.beam_clamp(0.300, 0.02).verts, 0).max() > np.ptp(SH.beam_clamp(0.080, 0.01).verts, 0).max()
