"""Task 0507: Keep…, + Add my own…, the kinds Environments and Props, the sidecar asset.json, the stamp fr_lib and the
company switch ("assets": {"online": false, "addresses": [...]} in a set-up file).

The plain rules first (core/libraries.py, core/locations.py), then the Blender side on the bpy module. The real app
(Keep… into Mine, a restart offline, Add my own with a small .exr) is tools/ui_test_library_keep.py."""

import json
import os
import threading
import zipfile

import pytest

from fresing_render.core import libraries as LB
from fresing_render.core import locations as L


# ------------------------------------------------------------------------------------------------ kinds


def test_two_new_kinds_with_folders_of_their_own():
    assert L.KIND_KEYS.index("props") == L.KIND_KEYS.index("environments") + 1      # (later kinds come after them)
    assert L.kind("environments").sub == "Environments" and L.kind("props").sub == "Props"
    assert len({k.sub.casefold() for k in L.KINDS}) == len(L.KINDS)


def test_an_existing_user_gets_the_two_folders_at_the_next_start_and_nothing_moves(tmp_path):
    st = L.empty_state()
    for k in ("environments", "props"):
        st["mine"].pop(k)                                       # a state written before this task
    st["migrated"] = True
    st["mine"]["logos"] = [{"path": "/mine/logos", "on": True, "ready": False}]
    make = L.add_new_kinds(st, str(tmp_path))
    assert sorted(os.path.basename(p) for p in make) == ["Environments", "Props"]
    assert st["mine"]["logos"] == [{"path": "/mine/logos", "on": True, "ready": False}]
    assert L.add_new_kinds(st, str(tmp_path)) == []             # once


def test_a_setup_may_carry_environments_and_props(tmp_path):
    src = tmp_path / "content" / "x"
    src.mkdir(parents=True)
    (src / "Yard").mkdir()
    (src / "Yard" / "yard.blend").write_bytes(b"BLENDER")
    path = str(tmp_path / "a.frsetup")
    L.write_setup(path, L.Setup(id="acme", name="Acme"), {"props": str(src)})
    assert L.read_setup(path).content == {"props": ["Yard/yard.blend"]}


# ------------------------------------------------------------------------------------------------ the sidecar


def test_sidecar_has_the_studys_fields_in_order(tmp_path):
    side = LB.sidecar("Sample pallet", "prop", "address", source_id="Sample pallet", source_url="https://x/",
                      licence="CC0-1.0", pass_on=True, author="A", size_m=[1.2, 0.8, 0.144], app="0.2.379",
                      sha256="SHA256:ABC")
    assert list(side) == ["format", "version", "name", "kind", "source", "source_id", "source_url", "licence",
                          "licence_url", "pass_on", "author", "size_m", "kept", "kept_by_app", "sha256"]
    assert side["format"] == "fresing-asset" and side["version"] == 1 and side["sha256"] == "abc"
    assert side["licence_url"] == "unknown" and side["size_m"] == [1.2, 0.8, 0.144]
    with pytest.raises(ValueError):
        LB.sidecar("x", "prop", "sketchfab")
    LB.write_sidecar(str(tmp_path), side)
    assert LB.read_sidecar(str(tmp_path)) == side
    assert not [n for n in os.listdir(tmp_path) if n.endswith(".tmp")]


@pytest.mark.parametrize("body", [b"", b"[1]", b"{", b"\xff\xfe", b'{"format": "other"}', b'{"format": 5}',
                                  b'{"format": "fresing-asset", "name": 7, "pass_on": "maybe", "size_m": "big", '
                                  b'"source": "sketchfab", "version": true}', b"[" * 100000])
def test_reading_a_sidecar_never_raises(tmp_path, body):
    (tmp_path / LB.SIDECAR).write_bytes(body)
    side = LB.read_sidecar(str(tmp_path))
    assert side is None or (side["name"] == "" and side["pass_on"] is None and side["source"] == "unknown"
                            and side["size_m"] is None and side["version"] == 1)
    assert LB.read_sidecar(str(tmp_path / "nothing")) is None


# ------------------------------------------------------------------------------------------------ keeping a file


