"""What the PC and the server agree on (task 0878a). No Blender, no network.

A file goes as **parts named by their content** (sha256), so only parts the server does not have are sent. A .blend that
is not compressed is a row of blocks, each with its length in front: the parts are cut at block starts – a big mesh or
picture is a part of its own, small blocks go together until ``SMALL`` –, so a change in one place changes the parts
round it only, also when the file grows before the others. Any other file is cut every ``BIG``.

Every name in a run's list becomes a path on the other side: neither side trusts the other's (``safe_name``,
``check_manifest``)."""

from __future__ import annotations

import hashlib
import importlib
import ipaddress
import ntpath
import os
import posixpath
import re
import struct
import sys
import types
import zlib

PROTOCOL = 1                             # raise it when the PC and the server would no longer understand each other
SMALL = 256 * 1024
BIG = 4 * 1024 * 1024
MOST_FILES = 200_000                     # in one run (a long picture sequence is many files)
KINDS = ("STILL", "ANIMATION", "TEST", "INSTRUCTIONS")
FRAME = re.compile(r"frame_\d{4,9}\.png")
FINGERPRINT = "fingerprint.txt"
OUTSIDE = ".outside.json"               # beside a copy of the project: the files outside it (blender/server_link.py)
TILES = ("<UDIM>", "<UVTILE>")           # Blender's place-holders in the path of a tiled picture
_JOB_TEXT = ("shot", "animation", "camera", "quality", "scheme")
JOB_KEYS = ("id", "kind", *_JOB_TEXT, "watermark", "piece", "instructions", "scale")
# what a render writes; a server that offers anything else is not believed
COMES_BACK = (".png", ".jpg", ".jpeg", ".exr", ".tif", ".tiff", ".webp", ".mp4", ".pdf", ".txt")


def core(name: str):
    """A module of ``fresing_render/core`` in a program that has no Blender (the package itself needs one)."""
    if "_fresing_core" not in sys.modules:
        pkg = types.ModuleType("_fresing_core")
        pkg.__path__ = [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "core")]
        sys.modules["_fresing_core"] = pkg
    return importlib.import_module("_fresing_core." + name)


# ---------------------------------------------------------------------------------------------------------------------
# a file as parts

def _blocks(fh, size: int):
    """(start, length) of a .blend's blocks (Blender 5's 64-bit block heads), or None when the file is not one."""
    if not fh.read(17).startswith(b"BLENDER17-01v"):
        return None
    out, at = [], 17
    while at + 32 <= size:
        fh.seek(at)
        h = fh.read(32)
        length = struct.unpack("<q", h[16:24])[0]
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
    ends, start = set(), 0
    for at, length in blocks or ():
        if length >= SMALL:                       # a big block: its own part(s)
            ends.update((at, at + length))
            start = at + length
        elif at + length - start >= SMALL:
            ends.add(at + length)
            start = at + length
    out, at = [], 0
    for e in sorted(e for e in ends if 0 < e < size) + [size]:
        while at < e:
            n = min(BIG, e - at)
            out.append((at, n))
            at += n
    return out


def parts(path: str) -> list[tuple[str, int, int]]:
    """(sha256, start, length) of every part."""
    out = []
    pieces = cuts(path)
    with open(path, "rb") as fh:
        for at, n in pieces:
            fh.seek(at)
            data = fh.read(n)
            if len(data) != n:
                raise OSError(f"{os.path.basename(path)} changed while it was read")
            out.append((hashlib.sha256(data).hexdigest(), at, n))
    return out


def pack(data: bytes) -> bytes:
    """One part as sent: b"z" + zlib, or b"r" + as it is when that is hardly smaller (pictures)."""
    z = zlib.compress(data, 1)
    return b"z" + z if len(z) < 0.97 * len(data) else b"r" + data


def unpack(body: bytes) -> bytes:
    if body[:1] == b"z":
        d = zlib.decompressobj()
        try:
            data = d.decompress(body[1:], BIG + 1)        # never more than a part may hold
        except zlib.error as exc:
            raise ValueError("the part arrived damaged") from exc
        if len(data) > BIG or not d.eof:
            raise ValueError("a part that is too big, or cut off")
        return data
    if body[:1] == b"r" and len(body) <= BIG + 1:
        return body[1:]
    raise ValueError("not a part")


