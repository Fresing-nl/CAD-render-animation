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
    res = ai.swap(str(inst), APP)
    assert res["state"] == "swapped" and res["version"] == "1.1.0"
    assert ai.installed_version(str(cur)) == "1.1.0"
    assert (cur / "my notes.txt").read_text() == "mine" and (cur / "materials" / "my_own.blend").exists()
    assert sorted(res["carried"]) == ["materials/my_own.blend", "my notes.txt"]
    assert not (inst / ai.NEW).exists() and not (inst / ai.OLD).exists() and not (cur / ai.READY).exists()
    assert ai.swap(str(inst), APP)["state"] == "none"


def test_an_own_file_with_a_name_the_new_pack_uses_is_kept_under_another(zips, tmp_path):
    inst, cur = _installed_with_staged(zips, tmp_path)
    data = json.loads((cur / "pack.json").read_text(encoding="utf-8"))
    del data["files"]["LICENSE-ASSETS.txt"]                           # the old pack did not list it: the user's file
    (cur / "pack.json").write_text(json.dumps(data), encoding="utf-8")
    (cur / "LICENSE-ASSETS.txt").write_text("my own text")
    res = ai.swap(str(inst), APP)
    assert res["state"] == "swapped" and res["carried"] == ["LICENSE-ASSETS (own).txt"] and not res["failed"]
    assert (cur / "LICENSE-ASSETS (own).txt").read_text() == "my own text"
    assert (cur / "LICENSE-ASSETS.txt").read_text() != "my own text"


def test_an_old_folder_whose_own_files_did_not_arrive_stays(zips, tmp_path, monkeypatch):
    inst, cur = _installed_with_staged(zips, tmp_path)
    (cur / "mine.txt").write_text("mine")
    real = shutil.copy2
    monkeypatch.setattr(shutil, "copy2", lambda *a, **k: (_ for _ in ()).throw(PermissionError(13, "locked")))
    res = ai.swap(str(inst), APP)
    assert res["state"] == "swapped" and res["failed"] == ["mine.txt"] and (inst / ai.OLD / "mine.txt").exists()
    monkeypatch.setattr(shutil, "copy2", real)
    assert ai.swap(str(inst), APP)["state"] == "none"                     # the next start carries them, then removes it
    assert (cur / "mine.txt").read_text() == "mine" and not (inst / ai.OLD).exists()


def test_swap_of_a_first_pack(zips, tmp_path):
    inst = tmp_path / "FresingRender"
    inst.mkdir()
    lst = listing(zips["1.0.0"])
    ai.stage(str(zips["1.0.0"] / lst["file"]), str(inst), lst, APP)
    assert ai.swap(str(inst), APP)["state"] == "swapped" and ai.installed_version(str(inst / ap.FOLDER)) == "1.0.0"


def test_swap_never_puts_back_an_older_pack(zips, tmp_path):
    inst = tmp_path / "FresingRender"
    inst.mkdir()
    unzip_to(zips["1.1.0"] / "FresingAssets-1.1.0.zip", inst)
    lst = listing(zips["1.0.0"])
    ai.stage(str(zips["1.0.0"] / lst["file"]), str(inst), lst, APP)
    assert ai.swap(str(inst), APP)["state"] == "dropped"
    assert ai.installed_version(str(inst / ap.FOLDER)) == "1.1.0" and not (inst / ai.NEW).exists()


def test_swap_removes_a_half_unpacked_or_unchecked_folder(zips, tmp_path):
    inst = tmp_path / "FresingRender"
    unzip_to(zips["1.0.0"] / "FresingAssets-1.0.0.zip", inst)
    (inst / ai.PART).mkdir()
    shutil.copytree(inst / ap.FOLDER, inst / ai.NEW)            # no READY mark: not a checked pack
    assert ai.swap(str(inst), APP)["state"] == "none"
    assert not (inst / ai.PART).exists() and not (inst / ai.NEW).exists()
    assert ai.installed_version(str(inst / ap.FOLDER)) == "1.0.0"


def test_swap_in_use_keeps_the_pack_and_tries_again_later(zips, tmp_path, monkeypatch):
    inst, cur = _installed_with_staged(zips, tmp_path)
    real = os.replace
    calls = []

    def refuse_second(a, b):
        calls.append((a, b))
        if str(a) == str(inst / ai.NEW):
            raise PermissionError(13, "The process cannot access the file")
        return real(a, b)
    monkeypatch.setattr(os, "replace", refuse_second)
    res = ai.swap(str(inst), APP)
    assert res["state"] == "later"
    monkeypatch.setattr(os, "replace", real)
    assert ai.installed_version(str(cur)) == "1.0.0" and ai.staged(str(inst)) == "1.1.0"
    assert ai.swap(str(inst), APP)["state"] == "swapped" and ai.installed_version(str(cur)) == "1.1.0"


