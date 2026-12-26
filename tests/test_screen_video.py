"""Task 0579b3: the video's file of a screen in real Blender (bpy as a module) – the refusals, a video kept beside the
project (copied along by Save As / Save Copy, found again when the project moves, a full path in the app's own
copies), the travel check's "videos", the lighter copy (every frame exact, Cancel) and the 3D page's still (the
frame code read back from the .glb's picture)."""

import os
import shutil
import sys
import time

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
from make_test_video import read_code  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import build, ops_import, ops_screen_video as sv, screens, travel_check  # noqa: E402
from fresing_render.core import screens as core  # noqa: E402
from fresing_render.core import travel_check as travel_core  # noqa: E402
from fresing_render.core import web3d as web_core  # noqa: E402

DECALS_A = os.path.join(HERE, "data", "test_decals_a.step")
VIDEO = os.path.join(ROOT, "tests", "data", "hmi_720p25.mp4")     # 300 frames, 25 fps, 1280 x 720, a frame code
STANDBY = os.path.join(ROOT, "tests", "data", "screen_standby.png")
BLENDER = os.path.expanduser("~/blender-5.2.3/blender-5.2.3-linux-x64/blender")
TOP = 5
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
    print("\n0579b3 times:", {k: round(v, 2) for k, v in TIMES.items()}, "s")


def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    assert bpy.ops.fresing.import_step(filepath=DECALS_A, quality="draft") == {"FINISHED"}
    return bpy.context.scene


def panel(sc):
    return next(o for o in build.iter_parts(sc) if o[build.PROP_NAME] == "PANEL")


def screen(sc, **kw):
    return screens.add(panel(sc), TOP, (0.2, 0.15, 0.01), (0, 0, 1), **kw)


def item_of(key):
    return screens.find(key)[1]


def saved(sc, tmp_path, name="Mill ä.blend"):
    folder = tmp_path / "project"
    folder.mkdir(exist_ok=True)
    blend = str(folder / name)
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    return blend


def beside_screen(sc, tmp_path, monkeypatch):
    """A saved project with a screen whose video is "above 100 MB" (the limit lowered for the test) kept beside it."""
    monkeypatch.setattr(screens, "INSIDE_MAX", 1000)
    it = screen(sc)
    key = it.key
    blend = saved(sc, tmp_path)
    assert sv.use_file(item_of(key), VIDEO) == "beside"            # too large: nothing done yet – the question
    assert item_of(key).video is None and not item_of(key).video_beside
    assert bpy.ops.fresing.screen_beside(key=key, filepath=VIDEO) == {"FINISHED"}
    return key, blend


# ================================================================================================ the refusals
def test_a_file_blender_cannot_read_is_refused_and_nothing_changes(tmp_path):
    sc = fresh()
    it = screen(sc)
    key = it.key
    bad = tmp_path / "broken.mp4"
    bad.write_bytes(b"not a video at all" * 100)
    want = ("Fresing Render cannot read this video (broken.mp4). Save it as MP4 (H.264) – most screen recorders and "
            "phones do.")
    assert sv.read_problem(str(bad)) == want
    with pytest.raises(ValueError, match="cannot read this video"):
        sv.use_file(item_of(key), str(bad))
    assert bpy.ops.fresing.screen_video(key=key, filepath=str(bad)) == {"CANCELLED"}
    assert sv.read_problem(str(tmp_path / "gone.mp4")) == "There is no file gone.mp4"
    it = item_of(key)
    assert it.video is None and it.movie is None and not it.video_beside
    assert not any(screens.CARRIER_TAG in im for im in bpy.data.images)
    assert bpy.ops.fresing.screen_video(key="no such screen", filepath=VIDEO) == {"CANCELLED"}


