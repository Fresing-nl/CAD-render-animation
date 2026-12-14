"""Task 0509: Poly Haven inside the asset picker – without the network.

Their answers are recorded in tests/data/polyhaven/ (made up, in the shape of api.polyhaven.com's /assets and
/files); a stand-in server (``Server``) answers every request from them and from small files made here, and keeps
each request with its headers. Checked: every request carries our program's name (their terms, ToS 2.4); a search
sends nothing; nothing is asked offline or with the company switch; the list is fetched at most once a day; a sky,
a texture (its maps made into one material by the shared maker) and a model are downloaded, checked by MD5, used and
kept; every placed datablock has ``fr_lib`` source polyhaven, CC0, their page. The texture folder of the owner's 0550
pick P2 (a): a folder per naming style becomes a material in Mine and a group gets it."""

import copy
import hashlib
import io
import json
import os
import urllib.error
import urllib.parse

import pytest

from fresing_render.core import asset_picker as AP
from fresing_render.core import libraries as LB
from fresing_render.core import polyhaven as PH

DATA = os.path.join(os.path.dirname(__file__), "data", "polyhaven")
UA = "FresingRender/0.2.999 (asset library)"


def _rec(name):
    with open(os.path.join(DATA, name), encoding="utf-8") as fh:
        return json.load(fh)


class _Resp(io.BytesIO):
    def __init__(self, body):
        super().__init__(body)
        self.headers = {"Content-Length": str(len(body))}


class Server:
    """Answers like api.polyhaven.com / dl.polyhaven.org / cdn.polyhaven.com from ``pages`` ({url: bytes});
    keeps every request (url, headers)."""

    def __init__(self, pages=None):
        self.pages = dict(pages or {})
        self.seen = []
        self.down = False

    def __call__(self, req, timeout=0):
        self.seen.append((req.full_url, dict(req.header_items())))
        if self.down:
            raise urllib.error.URLError("no route to host")
        body = self.pages.get(req.full_url)
        if body is None:
            raise urllib.error.HTTPError(req.full_url, 404, "not found", {}, None)
        return _Resp(body)

    def urls(self):
        return [u for u, _h in self.seen]


def _lists():
    return {PH.list_url(k): json.dumps(_rec(f"assets_{t}.json")).encode() for k, t in PH.TYPES.items()}


# ------------------------------------------------------------------------------------------------ the plain rules


def test_the_list_is_read_safely_and_sorted_by_downloads():
    got = PH.parse_list(_rec("assets_hdris.json"), "hdri")
    assert [x["id"] for x in got] == ["test_hall_01", "test_sky_01"]           # no "../evil", no texture
    sky = got[1]
    assert sky["name"] == "Test Sky 01" and sky["author"] == "Test Author" and "sunny" in sky["tags"]
    assert "Skies" in sky["tags"] and "outdoor" in sky["tags"]                  # their category path is searchable
    tex = PH.parse_list(_rec("assets_textures.json"), "material")
    assert tex[0]["id"] == "rough_concrete_01" or tex[0]["downloads"] >= tex[1]["downloads"]
    assert dict((x["id"], x["size_m"]) for x in tex)["test_planks_01"] == (2.0, 2.0)     # mm -> m
    assert PH.parse_list("nonsense", "hdri") == [] and PH.parse_list({"a": 5}, "prop") == []


def test_only_their_hosts_and_https_are_ever_asked():
    assert PH.safe_url("https://dl.polyhaven.org/file/x.exr") and PH.safe_url(PH.list_url("hdri"))
    for bad in ("http://dl.polyhaven.org/x", "https://evil.example/x", "https://dl.polyhaven.org.evil.example/x",
                "https://user:pw@dl.polyhaven.org/x", "file:///etc/passwd", None, 5):
        assert not PH.safe_url(bad)
    with pytest.raises(ValueError):
        PH.get("https://evil.example/", "v", 10, opener=Server())
    assert not PH.safe_id("../x") and not PH.safe_id("") and PH.safe_id("test_sky_01")


def test_every_request_carries_our_programs_name():
    srv = Server(_lists())
    for kind in PH.TYPES:
        PH.fetch_list(kind, "0.2.999", srv)
    assert len(srv.seen) == 3
    assert all(h.get("User-agent") == UA for _u, h in srv.seen)
    assert all("q=" not in u and "search" not in u for u in srv.urls())        # never a search word


