"""What reaches the renderer after a view or film has changed (0987b)."""

import pytest

bpy = pytest.importorskip("bpy")

from fresing_render.blender import animation, callouts, estimate, material_picker, queue, render, video  # noqa: E402
from fresing_render.core import brand  # noqa: E402
from test_film_piece import addon, scene, _anim, _fake_frames, _job  # noqa: E402,F401
from test_queue_view_0952 import add_view, pictures, queued  # noqa: E402,F401

SPLIT_FROM = "test_film_piece"


def test_two_lenses(scene, tmp_path, monkeypatch):  # noqa: F811
    cam = scene.camera
    cam.data.lens = 35
    first = add_view(scene)
    cam.data.lens = 85
    second = add_view(scene)
    path = str(tmp_path / "copy.blend")
    queue.save_copy(scene, path)
    seen = []

    def still(sc, *_a, **_kw):
        seen.append(sc.camera.data.lens)
        return {"path": "view.png"}
    monkeypatch.setattr(render, "render_still", still)
    for job in (first, second):
        bpy.ops.wm.open_mainfile(filepath=path)
        queue.run_job(bpy.context.scene, job, lambda *_: None, lambda: False)
    assert seen == [35, 85]


@pytest.mark.parametrize("built", [False, True])
def test_two_own_paints(scene, tmp_path, monkeypatch, built):  # noqa: F811
    from fresing_render.blender import prefs
    if prefs.get() is None:
        bpy.context.preferences.addons.new().module = prefs.ADDON_ID
    monkeypatch.setattr(material_picker, "make_picture", lambda *_: None)
    if built:
        animation.bake(scene, _anim(scene))
    g = scene.fresing.groups[0]
    group = g.name
    jobs, keys = [], []
    colours = [(1, 0, 0), (0, 0, 1)]
    for name, rgb in zip(("Red", "Blue"), colours):
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*rgb, 1)
        entry = material_picker.save_from_blender(bpy.context, mat, name, "", str(tmp_path), group=g)
        keys.append(entry.key)
        jobs.append(add_view(scene))
    path = str(tmp_path / "paint.blend")
    queue.save_copy(scene, path)
    seen = []

    def still(sc, *_a, **_kw):
        nodes = bpy.data.materials["FR " + group].node_tree.nodes
        seen.append((sc.fresing.groups[group].mat_key, tuple(nodes["Principled BSDF"].inputs["Base Color"].default_value[:3])))
        return {"path": "view.png"}
    monkeypatch.setattr(render, "render_still", still)
    for job in jobs:
        bpy.ops.wm.open_mainfile(filepath=path)
        queue.run_job(bpy.context.scene, job, lambda *_: None, lambda: False)
    assert seen == list(zip(keys, colours))


@pytest.mark.parametrize("duration", [2, 8])
def test_piece_no_longer_fits(scene, duration, monkeypatch):  # noqa: F811
    a = _anim(scene)
    a.tail, a.blocks[0].duration = 0, 10
    a.piece_on = True
    a.piece_from, a.piece_to = 6, 9
    job = _job(scene, a)
    row = scene.fresing.queue[-1]
    assert queue._frames_of(scene, row) == 72
    monkeypatch.setitem(queue._EXPECT, row.job_id, (queue.time.monotonic(), 72.0))
    assert queue.expected(scene, row) == 72
    a.blocks[0].duration = duration
    assert "no longer fits" in queue.job_facts(scene, row)
    assert queue._frames_of(scene, row) == 0
    assert "no longer fits" in queue.piece_label(row)
    monkeypatch.setattr(estimate, "measure", lambda *_a, **_kw: pytest.fail("measured an invalid piece"))
    assert estimate.video_seconds(scene, a, piece=job["piece"]) is None
    assert queue.expected(scene, row) is None
    for kind in ("ANIMATION", "TEST"):
        with pytest.raises(RuntimeError, match="no longer fits"):
            queue.run_job(scene, dict(job, kind=kind), lambda *_: None, lambda: False)


def test_clip_the_caption_schedule():
    steps = [("Lift", 0, .25), ("Turn", 1.75, 2), ("Down", 2.5, 5)]
    full = brand.plan(brand.Finishing(captions_on=True), 120, 24, steps).captions
    assert full[0].end == 36
    for first, last in [(13, 80), (37, 45), (42, 42), (44, 80), (61, 110)]:
        fin = video.for_piece(brand.Finishing(captions_on=True), first, 24)
        actual = brand.plan(fin, last - first + 1, 24, steps).captions
        assert [(c.text, c.start, c.end) for c in actual] == [
            (c.text, max(first, c.start) - first + 1, min(last, c.end) - first + 1)
            for c in full if c.start <= last and c.end >= first]


