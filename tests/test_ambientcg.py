"""Task 0510: ambientCG inside the asset picker – without the network.

Their answers are recorded in tests/data/ambientcg/ (made up, in the shape of ambientcg.com/api/v3/assets); a stand-in
server (``Server``) answers every request from them and from small zips made here, and keeps each request with its
headers. Checked: every request carries our program's name; a search sends nothing; the whole list is fetched at most
once a day, page by page, one request at a time; a failure is ONE plain line and nothing is asked again for a while (a
back-off that grows); a download that ends on another site is refused; offline and the company switch ask nothing;
a sky and a texture (the zip's used maps made into one material by the shared maker) are downloaded, used and kept;
every placed datablock has ``fr_lib`` source ambientcg, CC0, the short link."""

import io
import json
import os
import urllib.error
import zipfile

import pytest

from fresing_render.core import ambientcg as AC
from fresing_render.core import asset_picker as AP
from fresing_render.core import libraries as LB

DATA = os.path.join(os.path.dirname(__file__), "data", "ambientcg")
UA = "FresingRender/0.2.999 (asset library)"


def _rec(name):
    with open(os.path.join(DATA, name), encoding="utf-8") as fh:
        return json.load(fh)


class _Resp(io.BytesIO):
    def __init__(self, body, final=None):
        super().__init__(body)
        self.headers = {"Content-Length": str(len(body))}
        self._final = final

    def geturl(self):
        return self._final or "https://ambientcg.com/x"


class Server:
    """Answers like ambientcg.com / acg-media / acg-download from ``pages`` ({url: bytes}); keeps every request (url,
    headers); ``redirect`` = {url: final url} to simulate where a redirect ends; counts requests under way at once."""

    def __init__(self, pages=None):
        self.pages = dict(pages or {})
        self.seen = []
        self.down = False
        self.redirect = {}
        self.busy = 0
        self.most_at_once = 0

    def __call__(self, req, timeout=0):
        self.seen.append((req.full_url, dict(req.header_items())))
        self.busy += 1
        self.most_at_once = max(self.most_at_once, self.busy)
        try:
            if self.down:
                raise urllib.error.URLError("no route to host")
            body = self.pages.get(req.full_url)
            if body is None:
                raise urllib.error.HTTPError(req.full_url, 404, "not found", {}, None)
            return _Resp(body, self.redirect.get(req.full_url))
        finally:
            self.busy -= 1

    def urls(self):
        return [u for u, _h in self.seen]


def _lists():
    return {AC.list_url(k): json.dumps(_rec(f"assets_{k}.json")).encode() for k in AC.TYPES}


# ------------------------------------------------------------------------------------------------ the plain rules


def test_the_list_is_read_safely_and_keeps_their_order():
    got, total = AC.parse_page(_rec("assets_hdri.json"), "hdri")
    assert [x["id"] for x in got] == ["TestSky001", "TestHall002"] and total == 4      # no "../evil", no material
    sky = got[0]
    assert sky["name"] == "Test Sky 001" and "sunny" in sky["tags"] and sky["description"] == "A sunny made-up sky"
    mats, _ = AC.parse_page(_rec("assets_material.json"), "material")
    assert [x["id"] for x in mats] == ["TestPlanks001", "TestBricks002"]                # "Bad id!" is no slug
    assert AC.parse_page("nonsense", "hdri") == ([], 0) and AC.parse_page({"assets": 5}, "hdri") == ([], 0)


def test_only_their_hosts_and_https_are_ever_asked():
    assert AC.safe_url(AC.list_url("hdri")) and AC.safe_url(AC.thumb_url("TestSky001"))
    assert AC.safe_url("https://acg-download.struffelproductions.com/file/x.zip")
    for bad in ("http://ambientcg.com/x", "https://evil.example/x", "https://ambientcg.com.evil.example/x",
                "https://user:pw@ambientcg.com/x", "file:///etc/passwd", None, 5):
        assert not AC.safe_url(bad)
    with pytest.raises(ValueError):
        AC.get("https://evil.example/", "v", 10, opener=Server())
    assert not AC.safe_id("../x") and not AC.safe_id("") and AC.safe_id("TestSky001")


