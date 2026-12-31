"""Task 0863b: the fetched place without Blender – the table, the square, the questions, the folder, own files, the company's
word in a set-up file. No network; every place here is made up."""

import ast
import gzip
import json
import os
import re
from pathlib import Path

import numpy as np
import place_server as SV
import pytest

from fresing_render.core import geotiff, locations as L, mapdata, place_store as P, real_place

ROOT = Path(__file__).resolve().parent.parent
LAT, LON = SV.LAT, SV.LON


@pytest.fixture(scope="module")
def srv():
    s = SV.Server()
    yield s
    s.close()


def raster_got(srv, sq, key):
    """A source's answer as the fetcher makes it, read from the test server's files directly."""
    files, sizes = {}, {}
    for name, path, _ in P.files_of(sq, key):
        data = srv.files[f"/{key}/{path}"]
        ask, pieces = P.request(sq, key), P.Pieces(len(data))
        while todo := ask.needs():
            for a, n in todo:
                ask.feed(a, data[a:a + n])
                pieces.add(a, data[a:a + n])
        files[name], sizes[name] = pieces.to_bytes(), len(data)
    return P.got(key, files, origin="the test", sizes=sizes)


def bare(names) -> list:
    """The folder's names without the 8 characters of each file's checksum."""
    return sorted(re.sub(r"-[0-9a-f]{8}(?=\.(json\.gz|zip)$)", "", n) for n in names)


def three(srv, sq):
    return [P.map_got(SV.MAP, mapdata.read(SV.MAP), "the test"), raster_got(srv, sq, "heights"), raster_got(srv, sq, "cover")]


# ------------------------------------------------------------------------------------------------------------ the network

NETWORK = {"urllib.request", "urllib.error", "http", "socket", "ssl", "ftplib", "smtplib", "requests", "httpx", "aiohttp",
           "asyncio", "socketserver", "xmlrpc", "websockets", "urllib3", "telnetlib", "poplib", "imaplib", "webbrowser"}
#: every file of the app that may reach the network. A new one needs a row in docs/COMPANY-USE.md – and the owner's yes.
MAY = {"blender/assets_install.py", "blender/place_fetch.py", "core/addon_guard.py", "core/ambientcg.py", "core/helper_link.py", "core/libraries.py",
       "core/polyhaven.py", "core/updates.py", "core/web3d_turn.py", "server/client.py", "server/receiver.py"}


def network_imports(path) -> set:
    out = set()
    for n in ast.walk(ast.parse(Path(path).read_text(encoding="utf-8"))):
        names = [a.name for a in n.names] if isinstance(n, ast.Import) else \
            [n.module or ""] + [f"{n.module}.{a.name}" for a in n.names] if isinstance(n, ast.ImportFrom) and not n.level else []
        out |= {x for x in names if x in NETWORK or x.split(".")[0] in NETWORK}
        if isinstance(n, ast.Call) and getattr(n.func, "id", getattr(n.func, "attr", "")) in ("__import__", "import_module"):
            out |= {a.value for a in n.args if isinstance(a, ast.Constant) and str(a.value) in NETWORK}
    return out


def test_only_the_fetcher_reaches_the_network():
    """No other file of a real place imports a network module – and no new file of the app at all."""
    have = {p.relative_to(ROOT / "fresing_render").as_posix() for p in (ROOT / "fresing_render").rglob("*.py")
            if network_imports(p) - {"webbrowser"}}
    assert "blender/place_fetch.py" in have
    assert not have - MAY, "a new file reaches the network"
    for f in ("place_store", "real_place", "mapdata", "geotiff", "geo", "real_tables", "real_shapes", "real_roads"):
        assert not network_imports(ROOT / "fresing_render" / "core" / f"{f}.py")


