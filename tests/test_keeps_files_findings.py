"""Task 0960: what the night review of 0943 found (tasks/0959/d/REVIEW-2nd.md, 1 - 7 and the link), each repeated for every path
it was found on: the uninstaller, the installer (repair, extension, layout, a new assets pack) and the app's own swap of the
assets pack at its start (core/assets_install.py). Five of them run in Windows PowerShell 5.1 too: tools/ci_windows_install.ps1
(Check-KeepsFiles) names them."""
import hashlib
import json
import os
import shutil
import sys

import pytest
from test_installer_keeps_files import (BL, INSTALL, UNINSTALL, _aged, _hooked, _install, _list_text, _pack, _pack_script,
                                        _put, _repair_script, _run, _sums, ps, uninstall)

from fresing_render.core import assets_install as ai

SPLIT_FROM = "test_installer_keeps_files"
__all__ = ["uninstall"]
FA, NEW, OLD = "Fresing Assets", "Fresing Assets.new", "Fresing Assets.old"
links = pytest.mark.skipif(sys.platform == "win32", reason="links need a right of their own on Windows")


def _sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def _is_kept(text, *folders):
    """The file with this content is in one of the folders, whole."""
    return any(_sha(text) in _sums(f).values() for f in folders)


def _new_pack(inst, files, version="1.1.0", ready=True):
    """A pack as ``stage`` leaves it: checked, waiting for the next start."""
    _pack(inst / NEW, files, version)
    if ready:
        listed = json.loads((inst / NEW / "pack.json").read_text())["files"]
        (inst / NEW / ai.READY).write_text(json.dumps({"version": version, "sha256": "0" * 64, "files": listed}))


@pytest.fixture
def start(monkeypatch):
    """The app's swap at its start, on made-up packs of a few bytes (the pack's own checks are test_assets_install's)."""
    def bad(root, app="", *a, **k):
        listed = ai.listed_files(str(root)) or {}
        have = {k.lower(): v for k, v in _sums(root).items()}
        return "" if listed and all(have.get(k) == v.get("sha256") for k, v in listed.items()) else "damaged"
    monkeypatch.setattr(ai, "damage", bad)

    return lambda inst: ai.swap(str(inst), "0.2.300")


def _unread_once(monkeypatch, name, nth=1):
    """The ``nth`` look into the folder ``name`` fails, once."""
    real, seen = os.scandir, []

    def scandir(p="."):
        if os.path.basename(str(p)) == name:
            seen.append(p)
            if len(seen) == nth:
                raise PermissionError(13, "not readable now")
        return real(p)
    monkeypatch.setattr(os, "scandir", scandir)


# ---- 1: a folder that cannot be read for a moment, after a full disk left files in "Fresing Assets.old" -----------------

def _after_a_full_disk(inst):
    _pack(inst / FA, {"b.blend": "b 1.1.0"}, "1.1.0")
    _pack(inst / OLD, {"b.blend": "b 1.0.0"})
    _put(inst / OLD, {"Work/draft.blend": "the only copy"})


@pytest.mark.parametrize("nth", [1, 2, 3])
def test_1_the_app(tmp_path, start, monkeypatch, nth):
    _after_a_full_disk(tmp_path)
    with monkeypatch.context() as m:
        _unread_once(m, "Work", nth)
        res = start(tmp_path)
    assert _is_kept("the only copy", tmp_path)
    if nth == 1:
        assert OLD in res["line"] and (tmp_path / OLD / "b.blend").exists()         # kept whole, and named
    start(tmp_path)
    assert (tmp_path / FA / "Work" / "draft.blend").exists() and not (tmp_path / OLD).exists()


