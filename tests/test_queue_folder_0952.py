"""Task 0952: a film goes on after its project got another name or place, and an older picture never stays beside new ones.

The folder of a film's pictures is named after the project: the first Save (or a Save As) after a start sent Render again
into another folder, and every picture was made once more. And one that could not be removed stayed there, while the text that
says what the pictures show was written as if they were all new."""

import errno
import math
import os

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, joints, queue  # noqa: E402
from fresing_render.core import picture_file  # noqa: E402
from fresing_render.core import queue_store as qs  # noqa: E402
from queue_small import small_frames  # noqa: E402
import queue_wait  # noqa: E402
from test_queue_pc_safety import new_project, store  # noqa: E402,F401

SPLIT_FROM = "test_queue_pc_safety"
FRAMES = 4


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def stamps(folder) -> dict:
    return {n: os.stat(os.path.join(folder, n)).st_mtime_ns for n in sorted(os.listdir(folder))}


def folders(out, job) -> list[str]:
    return sorted(e.path for e in os.scandir(out) if e.is_dir() and e.name.endswith("_" + job))


def test_a_film_goes_on_under_its_new_name(tmp_path, store, monkeypatch):  # noqa: F811
    small_frames(monkeypatch, 0.1)
    sc = new_project(tmp_path, "crane", save=False, model=True)
    s = sc.fresing
    s.use_gpu, s.quality = False, "draft"
    boom = next(o for o in sc.objects if o.get("fr_name") == "BOOM.ASM")
    j = joints.create(sc, "ROTATE", [boom], (0.1, 0.3, 0.4), (0, 1, 0))
    a = s.animations.add()
    a.name, a.fps, a.tail, a.quality, a.video, a.out_resolution = "Up", "25", 0.0, "draft", "PNG", "preview"
    b = a.blocks.add()
    b.kind, b.joint, b.start, b.duration, b.to_angle = "JOINT", j.name, 0.0, (FRAMES - 1) / 25, math.radians(40)
    animation.bake(sc, a)
    bpy.ops.object.camera_add(location=(4, -4, 3), rotation=(1.1, 0, 0.8))
    sc.camera = bpy.context.object
    job = queue.add_job(sc, "ANIMATION", animation="Up", quality="draft").job_id

    def run():
        sc = bpy.context.scene
        queue_wait.start(queue, bpy.context)
        assert queue_wait.until_done(queue, sc), queue.log_tail(sc)
        queue.sync(sc)
        queue.pull(sc, force=True)
        row = next(r for r in sc.fresing.queue if r.job_id == job)
        assert row.status == "DONE", (row.message, queue.log_tail(sc))
        return row.output

    def stopped(folder, *frames):
        """As after a Stop: some pictures are not there yet, the job was started and has not ended well."""
        for f in frames:
            os.remove(os.path.join(folder, f"frame_{f:04d}.png"))

        def change(d):
            d["run"] = {}                         # (that renderer has ended; its own files say "done")
            qs.find(d, job).update(status="STOPPED", message="Stopped")
        qs.edit(store, change)

    def named(path, out):
        """The project gets this name, the app is closed and opened again, Render again."""
        bpy.ops.wm.save_as_mainfile(filepath=str(path))
        bpy.context.scene.fresing.out_folder = str(out)
        bpy.ops.wm.save_mainfile()
        queue._RUNS.clear()
        bpy.ops.wm.open_mainfile(filepath=str(path))
        sc = bpy.context.scene
        queue.on_load(sc)
        queue.pull(sc, force=True)
        assert queue.again(sc, job)

    out = s.out_folder
    first = run()
    assert folders(out, job) == [first] and len(os.listdir(first)) == FRAMES + 1
    stopped(first, 3, 4)
    before = stamps(first)
    # the first Save: another name, and its pictures go to another place
    (tmp_path / "work").mkdir()
    named(tmp_path / "work" / "tower.blend", tmp_path / "work" / "renders")
    second = run()
    assert os.path.dirname(second) == str(tmp_path / "work" / "renders") and os.path.basename(second).startswith("tower_")
    now = stamps(second)
    assert len(now) == FRAMES + 1
    assert [n for n in before if n.startswith("frame_") and now[n] != before[n]] == []       # none was made twice
    assert stamps(first) == before                                                            # and nothing is written there
    # Save As, in the same place: all of them are there already
    stopped(second)
    named(tmp_path / "work" / "tower v2.blend", tmp_path / "work" / "renders")
    third = run()
    assert third != second and os.path.dirname(third) == os.path.dirname(second)
    assert {n: t for n, t in stamps(third).items() if n.startswith("frame_")} \
        == {n: t for n, t in now.items() if n.startswith("frame_")}
    assert stamps(second) == now
    # another film by now (its joint goes further): nothing of the old one comes along, the old one stays as it is
    stopped(third)
    sc = bpy.context.scene
    sc.fresing.animations["Up"].blocks[0].to_angle = math.radians(60)
    then = stamps(third)
    named(tmp_path / "work" / "tower v3.blend", tmp_path / "work" / "renders")
    fourth = run()
    assert not {t for n, t in stamps(fourth).items()} & set(then.values()) and len(stamps(fourth)) == FRAMES + 1
    assert stamps(third) == then


