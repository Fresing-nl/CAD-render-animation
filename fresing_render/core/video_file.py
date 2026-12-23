"""A video is only "made" when it can be played (task 0849, from 0835b's report). No Blender.

Blender says nothing when a disk gets full while it writes a video: the file is there without its index and no player
opens it. ``check`` reads a finished MP4 whole, as a player does: its index, every picture's and every piece of sound's
place in the file, the marks inside every picture, the length, the size. ``film_bytes`` says how much room a film's frames
and its video need before a long render starts.
"""

from __future__ import annotations

import os
import struct

from .picture_file import Broken, free_space

CUT = "the video is cut off"
DAMAGED = "the video is damaged"
_INSIDE = (b"moov", b"trak", b"mdia", b"minf", b"stbl")       # boxes that hold boxes


# ---------------------------------------------------------------------------------------------------------------------
# is it a whole video?

def _boxes(data: bytes, at: int, end: int):
    """(kind, start, end) of the boxes of ``data`` between ``at`` and ``end``."""
    while at < end:
        if at + 8 > end:
            raise Broken(DAMAGED)
        n, kind = struct.unpack_from(">I4s", data, at)
        head = 8
        if n == 1:
            if at + 16 > end:
                raise Broken(DAMAGED)
            n, head = struct.unpack_from(">Q", data, at + 8)[0], 16
        elif n == 0:
            n = end - at
        if n < head or at + n > end:
            raise Broken(DAMAGED)
        yield kind, at + head, at + n
        at += n


def _tree(data: bytes, at: int, end: int, out: dict) -> dict:
    for kind, a, b in _boxes(data, at, end):
        if kind in _INSIDE:
            _tree(data, a, b, out)
        else:
            out.setdefault(kind, data[a:b])
    return out


def _numbers(body: bytes, at: int, count: int, code: str = "I") -> tuple:
    if at + count * struct.calcsize(code) > len(body):
        raise Broken(DAMAGED)
    return struct.unpack_from(f">{count}{code}", body, at)


def _places(t: dict) -> list[tuple[int, int]]:
    """(place in the file, bytes) of every sample of a track."""
    fixed, n = _numbers(t[b"stsz"], 4, 2)
    sizes = (fixed,) * n if fixed else _numbers(t[b"stsz"], 12, n)
    if b"co64" in t:
        chunks = _numbers(t[b"co64"], 8, _numbers(t[b"co64"], 4, 1)[0], "Q")
    else:
        chunks = _numbers(t[b"stco"], 8, _numbers(t[b"stco"], 4, 1)[0])
    runs = _numbers(t[b"stsc"], 8, 3 * _numbers(t[b"stsc"], 4, 1)[0])
    out, k = [], 0
    for r in range(0, len(runs), 3):
        last = runs[r + 3] if r + 3 < len(runs) else len(chunks) + 1
        if not 1 <= runs[r] <= last <= len(chunks) + 1:
            raise Broken(DAMAGED)
        for c in range(runs[r], last):
            at = chunks[c - 1]
            for _i in range(runs[r + 1]):
                if k >= n:
                    raise Broken(DAMAGED)
                out.append((at, sizes[k]))
                at += sizes[k]
                k += 1
    if k != n:
        raise Broken(DAMAGED)
    return out


def _seconds(t: dict) -> float:
    head = t[b"mdhd"]
    scale = _numbers(head, 20 if head[0] == 1 else 12, 1)[0]
    runs = _numbers(t[b"stts"], 8, 2 * _numbers(t[b"stts"], 4, 1)[0])
    if not scale:
        raise Broken(DAMAGED)
    return sum(runs[i] * runs[i + 1] for i in range(0, len(runs), 2)) / scale


def _length_bytes(entry: bytes) -> int:
    """H.264: how many bytes give the length of each piece of a picture (0 = another kind of video)."""
    at = entry.find(b"avcC")
    return (entry[at + 8] & 3) + 1 if 0 < at < len(entry) - 8 else 0


def _read_samples(fh, places, room, nal: int) -> None:
    """Every sample lies in the file's data; an H.264 picture's pieces fill it exactly and never
    hold three zero bytes in a row (the format forbids it: that is a hole the disk left)."""
    for at, n in places:
        if n < 1 or not any(a <= at and at + n <= b for a, b in room):
            raise Broken(CUT)
        fh.seek(at)
        data = fh.read(n)
        if len(data) < n:
            raise Broken(CUT)
        k = 0
        while nal and k < n:
            m = int.from_bytes(data[k:k + nal], "big")
            if m < 1 or k + nal + m > n or data.find(b"\0\0\0", k + nal, k + nal + m) >= 0:
                raise Broken(DAMAGED)
            k += nal + m