def test_a_failure_is_one_plain_line():
    srv = Server()
    srv.down = True
    with pytest.raises(OSError, match="Poly Haven: no answer"):
        PH.fetch_list("hdri", "v", srv)
    with pytest.raises(OSError, match="error \\(404\\)"):
        PH.fetch_list("hdri", "v", Server())
    bad = Server({PH.list_url("hdri"): b"<html>"})
    with pytest.raises(OSError, match="could not be read"):
        PH.fetch_list("hdri", "v", bad)


def test_the_cache_and_once_a_day(tmp_path):
    p = str(tmp_path / "c" / "list_hdris.json")
    items = PH.parse_list(_rec("assets_hdris.json"), "hdri")
    PH.write_cache(p, items, fetched=1000.0)
    when, back = PH.read_cache(p)
    assert when == 1000.0 and back == items
    assert not PH.stale(1000.0, 1000.0 + PH.MAX_AGE - 1) and PH.stale(1000.0, 1000.0 + PH.MAX_AGE)
    assert PH.stale(0.0) and PH.stale(1e12, 1000.0)                  # a clock set back: fetched again
    open(p, "w").write("not json")
    assert PH.read_cache(p) == (0.0, None)


def test_the_plan_per_kind():
    sky = PH.plan("hdri", _rec("files_test_sky_01.json"), "4k")
    assert sky["res"] == "4k" and sky["main"] == "test_sky_01_4k.exr" and len(sky["files"]) == 1
    assert PH.plan("hdri", _rec("files_test_sky_01.json"), "8k")["res"] == "4k"     # nearest smaller
    tex = PH.plan("material", _rec("files_test_planks_01.json"))
    assert sorted(f["path"] for f in tex["files"]) == ["test_planks_01_ao_2k.jpg", "test_planks_01_diff_2k.jpg",
                                                       "test_planks_01_disp_2k.png", "test_planks_01_rough_2k.jpg"]
    from fresing_render.core import texture_maps as TM
    assert set(TM.recognise([f["path"] for f in tex["files"]])) == {"colour", "rough", "height", "ao"}
    model = PH.plan("prop", _rec("files_test_crate_01.json"))
    assert model["main"] == "test_crate_01_1k.blend"
    assert sorted(f["path"] for f in model["files"]) == ["test_crate_01_1k.blend",
                                                         "textures/test_crate_01_diff_1k.jpg"]   # no ../, no evil host
    with pytest.raises(ValueError, match="no .exr"):
        PH.plan("hdri", {"hdri": {}})
    with pytest.raises(ValueError, match="no colour"):
        PH.plan("material", {"Rough": _rec("files_test_planks_01.json")["Rough"]})


def test_the_sidecar_says_cc0_their_page_and_may_travel():
    e = PH.parse_list(_rec("assets_hdris.json"), "hdri")[1]
    side = PH.sidecar(e, "hdri", "0.2.999")
    assert side["source"] == "polyhaven" and side["licence"] == "CC0-1.0" and side["pass_on"] is True
    assert side["source_url"] == "https://polyhaven.com/a/test_sky_01" and side["source_id"] == "test_sky_01"
    assert LB.stamp_value(side)["source_url"] == "https://polyhaven.com/a/test_sky_01"
    assert LB.licence_badge(side["licence"]) == "CC0"


def test_the_company_switch_hides_poly_haven():
    assert LB.source_allowed("polyhaven", LB.allowed(None))
    assert not LB.source_allowed("polyhaven", LB.allowed({"assets": {"online": False}}))


def test_fetch_checks_the_md5(tmp_path):
    body = b"exr" * 100
    good = hashlib.md5(body).hexdigest()
    srv = Server({"https://dl.polyhaven.org/a.exr": body})
    out = LB.fetch("https://dl.polyhaven.org/a.exr", str(tmp_path / "a.exr"), len(body), "", "v", srv, md5=good)
    assert open(out, "rb").read() == body
    with pytest.raises(OSError, match="differs"):
        LB.fetch("https://dl.polyhaven.org/a.exr", str(tmp_path / "b.exr"), len(body), "", "v", srv, md5="0" * 32)
    assert not os.path.exists(tmp_path / "b.exr")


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
    d = tmp_path_factory.mktemp("ph")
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


