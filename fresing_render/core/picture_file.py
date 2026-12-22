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


class Broken(Exception):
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


def put(made: str, final: str, replace: bool = False) -> str:
    """Bring the checked picture ``made`` to ``final``; returns where it is. ``replace``: over an older picture of that
    name (else, and when that one cannot be replaced, the next free name). Raises when the folder refuses it; the older
    picture is untouched then and nothing half is left behind."""
    part = os.path.join(os.path.dirname(final), f".fr{uuid.uuid4().hex[:6]}")   # (short: a deep folder stays possible)
    try:
        with open(made, "rb") as src, open(part, "xb") as dst:
            shutil.copyfileobj(src, dst, BLOCK)
            dst.flush()
            try:
                os.fsync(dst.fileno())
            except OSError as exc:                        # (some shares know no fsync: the comparison below judges)
                if exc.errno not in (errno.EINVAL, errno.ENOTSUP, errno.ENOSYS):
                    raise
        if not _same(made, part):
            raise Broken("the folder did not keep the whole picture")
        if not replace:
            final = free_name(final)
        for i in range(TRIES):
            try:
                os.replace(part, final)
                break
            except OSError as exc:
                if not _held(exc):
                    raise
                if i + 1 < TRIES:
                    time.sleep(PAUSE)
                    continue
                if not os.path.lexists(final):
                    raise
                final = free_name(final)                  # the older one stays as it is
                os.replace(part, final)
        if os.path.getsize(final) != os.path.getsize(made):
            raise Broken("the folder did not keep the whole picture")
        return final
    finally:
        try:
            os.remove(part)
        except OSError:
            pass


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
}


def words(exc) -> str:
    """Why a save failed, in a few plain words."""
    if isinstance(exc, OSError):
        win = getattr(exc, "winerror", None)
        for text, codes in _WINDOWS.items():
            if win in codes:
                return text
        # Windows answers "not there" for a path it finds too long (a folder: 248 characters)
        longest = max((len(p) for p in (exc.filename, exc.filename2) if isinstance(p, str)), default=0)
        gone = win in (2, 3) or (win is None and exc.errno == errno.ENOENT)
        if WINDOWS and gone and longest >= 248:
            return f"the folder and the name together are too long ({longest} characters; Windows takes {WINDOWS_PATH})"
        if WINDOWS and gone and isinstance(exc.filename, str):
            drive = os.path.splitdrive(exc.filename)[0]
            if drive and not os.path.exists(drive + os.sep):
                return LOST
        if WINDOWS and exc.errno == errno.EINVAL:         # (Python's own file calls say no more than this)
            bad = any(c in os.path.basename(str(exc.filename or "")) for c in '<>:"|?*')
            return "that name cannot be used for a file" if bad else LOST
        for text, names in _ERRNO.items():
            if exc.errno is not None and exc.errno in [getattr(errno, n, None) for n in names]:
                return text
        if exc.strerror:
            return exc.strerror
    text = " ".join(str(exc).split())
    return text[len("Error: "):] if text.startswith("Error: ") else (text or type(exc).__name__)
