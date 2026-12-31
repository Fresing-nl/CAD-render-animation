"""Task 0514 in Blender: the camera fitted to the whole model (V5's helper, 0517 reuses it), the e-mail clip, the
finishing over the camera view and on the Time test's picture (V4)."""

import functools
import math
import os
import subprocess
import sys

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
import numpy as np  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, build, cameras, email_clip, finish_view, queue, quick_look, video  # noqa: E402,E501
from fresing_render.core import email_clip as EC  # noqa: E402

HERE = os.path.dirname(__file__)
CRANE_A = os.path.join(HERE, "data", "test_crane_a.step")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def _logo():
    return os.path.join(video.brand_dir(), "fresing-logo_full_colour_2400px.png")


@pytest.fixture()
def crane(tmp_path, monkeypatch):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    monkeypatch.setattr(queue, "_RUNS", {})
    monkeypatch.setattr(queue, "_RUN_IDS", {})
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path)
    sc.fresing.use_gpu = False
    assert bpy.ops.fresing.import_step(filepath=CRANE_A, quality="draft") == {"FINISHED"}
    assert bpy.ops.fresing.camera_add() == {"FINISHED"}
    sc.fresing.brand_logo = _logo()
    sc.fresing.brand_contact = "sales@example.com"
    return sc


# ---------------------------------------------------------------------------
# the fit helper: a tall boom, a long ship, a single part
# ---------------------------------------------------------------------------

def _box(name, lo, hi):
    me = bpy.data.meshes.new(name)
    x0, y0, z0 = lo
    x1, y1, z1 = hi
    v = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    me.from_pydata(v, [], f)
    ob = bpy.data.objects.new(name, me)
    ob[build.PROP_KIND] = "part"
    bpy.context.scene.collection.objects.link(ob)
    return ob


@pytest.fixture()
def empty():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = 960, 540
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    sc.collection.objects.link(cam)
    cam.location = (10.0, -10.0, 6.0)
    cam.rotation_euler = (math.radians(65), 0.0, math.radians(45))
    sc.camera = cam
    bpy.context.view_layer.update()
    return sc


SHAPES = {"tall boom": [((-1, -1, 0), (1, 1, 2)), ((-0.2, -0.2, 2), (0.2, 0.2, 20))],
          "long ship": [((-50, -6, 0), (50, 6, 4)), ((30, -2, 4), (36, 2, 12))],
          "single part": [((-0.05, -0.05, 0), (0.05, 0.05, 0.1))]}


@pytest.mark.parametrize("shape", list(SHAPES))
@pytest.mark.parametrize("turn", [None, (-45.0, 20.0)])
def test_the_whole_model_fits_the_picture(empty, shape, turn):
    for i, (lo, hi) in enumerate(SHAPES[shape]):
        _box(f"{shape} {i}", lo, hi)
    bpy.context.view_layer.update()
    reach = cameras.fit_whole_model(empty.camera, empty, turn=turn)
    assert 0.8 < reach <= 1.0 + 1e-6, f"{shape}: the model fills the picture and stays in it ({reach:.3f})"


def test_a_boom_that_swings_up_later_stays_in_the_picture(empty):
    _box("base", (-1, -1, 0), (1, 1, 1))
    boom = _box("boom", (0, -0.2, 1), (12, 0.2, 1.4))
    empty.frame_start, empty.frame_end = 1, 20
    boom.rotation_euler = (0, 0, 0)
    boom.keyframe_insert("rotation_euler", frame=1)
    boom.rotation_euler = (0, math.radians(-70), 0)         # up
    boom.keyframe_insert("rotation_euler", frame=20)
    empty.frame_set(1)
    only_now = cameras.fit_whole_model(empty.camera, empty)
    assert only_now <= 1.0 + 1e-6
    up = cameras.points_over_frames(empty, [20])
    assert cameras.reach(empty.camera, cameras.aspect_of(empty), up) > 1.0, "fitted on frame 1 the boom leaves later"
    cameras.fit_whole_model(empty.camera, empty, frames=list(range(1, 21, 4)) + [20])
    for f in (1, 10, 20):
        pts = cameras.points_over_frames(empty, [f])
        assert cameras.reach(empty.camera, cameras.aspect_of(empty), pts) <= 1.0 + 1e-6, f


