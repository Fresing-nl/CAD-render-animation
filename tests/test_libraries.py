"""Task 0506: asset libraries – the plain rules (core/libraries.py) and the Blender side (blender/libraries.py).

The real app (a start with no internet, a library served by a local web server, a download, a restart offline without
Blender's preference file) is tools/ui_test_libraries.py."""

import http.server
import json
import os
import socketserver
import threading

import pytest

from fresing_render.core import libraries as L

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


# ------------------------------------------------------------------------------------------------ sources


def test_sources_pack_first_and_the_labels_their_terms_need():
    keys = [s.key for s in L.SOURCES]
    assert keys[0] == "pack"
    assert keys == ["pack", "polyhaven", "ambientcg", "blendkit", "address", "company", "department", "mine", "own"]
    assert L.label("polyhaven") == "Poly Haven"            # their ToS 2.5: a label that names Poly Haven
    assert L.label("ambientcg") == "ambientCG" and L.label("blendkit") == "Blendkit (on this PC)"
    assert L.label("address", "Supplier X") == "Supplier X"
    for s in L.SOURCES:
        assert len(s.badge) == 3 and all(0 <= c <= 1 for c in s.badge)
        assert s.may_travel in ("yes", "no", "unknown")


def test_a_source_shows_only_once_its_task_put_it_in():
    assert [s.key for s in L.shown()] == ["pack", "address"]
    L.show("polyhaven")
    try:
        assert [s.key for s in L.shown()] == ["pack", "polyhaven", "address"]      # in the table's order
    finally:
        L.show("polyhaven", False)
    with pytest.raises(KeyError):
        L.show("sketchfab")


def test_the_company_switch():
    everything = L.allowed(None)
    assert everything["sources"] == [s.key for s in L.SOURCES] and everything["user_addresses"] is True
    off = L.allowed({"assets": {"online": False}})
    assert not {"polyhaven", "ambientcg", "blendkit", "address"} & set(off["sources"])
    assert {"pack", "company", "department", "mine", "own"} <= set(off["sources"])
    assert off["user_addresses"] is False
    own = L.allowed({"assets": {"online": False, "addresses": [{"url": "https://lib.example.com/a"}, "nonsense"]}})
    assert "address" in own["sources"] and own["setup_addresses"] == ["https://lib.example.com/a/"]
    assert own["user_addresses"] is False and "polyhaven" not in own["sources"]
    assert L.allowed({"assets": "rubbish"})["user_addresses"] is True


# ------------------------------------------------------------------------------------------------ addresses


@pytest.mark.parametrize("given, url, note", [
    ("https://example.com/lib", "https://example.com/lib/", ""),
    ("  https://example.com/lib/  ", "https://example.com/lib/", ""),
    ("HTTPS://example.com", "https://example.com/", ""),
    ("https://example.com/lib/_asset-library-meta.json", "https://example.com/lib/", ""),
    ("https://example.com/lib/?x=1#a", "https://example.com/lib/", ""),
    ("http://intranet/assets", "http://intranet/assets/", "not encrypted"),
])
def test_addresses_are_kept_in_one_form(given, url, note):
    got, n = L.normalise(given)
    assert got == url and (note in n if note else n == "")


@pytest.mark.parametrize("bad, words", [
    ("", "paste"), ("ftp://example.com/", "https://"), ("example.com/lib", "https://"),
    ("https://", "server name"), ("https://exa mple.com/", "spaces"), ("file:///C:/lib", "https://"),
])
def test_bad_addresses_get_a_plain_sentence(bad, words):
    with pytest.raises(ValueError, match=words):
        L.normalise(bad)


def test_cache_dir_is_blenders_md5_of_the_address():
    # measured in Blender 5.2.3 (task 0506): asset_library_add(REMOTE, "http://127.0.0.1:8286/") ->
    # <cachedir>/remote-assets/02af12a160970705; "https://example.org/lib/" -> 398e838ab2c476e8
    assert L.cache_dir("http://127.0.0.1:8286/", "/c") == os.path.join("/c", "remote-assets", "02af12a160970705")
    assert L.cache_dir("https://example.org/lib/", "/c").endswith("398e838ab2c476e8")


