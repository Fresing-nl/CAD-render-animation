"""Task 0358: where the Fresing assets pack lives – the listing, the offer, unpacking + checking a download into
``Fresing Assets.new``, the swap at the next start, own files – (``core/assets_install.py``, no Blender) and the app's
side (``blender/assets_install.py``: the check against an update folder, Download, the swap at start, a company's
set-up, the lines under Settings > Updates and About).

The made-up test pack 1.0.0 and 1.1.0 are made once (``tools/make_test_assets_zip.py``, in a process of their own).
"""

import json
import os
import shutil
import subprocess
import sys
import zipfile

import pytest

pytest.importorskip("bpy")

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))

from fresing_render.core import assets_install as ai  # noqa: E402
from fresing_render.core import assets_pack as ap  # noqa: E402

APP = "0.2.300"


@pytest.fixture(scope="module")
def zips(tmp_path_factory):
    """{version: folder with FresingAssets-<v>.zip, assets_pin.json, assets.json}, both test versions."""
    base = tmp_path_factory.mktemp("assets_install")
    out = {}
    for v in ("1.0.0", "1.1.0"):
        d = base / v
        env = dict(os.environ)
        env.pop(ap.ENV, None)
        p = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "make_test_assets_zip.py"), str(d),
                            "--version", v], capture_output=True, text=True, timeout=300, env=env)
        assert p.returncode == 0, p.stdout[-2000:] + p.stderr[-2000:]
        out[v] = d
    return out


def listing(d):
    got, why = ai.read_listing(json.loads((d / ai.LISTING).read_text(encoding="utf-8")))
    assert got is not None, why
    return got


def unzip_to(zip_path, install):
    """What Install.bat leaves: <install>/Fresing Assets."""
    with zipfile.ZipFile(zip_path) as zf:
        zf.extractall(install)
    return install / ap.FOLDER


# ---------------------------------------------------------------------------------------------- the listing

def test_listing_from_the_pin_reads_back(zips):
    pin = json.loads((zips["1.0.0"] / ai.PIN).read_text(encoding="utf-8"))
    got, why = ai.read_listing(ai.listing_from_pin(pin))
    assert why == "" and got["version"] == "1.0.0" and got["bytes"] == pin["bytes"] and got["sha256"] == pin["sha256"]
    assert got["file"] == "FresingAssets-1.0.0.zip" and got["app_min"] == "0.0.1"


@pytest.mark.parametrize("change, word", [
    ({"format": "x"}, "listing"), ({"version": "1.0"}, "version"), ({"file": "Other.zip"}, "file"),
    ({"sha256": "abc"}, "sha256"), ({"bytes": 0}, "bytes"), ({"bytes": True}, "bytes"), ({"url": 3}, "url"),
    ({"app_min": "new"}, "app_min")])
def test_a_bad_listing_is_refused_with_its_reason(zips, change, word):
    data = json.loads((zips["1.0.0"] / ai.LISTING).read_text(encoding="utf-8"))
    data.update(change)
    got, why = ai.read_listing(data)
    assert got is None and word in why


def test_a_listing_that_is_no_json_is_refused():
    assert ai.parse_listing(b"{nope")[0] is None
    assert ai.parse_listing(b'{"a": NaN}')[0] is None
    assert ai.parse_listing(b" " * (ai.MAX_LISTING + 1))[0] is None


def test_the_zip_comes_from_the_companys_folder_or_from_the_release(zips):
    lst = listing(zips["1.0.0"])
    assert ai.zip_address("https://github.com/x/y/releases/latest/download/index.json", lst) == lst["url"]
    local = ai.zip_address(r"\\SERVER\share\fresing\index.json", lst)
    assert local.endswith("FresingAssets-1.0.0.zip") and "github" not in local
    assert ai.zip_address("file:///C:/approved/index.json", lst).endswith("/approved/FresingAssets-1.0.0.zip")
    # task 0790: a server of one's own too; a listing that names another server keeps its address
    own = "https://updates.example.com/fresing/index.json"
    assert ai.zip_address(own, lst) == "https://updates.example.com/fresing/FresingAssets-1.0.0.zip"
    assert ai.zip_address(own, {**lst, "url": "https://cdn.example.com/a.zip"}) == "https://cdn.example.com/a.zip"


