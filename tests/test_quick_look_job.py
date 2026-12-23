"""Task 0852c: Quick look as a job – its words and pace, the look without a graphics card, the PNG writer, the panel's rows
while it runs and before, Fast preview's warning. The drawing itself, Cancel and Esc need the app's window:
``tools/ui_test_quick_look.py``."""

import os
import sys
import zlib

import numpy as np
import pytest

from fresing_render.core import quick_look as Q

HERE = os.path.dirname(__file__)


# ---- no Blender -------------------------------------------------------------------------------

def test_the_progress_words():
    assert Q.progress_words(120, 526, 118) == "Quick look 120 of 526, about 2 min left"
    assert Q.progress_words(3, 24, 11) == "Quick look 3 of 24, about 10 s left"
    assert Q.progress_words(1, 24, None) == "Quick look 1 of 24"
    assert Q.progress_words(24, 24, 0.0) == "Quick look 24 of 24"
    assert Q.time_words(4 * 3600 + 11 * 60) == "about 4 h 10 min"
    assert Q.time_words(58) == Q.time_words(80) == "about 1 min"


def test_the_first_picture_does_not_count():
    """It also starts the drawing (6 s against 2 s measured): counted, the time said would be far too long."""
    p = Q.Pace(100)
    p.tick(6.0)
    assert p.left() is None
    p.tick(8.0)
    assert p.left() is None                      # one picture is not a measurement yet
    p.tick(10.0)
    assert p.per_picture() == 2.0 and p.left() == 97 * 2.0 and p.whole() == 200.0


def test_a_short_piece_never_divides_by_nothing():
    p = Q.Pace(1)
    p.tick(1.0)
    assert p.left() is None and p.whole() is None
    p = Q.Pace(2)
    p.tick(1.0)
    p.tick(1.5)
    assert p.left() == 0.0


def test_the_look_nobody_picked():
    assert Q.default_look("MATERIAL", no_card=True) == "SOLID"
    assert Q.default_look("MATERIAL", no_card=False) == Q.default_look("RENDERED", no_card=False) == "MATERIAL"
    assert Q.default_look("SOLID", no_card=False) == "SOLID"


def test_a_long_one_names_the_quick_way():
    text = Q.long_words(1200, "MATERIAL", 150, False)
    assert "about 20 min in Material preview" in text and "Solid takes about 2 min" in text
    assert "Only a piece of the film" in Q.long_words(300, "SOLID", None, False)
    assert "shorter piece" in Q.long_words(300, "SOLID", None, True)


def test_the_png_is_the_picture_the_right_way_up():
    px = np.random.default_rng(1).integers(0, 255, (5, 7, 4), np.uint8)
    data = Q.png_bytes(px)
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    i = data.index(b"IDAT")
    raw = zlib.decompress(data[i + 4:i + 4 + int.from_bytes(data[i - 4:i], "big")])
    rows = np.frombuffer(raw, np.uint8).reshape(5, 7 * 3 + 1)
    assert not rows[:, 0].any() and (rows[:, 1:].reshape(5, 7, 3) == px[::-1, :, :3]).all()


# ---- in Blender -------------------------------------------------------------------------------

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.blender import animation, queue, quick_look, ui_video  # noqa: E402

sys.path.insert(0, HERE)
from test_web3d_panel import Rec  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture()
def film(monkeypatch):
    monkeypatch.setitem(quick_look._S, "look", None)
    monkeypatch.setitem(quick_look.RUN, "job", None)
    s = bpy.context.scene.fresing
    s.animations.clear()
    a = s.animations.add()
    a.name = "Film"
    s.animations_index = 0
    return a


class _Job:
    text, progress, offer, solid_seconds, look, scene_name = "Quick look 3 of 9", 0.33, "", None, "MATERIAL", "Scene"


def _drawn(a):
    rec = Rec([])
    ui_video.draw_quick_look(rec, bpy.context, a)
    return rec.items


def test_the_queue_and_the_save_know_that_it_runs(film, monkeypatch):
    scene = bpy.context.scene
    assert queue.busy_job(scene) == ""
    job = _Job()
    job.scene_name = scene.name
    monkeypatch.setitem(quick_look.RUN, "job", job)
    assert queue.busy_job(scene) == "Quick look"
    assert not bpy.ops.fresing.make_quick_look.poll()


