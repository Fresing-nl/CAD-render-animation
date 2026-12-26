"""Task 0508: the asset picker – one window with tabs Materials · Environments · 360° photos · Props, the source hook,
Use per kind, the scale check, downloads, the last used and the panels' strips.

The plain rules first (core/asset_picker.py, core/libraries.py), then the Blender side on the bpy module. The real app
(the window on each tab, Use a prop at real size, a 360° photo, offline, the strip) is tools/ui_test_asset_picker.py."""

import hashlib
import io
import os
import urllib.error

import pytest

from fresing_render.core import asset_picker as AP
from fresing_render.core import libraries as LB


# ------------------------------------------------------------------------------------------------ the plain rules


def _item(key, source="pack", label="Fresing", **kw):
    kw.setdefault("kind", "prop")
    kw.setdefault("name", key)
    return AP.Item(key=key, source=source, source_label=label, **kw)


def test_search_and_sources_are_filtered_on_the_pc():
    items = [_item("a", name="Euro pallet", tags=("wood",)), _item("b", "mine", "Mine", name="Crate", on_pc=True),
             _item("c", "address", "Supplier", name="Pallet stack", library="Supplier", on_pc=False),
             _item("d", "department", "Assembly", name="Workbench")]
    assert [i.key for i in AP.filter_items(items, "pallet")] == ["a", "c"]
    assert [i.key for i in AP.filter_items(items, "PALLET wood")] == ["a"]
    assert [i.key for i in AP.filter_items(items, "", "address:Supplier")] == ["c"]
    assert [i.key for i in AP.filter_items(items, "", "department:Assembly")] == ["d"]
    assert [i.key for i in AP.filter_items(items, "", AP.ALL, on_pc_only=True)] == ["a", "b", "d"]
    assert [i.key for i in AP.filter_items(items, "supplier")] == ["c"]         # the source's name is searched too


def test_the_source_list_fresing_first_then_libraries_company_departments_mine():
    items = [_item("a"), _item("b", "mine", "Mine"), _item("c", "address", "Lib", library="Lib")]
    shown = [("pack", "Fresing"), ("address", ""), ("company", "Company"), ("department", "Department"),
             ("mine", "Mine")]
    rows = AP.source_rows(items, shown, libraries=["Lib", "Empty"], departments=["Assembly"])
    assert [r[0] for r in rows] == [AP.ALL, "pack", "address:Lib", "address:Empty", "company", "department:Assembly",
                                    "mine"]
    assert dict((r[0], r[2]) for r in rows) == {AP.ALL: 3, "pack": 1, "address:Lib": 1, "address:Empty": 0,
                                                "company": 0, "department:Assembly": 0, "mine": 1}


@pytest.mark.parametrize("text,badge", [("Fresing Assets Licence", "FAL"), ("FAL-1.0", "FAL"), ("CC0-1.0", "CC0"),
                                        ("Royalty free", "RF"), ("own", "own"), ("unknown", "?"), ("", "?"),
                                        ("CC-BY-4.0", "CC BY"), ("GPL-3.0-or-later (built into the app)", "GPL")])
def test_licence_badges(text, badge):
    assert LB.licence_badge(text) == badge


def test_may_travel_in_words():
    assert [LB.travel_text(v) for v in (True, "yes", False, "no", None, "unknown")] == \
        ["yes", "yes", "no", "no", "ask", "ask"]


def test_the_scale_check_names_a_wrong_unit_and_never_a_big_one_of_its_kind():
    assert LB.scale_check("Euro pallet", (), (1.2, 0.8, 0.14)) == (1.0, "")
    assert LB.scale_check("Big pallet", (), (2.4, 1.2, 0.3)) == (1.0, "")                # within the slack
    f, text = LB.scale_check("Sample pallet", (), (120.0, 80.0, 14.4))                  # drawn in cm
    assert f == 100.0 and text == "This looks 100 × too big for a pallet – make it 1:1?"
    f, text = LB.scale_check("Crate", ("pallet",), (1200, 800, 144))                     # mm, the tag wins
    assert f == 1000.0 and "1000 × too big for a pallet" in text
    f, text = LB.scale_check("Office chair", (), (0.0009, 0.0006, 0.001))
    assert f == 0.001 and text == "This looks 1000 × too small for a chair – make it 1:1?"
    assert LB.scale_check("Gizmo", (), (300, 300, 300)) == (1.0, "")                  # nothing known: nothing said
    assert LB.scale_check("Pallets", (), None) == (1.0, "")
    f, _t = LB.scale_check("Person", (), (0.5, 0.3, 69.0))                              # inches
    assert f == pytest.approx(39.37)


