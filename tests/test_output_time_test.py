"""Task 0566: the Turntable and the Product video have the Time test too – the button, 0559's progress / Stop /
result in their windows, a stale result greyed, a finished test feeding the turntable's estimate."""

import os
import sys

import pytest

from fresing_render.core import estimate as E

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import estimate, product_video, turntable, ui_video  # noqa: E402

sys.path.insert(0, os.path.dirname(__file__))
from test_web3d_panel import Rec  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def _output(tag, name):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    a = sc.fresing.animations.add()
    a.name, a[tag], a.quality, a.out_resolution = name, True, "final", "hd"
    return sc, a


def _job(sc, a, status, message="", progress=0.0, quality="final"):
    j = sc.fresing.queue.add()
    j.job_id, j.kind, j.animation, j.status = "t1", "TEST", a.name, status
    j.message, j.progress, j.quality = message, progress, quality
    return j


def _turn_expect(sc, a):
    from fresing_render.core import studio
    s = sc.fresing
    w, h = estimate._video_size(a.out_format, a.out_resolution)
    return s.turntable_quality, w, h, studio.turntable_timing(s.turntable_seconds, int(a.fps))[0]


def _draw_turn(sc, a):
    items = []
    ui_video.draw_output_time_test(Rec(items), bpy.context, a, "TURNTABLE", _turn_expect(sc, a))
    return items


def _ops(items):
    return [i[1] for i in items if i[0] == "op"]


def _line(sc, a, quality=None):
    q, w, h, n = _turn_expect(sc, a)
    return f"130.0 s per frame on X: about 5 min for {n} frames at {w}x{h}"


def test_the_turntable_has_the_button_before_anything_is_made():
    sc, a = _output(turntable.TAG, "Turntable")
    items = []
    ui_video.draw_output_time_test(Rec(items), bpy.context, None, "TURNTABLE", ("final", 1920, 1080, 250))
    assert "fresing.output_time_test" in _ops(items)
    assert [i for i in items if i[0] == "label"] == []


def test_the_turntable_shows_progress_stop_and_result():
    sc, a = _output(turntable.TAG, "Turntable")
    sc.fresing.turntable_quality = "final"
    job = _job(sc, a, "RUNNING", "", 5)
    items = _draw_turn(sc, a)
    assert any("frame 1 of 2" in i[2] for i in items if i[0] == "label")
    assert "fresing.queue_stop" in _ops(items)
    btn = [i for i in items if i[0] == "op" and i[1] == "fresing.output_time_test"][0]
    assert not btn[3], "the button waits while the test renders"
    job.status, job.message = "DONE", _line(sc, a)
    items = _draw_turn(sc, a)
    assert any("130.0 s per frame" in i[2] for i in items if i[0] == "label")
    assert "fresing.make_quick_look" not in _ops(items)


def test_a_changed_turntable_setting_greys_the_result():
    sc, a = _output(turntable.TAG, "Turntable")
    sc.fresing.turntable_quality = "final"
    _job(sc, a, "DONE", _line(sc, a))
    sc.fresing.turntable_quality = "draft"                      # the panel's own Quality, before Make runs again
    text = [i for i in _draw_turn(sc, a) if i[0] == "label"]
    assert any(i[2] == E.CHANGED for i in text)
    assert all(not i[3] for i in text if "130.0" in i[2])
    sc.fresing.turntable_quality = "final"
    sc.fresing.turntable_seconds += 2                           # another length = other frames
    assert any(i[2] == E.CHANGED for i in _draw_turn(sc, a) if i[0] == "label")


def test_a_finished_test_feeds_the_turntable_estimate():
    sc, a = _output(turntable.TAG, "Turntable")
    sc.fresing.turntable_quality = "final"
    n = _turn_expect(sc, a)[3]
    _job(sc, a, "DONE", _line(sc, a))
    assert estimate.turntable_seconds(sc) == pytest.approx(E.START + 130.0 * n)
    sc.fresing.turntable_quality = "draft"                      # not the same settings: no test is used
    assert estimate.turntable_seconds(sc) != pytest.approx(E.START + 130.0 * n)


def test_the_product_video_shows_the_test_too():
    sc, a = _output(product_video.TAG, "Product video")
    _job(sc, a, "RUNNING", "", 50)
    items = []
    ui_video.draw_output_time_test(Rec(items), bpy.context, a, "PRODUCT", None)
    assert any("frame 2 of 2" in i[2] for i in items if i[0] == "label")
    assert "fresing.queue_stop" in _ops(items)
    sc.fresing.queue[0].status = "DONE"
    w, h = estimate._video_size(a.out_format, a.out_resolution)
    fps, frames = estimate._film(a)
    sc.fresing.queue[0].message = f"2.0 s per frame on X: about 5 min for {frames} frames at {w}x{h}"
    items = []
    ui_video.draw_output_time_test(Rec(items), bpy.context, a, "PRODUCT", None)
    assert not any(i[2] == E.CHANGED for i in items if i[0] == "label")
    a.quality = "draft"
    items = []
    ui_video.draw_output_time_test(Rec(items), bpy.context, a, "PRODUCT", None)
    assert any(i[2] == E.CHANGED for i in items if i[0] == "label")


