"""Task 0516 (user tests S1, S2, S3): the "for the customer" folder, the 3D page as one file, Film ticked by itself.

Pure rules of ``core/customer.py`` first, then Blender as a Python module: where pictures, queue outputs and the 3D
page go for a saved / unsaved project and an own folder, the page's zip above the limit, and Animation (the page's
Film) ticking itself when the built animation's camera moves – an untick kept.
"""

import os
import zipfile

import pytest

from fresing_render.core import customer as C

HERE = os.path.dirname(__file__)
MILL = os.path.join(HERE, "data", "test_mill.step")
CRANE_A = os.path.join(HERE, "data", "test_crane_a.step")


# ---------------------------------------------------------------------------------------------------------------------
# pure rules

def test_the_customer_folder_sits_next_to_the_project():
    proj = os.path.join("x", "jobs", "Crane 3.blend")
    assert C.customer_folder(proj) == os.path.join("x", "jobs", "Crane 3 – for the customer")
    assert C.customer_folder("") == ""
    assert C.is_customer_folder(C.customer_folder(proj)) and not C.is_customer_folder(os.path.join("x", "Renders"))


def test_only_the_standard_place_of_a_saved_project_gets_it():
    proj, renders = os.path.join("p", "A.blend"), os.path.join("p", "Renders")
    assert C.finished_folder(renders, proj, "project") == os.path.join("p", "A – for the customer")
    assert C.finished_folder(renders, "", "project") == renders                    # never saved: as before
    assert C.finished_folder("own", proj, "project", own_folder="own") == "own"   # an own folder wins
    assert C.finished_folder("pics", proj, "pictures") == "pics"                  # another export place wins


@pytest.mark.parametrize("kind, quality, finished", [
    ("STILL", "final", True), ("STILL", "best", True), ("STILL", "preview", True), ("STILL", "draft", False),
    ("ANIMATION", "final", True), ("ANIMATION", "eevee", True), ("ANIMATION", "draft", False),
    ("TEST", "final", False), ("PAGE", "", True), ("VIEW", "Draft", False)])
def test_finished_or_working(kind, quality, finished):
    assert C.is_finished(kind, quality) is finished
    assert C.folder_for(kind, quality, "work", "fin") == ("fin" if finished else "work")
    assert C.folder_for(kind, quality, "work", "") == "work"         # an older queue row without the folder


def test_the_words():
    assert C.saved_words(os.path.join("p", "A – for the customer", "a.png")) == "Saved to A – for the customer: a.png"
    assert "not saved yet" in C.unsaved_line() and "for the customer" in C.unsaved_line()
    assert C.where_line("", False) == C.unsaved_line()
    assert "next to the project" in C.where_line(os.path.join("p", "A – for the customer"), True)


def test_a_big_page_is_zipped_and_unpacks_to_the_same_page(tmp_path):
    page = tmp_path / "Crane web 3D.html"
    page.write_text("<html>" + "x" * 5000 + "</html>", encoding="utf-8")
    assert not C.needs_zip(C.ZIP_ABOVE) and C.needs_zip(C.ZIP_ABOVE + 1)
    z = C.zip_page(str(page), str(tmp_path / "Crane web 3D.zip"))
    with zipfile.ZipFile(z) as zf:
        assert zf.namelist() == ["Crane web 3D.html"]
        assert zf.read("Crane web 3D.html") == page.read_bytes()
    assert os.path.getsize(z) < page.stat().st_size
    assert "send \"Crane web 3D.zip\"" in C.page_words(str(page), z, 150_000_000)
    assert "One file to send" in C.page_words(str(page))


