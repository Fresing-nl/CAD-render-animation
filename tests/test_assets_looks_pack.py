"""Task 0360: the library materials and the finishes ask the Fresing assets pack first (``blender/assets_looks.py``,
``materials.build_nodes``, ``finishes.apply``, ``materials.is_current``, the Materials window, Web 3D).

Blender as a Python module with the app registered and 0354's made-up test pack (1.0.0 and 1.1.0, written at test time:
``material:paint_satin``, ``material:cast_iron``, ``finish:knurl_diamond``). Each look is built three ways: without any
pack (today's code look), with the pack in a project whose source is "pack" (the pack's group between the app's own
colour / wear / rust / Adjust and its own BSDF) and with the pack in a project whose source is "code" (an old project:
the code look, nothing brought). A pack look is stamped ``fr_look_src`` and is not built again at a reload; a code look
is not swapped for a pack look by itself.
"""

from __future__ import annotations

import os

import pytest

bpy = pytest.importorskip("bpy")
import fresing_render  # noqa: E402
from fresing_render.blender import assets, assets_looks, finishes, materials, ui_material_picker, web3d  # noqa: E402
from fresing_render.core import assets_pack as ap  # noqa: E402
from fresing_render.core import assets_small as S  # noqa: E402
from fresing_render.core import finishes as fin_core  # noqa: E402
from fresing_render.core import material_files as F  # noqa: E402
from fresing_render.pccheck import assets_test_pack as tp  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CRANE = os.path.join(ROOT, "tests", "data", "test_crane_a.step")
LOOKS = ("paint_satin", "cast_iron", "knurl_diamond")          # the test pack's material and finish twins
PLAIN = ("steel_ground", "aluminium_machined", "rubber", "glass_clear", "paint_gloss", "spun")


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
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for v in tp.VERSIONS:
        out[v] = str(base / v / ap.FOLDER)
        tp.make(out[v], v)
    out["none"] = str(base / "none")
    os.makedirs(out["none"])
    return out


@pytest.fixture()
def env(monkeypatch, packs):
    monkeypatch.setitem(assets.SWITCH, "read", None)

    def use(folder="1.0.0", source="pack", fresh=True):
        monkeypatch.setenv(ap.ENV, packs[folder])
        assets.forget()
        assets_looks.forget()
        if fresh:
            bpy.ops.wm.read_factory_settings(use_empty=True)
        if source is not None:
            assets._set_source(source, assets.registry().version if source == "pack" else "")
        return assets.registry()
    yield use
    assets.forget()
    assets_looks.forget()


def build(mid, colour="RAL 2004", wear=0.0, rust=0.0, adjust="", name=None):
    """A group material as the app makes it (``ensure_material``)."""
    finish = fin_core.key(mid) if fin_core.get(mid) else ""
    return materials.ensure_material(name or f"G {mid}", mid, colour, wear, finish, rust, adjust)


def keep(mat):
    """A part that uses ``mat`` (Blender saves no material nothing uses)."""
    me = bpy.data.meshes.new(mat.name)
    me.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [(0, 1, 2)])
    me.materials.append(mat)
    bpy.context.scene.collection.objects.link(bpy.data.objects.new(mat.name, me))
    return mat


def groups_of(mat):
    return {n.name: n.node_tree.name for n in mat.node_tree.nodes
            if n.bl_idname == "ShaderNodeGroup" and n.node_tree is not None}


def tree_text(mat):
    """The whole node tree as text (web3d's signature): equal text = the same material, node for node."""
    return web3d.signature_tree(mat.node_tree)


def bsdf(mat):
    return next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def stamped():
    return [(c, idb.name) for c in ("node_groups", "materials", "images")
            for idb in getattr(bpy.data, c) if assets.stamp_of(idb)]


def probe(mat):
    """A marker node: gone when the material is built again (``build_nodes`` clears the tree)."""
    n = mat.node_tree.nodes.new("NodeFrame")
    n.name = "probe"
    return n


# ---------------------------------------------------------------------------
# the rules
# ---------------------------------------------------------------------------

def test_every_library_material_and_finish_has_the_contract_of_its_kind():
    assert S.sockets_of("material:paint_satin") == dict(inputs=ap.SOCKETS["material"]["inputs"],
                                                         outputs=ap.SOCKETS["material"]["outputs"])
    assert S.sockets_of("finish:knurl_diamond")["inputs"] == ("Colour", "Roughness", "Metallic")
    assert S.missing_sockets("finish:knurl_diamond", ("Colour", "Roughness"), ("Colour", "Metallic", "Roughness")) == \
        ["input Metallic", "output Normal"]


