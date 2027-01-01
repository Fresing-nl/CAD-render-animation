"""0978d – a changed picture must not reuse frames of the previous film."""

import hashlib
import os
from types import SimpleNamespace

import pytest

from fresing_render.core import file_marks as marks


def test_file_mark_includes_the_last_short_block(tmp_path):
    path = tmp_path / "large.png"
    data = b"x" * (4 * 1024**2) + b"end"
    path.write_bytes(data)
    gone = str(tmp_path / "missing.png")
    assert marks.of_files([str(path), gone]) == {str(path): hashlib.sha256(data).hexdigest(), gone: "-"}


def test_packed_results_stay_in_project_order():
    # The standard CRC-32 check string, then a 100,000-byte picture handled by a worker.
    packed = marks.Packed()
    packed.add(b"123456789")
    packed.add(bytes(100_000))
    packed.add(b"")
    assert packed.end() == ["9:cbf43926", "100000:d411957d", "0:00000000"]


@pytest.mark.parametrize("size, offset", [(100, 99), (40_000, 0), (40_000, 20_000), (40_000, 39_999)])
def test_identical_timestamps_still_check_the_picture(tmp_path, monkeypatch, size, offset):
    path = tmp_path / "plate.png"
    path.write_bytes(bytes(size))
    os.utime(path, (100, 100))
    frozen = path.stat()
    monkeypatch.setattr(marks, "_changed", lambda fh, st: frozen.st_ctime_ns)
    cache = str(tmp_path / "cache.json")
    first = marks.of_files([str(path)], cache)
    with path.open("r+b") as fh:
        fh.seek(offset)
        fh.write(b"X")
    os.utime(path, (100, 100))
    assert marks.of_files([str(path)], cache) != first


@pytest.mark.parametrize("field, value", [("st_ino", 8), ("st_dev", 2), ("st_ino", 0)])
def test_replacement_outside_sampled_blocks_needs_a_full_read(tmp_path, monkeypatch, field, value):
    path = tmp_path / "plate.png"
    path.write_bytes(bytes(40_000))
    # Same size and timestamps. Only file identity distinguishes the replacement.
    # An unavailable file number (zero) must rule out reuse even on the first read.
    stat = SimpleNamespace(st_size=40_000, st_mtime_ns=100, st_dev=1, st_ino=7 if value else 0)
    fake_os = SimpleNamespace(**vars(os))
    fake_os.fstat = lambda fd: stat
    monkeypatch.setattr(marks, "os", fake_os)
    monkeypatch.setattr(marks, "_changed", lambda fh, st: 200)
    cache = str(tmp_path / "cache.json")
    first = marks.of_files([str(path)], cache)
    setattr(stat, field, value)
    with path.open("r+b") as fh:
        fh.seek(10_000)
        fh.write(b"X")
    assert marks.of_files([str(path)], cache) != first


def test_bad_cache_and_transient_read_failure_do_not_hide_a_picture(tmp_path, monkeypatch):
    path = tmp_path / "plate.png"
    path.write_bytes(b"ok")
    os.utime(path, (100, 100))
    cache = tmp_path / "cache.json"
    cache.write_text("[]", encoding="utf-8")

    def busy(name):
        raise PermissionError(name)

    with monkeypatch.context() as patch:
        patch.setattr(marks, "_read", busy)
        assert marks.of_files([str(path)], str(cache)) == {str(path): "-"}
    assert marks.of_files([str(path)], str(cache)) == {str(path): hashlib.sha256(b"ok").hexdigest()}


@pytest.mark.parametrize("during_read", [False, True])
def test_new_or_changing_picture_is_read_again(tmp_path, monkeypatch, during_read):
    path = tmp_path / "plate.png"
    path.write_bytes(b"one")
    # Either only one second old or changed during the read and then put back.
    os.utime(path, (100, 100))
    monkeypatch.setattr(marks, "time", SimpleNamespace(time=lambda: 200 if during_read else 101))
    cache = str(tmp_path / "cache.json")
    read = marks._read

    with monkeypatch.context() as patch:
        if during_read:
            # At the final stat the picture differs. On the next call it is back to the original.
            original = marks._sign(str(path))
            signs = iter([original, [*original[:-1], "different"]])
            patch.setattr(marks, "_sign", lambda name: next(signs))
        marks.of_files([str(path)], cache)
    reads = []
    monkeypatch.setattr(marks, "_read", lambda name: reads.append(name) or read(name))
    assert marks.of_files([str(path)], cache)[str(path)] == hashlib.sha256(b"one").hexdigest()
    assert reads == [str(path)]
