"""Task 0863d, no Blender: what lies behind a real place (core/place_far.py), its files in the store, the satellite photo in the reader.
An invented world (``far_world``); nothing reaches a network."""

import gzip
import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import far_world as W  # noqa: E402

from fresing_render.core import geotiff, place_far as L, place_store as P, terrain as T, water as WA  # noqa: E402

SIDE = 700.0


def square(side=SIDE, lat=None, lon=None):
    return P.Square.of(W.TP.LAT if lat is None else lat, W.TP.LON if lon is None else lon, side)


def terrain(sq, height, step=1.0, zero=0.0):
    t = T.Terrain.new(sq.width, sq.depth, step)
    X, Y = t.grid(t.whole())
    t.base[:] = height(X, Y) - zero
    t.refresh_all()
    return t


def border(t, water=None):
    return L.Border.of(t, [(0.12, 0.165, 0.04)] * T.SLOTS, water)


@pytest.fixture(scope="module")
def hills():
    w = W.world("hills")
    sq = square()
    return w, sq, w.kept(sq, photo=True)


@pytest.fixture(scope="module")
def made(hills):
    w, sq, k = hills
    t = terrain(sq, W.hills, zero=62.0)
    s = L.Source(k, True)
    return s, t, border(t), L.work_out(s, border(t), None, False)


def edges(piece):
    """How often each edge of a mesh is used, and which points are on an edge used once."""
    f = piece.face
    e = [np.stack([f[:, a], f[:, b]], 1) for a, b in ((0, 1), (1, 2))]
    tri, quad = f[f[:, 3] < 0], f[f[:, 3] >= 0]
    e += [tri[:, [2, 0]], quad[:, [2, 3]], quad[:, [3, 0]]]
    e = np.sort(np.concatenate(e), 1)
    e = e[e[:, 0] != e[:, 1]]
    return np.unique(e, axis=0, return_counts=True)


def test_what_is_asked_is_small_and_comes_from_the_servers_already_agreed_to(hills):
    _w, sq, k = hills
    size = {key: sum(map(len, files.values())) for key, (_a, files) in k.far.items()}
    assert size["far_heights"] < L.HEIGHTS_MOST and size["far_cover"] < 1_500_000
    pol = P.Policy("on")
    assert pol.base("far_heights") == pol.base("heights") and pol.base("far_cover") == pol.base("cover")
    want = P.wants(sq, pol, far=True)
    assert want == P.KEYS + ("far_heights", "far_cover") and P.table(pol, want) == P.table(pol, P.KEYS)      # nothing new to say yes to
    photo = P.wants(sq, pol, far=True, photo=True)
    assert photo == want + ("photo",) and [r["key"] for r in P.table(pol, photo)] == ["map", "heights", "cover", "photo"]
    own = P.Policy("on", {"map": "https://maps.example/", "heights": "https://maps.example/h/"})
    assert "photo" not in P.wants(sq, own, far=True, photo=True)               # an organisation with its own servers: nobody else is asked


def test_heights_cover_and_photo_are_the_worlds_own(hills):
    _w, _sq, k = hills
    s = L.Source(k, True)
    x, y = np.random.default_rng(3).uniform(-20_000, 20_000, (2, 3000))
    off = np.abs(s.height(x, y) - W.hills(x, y))
    assert np.median(off) < 6.0 and np.median(np.abs(s.height(x / 25, y / 25) - W.hills(x / 25, y / 25))) < 1.2
    assert (s.kind(x, y) == W.hills_kind(x, y)).mean() > 0.93
    rgb, seen = s.colour(x, y)
    want = W.seen_as(W.hills_kind)(x, y)
    assert (seen > 0).mean() > 0.999                                 # no line between two files either
    assert np.corrcoef(rgb[:, 1], want[:, 1])[0, 1] > 0.9 and (rgb[:, 0] > rgb[:, 2]).mean() > 0.8


def test_the_land_joins_every_point_of_the_edge_without_a_slit(made):
    _s, t, b, land = made
    g, n = land.ground, land.edge
    assert n <= L.WALLS_ALL and land.wall.all()              # (walls for a river that may come, flat now)
    assert n == 2 * (sum(t.h.shape) - 2) and np.array_equal(g.xy[:n], b.xy)
    assert np.array_equal(g.z[n:2 * n], b.z) and np.array_equal(g.z[:n], b.z)
    e, times = edges(g)
    once = e[times == 1]
    assert times.max() == 2 and set(np.unique(once)) == set(range(n)) | set(range(len(g.xy) - L.RAYS, len(g.xy)))
    # no step just outside either: the first ring follows the ground's own slope
    first = np.arange(2 * n, 2 * n + L.RAYS)
    assert np.abs(g.z[first] - (W.hills(*g.xy[first].T) - land.zero)).max() < 6.0
    assert abs(land.zero - 62.0) < 1.5
    x, y = g.xy[2 * n:-L.RAYS].T
    far = np.hypot(x, y) > 6_000
    assert np.median(np.abs(g.z[2 * n:-L.RAYS] + L.curve(x, y) - (W.hills(x, y) - 62.0))[far]) < 12.0
    assert land.triangles <= L.TRIANGLES and land.woods is not None and land.town is not None