def test_which_ids_a_material_asks():
    assert assets_looks.look_ids("paint_satin") == ["material:paint_satin"]
    assert assets_looks.look_ids("knurl_diamond") == ["finish:knurl_diamond"]     # a finish material: its finish
    assert assets_looks.look_ids("paint_marine_growth") == []                      # 0363 asks it in marine_looks
    assert assets_looks.look_ids("blender_material") == [] and assets_looks.look_ids("") == []
    assert assets_looks._look_ids in assets_looks.GROUP_IDS                         # 0359's list asks them too


# ---------------------------------------------------------------------------
# without the pack: today's looks, node for node
# ---------------------------------------------------------------------------

def test_without_a_pack_and_in_a_code_project_every_look_is_todays(env):
    env("none", source="pack")
    code = {mid: tree_text(build(mid, wear=0.3, rust=0.4)) for mid in LOOKS + PLAIN}
    assert not stamped() and not any("fr_look_src" in m for m in bpy.data.materials)
    assert not any(groups_of(m) for m in bpy.data.materials if m.get("fr_material") in LOOKS + PLAIN)
    env("1.0.0", source="code")                         # an old project with the pack on the PC
    same = {mid: tree_text(build(mid, wear=0.3, rust=0.4)) for mid in LOOKS + PLAIN}
    assert same == code
    assert not stamped() and not any("fr_look_src" in m for m in bpy.data.materials)
    env("1.0.0", source="pack")                         # a pack project: only the pack's ids change
    built = {mid: tree_text(build(mid, wear=0.3, rust=0.4)) for mid in LOOKS + PLAIN}
    assert {mid for mid in built if built[mid] != code[mid]} == set(LOOKS)


# ---------------------------------------------------------------------------
# with the pack
# ---------------------------------------------------------------------------

def test_a_pack_material_takes_the_group_between_the_apps_own_colour_wear_and_bsdf(env):
    reg = env("1.0.0")
    mat = build("paint_satin", "RAL 2004", wear=0.4)
    assert groups_of(mat).get(assets_looks.LOOK_NODE) == "FRP paint_satin"
    node = mat.node_tree.nodes[assets_looks.LOOK_NODE]
    assert assets.stamp_of(node.node_tree)["version"] == reg.version
    assert node.inputs["Colour"].default_value[0] == pytest.approx(materials.color_to_linear("RAL 2004")[0][0], abs=1e-4)
    assert materials.look_src_of(mat) == "pack:1.0.0"
    b = bsdf(mat)
    assert b.inputs["Roughness"].is_linked and b.inputs["Normal"].is_linked
    assert b.inputs["Coat Weight"].default_value > 0                    # the library's coat stays the app's own
    names = {n.name for n in mat.node_tree.nodes}
    plain = build("paint_satin", "RAL 2004", wear=0.0, name="G plain")
    assert len(names) > len(plain.node_tree.nodes)                       # the wear is still the app's own
    assert mat["fr_wear"] == pytest.approx(0.4) and mat["fr_color"] == "RAL 2004"
    cast = build("cast_iron")
    assert groups_of(cast).get(assets_looks.LOOK_NODE) == "FRP cast_iron"
    assert all(img.packed_file is not None for img in bpy.data.images if assets.stamp_of(img))   # inside the project


def test_a_pack_finish_takes_the_finish_numbers_and_keeps_the_web_numbers(env):
    env("1.0.0", source="code")
    code = build("knurl_diamond", name="G code")
    web_code = finishes.web_numbers(code)
    env("1.0.0")
    key = fin_core.key("knurl_diamond", size=0.0012, angle=40.0)
    mat = materials.ensure_material("G knurl", "knurl_diamond", "", 0.0, key)
    assert groups_of(mat).get(assets_looks.FINISH_NODE) == "FRP knurl_diamond"
    node = mat.node_tree.nodes[assets_looks.FINISH_NODE]
    assert node.inputs["Pitch"].default_value == pytest.approx(0.0012)
    assert node.inputs["Angle"].default_value == pytest.approx(40.0)
    b = bsdf(mat)
    assert b.inputs["Tangent"].is_linked and b.inputs["Anisotropic"].is_linked    # the finish's optional outputs
    assert mat[finishes.PROP_FINISH] == "knurl_diamond" and finishes.web_numbers(mat)["mode"] == web_code["mode"]
    assert materials.look_src_of(mat) == "pack:1.0.0"