def test_every_server_named_in_the_code_is_in_the_table():
    src = (ROOT / "fresing_render/blender/place_fetch.py").read_text(encoding="utf-8")
    assert not re.findall(r"https?://[a-z0-9]", src), "an address in the fetcher itself"
    hosts = set(re.findall(r"https?://([a-z0-9.-]+)", (ROOT / "fresing_render/core/place_store.py").read_text(encoding="utf-8")))
    assert hosts == {re.match(r"https://([^/]+)/", s.base)[1] for s in P.SOURCES}
    page = (ROOT / "docs/COMPANY-USE.md").read_text(encoding="utf-8")
    assert all(h in page for h in hosts), "docs/COMPANY-USE.md names every server"


def test_an_address_outside_the_table_is_none_of_its_rows():
    for s in P.SOURCES:
        assert P.allowed(s.base + "x", s.key)
        assert P.BY_KEY[P.in_table(s.base + "x")].base == s.base        # (the fine heights stand in two rows: one server)
    host = P.BY_KEY["map"].base.split("/")[2]
    for bad in (f"https://{host}.evil.org/api/x", f"http://{host}/api/x", f"https://{host}/other", f"https://{host}/api/../x",
                f"https://{host}/api/%2e%2e/x", f"https://{host}/api/a b", f"https://{host}/api/é", ""):
        assert P.in_table(bad) == ""
    one = P.Policy("on", {"heights": "https://x.org/", "cover": "https://x.org/dem/"})
    assert P.allowed("https://x.org/dem/a.tif", "heights", one) and P.allowed("https://x.org/dem/a.tif", "cover", one)
    own = P.Policy("ask", {"map": "https://maps.example.org/api/"})
    assert P.in_table("https://maps.example.org/api/interpreter", own) == "map"
    assert P.in_table(P.BY_KEY["map"].base + "interpreter", own) == "", "the public one is not asked beside the own one"
    rows = P.table(own)
    assert [r["key"] for r in rows] == list(P.KEYS) and "maps.example.org" in rows[0]["to"]
    assert all(r[k] for r in rows for k in ("title", "sends", "to", "host", "why"))


# ------------------------------------------------------------------------------------------------------------- the square

def test_the_square_and_its_words():
    sq = P.Square.of(53.5373, 9.918, 1000)
    assert sq == P.Square.of(53.53730001, 9.91800001, 1000.04, 1000) and sq.key == P.Square.of(53.5373, 9.918, 1000).key
    assert sq.words() == "53.5373 N 9.918 E, 1,000 x 1,000 m"
    assert not set(sq.file_name()) & set('<>:"/\\|?*') and P.Square.from_data(sq.to_data()) == sq
    for bad in ((91, 0, 1000), (0, 0, 20), (0, 0, 99999), (float("nan"), 0, 1000)):
        with pytest.raises(P.PlaceStoreError):
            P.Square.of(*bad)
    with pytest.raises(P.PlaceStoreError):
        P.Square.from_data({"lat": 1})


def test_the_size_line_warns_from_4_km2_and_never_blocks():
    small, big, huge = (P.expect(P.Square.of(52, 4.5, s)) for s in (1000, 2000, 10000))
    assert small.level != "warning" and big.level == "warning" and huge.level == "warning"
    assert "MB" in small.words and "half a minute" in small.words and "minutes" in huge.words
    assert small.mb < big.mb < huge.mb and small.seconds < big.seconds < huge.seconds
    assert P.expect(P.Square.of(52, 4.5, 1000), ("map",)).mb < small.mb