def test_a_redirect_that_ends_elsewhere_is_refused():
    srv = Server({"https://ambientcg.com/get?file=a.zip": b"zip"})
    srv.redirect["https://ambientcg.com/get?file=a.zip"] = "https://evil.example/a.zip"
    with pytest.raises(OSError, match="another site"):
        AC.get("https://ambientcg.com/get?file=a.zip", "v", 10, opener=srv)
    srv.redirect["https://ambientcg.com/get?file=a.zip"] = "https://acg-download.struffelproductions.com/a.zip"
    assert AC.get("https://ambientcg.com/get?file=a.zip", "v", 10, opener=srv) == b"zip"


def test_every_request_carries_our_programs_name_and_never_a_search_word():
    srv = Server(_lists())
    for kind in AC.TYPES:
        AC.fetch_list(kind, "0.2.999", srv, pause=0)
    assert len(srv.seen) == 2
    assert all(h.get("User-agent") == UA for _u, h in srv.seen)
    assert all("q=" not in u and "search" not in u for u in srv.urls())
    assert all("limit=500" in u and "include=type,title,tags,shortDescription,releaseDate" in u for u in srv.urls())
    assert all("downloads" not in u.split("include=")[1] for u in srv.urls())      # the heavy field only per item


def test_a_long_list_is_fetched_page_by_page_one_at_a_time(monkeypatch):
    monkeypatch.setattr(AC, "PAGE", 2)
    items = [{"id": f"Tex{i:03d}", "type": "material", "title": f"Tex {i}", "tags": []} for i in range(5)]
    pages = {AC.list_url("material", off): json.dumps({"totalResults": 5, "assets": items[off:off + 2]}).encode()
             for off in (0, 2, 4)}
    srv = Server(pages)
    slept = []
    monkeypatch.setattr("time.sleep", lambda s: slept.append(s))
    got = AC.fetch_list("material", "v", srv)
    assert [x["id"] for x in got] == [f"Tex{i:03d}" for i in range(5)] and len(srv.seen) == 3
    assert slept == [AC.PAGE_PAUSE, AC.PAGE_PAUSE] and srv.most_at_once == 1
    assert [x["downloads"] for x in got] == [5, 4, 3, 2, 1]                       # their order = most downloaded first
    srv.pages.pop(AC.list_url("material", 2))                                     # one page fails: the whole fetch does
    with pytest.raises(OSError, match="error \\(404\\)"):
        AC.fetch_list("material", "v", srv, pause=0)


def test_a_failure_is_one_plain_line_and_the_backoff_grows():
    srv = Server()
    srv.down = True
    with pytest.raises(OSError, match="ambientCG: no answer"):
        AC.fetch_list("hdri", "v", srv, pause=0)
    with pytest.raises(OSError, match="error \\(404\\)"):
        AC.fetch_list("hdri", "v", Server(), pause=0)
    with pytest.raises(OSError, match="could not be read"):
        AC.fetch_list("hdri", "v", Server({AC.list_url("hdri"): b"<html>"}), pause=0)
    assert [AC.backoff(n) for n in (1, 2, 3, 4, 20)] == [600, 1200, 2400, 4800, 6 * 3600]


def test_the_cache_and_once_a_day(tmp_path):
    p = str(tmp_path / "c" / "list_hdris.json")
    items, _ = AC.parse_page(_rec("assets_hdri.json"), "hdri")
    AC.write_cache(p, items, fetched=1000.0)
    when, back = AC.read_cache(p)
    assert when == 1000.0 and back == items
    assert not AC.stale(1000.0, 1000.0 + AC.MAX_AGE - 1) and AC.stale(1000.0, 1000.0 + AC.MAX_AGE)
    assert AC.stale(0.0) and AC.stale(1e12, 1000.0)


