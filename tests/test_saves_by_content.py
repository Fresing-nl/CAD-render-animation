"""1006e – same length, same date, even the same file number need not mean the same work."""
import os
from pathlib import Path

import pytest

bpy = pytest.importorskip("bpy")
from fresing_render.blender import backups  # noqa: E402
from fresing_render.core import backups as core  # noqa: E402
from test_work_kept_0983 import addon, backup_marks, mark_in, place, save  # noqa: E402,F401


def replace_mark(path, before, after, inplace=False):
    st = path.stat()
    data = path.read_bytes()
    assert len(before) == len(after) and before in data
    other = path if inplace else path.with_suffix(".new")
    other.write_bytes(data.replace(before, after, 1))
    os.utime(other, ns=(st.st_atime_ns, st.st_mtime_ns))
    if not inplace:
        other.replace(path)
    assert (path.stat().st_ino == st.st_ino) == inplace
    assert (path.stat().st_size, path.stat().st_mtime_ns) == (st.st_size, st.st_mtime_ns)


@pytest.mark.parametrize("restore", [True, False])
@pytest.mark.parametrize("inplace", [False, True])
def test_another_save_with_the_same_time_and_size(place, restore, inplace, monkeypatch):  # noqa: F811
    monkeypatch.setattr(bpy.context.preferences.filepaths, "use_file_compression", False)
    path = place / "Job.blend"
    save(path, "mine")
    old = backups.make(force=True)
    bpy.context.scene["mark"] = "last"
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=False)
    bpy.ops.wm.open_mainfile(filepath=str(path))
    replace_mark(path, b"last\0", b"them\0", inplace)
    assert mark_in(str(path)) == "them"
    assert not bpy.data.is_dirty
    if restore:
        backups.restore(old)
        assert bpy.context.scene["mark"] == "mine"
        assert {"them", "last"} <= set(backup_marks(str(path)))
    else:
        save(path, "next")
        assert "them" in backup_marks(str(path))


def test_a_server_setting_the_time_later_keeps_no_extra_copies(place):  # noqa: F811
    path = place / "Job.blend"
    for i in range(4):
        save(path, str(i))
        st = path.stat()
        os.utime(path, ns=(st.st_atime_ns, st.st_mtime_ns + 1_000_000_000))
    assert not backups.project_backups(str(path))


def test_wrong_blend1_is_never_put_back(place, monkeypatch):  # noqa: F811
    monkeypatch.setattr(bpy.context.preferences.filepaths, "use_file_compression", False)
    path = place / "Job.blend"
    bpy.context.scene["mark"] = "last"
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=False)
    backups.before_save(str(path))
    backups.keep_changed(str(path))
    previous = Path(str(path) + "1")
    path.rename(previous)
    replace_mark(previous, b"last\0", b"them\0")
    path.write_bytes(b"BLENDER")
    assert backups._broken_save(str(path))
    assert previous.is_file() and mark_in(str(previous)) == "them"
