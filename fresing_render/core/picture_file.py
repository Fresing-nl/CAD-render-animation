"""A picture is only "saved" when it can be opened (task 0835b, review 0829c findings 2 and 3). No Blender.

Blender says nothing when a disk gets full while it writes a picture: the file is there, cut off, and no program opens
it. So a picture is made in a working folder, read there whole (``check``: every block of the file, its checksums, every
row of pixels, the end), and only then brought to its place by ``put``: written beside the target under a name of its own,
read back byte for byte, and swapped in. An older picture of that name is there until the new one is good; one that
cannot be replaced (open in another program) stays, and the new one gets the next free name.

``words`` says why a save was refused in plain English on any Windows language: "the disk is full", never a Python text.
"""

from __future__ import annotations

import errno
import os
import re
import shutil
import struct
import time
import uuid
import zlib

BLOCK = 4 * 1024 * 1024
TRIES, PAUSE = 21, 0.1                   # a file held for a moment (a virus scan) is tried again for ~2 s
WINDOWS_PATH = 259                       # the longest path most Windows programs open
FULL = "the disk is full"
LOST = "the drive or share is not there any more"
WINDOWS = os.name == "nt"
# a drive or share that knows no flush (Windows says EBADF for each): the comparison judges
_NO_FLUSH = (errno.EINVAL, errno.ENOTSUP, errno.ENOSYS, errno.EBADF)


class Broken(RuntimeError):
    """The file is there but is no whole picture."""


# ---------------------------------------------------------------------------------------------------------------------
# is it a whole picture?

_CHANNELS = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}               # PNG colour type -> numbers per pixel
_JPEG_MARK = re.compile(rb"\xff[^\x00\xd0-\xd7\xff]", re.S)
_JPEG_FRAMES = set(range(0xC0, 0xD0)) - {0xC4, 0xC8, 0xCC}


def check(path: str, size: tuple | None = None) -> tuple[int, int]:
    """(width, height) of the PNG or JPEG at ``path``, read whole; ``Broken`` when a part of it is missing or it is not
    ``size``. OSError when it cannot be read at all."""
    with open(path, "rb") as fh:
        head = fh.read(8)
        fh.seek(0)
        if head == b"\x89PNG\r\n\x1a\n":
            got = _png(fh)
        elif head[:2] == b"\xff\xd8":
            got = _jpeg(fh.read())
        else:
            raise Broken("the file is no picture")
    if size is not None and tuple(got) != tuple(size):
        raise Broken(f"the file holds {got[0]} x {got[1]} pixels, not {size[0]} x {size[1]}")
    return got


