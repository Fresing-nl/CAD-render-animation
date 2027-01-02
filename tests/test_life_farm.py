"""Farm poses and pasture checks, without Blender."""
import numpy as np
import pytest

from fresing_render.core import life_herd as herd


@pytest.mark.parametrize("species", herd.SIZE)
def test_sections(species):
    for code in (0, 144, 40031):
        meshes = [herd.shape(code, far, species) for far in (True, False)]
        assert len(meshes[0][0]) < len(meshes[1][0])*.65
        for points, faces, colours in meshes:
            assert points.shape == colours.shape
            assert np.isfinite(points).all() and points[:, 2].min() == 0
            assert np.min(colours) >= 0 and np.max(colours) <= 1
            assert all(len(set(f)) == len(f) and 0 <= min(f) <= max(f) < len(points) for f in faces)


def test_rump_rises_before_shoulders():
    def height(code, x):
        p = herd.shape(code, False, "cow")[0]
        return p[abs(p[:, 0]-x) < .1, 2].max()
    half = herd.RISE+34
    assert height(half, -.55) > height(herd.REST, -.55)+.45
    assert height(half, .5) < height(herd.LOOK, .5)-.45


def pasture():
    from fresing_render.core import area_pieces, terrain
    t = terrain.Terrain.new(90, 90, 1.)
    x, y = t.grid(t.whole())
    t.base[:] = .11*x+.21*y
    ring = ((-30.,-30.), (30.,-30.), (30.,30.), (-30.,30.))
    t.add_stamp(area_pieces.Fence(points=ring, closed=True))
    t.refresh_all()
    return t, np.array(ring)


@pytest.mark.parametrize("fps", [24, 30, 60])
def test_planted_soles(fps):
    from fresing_render.core import life, life_farm as farm
    w = life.World(fps*2, fps)
    t, ring = pasture()
    travel, codes = farm.motion(w, "cow", "walk", np.random.default_rng(77))
    tr = farm.track(t, ring, np.zeros(2), .82, travel, codes, .96, 2.1)
    assert tr is not None
    a,b,c = tr.rot[0]
    ca,cb,cc = np.cos([a,b,c])
    sa,sb,sc = np.sin([a,b,c])
    rot = np.array([[cc,-sc,0],[sc,cc,0],[0,0,1]]) @ np.array([[cb,0,sb],[0,1,0],[-sb,0,cb]]) @ np.array([[1,0,0],[0,ca,-sa],[0,sa,ca]])
    old = None
    contacts = 0
    for xyz, code in zip(tr.xyz, codes):
        points = herd.shape(code, False, "cow")[0]
        soles = points[points[:, 2] == 0]
        ground = tr.scale*soles @ rot.T + xyz
        assert np.max(abs(t.height(*ground[:, :2].T)-ground[:, 2])) < 1e-5
        if old is not None:
            # At least one foot stays through every change. Count all unchanged sole vertices.
            same = (life.distance(ground[:, None]-old) < 1e-6).any(1).sum()
            assert same >= 8
            contacts += same
        old = ground
    assert contacts > w.frames*8*2


def test_fences_ditch_and_road():
    from fresing_render.core import life, life_farm as farm, roads
    t, ring = pasture()
    assert np.allclose(list(farm.fields(t)), [ring])
    def walk(start):
        return farm.track(t, ring, np.array(start), 0., np.arange(20)*.4, np.zeros(20), 1., 1.2)
    assert walk((18., 0.)) and not walk((22., 0.))
    t.h[:, t.h.shape[1]//2] -= .28
    assert not walk((-4., 0.))
    t.add_stamp(roads.Road(points=((0.,-30.),(0.,30.))))
    assert not walk((-5., 0.))
    w = life.World(60, 30, extra={"pasture": (t, [ring])})
    a = life.plan(w, 70, 32)
    assert {b.kind.id for b in a} == {"sheep", "cow", "horse"}
    w.extra["dog"] = (np.array([13., 2.]), 0.)
    assert any(b.kind.id == "dog" for b in life.plan(w, 70, 32))
    assert not any(b.kind.id == "dog" for b in life.plan(w, 70, 32, {"dog"}))


def test_plough_wake():
    from fresing_render.core import life, life_furrow as furrow
    t, _ = pasture()
    w = life.World(240, 24)
    xy = np.column_stack((2*w.t, 0*w.t))
    w.extra["furrow"] = t, xy
    tracks = list(furrow.paths(w, 45, np.random.default_rng(42)))
    assert {tr.pose[0]//furrow.GULL for tr in tracks} == {0, 1}
    for tr in tracks:
        assert np.all(tr.xyz[:, 0] < xy[:, 0]-4)
        assert np.all(tr.xyz[:, 2] > t.height(*tr.xyz[:, :2].T)+.89)
    w.extra["left_out"] = {"crow"}
    assert all(tr.pose[0] >= furrow.GULL for tr in furrow.paths(w, 45, np.random.default_rng(42)))


def test_real_meadow():
    import json
    from tools import make_test_places as made
    from fresing_render.core import area_pieces, life_farm, mapdata, place_land, real_place
    m = made.Map(1)
    m.area(m.box(0, 0, 108, 66), landuse="meadow")
    data = mapdata.read(json.dumps(m.data()).encode())
    pl = real_place.make(data, made.LAT, made.LON, 160, grass=False)
    for p in place_land.plan(pl, data):
        if p["kind"] == "fence":
            pl.terrain.add_stamp(area_pieces.Fence(**place_land.fence_settings(p)))
    ring, = life_farm.fields(pl.terrain)
    assert life_farm.suitable(pl.terrain, ring, np.array([[0.,0.]]), 2.)
    assert not life_farm.suitable(pl.terrain, ring, np.array([[56.,0.]]), 2.)