def test_the_panels_draw_it():
    from fresing_render.blender import ui_motion
    sc, a = _output(product_video.TAG, "Product video")
    items = []
    ui_motion._draw_product_video(Rec(items), bpy.context, window=True)
    assert "fresing.output_time_test" in _ops(items)


# ---- the button itself: it makes the output's animation, then adds the Time test job -------------

def _crane(tmp_path, monkeypatch):
    from test_studio_cameras import CRANE, _scene
    from fresing_render.blender import queue
    sc = _scene(tmp_path, CRANE)
    started = []
    monkeypatch.setattr(queue, "start", lambda context, only=None: started.append(only) or str(tmp_path))
    return sc, started


def test_the_turntable_button_makes_it_then_queues_a_test(tmp_path, monkeypatch):
    sc, started = _crane(tmp_path, monkeypatch)
    s = sc.fresing
    s.turntable_quality, s.turntable_seconds = "draft", 3.0
    assert turntable.find_animation(sc) is None
    assert bpy.ops.fresing.output_time_test("EXEC_DEFAULT", output="TURNTABLE") == {"FINISHED"}
    a = turntable.find_animation(sc)
    assert a is not None and a.quality == "draft"
    tests = [j for j in s.queue if j.kind == "TEST"]
    assert len(tests) == 1 and tests[0].animation == a.name and len(started) == 1
    assert not [j for j in s.queue if j.kind == "ANIMATION"], "a Time test, not the film"


def test_the_product_video_button_keeps_steps_the_user_changed(tmp_path, monkeypatch):
    sc, started = _crane(tmp_path, monkeypatch)
    assert bpy.ops.fresing.product_video() == {"FINISHED"}
    assert bpy.ops.fresing.output_time_test("EXEC_DEFAULT", output="PRODUCT") == {"FINISHED"}
    a = product_video.find_animation(sc)
    assert a is not None and [j.animation for j in sc.fresing.queue if j.kind == "TEST"] == [a.name]
    n = len(a.blocks)
    a.blocks[0].duration += 1.0                                  # the user's own change
    assert product_video.changed(sc)
    sc.fresing.queue[0].status = "DONE"
    assert bpy.ops.fresing.output_time_test("EXEC_DEFAULT", output="PRODUCT") == {"FINISHED"}
    assert len(a.blocks) == n and product_video.changed(sc), "not made again over the user's steps"


# ---- task 0698 (review 0667 anim #9 – #11) ---------------------------------------------------------------------

def test_the_client_view_time_test_makes_no_product_video(tmp_path, monkeypatch):
    """0667 #9: in the Client view the Time test of the Product video made a new animation and camera in the locked
    project; it now tests the video as it is, and with none it says where it is made."""
    from fresing_render.blender import lock, workspaces
    sc, started = _crane(tmp_path, monkeypatch)
    try:
        workspaces.switch(sc, "Client view")
        assert lock.ON[0] and workspaces.locked(sc)
        n_anim, n_obj = len(sc.fresing.animations), len(bpy.data.objects)
        assert bpy.ops.fresing.output_time_test("EXEC_DEFAULT", output="PRODUCT") == {"CANCELLED"}
        assert (len(sc.fresing.animations), len(bpy.data.objects)) == (n_anim, n_obj) and not started
        workspaces.switch(sc, "All functions")
        assert bpy.ops.fresing.product_video() == {"FINISHED"}
        a = product_video.find_animation(sc)
        a.blocks[0].easing = "SMOOTH" if a.blocks[0].easing != "SMOOTH" else "LINEAR"
        sig, n_obj = product_video._sig(a), len(bpy.data.objects)
        workspaces.switch(sc, "Client view")
        sc.fresing.pv_seconds = "20"                     # Make would plan another video: it is not made
        assert bpy.ops.fresing.output_time_test("EXEC_DEFAULT", output="PRODUCT") == {"FINISHED"}
        assert product_video._sig(a) == sig and len(bpy.data.objects) == n_obj
        assert [j.animation for j in sc.fresing.queue if j.kind == "TEST"] == [a.name]
    finally:
        workspaces.switch(bpy.context.scene, "All functions")