def test_user_agent():
    assert L.user_agent("0.2.400") == "FresingRender/0.2.400 (asset library)"


# ------------------------------------------------------------------------------------------------ state file


def test_state_file_round_trip_and_broken_files(tmp_path):
    p = str(tmp_path / "sub" / L.FILE_NAME)
    assert L.read(p) == L.empty()
    d = L.add(L.empty(), "  Supplier   X ", "https://x.example.com/lib", when="2026-12-05")
    d["essentials_off"] = "0.2.400"
    L.write(p, d)
    back = L.read(p)
    assert back["libraries"] == [{"name": "Supplier X", "url": "https://x.example.com/lib/", "on": True,
                                  "added": "2026-12-05"}]
    assert back["essentials_off"] == "0.2.400" and not os.path.exists(p + ".tmp")
    with open(p, "w") as fh:
        fh.write("{ broken")
    assert L.read(p) == L.empty()
    with open(p, "w") as fh:
        json.dump({"libraries": [{"name": 3}, {"name": "a", "url": "ftp://x"}, {"name": "b", "url": "https://b/"},
                                 {"name": "b", "url": "https://c/"}], "made": ["b", 4]}, fh)
    r = L.read(p)
    assert [x["name"] for x in r["libraries"]] == ["b"] and r["made"] == ["b"]


def test_add_remove_and_switch():
    d = L.add(L.empty(), "A", "https://a.example/")
    with pytest.raises(ValueError, match="already in the list as \"A\""):
        L.add(d, "B", "https://a.example")
    with pytest.raises(ValueError, match="already a library called"):
        L.add(d, "a", "https://other.example/")
    with pytest.raises(ValueError, match="name"):
        L.add(d, "   ", "https://other.example/")
    off = L.set_on(d, "A", False)
    assert off["libraries"][0]["on"] is False and d["libraries"][0]["on"] is True      # a new dict each time
    assert L.remove(d, "A")["libraries"] == []


# ------------------------------------------------------------------------------------------------ reading a listing


def test_listing_reads_blenders_own_format(tmp_path):
    folder = str(tmp_path / "lib")
    L.sample_listing(folder, name="Supplier X", files={"prop_pallet.blend": b"x" * 1000})
    lst = L.listing(folder)
    assert lst.name == "Supplier X" and [a.name for a in lst.assets] == ["Sample pallet", "Sample paint"]
    pallet, paint = lst.assets
    assert pallet.licence == "CC0-1.0" and pallet.author == "Fresing Render (test)" and pallet.kind == "prop"
    assert pallet.size_m == (1.2, 0.8, 0.144) and pallet.pass_on == "yes" and pallet.id_type == "OBJECT"
    assert paint.author == L.UNKNOWN and paint.pass_on == L.UNKNOWN and paint.size_m is None
    assert paint.licence_url == L.UNKNOWN
    assert L.on_pc(folder, lst) == {"prop_pallet.blend"}
    assert [a.name for a in L.assets_on_pc(folder)] == ["Sample pallet"]
    with open(os.path.join(folder, "prop_pallet.blend"), "wb") as fh:
        fh.write(b"half")                                 # a download that stopped half-way is not on this PC
    assert L.on_pc(folder) == set()


