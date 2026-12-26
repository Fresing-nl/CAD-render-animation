"""Task 0698 – clips, time tests and cameras (fix wave 14 Dec; reports 0663 rows 7, 14, 19 and choice 1, 0665 F4 rows
9 and 10): the e-mail clip's 480 x 270 size on a slow PC, a From – to piece keeps the Time test of its film, the
product video keeps the whole machine in the picture, "Whole model" frames the machine and not the workshop, a camera
above the workshop's roof says so, the title card from the project's name and the brand kit's logo by default."""

from __future__ import annotations

import math
import os
import sys

import numpy as np
import pytest

from fresing_render.core import estimate as E

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Vector  # noqa: E402

import fresing_render  # noqa: E402

sys.path.insert(0, os.path.dirname(__file__))
from test_studio_cameras import CRANE, _scene  # noqa: E402

LINE = "130.0 s per frame on CPU: about 4.5 h for 125 frames at 960x540"


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


# ---- pure Python ------------------------------------------------------------------------------------------------

def test_a_whole_film_test_holds_for_its_piece():
    """0663 #7: From – to took 8 frames of a tested 125-frame film – the test still holds and says the piece's time."""
    assert E.test_changed("final", LINE, "final", 960, 540, 8)                       # as before without the film's
    assert not E.test_changed("final", LINE, "final", 960, 540, 8, film_frames=125)  # frames: a piece of it
    assert E.test_changed("draft", LINE, "final", 960, 540, 8, film_frames=125)      # another quality
    assert E.test_changed("final", LINE, "final", 1920, 1080, 8, film_frames=125)    # another size
    assert E.test_changed("final", LINE, "final", 960, 540, 60, film_frames=150)     # the film itself changed
    piece = "130.0 s per frame on CPU: about 17 min for 8 frames at 960x540"
    assert not E.test_changed("final", piece, "final", 960, 540, 8, test_piece=(10, 17), piece=(10, 17))
    assert E.test_changed("final", piece, "final", 960, 540, 8, test_piece=(10, 17), piece=(40, 47))
    assert E.test_line(LINE, 8) == "130.0 s per frame on CPU: about 17 min for 8 frames at 960x540"
    assert E.test_line(LINE, 125) == LINE


def test_the_270p_size_is_for_the_email_clip_only():
    from fresing_render.core import presets
    assert presets.compute("presentation", "mail").width == 480 and presets.compute("presentation", "mail").height == 270
    secs = lambda **c: 100.0 if c else 400.0                                       # noqa: E731
    assert E.EMAIL_SMALLER["preview"] == "mail" and E.SIZE_NAMES["mail"] == "270p"
    assert E.smaller(True, secs, "draft", "preview", None) == []                  # other videos stop at 540p
    assert E.smaller(False, secs, "draft", "preview", None) == []
    from fresing_render.blender import props
    assert "mail" not in [k for k, *_ in props.RES_ITEMS]                     # the stills' sizes stay as they are


# ---- the e-mail clip on a slow PC (0663 #7) -----------------------------------------------------------------------

def _crane(tmp_path, monkeypatch=None):
    sc = _scene(tmp_path, CRANE)
    from fresing_render.blender import workspaces
    workspaces.use_all(sc)
    if monkeypatch is not None:
        from fresing_render.blender import queue
        monkeypatch.setattr(queue, "start", lambda context, only=None: str(tmp_path))
    return sc


def test_the_email_clip_offers_half_size_on_a_slow_pc(tmp_path, monkeypatch):
    from fresing_render.blender import email_clip, estimate
    sc = _crane(tmp_path, monkeypatch)
    monkeypatch.setattr(estimate, "email_seconds",
                        lambda scene, mode=None, quality=None, resolution=None: 6480.0 if resolution != "mail"
                        else 1620.0)
    make = estimate.Make("EMAIL", "fresing.email_clip", {"mode": "TURN"})
    got = estimate.choices(sc, make)
    assert [c.key for c in got] == ["HALF"] and "270p" in got[0].label, got
    assert estimate.smaller(sc, make, "HALF") == "Size: 480 × 270"
    info = email_clip.make(sc, "TURN")
    a = info["animation"]
    assert a.out_resolution == "mail" and email_clip.size_words(sc) == "480 × 270"
    assert estimate.choices(sc, make) == []                     # the smallest already


# ---- From – to keeps the Time test (0663 #7) -----------------------------------------------------------------------

