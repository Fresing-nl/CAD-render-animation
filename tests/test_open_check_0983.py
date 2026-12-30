"""Task 0983: does a project file open? ``blender/open_check`` (a second Blender in the background) and ``core/blend_file``
(the file's own blocks, when there is no second Blender); what a window remembers of its project when another file does not
open, and a copy saved for the render queue."""
import gzip
import os
import time

import pytest

bpy = pytest.importorskip("bpy")
import fresing_render  # noqa: E402
from fresing_render.blender import backups, open_check, project_lock  # noqa: E402
from fresing_render.core import blend_file  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture(scope="module")
def whole(tmp_path_factory):
    bpy.ops.wm.read_factory_settings(use_empty=False)
    d = tmp_path_factory.mktemp("whole é")
    plain, packed = str(d / "Plain é.blend"), str(d / "Packed.blend")
    bpy.ops.wm.save_as_mainfile(filepath=plain, copy=True, compress=False)
    bpy.ops.wm.save_as_mainfile(filepath=packed, copy=True, compress=True)
    return plain, packed


def cut(path, to, share):
    with open(path, "rb") as f:
        data = f.read()
    with open(to, "wb") as f:
        f.write(data[:int(len(data) * share)])
    return str(to)


def test_whole_files_open_and_cut_ones_do_not(whole, tmp_path):
    for path in whole:
        assert blend_file.problem(path) == ""
        for share in (0.0, 0.01, 0.5, 0.9, 0.999):
            assert blend_file.problem(cut(path, tmp_path / "half.blend", share)), (path, share)
    with open(whole[0], "rb") as f, gzip.open(tmp_path / "old.blend", "wb") as g:       # as Blender 2.x packed them
        g.write(f.read())
    assert blend_file.problem(str(tmp_path / "old.blend")) == ""
    for data in (b"", b"BLENDER", b"BLENDER-v300", b"not a project at all", b"\x00" * 5000, b"\x28\xb5\x2f\xfd" + b"x" * 90):
        (tmp_path / "x.blend").write_bytes(data)
        assert blend_file.problem(str(tmp_path / "x.blend")), data[:20]
    assert blend_file.problem(str(tmp_path / "gone.blend"))


def test_a_second_blender_says_whether_it_opens(whole, tmp_path):
    before = bpy.data.filepath, len(bpy.data.objects)
    assert open_check.problem(whole[0]) == "" and open_check.USED[0] == "blender"
    assert open_check.problem(cut(whole[1], tmp_path / "half é.blend", 0.6))
    assert open_check.USED[0] == "blender"
    assert (bpy.data.filepath, len(bpy.data.objects)) == before


def test_without_a_second_blender_the_blocks_are_read(whole, tmp_path, monkeypatch):
    for command in ([os.path.join(str(tmp_path), "no such program")], ["false"], ["sleep", "5"]):
        monkeypatch.setattr(open_check, "_command", lambda _p, c=command: c)
        monkeypatch.setattr(open_check, "SECONDS", 0.3)
        assert open_check.problem(whole[0]) == "" and open_check.USED[0] == "blocks"
        assert open_check.problem(cut(whole[0], tmp_path / "half.blend", 0.5))


def test_a_file_that_does_not_open_leaves_this_window_its_project(tmp_path, whole):
    """The lock is let go before Blender opens another file; when that fails the project is still open here."""
    a = str(tmp_path / "A.blend")
    bpy.ops.wm.save_as_mainfile(filepath=a)
    taken = []
    keep = project_lock._take
    project_lock._take = taken.append
    try:
        project_lock._STATE.update(path=a, read_only={"path": a, "who": "anna"})
        with pytest.raises(RuntimeError):
            bpy.ops.wm.open_mainfile(filepath=cut(whole[0], tmp_path / "half.blend", 0.4))
        assert bpy.data.filepath == a and taken[-1] == a
        assert project_lock.read_only() == {"path": a, "who": "anna"}, "a read-only project became one to save"
    finally:
        project_lock._take = keep
        project_lock._STATE.update(path="", other=None, read_only=None)


def test_a_copy_for_the_render_queue_is_no_save_of_the_project(tmp_path):
    a = str(tmp_path / "A.blend")
    bpy.ops.wm.save_as_mainfile(filepath=a)
    backups._S["since"], disk = 12.0, backups._S["disk"]
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "queue.blend"), copy=True)
    assert backups._S["since"] == 12.0 and backups._S["disk"] == disk
    time.sleep(0.01)
    bpy.ops.wm.save_mainfile()
    assert backups._S["since"] > 12.0
