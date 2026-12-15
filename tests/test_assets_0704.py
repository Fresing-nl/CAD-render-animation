"""Task 0704 (fix wave 14 Dec, study 0668 rows FG 1, 7, 9, 11): asset downloads and the Assets window's grid.

* FG 1 – a download that ends after another project was opened is never put into that project, and its end is not
  lost (the timer that ends it survives the open).
* FG 7 – the window shows its pictures a page at a time (``ui_asset_picker.PAGE``, about 60) and asks a source only
  for the pictures of the page drawn (owner's pick 0668 choice 4: ambientCG's one-person server).
* FG 9 – Blendkit's licences are read by a helper Blender (an empty project), never by linking their files into the
  open project.
* FG 11 – the resolution buttons and the credit line work in the Client view, as "Use 360° photo" does.
"""

import json
import os
import threading
import time
import types

import pytest

try:
    import bpy
except ImportError:  # pragma: no cover
    bpy = None

needs_bpy = pytest.mark.skipif(bpy is None, reason="bpy not installed")

from fresing_render.core import libraries as LB  # noqa: E402
from fresing_render.core import polyhaven as PH  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))


@pytest.fixture(scope="module")
def addon(tmp_path_factory):
    if bpy is None:
        pytest.skip("bpy not installed")
    import fresing_render
    d = tmp_path_factory.mktemp("a0704")
    os.environ["FRESING_LIBRARIES_FILE"] = str(d / LB.FILE_NAME)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    from fresing_render.blender import prefs
    if prefs.get() is None:
        bpy.context.preferences.addons.new().module = prefs.ADDON_ID
    yield d
    fresing_render.unregister()
    os.environ.pop("FRESING_LIBRARIES_FILE", None)


# ------------------------------------------------------------------------------------------------ FG 1


def _window_path(monkeypatch, libraries):
    """``download`` as in the app's window (a helper thread + the timer), not the background's at-once path."""
    fake = types.SimpleNamespace(app=types.SimpleNamespace(background=False, timers=bpy.app.timers,
                                                           handlers=bpy.app.handlers),
                                 data=bpy.data, context=bpy.context, types=bpy.types, ops=bpy.ops, path=bpy.path,
                                 props=bpy.props, utils=bpy.utils)
    monkeypatch.setattr(libraries, "bpy", fake)


def _source(monkeypatch, libraries, gate):
    from fresing_render.core import asset_picker as AP

    def hook(item, progress, cancel):
        gate.wait(10)
        return "/nowhere/test_0704_sky.exr"
    monkeypatch.setitem(libraries._SOURCE_HOOKS, "t0704", {"download": hook, "finish": lambda item, path: path})
    return AP.Item(key="t0704:hdri:a", kind="hdri", name="A", source="t0704", source_label="T", on_pc=False)


def _end(libraries, item):
    for _ in range(200):
        if libraries.DOWNLOADS[item.key]["state"] != "running":
            break
        time.sleep(0.02)
    libraries._run_done()


@needs_bpy
def test_a_download_ended_after_another_project_was_opened_is_not_put_into_it(addon, monkeypatch):
    from fresing_render.blender import libraries
    _window_path(monkeypatch, libraries)
    gate = threading.Event()
    item = _source(monkeypatch, libraries, gate)
    libraries.DOWNLOADS.pop(item.key, None)
    used = []
    assert libraries.download(item, lambda p, e: used.append((p, e)))
    assert bpy.app.timers.is_registered(libraries._run_done)
    bpy.ops.wm.read_homefile(use_empty=True)                     # the user opens another project
    assert bpy.app.timers.is_registered(libraries._run_done), "the end of the download was dropped with the project"
    gate.set()
    _end(libraries, item)
    st = libraries.DOWNLOADS[item.key]
    assert used == [], "the download was put into the project opened after it started"
    assert st["state"] == "done" and not st["error"]
    assert "another project" in st.get("note", "")
    assert libraries.download(item, None), "the item can be downloaded (used) again"
    _end(libraries, item)
    if bpy.app.timers.is_registered(libraries._run_done):
        bpy.app.timers.unregister(libraries._run_done)