def test_from_to_keeps_the_time_test_of_its_film(tmp_path):
    from fresing_render.blender import estimate, queue, ui_video
    from test_web3d_panel import Rec
    sc = _crane(tmp_path)
    a = sc.fresing.animations.add()
    a.name, a.quality, a.out_resolution = "Film", "final", "preview"
    b = a.blocks.add()
    b.kind, b.duration = "CAMERA", 4.96
    fps, frames = estimate._film(a)
    j = sc.fresing.queue.add()
    j.job_id, j.kind, j.animation, j.status, j.quality = "t1", "TEST", a.name, "DONE", "final"
    j.message = f"130.0 s per frame on CPU: about 4.5 h for {frames} frames at 960x540"
    a.piece_on, a.piece_from, a.piece_to = True, 1.0, 1.3
    first, last = queue.piece_of(a)
    n = last - first + 1
    assert 0 < n < frames
    items = []
    ui_video.draw_time_test(Rec(items), bpy.context, a)
    words = [i[2] for i in items if i[0] == "label"]
    assert E.CHANGED not in words, words
    assert any(f"for {n} frames at 960x540" in w for w in words), words
    secs = estimate.video_seconds(sc, a)                        # Render animation's estimate: the test, its frames
    assert secs == pytest.approx(E.START + 130.0 * n)
    a.quality = "draft"                                         # another setting: test again
    items = []
    ui_video.draw_time_test(Rec(items), bpy.context, a)
    assert E.CHANGED in [i[2] for i in items if i[0] == "label"]


# ---- the product video keeps the whole machine in the picture (0663 #14) ------------------------------------------

def _outside(sc, cam) -> float:
    """How far the machine reaches past the picture's edge (0 = all inside), as a share of the picture."""
    from bpy_extras.object_utils import world_to_camera_view
    from fresing_render.blender import cameras
    pts = cameras._points(sc)
    v = np.array([tuple(world_to_camera_view(sc, cam, Vector(tuple(p)))) for p in pts])
    return float(max(0.0, (v[:, 0] - 1).max(), (-v[:, 0]).max(), (v[:, 1] - 1).max(), (-v[:, 1]).max()))


def test_the_product_video_keeps_the_whole_machine_in_the_picture(tmp_path):
    from fresing_render.blender import animation, product_video, tour
    sc = _crane(tmp_path)
    j = tour._boom_joint(sc)
    j.use_limits, j.rot_min, j.rot_max = True, 0.0, math.radians(40)
    s = sc.fresing
    s.out_format, s.pv_seconds = "presentation", "30"
    info = product_video.make(sc)
    a = info["animation"]
    assert not any(b.kind == "CAMERA" and b.camera_mode == "AIM" for b in a.blocks)
    built = animation.bake(sc, a)
    fps = animation.fps_of(a)
    whole = product_video._whole_frames(a)
    worst = []
    sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
    for f in range(1, min(built["frames"], whole) + 1, 4):
        sc.frame_set(f)
        worst.append((_outside(sc, sc.camera), round(f / fps, 1)))
    animation.clear_keys(sc)
    assert max(worst)[0] < 0.01, sorted(worst, reverse=True)[:5]          # was 0.53 at 12 s (the boom watched)
    assert len(worst) > 60                                                # the turn and the boom both checked


def test_the_product_video_says_where_the_motions_come_from(tmp_path):
    from fresing_render.blender import product_video
    sc = _crane(tmp_path)
    info = product_video.make(sc)
    text = product_video.status(info)
    assert "Machine builder" in text and "ask who set up the model" in text, text
    assert not any(b.kind == "JOINT" for b in info["animation"].blocks)   # nothing guessed from names


# ---- title card and logo (0663 #19) ---------------------------------------------------------------------------------

