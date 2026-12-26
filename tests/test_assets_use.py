"""Task 0359: "Use the new Fresing looks" in Blender (``blender/ops_assets.py``, ``blender/assets_looks.py``).

Blender as a Python module with the app registered and 0354's made-up test pack (1.0.0 and 1.1.0, written at test
time). A **code project** (made with no pack) holds a group with a marine look ("Hull"), a plain group ("Deck"), the
Product studio light and a camera. A **pack project** holds a group whose look is the pack's paint_satin with the group's
own orange on the group node (0344's proof). The two Draft pictures come from a background Blender on a copy.
"""

from __future__ import annotations

import os
import time

import pytest

bpy = pytest.importorskip("bpy")
import fresing_render  # noqa: E402
from fresing_render.blender import assets, backups, materials, ops_assets, world  # noqa: E402
from fresing_render.core import assets_keep as K  # noqa: E402
from fresing_render.core import assets_pack as ap  # noqa: E402
from fresing_render.core import assets_use as use  # noqa: E402
from fresing_render.core import backups as backups_core  # noqa: E402
from fresing_render.pccheck import assets_test_pack as tp  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CRANE = os.path.join(ROOT, "tests", "data", "test_crane_a.step")
CRANE_B = os.path.join(ROOT, "tests", "data", "test_crane_b.step")     # its next revision
ORANGE = (0.9, 0.55, 0.05, 1.0)


@pytest.fixture(scope="module", autouse=True)
def addon():
    import addon_utils
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture(scope="module")
def packs(tmp_path_factory):
    base = tmp_path_factory.mktemp("packs")
    out = {}
    for v in tp.VERSIONS:
        out[v] = str(base / v / ap.FOLDER)
        tp.make(out[v], v)
    out["none"] = str(base / "none")
    os.makedirs(out["none"])
    return out


@pytest.fixture()
def env(monkeypatch, tmp_path):
    docs = tmp_path / "Documents"
    docs.mkdir()
    monkeypatch.setattr(backups, "documents", lambda: str(docs))
    monkeypatch.setattr(backups, "state_path", lambda: str(tmp_path / "config" / backups_core.STATE_FILE))
    monkeypatch.setitem(assets.SWITCH, "read", None)
    monkeypatch.setitem(assets.STATE, "notes", [])
    monkeypatch.setitem(assets.STATE, "log", [])

    def use_pack(folder):
        monkeypatch.setenv(ap.ENV, folder)
        assets.forget()
        return assets.registry()
    yield use_pack
    ops_assets.pictures_clear()
    assets.forget()


def _part(sc, name, mat, x):
    me = bpy.data.meshes.new(name)
    v = [(x - 0.4, -0.4, 0), (x + 0.4, -0.4, 0), (x + 0.4, 0.4, 0), (x - 0.4, 0.4, 0), (x, 0, 0.8)]
    me.from_pydata(v, [], [(0, 1, 2, 3), (0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)])
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    return ob


def _camera(sc):
    from mathutils import Vector
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    cam.location = Vector((0.6, -3.0, 1.8))
    cam.rotation_euler = (Vector((0.6, 0, 0.3)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = 1920, 1080


def code_project(env, packs, path):
    """Made with no pack on the PC: its source is code."""
    env(packs["none"])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    s = sc.fresing
    for i, (name, mid, col) in enumerate((("Hull", "paint_marine_growth", "RAL 3000"),
                                          ("Deck", "paint_satin", "RAL 7035"))):
        g = s.groups.add()
        g.name, g.material, g.color, g.wear, g.rust = name, mid, col, 0.25, 0.4
        _part(sc, name, materials.group_material(g), 1.0 * i)
    s.lighting = "PRODUCT"
    world.apply(sc, s)
    _camera(sc)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=path)
    assert assets.source(sc) == "code"
    return sc


def pack_project(env, packs, path):
    env(packs["1.0.0"])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    grp = assets.get(sc, "material:paint_satin").datablock
    mat = bpy.data.materials.new("FR group A")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    node = nt.nodes.new("ShaderNodeGroup")
    node.node_tree, node.name = grp, "FR look"
    node.inputs["Colour"].default_value = ORANGE
    for a, b in (("Colour", "Base Color"), ("Roughness", "Roughness")):
        nt.links.new(node.outputs[a], bsdf.inputs[b])
    mat["fr_wear"] = 0.3
    materials.set_look_src(mat, "1.0.0")
    _part(sc, "A", mat, 0)
    cast = assets.get(sc, "material:cast_iron").datablock
    m2 = bpy.data.materials.new("FR group B")
    m2.use_nodes = True
    n2 = m2.node_tree.nodes.new("ShaderNodeGroup")
    n2.node_tree = cast
    _part(sc, "B", m2, 1.0)
    _camera(sc)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=path)
    assert (assets.source(sc), assets.version(sc)) == ("pack", "1.0.0")
    return sc


