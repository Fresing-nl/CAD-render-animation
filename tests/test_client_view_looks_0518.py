"""Task 0518 (user tests S6): a light look tried in the Client view is never saved; Unlock puts the project's own back."""

import os

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import lock, workspaces  # noqa: E402

CRANE = os.path.join(os.path.dirname(__file__), "data", "test_crane_a.step")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture
def project(tmp_path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path)
    assert bpy.ops.fresing.import_step(filepath=CRANE, quality="draft") == {"FINISHED"}
    workspaces.switch(sc, "All functions")
    bpy.ops.fresing.light_look(look="PRODUCT")
    yield sc, tmp_path
    workspaces.switch(bpy.context.scene, "All functions")


def test_a_look_tried_in_the_client_view_is_not_saved(project):
    sc, tmp = project
    own = (sc.fresing.background, tuple(sc.fresing.background_color), sc.fresing.lighting)
    workspaces.switch(sc, "Client view")
    assert lock.ON[0] and lock.own_look(sc) is not None
    assert bpy.ops.fresing.light_look(look="DARK") == {"FINISHED"}
    assert sc.fresing.lighting == "DARK"
    path = str(tmp / "p.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    assert sc.fresing.lighting == "DARK"                       # the view still shows what was tried
    assert tuple(sc.world.node_tree.nodes) != ()
    bpy.ops.wm.open_mainfile(filepath=path)
    s2 = bpy.context.scene
    assert (s2.fresing.background, tuple(s2.fresing.background_color), s2.fresing.lighting) == own
    assert s2.fresing.lighting == "PRODUCT"


def test_unlock_puts_the_projects_own_look_back(project):
    sc, _tmp = project
    workspaces.switch(sc, "Client view")
    bpy.ops.fresing.light_look(look="WHITE")
    assert sc.fresing.lighting == "WHITE"
    workspaces.switch(sc, "All functions")
    assert not lock.ON[0]
    assert sc.fresing.lighting == "PRODUCT"
    assert lock.own_look(sc) is None
