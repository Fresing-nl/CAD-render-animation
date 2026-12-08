"""Task 0559 (0550 F7): the Video box's Time test – progress + Stop, the offer beside a long result, a stale result
greyed, the still's logo in the camera view, no path in the strip."""

import os
import sys

import pytest

from fresing_render.core import estimate as E

HERE = os.path.dirname(__file__)
LINE = "130.0 s per frame on NVIDIA GeForce RTX 3090: about 5 h 30 min for 150 frames at 1920x1080"


# ---- no Blender -------------------------------------------------------------------------------

def test_the_line_gives_its_frames_size_and_total():
    assert E.test_facts(LINE) == (150, 1920, 1080)
    assert E.test_total(LINE) == pytest.approx(130.0 * 150)
    assert E.test_is_long(LINE)
    assert not E.test_is_long("2.0 s per frame on CPU: about 5 min for 150 frames at 960x540")
    assert E.test_facts("Time test: 12 s for the only frame") is None and E.test_total("Time test: 12 s for the only frame") is None


def test_a_changed_setting_is_noticed():
    assert not E.test_changed("final", LINE, "final", 1920, 1080, 150)
    assert E.test_changed("final", LINE, "draft", 1920, 1080, 150)
    assert E.test_changed("final", LINE, "final", 960, 540, 150)
    assert E.test_changed("final", LINE, "final", 1920, 1080, 60)      # a piece of the film
    assert not E.test_changed("final", "Time test: 12 s for the only frame", "final", 960, 540, 1)


def test_the_progress_words():
    assert E.test_progress(5, None) == "frame 1 of 2"
    assert E.test_progress(5, 180) == "frame 1 of 2 – 3 min left"
    assert E.test_progress(50, 40) == "frame 2 of 2 – under 1 min left"


# ---- in Blender -------------------------------------------------------------------------------

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, finish_view, queue, ui_video  # noqa: E402

sys.path.insert(0, HERE)
from test_web3d_panel import Rec  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture()
def film():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    bpy.ops.fresing.anim_add()
    a = sc.fresing.animations[sc.fresing.animations_index]
    a.quality, a.out_resolution = "final", "hd"
    return sc, a


def _job(sc, a, status, message="", progress=0.0, quality="final"):
    j = sc.fresing.queue.add()
    j.job_id, j.kind, j.animation, j.status = "t1", "TEST", a.name, status
    j.message, j.progress, j.quality = message, progress, quality
    return j


def _draw(sc, a):
    items = []
    ui_video.draw_time_test(Rec(items), bpy.context, a)
    return items


def _ops(items):
    return [i[1] for i in items if i[0] == "op"]


def _line(sc, a, n=None):
    from fresing_render.blender import estimate
    w, h = estimate._video_size(a.out_format, a.out_resolution)
    n = n or estimate._film(a)[1]
    return f"130.0 s per frame on X: about 5 h for {n} frames at {w}x{h}"


def test_a_running_test_shows_its_frame_and_a_stop(film):
    sc, a = film
    _job(sc, a, "RUNNING", "Rendering the first frame (includes loading the model)", 5)
    items = _draw(sc, a)
    assert any("frame 1 of 2" in i[2] for i in items if i[0] == "label")
    assert "fresing.queue_stop" in _ops(items)
    assert not any("/" in i[2] and "root" in i[2] for i in items)


def test_a_long_result_offers_quick_look_and_from_to(film):
    sc, a = film
    _job(sc, a, "DONE", _line(sc, a))
    items = _draw(sc, a)
    assert "fresing.make_quick_look" in _ops(items)
    assert ("prop", "piece_on", "From – to", True) == items[[i[1] for i in items].index("piece_on")][:4]


def test_a_short_result_offers_nothing(film):
    sc, a = film
    from fresing_render.blender import estimate
    w, h = estimate._video_size(a.out_format, a.out_resolution)
    _job(sc, a, "DONE", f"2.0 s per frame on X: about 5 min for 150 frames at {w}x{h}")
    items = _draw(sc, a)
    assert "fresing.make_quick_look" not in _ops(items)


def test_a_changed_quality_greys_the_result(film):
    sc, a = film
    _job(sc, a, "DONE", _line(sc, a))
    a.quality = "draft"
    items = _draw(sc, a)
    text = [i for i in items if i[0] == "label"]
    assert any(i[2] == E.CHANGED and i[3] for i in text)
    assert all(not i[3] for i in text if "per frame" in i[2] or "5 h" in i[2] or "130.0" in i[2])
    assert "fresing.make_quick_look" not in _ops(items)


def test_esc_stops_only_a_running_test_over_the_side_panel(film):
    sc, a = film
    assert not ui_video.time_test_running(sc)
    _job(sc, a, "RUNNING", "", 5)
    assert ui_video.time_test_running(sc)


def test_the_still_card_shows_the_stills_logo(film):
    sc, a = film
    from fresing_render.blender import video
    sc.camera = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    sc.collection.objects.link(sc.camera)
    sc.fresing.brand_logo = os.path.join(video.brand_dir(), "fresing-logo_full_colour_2400px.png")
    a.fin_logo = "TR"
    sc.fresing.still_logo, sc.fresing.still_logo_size = "BL", 0.2
    pic = finish_view.picture(sc)
    video_logo = pic.of("image")[0]
    sc.fresing.finish_card_view = "STILL"
    still = finish_view.picture(sc).of("image")[0]
    assert (still.x, still.y) != (video_logo.x, video_logo.y), "the still's corner, not the video's"


def test_the_make_animation_window_shows_the_test_too(film):
    """The window of Make > Animation only said "Render animation says its time first": the Time test goes through the
    queue, not through Make's estimate, so nothing ever filled that line. It draws the test like the Video box."""
    from fresing_render.blender import ui_top
    sc, a = film
    job = _job(sc, a, "RUNNING", "", 5)
    items = []
    ui_top.draw_anim(Rec(items), bpy.context)
    assert any("frame 1 of 2" in i[2] for i in items if i[0] == "label")
    assert "fresing.queue_stop" in _ops(items)
    job.status, job.message = "DONE", _line(sc, a)
    items = []
    ui_top.draw_anim(Rec(items), bpy.context)
    assert any("5 h" in i[2] for i in items if i[0] == "label")
    assert "fresing.make_quick_look" in _ops(items)
