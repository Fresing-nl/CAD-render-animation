"""Task 0835b: a picture is only "saved" when it can be opened – the file check, the swap and the words (no Blender)."""

import errno
import os
import struct
import zlib

import pytest

from fresing_render.core import picture_file as P


def _chunk(kind, data):
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))


def png(w=7, h=5, rows=None, level=0):
    body = zlib.compress(b"".join(b"\0" + bytes((x * 9 + y) % 256 for x in range(w * 4)) for y in range(rows or h)), level)
    half = len(body) // 2
    return (b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
            + _chunk(b"IDAT", body[:half]) + _chunk(b"IDAT", body[half:]) + _chunk(b"IEND", b""))


def jpeg(w=7, h=5):
    def seg(mark, data):
        return b"\xff" + bytes([mark]) + struct.pack(">H", len(data) + 2) + data
    return (b"\xff\xd8" + seg(0xE0, b"JFIF\0\1\1\0\0\1\0\1\0\0") + seg(0xC0, struct.pack(">BHHB", 8, h, w, 3) + b"\0" * 9)
            + seg(0xDA, b"\3" + b"\0" * 9) + b"pixels\xff\x00more\xff\xd0pixels" + b"\xff\xd9")


@pytest.mark.parametrize("make", [png, jpeg])
def test_a_picture_cut_off_anywhere_is_not_whole(tmp_path, make):
    data, f = make(), tmp_path / "p"
    f.write_bytes(data)
    assert P.check(str(f)) == (7, 5) and P.check(str(f), (7, 5)) == (7, 5)
    with pytest.raises(P.Broken):
        P.check(str(f), (8, 5))
    for n in range(len(data)):
        f.write_bytes(data[:n])
        with pytest.raises(P.Broken):
            P.check(str(f))


def test_a_png_with_any_byte_wrong_or_rows_missing_is_not_whole(tmp_path):
    data, f = png(), tmp_path / "p.png"
    for n in range(len(data)):
        f.write_bytes(data[:n] + bytes([data[n] ^ 0x55]) + data[n + 1:])
        with pytest.raises(P.Broken):
            P.check(str(f))
    f.write_bytes(png(rows=4))
    with pytest.raises(P.Broken, match="rows"):
        P.check(str(f))


@pytest.fixture()
def made(tmp_path):
    (tmp_path / "work").mkdir()
    (tmp_path / "out").mkdir()
    f = tmp_path / "work" / "picture.png"
    f.write_bytes(png())
    old = tmp_path / "out" / "Front.png"
    old.write_bytes(b"the approved picture")
    return f, old


def test_put_never_over_an_older_picture_unless_told(made):
    f, old = made
    new = P.put(str(f), str(old))
    assert os.path.basename(new) == "Front_002.png" and old.read_bytes() == b"the approved picture"
    assert P.put(str(f), str(old), replace=True) == str(old) and old.read_bytes() == f.read_bytes()
    assert sorted(os.listdir(old.parent)) == ["Front.png", "Front_002.png"]


@pytest.mark.parametrize("fault", ["full", "short", "share"])
def test_a_refused_put_leaves_the_older_picture_and_nothing_half(made, monkeypatch, fault):
    f, old = made
    real = P.shutil.copyfileobj

    def copy(src, dst, n):
        if fault == "full":
            dst.write(src.read(20))
            raise OSError(errno.ENOSPC, "No space left on device")
        if fault == "short":                              # a share that says yes and keeps half
            dst.write(src.read(20))
            return
        real(src, dst, n)
    monkeypatch.setattr(P.shutil, "copyfileobj", copy)
    if fault == "share":
        def gone(_a, _b):
            raise OSError(errno.ENOTCONN, "Transport endpoint is not connected")
        monkeypatch.setattr(P.os, "replace", gone)
    with pytest.raises((OSError, P.Broken)) as exc:
        P.put(str(f), str(old), replace=True)
    assert P.words(exc.value) == {"full": "the disk is full", "short": "the folder did not keep the whole picture",
                                  "share": "the drive or share is not there any more"}[fault]
    assert os.listdir(old.parent) == ["Front.png"] and old.read_bytes() == b"the approved picture"