def test_a_group_that_does_not_fit_its_contract_gives_the_code_look(env, monkeypatch):
    env("1.0.0")
    bad = bpy.data.node_groups.new("FRP paint_satin (bad)", "ShaderNodeTree")
    bad.interface.new_socket("Colour", in_out="INPUT", socket_type="NodeSocketColor")
    bad.interface.new_socket("Colour", in_out="OUTPUT", socket_type="NodeSocketColor")
    monkeypatch.setattr(assets, "get", lambda *a, **k: assets.Answer("project", "material:paint_satin", bad))
    mat = build("paint_satin")
    assert not groups_of(mat) and "fr_look_src" not in mat


def test_old_project_opens_unchanged_with_the_pack(env, tmp_path):
    env("none", source=None)
    mats = {mid: keep(build(mid)) for mid in LOOKS}
    before = {mid: tree_text(m) for mid, m in mats.items()}
    path = str(tmp_path / "old.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    env("1.0.0", source=None, fresh=False)
    bpy.ops.wm.open_mainfile(filepath=path)
    assert assets.source(bpy.context.scene) == "code"
    for mid in LOOKS:
        m = build(mid)                                   # what a load or a group change asks
        assert tree_text(m) == before[mid] and "fr_look_src" not in m
    assert not stamped()


def test_a_cut_face_that_changes_the_base_look_keeps_the_code_look(env):
    """Review of 0360: ``machining.cut_look``'s tweaks (roughness, marks, colour …) are the cut face's own base look –
    the pack's group would hide them; a tweak that only adds tool marks takes the pack's look."""
    env("1.0.0")
    tweak = dict(roughness=0.95, marks=dict(scale=900.0, rough=0.06))
    mat = bpy.data.materials.new("cut")
    mat.use_nodes = True
    materials.build_nodes(mat, "paint_satin", "RAL 2004", 0.0, tweak)
    assert assets_looks.LOOK_NODE not in groups_of(mat) and "fr_look_src" not in mat
    cut = tree_text(mat)
    env("none")
    code = bpy.data.materials.new("cut code")
    code.use_nodes = True
    materials.build_nodes(code, "paint_satin", "RAL 2004", 0.0, tweak)
    assert cut == tree_text(code)                                        # the cut face as without a pack
    env("1.0.0")
    plain = bpy.data.materials.new("cut marks only")
    plain.use_nodes = True
    materials.build_nodes(plain, "paint_satin", "RAL 2004", 0.0, dict(marks_look="paint_satin"))
    assert groups_of(plain).get(assets_looks.LOOK_NODE) == "FRP paint_satin"


def test_a_clear_coat_lies_over_the_pack_looks_bumps_as_over_the_codes(env):
    """Review of 0360: the code paint puts its orange peel into Coat Normal; a pack paint without a Coat Normal
    output gives the coat its Normal; a carbon finish's coat stays smooth (``finishes.SMOOTH_COAT``)."""
    env("1.0.0")
    mat = build("paint_satin")
    b = bsdf(mat)
    assert b.inputs["Coat Weight"].default_value > 0
    link = b.inputs["Coat Normal"].links[0]
    assert link.from_node.name == assets_looks.LOOK_NODE and link.from_socket.name == "Normal"
    assert "carbon" in finishes.SMOOTH_COAT and set(finishes.SMOOTH_COAT) <= set(finishes.BUILDERS)


# ---------------------------------------------------------------------------
# is_current: no rebuild at a reload, no swap by itself
# ---------------------------------------------------------------------------

def test_a_pack_look_is_not_built_again_at_a_reload_even_without_the_pack(env, tmp_path):
    env("1.0.0")
    for mid in LOOKS:
        probe(keep(build(mid)))
    path = str(tmp_path / "pack.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    for folder in ("1.0.0", "none", "1.1.0"):            # the same pack, a client's PC, a newer pack on the PC
        env(folder, source=None, fresh=False)
        bpy.ops.wm.open_mainfile(filepath=path)
        for mid in LOOKS:
            m = build(mid)
            assert "probe" in m.node_tree.nodes, (folder, mid)
            assert materials.look_src_of(m) == "pack:1.0.0"


def test_a_code_look_is_not_swapped_for_a_pack_look_by_itself(env):
    env("none")
    m = build("paint_satin")
    probe(m)
    env("1.0.0", source="pack", fresh=False)              # the pack arrives; the project now takes the pack
    assert materials.is_current(m, "paint_satin", "RAL 2004")
    assert "probe" in build("paint_satin").node_tree.nodes
    m2 = build("paint_satin", colour="RAL 5010", name="G paint_satin")     # the user changes the colour: built again
    assert groups_of(m2).get(assets_looks.LOOK_NODE) == "FRP paint_satin"


def test_a_pack_look_whose_copy_was_replaced_is_built_again(env):
    env("1.0.0")
    m = build("paint_satin")
    probe(m)
    assert materials.is_current(m, "paint_satin", "RAL 2004")
    m["fr_look_src"] = "pack:0.9.0"                       # the stamp does not match the copy it holds
    assert not materials.is_current(m, "paint_satin", "RAL 2004")
    m = build("paint_satin")
    assert "probe" not in m.node_tree.nodes and materials.look_src_of(m) == "pack:1.0.0"


# ---------------------------------------------------------------------------
# "Use the new Fresing looks" (0359) and a newer pack (0355)
# ---------------------------------------------------------------------------

def _group(sc, name, mid, colour="RAL 3020", wear=0.2):
    g = sc.fresing.groups.add()
    g.name, g.material, g.color, g.wear = name, mid, colour, wear
    if fin_core.get(mid):
        d = fin_core.defaults(mid)
        g.fin_size = d["size"]
    mat = materials.group_material(g)
    me = bpy.data.meshes.new(name)
    me.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [(0, 1, 2)])
    me.materials.append(mat)
    sc.collection.objects.link(bpy.data.objects.new(name, me))
    return g


def test_use_the_new_looks_offers_and_swaps_the_groups_keeping_their_settings(env, tmp_path, monkeypatch):
    from fresing_render.blender import backups
    monkeypatch.setattr(backups, "documents", lambda: str(tmp_path / "docs"))
    env("none", source="code")
    sc = bpy.context.scene
    for mid in LOOKS + ("steel_ground",):
        _group(sc, mid.title(), mid)
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "code.blend"))
    reg = env("1.0.0", source=None, fresh=False)
    sc = bpy.context.scene
    got = sorted((c.id, c.text) for c in assets.changes(sc))
    assert got == [("finish:knurl_diamond", "Knurl_Diamond"), ("material:cast_iron", "Cast_Iron"),
                   ("material:paint_satin", "Paint_Satin")]
    keep = {g.name: (g.material, g.color, round(g.wear, 4)) for g in sc.fresing.groups}
    res = assets.apply(sc, backup=False)
    assert sorted(c.id for c in res.done) == ["finish:knurl_diamond", "material:cast_iron", "material:paint_satin"], res
    for g in sc.fresing.groups:
        m = bpy.data.materials[materials.material_name(g.name)]
        want = "FRP " + {"knurl_diamond": "knurl_diamond"}.get(g.material, g.material)
        if g.material == "steel_ground":
            assert not groups_of(m) and "fr_look_src" not in m
        else:
            assert want in groups_of(m).values() and materials.look_src_of(m) == "pack:" + reg.version
    assert {g.name: (g.material, g.color, round(g.wear, 4)) for g in sc.fresing.groups} == keep
    assert assets.changes(sc) == []
    # a newer pack: only "Use the new Fresing looks" takes it; afterwards the stamps follow and nothing is rebuilt
    env("1.1.0", source=None, fresh=False)
    sc = bpy.context.scene
    assert {c.id for c in assets.changes(sc)} == {"material:paint_satin", "material:cast_iron"}
    mat = bpy.data.materials[materials.material_name("Paint_Satin")]
    knurl = bpy.data.materials[materials.material_name("Knurl_Diamond")]     # the same file in 1.1.0: restamped only
    probe(mat)
    probe(knurl)
    assert assets.apply(sc, backup=False).done
    assert materials.look_src_of(mat) == "pack:1.1.0"
    assert materials.look_src_of(knurl) == "pack:1.1.0"                    # review of 0360: it follows its group
    for name in ("Paint_Satin", "Knurl_Diamond"):
        g = sc.fresing.groups[name]
        assert "probe" in materials.group_material(g).node_tree.nodes, name   # swapped or restamped, no rebuild