def test_which_files_a_square_needs():
    def names(lat, lon, side, key):
        return [n for n, _, _ in P.files_of(P.Square.of(lat, lon, side), key)]
    assert names(52.5, 4.5, 1000, "heights") == ["heights-N52E004.zip"]
    assert [p for _, p, _ in P.files_of(P.Square.of(52.5, 4.5, 1000), "heights")] == [
        "Copernicus_DSM_COG_10_N52_00_E004_00_DEM/Copernicus_DSM_COG_10_N52_00_E004_00_DEM.tif"]
    assert [p for _, p, _ in P.files_of(P.Square.of(52.5, 4.5, 1000), "cover")] == ["ESA_WorldCover_10m_2021_v200_N51E003_Map.tif"]
    assert names(44, -30, 1000, "heights") == ["heights-N43W031.zip", "heights-N43W030.zip", "heights-N44W031.zip",
                                               "heights-N44W030.zip"]
    assert names(-0.5, -0.5, 1000, "heights") == ["heights-S01W001.zip"] and names(-0.5, -0.5, 1000, "cover") == ["cover-S03W003.zip"]
    assert set(names(0.5, 180, 1000, "heights")) == {"heights-N00E179.zip", "heights-N00W180.zip"}, "over the date line"
    # 520 m from the border, half a square of 500 m: the file next door is needed for the points in between
    lat = 52 + (500 + 20) / 111_250
    assert len(names(lat, 4.5, 1000, "heights")) == 2 and len(names(lat + 0.01, 4.5, 1000, "heights")) == 1


def test_the_question_to_the_map_server():
    q = P.query(P.Square.of(52, 4.5, 1000))
    s, w, n, e = P.Square.of(52, 4.5, 1000).box()
    assert f"[bbox:{s:.6f},{w:.6f},{n:.6f},{e:.6f}]" in q and "[out:json]" in q and "timeout:" in q and "maxsize:" in q
    for key in ("highway", "building", "waterway", "natural", "landuse", "railway"):
        assert f'way["{key}"];' in q
    points = re.search(r'node\["railway"~"\^\(([a-z_|]+)\)\$"\];', q)[1].split("|")    # task 0906a: turnouts, buffers, signals …
    assert {"switch", "buffer_stop", "level_crossing", "signal", "turntable"} <= set(points) and points == sorted(points)
    relations = [r for r in q.splitlines() if r.startswith("relation")]
    assert relations and all(r == 'relation["type"="building"];' or '["type"="multipolygon"]' in r for r in relations)
    assert "nature_reserve" in q and "coastline" not in q and "bay" not in q.replace("leisure", "")
    assert q.count("(") == q.count(")") and q.count("[") == q.count("]") and q.count('"') % 2 == 0 and q.isascii()
    big = P.query(P.Square.of(52, 4.5, 12000))
    assert int(re.search(r"timeout:(\d+)", big)[1]) <= 180 and int(re.search(r"maxsize:(\d+)", big)[1]) <= 2 ** 30


# --------------------------------------------------------------------------------------------------------------- the pieces

def test_the_parts_of_a_file():
    whole = bytes(range(256)) * 40
    p = P.Pieces(len(whole))
    for a, b in ((0, 100), (100, 300), (250, 400), (10000, 10240)):
        p.add(a, whole[a:b])
    q = P.Pieces.from_bytes(p.to_bytes(), len(whole))
    assert q.get(50, 340) == whole[50:390] and q.get(10100, 5000) == whole[10100:]
    with pytest.raises(P.PlaceStoreError, match="not kept"):
        q.get(390, 100)
    for bad in (b"", b"PK\3\4junk", p.to_bytes()[:-30]):
        with pytest.raises(P.PlaceStoreError):
            P.Pieces.from_bytes(bad)


# --------------------------------------------------------------------------------------------------------------- the folder