def test_every_change_to_a_step_is_kept_by_the_time_test(tmp_path, monkeypatch):
    """0667 #10 / #11: the "changed" check knew only some fields – a step's Motion (easing), an Assembly sequence's
    direction or a camera's look were not seen and the Time test made the video again over them."""
    sc, started = _crane(tmp_path, monkeypatch)
    assert bpy.ops.fresing.product_video() == {"FINISHED"}
    assert bpy.ops.fresing.output_time_test("EXEC_DEFAULT", output="PRODUCT") == {"FINISHED"}
    a = product_video.find_animation(sc)
    assert not product_video.changed(sc)
    b = a.blocks[0]
    old = b.easing
    new = next(e.identifier for e in b.bl_rna.properties["easing"].enum_items if e.identifier != old)
    b.easing = new                                               # only the Motion of the step
    assert product_video.changed(sc)
    sc.fresing.queue[0].status = "DONE"
    assert bpy.ops.fresing.output_time_test("EXEC_DEFAULT", output="PRODUCT") == {"FINISHED"}
    assert product_video.find_animation(sc).blocks[0].easing == new, "the user's change is kept"
    b.easing = old
    assert not product_video.changed(sc)
    for key in ("seq_direction", "seq_order"):                   # settings no first list named
        if key in b.bl_rna.properties and b.bl_rna.properties[key].type == "ENUM":
            items = [e.identifier for e in b.bl_rna.properties[key].enum_items]
            was = getattr(b, key)
            setattr(b, key, next(i for i in items if i != was))
            assert product_video.changed(sc), key
            setattr(b, key, was)
            assert not product_video.changed(sc), key


def test_a_build_is_no_change_of_the_product_video(tmp_path, monkeypatch):
    from fresing_render.blender import animation
    sc, started = _crane(tmp_path, monkeypatch)
    assert bpy.ops.fresing.product_video() == {"FINISHED"}
    a = product_video.find_animation(sc)
    animation.bake(sc, a)
    assert not product_video.changed(sc)
    animation.clear_keys(sc)
    assert not product_video.changed(sc)


# ---- task 0851b (0830c rows 6 and 18) --------------------------------------------------------------------------

def _labels(items):
    return [i[2] for i in items if i[0] == "label"]


def test_the_time_test_never_makes_a_product_video(tmp_path, monkeypatch):
    """Row 6: the upper "Time test (2 frames)" made a new 55 s product video, made it the active one and timed that."""
    sc, started = _crane(tmp_path, monkeypatch)
    items = []
    ui_video.draw_output_time_test(Rec(items), bpy.context, None, "PRODUCT", None)
    assert "fresing.output_time_test" not in _ops(items)
    n_anim, n_obj = len(sc.fresing.animations), len(bpy.data.objects)
    assert bpy.ops.fresing.output_time_test("EXEC_DEFAULT", output="PRODUCT") == {"CANCELLED"}
    assert (len(sc.fresing.animations), len(bpy.data.objects)) == (n_anim, n_obj) and not started


def test_the_turntable_time_test_keeps_the_active_film(tmp_path, monkeypatch):
    sc, started = _crane(tmp_path, monkeypatch)
    s = sc.fresing
    s.turntable_quality, s.turntable_seconds = "draft", 3.0
    mine = s.animations.add()
    mine.name = "Hoist film"
    s.animations_index = len(s.animations) - 1
    assert bpy.ops.fresing.output_time_test("EXEC_DEFAULT", output="TURNTABLE") == {"FINISHED"}
    assert s.animations[s.animations_index].name == "Hoist film"


def test_the_length_counts_the_title_and_end_card_everywhere():
    """Row 18: Finishing said 23.0 s, Video 20.0 s, the estimate 501 of 576 frames."""
    from fresing_render.blender import ui_motion, video
    sc, a = _output(product_video.TAG, "Hoist film")
    a.video, a.fps = "MP4", "25"
    body = video.film_length(a)
    assert body[2] == 0
    a.fin_title_on, a.fin_title_seconds, a.fin_end_on, a.fin_end_seconds = True, 2.0, True, 1.0
    secs, frames, cards = video.film_length(a)
    assert cards == 75 and frames == body[1] + 75 and secs == pytest.approx(body[0] + 3.0)
    assert product_video.length_text(a).startswith(f"{secs:.0f} s with title and end card")
    a.video = "PNG"                                    # frames on disk: no cards are made
    assert video.film_length(a) == body
    msg = f"2.0 s per frame on X: about 5 min for {body[1]} frames at 960x540"
    assert E.test_line(msg, body[1], cards=75) == (f"2.0 s per frame on X: about 5 min for {body[1] + 75} frames "
                                                   f"({body[1]} to render) at 960x540")
    assert E.test_line(msg, body[1]) == msg


def test_the_time_test_button_names_its_film():
    sc, a = _output(product_video.TAG, "Hoist film")
    items = []
    ui_video.draw_output_time_test(Rec(items), bpy.context, a, "PRODUCT", None)
    assert [i for i in items if i[0] == "op"][0][2] == "Time test: Hoist film"
