"""Task 0579d: the Screen step (from the prep's prototype, branch prep/0579d-on-0585g).

Written from the owner's pick 10 (study 0579: "a Screen step now – play from, pause, go on, picture, standby, off")
and the row's words ("keys at Build from all of a screen's steps, cleared at Stop"). The expectations are worked out
here from the time line's markers, NOT from ``core.screens.plan_keys``: a screen changes exactly on the frame of its
step's marker."""

import json
import os
import subprocess
import sys

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
from make_test_video import read_code  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, build, ops_import, ops_screen_steps, props, screens  # noqa: E402
from fresing_render.blender.steps import screen as screen_step  # noqa: E402
from fresing_render.core import screens as core  # noqa: E402

DECALS_A = os.path.join(HERE, "data", "test_decals_a.step")
DECALS_B = os.path.join(HERE, "data", "test_decals_b.step")
VIDEO = os.path.join(ROOT, "tests", "data", "hmi_720p25.mp4")     # 300 frames, 25 fps, a frame code
TOP = 5


@pytest.fixture(scope="module", autouse=True)
def addon(tmp_path_factory):
    ops_import._ROOT_OVERRIDE[:] = [str(tmp_path_factory.mktemp("cache"))]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()
    ops_import._ROOT_OVERRIDE[:] = []


def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    assert bpy.ops.fresing.import_step(filepath=DECALS_A, quality="draft") == {"FINISHED"}
    sc = bpy.context.scene
    p = sorted((o for o in build.iter_parts(sc) if o[build.PROP_NAME] == "PANEL"), key=lambda o: o[build.PROP_UID])[0]
    it = screens.add(p, TOP, (0.2, 0.15, 0.01), (0, 0, 1), video=VIDEO)
    it.start = "STANDBY"
    return sc, it


def anim_with(sc, fps="25", steps=()):
    a = sc.fresing.animations.add()
    a.name, a.fps, a.tail = "Demo", fps, 1.0
    sc.fresing.animations_index = len(sc.fresing.animations) - 1
    for start, do, at, speed, key in steps:
        b = a.blocks.add()
        b.kind, b.start_rule, b.start, b.duration = "SCREEN", "AT", start, 0.0
        b.scr_key, b.scr_do, b.scr_at, b.scr_speed = key, do, at, speed
    return a


def curve(id_block, path):
    return next(fc for fc in screens._fcurves(id_block) if fc.data_path == path)


def shown_by_curves(it, sc, f):
    """(state, video frame) at film frame f, read from the curves Blender plays (not from the plan)."""
    ob = screens.objects_of(it)[0]
    st = int(round(curve(ob, f'["{screens.STATE_PROP}"]').evaluate(f)))
    off = int(np.floor(curve(it.material.node_tree, screens.OFFSET_PATH).evaluate(f) + 0.5))
    iu = it.material.node_tree.nodes["Video"].image_user
    v = f - iu.frame_start + off
    n = screens.movie_info(it)[1]
    v = v % n if iu.use_cyclic else max(0, min(n - 1, v))
    return st, v


def expected(sc, a, it, f):
    """What the screen should show at film frame f – from the markers' frames, by hand."""
    fps = animation.fps_of(a)
    marks = {m.name: m.frame for m in sc.timeline_markers}
    rows = sorted((marks["▸ " + animation.block_label(b, sc)], i, b) for i, b in enumerate(a.blocks)
                  if b.kind == "SCREEN" and b.enabled)
    state, pos, playing, speed, t0 = core.STANDBY, 0.0, False, 1.0, 1   # the row's start: standby
    for mf, _i, b in rows:
        if mf > f:
            break
        if playing:
            pos += (mf - t0) / fps * speed
        t0 = mf
        if b.scr_do == "PLAY":
            state, playing, speed, pos = core.VIDEO, True, b.scr_speed, b.scr_at
        elif b.scr_do == "PAUSE":
            playing = False
        elif b.scr_do == "GO_ON":
            state, playing = core.VIDEO, True
        else:
            playing = False
            state = {"PICTURE": core.STANDBY, "STANDBY": core.STANDBY, "OFF": core.OFF}[b.scr_do]  # no picture: standby
    if playing:
        pos += (f - t0) / fps * speed
    return state, int(np.floor(pos * 25 + 1e-6))