def file_sha(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        while data := fh.read(BIG):
            h.update(data)
    return h.hexdigest()


# ---------------------------------------------------------------------------------------------------------------------
# names

_BAD = re.compile(r'[\x00-\x1f\x7f<>:"/\\|?*]')
_DEVICE = re.compile(r"(con|prn|aux|nul|com[0-9¹²³]|lpt[0-9¹²³]|conin\$|conout\$)\s*(\.|$)", re.I)


def _bytes(text: str) -> int:
    return len(text.encode("utf-8", "replace"))


def _cut(text: str, end: str, most: int) -> str:
    """The start of ``text``, the sum of all of it, and ``end``: two long names never become one (task 0937), and a row of
    pictures keeps one name with its numbers behind it."""
    sum_ = f"~{zlib.crc32(text.encode('utf-8', 'replace')):08x}"
    room = max(0, most - _bytes(sum_ + end))
    return text.encode("utf-8", "replace")[:room].decode("utf-8", "ignore") + sum_ + end


def safe_name(name: str, most: int = 200) -> str:
    """A file name without a folder that both Windows and Linux can write (up to 255 bytes; the short ``most`` leaves room
    for a working name); '' = there is nothing left of it."""
    name = _BAD.sub("_", name.replace("\\", "/").rsplit("/", 1)[-1])
    if _bytes(name) > most:                                   # Linux counts bytes, Windows characters
        stem, ext = os.path.splitext(name)
        if len(ext) >= 20:
            stem, ext = name, ""
        m = re.fullmatch(r"(.*?)(\d{1,20})(\D*)", stem, re.S)
        name = _cut(m[1] + m[3], "_" + m[2] + ext, most) if m else _cut(stem, ext, most)
    name = name.strip(" .")
    if _DEVICE.match(name):
        name = "_" + name
    return "" if name in ("", ".", "..") or any(0xD800 <= ord(c) <= 0xDFFF for c in name) else name


def safe_row(name: str, files: list[str]) -> tuple[str, list[str]]:
    """The safe names of a picture as the project says it (with the place-holder of a tiled one) and of its files."""
    files = [f.replace("\\", "/").rsplit("/", 1)[-1] for f in files]
    t = next((t for t in TILES if t in name), "")
    if not t:
        name = name.replace("\\", "/").rsplit("/", 1)[-1]
        mine = safe_name(name)                                 # (a file that belongs to it, "….beds.npz", keeps its name)
        return mine, [mine + f[len(name):] if f.startswith(name) else safe_name(f) for f in files]
    a, b = name.replace("\\", "/").rsplit("/", 1)[-1].split(t, 1)
    if max(map(_bytes, [name, *files])) > 200:                 # the tile's number stays readable, wherever it stood
        ext = os.path.splitext(b)[1]
        ext = ext if len(ext) < 20 else ""
        base = _cut(a + b[:len(b) - len(ext)], "", 160)

        def one(tile):
            return safe_name(f"{base}.{tile}{ext}")
    else:
        def one(tile):
            return safe_name(a + tile + b)
    return one("FRTILE").replace("FRTILE", t), [one(f[len(a):len(f) - len(b)]) for f in files]


def is_safe(name, most: int = 200) -> bool:
    return isinstance(name, str) and bool(name) and name == safe_name(name, most)


def is_sha(text) -> bool:
    return isinstance(text, str) and re.fullmatch(r"[0-9a-f]{64}", text) is not None


def is_id(text) -> bool:
    return isinstance(text, str) and re.fullmatch(r"[A-Za-z0-9_-]{4,64}", text) is not None


def is_user(text) -> bool:
    return isinstance(text, str) and re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,31}", text) is not None


def is_key(text) -> bool:
    """What a key can look like: one line of plain letters."""
    return isinstance(text, str) and re.fullmatch(r"[\x21-\x7e]{1,500}", text) is not None


