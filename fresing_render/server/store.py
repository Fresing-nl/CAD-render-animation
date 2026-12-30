"""On the server: one user's files, each once on the disk (task 0878a, a gap of study 0789). No Blender.

    <user>/parts/<sha>        parts that came in and are not in a file yet
    <user>/files/<key>        whole files, <key>.json = the parts they are made of

A file is put together when a run needs it, from new parts and from pieces of files that are here; the new parts go away
then. The run's folder gets a hard link to it: another name, no second copy. An older state of the same project goes as
soon as the new one is made (more than half of it is in the new one). Every piece is checked against its sha256 when it is
used again, so a disk that lost something is noticed and the PC sends it once more."""

from __future__ import annotations

import errno
import hashlib
import json
import os
import shutil
import threading
import uuid

if __package__:
    from . import parts as P
else:
    import parts as P


class Missing(Exception):
    """Parts that are not (or no longer whole) here: the PC sends them again."""


def _gone(path: str) -> bool:
    """Deleted, or it was not there."""
    try:
        os.remove(path)
    except FileNotFoundError:
        pass
    except OSError:
        return False
    return True


def link(src: str, dst: str) -> None:
    """``dst`` = another name for ``src``; a copy on a disk that knows no links."""
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    try:
        os.link(src, dst)
    except FileExistsError:
        raise
    except OSError:
        shutil.copyfile(src, dst)


def file_key(shas) -> str:
    return hashlib.sha256("\n".join(shas).encode()).hexdigest()