def test_listing_of_a_real_generated_library():
    """The page Blender 5.2.3's `asset_listing generate` wrote for the study's 4 test assets (copied, trimmed)."""
    page = {"asset_count": 1, "file_count": 1, "files": [
        {"path": "prop_test_euro_pallet.blend", "size_in_bytes": 262211, "hash": "SHA256:88f1",
         "blender_version": "5.2.45"}], "assets": [{
            "name": "Euro pallet (test)", "id_type": "OBJECT", "files": ["prop_test_euro_pallet.blend"],
            "bl_versions": {"min": "5.2"},
            "thumbnail": {"url": "prop_test_euro_pallet_thumbnails/Object/euro-pallet-test.webp", "hash": "SHA256:1"},
            "meta": {"catalog_id": "c-props", "tags": ["pallet"], "author": "Fresing Render (test asset)",
                     "license": "CC0-1.0", "copyright": "No rights reserved (CC0 1.0)",
                     "properties": [{"name": "fr_kind", "type": "IDP_STRING", "value": "prop"},
                                    {"name": "fr_pass_on", "type": "IDP_BOOL", "value": False},
                                    {"name": "fr_size_m", "type": "IDP_ARRAY", "value": [1.2, 0.8, 0.144],
                                     "itemtype": "IDP_FLOAT"}]}}]}
    import tempfile
    folder = tempfile.mkdtemp()
    os.makedirs(os.path.join(folder, "_v1"))
    json.dump(page, open(os.path.join(folder, "_v1", "assets-00000.json"), "w"))
    json.dump({"schema_version": "1.0.0", "asset_count": 1, "pages": [{"url": "_v1/assets-00000.json", "hash": "x"}],
               "catalogs": [{"path": "Props", "uuids": ["c-props"], "simple_name": "Props"}]},
              open(os.path.join(folder, "_v1", "asset-index.json"), "w"))
    json.dump({"api_versions": {"v1": {"url": "_v1/asset-index.json", "hash": "x"}}, "name": "Your Asset Library"},
              open(os.path.join(folder, L.META), "w"))
    lst = L.listing(folder)
    a = lst.assets[0]
    assert lst.name == "" and a.catalog == "Props" and a.pass_on == "no" and a.file_size == 262211
    assert a.thumbnail == "prop_test_euro_pallet_thumbnails/Object/euro-pallet-test.webp"


def test_listing_never_leaves_its_folder_and_survives_rubbish(tmp_path):
    folder = str(tmp_path)
    assert L.listing(folder) is None
    L.sample_listing(folder)
    page = os.path.join(folder, "_v1", "assets-00000.json")
    data = json.load(open(page))
    data["assets"][0]["files"] = ["../../etc/passwd"]
    data["assets"][1]["thumbnail"] = {"url": "/abs/x.webp"}
    data["assets"].append("rubbish")
    data["files"].append({"path": "C:/x.blend"})
    json.dump(data, open(page, "w"))
    lst = L.listing(folder)
    assert lst.assets[0].file == "" and lst.assets[1].thumbnail == "" and len(lst.assets) == 2
    open(page, "w").write("not json")
    assert L.listing(folder).assets == []
    open(os.path.join(folder, L.META), "w").write('{"api_versions": {}}')
    assert L.listing(folder) is None


def test_listing_survives_wrong_types(tmp_path):
    """Independent review of task 0506: a list as a catalog uuid or catalog_id, a number as tags crashed the reader."""
    folder = str(tmp_path)
    L.sample_listing(folder)
    idx = os.path.join(folder, "_v1", "asset-index.json")
    data = json.load(open(idx))
    data["catalogs"] = [{"path": "A/B", "uuids": [["x"], 3, "u1"]}, {"path": "C", "uuids": 7}]
    json.dump(data, open(idx, "w"))
    page = os.path.join(folder, "_v1", "assets-00000.json")
    data = json.load(open(page))
    data["assets"][0]["meta"]["catalog_id"] = ["u1"]
    data["assets"][0]["meta"]["tags"] = 5
    data["assets"][1]["meta"]["catalog_id"] = "u1"
    data["assets"][1]["files"] = "material_paint.blend"
    data["files"] = {"x": 1}
    json.dump(data, open(page, "w"))
    lst = L.listing(folder)
    assert [a.catalog for a in lst.assets] == ["", "A/B"] and lst.assets[0].tags == [] and lst.assets[1].file == ""


def test_write_tries_again_while_windows_refuses(tmp_path, monkeypatch):
    """Windows refuses os.replace while another app has the file open (review of task 0506)."""
    path = str(tmp_path / L.FILE_NAME)
    real, calls = os.replace, []

    def busy(a, b):
        calls.append(a)
        if len(calls) < 3:
            raise PermissionError(13, "in use")
        real(a, b)

    monkeypatch.setattr(L.time, "sleep", lambda s: None)
    monkeypatch.setattr(L.os, "replace", busy)
    L.write(path, L.add(L.empty(), "A", "https://a.example/"))
    assert len(calls) == 3 and L.read(path)["libraries"][0]["name"] == "A"
    assert str(os.getpid()) in calls[0]                        # two apps never share a temp file

    def never(a, b):
        raise PermissionError(13, "in use")

    monkeypatch.setattr(L.os, "replace", never)
    with pytest.raises(OSError, match="in use by another Fresing Render"):
        L.write(path, L.empty())
    assert L.read(path)["libraries"][0]["name"] == "A" and os.listdir(tmp_path) == [L.FILE_NAME]