@ps
@pytest.mark.parametrize("n", ["1-1", "2-2", "3-3", "1-2"])
def test_1_the_installer(tmp_path, n):
    inst, script = tmp_path / "FresingRender", _pack_script(tmp_path)
    _after_a_full_disk(inst)
    said = _run(script, "-InstallDir", inst, env={"FR_HOOK": f"unread:{n}:/Work$"})
    assert _is_kept("the only copy", inst)
    if n[0] == "1":
        assert OLD in said and (inst / OLD / "b.blend").exists()                    # kept whole, and named
    _run(script, "-InstallDir", inst)
    assert (inst / FA / "Work" / "draft.blend").exists() and not (inst / OLD).exists()


@ps
@pytest.mark.parametrize("n", ["1-1", "2-2", "1-2", "1-9"])
def test_1_the_uninstaller(tmp_path, uninstall, n):
    inst = tmp_path / "FresingRender"
    _install(inst)
    _after_a_full_disk(inst)
    said = uninstall(inst, env={"FR_HOOK": f"unread:{n}:/Work$"}, code=1)
    assert _is_kept("the only copy", inst, uninstall.home) and "could not be read: it stays whole" in said
    assert (inst / "installed.txt").exists() and (inst / f"{BL}.files.txt").exists()
    uninstall(inst)
    assert _is_kept("the only copy", uninstall.home) and not inst.exists()


# ---- 2: the list of Blender's files is missing, or held by another program ----------------------------------------------

@ps
def test_2_the_uninstaller_again_after_a_stop(tmp_path, uninstall):
    inst = tmp_path / "FresingRender"
    _put(inst, {"installed.txt": "x", f"{BL}/Fresing Render.exe": "x", f"{BL}/blender.exe": "exe",
                f"{BL}/5.2/datafiles/assets/my.blend": "mine"})
    said = uninstall(inst)
    assert _is_kept("mine", inst) and "my.blend" in said


@ps
def test_2_the_uninstaller_with_the_list_held(tmp_path, uninstall):
    inst = tmp_path / "FresingRender"
    _install(inst)
    _put(inst, {f"{BL}/5.2/datafiles/assets/my.blend": "mine"})
    uninstall(inst, env={"FR_HOOK": r"lock:0:files\.txt$"})
    assert _is_kept("mine", inst) and (inst / BL / "blender.exe").exists()             # no list to go by: Blender's stay too


@ps
def test_2_the_repair_with_the_list_held(tmp_path):
    inst, script = tmp_path / "FresingRender", _repair_script(tmp_path)
    _install(inst)
    _put(inst, {f"{BL}/5.2/datafiles/assets/my.blend": "mine"})
    os.remove(inst / BL / "blender.exe")
    _run(script, "-InstallDir", inst, env={"FRESING_INSTALL_STOP_AFTER": "2"}, code=99)
    said = _run(script, "-InstallDir", inst, env={"FR_HOOK": r"lock:0:files\.txt$"})
    assert _is_kept("mine", inst) and f"{BL}.old" in said
    _run(script, "-InstallDir", inst)
    assert (inst / BL / "5.2/datafiles/assets/my.blend").exists() and not (inst / f"{BL}.old").exists()


# ---- 3: "_unpack" holds the only settings and cannot be read --------------------------------------------------------------

@ps
@pytest.mark.parametrize("where", ["/_unpack$", f"/_unpack/{BL}$", "/portable$"])
def test_3_the_repair(tmp_path, where):
    inst, script = tmp_path / "FresingRender", _repair_script(tmp_path)
    _put(inst, {f"_unpack/{BL}/portable/config/userpref.blend": "prefs", f"_unpack/{BL}/blender.exe": "exe"})
    said = _run(script, "-InstallDir", inst, env={"FR_HOOK": f"unread:1-1:{where}"}, code=1)
    assert "cannot be read" in said and _is_kept("prefs", inst)
    _run(script, "-InstallDir", inst)
    assert (inst / BL / "portable/config/userpref.blend").read_text() == "prefs"


# ---- 4: saved again after it was copied ---------------------------------------------------------------------------------

