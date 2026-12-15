"""Task 0511: "Get Blendkit" – their own add-on, the user signs in himself.

The plain rules first (core/blendkit.py: their folders, their licence words, the scan of what is downloaded), then the
Blender side on the bpy module with a made-up download folder and a stand-in for their add-on (their real add-on is
tools/ui_test_blendkit.py, installed at test time from their own release – never kept in this repository)."""

import os
import time

import pytest

from fresing_render.core import blendkit as BK
from fresing_render.core import libraries as LB

bpy = None
try:
    import bpy  # noqa: F811
except ImportError:
    pass


# ------------------------------------------------------------------------------------------------ the plain rules


def test_their_add_on_is_known_by_its_module_name():
    assert BK.is_module("blenderkit") and BK.is_module("bl_ext.user_default.blenderkit")
    assert BK.is_module("bl_ext.blender_org.blenderkit") and BK.is_module(" BlenderKit ")
    assert not BK.is_module("fresing_render") and not BK.is_module("") and not BK.is_module("my_blenderkit_tool")


def test_the_line_and_its_words():
    assert BK.GET_URL == "https://blendkit.com/get-blendkit"
    assert "own Blendkit account" in BK.TIP_GET and "Free assets without an account" in BK.TIP_GET
    assert LB.BY_KEY["blendkit"].label == "Blendkit" and BK.SOURCE_LABEL == "Blendkit (on this PC)"
    assert LB.BY_KEY["blendkit"].online                       # the company switch hides it with the other online ones


def test_their_licence_words():
    assert BK.licence_of("cc_zero") == ("CC0-1.0", True)
    assert BK.licence_of("royalty_free") == ("Royalty Free", False)
    assert BK.licence_of("Royalty Free") == ("Royalty Free", False)
    assert BK.licence_of("") == (BK.LICENCE_UNKNOWN, None) and BK.licence_of("something new") == (BK.LICENCE_UNKNOWN, None)
    assert LB.licence_badge(BK.licence_of("cc_zero")[0]) == "CC0"
    assert LB.licence_badge(BK.licence_of("royalty_free")[0]) == "RF"
    assert LB.licence_badge(BK.LICENCE_UNKNOWN) == "?"
    assert BK.tag_value(["id:12", "License:royalty_free"], "license") == "royalty_free"
    assert BK.tag_value(["id:12"], "license") == "" and BK.tag_value(None, "license") == ""


def test_their_download_folders(tmp_path):
    home = tmp_path / "home"
    (home / "blenderkit_data").mkdir(parents=True)
    got = BK.download_folders("", "", environ={}, expanduser=lambda p: str(home))
    assert got == [os.path.normpath(str(home / "blenderkit_data"))]
    xdg = tmp_path / "xdg"
    (xdg / "blenderkit_data").mkdir(parents=True)
    assert BK.home_folder({"XDG_DATA_HOME": str(xdg)}) == os.path.join(str(xdg), "blenderkit_data")
    proj = tmp_path / "proj" / "blenderkit_download"
    proj.mkdir(parents=True)
    glob = tmp_path / "elsewhere"
    glob.mkdir()
    both = BK.download_folders(str(glob), str(proj), environ={}, expanduser=lambda p: str(home))
    assert both == [os.path.normpath(str(x)) for x in (glob, home / "blenderkit_data", proj)]
    assert BK.download_folders(str(glob), str(glob), environ={}, expanduser=lambda p: str(tmp_path / "none")) \
        == [os.path.normpath(str(glob))]                                   # a folder only once; one that is not there: left out


def _asset(root, sub, folder, files):
    d = root / sub / folder
    d.mkdir(parents=True)
    for n, size in files.items():
        (d / n).write_bytes(b"x" * size)
    return d


def test_the_scan_reads_names_only_and_picks_the_plain_file(tmp_path):
    root = tmp_path / "blenderkit_data"
    _asset(root, "models", "office-chair_8d3c1f", {"office-chair_2k_8d3c1f.blend": 50, "office-chair_8d3c1f.blend": 10,
                                                     "thumb.jpg": 3})
    _asset(root, "materials", "oak-planks_77aa", {"oak-planks_77aa.blend": 20})
    _asset(root, "hdrs", "studio_91", {"studio_91.blend": 30})
    _asset(root, "brushes", "chalk_1", {"chalk_1.blend": 5})              # a kind without a tab
    _asset(root, "models", "empty_2", {"readme.txt": 1})                  # no .blend
    (root / "models" / "stray.blend").write_bytes(b"x")                   # a file, not an asset folder
    got = BK.scan([str(root)])
    by = {f.kind: f for f in got}
    assert sorted(by) == ["hdri", "material", "prop"] and len(got) == 3
    assert os.path.basename(by["prop"].path) == "office-chair_8d3c1f.blend" and by["prop"].name == "office chair"
    assert by["prop"].asset_id == "8d3c1f" and by["prop"].size == 10
    assert BK.scan([str(tmp_path / "nothing")]) == []