# ---- task 0943: nothing of the user's is ever lost

@pytest.mark.parametrize("broken", ["{", "", '{"files": 3}', None])
def test_every_file_counts_as_own_when_the_list_cannot_be_read(tmp_path, broken):
    if broken is not None:
        (tmp_path / "pack.json").write_text(broken)
    (tmp_path / "x.txt").write_text("x")
    assert ai.own_files(str(tmp_path)) == ["x.txt"]


def test_a_swap_over_an_unreadable_list_keeps_what_the_new_pack_does_not_have(zips, tmp_path):
    inst, cur = _installed_with_staged(zips, tmp_path)
    (cur / "logo.png").write_bytes(b"mine")
    before = {f.read_bytes() for f in cur.rglob("*") if f.is_file() and f.name != "pack.json"}
    (cur / "pack.json").write_text("{")
    res = ai.swap(str(inst), APP)
    assert res["state"] == "swapped" and (cur / "logo.png").read_bytes() == b"mine" and "came along" in res["line"]
    assert before <= {f.read_bytes() for f in cur.rglob("*") if f.is_file()}
    same = json.loads((cur / "pack.json").read_text(encoding="utf-8"))["files"]
    assert "LICENSE-ASSETS.txt" in same and not (cur / "LICENSE-ASSETS (own).txt").exists()    # the same file: once


def test_two_own_files_that_want_the_same_name_both_arrive(zips, tmp_path):
    inst, cur = _installed_with_staged(zips, tmp_path)
    data = json.loads((cur / "pack.json").read_text(encoding="utf-8"))
    del data["files"]["LICENSE-ASSETS.txt"]
    (cur / "pack.json").write_text(json.dumps(data), encoding="utf-8")
    (cur / "LICENSE-ASSETS.txt").write_text("one")
    (cur / "LICENSE-ASSETS (own).txt").write_text("two")
    ai.swap(str(inst), APP)
    texts = [f.read_text(errors="replace") for f in cur.glob("LICENSE-ASSETS*.txt")]
    assert len(texts) == 3 and texts.count("one") == 1 and texts.count("two") == 1


def test_a_staged_pack_that_lost_a_file_never_replaces_the_one_in_use(zips, tmp_path):
    for hurt in (lambda f: f.unlink(), lambda f: f.write_bytes(b"x" * f.stat().st_size)):
        d = tmp_path / str(len(os.listdir(tmp_path)))
        d.mkdir()
        inst, cur = _installed_with_staged(zips, d)
        hurt(next((inst / ai.NEW).rglob("*.blend")))
        res = ai.swap(str(inst), APP)
        assert res["state"] == "damaged" and "1.1.0" in res["line"]
        assert ai.installed_version(str(cur)) == "1.0.0" and not ai.damage(str(cur), APP)
        assert not (inst / ai.NEW).exists() and not (inst / ai.OLD).exists()


@pytest.mark.parametrize("name", ["replace", "rename", "remove", "rmdir", "unlink", "mkdir"])
def test_a_swap_stopped_at_any_file_action_is_finished_at_the_next_start(zips, tmp_path, monkeypatch, name):
    """The PC goes off right before or right after the n-th call: afterwards one whole pack and both own files."""
    class Off(BaseException):
        pass
    n, runs = 0, 0
    while True:
        for after in (False, True):
            d = tmp_path / f"{n}{after}"
            d.mkdir()
            inst, cur = _installed_with_staged(zips, d)
            (cur / "mine").mkdir()
            (cur / "mine" / "notes.txt").write_text("mine")
            (cur / "logo.png").write_text("logo")
            real, calls = getattr(os, name), []

            def cut(*a, **k):
                calls.append(a)
                if len(calls) == n + 1 and not after:
                    raise Off
                out = real(*a, **k)
                if len(calls) == n + 1:
                    raise Off
                return out
            with monkeypatch.context() as m:
                m.setattr(os, name, cut)
                try:
                    ai.swap(str(inst), APP)
                    stopped = False
                except Off:
                    stopped = True
            runs += stopped
            for _ in range(2):
                assert ai.pending(str(inst)) or cur.exists()
                ai.swap(str(inst), APP)
            assert ai.installed_version(str(cur)) == "1.1.0" and not ai.damage(str(cur), APP), (n, after)
            assert sorted(ai.own_files(str(cur))) == ["logo.png", "mine/notes.txt"], (n, after)
            assert (cur / "mine" / "notes.txt").read_text() == "mine" and sorted(os.listdir(inst)) == [ap.FOLDER]
            shutil.rmtree(d)
        if not stopped:
            break
        n += 1 if n < 6 else 7
    assert runs or name in ("rename", "mkdir", "rmdir", "remove", "unlink")