def test_kept_and_read_again_without_a_network(srv, tmp_path, monkeypatch):
    import socket
    monkeypatch.setattr(socket, "socket", lambda *a, **k: pytest.fail("the network was used"))
    sq = P.Square.of(LAT, LON, 400)
    f = P.write(str(tmp_path / "Yard é_place"), sq, three(srv, sq), "0.2.1")
    assert bare(os.listdir(f)) == sorted([P.CREDITS_TXT, P.PLACE_JSON, P.MAP_FILE, "cover-N42W030.zip", "cover-N42W033.zip"]
                                           + [f"heights-{t}.zip" for t in ("N43W030", "N43W031", "N44W030", "N44W031")])
    assert P.look(f) and P.look(f, sq, P.KEYS) and not P.look(f, P.Square.of(LAT, LON, 410))
    k = P.load(f)
    pl = k.make()
    x0, y0, x1, y1 = real_place.rect_of(400, 400)
    X, Y = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
    assert k.heights.shape == k.cover.shape == X.shape and np.abs(k.heights - SV.height(*sq.ll(X, Y))).max() < 0.02
    assert set(np.unique(k.cover)) == {10, 30} and k.cover[0, -1] == 10 and k.cover[0, 0] == 30
    assert pl.counts and len(pl.workshop.rooms if hasattr(pl.workshop, "rooms") else [1]) and pl.lat == LAT
    text = Path(f, P.CREDITS_TXT).read_text(encoding="utf-8-sig")
    assert "© OpenStreetMap contributors (openstreetmap.org/copyright)" in text and "Copernicus" in text and "WorldCover" in text
    assert k.credits()[0] == "© OpenStreetMap contributors (openstreetmap.org/copyright)" and len(k.credits()) == 3


def test_a_changed_or_missing_file_is_said(srv, tmp_path):
    sq = P.Square.of(LAT, LON, 400)
    f = P.write(str(tmp_path / "a_place"), sq, three(srv, sq))
    m = next(Path(f).glob("map-*.json.gz"))
    good = m.read_bytes()
    m.write_bytes(good[:-1] + b"x")
    with pytest.raises(P.PlaceStoreError, match="damaged or was changed"):
        P.load(f)
    m.write_bytes(good[:-9])
    assert not P.look(f)
    m.unlink()
    assert not P.look(f)
    with pytest.raises(P.PlaceStoreError, match="is gone"):
        P.load(f)
    with pytest.raises(P.PlaceStoreError, match="holds no fetched place"):
        P.load(str(tmp_path / "nothing"))


@pytest.mark.parametrize("change, words", [
    (lambda d: d.update(format_version=9), "newer Fresing Render"),
    (lambda d: d.update(format="else"), "holds no fetched place"),
    (lambda d: d.pop("square"), "does not say where"),
    (lambda d: d["sources"][0]["files"][0].update(name="../../x"), "cannot be right"),
    (lambda d: d["sources"][0]["files"][0].update(name="C:x"), "cannot be right"),
    (lambda d: d["sources"][0]["files"][0].update(name="place.json"), "cannot be right"),
    (lambda d: d["sources"][0]["files"][0].update(bytes="many"), "cannot be right"),
    (lambda d: d["sources"][0].update(key=["map"]), "no map"), (lambda d: d["sources"][0].update(empty=5), "cannot be right"),
    (lambda d: d["sources"][0].update(crs="abc"), "cannot be right"), (lambda d: d["sources"].append(d["sources"][0]), "cannot be right"),
    (lambda d: d["sources"][0]["files"][0].update(whole="x"), "cannot be right"),
    (lambda d: d["sources"][0].update(credit=5), "cannot be right"),
    (lambda d: d.update(sources=5), "no map")])
def test_a_list_that_cannot_be_right(srv, tmp_path, change, words):
    sq = P.Square.of(LAT, LON, 400)
    f = P.write(str(tmp_path / "a_place"), sq, three(srv, sq)[:1])
    d = json.loads(Path(f, P.PLACE_JSON).read_text(encoding="utf-8"))
    change(d)
    Path(f, P.PLACE_JSON).write_text(json.dumps(d), encoding="utf-8")
    with pytest.raises(P.PlaceStoreError, match=words):
        P.load(f)


@pytest.mark.parametrize("raw", [b"", b"[]", b"{", b"\xff\xfe\0", b"[" * 100000, b'{"format": 1}'])
def test_junk_as_the_list(tmp_path, raw):
    (tmp_path / P.PLACE_JSON).write_bytes(raw)
    with pytest.raises(P.PlaceStoreError):
        P.read(str(tmp_path))
    assert not P.look(str(tmp_path))


