"""1055a – large STEP imports and revisions."""
import os

from fresing_render.importer import step_reader as reader


def test_helpers_leave_room_for_the_reader_and_desktop(monkeypatch):
    monkeypatch.delenv("FRESING_IMPORT_WORKERS", raising=False)
    monkeypatch.setattr(os, "process_cpu_count", lambda: 24, raising=False)
    size = 206_000_000
    monkeypatch.setattr(reader, "_free_memory", lambda: 8 * 2**30)
    assert 2 <= reader.worker_count(size) <= 6
    monkeypatch.setattr(reader, "_free_memory", lambda: 5 * 2**30)
    assert reader.worker_count(size) == 0
    monkeypatch.setattr(reader, "_free_memory", lambda: None)
    assert reader.worker_count(size) <= 4
    monkeypatch.setattr(reader, "_free_memory", lambda: 32 * 2**30)
    assert reader.worker_count(size) <= 12


def test_revision_changes_geometry_placement_colour_and_handles_bad_cache(monkeypatch, tmp_path):
    import json
    from pathlib import Path

    import numpy as np
    import pytest
    pytest.importorskip("OCP")
    from fresing_render.importer import step_revision

    monkeypatch.setattr(step_revision, "MIN_BYTES", 1)
    src = Path(__file__).parent / "data" / "test_machine.step"
    a, b, full = [tmp_path / d for d in ("first", "fast", "full")]
    old = reader.read_step(str(src), str(a), workers=0)
    data = src.read_bytes().replace(b"900.,500.,140.", b"915.,500.,140.")
    # All coordinates of the frame's upper face. Keep the same product name.
    left, right = data.index(b"#65 ="), data.index(b"#395 =")
    data = data[:left] + data[left:right].replace(b",50.)", b",55.)") + data[right:]
    rev = tmp_path / "revision.step"
    rev.write_bytes(data.replace(b'0.976000008853', b'0.476000008853'))
    want = reader.read_step(str(rev), str(full), workers=0)
    assert old["nodes"] != want["nodes"] and old["meshes"][0]["bbox"] != want["meshes"][0]["bbox"]

    def compare():
        got = reader.read_step(str(rev), str(b), workers=0, reuse_dir=str(a))
        assert got["nodes"] == want["nodes"]
        assert got["meshes"] == want["meshes"]
        with np.load(b / "meshes.npz") as x, np.load(full / "meshes.npz") as y:
            assert set(x.files) == set(y.files)
            for key in x.files:
                np.testing.assert_array_equal(x[key], y[key])
        return got["stats"]["solids_skipped"]

    assert compare() >= 3
    # An index with missing arrays must not let a temporary shell into the model.
    (a / "meshes.npz").write_bytes(b"broken")
    assert compare() == 0
    (a / step_revision.INDEX).write_text(json.dumps({}))
    assert compare() == 0


def test_index_rejects_shared_geometry_and_notices_units():
    from pathlib import Path
    import pytest
    from fresing_render.importer import step_revision

    data = (Path(__file__).parent / "data" / "test_machine.step").read_bytes()
    keys, _ = step_revision.inspect(data)
    other, _ = step_revision.inspect(data.replace(b"#396 = ( LENGTH_UNIT() NAMED_UNIT(*) SI_UNIT(.MILLI.",
                                                 b"#396 = ( LENGTH_UNIT() NAMED_UNIT(*) SI_UNIT(.CENTI."))
    assert keys["FRAME"] != other["FRAME"]
    with pytest.raises(step_revision.Mismatch):
        step_revision.inspect(data.replace(b"#73 = CARTESIAN_POINT", b"#12 = CARTESIAN_POINT"))
    with pytest.raises(step_revision.Mismatch):
        step_revision.inspect(data.replace(b"END-ISO", b"#9999 = STYLED_ITEM('',(#1200),#67);\nEND-ISO"))


def test_estimate_learns_without_storing_names_and_warns(tmp_path):
    import json
    from fresing_render.importer import step_estimate as e

    (tmp_path / e.HISTORY).write_text(json.dumps([[100, 25, 3000, 1000, 0], [100, 5, 1200, 1000, 1]]))
    rows = e.samples(tmp_path)
    assert e.estimate(100_000_000, 1000, "normal", False, 2**31, rows) == (25, 3000 / 1024, True)
    assert e.estimate(100_000_000, 1000, "normal", True, 2**34, rows)[0] == 5
    assert e.estimate(100_000_000, 1000, "draft", False, 2**34, rows)[0] < 25
    (tmp_path / e.HISTORY).write_bytes(b"partial")
    assert not e.samples(tmp_path)