def test_a_pack_file_the_user_changed_comes_along(zips, tmp_path):
    inst, cur = _installed_with_staged(zips, tmp_path)
    f = next(cur.rglob("*.blend"))
    rel = f.relative_to(cur).as_posix()
    f.write_bytes(b"x" * f.stat().st_size)                              # the same size, another content
    assert ai.own_files(str(cur)) == [rel]
    ai.swap(str(inst), APP)
    assert f.with_name(f.stem + " (own).blend").read_bytes().strip(b"x") == b"" and not ai.damage(str(cur), APP)


@pytest.mark.parametrize("broken", [False, True])
def test_a_file_put_into_a_waiting_pack_that_is_thrown_away_goes_to_the_pack_in_use(zips, tmp_path, broken):
    inst, cur = _installed_with_staged(zips, tmp_path)
    (inst / ai.NEW / "mine.png").write_text("mine")
    if broken:
        (inst / ai.NEW / "pack.json").write_text("{")
    else:
        next((inst / ai.NEW).rglob("*.blend")).write_bytes(b"damaged")
    res = ai.swap(str(inst), APP)
    assert res["state"] == ("none" if broken else "damaged") and (cur / "mine.png").read_text() == "mine"
    assert not (inst / ai.NEW).exists() and not ai.damage(str(cur), APP)
    # task 0960: a file that is not as the list says may be the user's: it comes along beside the pack's own
    assert len([f for f in ai.own_files(str(cur)) if "(own)" in f]) == (0 if broken else 1)


def test_files_in_a_waiting_pack_go_along_when_a_newer_one_is_unpacked(zips, tmp_path):
    inst = tmp_path / "FresingRender"
    inst.mkdir()
    for v, own in (("1.0.0", None), ("1.1.0", "mine.png")):              # no pack in use, twice an update that waits
        if own:
            (inst / ai.NEW / own).write_text("mine")
        lst = listing(zips[v])
        ai.stage(str(zips[v] / lst["file"]), str(inst), lst, APP)
        assert sorted(os.listdir(inst)) == [ai.NEW] and not (inst / ai.NEW / ai.UNPACKING).exists()
    assert (inst / ai.NEW / "mine.png").read_text() == "mine"
    assert ai.swap(str(inst), APP)["state"] == "swapped" and (inst / ap.FOLDER / "mine.png").read_text() == "mine"


def test_a_short_refusal_and_a_read_only_part_are_no_reason_to_stay(zips, tmp_path, monkeypatch):
    inst, cur = _installed_with_staged(zips, tmp_path)
    (cur / "mine.txt").write_text("mine")
    os.chmod(cur / "mine.txt", 0o444)
    part = inst / ai.NEW / ("mine.txt" + ai.COPYING)                    # left by a carry that was cut off
    part.write_text("mi")
    os.chmod(part, 0o444)
    real, refused = {n: getattr(os, n) for n in ("rename", "replace")}, []

    def once(name):
        def call(*a, **k):
            if (name, a[0]) not in refused:
                refused.append((name, a[0]))
                raise PermissionError(13, "a virus scan")
            return real[name](*a, **k)
        return call
    for n in real:
        monkeypatch.setattr(os, n, once(n))
    res = ai.swap(str(inst), APP)
    assert res["state"] == "swapped" and len(refused) == 3
    assert (cur / "mine.txt").read_text() == "mine" and os.listdir(inst) == [ap.FOLDER]


@pytest.mark.skipif(sys.platform == "win32", reason="links need a right of their own on Windows")
def test_a_link_in_the_pack_folder_moves_along_and_is_never_entered(zips, tmp_path):
    inst, cur = _installed_with_staged(zips, tmp_path)
    out = tmp_path / "library"
    out.mkdir()
    (out / "a.blend").write_text("a")
    os.symlink(out, cur / "my library")
    ai.swap(str(inst), APP)
    assert os.path.islink(cur / "my library") and (out / "a.blend").read_text() == "a" and not (inst / ai.OLD).exists()


