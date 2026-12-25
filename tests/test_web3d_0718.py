"""Task 0718: a material without a Principled node exports (a workshop door), the update rule reads one entry, a
project with a sea starts the page's surroundings as the project's, the page's size line is the page file."""

import os
import types

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import ui_web3d, web3d  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
CRANE = os.path.join(HERE, "data", "test_crane_a.step")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def test_a_material_without_nodes_reads_with_every_attribute():
    mat = bpy.data.materials.new("door glass")          # no node tree: the early return of Look
    mat.use_nodes = True
    for n in [n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"]:
        mat.node_tree.nodes.remove(n)
    assert web3d.principled(mat) is None
    look = web3d.Look(mat)
    assert look.file_image is None and look.finish == "" and look.extra == {}
    assert look.const["alpha"] == pytest.approx(mat.diffuse_color[3])
    web3d.Look(None)                                    # no material at all


def _dg(*flags, kinds=()):
    ups = [types.SimpleNamespace(is_updated_transform=f == "t", is_updated_geometry=f == "g",
                                 is_updated_shading=f == "s") for f in flags]
    return types.SimpleNamespace(updates=ups, id_type_updated=lambda kind: kind in kinds)


def test_only_selection_is_the_one_entry_rule():
    assert web3d._only_selection(_dg(""))
    assert not web3d._only_selection(_dg("t"))
    assert not web3d._only_selection(_dg("", ""))        # two entries: not taken for a selection
    assert not web3d._only_selection(_dg())              # none: a change made by script
    assert not web3d._only_selection(_dg("", kinds=("OBJECT",)))


def test_an_update_of_objects_is_a_change_without_going_through_the_updates():
    """Task 0875b: the length of the list of updates is counted by Blender, 10 ms per Hide on 25,000 objects."""
    class Graph:
        def id_type_updated(self, kind):
            return kind == "OBJECT"

        @property
        def updates(self):
            raise AssertionError("the updates were gone through")
    assert not web3d._only_selection(Graph())


def test_a_project_with_a_sea_starts_the_page_as_the_project():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    assert not ui_web3d.project_has_sea(sc)
    sc.fresing.background = "SEA"
    assert ui_web3d.project_has_sea(sc)
    w = web3d.settings(sc)
    assert w.env_mode == "NONE"
    ui_web3d._start_as_project(sc)
    assert web3d.runtime(sc)["env_auto"] is True
    ui_web3d._set_project_mode(sc.name)                  # what the timer runs
    assert w.env_mode == "PROJECT"
    w.env_mode = "NONE"
    ui_web3d._start_as_project(sc)                       # once a session: a visitor's None stays
    assert w.env_mode == "NONE"


def test_the_size_line_is_the_page_file():
    sc = bpy.context.scene
    web3d.remember(sc, {"size": 1_600_000, "page_bytes": 2_470_000, "path": "x"})
    assert web3d.settings(sc).last_size == 2_470_000
    web3d.remember(sc, {"size": 1_600_000, "path": "x"})
    assert web3d.settings(sc).last_size == 1_600_000


def test_a_workshop_with_doors_exports(tmp_path):
    """The brief's door test: the 0678 study found AttributeError 'Look' object has no attribute 'file_image'."""
    from fresing_render.blender import maker_workshop as MW, workspaces
    from fresing_render.core import workshop as W
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    workspaces.use_all(sc)
    MW.forget()
    MW.new_from(sc, W.example())
    bpy.context.view_layer.update()
    out = web3d.export(sc, str(tmp_path / "workshop.glb"), page=False, light="LIVE") if "page" in web3d.export.__code__.co_varnames \
        else web3d.export(sc, str(tmp_path / "workshop.glb"), light="LIVE")
    assert out.get("triangles", 0) > 0 and os.path.exists(str(tmp_path / "workshop.glb"))
