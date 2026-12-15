"""Task 0512: the travel check – before a web 3D page or a project copy leaves the PC, list the assets whose licence
does not allow passing them on (core/travel_check.py: the rules; blender/travel_check.py: the walk, Leave out / Grey
box / Export anyway, File > Save Copy…)."""

import os
import time

import pytest

from fresing_render.core import libraries as LB
from fresing_render.core import travel_check as T


def _it(name="Chair", kind="object", source="blendkit", licence="royalty_free", pass_on="unknown"):
    return T.Item(name=name, kind=kind, source=source, licence=licence, pass_on=pass_on)


# ------------------------------------------------------------------------------------------------ the rules


def test_a_licence_that_says_no_is_listed_everywhere():
    for target in T.TARGETS:
        res = T.check([_it(source="address", licence="Editorial", pass_on="no")], target)
        assert res.asks and "does not allow" in res.listed[0].why and "Editorial" in res.listed[0].why


@pytest.mark.parametrize("item", [_it(source="pack", licence="unknown"), _it(source="own", licence="own"),
                                  _it(source="company"), _it(source="address", licence="CC0-1.0"),
                                  _it(source="polyhaven", licence="CC0"), _it(source="address", pass_on="yes")])
def test_fresing_own_company_cc0_and_may_travel_are_fine(item):
    for target in T.TARGETS:
        res = T.check([item], target)
        assert not res.asks and not res.info


def test_blendkit_royalty_free_is_an_info_line_in_a_project_and_listed_in_a_page():
    res = T.check([_it()], "project")
    assert not res.asks and len(res.info) == 1 and "as part of the project" in res.info[0].why
    for target in ("page", "viewer"):
        res = T.check([_it(licence="Royalty Free")], target)
        assert res.asks and "until Blendkit agrees" in res.listed[0].why


def test_unknown_is_listed_for_a_page_and_a_viewer_only():
    item = _it(source="address", licence="unknown")
    assert not T.check([item], "project").asks
    for target in ("page", "viewer"):
        assert T.check([item], target).listed[0].why == "unknown – check its licence"
    assert T.check([_it(source="unknown", licence="")], "page").asks


def test_a_linked_file_is_an_info_line_in_a_project():
    res = T.check([_it(kind="library", source="address", pass_on="no")], "project")
    assert not res.asks and "not inside the copy" in res.info[0].why


def test_the_question_in_plain_words():
    res = T.check([_it("Chair"), _it("Table")], "page")
    assert T.question(res) == "These 2 Blendkit models may not be put in a public web 3D page"
    res = T.check([_it("Chair"), _it("Wood", kind="material", source="address", pass_on="no")], "project")
    assert T.question(res) == "This material may not be put in a project copy you send"
    res = T.check([_it("Chair"), _it("Wood", kind="material", source="address")], "viewer")
    assert T.question(res) == "These 2 items may not be put in a Viewer file"
    assert T.row_text(res.listed[0]).startswith("Chair (model, Blendkit) – Blendkit Royalty Free")
    assert T.question(T.Result("page")) == ""


def test_each_item_once_and_a_wrong_target_is_refused():
    assert len(T.check([_it(), _it()], "page").listed) == 1
    with pytest.raises(ValueError):
        T.check([], "e-mail")