@needs_bpy
def test_a_download_in_the_same_project_is_used(addon, monkeypatch):
    from fresing_render.blender import libraries
    _window_path(monkeypatch, libraries)
    gate = threading.Event()
    item = _source(monkeypatch, libraries, gate)
    libraries.DOWNLOADS.pop(item.key, None)
    used = []
    assert libraries.download(item, lambda p, e: used.append((p, e)))
    gate.set()
    _end(libraries, item)
    assert used == [("/nowhere/test_0704_sky.exr", "")]
    assert not libraries.DOWNLOADS[item.key].get("note")
    if bpy.app.timers.is_registered(libraries._run_done):
        bpy.app.timers.unregister(libraries._run_done)


# ------------------------------------------------------------------------------------------------ FG 7


@pytest.fixture()
def many(addon, tmp_path, monkeypatch):
    """800 Poly Haven 360° photos and 800 textures in the lists, nothing on this PC; the picture queue counted."""
    from fresing_render.blender import asset_sources, lib_ambientcg, lib_polyhaven as L, material_picker
    from fresing_render.blender import ops_asset_picker, ui_asset_picker as UA
    monkeypatch.setattr(asset_sources, "online", lambda: True)
    monkeypatch.setattr(L, "root", lambda: str(tmp_path / "ph"))
    monkeypatch.setattr(L, "_version", lambda: "0.2.999")
    monkeypatch.setattr(L, "refresh", lambda *a, **k: False)
    monkeypatch.setattr(L, "allowed", lambda: True)
    monkeypatch.setattr(lib_ambientcg, "allowed", lambda: False)
    monkeypatch.setattr(material_picker, "window_open", lambda: True)
    asked = []
    monkeypatch.setattr(L._Q, "put", lambda aid: asked.append(aid))
    monkeypatch.setattr(L, "_thumb_worker", lambda: None)
    raw = json.load(open(os.path.join(HERE, "data", "polyhaven", "assets_hdris.json"), encoding="utf-8"))
    one = next(iter(raw.values()))
    raw_t = json.load(open(os.path.join(HERE, "data", "polyhaven", "assets_textures.json"), encoding="utf-8"))
    one_t = next(iter(raw_t.values()))
    L.forget()
    L._S["lists"]["hdri"] = PH.parse_list({f"sky_{i:04d}": dict(one, name=f"Sky {i:04d}") for i in range(800)},
                                          "hdri")
    L._S["lists"]["material"] = PH.parse_list({f"wall_{i:04d}": dict(one_t, name=f"Wall {i:04d}")
                                               for i in range(800)}, "material")
    for k in ("hdri", "material"):
        L._S["fetched"][k] = time.time()
    L._changed()
    ops_asset_picker.SEEN.clear()
    UA.forget_pages()
    st = bpy.context.window_manager.fresing_matpick
    st.asset_search, st.search = "", ""
    yield types.SimpleNamespace(asked=asked, L=L, UA=UA)
    L.forget()
    UA.forget_pages()


def _draw(st):
    from fresing_render.blender import ui_material_picker, ui_settings
    ui_material_picker.draw_window(ui_settings._Any(), bpy.context)


@needs_bpy
def test_one_page_of_360_photos_asks_only_its_pictures(many):
    st = bpy.context.window_manager.fresing_matpick
    st.tab, st.asset_search, st.asset_source, st.asset_show = "PHOTOS", "", "ALL", "ALL"
    _draw(st)
    first = list(many.asked)
    assert 0 < len(first) <= 70, f"one draw asked {len(first)} pictures"
    _draw(st)
    assert many.asked == first, "a second draw of the same page asks nothing new"
    bpy.ops.fresing.asset_page(tab="PHOTOS", step=1)
    _draw(st)
    second = many.asked[len(first):]
    assert 0 < len(second) <= 70 and not set(second) & set(first)
    bpy.ops.fresing.asset_page(tab="PHOTOS", step=-1)
    _draw(st)
    assert len(many.asked) == len(first) + len(second), "back to page 1 asks nothing again"
    st.asset_search = "Sky 07"                                   # a new search starts at its first page
    _draw(st)
    assert many.UA.page_of("PHOTOS")[0] == 0


@needs_bpy
def test_one_page_of_materials_asks_only_its_pictures(many):
    st = bpy.context.window_manager.fresing_matpick
    st.tab, st.search = "MATERIALS", "Wall 0"                     # only Poly Haven's 800 textures fit
    _draw(st)
    st.search = ""
    n = len([a for a in many.asked if a.startswith("wall_")])
    assert 0 < n <= 70, f"one draw of the Materials tab asked {n} pictures"