def test_the_same_asset_in_two_folders_is_listed_once(tmp_path):
    a, b = tmp_path / "global", tmp_path / "project"
    _asset(a, "models", "bench_abc", {"bench_abc.blend": 4})
    _asset(b, "models", "bench_abc", {"bench_abc.blend": 4})
    got = BK.scan([str(a), str(b)])
    assert len(got) == 1 and got[0].path.startswith(str(a))


def test_what_use_stamps(tmp_path):
    root = tmp_path / "d"
    _asset(root, "models", "bench_abc", {"bench_abc.blend": 4})
    f = BK.scan([str(root)])[0]
    rf = BK.sidecar_for(f, {"license": "royalty_free", "author": "A. Maker", "name": "Bench"})
    assert rf["source"] == "blendkit" and rf["pass_on"] is False and rf["licence"] == "Royalty Free"
    assert rf["author"] == "A. Maker" and rf["name"] == "Bench" and rf["source_id"] == "abc"
    cc = BK.sidecar_for(f, {"license": "cc_zero"})
    assert cc["pass_on"] is True and cc["licence"] == "CC0-1.0"
    un = BK.sidecar_for(f, None)
    assert un["pass_on"] is None and un["licence"] == "see Blendkit" and un["name"] == "bench"
    LB.sidecar(**{k: v for k, v in un.items() if k in ("name", "kind", "source", "source_id", "source_url", "licence",
                                                       "licence_url", "pass_on", "author")})   # the sidecar takes it


# ------------------------------------------------------------------------------------------------ the Blender side


@pytest.fixture(scope="module")
def addon(tmp_path_factory):
    if bpy is None:
        pytest.skip("bpy not installed")
    import fresing_render
    d = tmp_path_factory.mktemp("blendkit")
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
def bk(addon, tmp_path, monkeypatch):
    from fresing_render.blender import lib_blendkit as L
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "xdg"))
    monkeypatch.setattr(L, "_cache_path", lambda: str(tmp_path / "bk.json"))
    L.forget()
    yield L
    L.forget()
    LB.show("blendkit", False)


def _asset_blend(path, name, licence, author="A. Maker"):
    me = bpy.data.meshes.new(name)
    me.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1)], [], [(0, 1, 2), (0, 1, 3), (1, 2, 3), (0, 2, 3)])
    ob = bpy.data.objects.new(name, me)
    ob.asset_mark()
    ob.asset_data.author = author
    if hasattr(ob.asset_data, "license"):
        ob.asset_data.license = licence
    ob.asset_data.tags.new(f"license:{licence}")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.data.libraries.write(str(path), {ob}, path_remap="NONE")
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)


def _downloads(tmp_path):
    root = tmp_path / "xdg" / "blenderkit_data"
    _asset_blend(str(root / "models" / "bench_abc" / "bench_abc.blend"), "Bench", "royalty_free")
    _asset_blend(str(root / "models" / "cone_def" / "cone_def.blend"), "Cone", "cc_zero", "B. Maker")
    return root


def test_not_installed_the_source_is_not_there_and_the_line_says_get(bk, tmp_path):
    _downloads(tmp_path)
    assert not bk.installed()
    bk.sync()
    from fresing_render.blender import libraries
    assert "blendkit" not in [k for k, _ in libraries.picker_sources()]
    assert bk.entries("prop") == []


def test_installed_its_downloads_are_listed_with_their_licence(bk, tmp_path, monkeypatch):
    _downloads(tmp_path)
    monkeypatch.setattr(bk, "module_name", lambda: "bl_ext.user_default.blenderkit")
    bk.sync()
    from fresing_render.blender import libraries
    assert ("blendkit", "Blendkit (on this PC)") in libraries.picker_sources()
    bk.refresh(force=True, wait=True)
    first = {i.name: i for i in bk.entries("prop")}
    assert set(first) == {"bench", "cone"} and all(i.licence == BK.LICENCE_UNKNOWN for i in first.values())
    bk.read_all_now()
    got = {i.name: i for i in bk.entries("prop")}
    assert set(got) == {"Bench", "Cone"}
    assert got["Bench"].badge == "RF" and got["Bench"].may_travel == "no" and got["Bench"].author == "A. Maker"
    assert got["Cone"].badge == "CC0" and got["Cone"].may_travel == "yes"
    side = got["Bench"].sidecar
    assert side["source"] == "blendkit" and side["pass_on"] is False and side["licence"] == "Royalty Free"
    assert bk.entries("hdri") == [] and bk.entries("material") == []
    assert not [lb for lb in bpy.data.libraries if lb.filepath]            # their files are not left linked
    again = [i.name for i in bk.entries("prop")]                          # the notes are kept (size + time)
    assert sorted(again) == ["Bench", "Cone"]


def test_an_unreadable_file_says_see_blendkit(bk, tmp_path, monkeypatch):
    root = tmp_path / "xdg" / "blenderkit_data" / "models" / "junk_1"
    root.mkdir(parents=True)
    (root / "junk_1.blend").write_bytes(b"not a blend file")
    monkeypatch.setattr(bk, "module_name", lambda: "blenderkit")
    bk.refresh(force=True, wait=True)
    bk.read_all_now()
    (it,) = bk.entries("prop")
    assert it.licence == "see Blendkit" and it.badge == "?" and it.may_travel == "ask"