# ---------------------------------------------------------------------------------------------- the offer

def test_offer(zips):
    new = listing(zips["1.1.0"])
    o = ai.offer(new, "1.0.0", APP)
    assert o["state"] == "available" and o["version"] == "1.1.0" and "MB" in o["line"] and o["listing"] is new
    assert ai.offer(new, "", APP)["line"].startswith("Fresing assets 1.1.0 is not on this PC yet")
    assert ai.offer(new, "1.1.0", APP)["state"] == "none"
    assert ai.offer(new, "1.2.0", APP)["state"] == "none"            # a newer pack is never replaced by an older
    assert ai.offer(None, "1.0.0", APP)["state"] == "none"
    assert ai.offer(new, "1.0.0", APP, staged="1.1.0")["state"] == "staged"
    assert ai.offer(dict(new, app_min="9.0.0"), "1.0.0", APP)["state"] == "app_old"
    off = ai.offer(new, "1.0.0", APP, blocked="IT does it")
    assert off == {"state": "off", "line": "IT does it"}


# ---------------------------------------------------------------------------------------------- stage

def test_stage_unpacks_and_checks_into_dot_new(zips, tmp_path):
    lst = listing(zips["1.1.0"])
    new = ai.stage(str(zips["1.1.0"] / lst["file"]), str(tmp_path), lst, APP)
    assert new == str(tmp_path / ai.NEW)
    assert ai.installed_version(new) == "1.1.0" and ai.staged(str(tmp_path)) == "1.1.0"
    assert not (tmp_path / ai.PART).exists()
    assert ap.read(new, APP).pack is not None


def test_stage_refuses_a_damaged_download_and_leaves_nothing(zips, tmp_path):
    lst = listing(zips["1.1.0"])
    bad = tmp_path / "bad.zip"
    shutil.copy(zips["1.1.0"] / lst["file"], bad)
    with open(bad, "r+b") as f:
        f.seek(100)
        f.write(b"XXXX")
    with pytest.raises(ai.StageError, match="checksum"):
        ai.stage(str(bad), str(tmp_path), lst, APP)
    with pytest.raises(ai.StageError, match="bytes"):
        ai.stage(str(bad), str(tmp_path), dict(lst, bytes=lst["bytes"] + 1), APP)
    assert not (tmp_path / ai.NEW).exists() and not (tmp_path / ai.PART).exists()