def test_preview_is_early_bounded_and_respects_transform(monkeypatch):
    from pathlib import Path
    import numpy as np
    from fresing_render.importer import step_preview as p, step_revision
    from fresing_render.blender import import_preview

    boxes = p.early(str(Path(__file__).parent / "data" / "test_machine.step"), step_revision._REP)
    assert 0 < len(boxes) <= 11
    np.testing.assert_allclose(np.ptp(boxes[0], axis=0), [1., .6, .05], atol=1e-6)
    points, colors = import_preview.geometry(boxes[:1], "Y")
    assert colors.shape == (36, 4)
    np.testing.assert_allclose(np.ptp(points, axis=0), [1., .05, .6], atol=1e-6)
    monkeypatch.setattr(p, "MAX_BOXES", 3)
    boxes = p.largest([((np.zeros(3), np.ones(3) * n), np.eye(4)) for n in range(10)])
    np.testing.assert_array_equal(boxes[:, -1, 0], [9, 8, 7])


def test_cancel_after_preview_clears_the_partial_cache(tmp_path):
    from pathlib import Path
    import time
    import pytest
    pytest.importorskip("OCP")
    from fresing_render.importer import runner

    path = Path(__file__).parent / "data" / "test_machine.step"
    job = runner.ImportJob(str(path), "normal", str(tmp_path))
    job.preview = True
    job.start()
    try:
        until = time.monotonic() + 60
        while job.boxes is None and time.monotonic() < until:
            job._drain()
            time.sleep(.01)
        assert job.boxes and not job.done
    finally:
        job.cancel()
    assert job.proc.poll() is not None
    assert not list(tmp_path.iterdir())


def test_escape_during_blender_build_and_complete_import(tmp_path):
    """Stop at a mesh, unplaced objects, and linked objects in the off-scene collection."""
    from pathlib import Path
    import pytest
    bpy = pytest.importorskip("bpy")
    pytest.importorskip("OCP")
    from fresing_render.blender import build
    from fresing_render.importer import runner

    path = Path(__file__).parent / "data" / "test_machine.step"
    job = runner.ImportJob(str(path), "normal", str(tmp_path))
    info = reader.read_step(str(path), job.tmp_dir, workers=0)

    def ids():
        return [set(group.keys()) for group in (bpy.data.objects, bpy.data.meshes, bpy.data.collections,
                                                  bpy.context.scene.objects)]

    before = ids()
    for stop in (1, 2, 3):
        stage = build.StagedImport(job.tmp_dir, 0, None)
        for _ in range(stop):
            assert not stage.advance(0)
        assert ids() != before and ids()[-1] == before[-1]
        stage.discard()
        assert ids() == before

    job.pending = True
    job.staged = build.StagedImport(job.tmp_dir, 0, None)
    while not job.staged.advance(0):
        assert ids()[-1] == before[-1]
    job.commit()
    assert job.done and not Path(job.tmp_dir).exists()
    made = list(job.staged.created)
    try:
        root = job.staged.link(bpy.context.scene, job.cache_dir)
        assert root["fr_cache"] == job.cache_dir
        assert len(ids()[-1] - before[-1]) == len(info["nodes"])
    finally:
        bpy.data.batch_remove(made)
    assert ids() == before


def test_same_size_revision_within_one_second_gets_a_new_cache(tmp_path):
    from fresing_render.core import import_cache
    from fresing_render.importer import runner

    path = tmp_path / "machine.step"
    path.write_text("A")
    t = 1700000000000000000
    os.utime(path, ns=(t, t))
    key = runner.cache_key(str(path), "normal")
    info = dict(version=reader.CACHE_VERSION, source=str(path), source_size=1, source_mtime=t / 1e9)
    assert import_cache.file_state(info, reader.CACHE_VERSION) == import_cache.OK
    info["source_mtime_ns"] = path.stat().st_mtime_ns
    path.write_text("B")
    os.utime(path, ns=(t, t + 500000))
    assert runner.cache_key(str(path), "normal") != key
    assert import_cache.file_state(info, reader.CACHE_VERSION) == import_cache.CHANGED