def check(path: str, frames: int | None = None, fps: float | None = None, size: tuple | None = None,
          sound: bool | None = None) -> dict:
    """{"frames", "seconds", "size", "sound"} of the MP4 at ``path``, read whole; ``Broken`` when a part is missing or it
    does not hold ``frames`` pictures at ``fps``, ``size`` pixels, or sound (``sound``). OSError: it cannot be read."""
    try:
        return _check(path, frames, fps, size, sound)
    except (KeyError, IndexError, struct.error) as exc:     # an index without one of its lists
        raise Broken(DAMAGED) from exc


def _check(path, frames, fps, size, sound) -> dict:
    total = os.path.getsize(path)
    index, room = None, []
    with open(path, "rb") as fh:
        at = 0
        while at < total:
            fh.seek(at)
            head = fh.read(16)
            if len(head) < 8:
                raise Broken(CUT)
            n, kind = struct.unpack_from(">I4s", head)
            if at == 0 and kind != b"ftyp":
                raise Broken("the file is no MP4 video")
            skip = 8
            if n == 1 and len(head) == 16:
                n, skip = struct.unpack_from(">Q", head, 8)[0], 16
            elif n == 0:
                n = total - at
            if n < skip or at + n > total:
                raise Broken(CUT)
            if kind == b"mdat":
                room.append((at + skip, at + n))
            elif kind == b"moov":
                fh.seek(at + skip)
                index = fh.read(n - skip)
            at += n
        if index is None or not room:                      # (the index is written last: the usual cut-off file)
            raise Broken(CUT)
        tracks = {}
        for kind, a, b in _boxes(index, 0, len(index)):
            if kind == b"trak":
                t = _tree(index, a, b, {})
                tracks.setdefault(t[b"hdlr"][8:12], t)
        film, noise = tracks.get(b"vide"), tracks.get(b"soun")
        if film is None:
            raise Broken("there are no pictures in the video")
        places = _places(film)
        entry = film[b"stsd"][8:]
        wide = struct.unpack_from(">HH", entry, 32)
        _read_samples(fh, places, room, _length_bytes(entry))
        got = {"frames": len(places), "seconds": _seconds(film), "size": wide, "sound": False}
        if noise is not None:
            heard = _places(noise)
            _read_samples(fh, heard, room, 0)
            got["sound"] = bool(heard)
    if frames is not None and got["frames"] != frames:
        raise Broken(f"the video holds {got['frames']} pictures, not {frames}")
    if frames is not None and fps and abs(got["seconds"] - frames / fps) > 1.5 / fps:
        raise Broken(f"the video is {got['seconds']:.1f} s long, not {frames / fps:.1f} s")
    if size is not None and any(abs(a - b) > 1 for a, b in zip(wide, size)):
        raise Broken(f"the video is {wide[0]} x {wide[1]} pixels, not {size[0]} x {size[1]}")
    if sound and not got["sound"]:
        raise Broken("there is no sound in the video")
    return got


# ---------------------------------------------------------------------------------------------------------------------
# room, looked at before a long render

FRAME_BYTES = 1.6                        # a rendered frame's PNG, bytes per pixel (tasks/0849: measured)
VIDEO_BYTES = 0.15                       # its share of the video, bytes per pixel
KEEP_FREE = 16 * 1024 * 1024             # less than this: the disk is full (the queue's own notes need a little room)


def film_bytes(width: int, height: int, frames_to_make: int, frames: int, frame_bytes: float = 0.0) -> int:
    """What a film still needs: the frames to make (``frame_bytes`` each when known, else guessed) + the video."""
    pixels = max(1, width) * max(1, height)
    return int(max(0, frames_to_make) * (frame_bytes or FRAME_BYTES * pixels) + max(0, frames) * VIDEO_BYTES * pixels)


def free_at(folder: str) -> int | None:
    """The free bytes where ``folder`` is or will be made; None when nobody can say."""
    at = os.path.abspath(folder)
    while not os.path.isdir(at) and os.path.dirname(at) != at:
        at = os.path.dirname(at)
    return free_space(at)


def amount(n: float) -> str:
    """"1.2 GB" / "14 GB" / "350 MB"."""
    gb = n / 1024 ** 3
    if gb >= 9.95:
        return f"{gb:.0f} GB"
    if gb >= 0.995:
        return f"{gb:.1f} GB".replace(".0 GB", " GB")
    return f"{max(0.0, n) / 1024 ** 2:.0f} MB"


def room_words(need: float, free: float | None) -> str:
    """"about 3 GB needed, 1.2 GB free"; '' when it fits or nobody can say."""
    if free is None or need + KEEP_FREE <= free:
        return ""
    return f"about {amount(need)} needed, {amount(free)} free"
