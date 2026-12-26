"""Task 0579b0: the screen API in real Blender (bpy as a module) – a screen on a CAD face, the carrier written out at
load, a video's numbers, one frame as a picture, the material's light, keys read back from Cycles renders, copies,
holes, round faces, a model update, the render queue's open, a click through a screen, the cost on a big file.
(From prep 0579b's ``test_screens_prep.py``: every check kept.)"""

import os
import shutil
import subprocess
import sys
import time

import numpy as np
import pytest

import steady  # noqa: E402  (tests/steady.py, tasks 0745 / 0745b)

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
from make_test_video import read_code  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import build, decals, ops_import, screens  # noqa: E402
from fresing_render.core import decal_geometry as G  # noqa: E402
from fresing_render.core import screens as core  # noqa: E402

DECALS_A = os.path.join(HERE, "data", "test_decals_a.step")
DECALS_B = os.path.join(HERE, "data", "test_decals_b.step")
DECALS_R = os.path.join(HERE, "data", "test_decals_r.step")
VIDEO = os.path.join(ROOT, "tests", "data", "hmi_720p25.mp4")     # 300 frames, 25 fps, 1280 x 720, a frame code
STANDBY = os.path.join(ROOT, "tests", "data", "screen_standby.png")
TOP, PLUS_X, ROUND = 5, 1, 0          # a box: 0 -X, 1 +X … 5 +Z; a cylinder: 0 the round face
TIMES: dict = {}


@pytest.fixture(scope="module", autouse=True)
def addon(tmp_path_factory):
    ops_import._ROOT_OVERRIDE[:] = [str(tmp_path_factory.mktemp("cache"))]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()
    ops_import._ROOT_OVERRIDE[:] = []
    print("\n0579b0 times:", {k: round(v * 1000, 1) for k, v in TIMES.items()}, "ms")


def fresh(path=DECALS_A):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    assert bpy.ops.fresing.import_step(filepath=path, quality="draft") == {"FINISHED"}
    return bpy.context.scene


def part(sc, name, n=0):
    hits = sorted((o for o in build.iter_parts(sc) if o[build.PROP_NAME] == name), key=lambda o: o[build.PROP_UID])
    return hits[n]


def screen_objects():
    return [o for o in bpy.data.objects if screens.is_screen(o)]


def flat_face(ob, normal=(0, 0, 1)):
    """(face, a point near its middle) of the CAD face of ``ob`` facing ``normal`` that lies furthest that way."""
    from fresing_render.blender import faces
    me = decals.cad_mesh(ob)
    starts = faces.face_starts(me)
    best = None
    n = np.asarray(normal, dtype=float)
    for f in range(len(starts) - 1):
        pos, nrm = decals.face_triangles(me, f)
        if not len(pos) or decals.wraps_round(ob, f):
            continue
        tn = np.cross(pos[:, 1] - pos[:, 0], pos[:, 2] - pos[:, 0])
        area = np.linalg.norm(tn, axis=1)
        if area.sum() <= 0 or (tn.sum(axis=0) / area.sum()) @ n < 0.999:
            continue
        mid = (pos.mean(axis=1) * area[:, None]).sum(axis=0) / area.sum()
        if best is None or mid @ n > best[1] @ n + 1e-9:
            best = (f, mid)
    return best


def look_down(sc, ob):
    """An ortho camera filling its picture with the screen; Standard view, Cycles, 1 sample."""
    co = np.array([ob.matrix_world @ v.co for v in ob.data.vertices])[:4]
    mid = co.mean(axis=0)
    w = np.ptp(co[:, 0])
    cam = bpy.data.objects.new("look", bpy.data.cameras.new("look"))
    sc.collection.objects.link(cam)
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = w
    cam.location = (mid[0], mid[1], mid[2] + 1.0)
    cam.rotation_euler = (0, 0, 0)
    sc.camera = cam
    r = sc.render
    r.engine = "CYCLES"
    sc.cycles.samples = 1
    sc.cycles.use_denoising = False
    sc.cycles.device = "CPU"
    r.resolution_x, r.resolution_y, r.resolution_percentage = 320, 180, 100
    sc.view_settings.view_transform = "Standard"
    if sc.world is None:
        sc.world = bpy.data.worlds.new("w")
    sc.world.color = (0, 0, 0)
    return cam


def picture(sc, frame, tmp):
    sc.frame_set(frame)
    path = os.path.join(tmp, f"f{frame}.png")
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    a = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(a)
    bpy.data.images.remove(img)
    return a.reshape(h, w, 4)[::-1, :, :3]


