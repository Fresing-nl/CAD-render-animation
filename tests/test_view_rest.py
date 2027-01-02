"""1052c. Blender's shading control and the app's button must start the same preview."""

import bpy
import pytest

import fresing_render
from fresing_render.blender import render, ui_header


@pytest.fixture(scope="module", autouse=True)
def app():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def test_open_then_sphere(monkeypatch):
    scene = bpy.context.scene
    view = next(a.spaces.active for a in bpy.context.screen.areas if a.type == "VIEW_3D")
    scene.render.engine = "CYCLES"  # as set by the importer
    c = scene.cycles
    c.device, c.preview_samples, c.use_preview_denoising = "CPU", 1024, False
    monkeypatch.setattr(render, "setup_gpu", lambda: "GPU (OPTIX): Test card")
    ui_header._restore_preview()
    assert view.shading.type == "SOLID"
    view.shading.type = "RENDERED"  # the property of the last sphere
    assert (c.device, c.preview_samples, c.use_preview_denoising) == ("GPU", 64, True)
    ui_header.apply_preview(scene, view, False)