@ps
def test_4_the_uninstaller(tmp_path, uninstall):
    inst = tmp_path / "FresingRender"
    _install(inst, True, {FA: {"a.blend": "a"}})
    _put(inst, {f"{FA}/draft.blend": "monday"})
    t = uninstall.script.read_text(encoding="utf-8-sig")
    after = 'Write-Host "Your own files from the Fresing assets folder were kept'
    assert t.count(after) == 1
    uninstall.script.write_text(t.replace(after, f"[IO.File]::WriteAllText('{inst}/{FA}/draft.blend', 'tuesday'); {after}"), encoding="utf-8-sig")
    said = uninstall(inst)
    assert _is_kept("tuesday", inst) and _is_kept("monday", uninstall.home) and "draft.blend" in said


def test_4_the_app(tmp_path, start, monkeypatch):
    _after_a_full_disk(tmp_path)
    real = ai._copy_whole

    def then_saved(src, dest, *a, **k):
        out = real(src, dest, *a, **k)
        with open(src, "w") as f:
            f.write("a later edit")
        return out
    monkeypatch.setattr(ai, "_copy_whole", then_saved)
    start(tmp_path)
    assert _is_kept("a later edit", tmp_path)


@ps
def test_4_the_installer(tmp_path):
    inst, script = tmp_path / "FresingRender", _pack_script(tmp_path)
    _after_a_full_disk(inst)
    t = script.read_text(encoding="utf-8-sig")
    for copy in ("$w.Stamp[$rel] = Copy-Whole $src $to", "Copy-Whole (Full-Path $Old $rel) $to"):
        t = t.replace(copy, f"{copy}; [IO.File]::WriteAllText((Full-Path $Old $rel), 'a later edit')")
    assert "a later edit" in t
    script.write_text(t, encoding="utf-8")
    _run(script, "-InstallDir", inst)
    assert _is_kept("a later edit", inst)


# ---- 5: names that only begin like the app's -----------------------------------------------------------------------------

BROTHERS = {f"{FA}.partial.blend": "p1", f"{FA}.parts/job.blend": "p2", f"{FA}.part-1.blend": "p3", f"{FA}.part 2/a.blend": "p4"}


def test_5_the_app(tmp_path, start):
    _pack(tmp_path / FA, {"b.blend": "b"})
    _put(tmp_path, BROTHERS)
    _put(tmp_path, {f"{FA}.part-77/b.blend": "b", f"{FA}.part-77/fresing_unpacking.txt": "b.blend\t1\n"})
    start(tmp_path)
    got = _sums(tmp_path)
    assert {k: got.get(k) for k in BROTHERS} == {k: _sha(v) for k, v in BROTHERS.items()} and not (tmp_path / f"{FA}.part-77").exists()
    assert not ai.pending(str(tmp_path))


def test_5_the_app_a_file_in_an_unpack_folder(tmp_path, start):
    _pack(tmp_path / FA, {"b.blend": "b"})
    _put(tmp_path, {f"{FA}.part-77/b.blend": "b", f"{FA}.part-77/fresing_unpacking.txt": "b.blend\t1\n", f"{FA}.part-77/mine.blend": "m",
                    f"{FA}.part/other.blend": "o"})
    start(tmp_path)
    assert _is_kept("m", tmp_path) and _is_kept("o", tmp_path) and not (tmp_path / f"{FA}.part-77").exists()


@ps
def test_5_the_uninstaller(tmp_path, uninstall):
    inst = tmp_path / "FresingRender"
    _install(inst)
    _put(inst, BROTHERS)
    uninstall(inst)
    assert _sums(inst) == {k: _sha(v) for k, v in BROTHERS.items()}


# ---- 6: what the pack's list cannot vouch for ---------------------------------------------------------------------------

def _no_sha(root, name="a.blend"):
    p = root / "pack.json"
    j = json.loads(p.read_text())
    del j["files"][name]["sha256"]
    p.write_text(json.dumps(j))


def _two_drafts(inst):
    _pack(inst / FA, {"b.blend": "b"})
    _put(inst / FA, {"draft.blend": "one draft"})
    _new_pack(inst, {"b.blend": "b2"})
    _put(inst / NEW, {"draft.blend": "another draft", "pack.json": "{"})


