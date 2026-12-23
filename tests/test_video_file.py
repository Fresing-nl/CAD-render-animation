"""Task 0849: a video is only "made" when it can be played – ``core/video_file.py``, the safe writer of PDFs and lists, the
"also" copy. No Blender."""

import errno
import os

import pytest

from fresing_render.core import csv_out, locations, pdf, picture_file as P, video_file as V

FILM = os.path.join(os.path.dirname(__file__), "..", "fresing_render", "data", "hmi_720p25.mp4")   # 300 frames, 25 fps


@pytest.fixture()
def film(tmp_path):
    data = open(FILM, "rb").read()

    def write(body):
        path = tmp_path / "film.mp4"
        path.write_bytes(body)
        return str(path)
    return data, write


def test_a_whole_video_is_read():
    got = V.check(FILM, 300, 25, (1280, 720))
    assert got["frames"] == 300 and got["seconds"] == pytest.approx(12.0) and got["size"] == (1280, 720)


@pytest.mark.parametrize("share", [0.0, 0.001, 0.2, 0.5, 0.9, 0.999])
def test_a_video_cut_off_anywhere_is_found(film, share):
    data, write = film
    with pytest.raises(P.Broken):
        V.check(write(data[:int(len(data) * share)]))
    with pytest.raises(P.Broken):
        V.check(write(data[:-1]))


def test_a_hole_in_the_pictures_is_found(film):
    data, write = film
    at = data.index(b"mdat") + 4
    n = int.from_bytes(data[at - 8:at - 4], "big") - 8
    a = at + n // 2
    with pytest.raises(P.Broken):
        V.check(write(data[:a] + bytes(4096) + data[a + 4096:]))