# ---------------------------------------------------------------------------
# the Materials window
# ---------------------------------------------------------------------------

def test_the_picker_shows_the_packs_picture_and_badge_only_with_a_pack_look(env):
    reg = env("1.0.0")
    sc = bpy.context.scene
    e = F.builtin("builtin:paint_satin")
    is_pack, pic = ui_material_picker.pack_look(e, sc)
    assert is_pack and pic == reg.pack.path("pictures/material.paint_satin.jpg") and os.path.isfile(pic)
    assert ui_material_picker.pack_look(F.builtin("builtin:knurl_diamond"), sc)[0]
    assert ui_material_picker.pack_look(F.builtin("builtin:steel_ground"), sc) == (False, "")
    ui_material_picker.entry_icon(e, None)               # (no previews without a window: only that it draws)
    asked = []                                           # review of 0360: the draw does not ask the disk again
    real = os.path.isfile
    try:
        os.path.isfile = lambda p: asked.append(p) or real(p)
        for _ in range(3):
            assert ui_material_picker.pack_look(e, sc) == (True, pic)
    finally:
        os.path.isfile = real
    assert asked == []
    env("1.0.0", source="code")                          # an old project: today's picture, no badge
    assert ui_material_picker.pack_look(e, bpy.context.scene) == (False, "")
    env("none")
    assert ui_material_picker.pack_look(e, bpy.context.scene) == (False, "")
    ui_material_picker.entry_icon(e, None)
    assert not stamped()                                   # asking for a picture brings nothing