def test_the_button_and_the_rows_while_it_runs(film, monkeypatch):
    monkeypatch.setattr(Rec, "progress", lambda self, **k: self.items.append(("progress", "", k["text"])), raising=False)
    quick_look.pick_look("MATERIAL")
    before = str(_drawn(film))
    assert "Quick look (MP4, Material preview)" in before and "fresing.quick_look_look" in before
    job = _Job()
    monkeypatch.setitem(quick_look.RUN, "job", job)
    during = str(_drawn(film))
    assert "Quick look 3 of 9" in during and "fresing.quick_look_cancel" in during and "fresing.make_quick_look" not in during
    assert "fresing.quick_look_solid" not in during
    job.solid_seconds, job.offer = 150.0, Q.long_words(1200, "MATERIAL", 150.0, False)
    offered = str(_drawn(film))
    assert "Solid: about 2 min" in offered and "about 20 min" in offered


def test_the_buttons_only_set_flags(film, monkeypatch):
    job = _Job()
    job.cancel = job.to_solid = False
    monkeypatch.setitem(quick_look.RUN, "job", job)
    assert bpy.ops.fresing.quick_look_solid() == {"FINISHED"} and job.to_solid
    assert quick_look._S["look"] == "SOLID"
    assert bpy.ops.fresing.quick_look_cancel() == {"FINISHED"} and job.cancel


def test_fast_preview_says_where_it_is_slow(film, monkeypatch):
    monkeypatch.setattr(quick_look, "window_kind", lambda: "software")
    film.quality = "eevee"
    rec = Rec([])
    quick_look.draw_quality(rec, film)
    assert "fresing.eevee_slow" in str(rec.items)
    assert bpy.ops.fresing.eevee_slow() == {"FINISHED"} and film.quality == "draft"
    film.quality = "eevee"
    monkeypatch.setattr(quick_look, "window_kind", lambda: "card")
    rec = Rec([])
    quick_look.draw_quality(rec, film)
    assert "fresing.eevee_slow" not in str(rec.items)


def test_a_finished_file_takes_the_place_of_the_older_one_in_one_go(tmp_path, monkeypatch):
    made, path = tmp_path / "made.mp4", tmp_path / "film_quick_look.mp4"
    made.write_bytes(b"new")
    path.write_bytes(b"old")
    assert quick_look._put(str(made), str(path)) == str(path) and path.read_bytes() == b"new"
    real = os.replace

    def held(a, b):                              # Windows: a player holds the older film open
        if b == str(path):
            raise PermissionError(13, "in use")
        real(a, b)
    monkeypatch.setattr(os, "replace", held)
    made.write_bytes(b"newer")
    out = quick_look._put(str(made), str(path))
    assert out.endswith("film_quick_look_002.mp4") and open(out, "rb").read() == b"newer" and path.read_bytes() == b"new"
    assert sorted(p.name for p in tmp_path.iterdir() if p.name.startswith(".fr") or p.name.endswith(".part")) == []


def test_the_film_goes_through_the_camera_you_see(film, monkeypatch, tmp_path):
    """Task 0852b's rule in the job: a camera picked after the Build is the film's, and one picked while it
    draws stops it – never a film through two cameras."""
    from fresing_render.blender import cameras
    sc = bpy.context.scene
    film.fps = "25"
    bpy.ops.mesh.primitive_cube_add(size=1.0)
    one = cameras.add_camera(sc, "FRONT", name="One")
    two = cameras.add_camera(sc, "FRONT", name="Two")
    sc.camera = one
    animation.bake(sc, film)
    sc.camera = two
    seen = []

    class _Area:
        def as_pointer(self):
            return 1

    def draw(self, size, look):
        seen.append(self.scene.camera.name)
        return np.zeros((size[1], size[0], 4), np.uint8)

    monkeypatch.setattr(quick_look, "_view", lambda c: (None, _Area(), None, None))
    monkeypatch.setattr(quick_look.Job, "_draw", draw)
    monkeypatch.setattr(quick_look, "output_path", lambda *a: str(tmp_path / "q.mp4"))
    job = quick_look.Job(bpy.context, film, "SOLID", background=True)
    steps = job.steps()
    while len(seen) < 3:
        next(steps)
    assert set(seen) == {"Two"} and sc.camera == two
    sc.camera = one
    with pytest.raises(quick_look.Stopped, match="another camera"):
        for _ in steps:
            pass
    assert set(seen) == {"Two"} and not list(tmp_path.iterdir())