# ---------------------------------------------------------------------------
# the e-mail clip
# ---------------------------------------------------------------------------

def test_turn_round_the_model(crane):
    info = email_clip.make(crane, EC.TURN)
    a = info["animation"]
    assert a.get(EC.TAG) and a.name == EC.NAME and info["film"] == ""
    assert (a.out_resolution, a.video, a.piece_on) == ("preview", "MP4", False)
    assert a.fin_title_on and a.fin_end_on and a.fin_logo == "BR"
    assert abs(animation.length_seconds(a) - EC.SECONDS) < 0.1
    assert 0.8 < info["fitted"] <= 1.0 + 1e-6, "the whole crane in the picture all the way round"
    shot = crane.fresing.shots.get(a.start_shot)
    assert shot is not None and shot.camera == info["camera"] and shot.camera.get(EC.TAG)
    assert info["megabytes"] < EC.LIMIT_MB
    again = email_clip.make(crane, EC.TURN)
    assert len([x for x in crane.fresing.animations if x.get(EC.TAG)]) == 1 and len(again["animation"].blocks) == 1


def _film_with_boom_up(sc, seconds=8.0):
    from fresing_render.blender import tour
    j = tour._boom_joint(sc)
    assert bpy.ops.fresing.anim_add() == {"FINISHED"}
    a = sc.fresing.animations[sc.fresing.animations_index]
    a.name = "My film"
    b = a.blocks.add()
    b.kind, b.joint, b.start, b.duration = "JOINT", j.name, 0.0, 4.0
    b.value = math.radians(60) if j.kind == "ROTATE" else 60.0
    b2 = a.blocks.add()
    b2.kind, b2.joint, b2.start, b2.duration = "JOINT", j.name, 4.0, seconds - 4.0
    b2.value = 0.0
    a.fin_title = "Crane 40"
    return a


def test_start_of_my_film_keeps_the_boom_inside(crane):
    film = _film_with_boom_up(crane)
    info = email_clip.make(crane, EC.FILM)
    a = info["animation"]
    assert info["film"] == "My film" and a.name == EC.NAME
    assert len(a.blocks) == 2 and [b.kind for b in a.blocks] == ["JOINT", "JOINT"]
    assert (a.piece_on, a.piece_from, a.piece_to) == (True, 0.0, 5.0)
    assert a.fin_title == "Crane 40" and a.fin_end_on
    assert info["fitted"] is not None and info["fitted"] <= 1.0 + 1e-6
    # the boom up (4 s) is in the picture of the clip's camera
    animation.bake(crane, a)
    cam = info["camera"]
    pts = cameras.points_over_frames(crane, [1, animation.frame_of(a, 4.0), animation.frame_of(a, 5.0)])
    animation.clear_keys(crane)
    r = crane.render
    size = (r.resolution_x, r.resolution_y)
    r.resolution_x, r.resolution_y = 960, 540
    try:
        assert cameras.reach(cam, cameras.aspect_of(crane), pts) <= 1.0 + 1e-6
    finally:
        r.resolution_x, r.resolution_y = size
    assert len(film.blocks) == 2 and not film.get(EC.TAG), "the film itself is not changed"


def test_a_film_whose_camera_moves_keeps_its_camera(crane):
    film = _film_with_boom_up(crane)
    b = film.blocks.add()
    b.kind, b.start, b.duration = "CAMERA", 1.0, 2.0
    info = email_clip.make(crane, EC.FILM)
    assert info["fitted"] is None and "own camera" in email_clip.summary(info)


def _fake_frames(monkeypatch, done):
    def frame(scene, setup, f, final, say=None):
        scene.frame_set(f)
        w, h = setup["size"].width, setup["size"].height
        img = bpy.data.images.new("fr_fake", w, h)
        rng = np.random.default_rng(f)
        img.pixels.foreach_set(rng.random(w * h * 4, dtype=np.float32))      # noise: the bit rate is used
        img.filepath_raw, img.file_format = final, "PNG"
        img.save()
        bpy.data.images.remove(img)
        done.append(f)
        return 0.01, 0.0
    monkeypatch.setattr(queue, "_render_frame", frame)


