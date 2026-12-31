"""The look into the ground through the real render queue (task 0869b): a background Blender opens the saved project and gives
the pictures the app gives – shut at the film's start, open with its layers and marks at the end."""

import os

import bpy
import numpy as np

import queue_wait
import test_ground_cut_app as T
from test_ground_cut_app import registered, sc  # noqa: F401 – the fixtures
from fresing_render.blender import (cameras, ground_cut as C, ground_cut_example as X, ground_cut_styles as ST, queue, render)

SPLIT_FROM = "test_ground_cut_app"


def test_the_queue_gives_the_same_picture(sc, tmp_path):  # noqa: F811
    from mathutils import Matrix
    from PIL import Image

    def pixels(path):                                                             # (a still's draft is drawn at half the size)
        return np.asarray(Image.open(path).convert("RGB").resize((270, 270), Image.BOX), dtype=np.int16)
    a = X.set_up_test(sc, 0.2)
    ST.use_ground(sc, "BEACH")
    ST.use_style(sc, "BOLD")
    C.settings(sc).thicks = True
    cam = cameras.add_camera(sc, "FRONT", 32.0, "Beside the slot")
    eye, look = X.camera_place()
    cam.matrix_world = Matrix.LocRotScale(eye, (look - eye).to_track_quat("-Z", "Y"), None)
    sc.camera = cam
    s = sc.fresing
    s.use_gpu = False
    a.fps, a.out_format, a.out_resolution, a.quality, a.video = "24", "square", "mail", "draft", "PNG"
    a.start_shot = ""
    assert T.animation.bake(sc, a)["warnings"] == []
    s.queue.clear()
    queue.add_job(sc, "ANIMATION", animation=a.name)
    s.queue[0].quality = "draft"
    # A queued still of the shut cut must not fall back to the manual Open slider.
    sc.frame_set(1)
    C.refresh(sc)
    s.out_format, s.out_resolution, s.quality = "square", "preview", "draft"
    assert bpy.ops.fresing.queue_add(kind="STILL") == {"FINISHED"}
    still_id = s.queue[-1].job_id
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "cut.blend"))
    qdir = queue_wait.start(queue, bpy.context)
    queue_wait.until_done(queue, sc)
    queue.sync(sc)
    job = s.queue[0]
    assert job.status == "DONE", (job.message, queue.log_tail(qdir, 40))
    names = sorted(f for f in os.listdir(job.output) if f.endswith(".png"))
    first, last = (pixels(os.path.join(job.output, n)) for n in (names[0], names[-1]))
    assert (np.abs(first - last).max(axis=2) > 30).mean() > 0.05                  # (it opened)
    still = next(j for j in s.queue if j.job_id == still_id)
    assert still.status == "DONE", (still.message, queue.log_tail(qdir, 40))
    shut = pixels(still.output)
    assert (np.abs(shut - first).max(axis=2) > 40).mean() < 0.01
    assert (np.abs(shut - last).max(axis=2) > 40).mean() > 0.05
    sc.frame_set(sc.frame_end)
    C.refresh(sc)
    mine = str(tmp_path / "app.png")
    s.out_format, s.out_resolution = "square", "preview"
    render.render_still(sc, s, "draft", filepath=mine)
    here = pixels(mine)
    assert (np.abs(here - last).max(axis=2) > 40).mean() < 0.01, float((np.abs(here - last).max(axis=2) > 40).mean())
    assert (np.abs(here - first).max(axis=2) > 40).mean() > 0.05