def test_an_edge_changed_by_hand_is_followed_and_the_far_hills_stay(made):
    _s, t, b, land = made
    was = land.ground.z.copy()
    c = L.Border(b.rect, b.xy, b.z.copy(), b.colour, b.water)
    c.z[300:360] += 12.0
    L.heights_of(land, c)
    g, n = land.ground, land.edge
    assert np.array_equal(g.z[:n], c.z)
    moved = np.abs(g.z - was) > 0.02
    assert moved[2 * n:].any() and g.d[moved].max() < 1_500.0
    assert np.abs(np.diff(g.z[2 * n:].reshape(-1, L.RAYS)[:8], axis=0)).max() < 14.0
    L.heights_of(land, b)
    assert np.allclose(land.ground.z, was)


def test_a_river_that_ends_at_the_edge_has_no_hole_beside_its_water(hills):
    _w, sq, k = hills
    t = terrain(sq, lambda x, y: np.full(np.shape(x), 62.0), zero=62.0)
    WA.add_body(t, WA.fit_river(t, [(-384, 0), (0, 0), (384, 0)], width=16.0, depth=2.0))
    w = WA.sync(t, {})
    b = border(t, w)
    assert np.isfinite(b.water).any()
    land = L.work_out(L.Source(k), b, None, False)
    n, wet = land.edge, np.isfinite(b.water)
    assert np.allclose(land.ground.z[n:2 * n][wet], np.maximum(b.water, b.z)[wet])
    assert np.array_equal(land.ground.z[:n], b.z)
    e, times = edges(land.ground)
    once = set(np.unique(e[times == 1]))
    assert set(np.flatnonzero(wet)) <= once                          # (the walls reach down to the bed all the way)


def test_the_sea_goes_on_and_no_land_is_drowned():
    w, sq = W.world("coast"), square(900.0)
    k = w.kept(sq)
    zero = 0.0
    t = terrain(sq, W.coast, zero=zero)
    land = L.work_out(L.Source(k), border(t), 0.0, False)
    g, n = land.ground, land.edge
    x, y = g.xy[2 * n:-L.RAYS].T
    z, d, level = g.z[2 * n:-L.RAYS], g.d[2 * n:-L.RAYS], -L.curve(x, y)
    kind = W.coast_kind(x, y)
    out = d > 60
    assert (z[out & (kind == 80)] < level[out & (kind == 80)]).mean() > 0.97
    assert (z[out & (kind != 80)] > level[out & (kind != 80)] + 0.3).mean() > 0.97
    # without a sea of the scene's own the water is part of the picture
    dry = L.work_out(L.Source(k), border(t), None, False)
    assert (dry.picture[..., 3] > 200).mean() > 0.2 and (dry.kinds == L.SHOWN.index("water")).any()


def test_the_picture_is_the_worlds_land_and_the_photo_leaves_the_water_alone(made):
    s, _t, b, land = made
    rays = L.Rays(b.rect)
    u, t = np.random.default_rng(5).random((2, 4000))
    x, y, _d = rays.at(u, t)
    at = land.picture[(t * L.HIGH).astype(int), (u * L.WIDE).astype(int)].astype(float)
    k = W.hills_kind(x, y)
    assert (at[k == 80][:, 3] > 128).mean() > 0.9 and (at[k != 80][:, 3] < 128).mean() > 0.97
    assert at[k == 10][:, 1].mean() < 0.7 * at[k == 30][:, 1].mean() and at[k == 70][:, :3].mean() > 200
    pic = L.picture(s, rays, True, wide=512, high=256)
    plain = L.picture(s, rays, False, wide=512, high=256)
    assert np.array_equal(pic[..., 3], plain[..., 3])
    wet = pic[..., 3] > 250
    assert np.array_equal(pic[wet], plain[wet]) and np.abs(pic[~wet].astype(int) - plain[~wet]).mean() > 4


@pytest.mark.parametrize("lat, lon", [(0.004, 179.998), (-17.0, -179.999), (64.4, -21.9), (78.2, 15.6)])
def test_other_corners_of_the_world(lat, lon):
    """The date line, the equator, the far north: one ground without a break."""
    w = W.World(lat, lon, lambda x, y: 100 + 0.004 * np.asarray(x) + 60 * W.waves(x, y, 6000, 3))
    sq = square(400.0, lat, lon)
    s = L.Source(w.kept(sq))
    x, y = np.random.default_rng(8).uniform(-20_000, 20_000, (2, 2000))
    assert np.percentile(np.abs(s.height(x, y) - w.height(x, y)), 99) < 1.5
    land = L.work_out(s, border(terrain(sq, w.height, zero=100.0)), None, False)
    assert abs(land.zero - 100.0) < 1.0 and np.isfinite(land.ground.z).all() and land.triangles <= L.TRIANGLES


