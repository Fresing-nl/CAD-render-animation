"""0978d – transfers, space for repeated parts and which server copies may go."""

import errno
import hashlib
import os
import struct
import zlib
from pathlib import Path
from types import SimpleNamespace

import pytest

from fresing_render.server import parts, store


def test_a_block_at_the_cutoff_travels_alone(tmp_path, monkeypatch):
    def block(n):
        return b"DATA" + struct.pack("<iqqq", 0, 0, n, 1) + bytes(n)

    monkeypatch.setattr(parts, "SMALL", 64)
    path = tmp_path / "blocks.blend"
    path.write_bytes(b"BLENDER17-01v0502" + block(4) + block(32) + block(2) + block(2) + b"ENDB" + bytes(28))
    # Header + first block = 17 + 32 + 4. Then exactly 64, two lots of 34 and the end block.
    assert parts.cuts(str(path)) == [(0, 53), (53, 64), (117, 68), (185, 32)]


def test_parts_at_the_transfer_limit_and_a_cut_off_compressed_part():
    data = bytes(4 * 1024**2)
    assert parts.unpack(b"r" + data) == data
    packed = b"z" + zlib.compress(data)
    assert parts.unpack(packed) == data
    with pytest.raises(ValueError):
        parts.unpack(packed[:-1])


def test_server_names_and_absolute_paths():
    assert parts.safe_name(" plate.png. ") == "plate.png"
    assert parts.safe_name("aux.png") == "_aux.png"
    assert parts.pc_path("/textures/a.png", "/project") == "/textures/a.png"


@pytest.fixture
def cache(tmp_path):
    return store.Store(str(tmp_path / "cache"))


def put(cache, data):
    key = hashlib.sha256(data).hexdigest()
    cache.put(key, parts.pack(data))
    return key


def test_disk_reserve_counts_each_written_byte(cache, monkeypatch):
    # 106 free minus 100 reserved leaves exactly six, even when only one part is sent.
    cache.keep_free = 100
    monkeypatch.setattr(store.shutil, "disk_usage", lambda folder: SimpleNamespace(free=106))
    with pytest.raises(OSError) as exc:
        put(cache, b"1234567")
    assert exc.value.errno == errno.ENOSPC
    key = put(cache, b"abc")
    with pytest.raises(OSError) as exc:
        cache.file([key] * 3)
    assert exc.value.errno == errno.ENOSPC
    assert Path(cache.file([key] * 2)).read_bytes() == b"abcabc"


def test_failed_part_move_leaves_no_temporary_copy(cache, monkeypatch):
    def refuse(src, dst):
        raise PermissionError("locked")

    monkeypatch.setattr(store.os, "replace", refuse)
    with pytest.raises(PermissionError):
        put(cache, b"part")
    assert not list(Path(cache.parts).iterdir())


def test_taking_a_frame_needs_room_for_the_copy_and_keeps_it_until_last_use(cache, tmp_path, monkeypatch):
    keys = [put(cache, b"frame")]
    original = Path(cache.file(keys))
    dest = tmp_path / "out" / "frame.png"
    monkeypatch.setattr(store.shutil, "disk_usage", lambda folder: SimpleNamespace(free=4))
    with pytest.raises(OSError) as exc:
        cache.take(keys, str(dest))
    assert exc.value.errno == errno.ENOSPC
    assert original.exists() and not dest.exists()
    monkeypatch.setattr(store.shutil, "disk_usage", lambda folder: SimpleNamespace(free=5))
    cache.take(keys, str(dest), last=False)
    assert dest.read_bytes() == b"frame" and original.exists()
    cache.take(keys, str(tmp_path / "second.png"))
    assert not original.exists()


def test_reuse_starts_at_the_second_parts_offset_and_replaces_only_over_half(cache):
    a, b, c = [put(cache, text) for text in (b"ab", b"cd", b"z")]
    original = Path(cache.file([a, b]))
    # Exactly 2 of 4 bytes shared. Reuse "cd" starting at byte 2.
    assert Path(cache.file([b, c])).read_bytes() == b"cdz"
    assert original.exists()
    # Both original parts now stand in the new file.
    assert Path(cache.file([b, a])).read_bytes() == b"cdab"
    assert not original.exists()


def test_a_runs_hard_link_protects_the_project_from_replacement_and_forgetting(cache, tmp_path):
    a, b = put(cache, b"one"), put(cache, b"two")
    original = Path(cache.file([a]))
    os.link(original, tmp_path / "running.blend")
    cache.file([a, b])
    assert original.exists()
    cache.forget([[a]])
    assert original.exists()


def test_tidy_removes_only_files_older_than_the_cutoff(cache):
    whole = Path(cache.file([put(cache, b"whole")]))
    loose = Path(cache.parts) / put(cache, b"loose")
    for path in (whole, loose):
        os.utime(path, (100, 100))
    cache.tidy(100)
    assert whole.exists() and loose.exists()
    cache.tidy(101)
    assert not whole.exists() and not loose.exists()