def _job(sc, name, kind="ANIMATION"):
    job = queue.add_job(sc, kind, animation=name, quality="draft")
    return {"id": job.job_id, "kind": kind, "shot": "", "camera": "", "animation": name, "quality": "draft",
            "out_dir": sc.fresing.out_folder, "label": job.label, "watermark": False,
            "piece": [job.piece_first, job.piece_last]}


def fresh_process(fn):
    """Run a test that draws text in a process of its own (as ``test_video_labels.py``): Blender as a Python module
    draws no text strips after ``read_factory_settings()`` once it has drawn some, so the clip's title card made
    ``test_video.py``'s watermark and title checks blank when the two files shared a pytest group (task 0480d's run)."""
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        if os.environ.get("FR_FRESH_PROCESS") == "1":
            return fn(*args, **kwargs)
        env = dict(os.environ, FR_FRESH_PROCESS="1")
        done = subprocess.run([sys.executable, "-m", "pytest", f"{__file__}::{fn.__name__}", "-q", "-x",
                               "-p", "no:cacheprovider"], env=env, capture_output=True, text=True,
                              cwd=os.path.dirname(HERE), timeout=1500)
        assert done.returncode == 0, done.stdout[-4000:] + done.stderr[-1500:]
    return wrapper


@fresh_process
def test_the_clip_has_its_cards_and_the_size_it_says(crane, monkeypatch):
    _film_with_boom_up(crane)
    info = email_clip.make(crane, EC.FILM)
    a = info["animation"]
    done = []
    _fake_frames(monkeypatch, done)
    path = queue.run_job(crane, _job(crane, a.name), lambda *x: None, lambda: False)
    fps = int(a.fps)
    assert done[0] == 1 and len(done) == round(EC.SECONDS * fps), "the first 5 s"
    clip = bpy.data.movieclips.load(path)
    try:
        want = len(done) + round(EC.TITLE_SECONDS * fps) + round(EC.END_SECONDS * fps)
        assert abs(clip.frame_duration - want) <= 1, "title card + 5 s + end card"
        assert tuple(clip.size) == (960, 540)
    finally:
        bpy.data.movieclips.remove(clip)
    mb = os.path.getsize(path) / 1e6
    assert mb <= EC.megabytes(info["seconds"]) * 1.25, (mb, info["seconds"])


def test_the_button_puts_it_in_the_queue(crane):
    assert bpy.ops.fresing.email_clip(mode="TURN") == {"FINISHED"}
    s = crane.fresing
    assert len(s.queue) == 1 and s.queue[0].animation == EC.NAME
    assert "E-mail clip in 7 Render queue" in s.last_message and "MB" in s.last_message


def test_the_video_box_has_the_button(crane):
    """6 Animation's Video box shows Short clip for e-mail under Render animation (the Make list has it too)."""
    from test_web3d_panel import Rec
    from fresing_render.blender import ui_motion

    class Rec2(Rec):
        def _child(self, *a, **k):
            Rec._n[0] += 1
            return Rec2(self.items, self._on(), Rec._n[0])

        row = column = box = split = grid_flow = _child

        def __getattr__(self, name):                 # template_list, template_* … draw nothing here
            return lambda *a, **k: None

        def prop(self, data, name, *a, **k):
            self.items.append(("prop", name, k.get("text", ""), self._on(), self.rid))
    bpy.ops.fresing.anim_add()
    items = []
    ui_motion.FRESING_PT_animation.draw(type("P", (), {"layout": Rec2(items)})(), bpy.context)
    ops = [i[1] for i in items if i[0] == "op"]
    assert "fresing.email_clip" in ops
    assert ops.index("fresing.email_clip") > ops.index("fresing.queue_add")

    assert bpy.ops.fresing.email_clip(mode="TURN") == {"FINISHED"}
    email_clip.find(crane).fin_title = "Safe"
    items.clear()
    ui_motion.FRESING_PT_queue.draw(type("P", (), {"layout": Rec2(items)})(), bpy.context)
    words = [item[2] for item in items]
    assert words.index("Title: Safe") < words.index("Start queue")
    assert words.index("Contact: sales@example.com") < words.index("Start queue")