def test_6_the_app_an_entry_without_a_sha(tmp_path, start):
    _pack(tmp_path / FA, {"a.blend": "a", "b.blend": "b"})
    _no_sha(tmp_path / FA)
    _put(tmp_path / FA, {"a.blend": "my a"})
    _new_pack(tmp_path, {"b.blend": "b2"})
    start(tmp_path)
    assert _is_kept("my a", tmp_path) and _is_kept("b2", tmp_path)


def test_6_the_app_two_drafts_and_an_unreadable_waiting_list(tmp_path, start):
    _two_drafts(tmp_path)
    start(tmp_path)
    assert _is_kept("one draft", tmp_path) and _is_kept("another draft", tmp_path)


def test_6_the_app_a_waiting_pack_without_a_marker_and_no_pack(tmp_path, start):
    _new_pack(tmp_path, {"b.blend": "b2"}, ready=False)
    _put(tmp_path / NEW, {"mine.blend": "only here"})
    res = start(tmp_path)
    assert _is_kept("only here", tmp_path) and "mine.blend" in res["line"]


@ps
def test_6_the_uninstaller(tmp_path, uninstall):
    inst = tmp_path / "FresingRender"
    _install(inst, True, {FA: {"a.blend": "a", "b.blend": "b"}})
    _no_sha(inst / FA)
    _put(inst / FA, {"a.blend": "my a", "draft.blend": "one draft"})
    _new_pack(inst, {"b.blend": "b2"})
    _put(inst / NEW, {"draft.blend": "another draft", "pack.json": "{"})
    uninstall(inst)
    for text in ("my a", "one draft", "another draft"):
        assert _is_kept(text, uninstall.home, inst), text


@ps
def test_6_the_installer(tmp_path):
    inst, script = tmp_path / "FresingRender", _pack_script(tmp_path)
    _pack(inst / FA, {"a.blend": "a", "b.blend": "b"})
    _no_sha(inst / FA)
    _put(inst / FA, {"a.blend": "my a", "draft.blend": "one draft"})
    _new_pack(inst, {"b.blend": "b2"}, "1.0.5")
    _put(inst / NEW, {"draft.blend": "another draft", "pack.json": "{"})
    _run(script, "-InstallDir", inst)
    for text in ("my a", "one draft", "another draft"):
        assert _is_kept(text, inst), text


# ---- 7: a project in a folder the app uses -----------------------------------------------------------------------------

IN_THE_APPS = {f"{BL}/portable/config/fresing_demo/job.blend": "j1", f"{BL}/portable/datafiles/studiolights/job.blend": "j2",
               f"{BL}/portable/config/fresing_toolbox/job.step": "j3", f"{BL}/portable/config/fresing_update/job.blend": "j4",
               f"{BL}/portable/scripts/startup/bl_app_templates_user/fresing_render/job.blend": "j5"}


@ps
def test_7_the_uninstaller(tmp_path, uninstall):
    inst = tmp_path / "FresingRender"
    _install(inst)
    _put(inst, IN_THE_APPS)
    said = uninstall(inst)
    assert _sums(inst) == {k: _sha(v) for k, v in IN_THE_APPS.items()} and "job.step" in said


def _part_script(tmp_path, start_at, end_at, name):
    a = INSTALL.index("# ---- 1. Blender ---")
    script = tmp_path / "unzipped" / name
    script.parent.mkdir(exist_ok=True)
    script.write_text(_hooked(INSTALL[:a] + INSTALL[INSTALL.index(start_at):INSTALL.index(end_at)]), encoding="utf-8")
    return script


