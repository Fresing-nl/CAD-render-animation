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


def test_container_ends_inside_castings_stay_out_of_the_mesh():
    from fresing_render.core.boats import ship_frame
    for level in ("near", "close"):
        unit = ship_frame.unit("cargo_box", dict(long=12.19, tall=2.896, kind="dry", tone="box_blue", mark="m0"))
        model = ship_frame.model_of(unit, level)
        by_name = {p.name: p for p in model.parts}
        for label in ("POST", "BEAM", "RAIL", "BAR"):
            p = by_name["CONTAINER " + label]
            assert len(p.T) == (32 if label != "BAR" else 48 if level == "close" else 40)
            assert len(np.unique(p.T)) == len(p.V)
        assert len(by_name["CONTAINER CASTING"].T) == 96
        assert np.allclose(np.ptp(np.concatenate([p.V for p in model.parts]), axis=0), [12.19, 2.438, 2.896])


def test_window_has_no_paired_faces_inside_the_sill():
    from fresing_render.core import building_pieces as pieces
    b = pieces.opening("window", 1.36, 1.55, pieces.CLOSE, {"opens": "casement"})[1].body
    ends = np.cumsum(b.N)
    sill = set()
    for lo, hi, tag in zip(ends - b.N, ends, b.tag):
        if tag in (pieces.WHAT["ledge"], pieces.WHAT["box"]):
            q = tuple(sorted(map(tuple, np.round(b.V[lo:hi], 7))))
            assert q not in sill
            sill.add(q)
    assert sill


def test_join_places_only_one_copy_at_a_time():
    import weakref
    from fresing_render.core.building_pieces.mesh import Mesh, Pack
    from fresing_render.core.building_draw import Drawn, Put
    m = Mesh()
    m.box(0, 1, 0, 1, 0, 1, ("frame", "oak"))
    body = Pack.of(m)
    m.box(1, 2, 1, 2, 1, 2, ("frame", "pine"), leaf=(1, 1, .2))
    part = Pack.of(m)
    live = weakref.WeakSet()

    class Window(Put):
        def placed(self):
            p = super().placed()
            live.add(p)
            assert len(live) <= 2
            return p

    windows = [Window((i,), part, part.looks, (i, i, 0), (0, 1), own=.3, tag=i) for i in range(8)]
    actual = Drawn(3, body, windows, []).whole()
    expected = Pack.join([body] + [Put.placed(w) for w in windows])
    assert actual.looks == expected.looks
    for key in actual.KEYS:
        assert np.array_equal(getattr(actual, key), getattr(expected, key))
    assert actual.D is None and not actual.W[:len(body.N)].any()
    assert np.array_equal(actual.W[len(body.N):], np.tile(part.W, (8, 1)))


def test_saved_window_faces_do_not_change_the_house_detail_cutoff():
    from fresing_render.core import building_pieces as pieces
    from fresing_render.core.building_pieces.mesh import Pack
    b = pieces.opening("window", 1.36, 1.55, pieces.CLOSE, {"opens": "casement"})[1].body
    assert b.allowance() > b.triangles()
    assert Pack.join([b, b.moved((0, 0, 1))]).allowance() == 2 * b.allowance()


def test_plant_face_sizes_and_materials_fit_blender_integers():
    from fresing_render.core.plant_shapes import MeshBuf
    b = MeshBuf()
    b.add(np.eye(3), [[0, 1, 2]], "stem")
    b.add(np.eye(3), [[0, 1, 2]], "leaf")
    _, _, sizes, names, ids, _ = b.arrays()
    assert sizes.dtype == ids.dtype == np.int32
    assert sizes.tolist() == [3, 3] and [names[k] for k in ids] == ["stem", "leaf"]


def test_new_and_reloaded_boats_share_constant_fields(tmp_path):
    from fresing_render.core.boats import bake as boats
    a, _ = boats.arrays([kit.rbox("Box", "steel", (2, 1, 1))])
    path = str(tmp_path / "boat.npz")
    bake.save(path, {"body": a, "meta": {}})
    b = bake.load(path)["body"]
    for key in ("lamp", "mat"):
        assert a[key].strides == b[key].strides == (0,)
        assert np.array_equal(a[key], b[key])


def test_stationary_vertices_are_collected_only_once(monkeypatch):
    p = kit.rbox("Box", "body", (2, 1, 1))
    concatenate = np.concatenate
    calls = []

    def counted(rows, *args, **kwargs):
        if isinstance(rows, list) and rows[0] is p.V:
            calls.append(rows)
        return concatenate(rows, *args, **kwargs)

    monkeypatch.setattr(np, "concatenate", counted)
    a, _ = bake._arrays([p], kit.Model([p]), {})
    assert len(calls) == 1
    assert a["rest"] is a["V"]
