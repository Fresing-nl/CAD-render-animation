"""What a file holds, as a short text (task 0937): the pictures rendered before are kept only while the picture files a project
reads hold the same. Check the file identity, change time and contents before reusing a full read (``store``, a JSON
file of this PC). No Blender."""

from __future__ import annotations

import hashlib
import json
import os
import time
import zlib
from concurrent.futures import ThreadPoolExecutor

BLOCK = 4 * 1024 * 1024
FRESH = 3.0             # s: a file written this short ago can be written again within the same time stamp
MOST = 20000            # files the store remembers


def _changed(fh, st) -> int:
    """Windows st_ctime is creation time. Ask for the change time of the open file, or decline to cache it."""
    if os.name != "nt":
        return st.st_ctime_ns
    import ctypes
    import msvcrt

    handle = ctypes.c_void_p(msvcrt.get_osfhandle(fh.fileno()))
    # FILE_BASIC_INFO: creation, access, write and change times, then attributes and padding.
    info = (ctypes.c_longlong * 5)()
    if ctypes.windll.kernel32.GetFileInformationByHandleEx(handle, 0, ctypes.byref(info), ctypes.sizeof(info)):
        return info[3] * 100                       # 100 ns ticks
    return 0


def _sign(path: str) -> list | None:
    with open(path, "rb") as fh:
        st = os.fstat(fh.fileno())
        changed = _changed(fh, st)
        if not changed or not st.st_ino:
            return None
        # Also check bytes even when times stand still. Small pictures fit in one read. For large ones
        # a change outside these blocks relies on the file's real change time, not its saved write time.
        n = 4096
        if st.st_size <= 3 * n:
            data = fh.read()
        else:
            data = fh.read(n)
            fh.seek((st.st_size - n) // 2)
            data += fh.read(n)
            fh.seek(-n, os.SEEK_END)
            data += fh.read(n)
        return [st.st_size, st.st_mtime_ns, changed, st.st_dev, st.st_ino, hashlib.sha256(data).hexdigest()]


def _read(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        while data := fh.read(BLOCK):
            h.update(data)
    return h.hexdigest()


class Packed:
    """The marks of what is kept inside the project: there is no time stamp to go by, so all of it is read every time – a
    quick sum, on every core while the next one is handed over; only a few lie in memory at once."""

    def __init__(self):
        self.pool = None
        self.marks: list = []                 # a text, or one that is still being worked out

    def add(self, data) -> None:
        if len(data) < 100_000:
            self.marks.append(self._mark(data))
            return
        if self.pool is None:
            self.pool = ThreadPoolExecutor(max_workers=max(1, min(8, os.cpu_count() or 1)))
        self.marks.append(self.pool.submit(self._mark, data))
        if len(self.marks) > 8 and not isinstance(self.marks[-9], str):
            self.marks[-9] = self.marks[-9].result()

    @staticmethod
    def _mark(data) -> str:
        return f"{len(data)}:{zlib.crc32(data):08x}"

    def end(self) -> list:
        out = [m if isinstance(m, str) else m.result() for m in self.marks]
        if self.pool is not None:
            self.pool.shutdown()
        return out


def _load(store: str) -> dict:
    try:
        with open(store, encoding="utf-8") as fh:
            rows = json.load(fh)
        return rows if isinstance(rows, dict) else {}
    except (OSError, ValueError):
        return {}


def of_files(paths, store: str = "") -> dict[str, str]:
    """{path: its mark}; a file that cannot be read gets "-"."""
    known = _load(store) if store else {}
    out, signs, todo = {}, {}, []
    for p in dict.fromkeys(paths):
        try:
            signs[p] = _sign(p) if store else None
        except OSError:
            out[p] = "-"
            continue
        row = known.get(p)
        if signs[p] and isinstance(row, list) and row[:-1] == signs[p] and isinstance(row[-1], str):
            out[p] = row[-1]
        else:
            todo.append(p)

    def one(p):
        try:
            return _read(p)
        except OSError:
            return "-"
    if todo:
        with ThreadPoolExecutor(max_workers=max(1, min(8, os.cpu_count() or 1))) as pool:
            for p, mark in zip(todo, pool.map(one, todo)):
                out[p] = mark
    if store and todo:
        now = time.time()
        new = {}
        for p in todo:
            try:                                   # (written while it was read, or a moment ago: read again next time)
                if out[p] != "-" and signs[p] and now - signs[p][1] / 1e9 > FRESH and _sign(p) == signs[p]:
                    new[p] = [*signs[p], out[p]]
            except OSError:
                pass
        rows = {k: v for k, v in _load(store).items() if k not in new}
        rows.update(new)
        _save(store, dict(list(rows.items())[-MOST:]))
    return out


def _save(store: str, rows: dict) -> None:
    part = f"{store}.{os.getpid()}.part"
    try:
        with open(part, "w", encoding="utf-8") as fh:
            json.dump(rows, fh)
        os.replace(part, store)
    except OSError:                                # another renderer writes it now: only read again next time
        try:
            os.remove(part)
        except OSError:
            pass
