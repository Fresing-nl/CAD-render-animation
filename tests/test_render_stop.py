"""Task 0444 (AI user tests B1 rows 1, 2, 12, B2 row 13, B3 row 19, pilot row 2): a picture can be stopped; time left;
where it was saved; the size that is saved; "pick a file first".

The real stop – a real Esc over the picture and a real click on ✕, with Blender's own render as the control – is the
real-app test ``tools/ui_test_render_stop.py`` (real X events need a real app). Here: the words without Blender, and in
Blender as a Python module the timer that took over from the modal operator – a stopped render (Esc: render_cancel;
✕: render_complete with a "Cancelled" stats line) saves nothing, a finished one is saved and its speed kept.
"""

import contextlib
import errno
import os
import sys
import subprocess
import tempfile

import numpy as np
import pytest

from fresing_render.core import render_time as rt

HERE = os.path.dirname(__file__)
CRANE = os.path.join(HERE, "data", "test_crane_a.step")


# ---------------------------------------------------------------------------------------------------------------------
# pure Python
# ---------------------------------------------------------------------------------------------------------------------

def test_blenders_stats_line_is_read():
    st = rt.read("Remaining: 01:58:59.28 | Mem: 366M | Sample 2/2048")
    assert st.remaining == pytest.approx(3600 + 58 * 60 + 59.28) and (st.sample, st.samples) == (2, 2048)
    assert not st.finished and not st.cancelled
    st = rt.read("Remaining: 00:09.24 | Mem: 165M | Sample 36/48")
    assert st.remaining == pytest.approx(9.24) and st.sample == 36
    assert rt.read("Mem: 165M | Finished").finished
    # the ✕ in the status bar ends a render with render_complete – this line is what tells it from a finished one
    assert rt.read("Remaining: 01:56:44.03 | Mem: 366M | Cancelled").cancelled
    assert rt.read("Mem: 97M | Loading denoising kernels (may take a few minutes the first time)").remaining is None
    assert rt.read("").samples == 0


@pytest.mark.parametrize("secs, words", [
    (None, ""), (12, "less than a minute left"), (95, "about 2 min left"), (6 * 60 + 10, "about 6 min left"),
    (59 * 60 + 40, "about 1 h left"), (7139, "about 2 h left"), (3600 + 58 * 60 + 59, "about 2 h left"),
    (3600 + 22 * 60, "about 1 h 20 min left"),
])
def test_time_left_in_words(secs, words):
    assert rt.left_words(secs) == words


def test_the_running_line_says_how_to_stop():
    assert rt.running_words("CPU", None) == "Rendering on CPU – working out the time left. Esc over the picture, or ✕, stops it"
    st = rt.read("Remaining: 00:06:10.00 | Mem: 1G | Sample 3/512")
    assert rt.running_words("CPU", st) == "Rendering on CPU – about 6 min left (sample 3 of 512). Esc over the picture, or ✕, stops it"
    assert "sample 0" not in rt.running_words("CPU", rt.read("Mem: 97M | Sample 0/2048"))


def test_the_size_line_names_what_is_saved():
    """B2 row 13: Draft renders at half size – the line said 960 × 540, the file was 480 × 270."""
    assert rt.size_words(960, 540, 50, "Draft") == "960 × 540 px – Draft saves half: 480 × 270"
    assert rt.size_words(1080, 1920, 50, "Draft") == "1080 × 1920 px – Draft saves half: 540 × 960"
    assert rt.size_words(1920, 1080, 100, "Final") == "1920 × 1080 px  (2.1 MP)"


def test_speed_and_expected_time():
    sp = rt.speed_of(100.0, (104.0, 1), (112.0, 41), 960, 540)        # 8 s for 40 samples of 0.52 MP, 4 s set-up
    assert sp["setup"] == pytest.approx(4.0) and sp["rate"] == pytest.approx(8.0 / (40 * 0.5184))
    assert rt.expected_seconds(sp, 512, 1920, 1080) == pytest.approx(4.0 + 8.0 / 40 * 512 * 4)
    assert rt.speed_of(100.0, None, None, 960, 540) is None             # stopped before a second sample
    assert rt.speed_of(100.0, (104.0, 5), (104.0, 5), 960, 540) is None
    assert rt.expected_seconds(None, 512, 1920, 1080) is None