# ---------------------------------------------------------------------------
# Web 3D: a pack look bakes like its code look
# ---------------------------------------------------------------------------

def _export(tmp_path, name):
    sc = bpy.context.scene
    assert bpy.ops.fresing.import_step(filepath=CRANE, quality="draft") == {"FINISHED"}
    from fresing_render.blender import logic
    s = sc.fresing
    for g, mid in zip(s.groups, LOOKS * 4):
        g.material = mid
    logic.refresh_group_materials(sc)
    s.web3d.texture_size = "512"
    s.web3d.light = "LIVE"    # task 0742: not about light – as before
    out = tmp_path / f"{name}.glb"
    assert bpy.ops.fresing.web3d_export(filepath=str(out)) == {"FINISHED"}
    from fresing_render.core import web3d as core
    doc, _bin = core.read_glb(out.read_bytes())
    return doc, [bpy.data.materials[materials.material_name(g.name)] for g in s.groups]


def test_web3d_bakes_a_pack_look_like_its_code_look(env, tmp_path):
    env("none")
    doc_code, _ = _export(tmp_path, "code")
    env("1.0.0")
    doc_pack, mats = _export(tmp_path, "pack")
    assert any(assets_looks.pack_trees(m) for m in mats)
    assert len(doc_pack["materials"]) == len(doc_code["materials"])
    textured = [m for m in doc_pack["materials"] if "metallicRoughnessTexture" in m["pbrMetallicRoughness"]
                or "baseColorTexture" in m["pbrMetallicRoughness"]]
    assert textured and doc_pack["images"]                          # cast iron's pictures and roughness are baked
    for m in doc_pack["materials"]:
        pbr = m["pbrMetallicRoughness"]
        assert all(0.0 <= c <= 1.0 for c in pbr.get("baseColorFactor", (1, 1, 1, 1)))
    assert not any(os.path.basename(p).startswith("test_") for p in os.listdir(tmp_path))   # no pack file beside it


def test_the_look_costs_tool_measures_the_packs_looks(env, tmp_path):
    import sys
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    try:
        import look_costs
    finally:
        sys.path.pop(0)
    rows = look_costs.pack_costs(env("1.0.0").pack.root, samples=2, size=32, repeat=1)
    assert {r["id"] for r in rows} == {"material:paint_satin", "material:cast_iron", "finish:knurl_diamond",
                                       "material:paint_marine_growth"}          # (0363's marine look too)
    for r in rows:
        assert r["code_s"] > 0 and r["pack_s"] > 0 and r["ratio"] == pytest.approx(r["pack_s"] / r["code_s"], rel=0.02)
        assert r["used_pack"] and r["limit"] == ap.SLOWER
    assert look_costs.verdict([dict(id="a", ratio=1.2, approved=""), dict(id="b", ratio=1.6, approved="")]) == ["b"]
    assert look_costs.verdict([dict(id="b", ratio=1.6, approved="owner 1 Dec")]) == []
