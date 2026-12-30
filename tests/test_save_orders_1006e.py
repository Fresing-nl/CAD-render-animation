"""1006e. Run all orders with FRESING_SAVE_ORDERS=300. Each order fits Blender's configured version history."""
import os
import random
import shutil

import pytest

bpy = pytest.importorskip("bpy")
from fresing_render.blender import backups, open_check  # noqa: E402
from fresing_render.core import backups as core, blend_file  # noqa: E402
from test_work_kept_0983 import addon, place  # noqa: E402,F401
from test_work_kept_found_0983 import full_disk  # noqa: E402,F401


class Stopped(BaseException):
    """Simulate a stop that does not run the recovery path for an ordinary failed open."""


@pytest.mark.parametrize("seed", range(int(os.environ.get("FRESING_SAVE_ORDERS", 5))))
def test_versions_after_every_step(place, seed, monkeypatch, full_disk):  # noqa: F811
    rng = random.Random(seed)
    # The normal block check, followed by an actual open. Avoid starting 300 extra Blenders.
    monkeypatch.setattr(open_check, "_ask_blender", lambda _: None)
    monkeypatch.setattr(bpy.context.preferences.filepaths, "save_version", 8)
    versions, seen = set(), {}
    steps = ["save", "save as", "backup", "restore", "undo", "other", "full", "stop", "save", "other"]
    rng.shuffle(steps)
    path = place / "Job.blend"

    def check():
        present = set()
        for f in place.rglob("*.blend*"):
            if not f.is_file() or ".part." in f.name or f.suffix.rstrip("0123456789") != ".blend":
                continue
            digest = core.checksum(f)  # a cache by time and length would hide exactly this fault
            if digest not in seen:
                assert not blend_file.problem(str(f)), (seed, f)
                probe = place / "read.tmp"
                shutil.copyfile(f, probe)  # Blender refuses the open file's own path
                with bpy.data.libraries.load(str(probe)) as (src, _dst):
                    seen[digest], = src.scenes
                probe.unlink()
            present.add(seen[digest])
        assert versions <= present, (seed, steps, versions - present)
        assert not blend_file.problem(str(path))

    def store(name):
        bpy.context.scene.name = name
        assert bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=False) == {"FINISHED"}
        assert not backups.save_failed()
        versions.add(name)
        check()

    store("initial")
    chosen = backups.make(force=True)
    assert chosen
    check()
    for i, action in enumerate(steps):
        mark = f"{action} {i}"
        if action in ("save", "save as"):
            if action == "save as":
                path = place / "Next.blend"
            store(mark)
        elif action == "other":
            # A colleague saves under the same name. Blender rotates its own versions.
            # Our window gets neither their mark nor their save notification.
            old = bpy.context.scene.name
            stamp = path.stat().st_mtime_ns
            bpy.context.scene.name = mark
            with monkeypatch.context() as m:
                m.setitem(backups._S, "saving", True)
                bpy.ops.wm.save_as_mainfile(filepath=str(path), copy=True, compress=False)
            os.utime(path, ns=(stamp, stamp))
            bpy.context.scene.name = old
            versions.add(mark)
        elif action == "undo":
            before = bpy.context.scene.name
            bpy.ops.ed.undo_push(message="before")
            bpy.context.scene.name = mark
            bpy.ops.ed.undo_push(message="after")
            assert bpy.ops.ed.undo() == {"FINISHED"}
            assert bpy.context.scene.name == before
        elif action == "backup":
            bpy.context.scene.name = mark
            assert backups.make(force=True)
            versions.add(mark)
        elif action == "restore":
            bpy.context.scene.name = mark
            assert backups.restore(chosen) == str(path)
            assert bpy.context.scene.name == "initial"
            versions.add(mark)
        elif action == "full":
            full_disk(10000)
            try:
                with pytest.raises(RuntimeError):
                    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=False)
            finally:
                full_disk(-1)
        elif action == "stop":
            # Interrupt Restore immediately before replacement or immediately after, then reopen from disk.
            def stop(*args):
                raise Stopped

            with monkeypatch.context() as m:
                if rng.randrange(2):
                    m.setattr(core, "rename_soon", stop)
                else:
                    m.setattr(backups, "_open", stop)
                with pytest.raises(Stopped):
                    backups.restore(chosen)
            bpy.ops.wm.open_mainfile(filepath=str(path))
        check()