def label(sc):
    boom = next(ob for ob in sc.objects if ob.get("fr_name") == "BOOM.ASM")
    sc.fresing.callouts_on = True
    callouts.add(sc, boom, boom.matrix_world.translation, "Boom")


@pytest.mark.parametrize("kind", ["MP4", "PNG"])
def test_one_frame_label(scene, monkeypatch, kind):  # noqa: F811
    a = _anim(scene)
    a.video = kind
    label(scene)
    done, words, finished = [], [], []
    _fake_frames(monkeypatch, done)
    monkeypatch.setattr(video, "finish_picture", lambda path, fin, **kw: finished.append(fin.label_track))
    job = _job(scene, a, "TEST" if kind == "MP4" else "ANIMATION")
    job["piece"] = [1, 1]
    queue.run_job(scene, job, lambda p, text: words.append(text), lambda: False)
    assert done == [1]
    if kind == "MP4":
        assert finished and finished[0][1][0].text == "Boom"
    else:
        assert any("labels" in line.lower() and "PNG" in line for line in words)


def test_track_only_the_piece(scene, monkeypatch):  # noqa: F811
    a = _anim(scene)
    a.tail, a.fps, a.blocks[0].duration = 0, "25", 19.96
    label(scene)
    done, seen, tracks = [], [], []
    _fake_frames(monkeypatch, done)

    def draws(sc, size, seconds, *_):
        seen.append((sc.frame_current, seconds))
        return ["Boom"]

    def encode(*_args, finishing, **_kw):
        tracks.append(finishing.label_track)
        return "film.mp4"

    monkeypatch.setattr(callouts, "draws_at", draws)
    monkeypatch.setattr(queue, "encode_mp4", encode)
    job = _job(scene, a)
    job.update(piece=[51, 61], scale=.12)
    queue.run_job(scene, job, lambda *_: None, lambda: False)
    assert done == list(range(51, 62))
    assert seen == [(f, (f - 1) / 25) for f in done]
    assert list(tracks[0]) == list(range(1, 12))


def test_zoom_measures_again(scene):  # noqa: F811
    cam = scene.camera
    cam.data.lens = 35
    first = estimate.measure(scene, "draft", 384, 216)
    assert first is not None
    assert estimate.measure(scene, "draft", 384, 216) is first
    cam.data.lens = 120
    assert estimate.measure(scene, "draft", 384, 216) is not first


def test_drive_change_is_said(tmp_path, pictures):  # noqa: F811
    import test_drive_app as t
    sc, root = t.fresh("test_crane_a")
    root.location.x = 50
    t.ground("Pad", -20, -20, 20, 20)
    item = t.DR.add(sc, t.trolley(sc), [(0, 0), (12, 0)])
    a, _, got = t.built(sc, item)
    assert not got["warnings"]
    bpy.ops.object.camera_add(location=(4, -4, 3))
    sc.camera = bpy.context.object
    sc.frame_set(266)
    job = add_view(sc)
    path = str(tmp_path / "drive.blend")
    queue.save_copy(sc, path)
    animation.clear_keys(sc)
    t.DR.write(sc, item, t.D.drawn("glide", [(0, 0), (0, 12)]))
    assert not animation.bake(sc, a)["warnings"]
    changed = str(tmp_path / "changed.blend")
    queue.save_copy(sc, changed)
    _, words = queued(path, job, pictures)
    assert not any("changed" in text for text in words)
    _, words = queued(changed, job, pictures)
    assert any("drive" in text.lower() and "changed" in text for text in words)
    assert "drive" in queue.NAME_NOTE[-1].lower()


def test_time_test_keeps_a_caption_still_visible(scene, tmp_path, monkeypatch):  # noqa: F811
    from test_film_stamp_0937 import write_png
    a = _anim(scene)
    a.fin_captions = True
    a.blocks[0].name, a.blocks[0].duration = "Lift", .25
    path = write_png(tmp_path / "look.png", (0, 0, 255), 128)
    actual = []
    build = video.build_sequence

    def sequence(*args, **kw):
        plan = build(*args, **kw)
        actual.extend(c.text for c in plan.captions)
        return plan

    monkeypatch.setattr(video, "build_sequence", sequence)
    assert video.finish_test_frame(scene, a, 13, path, (128, 128))
    assert actual == ["Lift"]