def test_items_from_the_stamp_the_sidecar_and_a_library_listing(tmp_path):
    side = LB.sidecar("Pallet", "prop", "address", licence="Editorial", pass_on=False)
    it = T.item_of_sidecar("Pallet", "object", side)
    assert (it.source, it.licence, it.pass_on) == ("address", "Editorial", "no")
    it = T.item_of_stamp("Photo", "image", LB.stamp_value(LB.sidecar("Photo", "hdri", "own", licence="own")))
    assert it.source == "own" and not T.check([it], "page").asks
    cachedir = tmp_path / "cache"
    folder = LB.cache_dir("https://x.invalid/lib/", str(cachedir))
    LB.sample_listing(folder, assets=[{"name": "Crate", "id_type": "OBJECT", "file": "crate.blend", "kind": "prop",
                                       "pass_on": False, "licence": "Editorial"}],
                      files={"crate.blend": b"BLENDER"})
    path = os.path.join(folder, "crate.blend")
    assert T.cache_folder_of(path, str(cachedir)) == folder
    it = T.item_of_linked_file("crate.blend", path, str(cachedir))
    assert it.kind == "library" and it.pass_on == "no" and it.licence == "Editorial"
    other = tmp_path / "mine" / "own.blend"
    other.parent.mkdir()
    other.write_bytes(b"BLENDER")
    assert T.item_of_linked_file("own.blend", str(other), str(cachedir)) is None      # the user's own file
    bk = tmp_path / "proj" / "blendkit" / "chair.blend"
    bk.parent.mkdir(parents=True)
    bk.write_bytes(b"BLENDER")
    assert T.item_of_linked_file("chair.blend", str(bk), str(cachedir)).source == "blendkit"


# ------------------------------------------------------------------------------------------------ the Blender side

bpy = None
try:
    import bpy  # noqa: F811
except ImportError:
    pass


@pytest.fixture(scope="module")
def addon(tmp_path_factory):
    if bpy is None:
        pytest.skip("bpy not installed")
    import fresing_render
    d = tmp_path_factory.mktemp("travel")
    os.environ["FRESING_LIBRARIES_FILE"] = str(d / LB.FILE_NAME)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    yield
    fresing_render.unregister()
    os.environ.pop("FRESING_LIBRARIES_FILE", None)


