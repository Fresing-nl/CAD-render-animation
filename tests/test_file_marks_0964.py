"""Task 0964: file marks when write times cannot tell two versions apart."""

import ctypes
import os
import sys
from types import SimpleNamespace

from fresing_render.core import file_marks


def test_windows_change_time(tmp_path, monkeypatch):
    """Write outside the sampled blocks with Windows creation and write times fixed."""
    path = tmp_path / "large.png"
    path.write_bytes(b"a" * 100_000)
    os.utime(path, (1e9, 1e9))
    store = str(tmp_path / "marks.json")
    original = path.stat()
    fake = SimpleNamespace(**vars(os))
    fake.name = "nt"
    fake.stat = lambda p: original
    fake.fstat = lambda fd: original
    monkeypatch.setattr(file_marks, "os", fake)
    monkeypatch.setitem(sys.modules, "msvcrt", SimpleNamespace(get_osfhandle=lambda fd: fd))

    def basic_info(handle, kind, address, size):
        assert handle.value and kind == 0 and size == 40
        if not change:
            return False
        info = ctypes.cast(address, ctypes.POINTER(ctypes.c_longlong))
        info[0], info[1], info[2], info[3] = 100, 200, 300, change
        return True

    kernel = SimpleNamespace(GetFileInformationByHandleEx=basic_info)
    monkeypatch.setattr(ctypes, "windll", SimpleNamespace(kernel32=kernel), raising=False)

    def mark(data):
        with path.open("r+b") as f:
            f.seek(25_000)
            f.write(data)
        os.utime(path, (1e9, 1e9))
        return file_marks.of_files([str(path)], store)[str(path)]

    reads = []
    read = file_marks._read
    monkeypatch.setattr(file_marks, "_read", lambda p: reads.append(p) or read(p))
    change = 400
    first = mark(b"1")
    assert file_marks.of_files([str(path)], store)[str(path)] == first
    assert reads == [str(path)]
    change = 500
    second = mark(b"2")
    assert first != second
    change = 0                                      # no change time available: read the whole file each time
    assert mark(b"3") != mark(b"4")
