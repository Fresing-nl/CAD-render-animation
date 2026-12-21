"""A file as parts named by their content (sha256), so only parts the server does not have are sent. No Blender.

A .blend that is not compressed is a row of blocks, each with its length in front. The parts are cut at block starts:
a big mesh or picture is a part of its own, small blocks go together until ``SMALL``. So a change in one place changes
the parts round it only, also when the file grows or shrinks before the others. Any other file is cut every ``BIG``."""

from __future__ import annotations

import hashlib
import os
import re
import struct
import zlib

SMALL = 256 * 1024
BIG = 4 * 1024 * 1024
PROTOCOL = 1


def _blocks(fh, size: int):
    """Starts of a .blend's blocks (Blender 5's 64-bit block heads), or None when the file is not one."""
    head = fh.read(17)
    if not head.startswith(b"BLENDER17-01v"):
        return None
    out, at = [], 17
    while at + 32 <= size:
        fh.seek(at)
        h = fh.read(32)
        _sdna, _old, length, _n = struct.unpack("<iqqq", h[4:32])
        if length < 0:
            return None
        out.append((at, 32 + length))
        at += 32 + length
        if h[:4] == b"ENDB":
            break
    return out


def cuts(path: str) -> list[tuple[int, int]]:
    """(start, length) of every part of the file, in order; together exactly the file."""
    size = os.path.getsize(path)
    with open(path, "rb") as fh:
        blocks = _blocks(fh, size) if size > 64 else None
    ends = set()
    if blocks:
        start = 0
        for at, length in blocks:
            if length >= SMALL:                       # a big block: its own part(s)
                ends.update((at, at + length))
                start = at + length
            elif at + length - start >= SMALL:
                ends.add(at + length)
                start = at + length
    marks = sorted(e for e in ends if 0 < e < size) + [size]
    out, at = [], 0
    for e in marks:
        while at < e:
            n = min(BIG, e - at)
            out.append((at, n))
            at += n
    return out


def parts(path: str) -> list[tuple[str, int, int]]:
    """(sha256, start, length) of every part."""
    out = []
    with open(path, "rb") as fh:
        for at, n in cuts(path):
            fh.seek(at)
            out.append((hashlib.sha256(fh.read(n)).hexdigest(), at, n))
    return out


def pack(data: bytes) -> bytes:
    """One part as sent: b"z" + zlib, or b"r" + as it is when that is not smaller (pictures)."""
    z = zlib.compress(data, 1)
    return b"z" + z if len(z) < 0.97 * len(data) else b"r" + data


def unpack(body: bytes) -> bytes:
    if body[:1] == b"z":
        d = zlib.decompressobj()
        data = d.decompress(body[1:], BIG + 1)        # never more than a part may hold
        if len(data) > BIG or not d.eof:
            raise ValueError("a part that is too big")
        return data
    if body[:1] == b"r" and len(body) <= BIG + 1:
        return body[1:]
    raise ValueError("not a part")


_BAD = re.compile(r'[\x00-\x1f<>:"/\\|?*]')


def safe_name(name: str) -> str:
    """A file name without a folder that both Windows and Linux can write; '' = refuse it."""
    name = name.replace("\\", "/").rsplit("/", 1)[-1]
    name = _BAD.sub("_", name).strip(" .")
    return name[-150:]


def is_sha(text) -> bool:
    return isinstance(text, str) and re.fullmatch(r"[0-9a-f]{64}", text) is not None


def is_id(text) -> bool:
    return isinstance(text, str) and re.fullmatch(r"[A-Za-z0-9_-]{4,64}", text) is not None


def check_manifest(m: dict) -> str:
    """'' or why the server refuses it. Every name in it becomes a path on the server: nothing is trusted."""
    if not isinstance(m, dict) or m.get("protocol") != PROTOCOL:
        return "this app and the server do not speak the same version"
    if not is_id(m.get("id")):
        return "a run without a proper number"
    files, jobs = m.get("files"), m.get("jobs")
    if not isinstance(files, list) or not isinstance(jobs, list) or not jobs or len(files) > 20000:
        return "not a run"
    seen = set()
    for f in files:
        p = f.get("to", "") if isinstance(f, dict) else ""
        bits = p.split("/")
        if len(bits) < 2 or bits[0] not in ("projects", "files", "out") or p in seen or any(
                b != safe_name(b) or not b for b in bits):
            return f"a file name the server does not take: {p[:80]!r}"
        seen.add(p)
        if not isinstance(f.get("parts"), list) or not all(is_sha(h) for h in f["parts"]):
            return "a file without its parts"
    for j in jobs:
        if not isinstance(j, dict) or not is_id(j.get("id")) or j.get("blend") not in seen:
            return "a job without its project"
        for key in ("shot", "animation", "camera", "quality", "scheme", "kind"):
            if not isinstance(j.get(key, ""), str):
                return "a job with a setting of the wrong kind"
    return ""