def fingerprint():
    """What a look change would touch: every material's nodes and the node groups / images they hold, every stamp, the
    world's pictures, the scenes' source – and the file's dirty mark."""
    out = {"dirty": bpy.data.is_dirty}
    for c in ("materials", "node_groups", "images", "worlds", "objects", "meshes", "collections"):
        out[c] = sorted((i.name, repr(assets.stamp_of(i)), i.users) for i in getattr(bpy.data, c))
    for m in bpy.data.materials:
        nt = m.node_tree
        out["mat " + m.name] = sorted((n.name, n.bl_idname, getattr(getattr(n, "node_tree", None), "name", ""),
                                       getattr(getattr(n, "image", None), "name", "")) for n in (nt.nodes if nt else ()))
        out["src " + m.name] = materials.look_src_of(m)
    for sc in bpy.data.scenes:
        out["scene " + sc.name] = (sc.fresing.assets_source, sc.fresing.assets_version, sc.world.name if sc.world else "")
    return out


def _hull():
    return bpy.data.materials[materials.material_name("Hull")]


def _uses(mat, name):
    return any(getattr(getattr(n, "node_tree", None), "name", "") == name for n in mat.node_tree.nodes)


def _world_images(sc):
    return sorted(n.image.name for n in sc.world.node_tree.nodes if getattr(n, "image", None) is not None)


# ---------------------------------------------------------------------------
# a project made with the code looks
# ---------------------------------------------------------------------------

def test_a_code_project_lists_groups_and_world_and_ok_changes_them_keeping_each_groups_settings(packs, env, tmp_path):
    sc = code_project(env, packs, str(tmp_path / "p" / "code.blend"))
    reg = env(packs["1.0.0"])
    assert ops_assets.why_not(bpy.context) == ""
    assert ops_assets.offered(sc) == use.HINT
    rows = use.rows(ops_assets.changes(sc))
    # task 0360: the plain paint_satin group ("Deck") takes the pack's look too
    assert [r.text for r in rows] == ["Groups (2): Hull, Deck", "World (1): Light product studio"], rows
    hull = _hull()
    keep = {k: hull.get(k) for k in ("fr_material", "fr_color", "fr_wear", "fr_rust", "fr_adjust")}
    g = sc.fresing.groups["Hull"]
    group_before = (g.material, g.color, round(g.wear, 4), round(g.rust, 4))
    deck = bpy.data.materials[materials.material_name("Deck")]
    deck_keep = {k: deck.get(k) for k in ("fr_material", "fr_color", "fr_wear", "fr_rust", "fr_adjust")}
    assert not _uses(deck, "FRP paint_satin") and "fr_look_src" not in deck
    assert "UNDO" in ops_assets.FRESING_OT_assets_use_new.bl_options          # OK is one undo step
    bpy.ops.ed.undo_push(message="before")
    assert bpy.ops.fresing.assets_use_new("EXEC_DEFAULT") == {"FINISHED"}
    assert ops_assets.LAST["done"] == 3 and os.path.isfile(ops_assets.LAST["backup"]), ops_assets.LAST
    assert _uses(_hull(), "FRP paint_marine_growth")
    assert {k: _hull().get(k) for k in keep} == keep                          # the group's own settings
    g = sc.fresing.groups["Hull"]
    assert (g.material, g.color, round(g.wear, 4), round(g.rust, 4)) == group_before
    deck = bpy.data.materials[materials.material_name("Deck")]
    assert _uses(deck, "FRP paint_satin") and deck["fr_look_src"] == "pack:" + reg.version         # task 0360
    assert {k: deck.get(k) for k in deck_keep} == deck_keep                   # its colour, wear, rust, Adjust
    assert _world_images(sc) == ["FRP light PRODUCT"]
    assert (assets.source(sc), assets.version(sc)) == ("pack", reg.version)
    assert ops_assets.offered(sc) == "" and assets.changes(sc) == []
    # Ctrl+Z: every change of OK goes back in one step (Blender as a module: the step the operator's UNDO makes in the
    # app is pushed here by hand)
    bpy.ops.ed.undo_push(message=use.TITLE)
    bpy.ops.ed.undo()
    sc = bpy.context.scene
    assert not _uses(_hull(), "FRP paint_marine_growth")
    assert not _uses(bpy.data.materials[materials.material_name("Deck")], "FRP paint_satin")
    assert _world_images(sc) == ["FR Light product studio"]
    assert assets.source(sc) == "code"