# ------------------------------------------------------------------------------------------------------------------
def test_screen_is_kind_17_at_the_end_and_the_old_numbers_stay():
    frozen = json.load(open(os.path.join(HERE, "data", "compat", "fields.json")))["fields"]["FRAnimBlock.kind"]["items"]
    now = {k: n for k, _l, _d, _i, n in props.BLOCK_KINDS}
    assert {k: now[k] for k in frozen} == frozen
    assert now["SCREEN"] == 17 and now["DRIVE"] == 18 and now["CAMERA_MOVE"] == 19      # (tasks 0846c, 0854b)
    assert now["GROUND"] == 20 and now["BED"] == 21 and now["CABLE_LIFT"] == 22
    assert now["SHIP"] == 23 and now["TRAIN"] == 24
    assert now["JET"] == 26 and max(now.values()) == now["TRUCK_CRANE"] == 27
    items = props.FRAnimBlock.bl_rna.properties["scr_do"].enum_items
    assert [(e.identifier, e.value) for e in items] == [("PLAY", 0), ("PAUSE", 1), ("GO_ON", 2), ("PICTURE", 3),
                                                       ("STANDBY", 4), ("OFF", 5)]


def test_build_keys_every_frame_from_all_of_a_screens_steps():
    sc, it = fresh()
    k = it.key
    a = anim_with(sc, steps=[(0.5, "PLAY", 2.0, 1.0, k), (1.5, "PAUSE", 0, 1, k), (2.5, "GO_ON", 0, 1, k),
                             (3.02, "STANDBY", 0, 1, k), (3.5, "PLAY", 0.0, 2.0, k), (4.1, "OFF", 0, 1, k),
                             (4.5, "PICTURE", 0, 1, k)])
    info = animation.bake(sc, a)
    assert sc.fresing.anim_baked == "Demo"
    assert any("no still picture" in w for w in info["warnings"])          # the picture step says it shows standby
    for f in range(1, sc.frame_end + 1):
        got = shown_by_curves(it, sc, f)
        want = expected(sc, a, it, f)
        assert got[0] == want[0], f
        if want[0] == core.VIDEO:
            assert got[1] == want[1], f
    # the window's picture / a still made outside the animation asks the same plan
    for f in (12, 13, 20, 40, 70, 90, 105):
        sh = screens.shows(sc, it, f)
        assert (sh.state, sh.video_frame if sh.state == core.VIDEO else 0) == \
               (shown_by_curves(it, sc, f)[0], shown_by_curves(it, sc, f)[1] if sh.state == core.VIDEO else 0), f


def test_the_screen_changes_on_the_markers_frame_not_one_later():
    """0.5 s at 25 fps: Build's marker is frame 13 (Python's round, 12.5 -> 12); the core alone would say 14."""
    sc, it = fresh()
    a = anim_with(sc, steps=[(0.5, "PLAY", 0.0, 1.0, it.key)])
    animation.bake(sc, a)
    mark = next(m.frame for m in sc.timeline_markers if m.name.startswith("▸ "))
    assert mark == 13
    assert shown_by_curves(it, sc, 12)[0] == core.STANDBY
    assert shown_by_curves(it, sc, 13) == (core.VIDEO, 0)
    assert 1 + core.frame_of(0.5, 25) == 14                       # (what seconds alone would have given)


def test_stop_puts_every_screen_back_to_its_start():
    sc, it = fresh()
    it.start = "VIDEO"
    a = anim_with(sc, steps=[(1.0, "OFF", 0, 1, it.key)])
    animation.bake(sc, a)
    assert shown_by_curves(it, sc, 40)[0] == core.OFF
    animation.clear_keys(sc, forget=True)
    assert sc.fresing.anim_baked == ""
    assert shown_by_curves(it, sc, 40) == (core.VIDEO, 39)


def test_a_changed_step_moves_the_screen_at_once_while_built():
    sc, it = fresh()
    a = anim_with(sc, steps=[(1.0, "PLAY", 0.0, 1.0, it.key), (2.0, "PAUSE", 0, 1, it.key)])
    animation.bake(sc, a)
    assert shown_by_curves(it, sc, 60) == (core.VIDEO, 25)
    a.blocks[1].scr_do = "OFF"                                    # no Build
    assert shown_by_curves(it, sc, 60)[0] == core.OFF
    a.blocks[0].scr_at = 4.0
    a.blocks[1].scr_do = "PAUSE"
    assert shown_by_curves(it, sc, 60) == (core.VIDEO, 125)
    a.blocks[1].start = 1.4                                       # a time: the screen follows too (Build is stale)
    assert shown_by_curves(it, sc, 60) == (core.VIDEO, 110)