def test_the_plan_before_a_picture():
    """Row 2: Make > Picture names quality and size, and the time once this PC has rendered a picture."""
    assert rt.plan_words("Final", 1920, 1080, None) == "Final, 1920 × 1080 – the time left shows once it starts"
    assert rt.plan_words("Final", 1920, 1080, 370) == "Final, 1920 × 1080 – about 6 min (from your last picture)"
    assert rt.plan_words("Draft", 480, 270, 20) == "Draft, 480 × 270 – under a minute (from your last picture)"


def test_where_the_picture_went(tmp_path):
    """Row 12: an unsaved project's picture goes to Pictures without a word – now the line says so."""
    pics = str(tmp_path / "Pictures")
    path = os.path.join(pics, "Fresing Render", "crane_View.png")
    assert rt.saved_words(path, pics, False) == \
        "Saved to Pictures\\Fresing Render (the project is not saved yet): crane_View.png"
    assert rt.saved_words(path, pics, False, "/") == \
        "Saved to Pictures/Fresing Render (the project is not saved yet): crane_View.png"
    assert rt.saved_words(path, pics, True) == f"Saved {path}"                     # a saved project: the whole path
    other = str(tmp_path / "Renders" / "a.png")
    assert rt.saved_words(other, pics, False) == f"Saved {other}"                  # an own folder: the whole path


def test_pick_a_file_first(tmp_path):
    """B3 row 19: Import / Accept with a folder and no file picked."""
    from fresing_render.blender import files
    assert files.missing_words(str(tmp_path)).startswith("Pick a file first")
    assert files.missing_words(str(tmp_path) + os.sep).startswith("Pick a file first")
    assert files.missing_words("").startswith("Pick a file first")
    gone = str(tmp_path / "gone.step")
    assert files.missing_words(gone) == f"File not found: {gone}"


def test_open_and_show_say_where_when_no_program_opens_it(tmp_path, monkeypatch):
    """Pilot row 2: Show in folder / Open on a PC with no file manager gave a traceback; now a plain line with the
    path."""
    from fresing_render.blender import files

    def no_program(*_a, **_k):
        raise FileNotFoundError(2, "No such file or directory")
    monkeypatch.setattr(subprocess, "Popen", no_program)
    monkeypatch.setattr(files.os, "startfile", no_program, raising=False)
    pic = str(tmp_path / "a.png")
    assert files.open_path(pic).startswith("Could not open it") and pic in files.open_path(pic)
    assert files.show_in_folder(pic).startswith("Could not open the folder") and str(tmp_path) in \
        files.show_in_folder(pic)


# ---------------------------------------------------------------------------------------------------------------------
# Blender
# ---------------------------------------------------------------------------------------------------------------------

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import last_picture, ops_main, ops_render_view, quiet, render  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture()
def crane(tmp_path, monkeypatch):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    monkeypatch.setattr(render, "_speed_path", lambda: str(tmp_path / "config" / render.SPEED_FILE))
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path / "out")
    assert bpy.ops.fresing.import_step(filepath=CRANE, quality="draft") == {"FINISHED"}
    assert bpy.ops.fresing.camera_add() == {"FINISHED"}
    s = sc.fresing
    s.out_format = "custom"
    s.out_custom_w, s.out_custom_h = 64, 36
    s.use_gpu = False
    s.quality = "draft"
    return sc


def _hand_over(scene, after=None):
    """What RenderStill.execute hands the timer in the app (here without a render window)."""
    final, target, device = render.prepare_still(scene, scene.fresing, "draft")
    ops_main._RENDER_STATE.clear()
    ops_main._JOB.clear()
    ops_main._JOB.update(scene=scene.name, final=final, target=target, device=device, t0=0.0, size=(32, 18),
                         after=after)
    return final


def _files(scene):
    folder = scene.fresing.out_folder
    return sorted(os.listdir(folder)) if os.path.isdir(folder) else []


def test_no_modal_operator_any_more():
    """0439 row 1: the app's modal operator sat on the render window in front of Blender's RENDER_OT_render; the timer
    waits now (the real app's check of the windows' modal operators: tools/ui_test_render_stop.py)."""
    for cls in (ops_main.FRESING_OT_render, ops_render_view.FRESING_OT_render_view):
        assert not hasattr(cls, "modal"), cls


