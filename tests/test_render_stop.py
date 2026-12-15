"""Task 0444 (AI user tests B1 rows 1, 2, 12, B2 row 13, B3 row 19, pilot row 2): a picture can be stopped; time left;
where it was saved; the size that is saved; "pick a file first".

The real stop – a real Esc over the picture and a real click on ✕, with Blender's own render as the control – is the
real-app test ``tools/ui_test_render_stop.py`` (real X events need a real app). Here: the words without Blender, and in
Blender as a Python module the timer that took over from the modal operator – a stopped render (Esc: render_cancel;
✕: render_complete with a "Cancelled" stats line) saves nothing, a finished one is saved and its speed kept.
"""

import os
import subprocess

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
from fresing_render.blender import ops_main, ops_render_view, render  # noqa: E402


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
