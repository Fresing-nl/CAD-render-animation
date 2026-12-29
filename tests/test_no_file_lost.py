"""Task 0990a: only what this app made is deleted, after the copy that replaces it was read back and is the same, and never
through a link. Findings 1, 2, 6 and 7 of tasks/0975/b/REVIEW-2nd.md, each repeated in every place that has the rule: the
uninstaller, the installer and the app's own swap of the assets pack (4, 5 and 8 are in test_print_set.py)."""
import hashlib
import os
import shutil
import sys

import pytest
from test_installer_keeps_files import (BL, EXT, EXTENSION, _ext_list, _install, _pack, _pack_script, _put, _run, _sums, ps, uninstall)
from test_keeps_files_findings import FA, OLD, _part_script, links, start

from fresing_render.core import assets_install as ai

SPLIT_FROM = "test_installer_keeps_files"
__all__ = ["uninstall", "start"]
PORT = f"{BL}/portable/"


def _files(*folders):
    """{path: bytes} of every real file: never through a link, and a link is no file."""
    out = {}
    for folder in folders:
        for at, _dirs, names in os.walk(folder):
            for n in names:
                p = os.path.join(at, n)
                if not os.path.islink(p):
                    with open(p, "rb") as fh:
                        out[p] = fh.read()
    return out


def _is_kept(text, *folders):
    return text.encode() in _files(*folders).values()


def _row(rel, text, size=None):
    """A line of an unpack folder's list as the app writes it: the name, the size, no time, the checksum."""
    data = text.encode()
    return f"{rel}\t{len(data) if size is None else size}\t\t{hashlib.sha256(data).hexdigest()}\n"


# ---- 1: a link that leads back to the original is no safety copy --------------------------------------------------------

def _lead(at, to):
    """A folder that leads to another one: a link, on Windows a junction (needs no right of its own)."""
    if sys.platform == "win32":
        import _winapi
        _winapi.CreateJunction(str(to), str(at))
    else:
        os.symlink(to, at, target_is_directory=True)


def _back(inst, how):
    """The user's draft in the old pack, and in the pack in use something of the same name that leads back to it."""
    _pack(inst / FA, {"b.blend": "b 1.1.0"}, "1.1.0")
    _pack(inst / OLD, {"b.blend": "b 1.0.0"})
    _put(inst / OLD, {"Work/draft.blend": "the only copy"})
    if how == "folder":
        _lead(inst / FA / "Work", inst / OLD / "Work")
    elif how == "relative":
        os.symlink(os.path.join("..", OLD, "Work"), inst / FA / "Work", target_is_directory=True)
    elif how == "file":
        (inst / FA / "Work").mkdir()
        os.symlink(inst / OLD / "Work" / "draft.blend", inst / FA / "Work" / "draft.blend")
    elif how == "hard link":                                          # (two names of one file: one of them may go)
        (inst / FA / "Work").mkdir()
        os.link(inst / OLD / "Work" / "draft.blend", inst / FA / "Work" / "draft.blend")
    elif how == "broken":
        os.symlink(inst / "nowhere", inst / FA / "Work", target_is_directory=True)
    elif how == "whole pack":
        for f in ("b.blend", "pack.json"):
            os.remove(inst / FA / f)
        os.rmdir(inst / FA)
        _lead(inst / FA, inst / OLD)


LINKS = ["folder", "hard link", "whole pack", *(pytest.param(k, marks=links) for k in ("relative", "file", "broken"))]


@pytest.mark.parametrize("how", LINKS)
def test_1_the_app(tmp_path, start, how):
    _back(tmp_path, how)
    said = start(tmp_path)["line"]
    assert _is_kept("the only copy", tmp_path), said
    if how == "whole pack":
        assert OLD in said and (tmp_path / OLD / "b.blend").exists()
    else:
        assert not (tmp_path / OLD).exists()
    start(tmp_path)
    assert _is_kept("the only copy", tmp_path)


@ps
@pytest.mark.parametrize("how", LINKS)
def test_1_the_installer(tmp_path, how):
    inst, script = tmp_path / "FresingRender", _pack_script(tmp_path)
    _back(inst, how)
    said = _run(script, "-InstallDir", inst)
    assert _is_kept("the only copy", inst), said
    _run(script, "-InstallDir", inst)
    assert _is_kept("the only copy", inst)