def _crate_blend(path, tex_rel):
    """A model as Poly Haven gives it: one object, a material reading a picture beside the file (//textures/…)."""
    me = bpy.data.meshes.new("test_crate_01")
    me.from_pydata([(0, 0, 0), (0.6, 0, 0), (0.6, 0.4, 0), (0, 0.4, 0), (0, 0, 0.4), (0.6, 0, 0.4), (0.6, 0.4, 0.4),
                    (0, 0.4, 0.4)], [], [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6),
                                         (3, 0, 4, 7)])
    ob = bpy.data.objects.new("test_crate_01", me)
    mat = bpy.data.materials.new("test_crate_01")
    mat.use_nodes = True
    tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(os.path.join(os.path.dirname(path), tex_rel))
    img.filepath = "//" + tex_rel
    tex.image = img
    me.materials.append(mat)
    bpy.data.libraries.write(str(path), {ob}, path_remap="NONE")
    for coll, x in ((bpy.data.objects, ob), (bpy.data.meshes, me), (bpy.data.materials, mat), (bpy.data.images, img)):
        coll.remove(x)
    return open(path, "rb").read()


@pytest.fixture()
def ph(addon, tmp_path, monkeypatch):
    """Poly Haven answered by a ``Server`` from the recorded answers and small files made here; the cache, the
    folders and the libraries file in ``tmp_path``; online, the window "open"."""
    from fresing_render.blender import asset_sources, lib_polyhaven as L, libraries, locations, ops_asset_picker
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
    monkeypatch.setattr(L, "root", lambda: str(tmp_path / "cache" / "ph"))
    monkeypatch.setattr(L, "_version", lambda: "0.2.999")
    monkeypatch.setattr(material_picker, "window_open", lambda: True)
    from fresing_render.blender import lib_ambientcg
    monkeypatch.setattr(lib_ambientcg, "allowed", lambda: False)         # task 0510: ambientCG is not under test here
    pages = _lists()
    made = tmp_path / "made"
    bodies = {}
    for r in PH.RESOLUTIONS:
        bodies[f"test_sky_01_{r}.exr"] = _exr(made / f"test_sky_01_{r}.exr")
    for short, rgba in (("diff", (0.6, 0.4, 0.2, 1)), ("rough", (0.7, 0.7, 0.7, 1)), ("disp", (0.5, 0.5, 0.5, 1)),
                        ("ao", (0.9, 0.9, 0.9, 1))):
        bodies[f"test_planks_01_{short}_2k.jpg"] = _png(made / f"p_{short}.png", rgba)   # (PNG bytes: fine)
    bodies["test_planks_01_disp_2k.png"] = bodies.pop("test_planks_01_disp_2k.jpg")
    bodies["test_crate_01_diff_1k.jpg"] = _png(made / "textures" / "test_crate_01_diff_1k.jpg")
    bodies["test_crate_01_1k.blend"] = _crate_blend(str(made / "crate.blend"), "textures/test_crate_01_diff_1k.jpg")
    for aid in ("test_sky_01", "test_planks_01", "test_crate_01"):
        files = _rec(f"files_{aid}.json")

        def fill(node):
            if isinstance(node, dict):
                url = node.get("url")
                if isinstance(url, str):
                    name = urllib.parse.urlsplit(url).path.rsplit("/", 1)[-1]
                    if name in bodies:
                        node["size"], node["md5"] = len(bodies[name]), hashlib.md5(bodies[name]).hexdigest()
                        pages[url] = bodies[name]
                for v in node.values():
                    fill(v)
        fill(files)
        pages[PH.files_url(aid)] = json.dumps(files).encode()
        pages[PH.thumb_url(aid)] = _png(made / f"thumb_{aid}.png")
    srv = Server(pages)
    monkeypatch.setattr(L, "OPENER", srv)
    L.forget()
    yield srv
    L.forget()
    locations.forget()
    asset_sources.forget()


def _ph_items(kind):
    from fresing_render.blender import libraries
    return [i for i in libraries.items(kind) if i.source == "polyhaven"]


@needs_bpy
def test_poly_haven_is_a_source_in_every_tab_after_fresing(ph):
    from fresing_render.blender import lib_polyhaven as L, libraries
    keys = [k for k, _l in libraries.picker_sources()]
    assert keys.index("pack") < keys.index("polyhaven") and dict(libraries.picker_sources())["polyhaven"] == \
        "Poly Haven"
    for kind in ("hdri", "material", "prop"):
        assert L.refresh(kind, force=True, wait=True)
        got = _ph_items(kind)
        assert got and all(i.source_label == "Poly Haven" and i.badge == "CC0" and i.note == "from Poly Haven"
                           and i.may_travel == "yes" and not i.on_pc for i in got)
    assert len(ph.seen) == 3 and all(h.get("User-agent") == UA for _u, h in ph.seen)
    assert {i.name for i in _ph_items("hdri")} == {"Test Sky 01", "Test Hall 01"}