def test_last_used_per_kind_kept_in_the_users_file(tmp_path):
    data = LB.empty()
    for i in range(14):
        data = LB.note_used(data, "prop", f"k{i}")
    data = LB.note_used(data, "prop", "k5")
    assert LB.last_used(data, "prop")[:3] == ["k5", "k13", "k12"] and len(LB.last_used(data, "prop")) == LB.LAST_USED
    assert LB.last_used(data, "hdri") == []
    path = str(tmp_path / LB.FILE_NAME)
    LB.write(path, data)
    back = LB.read(path)
    assert back["last_used"]["prop"] == data["last_used"]["prop"]
    (tmp_path / "x.json").write_text('{"last_used": {"prop": [1, "a", null], "x": "y"}, "libraries": []}')
    assert LB.read(str(tmp_path / "x.json"))["last_used"] == {"prop": ["a"]}


def test_the_strip_built_ins_first_then_the_last_used_still_there():
    b = [_item(f"b{i}") for i in range(7)]
    used = [_item("u1", "mine"), _item("u2", "mine")]
    by = {i.key: i for i in b + used}
    got = AP.strip(b, ["gone", "u2", "b0", "u1", "u3"], by)
    assert [i.key for i in got] == ["b0", "b1", "b2", "u2", "u1"]
    assert [i.key for i in AP.strip(b, [], by)] == ["b0", "b1", "b2", "b3", "b4"]
    assert [i.key for i in AP.strip([], ["u1"], by, n_builtin=0)] == ["u1"]


class _Resp(io.BytesIO):
    def __init__(self, body):
        super().__init__(body)
        self.headers = {"Content-Length": str(len(body))}


def test_fetch_checks_size_and_hash_and_never_leaves_half_a_file(tmp_path):
    body = b"BLEND" * 5000
    sha = "SHA256:" + hashlib.sha256(body).hexdigest().upper()
    dest = str(tmp_path / "lib" / "prop.blend")
    seen = []
    out = LB.fetch("https://x/prop.blend", dest, len(body), sha, "0.2.390", opener=lambda r, timeout=0: _Resp(body),
                   progress=lambda n, t: seen.append((n, t)))
    assert out == dest and open(dest, "rb").read() == body and seen[-1] == (len(body), len(body))
    for size, digest, why in ((len(body) + 1, sha, "stopped early"), (len(body), "SHA256:00ff", "differs"),
                              (10, sha, "more than")):
        d2 = str(tmp_path / f"bad{size}{digest[-2:]}.blend")
        with pytest.raises(OSError, match=why):
            LB.fetch("https://x/", d2, size, digest, "v", opener=lambda r, timeout=0: _Resp(body))
        assert not os.path.exists(d2)
    with pytest.raises(OSError, match="stopped"):
        LB.fetch("https://x/", str(tmp_path / "c.blend"), 0, "", "v", opener=lambda r, timeout=0: _Resp(body),
                 cancel=lambda: True)

    def refuse(req, timeout=0):
        raise urllib.error.HTTPError(req.full_url, 404, "nope", {}, None)
    with pytest.raises(OSError, match="error \\(404\\)"):
        LB.fetch("https://x/", str(tmp_path / "d.blend"), 0, "", "v", opener=refuse)
    assert not [n for n in os.listdir(tmp_path) if n.endswith(".part")]


