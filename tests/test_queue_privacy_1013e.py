"""1013e. A saved project must never be another copy of this PC's render queue."""
from pathlib import Path

import pytest

bpy = pytest.importorskip("bpy")
from fresing_render.blender import backups, queue, server_link  # noqa: E402
from fresing_render.core import blend_file, queue_store as qs  # noqa: E402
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
        markers[name] = (name, f"View{len(paths)}765", f"Camera{len(paths)}321")
        queue.add_job(scene, "STILL", shot=markers[name][1], camera=markers[name][2])
    monkeypatch.setattr(server_link, "is_set_up", lambda: True)
    leaks = []
    for name, other in (names, names[::-1]):
        bpy.ops.wm.open_mainfile(filepath=str(paths[name]))
        scene = bpy.context.scene
        assert [r.camera for r in scene.fresing.queue] == [markers[n][2] for n in names]
        folder = paths[name].parent
        assert bpy.ops.fresing.save("EXEC_DEFAULT") == {"FINISHED"}
        bpy.ops.wm.save_mainfile(compress=False)
        backups.write_copy(str(folder / "backup.blend"))
        bpy.ops.wm.save_as_mainfile(filepath=str(folder / "copy.blend"), copy=True, compress=False)
        assert bpy.ops.fresing.save_copy(filepath=str(folder / "colleague.blend"), travel="anyway") == {"FINISHED"}
        bpy.ops.wm.save_as_mainfile(filepath=str(folder / "renamed.blend"), compress=False)
        scene.name = "Changed"
        backups.write_copy(str(folder / "changed.blend"))
        snapshot = Path(queue.snapshot(scene))
        queue.save_copy(scene, str(folder / "server.blend"))
        assert (folder / ("server.blend" + queue.OUTSIDE)).is_file()
        bpy.data.libraries.write(str(folder / "clipboard.blend"), {scene}, compress=False)
        for path in [*folder.glob("*.blend*"), snapshot, Path(str(snapshot) + queue.OUTSIDE)]:
            # Backups and Save Copy can be compressed. Inspect the actual blocks.
            with path.open("rb") as file:
                data = blend_file._stream(file).read()
            if path.suffix != ".json":
                assert data.startswith(b"BLENDER")
            for word in (*markers[other], *markers[name][1:]):
                if word.encode() in data:
                    leaks.append((name, path.name, word))
        assert len(scene.fresing.queue) == 2
    assert not leaks
    assert len(qs.read(store)["jobs"]) == 2
    queue.use_store("", pc=False)
    for path in paths.values():
        bpy.ops.wm.open_mainfile(filepath=str(path.parent / "colleague.blend"))
        assert not bpy.context.scene.fresing.queue


def test_old_mirror_in_two_scenes_busy_open_and_another_pc(tmp_path, store, monkeypatch):
    scene = new_project(tmp_path, "Home")
    path = Path(bpy.data.filepath)
    # Write an old-style project with real RNA rows, including one in an inactive scene.
    with monkeypatch.context() as m:
        m.setattr(queue, "before_save", lambda: None)
        for sc in (scene, bpy.data.scenes.new("Second")):
            job = sc.fresing.queue.add()
            job.project = str(tmp_path / "OldForeign713.blend")
            job.shot, job.camera = "OldView194", "OldCamera918"
            job.job_id = "old-job"
        bpy.ops.wm.save_mainfile(compress=False)
    markers = (b"OldForeign713", b"OldView194", b"OldCamera918")
    assert all(word in path.read_bytes() for word in markers)
    scene.fresing.queue.clear()
    waiting = queue.add_job(scene, "STILL", shot="NewView428").job_id

    def busy(*args):
        raise qs.Busy("Busy")

    with monkeypatch.context() as m:
        m.setattr(qs, "view", busy)
        bpy.ops.wm.open_mainfile(filepath=str(path))
        assert not any(sc.fresing.queue for sc in bpy.data.scenes)
        bpy.ops.wm.save_mainfile(compress=False)
    queue.refresh(bpy.context.scene)
    assert [r.job_id for r in bpy.context.scene.fresing.queue] == [waiting]
    assert not any(word in path.read_bytes() for word in markers)
    other = str(tmp_path / "other" / "queue.json")
    queue.use_store(other)
    bpy.ops.wm.open_mainfile(filepath=str(path))
    assert not bpy.context.scene.fresing.queue and not qs.read(other)["jobs"]
    assert [r["id"] for r in qs.read(store)["jobs"]] == [waiting]


