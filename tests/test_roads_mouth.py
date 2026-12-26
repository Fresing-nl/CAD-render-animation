"""Task 0629b: a T-junction at a slant (core/roads.py, no Blender) – the main road's carriageway stays its own, the side
road's ribbon is mitred onto its edge, and the ground faces hidden are all under a ribbon.

    ~/venv/bin/python -m pytest -q tests/test_roads_mouth.py
"""

from __future__ import annotations

import numpy as np
import pytest

from fresing_render.core import roads as R
from fresing_render.core import terrain as T

STREET = ((-62.0, -20.0), (-30.0, -25.0), (0.0, -23.0), (30.0, -27.0), (62.0, -22.0))
SIDE = ((6.0, -62.0), (5.0, -45.0), (2.0, -24.0))


def _t(kind="street"):
    t = T.Terrain.new(128, 128, 0.5)
    t.hills(amp=3.0, scale=35.0, seed=5, keep_flat=0)
    R.add(t, R.new("street", STREET, id="Street"))
    R.add(t, R.new(kind, SIDE, id="Side"))
    R.join(t, "Side", -1, "Street")
    return t


@pytest.fixture(scope="module")
def t():
    return _t()


def test_a_joined_end_holds_the_main_edge_and_edge_in_reads_it(t):
    side, main = t.stamp("Side"), t.stamp("Street")
    pl = side.ends[1]
    assert len(pl) == R.JOIN_LEN == 76
    end = side.line().xy[-1]
    assert R.edge_in(pl, np.array([end[0]]), np.array([end[1]]))[0] == pytest.approx(R.JOIN_IN, abs=1e-3)
    # along the main road's edge, ±6 m of the mouth, the edge reads 0 (the fitted curve follows the main road)
    s0 = main.locate(np.array([end[0]]), np.array([end[1]]), far=1e9)[0][0]
    ss = s0 + np.linspace(-6.0, 6.0, 25)
    P = main.place(ss, np.full(ss.shape, -main.half))
    assert np.abs(R.edge_in(pl, P[:, 0], P[:, 1])).max() < 0.003    # (straight between steps 0.8 m apart)
    with pytest.raises(T.TerrainError):
        R.Road(id="x", kind="street", points=SIDE, ends=((), (1.0,) * 7)).check()


def test_the_main_carriageway_keeps_its_own_surface_round_a_skewed_mouth(t):
    main = t.stamp("Street")
    end = t.stamp("Side").line().xy[-1]
    s0 = main.locate(np.array([end[0]]), np.array([end[1]]), far=1e9)[0][0]
    ss, oo = np.meshgrid(s0 + np.linspace(-8.0, 8.0, 81), -main.half + np.array([0.02, 0.1, 0.3, 0.6, 1.5]))
    P = main.place(ss.ravel(), oo.ravel())
    got = t.height_fine(P[:, 0], P[:, 1])
    own = main.section(ss.ravel(), oo.ravel())
    assert np.abs(got - own).max() < 1e-3


def test_the_side_ribbon_is_mitred_onto_the_main_edge(t):
    side = t.stamp("Side")
    m = R.mesh(side, R.roads(t), t)
    co, u = m["co"].reshape(-1, 3), m["uv"][:, 0]
    end, ue = co[-13:], u[-13:]
    far = R.edge_in(side.ends[1], end[:, 0], end[:, 1])
    carr = np.abs(ue) <= side.half + 1e-6
    assert np.allclose(far[carr], R.JOIN_IN, atol=1e-3)
    assert np.allclose(far[~carr], -R.MITRE_OUT, atol=1e-3)
    st = side.end_mitre(1, ue)
    assert st.min() < side.line().length < st.max()          # a slant: one side shorter, the other longer


def _walk_area(m):
    co, a = m["co"], 0.0
    for f, mat in zip(m["faces"], m["mat"]):
        if mat == R.MAT_WALK:
            q = co[f][:, :2]
            d1, d2 = q[2] - q[0], q[3] - q[1]
            a += 0.5 * abs(d1[0] * d2[1] - d1[1] * d2[0])
    return a


def test_the_main_road_drops_only_pavement_wholly_under_the_side_ribbon(t):
    main, side = t.stamp("Street"), t.stamp("Side")
    alone = R.mesh(main, [main], t)
    joined = R.mesh(main, R.roads(t), t)
    assert _walk_area(joined) < _walk_area(alone) - 5.0        # the mouth: the side road's corridor across the pavement
    co = joined["co"]
    for f, mat in zip(joined["faces"], joined["mat"]):
        if mat != R.MAT_WALK:
            continue
        c = co[f]
        assert not side.cover(c[:, 0], c[:, 1]).all()


@pytest.mark.parametrize("kind", ["street", "road", "lane"])
def test_every_hidden_ground_face_lies_under_a_ribbon(kind):
    """Rays down through every hidden face's middle and corners (2 cm in) meet a ribbon's mesh."""
    t = _t(kind)
    rds = R.roads(t)
    tris = []
    for r in rds:
        m = R.mesh(r, rds, t)
        co = m["co"]
        for f in m["faces"]:
            q = co[f][:, :2]
            tris += [q[[0, 1, 2]], q[[0, 2, 3]]]
    tris = np.array(tris)                                         # (N, 3, 2)

    def covered(px, py):
        a, b, c = tris[:, 0], tris[:, 1], tris[:, 2]
        def side(p, q, x, y):
            return (q[:, 0] - p[:, 0]) * (y - p[:, 1]) - (q[:, 1] - p[:, 1]) * (x - p[:, 0])
        d1, d2, d3 = side(a, b, px, py), side(b, c, px, py), side(c, a, px, py)
        tol = 1e-9
        neg = (d1 < -tol) | (d2 < -tol) | (d3 < -tol)
        pos = (d1 > tol) | (d2 > tol) | (d3 > tol)
        return bool((~(neg & pos)).any())

    n = 0
    for tx, ty in t.tile_ids():
        mask = R.hidden_faces(t, rds, tx, ty)
        if not mask.any():
            continue
        X, Y = t.grid(t.tile_window(tx, ty))
        for j, i in zip(*np.nonzero(mask)):
            x0, y0 = X[j, i], Y[j, i]
            st = t.step
            for px, py in ((x0 + st / 2, y0 + st / 2), (x0 + 0.02, y0 + 0.02), (x0 + st - 0.02, y0 + 0.02),
                           (x0 + 0.02, y0 + st - 0.02), (x0 + st - 0.02, y0 + st - 0.02)):
                assert covered(px, py), (kind, px, py)
            n += 1
    assert n > 500