def test_keep_file_never_overwrites_and_never_deletes(tmp_path):
    src = tmp_path / "cache" / "prop_pallet.blend"
    src.parent.mkdir()
    src.write_bytes(b"one")
    thumb = tmp_path / "cache" / "t.webp"
    thumb.write_bytes(b"pic")
    dest = tmp_path / "Mine" / "Props"
    (dest / "Sample pallet").mkdir(parents=True)
    (dest / "Sample pallet" / "mine.txt").write_text("the user's own")        # a folder of the same name: untouched
    side = LB.sidecar("Sample pallet", "prop", "address")
    p1 = LB.keep_file(str(src), str(dest), "Sample pallet", side, {"preview.webp": str(thumb), "../x": str(thumb)})
    assert p1 == str(dest / "Sample pallet (2)" / "prop_pallet.blend")
    assert (dest / "Sample pallet" / "mine.txt").read_text() == "the user's own"
    assert sorted(os.listdir(dest / "Sample pallet (2)")) == ["asset.json", "preview.webp", "prop_pallet.blend"]
    assert LB.read_sidecar(os.path.dirname(p1))["sha256"] == LB.file_sha256(str(src))
    p2 = LB.keep_file(str(src), str(dest), "Sample pallet", side)
    assert p2.endswith(os.path.join("Sample pallet (3)", "prop_pallet.blend"))
    assert not [n for n in os.listdir(dest) if n.startswith(".")]
    assert [os.path.basename(p) for p, _s in LB.kept_items(str(dest))] == ["Sample pallet (2)", "Sample pallet (3)"]


def test_a_failed_copy_leaves_nothing_and_takes_nothing(tmp_path, monkeypatch):
    src = tmp_path / "a.exr"
    src.write_bytes(b"x")
    dest = tmp_path / "HDRI"
    dest.mkdir()
    (dest / "keep me.exr").write_bytes(b"y")

    def broken(folder, data):
        raise OSError("disk full")
    monkeypatch.setattr(LB, "write_sidecar", broken)
    with pytest.raises(OSError):
        LB.keep_file(str(src), str(dest), "a", LB.sidecar("a", "hdri", "own"))
    assert os.listdir(dest) == ["keep me.exr"]


def test_a_windows_refusal_for_a_moment_is_tried_again(tmp_path, monkeypatch):
    src = tmp_path / "a.exr"
    src.write_bytes(b"x")
    real, refusals = os.rename, [2]

    def busy(a, b):
        if refusals[0]:
            refusals[0] -= 1
            raise PermissionError("a virus scan still reads it")
        real(a, b)
    monkeypatch.setattr(LB.os, "rename", busy)
    monkeypatch.setattr(LB.time, "sleep", lambda s: None)
    out = LB.keep_file(str(src), str(tmp_path / "HDRI"), "a", LB.sidecar("a", "hdri", "own"))
    assert os.path.isfile(out) and refusals == [0]


def test_item_names_windows_takes():
    assert LB.item_name("CON") == "_CON" and LB.item_name("a/b:c. ") == "a_b_c" and LB.item_name("") == "Item"


# ------------------------------------------------------------------------------------------------ kinds of things


def test_the_kind_of_a_listed_asset_and_of_a_blend():
    a = LB.Asset("x", "OBJECT", "x.blend", "", "")
    assert LB.kind_of(a) == "prop"
    a.kind = "hdri"
    assert LB.kind_of(a) == "hdri"
    assert LB.kind_of(LB.Asset("x", "COLLECTION", "", "", "")) == "environment"
    assert LB.kind_of(LB.Asset("x", "NODETREE", "", "", "")) == ""
    assert LB.kinds_of_blend(1, 5) == ["environment", "prop"]           # both fit: the user is asked
    assert LB.kinds_of_blend(0, 3) == ["prop"] and LB.kinds_of_blend(2, 3) == ["prop"]
    assert LB.kinds_of_blend(1, 0) == ["environment"] and LB.kinds_of_blend(0, 0) == []


# ------------------------------------------------------------------------------------------------ newer online


def _listing(tmp_path, digest_of=b"v1"):
    folder = tmp_path / "lib"
    LB.sample_listing(str(folder), files={"prop_pallet.blend": digest_of})
    return LB.listing(str(folder))


def test_newer_online(tmp_path):
    lst = _listing(tmp_path)
    side = LB.sidecar_of_asset(next(a for a in lst.assets if a.name == "Sample pallet"), {"url": "https://x/"})
    assert LB.newer_online(side, lst) == "same"
    lst2 = _listing(tmp_path / "2", b"v2")
    assert LB.newer_online(side, lst2) == "newer" and LB.newer_text("newer") == LB.NEWER
    side_gone = dict(side, source_id="Old crate")
    assert LB.newer_online(side_gone, lst) == "gone" and "still usable" in LB.newer_text("gone")
    assert LB.newer_online(side, None) == ""
    assert LB.newer_online(dict(side, source="own"), lst) == ""
    assert LB.newer_online(None, lst) == ""