def test_a_video_up_to_100_mb_goes_inside_and_a_picture_is_the_still(tmp_path):
    sc = fresh()
    key = screen(sc).key
    assert bpy.ops.fresing.screen_video(key=key, filepath=VIDEO) == {"FINISHED"}
    it = item_of(key)
    assert it.video.packed_file.size == os.path.getsize(VIDEO) and not it.video_beside
    assert screens.movie_info(it) == (25.0, 300, 1280, 720) and not sv.needs_lighter(it)
    # a picture: the screen's still picture, the video stays
    assert bpy.ops.fresing.screen_video(key=key, filepath=STANDBY) == {"FINISHED"}
    it = item_of(key)
    assert it.picture is not None and it.picture.packed_file is not None and it.video is not None
    assert it.start == "VIDEO"
    # a screen without a video shows the picture at once
    k2 = screens.add(panel(sc), TOP, (0.1, 0.1, 0.01), (0, 0, 1), only_copy=True).key
    assert sv.use_file(item_of(k2), STANDBY) == "picture" and item_of(k2).start == "PICTURE"


def test_above_100_mb_an_unsaved_project_is_asked_to_save_first(tmp_path, monkeypatch):
    sc = fresh()
    monkeypatch.setattr(screens, "INSIDE_MAX", 1000)
    key = screen(sc).key
    assert bpy.ops.fresing.screen_video(key=key, filepath=VIDEO) == {"CANCELLED"}
    with pytest.raises(ValueError, match="Save the project first"):
        sv.keep_beside(item_of(key), VIDEO)
    assert item_of(key).video is None and not item_of(key).video_beside