# ---------------------------------------------------------------------------------------------------------------------
# in Blender

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, render, web3d, web3d_film  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def fresh(path, folder=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    assert bpy.ops.fresing.import_step(filepath=path, quality="draft") == {"FINISHED"}
    sc = bpy.context.scene
    if folder is not None:                                  # a saved project: its outputs' standard place
        sc.fresing.out_folder = ""
        bpy.ops.wm.save_as_mainfile(filepath=str(folder / "Mill ä.blend"))
    return bpy.context.scene


def test_finished_pictures_go_to_the_customer_folder_working_files_to_renders(tmp_path):
    sc = fresh(MILL, tmp_path)
    fin = tmp_path / "Mill ä – for the customer"
    assert render.finished_dir(sc) == str(fin)
    assert render.default_output_dir(sc) == str(tmp_path / "Renders")
    s = sc.fresing
    assert os.path.dirname(render.output_path(sc, s, finished=True)) == str(fin)
    assert os.path.dirname(render.output_path(sc, s)) == str(tmp_path / "Renders")
    assert render.dir_for(sc, "STILL", "draft") == str(tmp_path / "Renders")
    assert render.dir_for(sc, "TEST", "final") == str(tmp_path / "Renders")
    assert render.saved_note(str(fin / "a.png")) == "Saved to Mill ä – for the customer: a.png"
    from fresing_render.blender import queue
    s.queue.add().kind = "STILL"
    row = queue._job_dict(sc, s.queue[0])
    assert row["finished_dir"] == str(fin) and row["out_dir"] == str(tmp_path / "Renders")
    s.out_folder = str(tmp_path / "own")                    # an own folder: everything there, as before
    assert render.finished_dir(sc) == str(tmp_path / "own")


def test_an_unsaved_project_keeps_todays_folder():
    sc = fresh(MILL)
    assert render.finished_dir(sc) == render.default_output_dir(sc)
    assert web3d.default_page_path(sc).startswith(render.default_output_dir(sc))


def test_the_page_goes_to_the_customer_folder_as_one_file(tmp_path, monkeypatch):
    sc = fresh(MILL, tmp_path)
    sc.fresing.web3d.texture_size = "512"
    sc.fresing.web3d.light = "LIVE"    # task 0742: not about light – as before
    page = web3d.default_page_path(sc)
    assert os.path.dirname(page) == str(tmp_path / "Mill ä – for the customer") and page.endswith(" web 3D.html")
    assert web3d.start_path(sc) == page
    assert bpy.ops.fresing.web3d_export(filepath=page) == {"FINISHED"}
    w = web3d.settings(sc)
    assert w.last_html == page and os.path.isfile(page)
    assert os.path.dirname(w.last_path) == str(tmp_path / "Renders")          # the .glb: a working file
    assert os.listdir(os.path.dirname(page)) == [os.path.basename(page)]       # one file for the customer
    assert web3d.send_file(w) == page
    assert "for the customer" in sc.fresing.last_message
    from fresing_render.core import web3d_env as env
    assert env.page_glb(open(page, encoding="utf-8").read()) == open(w.last_path, "rb").read()  # the model inside
    # above the limit: the page packed as a .zip beside it – send that one
    monkeypatch.setattr(C, "ZIP_ABOVE", 1000)
    assert bpy.ops.fresing.web3d_export(filepath=page) == {"FINISHED"}
    z = os.path.splitext(page)[0] + ".zip"
    assert os.path.isfile(z) and web3d.send_file(w) == z and sc.fresing.last_message.startswith(
        "Web 3D model saved to Mill ä – for the customer: " + os.path.basename(z))
    with zipfile.ZipFile(z) as zf:
        assert zf.read(os.path.basename(page)) == open(page, "rb").read()
    monkeypatch.setattr(C, "ZIP_ABOVE", 100 * 1000 * 1000)
    assert bpy.ops.fresing.web3d_export(filepath=page) == {"FINISHED"}
    assert not os.path.exists(z), "a smaller page takes its old zip away (it would be sent instead)"


def test_a_glb_path_keeps_both_side_by_side(tmp_path):
    sc = fresh(MILL)
    sc.fresing.web3d.texture_size = "512"
    sc.fresing.web3d.light = "LIVE"    # task 0742: not about light – as before
    out = tmp_path / "m.glb"
    assert bpy.ops.fresing.web3d_export(filepath=str(out)) == {"FINISHED"}
    assert out.is_file() and (tmp_path / "m.html").is_file()


def test_animation_ticks_itself_when_the_camera_moves_and_an_untick_is_kept(tmp_path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path)
    assert bpy.ops.fresing.import_step(filepath=CRANE_A, quality="draft") == {"FINISHED"}
    w = web3d.settings(sc)
    assert not web3d.include_animation(sc) and not w.animation_shown          # nothing built
    web3d_film.set_up_test(sc, extras=False)
    assert web3d_film.camera(sc) is not None
    assert web3d.include_animation(sc) and w.animation_shown and not w.animation   # ticked by itself
    w.animation_shown = False                                                  # the user unticks it
    assert w.animation_unticked and not web3d.include_animation(sc)
    animation.clear_keys(sc)
    web3d_film.set_up_test(sc, extras=False)                                   # built again: the untick stays
    assert not web3d.include_animation(sc)
    w.animation_shown = True
    assert w.animation and not w.animation_unticked and web3d.include_animation(sc)


def test_render_this_view_window_names_the_folder_really_used(tmp_path):
    """Task 0717 (0665 row 16): the window said "Saved in …/Renders" while a Final picture went to the customer folder."""
    from fresing_render.blender import render_view_settings as rvs
    sc = fresh(MILL, tmp_path)
    fin, work = str(tmp_path / "Mill ä – for the customer"), str(tmp_path / "Renders")
    for quality, folder in (("final", fin), ("best", fin), ("draft", work)):
        choice = {"quality": quality, "folder": ""}
        assert rvs.folder_of(sc, choice) == folder
        assert os.path.dirname(rvs.output_path(sc, choice)) == folder          # the line and the file agree
    sc.fresing.quality = "draft"                                                # the window's choice, not the project's
    assert os.path.dirname(rvs.output_path(sc, {"quality": "final", "folder": ""})) == fin
    own = str(tmp_path / "typed")
    assert rvs.folder_of(sc, {"quality": "final", "folder": own}) == own
    assert os.path.dirname(rvs.output_path(sc, {"quality": "final", "folder": own})) == own


def test_a_picture_size_below_540p():
    """Task 0717 (0665 row 14): the smallest size was 540p; Tiny (270p) is 480 × 270 and the enum keeps its numbers."""
    from fresing_render.core import presets
    assert (presets.compute("presentation", "tiny").width, presets.compute("presentation", "tiny").height) == (480, 270)
    assert list(presets.RESOLUTIONS)[:5] == ["preview", "hd", "qhd", "4k", "8k"] and list(presets.RESOLUTIONS)[-1] == "tiny"
    sc = fresh(MILL)
    sc.fresing.out_resolution = "tiny"
    assert render.picture_size(sc.fresing).height == 270
    assert render.saved_size(sc.fresing, "draft") == (240, 135)


@pytest.mark.parametrize("limit", [0, 100_000_000])
def test_unrelated_zip(tmp_path, monkeypatch, limit):
    sc = fresh(MILL, tmp_path)
    sc.fresing.web3d.light = "LIVE"
    sc.fresing.web3d.texture_size = "512"
    page = tmp_path / "demo.html"
    archive = page.with_suffix(".zip")
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr("other.txt", "keep")
    before = archive.read_bytes()
    monkeypatch.setattr(C, "ZIP_ABOVE", limit)
    assert bpy.ops.fresing.web3d_export(filepath=str(page)) == {"FINISHED"}
    assert archive.exists() and archive.read_bytes() == before
    assert web3d.send_file(web3d.settings(sc)) == str(page)
    assert "demo.zip" in sc.fresing.last_message


def test_zip_needs_both_our_mark_and_the_exact_page(tmp_path):
    page = tmp_path / "demo.html"
    page.write_bytes(b"first")
    z = page.with_suffix(".zip")
    with zipfile.ZipFile(z, "w") as archive:
        archive.write(page, page.name)
    assert not C.page_archive(page, z)
    assert not C.zip_page(page, z)
    assert not C.page_archive(page, z)
    z = tmp_path / "marked.zip"
    C.zip_page(page, z)
    assert C.page_archive(page, z)
    page.write_bytes(b"other")
    assert not C.page_archive(page, z)
    z.write_bytes(b"broken")
    assert not C.page_archive(page, z)