@pytest.mark.parametrize("how", ["esc", "x"])
def test_a_stopped_render_saves_nothing(crane, how):
    before = _files(crane)
    crane.fresing.last_render = "an earlier picture.png"
    called = []
    _hand_over(crane, after=lambda: called.append(1))
    if how == "esc":                                     # Esc over the picture: Blender calls render_cancel
        ops_main._on_render_cancel(crane)
    else:                                                # the ✕: render_complete, but the last line says Cancelled
        ops_main._on_render_stats("Remaining: 01:56:44.03 | Mem: 366M | Cancelled", None)
        ops_main._on_render_complete(crane)
    assert ops_main._poll_step() is None
    assert crane["fr_render_note"] == "Stopped – nothing saved"
    assert _files(crane) == before
    assert crane.fresing.last_render == ""          # the picture window's header names no earlier file as saved
    assert called == [1] and not ops_main._JOB                       # Render this view's camera put back


def test_a_finished_render_is_saved_and_its_speed_kept(crane):
    bpy.ops.render.render()                                          # a Render Result to save
    _hand_over(crane)
    ops_main._on_render_stats("Remaining: 00:01.00 | Mem: 10M | Sample 1/48", None)
    first = ops_main._RENDER_STATE["first"]
    ops_main._RENDER_STATE["first"] = (first[0] - 2.0, 1)           # two seconds for the 47 samples after the first
    ops_main._on_render_stats("Mem: 10M | Sample 48/48", None)
    ops_main._on_render_stats("Mem: 10M | Finished", None)
    ops_main._on_render_complete(crane)
    assert ops_main._poll_step() is None
    final = crane.fresing.last_render
    assert os.path.isfile(final) and crane["fr_render_note"] == f"Saved {final}"   # own folder: the whole path
    sp = render.known_speed(False)
    assert sp and sp["rate"] > 0
    assert "(from your last picture)" in render.plan_line(crane.fresing, "final")


def test_while_it_renders_the_line_says_the_time_left(crane, monkeypatch):
    _hand_over(crane)
    ops_main._on_render_stats("Remaining: 00:06:10.00 | Mem: 1G | Sample 3/512", None)
    assert ops_main.time_left_words() == ""                      # no timer waits: nothing of the app renders
    monkeypatch.setattr(ops_main, "running", lambda: True)
    assert ops_main.time_left_words() == "about 6 min left"


def test_the_size_line_and_the_plan(crane):
    s = crane.fresing
    s.out_format, s.out_resolution = "presentation", "hd"
    s.quality = "draft"
    assert render.size_line(s) == "1920 × 1080 px – Draft saves half: 960 × 540"
    s.quality = "final"
    assert render.size_line(s) == "1920 × 1080 px  (2.1 MP)"
    assert render.plan_line(s) == "Final, 1920 × 1080 – the time left shows once it starts"   # no picture yet
    assert render.saved_size(s, "draft") == (960, 540)


def test_an_unsaved_projects_picture_says_pictures(crane, monkeypatch, tmp_path):
    pics = str(tmp_path / "Pictures")
    monkeypatch.setattr(render, "pictures_dir", lambda: pics)
    assert not bpy.data.filepath
    assert render.saved_note(os.path.join(pics, "Fresing Render", "x.png")) == \
        f"Saved to Pictures{os.sep}Fresing Render (the project is not saved yet): x.png"


