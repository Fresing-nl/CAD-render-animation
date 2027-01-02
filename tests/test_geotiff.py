"""Task 0802: ``core/geotiff.py`` – heights and land cover from big free files, only the bytes needed.

Three kinds of proof: files written by rasterio / GDAL with what rasterio reads back (``tests/data/geotiff``, made by
``tools/make_test_geotiff.py``, invented heights); small files written here, byte by byte, for what must be refused; and
hundreds of damaged copies, which must end in a plain refusal – never a crash, a hang, much memory or a wrong height."""

import glob
import math
import os
import random
import struct
import tracemalloc
import zlib

import numpy as np
import pytest

from fresing_render.core import geotiff as G
from fresing_render.core.terrain import Terrain

DATA = os.path.join(os.path.dirname(__file__), "data", "geotiff")
WANT = np.load(os.path.join(DATA, "expected.npz"))
GOOD = sorted(os.path.basename(p)[:-4] for p in glob.glob(os.path.join(DATA, "*.tif"))
              if not os.path.basename(p).startswith("bad_"))

# a flat stand-in for the projection (task 0801): 100,000 m to a degree, the middle of the invented degree files
LAT, LON = 54.0 - 35 * 0.0003, 9.0 + 45 * 0.0005


def ll(x, y):
    return LAT + np.asarray(y) / 1e5, LON + np.asarray(x) / 1e5


def dutch(x, y):
    return np.asarray(x) + 100022.5, np.asarray(y) + 399982.5


def data(name):
    with open(os.path.join(DATA, name + ".tif"), "rb") as fh:
        return fh.read()


def is_dutch(name):
    return name in ("float_lzw_p3_nodata", "float_plain_strips", "cog_float")


def ask(name="", area=None, **kw):
    kw.setdefault("cover", "kinds" in name)
    if is_dutch(name):
        return G.Request(area or G.Area((-30, -25, 30, 25), 0.5), dutch, 28992, **kw)
    return G.Request(area or G.Area((-3500, -3500, 3500, 3500), 30.0), G.file_xy(ll, 4326), 4326, **kw)


def answer(q, raw, log=None):
    for _ in range(200):
        todo = q.needs()
        if not todo:
            return q.raster()
        for a, n in todo:
            assert n > 0
            if log is not None:
                log.append((a, n))
            q.feed(a, raw[a:a + n])
    raise AssertionError("it never stops asking")


def as_metres(a, name=""):
    a = a.astype(np.float64)
    if "kinds" in name:
        return a
    if name == "point_scaled":
        a = np.where(a == -999, np.nan, a * 0.01 + 5.0)
    return np.where(np.abs(a) > 1e5, np.nan, a)


# --------------------------------------------------------------------------------------------------------------------
# the same numbers as rasterio
# --------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("name", GOOD)
def test_the_same_numbers_as_rasterio(name):
    want = as_metres(WANT[name], name)
    r = answer(ask(name), data(name))
    assert r.a.shape == want.shape and (r.c0, r.r0) == (0, 0)
    assert np.array_equal(r.a, want.astype(r.a.dtype), equal_nan="kinds" not in name)
    assert r.a.dtype == (np.uint8 if "kinds" in name else np.float32)


@pytest.mark.parametrize("name,step", [("cog_float", 1.0), ("cog_float", 2.1), ("cog_kinds", 101.0),
                                       ("cog_kinds", 210.0)])
def test_a_coarse_area_reads_the_smaller_copies(name, step):
    k = 1 if step in (1.0, 101.0) else 2
    area = G.Area((-24, -20, 24, 20), step) if name == "cog_float" else G.Area((-3500, -3500, 3500, 3500), step)
    q = ask(name, area)
    r = answer(q, data(name))
    want = as_metres(WANT[f"{name}_{k}"], name)
    assert (q.told()["height"], q.told()["width"]) == want.shape and q.told()["copies"] == 2
    part = want[r.r0:r.r0 + r.a.shape[0], r.c0:r.c0 + r.a.shape[1]]
    assert np.array_equal(r.a, part.astype(r.a.dtype), equal_nan=True) and r.a.size
    # the copy lies on the same ground: its corner is the full picture's corner
    full, small = q._levels["pictures"][0][1], r.lattice
    assert small.x - small.dx / 2 == pytest.approx(full.x - full.dx / 2, abs=1e-9)
    assert small.y - small.dy / 2 == pytest.approx(full.y - full.dy / 2, abs=1e-9)
    assert small.dx == pytest.approx(full.dx * full.width / want.shape[1])


def test_where_the_points_lie():
    for name, at in (("float_deflate_p3", (9.0, 54.0)), ("point_scaled", WANT["point_scaled_at"])):
        lat = answer(ask(name), data(name)).lattice
        assert lat.x == pytest.approx(at[0] + 0.00025, abs=1e-12)          # the middle of the first square
        assert lat.y == pytest.approx(at[1] - 0.00015, abs=1e-12)