def film(folder, print_, frames=(1, 2, 3)):
    os.makedirs(folder)
    for f in frames:
        with open(os.path.join(folder, f"frame_{f:04d}.png"), "w") as fh:
            fh.write(f"{os.path.basename(folder)} {f}")
    with open(os.path.join(folder, "fingerprint.txt"), "w") as fh:
        fh.write(print_ + "\n")


@pytest.mark.parametrize("links", [True, False])
def test_only_this_films_own_pictures_come(tmp_path, monkeypatch, links):
    """Its number and the text of what they show say so; also on a drive that knows no second names."""
    if not links:
        def refuse(*_a, **_k):
            raise OSError(errno.EPERM, "no links here")
        monkeypatch.setattr(os, "link", refuse)
    a, b = str(tmp_path / "a"), str(tmp_path / "b")
    film(os.path.join(a, "old_Up_64x36_draft_job1"), "same")
    film(os.path.join(a, "older_Up_64x36_draft_job1"), "other", (1, 2, 3, 4))
    film(os.path.join(a, "old_Up_64x36_draft_job2"), "same", (1, 2, 3, 4))
    os.makedirs(os.path.join(a, "text_missing_job1"))
    open(os.path.join(a, "text_missing_job1", "frame_0004.png"), "w").close()
    now = os.path.join(b, "new_Up_64x36_draft_job1")
    film(now, "same", (2,))
    job = {"id": "job1", "out_dir": b, "dirs": [a, b, str(tmp_path / "gone")]}
    assert queue.bring_frames(job, now, "same", 1, 4) == 2
    said = {n: open(os.path.join(now, n)).read() for n in os.listdir(now) if n.startswith("frame_")}
    assert said == {"frame_0001.png": "old_Up_64x36_draft_job1 1", "frame_0002.png": "new_Up_64x36_draft_job1 2",
                    "frame_0003.png": "old_Up_64x36_draft_job1 3"}
    assert not [n for n in os.listdir(now) if n.startswith(".")]
    assert queue._frames_there(job, 1, 4) == 4 and queue._frames_there({"id": "job9", "out_dir": b}, 1, 4) == 0


def test_an_old_picture_that_cannot_be_removed_stops_the_film(tmp_path, monkeypatch):
    folder = str(tmp_path / "crane_Up_64x36_draft_job1")
    film(folder, "before")
    monkeypatch.setattr(picture_file, "PAUSE", 0.001)
    remove, tries = os.remove, []

    def held(path, *a, **k):
        if os.path.basename(path) == "frame_0002.png" and len(tries) < most:
            tries.append(path)
            raise PermissionError(errno.EACCES, "Permission denied", path)
        return remove(path, *a, **k)
    monkeypatch.setattr(os, "remove", held)
    most = 10 ** 6
    with pytest.raises(OSError) as err:
        queue.keep_frames(folder, "after", 3)
    assert "frame_0002.png" in picture_file.words(err.value) and "crane_Up_64x36_draft_job1" in picture_file.words(err.value)
    assert len(tries) > 5                                                     # (a virus scan lets go after a moment)
    assert open(os.path.join(folder, "fingerprint.txt")).read().strip() == "before"        # the next start looks again
    tries.clear()
    most = 3
    queue.keep_frames(folder, "after", 3)
    assert os.listdir(folder) == ["fingerprint.txt"]
    assert open(os.path.join(folder, "fingerprint.txt")).read().strip() == "after"


def test_the_job_says_which_picture(tmp_path, monkeypatch):
    def film_(*_a):
        picture_file.take_away([str(tmp_path / "frame_0002.png")])
    monkeypatch.setattr(picture_file, "PAUSE", 0.001)
    monkeypatch.setattr(queue, "_film", film_)
    queue.render_animation(None, {"out_dir": str(tmp_path)}, None, None)       # (not there: nothing to remove)
    (tmp_path / "frame_0002.png").mkdir()                                      # (cannot be removed as a file)
    with pytest.raises(RuntimeError, match=r"Not finished: the older picture frame_0002\.png .* could not be removed"):
        queue.render_animation(None, {"out_dir": str(tmp_path)}, None, None)