def test_import_with_a_folder_says_pick_a_file_first(tmp_path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    assert bpy.ops.fresing.import_step(filepath=str(tmp_path) + os.sep) == {"CANCELLED"}   # a warning: no red box
    with pytest.raises(RuntimeError, match="File not found"):
        bpy.ops.fresing.import_step(filepath=str(tmp_path / "gone.step"))


def test_a_decal_picture_folder_says_pick_a_file_first(tmp_path):
    from types import SimpleNamespace

    from fresing_render.blender import ops_decals
    d = SimpleNamespace(kind="PICTURE", picture=str(tmp_path) + os.sep, text="")
    assert ops_decals.settings_problem(d).startswith("Pick a picture file first")
    d.picture = str(tmp_path / "gone.png")
    assert ops_decals.settings_problem(d).startswith("The picture file was not found")


# ---------------------------------------------------------------------------------------------------------------------
# task 0822: a finished picture is never lost without a word
# ---------------------------------------------------------------------------------------------------------------------

def _finish(scene, **job):
    """A render with everything a real one leaves: Blender's picture, the job, the end."""
    bpy.context.view_layer.update()
    final = _hand_over(scene)
    ops_main._JOB.update(recipe=render.recipe(scene, scene.fresing), uid=scene.session_uid, **job)
    bpy.ops.render.render(scene=scene.name)
    ops_main._RENDER_STATE.clear()
    ops_main._on_render_complete(scene)
    return final


def _pixels(path):
    img = bpy.data.images.load(str(path), check_existing=False)
    out = np.array(img.pixels[:])
    bpy.data.images.remove(img)
    return out


@pytest.fixture()
def refusing(tmp_path, monkeypatch):
    """A folder that takes nothing (a file stands in its place: also for root), and a rescue folder."""
    (tmp_path / "blocked").write_text("x")
    monkeypatch.setattr(render, "rescue_dir", lambda: str(tmp_path / "Pictures" / "Fresing Render"))
    return tmp_path / "blocked" / "sub"


def test_a_folder_that_refuses_sends_it_to_pictures_and_says_so(crane, refusing, tmp_path):
    crane.fresing.out_folder = str(refusing)
    _finish(crane)
    assert ops_main._poll_step() is None
    path = last_picture.path(crane)
    assert os.path.dirname(path) == str(tmp_path / "Pictures" / "Fresing Render") and os.path.isfile(path)
    assert "did not take it" in last_picture.note(crane)
    assert quiet.render_words(crane) == ("Saved: " + os.path.basename(path), "CHECKMARK", path)
    assert not last_picture.can_save(crane)


@pytest.mark.parametrize("file_type, background", [("PNG", "COLOR"), ("JPEG", "STUDIO"), ("PNG", "TRANSPARENT")])
def test_save_picture_gives_the_normal_saves_picture(request, file_type, background):
    """Each case in a process of its own: a text (the watermark) drawn again after ``read_factory_settings`` crashes
    Blender now and then (task 0822: 1 in 3 runs; the app never resets Blender between two pictures)."""
    if os.environ.get("FR_FRESH_PROCESS") != "1":
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        done = subprocess.run([sys.executable, "-m", "pytest", f"{os.path.abspath(__file__)}::{request.node.name}", "-q",
                               "-x", "-p", "no:cacheprovider"], env=dict(os.environ, FR_FRESH_PROCESS="1"),
                              capture_output=True, text=True, cwd=root, timeout=600)
        assert done.returncode == 0 and "1 passed" in done.stdout, done.stdout[-4000:] + done.stderr[-1500:]
        return
    crane, refusing, tmp_path, monkeypatch = (request.getfixturevalue(n) for n in (
        "crane", "refusing", "tmp_path", "monkeypatch"))
    s = crane.fresing
    kinds = {i.identifier for i in s.bl_rna.properties["background"].enum_items}
    s.background = background if background in kinds else next(iter(kinds - {"COLOR", "TRANSPARENT"}))
    s.background_color = (0.7, 0.1, 0.05)
    s.out_file_type = file_type
    s.wm_on = True                                           # the watermark comes along too
    _finish(crane)
    ops_main._poll_step()
    normal = last_picture.path(crane)
    assert normal
    s.out_folder = str(refusing)
    monkeypatch.setattr(render, "rescue_dir", lambda: str(refusing / "too"))
    _finish(crane)
    ops_main._poll_step()
    text, icon, path = quiet.render_words(crane)
    assert text.startswith("Not saved: ") and icon == "ERROR" and path == "" and last_picture.can_save(crane)
    assert last_picture.note(crane).startswith("Not saved: ") and s.last_render == ""
    s.out_file_type = "PNG" if file_type == "JPEG" else "JPEG"           # settings that moved on do not count
    s.wm_on = False
    s.background_color = (0.0, 1.0, 0.0)
    assert bpy.ops.fresing.save_picture("EXEC_DEFAULT", filepath=str(tmp_path / "by hand")) == {"FINISHED"}
    by_hand = tmp_path / ("by hand.jpg" if file_type == "JPEG" else "by hand.png")
    assert last_picture.path(crane) == str(by_hand) and not last_picture.can_save(crane)
    a, b = _pixels(normal), _pixels(by_hand)
    assert a.shape == b.shape and np.abs(a - b).max() < 0.02
    assert not [f for f in os.listdir(tmp_path) if ".tmp" in f or ".fin" in f]


def test_the_window_says_stopped_and_offers_what_there_is(crane, tmp_path):
    _finish(crane)
    ops_main._on_render_cancel(crane)
    ops_main._poll_step()
    assert quiet.render_words(crane)[0] == "Stopped – nothing saved" and last_picture.can_save(crane)


def test_blenders_own_render_and_the_time_estimates_are_not_called_saved(crane):
    _finish(crane)
    ops_main._poll_step()
    assert quiet.render_words(crane)[0].startswith("Saved: ")
    bpy.ops.render.render(scene=crane.name)                              # Render > Blender > Render Image
    assert quiet.render_words(crane)[0].startswith("Not saved") and last_picture.can_save(crane)
    last_picture.tested(crane)                                           # what estimate.measure says after its renders
    assert "test picture" in quiet.render_words(crane)[0] and not last_picture.can_save(crane)


def test_the_words_do_not_hang_on_what_undo_takes_back(crane):
    """Ctrl+Z after the render: last_render and the note go back to what the project had before it."""
    _finish(crane)
    ops_main._poll_step()
    path = last_picture.path(crane)
    crane.fresing.last_render = ""
    crane["fr_render_note"] = "Rendering on CPU – working out the time left"
    assert quiet.render_words(crane)[2] == path and last_picture.note(crane) == f"Saved {path}"
    last_picture._on_load()                              # another session: a line from the middle of a render is stale
    assert last_picture.note(crane) == ""


def test_without_its_timer_the_next_mouse_move_saves(crane, monkeypatch):
    final = _finish(crane, ui=True)
    assert ops_main.running() and quiet.render_words(crane)[0] == "Saving the picture…"
    assert not ops_main.look_after() and not os.path.exists(final)       # the timer gets its time first
    ops_main._RENDER_STATE["t_end"] -= ops_main.LATE + 1
    assert ops_main.look_after() and os.path.isfile(final) and not ops_main.running()
    assert not ops_main.look_after()


def test_the_window_starts_a_lost_timer_again(crane):
    _finish(crane, ui=True)
    ops_main.tend()
    assert bpy.app.timers.is_registered(ops_main._poll)
    bpy.app.timers.unregister(ops_main._poll)
    ops_main._JOB.clear()
    ops_main.tend()
    assert not bpy.app.timers.is_registered(ops_main._poll)


def test_a_render_whose_end_was_not_told_is_saved(crane):
    """No render_complete seen, the job gone, Blender's last line says Finished: 0444 called that "Stopped"."""
    final = _finish(crane)
    ops_main._RENDER_STATE.clear()
    ops_main._on_render_stats("Mem: 10M | Finished", None)
    for _ in range(25):
        if ops_main._poll_step() is None:
            break
    assert os.path.isfile(final) and last_picture.path(crane) == final


def test_a_renamed_scene_is_still_saved(crane):
    final = _finish(crane)
    crane.name = "Another name"
    ops_main._poll_step()
    assert os.path.isfile(final)


def test_show_in_folder_opens_the_right_folder_and_makes_none(crane, tmp_path, monkeypatch):
    from fresing_render.blender import files
    opened = []
    monkeypatch.setattr(files, "show_in_folder", lambda p: opened.append(p) or "")
    monkeypatch.setattr(files, "open_path", lambda p: opened.append(p) or "")
    s = crane.fresing
    assert bpy.ops.fresing.open_folder() == {"FINISHED"}
    assert opened == [str(tmp_path)] and not os.path.exists(s.out_folder)     # nothing yet: where it will be
    s.out_folder = ""
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "proj.blend"))
    assert "for the customer" in last_picture.folders_line(crane) and "Renders" in last_picture.folders_line(crane)
    s.quality = "final"
    assert bpy.ops.fresing.open_folder() == {"FINISHED"}
    assert sorted(p.name for p in tmp_path.iterdir() if p.is_dir() and p.name != "config") == []
    s.quality = "draft"
    final = _finish(crane)
    ops_main._poll_step()
    assert bpy.ops.fresing.open_folder() == {"FINISHED"} and opened[-1] == final