def test_the_plan_per_kind():
    sky = AC.plan("hdri", _rec("downloads_TestSky001.json"), "TestSky001", "4k")
    assert sky["res"] == "4k" and sky["path"] == "TestSky001_4K.zip" and sky["url"].endswith("TestSky001_4K.zip")
    assert AC.plan("hdri", _rec("downloads_TestSky001.json"), "TestSky001", "8k")["res"] == "8k"
    assert AC.plan("hdri", _rec("downloads_TestSky001.json"), "TestSky001")["res"] == "2k"          # the default
    tex = AC.plan("material", _rec("downloads_TestPlanks001.json"), "TestPlanks001")
    assert tex["res"] == "2k" and tex["path"] == "TestPlanks001_2K-JPG.zip"                          # the JPG zip, 2K
    big = AC.plan("material", _rec("downloads_TestPlanks001.json"), "TestPlanks001", "4k")
    assert big["res"] == "4k" and big["url"].startswith("https://ambientcg.com/")                   # not the evil host
    with pytest.raises(ValueError, match="no download"):
        AC.plan("hdri", {"assets": [{"id": "x", "downloads": []}]}, "x")
    with pytest.raises(ValueError, match="no download"):
        AC.plan("material", _rec("downloads_TestSky001.json"), "TestSky001")      # a sky has no JPG zip


def _zip(members):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for n, b in members.items():
            z.writestr(n, b)
    return buf.getvalue()


def test_extract_takes_only_what_is_used(tmp_path):
    z = tmp_path / "m.zip"
    z.write_bytes(_zip({"T_2K-JPG_Color.jpg": b"c", "T_2K-JPG_Roughness.jpg": b"r", "T_2K-JPG_NormalGL.jpg": b"n",
                        "T_2K-JPG_NormalDX.jpg": b"n", "T_2K-JPG_Displacement.jpg": b"d",
                        "T_2K-JPG_AmbientOcclusion.jpg": b"a", "T_2K-JPG_Metalness.jpg": b"m", "T.usda": b"u",
                        "T_PREVIEW.png": b"p", "../../evil_Color.jpg": b"e", "sub/T_Emission.jpg": b"x"}))
    got = AC.extract(str(z), str(tmp_path / "out"), "material")
    assert sorted(got["files"]) == ["T_2K-JPG_AmbientOcclusion.jpg", "T_2K-JPG_Color.jpg", "T_2K-JPG_Displacement.jpg",
                                    "T_2K-JPG_Metalness.jpg", "T_2K-JPG_Roughness.jpg"]
    assert sorted(os.listdir(tmp_path / "out")) == sorted(got["files"]) and not (tmp_path / "evil_Color.jpg").exists()
    h = tmp_path / "h.zip"
    h.write_bytes(_zip({"S_2K_HDR.exr": b"exr", "S_PREVIEW.jpg": b"p", "S.usda": b"u"}))
    assert AC.extract(str(h), str(tmp_path / "o2"), "hdri")["main"] == "S_2K_HDR.exr"
    for members, kind, match in (({"a.txt": b"x"}, "hdri", "no .exr"), ({"S_Roughness.jpg": b"x"}, "material", "no colour")):
        z.write_bytes(_zip(members))
        with pytest.raises(ValueError, match=match):
            AC.extract(str(z), str(tmp_path / "o3"), kind)
    z.write_bytes(b"not a zip")
    with pytest.raises(ValueError, match="not a zip"):
        AC.extract(str(z), str(tmp_path / "o4"), "hdri")


def test_the_sidecar_says_cc0_their_short_link_and_may_travel():
    e = AC.parse_page(_rec("assets_hdri.json"), "hdri")[0][0]
    side = AC.sidecar(e, "hdri", "0.2.999")
    assert side["source"] == "ambientcg" and side["licence"] == "CC0-1.0" and side["pass_on"] is True
    assert side["source_url"] == "https://ambientcg.com/a/TestSky001" and side["source_id"] == "TestSky001"
    assert LB.stamp_value(side)["source_url"] == "https://ambientcg.com/a/TestSky001"
    assert LB.licence_badge(side["licence"]) == "CC0"
    assert AC.credit_line("Bricks 076") == ("Created using Bricks 076 from ambientCG.com, licensed under the Creative "
                                            "Commons CC0 1.0 Universal License.")


def test_the_company_switch_hides_ambientcg():
    assert LB.source_allowed("ambientcg", LB.allowed(None))
    assert not LB.source_allowed("ambientcg", LB.allowed({"assets": {"online": False}}))