def _cube(name, size=1.0, at=(0, 0, 0)):
    me = bpy.data.meshes.new(name)
    s = size / 2
    v = [(x, y, z) for x in (-s, s) for y in (-s, s) for z in (-s, s)]
    me.from_pydata(v, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    ob = bpy.data.objects.new(name, me)
    ob.location = at
    bpy.context.scene.collection.objects.link(ob)
    return ob


def _side(name, kind, source, licence, pass_on=None):
    return LB.sidecar(name, kind, source, licence=licence, pass_on=pass_on)


@pytest.fixture()
def scene(addon):
    from fresing_render.blender import travel_check
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    part = _cube("Machine part", 2.0)
    chair = _cube("Chair", 0.5, at=(3, 0, 0.25))
    LB.stamp(chair, _side("Chair", "prop", "blendkit", "royalty_free"))
    wood = bpy.data.materials.new("Wood")
    LB.stamp(wood, _side("Wood", "material", "address", "Editorial", pass_on=False))
    chair.data.materials.append(wood)
    part.data.materials.append(bpy.data.materials.new("Steel"))
    bpy.context.view_layer.update()
    yield sc, part, chair, wood, travel_check
    travel_check.LAST.clear()


def test_the_page_asks_and_the_project_only_for_what_says_no(scene):
    sc, part, chair, wood, tc = scene
    page = tc.check(sc, "page")
    assert {r.item.name for r in page.listed} == {"Chair", "Wood"}
    proj = tc.check(sc, "project")
    assert [r.item.name for r in proj.listed] == ["Wood"]
    assert [r.item.name for r in proj.info] == ["Chair"]            # Blendkit RF goes to a client as part of it
    LB.stamp(wood, _side("Wood", "material", "address", "CC0-1.0", pass_on=True))
    assert not tc.check(sc, "project").asks                       # an RF item alone: the project does not ask


def test_nothing_from_a_library_no_question_and_no_delay(addon):
    from fresing_render.blender import travel_check as tc
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for i in range(20000):
        bpy.data.objects.new(f"p{i}", None)
    t0 = time.perf_counter()
    res = tc.check(bpy.context.scene, "page")
    secs = time.perf_counter() - t0
    assert not res.asks and not res.info
    assert secs < 0.5, secs                                       # ~2–3 ms on the 4-core web machine


def test_a_hidden_or_unused_item_is_not_in_the_page(scene):
    sc, part, chair, wood, tc = scene
    chair.hide_set(True)
    assert {r.item.name for r in tc.check(sc, "page").listed} == {"Wood"}    # the hidden chair's look still has users
    chair.data.materials.clear()
    assert not tc.check(sc, "page").asks


def test_ask_in_a_background_run_goes_on(scene):
    sc, part, chair, wood, tc = scene

    class Op:
        travel = ""
    assert tc.ask(bpy.context, "page", Op()) is False                 # nobody to answer: exported as it is
    Op.travel = "leave"
    assert tc.ask(bpy.context, "page", Op()) is False                 # answered: go on


def test_the_page_export_asks_first_and_save_copy_does_not_for_a_blendkit_model(scene, monkeypatch):
    sc, part, chair, wood, tc = scene
    from fresing_render.blender import web3d
    LB.stamp(wood, _side("Wood", "material", "address", "CC0-1.0", pass_on=True))
    asked = []
    monkeypatch.setattr(tc, "_nobody_to_ask", lambda context: False)
    monkeypatch.setattr(tc, "_open_question", asked.append)
    monkeypatch.setattr(web3d, "can_export", lambda scene: "")
    from types import SimpleNamespace

    from fresing_render.blender import ops_web3d
    op = SimpleNamespace(travel="", asked=False, report=lambda *a: None)
    assert ops_web3d.FRESING_OT_web3d_export.invoke(op, bpy.context, None) == {"CANCELLED"} and asked == ["page"]
    assert [r.item.name for r in tc.LAST["page"].listed] == ["Chair"]

    class Op:
        travel = ""
    assert tc.ask(bpy.context, "project", Op()) is False and asked == ["page"]    # RF in a project: no question
    assert [r.item.name for r in tc.LAST["project"].info] == ["Chair"]


def test_leave_out_on_a_page_hides_for_the_moment_and_restores(scene):
    sc, part, chair, wood, tc = scene
    a = tc.apply(sc, "page", "leave")
    assert not chair.visible_get() and part.visible_get()
    assert chair.data.materials[0] != wood and chair.data.materials[0].name.startswith(tc.STAND_IN)
    assert "2 items left out" in a.text()
    a.restore()
    assert chair.visible_get() and chair.data.materials[0] == wood
    assert not any(m.name.startswith(tc.STAND_IN) for m in bpy.data.materials)


def test_grey_box_stands_where_the_model_stood(scene):
    sc, part, chair, wood, tc = scene
    n = len(bpy.data.objects)
    a = tc.apply(sc, "page", "grey")
    boxes = [ob for ob in sc.objects if ob.name.startswith(tc.STAND_IN)]
    assert len(boxes) == 1 and boxes[0].visible_get() and not chair.visible_get()
    lo = [min((boxes[0].matrix_world @ v.co)[i] for v in boxes[0].data.vertices) for i in range(3)]
    hi = [max((boxes[0].matrix_world @ v.co)[i] for v in boxes[0].data.vertices) for i in range(3)]
    assert lo == pytest.approx([2.75, -0.25, 0.0]) and hi == pytest.approx([3.25, 0.25, 0.5])
    a.restore()
    assert len(bpy.data.objects) == n and chair.visible_get()
    assert not any(d.name.startswith(tc.STAND_IN) for d in list(bpy.data.meshes) + list(bpy.data.materials))


def test_anyway_changes_nothing(scene):
    sc, part, chair, wood, tc = scene
    a = tc.apply(sc, "page", "anyway")
    assert chair.visible_get() and chair.data.materials[0] == wood and "anyway" in a.text()
    a.restore()


def test_a_listed_360_photo_leaves_the_page(scene):
    sc, part, chair, wood, tc = scene
    img = bpy.data.images.new("photo", 8, 4, float_buffer=True)
    LB.stamp(img, _side("photo", "hdri", "address", "unknown"))
    sc.world = w = bpy.data.worlds.new("World")
    w.use_nodes = True
    tex = w.node_tree.nodes.new("ShaderNodeTexEnvironment")
    tex.image = img
    from fresing_render.blender import web3d_env
    sc.fresing.web3d.env_mode = "NONE"
    assert "photo" not in {r.item.name for r in tc.check(sc, "page").listed}     # the page takes no photo
    sc.fresing.web3d.env_mode = "PROJECT"
    assert "photo" in {r.item.name for r in tc.check(sc, "page").listed}
    a = tc.apply(sc, "page", "leave")
    assert a.surroundings(web3d_env.choice(sc)) is None and tex.image != img
    a.restore()
    assert tex.image == img and a.surroundings({"x": 1}) is None
    assert tc.Applied().surroundings({"x": 1}) == {"x": 1}


def test_save_copy_leaves_the_item_out_of_the_copy_and_the_project_keeps_it(scene, tmp_path):
    sc, part, chair, wood, tc = scene
    LB.stamp(chair, _side("Chair", "prop", "address", "Editorial", pass_on=False))
    here = str(tmp_path / "project.blend")
    bpy.ops.wm.save_as_mainfile(filepath=here)
    for choice, name in (("leave", "copy leave.blend"), ("grey", "copy grey.blend"), ("anyway", "copy any.blend")):
        out = str(tmp_path / name)
        res = bpy.ops.fresing.save_copy("EXEC_DEFAULT", filepath=out, travel=choice)
        assert res == {"FINISHED"} and os.path.isfile(out)
        with bpy.data.libraries.load(out) as (src, _dst):
            objs, mats = set(src.objects), set(src.materials)
        if choice == "anyway":
            assert {"Chair", "Machine part"} <= objs and "Wood" in mats
        else:
            assert "Chair" not in objs and "Machine part" in objs and "Wood" not in mats
            assert any(o.startswith(tc.STAND_IN) for o in objs) == (choice == "grey")
        assert bpy.data.filepath == here
        assert chair.name in sc.objects and chair.data.materials[0] == wood and chair.data.name == "Chair"
    assert not any(d.name.startswith(tc.STAND_IN) for d in list(bpy.data.objects) + list(bpy.data.meshes))


def test_the_grey_picture_stand_in_is_grey_in_a_saved_copy(scene, tmp_path):
    """Task 0711 (0668 H 10): the stand-in picture was saved as a generated BLACK image."""
    sc, part, chair, wood, tc = scene
    a = tc.Applied()
    img = tc._stand_in(a, "image", None)
    img.use_fake_user = True
    out = str(tmp_path / "grey image.blend")
    bpy.ops.wm.save_as_mainfile(filepath=out, copy=True)
    a.restore()
    with bpy.data.libraries.load(out) as (src, dst):
        dst.images = [n for n in src.images if n.startswith(tc.STAND_IN)]
    got = [i for i in dst.images if i is not None]
    assert got and all(abs(c - 0.5) < 1e-3 for c in list(got[0].generated_color)[:3])
    for i in got:
        bpy.data.images.remove(i)


def test_save_copy_never_over_the_open_project(scene, tmp_path):
    here = str(tmp_path / "project.blend")
    bpy.ops.wm.save_as_mainfile(filepath=here)
    assert bpy.ops.fresing.save_copy("EXEC_DEFAULT", filepath=here) == {"CANCELLED"}


def test_the_hooks_are_in_place():
    root = os.path.join(os.path.dirname(__file__), "..", "fresing_render", "blender")
    with open(os.path.join(root, "ops_web3d.py"), encoding="utf-8") as fh:
        web = fh.read()
    assert 'travel_check.ask(context, "page", self)' in web and 'travel_check.apply(scene, "page"' in web
    assert "self._travel.restore()" in web
    with open(os.path.join(root, "quiet.py"), encoding="utf-8") as fh:
        assert '"fresing.save_copy", text="Save Copy..."' in fh.read()


def test_the_buttons_have_tooltips(addon):
    for op in (bpy.ops.fresing.travel_ask, bpy.ops.fresing.save_copy):
        assert len(op.get_rna_type().description) > 60