def test_a_time_test_looks_like_one():
    src = open(os.path.join(HERE, "..", "fresing_render", "blender", "ui_motion.py"), encoding="utf-8").read()
    assert 'f"Time test · {text}"' in src and "press Render animation for the video" in src


# ---------------------------------------------------------------------------------------------------------------------
# task 0835b: "saved" = it can be opened; no silent overwrite
# ---------------------------------------------------------------------------------------------------------------------

@contextlib.contextmanager
def _files_end_at(size, *folders):
    """Every file this program writes is cut off at ``size`` bytes without Blender saying a word – what a full disk does
    (review 0829c) –, and the ``folders`` have no room left."""
    resource = pytest.importorskip("resource")
    old, free = resource.getrlimit(resource.RLIMIT_FSIZE), render.picture_file.free_space
    full = [str(f) for f in folders]
    render.picture_file.free_space = lambda p: 0 if any(str(p).startswith(f) for f in full) else free(p)
    resource.setrlimit(resource.RLIMIT_FSIZE, (size, old[1]))
    try:
        yield
    finally:
        resource.setrlimit(resource.RLIMIT_FSIZE, old)
        render.picture_file.free_space = free


def _noise(scene):
    """A picture that does not pack small, in Blender's memory; the recipe to save it with."""
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 1
    scene.cycles.use_denoising = False
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 160, 120, 100
    if scene.camera is None:
        scene.camera = bpy.data.objects.new("C", bpy.data.cameras.new("C"))
        scene.collection.objects.link(scene.camera)
    world = scene.world = bpy.data.worlds.new("Noise")
    tree = world.node_tree
    noise, at = tree.nodes.new("ShaderNodeTexWhiteNoise"), tree.nodes.new("ShaderNodeTexCoord")
    tree.links.new(at.outputs["Generated"], noise.inputs["Vector"])
    back = next(n for n in tree.nodes if n.type == "BACKGROUND")
    tree.links.new(noise.outputs["Color"], back.inputs[0])
    bpy.ops.render.render(scene=scene.name)
    last_picture.COUNT[last_picture.uid(scene)] = 1