def test_row_texts():
    import time
    lst = L.Listing("f", "X", [object()] * 3, time.mktime((2026, 12, 5, 12, 0, 0, 0, 0, -1)), {})
    assert L.row_text(lst, 1, True) == "3 assets, listing of 5 Dec 2026"
    assert L.row_text(lst, 1, False) == "offline – 1 on this PC"
    assert L.row_text(None, 0, True) == "listing not read yet"
    assert L.row_text(None, 0, False) == "offline – listing not read yet"
    assert L.row_text(lst, 2, True, on=False) == "off – 2 on this PC"


# ------------------------------------------------------------------------------------------------ checking an address


@pytest.fixture()
def server(tmp_path):
    folder = tmp_path / "web"
    (folder / "lib").mkdir(parents=True)
    L.sample_listing(str(folder / "lib"), name="Supplier X")
    (folder / "notlib").mkdir()
    (folder / "notlib" / L.META).write_text("<html>hello</html>")
    seen = []

    class H(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a, **k):
            super().__init__(*a, directory=str(folder), **k)

        def do_GET(self):
            seen.append(self.headers.get("User-Agent"))
            return super().do_GET()

        def log_message(self, *a):
            pass

    srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}/", seen
    srv.shutdown()


def test_probe_reads_a_library_with_our_user_agent(server):
    base, seen = server
    p = L.probe(base + "lib", "0.2.400")
    assert p.url == base + "lib/" and p.name == "Supplier X" and p.count == 2
    assert seen and all(ua == "FresingRender/0.2.400 (asset library)" for ua in seen)


def test_probe_says_plainly_what_is_wrong(server):
    base, _ = server
    with pytest.raises(L.NotALibrary, match="no asset library"):
        L.probe(base + "nothing", "0.2.400")
    with pytest.raises(L.NotALibrary, match="not with an asset library"):
        L.probe(base + "notlib", "0.2.400")
    with pytest.raises(OSError, match="No answer"):
        L.probe("http://127.0.0.1:9/", "0.2.400", timeout=2)


# ------------------------------------------------------------------------------------------------ installer, docs


def test_the_installer_switches_online_essentials_off_for_a_new_user_only():
    text = open(os.path.join(ROOT, "installer", "Install-FresingRender.ps1"), encoding="utf-8").read()
    assert "p.asset_libraries.use_online_essentials = False" in text
    assert '"fresing_libraries.json"' in text and L.FILE_NAME == "fresing_libraries.json"
    assert text.index("use_online_essentials") < text.index("bpy.ops.wm.save_userpref()")


def test_company_use_names_essentials_and_libraries_by_address():
    text = open(os.path.join(ROOT, "docs", "COMPANY-USE.md"), encoding="utf-8").read()
    assert "cdn.extensions.blender.org" in text and "Online Essentials" in text
    assert "Libraries by address" in text and "blender/libraries.py" in text
    assert "FresingRender/<version> (asset library)" in text


# ------------------------------------------------------------------------------------------------ in Blender


bpy = None
try:
    import bpy  # noqa: F811
except ImportError:
    pass
needs_bpy = pytest.mark.skipif(bpy is None, reason="bpy not installed")


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    if bpy is None:
        pytest.skip("bpy not installed")
    import fresing_render
    d = tmp_path_factory.mktemp("libs")
    os.environ["FRESING_LIBRARIES_FILE"] = str(d / L.FILE_NAME)
    bpy.context.preferences.asset_libraries.use_online_essentials = True
    fresing_render.register()
    from fresing_render.blender import libraries
    yield libraries
    fresing_render.unregister()
    os.environ.pop("FRESING_LIBRARIES_FILE", None)