def _rezip(src_zip, dst_zip, change):
    with zipfile.ZipFile(src_zip) as zi, zipfile.ZipFile(dst_zip, "w") as zo:
        for info in zi.infolist():
            data = zi.read(info)
            name, data = change(info.filename, data)
            if name:
                zo.writestr(name, data)
    import hashlib
    raw = open(dst_zip, "rb").read()
    return {"sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)}


@pytest.mark.parametrize("change, word", [
    (lambda n, d: ("../evil.txt" if n.endswith("LICENSE-ASSETS.txt") else n, d), "outside"),
    (lambda n, d: (n, d + b"x") if n.endswith(".blend") else (n, d), "incomplete"),
    (lambda n, d: (n, d.replace(b'"version": "1.1.0"', b'"version": "1.0.0"')) if n.endswith("pack.json") else (n, d),
     "holds pack 1.0.0"),
    (lambda n, d: (None, d) if n.endswith("pack.json") else (n, d), "no usable")])
def test_stage_refuses_a_zip_that_is_not_the_listed_pack(zips, tmp_path, change, word):
    lst = listing(zips["1.1.0"])
    z = tmp_path / lst["file"]
    lst.update(_rezip(zips["1.1.0"] / lst["file"], z, change))
    with pytest.raises(ai.StageError, match=word):
        ai.stage(str(z), str(tmp_path / "inst"), lst, APP)
    assert not (tmp_path / "inst" / ai.NEW).exists() and not (tmp_path / "inst" / ai.PART).exists()


def test_stage_can_be_stopped(zips, tmp_path):
    lst = listing(zips["1.1.0"])
    with pytest.raises(ai.StageError, match="stopped"):
        ai.stage(str(zips["1.1.0"] / lst["file"]), str(tmp_path), lst, APP, should_stop=lambda: True)
    assert not os.listdir(tmp_path)


# ---------------------------------------------------------------------------------------------- swap, own files

def _installed_with_staged(zips, tmp_path):
    inst = tmp_path / "FresingRender"
    inst.mkdir()
    cur = unzip_to(zips["1.0.0"] / "FresingAssets-1.0.0.zip", inst)
    lst = listing(zips["1.1.0"])
    ai.stage(str(zips["1.1.0"] / lst["file"]), str(inst), lst, APP)
    return inst, cur


def test_swap_puts_the_new_pack_in_place_and_keeps_own_files(zips, tmp_path):
    inst, cur = _installed_with_staged(zips, tmp_path)
    (cur / "my notes.txt").write_text("mine")
    (cur / "materials" / "my_own.blend").write_bytes(b"x")
    assert ai.own_files(str(cur)) == ["materials/my_own.blend", "my notes.txt"]
    res = ai.swap(str(inst))
    assert res["state"] == "swapped" and res["version"] == "1.1.0"
    assert ai.installed_version(str(cur)) == "1.1.0"
    assert (cur / "my notes.txt").read_text() == "mine" and (cur / "materials" / "my_own.blend").exists()
    assert sorted(res["carried"]) == ["materials/my_own.blend", "my notes.txt"]
    assert not (inst / ai.NEW).exists() and not (inst / ai.OLD).exists() and not (cur / ai.READY).exists()
    assert ai.swap(str(inst))["state"] == "none"


def test_an_own_file_with_a_name_the_new_pack_uses_is_kept_under_another(zips, tmp_path):
    inst, cur = _installed_with_staged(zips, tmp_path)
    data = json.loads((cur / "pack.json").read_text(encoding="utf-8"))
    del data["files"]["LICENSE-ASSETS.txt"]                           # the old pack did not list it: the user's file
    (cur / "pack.json").write_text(json.dumps(data), encoding="utf-8")
    (cur / "LICENSE-ASSETS.txt").write_text("my own text")
    res = ai.swap(str(inst))
    assert res["state"] == "swapped" and res["carried"] == ["LICENSE-ASSETS.txt"] and not res["failed"]
    assert (cur / "LICENSE-ASSETS (own).txt").read_text() == "my own text"
    assert (cur / "LICENSE-ASSETS.txt").read_text() != "my own text"


def test_an_old_folder_whose_own_files_did_not_arrive_stays(zips, tmp_path, monkeypatch):
    inst, cur = _installed_with_staged(zips, tmp_path)
    (cur / "mine.txt").write_text("mine")
    real = shutil.copy2
    monkeypatch.setattr(shutil, "copy2", lambda *a, **k: (_ for _ in ()).throw(PermissionError(13, "locked")))
    res = ai.swap(str(inst))
    assert res["state"] == "swapped" and res["failed"] == ["mine.txt"] and (inst / ai.OLD / "mine.txt").exists()
    monkeypatch.setattr(shutil, "copy2", real)
    assert ai.swap(str(inst))["state"] == "none"                     # the next start carries them, then removes it
    assert (cur / "mine.txt").read_text() == "mine" and not (inst / ai.OLD).exists()


def test_swap_of_a_first_pack(zips, tmp_path):
    inst = tmp_path / "FresingRender"
    inst.mkdir()
    lst = listing(zips["1.0.0"])
    ai.stage(str(zips["1.0.0"] / lst["file"]), str(inst), lst, APP)
    assert ai.swap(str(inst))["state"] == "swapped" and ai.installed_version(str(inst / ap.FOLDER)) == "1.0.0"


def test_swap_never_puts_back_an_older_pack(zips, tmp_path):
    inst = tmp_path / "FresingRender"
    inst.mkdir()
    unzip_to(zips["1.1.0"] / "FresingAssets-1.1.0.zip", inst)
    lst = listing(zips["1.0.0"])
    ai.stage(str(zips["1.0.0"] / lst["file"]), str(inst), lst, APP)
    assert ai.swap(str(inst))["state"] == "dropped"
    assert ai.installed_version(str(inst / ap.FOLDER)) == "1.1.0" and not (inst / ai.NEW).exists()


def test_swap_removes_a_half_unpacked_or_unchecked_folder(zips, tmp_path):
    inst = tmp_path / "FresingRender"
    unzip_to(zips["1.0.0"] / "FresingAssets-1.0.0.zip", inst)
    (inst / ai.PART).mkdir()
    shutil.copytree(inst / ap.FOLDER, inst / ai.NEW)            # no READY mark: not a checked pack
    assert ai.swap(str(inst))["state"] == "none"
    assert not (inst / ai.PART).exists() and not (inst / ai.NEW).exists()
    assert ai.installed_version(str(inst / ap.FOLDER)) == "1.0.0"


def test_swap_in_use_keeps_the_pack_and_tries_again_later(zips, tmp_path, monkeypatch):
    inst, cur = _installed_with_staged(zips, tmp_path)
    real = os.replace
    calls = []

    def refuse_second(a, b):
        calls.append((a, b))
        if len(calls) == 2:
            raise PermissionError(13, "The process cannot access the file")
        return real(a, b)
    monkeypatch.setattr(os, "replace", refuse_second)
    res = ai.swap(str(inst))
    assert res["state"] == "later"
    monkeypatch.setattr(os, "replace", real)
    assert ai.installed_version(str(cur)) == "1.0.0" and ai.staged(str(inst)) == "1.1.0"
    assert ai.swap(str(inst))["state"] == "swapped" and ai.installed_version(str(cur)) == "1.1.0"


def test_own_files_of_an_unreadable_pack_are_none(tmp_path):
    (tmp_path / "pack.json").write_text("{damaged")
    (tmp_path / "x.txt").write_text("x")
    assert ai.own_files(str(tmp_path)) == []


# ---------------------------------------------------------------------------------------------- the app's side

@pytest.fixture
def app(tmp_path, monkeypatch):
    """The app's module with an install folder of its own (the PC's is never touched) and no FRESING_ASSETS."""
    import bpy  # noqa: F401
    from fresing_render.blender import assets, assets_install as bai
    monkeypatch.delenv(ap.ENV, raising=False)
    inst = tmp_path / "FresingRender"
    inst.mkdir()
    monkeypatch.setitem(bai.TEST, "install_dir", str(inst))
    monkeypatch.setitem(bai.STATE, "company", {"folder": "", "update": True, "badge": ""})
    monkeypatch.setitem(bai.STATE, "check", {"state": "idle"})
    monkeypatch.setitem(bai.STATE, "swap", {})
    cfg = tmp_path / "config"
    monkeypatch.setattr(bai, "download_dir", lambda: str(cfg / ai.UPDATE_DIR))
    bai.DL.clear()
    bai.DL["active"] = False
    yield bai, inst
    assets.forget()


def _folder(zips, tmp_path, v):
    """An update folder (as an IT department's approved one): index.json's neighbours assets.json + the zip."""
    d = tmp_path / f"approved {v} é"
    d.mkdir()
    shutil.copy(zips[v] / ai.LISTING, d / ai.LISTING)
    shutil.copy(zips[v] / f"FresingAssets-{v}.zip", d)
    (d / "index.json").write_text('{"version": "v1", "data": []}')
    return str(d / "index.json")


def test_the_app_offers_downloads_and_puts_in_place_a_newer_pack(app, zips, tmp_path):
    bai, inst = app
    unzip_to(zips["1.0.0"] / "FresingAssets-1.0.0.zip", inst)
    url = _folder(zips, tmp_path, "1.1.0")
    res = bai.check(url)
    assert res["state"] == "available" and res["version"] == "1.1.0", res
    bai.STATE["check"] = res
    assert bai.start_download(blocking=True) == ""
    assert not bai.DL.get("error"), bai.DL
    assert bai.STATE["check"]["state"] == "staged" and ai.staged(str(inst)) == "1.1.0"
    assert bai.installed() == "1.0.0"                                   # nothing changes before the next start
    assert not [f for f in os.listdir(bai.download_dir()) if f.endswith((".zip", ".part"))]
    assert bai.check(url)["state"] == "staged"
    res = bai.swap_at_start()
    assert res["state"] == "swapped" and bai.installed() == "1.1.0"
    assert bai.check(url)["state"] == "none"


def test_the_app_without_a_listing_or_with_a_bad_one(app, zips, tmp_path):
    bai, inst = app
    url = _folder(zips, tmp_path, "1.0.0")
    os.remove(os.path.join(os.path.dirname(url), ai.LISTING))
    assert bai.check(url)["state"] == "none"
    with open(os.path.join(os.path.dirname(url), ai.LISTING), "w") as f:
        f.write('{"format": "fresing-assets-listing", "version": "x"}')
    assert bai.check(url)["state"] == "none"
    assert bai.check("http://127.0.0.1:9/index.json", timeout=3)["state"] == "error"


def test_a_failed_download_says_why_and_changes_nothing(app, zips, tmp_path):
    bai, inst = app
    url = _folder(zips, tmp_path, "1.1.0")
    res = bai.check(url)
    res["listing"] = dict(res["listing"], sha256="0" * 64)
    bai.STATE["check"] = res
    bai.start_download(blocking=True)
    assert "checksum" in bai.DL["error"] and not (inst / ai.NEW).exists()
    assert bai.STATE["check"]["state"] == "available"


def test_nothing_is_offered_for_a_company_pack_a_test_pack_or_no_install(app, zips, tmp_path, monkeypatch):
    bai, inst = app
    url = _folder(zips, tmp_path, "1.1.0")
    monkeypatch.setitem(bai.STATE, "company", {"folder": r"\\SERVER\share\Fresing Assets", "update": True, "badge": "IT"})
    assert bai.check(url)["state"] == "off" and "SERVER" in bai.check(url)["line"]
    assert bai.company_folder() == r"\\SERVER\share\Fresing Assets"
    monkeypatch.setitem(bai.STATE, "company", {"folder": "", "update": False, "badge": "IT"})
    assert bai.check(url) == {"state": "off", "line": ai.TEXT_COMPANY}
    monkeypatch.setitem(bai.STATE, "company", {"folder": "", "update": True, "badge": ""})
    monkeypatch.setenv(ap.ENV, str(tmp_path))
    assert bai.check(url)["line"] == ai.TEXT_ENV
    monkeypatch.delenv(ap.ENV)
    monkeypatch.setitem(bai.TEST, "install_dir", None)
    assert bai.check(url)["line"] == ai.TEXT_NOT_INSTALLED          # Blender as a module: not installed by Install.bat


def test_a_set_up_files_assets_key(tmp_path):
    from fresing_render.core import locations as L
    s = L.from_data({"format": L.FORMAT, "id": "acme", "level": "company",
                     "assets": {"folder": "Fresing Assets", "update": False, "use": False}})
    assert s.assets == {"folder": "Fresing Assets", "update": False}
    assert any("use" in n for n in s.notes)                          # owner's pick 8: there is no "use"
    assert s.to_data()["assets"] == {"folder": "Fresing Assets", "update": False}
    assert "assets" not in L.from_data({"format": L.FORMAT, "id": "b"}).to_data()
    bad = L.from_data({"format": L.FORMAT, "id": "c", "assets": "yes"})
    assert bad.assets == {} and bad.notes
    p = L.write_setup(str(tmp_path / "acme.frsetup"), s)
    assert L.read_setup(p).assets == {"folder": "Fresing Assets", "update": False}


def test_the_lines_draw_in_every_state(app, zips, tmp_path):
    import bpy
    from fresing_render.blender import ui_settings
    bai, inst = app
    url = _folder(zips, tmp_path, "1.1.0")
    for st in (bai.check(url), {"state": "none", "line": ai.TEXT_NONE}, {"state": "error", "line": "x"},
               {"state": "staged", "version": "1.1.0", "line": "y"}, {"state": "off", "line": "z"}):
        bai.STATE["check"] = st
        bai.draw(ui_settings._Any(), bpy.context)
        assert "updates" in ui_settings.draw_all(bpy.context)
    bai.DL.update(active=True, phase="download", done=5, total=10, version="1.1.0")
    bai.draw(ui_settings._Any(), bpy.context)
    bai.DL.update(active=False, error="Download failed: x")
    bai.draw(ui_settings._Any(), bpy.context)
    assert bai.about_line().startswith("Fresing assets pack")