def _rcp(scene, file_type="PNG", background="KEEP"):
    scene.fresing.out_file_type = file_type
    return dict(render.recipe(scene, scene.fresing), background=background, fin=None)


@pytest.fixture()
def noisy():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    _noise(bpy.context.scene)
    return bpy.context.scene


@pytest.mark.parametrize("file_type, background", [("PNG", "KEEP"), ("PNG", "COLOR"), ("JPEG", "KEEP"), ("JPEG", "COLOR")])
def test_a_cut_off_file_is_never_called_saved(noisy, tmp_path, monkeypatch, file_type, background):
    rcp = _rcp(noisy, file_type, background)
    final = str(tmp_path / "out" / ("Front" + render.ending(rcp)))
    monkeypatch.setattr(render, "rescue_dir", lambda: str(tmp_path / "Pictures"))
    path, why = render.save_picture(noisy, rcp, final)
    assert (path, why) == (final, "") and render.picture_file.check(path) == (160, 120)
    old = open(final, "rb").read()
    with _files_end_at(4096, tmp_path, tempfile.gettempdir()):
        with pytest.raises(OSError) as exc:
            render.write_picture(noisy, rcp, final, replace=True)
        with pytest.raises(OSError):
            render.save_picture(noisy, rcp, final)
    assert last_picture.reason(exc.value) == "the disk is full"
    assert open(final, "rb").read() == old and os.listdir(tmp_path / "out") == [os.path.basename(final)]
    assert not os.path.isdir(tmp_path / "Pictures") or not os.listdir(tmp_path / "Pictures")
    assert render.write_picture(noisy, rcp, final) != final          # and it is still in memory, whole


