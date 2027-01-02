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