@needs_bpy
def test_the_list_comes_from_the_cache_and_is_fetched_at_most_once_a_day(ph, monkeypatch):
    from fresing_render.blender import lib_polyhaven as L, material_picker
    now = [1_000_000.0]
    monkeypatch.setattr(L, "NOW", lambda: now[0])
    _ph_items("hdri")                                          # the window is open, nothing cached: fetched
    assert ph.urls() == [PH.list_url("hdri")]
    _ph_items("hdri")
    now[0] += PH.MAX_AGE - 60
    L.forget()                                                 # a new start: read from the cache, not fetched
    assert len(_ph_items("hdri")) == 2 and len(ph.seen) == 1
    now[0] += 120                                              # a day old: fetched again – but only with the window
    monkeypatch.setattr(material_picker, "window_open", lambda: False)
    _ph_items("hdri")
    assert len(ph.seen) == 1                                   # the panels' strips never cause a request
    monkeypatch.setattr(material_picker, "window_open", lambda: True)
    _ph_items("hdri")
    assert len(ph.seen) == 2


@needs_bpy
def test_a_search_sends_nothing(ph):
    from fresing_render.blender import lib_polyhaven as L
    L.refresh("hdri", force=True, wait=True)
    n = len(ph.seen)
    items = _ph_items("hdri")
    assert [i.name for i in AP.filter_items(items, "sunny")] == ["Test Sky 01"]
    assert [i.name for i in AP.filter_items(items, "industrial")] == ["Test Hall 01"]
    assert len(ph.seen) == n


@needs_bpy
def test_offline_and_the_company_switch_ask_nothing(ph, monkeypatch, tmp_path):
    from fresing_render.blender import asset_sources, lib_polyhaven as L, libraries
    monkeypatch.setattr(asset_sources, "online", lambda: False)
    assert not L.refresh("hdri", force=True, wait=True) and _ph_items("hdri") == []
    assert L.reachable().startswith("not checked")
    monkeypatch.setattr(asset_sources, "online", lambda: True)
    monkeypatch.setattr(libraries, "policy", lambda: dict(LB.allowed({"assets": {"online": False}}), rows=[]))
    assert not L.refresh("hdri", force=True, wait=True)
    assert "polyhaven" not in dict(libraries.picker_sources())
    it = AP.Item(key="polyhaven:hdri:test_sky_01", kind="hdri", name="x", source="polyhaven", source_label="Poly Haven")
    with pytest.raises(ValueError, match="organisation"):
        L.download(it, lambda *a: None, lambda: False)
    assert L.picture(it) == ""
    assert ph.seen == []


@needs_bpy
def test_a_failure_is_one_line_and_tried_again_later(ph, monkeypatch):
    from fresing_render.blender import lib_polyhaven as L
    ph.down = True
    L.refresh("hdri", force=True, wait=True)
    assert L.status("hdri") == PH.OFFLINE
    assert L.reachable().startswith("not reachable")
    n = len(ph.seen)
    _ph_items("hdri")                                          # not again at every draw
    assert len(ph.seen) == n


@needs_bpy
def test_pictures_only_for_the_tiles_drawn(ph):
    from fresing_render.blender import lib_polyhaven as L, libraries
    L.refresh("hdri", force=True, wait=True)
    n = len(ph.seen)
    sky = next(i for i in _ph_items("hdri") if i.name == "Test Sky 01")
    assert libraries.picture_of(sky) == ""                     # asked: fetched (in the background run: at once)
    assert ph.urls()[n:] == [PH.thumb_url("test_sky_01")]
    sky = next(i for i in _ph_items("hdri") if i.name == "Test Sky 01")
    assert os.path.isfile(libraries.picture_of(sky)) and len(ph.seen) == n + 1