def test_no_room_in_the_temporary_folder_is_no_reason_to_fail(noisy, tmp_path, monkeypatch):
    def no_room(prefix="", dir=None):  # noqa: A002
        if dir == tempfile.gettempdir():
            raise OSError(errno.ENOSPC, "No space left on device")
        os.mkdir(os.path.join(dir, "work"))
        return os.path.join(dir, "work")
    monkeypatch.setattr(render.tempfile, "mkdtemp", no_room)
    final = str(tmp_path / "Front.png")
    assert render.write_picture(noisy, _rcp(noisy), final) == final and os.listdir(tmp_path) == ["Front.png"]


def test_without_any_temporary_folder_it_is_made_beside_the_target(noisy, tmp_path, monkeypatch):
    def none():
        raise FileNotFoundError(errno.ENOENT, "No usable temporary directory found")
    monkeypatch.setattr(render.tempfile, "gettempdir", none)
    final = str(tmp_path / "Front.png")
    assert render.write_picture(noisy, _rcp(noisy), final) == final and os.listdir(tmp_path) == ["Front.png"]


def test_a_full_folder_sends_it_to_pictures_with_plain_words(noisy, tmp_path, monkeypatch):
    monkeypatch.setattr(render, "rescue_dir", lambda: str(tmp_path / "Pictures"))
    real = render.picture_file.put

    def put(made, final, replace=False):
        if "full" in os.path.basename(os.path.dirname(final)):
            raise OSError(errno.ENOSPC, "No space left on device")
        return real(made, final, replace)
    monkeypatch.setattr(render.picture_file, "put", put)
    path, why = render.save_picture(noisy, _rcp(noisy), str(tmp_path / "full" / "Front.png"))
    assert path == str(tmp_path / "Pictures" / "Front.png") and why == "the disk is full"


def test_a_background_render_cut_off_is_not_saved_either(noisy, tmp_path):
    s = noisy.fresing
    s.use_gpu, s.background, s.out_file_type = False, "TRANSPARENT", "PNG"
    s.out_format, s.out_custom_w, s.out_custom_h = "custom", 160, 120
    final = tmp_path / "Front.png"
    render.render_still(noisy, s, "draft", str(final), watermark=False)
    old = final.read_bytes()
    with _files_end_at(1024, tmp_path):
        with pytest.raises(OSError) as exc:
            render.render_still(noisy, s, "draft", str(final), watermark=False)
    assert last_picture.reason(exc.value) == "the disk is full"
    assert final.read_bytes() == old and os.listdir(tmp_path) == ["Front.png"]


@pytest.mark.parametrize("typed", ["Front", "Front.png", "Front.jpg"])
def test_save_picture_asks_before_it_replaces(noisy, tmp_path, typed):
    old = tmp_path / "Front.png"
    old.write_bytes(b"the customer's approved picture")
    last_picture.ended(noisy, "unsaved", "Not saved: test", recipe=_rcp(noisy), final=str(tmp_path / "x.png"))
    save = bpy.ops.fresing.save_picture
    assert save("EXEC_DEFAULT", filepath=str(tmp_path / typed)) == {"CANCELLED"}       # (no window: nobody to ask)
    assert old.read_bytes() == b"the customer's approved picture" and last_picture.can_save(noisy)
    assert save("EXEC_DEFAULT", filepath=str(tmp_path / typed), over="KEEP") == {"FINISHED"}
    assert last_picture.path(noisy) == str(tmp_path / "Front_002.png") and old.stat().st_size == 31
    last_picture.ended(noisy, "unsaved", "Not saved: test", recipe=_rcp(noisy), final=str(tmp_path / "x.png"))
    assert save("EXEC_DEFAULT", filepath=str(tmp_path / typed), over="REPLACE") == {"FINISHED"}
    assert last_picture.path(noisy) == str(old) and render.picture_file.check(str(old)) == (160, 120)


def test_the_file_window_shows_the_whole_name(noisy, tmp_path):
    op = last_picture.FRESING_OT_save_picture
    for typed, want in (("Front", "Front.png"), ("Front.jpg", "Front.png"), ("Front.v2", "Front.v2.png"),
                        ("Front.PNG", "Front.png")):
        assert op._named(str(tmp_path / typed), _rcp(noisy)) == str(tmp_path / want)
    assert op._named(str(tmp_path) + os.sep, _rcp(noisy)) == ""