# ------------------------------------------------------------------------------------------------ the stamp


def test_the_stamp_round_trip_and_rubbish():
    side = LB.sidecar("Pallet", "prop", "address", source_id="Pallet", licence="CC0-1.0", pass_on=False)
    ob = {}
    val = LB.stamp(ob, side)
    assert set(val) == set(LB.STAMP_KEYS) and val["pass_on"] == "no" and val["author"] == "unknown"
    assert LB.read_stamp(ob) == val
    assert LB.read_stamp({}) is None                       # built in
    assert LB.read_stamp({"fr_lib": "nonsense"}) is None
    assert LB.read_stamp({"fr_lib": {"source": 5}}) is None
    assert LB.read_stamp(object()) is None
    assert LB.STAMP == "fr_lib"                            # never the pack's fr_asset (0359 walks that one)


# ------------------------------------------------------------------------------------------------ the company switch


def _setup(level="company", sid="acme", **assets):
    return L.from_data({"format": L.FORMAT, "id": sid, "name": sid, "level": level, "assets": assets})


def test_the_assets_block_is_read_and_checked():
    s = _setup(online=False, addresses=[{"name": "Our parts", "url": "https://parts.acme.example/lib"},
                                        {"name": "", "url": "https://x/"}, {"name": "Bad", "url": "ftp://x"},
                                        "rubbish", {"name": "Our parts", "url": "https://parts.acme.example/lib/"}],
               folder="\\\\srv\\Fresing Assets", future=1)
    assert s.assets == {"folder": "\\\\srv\\Fresing Assets", "online": False,
                        "addresses": [{"name": "Our parts", "url": "https://parts.acme.example/lib/"}]}
    assert any("future" in n for n in s.notes) and any("Bad" in n for n in s.notes)
    assert _setup(online="no").assets == {} and _setup(addresses="x").assets == {}
    back = L.from_data(s.to_data())                        # Save as set-up writes both, read back the same
    assert back.assets == s.assets


def test_the_strictest_wins():
    mine_only = L.assets_policy([])
    assert mine_only == {"online": True, "addresses": []}
    company = (_setup(addresses=[{"name": "Parts", "url": "https://p.example/"}]), "", "")
    dept = (_setup("department", "off", online=False, addresses=[{"name": "Dept", "url": "https://d.example/"},
                                                                 {"name": "Again", "url": "https://p.example/"}]),
            "", "")
    pol = L.assets_policy([dept, company])
    assert pol["online"] is False                          # one set-up saying off is enough
    assert [(a["name"], a["badge"]) for a in pol["addresses"]] == [("Parts", "Company"), ("Dept", "Department")]
    allowed = LB.allowed({"assets": pol})
    assert allowed["user_addresses"] is False and "polyhaven" not in allowed["sources"]
    assert allowed["setup_addresses"] == ["https://p.example/", "https://d.example/"]
    assert LB.may_request("https://p.example", allowed, user=True)          # the set-up's own: always
    assert not LB.may_request("https://mine.example/", allowed, user=True)   # the user's own: not while off
    assert not LB.source_allowed("polyhaven", allowed) and LB.source_allowed("pack", allowed)
    assert LB.may_request("https://mine.example/", LB.allowed(None), user=True)


def test_a_setup_change_names_the_switch():
    old = _setup()
    new = _setup(online=False, addresses=[{"name": "Parts", "url": "https://p.example/"}])
    lines = L.changes(old, new)
    assert any("switched off" in x for x in lines) and any("Asset library added: Parts" in x for x in lines)
    assert any("Asset library removed" in x for x in L.changes(new, old))


def _old_assets_0_2_377(data, notes):
    """The 0.2.377 reader's ``_assets`` exactly as it was (before this task): what an older app does with the block."""
    a = data.get("assets")
    if a is None:
        return {}
    if not isinstance(a, dict):
        notes.append("Left out 'assets' (not a list of names and values)")
        return {}
    out = {}
    folder = a.get("folder")
    if isinstance(folder, str) and folder.strip():
        out["folder"] = folder.strip()
    elif folder not in (None, ""):
        notes.append("Left out the assets folder (not a folder name)")
    if isinstance(a.get("update"), bool):
        out["update"] = a["update"]
    elif "update" in a:
        notes.append("Left out the assets 'update' (not true or false)")
    left = sorted(k for k in a if k not in ("folder", "update"))
    if left:
        notes.append("Left out of 'assets': " + ", ".join(map(str, left)))
    return out