def test_an_index_with_a_wrong_number_never_crashes(film):
    """Every byte of the index in turn set to 255: refused in words or read, never another error."""
    data, write = film
    at = data.index(b"moov")
    n = int.from_bytes(data[at - 4:at], "big")
    for k in range(at, at + n - 4, max(1, n // 150)):
        try:
            V.check(write(data[:k] + b"\xff" + data[k + 1:]))
        except P.Broken:
            pass


def test_the_wrong_length_size_or_no_sound_is_said(film):
    with pytest.raises(P.Broken, match="holds 300 pictures, not 301"):
        V.check(FILM, 301, 25)
    with pytest.raises(P.Broken, match="12.0 s long, not 10.0 s"):
        V.check(FILM, 300, 30)
    with pytest.raises(P.Broken, match="1280 x 720 pixels, not 640 x 360"):
        V.check(FILM, 300, 25, (640, 360))
    with pytest.raises(P.Broken, match="no sound"):
        V.check(FILM, 300, 25, sound=True)
    with pytest.raises(P.Broken, match="no MP4"):
        V.check(film[1](b"\x89PNG\r\n\x1a\n" + bytes(200)))


def test_room_in_words():
    gb = 1024 ** 3
    assert V.room_words(3 * gb, 1.2 * gb) == "about 3 GB needed, 1.2 GB free"
    assert V.room_words(0.3 * gb, 20 * 1024 ** 2) == "about 307 MB needed, 20 MB free"
    assert V.room_words(gb, 2 * gb) == "" and V.room_words(gb, None) == ""
    film = V.film_bytes(1920, 1080, 240, 240)
    assert 0.4 * gb < film < 1.5 * gb and V.film_bytes(1920, 1080, 0, 240) < film / 5
    assert V.film_bytes(1920, 1080, 100, 0, 5e6) == 5e8


def test_a_folder_not_made_yet_answers_for_its_drive(tmp_path):
    assert V.free_at(str(tmp_path / "a" / "b" / "c")) == pytest.approx(P.free_space(str(tmp_path)), rel=0.05)


def test_put_moves_a_video_and_keeps_the_older_one_until_then(tmp_path, monkeypatch):
    made, final = tmp_path / "made.mp4", tmp_path / "film.mp4"
    made.write_bytes(b"new")
    final.write_bytes(b"old")
    monkeypatch.setattr(P, "_write", lambda *a: pytest.fail("copied on the same drive"))
    assert P.put(str(made), str(final), replace=True, move=True) == str(final)
    assert final.read_bytes() == b"new" and os.listdir(tmp_path) == ["film.mp4"]


def test_a_video_open_in_a_player_stays_and_the_new_one_gets_the_next_name(tmp_path, monkeypatch):
    made, final = tmp_path / "made.mp4", tmp_path / "film.mp4"
    made.write_bytes(b"new")
    final.write_bytes(b"old")
    monkeypatch.setattr(P, "PAUSE", 0.0)

    def held(a, b):
        raise PermissionError(errno.EACCES, "held", b)
    monkeypatch.setattr(P.os, "replace", held)
    got = P.put(str(made), str(final), replace=True, move=True)
    assert os.path.basename(got) == "film_002.mp4" and open(got, "rb").read() == b"new"
    assert final.read_bytes() == b"old" and sorted(os.listdir(tmp_path)) == ["film.mp4", "film_002.mp4"]


def test_another_drive_gets_a_compared_copy(tmp_path, monkeypatch):
    made, final = tmp_path / "made.mp4", tmp_path / "out" / "film.mp4"
    final.parent.mkdir()
    made.write_bytes(b"new")
    real = os.rename

    def rename(a, b):
        if a == str(made):
            raise OSError(errno.EXDEV, "Invalid cross-device link")
        real(a, b)
    monkeypatch.setattr(P.os, "rename", rename)
    assert P.put(str(made), str(final), replace=True, move=True) == str(final)
    assert final.read_bytes() == b"new" and os.listdir(final.parent) == ["film.mp4"]


# ---------------------------------------------------------------------------------------------------------------------
# PDFs, lists, the "also" copy: files that end at a size, as on a full disk
# ---------------------------------------------------------------------------------------------------------------------

@pytest.fixture()
def full():
    resource = pytest.importorskip("resource")
    old = resource.getrlimit(resource.RLIMIT_FSIZE)
    yield lambda size: resource.setrlimit(resource.RLIMIT_FSIZE, (size, old[1]))
    resource.setrlimit(resource.RLIMIT_FSIZE, old)


def _pdf(path):
    d = pdf.Document("T")
    d.add_image(os.urandom(300 * 100 * 3), 300, 100)
    return d.write(path)


WRITERS = {"list.csv": lambda p: csv_out.write(p, [["part", i, 1.5] for i in range(5000)]),
           "welds.csv": lambda p: csv_out.save(p, "weld\r\n" * 5000),
           "plan.pdf": _pdf}


@pytest.mark.parametrize("name", WRITERS)
def test_a_refused_pdf_or_list_leaves_the_older_one(tmp_path, full, name):
    path = tmp_path / name
    path.write_bytes(b"the older one")
    full(20000)
    with pytest.raises(OSError):
        WRITERS[name](str(path))
    full(-1)
    assert path.read_bytes() == b"the older one" and os.listdir(tmp_path) == [name], "nothing half is left"
    WRITERS[name](str(path))
    assert path.stat().st_size > 20000 and os.listdir(tmp_path) == [name]


def test_a_list_open_in_excel_is_said(tmp_path, monkeypatch):
    path = tmp_path / "list.csv"
    path.write_bytes(b"open")
    monkeypatch.setattr(P, "PAUSE", 0.0)

    def held(a, b):
        raise PermissionError(errno.EACCES, "Permission denied", b)
    monkeypatch.setattr(P.os, "replace", held)
    with pytest.raises(OSError) as err:
        csv_out.write(str(path), [["a", 1]])
    assert P.refused(err.value, "The parts list") == \
        "The parts list could not be saved: it is open in another program, or write-protected"
    assert path.read_bytes() == b"open" and os.listdir(tmp_path) == ["list.csv"]
    new = tmp_path / "new.csv"                            # a share that lets files be made but not renamed
    csv_out.write(str(new), [["a", 1]])
    assert new.read_bytes().endswith(b"a,1\r\n") and len(os.listdir(tmp_path)) == 2


def test_an_also_copy_is_whole_or_not_there(tmp_path, full):
    src, dest = tmp_path / "page.html", tmp_path / "Server"
    src.write_bytes(os.urandom(100_000))
    frames = tmp_path / "frames"
    frames.mkdir()
    for i in range(3):
        (frames / f"{i}.png").write_bytes(os.urandom(10_000 if i < 2 else 100_000))
    full(50_000)
    for what in (src, frames):
        with pytest.raises(OSError):
            locations.copy_output(str(what), str(dest))
        assert os.listdir(dest) == [], "no cut-off copy is left"
    full(-1)
    assert open(locations.copy_output(str(src), str(dest)), "rb").read() == src.read_bytes()
    assert len(os.listdir(locations.copy_output(str(frames), str(dest)))) == 3
