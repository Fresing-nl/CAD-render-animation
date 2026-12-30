"""1013e. A saved project must never be another copy of this PC's render queue."""
from pathlib import Path

import pytest

bpy = pytest.importorskip("bpy")
from fresing_render.blender import backups, queue, server_link  # noqa: E402
from fresing_render.core import queue_store as qs  # noqa: E402
from test_queue_pc_safety import addon, new_project, store  # noqa: E402,F401


def test_waiting_jobs_survive_busy_store_failed_save_and_undo(tmp_path, store, monkeypatch):
    a = new_project(tmp_path, "Alpha")
    first = queue.add_job(a, "STILL", shot="Front").job_id
    snap = queue.snapshot(a)
    b = new_project(tmp_path, "Beta")
    last = queue.add_job(b, "STILL", shot="Top").job_id
    b.fresing.queue_index = 0
    queue.schedule(b, 3600)
    expected = qs.read(store)["jobs"]

    def busy(*args):
        raise qs.Busy("Busy")

    with monkeypatch.context() as m:
        m.setattr(qs, "view", busy)
        backups.write_copy(str(tmp_path / "backup.blend"))
        blocked = tmp_path / "file"
        blocked.touch()
        with pytest.raises(RuntimeError):
            bpy.ops.wm.save_as_mainfile(filepath=str(blocked / "copy.blend"), copy=True)
        assert [j.job_id for j in b.fresing.queue] == [first, last]
        assert b.fresing.queue_index == 0
    queue.refresh(b)
    assert qs.read(store)["jobs"] == expected
    assert Path(snap).is_file() and queue.delay_pending()
    bpy.ops.ed.undo_push(message="before")
    b.name = "Changed"
    bpy.ops.ed.undo_push(message="after")
    bpy.ops.wm.save_mainfile()
    assert bpy.ops.ed.undo() == {"FINISHED"}
    assert bpy.ops.ed.redo() == {"FINISHED"}
    bpy.ops.wm.open_mainfile(filepath=str(tmp_path / "Alpha/Alpha.blend"))
    queue.refresh(bpy.context.scene)
    assert [(j.job_id, j.status) for j in bpy.context.scene.fresing.queue] == [(first, "WAITING"), (last, "WAITING")]
    assert qs.read(store)["jobs"] == expected


def test_every_copy_is_private_in_both_directions(tmp_path, store, monkeypatch):
    names = ("Violet713", "Amber829")
    paths = {}
    markers = {}
    for name in names:
        scene = new_project(tmp_path, name)
        paths[name] = Path(bpy.data.filepath)
        markers[name] = (name, f"View_{name}", f"Camera_{name}")
        queue.add_job(scene, "STILL", shot=markers[name][1], camera=markers[name][2])
    monkeypatch.setattr(server_link, "is_set_up", lambda: True)
    leaks = []
    for name, other in (names, names[::-1]):
        bpy.ops.wm.open_mainfile(filepath=str(paths[name]))
        scene = bpy.context.scene
        assert [r.camera for r in scene.fresing.queue] == [markers[n][2] for n in names]
        folder = paths[name].parent
        bpy.ops.wm.save_mainfile(compress=False)
        backups.write_copy(str(folder / "backup.blend"))
        bpy.ops.wm.save_as_mainfile(filepath=str(folder / "colleague.blend"), copy=True, compress=False)
        bpy.ops.wm.save_as_mainfile(filepath=str(folder / "renamed.blend"), compress=False)
        scene.name = "Changed"
        backups.write_copy(str(folder / "changed.blend"))
        snapshot = Path(queue.snapshot(scene))
        queue.save_copy(scene, str(folder / "server.blend"))
        assert (folder / ("server.blend" + queue.OUTSIDE)).is_file()
        bpy.data.libraries.write(str(folder / "clipboard.blend"), {scene}, compress=False)
        for path in [*folder.glob("*.blend*"), snapshot, Path(str(snapshot) + queue.OUTSIDE)]:
            data = path.read_bytes()
            for word in markers[other]:
                if word.encode() in data:
                    leaks.append((name, path.name, word))
        assert len(scene.fresing.queue) == 2
    assert not leaks
    assert len(qs.read(store)["jobs"]) == 2
    queue.use_store("", pc=False)
    for path in paths.values():
        bpy.ops.wm.open_mainfile(filepath=str(path.parent / "colleague.blend"))
        assert not bpy.context.scene.fresing.queue