def test_the_pictures_now_and_after_and_cancel_changes_nothing(packs, env, tmp_path):
    path = str(tmp_path / "p" / "code.blend")
    sc = code_project(env, packs, path)
    with open(path, "rb") as fh:
        on_disk = fh.read()
    env(packs["1.0.0"])
    before = fingerprint()
    t0 = time.time()
    assert ops_assets.pictures_start(sc, wait=True) == "done", ops_assets.PICTURES
    seconds = time.time() - t0
    res = ops_assets.PICTURES["result"]
    print(f"\nthe two Draft pictures: {seconds:.1f} s (open {res['t_open']} s, now {res['t_now']} s, "
          f"all {res['seconds']} s in the background Blender)")
    assert res["done"] == 3 and os.path.isfile(res["now"]) and os.path.isfile(res["after"])   # Hull, Deck, world
    means = []
    for key in ("now", "after"):
        img = bpy.data.images.load(res[key])
        assert tuple(img.size) == (320, 180)
        px = list(img.pixels)
        means.append([sum(px[c::4]) / (len(px) // 4) for c in range(3)])
        bpy.data.images.remove(img)
    assert sum(means[0]) > 0.15 and sum(means[1]) > 0.15                     # not black
    assert max(abs(a - b) for a, b in zip(*means)) > 0.002, means             # the new looks show
    ops_assets.pictures_clear()                                               # Cancel
    assert fingerprint() == before
    with open(path, "rb") as fh:
        assert fh.read() == on_disk
    assert not os.path.isdir(os.path.dirname(res["now"]))                    # the copy and its pictures are gone


def test_a_project_without_a_camera_gets_the_list_and_no_pictures(packs, env, tmp_path):
    sc = code_project(env, packs, str(tmp_path / "p" / "code.blend"))
    env(packs["1.0.0"])
    sc.camera = None
    assert ops_assets.pictures_start(sc) == "nocamera"
    assert ops_assets.PICTURES["text"] == use.NO_CAMERA


# ---------------------------------------------------------------------------
# a project that uses the pack: a newer version
# ---------------------------------------------------------------------------

def test_a_newer_pack_version_comes_in_and_the_groups_orange_stays(packs, env, tmp_path):
    sc = pack_project(env, packs, str(tmp_path / "p" / "pack.blend"))
    assert assets.changes(sc) == [] and ops_assets.offered(sc) == ""
    env(packs["1.1.0"])
    ch = ops_assets.changes(sc)
    assert use.newer_line(ch) == "2 looks have a newer version"
    assert ops_assets.offered(sc) == use.HINT_NEWER
    assert [r.text for r in use.rows(ch)] == ["Newer version (2): Cast iron, Paint satin"]
    assert bpy.ops.fresing.assets_use_new("EXEC_DEFAULT") == {"FINISHED"}
    look = bpy.data.materials["FR group A"].node_tree.nodes["FR look"]
    assert assets.stamp_of(look.node_tree)["version"] == "1.1.0"
    assert tuple(round(v, 3) for v in look.inputs["Colour"].default_value) == ORANGE
    assert bpy.data.materials["FR group A"]["fr_wear"] == 0.3
    assert assets.version(sc) == "1.1.0" and ops_assets.changes(sc) == []


# ---------------------------------------------------------------------------
# nothing changes by itself
# ---------------------------------------------------------------------------

def test_installing_updating_or_removing_the_pack_and_opening_change_no_look(packs, env, tmp_path):
    path = str(tmp_path / "p" / "code.blend")
    code_project(env, packs, path)
    bpy.ops.wm.open_mainfile(filepath=path)
    saved = fingerprint()
    for folder in (packs["1.0.0"], packs["1.1.0"], packs["none"]):        # installed, updated, removed
        env(folder)
        bpy.ops.wm.open_mainfile(filepath=path)
        sc = bpy.context.scene
        ops_assets.offered(sc)                                              # what the panel draws asks
        ops_assets.changes(sc)
        assert fingerprint() == saved, folder
        assert assets.source(sc) == "code"
    ppath = str(tmp_path / "p" / "pack.blend")
    pack_project(env, packs, ppath)
    bpy.ops.wm.open_mainfile(filepath=ppath)
    saved = fingerprint()
    for folder in (packs["1.1.0"], packs["none"]):
        env(folder)
        bpy.ops.wm.open_mainfile(filepath=ppath)
        ops_assets.changes(bpy.context.scene)
        assert fingerprint() == saved, folder
        assert assets.version(bpy.context.scene) == "1.0.0"


def test_a_model_update_changes_no_look(packs, env, tmp_path):
    from fresing_render.blender import build
    env(packs["none"])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    import addon_utils
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path)
    assert bpy.ops.fresing.import_step(filepath=CRANE, quality="draft") == {"FINISHED"}
    assert len(sc.fresing.groups) > 0
    g = sc.fresing.groups[0]
    g.material = "paint_marine_growth"                                    # a look the pack has
    from fresing_render.blender import logic
    logic.refresh_group_materials(sc)
    s = sc.fresing
    s.lighting = "PRODUCT"
    world.apply(sc, s)
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "crane.blend"))
    env(packs["1.0.0"])
    mats = {m.name: (m.get("fr_material"), len(m.node_tree.nodes), materials.look_src_of(m))
            for m in bpy.data.materials if m.name.startswith("FR ")}
    images = _world_images(sc)
    root = build.model_roots(sc)[0]
    assert bpy.ops.fresing.import_step(filepath=CRANE_B, quality="draft", update_root=root.name) == {"FINISHED"}
    assert {m.name: (m.get("fr_material"), len(m.node_tree.nodes), materials.look_src_of(m))
            for m in bpy.data.materials if m.name in mats} == mats
    assert _world_images(sc) == images
    assert not [i for c in ("node_groups", "images") for i in getattr(bpy.data, c) if assets.stamp_of(i)]
    assert assets.source(sc) == "code"


