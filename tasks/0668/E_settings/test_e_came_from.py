"""0668 area E – 0569: Unlock… goes back to where you came from – also after the first save in the Client view?
A never-saved project: Sales -> Client view -> saved (the Client view's File menu has Save) -> Unlock….
Run: ~/venv/bin/python -m pytest -q -p no:cacheprovider tasks/0668/E_settings/test_e_came_from.py -s"""
import os
import sys

import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
bpy = pytest.importorskip("bpy")
import fresing_render  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon(tmp_path_factory):
    os.environ["FRESING_WORKSPACES_DIR"] = str(tmp_path_factory.mktemp("lib") / "Workspaces")
    fresing_render.register()
    yield
    fresing_render.unregister()


def test_came_from_survives_the_first_save(tmp_path):
    from fresing_render.blender import workspaces
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    workspaces.switch(sc, "Sales")
    workspaces.switch(sc, "Client view")
    before = workspaces.came_from(sc)
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "customer.blend"))
    after = workspaces.came_from(sc)
    print(f"came_from before the save: {before}; after the first save: {after}")
    workspaces.switch(sc, "All functions")
    assert after == "Sales"