@needs_bpy
def test_a_sky_downloads_at_the_resolution_picked_and_becomes_the_packed_background(ph):
    from fresing_render.blender import asset_use, lib_polyhaven as L, libraries, ops_asset_picker
    L.refresh("hdri", force=True, wait=True)
    bpy.ops.fresing.polyhaven_resolution(res="4k")
    sky = next(i for i in _ph_items("hdri") if i.name == "Test Sky 01")
    done = []
    assert libraries.download(sky, lambda p, e: done.append((p, e)))
    assert done and done[0][1] == "" and done[0][0].endswith("test_sky_01_4k.exr")
    assert any(u.endswith("/4k/test_sky_01_4k.exr") for u in ph.urls()) and ph.urls()[-1] == PH.thumb_url("test_sky_01")
    assert not any("/2k/" in u or "/1k/" in u for u in ph.urls())
    ops_asset_picker.SEEN.clear()
    sky = next(i for i in _ph_items("hdri") if i.name == "Test Sky 01")
    assert sky.on_pc and sky.file.endswith("test_sky_01_4k.exr")
    scene = bpy.context.scene
    asset_use.use(bpy.context, sky)
    img = next(i for i in bpy.data.images if i.filepath and "test_sky_01_4k" in i.filepath)
    st = LB.read_stamp(img)
    assert img.packed_file is not None and st["source"] == "polyhaven" and st["licence"] == "CC0-1.0"
    assert st["source_url"] == "https://polyhaven.com/a/test_sky_01" and scene.fresing.background == "HDRI"
    bpy.ops.fresing.polyhaven_resolution(res="2k")
    ops_asset_picker.SEEN.clear()
    assert not next(i for i in _ph_items("hdri") if i.name == "Test Sky 01").on_pc     # 2k is another file
    assert all(h.get("User-agent") == UA for _u, h in ph.seen)


@needs_bpy
def test_a_texture_becomes_a_material_a_group_gets_it_and_it_can_be_kept(ph, tmp_path):
    from fresing_render.blender import lib_polyhaven as L, libraries, ops_library_keep, ops_material_picker
    from fresing_render.blender import material_picker as MP
    L.refresh("material", force=True, wait=True)
    e = next(x for x in MP.library_entries() if x.name == "Test Planks 01")
    assert e.badge == "Poly Haven" and e.is_blend and not MP.library_item(e.key).on_pc
    g = bpy.context.scene.fresing.groups.add()
    g.name = "Deck"

    class Op:
        def report(self, kind, text):
            self.text = text
    assert ops_material_picker.use(Op(), bpy.context, e.key, "Deck") == {"FINISHED"}     # downloads, then uses
    assert g.mat_key == e.key and g.material == "blender_material"
    pm = bpy.context.scene.fresing.project_materials.get(e.key)
    mat = bpy.data.materials.get(pm.blend_mat)
    st = LB.read_stamp(mat)
    assert st["source"] == "polyhaven" and st["licence"] == "CC0-1.0" and st["pass_on"] == "yes"
    imgs = [n.image for n in mat.node_tree.nodes if n.type == "TEX_IMAGE"]
    assert len(imgs) == 4 and all(i.packed_file is not None for i in imgs)
    assert all(n.projection == "BOX" for n in mat.node_tree.nodes if n.type == "TEX_IMAGE")
    mp = next(n for n in mat.node_tree.nodes if n.type == "MAPPING")
    assert tuple(mp.inputs["Scale"].default_value) == pytest.approx((0.5, 0.5, 0.5))   # 2 m per picture
    assert mat["fr_texture"]["size_m"] == pytest.approx(2.0)
    # Keep… copies the material into Mine (the maps are inside material.blend)
    it = MP.library_item(e.key)
    it = next(i for i in _ph_items("material") if i.key == it.key)
    assert it.on_pc
    out = ops_library_keep.keep_item(it)
    here = os.path.dirname(out)
    assert sorted(os.listdir(here)) == ["asset.json", "material.blend", "material.json", "picture.png"]
    assert LB.read_sidecar(here)["source"] == "polyhaven"
    MP.refresh_own(force=True, wait=True)
    assert any(x.folder == here and x.ok for x in MP.own_entries())


@needs_bpy
def test_a_model_is_a_prop_at_its_size_with_its_pictures_packed_and_kept(ph):
    from fresing_render.blender import asset_use, lib_polyhaven as L, libraries, ops_asset_picker, ops_library_keep
    L.refresh("prop", force=True, wait=True)
    crate = _ph_items("prop")[0]
    done = []
    assert libraries.download(crate, lambda p, e: done.append((p, e)))
    assert done[0][1] == ""
    assert not any("evil" in u or "outside" in u for u in ph.urls())
    ops_asset_picker.SEEN.clear()
    crate = _ph_items("prop")[0]
    assert crate.on_pc
    text = asset_use.use(bpy.context, crate)
    assert "real size" in text or "own size" in text
    ob = bpy.context.view_layer.objects.active
    assert LB.read_stamp(ob)["source"] == "polyhaven"
    inner = ob.instance_collection.objects[0]
    img = inner.material_slots[0].material.node_tree.nodes["Image Texture"].image
    assert img.packed_file is not None                         # opens on a PC without the cache
    out = ops_library_keep.keep_item(crate)
    here = os.path.dirname(out)
    assert os.path.isfile(os.path.join(here, "textures", "test_crate_01_diff_1k.jpg"))
    assert not os.path.exists(os.path.join(here, ".fr_item.json"))
    assert LB.read_sidecar(here)["source"] == "polyhaven"