def test_an_item_of_a_library_by_address(tmp_path):
    folder = str(tmp_path / "cache")
    LB.sample_listing(folder, files={"prop_pallet.blend": b"x" * 1000})
    lst = LB.listing(folder)
    have = LB.on_pc(folder, lst)
    lib = {"name": "Supplier", "url": "https://s.example/lib/"}
    items = [AP.from_asset(a, lib, folder, have, LB.kind_of(a)) for a in lst.assets]
    pallet, paint = items
    assert pallet.key == "address:https://s.example/lib/#Sample pallet" and pallet.on_pc and pallet.kind == "prop"
    assert pallet.url == "https://s.example/lib/prop_pallet.blend" and pallet.size_m == (1.2, 0.8, 0.144)
    assert pallet.badge == "CC0" and pallet.may_travel == "yes" and pallet.sidecar["source"] == "address"
    assert not paint.on_pc and paint.kind == "material" and paint.may_travel == "ask"
    assert AP.on_pc_text(paint) == "no – downloads on Use (1000 bytes)"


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
    d = tmp_path_factory.mktemp("picker")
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
    from fresing_render.blender import asset_sources, asset_use, libraries, locations, ops_asset_picker, prefs
    from fresing_render.core import locations as L
    monkeypatch.setenv(locations.ENV, str(tmp_path / "config" / L.STATE_FILE))
    monkeypatch.setattr(locations, "documents", lambda: str(tmp_path / "Docs"))
    monkeypatch.setenv(libraries.ENV, str(tmp_path / "config" / LB.FILE_NAME))
    prefs.get().library_path = ""
    locations.forget()
    locations.load()
    asset_sources.forget()
    ops_asset_picker.SEEN.clear()
    asset_use.LAST["scale"] = None
    scene = bpy.context.scene
    for ob in list(scene.objects):
        bpy.data.objects.remove(ob)
    yield scene
    for lb in list(bpy.context.preferences.filepaths.asset_libraries):
        bpy.ops.preferences.asset_library_remove(index=list(bpy.context.preferences.filepaths.asset_libraries)
                                                 .index(lb))
    locations.forget()
    asset_sources.forget()


