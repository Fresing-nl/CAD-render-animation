"""1054f – a flat background must not make Cycles rebuild the machine at every frame."""
import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils
import imbuf

from fresing_render.blender import queue, render
from fresing_render.core import brand
from fresing_render.pccheck.render_speed import Picture


def test_camera_only_keeps_the_mesh(tmp_path):
    bpy.ops.wm.read_factory_settings(use_empty=False)
    addon_utils.enable("cycles", default_set=True)
    scene = bpy.context.scene
    r = scene.render
    r.engine = "CYCLES"
    scene.cycles.samples = 1
    scene.cycles.use_denoising = False
    r.resolution_x, r.resolution_y = 64, 36
    r.film_transparent = r.use_persistent_data = True
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGBA"
    r.image_settings.color_depth = "8"
    setup = dict(composite=True, color=(0.2, 0.3, 0.4))
    copies = []
    for frame in range(1, 4):
        scene.camera.location.x += 0.5
        if frame == 3:
            bpy.data.objects["Cube"].data.vertices[0].co.z += 2
            bpy.data.objects["Cube"].data.update()
        with Picture() as timing:
            queue._render_frame(scene, setup, frame, str(tmp_path / f"{frame}.png"))
        copies.append(timing.copies)
    assert copies[0] and not copies[1] and copies[2], copies
    assert len({(tmp_path / f"{f}.png").read_bytes() for f in range(1, 4)}) == 3


@pytest.mark.parametrize("color", [(0.1, 0.5, 0.95), (0.12345, 0, 1), (0.85, 0.65, 0.25)])
def test_every_alpha_and_channel_matches_image_save(tmp_path, color):
    rgba = np.empty((256, 256, 4), np.uint8)
    rgba[:, :, :3] = np.arange(256)[None, :, None]
    rgba[:, :, 3] = np.arange(256)[:, None]
    src, old, new = (str(tmp_path / name) for name in ("in.png", "old.png", "new.png"))
    brand.write_png(src, rgba)
    render._composite_image(src, color, old, "PNG")
    render._composite_over_color(src, color, new, "PNG")
    a, b = imbuf.load(old), imbuf.load(new)
    assert a.planes == b.planes == 24
    with a.with_buffer() as before, b.with_buffer() as after:
        np.testing.assert_array_equal(np.asarray(before), np.asarray(after))


def test_tiled_picture_times_and_cleanup(monkeypatch):
    from time import perf_counter
    from bpy.app import handlers as h

    before = [list(lst) for lst in (h.render_stats, h.frame_change_pre, h.frame_change_post, h.render_post, h.render_pre)]
    clock = iter(range(10))
    monkeypatch.setattr("time.perf_counter", lambda: next(clock))
    with pytest.raises(RuntimeError, match="stopped"):
        with Picture() as row:
            row.frame()
            row.ready()
            row.stats("Mem: 1M | Synchronizing object | private name", None)
            row.stats("Mem: 1M | Rendered 0/4 Tiles, Sample 0/1", None)
            row.stats("Mem: 1M | Finished", None)
            row.stats("Mem: 1M | Reading full buffer from disk", None)
            row.stats("Mem: 1M | ViewLayer | Denoising", None)
            row.stats("Mem: 1M | ViewLayer | Finishing", None)
            row.finish()
            row.frame()
            row.ready()
            raise RuntimeError("stopped")
    monkeypatch.setattr("time.perf_counter", perf_counter)
    assert row.times == dict(prepare=1, update=1, scene=1, sample=1, denoise=1, write=3, finish=1)
    assert row.synced == 1 and "private name" not in repr(vars(row))
    assert before == [list(lst) for lst in (h.render_stats, h.frame_change_pre, h.frame_change_post, h.render_post, h.render_pre)]


def test_coast_line_keeps_still_and_film_apart(tmp_path, monkeypatch):
    from unittest.mock import Mock
    from fresing_render.pccheck import render_speed
    from fresing_render.pccheck.lines.animation import render_coast

    ctx = Mock(work=str(tmp_path))
    rows = [Picture() for _ in range(11)]
    for i, row in enumerate(rows):
        row.times["scene"] = i if i else 15
        row.copies = int(i < 2)
        if i:
            row.times["gap"] = .001 if i > 1 else 0
    place = Mock()
    measure = Mock(return_value=rows)
    monkeypatch.setattr(render_speed, "place", place)
    monkeypatch.setattr(render_speed, "measure", measure)
    render_coast(ctx)

    ctx.need_gpu.assert_called_once_with()
    place.assert_called_once_with(ctx.fresh.return_value)
    measure.assert_called_once_with(ctx.fresh.return_value, str(tmp_path / "coast_speed"))
    ctx.metric.assert_any_call("4K scene", 15000, "ms")
    ctx.metric.assert_any_call("film scene", 5500, "ms")
    ctx.metric.assert_any_call("film gap", pytest.approx(1), "ms")
    ctx.metric.assert_any_call("film mesh copies", 1)
    ctx.metric.assert_any_call("film total", pytest.approx(5500.9), "ms")
    ctx.picture.assert_called_once()