@ps
def test_7_the_repairs_layout(tmp_path):
    inst = tmp_path / "FresingRender"
    script = _part_script(tmp_path, "# ---- 3. App template", "# Licence files next to the app", "layout.ps1")
    _put(script.parent, {"app_template/fresing_render/__init__.py": "new", "app_template/fresing_render/splash.png": "new"})
    at = f"{BL}/portable/scripts/startup/bl_app_templates_user/fresing_render/"
    _put(inst, {at + "job.blend": "mine", at + "__init__.py": "old", at + "sub/notes.txt": "n"})
    _run(script, "-InstallDir", inst)
    assert _sums(inst) == {at + k: _sha(v) for k, v in {"job.blend": "mine", "sub/notes.txt": "n", "__init__.py": "new", "splash.png": "new"}.items()}


FAKE_BLENDER = """#!/bin/sh
# what Blender does with "extension install-file": the folder goes whole, then the zip's files
if [ "$3" = install-file ]; then
  d="$(dirname "$0")/portable/extensions/user_default/fresing_render"
  if [ -n "$FAKE_STOP" ]; then kill -9 $PPID; exit 1; fi
  rm -rf "$d"; mkdir -p "$d/data"; echo 'version = "2.0.0"' > "$d/blender_manifest.toml"; echo new > "$d/data/test.blend"
fi
"""


@ps
@links
@pytest.mark.parametrize("stop", [False, True])
def test_a_project_in_the_extensions_folder_survives_the_new_version(tmp_path, stop):
    """The brother of 7: Blender replaces the extension's folder whole."""
    inst = tmp_path / "FresingRender"
    _install(inst)
    script = _part_script(tmp_path, "# ---- 2. Extension", "# ---- 3. App template", "ext.ps1")
    _put(script.parent, {"fresing_render-2.0.0.zip": "zip"})
    _put(inst / BL, {"blender.exe": FAKE_BLENDER})
    os.chmod(inst / BL / "blender.exe", 0o755)
    ext = inst / BL / "portable/extensions/user_default/fresing_render"
    _put(ext, {"job.blend": "mine", "data/b/c.blend": "mine too", "data/test.blend": "I saved over it"})
    if stop:
        _run(script, "-InstallDir", inst, env={"FAKE_STOP": "1"}, code=-9)
        assert _is_kept("mine", inst) and _is_kept("mine too", inst)
    _run(script, "-InstallDir", inst)
    assert (ext / "job.blend").read_text() == "mine" and (ext / "data/b/c.blend").read_text() == "mine too"
    assert (ext / "data/test (own).blend").read_text() == "I saved over it" and (ext / "data/test.blend").read_text() == "new\n"
    assert not (inst / "_own_files").exists()


# ---- the pack folder is a link ------------------------------------------------------------------------------------------

def _linked(inst, outside):
    _pack(outside, {"b.blend": "b"})
    _put(outside, {"mine.blend": "mine", "sub/more.blend": "more"})
    os.makedirs(inst, exist_ok=True)
    if sys.platform == "win32":
        import _winapi
        _winapi.CreateJunction(str(outside), str(inst / FA))
    else:
        os.symlink(outside, inst / FA)
    return _sums(outside)


@links
def test_link_the_app(tmp_path, start):
    inst = tmp_path / "inst"
    was = _linked(inst, tmp_path / "outside")
    _new_pack(inst, {"b.blend": "b2"})
    start(inst)
    assert _sums(tmp_path / "outside") == was and (inst / FA / "mine.blend").read_text() == "mine"
    assert (inst / FA / "b.blend").read_text() == "b2" and not os.path.lexists(inst / OLD)


@ps
def test_link_the_installer(tmp_path):
    inst, script = tmp_path / "FresingRender", _pack_script(tmp_path)
    was = _linked(inst, tmp_path / "outside")
    _run(script, "-InstallDir", inst)
    assert _sums(tmp_path / "outside") == was and (inst / FA / "mine.blend").read_text() == "mine"
    assert (inst / FA / "b.blend").read_text() == "new b" and not os.path.lexists(inst / OLD)


@ps
def test_link_the_uninstaller(tmp_path, uninstall):
    inst = tmp_path / "FresingRender"
    _install(inst)
    was = _linked(inst, tmp_path / "outside")
    uninstall(inst)
    assert _sums(tmp_path / "outside") == was