def shown(sc, frame, tmp):
    return read_code(picture(sc, frame, tmp))


def mean(sc, frame, tmp):
    return float(picture(sc, frame, tmp).mean())


def panel_screen(sc, **kw):
    t = time.perf_counter()
    it = screens.add(part(sc, "PANEL"), TOP, (0.2, 0.15, 0.01), (0, 0, 1), video=VIDEO, **kw)
    TIMES["add"] = time.perf_counter() - t
    return it


# =================================================================================== the prototype's checks (prep)
def test_video_numbers_and_one_frame_as_a_picture():
    t = time.perf_counter()
    assert screens.video_info(VIDEO) == (25.0, 300, 1280, 720)
    TIMES["video_info"] = time.perf_counter() - t
    for f in (0, 40, 299, 7):
        t = time.perf_counter()
        px = screens.frame_pixels(VIDEO, f)
        TIMES[f"frame_pixels {f}"] = time.perf_counter() - t
        assert px.shape == (720, 1280, 4) and read_code(px[:, :, :3]) == f


def test_a_screen_on_a_face_plays_pauses_and_travels(tmp_path):
    sc = fresh()
    sc.frame_start, sc.frame_end = 1, 100
    p = part(sc, "PANEL")
    it = panel_screen(sc)
    x0, y0, x1, y1 = it.rect
    assert (x1 - x0) / (y1 - y0) == pytest.approx(16 / 9, rel=1e-6)
    margin = core.FACE_MARGIN * 0.3                                       # 4 % of the face's short side
    assert (y1 - y0) == pytest.approx(0.4 * 9 / 16 - 2 * margin, abs=1e-6)   # the largest 16:9 less the margin
    (ob,) = screen_objects()
    z = [v.co.z for v in ob.data.vertices]
    assert max(z) == pytest.approx(min(z)) == pytest.approx(0.01 + G.OFFSET, abs=1e-6)
    assert ob.parent is p and ob.animation_data.drivers.find("hide_render") is not None
    assert ob.animation_data.drivers.find("hide_viewport") is not None
    assert ob.hide_select and not ob.visible_shadow and ob[screens.ON_FACE] == TOP
    assert ob.matrix_world == p.matrix_world                              # in the part's own coordinates
    assert sc[screens.LIGHT_PROP] == core.BRIGHTNESS[core.DAY]
    assert it.video[screens.CARRIER_TAG] and it.video.packed_file is not None
    assert it.video.packed_file.size == os.path.getsize(VIDEO)
    assert it.material.get(screens.MATERIAL_TAG) and it.standby.get(screens.STANDBY_TAG)
    it.brightness = 0.4                                                   # strength 1: true values in Standard
    assert ob[screens.BRIGHT_PROP] == pytest.approx(0.4)
    look_down(sc, ob)
    # play from 0, pause at 1 s, go on at 2 s (25 fps film and video)
    plan = core.Plan(25, 25, 300, 100, 1, events=[core.Event(0, core.PLAY, 0.0), core.Event(1, core.PAUSE),
                                                  core.Event(2, core.GO_ON)])
    screens.write_plan_keys(it, plan)
    for f in (1, 20, 30, 50, 60, 76):
        t = time.perf_counter()
        assert shown(sc, f, str(tmp_path)) == core.shows_at(plan, f).video_frame, f
        TIMES[f"render {f}"] = time.perf_counter() - t
    # the project travels: saved, the cache emptied, opened again – written out and pointed there by load_post
    blend = str(tmp_path / "screen ä.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    shutil.rmtree(screens.cache_dir())
    t = time.perf_counter()
    bpy.ops.wm.open_mainfile(filepath=blend)
    TIMES["open (write out)"] = time.perf_counter() - t
    sc = bpy.context.scene
    movie = next(im for im in bpy.data.images if screens.MOVIE_TAG in im)
    assert os.path.dirname(bpy.path.abspath(movie.filepath)) == screens.cache_dir()
    assert os.path.exists(bpy.path.abspath(movie.filepath))
    assert shown(sc, 76, str(tmp_path)) == core.shows_at(plan, 76).video_frame


def test_off_and_standby_and_the_light(tmp_path):
    sc = fresh()
    it = panel_screen(sc)
    it.start = "STANDBY"
    (ob,) = screen_objects()
    assert ob[screens.STATE_PROP] == core.STANDBY
    look_down(sc, ob)
    day = mean(sc, 1, str(tmp_path))
    sc.fresing.lighting = "DARK"
    screens.update_light(sc)
    assert sc[screens.LIGHT_PROP] == core.BRIGHTNESS[core.NIGHT]
    night = mean(sc, 1, str(tmp_path))
    assert night < day * 0.6                                 # strength 2.5 → 1: the standby picture dimmer
    it.start = "OFF"
    off = mean(sc, 1, str(tmp_path))
    print(f"\nmean picture: standby day {day:.3f}, night {night:.3f}, off {off:.3f}")
    assert off < night * 0.8                                 # off: dark glass (it still mirrors the studio)
    it.start = "PICTURE"                                     # owner's answer 4: a still picture of its own
    screens.set_picture(it, STANDBY)
    assert it.picture.packed_file is not None and it.material.node_tree.nodes["Picture"].image is it.picture
    assert ob[screens.STATE_PROP] == core.PICTURE
    assert mean(sc, 1, str(tmp_path)) > off * 1.2


def test_a_lighter_copy_keeps_every_frame(tmp_path):
    out = str(tmp_path / "lighter.mp4")
    t = time.perf_counter()
    screens.lighter_copy(VIDEO, out, 640)
    TIMES["lighter_copy 300 frames 720p -> 640"] = time.perf_counter() - t
    assert screens.video_info(out) == (25.0, 300, 640, 360)
    assert [read_code(screens.frame_pixels(out, f)[:, :, :3]) for f in (0, 1, 150, 299)] == [0, 1, 150, 299]


# ======================================================================================================= 0579b0
def test_the_offset_curve_runs_on_past_its_last_key():
    """LINEAR extrapolation: keys written for a 100-frame film give the right frame when the film is made longer –
    at speed 2 (the offset grows), while paused (it falls) and at the film's rate (it stands)."""
    sc = fresh()
    sc.frame_start, sc.frame_end = 1, 100
    it = panel_screen(sc)
    nt = it.material.node_tree
    for events in ([core.Event(0, core.PLAY, 0.0, speed=2.0)],
                   [core.Event(0, core.PLAY, 0.0), core.Event(2, core.PAUSE)],
                   [core.Event(0, core.PLAY, 0.0), core.Event(1, core.PAUSE), core.Event(2, core.GO_ON)]):
        short = core.Plan(25, 25, 1000, 100, 1, events=events)
        screens.write_plan_keys(it, short)
        (fc,) = [f for f in screens._fcurves(nt) if f.data_path == screens.OFFSET_PATH]
        assert fc.extrapolation == "LINEAR"
        longer = core.Plan(25, 25, 1000, 300, 1, events=events)
        for f in (1, 50, 99, 100, 101, 150, 299, 300):
            v = int(np.floor(fc.evaluate(f) + 0.5))
            assert core._hold(longer, f - 1 + v) == core.shows_at(longer, f).video_frame, (events, f)


def test_the_row_writes_the_keys_and_a_new_frame_rate_writes_them_again():
    sc = fresh()
    sc.frame_start, sc.frame_end = 1, 100
    sc.render.fps, sc.render.fps_base = 25, 1.0
    it = panel_screen(sc)
    (ob,) = screen_objects()
    it.start_at = 2.0
    for f in (1, 30):
        sc.frame_set(f)
        assert screens.shows(sc, it, f) == core.Shown(core.VIDEO, 50 + f - 1)
        assert it.material.node_tree.nodes["Video"].image_user.frame_offset == 50
    bpy.context.view_layer.update()
    assert list(sc[screens.KEYS_STAMP]) == [25.0, 1]
    sc.render.fps = 50                                       # the handler writes every screen's keys again
    bpy.context.view_layer.update()
    assert list(sc[screens.KEYS_STAMP]) == [50.0, 1]
    nt = it.material.node_tree
    (fc,) = [f for f in screens._fcurves(nt) if f.data_path == screens.OFFSET_PATH]
    plan = screens.plan_of(sc, it)
    assert plan.film_fps == 50
    for f in (1, 40, 99):
        assert core._hold(plan, f - 1 + int(np.floor(fc.evaluate(f) + 0.5))) == screens.shows(sc, it, f).video_frame
    assert screens.shows(sc, it, 41).video_frame == 50 + 20          # 40 frames at 50 fps = 0.8 s = 20 video frames


def test_every_copy_or_only_this_copy():
    sc = fresh()
    b0, b1 = part(sc, "BARREL", 0), part(sc, "BARREL", 1)
    assert b0.data is b1.data
    face, mid = flat_face(b0)
    every = screens.add(b0, face, tuple(mid), (0, 0, 1))
    one = screens.add(b1, face, tuple(mid), (0, 0, 1), only_copy=True)
    assert screens.on_all_copies(every) and not screens.on_all_copies(one)
    assert [i.name for i in screens.items_of(b0)] == ["Screen"]
    assert [i.name for i in screens.items_of(b1)] == ["Screen", "Screen 2"]
    assert sorted((o.parent.name, o[screens.PROP_KEY]) for o in screen_objects()) == sorted(
        [(b0.name, every.key), (b1.name, every.key), (b1.name, one.key)])
    # on a round end (Ø120): the 16:9 rectangle lies inside the circle
    x0, y0, x1, y1 = every.rect
    assert np.hypot(max(abs(x0), abs(x1)), max(abs(y0), abs(y1))) < 0.06
    # without a video it shows standby, and the window's answer agrees
    assert screens.shows(sc, every, 1).state == core.STANDBY
    assert {o[screens.STATE_PROP] for o in screen_objects()} == {core.STANDBY}
    assert len(screens.all_screens(sc)) == 2 and screens.count(sc) == 2 == sc.fresing_screen.count
    assert screens.find(one.key) == (b1, one)
    screens.remove(every)
    assert [o.parent.name for o in screen_objects()] == [b1.name] and screens.count(sc) == 1


def test_a_hole_is_kept_clear_and_a_round_face_is_refused():
    sc = fresh(DECALS_R)                                     # a door panel 1200 x 800 with 10 screw holes
    door = part(sc, "PANEL")
    face, mid = flat_face(door)
    me = decals.cad_mesh(door)
    it = screens.add(door, face, tuple(mid), (0, 0, 1))
    outer, holes = screens.face_outline(me, face, screens.face_frame(it))
    assert len(holes) == 10
    r = core.Rect(*it.rect)
    assert core.rect_in(r, outer, holes) and r.w > 0.9                   # large, and clear of every hole
    assert r.h == pytest.approx(r.w * 9 / 16, rel=1e-6)
    drum = part(sc, "BARREL")
    with pytest.raises(ValueError, match="flat faces"):
        screens.add(drum, ROUND, (0.29, 0.0, 0.4), (1, 0, 0))
    assert [i.name for i in screens.items_of(drum)] == []


def test_a_model_update_carries_the_screens_over():
    """test_decals_a → _b: the PANEL's and the BOX top's screens move to the new parts, the BOX's +X face moved – its
    screen is kept, off, with a note. (Task 0579b1: ``reimport.py`` calls ``screens.carry_over`` itself.)"""
    sc = fresh()
    p_scr = panel_screen(sc)
    box = part(sc, "BOX")
    top = screens.add(box, TOP, (0.05, 0.05, 0.1), (0, 0, 1))
    side = screens.add(box, PLUS_X, (0.1, 0.05, 0.05), (1, 0, 0))
    k_panel, k_top, k_side = p_scr.key, top.key, side.key                # (the items move: keep their keys)
    keys = {k_panel, k_top, k_side}
    root = build.model_roots(sc)[0]
    assert bpy.ops.fresing.import_step(filepath=DECALS_B, quality="draft", update_root=root.name) == {"FINISHED"}
    by_key = {it.key: (p, it) for p, it in screens.all_screens(sc)}
    assert set(by_key) == keys
    assert not by_key[k_panel][1].lost and not by_key[k_top][1].lost and by_key[k_side][1].lost
    assert by_key[k_panel][1].video is not None                           # its video went with it
    shown_on = sorted((o.parent[build.PROP_NAME], o[screens.PROP_KEY]) for o in screen_objects())
    assert shown_on == sorted([("PANEL", k_panel), ("BOX", k_top)])
    assert all(o.parent.name in sc.objects for o in screen_objects())
    notes = [n.text for n in sc.fresing.report_notes if "screen" in n.text.lower()]
    assert len(notes) == 1 and notes[0].startswith("BOX:") and "screen 'Screen 2'" in notes[0]


def test_a_click_on_a_screen_counts_as_a_click_on_its_face():
    sc = fresh()
    p = part(sc, "PANEL")
    first = screens.add(p, TOP, (0.2, 0.15, 0.01), (0, 0, 1))
    first.glass = "RUGGED"                                   # the cover pane 4 mm in front: a click on it too
    (ob,) = screen_objects()
    assert len(ob.data.polygons) == 2 and len(ob.data.materials) == 2
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    hit, loc, nrm, idx, who, _m = sc.ray_cast(dg, (0.25, 0.12, 1.0), (0, 0, -1))
    assert hit and who == ob and loc[2] == pytest.approx(0.01 + G.OFFSET + 0.004, abs=1e-5)
    got, tri, spot, _n = decals.through(who, idx, loc, nrm)
    from fresing_render.blender import faces
    assert got is p and faces.face_of_polygon(decals.cad_mesh(p), tri) == TOP
    assert tuple(spot) == pytest.approx((0.25, 0.12, 0.01), abs=1e-6)  # back on the panel's face
    hit_part, face, point, normal = decals.surface_hit(who, idx, loc, nrm)
    second = screens.add(hit_part, face, point, normal)       # a second screen clicked through the first
    assert second.name == "Screen 2" and second.face == TOP and len(screen_objects()) == 2


def test_the_render_queue_opens_the_project_and_plays_the_right_frame(tmp_path):
    """The queue's background Blender (a new process, an empty cache) registers the app, opens the saved project:
    load_post writes the video out of its carrier and the screen plays the right frame."""
    sc = fresh()
    sc.frame_start, sc.frame_end = 1, 100
    it = panel_screen(sc)
    it.start_at = 1.0
    it.brightness = 0.4
    (ob,) = screen_objects()
    look_down(sc, ob)
    blend = str(tmp_path / "queue copy.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend, copy=True)
    cache = str(tmp_path / "other pc cache")
    out = str(tmp_path / "queued.png")
    child = os.path.join(HERE, "screens_queue_child.py")
    t = time.perf_counter()
    res = subprocess.run([sys.executable, child, blend, cache, "60", out], capture_output=True, text=True,
                         timeout=300, cwd=ROOT)
    TIMES["queue child"] = time.perf_counter() - t
    assert res.returncode == 0, res.stdout[-2000:] + res.stderr[-2000:]
    assert os.listdir(os.path.join(cache, "screens"))                    # written out there
    img = bpy.data.images.load(out, check_existing=False)
    w, h = img.size
    a = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(a)
    bpy.data.images.remove(img)
    fps = sc.render.fps / sc.render.fps_base
    want = int(np.floor((1.0 + 59 / fps) * 25 + 1e-6))                   # start at 1 s, 59 film frames later
    assert read_code(a.reshape(h, w, 4)[::-1, :, :3]) == want == screens.shows(sc, it, 60).video_frame


def test_a_screen_touches_only_its_own_objects():
    """On a file with thousands of parts: adding a screen and syncing it costs little and makes, names and keys only
    the screen's own objects (decals' pattern)."""
    sc = fresh()
    box = part(sc, "BOX")
    col = box.users_collection[0]
    many = []
    for i in range(3000):                                    # other parts: copies of the BOX
        o = box.copy()
        o.location.x += 0.2 * (i % 60)
        o.location.y += 0.2 * (i // 60)
        col.objects.link(o)
        many.append(o)
    bpy.context.view_layer.update()
    before = {o.name: (o.get(screens.PROP_KEY), o.animation_data is not None) for o in many}
    t = steady.start(steady.own_cpu)                      # task 0745b: this thread's processor time, on the yardstick (the two that are checked)
    it = screens.add(part(sc, "PANEL"), TOP, (0.2, 0.15, 0.01), (0, 0, 1), video=VIDEO)
    TIMES["add (3000 other parts)"] = add = steady.since(t)
    t = steady.start(steady.own_cpu)
    screens.sync_item(it)
    TIMES["sync (3000 other parts)"] = sync = steady.since(t)
    t = time.perf_counter()
    bpy.context.view_layer.update()
    TIMES["update after"] = time.perf_counter() - t
    assert len(screen_objects()) == 1
    assert {o.name: (o.get(screens.PROP_KEY), o.animation_data is not None) for o in many} == before
    # measured on the 4-core web machine (11 Dec 2026): add 0.35 s, sync 5 ms, the update after 0.15 s
    assert add < 2.0 and sync < 0.5, (add, sync)


def test_the_depsgraph_handler_is_there_only_while_the_file_has_screens():
    """A file without screens keeps Blender's handler list as it was before screens came: with the handler there
    (even doing nothing) the Blender switch's pill was not drawn on GitHub's runners (task 0579b0, ui_test_switch)."""
    lst = bpy.app.handlers.depsgraph_update_post
    sc = fresh()
    assert screens.on_depsgraph not in lst                 # a file without screens, just loaded
    it = screens.add(part(sc, "PANEL"), TOP, (0.2, 0.15, 0.01), (0, 0, 1), video=VIDEO)
    assert lst.count(screens.on_depsgraph) == 1            # the first screen brings it
    screens.remove(it)
    assert screens.on_depsgraph not in lst                 # the last one takes it out
    screens.add(part(sc, "PANEL"), TOP, (0.2, 0.15, 0.01), (0, 0, 1), video=VIDEO)
    fresh()
    assert screens.on_depsgraph not in lst                 # another file, without screens