def test_a_step_whose_screen_is_gone_is_said_at_build():
    sc, it = fresh()
    a = anim_with(sc, steps=[(1.0, "PLAY", 0.0, 1.0, it.key)])
    key = it.key
    screens.remove(it)
    info = animation.bake(sc, a)
    assert any("Its screen is gone" in w for w in info["warnings"])
    assert animation.block_label(a.blocks[0], sc) == "Screen ?: play from 0:00"
    assert a.blocks[0].scr_key == key                              # kept: the step is not changed by itself


def test_the_new_step_pauses_a_playing_screen_and_goes_on_with_a_paused_one():
    sc, it = fresh()
    it.start = "VIDEO"
    a = anim_with(sc, steps=[(2.0, "PAUSE", 0, 1, it.key)])
    animation.bake(sc, a)
    sc.frame_set(26)                                              # playing here
    assert bpy.ops.fresing.screen_step_add(key=it.key) == {"FINISHED"}
    assert a.blocks[-1].scr_do == "PAUSE" and a.blocks[-1].start == pytest.approx(1.0)
    sc.frame_set(76)                                              # paused (by the step at 2 s) at video frame 50
    a.blocks.remove(len(a.blocks) - 1)
    assert bpy.ops.fresing.screen_step_add(key=it.key) == {"FINISHED"}
    b = a.blocks[-1]
    assert b.scr_do == "GO_ON"                                    # paused there: it goes on
    it.start = "STANDBY"
    a.blocks.remove(0)                                            # (the Pause at 2 s: standby the whole time)
    animation.bake(sc, a)
    a.blocks.remove(len(a.blocks) - 1)
    assert bpy.ops.fresing.screen_step_add(key=it.key) == {"FINISHED"}
    assert a.blocks[-1].scr_do == "PLAY" and a.blocks[-1].scr_at == 0.0


def test_the_window_lists_the_steps_and_jumps_to_one():
    sc, it = fresh()
    a = anim_with(sc, steps=[(2.0, "PAUSE", 0, 1, it.key), (1.0, "PLAY", 3.0, 1, it.key)])
    animation.bake(sc, a)
    got = screen_step.steps_of(sc, a, it.key)
    assert [b.start for _i, b in got] == [1.0, 2.0]
    i, _b = got[1]
    assert bpy.ops.fresing.screen_step_jump(anim=a.name, index=i, key=it.key) == {"FINISHED"}
    assert sc.frame_current == 51 and a.blocks_index == i
    labels: list = []

    class L:                                                      # a layout that records what is drawn
        enabled = True
        alert = False
        scale_y = 1.0

        def __getattr__(self, name):
            def call(*args, **kw):
                if name == "label":
                    labels.append(kw.get("text", ""))
                if name == "operator":
                    labels.append("[" + kw.get("text", "") + "]")
                    return type("Op", (), {})()
                return L()
            return call

    ops_screen_steps.draw_when(L(), bpy.context, it)
    assert "[0:01]" in labels and "[0:02]" in labels and "play from 0:03" in labels and "pause" in labels
    assert any(t.startswith("[Add a step at 0:02") for t in labels)


def test_the_render_shows_the_steps(tmp_path):
    """Cycles read-back of the frame code, as 0579b0: Build's keys are what a render shows."""
    sc, it = fresh()
    it.brightness = 0.4
    a = anim_with(sc, steps=[(0.5, "PLAY", 2.0, 1.0, it.key), (1.5, "PAUSE", 0, 1, it.key),
                             (2.5, "GO_ON", 0, 1, it.key)])
    animation.bake(sc, a)
    (ob,) = screens.objects_of(it)
    co = np.array([ob.matrix_world @ v.co for v in ob.data.vertices])[:4]
    mid = co.mean(axis=0)
    cam = bpy.data.objects.new("look", bpy.data.cameras.new("look"))
    sc.collection.objects.link(cam)
    cam.data.type, cam.data.ortho_scale = "ORTHO", float(np.ptp(co[:, 0]))
    cam.location = (mid[0], mid[1], mid[2] + 1.0)
    sc.camera = cam
    r = sc.render
    r.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.device = 1, False, "CPU"
    r.resolution_x, r.resolution_y, r.resolution_percentage = 320, 180, 100
    sc.view_settings.view_transform = "Standard"
    sc.world = sc.world or bpy.data.worlds.new("w")
    sc.world.color = (0, 0, 0)
    for f in (13, 20, 38, 50, 63, 64, 80):
        sc.frame_set(f)
        path = str(tmp_path / f"f{f}.png")
        r.filepath = path
        bpy.ops.render.render(write_still=True)
        img = bpy.data.images.load(path, check_existing=False)
        w, h = img.size
        px = np.empty(w * h * 4, np.float32)
        img.pixels.foreach_get(px)
        bpy.data.images.remove(img)
        assert read_code(px.reshape(h, w, 4)[::-1, :, :3]) == expected(sc, a, it, f)[1], f


