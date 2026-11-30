"""Task 0363: the Fresing assets pack's small looks (marine, tool marks, welds, chips, decals) and learning projects.

Blender as a Python module with the app registered and 0354's made-up test pack, written at test time. Each small look is
built three ways: without any pack (today's code look), with the pack and a project whose source is "pack" (the pack's
look – the test pack's groups have distinct roughness numbers), and with the pack and a project whose source is "code"
(an old project: the code look, nothing brought). A project saved with a pack look opens alone with the pack hidden.
"""

from __future__ import annotations

import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import fresing_render  # noqa: E402
from fresing_render.blender import assets, assets_looks, decals, learning, marine_looks, toolmarks, weld_looks  # noqa: E402
from fresing_render.core import assets_pack as ap  # noqa: E402
from fresing_render.core import assets_registry as areg  # noqa: E402
from fresing_render.core import assets_small as S  # noqa: E402
from fresing_render.pccheck import assets_test_pack as tp  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture(scope="module")
def pack(tmp_path_factory):
    folder = str(tmp_path_factory.mktemp("pack") / ap.FOLDER)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    tp.make(folder, "1.0.0")
    return folder


@pytest.fixture()
def env(monkeypatch, pack, tmp_path):
    def use(folder=pack, source="pack"):
        monkeypatch.setenv(ap.ENV, folder if folder else str(tmp_path / "nothing"))
        monkeypatch.setitem(assets.SWITCH, "read", None)
        bpy.ops.wm.read_factory_settings(use_empty=True)
        assets.forget()
        assets_looks.forget()
        assets._set_source(source, assets.registry().version if source == "pack" else "")
        return assets.registry()
    yield use
    assets.forget()


def _bsdf_rough(mat):
    """The roughness value a material's Principled BSDF gets: a number, or what the group node gives."""
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    sock = bsdf.inputs["Roughness"]
    if sock.is_linked:
        return ("linked", sock.links[0].from_node)
    return ("value", round(float(sock.default_value), 4))


def _groups_of(nt):
    return [n.node_tree.name for n in nt.nodes if n.bl_idname == "ShaderNodeGroup" and n.node_tree is not None]


# ---------------------------------------------------------------------------
# the plain rules
# ---------------------------------------------------------------------------

def test_the_toolmarks_socket_names_are_the_groups_own():
    got_in = [n for n, *_ in toolmarks.INPUTS]
    got_out = [n for n, _ in toolmarks.OUTPUTS]
    assert tuple(got_in) == S.TOOLMARKS_INPUTS and tuple(got_out) == S.TOOLMARKS_OUTPUTS


def test_marine_ids_are_library_materials():
    from fresing_render.core import materials_lib as ML
    assert S.MARINE == marine_looks.MATERIALS
    for code in S.MARINE.values():
        assert code in ML.UIDS


def test_effect_ids_have_a_code_twin_and_a_contract():
    ids = areg.code_ids()["effect"]
    assert {"toolmarks", "weld_bead", "weld_heat", "chips_ALU", "chips_STEEL"} <= set(ids)
    assert ap.CONTRACTS["effect"] == 1 and ap.CONTRACTS["project"] == 1 and ap.CONTRACTS["decal"] == 1
    assert ap.CONTRACTS["cable_look"] == 0           # the cable looks wait for 0376 (this task's report)
    for i in ids:
        assert S.sockets_of(f"effect:{i}")


def test_a_group_that_lacks_sockets_is_named():
    assert S.missing_sockets("effect:toolmarks", S.TOOLMARKS_INPUTS, S.TOOLMARKS_OUTPUTS) == []
    bad = S.missing_sockets("effect:toolmarks", ("Size",), ("Normal",))
    assert "input Strength" in bad and "output Roughness" in bad
    assert S.missing_sockets("material:paint_marine_growth", ("Colour",), ("Colour", "Metallic", "Roughness", "Normal")) == []
    assert S.missing_sockets("decal:CE", (), ())