@ps
@links
@pytest.mark.parametrize("how", ["folder", "file", "whole folder"])
def test_1_the_uninstaller(tmp_path, uninstall, how):
    """Documents holds a link back into the pack."""
    inst = tmp_path / "FresingRender"
    _install(inst)
    _pack(inst / FA, {"b.blend": "b"})
    _put(inst / FA, {"Work/draft.blend": "the only copy"})
    keep = uninstall.home / "Documents" / "Fresing Render" / "Own files from Fresing Assets"
    keep.parent.mkdir()
    if how == "whole folder":
        os.symlink(inst / FA, keep, target_is_directory=True)
    else:
        keep.mkdir()
        if how == "folder":
            os.symlink(inst / FA / "Work", keep / "Work", target_is_directory=True)
        else:
            (keep / "Work").mkdir()
            os.symlink(inst / FA / "Work" / "draft.blend", keep / "Work" / "draft.blend")
    said = _any_code(uninstall, inst)
    assert _is_kept("the only copy", inst, uninstall.home), said


def _any_code(uninstall, inst, *args, **kw):
    try:
        return uninstall(inst, *args, **kw)
    except AssertionError:
        return uninstall(inst, *args, code=1, **kw)


# ---- 2: a folder or the beginning of a name does not say whose a file is -------------------------------------------------

THEIRS = {k: f"mine {i}" for i, k in enumerate((
    # (the review's own)
    "config/fresing_demo/print.json", "config/fresing_demo/mine.3mf.part", "config/fresing_pccheck/pictures/my render.PNG",
    # (and their brothers, a place each)
    "config/fresing_render/notes.dat", "config/fresing_update/hall.dat", "config/fresing_update/backup/old/x.dat",
    "config/fresing_assets_update/list.json", "config/fresing_queue/runs/1/job.json", "config/fresing_queue/hall.json",
    "config/fresing_demo_kits/k/machine.frkit", "config/fresing_setups/a/hall.dat", "config/FRESING_NOTES.JSON", "config/Fresing_plan.dat",
    "cache/kernels/mine.3mf.part", "cache/hall.dat", "cache/print.json", "datafiles/fresing_render/cache/hall.dat",
    "datafiles/fresing_render/hall.json", "extensions/.user/user_default/fresing_render/cache/a/mine.3mf.part",
    "extensions/.user/user_default/fresing_render/hall.json", "extensions/.user/user_default/other/hall.json",
    "extensions/.local/lib/python3.13/site-packages/hall.dat", "extensions/.local/hall.py", "extensions/hall.dat",
    "extensions/user_default/other/hall.dat", "extensions/user_default/.blender_ext/hall.dat", "scripts/presets/render/hall.dat",
    "scripts/startup/bl_app_templates_user/fresing_render/sub/hall.py", EXT + "hall.dat", EXT + "core/hall.py"))}
WHEEL = "extensions/.local/lib/python3.13/site-packages/"
OURS = {"config/fresing_update/status.json": "{}", "config/fresing_update/update.log": "x", "config/fresing_update/plan.json": "{}",
        "config/fresing_update/p12-fresing_render-0.3.1.zip.part": "zip", "config/fresing_assets_update/FresingAssets-1.0.0.zip": "zip",
        "config/fresing_queue/queue.json": "{}", "config/fresing_queue/queue.json.bak": "{}", "config/fresing_queue/queue.json.lock": "",
        "config/fresing_queue/open_apps/app_12.json": "{}", "config/fresing_queue/runs/2026-12-29_1/status.json": "{}",
        "config/fresing_queue/runs/2026-12-29_1/stop_now": "", "config/fresing_queue/runs/2026-12-29_1/done_ab12.json": "{}",
        "config/fresing_pccheck/history.json": "{}", "config/fresing_pccheck/last_run.txt": "x", "config/fresing_usage.json.broken": "x",
        "config/fresing_settings.json.123.tmp": "x", "config/fresing_pictures.log": "x", "config/startup.blend": "b", "config/userpref.blend1": "b",
        "config/fresing_demo_kits/k/kit.json": "{}", "config/fresing_demo_kits/k/k/stage.py": "x",
        "extensions/.user/user_default/fresing_render/cache/a_12/tree.json": "{}",
        "extensions/.user/user_default/fresing_render/cache/a_12/meshes.npz": "x", "extensions/.cache/compat.dat": "x",
        "extensions/user_default/.blender_ext/index.json": "{}", "scripts/presets/render/hd.py": "x",
        WHEEL + "manifold3d.pyi": "code", WHEEL + "manifold3d/LICENSE.txt": "text", WHEEL + "manifold3d/__pycache__/a.cpython-313.pyc": "x"}


def _record(files):
    import base64
    return "".join(f"{k[len(WHEEL):]},sha256={base64.urlsafe_b64encode(hashlib.sha256(v.encode()).digest()).decode().rstrip('=')},{len(v)}\n"
                   for k, v in files.items() if k.startswith(WHEEL) and "__pycache__" not in k) + "manifold3d-3.dist-info/RECORD,,\n"