def test_a_hold_over_the_keys_for_0579f(tmp_path):
    """0579f's Pause all screens (never saved): a simple-expression driver on the offset holds the frame shown over
    Build's keys, and taking it away gives the keys back – nothing of the plan or the keys changes."""
    sc, it = fresh()
    it.brightness = 0.4
    a = anim_with(sc, steps=[(0.0, "PLAY", 0.0, 1.0, it.key)])
    animation.bake(sc, a)
    keys_before = [tuple(k.co) for k in curve(it.material.node_tree, screens.OFFSET_PATH).keyframe_points]
    (ob,) = screens.objects_of(it)
    co = np.array([ob.matrix_world @ v.co for v in ob.data.vertices])[:4]
    mid = co.mean(axis=0)
    cam = bpy.data.objects.new("look", bpy.data.cameras.new("look"))
    sc.collection.objects.link(cam)
    cam.data.type, cam.data.ortho_scale = "ORTHO", float(np.ptp(co[:, 0]))
    cam.location = (mid[0], mid[1], mid[2] + 1.0)
    sc.camera = cam
    r = sc.render
    r.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.device = 1, False, "CPU"
    r.resolution_x, r.resolution_y, r.resolution_percentage = 320, 180, 100
    sc.view_settings.view_transform = "Standard"

    def code(f):
        sc.frame_set(f)
        path = str(tmp_path / f"h{f}.png")
        r.filepath = path
        bpy.ops.render.render(write_still=True)
        img = bpy.data.images.load(path, check_existing=False)
        w, h = img.size
        px = np.empty(w * h * 4, np.float32)
        img.pixels.foreach_get(px)
        bpy.data.images.remove(img)
        return read_code(px.reshape(h, w, 4)[::-1, :, :3])

    assert code(30) == 29
    nt = it.material.node_tree
    hold = 29
    first = nt.nodes["Video"].image_user.frame_start
    fc = nt.driver_add(screens.OFFSET_PATH)
    fc.driver.type = "SCRIPTED"
    fc.driver.expression = f"{hold + first} - frame"
    assert fc.driver.is_simple_expression
    assert code(30) == hold and code(70) == hold                  # held over the keys
    nt.driver_remove(screens.OFFSET_PATH)
    assert code(70) == 69                                         # the keys again
    assert [tuple(k.co) for k in curve(nt, screens.OFFSET_PATH).keyframe_points] == keys_before


def test_the_label_follows_a_renamed_screen_without_a_pass_over_the_file():
    sc, it = fresh()
    a = anim_with(sc, steps=[(1.0, "PAUSE", 0, 1, it.key)])
    assert animation.block_label(a.blocks[0], sc) == "Screen: pause"
    it.name = "HMI left"
    assert animation.block_label(a.blocks[0], sc) == "HMI left: pause"
    screens.remove(it)
    assert animation.block_label(a.blocks[0], sc) == "Screen ?: pause"


# ------------------------------------------------------------------------------------------------- new in task 0579d
def look(sc, it):
    """An ortho camera filling its picture with the screen; Cycles, 1 sample, Standard view."""
    (ob,) = screens.objects_of(it)
    co = np.array([ob.matrix_world @ v.co for v in ob.data.vertices])[:4]
    mid = co.mean(axis=0)
    cam = bpy.data.objects.new("look", bpy.data.cameras.new("look"))
    sc.collection.objects.link(cam)
    cam.data.type, cam.data.ortho_scale = "ORTHO", float(np.ptp(co[:, 0]))
    cam.location = (mid[0], mid[1], mid[2] + 1.0)
    sc.camera = cam
    r = sc.render
    r.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.device = 1, False, "CPU"
    r.resolution_x, r.resolution_y, r.resolution_percentage = 320, 180, 100
    sc.view_settings.view_transform = "Standard"
    sc.world = sc.world or bpy.data.worlds.new("w")
    sc.world.color = (0, 0, 0)