# ------------------------------------------------------------------------------------------------ the Blender side

bpy = None
try:
    import bpy  # noqa: F811
except ImportError:
    pass
needs_bpy = pytest.mark.skipif(bpy is None, reason="bpy not installed")


@pytest.fixture(scope="module")
def addon(tmp_path_factory):
    if bpy is None:
        pytest.skip("bpy not installed")
    import fresing_render
    d = tmp_path_factory.mktemp("acg")
    os.environ["FRESING_LIBRARIES_FILE"] = str(d / LB.FILE_NAME)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    from fresing_render.blender import prefs
    if prefs.get() is None:
        bpy.context.preferences.addons.new().module = prefs.ADDON_ID
    yield d
    fresing_render.unregister()
    os.environ.pop("FRESING_LIBRARIES_FILE", None)


def _png(path, rgba=(0.5, 0.4, 0.3, 1.0)):
    img = bpy.data.images.new("t", 8, 8)
    img.pixels = list(rgba) * 64
    img.filepath_raw = str(path)
    img.file_format = "PNG"
    os.makedirs(os.path.dirname(str(path)), exist_ok=True)
    img.save()
    bpy.data.images.remove(img)
    return open(path, "rb").read()


def _exr(path):
    img = bpy.data.images.new("t", 8, 4, float_buffer=True)
    img.filepath_raw = str(path)
    img.file_format = "OPEN_EXR"
    img.save()
    bpy.data.images.remove(img)
    return open(path, "rb").read()


@pytest.fixture()
def acg(addon, tmp_path, monkeypatch):
    """ambientCG answered by a ``Server`` from the recorded answers and small zips made here; the cache, the folders
    and the libraries file in ``tmp_path``; online, the window "open"."""
    from fresing_render.blender import asset_sources, lib_ambientcg as L, libraries, locations, ops_asset_picker
    from fresing_render.blender import material_picker, prefs
    from fresing_render.core import locations as LC
    monkeypatch.setenv(locations.ENV, str(tmp_path / "config" / LC.STATE_FILE))
    monkeypatch.setattr(locations, "documents", lambda: str(tmp_path / "Docs"))
    monkeypatch.setenv(libraries.ENV, str(tmp_path / "config" / LB.FILE_NAME))
    prefs.get().library_path = ""
    locations.forget()
    locations.load()
    asset_sources.forget()
    ops_asset_picker.SEEN.clear()
    monkeypatch.setattr(asset_sources, "online", lambda: True)
    monkeypatch.setattr(L, "root", lambda: str(tmp_path / "cache" / "acg"))
    monkeypatch.setattr(L, "_version", lambda: "0.2.999")
    monkeypatch.setattr(L, "PAUSE", 0)
    from fresing_render.blender import lib_polyhaven
    monkeypatch.setattr(lib_polyhaven, "allowed", lambda: False)         # Poly Haven's own tests are its own
    monkeypatch.setattr(material_picker, "window_open", lambda: True)
    pages = _lists()
    made = tmp_path / "made"
    sky_exr = _exr(made / "sky.exr")
    maps = {f"TestPlanks001_2K-JPG_{n}.jpg": _png(made / f"{n}.png", rgba)
            for n, rgba in (("Color", (0.6, 0.4, 0.2, 1)), ("Roughness", (0.7, 0.7, 0.7, 1)),
                            ("Displacement", (0.5, 0.5, 0.5, 1)), ("AmbientOcclusion", (0.9, 0.9, 0.9, 1)),
                            ("NormalGL", (0.5, 0.5, 1, 1)))}
    zips = {"TestPlanks001_2K-JPG": _zip(dict(maps, **{"TestPlanks001.usda": b"u", "TestPlanks001_PREVIEW.png": b"p"}))}
    for r in ("1K", "2K", "4K", "8K"):
        zips[f"TestSky001_{r}"] = _zip({f"TestSky001_{r}_HDR.exr": sky_exr, "TestSky001_PREVIEW.jpg": b"p"})
    for aid in ("TestSky001", "TestPlanks001"):
        ans = _rec(f"downloads_{aid}.json")
        for d in ans["assets"][0]["downloads"]:
            name = d["url"].rsplit("=", 1)[-1][:-4]
            if name in zips:
                d["size"] = len(zips[name])
                pages[d["url"]] = zips[name]
        pages[AC.downloads_url(aid)] = json.dumps(ans).encode()
        pages[AC.thumb_url(aid)] = _png(made / f"thumb_{aid}.png")
    srv = Server(pages)
    monkeypatch.setattr(L, "OPENER", srv)
    L.forget()
    yield srv
    L.forget()
    locations.forget()
    asset_sources.forget()


