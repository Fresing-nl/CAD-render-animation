"""1052c. Blender's shading control and the app's button must start the same preview."""

SECS = 20      # until a run has recorded it (task 1022)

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
    scene.cycles.samples, scene.render.resolution_percentage = 147, 73
    c = scene.cycles
    c.device, c.preview_samples, c.use_preview_denoising = "CPU", 1024, False
    monkeypatch.setattr(render, "setup_gpu", lambda: "GPU (OPTIX): Test card")
    ui_header._restore_preview()
    assert view.shading.type == "SOLID"
    view.shading.type = "RENDERED"  # the property of the last sphere
    assert (c.device, c.preview_samples, c.use_preview_denoising) == ("GPU", 64, True)
    view.overlay.show_text = False
    ui_header._sync_views()
    assert view.overlay.show_text
    ui_header.apply_preview(scene, view, False)
    assert not view.overlay.show_text
    assert (c.samples, scene.render.resolution_percentage) == (147, 73)


def test_full_truck_releases_helpers(monkeypatch, tmp_path):
    from fresing_render.blender import vehicle_ahead as ahead
    from fresing_render.core import vehicles
    starts = []

    class Pool:
        def __init__(self, n, **kwargs):
            self.helpers = list(range(n))

        def start(self):
            starts.append(len(self.helpers))

        def run(self, *args):
            yield 1.0

        def close(self):
            self.helpers.clear()

    sp = vehicles.change(vehicles.new("truck", design="truck_long_square", seed=3), quality="full")
    monkeypatch.setattr(ahead.clash_pool, "Pool", Pool)
    monkeypatch.setattr(ahead.clash_pool, "default_helpers", lambda: 8)
    monkeypatch.setattr(ahead.clash_pool, "free_memory", lambda: 0)
    old = Pool(8)
    monkeypatch.setattr(ahead, "S", dict(ahead.S, pool=old))
    assert ahead.ensure([sp], base=str(tmp_path))
    assert not old.helpers and starts == [1] and ahead.S["pool"] is None


def test_report_distinguishes_unavailable_from_idle(monkeypatch):
    from types import SimpleNamespace
    from fresing_render.pccheck import runner, view_rest

    monkeypatch.setattr(runner, "_run_quiet", lambda cmd: "Test card, 3, 10, 128\nOther, 0, 20, 128")
    assert view_rest.cards() == "Test card 3% (10 of 128 MiB), Other 0% (20 of 128 MiB)"
    monkeypatch.setattr(runner, "_run_quiet", lambda cmd: "")
    recorded = {}
    ctx = SimpleNamespace(metric=lambda key, value, *unit: recorded.update({key: value}))
    ans = dict(turning={"pictures_per_s": 12}, preview="Processor", motion_ram=1200, motion_cpu=111,
               rest_ram=1500, rest_cpu=1.5, redraws=0, updates=0, rest_card=view_rest.cards(), motion_card=view_rest.cards())
    assert "under 2%" in view_rest.results(ctx, ans)
    assert recorded["scene updates at rest"] == 0 and "unavailable" in recorded["rest card"]
    with pytest.raises(RuntimeError, match="stopped"):
        view_rest.results(ctx, {"error": "no window"})


def test_driver_once_and_only_live_cards(monkeypatch):
    from types import SimpleNamespace
    calls = []

    def devices(kind):
        calls.append(kind)
        if kind == "HIP":
            raise RuntimeError("no driver")
        return [("NVIDIA GeForce RTX 3090", "OPTIX", "live")] if kind == "OPTIX" else []

    card = SimpleNamespace(id="live", use=False)
    gone = SimpleNamespace(id="missing", use=True)
    prefs = SimpleNamespace(devices=[card, gone], compute_device_type="NONE", get_device_list=devices)
    monkeypatch.setattr(render, "_SEEN", {})
    monkeypatch.setattr(render, "LAST", {})
    for _ in range(3):
        assert render.setup_gpu("AUTO", prefs).startswith("GPU")
    assert calls == list(render._DEVICE_ORDER)
    assert card.use and not gone.use
    scene = SimpleNamespace(cycles=SimpleNamespace(device="GPU"))
    assert "3090" in render.preview_device(scene)[0]
    scene.cycles.device = "CPU"
    assert render.preview_device(scene) == ("Processor", True)


def test_no_film_review_does_not_read_workspaces(monkeypatch):
    from fresing_render.blender import ui_review_film as film
    monkeypatch.setattr(film.notes, "scene_key", lambda scene: "")
    monkeypatch.setattr(film.notes, "locked", lambda scene: pytest.fail("unnecessary workspace lookup"))
    assert film._tick() > 0


def test_child_loads_extension_when_template_has_the_same_name(monkeypatch):
    import runpy
    import sys
    from pathlib import Path
    from types import SimpleNamespace
    from fresing_render.pccheck import stress

    # Execute just the child script with a dummy draw handler, without
    # adding a window or a timer to the current Blender session.
    view = SimpleNamespace(draw_handler_add=lambda *args: None)
    stub = SimpleNamespace(app=SimpleNamespace(background=True), types=SimpleNamespace(SpaceView3D=view))
    monkeypatch.setitem(sys.modules, "bpy", stub)
    monkeypatch.setattr(sys, "argv", ["orbit_child.py"])
    monkeypatch.delenv("FRESING_ORBIT_OUT", raising=False)
    child = runpy.run_path(str(Path(stress.__file__).with_name("orbit_child.py")))
    template = "bl_app_templates_user.fresing_render"
    extension = "bl_ext.user_default.fresing_render"
    monkeypatch.setitem(sys.modules, template, SimpleNamespace())
    monkeypatch.setitem(sys.modules, extension, SimpleNamespace())
    check = SimpleNamespace(in_window=lambda orbit: orbit.STATE)
    monkeypatch.setitem(sys.modules, extension + ".pccheck.view_rest", check)
    assert child["_rest"]() is child["STATE"]


def test_windows_without_opengl_keeps_picture_and_skips_window(monkeypatch):
    from types import SimpleNamespace
    from fresing_render.pccheck import core, runner, stress, view_rest

    ctx = SimpleNamespace(has_gpu=False)
    monkeypatch.setattr(stress, "orbit_program", lambda: "blender")
    monkeypatch.setattr(view_rest, "sys", SimpleNamespace(platform="win32"))
    monkeypatch.setenv(runner.NO_GPU_ENV, "1")
    with pytest.raises(core.Skipped, match="no graphics card"):
        view_rest.window_program(ctx)
    ctx.has_gpu = True
    assert view_rest.window_program(ctx) == "blender"
    ctx.has_gpu = False
    monkeypatch.delenv(runner.NO_GPU_ENV)
    assert view_rest.window_program(ctx) == "blender"
    monkeypatch.setenv(runner.NO_GPU_ENV, "1")
    monkeypatch.setattr(view_rest, "sys", SimpleNamespace(platform="linux"))
    assert view_rest.window_program(ctx) == "blender"
