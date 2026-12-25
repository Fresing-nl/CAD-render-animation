"""Task 0849 in Blender: the queue's video and its frames on a disk that gets full – the job stops with the reason, keeps
what is whole and goes on; a broken frame is rendered again; the room is said before; the 3D page's copy that failed."""

import errno
import json
import os
import subprocess
import sys

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
import numpy as np  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import locations, ops_web3d, queue  # noqa: E402
from fresing_render.core import picture_file as P, video_file as V  # noqa: E402

GB = 1024 ** 3


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture()
def scene(tmp_path):
    """A small film: a camera, a world, 12 frames of noise at 24 fps."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    s = sc.fresing
    s.out_folder, s.use_gpu = str(tmp_path / "out"), False
    os.makedirs(s.out_folder)
    sc.camera = bpy.data.objects.new("C", bpy.data.cameras.new("C"))
    sc.collection.objects.link(sc.camera)
    assert bpy.ops.fresing.anim_add() == {"FINISHED"}
    a = s.animations[s.animations_index]
    b = a.blocks.add()
    b.kind, b.start, b.duration = "CAMERA", 0.0, 0.5
    a.fps, a.out_resolution, a.quality, a.video = "24", "preview", "draft", "MP4"
    return sc


def _job(sc):
    a = sc.fresing.animations[sc.fresing.animations_index]
    j = queue.add_job(sc, "ANIMATION", animation=a.name, quality="draft")
    return {"id": j.job_id, "kind": "ANIMATION", "shot": "", "camera": "", "animation": a.name, "quality": "draft",
            "out_dir": sc.fresing.out_folder, "label": j.label, "watermark": False, "scale": 0.25, "piece": []}


@pytest.fixture()
def quick(monkeypatch):
    """Frames of noise written at once instead of rendered (``done`` = which)."""
    done = []

    def frame(scene, setup, f, final, say=None):
        w, h = setup["size"].width, setup["size"].height
        img = bpy.data.images.new("n", w, h)
        img.pixels.foreach_set(np.random.default_rng(f).random(w * h * 4, dtype=np.float32))
        img.filepath_raw, img.file_format = final, "PNG"
        img.save()
        bpy.data.images.remove(img)
        done.append(f)
        return 0.01, 0.0
    monkeypatch.setattr(queue, "_render_frame", frame)
    return done


def _frames(sc):
    folder = next(e.path for e in os.scandir(sc.fresing.out_folder) if e.is_dir())
    return folder, sorted(f for f in os.listdir(folder) if queue._frame_number(f))


def _run(sc, job, said=None):
    return queue.run_job(sc, job, lambda pct, msg: said.append(msg) if said is not None else None, lambda: False)


def test_a_broken_frame_is_rendered_again_and_the_film_plays(scene, quick):
    job = _job(scene)
    film = _run(scene, job)
    n = len(quick)
    assert V.check(film, n, 24)["frames"] == n >= 12
    folder, names = _frames(scene)
    assert "_video" not in os.listdir(folder)
    cut = os.path.join(folder, names[4])                  # as an older version left it on a full disk
    data = open(cut, "rb").read()
    open(cut, "wb").write(data[:len(data) // 2])
    open(os.path.join(folder, names[7]), "wb").close()
    quick.clear()
    said = []
    assert _run(scene, job, said) == film
    assert quick == [5, 8] and "2 broken frames are rendered again" in said
    assert V.check(film, n, 24)["frames"] == n


def test_a_full_disk_stops_the_job_with_the_reason_and_it_goes_on(scene, quick, monkeypatch):
    job = _job(scene)
    free = P.free_space
    monkeypatch.setattr(V, "free_space", lambda p: 1000 if len(quick) >= 5 else free(p))
    keep = os.fsync

    def full(fd):
        raise OSError(errno.ENOSPC, "No space left on device")
    monkeypatch.setattr(os, "fsync", full)                # (only the trial before a frame flushes here)
    with pytest.raises(queue.Stopped, match="the disk is full.*frames made so far are kept.*goes on where it stopped"):
        _run(scene, job)
    assert quick == [1, 2, 3, 4, 5]
    assert all(queue._frame_number(f) for f in os.listdir(_frames(scene)[0]) if f.startswith(("frame", ".fr")))
    monkeypatch.setattr(os, "fsync", keep)
    monkeypatch.setattr(V, "free_space", free)
    quick.clear()
    V.check(_run(scene, job))
    assert quick[0] == 6


def test_a_share_that_says_no_room_and_takes_files_renders_all_the_same(scene, quick, monkeypatch):
    monkeypatch.setattr(V, "free_space", lambda p: 0)
    V.check(_run(scene, _job(scene)))
    assert not [f for f in os.listdir(_frames(scene)[0]) if f.startswith(".fr")]


def test_a_frame_that_a_virus_scan_holds_for_a_moment_is_tried_again(scene, monkeypatch):
    setup = queue._setup_animation(scene, dict(_job(scene), scale=0.5), lambda *a: None)
    final, real, tries = os.path.join(scene.fresing.out_folder, "frame_0001.png"), os.replace, []

    def held(a, b):
        tries.append(b)
        if len(tries) < 4:
            raise PermissionError(errno.EACCES, "in use", b)
        return real(a, b)
    monkeypatch.setattr(os, "replace", held)
    queue._render_frame(scene, setup, 1, final)
    assert tries == [final] * 4 and P.check(final)


def test_a_film_that_is_open_in_a_player_stays_and_the_job_says_so(scene, quick, monkeypatch):
    job = _job(scene)
    film = _run(scene, job)
    before, real = open(film, "rb").read(), os.replace

    def held(a, b):
        if b == film:
            raise PermissionError(errno.EACCES, "in use", b)
        return real(a, b)
    monkeypatch.setattr(os, "replace", held)
    monkeypatch.setattr(P, "PAUSE", 0.0)
    second = _run(scene, job)
    assert second == film[:-4] + "_002.mp4" and V.check(second) and open(film, "rb").read() == before
    assert queue.NAME_NOTE == [os.path.basename(film) + " is open in another program"]


def test_a_frame_cut_off_while_it_is_written_is_never_done(scene, monkeypatch):
    """The real render: a file that ends early, on a disk that has room and on one that has none."""
    resource = pytest.importorskip("resource")
    job = _job(scene)
    setup = queue._setup_animation(scene, dict(job, scale=0.5), lambda *a: None)
    final = os.path.join(scene.fresing.out_folder, "frame_0001.png")
    old = resource.getrlimit(resource.RLIMIT_FSIZE)
    for room, kind in ((GB, P.Broken), (0, OSError)):
        monkeypatch.setattr(V, "free_space", lambda p: room)
        resource.setrlimit(resource.RLIMIT_FSIZE, (300, old[1]))
        try:
            with pytest.raises(kind) as err:
                queue._render_frame(scene, setup, 1, final)
        finally:
            resource.setrlimit(resource.RLIMIT_FSIZE, old)
        assert os.listdir(scene.fresing.out_folder) == []
    assert P.words(err.value) == P.FULL
    queue._render_frame(scene, setup, 1, final)
    assert P.check(final) == (setup["size"].width, setup["size"].height)


def test_a_cut_off_video_is_never_made_and_the_older_one_stays(scene, quick, monkeypatch):
    resource = pytest.importorskip("resource")
    film = _run(scene, _job(scene))
    before = open(film, "rb").read()
    folder, names = _frames(scene)
    n = len(names)
    old = resource.getrlimit(resource.RLIMIT_FSIZE)
    resource.setrlimit(resource.RLIMIT_FSIZE, (len(before) // 3, old[1]))
    try:
        with pytest.raises(RuntimeError):
            queue.encode_mp4(folder, film, 240, 136, 24, last=n)
        monkeypatch.setattr(V, "free_space", lambda p: 0)
        with pytest.raises(OSError) as err:
            queue.encode_mp4(folder, film, 240, 136, 24, last=n)
    finally:
        resource.setrlimit(resource.RLIMIT_FSIZE, old)
    assert P.words(err.value) == P.FULL
    assert open(film, "rb").read() == before and "_video" not in os.listdir(folder)
    assert not [s for s in bpy.data.scenes if s.name.startswith("FR encode")]


def test_the_room_is_said_before_and_while_it_renders(scene, quick, monkeypatch):
    job = _job(scene)
    assert queue.room_words(scene) == ""
    monkeypatch.setattr(V, "free_space", lambda p: 20 * 1024 ** 2)
    words = queue.room_words(scene)
    assert words.startswith("The videos may not fit on ") and words.endswith(" MB needed, 20 MB free")
    assert queue.room_words(scene, {"another"}) == ""
    monkeypatch.setattr(V, "FRAME_BYTES", 500.0)
    said = []
    V.check(_run(scene, job, said))                       # a warning, never a block
    assert any(m.startswith("Room on ") for m in said)
    from fresing_render.core import queue_words
    monkeypatch.setattr(queue, "_size_of", lambda p: 50 * 1024 ** 2)
    quick.clear()
    for f in _frames(scene)[1]:
        os.remove(os.path.join(_frames(scene)[0], f))
    said.clear()
    _run(scene, job, said)
    line = next(m for m in said if m.startswith("Frame 2 "))
    assert "needed, 20 MB free" in line and queue_words.left_from_message(line) is not None


def test_a_failed_copy_of_the_3d_page_is_said_in_the_window(scene, tmp_path, monkeypatch):
    page = tmp_path / "page.html"
    page.write_text("x")
    out = {"path": str(page), "html": str(page), "text": "1 MB"}
    monkeypatch.setattr(locations, "also_dir", lambda sc: str(tmp_path / "Server"))
    monkeypatch.setattr(locations, "also_name", lambda: "Server")
    kind, msg = ops_web3d._done(scene, out)
    assert kind == {"INFO"} and msg.endswith("; a copy went to Server")

    def refuse(src, folder):
        raise OSError(28, "No space left on device", folder)
    monkeypatch.setattr(locations.L, "copy_output", refuse)
    kind, msg = ops_web3d._done(scene, out)
    assert kind == {"WARNING"} and msg.endswith("; the copy to Server failed: the disk is full")
    assert "the copy to Server failed: the disk is full" in ops_web3d.web3d.settings(scene).last_text


def test_the_renderer_tells_the_app_why(scene, tmp_path):
    """The renderer itself, on a disk with no room (what it asks and what it tries both say so)."""
    job = _job(scene)
    blend, qdir = str(tmp_path / "p.blend"), str(tmp_path / "q")
    os.makedirs(qdir)
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    with open(os.path.join(qdir, "queue.json"), "w", encoding="utf-8") as fh:
        json.dump({"jobs": [dict(job, blend=blend)], "when_done": "shutdown"}, fh)
    runner = queue.RUNNER
    code = ("import sys, runpy; sys.path.insert(0, %r); from fresing_render.core import video_file as V; "
            "V.free_at = lambda folder: 0; import os, errno\n"
            "def full(fd): raise OSError(errno.ENOSPC, 'No space left on device')\n"
            "os.fsync = full; sys.argv = [%r, %r, 'fresing_render']; runpy.run_path(%r, run_name='__main__')"
            % (os.path.dirname(os.path.dirname(runner)), runner, qdir, runner))
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=240)
    st = json.load(open(os.path.join(qdir, "status.json"), encoding="utf-8"))["jobs"][job["id"]]
    assert st["status"] == "STOPPED" and st["message"].startswith("Stopped: the disk is full ("), (st, r.stdout[-2000:])
    assert "the PC stays on" in r.stdout