def pc_path(path: str, base: str) -> str:
    """The whole path a file has on the PC, as a key: ``path`` as a project in the folder ``base`` says it ('//…' = from
    there), read the way that PC reads it – also on a server with another system."""
    win = re.match(r"[A-Za-z]:[\\/]|\\\\", base) is not None
    mod = ntpath if win else posixpath
    if path.startswith("//"):
        path = mod.join(base, path[2:])
    path = mod.normpath(path)
    return path.lower() if win else path


def _tiled(name: str) -> str:
    for t in TILES:
        name = name.replace(t, "1001")
    return name


def check_manifest(m) -> str:
    """'' or why the server refuses a run's list. Every name in it becomes a path on the server: nothing is trusted."""
    if not isinstance(m, dict) or m.get("protocol") != PROTOCOL:
        return "this app and the server do not speak the same version"
    if not is_id(m.get("id")):
        return "a run without a proper number"
    files, jobs, outside = m.get("files"), m.get("jobs"), m.get("outside", {})
    if not isinstance(files, list) or not isinstance(jobs, list) or not isinstance(outside, dict) or not jobs \
            or len(jobs) > 1000 or len(files) > MOST_FILES:
        return "not a list of files and jobs"
    ids = [j.get("id") if isinstance(j, dict) else None for j in jobs]
    if not all(is_id(i) for i in ids) or len({i.lower() for i in ids}) != len(ids):
        return "a job without a number of its own"
    seen = set()
    for f in files:
        to = f.get("to") if isinstance(f, dict) else None
        bits = to.split("/") if isinstance(to, str) else []
        ok = len(bits) >= 3 and bits[0] in ("projects", "files", "cache", "out") and all(is_safe(b, 255) for b in bits) \
            and len(to) < 1000 and to not in seen
        if ok and bits[0] == "out":              # frames the PC has already: nothing else goes there
            ok = len(bits) == 4 and bits[1] in ids and (bits[3] == FINGERPRINT or FRAME.fullmatch(bits[3]))
        if not ok:
            return f"a file name the server does not take: {str(to)[:80]!r}"
        seen.add(to)
        if not isinstance(f.get("parts"), list) or not all(is_sha(h) for h in f["parts"]):
            return "a file without its parts"
    if any("/".join(to.split("/")[:n]) in seen for to in seen for n in range(3, to.count("/") + 1)):
        return "a file name the server does not take: one is another's folder"
    for j in jobs:
        if j.get("blend") not in seen or not j["blend"].startswith("projects/"):
            return "a job without its project"
        if j.get("kind") not in KINDS or any(not isinstance(j.get(k, ""), str) for k in _JOB_TEXT):
            return "a job with a setting of the wrong kind"
        piece, scale = j.get("piece") or [], j.get("scale") or 0
        if not isinstance(piece, list) or any(type(x) is not int for x in piece) or len(piece) > 2 \
                or isinstance(scale, bool) or not isinstance(scale, (int, float)) or not 0 <= scale <= 1 \
                or not isinstance(j.get("instructions") or {}, dict):
            return "a job with a setting of the wrong kind"
    for blend, o in outside.items():
        if blend not in seen or not isinstance(o, dict) or not isinstance(o.get("home"), str) or any(
                not isinstance(o.get(k), dict) or any(not isinstance(v, str) or not (
                    v in seen or v.split("/")[0] in ("files", "cache") and v.count("/") >= 2
                    and all(is_safe(_tiled(b)) for b in v.split("/"))) for v in o[k].values())
                for k in ("said", "full")):
            return "a list of outside files the server does not take"
    return ""


# ---------------------------------------------------------------------------------------------------------------------
# addresses

# this PC itself, a home or company network, an address a PC gives itself, Tailscale; the same for IPv6
_PRIVATE = [ipaddress.ip_network(n) for n in ("127.0.0.0/8", "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16",
                                              "169.254.0.0/16", "100.64.0.0/10", "::1/128", "fc00::/7", "fe80::/10")]


def private(address: str) -> bool:
    """An address only a private network reaches. A name is not one: look it up first."""
    try:
        ip = ipaddress.ip_address(str(address).split("%")[0])
    except ValueError:
        return False
    ip = getattr(ip, "ipv4_mapped", None) or ip
    return any(ip.version == n.version and ip in n for n in _PRIVATE)