def test_project_only_survives_first_save_copy_and_move(tmp_path, store):
    queue.use_store("", pc=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    job = queue.add_job(bpy.context.scene, "STILL", shot="OwnView134").job_id
    assert bpy.context.scene.fresing.queue[0].project == queue.project_ident()
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "one.blend"))
    # Older files could also have explicit project paths and another project's jobs.
    jobs = bpy.context.scene.fresing.queue
    jobs[0].project = bpy.data.filepath
    foreign = jobs.add()
    foreign.project = str(tmp_path / "Foreign392.blend")
    foreign.shot = "ForeignView711"
    copy = tmp_path / "copy.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(copy), copy=True)
    moved = copy.rename(tmp_path / "moved.blend")
    bpy.ops.wm.open_mainfile(filepath=str(moved))
    assert [(j.shot, j.job_id) for j in bpy.context.scene.fresing.queue] == [("OwnView134", job)]
    assert bpy.context.scene.fresing.queue[0].project == str(moved)
    assert not qs.read(store)["jobs"]


def test_switch_scene_then_save_and_refresh_cannot_remove_a_waiting_job(tmp_path, store):
    scene = new_project(tmp_path, "Home")
    waiting = queue.add_job(scene, "STILL").job_id
    other = bpy.data.scenes.new("Other")
    bpy.context.window.scene = other
    bpy.ops.wm.save_mainfile()
    queue.refresh(other)
    assert [j["id"] for j in qs.read(store)["jobs"]] == [waiting]
    assert [j.job_id for j in other.fresing.queue] == [waiting]


def test_real_undo_of_add_and_remove_after_saving(tmp_path, store):
    scene = new_project(tmp_path, "Home")
    initial = queue.add_job(scene, "STILL", shot="First").job_id
    bpy.ops.ed.undo_push(message="one")
    added = queue.add_job(scene, "STILL", shot="Second").job_id
    bpy.ops.ed.undo_push(message="two")
    bpy.ops.wm.save_mainfile()
    assert bpy.ops.ed.undo() == {"FINISHED"}
    assert [r["id"] for r in qs.read(store)["jobs"]] == [initial]
    assert bpy.ops.ed.redo() == {"FINISHED"}
    assert [r["id"] for r in qs.read(store)["jobs"]] == [initial, added]
    bpy.context.scene.fresing.queue_index = 1
    assert bpy.ops.fresing.queue_remove() == {"FINISHED"}
    bpy.ops.ed.undo_push(message="remove")
    backups.write_copy(str(tmp_path / "after.blend"))
    assert [r["id"] for r in qs.read(store)["jobs"]] == [initial]
    assert bpy.ops.ed.undo() == {"FINISHED"}
    assert [r["shot"] for r in qs.read(store)["jobs"]] == ["First", "Second"]


def test_undo_of_an_edit_keeps_the_waiting_shot_in_step(tmp_path, store):
    scene = new_project(tmp_path, "Home")
    queue.add_job(scene, "STILL", shot="First")
    bpy.ops.ed.undo_push(message="before")
    scene.fresing.queue[0].shot = "Renamed"
    queue.refresh(scene)
    bpy.ops.ed.undo_push(message="after")
    bpy.ops.wm.save_mainfile()
    assert qs.read(store)["jobs"][0]["shot"] == "Renamed"
    assert bpy.ops.ed.undo() == {"FINISHED"}
    assert qs.read(store)["jobs"][0]["shot"] == "First"
    assert bpy.ops.ed.redo() == {"FINISHED"}
    assert qs.read(store)["jobs"][0]["shot"] == "Renamed"


def test_undo_of_unrelated_work_keeps_job_added_in_another_window(tmp_path, store):
    scene = new_project(tmp_path, "Home")
    bpy.ops.ed.undo_push(message="before")
    scene.name = "Changed"
    bpy.ops.ed.undo_push(message="after")
    qs.edit(store, lambda d: qs.add(d, {"id": "second", "project": bpy.data.filepath, "shot": "Side"}))
    queue.pull(scene, force=True)
    assert scene.fresing.queue[0].job_id == "second"
    bpy.ops.wm.save_mainfile()
    assert bpy.ops.ed.undo() == {"FINISHED"}
    queue.refresh(bpy.context.scene)
    assert [r["id"] for r in qs.read(store)["jobs"]] == ["second"]
    assert [r.job_id for r in bpy.context.scene.fresing.queue] == ["second"]
