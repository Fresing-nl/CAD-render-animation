"""Task 0574: the render kit's "Pitch + site - Tue 8 Dec" – one ticked row that makes every picture and clip the web
page shows (site/media/media.json), the sea whole in every project, and copies at 2560 x 1440 for the pitch laptop
(output/pitch); the old "Redo 21 Nov" row is gone (all of it is in the new row)."""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KIT = os.path.join(ROOT, "site", "render_kit")
CLIP = {"turntable": "turntable", "product": "product", "animation": "loop"}       # render_clip's kinds


def _kit():
    spec = importlib.util.spec_from_file_location("kit_0574", os.path.join(KIT, "make_site_pictures.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _ini(tmp_path, text):
    p = tmp_path / "m.ini"
    p.write_text(text, encoding="utf-8")
    return str(p)


def _files_of(kit, chosen) -> set[str]:
    """The send/ files a run of ``chosen`` makes: each still's JPG, each clip's MP4."""
    out = set()
    for m in chosen:
        out |= {kit.still_name(m, i) + ".jpg" for i in range(len(m["views"]))}
        if m["video"] != "none":
            out.add(f"{m['id']}_{CLIP[m['video']]}.mp4")
    return out


def test_pitch_row_makes_every_page_picture_and_clip():
    kit = _kit()
    general, models = kit.read_settings(os.path.join(KIT, "models.ini"))
    (row,) = general["runs"]                     # "Redo 21 Nov" is gone: its three are all in this row
    assert row["id"] == "Pitch 8 Dec" and row["ticked"] and row["title"] == "Pitch + site - Tue 8 Dec"
    assert len(row["title"]) <= 40               # the start window's list (its layout check)
    assert row["pitch"] == (2560, 1440)
    chosen, unknown = kit.pick(models, general)  # what the window ticks and the console route makes
    assert not unknown
    media = json.load(open(os.path.join(ROOT, "site", "media", "media.json"), encoding="utf-8"))
    page = {p["file"] for p in media["pictures"]} | {media["feature"]["file"]}
    assert _files_of(kit, chosen) == page        # every picture and clip of the page, nothing else
    assert all(m["pitch"] == (2560, 1440) for m in chosen)
    by = {m["id"]: m for m in chosen}
    assert by["iea15_offshore"]["views"] == ["WORK BOAT", "WHOLE TURBINE"] and by["iea15_offshore"]["video"] == "animation"
    assert by["thor_side"]["camera"]["at"] == [0.98078, -1.65913, 0.59383]       # the stored camera kept
    assert "iea15_onshore" not in by


def test_pitch_estimate_and_plain_problems(tmp_path):
    kit = _kit()
    (tmp_path / "models").mkdir()
    (tmp_path / "models" / "a.step").write_bytes(b"x" * 1_000_000)
    base = "[a]\nfile = a.step\ncredit = c\nviews = LOW, HIGH\nvideo = turntable\n"
    general, models = kit.read_settings(_ini(tmp_path, "[P]\njobs = a\npitch = 2560 x 1440\nticked = yes\n" + base))
    (m,) = kit.pick(models, general)[0]
    plain = kit.estimate_parts(models[0], general, str(tmp_path / "models"))
    big = kit.estimate_parts(m, general, str(tmp_path / "models"))
    assert big["still"] == pytest.approx(plain["still"] * (2560 * 1440) / (2400 * 1350))
    assert big["video"] == pytest.approx(plain["video"])          # the clips keep their size
    for text, reason in (("2560", "type it like"), ("2000 x 1125", "at least as wide"), ("2560 x 1600", "shape"),
                         ("big", "type it like")):
        with pytest.raises(ValueError, match=reason):
            kit.read_settings(_ini(tmp_path, f"[P]\njobs = a\npitch = {text}\n" + base))
    general, models = kit.read_settings(_ini(tmp_path, "[P]\njobs = a\npitch = none\n" + base))
    assert general["runs"][0]["pitch"] is None and "pitch" not in kit.pick(models, general, ["P"])[0][0]


def test_a_continued_run_keeps_its_pitch(tmp_path):
    kit = _kit()
    general, models = kit.read_settings(_ini(tmp_path, "[P]\njobs = a: High\npitch = 2560 x 1440\nticked = yes\n"
                                                       "[a]\nfile = a.step\ncredit = c\nviews = LOW, HIGH\n"))
    chosen, _ = kit.pick(models, general)
    st = kit.kit_run.RunState.new(str(tmp_path / "out"), chosen, {})
    again = kit.resumed(models, kit.kit_run.RunState.load(str(tmp_path / "out")))
    assert [(m["views"], m["pitch"]) for m in again] == [(["HIGH"], (2560, 1440))]
    assert st.data["pitch"] == {"a": [2560, 1440]}


class _S:
    def __init__(self, **kw):
        self.__dict__.update(kw)


def test_no_project_of_the_kit_has_a_sea_cutaway():
    """Owner 7 Dec: no water cut out round the wind turbine. No sheet asks for a cut-away, and the kit switches it off
    itself in every project it makes (whatever the sheet or an app's default says)."""
    kit = _kit()
    for f in sorted(os.listdir(os.path.join(KIT, "projects"))):
        sheet = json.load(open(os.path.join(KIT, "projects", f), encoding="utf-8"))
        assert "cutaway" not in (sheet.get("scene") or {}), f
    src = open(os.path.join(KIT, "make_site_pictures.py"), encoding="utf-8").read()
    assert "    whole_sea(scene, log)\n" in src                    # in do_model, right after the look and surroundings
    scene = _S(fresing=_S(sea_cutaway=True, sea_cut_ground=True))
    said = []
    assert kit.whole_sea(scene, said.append) == ["sea_cutaway", "sea_cut_ground"]
    assert not scene.fresing.sea_cutaway and not scene.fresing.sea_cut_ground and "the sea whole" in said[0]
    assert kit.whole_sea(scene) == []


def test_pitch_copies_small(tmp_path):
    """Through the kit (small, processor): a pitch row's still is rendered at the pitch shape's larger size, the page's
    copy keeps the page's width, the pitch copy lands in output/pitch as <name>_2560.jpg; the zip has no pitch file."""
    pytest.importorskip("bpy")
    pytest.importorskip("OCP")
    models = tmp_path / "models"
    models.mkdir()
    os.symlink(os.path.join(ROOT, "tests", "data", "test_machine.step"), models / "m.step")
    ini = _ini(tmp_path, "[P]\njobs = mach\npitch = 2560 x 1440\nticked = yes\n"
                         "[mach]\nfile = m.step\ncredit = Mach credit\nviews = LOW\n")
    out = tmp_path / "output"
    res = subprocess.run([sys.executable, os.path.join(KIT, "make_site_pictures.py"), str(models), str(out), ini,
                          "--small"], capture_output=True, text=True, timeout=900)
    log = (out / "log.txt").read_text(encoding="utf-8") if (out / "log.txt").exists() else ""
    assert res.returncode == 0, log[-3000:] + res.stderr[-2000:]

    def size(path):
        head = open(path, "rb").read()
        if head[:4] == b"\x89PNG":
            return [int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big")]
        i = 2                                    # JPEG: walk the segments to the frame header
        while i < len(head):
            mark, n = head[i + 1], int.from_bytes(head[i + 2:i + 4], "big")
            if mark in (0xC0, 0xC1, 0xC2):
                return [int.from_bytes(head[i + 7:i + 9], "big"), int.from_bytes(head[i + 5:i + 7], "big")]
            i += 2 + n
        raise AssertionError(path)

    assert size(out / "full" / "mach_low.png") == [256, 144]      # small: 480 x 2560 / 2400 = 512 wide, Draft 50 %
    assert size(out / "send" / "mach_low.jpg") == [240, 135]      # the page's copy as without a pitch row
    assert sorted(os.listdir(out / "pitch")) == ["mach_low_2560.jpg"]
    assert size(out / "pitch" / "mach_low_2560.jpg") == [256, 144]
    import zipfile
    (z,) = [f for f in os.listdir(out) if f.startswith("site_pictures_") and f.endswith(".zip")]
    assert sorted(zipfile.ZipFile(out / z).namelist()) == ["log.txt", "mach_low.jpg", "site_pictures.json"]


def test_setting_the_size_leaves_the_cameras_where_they_are(tmp_path):
    """The app moves the active camera back when a new picture shape leaves the model outside it (task 0452); the kit
    sets width then height (a tall picture for a moment) and the turbine's "Whole turbine" camera went from 40 m above
    the sea to under it. ``set_size`` keeps every camera where it was; setting the size by hand moves it (the fault)."""
    pytest.importorskip("bpy")
    pytest.importorskip("OCP")
    probe = tmp_path / "probe.py"
    probe.write_text(
        "import sys, runpy, json\n"
        "sys.argv = ['x']\n"
        "kit = runpy.run_path(" + repr(os.path.join(KIT, "make_site_pictures.py")) + ", run_name='kit')\n"
        "import bpy, importlib\n"
        "pkg = kit['load_app']()\n"
        "scene = kit['fresh_import'](pkg, " + repr(os.path.join(ROOT, "tests", "data", "test_machine.step"))
        + ", 'draft', 'Z', " + repr(str(tmp_path)) + ")\n"
        "cams = importlib.import_module(pkg.__name__ + '.blender.cameras')\n"
        "out = {}\n"
        "for way in ('kit', 'by hand'):\n"
        "    kit['set_size'](pkg, scene, (1920, 1080))\n"
        "    cam = cams.add_camera(scene, 'ISO', lens=50.0, name='Cam ' + way, margin=1.0)\n"
        "    scene.camera = cam\n"
        "    bpy.context.view_layer.update()\n"
        "    before = list(cam.matrix_world.translation)\n"
        "    if way == 'kit':\n"
        "        back = kit['set_size'](pkg, scene, (480, 270))\n"
        "    else:\n"
        "        scene.fresing.out_custom_w = 480\n"
        "        scene.fresing.out_custom_h = 270\n"
        "        back = []\n"
        "    bpy.context.view_layer.update()\n"
        "    out[way] = {'before': before, 'after': list(cam.matrix_world.translation), 'back': back}\n"
        "json.dump(out, open(" + repr(str(tmp_path / "probe.json")) + ", 'w'))\n", encoding="utf-8")
    res = subprocess.run([sys.executable, str(probe)], capture_output=True, text=True, timeout=600)
    assert (tmp_path / "probe.json").exists(), res.stdout[-2000:] + res.stderr[-3000:]
    p = json.loads((tmp_path / "probe.json").read_text())
    assert p["kit"]["after"] == pytest.approx(p["kit"]["before"], abs=1e-6)
    assert max(abs(a - b) for a, b in zip(p["by hand"]["after"], p["by hand"]["before"])) > 1e-3   # the app's refit