@needs_bpy
@pytest.mark.parametrize("style", ["polyhaven", "ambientcg", "plain"])
def test_a_texture_folder_of_ones_own_becomes_a_material_in_mine(ph, tmp_path, style):
    from fresing_render.blender import material_picker as MP, ops_texture_folder
    names = {"polyhaven": ("Oak planks 2m", ["oak_diff_2k.jpg", "oak_rough_2k.jpg", "oak_nor_gl_2k.png",
                                             "oak_disp_2k.png"]),
             "ambientcg": ("Tiles012_2K-JPG", ["Tiles012_2K-JPG_Color.jpg", "Tiles012_2K-JPG_Roughness.jpg",
                                               "Tiles012_2K-JPG_NormalGL.jpg", "Tiles012_2K-JPG_AmbientOcclusion.jpg",
                                               "Tiles012_2K-JPG_Metalness.jpg"]),
             "plain": ("brushed 50 cm", ["Brushed_BaseColor.PNG", "Brushed_Gloss.png", "brushed-height.png"])}
    folder_name, files = names[style]
    src = tmp_path / "Downloads" / folder_name
    for f in files:
        _png(src / f)
    (src / "readme.txt").write_text("x")
    n = len(ph.seen)
    bpy.ops.fresing.library_add_texture(directory=str(src), where="mine")
    MP.refresh_own(force=True, wait=True)
    e = next(x for x in MP.own_entries() if x.name == {"polyhaven": "Oak planks 2m", "ambientcg": "Tiles012",
                                                         "plain": "Brushed 50 cm"}[style])
    assert e.ok and e.is_blend and e.source == "mine"
    side = LB.read_sidecar(e.folder)
    assert side["source"] == "own" and side["licence"] == "own"
    g = bpy.context.scene.fresing.groups.add()
    g.name = "Panel " + style
    MP.apply(bpy.context, g, e)
    mat = bpy.data.materials.get(bpy.context.scene.fresing.project_materials.get(e.key).blend_mat)
    assert LB.read_stamp(mat)["source"] == "own"
    size = mat["fr_texture"]["size_m"]
    assert size == pytest.approx({"polyhaven": 2.0, "ambientcg": 1.0, "plain": 0.5}[style])
    imgs = [n.image for n in mat.node_tree.nodes if n.type == "TEX_IMAGE"]
    assert imgs and all(i.packed_file is not None for i in imgs)
    assert len(ph.seen) == n                                   # nothing asked of anyone


@needs_bpy
def test_a_folder_without_a_texture_is_refused_in_one_line(ph, tmp_path):
    from fresing_render.blender import ops_texture_folder
    src = tmp_path / "empty"
    src.mkdir()
    (src / "notes.txt").write_text("x")
    with pytest.raises(ValueError, match="No texture"):
        ops_texture_folder.add(str(src), 1.0)
    _png(src / "only_rough.png")
    with pytest.raises(ValueError, match="no colour"):
        ops_texture_folder.add(str(src), 1.0)


@needs_bpy
def test_the_window_draws_poly_haven_with_its_rows(ph):
    from fresing_render.blender import lib_polyhaven as L, ui_material_picker, ui_settings
    for kind in ("hdri", "material", "prop"):
        L.refresh(kind, force=True, wait=True)
    st = bpy.context.window_manager.fresing_matpick
    for tab, kind in (("PHOTOS", "hdri"), ("PROPS", "prop"), ("MATERIALS", "material")):
        st.tab = tab
        st.asset_picked = f"polyhaven:{kind}:" + {"hdri": "test_sky_01", "prop": "test_crate_01",
                                                  "material": "test_planks_01"}[kind]
        ui_material_picker.draw_window(ui_settings._Any(), bpy.context)
    st.asset_picked = ""
    st.tab = "MATERIALS"