class Store:
    def __init__(self, folder: str, keep_free: int = 0):
        self.parts, self.files = os.path.join(folder, "parts"), os.path.join(folder, "files")
        self.keep_free = keep_free
        self.lock = threading.RLock()
        self.where: dict[str, tuple[str, int, int]] = {}         # part -> (file's key, start, length)
        self.made: dict[str, list] = {}                          # file's key -> [[part, length], …]
        self.left: set[str] = set()                              # files that could not be deleted: tried again (``sweep``)
        for d in (self.parts, self.files):
            os.makedirs(d, exist_ok=True)
        for name in os.listdir(self.parts):
            if not P.is_sha(name):
                _gone(os.path.join(self.parts, name))
        names = set(os.listdir(self.files))
        for name in names:
            path = os.path.join(self.files, name)
            if P.is_sha(name) and name + ".json" in names:
                try:
                    with open(path + ".json", encoding="utf-8") as fh:
                        rows = json.load(fh)
                    if sum(n for _h, n in rows) == os.path.getsize(path):
                        self._know(name, rows)
                        continue
                except (OSError, ValueError, TypeError):
                    pass
                self._drop(name)
            elif not (name.endswith(".json") and name[:-5] in names and P.is_sha(name[:-5])):
                _gone(path)                                      # half of one: the server was ended while it was made

    def _know(self, key: str, rows: list) -> None:
        self.made[key] = rows
        at = 0
        for h, n in rows:
            self.where.setdefault(h, (key, at, n))
            at += n

    def _drop(self, key: str) -> None:
        for name in (key + ".json", key):
            path = os.path.join(self.files, name)
            if not _gone(path):
                self.left.add(path)
        if self.made.pop(key, None) is not None:
            self.where = {h: w for h, w in self.where.items() if w[0] != key}
            for k, rows in self.made.items():                    # (a part can stand in two files)
                at = 0
                for h, n in rows:
                    self.where.setdefault(h, (k, at, n))
                    at += n

    def room(self, more: int) -> None:
        """Raises "no room" before the disk is really full: the renders need some too."""
        if shutil.disk_usage(self.files).free - more < self.keep_free:
            raise OSError(errno.ENOSPC, os.strerror(errno.ENOSPC))

    def missing(self, shas) -> list[str]:
        with self.lock:
            return [h for h in dict.fromkeys(shas) if h not in self.where
                    and not os.path.isfile(os.path.join(self.parts, h))]

    def put(self, sha: str, body: bytes) -> None:
        data = P.unpack(body)
        if hashlib.sha256(data).hexdigest() != sha:
            raise ValueError("the part arrived damaged")
        self.room(len(data))
        path = os.path.join(self.parts, sha)
        self.left.discard(path)
        tmp = f"{path}.{uuid.uuid4().hex[:8]}.tmp"
        try:
            with open(tmp, "wb") as fh:
                fh.write(data)
            os.replace(tmp, path)
        except OSError:
            _gone(tmp)
            raise

    def _read(self, sha: str) -> bytes:
        loose = os.path.join(self.parts, sha)
        for _ in range(2):
            key = ""
            try:
                if os.path.isfile(loose):
                    with open(loose, "rb") as fh:
                        data = fh.read()
                elif sha in self.where:
                    key, at, n = self.where[sha]
                    with open(os.path.join(self.files, key), "rb") as fh:
                        fh.seek(at)
                        data = fh.read(n)
                else:
                    break
            except OSError:
                data = b""
            if hashlib.sha256(data).hexdigest() == sha:
                return data
            if key:                                              # this file is not what it was: not used again
                self._drop(key)
            else:
                _gone(loose)
        raise Missing(sha)

    @staticmethod
    def _whole(path: str, rows: list) -> bool:
        try:
            with open(path, "rb") as fh:
                return all(hashlib.sha256(fh.read(n)).hexdigest() == h for h, n in rows) and not fh.read(1)
        except OSError:
            return False

    def file(self, shas: list[str]) -> str:
        """The whole file made of these parts: its path in the store. ``Missing`` when one is not here."""
        with self.lock:
            key = file_key(shas)
            path = os.path.join(self.files, key)
            if key in self.made:
                if self._whole(path, self.made[key]):
                    os.utime(path)
                    return path
                self._drop(key)                                  # the disk lost something: the PC sends it once more
            sizes = {}
            for h in set(shas):
                loose = os.path.join(self.parts, h)
                sizes[h] = os.path.getsize(loose) if os.path.isfile(loose) else self.where[h][2] if h in self.where else 0
            self.room(sum(sizes[h] for h in shas))               # (a part that stands in it twice is written twice)
            self.left -= {path, path + ".json"}
            tmp, rows = path + ".new", []
            try:
                with open(tmp, "wb") as out:
                    for h in shas:
                        data = self._read(h)
                        out.write(data)
                        rows.append([h, len(data)])
                    out.flush()
                    os.fsync(out.fileno())
                with open(path + ".json", "w", encoding="utf-8") as fh:
                    json.dump(rows, fh)
                os.replace(tmp, path)
            except BaseException:
                _gone(tmp)
                _gone(path + ".json")
                raise
            if os.name != "nt":
                os.chmod(path, 0o400)                            # a run's name for it: never written through
            self._drop_older(set(shas), key)
            self._know(key, rows)
            for h in set(shas):
                _gone(os.path.join(self.parts, h))
            return path

    def take(self, shas: list[str], to: str, last: bool = True) -> None:
        """A frame the PC has already: written to ``to`` and (``last``) not kept here."""
        with self.lock:
            os.makedirs(os.path.dirname(to), exist_ok=True)
            path = self.file(shas)
            self.room(os.path.getsize(path))
            shutil.copyfile(path, to)
            if last:
                self._drop(file_key(shas))

    def used(self, key: str) -> bool:
        """A run has a name for it."""
        try:
            return os.stat(os.path.join(self.files, key)).st_nlink > 1
        except OSError:
            return False

    def _drop_older(self, new: set, but: str) -> None:
        for key, rows in list(self.made.items()):
            size = sum(n for _h, n in rows)
            if key != but and size and not self.used(key) and 2 * sum(n for h, n in rows if h in new) > size:
                self._drop(key)

    def tidy(self, older: float) -> None:
        """Everything no run uses and nobody asked for since ``older`` (a clock time) goes."""
        with self.lock:
            for name in os.listdir(self.parts):
                path = os.path.join(self.parts, name)
                try:
                    if os.path.getmtime(path) < older:
                        os.remove(path)
                except OSError:
                    pass
            for key in list(self.made):
                try:
                    old = os.path.getmtime(os.path.join(self.files, key)) < older
                except OSError:
                    old = True
                if old and not self.used(key):
                    self._drop(key)

    def forget(self, lists) -> bool:
        """The files made of these lists of parts – one project's, never another's (task 0945) –, but for what a run still
        uses. False: some could not be deleted (``sweep`` tries again)."""
        with self.lock:
            for shas in lists:
                key = file_key(shas)
                if key in self.made and not self.used(key):
                    self._drop(key)
                for h in set(shas):
                    path = os.path.join(self.parts, h)
                    if not _gone(path):
                        self.left.add(path)
            return not self.left

    def sweep(self) -> None:
        with self.lock:
            self.left = {p for p in self.left if not _gone(p)}