def test_an_older_app_reads_such_a_setup_file_without_a_fault(tmp_path, monkeypatch):
    s = _setup(online=False, addresses=[{"name": "Parts", "url": "https://p.example/"}], folder="X:\\Assets")
    path = str(tmp_path / "new.frsetup")
    L.write_setup(path, s)
    monkeypatch.setattr(L, "_assets", _old_assets_0_2_377)
    old = L.read_setup(path)
    assert old.assets == {"folder": "X:\\Assets"} and old.notes == ["Left out of 'assets': addresses, online"]
    with zipfile.ZipFile(path) as zf:
        assert json.loads(zf.read("setup.json"))["assets"]["online"] is False


def test_with_online_off_no_request_is_made_for_the_users_address():
    calls = []

    def opener(req, timeout=0):
        calls.append(req.full_url)
        raise OSError("no network in the test")
    pol = LB.allowed({"assets": {"online": False, "addresses": [{"url": "https://ours.example/"}]}})
    with pytest.raises(ValueError, match="organisation"):
        LB.probe("https://somebody.example/lib/", "0.2", opener=opener, policy=pol)
    assert calls == []
    with pytest.raises(OSError):
        LB.probe("https://ours.example/", "0.2", opener=opener, policy=pol)      # the set-up's own may be asked
    assert calls == ["https://ours.example/_asset-library-meta.json"]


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
    d = tmp_path_factory.mktemp("keep")
    os.environ["FRESING_LIBRARIES_FILE"] = str(d / LB.FILE_NAME)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    from fresing_render.blender import prefs
    if prefs.get() is None:
        bpy.context.preferences.addons.new().module = prefs.ADDON_ID
    yield
    fresing_render.unregister()
    os.environ.pop("FRESING_LIBRARIES_FILE", None)


@pytest.fixture()
def app(addon, tmp_path, monkeypatch):
    from fresing_render.blender import libraries, locations, ops_library_keep, prefs
    monkeypatch.setenv(locations.ENV, str(tmp_path / "config" / L.STATE_FILE))
    monkeypatch.setattr(locations, "documents", lambda: str(tmp_path / "Docs"))
    monkeypatch.setenv(libraries.ENV, str(tmp_path / "config" / LB.FILE_NAME))
    prefs.get().library_path = ""
    locations.forget()
    locations.load()
    yield ops_library_keep
    for lb in list(bpy.context.preferences.filepaths.asset_libraries):          # leave Blender's list as it was
        bpy.ops.preferences.asset_library_remove(index=list(bpy.context.preferences.filepaths.asset_libraries)
                                                 .index(lb))
    locations.forget()


def _library(app, tmp_path, name="Supplier"):
    from fresing_render.blender import libraries
    libraries.add(name, "https://supplier.example/lib/")
    lib = libraries.state()["libraries"][0]
    folder = libraries.folder_of(lib)
    LB.sample_listing(folder, name=name, files={"prop_pallet.blend": b"BLEND" * 300})
    return lib, folder


@needs_bpy
def test_mine_has_the_two_folders(app, tmp_path, monkeypatch):
    from fresing_render.blender import locations
    # Hold a redundant disk check until after the first list, as on a busy PC.
    release = threading.Event()

    def slow(path):
        release.wait(5)
        return os.path.isdir(path)

    monkeypatch.setattr(locations.REACH, "_look", slow)
    try:
        for k, sub in (("environments", "Environments"), ("props", "Props")):
            folder = tmp_path / "Docs" / "Fresing Render" / "Library" / sub
            assert folder.is_dir()
            assert locations.paths(k) == [str(folder)]
    finally:
        release.set()