@ps
def test_2_the_uninstaller(tmp_path, uninstall):
    inst = tmp_path / "FresingRender"
    _install(inst)
    _put(inst / PORT, {**OURS, **THEIRS, WHEEL + "manifold3d-3.dist-info/RECORD": _record(OURS)})
    said = uninstall(inst)
    left = {os.path.relpath(p, inst).replace(os.sep, "/"): b.decode() for p, b in _files(inst).items()}
    assert left == {PORT + k: v for k, v in THEIRS.items()}
    assert f"{len(THEIRS)} file(s) or folder(s) that Fresing Render did not put there stay in" in said


@ps
@pytest.mark.parametrize("sums", [True, False])
def test_2_a_file_saved_over_one_of_the_extensions_with_as_many_bytes(tmp_path, uninstall, sums):
    """With checksums in the extension's list, and with an older list that has sizes only (then: saved later)."""
    inst = tmp_path / "FresingRender"
    _install(inst, True if sums else "names")
    at = inst / PORT / EXT
    then = os.stat(at / "blender_manifest.toml").st_mtime
    _put(at, {"data/test.blend": "SHIPPED", "core/x.py": "PY", "licenses/third-party/zlib.txt": "X"})
    for k in ("data/test.blend", "core/x.py", "licenses/third-party/zlib.txt"):
        os.utime(at / k, (then, then) if sums else (then + 3600, then + 3600))
    said = uninstall(inst)
    assert all(_is_kept(t, inst) for t in ("SHIPPED", "PY", "X")) and "test.blend" in said
    assert not (at / "blender_manifest.toml").exists() and not (at / "app_template_files").exists()


# ---- 7: the start picture of the user's own, and a repair of a damaged extension -----------------------------------------

@ps
@pytest.mark.parametrize("damage", ["", "splash", "templates", "extension"])
@pytest.mark.parametrize("name", ["splash.png", "__init__.py"])
def test_7_the_repair(tmp_path, damage, name):
    inst = tmp_path / "FresingRender"
    _install(inst)
    ext, layout = inst / PORT / EXT, inst / PORT / "scripts/startup/bl_app_templates_user/fresing_render"
    (layout / name).write_text("my own")
    if damage == "splash":
        os.remove(ext / "app_template_files" / name)
    elif damage:
        shutil.rmtree(ext / "app_template_files" if damage == "templates" else ext)
    script = _layout_script(tmp_path)
    said = _run(script, "-InstallDir", inst)
    stem, dot = os.path.splitext(name)
    assert (layout / f"{stem} (own){dot}").read_text() == "my own" and f"{stem} (own){dot}" in said
    assert (layout / "splash.png").read_text() == "new s" and (layout / "__init__.py").read_text() == "new tpl"
    _run(script, "-InstallDir", inst)
    assert _is_kept("my own", inst) and len(os.listdir(layout)) <= (3 if damage == "" else 4)


@ps
def test_7_the_apps_own_layout_is_not_kept_as_yours(tmp_path):
    inst = tmp_path / "FresingRender"
    _install(inst)
    said = _run(_layout_script(tmp_path), "-InstallDir", inst)
    assert "(own)" not in said and sorted(os.listdir(inst / PORT / "scripts/startup/bl_app_templates_user/fresing_render")) == ["__init__.py", "splash.png"]


def _layout_script(tmp_path):
    """The repair from the extension to the layout; "Blender" puts a newer extension in the old one's place."""
    script = _part_script(tmp_path, "# Task 0960: Blender replaces the extension's folder", "# Licence files next to the app", "layout.ps1")
    t = script.read_text(encoding="utf-8")
    a, b = t.index("# Before 0.2.16 an install"), t.index("# ---- 3. App template")
    fake = "\n".join(("Take-OwnOut", "$e = Join-Path $ExtRoot 'user_default/fresing_render'",
                      "if (Test-Path -LiteralPath $e) { Remove-Item -LiteralPath $e -Recurse -Force }",
                      "New-Item -ItemType Directory -Force -Path (Join-Path $e 'app_template_files') | Out-Null",
                      "Get-ChildItem -LiteralPath (Join-Path $Here 'app_template/fresing_render') | Copy-Item -Destination (Join-Path $e 'app_template_files')", "Put-OwnBack", ""))
    script.write_text(t[:a] + fake + t[b:], encoding="utf-8")
    t = script.read_text(encoding="utf-8")
    assert "$ExtRoot = " not in t
    script.write_text(t.replace("# Task 0960: Blender replaces", "$ExtRoot = Join-Path $Portable 'extensions'\n# Task 0960: Blender replaces", 1), encoding="utf-8")
    _put(script.parent, {"app_template/fresing_render/__init__.py": "new tpl", "app_template/fresing_render/splash.png": "new s"})
    return script