# --------------------------------------------------------------------------------------------------------------------
# a small writer of our own: every entry can be set, so every refusal can be made
# --------------------------------------------------------------------------------------------------------------------

def tiff(a, big=False, order="<", tile=16, sparse=(), pad=0, change=None, drop=(), wide_pred=1, extra_level=None, smaller=None):
    """An uncompressed or deflated tiled GeoTIFF of ``a`` (degrees file). ``change``: {tag: (type, values)}."""
    h, w = a.shape
    raw = bytearray(pad)
    head = 16 if big else 8
    offs, lens = [], []
    for r in range(-(-h // tile)):
        for c in range(-(-w // tile)):
            t = np.zeros((tile, tile), a.dtype)
            p = a[r * tile:(r + 1) * tile, c * tile:(c + 1) * tile]
            t[:p.shape[0], :p.shape[1]] = p
            d = zlib.compress(t.astype(a.dtype.newbyteorder(order)).tobytes())
            k = len(offs)
            offs.append(0 if k in sparse else head + len(raw))
            lens.append(0 if k in sparse else len(d))
            if k not in sparse:
                raw += d
    kind = {"u": 1, "i": 2, "f": 3}[a.dtype.kind]
    tags = {256: (4, [w]), 257: (4, [h]), 258: (3, [a.dtype.itemsize * 8]), 259: (3, [8]), 277: (3, [1]),
            317: (3, [wide_pred]), 322: (4, [tile]), 323: (4, [tile]), 324: (16 if big else 4, offs), 325: (4, lens),
            339: (3, [kind]), 33550: (12, [0.0005, 0.0003, 0.0]), 33922: (12, [0, 0, 0, 9.0, 54.0, 0]),
            34735: (3, [1, 1, 0, 3, 1024, 0, 1, 2, 1025, 0, 1, 1, 2048, 0, 1, 4326])}
    tags.update(change or {})
    for t in drop:
        tags.pop(t, None)
    code = {1: "B", 2: "s", 3: "H", 4: "I", 12: "d", 16: "Q"}
    entries, room, nxt = b"", 8 if big else 4, "Q" if big else "I"
    for t in sorted(tags):
        typ, vals = tags[t]
        v = vals if typ == 2 else struct.pack(f"{order}{len(vals)}{code[typ]}", *vals)
        n = len(vals)
        if len(v) <= room:
            v = v + bytes(room - len(v))
        else:
            at = head + len(raw)
            raw += v
            v = struct.pack(order + nxt, at)
        entries += struct.pack(order + "HH" + nxt, t, typ, n) + v
    ifd = head + len(raw)
    start = b"II" if order == "<" else b"MM"
    if big:
        top = start + struct.pack(order + "HHHQ", 43, 8, 0, ifd)
        d = struct.pack(order + "Q", len(tags)) + entries
    else:
        top = start + struct.pack(order + "HI", 42, ifd)
        d = struct.pack(order + "H", len(tags)) + entries
    more = b""
    if smaller is not None:                                       # a smaller copy ("overview") behind the first picture
        at = ifd + len(d) + struct.calcsize(order + nxt)
        sh, sw = smaller.shape
        pieces = [zlib.compress(smaller.astype(smaller.dtype.newbyteorder(order)).tobytes())]
        assert (sh, sw) == (tile, tile)
        small = {254: (4, [1]), 256: (4, [sw]), 257: (4, [sh]), 258: (3, [smaller.dtype.itemsize * 8]), 259: (3, [8]),
                 277: (3, [1]), 322: (4, [tile]), 323: (4, [tile]), 324: (4, [at]), 325: (4, [len(pieces[0])]),
                 339: (3, [kind])}
        assert not big
        more = pieces[0]
        sifd = at + len(more)
        out = struct.pack(order + "H", len(small))
        far = sifd + 2 + 12 * len(small) + 4
        tail = b""
        for t in sorted(small):
            typ, vals = small[t]
            v = struct.pack(f"{order}{len(vals)}{code[typ]}", *vals)
            out += struct.pack(order + "HHI", t, typ, len(vals)) + v + bytes(4 - len(v))
        more += out + bytes(4) + tail
        extra_level = lambda _ifd: sifd                             # noqa: E731
    return bytes(top + raw + d + struct.pack(order + nxt, 0 if extra_level is None else extra_level(ifd)) + more)


HILL = (np.add.outer(np.arange(70) * 0.5, np.arange(90) * 0.25) + 10).astype("f4")


@pytest.mark.parametrize("big", [False, True])
@pytest.mark.parametrize("order", ["<", ">"])
def test_own_files_of_every_build(big, order):
    raw = tiff(HILL, big=big, order=order)
    assert np.array_equal(answer(ask(), raw).a, HILL)


def test_a_tile_left_out_by_the_writer_is_a_hole():
    r = answer(ask(), tiff(HILL, sparse=(1,)))
    assert np.isnan(r.a[:16, 16:32]).all() and np.isfinite(r.a).sum() == HILL.size - 256


def test_only_the_bytes_needed_are_asked_for():
    """A 3 MB file, a small area: its directory (at the very end) and the few tiles, never the rest."""
    rng = np.random.default_rng(5)
    a = rng.integers(0, 3000, (1024, 1024)).astype("f4") / 8
    raw = tiff(a, tile=128)
    q = G.Request(G.Area((0, -15000, 1000, -14000), 50.0), G.file_xy(ll, 4326), 4326, size=len(raw))
    log = []
    r = answer(q, raw, log)
    c0, r0, c1, r1 = q.told()["window"]
    assert np.array_equal(r.a, a[r0:r1, c0:c1]) and q.told()["blocks"] <= 4
    tiles = q.told()["blocks"] * len(raw) / 64
    assert q.fed == sum(n for _, n in log) < G.HEAD + 4 * G.MORE + tiles * 1.2 + 3 * G.GAP < len(raw) / 5
    # the same file, its directory in front as a cloud file's, answered whole by a server that knows no ranges
    q = ask()
    assert q.needs()[0][0] == 0
    q.feed(0, tiff(HILL))
    assert q.needs() == [] and np.array_equal(q.raster().a, HILL)


def test_a_file_that_does_not_reach_the_area_needs_no_tile():
    area = G.Area((900000, 0, 901000, 1000), 30.0)
    q = ask(area=area)
    r = answer(q, tiff(HILL))
    assert not r.a.size and q.told()["blocks"] == 0
    hs = G.Heights(area)
    hs.add(r)
    with pytest.raises(G.HeightFileError, match="no heights here"):
        hs.finish()


def test_read_file(tmp_path):
    p = tmp_path / "höhe 1.tif"
    p.write_bytes(tiff(HILL))
    assert np.array_equal(G.read_file(p, ask()).a, HILL)
    with pytest.raises(G.HeightFileError, match="cannot be opened"):
        G.read_file(tmp_path / "none.tif", ask())


# --------------------------------------------------------------------------------------------------------------------
# refusals, in words
# --------------------------------------------------------------------------------------------------------------------

GEO = [1, 1, 0, 3, 1024, 0, 1, 2, 1025, 0, 1, 1, 2048, 0, 1, 4326]


@pytest.mark.parametrize("name,words", [
    ("bad_feet", "not in metres"), ("bad_turned", "turned"), ("bad_mask", "mask"), ("bad_layers", "3 values per point"),
    ("bad_zstd", "Zstandard"), ("bad_noplace", "where on earth")])
def test_files_that_are_refused(name, words):
    with pytest.raises(G.HeightFileError, match=words):
        answer(ask(name), data(name))


@pytest.mark.parametrize("change,drop,words", [
    ({259: (3, [7])}, (), "JPEG"), ({259: (3, [999])}, (), "way 999"), ({317: (3, [9])}, (), "predictor"),
    ({258: (3, [16])}, (), "numbers"), ({339: (3, [6])}, (), "numbers"), ({258: (3, [12]), 339: (3, [1])}, (), "12 bits"),
    ({34735: (3, GEO[:-1] + [4258])}, (), "ETRS89"), ({34735: (3, GEO[:-1] + [32767])}, (), "where on earth"),
    ({34735: (3, [1, 1, 0, 4] + GEO[4:] + [2054, 0, 1, 9101])}, (), "units"),
    ({34735: (3, [1, 1, 0, 4] + GEO[4:] + [4099, 0, 1, 9002])}, (), "not in metres"),
    ({}, (34735,), "where on earth"), ({}, (33550,), "where on earth"), ({}, (324,), "where its tiles are"),
    ({33550: (12, [0.0, 0.0003, 0.0])}, (), "makes no sense"), ({33550: (12, [math.nan] * 3)}, (), "makes no sense"),
    ({274: (3, [3])}, (), "mirrored"), ({322: (4, [17])}, (), "sensible size"), ({322: (4, [0])}, (), "sensible size"),
    ({256: (4, [0])}, (), "sensible size"), ({256: (4, [2 ** 31])}, (), "sensible size"),
    ({256: (4, [2 ** 30]), 257: (4, [2 ** 30])}, (), "list of tiles is too short"),
    ({322: (4, [2 ** 20]), 323: (4, [2 ** 20])}, (), "too large to read"),
    ({325: (4, [2 ** 31] * 30)}, (), "longer packed"), ({42113: (2, b"none\0")}, (), "not a number"),
    ({42112: (2, b'<Item name="SCALE" role="scale">0</Item>\0')}, (), "scale"),
])
def test_entries_that_are_refused(change, drop, words):
    raw = tiff(HILL, change=change, drop=drop)
    with pytest.raises(G.HeightFileError, match=words):
        answer(ask(), raw)


def test_not_a_tiff_at_all():
    for raw, words in ((b"", "too short"), (b"II", "too short"), (b"<html>404 not found</html>", "not a TIFF"),
                       (b"\x89PNG\r\n\x1a\n" + bytes(40), "PNG"), (b"II+\0\x09\0\0\0" + bytes(20), "BigTIFF")):
        with pytest.raises(G.HeightFileError, match=words):
            answer(ask(), raw)


def test_heights_and_kinds_are_not_mixed_up():
    with pytest.raises(G.HeightFileError, match="not a land-cover file"):
        answer(ask(cover=True), tiff(HILL))
    with pytest.raises(G.HeightFileError, match="cannot be put together"):
        G.Heights(G.Area((0, 0, 9, 9), 1)).add(answer(ask("kinds_deflate"), data("kinds_deflate")))


def test_directories_that_go_round_in_a_circle():
    raw = tiff(HILL, extra_level=lambda ifd: ifd)
    with pytest.raises(G.HeightFileError, match="circle"):
        answer(ask(), raw)


def test_marks_for_nothing_here():
    a = HILL.copy()
    a[0, :6] = [np.nan, np.inf, -np.inf, -9999.0, -32768.0, 3.4e38]                # none of them said by the file
    r = answer(ask(), tiff(a))
    assert np.isnan(r.a[0, :6]).all() and np.array_equal(r.a[1:], HILL[1:])
    a = HILL.copy()
    a[3, 3] = -7.0
    r = answer(ask(), tiff(a, change={42113: (2, b"-7\0")}))
    assert np.isnan(r.a[3, 3]) and np.isnan(r.a).sum() == 1
    r = answer(ask(), tiff(np.full((70, 90), -9999, "i2"), change={42112: (2, b'<Item role="scale">0.01</Item>\0')}))
    assert np.allclose(r.a, -99.99)                                               # centimetres: a real height


# --------------------------------------------------------------------------------------------------------------------
# damaged files
# --------------------------------------------------------------------------------------------------------------------

def test_cut_off_files():
    for name in ("cog_float", "float_lzw_strips", "int16_deflate_p2_bigtiff", "kinds_packbits"):
        raw = data(name)
        whole = answer(ask(name), raw).a
        for n in [*range(0, 200, 7), *range(200, len(raw), max(1, len(raw) // 60)), len(raw) - 1]:
            for size in (None, n):
                try:
                    got = answer(ask(name, size=size), raw[:n]).a
                except G.HeightFileError:
                    continue
                assert np.array_equal(got, whole, equal_nan="kinds" not in name)    # only bytes nobody needs were lost


@pytest.mark.parametrize("name", [n for n in GOOD if n not in ("noise_lzw", "flat_lzw")])
def test_damaged_files(name):
    """Bytes changed anywhere: an answer or a plain refusal, in few rounds, with little memory."""
    raw = data(name)
    rng = random.Random(name)
    tracemalloc.start()
    try:
        for _ in range(60):
            b = bytearray(raw)
            for _ in range(rng.choice((1, 1, 2, 8))):
                at = rng.randrange(len(b)) if rng.random() < 0.4 else rng.randrange(min(700, len(b)))
                b[at] = rng.choice((0, 1, 255, rng.randrange(256)))
            try:
                answer(ask(name), bytes(b))
            except G.HeightFileError as ex:
                assert str(ex)
        assert tracemalloc.get_traced_memory()[1] < 60e6
    finally:
        tracemalloc.stop()


def test_a_damaged_deflate_tile_never_gives_heights():
    raw = data("float_deflate_p3")
    q = ask("float_deflate_p3")
    whole = answer(q, raw).a
    for r, c, at, n in q._blocks:
        for k in range(at, at + n, 17):
            b = bytearray(raw)
            b[k] ^= 0x10
            try:
                got = answer(ask("float_deflate_p3"), bytes(b)).a
            except G.HeightFileError:
                continue
            assert np.array_equal(got, whole)                                      # a bit that changes nothing


def test_a_small_tile_that_unpacks_to_very_much():
    bomb = zlib.compress(bytes(200_000_000), 9)
    a = np.zeros((16, 16), "f4")
    raw = tiff(a)
    tracemalloc.start()
    try:
        q = ask()
        with pytest.raises(G.HeightFileError, match="wrong length"):
            G._unpack(bomb, _level_of(q, raw), 16)
        assert tracemalloc.get_traced_memory()[1] < 5e6
    finally:
        tracemalloc.stop()


def _level_of(q, raw):
    answer(q, raw)
    return q._levels["pictures"][0][0]


def test_lzw_refuses_nonsense():
    rng = random.Random(4)
    for bad in (b"", b"\x80", b"\x00\x00\x00", b"\x80\x00", b"\x80\x7f\xff\xff"):
        try:
            assert len(G._lzw(bad, 100)) < 100
        except G.HeightFileError:
            pass
    for _ in range(300):
        try:
            assert len(G._lzw(b"\x80" + bytes(rng.randrange(256) for _ in range(300)), 5000)) <= 5000
        except G.HeightFileError:
            pass


# --------------------------------------------------------------------------------------------------------------------
# pieces → the area's points
# --------------------------------------------------------------------------------------------------------------------

def slope(lat, lon):
    return 100.0 + (np.asarray(lat) - LAT) * 900 + (np.asarray(lon) - LON) * 500


def degree_file(x0, y0, w, h, fn=slope, dtype="f4"):
    lat = y0 - (np.arange(h) + 0.5) * 0.0003
    lon = x0 + (np.arange(w) + 0.5) * 0.0005
    a = fn(lat[:, None], lon[None, :]).astype(dtype)
    return tiff(a, change={33922: (12, [0, 0, 0, x0, y0, 0])})


def test_a_slope_comes_out_as_that_slope_with_north_up():
    area = G.Area((-600, -400, 700, 500), 13.0)
    hs = G.Heights(area)
    hs.add(answer(ask(area=area), degree_file(9.0, 54.0, 90, 70)))
    g = hs.finish()
    x, y = np.meshgrid(area.x0 + np.arange(area.nx) * 13.0, area.y0 + np.arange(area.ny) * 13.0)
    assert g.z.shape == area.shape and g.count == 0 and g.words() == ""
    assert np.abs(g.z - slope(*ll(x, y))).max() < 1e-4
    assert g.z[-1, 0] > g.z[0, 0] and g.z[0, -1] > g.z[0, 0]                       # north and east are higher


def test_four_files_join_without_a_seam():
    """The area lies over the corner where four files meet: the same heights as from one file, in any order."""
    def rough(lat, lon):
        return 50 + 9 * np.sin(np.asarray(lat) * 9e3) + 7 * np.cos(np.asarray(lon) * 7e3)

    area = G.Area((-900, -900, 900, 900), 17.0)
    one = G.Heights(area)
    one.add(answer(ask(area=area), degree_file(9.0, 54.0, 90, 70, rough)))
    want = one.finish().z
    four = [degree_file(9.0 + i * 45 * 0.0005, 54.0 - j * 35 * 0.0003, 45, 35, rough) for j in (0, 1) for i in (0, 1)]
    for order in ((0, 1, 2, 3), (3, 1, 0, 2)):
        hs = G.Heights(area)
        for k in order:
            hs.add(answer(ask(area=area), four[k]))
        g = hs.finish()
        assert g.count == 0 and np.abs(g.z - want).max() < 2e-3


def test_a_file_finer_than_the_area_gives_means_not_single_points():
    a = np.zeros((70, 90), "f4")
    a[::2] = 10.0                                                                    # stripes, one point wide
    area = G.Area((-1000, -500, 1000, 500), 120.0)                                   # 4 rows of the file per point
    hs = G.Heights(area)
    hs.add(answer(ask(area=area), tiff(a)))
    assert np.abs(hs.finish().z - 5.0).max() < 0.6


def test_holes_are_filled_and_counted():
    a = degree_file(9.0, 54.0, 90, 70)
    area = G.Area((-900, -600, 900, 600), 25.0)

    def holed(lat, lon):
        z = slope(lat, lon)
        return np.where((np.abs(lat - LAT) < 0.002) & (np.abs(lon - LON) < 0.003), -9999.0, z)

    hs = G.Heights(area)
    hs.add(answer(ask(area=area), degree_file(9.0, 54.0, 90, 70, holed)))
    g = hs.finish()
    full = G.Heights(area)
    full.add(answer(ask(area=area), a))
    want = full.finish().z
    assert g.count == g.holes.sum() and 0.09 < g.share < 0.14                        # 600 x 400 m of 1800 x 1200
    assert np.isfinite(g.z).all() and "%" in g.words()
    assert np.abs((g.z - want)[~g.holes]).max() < 0.2                                # the rim takes its known side
    lo, hi = want[g.holes].min(), want[g.holes].max()
    assert g.z[g.holes].min() > lo - 0.5 and g.z[g.holes].max() < hi + 0.5
    assert np.abs(np.diff(g.z, axis=0)).max() < 4 and np.abs(np.diff(g.z, axis=1)).max() < 4    # no step at the rim


def test_filling_any_shape_of_hole():
    rng = np.random.default_rng(3)
    for shape in ((1, 1), (1, 9), (7, 1), (33, 50), (64, 64)):
        z = rng.uniform(5, 6, shape)
        keep = rng.random(shape) < 0.1
        keep.flat[0] = True
        out = G._filled(np.where(keep, z, np.nan))
        assert np.array_equal(out[keep], z[keep]) and out.min() >= 5 - 1e-9 and out.max() <= 6 + 1e-9


def test_land_cover_takes_the_nearest_kind():
    area = G.Area((-803, -507, 800, 500), 20.0)            # no point on the line between two squares
    c = G.Cover(area)
    c.add(answer(ask("kinds_deflate", area), data("kinds_deflate")))
    kinds, none = c.finish()
    x, y = np.meshgrid(area.x0 + np.arange(area.nx) * 20.0, area.y0 + np.arange(area.ny) * 20.0)
    lat, lon = ll(x, y)
    want = WANT["kinds_deflate"][np.floor((54.0 - lat) / 0.0003).astype(int), np.floor((lon - 9.0) / 0.0005).astype(int)]
    assert np.array_equal(kinds, want) and none == (want == 0).sum()
    assert G.WORLDCOVER[80] == "water"


def test_over_the_date_line():
    """Two files meet at 180 degrees; the projection gives longitudes from -180 to 180."""
    def there(x, y):
        return LAT + np.asarray(y) / 1e5, (180.0 + np.asarray(x) / 1e5 + 180.0) % 360.0 - 180.0

    def fn(lat, lon):
        return 100 + ((np.asarray(lon) + 360.0) % 360.0 - 180.0) * 3000 + 0 * lat

    area = G.Area((-900, -300, 900, 300), 20.0)
    hs = G.Heights(area)
    for x0 in (180.0 - 60 * 0.0005, -180.0):
        q = G.Request(area, G.file_xy(there, 4326), 4326)
        hs.add(answer(q, degree_file(x0, 54.0, 60, 70, fn)))
        assert q.told()["window"][2] - q.told()["window"][0] < 30
    g = hs.finish()
    x = area.x0 + np.arange(area.nx) * 20.0
    assert g.count == 0 and np.abs(g.z - (100 + x / 1e5 * 3000)[None, :]).max() < 0.05


def test_onto_a_terrain():
    t = Terrain.new(120, 60, 1.0)
    area = G.Area.of(t)
    assert area.shape == t.shape
    hs = G.Heights(area)
    hs.add(answer(ask(area=area), degree_file(9.0, 54.0, 90, 70)))
    g = hs.finish()
    zero = G.put_on(t, g)
    assert zero == pytest.approx(float(slope(LAT, LON)), abs=1e-3)
    assert float(t.height(0.0, 0.0)) == pytest.approx(0.0, abs=1e-4)
    assert float(t.height(30.0, 50.0)) == pytest.approx(float(slope(*ll(30.0, 50.0))) - zero, abs=1e-3)
    assert G.put_on(t, g, zero=90.0) == 90.0 and float(t.height(0, 0)) == pytest.approx(zero - 90, abs=1e-3)
    with pytest.raises(G.HeightFileError, match="another terrain"):
        G.put_on(Terrain.new(300, 300, 1.0), g)


def test_areas_that_are_refused():
    for rect, step in (((0, 0, 0, 5), 1), ((0, 0, 5, 5), 0), ((0, 0, math.nan, 5), 1), ((0, 0, 5), 1), ("abcd", 1)):
        with pytest.raises(G.HeightFileError):
            G.Area(rect, step)
    with pytest.raises(G.HeightFileError, match="million points"):
        G.Area((0, 0, 1e5, 1e5), 1.0)
    with pytest.raises(G.HeightFileError, match="no formulas"):
        G.file_xy(ll, 28992)


# --------------------------------------------------------------------------------------------------------------------
# PNG height tiles
# --------------------------------------------------------------------------------------------------------------------

def png(rgb, filters=(0,), cut=None, **head):
    h, w, ch = rgb.shape
    a = rgb.astype(int)
    left = np.zeros_like(a)
    left[:, 1:] = a[:, :-1]
    up = np.zeros_like(a)
    up[1:] = a[:-1]
    corner = np.zeros_like(a)
    corner[1:, 1:] = a[:-1, :-1]
    p = left + up - corner
    pa, pb, pc = abs(p - left), abs(p - up), abs(p - corner)
    paeth = np.where((pa <= pb) & (pa <= pc), left, np.where(pb <= pc, up, corner))
    guess = (np.zeros_like(a), left, up, (left + up) // 2, paeth)
    rows = b"".join(bytes([f]) + ((a[i] - guess[f][i]) % 256).astype("u1").tobytes()
                    for i in range(h) for f in (filters[i % len(filters)],))

    def chunk(kind, d):
        return struct.pack(">I", len(d)) + kind + d + struct.pack(">I", zlib.crc32(kind + d))

    ihdr = struct.pack(">IIBBBBB", head.get("w", w), head.get("h", h), head.get("depth", 8),
                       head.get("colour", 2 if ch == 3 else 6), 0, 0, head.get("laced", 0))
    z = zlib.compress(rows)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", z[:50]) + chunk(b"IDAT", z[50:]) + \
        chunk(b"IEND", b"")


def terrarium(z):
    v = np.round((np.asarray(z) + 32768) * 256).astype(int)
    return np.stack([v >> 16, v >> 8 & 255, v & 255], axis=-1).astype("u1")


def test_png_heights_through_every_filter():
    rng = np.random.default_rng(2)
    z = np.round((rng.uniform(-400, 8000, (64, 64))) * 256) / 256
    for f in ((0,), (1,), (2,), (3,), (4,), (4, 3, 2, 1, 0)):
        assert np.array_equal(G.png_heights(png(terrarium(z), f)), z.astype("f4"))
    rgba = np.concatenate([terrarium(z), np.full((64, 64, 1), 255, "u1")], axis=2)
    rgba[5, 6, 3] = 0                                                              # see-through = nothing here
    got = G.png_heights(png(rgba, (4, 1)))
    assert np.isnan(got[5, 6]) and np.isnan(got).sum() == 1
    assert np.isnan(G.png_heights(png(np.zeros((16, 16, 3), "u1")))).all()         # -32768


def test_png_tiles_that_are_refused():
    good = png(terrarium(np.full((32, 32), 12.0)), (4,))
    for raw, words in ((b"", "not a PNG"), (good[:-20], "cut off"), (good[:40], "cut off"),
                       (good[:70] + b"\x55" + good[71:], "cut off"),
                       (png(terrarium(np.zeros((32, 32))), w=100000, h=100000), "100,000 x 100,000"),
                       (png(terrarium(np.zeros((32, 32))), w=64, h=64), "cut off"),
                       (png(terrarium(np.zeros((32, 32))), w=16, h=16), "cut off"),
                       (png(terrarium(np.zeros((32, 32))), depth=16), "another way"),
                       (png(terrarium(np.zeros((32, 32))), laced=1), "another way")):
        with pytest.raises(G.HeightFileError, match=words):
            G.png_heights(raw)


def web_height(lat, lon):
    return 200 + (np.asarray(lat) - LAT) * 4000 + (np.asarray(lon) - LON) * 2500


def web_file(tile):
    zoom, tx, ty = tile
    n = 2 ** zoom
    c = (np.arange(256) + 0.5) / 256
    lon = (tx + c) / n * 360 - 180
    lat = np.degrees(np.arctan(np.sinh(math.pi * (1 - 2 * (ty + c) / n))))
    return png(terrarium(web_height(lat[:, None], lon[None, :])), (1, 2))


def test_web_tiles_from_the_plan_to_the_ground():
    def true_ll(x, y):                                                             # round-earth metres here
        return LAT + np.asarray(y) / 111000.0, LON + np.asarray(x) / (111000.0 * math.cos(math.radians(LAT)))

    area = G.Area((-600, -600, 600, 600), 5.0)
    tiles = G.web_tiles(area, true_ll)
    zoom = tiles[0][0]
    metres = 2 * math.pi * G.R_WEB * math.cos(math.radians(LAT)) / 256 / 2 ** zoom
    assert metres <= 5.0 * 1.01 < 2 * metres and len(tiles) == len(set(tiles)) and 1 < len(tiles) <= 9
    hs = G.Heights(area)
    for t in tiles:
        hs.add(G.web_raster(t, web_file(t), true_ll))
    g = hs.finish()
    x, y = np.meshgrid(area.x0 + np.arange(area.nx) * 5.0, area.y0 + np.arange(area.ny) * 5.0)
    assert g.count == 0 and np.abs(g.z - web_height(*true_ll(x, y))).max() < 0.02
    assert {t[0] for t in G.web_tiles(G.Area((-50, -50, 50, 50), 0.5), true_ll)} == {G.WEB_ZOOM}


def test_web_tiles_at_the_ends_of_the_map():
    with pytest.raises(G.HeightFileError, match="85 degrees"):
        G.web_tiles(G.Area((-500, -500, 500, 500), 5.0), lambda x, y: (np.asarray(y) / 1e5 + 86.0, np.asarray(x) / 1e5))
    tiles = G.web_tiles(G.Area((-500, -500, 500, 500), 5.0),
                        lambda x, y: (np.asarray(y) / 1e5, (np.asarray(x) / 1e5 + 360.0) % 360.0 - 180.0))
    n = 2 ** tiles[0][0]
    assert {t[1] for t in tiles} == {0, n - 1}                                     # both sides of the date line
    with pytest.raises(G.HeightFileError, match="height tiles"):
        G.web_tiles(G.Area((-40000, -40000, 40000, 40000), 20.0), ll, zoom=15)


def test_nothing_but_numpy_and_no_network():
    with open(G.__file__, encoding="utf-8") as fh:
        got = {ln.split()[1].split(".")[0] for ln in fh if ln.startswith(("import ", "from "))}
    assert got == {"__future__", "math", "re", "struct", "zlib", "dataclasses", "numpy"}


# ---- task 0834g: the unit of the heights is known or asked; -9999 never becomes a pit ------------------------------

def vertical(system=None, unit=None):
    keys = [k for key, v in ((4096, system), (4099, unit)) if v is not None for k in (key, 0, 1, v)]
    return {34735: (3, [1, 1, 0, 3 + len(keys) // 4] + GEO[4:] + keys)}


def said(text):
    return {42112: (2, f'<Item role="unittype">{text}</Item>\0'.encode())}


@pytest.mark.parametrize("system", sorted(G._FEET_SYSTEMS))
def test_every_height_system_in_feet_is_refused(system):
    assert system in (5614, 5702, 5754, 6130, 6131, 6132, 6358, 6359, 6360, 8050, 8051, 8052, 8053, 8228, 8897, 10919)
    with pytest.raises(G.HeightFileError, match=f"EPSG {system}, counts in feet") as e:
        answer(ask(), tiff(HILL, change=vertical(system)))
    assert not isinstance(e.value, G.HeightUnitUnknown)          # feet are known: nothing to ask
    with pytest.raises(G.HeightFileError, match="feet"):
        answer(ask(metres=True), tiff(HILL, change=vertical(system)))


@pytest.mark.parametrize("change", [
    vertical(), vertical(0), vertical(3855), vertical(5703), vertical(4979), vertical(unit=9001),
    vertical(3855, 9001), vertical(32767, 9001), {**vertical(5103), **said("m")}])
def test_heights_in_metres_are_read(change):
    assert np.array_equal(answer(ask(), tiff(HILL, change=change)).a, HILL)


@pytest.mark.parametrize("change", [vertical(32767), vertical(5103), vertical(5030), vertical(6360, 9001),
                                    {**vertical(8228), **said("m")}])
def test_an_unknown_unit_is_asked_about(change):
    raw = tiff(HILL, change=change)
    with pytest.raises(G.HeightUnitUnknown, match="metres or in feet"):
        answer(ask(), raw)
    assert np.array_equal(answer(ask(metres=True), raw).a, HILL)


def test_depths_are_not_heights():
    with pytest.raises(G.HeightFileError, match="depths"):
        answer(ask(), tiff(HILL, change=vertical(5706)))


@pytest.mark.parametrize("unit", [9002, 9003])
def test_a_unit_in_feet_beats_a_height_system_in_metres(unit):
    with pytest.raises(G.HeightFileError, match="not in metres"):
        answer(ask(metres=True), tiff(HILL, change=vertical(5703, unit)))


MIDDLE = {33922: (12, [0, 0, 0, LON - 16 * 0.0005, LAT + 16 * 0.0003, 0])}      # 32 x 32 points round the area


def averaged(a):
    """A smaller copy as GDAL makes it when the file does not say which number is empty: -9999 is averaged in."""
    return ((a[::2, ::2] + a[1::2, ::2] + a[::2, 1::2] + a[1::2, 1::2]) / 4).astype("f4")


@pytest.mark.parametrize("mark", [-9999.0, -9999.9])
def test_an_unsaid_mark_never_makes_a_pit_through_a_smaller_copy(mark):
    a = np.full((32, 32), 100.0, "f4")
    a[9:14, 11:15] = mark                                           # odd edges: the copy has means of mark and ground
    small = averaged(a)
    assert -12000 < small.min() < -100 and ((small > -9990) & (small < 0)).any()
    area = G.Area((-400, -300, 400, 300), 130.0)                   # coarse: the smaller copy would do
    raw = tiff(a, tile=16, smaller=small, change=MIDDLE)
    h = G.Heights(area)
    h.add(answer(ask(area=area), raw))
    assert np.allclose(h.finish().z, 100.0, atol=1e-3)


def test_a_file_that_says_its_mark_keeps_using_the_smaller_copy():
    a = np.full((32, 32), 100.0, "f4")
    q = ask(area=G.Area((-400, -300, 400, 300), 130.0))
    answer(q, tiff(a, smaller=a[::2, ::2], change={**MIDDLE, 42113: (2, b"-9999\0")}))
    assert q.told()["width"] == 16


@pytest.mark.parametrize("depth", [1, 2, 4, 8])
def test_map_tile_palette_including_packed_pixels(depth):
    # A stretch of sea with only two colours. Seven pixels leave padding at the right edge.
    expected = np.indices((7, 7)).sum(axis=0) % 2
    bits = np.zeros((7, 7, depth), np.uint8)
    bits[:, :, -1] = expected
    rows = np.packbits(bits.reshape(7, -1), axis=1)
    data = png(rows[:, :, None], (0, 1, 2, 3, 4), w=7, depth=depth, colour=3)
    palette = np.array([[110, 150, 210], [230, 238, 255]], np.uint8)
    block = b"PLTE" + palette.tobytes()
    data = data[:33] + struct.pack(">I", 6) + block + struct.pack(">I", zlib.crc32(block)) + data[33:]
    assert np.array_equal(G._png(data, indexed=True), palette[expected])
    with pytest.raises(G.HeightFileError):
        G.png_heights(data)