def _blend(path, name="Crate", size=(1.2, 0.8, 0.144), kind="objects"):
    """A small .blend holding one box object (``kind`` "collections": in a collection of its own)."""
    me = bpy.data.meshes.new(name)
    x, y, z = size
    me.from_pydata([(0, 0, 0), (x, 0, 0), (x, y, 0), (0, y, 0), (0, 0, z), (x, 0, z), (x, y, z), (0, y, z)], [],
                   [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    ob = bpy.data.objects.new(name, me)
    ids = {ob}
    if kind == "collections":
        col = bpy.data.collections.new(name)
        col.objects.link(ob)
        ids = {col}
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.data.libraries.write(str(path), ids, path_remap="NONE")
    if kind == "collections":
        bpy.data.collections.remove(col)
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    return str(path)


def _exr(path):
    img = bpy.data.images.new("t", 8, 4, float_buffer=True)
    img.filepath_raw = str(path)
    img.file_format = "OPEN_EXR"
    img.save()
    bpy.data.images.remove(img)


def _mine(tmp_path, kind):
    return os.path.join(str(tmp_path / "Docs"), "Fresing Render", "Library", kind)


def _items(kind):
    from fresing_render.blender import asset_sources, libraries
    asset_sources.refresh_local(force=True, wait=True)
    return libraries.items(kind)


@needs_bpy
def test_fresing_is_first_and_a_user_without_libraries_sees_only_the_built_ins(app):
    from fresing_render.blender import libraries
    from fresing_render.core import surroundings as env
    envs = _items("environment")
    assert [i.code for i in envs] == list(env.BUILT) and all(i.source == "pack" and i.on_pc for i in envs)
    props = _items("prop")
    assert [i.code for i in props] == list(env.PROPS) and props[0].source_label == "Fresing"
    assert [k for k, _l in libraries.picker_sources()][0] == "pack"
    assert {"pack", "address", "company", "department", "mine"} <= {k for k, _l in libraries.picker_sources()}


@needs_bpy
def test_use_a_prop_from_mine_at_its_real_size_stamped_and_last_used(app, tmp_path):
    from fresing_render.blender import asset_use, libraries, surroundings, ui_asset_picker
    path = _blend(os.path.join(_mine(tmp_path, "Props"), "Crate", "crate.blend"), "Crate", (1.2, 0.8, 0.5))
    LB.write_sidecar(os.path.dirname(path), LB.sidecar("Crate", "prop", "own", licence="own", pass_on=True))
    it = next(i for i in _items("prop") if i.source == "mine")
    assert it.name == "Crate" and it.badge == "own" and it.may_travel == "yes" and it.file == path
    text = asset_use.use(bpy.context, it)
    assert "Added Crate" in text and asset_use.LAST["scale"] is None
    ob = next(o for o in surroundings.props(app) if o.get("fr_prop") == asset_use.LIB_PROP)
    assert ob.instance_type == "COLLECTION" and tuple(ob.scale) == (1.0, 1.0, 1.0)
    size = ob.instance_collection["fr_size"]
    assert [round(v, 3) for v in size] == [1.2, 0.8, 0.5]
    assert LB.read_stamp(ob)["source"] == "own" and LB.read_stamp(ob.instance_collection.objects[0])["licence"] == "own"
    assert libraries.state()["last_used"]["prop"] == [it.key]
    n_coll = len(bpy.data.collections)
    asset_use.use(bpy.context, it)                                  # the same again: the collection is shared
    assert len(bpy.data.collections) == n_coll
    ui_asset_picker.forget_used()
    assert [i.key for i in ui_asset_picker.strip_items("prop")] == [it.key]


@needs_bpy
def test_a_prop_drawn_in_millimetres_is_named_and_made_1_1_only_on_the_click(app, tmp_path):
    from fresing_render.blender import asset_use
    path = _blend(os.path.join(_mine(tmp_path, "Props"), "Pallet mm", "pallet.blend"), "Pallet", (1200, 800, 144))
    it = next(i for i in _items("prop") if i.file == path)
    text = asset_use.use(bpy.context, it)
    sc = asset_use.LAST["scale"]
    assert sc["factor"] == 1000.0 and "1000 × too big for a pallet" in text
    ob = app.objects[sc["object"]]
    assert tuple(ob.scale) == (1.0, 1.0, 1.0)                       # never scaled by itself
    assert asset_use.make_true_size(app, sc["object"], sc["factor"])
    assert ob.scale[0] == pytest.approx(0.001) and asset_use.LAST["scale"] is None


@needs_bpy
def test_an_environment_stands_under_the_machine_and_a_second_replaces_it(app, tmp_path):
    from fresing_render.blender import asset_use
    a = _blend(os.path.join(_mine(tmp_path, "Environments"), "Yard", "yard.blend"), "Yard", (20, 20, 0.1),
               "collections")
    b = _blend(os.path.join(_mine(tmp_path, "Environments"), "Hall", "hall.blend"), "Hall", (30, 20, 8),
               "collections")
    app.fresing.background = "FACTORY"
    items = {i.file: i for i in _items("environment") if i.source == "mine"}
    assert items[a].name == "Yard / yard" and items[a].badge == "?" and items[a].may_travel == "ask"   # a plain file
    asset_use.use(bpy.context, items[a])
    assert app.fresing.background == "SKY"                          # the built hall goes
    holder = bpy.data.collections[asset_use.ENV_COLLECTION]
    obs = [o for o in holder.objects if o.get(asset_use.KEY)]
    assert len(obs) == 1 and obs[0].instance_collection.name.startswith("Yard")
    assert LB.read_stamp(obs[0])["source"] == "mine" and LB.read_stamp(obs[0])["licence"] == "unknown"
    asset_use.use(bpy.context, items[b])
    obs = [o for o in holder.objects if o.get(asset_use.KEY)]
    assert len(obs) == 1 and obs[0].instance_collection.name.startswith("Hall")
    assert not any(c.name.startswith("Yard") for c in bpy.data.collections)     # nothing left behind


@needs_bpy
def test_a_360_photo_is_packed_once_and_stamped(app, tmp_path):
    from fresing_render.blender import asset_use
    path = os.path.join(_mine(tmp_path, "HDRI"), "Yard photo", "yard.exr")
    os.makedirs(os.path.dirname(path))
    _exr(path)
    LB.write_sidecar(os.path.dirname(path), LB.sidecar("Yard photo", "hdri", "own", licence="own", pass_on=True))
    it = next(i for i in _items("hdri") if i.source == "mine")
    asset_use.use(bpy.context, it)
    s = app.fresing
    assert s.background == "HDRI" and s.hdri_path == path
    imgs = [i for i in bpy.data.images if bpy.path.abspath(i.filepath) == path]
    assert len(imgs) == 1 and imgs[0].packed_file is not None and LB.read_stamp(imgs[0])["source"] == "own"
    asset_use.use(bpy.context, it)
    assert len([i for i in bpy.data.images if bpy.path.abspath(i.filepath) == path]) == 1


@needs_bpy
def test_a_library_item_downloads_then_uses_and_offline_it_is_refused(app, tmp_path, monkeypatch):
    from fresing_render.blender import asset_sources, asset_use, libraries, ops_asset_picker
    src = tmp_path / "server"
    body_path = _blend(src / "prop_pallet.blend", "Sample pallet", (1.2, 0.8, 0.144))
    body = open(body_path, "rb").read()
    url = src.as_uri() + "/"
    LB.sample_listing(str(src), name="Supplier", files={"prop_pallet.blend": body})
    libraries.add("Supplier", "https://supplier.example/lib/")
    lib = libraries.state()["libraries"][0]
    folder = libraries.folder_of(lib)
    LB.sample_listing(folder, name="Supplier")                     # the listing in Blender's cache, no download yet
    try:
        it = next(i for i in _items("prop") if i.source == "address")
        assert not it.on_pc and it.library == "Supplier"
        it.url = url + "prop_pallet.blend"                          # the library's file from this PC (no network)
        it.size_bytes, it.sha256 = len(body), "SHA256:" + hashlib.sha256(body).hexdigest()
        monkeypatch.setattr(asset_sources, "online", lambda: False)
        with pytest.raises(OSError, match="offline"):
            asset_sources.address_download(it, None, None)
        monkeypatch.setattr(asset_sources, "online", lambda: True)
        done = []
        assert libraries.download(it, lambda p, e: done.append((p, e)))
        assert done == [(it.file, "")] and open(it.file, "rb").read() == body
        LB.sample_listing(folder, name="Supplier", files={"prop_pallet.blend": body})
        libraries._CACHE.clear()
        ops_asset_picker.SEEN.clear()
        got = next(i for i in _items("prop") if i.source == "address")
        assert got.on_pc
        asset_use.use(bpy.context, got)
        ob = bpy.context.view_layer.objects.active
        assert LB.read_stamp(ob)["source"] == "address" and LB.read_stamp(ob)["licence"] == "CC0-1.0"
    finally:
        libraries.remove("Supplier")
        import shutil
        shutil.rmtree(folder, ignore_errors=True)


@needs_bpy
def test_the_window_draws_every_tab_with_many_items(app, tmp_path):
    import time
    from fresing_render.blender import ui_material_picker, ui_settings
    for i in range(200):
        d = os.path.join(_mine(tmp_path, "Props"), f"Item {i:03d}")
        os.makedirs(d)
        open(os.path.join(d, "x.blend"), "wb").write(b"BLENDER")
    st = bpy.context.window_manager.fresing_matpick
    assert len(_items("prop")) >= 200
    for tab in ("MATERIALS", "ENVIRONMENTS", "PHOTOS", "PROPS"):
        st.tab = tab
        t0 = time.perf_counter()
        ui_material_picker.draw_window(ui_settings._Any(), bpy.context)
        assert time.perf_counter() - t0 < 2.0
    st.asset_search = "item 01"
    st.tab = "PROPS"
    from fresing_render.blender import ui_asset_picker
    assert len(ui_asset_picker.visible(bpy.context, st)) == len([i for i in range(200) if "01" in f"{i:03d}"])
    st.asset_search = ""
    st.tab = "MATERIALS"


@needs_bpy
def test_the_strips_draw(app):
    from fresing_render.blender import ui_asset_picker, ui_settings
    names = [i.code for i in ui_asset_picker.strip_items("environment")]
    assert names[:3] == ["FACTORY", "SEA", "QUAY"] and len(names) == 5
    for kind in ("environment", "prop"):
        ui_asset_picker.draw_strip(ui_settings._Any(), bpy.context, kind)


@needs_bpy
def test_a_library_material_is_in_the_materials_tab_and_a_group_gets_it_stamped(app, tmp_path):
    from fresing_render.blender import libraries
    from fresing_render.blender import material_picker as MP
    from fresing_render.blender import ops_material_picker
    mat = bpy.data.materials.new("Sample paint")
    blend = str(tmp_path / "material_paint.blend")
    bpy.data.libraries.write(blend, {mat}, path_remap="NONE")
    bpy.data.materials.remove(mat)
    body = open(blend, "rb").read()
    libraries.add("Supplier", "https://supplier.example/lib/")
    lib = libraries.state()["libraries"][0]
    folder = libraries.folder_of(lib)
    LB.sample_listing(folder, name="Supplier")                     # listed, not on this PC
    try:
        libraries._CACHE.clear()
        e = next(x for x in MP.library_entries() if x.name == "Sample paint")
        it = MP.library_item(e.key)
        assert e.ok and e.source == "library" and e.badge == "Supplier" and not it.on_pc and e.is_blend
        assert e.key in {x.key for x in MP.all_entries(app)}
        g = app.fresing.groups.add()
        g.name = "Covers"

        class Op:
            def report(self, kind, text):
                self.text = text
        op = Op()
        import fresing_render.blender.asset_sources as S
        was = S.online
        S.online = lambda: False
        try:
            assert ops_material_picker.use(op, bpy.context, e.key, "Covers") == {"CANCELLED"}
            assert "offline" in op.text and g.mat_key == ""
        finally:
            S.online = was
        LB.sample_listing(folder, name="Supplier", files={"material_paint.blend": body})   # now on this PC
        libraries._CACHE.clear()
        MP.library_entries()
        assert ops_material_picker.use(op, bpy.context, e.key, "Covers") == {"FINISHED"}
        assert g.mat_key == e.key and g.material == "blender_material"
        pm = app.fresing.project_materials.get(e.key)
        got = bpy.data.materials.get(pm.blend_mat)
        assert got is not None and LB.read_stamp(got)["source"] == "address"
        assert LB.read_stamp(got)["licence"] == "CC0-1.0"
    finally:
        libraries.remove("Supplier")
        import shutil
        shutil.rmtree(folder, ignore_errors=True)


# ------------------------------------------------------------------------- the owner's OK round: names and pictures


def test_a_strip_name_fits_two_lines_and_a_built_in_has_its_short_name():
    hall = _item("fresing:environment:FACTORY", kind="environment", name="Clean factory hall", code="FACTORY")
    assert AP.strip_label(hall, 8) == ("Factory", "")
    photo = _item("mine:x", "mine", "Mine", kind="hdri", name="Yard photo")
    assert AP.strip_label(photo, 8) == ("Yard", "photo")
    long = _item("mine:y", "mine", "Mine", kind="hdri", name="A very long photo name here")
    for n in (5, 6, 8, 12):
        a, b = AP.strip_label(long, n)
        assert len(a) <= n and len(b) <= n, (n, a, b)
    word = _item("mine:z", "mine", "Mine", kind="prop", name="Supercalifragilistic")
    assert AP.strip_label(word, 8) == ("Superca…", "")
    from fresing_render.core import surroundings as S
    for code in list(S.BUILT) + list(S.PROPS):          # every built-in's short name fits a narrow cell whole
        it = _item(f"fresing:x:{code}", kind="prop", name="x", code=code)
        a, b = AP.strip_label(it, 9)
        assert "…" not in a + b, code


def test_the_strip_takes_as_many_cells_as_the_panel_holds():
    from fresing_render.blender import ui_asset_picker as UA
    assert UA.strip_shape(290, 1.0)[0] == 4                       # the default side panel: 3 pictures + More…
    assert UA.strip_shape(400, 1.0)[0] == 6
    assert UA.strip_shape(290, 2.0)[0] == 2
    for w in (200, 290, 400, 600):
        n, chars = UA.strip_shape(w, 1.0)
        assert chars * UA.CHAR_PX + 12 <= w / n + 1e-9


def test_every_code_look_of_the_pictures_has_its_colour():
    from fresing_render.core import asset_pictures as APic
    from fresing_render.core import surroundings as S
    mats = set()
    for k in S.BUILT:
        if k != "SEA":
            for r in APic.ENV_ROLES:
                mats |= {sh.mat for sh in S.build(k, APic.MACHINE, "DETAILED").parts.get(r, [])}
    for k in S.PROPS:
        mats |= {sh.mat for sh in S.prop_shapes(k)}
    assert not [m for m in mats if not APic.known(m)]


def test_a_big_layout_is_drawn_round_the_machine_only():
    import numpy as np
    from fresing_render.core import asset_pictures as APic
    V = np.array([[-45, -40, 0], [45, -40, 0], [45, 8, 0], [-45, 8, 0], [100, 100, 0], [101, 100, 0], [100, 101, 0]],
                 float)
    T = np.array([[0, 1, 2], [0, 2, 3], [4, 5, 6]])
    V2, T2 = APic.clamp(V, T, "QUAY")
    assert len(T2) == 2                                            # the quay's floor stays, the far piece goes
    x0, x1, y0, y1, _ = APic.WINDOW["QUAY"]
    assert V2[:, 0].min() >= x0 and V2[:, 0].max() <= x1 and V2[:, 1].min() >= y0 and V2[:, 1].max() <= y1


@needs_bpy
def test_fresing_s_own_pictures_are_made_once_cached_per_pc_and_never_in_the_project(addon, tmp_path):
    import numpy as np
    from fresing_render.blender import asset_pictures as A
    from fresing_render.core import asset_pictures as APic
    A.FOLDER_OVERRIDE[:] = [str(tmp_path / "cache")]
    A.forget()
    counts = (len(bpy.data.objects), len(bpy.data.meshes), len(bpy.data.materials), len(bpy.data.images))
    try:
        for kind, code in (("prop", "PALLET"), ("environment", "FACTORY"), ("environment", "SEA")):
            assert A.image(kind, code) is None                    # queued, never made in the drawing
            img = A.image(kind, code, wait=True)
            assert img.shape == (APic.SIZE, APic.SIZE, 4)
            alpha = img[..., 3]
            assert 0.05 < float((alpha > 0.5).mean()) < 0.95, (kind, code)      # a shape, with room round it
            assert float(img[..., :3][alpha > 0.5].std()) > 0.02, (kind, code)  # shaded, not one flat colour
            assert (tmp_path / "cache" / f"v{APic.VERSION}" / APic.file_name(APic.key(kind, code))).is_file()
        assert (len(bpy.data.objects), len(bpy.data.meshes), len(bpy.data.materials),
                len(bpy.data.images)) == counts
        before = A.image("prop", "PALLET")
        A.forget(memory_only=True)
        again = A.image("prop", "PALLET")                          # read back from the PC's cache at once
        assert again is not None and np.abs(again - before).max() < 1.0 / 255 + 1e-6
        A.FOLDER_OVERRIDE[:] = [None]                              # a cache folder that cannot be written
        A.forget()
        assert A.image("prop", "IBC", wait=True) is not None
    finally:
        A.FOLDER_OVERRIDE[:] = []
        A.forget()


@needs_bpy
def test_the_window_shows_the_built_ins_pictures(app, tmp_path):
    from fresing_render.blender import asset_pictures as A
    from fresing_render.blender import ui_asset_picker as UA
    A.FOLDER_OVERRIDE[:] = [str(tmp_path / "cache")]
    A.forget()
    try:
        pallet = next(i for i in UA.all_items("prop") if i.code == "PALLET")
        assert not pallet.picture
        assert UA.picture_icon(pallet) == UA.builtin_icon(pallet.icon)      # Blender's icon while it is made
        A.work_all()
        assert A.ready("prop", "PALLET")
    finally:
        A.FOLDER_OVERRIDE[:] = []
        A.forget()