def _items(kind):
    from fresing_render.blender import libraries
    return [i for i in libraries.items(kind) if i.source == "ambientcg"]


@needs_bpy
def test_ambientcg_is_a_source_on_the_photos_and_materials_tabs_after_fresing(acg):
    from fresing_render.blender import lib_ambientcg as L, libraries
    keys = [k for k, _l in libraries.picker_sources()]
    assert keys.index("pack") < keys.index("ambientcg") and dict(libraries.picker_sources())["ambientcg"] == "ambientCG"
    for kind in ("hdri", "material"):
        assert L.refresh(kind, force=True, wait=True)
        got = _items(kind)
        assert got and all(i.source_label == "ambientCG" and i.badge == "CC0" and i.note == "from ambientCG"
                           and i.may_travel == "yes" and not i.on_pc for i in got)
    assert _items("prop") == [] and len(acg.seen) == 2 and all(h.get("User-agent") == UA for _u, h in acg.seen)
    assert {i.name for i in _items("hdri")} == {"Test Sky 001", "Test Hall 002"}


@needs_bpy
def test_the_list_comes_from_the_cache_and_is_fetched_at_most_once_a_day(acg, monkeypatch):
    from fresing_render.blender import lib_ambientcg as L, material_picker
    now = [1_000_000.0]
    monkeypatch.setattr(L, "NOW", lambda: now[0])
    _items("hdri")                                             # the window is open, nothing cached: fetched
    assert acg.urls() == [AC.list_url("hdri")]
    _items("hdri")
    now[0] += AC.MAX_AGE - 60
    L.forget()                                                 # a new start: read from the cache, not fetched
    assert len(_items("hdri")) == 2 and len(acg.seen) == 1
    now[0] += 120                                              # a day old: fetched again – but only with the window
    monkeypatch.setattr(material_picker, "window_open", lambda: False)
    _items("hdri")
    assert len(acg.seen) == 1                                  # the panels' strips never cause a request
    monkeypatch.setattr(material_picker, "window_open", lambda: True)
    _items("hdri")
    assert len(acg.seen) == 2


@needs_bpy
def test_a_search_sends_nothing(acg):
    from fresing_render.blender import lib_ambientcg as L
    L.refresh("hdri", force=True, wait=True)
    n = len(acg.seen)
    items = _items("hdri")
    assert [i.name for i in AP.filter_items(items, "sunny")] == ["Test Sky 001"]
    assert [i.name for i in AP.filter_items(items, "industrial")] == ["Test Hall 002"]
    assert len(acg.seen) == n


@needs_bpy
def test_offline_and_the_company_switch_ask_nothing(acg, monkeypatch):
    from fresing_render.blender import asset_sources, lib_ambientcg as L, libraries
    monkeypatch.setattr(asset_sources, "online", lambda: False)
    assert not L.refresh("hdri", force=True, wait=True) and _items("hdri") == []
    assert L.reachable().startswith("not checked")
    monkeypatch.setattr(asset_sources, "online", lambda: True)
    monkeypatch.setattr(libraries, "policy", lambda: dict(LB.allowed({"assets": {"online": False}}), rows=[]))
    assert not L.refresh("hdri", force=True, wait=True)
    assert "ambientcg" not in dict(libraries.picker_sources())
    it = AP.Item(key="ambientcg:hdri:TestSky001", kind="hdri", name="x", source="ambientcg", source_label="ambientCG")
    with pytest.raises(ValueError, match="organisation"):
        L.download(it, lambda *a: None, lambda: False)
    assert L.picture(it) == ""
    assert acg.seen == []