@needs_bpy
def test_the_page_steps_stop_at_the_ends(many):
    UA = many.UA
    assert UA.page_span(800, 0, 60) == (0, 60, 0, 14)
    assert UA.page_span(800, 13 * 60, 60) == (780, 800, 13, 14)
    assert UA.page_span(800, 5000, 60) == (780, 800, 13, 14)
    assert UA.page_span(10, 60, 60) == (0, 10, 0, 1)
    assert UA.page_span(0, 0, 60) == (0, 0, 0, 1)
    st = bpy.context.window_manager.fresing_matpick
    st.tab = "PHOTOS"
    _draw(st)
    bpy.ops.fresing.asset_page(tab="PHOTOS", step=-1)
    assert UA.page_of("PHOTOS")[0] == 0
    for _ in range(20):
        bpy.ops.fresing.asset_page(tab="PHOTOS", step=1)
    _draw(st)
    first, _n = UA.page_of("PHOTOS")
    assert first >= 800 - UA.PAGE


# ------------------------------------------------------------------------------------------------ FG 9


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


@needs_bpy
def test_blendkit_licences_are_read_by_a_helper_never_in_the_open_project(addon, tmp_path, monkeypatch):
    from fresing_render.blender import lib_blendkit as L
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "xdg"))
    monkeypatch.setattr(L, "_cache_path", lambda: str(tmp_path / "bk.json"))
    monkeypatch.setattr(L, "module_name", lambda: "blenderkit")
    L.forget()
    root = tmp_path / "xdg" / "blenderkit_data" / "models"
    _asset_blend(str(root / "bench_abc" / "bench_abc.blend"), "Bench", "royalty_free")
    _asset_blend(str(root / "cone_def" / "cone_def.blend"), "Cone", "cc_zero", "B. Maker")
    (root / "junk_1").mkdir(parents=True)
    (root / "junk_1" / "junk_1.blend").write_bytes(b"not a blend file")
    L.refresh(force=True, wait=True)

    def never(found):
        raise AssertionError("a Blendkit file was linked into the open project")
    monkeypatch.setattr(L, "read_meta", never)
    libs_before = len(bpy.data.libraries)
    todo = [f for f in L._STATE["found"] if L.meta_of(f) is None]
    assert len(todo) == 3
    assert L._read_batch(todo) is True
    assert len(bpy.data.libraries) == libs_before
    got = {i.file.rsplit(os.sep, 1)[-1]: i for i in L.entries("prop")}
    assert got["bench_abc.blend"].name == "Bench" and got["bench_abc.blend"].badge == "RF"
    assert got["bench_abc.blend"].author == "A. Maker"
    assert got["cone_def.blend"].badge == "CC0" and got["cone_def.blend"].may_travel == "yes"
    assert got["junk_1.blend"].licence == "see Blendkit"
    assert json.load(open(tmp_path / "bk.json", encoding="utf-8")), "the notes are kept on the PC"
    L.forget()


@needs_bpy
def test_blendkit_window_reading_starts_the_helper_off_blenders_thread(addon, monkeypatch):
    from fresing_render.blender import lib_blendkit as L
    fake = types.SimpleNamespace(app=types.SimpleNamespace(background=False, timers=bpy.app.timers,
                                                           binary_path=""))
    monkeypatch.setattr(L, "bpy", fake)
    started = []
    monkeypatch.setattr(L, "_read_batch",
                        lambda todo: started.append((threading.current_thread(), list(todo))) or True)
    found = types.SimpleNamespace(path="/x.blend", size=1, mtime=1.0)
    monkeypatch.setitem(L._STATE, "found", [found])
    monkeypatch.setitem(L._STATE, "reading", False)
    monkeypatch.setattr(L, "meta_of", lambda f: None)
    L._start_reading()
    for _ in range(100):
        if started:
            break
        time.sleep(0.02)
    assert started and started[0][0] is not threading.main_thread()
    assert not bpy.app.timers.is_registered(L._read_next)


# ------------------------------------------------------------------------------------------------ FG 11


@needs_bpy
@pytest.mark.parametrize("idname", ["fresing.polyhaven_resolution", "fresing.ambientcg_resolution",
                                    "fresing.ambientcg_credit", "fresing.asset_page"])
def test_size_and_credit_work_in_the_client_view_like_use_360_photo(addon, idname):
    from fresing_render.blender import lock
    lock.collect()
    assert "fresing.asset_use_photo" in lock.ALLOWED
    assert idname in lock.ALLOWED