def test_a_frame_rate_change_after_build_keeps_the_steps():
    """0579b's KEYS_STAMP handler writes the keys again for a new frame rate: from the built animation's plan, so the
    Screen steps stay (not the start alone)."""
    sc, it = fresh()
    it.start = "VIDEO"
    a = anim_with(sc, steps=[(1.0, "OFF", 0, 1, it.key)])
    animation.bake(sc, a)
    assert shown_by_curves(it, sc, 40)[0] == core.OFF
    sc.render.fps = 50
    screens._keep_up(sc)
    assert list(sc[screens.KEYS_STAMP]) == [50.0, 1]
    assert shown_by_curves(it, sc, 25)[0] == core.VIDEO            # before the step's marker (frame 26): plays
    assert shown_by_curves(it, sc, 26)[0] == core.OFF              # on its marker, as every other key – the step kept
    assert shown_by_curves(it, sc, 70)[0] == core.OFF


def test_a_steps_screen_is_kept_through_a_model_update():
    """test_decals_a → _b: the PANEL's screen moves to the new part with its key, the step still names it and Build
    keys it from the step."""
    sc, it = fresh()
    key = it.key
    a = anim_with(sc, steps=[(1.0, "PLAY", 2.0, 1.0, key), (2.0, "OFF", 0, 1, key)])
    root = build.model_roots(sc)[0]
    assert bpy.ops.fresing.import_step(filepath=DECALS_B, quality="draft", update_root=root.name) == {"FINISHED"}
    got = {x.key: x for _p, x in screens.all_screens(sc)}
    assert key in got and not got[key].lost
    assert a.blocks[0].scr_key == key and animation.block_label(a.blocks[0], sc) == "Screen: play from 0:02"
    info = animation.bake(sc, a)
    assert not any("gone" in w for w in info["warnings"]), info["warnings"]
    it = got[key]
    assert shown_by_curves(it, sc, 20)[0] == core.STANDBY
    assert shown_by_curves(it, sc, 30) == (core.VIDEO, 50 + 4)         # 2 s into the video + 4 film frames
    assert shown_by_curves(it, sc, 60)[0] == core.OFF


def test_only_the_built_animations_steps_move_the_screen():
    """Two animations name the same screen: Build of one keys its steps only; the other's are counted in the window
    ("1 more in other animations"); Stop = the start alone; not built = the start state (owner O2)."""
    sc, it = fresh()
    a = anim_with(sc, steps=[(1.0, "PLAY", 0.0, 1.0, it.key)])
    b = sc.fresing.animations.add()
    b.name, b.fps, b.tail = "Other", "25", 1.0
    s = b.blocks.add()
    s.kind, s.start_rule, s.start, s.duration = "SCREEN", "AT", 0.2, 0.0
    s.scr_key, s.scr_do = it.key, "OFF"
    assert len(screens.plan_of(sc, it).events) == 1                    # nothing built: the start alone
    animation.bake(sc, a)
    assert len(screens.plan_of(sc, it).events) == 2
    assert shown_by_curves(it, sc, 10)[0] == core.STANDBY              # Other's Off at 0.2 s does nothing
    assert shown_by_curves(it, sc, 40)[0] == core.VIDEO
    assert screen_step.elsewhere(sc, a, it.key) == 1
    animation.bake(sc, b)
    assert shown_by_curves(it, sc, 10)[0] == core.OFF
    assert shown_by_curves(it, sc, 40)[0] == core.OFF
    animation.clear_keys(sc, forget=True)
    assert len(screens.plan_of(sc, it).events) == 1
    assert shown_by_curves(it, sc, 40)[0] == core.STANDBY


def test_the_render_queues_copy_builds_and_renders_a_step(tmp_path):
    """The queue's background Blender (a new process, an empty cache) opens the saved project, builds its animation
    again and renders a frame of a Screen step: the frame code is the step's."""
    sc, it = fresh()
    it.brightness = 0.4
    a = anim_with(sc, steps=[(0.5, "PLAY", 3.0, 1.0, it.key), (1.5, "PAUSE", 0, 1, it.key)])
    look(sc, it)
    animation.bake(sc, a)
    want = expected(sc, a, it, 60)[1]
    assert want == 75 + 26                                             # 3 s in, played frames 13 → 39, paused
    animation.clear_keys(sc, forget=True)                              # the copy is saved unbuilt
    blend = str(tmp_path / "queue copy.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend, copy=True)
    out = str(tmp_path / "queued.png")
    child = os.path.join(HERE, "screen_step_queue_child.py")
    res = subprocess.run([sys.executable, child, blend, str(tmp_path / "other pc cache"), "Demo", "60", out],
                         capture_output=True, text=True, timeout=300, cwd=ROOT)
    assert res.returncode == 0, res.stdout[-2000:] + res.stderr[-2000:]
    img = bpy.data.images.load(out, check_existing=False)
    w, h = img.size
    px = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    assert read_code(px.reshape(h, w, 4)[::-1, :, :3]) == want