@needs_bpy
def test_online_essentials_off_once_and_never_again(app):
    prefs = bpy.context.preferences.asset_libraries
    assert prefs.use_online_essentials is False                  # register switched it off
    assert "essentials_off" in app.state()
    prefs.use_online_essentials = True                           # the user switches it back on
    assert app.essentials_off_once() is False
    assert prefs.use_online_essentials is True                   # … and keeps it on
    prefs.use_online_essentials = False


@needs_bpy
def test_a_library_by_address_becomes_a_blender_remote_library(app):
    entries = bpy.context.preferences.filepaths.asset_libraries
    app.add("Supplier X", "https://x.example.org/lib")
    lb = app.entry_of("https://x.example.org/lib/")
    assert lb is not None and lb.import_method == "PACK" and lb.enabled and lb.name == "Supplier X"
    assert lb.path.endswith(os.path.basename(L.cache_dir("https://x.example.org/lib/", bpy.app.cachedir)))
    assert app.state()["made"] == ["Supplier X"]
    assert app.folder_of(app.state()["libraries"][0]) == bpy.path.abspath(lb.path)
    n = len(entries)
    assert app.sync()["added"] == [] and len(entries) == n           # idempotent
    app.set_on("Supplier X", False)
    assert app.entry_of("https://x.example.org/lib/").enabled is False
    app.set_on("Supplier X", True)
    bpy.ops.preferences.asset_library_remove(index=list(entries).index(app.entry_of("https://x.example.org/lib/")))
    assert app.sync()["added"] == ["Supplier X"]                     # Blender forgot it (S3): the app adds it again
    app.remove("Supplier X")
    assert app.entry_of("https://x.example.org/lib/") is None and app.state()["libraries"] == []
    assert len(entries) == n - 1


@needs_bpy
def test_an_entry_the_user_made_is_never_taken_out(app):
    bpy.ops.preferences.asset_library_add(type="REMOTE", remote_url="https://own.example.org/", name="My own")
    app.sync()
    assert app.entry_of("https://own.example.org/") is not None
    lb = app.entry_of("https://own.example.org/")
    bpy.ops.preferences.asset_library_remove(index=list(bpy.context.preferences.filepaths.asset_libraries).index(lb))


@needs_bpy
def test_the_users_own_entries_are_never_taken_over(app):
    """Review of task 0506: an own Blender entry for the same address is left as it is (no PACK forced, not removed
    with the app's library); an own entry that took the name of an app-made one the user deleted stays too."""
    entries = bpy.context.preferences.filepaths.asset_libraries

    def drop(url):
        lb = app.entry_of(url)
        if lb is not None:
            bpy.ops.preferences.asset_library_remove(index=list(entries).index(lb))

    bpy.ops.preferences.asset_library_add(type="REMOTE", remote_url="https://same.example.org/", name="Mine")
    app.entry_of("https://same.example.org/").import_method = "APPEND"
    app.add("Same", "https://same.example.org/")
    lb = app.entry_of("https://same.example.org/")
    assert lb.name == "Mine" and lb.import_method == "APPEND" and "Mine" not in app.state()["made"]
    app.remove("Same")
    assert app.entry_of("https://same.example.org/") is not None
    drop("https://same.example.org/")

    app.add("Shared name", "https://app.example.org/")
    drop("https://app.example.org/")                                # the user deletes the app's entry …
    bpy.ops.preferences.asset_library_add(type="REMOTE", remote_url="https://other.example.org/", name="Shared name")
    app.remove("Shared name")                                       # … makes an own one of that name; app removes
    assert app.entry_of("https://other.example.org/") is not None   # its library: the user's entry stays
    drop("https://other.example.org/")


@needs_bpy
def test_a_check_whose_timer_was_lost_does_not_block_the_next(app, monkeypatch):
    """Review of task 0506: opening a project drops non-persistent timers; a finished check is taken up later."""
    from fresing_render.blender import ops_libraries
    ops_libraries.reset()
    monkeypatch.setattr(app, "online", lambda: True)
    t = threading.Thread(target=lambda: None)
    t.start()
    t.join()
    ops_libraries.STATE.update(state="checking", thread=t)
    ops_libraries._ANSWERS.put(("Gone", "https://gone.example/", None, "No answer from this address (x)."))
    why = ops_libraries.start_check("", "https://next.example/")
    assert "Still checking" not in why and "name" in why.lower()
    assert ops_libraries.STATE["ok"] is False and "No answer" in ops_libraries.STATE["text"]
    ops_libraries.reset()


