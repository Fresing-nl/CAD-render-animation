"""1054h. Invisible savings must survive disk reads and leave all visible attributes alone."""
import bpy  # noqa: F401
import numpy as np

from fresing_render.core import plant_close
from fresing_render.core.vehicles import bake, kit
from tools import model_weights as weights


def test_count_repeated_placements_and_far_lamps():
    a = dict(V=np.zeros((12, 3), "f4"), lamp_T=np.zeros((2, 3), "i4"))
    assert weights.count([("wheel", *weights.measured(a))] * 4) == (24, 6, 168, 1, 4)


def test_one_tip_per_leaf_half():
    b = plant_close.CloseBuf()
    xyz = np.eye(3)
    plant_close.blades(b, np.zeros((2, 3)), np.tile(xyz[0], (2, 1)), np.tile(xyz[2], (2, 1)),
                       np.ones(2), .2, "leaf", np.array([.25, .6]), np.random.default_rng(1), 4)
    v, corners, sizes, _, _, _ = b.arrays()
    assert len(np.unique(corners)) == len(v) == 36
    assert b.tris == 28 and len(b.corners()) == sizes.sum()
    # Two distinct tips at the same place keep the fold sharp.
    assert np.array_equal(v[16], v[17]) and np.array_equal(v[34], v[35])


def test_rest_and_empty_fields_are_shared_even_after_loading(tmp_path):
    p = kit.rbox("Box", "body", (2, 3, 4))
    a, names = bake._arrays([p], kit.Model([p]), {})
    path = str(tmp_path / "piece.npz")
    bake.save(path, {"near": a, "meta": {"names": {"near": names}}})
    for got in [a, bake.load(path)["near"]]:
        assert np.shares_memory(got["rest"], got["V"])
        assert got["uv"].strides[0] == 0 and not got["uv"].any()
        assert weights.size(got.values()) < .8 * sum(q.nbytes for q in got.values())
        for key in a:
            assert got[key].tobytes() == a[key].tobytes()
    p.uv = np.ones((len(p.V), 2))
    p.uv[-1] = (.1, .2)
    a, _ = bake._arrays([p], kit.Model([p]), {id(p): p.V + 1})
    assert np.array_equal(a["rest"], (p.V + 1).astype("f4"))
    assert np.array_equal(a["uv"], p.uv.astype("f4"))
    assert not np.shares_memory(a["rest"], a["V"])
