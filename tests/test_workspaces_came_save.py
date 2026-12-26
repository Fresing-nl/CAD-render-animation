"""Task 0711 (0668 E 7): Unlock… still goes back to where the user came from after the project's first save."""

from __future__ import annotations

import os

import pytest

bpy = pytest.importorskip("bpy")
import fresing_render  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon(tmp_path_factory):
    os.environ["FRESING_WORKSPACES_DIR"] = str(tmp_path_factory.mktemp("lib") / "Workspaces")
    fresing_render.register()
    yield
    fresing_render.unregister()
    os.environ.pop("FRESING_WORKSPACES_DIR", None)


def test_came_from_survives_the_first_save_and_a_save_as(tmp_path):
    from fresing_render.blender import workspaces
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    workspaces.switch(sc, "Sales")
    workspaces.switch(sc, "Client view")
    assert workspaces.came_from(sc) == "Sales"
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "customer.blend"))
    assert workspaces.came_from(sc) == "Sales"
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "customer 2.blend"))
    assert workspaces.came_from(sc) == "Sales"
    workspaces.switch(sc, "All functions")