def _png(fh) -> tuple[int, int]:
    cut = "the file is cut off"
    fh.seek(8)
    size, want, got, pixels = None, 0, 0, zlib.decompressobj()
    while True:
        head = fh.read(8)
        if len(head) < 8:
            raise Broken(cut)
        n, kind = struct.unpack(">I4s", head)
        if n > 0x7FFFFFFF:
            raise Broken("the file is damaged")
        data = fh.read(n)
        crc = fh.read(4)
        if len(data) < n or len(crc) < 4:
            raise Broken(cut)
        if zlib.crc32(kind + data) != struct.unpack(">I", crc)[0]:
            raise Broken("the file is damaged")
        if kind == b"IHDR":
            if n != 13:
                raise Broken("the file is damaged")
            w, h, depth, colour, _c, _f, interlace = struct.unpack(">IIBBBBB", data)
            size = (w, h)
            if colour not in _CHANNELS or not w or not h:
                raise Broken("the file is damaged")
            want = 0 if interlace else h * (1 + (w * depth * _CHANNELS[colour] + 7) // 8)
        elif kind == b"IDAT":
            try:
                while data:
                    got += len(pixels.decompress(data, BLOCK))
                    data = pixels.unconsumed_tail
            except zlib.error as exc:
                raise Broken("the file is damaged") from exc
        elif kind == b"IEND":
            break
    if size is None or not pixels.eof or (want and got != want):
        raise Broken("rows of the picture are missing")
    return size


def _jpeg(data: bytes) -> tuple[int, int]:
    cut = "the file is cut off"
    at, size = 2, None
    while True:
        if at + 2 > len(data):
            raise Broken(cut)
        if data[at] != 0xFF:
            raise Broken("the file is damaged")
        mark = data[at + 1]
        if mark == 0xFF:                                  # a fill byte
            at += 1
            continue
        if mark == 0xD9:                                  # the end
            break
        if at + 4 > len(data):
            raise Broken(cut)
        n = struct.unpack_from(">H", data, at + 2)[0]
        if n < 2 or at + 2 + n > len(data):
            raise Broken(cut)
        if mark in _JPEG_FRAMES and n >= 7:
            h, w = struct.unpack_from(">HH", data, at + 5)
            size = (w, h)
        at += 2 + n
        if mark == 0xDA:                                  # the pixels: on to the next mark behind them
            nxt = _JPEG_MARK.search(data, at)
            if nxt is None:
                raise Broken(cut)
            at = nxt.start()
    if size is None or not size[0] or not size[1]:
        raise Broken("the file is damaged")
    return size


# ---------------------------------------------------------------------------------------------------------------------
# into its place

def free_name(path: str) -> str:
    """``path``, or the first ``_002``, ``_003`` … that is not there yet: never over an earlier picture."""
    base, ext = os.path.splitext(path)
    n = 2
    while os.path.lexists(path):
        path = f"{base}_{n:03d}{ext}"
        n += 1
    return path


def _held(exc: OSError) -> bool:
    """The file at the target cannot be replaced now: open in another program, or write-protected."""
    return isinstance(exc, (PermissionError, IsADirectoryError)) or getattr(exc, "winerror", None) in (5, 32, 33, 1224)


def _same(a: str, b: str) -> bool:
    if os.path.getsize(a) != os.path.getsize(b):
        return False
    with open(a, "rb") as fa, open(b, "rb") as fb:
        while True:
            x = fa.read(BLOCK)
            if x != fb.read(BLOCK):
                return False
            if not x:
                return True


def _write(made: str, path: str) -> None:
    """``made`` into the new file ``path``, on disk and compared byte for byte."""
    with open(made, "rb") as src, open(path, "xb") as dst:
        shutil.copyfileobj(src, dst, BLOCK)
        dst.flush()
        try:
            os.fsync(dst.fileno())
        except OSError as exc:
            if exc.errno not in _NO_FLUSH:
                raise
    if not _same(made, path):
        raise Broken("the folder did not keep the whole picture")


def _rename_new(part: str, final: str) -> None:
    """``part`` becomes ``final``, never over a file that came there meanwhile (FileExistsError)."""
    if WINDOWS:
        os.rename(part, final)                            # (Windows refuses a name that is there)
        return
    try:
        os.link(part, final)
    except FileExistsError:
        raise
    except OSError:                                       # a file system without links
        if os.path.lexists(final):
            raise FileExistsError(errno.EEXIST, "File exists", final) from None
        os.replace(part, final)


def _as_new(made: str, part: str, final: str) -> str:
    """``part`` under the name ``final``, or the first free one behind it."""
    tries = 0
    while True:
        final = free_name(final)
        try:
            _rename_new(part, final)
            return final
        except FileExistsError:
            continue                                      # taken in this very moment: the next one
        except OSError as exc:
            if not _held(exc):
                raise
            tries += 1
            if tries < TRIES:
                time.sleep(PAUSE)
                continue
        # a share where files may be made but not renamed: written straight under its name
        try:
            _write(made, final)
            return final
        except FileExistsError:
            continue
        except BaseException:
            _remove(final)
            raise


def _remove(path: str) -> None:
    """Takes a file of ours away; one a virus scan still holds is tried again for ~2 s."""
    for _i in range(TRIES):
        try:
            os.remove(path)
            return
        except PermissionError:
            time.sleep(PAUSE)
        except OSError:
            return


def when_free(fn, *args):
    """``fn(*args)``; a file that a virus scan or an indexer holds for a moment is tried again for ~2 s (task 0849)."""
    for i in range(TRIES):
        try:
            return fn(*args)
        except OSError as exc:
            if i == TRIES - 1 or not _held(exc):
                raise
            time.sleep(PAUSE)


def take_away(paths) -> None:
    """Older pictures that must not stay beside new ones (task 0952). One that is held is tried again for ~2 s; one that
    cannot go stops it, and ``words`` then names the file."""
    for path in paths:
        try:
            when_free(os.remove, path)
        except FileNotFoundError:
            pass
        except OSError as exc:
            folder, name = os.path.split(path)
            raise Held(exc.errno or errno.EACCES, f"the older picture {name} in the folder {os.path.basename(folder)} could "
                                                  f"not be removed ({words(exc)})", path) from exc


def same_file(old: str, new: str) -> bool:
    """``new``, not there yet, becomes the picture ``old`` (task 0952): a second name of the same file, which takes no room,
    or a copy where the drive has no such names. False: ``old`` cannot be read. A full disk raises."""
    try:
        os.link(old, new)
        return True
    except OSError:
        pass
    part = _part_of(new)
    try:
        when_free(shutil.copyfile, old, part)
        when_free(os.replace, part, new)
        return True
    except OSError as exc:
        if words(exc) == FULL:
            raise
        return False
    finally:
        if os.path.exists(part):
            _remove(part)


def _part_of(final: str) -> str:
    return os.path.join(os.path.dirname(final), f".fr{uuid.uuid4().hex[:6]}")   # (short: a deep folder stays possible)


def put(made: str, final: str, replace: bool = False, move: bool = False) -> str:
    """Bring the checked picture ``made`` to ``final``; returns where it is. ``replace``: over an older picture of that
    name (else, and when that one cannot be replaced, the next free name). ``move`` (a video, task 0849): on the same
    drive the file itself goes there, so no second one needs room. Raises when the folder refuses it; the older
    picture is untouched then and nothing half is left behind."""
    part = _part_of(final)
    try:
        moved = False
        if move:
            try:
                os.rename(made, part)
                moved = True
            except OSError:                               # another drive, or a virus scan holds it: a copy
                pass
        if not moved:
            _write(made, part)
        for i in range(TRIES if replace and os.path.lexists(final) else 0):
            try:
                os.replace(part, final)
                return final
            except OSError as exc:
                if not _held(exc):
                    raise
                time.sleep(PAUSE)
        return _as_new(part if moved else made, part, final)     # an older one that is held stays as it is
    except OSError as exc:
        if exc.filename is None:                          # (a full disk names no file: say whose folder it was)
            exc.filename = final
        raise
    finally:
        _remove(part)


class Held(OSError):
    """The older file of that name cannot be replaced: open in another program, or write-protected."""


def _straight(path: str, data: bytes) -> str:
    try:
        with open(path, "xb") as fh:
            fh.write(data)
    except FileExistsError:
        raise
    except BaseException:
        _remove(path)
        raise
    return path


def write_whole(path: str, data: bytes) -> str:
    """Write a PDF or a list (task 0849): beside its place, read back, swapped in. When it is refused the older file is
    as it was and nothing half is left behind."""
    part = _part_of(path)
    try:
        with open(part, "xb") as fh:
            fh.write(data)
            fh.flush()
            try:
                os.fsync(fh.fileno())
            except OSError as exc:
                if exc.errno not in _NO_FLUSH:
                    raise
        with open(part, "rb") as fh:
            if fh.read() != data:
                raise Broken("the folder did not keep the whole file")
        for i in range(TRIES):
            try:
                os.replace(part, path)
                return path
            except OSError as exc:
                if not _held(exc):
                    raise
                if i == TRIES - 1:
                    if not os.path.lexists(path):         # a share where files may be made but not renamed
                        return _straight(path, data)
                    raise Held(errno.EACCES, "it is open in another program, or write-protected", path) from exc
                time.sleep(PAUSE)
    finally:
        _remove(part)
    return path


def make_folder(folder: str) -> None:
    """``os.makedirs``; when it is refused half way the folders it made are taken away again."""
    missing, at = [], os.path.abspath(folder)
    while at and not os.path.isdir(at) and os.path.dirname(at) != at:
        missing.append(at)
        at = os.path.dirname(at)
    try:
        os.makedirs(folder, exist_ok=True)
    except OSError:
        for f in missing:
            try:
                os.rmdir(f)                               # (only an empty one goes)
            except OSError:
                pass
        raise


# ---------------------------------------------------------------------------------------------------------------------
# why not, in words

def free_space(folder: str) -> int | None:
    try:
        return shutil.disk_usage(folder).free
    except (OSError, ValueError):
        return None


_WINDOWS = {
    FULL: (39, 112, 1295),
    LOST: (15, 21, 51, 53, 55, 59, 64, 67, 121, 1167, 1231, 1232, 1236),
    "the drive is write-protected": (19,),
    "it is open in another program": (32, 33, 1224),
    "the folder and the name together are too long": (206,),
    "that name cannot be used for a file": (123,),
}
_ERRNO = {
    FULL: ("ENOSPC", "EDQUOT"),
    LOST: ("EIO", "ENODEV", "ENXIO", "ESTALE", "ENOTCONN", "EHOSTDOWN", "EHOSTUNREACH", "ENETUNREACH", "ENETDOWN",
           "ETIMEDOUT", "ECONNRESET", "ECONNABORTED"),
    "the drive is write-protected": ("EROFS",),
    "no permission to write there": ("EACCES", "EPERM"),
    "the file is too big for that drive": ("EFBIG",),
    "the folder and the name together are too long": ("ENAMETOOLONG",),
    "the folder is not there": ("ENOENT",),
    "a file stands where the folder should be": ("ENOTDIR", "EEXIST"),
}


def _there(path: str) -> bool:
    """The drive or share of ``path`` answers."""
    at = os.path.abspath(path)
    while os.path.dirname(at) != at:
        at = os.path.dirname(at)
    return os.path.isdir(at)


def words(exc) -> str:
    """Why a save failed, in a few plain words – never the system's own text (Windows gives it in its own language)."""
    if isinstance(exc, Held):
        return exc.strerror
    if isinstance(exc, OSError):
        win = getattr(exc, "winerror", None)
        for text, codes in _WINDOWS.items():
            if win in codes:
                return text
        names = [p for p in (exc.filename, exc.filename2) if isinstance(p, str)]
        if WINDOWS and names:                             # (Python's own ``open`` says little there: look)
            longest = max(len(p) for p in names)
            if any(c in os.path.basename(p) for p in names for c in '<>:"|?*'):
                return "that name cannot be used for a file"
            if exc.errno == errno.ENOENT and longest >= 248:   # "not there" is its word for a path it finds too long
                return (f"the folder and the name together are too long ({longest} characters; Windows takes "
                        f"{WINDOWS_PATH})")
            if exc.errno in (errno.ENOENT, errno.EINVAL) and not _there(names[-1]):
                return LOST
            if exc.errno == errno.ENOENT and os.path.isdir(os.path.dirname(names[-1])):
                return "Windows does not let the app write there (Controlled folder access?)"
        for text, codes in _ERRNO.items():
            if exc.errno is not None and exc.errno in [getattr(errno, n, None) for n in codes]:
                return text
        if exc.errno is not None:
            return "the PC refused to write there"
    text = " ".join(str(exc).split())
    return text[len("Error: "):] if text.startswith("Error: ") else (text or type(exc).__name__)


def refused(exc, what: str) -> str:
    """"The parts list could not be saved: the disk is full"; an error that is no file's says its own words."""
    return f"{what} could not be saved: {words(exc)}" if isinstance(exc, (OSError, Broken)) else str(exc)