def test_a_new_square_replaces_the_old_one_and_leaves_other_files(srv, tmp_path):
    a, b = P.Square.of(LAT, LON, 400), P.Square.of(LAT, LON, 300)
    f = P.write(str(tmp_path / "a_place"), a, three(srv, a))
    Path(f, "my notes.txt").write_text("mine")
    P.write(f, b, three(srv, b)[:1])
    assert bare(os.listdir(f)) == sorted([P.CREDITS_TXT, P.PLACE_JSON, P.MAP_FILE, "my notes.txt"]) and P.look(f, b)


def test_stopped_or_failed_while_writing_changes_nothing(srv, tmp_path, monkeypatch):
    a, b = P.Square.of(LAT, LON, 400), P.Square.of(LAT, LON, 300)
    f = P.write(str(tmp_path / "a_place"), a, three(srv, a))
    was = {n: Path(f, n).read_bytes() for n in os.listdir(f)}
    for how in ({"stop": lambda: True}, {"commit": lambda: False}):
        with pytest.raises(P.PlaceStoreError):
            P.write(f, b, three(srv, b), **how)
        assert {n: Path(f, n).read_bytes() for n in os.listdir(f)} == was
    with pytest.raises(P.PlaceStoreError):
        P.write(str(tmp_path / "new_place"), b, three(srv, b), commit=lambda: False)
    assert not (tmp_path / "new_place").exists(), "no empty folder is left"

    def full(*a, **k):
        raise OSError(28, "No space left on device")
    other = [P.map_got(SV.MAP + b" ", mapdata.read(SV.MAP), "the test"), *three(srv, b)[1:]]
    real, n = P._move, [0]
    for after in (0, 1, P.PLACE_JSON):                       # full, or a file held by a scanner, at every point: the old place is whole
        for fault, words in ((full, "the disk is full"), (lambda *a: (_ for _ in ()).throw(PermissionError(13, "held")), "another program")):
            n[0] = 0

            def some(a, b, after=after, fault=fault):
                n[0] += 1
                go = n[0] <= after if isinstance(after, int) else os.path.basename(b) != after
                return real(a, b) if go else fault()
            monkeypatch.setattr(P, "_move", some)
            with pytest.raises(P.PlaceStoreError, match=words):
                P.write(f, b, other)
            assert {n: Path(f, n).read_bytes() for n in os.listdir(f)} == was and P.look(f, a)


def test_a_place_that_was_read_is_never_a_newer_apps_loss(srv, tmp_path):
    """A source this app does not know (of a later version) is passed over, the rest is used."""
    sq = P.Square.of(LAT, LON, 400)
    f = P.write(str(tmp_path / "a_place"), sq, three(srv, sq)[:1])
    p = Path(f, P.PLACE_JSON)
    d = json.loads(p.read_text(encoding="utf-8"))
    d["sources"].append({"key": "snow", "files": [{"name": "snow.jpg", "bytes": 3}]})
    p.write_text(json.dumps(d), encoding="utf-8")
    assert P.load(f).map.things


def test_taken_away(srv, tmp_path):
    sq = P.Square.of(LAT, LON, 400)
    f = P.write(str(tmp_path / "a_place"), sq, three(srv, sq))
    Path(f, "my notes.txt").write_text("mine")
    P.remove(f)
    assert os.listdir(f) == ["my notes.txt"]


def test_copied_whole(srv, tmp_path):
    sq = P.Square.of(LAT, LON, 400)
    f = P.write(str(tmp_path / "a_place"), sq, three(srv, sq), "0.2.1")
    Path(f, "my notes.txt").write_text("mine")
    g = P.copy(f, str(tmp_path / "b_place"))
    assert P.look(g, sq, P.KEYS) and not Path(g, "my notes.txt").exists()
    assert [s["fetched"] for s in P.read(g)["sources"]] == [s["fetched"] for s in P.read(f)["sources"]]


