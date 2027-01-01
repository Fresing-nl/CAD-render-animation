"""Potholes, ruts and the fine ground under vehicles (task 0847d), the sums without Blender."""

SECS = 7      # until a run has recorded it (task 1022)

import numpy as np
import pytest

from fresing_render.core import terrain_marks as G
from fresing_render.core import roads as R
from fresing_render.core import terrain as T


def ground():
    t = T.Terrain.new(64, 64)
    t.hills(1.5, 30, 3, 0)
    return t


def test_a_mark_has_its_depth_in_mm_and_the_grid_stays_as_it_was():
    t = ground()
    before = t.h.copy()
    x, y = np.array([5.0, 5.0, 9.0]), np.array([3.0, 3.29, 9.0])
    h = G.height(t, x, y, uneven=False)
    t.add_stamp(G.Potholes("P", ((5.0, 3.0, 0.3, 0.08, 1.0),)))
    d = G.height(t, x, y, uneven=False) - h
    assert -0.0801 < d[0] < -0.06 and abs(d[1]) < 0.02 and d[2] == 0.0
    gx, gy = (v.ravel() for v in np.meshgrid(np.linspace(4.7, 5.3, 61), np.linspace(2.7, 3.3, 61)))
    assert abs(G.marks(t, gx, gy).min() + 0.08) < 0.005                    # as deep as it says at its deepest
    assert np.array_equal(t.h, before)
    t.add_stamp(G.Ruts("R", ((-10.0, -8.0), (10.0, -8.0)), 1.8, 0.35, 0.10, 3))
    u = np.linspace(-6, 6, 60)
    for side in (-0.9, 0.9):
        r = G.marks(t, u, np.full(60, -8.0 + side))
        assert -0.13 < r.min() and r.max() < -0.05 and abs(r.mean() + 0.09) < 0.025
    assert np.abs(G.marks(t, u, np.full(60, -8.0))).max() < 0.01          # nothing between the tracks


@pytest.mark.parametrize("bad", [((0, 0, 0.3, 0.9, 1.0),), ((0, 0, 9.0, 0.1, 1.0),), (), ((0, 0, float("nan"), 0.1, 1.0),)])
def test_a_wrong_pothole_is_refused_in_words(bad):
    with pytest.raises(T.TerrainError, match="pothole|numbers"):
        ground().add_stamp(G.Potholes("P", bad))


def test_mud_is_rougher_than_grass_and_asphalt_is_flat():
    t = ground()
    slot = {s.kind: i for i, s in enumerate(t.slots)}
    t.paint_dab(slot["mud"], -15, 0, 8, 1.0)
    t.paint_dab(slot["asphalt"], 15, 0, 8, 1.0)
    rng = np.random.default_rng(1)

    def rms(x):
        return float(G.rough(t, x + rng.uniform(-3, 3, 4000), rng.uniform(-3, 3, 4000)).std())
    assert rms(15) == 0.0 and rms(-15) > 1.3 * rms(0) > 0.0


def test_what_is_drawn_is_what_is_felt_and_no_gap_beside_it():
    t = ground()
    t.add_stamp(G.Ruts("R", ((-10.0, -7.0), (12.0, 9.0)), 1.6, 0.3, 0.1, 1))
    t.add_stamp(G.Potholes("P", G.holes_along([(0.2, 0.1)], 2.0, 0.7, 0.09, 4, 0.6)))
    cor = G.Corridor([(np.array([(-14.0, -7.0), (14.0, -7.0)]), 2.5)])
    size = T.TILE * t.step
    pts = {}
    for tx, ty in t.tile_ids():
        p = G.patch(t, tx, ty, cor)
        if p is None:
            continue
        P = p.co + (tx * size, ty * size, 0.0)
        for q in np.round(P, 4):
            pts.setdefault((q[0], q[1]), set()).add(q[2])
        near = np.hypot(P[:, 0], P[:, 1]) < 1.5
        if near.any():
            assert np.abs(G.height(t, P[near, 0], P[near, 1], uneven=False) - P[near, 2]).max() < 2e-3
    assert pts
    assert max(max(z) - min(z) for z in pts.values()) < 1e-3              # two tiles agree where they meet


def test_filling_up_takes_holes_and_a_piece_of_a_rut():
    t = ground()
    t.add_stamp(G.Ruts("R", ((-10.0, 0.0), (10.0, 0.0)), 1.6, 0.3, 0.1, 1))
    t.add_stamp(G.Potholes("P", ((0.0, 5.0, 0.3, 0.08, 1.0), (6.0, 5.0, 0.3, 0.08, 1.0))))
    assert G.fill(t, [(0.0, 5.0)], 0.5) == 1 and len(next(s for s in G.of(t) if s.id == "P").holes) == 1
    G.fill(t, [(0.0, 0.0)], 1.0)
    x = np.array([-7.0, 0.0, 7.0])
    d = G.marks(t, x, np.full(3, 0.8))
    assert d[0] < -0.05 and d[2] < -0.05 and abs(d[1]) < 1e-3
    G.fill(t, [(-12.0, 0.0), (12.0, 0.0), (6.0, 5.0)], 1.5)
    assert G.of(t) == []


def test_saved_and_read_again_it_is_the_same():
    t = ground()
    t.add_stamp(G.Ruts("R", ((-10.0, 0.0), (10.0, 3.0)), 0.0, 0.3, 0.1, 1))
    t.add_stamp(G.Potholes("P", G.holes_along([(3, 3), (9, 3)], 1.5, 0.6, 0.08, 2, 0.5)))
    x, y = np.random.default_rng(0).uniform(-10, 10, (2, 5000))
    again = [T.stamp_from_data(s.to_data()) if hasattr(T, "stamp_from_data") else type(s)(**{k: v for k, v in vars(s).items()
             if not k.startswith("_")}) for s in G.of(t)]
    u = ground()
    for s in again:
        u.add_stamp(s)
    assert np.array_equal(G.marks(t, x, y), G.marks(u, x, y))


def test_holes_in_a_road_are_in_its_ribbon():
    t = T.Terrain.new(96, 96)
    r = R.add(t, R.new("street", ((-40.0, 0.0), (40.0, 0.0)), id="S"))
    flat = R.mesh(t.stamp("S"), (), t)
    t.add_stamp(G.Potholes("P", ((5.0, 1.5, 0.35, 0.08, 1.0),)))
    m = G.refine(R.mesh(t.stamp("S"), (), t), t)
    P = np.asarray(m["co"], float)
    assert len(P) > len(flat["co"]) and r is not None
    assert np.asarray(m["deep"]).max() > 0.5
