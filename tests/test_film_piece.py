"""Task 0513 in Blender: the From – to piece (V2) through the queue, the Time test and the file name, the time a Make
says first (V3) and its question, Quick look without a window (V1), 4:5 in the size lists (V8)."""

import os

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
import numpy as np  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, estimate, queue, quick_look  # noqa: E402
from fresing_render.core import estimate as E  # noqa: E402

HERE = os.path.dirname(__file__)
CRANE_A = os.path.join(HERE, "data", "test_crane_a.step")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture()
def scene(tmp_path, monkeypatch):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    monkeypatch.setattr(queue, "_RUNS", {})
    monkeypatch.setattr(queue, "_RUN_IDS", {})
    estimate.forget()
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path)
    sc.fresing.use_gpu = False
    assert bpy.ops.fresing.import_step(filepath=CRANE_A, quality="draft") == {"FINISHED"}
    assert bpy.ops.fresing.camera_add() == {"FINISHED"}
    assert bpy.ops.fresing.anim_add() == {"FINISHED"}
    a = sc.fresing.animations[sc.fresing.animations_index]
    b = a.blocks.add()
    b.kind, b.start, b.duration = "CAMERA", 0.0, 2.0
    a.fps, a.out_resolution, a.out_format, a.quality, a.video = "24", "preview", "upright", "draft", "MP4"
    yield sc
    estimate.forget()


def _anim(sc):
    return sc.fresing.animations[sc.fresing.animations_index]


def test_switching_the_piece_on_fills_from_the_timeline(scene):
    a = _anim(scene)
    scene.frame_start, scene.frame_end = 13, 36
    a.piece_on = True
    assert (a.piece_from, a.piece_to) == (0.5, 1.5)
    assert queue.piece_of(a) == (13, 36)
    a.piece_on = False
    assert queue.piece_of(a) == (0, 0), "off: the whole film"
    scene.frame_start, scene.frame_end = 1, 9999                  # the whole timeline: the whole film
    a.piece_on = True
    assert (a.piece_from, a.piece_to) == (0.0, round(animation.length_seconds(a), 2)) and queue.piece_of(a) == (0, 0)


def test_a_piece_is_its_own_queue_job(scene):
    """The whole film and a piece of it are two different videos: the second click is no copy."""
    a = _anim(scene)
    assert bpy.ops.fresing.queue_add(kind="ANIMATION", name=a.name, start=False) == {"FINISHED"}
    a.piece_on = True
    a.piece_from, a.piece_to = 0.5, 1.5
    assert bpy.ops.fresing.queue_add(kind="ANIMATION", name=a.name, start=False) == {"FINISHED"}
    s = scene.fresing
    assert len(s.queue) == 2
    whole, piece = s.queue[0], s.queue[1]
    assert (whole.piece_first, whole.piece_last) == (0, 0)
    assert (piece.piece_first, piece.piece_last) == (13, 36)
    assert piece.label.endswith("(0.5 – 1.5 s)")
    assert bpy.ops.fresing.queue_add(kind="ANIMATION", name=a.name, start=False) == {"FINISHED"}
    assert len(s.queue) == 2 and s.last_message.startswith("Already in the queue")


def _fake_frames(monkeypatch, done):
    """Every frame a small picture of the job's size, written at once (no render)."""
    def frame(scene, setup, f, final, say=None):
        scene.frame_set(f)
        w, h = setup["size"].width, setup["size"].height
        img = bpy.data.images.new("fr_fake", w, h)
        img.pixels.foreach_set(np.full(w * h * 4, 0.5, dtype=np.float32))
        img.filepath_raw, img.file_format = final, "PNG"
        img.save()
        bpy.data.images.remove(img)
        done.append(f)
        return 0.01, 0.0
    monkeypatch.setattr(queue, "_render_frame", frame)


def _job(sc, a, kind="ANIMATION"):
    job = queue.add_job(sc, kind, animation=a.name, quality="draft")
    return {"id": job.job_id, "kind": kind, "shot": "", "camera": "", "animation": a.name, "quality": "draft",
            "out_dir": sc.fresing.out_folder, "label": job.label, "watermark": False,
            "piece": [job.piece_first, job.piece_last]}


def test_the_queue_renders_only_the_piece_and_names_the_file(scene, monkeypatch):
    a = _anim(scene)
    a.piece_on = True
    a.piece_from, a.piece_to = 0.5, 1.0
    done = []
    _fake_frames(monkeypatch, done)
    path = queue.run_job(scene, _job(scene, a), lambda *x: None, lambda: False)
    assert done == list(range(13, 25)), "frames 13 … 24 = 0.5 – 1.0 s at 24 fps"
    assert path.endswith("_0.5-1.0s.mp4") and os.path.isfile(path)
    clip = bpy.data.movieclips.load(path)
    try:
        assert clip.frame_duration == 12
        assert tuple(clip.size) == (540, 676), "4:5 at the preview size"
    finally:
        bpy.data.movieclips.remove(clip)


def test_the_time_test_counts_only_the_piece(scene, monkeypatch):
    a = _anim(scene)
    a.piece_on = True
    a.piece_from, a.piece_to = 0.5, 1.0
    done = []
    _fake_frames(monkeypatch, done)
    _path, msg = queue.time_test(scene, _job(scene, a, "TEST"), lambda *x: None, lambda: False)
    assert done[0] == 13 and 13 < done[1] <= 24, done
    assert "for 12 frames" in msg


def _speed(monkeypatch, sp):
    calls = []

    def fake(scene, quality, w, h, video=False):
        calls.append((quality, w, h, video))
        return sp
    monkeypatch.setattr(estimate, "measure", fake)
    return calls