@needs_bpy
def test_the_reader_reads_the_cache_offline(app, tmp_path):
    app.add("Cached", "https://cached.example.org/")
    lib = app.state()["libraries"][0]
    folder = app.folder_of(lib)
    L.sample_listing(folder, name="Cached", files={"prop_pallet.blend": b"x" * 1000})
    try:
        lst = app.listing_of(lib)
        assert [a.name for a in lst.assets] == ["Sample pallet", "Sample paint"]
        assert [a.name for a in app.assets_on_pc(lib)] == ["Sample pallet"]
        row = app.rows()[0]
        assert row["name"] == "Cached" and row["text"] == L.row_text(lst, 1, bool(bpy.app.online_access))
    finally:
        app.remove("Cached")
        import shutil
        shutil.rmtree(folder, ignore_errors=True)


@needs_bpy
def test_the_settings_box_draws_and_the_buttons_have_tooltips(app):
    from fresing_render.blender import ui_settings
    assert "assets" in ui_settings.draw_all(bpy.context)
    for name in ("library_add", "library_remove", "library_switch"):
        assert getattr(bpy.ops.fresing, name).get_rna_type().description
    from fresing_render.blender import form_window, lock
    assert "fresing.library_add" in form_window.WINDOWS
    assert not {"fresing.library_add", "fresing.library_remove", "fresing.library_switch"} & lock.ALLOWED


@needs_bpy
def test_add_refuses_while_offline_and_checks_in_a_thread(app, monkeypatch, tmp_path):
    from fresing_render.blender import ops_libraries
    ops_libraries.reset()
    monkeypatch.setattr(app, "online", lambda: False)
    assert "Online access is off" in ops_libraries.start_check("X", "https://x.example/")
    monkeypatch.setattr(app, "online", lambda: True)
    assert "https://" in ops_libraries.start_check("X", "ftp://x/")
    folder = tmp_path / "srv"
    folder.mkdir()
    L.sample_listing(str(folder), name="Served")

    class H(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a, **k):
            super().__init__(*a, directory=str(folder), **k)

        def log_message(self, *a):
            pass

    srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        url = f"http://127.0.0.1:{srv.server_address[1]}/"
        assert ops_libraries.start_check("Served", url) == ""
        assert ops_libraries.STATE["state"] == "checking" and "not encrypted" in ops_libraries.STATE["text"]
        ops_libraries.wait(15)
        assert ops_libraries.STATE["ok"] is True and "2 assets" in ops_libraries.STATE["text"]
        assert [x["url"] for x in app.state()["libraries"]] == [url]
        assert "already in the list" in ops_libraries.start_check("Again", url)
    finally:
        srv.shutdown()
        app.remove("Served")
        ops_libraries.reset()


@needs_bpy
def test_the_guard_skips_only_the_essentials_listing(app, monkeypatch):
    import sys
    import types
    calls = []
    fake = types.ModuleType("bl_pkg")
    fake.remote_asset_library_sync = lambda url, path, **k: calls.append(url)
    monkeypatch.setitem(sys.modules, "bl_pkg", fake)
    assert app.guard_essentials() is True and app.guard_essentials() is True        # once, not twice wrapped
    ess = bpy.types.AssetLibrary.online_assets_url()
    bpy.context.preferences.asset_libraries.use_online_essentials = False
    fake.remote_asset_library_sync(ess, "/x")
    fake.remote_asset_library_sync("https://supplier.example/", "/y")
    assert calls == ["https://supplier.example/"]
    bpy.context.preferences.asset_libraries.use_online_essentials = True              # the user's choice wins
    fake.remote_asset_library_sync(ess, "/x")
    assert calls[-1] == ess
    bpy.context.preferences.asset_libraries.use_online_essentials = False
    app.unguard_essentials()
    assert getattr(fake.remote_asset_library_sync, "fresing_guard", None) is None