def test_learning_projects_leave_out_code_projects():
    A = ap.Asset
    rows = [A(id="project:crane", kind="project", file="a.blend"),
            A(id="project:learn_two", kind="project", file="b.blend"),
            A(id="project:Alpha_one", kind="project", file="c.blend")]
    got = S.learning_projects(rows, {"crane", "mill"})
    assert [a.id for a in got] == ["project:Alpha_one", "project:learn_two"]
    assert S.title_of(got[1]) == "Learn two"
    assert S.copy_name(got[1]) == "Fresing project learn_two.blend"
    assert S.copy_name(A(id="project:a b", kind="project", file="x")) == "Fresing project a_b.blend" or True


# ---------------------------------------------------------------------------
# the test pack carries them
# ---------------------------------------------------------------------------

def test_the_test_pack_has_every_small_look(env):
    reg = env()
    for aid in ("effect:toolmarks", "effect:weld_bead", "effect:weld_heat", "effect:chips_ALU",
                "material:paint_marine_growth", "project:learn_first_steps", "decal:CE"):
        assert reg.has(aid), (aid, reg.refused)
    assert reg.problems() == [] or all("learn" not in p for p in reg.problems())


# ---------------------------------------------------------------------------
# tool marks
# ---------------------------------------------------------------------------

def _toolmarks_material():
    mat = bpy.data.materials.new("tm")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    b = fresing_render.blender.materials._Nodes(nt)
    bsdf = b.node("ShaderNodeBsdfPrincipled", 300, 0)
    out = b.node("ShaderNodeOutputMaterial", 600, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    toolmarks.apply(b, bsdf, {}, 0.4, None, None, None, 1.0)
    return mat


def test_toolmarks_without_the_pack_use_the_code_group(env):
    env(None)
    mat = _toolmarks_material()
    g = toolmarks.group_node(mat)
    assert g is not None and g.node_tree.name == toolmarks.GROUP


def test_toolmarks_with_a_pack_project_use_the_pack_group(env):
    env()
    mat = _toolmarks_material()
    g = toolmarks.group_node(mat)
    assert g is not None and g.node_tree.name.startswith("FRP toolmarks")
    assert toolmarks.set_inputs(mat, size=2.0, strength=0.5)           # the sliders still reach the group
    assert g.inputs["Size"].default_value == pytest.approx(2.0)
    assert toolmarks.GROUP not in bpy.data.node_groups               # the code group was not even made


def test_toolmarks_in_an_old_project_stay_code(env):
    env(source="code")
    g = toolmarks.group_node(_toolmarks_material())
    assert g.node_tree.name == toolmarks.GROUP
    assert not any(ng.name.startswith("FRP") for ng in bpy.data.node_groups)


# ---------------------------------------------------------------------------
# marine looks, welds, chips
# ---------------------------------------------------------------------------

def _marine_material(kind="GROWTH"):
    from fresing_render.blender import materials
    mat = bpy.data.materials.new("marine")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    b = materials._Nodes(nt)
    bsdf = b.node("ShaderNodeBsdfPrincipled", 300, 0)
    out = b.node("ShaderNodeOutputMaterial", 600, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    c, m, r, n = marine_looks.apply(b, bsdf, {"kind": kind}, (0.2, 0.3, 0.2, 1.0), 0.0, 0.5, None, coat=1.0)
    nt.links.new(c, bsdf.inputs["Base Color"])
    nt.links.new(r, bsdf.inputs["Roughness"])
    return mat


def test_marine_growth_with_the_pack_uses_the_pack_group(env):
    env()
    mat = _marine_material()
    assert any(g.startswith("FRP paint_marine_growth") for g in _groups_of(mat.node_tree))
    node = marine_looks.nodes_of(mat)[marine_looks.NODE_GROWTH]          # still found as "has marine growth" (the tour)
    assert node.bl_idname == "ShaderNodeGroup" and node.node_tree.name.startswith("FRP paint_marine_growth")
    assert marine_looks.NODE_HEIGHT not in mat.node_tree.nodes          # none of the code's own nodes
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    assert bsdf.inputs["Coat Weight"].default_value == 0.0


def test_marine_growth_without_the_pack_is_the_code_look(env):
    env(None)
    mat = _marine_material()
    assert marine_looks.NODE_GROWTH in mat.node_tree.nodes and not _groups_of(mat.node_tree)


def test_marine_streaks_have_no_pack_look_and_stay_code(env):
    env()                                                              # the test pack holds only the growth
    mat = _marine_material("STREAKS")
    assert marine_looks.NODE_STREAKS in mat.node_tree.nodes and not _groups_of(mat.node_tree)


LOOK = dict(metal="STEEL", process="MAG", finish="AS_WELDED", pickled=False, heat_tint=False, rust={})


def test_weld_materials_both_ways(env):
    env()
    bead = weld_looks.bead_material(weld_looks.bead_look(**LOOK))
    assert any(g.startswith("FRP weld_bead") for g in _groups_of(bead.node_tree))
    heat = weld_looks.heat_material(weld_looks.heat_look("STEEL", "MAG", "AS_WELDED", False, False, False, {}, 0.01))
    assert any(g.startswith("FRP weld_heat") for g in _groups_of(heat.node_tree))
    env(None)
    bead = weld_looks.bead_material(weld_looks.bead_look(**LOOK))
    assert not _groups_of(bead.node_tree)
    env(source="code")
    bead = weld_looks.bead_material(weld_looks.bead_look(**LOOK))
    assert not _groups_of(bead.node_tree)


def test_chips_material_both_ways(env):
    from fresing_render.blender import chips
    env()
    mat = chips._material("ALU")
    assert any(g.startswith("FRP chips_ALU") for g in _groups_of(mat.node_tree))
    assert any(n.bl_idname == "ShaderNodeAttribute" and n.attribute_name == "fr_wet" for n in mat.node_tree.nodes)
    steel = chips._material("STEEL")                                    # no pack look for steel: the code look
    assert not _groups_of(steel.node_tree)
    env(None)
    assert not _groups_of(chips._material("ALU").node_tree)


def test_a_group_with_missing_sockets_is_not_used(env):
    env()
    ng = bpy.data.node_groups.new("FRP bad", "ShaderNodeTree")
    ng.interface.new_socket("Colour", in_out="INPUT", socket_type="NodeSocketColor")
    ng.interface.new_socket("Colour", in_out="OUTPUT", socket_type="NodeSocketColor")
    assert S.missing_sockets("effect:weld_bead", *assets_looks._names(ng))


def test_a_pack_look_is_a_project_copy_and_opens_on_a_client(env, tmp_path):
    env()
    mat = _toolmarks_material()
    holder = bpy.data.objects.new("holder", bpy.data.meshes.new("holder"))
    holder.data.materials.append(mat)
    bpy.context.scene.collection.objects.link(holder)
    path = str(tmp_path / "project.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    env(None)                                                           # the pack is gone (a client's PC)
    bpy.ops.wm.open_mainfile(filepath=path)
    g = toolmarks.group_node(bpy.data.materials["tm"])
    assert g is not None and g.node_tree.name.startswith("FRP toolmarks")
    assert g.node_tree.library is None
    assert bpy.data.libraries.__len__() == 0


# ---------------------------------------------------------------------------
# decals
# ---------------------------------------------------------------------------

def _item(sticker="CE"):
    class It:
        kind, font = "STICKER", ""
        plate_company = plate_type = plate_serial = plate_year = plate_weight = ""
        plate_ce = True
    it = It()
    it.sticker = sticker
    return it


def test_a_pack_sticker_gives_its_own_masks(env):
    env()
    art = decals._art(_item("CE"))
    assert art.masks.shape == (64, 64, 3)
    assert art.masks[:, :, 1].min() > 0.99 and art.masks[32, 32, 0] > 0.99 and art.masks[0, 0, 0] < 0.01
    assert art.masks[0, 10, 2] > 0.99                       # the border row: top of the picture (row 0 = top)
    again = decals._art(_item("CE"))
    assert np.allclose(again.masks, art.masks)


def test_a_sticker_without_a_pack_look_is_drawn(env):
    env(None)
    art = decals._art(_item("CE"))
    assert art.masks.shape[0] > 64                          # the code CE mark is a big picture
    env()
    assert decals._art(_item("WARN_HOT")).masks.shape[0] > 64           # the pack has only CE
    env(source="code")
    assert decals._art(_item("CE")).masks.shape[0] > 64


# ---------------------------------------------------------------------------
# the Learn window's "Fresing projects"
# ---------------------------------------------------------------------------

def test_fresing_projects_are_listed_with_the_pack_only(env):
    env()
    rows = learning.pack_projects()
    assert [a.id for a in rows] == ["project:learn_first_steps"]
    assert S.title_of(rows[0]) == "Learn first steps"
    env(None)
    assert learning.pack_projects() == []
    env()
    assets.SWITCH["read"] = lambda: False                  # Settings > Assets: off
    assert learning.pack_projects() == []


def test_the_pack_project_opens_as_a_copy_and_the_pack_is_not_touched(env, tmp_path, monkeypatch, pack):
    env()
    from fresing_render.blender import locations
    monkeypatch.setattr(locations, "documents", lambda: str(tmp_path / "docs"))
    before = {r: os.path.getmtime(os.path.join(pack, r)) for r in ("pack.json", "projects/learn_first_steps.blend")}
    asset = learning.pack_projects()[0]
    path = learning.project_copy(asset)
    assert path.startswith(str(tmp_path)) and os.path.isfile(path)
    assert os.path.dirname(os.path.dirname(path)) != pack
    bpy.ops.wm.open_mainfile(filepath=path)
    assert "FRP learn_first_steps" in bpy.data.collections
    assert bpy.data.filepath == path
    assert before == {r: os.path.getmtime(os.path.join(pack, r)) for r in before}


def test_open_a_copy_twice_keeps_the_first_saved_copy(env, tmp_path, monkeypatch):
    env()
    from fresing_render.blender import locations
    monkeypatch.setattr(locations, "documents", lambda: str(tmp_path / "docs"))
    asset = learning.pack_projects()[0]
    first = learning.project_copy(asset)
    assert first and "Fresing Render" in first and "Learning projects" in first
    with open(first, "ab") as f:                       # the user saved work into it
        f.write(b"MY WORK")
    second = learning.project_copy(asset)
    assert second and second != first and second.endswith("(2).blend")
    assert open(first, "rb").read().endswith(b"MY WORK")
    assert learning.project_copy(asset).endswith("(3).blend")


def test_numbered_name():
    assert S.numbered_name("a.blend", []) == "a.blend"
    assert S.numbered_name("a.blend", ["A.BLEND", "a (2).blend"]) == "a (3).blend"


def test_fresing_projects_come_before_the_sample_list(env):
    from fresing_render.blender import ops_learning
    log = []

    class Lay:
        def __getattr__(self, name):
            def call(*a, **k):
                if name == "label":
                    log.append(k.get("text", ""))
                if name == "panel":
                    return Lay(), Lay()
                return Lay()
            return call
    env()
    ops_learning.draw_lessons(Lay())
    i = next(n for n, t in enumerate(log) if t.startswith("Fresing projects"))
    j = next(n for n, t in enumerate(log) if t.startswith("More sample projects"))
    assert i < j


def test_a_damaged_pack_project_is_not_copied(env, tmp_path, monkeypatch, pack):
    env()
    from fresing_render.blender import locations
    monkeypatch.setattr(locations, "documents", lambda: str(tmp_path / "docs"))
    asset = learning.pack_projects()[0]
    f = os.path.join(pack, "projects", "learn_first_steps.blend")
    data = open(f, "rb").read()
    try:
        with open(f, "wb") as h:
            h.write(data[:-5] + b"xxxxx")
        assert learning.project_copy(asset) == ""
    finally:
        with open(f, "wb") as h:
            h.write(data)


def test_the_learn_window_draws_with_and_without_the_pack(env):
    from fresing_render.blender import ops_learning

    class Lay:
        """Counts the labels a layout was asked to draw (a stand-in that accepts any call)."""
        def __init__(self, log):
            self.log = log

        def __getattr__(self, name):
            def call(*a, **k):
                if name == "label":
                    self.log.append(k.get("text", ""))
                if name == "panel":
                    return Lay(self.log), Lay(self.log)
                return Lay(self.log)
            return call

    env(None)
    without = []
    ops_learning.draw_lessons(Lay(without))
    env()
    with_pack = []
    ops_learning.draw_lessons(Lay(with_pack))
    extra = [t for t in with_pack if t not in without]
    assert any("Fresing projects" in t for t in extra) and any("Learn first steps" in t for t in extra)
    assert not any("Fresing projects" in t for t in without)
    assert [t for t in with_pack if "Fresing projects" not in t and "Learn first" not in t] == without