# ================================================================================================ beside the project
def test_beside_the_project_plays_and_travels_with_save_as_and_save_copy(tmp_path, monkeypatch):
    sc = fresh()
    key, blend = beside_screen(sc, tmp_path, monkeypatch)
    it = item_of(key)
    folder = os.path.join(os.path.dirname(blend), "Mill ä screens")
    assert it.video is None and it.video_beside == "//Mill ä screens/hmi_720p25.mp4"
    assert os.path.getsize(os.path.join(folder, "hmi_720p25.mp4")) == os.path.getsize(VIDEO)
    assert screens.movie_info(it) == (25.0, 300, 1280, 720)
    assert screens.video_path(it) == os.path.join(folder, "hmi_720p25.mp4")
    assert not any(screens.CARRIER_TAG in im for im in bpy.data.images)       # nothing carried inside
    # the same file picked again is not copied twice
    assert sv.keep_beside(it, VIDEO) == os.path.join(folder, "hmi_720p25.mp4")
    assert os.listdir(folder) == ["hmi_720p25.mp4"]
    bpy.ops.wm.save_mainfile()
    # Save As into another folder under another name: the video goes along, the project points there
    other = tmp_path / "elsewhere"
    other.mkdir()
    blend2 = str(other / "Second.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend2)
    it = item_of(key)
    assert it.video_beside == "//Second screens/hmi_720p25.mp4"
    assert os.path.isfile(str(other / "Second screens" / "hmi_720p25.mp4"))
    assert os.path.normcase(bpy.path.abspath(it.movie.filepath)) == os.path.normcase(
        str(other / "Second screens" / "hmi_720p25.mp4"))
    # Save Copy (the app's own, with the travel check): the copy's folder; the open project keeps its own paths
    third = tmp_path / "to client"
    third.mkdir()
    copy = str(third / "For client.blend")
    assert bpy.ops.fresing.save_copy(filepath=copy, travel="anyway") == {"FINISHED"}
    assert item_of(key).video_beside == "//Second screens/hmi_720p25.mp4" and bpy.data.filepath == blend2
    assert os.path.isfile(str(third / "For client screens" / "hmi_720p25.mp4"))
    # the copy opened on "another PC": the originals gone – it plays from its own folder
    shutil.rmtree(str(other / "Second screens"))
    shutil.rmtree(os.path.dirname(blend))
    bpy.ops.wm.open_mainfile(filepath=copy)
    it = item_of(key)
    assert it.video_beside == "//For client screens/hmi_720p25.mp4"
    want = str(third / "For client screens" / "hmi_720p25.mp4")
    assert os.path.normcase(bpy.path.abspath(it.movie.filepath)) == os.path.normcase(want)
    assert screens.video_path(it) == want and not sv.missing()


def test_a_project_moved_with_its_folder_finds_its_video_again(tmp_path, monkeypatch):
    sc = fresh()
    key, blend = beside_screen(sc, tmp_path, monkeypatch)
    bpy.ops.wm.save_mainfile()
    moved = tmp_path / "moved"
    moved.mkdir()
    shutil.copy(blend, str(moved / "Renamed.blend"))                        # renamed by hand in Explorer …
    shutil.copytree(os.path.dirname(blend) + "/Mill ä screens", str(moved / "Renamed screens"))
    shutil.rmtree(os.path.dirname(blend))
    bpy.ops.wm.open_mainfile(filepath=str(moved / "Renamed.blend"))
    it = item_of(key)
    want = str(moved / "Renamed screens" / "hmi_720p25.mp4")                # … its folder renamed along
    assert it.video_beside == "//Renamed screens/hmi_720p25.mp4"
    assert os.path.normcase(bpy.path.abspath(it.movie.filepath)) == os.path.normcase(want)


def test_the_apps_own_copies_keep_a_full_path_and_copy_nothing(tmp_path, monkeypatch):
    sc = fresh()
    key, blend = beside_screen(sc, tmp_path, monkeypatch)
    full = os.path.join(os.path.dirname(blend), "Mill ä screens", "hmi_720p25.mp4")
    q = tmp_path / "out" / "_queue" / "2026-12-12_101010_abcdef"
    q.mkdir(parents=True)
    from fresing_render.blender import queue
    queue.save_copy(sc, str(q / "job.blend"))                               # the render queue's copy
    assert not any(n.endswith("screens") for n in os.listdir(str(q)))
    assert item_of(key).video_beside == "//Mill ä screens/hmi_720p25.mp4"    # the open project unchanged
    from fresing_render.blender import backups
    bk = tmp_path / "backups"
    bk.mkdir()
    backups.write_copy(str(bk / "Mill ä 1.blend"))                           # a backup
    assert os.listdir(str(bk)) == ["Mill ä 1.blend"]
    for path in (str(q / "job.blend"), str(bk / "Mill ä 1.blend")):
        bpy.ops.wm.open_mainfile(filepath=path)
        it = item_of(key)
        assert it.video_beside == full and screens.video_path(it) == full
        bpy.ops.wm.open_mainfile(filepath=blend)


# ================================================================================================ the travel check
def test_the_travel_check_names_a_missing_video_with_what_to_do(tmp_path, monkeypatch):
    sc = fresh()
    key, blend = beside_screen(sc, tmp_path, monkeypatch)
    rows = travel_check.check(sc, "project").info
    assert [r.item.kind for r in rows] == ["video"]
    assert "send the folder \"Mill ä screens\" along with the copy" in travel_core.row_text(rows[0])
    assert not travel_check.check(sc, "page").info and not travel_check.check(sc, "page").asks
    os.remove(os.path.join(os.path.dirname(blend), "Mill ä screens", "hmi_720p25.mp4"))
    assert [it.key for _p, it in sv.missing(sc)] == [key]
    for target in ("project", "page"):
        res = travel_check.check(sc, target)
        assert not res.asks                                                  # never a licence question
        text = travel_core.row_text(res.info[0])
        assert text == ("Screen (video) – its video hmi_720p25.mp4 is kept beside the project and is missing – put "
                        "it back in the folder \"Mill ä screens\" next to the project, or pick it again (Add video…)")
        assert text.split(" – ", 1)[1] in travel_check.summary(res)          # the export's message says it
    assert sv.resolve(item_of(key)) == ""
    # a Save Copy of a project whose video is missing still saves, and says so
    copy = str(tmp_path / "copy.blend")
    assert bpy.ops.fresing.save_copy(filepath=copy, travel="anyway") == {"FINISHED"}


def test_a_video_kept_inside_is_never_listed():
    sc = fresh()
    screen(sc, video=VIDEO)
    assert not travel_check.check(sc, "project").info and not sv.travel_items(sc, "project")


# ================================================================================================ the lighter copy
def test_the_lighter_copy_replaces_the_video_with_every_frame_exact(tmp_path, monkeypatch):
    sc = fresh()
    key = screen(sc, video=VIDEO).key
    blend = saved(sc, tmp_path)
    old = item_of(key).video.name
    assert bpy.ops.fresing.screen_lighter(key=key) == {"CANCELLED"}           # 1280 px: already light enough
    monkeypatch.setattr(core, "LIGHTER_ABOVE_PX", 1000)                       # the test video counts as "large"
    assert sv.needs_lighter(item_of(key)) and sv.lighter_width(1280, 720) == 1000
    assert sv.lighter_width(720, 1280) == 562                                 # portrait: its long side 1000
    t = time.perf_counter()
    assert bpy.ops.fresing.screen_lighter(key=key) == {"FINISHED"}            # here at once (no window)
    TIMES["lighter copy 300 frames 720p -> 1000 (here)"] = time.perf_counter() - t
    it = item_of(key)
    assert screens.movie_info(it) == (25.0, 300, 1000, 562)
    assert it.video is not None and it.video.name != old and it.video.packed_file is not None
    assert old not in bpy.data.images                                    # the old carrier went (unused)
    assert not os.path.exists(os.path.join(os.path.dirname(blend), "Mill ä screens"))   # inside: nothing beside
    path = screens.video_path(it)
    assert [read_code(screens.frame_pixels(path, f)[:, :, :3]) for f in (0, 1, 149, 299)] == [0, 1, 149, 299]


FAKE_BLENDER = """#!{python}
import shutil, sys, time
a = sys.argv[sys.argv.index("--") + 1:]
for f in range(1, 301):
    print("render | Video append frame", f, flush=True)
    time.sleep(0.005)
shutil.copyfile(a[2], a[3])
print("FR-LIGHTER-DONE", flush=True)
"""


def test_the_lighter_copy_in_a_blender_of_its_own_reports_progress_and_cancels(tmp_path):
    """The real Blender program where there is one (the web machine); on GitHub's pytest machines a stand-in program
    that prints Blender's lines (the progress and Cancel plumbing; the copy's frames are checked above)."""
    exe = BLENDER
    real = os.path.isfile(exe)
    if not real:
        exe = str(tmp_path / "blender")
        with open(exe, "w") as f:
            f.write(FAKE_BLENDER.replace("{python}", sys.executable))
        os.chmod(exe, 0o755)
    out = str(tmp_path / "copy ä.mp4")
    t = time.perf_counter()
    job = sv.LighterJob(VIDEO, out, 640, 300, exe=exe)
    seen = []
    while True:
        share, done = job.poll()
        seen.append(share)
        if done:
            break
        time.sleep(0.05)
    if real:
        TIMES["lighter copy 300 frames 720p -> 640 (own Blender)"] = time.perf_counter() - t
    assert not job.error and job.done == 300 and seen[-1] == 1.0
    assert all(0.0 <= s <= 0.99 for s in seen[:-1])
    if real:
        assert screens.video_info(out) == (25.0, 300, 640, 360)
        assert [read_code(screens.frame_pixels(out, f)[:, :, :3]) for f in (0, 150, 299)] == [0, 150, 299]
    # Cancel: the helper stops, no half-written file is left
    out2 = str(tmp_path / "cancelled.mp4")
    job = sv.LighterJob(VIDEO, out2, 640, 300, exe=exe)
    time.sleep(0.5)
    job.cancel()
    assert job.proc.poll() is not None and not os.path.exists(out2)
    # a helper that fails says so
    bad = sv.LighterJob(str(tmp_path / "none.mp4"), str(tmp_path / "x.mp4"), 640, 300, exe=exe)
    while not bad.poll()[1]:
        time.sleep(0.05)
    assert bad.error.startswith("the copy could not be made")


# ================================================================================================ the 3D page's still
def _decal_picture(doc, binary, node_name):
    node = next(n for n in doc["nodes"] if n.get("name") == node_name)
    mesh = node["mesh"] if "mesh" in node else next(doc["nodes"][c]["mesh"] for c in node["children"]
                                                    if "mesh" in doc["nodes"][c])
    prim = doc["meshes"][mesh]["primitives"][0]
    mat = doc["materials"][prim["material"]]
    img = doc["images"][web_core.texture_image(doc, mat["pbrMetallicRoughness"]["baseColorTexture"]["index"])]
    view = doc["bufferViews"][img["bufferView"]]
    return binary[view["byteOffset"]:view["byteOffset"] + view["byteLength"]], img.get("mimeType", "")


def _pixels(raw, tmp, mime):
    path = os.path.join(tmp, "still" + (".png" if "png" in mime else ".webp" if "webp" in mime else ".jpg"))
    with open(path, "wb") as f:
        f.write(raw)
    im = bpy.data.images.load(path, check_existing=False)
    w, h = im.size
    a = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(a)
    bpy.data.images.remove(im)
    return a.reshape(h, w, 4)[::-1, :, :3]


@pytest.mark.parametrize("glass", ["MATT", "RUGGED"])
def test_the_3d_page_shows_the_still_of_the_first_frame(tmp_path, glass):
    from fresing_render.blender import web3d
    sc = fresh()
    sc.frame_start, sc.frame_end = 1, 50
    it = screen(sc, video=VIDEO)
    key = it.key
    it.start_at = 2.0                                                         # the first frame shows video frame 50
    it.glass = glass
    want = screens.shows(sc, it, 1).video_frame
    assert want == 50
    (ob,) = [o for o in bpy.data.objects if screens.is_screen(o)]
    before = (ob.data.name, [s.link for s in ob.material_slots], [s.material for s in ob.material_slots],
              item_of(key).movie.name, len(bpy.data.materials), len(bpy.data.images), len(bpy.data.meshes))
    t = time.perf_counter()
    out = web3d.export(sc, str(tmp_path / "s.glb"), size=512, page=False, light="LIVE")
    TIMES[f"web export with a screen ({glass})"] = time.perf_counter() - t
    assert out["decals"] == 1
    data = open(out["path"], "rb").read()
    assert web_core.problems(data) == []
    doc, binary = web_core.read_glb(data)
    raw, mime = _decal_picture(doc, binary, "Decal " + str(out["parts"] + 1))
    px = _pixels(raw, str(tmp_path), mime)
    assert px.shape[1] >= 256 and read_code(px) == want
    after = (ob.data.name, [s.link for s in ob.material_slots], [s.material for s in ob.material_slots],
             item_of(key).movie.name, len(bpy.data.materials), len(bpy.data.images), len(bpy.data.meshes))
    assert after == before                                                    # put back; nothing left behind
    assert not any(sv.STILL_NAME in idb.name for coll in (bpy.data.materials, bpy.data.images, bpy.data.meshes)
                   for idb in coll)


def test_a_screen_off_at_the_first_frame_is_dark_glass_on_the_page(tmp_path):
    from fresing_render.blender import web3d
    sc = fresh()
    it = screen(sc, video=VIDEO)
    it.start = "OFF"
    assert sv.still_pixels(sc, it) is None
    st = sv.web_begin(sc)
    try:
        (ob,) = [o for o in bpy.data.objects if screens.is_screen(o)]
        mat = ob.material_slots[0].material
        assert mat.name.startswith(sv.STILL_NAME)
        b = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        assert not b.inputs["Base Color"].is_linked and max(b.inputs["Base Color"].default_value[:3]) < 0.01
    finally:
        sv.web_end(st)
    assert ob.material_slots[0].link == "DATA"
    out = web3d.export(sc, str(tmp_path / "o.glb"), size=256, page=False, light="LIVE")
    assert out["decals"] == 1