@needs_bpy
def test_keep_copies_a_downloaded_asset_into_mine(app, tmp_path):
    import shutil
    lib, folder = _library(app, tmp_path)
    try:
        path = app.keep("Supplier", "Sample pallet")
        mine = os.path.join(str(tmp_path / "Docs"), "Fresing Render", "Library", "Props")
        assert path == os.path.join(mine, "Sample pallet", "prop_pallet.blend")
        side = LB.read_sidecar(os.path.dirname(path))
        assert side["source"] == "address" and side["source_url"] == lib["url"] and side["licence"] == "CC0-1.0"
        assert side["pass_on"] is True and side["size_m"] == [1.2, 0.8, 0.144] and side["kind"] == "prop"
        assert side["sha256"] == LB.file_sha256(path)
        assert app.kept_status(path) == ""                            # the same as online
        again = app.keep("Supplier", "Sample pallet")
        assert again.endswith(os.path.join("Sample pallet (2)", "prop_pallet.blend")) and os.path.isfile(path)
        with pytest.raises(ValueError, match="not on this PC"):
            app.keep("Supplier", "Sample paint")                      # listed, never downloaded
        with pytest.raises(ValueError, match="no library"):
            app.keep("Nobody", "Sample pallet")
        LB.sample_listing(folder, name="Supplier", assets=[])        # the library dropped it
        from fresing_render.blender import libraries
        libraries._CACHE.clear()
        assert app.kept_status(path) == LB.GONE and os.path.isfile(path)
    finally:
        from fresing_render.blender import libraries
        libraries.remove("Supplier")
        shutil.rmtree(folder, ignore_errors=True)


def _exr(path):
    img = bpy.data.images.new("t", 8, 4, float_buffer=True)
    img.filepath_raw = str(path)
    img.file_format = "OPEN_EXR"
    img.save()
    bpy.data.images.remove(img)


@needs_bpy
def test_add_my_own_photo_shows_in_the_photo_list_and_stamps_the_image(app, tmp_path):
    src = tmp_path / "my yard.exr"
    _exr(src)
    out, note = app.add_own(str(src))
    assert note == "" and os.path.basename(os.path.dirname(os.path.dirname(out))) == "HDRI"
    side = LB.read_sidecar(os.path.dirname(out))
    assert side["source"] == "own" and side["licence"] == "own" and side["kind"] == "hdri"
    from fresing_render.blender import ops_main, world
    rows = ops_main._library_hdris()
    assert [label for p, label in rows if p == out] and any("my yard" in label for p, label in rows)
    img = world._load_hdri(out, bpy.context.scene)
    assert LB.read_stamp(img)["source"] == "own" and LB.read_stamp(img)["sha256"] == side["sha256"]
    built = tmp_path / "plain.exr"
    _exr(built)
    assert LB.read_stamp(world._load_hdri(str(built), bpy.context.scene)) is None      # picked by hand: built in
    with pytest.raises(ValueError, match="not a 360"):
        app.add_own(str(tmp_path / "x.txt") if (tmp_path / "x.txt").write_text("x") else "")
    with pytest.raises(ValueError, match="no .*Department"):
        app.add_own(str(src), level="department")


def _blend(path, collections=1, objects=1, picture=None):
    """A small .blend written with bpy.data.libraries.write (the open project stays as it is)."""
    ids = set()
    for i in range(collections):
        c = bpy.data.collections.new(f"C{i}")
        ids.add(c)
    for i in range(objects):
        ob = bpy.data.objects.new(f"O{i}", bpy.data.meshes.new(f"M{i}"))
        ids.add(ob)
    if picture is not None:
        img = bpy.data.images.load(str(picture))
        img.filepath = picture.relpath
        ids.add(img)
    bpy.data.libraries.write(str(path), ids, path_remap="NONE")
    for x in ids:
        if isinstance(x, bpy.types.Object):
            bpy.data.objects.remove(x)
        elif isinstance(x, bpy.types.Collection):
            bpy.data.collections.remove(x)
        else:
            bpy.data.images.remove(x)


@needs_bpy
def test_add_my_own_blend_by_kind_and_its_pictures(app, tmp_path):
    (tmp_path / "src" / "tex").mkdir(parents=True)
    pic = tmp_path / "src" / "tex" / "wood.png"
    img = bpy.data.images.new("w", 4, 4)
    img.filepath_raw = str(pic)
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)

    class Pic:
        relpath = "//tex/wood.png"

        def __str__(self):
            return str(pic)
    both = tmp_path / "src" / "yard.blend"
    _blend(both, 1, 2, Pic())
    n_libs = len(bpy.data.libraries)
    info = app.blend_contents(str(both))
    assert info["kinds"] == ["environment", "prop"] and info["extra"] == {"tex/wood.png": str(pic)}
    assert len(bpy.data.libraries) == n_libs                     # the look inside left nothing in the project
    with pytest.raises(ValueError, match="both"):
        app.add_own(str(both))
    out, _note = app.add_own(str(both), "environment")
    assert os.path.basename(os.path.dirname(os.path.dirname(out))) == "Environments"
    assert os.path.isfile(os.path.join(os.path.dirname(out), "tex", "wood.png"))
    props_only = tmp_path / "src" / "crate.blend"
    _blend(props_only, 0, 1)
    out, _note = app.add_own(str(props_only))
    assert os.path.basename(os.path.dirname(os.path.dirname(out))) == "Props"
    lost = tmp_path / "src" / "lost.blend"
    _blend(lost, 0, 1, Pic())
    os.remove(pic)
    before = sorted(os.listdir(os.path.dirname(os.path.dirname(out))))
    with pytest.raises(ValueError, match="not found"):
        app.add_own(str(lost))
    assert sorted(os.listdir(os.path.dirname(os.path.dirname(out)))) == before         # nothing copied