# ---------------------------------------------------------------------------
# V4: the camera view, the Time test's picture, the quick look
# ---------------------------------------------------------------------------

def _label(sc):
    part = next(build.iter_parts(sc))
    assert bpy.ops.fresing.callout_add.poll() or True
    from fresing_render.blender import callouts
    callouts.add(sc, part, part.matrix_world.translation, "Boom")
    sc.fresing.callouts_on = True


def test_the_camera_view_shows_what_the_video_will(crane):
    _film_with_boom_up(crane)
    a = crane.fresing.animations[crane.fresing.animations_index]
    a.fin_logo, a.fin_title_on = "TR", True
    _label(crane)
    pic = finish_view.picture(crane)
    assert pic is not None and pic.size == tuple(crane.render.resolution_x * crane.render.resolution_percentage
                                                  // 100 for _ in (0,)) + pic.size[1:]
    assert pic.of("image") and pic.of("image")[0].path == _logo(), "the logo in its corner"
    assert any(t.text == "Boom" for t in pic.of("text")), "the label"
    crane.fresing.finish_card_view = "TITLE"
    title = finish_view.picture(crane)
    assert title.of("rect") and title.of("text")[0].text == "Crane 40"
    crane.fresing.finish_card_view = "NONE"
    a.fin_logo = "NONE"
    crane.fresing.callouts_on = False
    assert not finish_view.picture(crane).items, "nothing that is switched off"
    crane.fresing.finish_in_view = False
    assert finish_view.picture(crane) is None


def test_the_time_test_picture_has_the_logo(crane, monkeypatch):
    a = _film_with_boom_up(crane)
    a.fin_logo, a.out_resolution, a.video = "BR", "preview", "MP4"
    done = []

    def frame(scene, setup, f, final, say=None):
        w, h = setup["size"].width, setup["size"].height
        img = bpy.data.images.new("fr_fake", w, h)
        img.pixels.foreach_set(np.full(w * h * 4, 0.5, dtype=np.float32))
        img.filepath_raw, img.file_format = final, "PNG"
        img.save()
        bpy.data.images.remove(img)
        done.append(f)
        return 0.01, 0.0
    monkeypatch.setattr(queue, "_render_frame", frame)
    path, _msg = queue.time_test(crane, _job(crane, a.name, "TEST"), lambda *x: None, lambda: False)
    img = bpy.data.images.load(path)
    try:
        w, h = img.size
        px = np.array(img.pixels[:]).reshape(h, w, 4)
    finally:
        bpy.data.images.remove(img)
    corner = px[: h // 8, -w // 6:, :3]              # bottom right (row 0 = bottom)
    other = px[-h // 8:, : w // 6, :3]               # top left
    ground = float(other.mean())
    assert other.std() < 0.01, "the top left corner stays the plain picture"
    assert np.abs(corner - ground).max() > 0.2, "the logo is in the bottom right corner"


def test_the_quick_look_gets_the_videos_finishing(crane):
    a = _film_with_boom_up(crane)
    a.fin_title_on, a.fin_end_on, a.fin_logo = True, True, "BR"
    _label(crane)
    animation.bake(crane, a)
    frames = animation.frame_of(a, animation.length_seconds(a))
    fin, _steps = quick_look._finishing(crane, a, 1, frames, frames, (960, 540))
    assert fin.title_on and fin.end_on and fin.logo_on and fin.label_track
    fin2, _ = quick_look._finishing(crane, a, 13, 36, frames, (960, 540))
    assert not fin2.title_on and fin2.logo_on, "a piece is a check: no cards (as Render animation)"
    assert min(fin2.label_track) >= 1


# ---------------------------------------------------------------------------
# task 0551e: the camera view's boxes, the question first, the Client view
# ---------------------------------------------------------------------------

def _built_film(sc):
    film = _film_with_boom_up(sc)
    animation.bake(sc, film)
    return film


def _keys(sc):
    return sorted((ob.name, ob.animation_data.action.name, tuple(ob.animation_data.action.frame_range))
                  for ob in sc.objects if ob.animation_data and ob.animation_data.action)


def test_labels_in_the_camera_view_read_the_boxes_once(crane, monkeypatch):
    """Played frames with labels on do not read every object's box again (150–200 ms on 11,000 parts)."""
    from fresing_render.blender import callouts
    _film_with_boom_up(crane)
    crane.fresing.finish_in_view = True
    _label(crane)
    reads = [0]
    real = callouts.PartBoxes.__init__

    def counting(self, scene):
        reads[0] += 1
        real(self, scene)
    monkeypatch.setattr(callouts.PartBoxes, "__init__", counting)
    finish_view.forget()
    for f in range(1, 9):                       # played: another frame each time, labels re-placed
        crane.frame_set(f)
        assert finish_view.picture(crane) is not None
    assert reads[0] == 1, "the boxes are read once, then only the places"
    finish_view.picture(crane)
    for f in (3, 4):
        crane.frame_set(f)
        finish_view.picture(crane)
    assert reads[0] == 1


def test_a_cancel_at_the_question_leaves_the_project_alone(crane, monkeypatch):
    from fresing_render.blender import estimate
    _built_film(crane)
    s = crane.fresing
    before = (len(s.animations), [x.name for x in s.animations], len(s.shots), s.anim_baked, _keys(crane),
              sorted(o.name for o in cameras.collection(crane).objects))
    seen = []
    monkeypatch.setattr(estimate, "before", lambda op, ctx, make: seen.append(make.what) or False)
    from fresing_render.blender import ops_video
    op = ops_video.FRESING_OT_email_clip

    class Stub:                                  # background Blender runs INVOKE_DEFAULT as execute: call invoke itself
        mode, bl_idname, checked = "FILM", op.bl_idname, False
        _mode, _locked = op._mode, staticmethod(op._locked)

        def report(self, *a):
            pass
    assert op.invoke(Stub(), bpy.context, None) == {"CANCELLED"}
    assert seen == ["EMAIL"], "the question comes first"
    after = (len(s.animations), [x.name for x in s.animations], len(s.shots), s.anim_baked, _keys(crane),
             sorted(o.name for o in cameras.collection(crane).objects))
    assert after == before and s.anim_baked, "no clip, camera or saved scene made; the film's Build stands"


def test_the_clip_is_made_in_the_client_view_without_touching_the_film(crane):
    from fresing_render.blender import workspaces
    film = _built_film(crane)
    s = crane.fresing
    assert s.anim_baked == film.name
    keys, film_blocks = _keys(crane), [(b.kind, b.start, b.duration) for b in film.blocks]
    workspaces.switch(crane, "Client view")
    try:
        assert workspaces.locked(crane)
        from fresing_render.blender import lock
        assert lock.allowed("fresing.email_clip")
        assert bpy.ops.fresing.email_clip("EXEC_DEFAULT", mode="TURN") == {"FINISHED"}
        clip = [x for x in s.animations if x.get(EC.TAG)]
        assert len(clip) == 1 and s.shots.get(clip[0].start_shot) is not None
        assert s.anim_baked == film.name and _keys(crane) == keys, "the film's Build and keys are as they were"
        assert [(b.kind, b.start, b.duration) for b in film.blocks] == film_blocks
        assert [x.name for x in s.animations if not x.get(EC.TAG)] == [film.name]
        # the start of the film needs the Build taken off: refused in plain words, nothing changed
        assert bpy.ops.fresing.email_clip("EXEC_DEFAULT", mode="FILM") == {"CANCELLED"}
        assert s.anim_baked == film.name and _keys(crane) == keys
    finally:
        workspaces.switch(crane, "Full access")


def test_kept_boxes_follow_a_moved_and_a_hidden_part(crane):
    """The kept corners are the same as boxes read fresh, after one part moved and another was hidden."""
    from fresing_render.blender import callouts
    parts = list(build.iter_parts(crane))
    kept = callouts.PartBoxes(crane)
    kept.world_corners(crane)
    parts[0].location.x += 3.0
    parts[1].hide_render = True
    bpy.context.view_layer.update()
    got = kept.world_corners(crane)
    want = callouts.PartBoxes(crane).world_corners(crane)
    assert got.shape == want.shape and np.allclose(got, want)
    assert np.allclose(kept.world_corners(crane), want), "a second call with nothing moved"


@pytest.mark.parametrize("entry,status", [("invoke", "WAITING"), ("execute", "RUNNING")])
def test_refused_clip_keeps_edits(crane, entry, status):
    from fresing_render.blender import ops_video
    assert bpy.ops.fresing.email_clip(mode="TURN") == {"FINISHED"}
    s = crane.fresing
    a = email_clip.find(crane)
    a.fin_title = "Safe"
    a.blocks[0].duration = 1.96
    s.queue[0].status = status
    s.rendered_once = False
    op = ops_video.FRESING_OT_email_clip

    class Stub:
        mode, bl_idname, checked = "TURN", op.bl_idname, False
        _mode, _locked, _queue = op._mode, staticmethod(op._locked), op._queue

        def report(self, level, msg):
            assert "already in the queue" in msg

    answer = op.invoke(Stub(), bpy.context, None) if entry == "invoke" else op.execute(Stub(), bpy.context)
    assert answer == {"CANCELLED"} and len(s.queue) == 1
    assert a.fin_title == "Safe" and a.blocks[0].duration == pytest.approx(1.96)
    assert not s.rendered_once


def test_clip_words_before_start(crane, tmp_path, monkeypatch):
    from types import SimpleNamespace
    from fresing_render.blender import estimate
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "HiddenJob888.blend"))
    seen = []

    class Menu:
        def label(self, text, **kw):
            seen.append(text)

        def operator(self, name, text, **kw):
            seen.append(text)
            return SimpleNamespace()

        def separator(self):
            pass

    def popup(draw, **kw):
        draw(SimpleNamespace(layout=Menu()), ctx)

    ctx = SimpleNamespace(scene=crane, window_manager=SimpleNamespace(popup_menu=popup))
    monkeypatch.setattr(estimate, "active", lambda: True)
    monkeypatch.setattr(estimate, "seconds", lambda *args, **kw: 3.0)
    make = estimate.Make("EMAIL", "fresing.email_clip", {"mode": "TURN"})
    assert not estimate.before(SimpleNamespace(bl_idname=make.op), ctx, make)
    words = " ".join(seen).split("Start")[0]
    assert "HiddenJob888" in words and "file name" in words and "sales@example.com" in words
    assert email_clip.find(crane) is None

    # An unknown time must not bypass the wording check either.
    seen.clear()
    film = _film_with_boom_up(crane)
    film.fin_subtitle = "Optional text"
    make.props["mode"] = "FILM"
    crane.fresing.brand_contact = ""
    monkeypatch.setattr(estimate, "seconds", lambda *args, **kw: None)
    assert not estimate.before(SimpleNamespace(bl_idname=make.op), ctx, make)
    assert seen[:3] == ["Title: Crane 40", "Subtitle: Optional text", "Contact: (none)"]
    assert "HiddenJob888" not in " ".join(seen)
    clip = email_clip.make(crane, EC.FILM)["animation"]
    assert email_clip.card_lines(crane, clip=clip) == seen[:3]
    clip.fin_title = "Safe"
    clip.fin_end_on = False
    crane.fresing.brand_contact = "Hidden"
    assert email_clip.card_lines(crane, clip=clip) == ["Title: Safe", "Subtitle: Optional text", "Contact: (none)"]


def test_refused_turntable_does_not_count_as_rendered(crane):
    from fresing_render.blender import turntable
    a = turntable.make(crane)["animation"]
    queue.add_job(crane, "ANIMATION", animation=a.name)
    crane.fresing.rendered_once = False
    assert bpy.ops.fresing.turntable() == {"CANCELLED"}
    assert not crane.fresing.rendered_once