@needs_bpy
def test_a_down_server_is_one_line_and_asked_again_only_after_a_growing_pause(acg, monkeypatch):
    from fresing_render.blender import lib_ambientcg as L
    now = [1_000_000.0]
    monkeypatch.setattr(L, "NOW", lambda: now[0])
    acg.down = True
    L.refresh("hdri", force=True, wait=True)
    assert L.status("hdri") == AC.OFFLINE and "cannot be reached" in AC.OFFLINE
    assert L.reachable().startswith("not reachable")
    n = len(acg.seen)
    for _ in range(5):
        _items("hdri")                                         # not again at every draw
    assert len(acg.seen) == n
    now[0] += 599
    _items("hdri")
    assert len(acg.seen) == n                                  # still inside the 10 minutes
    now[0] += 2
    _items("hdri")
    assert len(acg.seen) == n + 1                              # after 10 minutes: once more – fails again
    now[0] += 1199
    _items("hdri")
    assert len(acg.seen) == n + 1                              # the second pause is 20 minutes
    now[0] += 2
    _items("hdri")
    assert len(acg.seen) == n + 2
    acg.down = False                                           # back up: the next try works and the line goes
    now[0] += 3 * 3600
    _items("hdri")
    assert L.status("hdri") == "" and len(_items("hdri")) == 2


@needs_bpy
def test_one_request_at_a_time(acg):
    import threading

    from fresing_render.blender import lib_ambientcg as L
    L.refresh("hdri", force=True, wait=True)
    its = _items("hdri")
    ts = [threading.Thread(target=L._fetch_thumb, args=(i.key.split(":", 2)[2], "0.2.999", L.root() + "/thumbs"))
          for i in its] + [threading.Thread(target=lambda: L.refresh("material", force=True, wait=True))]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    assert acg.most_at_once == 1


@needs_bpy
def test_pictures_only_for_the_tiles_drawn(acg):
    from fresing_render.blender import lib_ambientcg as L, libraries
    L.refresh("hdri", force=True, wait=True)
    n = len(acg.seen)
    sky = next(i for i in _items("hdri") if i.name == "Test Sky 001")
    assert libraries.picture_of(sky) == ""                     # asked: fetched (in the background run: at once)
    assert acg.urls()[n:] == [AC.thumb_url("TestSky001")]
    sky = next(i for i in _items("hdri") if i.name == "Test Sky 001")
    assert os.path.isfile(libraries.picture_of(sky)) and len(acg.seen) == n + 1


@needs_bpy
def test_a_sky_downloads_at_the_resolution_picked_and_becomes_the_packed_background(acg):
    from fresing_render.blender import asset_use, lib_ambientcg as L, libraries, ops_asset_picker
    L.refresh("hdri", force=True, wait=True)
    bpy.ops.fresing.ambientcg_resolution(res="4k")
    sky = next(i for i in _items("hdri") if i.name == "Test Sky 001")
    done = []
    assert libraries.download(sky, lambda p, e: done.append((p, e)))
    assert done and done[0][1] == "" and done[0][0].endswith("TestSky001_4K_HDR.exr")
    got = acg.urls()
    assert AC.downloads_url("TestSky001") in got and any(u.endswith("TestSky001_4K.zip") for u in got)
    assert not any("1K" in u or "2K" in u for u in got if "get?file" in u)
    assert got[-1] == AC.thumb_url("TestSky001")
    folder = os.path.dirname(done[0][0])
    assert sorted(os.listdir(folder)) == [".fr_item.json", "TestSky001_4K_HDR.exr"]      # the zip is not kept
    ops_asset_picker.SEEN.clear()
    sky = next(i for i in _items("hdri") if i.name == "Test Sky 001")
    assert sky.on_pc and sky.file.endswith("TestSky001_4K_HDR.exr")
    asset_use.use(bpy.context, sky)
    img = next(i for i in bpy.data.images if i.filepath and "TestSky001_4K" in i.filepath)
    st = LB.read_stamp(img)
    assert img.packed_file is not None and st["source"] == "ambientcg" and st["licence"] == "CC0-1.0"
    assert st["source_url"] == "https://ambientcg.com/a/TestSky001" and bpy.context.scene.fresing.background == "HDRI"
    bpy.ops.fresing.ambientcg_resolution(res="2k")
    ops_asset_picker.SEEN.clear()
    assert not next(i for i in _items("hdri") if i.name == "Test Sky 001").on_pc          # 2k is another file
    assert all(h.get("User-agent") == UA for _u, h in acg.seen)