# ---------------------------------------------------------------------------
# where it is offered
# ---------------------------------------------------------------------------

def test_not_offered_without_a_pack_with_the_switch_off_or_in_the_client_view(packs, env, tmp_path, monkeypatch):
    sc = code_project(env, packs, str(tmp_path / "p" / "code.blend"))
    assert ops_assets.why_not(bpy.context) == use.NO_PACK and ops_assets.offered(sc) == ""
    assert not ops_assets.FRESING_OT_assets_use_new.poll(bpy.context)
    env(packs["1.0.0"])
    monkeypatch.setitem(assets.SWITCH, "read", lambda: False)
    assert ops_assets.why_not(bpy.context) == use.SWITCH_OFF and ops_assets.offered(sc) == ""
    monkeypatch.setitem(assets.SWITCH, "read", None)
    from fresing_render.blender import lock
    monkeypatch.setattr(lock, "scene_locked", lambda context: True)
    assert ops_assets.why_not(bpy.context) == use.CLIENT
    assert not lock.allowed("fresing.assets_use_new")
    monkeypatch.undo()


def test_the_window_draws_its_list_and_pictures_and_the_entries_are_there(packs, env, tmp_path):
    from fresing_render.blender import form_window, ui_topbar

    class Rec:
        def __init__(self, log):
            self.log = log

        def label(self, text="", **_k):
            self.log.append(text)

        def operator(self, idname, text="", **_k):
            self.log.append(("op", idname, text))
            return type("Op", (), {})()

        def __getattr__(self, name):
            if name in ("row", "column", "box", "split"):
                return lambda *a, **k: Rec(self.log)
            return lambda *a, **k: None

        def __setattr__(self, name, value):
            object.__setattr__(self, name, value)

    sc = code_project(env, packs, str(tmp_path / "p" / "code.blend"))
    env(packs["1.0.0"])
    log = []
    ops_assets.draw_window(Rec(log), bpy.context, use.rows(ops_assets.changes(sc)), "")
    text = " ".join(x for x in log if isinstance(x, str))
    assert "Now" in text and "With the new looks" in text and "What changes" in text
    assert "fresing.assets_use_new" in form_window.WINDOWS
    src = open(ui_topbar.__file__, encoding="utf-8").read()
    assert '"fresing.assets_use_new"' in src
    doc = bpy.ops.fresing.assets_use_new.get_rna_type().description
    assert doc.startswith("Shows what changes") and "\n" not in doc