def test_the_title_card_reads_the_project_name(tmp_path):
    from fresing_render.blender import product_video, video
    assert video.readable_name("TEST.MILL.ENCLOSED") == "Test mill enclosed"
    assert video.readable_name("Pump unit_2") == "Pump unit 2"
    sc = _crane(tmp_path)
    assert video.project_title(sc) == "Test crane"
    a = sc.fresing.animations.add()
    a.name, a.fin_title_on = "Film", True
    assert video.finishing_for_animation(sc, a).title == "Test crane"     # an empty title: the project's name
    a.fin_title = "My crane"
    assert video.finishing_for_animation(sc, a).title == "My crane"
    path = os.path.join(str(tmp_path), "Mill quote.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    assert video.project_title(bpy.context.scene) == "Mill quote"
    assert product_video.make(bpy.context.scene)["animation"].fin_title == "Mill quote"


def test_a_new_product_video_takes_the_brand_kits_logo(tmp_path):
    from fresing_render.blender import product_video, video
    sc = _crane(tmp_path)
    logo = os.path.join(video.brand_dir(), "fresing-render-mark_colour_128px.png")
    sc.fresing.brand_logo = logo
    a = product_video.make(sc)["animation"]
    assert a.fin_logo == "BR"
    a.fin_logo = "NONE"                                                    # the owner's own choice stays
    assert product_video.make(sc)["animation"].fin_logo == "NONE"


# ---- cameras and the workshop (0665 #9, #10) ------------------------------------------------------------------------

def _crane_in_workshop(tmp_path):
    from fresing_render.blender import maker_workshop as MW
    from fresing_render.core import workshop as W
    sc = _crane(tmp_path)
    MW.forget()
    MW.new_from(sc, W.example())
    bpy.context.view_layer.update()
    MW.place_machine(sc, 12.0, 8.0)
    bpy.context.view_layer.update()
    return sc


def test_whole_model_frames_the_machine_not_the_workshop(tmp_path):
    from fresing_render.blender import build, cameras
    sc = _crane_in_workshop(tmp_path)
    assert any(r.get("fr_ws_doors") for r in build.model_roots(sc)), "the example workshop has doors that open"
    pts = cameras._points(sc)
    size = pts.max(axis=0) - pts.min(axis=0)
    assert size[0] < 8.5 and size[1] < 3.5, size                          # the crane's 8 x 3 m, not the hall's 38 m
    pts2, _sel = cameras.frame_points(sc, "MODEL")
    assert (pts2.max(axis=0) - pts2.min(axis=0))[0] < 8.5
    cam = cameras.add_camera(sc, "LOW", name="Hero")                        # 3/4 hero, low
    bpy.context.view_layer.update()
    assert _outside(sc, cam) < 0.01
    crane = [o for o in cameras.machine_parts(sc)]
    mid = sum((o.matrix_world.translation for o in crane), Vector()) / len(crane)
    seen = np.array(tuple(bpy_extras_view(sc, cam, mid)))
    assert 0.2 < seen[0] < 0.8 and 0.2 < seen[1] < 0.8, seen                # the crane in the middle of the picture


def bpy_extras_view(sc, cam, p):
    from bpy_extras.object_utils import world_to_camera_view
    return world_to_camera_view(sc, cam, p)


def test_a_camera_above_the_roof_says_so(tmp_path):
    from fresing_render.blender import cameras
    sc = _crane_in_workshop(tmp_path)
    pts = cameras._points(sc)
    mid = (pts.min(axis=0) + pts.max(axis=0)) / 2
    above = [tuple(mid + np.array((3.0 * math.cos(a), 3.0 * math.sin(a), 25.0))) for a in np.linspace(0, 6, 6)]
    words = cameras.blocked_words(sc, above)
    assert "above the roof" in words, words
    inside = [tuple(mid + np.array((6.0, -4.0, 1.5)))]
    assert cameras.blocked_words(sc, inside) == ""
    outside = [tuple(mid + np.array((0.0, -40.0, 1.5)))]
    assert "wall" in cameras.blocked_words(sc, outside)
    half = above[:3] + inside * 3
    assert "for 3 of 6 moments" in cameras.blocked_words(sc, half)


def test_an_orbit_above_the_roof_says_so(tmp_path):
    from fresing_render.blender import cameras
    sc = _crane_in_workshop(tmp_path)
    pts = cameras._points(sc)
    mid = (pts.min(axis=0) + pts.max(axis=0)) / 2
    cam = cameras.add_camera(sc, "TOP", name="Over")
    cam.location = Vector(tuple(mid + np.array((0.0, 0.0, 30.0))))
    bpy.context.view_layer.update()
    pos = cameras.orbit_positions(sc, cam, 2 * math.pi, 12)
    assert len(pos) == 13 and "above the roof" in cameras.blocked_words(sc, pos)


def test_no_workshop_no_words(tmp_path):
    from fresing_render.blender import cameras
    sc = _crane(tmp_path)
    assert not cameras.has_shell(sc)
    assert cameras.blocked_words(sc, [(0.0, 0.0, 50.0)]) == ""