@needs_bpy
def test_environments_and_props_folders_are_blender_local_libraries(app, tmp_path):
    from fresing_render.blender import libraries
    entries = bpy.context.preferences.filepaths.asset_libraries
    done = libraries.sync_local()
    assert sorted(done["added"]) == ["Fresing Mine Environments", "Fresing Mine Props"]
    lb = next(e for e in entries if e.name == "Fresing Mine Props")
    assert not lb.use_remote_url and os.path.basename(os.path.normpath(lb.path)) == "Props"
    n = len(entries)
    assert libraries.sync_local() == {"added": [], "removed": []} and len(entries) == n       # idempotent
    bpy.ops.preferences.asset_library_remove(index=list(entries).index(lb))
    assert libraries.sync_local()["added"] == ["Fresing Mine Props"]     # Blender forgot it: added again
    users = bpy.ops.preferences.asset_library_add(type="LOCAL", directory=str(tmp_path), name="My own")
    assert users == {"FINISHED"}
    assert sorted(libraries.sync_local(wanted=[])["removed"]) == ["Fresing Mine Environments", "Fresing Mine Props"]
    assert any(e.name == "My own" for e in entries)                       # the user's own entry is never touched
    assert not any(e.name.startswith("Fresing Mine") for e in entries)


@needs_bpy
def test_a_setup_with_online_off_hides_the_users_libraries_and_blender_never_asks(app, tmp_path, monkeypatch):
    import sys
    import types
    from fresing_render.blender import libraries, locations
    libraries.add("Mine lib", "https://mine.example/lib/")
    path = str(tmp_path / "acme.frsetup")
    L.write_setup(path, L.Setup(id="acme", name="Acme", assets={
        "online": False, "addresses": [{"name": "Acme parts", "url": "https://parts.acme.example/"}]}))
    locations.install(path, "link")
    try:
        pol = libraries.policy()
        assert pol["user_addresses"] is False and pol["setup_addresses"] == ["https://parts.acme.example/"]
        libraries.sync()
        assert libraries.entry_of("https://mine.example/lib/").enabled is False
        assert libraries.entry_of("https://parts.acme.example/").enabled is True
        rows = {r["name"]: r for r in libraries.rows()}
        assert rows["Acme parts"]["fixed"] and rows["Acme parts"]["badge"] == "Company"
        assert rows["Mine lib"]["blocked"] and rows["Mine lib"]["text"].startswith(libraries.BLOCKED)
        assert libraries.state()["libraries"][0]["on"] is True          # the user's choice stays in his file
        calls = []
        fake = types.ModuleType("bl_pkg")
        fake.remote_asset_library_sync = lambda url, p, **k: calls.append(url)
        monkeypatch.setitem(sys.modules, "bl_pkg", fake)
        libraries.guard_essentials()
        fake.remote_asset_library_sync("https://mine.example/lib/", "/x")
        fake.remote_asset_library_sync("https://parts.acme.example/", "/y")
        assert calls == ["https://parts.acme.example/"]                  # a counting fake: the user's never asked
        libraries.unguard_essentials()
        from fresing_render.blender import ops_libraries
        assert ops_libraries.start_check("Other", "https://other.example/") == LB.COMPANY_ONLY
    finally:
        locations.remove("acme")
        libraries.remove("Mine lib")
        libraries.sync()
    assert libraries.entry_of("https://parts.acme.example/") is None      # the set-up gone: its library too


@needs_bpy
def test_buttons_have_tooltips_and_the_photo_row_draws(app):
    for op in (bpy.ops.fresing.library_keep, bpy.ops.fresing.library_add_own, bpy.ops.fresing.library_add_own_kind):
        assert len(op.get_rna_type().description) > 40