# --------------------------------------------------------------------------------------------------------- heights at sea

def test_no_height_file_means_sea_level(srv):
    sq = P.Square.of(LAT, LON, 400)
    z, notes = P.heights_of(sq, [], [(43, -31), (43, -30), (44, -31), (44, -30)])
    assert not z.any() and "sea level" in notes[0]
    r = P.Pieces.from_bytes
    g = raster_got(srv, sq, "heights")
    size = {f["name"]: f["whole"] for f in g.about["files"]}
    some = [r(b, size[n]).answer(P.request(sq, "heights", size[n])) for n, b in g.files.items() if "W030" in n]
    z, notes = P.heights_of(sq, some, [(43, -31), (44, -31)])
    assert not z[:, 0].any() and z[0, -1] == pytest.approx(20, abs=3) and "50 %" in notes[0]


def test_land_without_heights_is_not_called_sea():
    sq = P.Square.of(LAT, LON, 400)
    shape = P.heights_of(sq, [], [(44, -30)])[0].shape
    all_four = [(43, -31), (43, -30), (44, -31), (44, -30)]
    assert "open sea" in P.heights_of(sq, [], all_four, np.full(shape, 80, np.uint8))[1][0]
    assert "though there is land" in P.heights_of(sq, [], all_four, np.full(shape, 30, np.uint8))[1][0]


def test_a_very_big_square_is_read_coarser_and_comes_out_full(monkeypatch, srv):
    sq = P.Square.of(LAT, LON, 1000)
    fine = P.heights_of(sq, [], [(44, -30)])[0].shape
    monkeypatch.setattr(P, "POINTS_MOST", 300_000)
    assert sq.coarser() == 2 and sq.area().step == 2 * sq.step
    g = raster_got(srv, sq, "heights")
    size = {f["name"]: f["whole"] for f in g.about["files"]}
    rs = [P.Pieces.from_bytes(b, size[n]).answer(P.request(sq, "heights", size[n])) for n, b in g.files.items()]
    z = P.heights_of(sq, rs)[0]
    x0, y0, x1, y1 = real_place.rect_of(1000, 1000)
    X, Y = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
    assert z.shape == fine == X.shape and np.abs(z - SV.height(*sq.ll(X, Y))).max() < 0.05
    c = P._finer(np.array([[1, 2], [3, 4]], np.uint8), 2, (3, 3), False)
    assert c.dtype == np.uint8 and set(c.ravel()) <= {1, 2, 3, 4} and c[0, 0] == 1 and c[2, 2] == 4


# --------------------------------------------------------------------------------------------------------------- own files

OSM = """<?xml version="1.0"?><osm version="0.6"><bounds minlat="{a}" minlon="{b}" maxlat="{c}" maxlon="{d}"/>
<node id="1" lat="{a}" lon="{b}"/><node id="2" lat="{c}" lon="{d}"/>
<way id="3"><nd ref="1"/><nd ref="2"/><tag k="highway" v="residential"/></way></osm>"""


def test_from_files(srv, tmp_path):
    sq = P.Square.of(LAT, LON, 400)
    osm = tmp_path / "private folder" / "my export.osm"
    osm.parent.mkdir()
    osm.write_text(OSM.format(a=LAT - .001, b=LON - .001, c=LAT + .001, d=LON + .001))
    tif = tmp_path / "private folder" / "ground 1.tif"
    whole = SV.TG.degree_file(LON - .02, LAT + .01, 90, 70, SV.height)
    tif.write_bytes(whole)
    gots, k = P.from_files(sq, str(osm), [str(tif)], metres=True, surface=False)
    assert k.heights is not None and k.cover is None and not k.surface and k.make().terrain
    f = P.write(str(tmp_path / "a_place"), sq, gots)
    again = P.load(f)
    assert np.array_equal(again.heights, k.heights) and not again.surface
    everything = Path(f, P.PLACE_JSON).read_text(encoding="utf-8") + Path(f, P.CREDITS_TXT).read_text(encoding="utf-8-sig")
    assert "private folder" not in everything and "ground 1.tif" in everything
    assert again.credits()[0].startswith("© OpenStreetMap") and "ground 1.tif" in again.credits()[1]