@ps
@links
def test_a_layout_that_is_a_link_loses_nothing(tmp_path):
    inst, mine = tmp_path / "FresingRender", tmp_path / "my layout"
    _put(mine, {"__init__.py": "my own", "splash.png": "my picture"})
    layout = inst / PORT / "scripts/startup/bl_app_templates_user/fresing_render"
    layout.parent.mkdir(parents=True)
    os.symlink(mine, layout, target_is_directory=True)
    _run(_layout_script(tmp_path), "-InstallDir", inst)
    assert _files(mine) == {str(mine / "__init__.py"): b"my own", str(mine / "splash.png"): b"my picture"}
    assert (layout / "splash.png").read_text() == "new s"


@ps
def test_the_uninstaller_keeps_a_start_picture_only_the_safety_copy_has(tmp_path, uninstall):
    """An update put the app's picture in its place; the user's is in the copy the update made."""
    inst = tmp_path / "FresingRender"
    _install(inst)
    back = "config/fresing_update/backup/"
    _put(inst / PORT, {back + "app_template/splash.png": "my own", back + "app_template/__init__.py": "tpl",
                       **{back + "fresing_render/" + k: v for k, v in EXTENSION.items()},
                       back + "fresing_render/installer_files/fresing_render.files.txt": _ext_list(EXTENSION)})
    said = uninstall(inst)
    assert list(_files(inst).values()) == [b"my own"] and "splash.png" in said


# ---- 6: a file of the user's with the size of the one the zip holds -----------------------------------------------------

def _edited(part, sums=True):
    """An unpack folder that was cut off, one of its files saved over with as many bytes."""
    _put(part, {"b.blend": "MINE", "c.blend": "cccc"})
    _put(part, {ai.UNPACKING: "".join(_row(k, v) if sums else f"{k}\t{len(v)}\n" for k, v in (("b.blend", "bbbb"), ("c.blend", "cccc")))})


@pytest.mark.parametrize("sums", [True, False])
@pytest.mark.parametrize("pack", [True, False])
def test_6_the_app(tmp_path, start, sums, pack):
    if pack:
        _pack(tmp_path / FA, {"b.blend": "b 1.0.0"})
    _edited(tmp_path / f"{FA}.part-7", sums)
    start(tmp_path)
    assert _is_kept("MINE", tmp_path)
    if sums:
        assert not _is_kept("cccc", tmp_path)                         # (the app's own goes)
        assert pack != (tmp_path / f"{FA}.part-7").exists()


@ps
@pytest.mark.parametrize("sums", [True, False])
def test_6_the_uninstaller(tmp_path, uninstall, sums):
    inst = tmp_path / "FresingRender"
    _install(inst)
    _edited(inst / f"{FA}.part-7", sums)
    _put(inst, {"_assets_unpack/Fresing Assets/x.blend": "MY X", "_assets_unpack/Fresing Assets/y.blend": "yyyy",
                "_assets_unpack/fresing_unpacking.txt": (_row(f"{FA}/x.blend", "xxxx") + _row(f"{FA}/y.blend", "yyyy")) if sums
                else f"{FA}/x.blend\t4\n{FA}/y.blend\t4\n"})
    said = uninstall(inst)
    assert _is_kept("MINE", inst, uninstall.home) and _is_kept("MY X", inst, uninstall.home), said
    if sums:
        assert not _is_kept("yyyy", inst, uninstall.home) and not _is_kept("cccc", inst, uninstall.home)


def test_6_the_list_is_whole_before_the_first_file_is_there(tmp_path, monkeypatch):
    """What ``stage`` writes: every file of the zip with its size and checksum."""
    root = tmp_path / "src"
    _pack(root, {"b.blend": "bbbb", "looks/ü.blend": "u"})
    z = ai.write_zip(str(root), str(tmp_path / "FresingAssets-1.0.0.zip"))
    pin, inst, seen = ai.pin_for(z, "1.0.0"), tmp_path / "inst", []
    inst.mkdir()

    def stop():
        part = inst / f"{ai.PART}-{os.getpid()}"
        if (part / ai.UNPACKING).exists() and not seen:
            assert sorted(os.listdir(part)) == [ai.UNPACKING]
            seen.append((part / ai.UNPACKING).read_text(encoding="utf-8"))
        return False
    with pytest.raises(ai.StageError):                                # (no pack the app can use: only the list is looked at)
        ai.stage(z, str(inst), pin, "0.2.300", should_stop=stop)
    rows = sorted(seen[0].splitlines(True))
    assert _row("b.blend", "bbbb") in rows and _row("looks/ü.blend", "u") in rows and len(rows) == 3
    assert os.listdir(inst) == []
