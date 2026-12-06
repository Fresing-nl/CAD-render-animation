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


# ---------------------------------------------------------------------------------------------------------------------
# task 0544 (Lifting G2p): the shapes G1 had none for

def _odd_edges(m) -> int:
    """Edges not shared by an even number of triangles: 0 for a closed solid."""
    T = m.tris
    e = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), axis=1)
    _, c = np.unique(e, axis=0, return_counts=True)
    return int((c % 2).sum())


@pytest.mark.parametrize("name", list(SH.items_0544()))
def test_new_shapes_are_valid_closed_meshes(name):
    m = SH.items_0544()[name]
    assert np.isfinite(m.verts).all() and m.tris.min() >= 0 and m.tris.max() < len(m.verts)
    assert all(len(set(t)) == 3 for t in m.tris.tolist())
    a = np.linalg.norm(np.cross(m.verts[m.tris[:, 1]] - m.verts[m.tris[:, 0]],
                                m.verts[m.tris[:, 2]] - m.verts[m.tris[:, 0]]), axis=1)
    assert (a > 0).all()                                              # no normal of NaN
    if name.startswith("crane hook block"):                           # G1's eye hook has 16 open edges of its own
        assert _odd_edges(m) == _odd_edges(SH.hook(1.0, True, "eye_latch"))
    else:
        assert _odd_edges(m) == 0
    assert 200 <= m.triangles <= 20000


def test_new_shapes_triangle_counts_are_stable():
    counts = {k: m.triangles for k, m in SH.items_0544().items()}
    assert counts == {"crane hook block 20 t": 1976, "fixed point 5 t": 464, "in-line swivel 5 t": 1056,
                      "wire rope leg 16 mm, 1 m": 1576, "round sling 2 t, 1 m": 636,
                      "spreader beam, 2 bottom padeyes": 1748, "spreader frame, 4 bottom padeyes": 3484,
                      "welded padeye 5 t": 440, "group: 4 legs 10 mm": 18416}


@pytest.mark.parametrize("make", [SH.crane_hook_block, SH.fixed_point, SH.swivel, SH.padeye,
                                  lambda w: SH.round_sling(w, 1.0)])
def test_new_shapes_grow_with_their_wll(make):
    small, big = make(2.0), make(50.0)
    assert np.ptp(big.verts, 0).max() > np.ptp(small.verts, 0).max() * 1.2


def test_wire_leg_and_round_sling_lengths():
    w = SH.wire_leg(16.0, 1.0)
    assert w.points["top"][2] - w.points["bottom"][2] == pytest.approx(1.0, abs=1e-9)
    assert np.ptp(w.verts[:, 2]) > 1.0
    assert np.ptp(SH.wire_leg(32.0, 1.0).verts[:, 0]) > np.ptp(w.verts[:, 0])   # a thicker rope, bigger eyes
    s = SH.round_sling(2.0, 1.0)
    assert s.points["top"][2] - s.points["bottom"][2] == pytest.approx(1.0)
    assert np.ptp(s.verts[:, 1]) < np.ptp(s.verts[:, 0])              # pressed flat: thinner than wide


def test_spreader_beam_or_frame_by_its_padeyes():
    beam = SH.spreader([[-0.8, 0.0], [0.8, 0.0]], 10.0)
    frame = SH.spreader([[-1.0, -0.6], [1.0, -0.6], [1.0, 0.6], [-1.0, 0.6]], 10.0)
    assert np.ptp(frame.verts[:, 1]) > 1.2 > np.ptp(beam.verts[:, 1])
    assert np.ptp(beam.verts[:, 0]) > 1.6
    four = SH.spreader([[x, 0.0] for x in (-0.8, -0.3, 0.3, 0.8)], 10.0)
    assert four.triangles > beam.triangles                            # two more padeyes underneath
    big = SH.spreader([[-0.8, 0.0], [0.8, 0.0]], 10.0, padeye_t=40.0)
    assert np.ptp(big.verts[:, 2]) > np.ptp(beam.verts[:, 2])


def test_padeye_hole_and_hook_block_proportions():
    p = SH.padeye(5.0)
    assert p.points["eye"][2] > 0 and p.verts[:, 2].min() == pytest.approx(0.0, abs=1e-9)
    hb = SH.crane_hook_block(20.0)
    hook_h = SH.hook(0.028 * 20.0 ** 0.4).verts[:, 2].max() - SH.hook(0.028 * 20.0 ** 0.4).verts[:, 2].min()
    block_h = hb.verts[:, 2].max() - 3.25 * 0.028 * 20.0 ** 0.4
    assert 0.6 < hook_h / block_h < 1.6                               # study 0503: the hook no longer small beside it
    fx = SH.fixed_point(5.0)
    assert fx.points["eye"][2] < 0                                    # the padeye hangs under the beam


def test_group_set_legs():
    assert SH.group_set(4).triangles > SH.group_set(2).triangles > SH.group_set(1).triangles
    assert np.ptp(SH.group_set(4).verts[:, 0]) > np.ptp(SH.group_set(1).verts[:, 0]) * 2   # legs spread


def test_hand_chain_is_thick_enough_to_read():
    h = SH.hand_chain(0.30, 0.010, 0.11)
    assert np.ptp(h.verts[:, 0]) == pytest.approx(0.11 + 3.35 * 0.010, abs=0.01)
    assert np.ptp(h.verts[:, 2]) > 0.30