def test_files_that_do_not_fit_are_said(tmp_path):
    sq = P.Square.of(LAT, LON, 400)
    osm = tmp_path / "far.osm"
    osm.write_text(OSM.format(a=10, b=10, c=10.01, d=10.01))
    with pytest.raises(P.PlaceStoreError, match="lies somewhere else"):
        P.from_files(sq, str(osm))
    osm.write_text(OSM.format(a=LAT, b=LON, c=LAT + .001, d=LON + .001))
    tif = tmp_path / "h.tif"
    with pytest.raises(geotiff.HeightFileError, match="h.tif cannot be opened"):
        P.from_files(sq, str(osm), [str(tif)])
    tif.write_bytes(b"not a tif")
    with pytest.raises(geotiff.HeightFileError, match="h.tif"):
        P.from_files(sq, str(osm), [str(tif)])
    tif.write_bytes(SV.TG.degree_file(9.0, 54.0, 90, 70))
    with pytest.raises((geotiff.HeightFileError, P.PlaceStoreError)):
        P.from_files(sq, str(osm), [str(tif)], metres=True)
    with pytest.raises(mapdata.MapError):
        P.from_files(sq, str(tif))


# ------------------------------------------------------------------------------------------------------- the company's word

def setup(level="company", **data):
    return L.from_data({"format": L.FORMAT, "id": f"x{len(data)}{level}", "level": level, "label": level.title(), **data})


def test_the_company_decides():
    assert P.policy([]) == P.Policy("ask", {}, "")
    for words, use in ((["on"], "on"), (["on", "ask"], "ask"), (["ask", "off", "on"], "off")):
        assert P.policy([(setup(real_place=w), "", "") for w in words]).use == use
    dep, com = setup("department", real_place_servers={"map": "https://dep.example.org/x/"}), \
        setup("company", real_place_servers={"map": "https://com.example.org/api/interpreter"}, real_place="On")
    got = P.policy([(dep, "", ""), (com, "", "")])
    assert got.use == "on" and got.servers == {"map": "https://com.example.org/api/"}
    offline = setup(assets={"online": False})
    assert P.policy([(offline, "", "")]) == P.Policy("off", {}, "Company")
    assert P.policy([(offline, "", ""), (setup("department", real_place="on"), "", "")]).use == "off", "no way round the company"
    assert P.policy([(setup(assets={"online": False}, real_place="ask"), "", "")]).use == "ask"


def test_what_cannot_be_read_never_opens_a_door():
    for v, use in ((True, "ask"), (False, "off"), ("OFF ", "off"), ("maybe", "off"), (3, "off"), (None, "off"), ("", "off")):
        assert setup(real_place=v).real_place == use, v
    for bad in ("ftp://x/", "https://", "https://u:p@x.org/", "https://x.org/?a=1", "not one", 5, "https://x.org/../", "", None,
                "https://x.org:99999/", "https://x.org/a b"):
        s = setup(real_place_servers={"map": bad}, real_place="on")
        assert s.real_place == "off" and s.notes and not s.real_place_servers, bad
    assert setup(real_place_servers=["x"]).real_place == "off"
    s = setup(real_place_servers={"map": "https://Käse.example.org:8443/höhe/a%20b/"})
    assert s.real_place_servers["map"] == "https://xn--kse-qla.example.org:8443/h%C3%B6he/a%20b/"
    s = setup(real_place_servers={"snow": "https://x.org/"})
    assert s.real_place == "" and "snow" in s.notes[0]