def test_use_places_the_prop_with_its_stamp(bk, tmp_path, monkeypatch):
    _downloads(tmp_path)
    monkeypatch.setattr(bk, "module_name", lambda: "blenderkit")
    bk.refresh(force=True, wait=True)
    bk.read_all_now()
    from fresing_render.blender import asset_use
    it = next(i for i in bk.entries("prop") if i.name == "Bench")
    asset_use.use(bpy.context, it)
    stamped = [o for o in bpy.data.objects if o.get("fr_lib_source") == "blendkit" or "blendkit" in str(dict(o.items()))]
    assert stamped, "nothing carries the blendkit stamp"


def test_the_company_switch_hides_the_line_and_the_source(bk, tmp_path, monkeypatch):
    from fresing_render.blender import libraries
    monkeypatch.setattr(bk, "module_name", lambda: "blenderkit")
    bk.sync()
    assert bk.allowed() and "blendkit" in [k for k, _ in libraries.picker_sources()]
    monkeypatch.setattr(libraries, "policy", lambda: LB.allowed({"assets": {"online": False}}) | {"rows": []})
    assert not bk.allowed() and "blendkit" not in [k for k, _ in libraries.picker_sources()]
    calls = []

    class Lay:
        def row(self, **kw):
            calls.append("row")
            return self

        def label(self, **kw):
            calls.append("label")

        def operator(self, *a, **kw):
            calls.append("op")

    libraries.draw_extras(Lay(), bpy.context)
    assert calls == []                                                    # nothing drawn
    monkeypatch.undo()
    monkeypatch.setattr(bk, "module_name", lambda: "blenderkit")
    libraries.draw_extras(Lay(), bpy.context)
    assert "op" in calls


def test_get_opens_their_page_and_nothing_else(bk, monkeypatch):
    opened = []
    monkeypatch.setattr(bk, "open_url", opened.append)
    assert bpy.ops.fresing.blendkit_get() == {"FINISHED"}
    assert opened == ["https://blendkit.com/get-blendkit"]
    desc = bpy.ops.fresing.blendkit_get.get_rna_type().description
    assert desc.startswith("Blendkit's own add-on; you sign in")


def test_open_is_not_offered_without_their_add_on(bk):
    assert not bpy.ops.fresing.blendkit_open.poll()


def test_no_request_to_blendkit_in_the_code():
    import inspect

    from fresing_render.blender import lib_blendkit
    src = inspect.getsource(lib_blendkit) + inspect.getsource(BK)
    for word in ("urllib", "requests", "http.client", "socket", "bk_client"):
        assert word not in src.replace("(" + word, ""), word
    # task 0704: the one program started is our own helper Blender (or this Python with bpy), reading their files'
    # licences with an empty project – never their program
    assert src.count("subprocess.run(") == 1 and "Popen" not in src
    cmd, _cwd = lib_blendkit.helper_command("/tmp/out.json", ["/x/a.blend"])
    assert cmd[-3:] == ["--", "/tmp/out.json", "/x/a.blend"] and os.path.basename(cmd[-4]) == "blendkit_meta.py"
    assert os.path.basename(cmd[0]).lower().startswith(("blender", "python"))


def test_a_note_of_the_files_is_dropped_when_the_file_changes(bk, tmp_path, monkeypatch):
    root = _downloads(tmp_path)
    monkeypatch.setattr(bk, "module_name", lambda: "blenderkit")
    bk.refresh(force=True, wait=True)
    bk.read_all_now()
    f = next(x for x in bk._STATE["found"] if x.name == "bench")
    assert bk.meta_of(f) is not None
    p = root / "models" / "bench_abc" / "bench_abc.blend"
    p.write_bytes(p.read_bytes() + b"0")
    os.utime(p, (time.time() + 100, time.time() + 100))
    bk.refresh(force=True, wait=True)
    g = next(x for x in bk._STATE["found"] if x.name == "bench")
    assert bk.meta_of(g) is None


def test_the_real_app_judge_ignores_only_their_own_tracebacks():
    import sys
    tools = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools")
    sys.path.insert(0, tools)
    try:
        import ci_real_app as R
    finally:
        sys.path.remove(tools)
    theirs = ("Traceback (most recent call last):\n  File \"/x/extensions/user_default/blenderkit/timer.py\", line 2, in t\n"
              "requests.exceptions.ConnectionError: refused\n")
    ours = ("Traceback (most recent call last):\n  File \"/x/extensions/user_default/fresing_render/blender/lib_blendkit.py\","
            " line 2, in t\n    x()\n  File \"/x/extensions/user_default/blenderkit/timer.py\", line 2\nValueError: boom\n")
    result = "[UITEST] RESULT 20/20 passed\n"
    ok, _detail, _fails = R.judge("blendkit", 0, theirs + result, 10)
    assert ok
    ok, detail, _fails = R.judge("blendkit", 0, ours + result, 10)
    assert not ok and "Python error" in detail
    ok, _detail, _fails = R.judge("assetpicker", 0, theirs + "[UITEST] RESULT 52/52 passed\n", 10)
    assert not ok                                           # no other test gets this allowance