@needs_bpy
def test_a_texture_becomes_a_material_a_group_gets_it_and_it_can_be_kept(acg):
    from fresing_render.blender import lib_ambientcg as L, ops_library_keep, ops_material_picker
    from fresing_render.blender import material_picker as MP
    L.refresh("material", force=True, wait=True)
    e = next(x for x in MP.library_entries() if x.name == "Test Planks 001")
    assert e.badge == "ambientCG" and e.is_blend and not MP.library_item(e.key).on_pc
    g = bpy.context.scene.fresing.groups.add()
    g.name = "Hall floor"

    class Op:
        def report(self, kind, text):
            self.text = text
    assert ops_material_picker.use(Op(), bpy.context, e.key, "Hall floor") == {"FINISHED"}   # downloads, then uses
    assert g.mat_key == e.key and g.material == "blender_material"
    assert sum(1 for u in acg.urls() if "get?file" in u) == 1                                # ONE zip, nothing else
    pm = bpy.context.scene.fresing.project_materials.get(e.key)
    mat = bpy.data.materials.get(pm.blend_mat)
    st = LB.read_stamp(mat)
    assert st["source"] == "ambientcg" and st["licence"] == "CC0-1.0" and st["pass_on"] == "yes"
    assert st["source_url"] == "https://ambientcg.com/a/TestPlanks001"
    imgs = [n.image for n in mat.node_tree.nodes if n.type == "TEX_IMAGE"]
    assert len(imgs) == 4 and all(i.packed_file is not None for i in imgs)       # colour, roughness, height, AO
    assert all(n.projection == "BOX" for n in mat.node_tree.nodes if n.type == "TEX_IMAGE")
    assert mat["fr_texture"]["size_m"] == pytest.approx(1.0)
    it = next(i for i in _items("material") if i.name == "Test Planks 001")
    assert it.on_pc
    out = ops_library_keep.keep_item(it)
    here = os.path.dirname(out)
    assert sorted(os.listdir(here)) == ["asset.json", "material.blend", "material.json", "picture.png"]
    assert LB.read_sidecar(here)["source"] == "ambientcg"
    MP.refresh_own(force=True, wait=True)
    assert any(x.folder == here and x.ok for x in MP.own_entries())


@needs_bpy
def test_a_download_that_ends_on_another_site_is_refused_in_one_line(acg):
    from fresing_render.blender import lib_ambientcg as L, libraries
    L.refresh("material", force=True, wait=True)
    url = next(u for u in acg.pages if u.endswith("TestPlanks001_2K-JPG.zip"))
    acg.redirect[url] = "https://evil.example/x.zip"
    tex = next(i for i in _items("material") if i.name == "Test Planks 001")
    done = []
    libraries.download(tex, lambda p, e: done.append((p, e)))
    assert done and "another site" in done[-1][1]
    assert not _items("material")[0].on_pc


@needs_bpy
def test_the_window_draws_ambientcg_with_its_rows(acg):
    from fresing_render.blender import lib_ambientcg as L, ui_material_picker, ui_settings
    for kind in ("hdri", "material"):
        L.refresh(kind, force=True, wait=True)
    st = bpy.context.window_manager.fresing_matpick
    for tab, kind, aid in (("PHOTOS", "hdri", "TestSky001"), ("MATERIALS", "material", "TestPlanks001")):
        st.tab = tab
        st.asset_picked = f"ambientcg:{kind}:{aid}"
        ui_material_picker.draw_window(ui_settings._Any(), bpy.context)
    st.asset_picked = ""
    st.tab = "MATERIALS"
    bpy.context.window_manager.clipboard = ""
    assert bpy.ops.fresing.ambientcg_credit(name="Test Planks 001") == {"FINISHED"}
    if bpy.context.window_manager.clipboard:          # a Blender without a window system has no clipboard
        assert bpy.context.window_manager.clipboard == AC.credit_line("Test Planks 001")
