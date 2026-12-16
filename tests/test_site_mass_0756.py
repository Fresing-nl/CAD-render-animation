"""Study 0756 "Many" (prototype, never merged): the map buildings' one stamp gives the per-building stamps' ground."""
import math

import numpy as np
import pytest

from fresing_render.core import site_mass as M
from fresing_render.core import terrain as T
from fresing_render.core import workshop_site as S


def _rects(n, size, seed=5):
    rng = np.random.default_rng(seed)
    g = int(math.ceil(math.sqrt(n)))
    sp = size / g
    out = []
    for k in range(n):
        i, j = k % g, k // g
        cx = -size / 2 + (i + 0.5) * sp + rng.uniform(-0.25, 0.25) * sp
        cy = -size / 2 + (j + 0.5) * sp + rng.uniform(-0.25, 0.25) * sp
        w, d = rng.uniform(6, 20, 2)
        a = rng.uniform(0, math.pi)
        c, s = math.cos(a), math.sin(a)
        out.append(tuple((float(cx + c * x - s * y), float(cy + s * x + c * y))
                         for x, y in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))))
    return out


def _pair(n=40, size=180.0, seed=5):
    polys = _rects(n, size, seed)
    polys.append(((60.0, 60.0), (75.0, 58.0), (80.0, 70.0), (68.0, 78.0), (58.0, 71.0)))   # a five-corner one
    ts = []
    for _ in range(2):
        t = T.Terrain.new(200.0, 200.0, step=0.5)
        t.hills(amp=4.0, scale=60.0, keep_flat=0.0)
        ts.append(t)
    zs = [float(np.mean([ts[0].height(x, y) for x, y in p])) - S.STEP_DOWN for p in polys]
    for k, (p, z) in enumerate(zip(polys, zs)):
        ts[0].add_stamp(S.BuildingStamp(polys=(p,), z=z, reach=M.REACH, id=f"b{k}"))
    ts[1].add_stamp(M.MassStamp(polys=tuple(polys), levels=tuple(zs)))
    return ts[0], ts[1], polys


def test_the_mass_gives_the_per_building_ground():
    per, mass, _ = _pair()
    assert np.array_equal(per.h, mass.h)                       # bit for bit, overlapping blends too
    assert np.array_equal(per.shares, mass.shares)
    rng = np.random.default_rng(1)
    x, y = rng.uniform(-95, 95, 5000), rng.uniform(-95, 95, 5000)
    assert np.abs(per.height_fine(x, y) - mass.height_fine(x, y)).max() < 1e-12     # any points, not the grid's only
    X, Y = per.grid(per.whole())
    assert np.abs(per.keep(X, Y, 2.0) - mass.keep(X, Y, 2.0)).max() < 1e-12


def test_one_building_moved_changes_only_its_tiles():
    per, mass, polys = _pair()
    mass.take_dirty()
    per.take_dirty()
    before = mass.h.copy()
    P = tuple((x + 6.0, y - 4.0) for x, y in polys[7])
    M.move_one(mass, "map buildings", 7, poly=P)
    per.move_stamp("b7", polys=(P,))
    assert np.array_equal(per.h, mass.h)
    dirty = mass.take_dirty()
    assert sorted(dirty) == sorted(per.take_dirty())
    changed = np.argwhere(mass.h != before)
    tiles = {(mass.tiles[0] + c // T.TILE, mass.tiles[1] + r // T.TILE) for r, c in changed}
    assert tiles and tiles <= set(dirty)
    assert len(dirty) < len(mass.tile_ids())
    # a new corner count lays the arrays out again; back to the old place = the old ground
    M.move_one(mass, "map buildings", 7, poly=P + ((P[0][0] - 1.0, P[0][1]),))
    M.move_one(mass, "map buildings", 7, poly=polys[7])
    assert np.array_equal(mass.h, before)


def test_the_mass_is_saved_and_read_back():
    _per, mass, _ = _pair(n=12)
    back = T.from_store(T.store_text(mass))
    assert np.array_equal(back.h, mass.h)
    assert back.stamp("map buildings").polys == mass.stamp("map buildings").polys
    mass.remove_stamp("map buildings")
    assert np.array_equal(mass.h, mass.base)                   # no mark left


def test_refusals_in_words():
    t = T.Terrain.new(64.0, 64.0, step=0.5)
    with pytest.raises(T.TerrainError, match="one ground height each"):
        t.add_stamp(M.MassStamp(polys=(((0, 0), (5, 0), (5, 5)),), levels=()))
    with pytest.raises(T.TerrainError, match="at least 3 corners"):
        t.add_stamp(M.MassStamp(polys=(((0, 0), (5, 0)),), levels=(0.0,)))
    t.add_stamp(M.MassStamp(polys=(((0, 0), (5, 0), (5, 5)),), levels=(0.0,)))
    with pytest.raises(T.TerrainError, match="no such map building"):
        M.move_one(t, "map buildings", 3, poly=((0, 0), (1, 0), (1, 1)))
    t.add_stamp(M.MassStamp(polys=(), levels=(), id="empty"))       # an area without buildings changes nothing
