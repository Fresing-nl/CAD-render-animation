"""Does a .blend file open? (task 0983) No Blender here: the second look, for when no background Blender can say it
(``blender/open_check.py`` asks one first).

``problem(path)`` walks the file's blocks from its head to its end mark, unpacking gzip and zstd on the way: a file that was
cut off, is empty, is another kind of file or lost its description of the data (the DNA block, the last one written) is
named in plain words; "" = whole as far as its blocks tell."""

from __future__ import annotations

import gzip
import io
import os
import re
import struct
import time

_NEW = re.compile(rb"BLENDER(\d\d)-(\d\d)v(\d{4})")          # Blender 5: "BLENDER17-01v0502"
_OLD = re.compile(rb"BLENDER([-_])([vV])(\d{3})")
CUT = "the file stops half way"


def _stream(fh):
    head = fh.read(4)
    fh.seek(0)
    if head[:2] == b"\x1f\x8b":
        return gzip.open(fh, "rb")
    if head == b"\x28\xb5\x2f\xfd":
        import zstandard                                     # (Blender ships it with its Python)
        return io.BufferedReader(zstandard.ZstdDecompressor().stream_reader(fh, read_across_frames=True))
    return fh


def _skip(stream, n: int) -> bool:
    while n > 0:
        got = len(stream.read(min(n, 1 << 20)))
        if not got:
            return False
        n -= got
    return True


def problem(path: str) -> str:
    """What is wrong with the file in plain words, "" when nothing is (or when this cannot be told here)."""
    try:
        return damage(path)
    except OSError as exc:
        return f"it cannot be read ({exc.strerror or exc})"


def damage(path: str, seconds: float = 0.0) -> str:
    """As ``problem``, but a file that cannot be read now (a virus scanner has it, the network is away) raises
    ``OSError``: that says nothing about what it holds. Tried again for ``seconds``."""
    until = time.monotonic() + seconds
    while True:
        try:
            return _damage(path)
        except OSError:
            if time.monotonic() >= until:
                raise
            time.sleep(0.25)


def _damage(path: str) -> str:
    try:
        size = os.path.getsize(path)
        if not size:
            return "the file is empty"
        with open(path, "rb") as fh:
            return _walk(_stream(fh))
    except ImportError:                                      # no zstd here: cannot be told
        return ""
    except (EOFError, gzip.BadGzipFile):
        return CUT
    except OSError:
        raise
    except Exception as exc:  # noqa: BLE001 - zstd's own errors
        return f"its content is damaged ({type(exc).__name__})"


def _walk(stream) -> str:
    head = stream.read(12)
    new = _NEW.fullmatch(head + stream.read(5)) if head[:7] == b"BLENDER" and head[7:9].isdigit() else None
    old = _OLD.fullmatch(head) if new is None else None
    if new is None and old is None:
        return CUT if b"BLENDER".startswith(head[:7]) else "it is not a Blender file"
    if new is not None:
        block, end = struct.Struct("<4siQqq"), "<"           # code, DNA number, address, length, count
    else:
        end = "<" if old.group(2) == b"v" else ">"
        block = struct.Struct(end + ("4siQii" if old.group(1) == b"-" else "4siIii"))   # code, length, address, …
    dna = False
    while True:
        raw = stream.read(block.size)
        if raw[:4] == b"ENDB":
            return "" if dna else "the description of its data is missing"
        if len(raw) < block.size:
            return CUT
        fields = block.unpack(raw)
        length = fields[3] if new is not None else fields[1]
        if length < 0:
            return "its content is damaged"
        dna = dna or fields[0] == b"DNA1"
        if not _skip(stream, length):
            return CUT