class _Op:
    bl_idname = "FRESING_OT_queue_add"
    checked = False


def test_a_make_says_its_time_and_a_long_one_asks(scene, monkeypatch):
    monkeypatch.setenv(estimate.ENV_TEST, "1")
    a = _anim(scene)
    calls = _speed(monkeypatch, E.Speed(setup=2.0, warm=0.5, rate=0.4, tail=0.2))
    make = estimate.Make("VIDEO", "fresing.queue_add", {"kind": "ANIMATION", "name": a.name}, anim=a.name)
    secs = estimate.seconds(scene, make)
    assert calls[-1] == ("draft", 540, 676, True)
    # the piece is cheaper by its share of the frames
    a.piece_on = True
    a.piece_from, a.piece_to = 0.5, 1.0
    assert estimate.seconds(scene, make) < secs / 3
    a.piece_on = False
    asked = []
    monkeypatch.setattr(estimate, "_ask", lambda context, m, s: asked.append(s))
    op = _Op()
    assert estimate.before(op, bpy.context, make) is True and not asked
    said = estimate.said(op.bl_idname)
    assert said == E.words(secs) or (not E.says(secs) and said == "")
    # a slow PC: the same video over an hour asks Start / Make it smaller / Cancel
    _speed(monkeypatch, E.Speed(setup=60.0, warm=30.0, rate=40.0, tail=1.0))
    assert estimate.before(op, bpy.context, make) is False and len(asked) == 1 and asked[0] > E.ASK_VIDEO
    assert estimate.choices(scene, make) == [], "Draft and 540p already; a 3 s film is too short for a piece"
    a.out_resolution, a.quality = "hd", "final"
    got = estimate.choices(scene, make)
    assert [c.key for c in got] == ["DRAFT", "HALF"] and all(c.seconds > 0 for c in got)
    assert estimate.smaller(scene, make, "HALF") == "Size: 540p" and a.out_resolution == "preview"
    assert estimate.smaller(scene, make, "DRAFT") == "Quality: Draft" and a.quality == "draft"
    # the question's Start: not measured again
    op.checked = True
    assert estimate.before(op, bpy.context, make) is True


def test_the_estimate_is_never_stored_in_the_project(scene, monkeypatch):
    monkeypatch.setenv(estimate.ENV_TEST, "1")
    _speed(monkeypatch, E.Speed(setup=2.0, warm=0.5, rate=0.4, tail=0.2))
    a = _anim(scene)
    estimate.before(_Op(), bpy.context, estimate.Make("VIDEO", "fresing.queue_add", anim=a.name))
    words = estimate.last_words("VIDEO:" + a.name)
    assert words.endswith("on this PC")
    for idblock in (scene, a, scene.fresing):
        assert all(words not in str(v) for v in (idblock.get(k) for k in idblock.keys()) if v is not None)


def test_quiet_in_scripts_and_tests(scene, monkeypatch):
    monkeypatch.delenv(estimate.ENV_TEST, raising=False)
    calls = _speed(monkeypatch, E.Speed(setup=60.0, warm=30.0, rate=40.0))
    a = _anim(scene)
    assert estimate.before(_Op(), bpy.context, estimate.Make("VIDEO", "fresing.queue_add", anim=a.name)) is True
    assert calls == [], "a script or a background run measures nothing"


def test_a_real_measurement_is_quick(scene):
    """Two small renders of the camera's picture: seconds, then kept."""
    import time
    before = (scene.render.resolution_x, scene.render.resolution_y, scene.cycles.samples, scene.render.filepath)
    t0 = time.time()
    sp = estimate.measure(scene, "draft", 540, 676, video=True)
    took = time.time() - t0
    assert sp is not None and sp.rate > 0 and sp.setup > 0
    assert took < 30, f"the measurement took {took:.1f} s"
    t0 = time.time()
    assert estimate.measure(scene, "draft", 540, 676, video=True) is sp
    assert time.time() - t0 < 0.5, "measured again although nothing changed"
    after = (scene.render.resolution_x, scene.render.resolution_y, scene.cycles.samples, scene.render.filepath)
    assert after == before, "the measurement put the scene's settings back"


def test_quick_look_needs_a_window(scene):
    with pytest.raises(RuntimeError, match="needs the app's window"):
        quick_look.make(bpy.context, _anim(scene))
    assert quick_look.size_of(_anim(scene)) == (540, 676), "4:5 at 540 px on the short side"
    _anim(scene).out_format = "presentation"
    assert quick_look.size_of(_anim(scene)) == (960, 540)


def test_upright_4_5_is_in_every_size_list(scene):
    s = scene.fresing
    keys = [i.identifier for i in s.bl_rna.properties["out_format"].enum_items]
    assert keys.index("upright") == keys.index("social") + 1, "the picture's list: next to 9:16"
    s.out_format, s.out_resolution = "upright", "hd"
    assert (scene.render.resolution_x, scene.render.resolution_y) == (1080, 1350)
    a = _anim(scene)
    keys = [i.identifier for i in a.bl_rna.properties["out_format"].enum_items]
    assert keys == ["presentation", "square", "upright", "social"], "the video's list: next to 9:16"


def test_make_animation_draws_the_new_rows(scene):
    import sys
    sys.path.insert(0, HERE)
    from test_blender import FakeLayout

    from fresing_render.blender import ui_top
    errors = []
    a = _anim(scene)
    for on in (False, True):
        a.piece_on = on
        ui_top.draw_anim(FakeLayout(errors), bpy.context)
    assert not errors, errors