def test_cancel_while_every_file_is_checked_stages_nothing(zips, tmp_path):
    lst = listing(zips["1.1.0"])
    seen = []
    with pytest.raises(ai.StageError, match="stopped"):
        ai.stage(str(zips["1.1.0"] / lst["file"]), str(tmp_path), lst, APP,
                 progress=lambda done, total: seen.append(done), should_stop=lambda: bool(seen))
    assert seen and not os.listdir(tmp_path)


def test_two_programs_that_stage_the_same_pack_do_not_disturb_each_other(zips, tmp_path, monkeypatch):
    lst = listing(zips["1.1.0"])
    z = str(zips["1.1.0"] / lst["file"])
    done = []

    def second(*_):                                  # in the middle of the first one's check: another program stages it
        if not done:
            done.append(1)
            with monkeypatch.context() as m:
                m.setattr(os, "getpid", lambda: 424242)
                ai.stage(z, str(tmp_path), lst, APP)
    ai.stage(z, str(tmp_path), lst, APP, progress=second)
    assert done and ai.staged(str(tmp_path)) == "1.1.0" and os.listdir(tmp_path) == [ai.NEW]
    assert not ai.damage(str(tmp_path / ai.NEW), APP)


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
    monkeypatch.setitem(bai.TEST, "online", True)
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


def test_the_app_finishes_a_swap_that_was_stopped(app, zips, tmp_path):
    bai, inst = app
    cur = unzip_to(zips["1.0.0"] / "FresingAssets-1.0.0.zip", inst)
    (cur / "mine.txt").write_text("mine")
    os.replace(cur, inst / ai.OLD)                                      # … and the PC went off
    bai.swap_at_start()
    assert bai.installed() == "1.0.0" and (cur / "mine.txt").read_text() == "mine" and not (inst / ai.OLD).exists()


def test_nothing_is_fetched_once_online_access_is_off(app, zips, tmp_path, monkeypatch):
    bai, inst = app
    unzip_to(zips["1.0.0"] / "FresingAssets-1.0.0.zip", inst)
    folder = _folder(zips, tmp_path, "1.1.0")
    offer = bai.check(folder)
    fetched = []
    monkeypatch.setattr(bai.core_updates, "download", lambda *a, **k: fetched.append(a))
    bai.STATE["check"] = offer
    monkeypatch.setitem(bai.TEST, "online", False)                      # switched off after the offer
    assert bai.start_download(blocking=True) == bai.TEXT_OFFLINE and not fetched and not bai.DL.get("active")
    answers = [True, False]                                             # … and between the press and the first byte
    monkeypatch.setattr(bai, "online", lambda: answers.pop(0))
    assert bai.start_download(blocking=True) == "" and bai.DL["error"] == bai.TEXT_OFFLINE and not fetched
    # each request asks by itself, a redirect too (task 0973)
    asked = []
    monkeypatch.setattr(bai, "online", lambda: len(asked) == 0)
    monkeypatch.setattr(bai.core_updates, "download", lambda *a, allowed, **k: (asked.append(1), core_ask(allowed)))
    monkeypatch.setattr(bai.core_updates, "fetch_json", lambda *a, allowed, **k: (asked.append(1), core_ask(allowed)))
    core_ask = bai.core_updates._ask_first
    assert bai.start_download(blocking=True) == "" and bai.DL["error"] == bai.TEXT_OFFLINE
    asked.clear()
    assert bai.check(folder)["line"] == bai.TEXT_OFFLINE and asked
    monkeypatch.undo()
    import bpy
    assert bai.TEST["online"] is None and bai.online() == bool(bpy.app.online_access)


def test_a_download_leaves_another_programs_files_alone(app, zips, tmp_path):
    bai, inst = app
    offer = bai.check(_folder(zips, tmp_path, "1.1.0"))
    folder = bai.download_dir()
    os.makedirs(folder)
    fresh, stale = os.path.join(folder, "FresingAssets-1.1.0-7.zip.part"), os.path.join(folder, "FresingAssets-1.0.0.zip")
    for p in (fresh, stale):
        open(p, "w").close()
    os.utime(stale, (1, 1))
    bai.STATE["check"] = offer
    assert bai.start_download(blocking=True) == "" and not bai.DL["error"]
    assert os.listdir(folder) == [os.path.basename(fresh)] and ai.staged(str(inst)) == "1.1.0"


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