def test_the_set_up_file_keeps_it(tmp_path):
    s = setup(real_place="on", real_place_servers={"heights": "http://files.local/dem"})
    assert s.real_place_servers == {"heights": "http://files.local/dem/"}
    p = L.write_setup(str(tmp_path / "a.frsetup"), s)
    back = L.read_setup(p)
    assert (back.real_place, back.real_place_servers, back.notes) == (s.real_place, s.real_place_servers, [])
    plain = setup()
    assert "real_place" not in plain.to_data() and "real_place_servers" not in plain.to_data()
    said = " ".join(L.changes(plain, s))
    assert "without asking" in said and "http://files.local/dem/" in said
    assert not [x for x in L.changes(s, back) if "eal" in x]
    assert L.KIND_KEYS.index("places") == L.KIND_KEYS.index("props") + 1      # at the end when it came: the order is kept


def test_the_map_is_kept_packed_as_it_came():
    raw = gzip.compress(SV.MAP, mtime=0)
    m = mapdata.read(SV.MAP)
    assert P.map_got(raw, m, "x").files.popitem()[1] == raw
    assert gzip.decompress(P.map_got(SV.MAP, m, "x").files.popitem()[1]) == SV.MAP


def test_the_box_holds_the_whole_square_up_to_where_the_maps_end():
    """Task 0976h: near a pole the box did not even hold its own middle; beyond 85 degrees there is no map: refused."""
    import numpy as np
    from fresing_render.core import geo, real_place
    for lat in (-85.0, -60.0, 0.0, 52.0, 71.2, 80.0, 85.0):
        for lon in (0.0, 5.0, 179.999):
            for side in (100.0, 1000.0, real_place.SIZE_MOST):
                sq = P.Square.of(lat, lon, side)
                s, w, n, e = sq.box()
                x0, y0, x1, y1 = real_place.rect_of(side, side)
                x, y = (g.ravel() for g in np.meshgrid(np.linspace(x0, x1, 41), np.linspace(y0, y1, 41)))
                la, lo = geo.Local(lat, lon).ll(x, y)
                assert s <= la.min() and la.max() <= n and s < lat < n
                assert (((lo - w) % 360.0) <= ((e - w) % 360.0)).all()
    for lat in (89.999, 90.0, -90.0, 85.01, -86.0):
        with pytest.raises(P.PlaceStoreError, match="Pole: the maps end at 85 degrees"):
            P.Square.of(lat, 0.0, 1000.0)
        with pytest.raises(P.PlaceStoreError, match="Pole"):
            P.Square.from_data({"lat": lat, "lon": 0.0, "width": 1000.0, "depth": 1000.0})


def test_more_map_details_and_old_download(tmp_path):
    sq = P.Square.of(LAT, LON, 1000)
    q = P.query(sq)
    assert 'relation["type"="building"];' in q and 'way["building:part"];' in q
    assert 'relation["type"="multipolygon"]["building:part"];' in q
    for word in ("waterfall", "rapids", "lock_gate", "sluice_gate", "peak", "earth_bank", "chimney", "artwork"):
        assert any(word in line for line in q.splitlines() if line.startswith("node"))
    assert 'relation["historic"]' not in q and "out count;" in q
    old = dict(generator="Overpass API", elements=[dict(type="node", id=1, lat=LAT, lon=LON, tags={"natural": "tree"})])
    data = json.dumps(old).encode()
    folder = str(tmp_path / "old")
    P.write(folder, sq, [P.map_got(data, mapdata.read(data), "test")])
    kept = P.load(folder)
    assert kept.map.of("tree") and any("Get it again" in n for n in kept.make().notes)
    old["elements"].insert(0, {"type": "count", "id": 0, "tags": {"total": "1"}})
    fresh = mapdata.read(json.dumps(old).encode())
    assert fresh.credit == kept.map.credit and not any("Get it again" in n for n in fresh.notes)