def test_a_picture_open_in_another_program_is_kept_and_so_is_the_new_one(made, monkeypatch):
    f, old = made
    monkeypatch.setattr(P, "PAUSE", 0.0)
    real, asked = os.replace, []

    def held(a, b):                                       # as Windows answers while the old one is open
        asked.append(b)
        if b == str(old):
            raise PermissionError(errno.EACCES, "Toegang geweigerd", a, None, b)
        real(a, b)
    monkeypatch.setattr(P.os, "replace", held)
    new = P.put(str(f), str(old), replace=True)
    assert os.path.basename(new) == "Front_002.png" and P.check(new) == (7, 5) and len(asked) == P.TRIES
    assert old.read_bytes() == b"the approved picture" and len(os.listdir(old.parent)) == 2


def test_the_words_are_plain_on_any_windows(monkeypatch):
    def err(no, win=None, name=None):
        e = OSError(no, "Er is onvoldoende schijfruimte", name)
        if win is not None:
            e.winerror = win
        return e
    assert P.words(err(errno.ENOSPC)) == P.words(err(errno.EINVAL, 112)) == P.words(err(errno.EACCES, 39)) == P.FULL
    assert P.words(err(errno.ENOENT, 53)) == P.LOST
    assert P.words(err(errno.EACCES)) == P.words(err(errno.EACCES, 5)) == "no permission to write there"
    assert P.words(err(errno.EACCES, 32)) == "it is open in another program"
    assert P.words(RuntimeError("Error: could not\nwrite")) == "could not write"
    monkeypatch.setattr(P, "WINDOWS", True)
    assert "too long (300 characters" in P.words(err(errno.ENOENT, None, "x" * 300))
    assert P.words(err(errno.EINVAL, None, "a?.png")) == "that name cannot be used for a file"
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Front.png")
    assert "Controlled folder access" in P.words(err(errno.ENOENT, None, here))      # the folder is there all the same
    assert P.words(err(errno.EINVAL, 1326, here)) == P.words(err(errno.EMFILE)) == "the PC refused to write there"
    monkeypatch.setattr(P, "_there", lambda _p: False)
    assert P.words(err(errno.ENOENT, 3, here)) == P.LOST


def test_a_name_taken_in_the_last_moment_is_not_written_over(made, monkeypatch):
    f, old = made
    old.unlink()
    real = P._rename_new

    def late(part, final):
        if final == str(old) and not old.exists():
            old.write_bytes(b"a colleague's picture")
        real(part, final)
    monkeypatch.setattr(P, "_rename_new", late)
    assert os.path.basename(P.put(str(f), str(old), replace=True)) == "Front_002.png"
    assert old.read_bytes() == b"a colleague's picture"


def test_a_drive_without_flush_and_a_share_without_rename_still_take_it(made, monkeypatch):
    f, old = made
    monkeypatch.setattr(P, "PAUSE", 0.0)

    def no_flush(_fd):
        raise OSError(errno.EBADF, "Bad file descriptor")

    def no_rename(_a, _b):
        raise PermissionError(errno.EACCES, "no")
    monkeypatch.setattr(P.os, "fsync", no_flush)
    assert P.check(P.put(str(f), str(old), replace=True)) == (7, 5)
    monkeypatch.setattr(P, "_rename_new", no_rename)
    new = P.put(str(f), str(old))
    assert P.check(new) == (7, 5) and sorted(os.listdir(old.parent)) == ["Front.png", "Front_002.png"]


def test_a_refused_folder_leaves_no_empty_ones(tmp_path):
    with pytest.raises(OSError) as exc:
        P.make_folder(str(tmp_path / "a" / "b" / ("x" * 300)))
    assert "too long" in P.words(exc.value) and os.listdir(tmp_path) == []