def test_no_file_there_is_open_sea_and_a_broken_one_is_said(hills):
    w, sq, k = hills
    none = W.world("hills", no=("heights", "cover", "photo"))
    k0 = none.kept(sq, photo=True)
    s = L.Source(k0, True)
    assert np.all(s.height(np.array([0.0, 9e3]), np.array([0.0, 9e3])) == 0.0) and not s.photo
    land = L.work_out(s, border(terrain(sq, W.hills, zero=62.0)), None, True)
    assert not land.photo and np.isfinite(land.ground.z).all()
    with pytest.raises(L.FarError, match="get them first"):
        L.Source(P.Kept(sq, None))
    about, files = k.far["far_heights"]
    name = next(iter(files))
    with pytest.raises(L.FarError, match="get it again"):
        L.Source(P.Kept(sq, None, far={"far_heights": (about, {**files, name: files[name][:4000]})}))
    calls = []
    with pytest.raises(L.Stopped):
        L.work_out(L.Source(k, stop=lambda: calls.append(1) or len(calls) > 9), border(terrain(sq, W.hills, zero=62.0)))


def test_nine_square_kilometres_stay_inside_the_budget():
    w, sq = W.world("polder"), square(3000.0)
    t = terrain(sq, W.polder, step=2.0)
    land = L.work_out(L.Source(w.kept(sq)), border(t), None, False)
    assert land.triangles <= L.TRIANGLES and land.woods is not None and land.town is not None
    e, times = edges(land.ground)
    assert times.max() == 2


def test_the_store_keeps_it_and_older_folders_stay_good(hills, tmp_path):
    w, sq, k = hills
    gots = [w.got(sq, key) for key in ("heights", "cover", *P.FAR)]
    m = P.got("map", {"map-1.json.gz": gzip.compress((W.TP.FOLDER / "village.json").read_bytes())}, origin="x")
    old, new = tmp_path / "old", tmp_path / "new"
    P.write(str(old), sq, [m, *gots[:2]], "1")
    P.write(str(new), sq, [m, *gots], "1")
    assert P.look(str(old), sq, P.KEYS) and not P.look(str(old), sq, P.KEYS + ("far_heights",))
    assert P.look(str(new), sq, P.KEYS + P.FAR)
    got = P.load(str(new))
    assert set(got.far) == {"heights", "cover", *P.FAR}
    lines = got.far_credits(True)
    assert any("Sentinel" in v and "photo" in v.lower() for v in lines) and not any("photo" in v.lower() for v in got.far_credits() + got.credits())
    assert P.far_of(str(new), sq).far["photo"][1] == got.far["photo"][1]
    assert json.loads((new / "place.json").read_text())["sources"][-1]["licence"].startswith("Creative Commons")


# ----------------------------------------------------------------------------------------------- the reader's new ways

def test_a_colour_picture_is_read_and_wrong_ones_are_refused(hills):
    w, sq, _k = hills
    _name, _path, corner = P.files_of(sq, "photo")[0]
    data = w.file("photo", corner)
    a = geotiff.Area((-3000, -3000, 3000, 3000), 40.0)

    def read(**how):
        r = geotiff.Request(a, geotiff.file_xy(sq.ll, 4326), 4326, size=len(data), **how)
        while need := r.needs():
            for at, n in need:
                r.feed(at, data[at:at + n])
        return r
    r = read(bands=3)
    assert r.raster().a.shape[2] == 3 and r.told()["spacing"] <= 40.4
    with pytest.raises(geotiff.HeightFileError, match="4 values per point"):
        read()
    with pytest.raises(geotiff.HeightFileError, match="too few"):
        read(bands=5)


def test_only_what_was_kept_is_read_when_nothing_more_can_be_asked(hills):
    w, sq, k = hills
    about, files = k.far["heights"]
    f = next(f for f in about["files"] if "N44W030" in f["name"])
    parts = P.Pieces.from_bytes(files[f["name"]], int(f["whole"]))
    a = geotiff.Area((-5000, -5000, 5000, 5000), 32.0)
    r = parts.answer(geotiff.Request(a, geotiff.file_xy(sq.ll, 4326), 4326, size=int(f["whole"]), held=True))
    z = geotiff.Heights(a)
    z.add(r)
    ok = np.isfinite(z.known())
    x, y = np.meshgrid(a.x0 + np.arange(a.nx) * a.step, a.y0 + np.arange(a.ny) * a.step)
    assert ok[a.ny // 2 + 8, a.nx // 2 + 8] and np.abs(z.known() - W.hills(x, y))[ok].max() < 40 and 0 < ok.mean()
