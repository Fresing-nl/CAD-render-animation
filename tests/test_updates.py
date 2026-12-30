"""Updates from GitHub without Blender: versions, listing, changelog, download, the update helper (task 0020)."""

from __future__ import annotations

import hashlib
import json
import os
import pathlib
import subprocess
import sys
import textwrap
import time
import zipfile

import pytest

from fresing_render import __version__, update_helper
from fresing_render.core import updates as U

ROOT = pathlib.Path(__file__).resolve().parents[1]


# ---- versions ----------------------------------------------------------------------------

def test_version_order():
    assert U.is_newer("0.2.14", "0.2.13")
    assert U.is_newer("0.10.0", "0.9.9")                  # numbers, not text
    assert U.is_newer("1.0", "0.99.99")
    assert not U.is_newer("0.2.13", "0.2.13")
    assert not U.is_newer("0.3", "0.3.0")                 # 0.3 == 0.3.0
    assert U.is_newer("0.2.14", "0.2.14-rc.1")            # a release is newer than its pre-release
    assert U.is_newer("0.2.14-rc.1", "0.2.13")
    assert U.is_newer("v0.2.14", "0.2.13")                # tag names
    assert U.is_newer("0.0.1", "nonsense")                # unreadable sorts lowest


# ---- listing -----------------------------------------------------------------------------

def _item(version, platforms=("windows-x64",), lo="5.2.0", hi="5.3.0", url=None):
    return {"id": "fresing_render", "version": version, "platforms": list(platforms), "blender_version_min": lo,
            "blender_version_max": hi, "archive_url": url or f"./fresing_render-{version}.zip",
            "archive_size": 3, "archive_hash": "sha256:" + "ab" * 32}


def test_pick_package_filters_platform_and_blender():
    index = {"data": [_item("0.2.14"), _item("0.2.15", platforms=("linux-x64",)),
                      _item("0.3.0", lo="5.3.0", hi="5.4.0"), {"id": "other", "version": "9.0.0"}]}
    best, newest = U.pick_package(index, platform_name="windows-x64", blender_version=(5, 2, 3))
    assert best["version"] == "0.2.14"
    assert newest["version"] == "0.3.0"                    # exists, but needs a newer Blender
    best, _ = U.pick_package(index, platform_name="linux-x64", blender_version=(5, 2, 3))
    assert best["version"] == "0.2.15"
    best, _ = U.pick_package(index, platform_name="windows-x64", blender_version=(5, 3, 1))
    assert best["version"] == "0.3.0"
    assert U.pick_package({}, platform_name="windows-x64") == (None, None)


def test_archive_url_relative_and_absolute():
    idx = "https://github.com/a/b/releases/latest/download/index.json"
    assert U.archive_url(idx, "./fresing_render-1.zip") == "https://github.com/a/b/releases/latest/download/fresing_render-1.zip"
    assert U.archive_url("https://x/repo/", "./z.zip") == "https://x/repo/z.zip"
    assert U.archive_url("https://x/repo", "./z.zip") == "https://x/repo/z.zip"
    assert U.archive_url(idx, "https://y/z.zip") == "https://y/z.zip"
    assert U.sibling_url("file:///C:/share/index.json", "changelog.json") == "file:///C:/share/changelog.json"
    assert U.sha256_of({"archive_hash": "sha256:ABC"}) == "abc"
    assert U.sha256_of({}) == ""


def test_release_page():
    assert U.release_page("0.2.14", U.DEFAULT_INDEX_URL) == U.RELEASES_PAGE + "/tag/v0.2.14"
    assert U.release_page("", U.DEFAULT_INDEX_URL) == U.RELEASES_PAGE
    assert U.release_page("0.2.14", "file:///srv/fresing/index.json") == "file:///srv/fresing/"


def test_release_page_for_the_old_and_new_address():
    """Task 0384: an app installed before the move keeps the old address in its settings file (Install.bat
    -UpdateUrl) – both addresses give the release page under the new one; nothing else is taken for ours."""
    from fresing_render.core import repo
    old = "https://github.com/smholte/CAD-render-animation/releases/latest/download/index.json"
    new = f"https://github.com/{repo.OWNER}/CAD-render-animation/releases/latest/download/index.json"
    assert U.DEFAULT_INDEX_URL == new and U.REPO == f"{repo.OWNER}/CAD-render-animation" != "smholte/CAD-render-animation"
    for url in (old, new, old.upper()):
        assert U.release_page("0.2.14", url) == U.RELEASES_PAGE + "/tag/v0.2.14"
    other = "https://github.com/someone/CAD-render-animation-fork/releases/latest/download/index.json"
    assert U.release_page("0.2.14", other) == U.sibling_url(other, "")


# ---- changelog ---------------------------------------------------------------------------

def test_parse_changelog_of_this_repository():
    entries = U.parse_changelog((ROOT / "CHANGELOG.md").read_text(encoding="utf-8"))
    assert entries[0]["version"] == __version__, "the newest CHANGELOG entry must be the version being built"
    versions = [e["version"] for e in entries]
    assert len(versions) == len(set(versions)) >= 10
    assert all(U.is_newer(a, b) for a, b in zip(versions, versions[1:])), "newest first"
    for e in entries:
        assert e["date"] and e["text"], e["version"]
        assert "Commit `" not in e["text"]                # developers' line left out


def test_changelog_text_and_whats_new():
    md = textwrap.dedent("""\
        # Changelog

        Intro text.

        ## 0.2.15 – 6 Nov 2026 – updates in the app (task 0020)

        Commit `abc1234`.

        Panel 1
        - **Update now** in the Fresing tab: saves, closes, updates
          and opens again.
        - Uses `index.json` from [GitHub](https://github.com).

        **Once by hand:** run this installer once
        over the old version.

        ## 0.2.14 – 5 Nov 2026 – something

        - A thing.

        ## 0.2.13 – 5 Nov 2026

        - Older.
        """)
    entries = U.parse_changelog(md)
    assert [e["version"] for e in entries] == ["0.2.15", "0.2.14", "0.2.13"]
    assert entries[0]["date"] == "6 Nov 2026" and entries[0]["title"] == "updates in the app (task 0020)"
    assert entries[2]["title"] == ""
    picked = U.changes_between(entries, "0.2.13", "0.2.15")
    assert [e["version"] for e in picked] == ["0.2.15", "0.2.14"]
    paras = U.whats_new_paragraphs(picked)
    assert paras[0][0] == "0.2.15 – updates in the app (task 0020)"
    assert paras[0][1] == ["Panel 1", "• Update now in the Fresing tab: saves, closes, updates and opens again.",
                           "• Uses index.json from GitHub.", "Once by hand: run this installer once over the old version."]


# ---- check (file:// addresses work like https://) -------------------------------------------

def _make_repo(tmp_path, items, changelog=None):
    repo = tmp_path / "repo"
    repo.mkdir(exist_ok=True)
    (repo / "index.json").write_text(json.dumps({"version": "v1", "blocklist": [], "data": items}), encoding="utf-8")
    if changelog is not None:
        (repo / "changelog.json").write_text(json.dumps({"versions": changelog}), encoding="utf-8")
    return repo, (repo / "index.json").as_uri()


def test_check_available_with_whats_new(tmp_path):
    log = [{"version": "0.2.16", "date": "7 Nov 2026", "title": "", "text": "- c"},
           {"version": "0.2.15", "date": "6 Nov 2026", "title": "", "text": "- b"},
           {"version": "0.2.14", "date": "5 Nov 2026", "title": "", "text": "- a"}]
    repo, url = _make_repo(tmp_path, [_item("0.2.15"), _item("0.2.14")], log)
    res = U.check(url, "0.2.14", (5, 2, 3), platform_name="windows-x64")
    assert res["state"] == "available" and res["version"] == "0.2.15"
    assert res["url"] == (repo / "fresing_render-0.2.15.zip").as_uri()
    assert res["sha256"] == "ab" * 32 and res["size"] == 3
    assert [c["version"] for c in res["changes"]] == ["0.2.15"] and res["date"] == "6 Nov 2026"


def test_check_none_needs_installer_and_errors(tmp_path):
    _repo, url = _make_repo(tmp_path, [_item("0.2.14")])          # no changelog.json: still fine
    assert U.check(url, "0.2.14", (5, 2, 3), platform_name="windows-x64")["state"] == "none"
    assert U.check(url, "0.2.15", (5, 2, 3), platform_name="windows-x64")["state"] == "none"   # newer installed
    res = U.check(url, "0.2.13", (5, 2, 3), platform_name="windows-x64")
    assert res["state"] == "available" and res["changes"] == []
    _repo, url = _make_repo(tmp_path, [_item("0.3.0", lo="5.3.0", hi="5.4.0")])
    res = U.check(url, "0.2.14", (5, 2, 3), platform_name="windows-x64")
    assert res["state"] == "needs_installer" and res["version"] == "0.3.0"
    res = U.check((tmp_path / "nothing" / "index.json").as_uri(), "0.2.14", (5, 2, 3))
    assert res["state"] == "error" and "could not reach" in res["message"]
    (tmp_path / "bad.json").write_text("<html>not json", encoding="utf-8")
    res = U.check((tmp_path / "bad.json").as_uri(), "0.2.14", (5, 2, 3))
    assert res["state"] == "error" and res["message"] == "the update listing could not be read"
    _repo, url = _make_repo(tmp_path, [{"id": "else", "version": "1.0.0"}])
    assert "no Fresing Render" in U.check(url, "0.2.14", (5, 2, 3))["message"]


def test_describe_http_errors():
    import socket
    import urllib.error
    assert "HTTP 404" in U.describe_error(urllib.error.HTTPError("u", 404, "nf", {}, None))
    assert "HTTP 503" in U.describe_error(urllib.error.HTTPError("u", 503, "x", {}, None))
    assert "time-out" in U.describe_error(urllib.error.URLError(socket.timeout()))
    assert "time-out" in U.describe_error(TimeoutError())


# ---- download ------------------------------------------------------------------------------

def test_download_checks_size_and_checksum(tmp_path):
    src = tmp_path / "src.zip"
    data = os.urandom(3 * (1 << 20) + 17)
    src.write_bytes(data)
    sha = hashlib.sha256(data).hexdigest()
    seen = []
    dest = tmp_path / "dl" / "got.zip"
    U.download(src.as_uri(), str(dest), size=len(data), sha256=sha, progress=lambda d, t: seen.append((d, t)))
    assert dest.read_bytes() == data and seen[-1] == (len(data), len(data)) and len(seen) >= 3
    with pytest.raises(U.DownloadError, match="damaged"):
        U.download(src.as_uri(), str(tmp_path / "x.zip"), sha256="00" * 32)
    with pytest.raises(U.DownloadError, match="incomplete"):
        U.download(src.as_uri(), str(tmp_path / "y.zip"), size=len(data) + 1)
    with pytest.raises(U.DownloadError, match="stopped"):
        U.download(src.as_uri(), str(tmp_path / "z.zip"), should_stop=lambda: True)
    assert not list(tmp_path.glob("*.part")) and not (tmp_path / "x.zip").exists()


# ---- address ------------------------------------------------------------------------------

def test_update_address_order(tmp_path):
    assert U.index_url_from(str(tmp_path), env={}) == (U.DEFAULT_INDEX_URL, "GitHub")
    (tmp_path / U.URL_FILE).write_bytes(b"\xef\xbb\xbf" + json.dumps({"url": "file://SRV/share/index.json"}).encode())
    url, src = U.index_url_from(str(tmp_path), env={})                   # PowerShell writes a BOM
    assert url == "file://SRV/share/index.json" and src.endswith(U.URL_FILE)
    url, src = U.index_url_from(str(tmp_path), env={U.URL_ENV: "https://x/index.json"})
    assert url == "https://x/index.json" and U.URL_ENV in src
    # task 0944: set, but it cannot be read now – never GitHub instead (more: test_update_end_0944.py)
    (tmp_path / U.URL_FILE).write_text("{broken", encoding="utf-8")
    assert U.index_url_from(str(tmp_path), env={}) == ("", str(tmp_path / U.URL_FILE))


# ---- update helper ------------------------------------------------------------------------

FAKE_BLENDER = r'''#!{python}
# Stands in for "blender --command extension install-file -r REPO -e ZIP" (tests only).
import os, sys, zipfile, shutil
args = sys.argv[1:]
assert args[:3] == ["--command", "extension", "install-file"], args
log = os.environ["FAKE_BLENDER_LOG"]
open(log, "a").write(" ".join(args) + "\n")
if os.environ.get("FAKE_BLENDER_FAIL"):
    print("Error: could not install")
    sys.exit(3)
if os.environ.get("FAKE_BLENDER_BREAK"):      # Blender's own installer removed the old folder, then the swap failed
    shutil.rmtree(os.environ["FAKE_EXT_DIR"], ignore_errors=True)
    print("Error: could not rename the new folder in (in use by another process)")
    sys.exit(1)
ext_dir = os.environ["FAKE_EXT_DIR"]
tmp = ext_dir + "@"
shutil.rmtree(tmp, ignore_errors=True)
with zipfile.ZipFile(args[-1]) as zf:
    zf.extractall(tmp)
shutil.rmtree(ext_dir, ignore_errors=True)
os.rename(tmp, ext_dir)
print("Installed")
'''


def _ext_zip(path, version, template_text):
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("blender_manifest.toml", f'id = "fresing_render"\nversion = "{version}"\n')
        zf.writestr("__init__.py", f'__version__ = "{version}"\n')
        zf.writestr(f"{update_helper.TEMPLATE_FILES_DIR}/__init__.py", template_text)
        zf.writestr(f"{update_helper.TEMPLATE_FILES_DIR}/splash.png", b"png")
    return str(path)


@pytest.fixture()
def helper_env(tmp_path, monkeypatch):
    if sys.platform == "win32":
        pytest.skip("the fake Blender is a script with a #! line")
    fake = tmp_path / "blender"
    fake.write_text(FAKE_BLENDER.replace("{python}", sys.executable), encoding="utf-8")
    fake.chmod(0o755)
    ext_dir = tmp_path / "extensions" / "user_default" / "fresing_render"
    ext_dir.mkdir(parents=True)
    (ext_dir / "blender_manifest.toml").write_text('version = "0.2.14"\n', encoding="utf-8")
    tdir = tmp_path / "templates" / "fresing_render"
    tdir.mkdir(parents=True)
    (tdir / "__init__.py").write_text("# old template\n", encoding="utf-8")
    (tdir / "splash.png").write_bytes(b"png")
    (tdir / "__pycache__").mkdir()
    monkeypatch.setenv("FAKE_BLENDER_LOG", str(tmp_path / "fake.log"))
    monkeypatch.setenv("FAKE_EXT_DIR", str(ext_dir))
    marker = tmp_path / "restarted.txt"
    plan = {"blender": str(fake), "wait_pid": 0, "zip": _ext_zip(tmp_path / "dl.zip", "0.2.15", "# new template\n"),
            "expected_version": "0.2.15", "old_version": "0.2.14", "repo": "user_default", "ext_dir": str(ext_dir),
            "template_dir": str(tdir),
            "restart": [sys.executable, "-c", f"open({str(marker)!r}, 'w').write('again')"],
            "status_file": str(tmp_path / "cfg" / "status.json"), "log_file": str(tmp_path / "update.log")}
    return plan, marker


def _status(plan):
    return json.loads(pathlib.Path(plan["status_file"]).read_text(encoding="utf-8"))


def _wait_for(path, seconds=20):
    end = time.time() + seconds
    while time.time() < end and not pathlib.Path(path).exists():
        time.sleep(0.05)
    return pathlib.Path(path).exists()


def test_helper_installs_copies_template_and_restarts(helper_env, tmp_path):
    plan, marker = helper_env
    assert update_helper.run(plan)
    st = _status(plan)
    assert st["ok"] and st["installed"] == "0.2.15" and st["message"] == "Updated to 0.2.15."
    assert update_helper.installed_version(plan["ext_dir"]) == "0.2.15"
    tdir = pathlib.Path(plan["template_dir"])
    assert (tdir / "__init__.py").read_text() == "# new template\n"
    assert not (tdir / "__pycache__").exists()                     # old compiled template gone
    assert not os.path.exists(plan["zip"])                          # download cleaned up
    assert "install-file -r user_default -e" in (tmp_path / "fake.log").read_text()
    assert _wait_for(marker)
    assert "OK: Updated to 0.2.15." in pathlib.Path(plan["log_file"]).read_text()


def test_helper_failure_keeps_old_version_and_still_restarts(helper_env, monkeypatch):
    plan, marker = helper_env
    monkeypatch.setenv("FAKE_BLENDER_FAIL", "1")
    plan["retry_waits"] = [0.1, 0.1]
    assert not update_helper.run(plan)
    st = _status(plan)
    assert not st["ok"] and "exit code 3" in st["message"] and st["installed"] == "0.2.14"
    assert pathlib.Path(plan["template_dir"], "__init__.py").read_text() == "# old template\n"
    assert os.path.exists(plan["zip"])                              # kept for a look in the log
    assert _wait_for(marker)


def test_helper_wrong_version_after_install(helper_env, tmp_path):
    plan, _marker = helper_env
    plan["expected_version"] = "0.2.16"                             # the zip holds 0.2.15
    plan["retry_waits"] = [0.1, 0.1, 0.1]
    t0 = time.time()
    assert not update_helper.run(plan)
    assert "instead of 0.2.16" in _status(plan)["message"]
    assert (tmp_path / "fake.log").read_text().count("install-file") == 4     # tried four times
    assert time.time() - t0 < 30


def test_helper_waits_for_the_app_to_close(helper_env):
    plan, _marker = helper_env
    app = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(1.5)"])
    plan["wait_pid"] = app.pid
    t0 = time.time()
    assert update_helper.run(plan)
    assert time.time() - t0 >= 1.4
    app.wait()


def test_helper_gives_up_when_the_app_stays_open(helper_env, tmp_path):
    plan, marker = helper_env
    app = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
    try:
        plan.update(wait_pid=app.pid, wait_seconds=0.5)
        assert not update_helper.run(plan)
        assert "did not close" in _status(plan)["message"]
        assert not (tmp_path / "fake.log").exists()                 # nothing installed
        assert not marker.exists()                                  # the app is still open: no second one
    finally:
        app.kill()
        app.wait()


def test_helper_main_with_plan_file_and_crash(helper_env, tmp_path):
    plan, marker = helper_env
    plan_file = tmp_path / "plan.json"
    plan_file.write_text(json.dumps(plan), encoding="utf-8")
    # as the app starts it: a copy of the helper outside the extension, Python in isolated mode
    copy = tmp_path / "run" / "update_helper.py"
    copy.parent.mkdir()
    copy.write_bytes(pathlib.Path(update_helper.__file__).read_bytes())
    proc = subprocess.run([sys.executable, "-I", str(copy), str(plan_file)], capture_output=True, text=True,
                          timeout=60, env=dict(os.environ))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert _status(plan)["ok"]
    # a plan without the needed fields: a status that says so, and the app still starts again
    assert _wait_for(marker)
    marker.unlink()
    bad = dict(plan)
    del bad["zip"]
    plan_file.write_text(json.dumps(bad), encoding="utf-8")
    assert update_helper.main([str(plan_file)]) == 1
    assert not _status(plan)["ok"] and "error" in _status(plan)["message"]
    assert _wait_for(marker)


def test_copy_template_only_what_differs(tmp_path):
    src, dst = tmp_path / "src", tmp_path / "dst"
    src.mkdir()
    (src / "__init__.py").write_text("new", encoding="utf-8")
    (src / "splash.png").write_bytes(b"same")
    (src / "x.pyc").write_bytes(b"compiled")
    assert update_helper.copy_template(str(src), str(dst)) == ["__init__.py", "splash.png"]
    assert update_helper.copy_template(str(src), str(dst)) == []
    assert not (dst / "x.pyc").exists()
    assert update_helper.copy_template(str(tmp_path / "missing"), str(dst)) == []


def test_pid_alive():
    assert update_helper.pid_alive(os.getpid())
    p = subprocess.Popen([sys.executable, "-c", "pass"])
    p.wait()
    assert not update_helper.pid_alive(p.pid)
    assert not update_helper.pid_alive(0)


# ---- the build puts the template and the changelog inside the extension ---------------------

def test_stage_extension_contents(tmp_path):
    pytest.importorskip("markdown")
    sys.path.insert(0, str(ROOT / "tools"))
    import build_release
    stage = tmp_path / "stage" / "fresing_render"
    build_release.stage_extension(str(stage), template_src=str(ROOT / "tests" / "data" / "old_app_template"),
                                  version="0.0.1")
    assert (stage / update_helper.TEMPLATE_FILES_DIR / "splash.png").is_file()      # taken from the current one
    assert "user_guide" not in (stage / update_helper.TEMPLATE_FILES_DIR / "__init__.py").read_text(encoding="utf-8")
    assert '__version__ = "0.0.1"' in (stage / "__init__.py").read_text(encoding="utf-8")
    assert 'version = "0.0.1"' in (stage / "blender_manifest.toml").read_text(encoding="utf-8")
    assert 'schema_version = "1.0.0"' in (stage / "blender_manifest.toml").read_text(encoding="utf-8")
    log = json.loads((stage / "changelog.json").read_text(encoding="utf-8"))
    assert log["versions"][0]["version"] == __version__
    assert (stage / "guide" / "user_guide.html").is_file()
    stage2 = tmp_path / "stage2" / "fresing_render"
    build_release.stage_extension(str(stage2))
    assert (stage2 / update_helper.TEMPLATE_FILES_DIR / "__init__.py").read_bytes() == \
        (ROOT / "app_template" / "fresing_render" / "__init__.py").read_bytes()
    assert '__version__ = "' + __version__ in (stage2 / "__init__.py").read_text(encoding="utf-8")


def test_update_repo_with_full_download_address(tmp_path):
    pytest.importorskip("bpy")
    sys.path.insert(0, str(ROOT / "tools"))
    import build_release
    import test_install_linux
    tool = test_install_linux.blender_ext_tool()
    stage = tmp_path / "stage" / "fresing_render"
    build_release.stage_extension(str(stage))
    man = (stage / "blender_manifest.toml").read_text(encoding="utf-8")
    import re
    (stage / "blender_manifest.toml").write_text(re.sub(r"wheels = \[[^\]]*\]", "wheels = []", man, flags=re.S),
                                                 encoding="utf-8")
    subprocess.check_call([sys.executable, tool, "build", "--source-dir", str(stage), "--output-dir", str(tmp_path)])
    ext_zip = next(tmp_path.glob("fresing_render-*.zip"))
    with zipfile.ZipFile(ext_zip) as zf:
        names = zf.namelist()
    assert f"{update_helper.TEMPLATE_FILES_DIR}/__init__.py" in names and "changelog.json" in names
    base = f"https://github.com/{U.REPO}/releases/download/v{__version__}"
    repo = tmp_path / "repo"
    build_release.write_update_repo(str(repo), str(ext_zip), tool, base_url=base)
    index = json.loads((repo / "index.json").read_text(encoding="utf-8"))
    item = index["data"][0]
    assert item["archive_url"] == f"{base}/{ext_zip.name}"
    assert item["archive_hash"] == "sha256:" + hashlib.sha256(ext_zip.read_bytes()).hexdigest()
    assert item["permissions"]["network"]
    assert json.loads((repo / "changelog.json").read_text(encoding="utf-8"))["versions"][0]["version"] == __version__
    # what the app reads from it
    best, _ = U.pick_package(index, platform_name="windows-x64", blender_version=(5, 2, 3))
    assert best["version"] == __version__ and U.archive_url(U.DEFAULT_INDEX_URL, best["archive_url"]) == item["archive_url"]


# ---- the release job ------------------------------------------------------------------------

def test_release_plan():
    sys.path.insert(0, str(ROOT / "tools"))
    import release_tools
    v = release_tools.manifest_version()
    assert v == __version__
    assert release_tools.plan("refs/heads/main", "7", False, exists=lambda tag: False) == \
        {"version": v, "tag": f"v{v}", "prerelease": "false", "publish": "true"}
    assert release_tools.plan("refs/heads/main", "7", False, exists=lambda tag: True)["publish"] == "false"
    assert release_tools.plan("refs/heads/task/x", "42", True, exists=lambda tag: True) == \
        {"version": v, "tag": f"v{v}-rehearsal.42", "prerelease": "true", "publish": "true"}
    assert release_tools.plan("refs/heads/task/x", "42", False)["publish"] == "false"


def test_release_files_and_text(tmp_path):
    sys.path.insert(0, str(ROOT / "tools"))
    import release_tools
    repo = tmp_path / "listing"
    repo.mkdir()
    (repo / f"fresing_render-{__version__}.zip").write_bytes(b"zip")
    (repo / "index.json").write_text(json.dumps({"version": "v1", "data": [
        {"id": "fresing_render", "version": __version__, "archive_url": f"./fresing_render-{__version__}.zip"}]}))
    (repo / "changelog.json").write_text(json.dumps({"versions": []}))
    files = release_tools.prepare(str(repo), str(tmp_path / "out"), f"v{__version__}-rehearsal.3")
    assert files == [f"fresing_render-{__version__}.zip", "index.json", "changelog.json"]
    index = json.loads((tmp_path / "out" / "index.json").read_text())
    assert index["data"][0]["archive_url"] == f"./fresing_render-{__version__}.zip"      # beside it (task 0790)
    notes = (tmp_path / "out" / "notes.md").read_text(encoding="utf-8")
    assert "Update now" in notes and f"FresingRender-{__version__}-windows.zip" in notes
    entry = U.parse_changelog((ROOT / "CHANGELOG.md").read_text(encoding="utf-8"))[0]
    assert entry["text"].splitlines()[0] in notes


# ---- review findings (task 0020) ----------------------------------------------------------------

def test_local_paths_of_update_addresses():
    lp = U.local_path
    assert lp("https://github.com/x/index.json") == ""
    assert lp("file:///C:/Fresing/update%20listing%20%C3%A9/index.json", windows=True) == \
        "C:\\Fresing\\update listing é\\index.json"
    assert lp("file://SERVER/share/fresing/index.json", windows=True) == "\\\\SERVER\\share\\fresing\\index.json"
    assert lp("file:////SERVER/share/index.json", windows=True) == "\\\\SERVER\\share\\index.json"
    assert lp("file://localhost/C:/x/index.json", windows=True) == "C:\\x\\index.json"
    assert lp("\\\\SERVER\\share\\index.json", windows=True) == "\\\\SERVER\\share\\index.json"     # plain paths
    assert lp("C:\\x\\index.json", windows=True) == "C:\\x\\index.json"
    assert lp("file:///srv/fresing/index.json", windows=False) == "/srv/fresing/index.json"
    assert U.archive_url("\\\\SERVER\\share\\index.json", "./z.zip") == "\\\\SERVER\\share\\z.zip"


def test_check_and_download_from_a_plain_path(tmp_path):
    data = b"zipdata"
    (tmp_path / "fresing_render-9.0.0.zip").write_bytes(data)
    item = _item("9.0.0")
    item.update(archive_size=len(data), archive_hash="sha256:" + hashlib.sha256(data).hexdigest())
    (tmp_path / "index.json").write_bytes(b"\xef\xbb\xbf" + json.dumps({"data": [item]}).encode())   # with a BOM
    res = U.check(str(tmp_path / "index.json"), "0.2.15", (5, 2, 3), platform_name="windows-x64")
    assert res["state"] == "available" and res["url"] == str(tmp_path / "fresing_render-9.0.0.zip")
    U.download(res["url"], str(tmp_path / "dl" / "x.zip"), size=res["size"], sha256=res["sha256"])
    assert (tmp_path / "dl" / "x.zip").read_bytes() == data
    assert "could not reach" in U.check(str(tmp_path / "nope" / "index.json"), "0.2.15")["message"]


def test_helper_survives_a_console_that_cannot_print_every_character(helper_env, tmp_path, monkeypatch):
    """Blocker found in the review: a hidden console's code page cannot print '–' or 'é'; printing raised,
    the error handler marked a good update as failed and started the app a second time."""
    import io
    plan, marker = helper_env
    count = tmp_path / "starts.txt"
    plan["restart"] = [sys.executable, "-c", f"open({str(count)!r}, 'a').write('x')", "Kraan – é ř ’.blend"]
    ascii_out = io.TextIOWrapper(io.BytesIO(), encoding="cp437", errors="strict")
    monkeypatch.setattr(sys, "stdout", ascii_out)
    plan_file = tmp_path / "plan.json"
    plan_file.write_text(json.dumps(plan), encoding="utf-8")
    assert update_helper.main([str(plan_file)]) == 0
    assert _status(plan)["ok"]
    assert _wait_for(count)
    time.sleep(1.0)
    assert count.read_text() == "x"                                 # started once, not twice
    assert "Kraan – é ř ’.blend" in pathlib.Path(plan["log_file"]).read_text(encoding="utf-8")


def test_helper_restart_happens_once_even_after_an_error(helper_env, tmp_path, monkeypatch):
    plan, marker = helper_env
    count = tmp_path / "starts.txt"
    plan["restart"] = [sys.executable, "-c", f"open({str(count)!r}, 'a').write('x')"]
    real_restart = update_helper.restart

    calls = []

    def restart_then_fail(p):
        calls.append(1)
        real_restart(p)                       # the real one starts the app only once
        if len(calls) == 1:
            raise RuntimeError("something after the restart")
    monkeypatch.setattr(update_helper, "restart", restart_then_fail)
    plan_file = tmp_path / "plan.json"
    plan_file.write_text(json.dumps(plan), encoding="utf-8")
    assert update_helper.main([str(plan_file)]) == 0      # task 0944: caught where it happens, nothing is done again
    assert len(calls) == 1
    assert _status(plan)["ok"]                                       # the good result stays
    assert _wait_for(count)
    time.sleep(1.0)
    assert count.read_text() == "x"


def test_helper_tries_again_when_the_installer_fails(helper_env, tmp_path, monkeypatch):
    """A virus scanner or an Explorer window can hold a file for a moment: Blender's installer then stops
    with an error. The helper waits and tries again."""
    plan, marker = helper_env
    flag = tmp_path / "fail_once"
    flag.write_text("1")
    fake = pathlib.Path(plan["blender"])
    fake.write_text(fake.read_text().replace(
        'if os.environ.get("FAKE_BLENDER_FAIL"):',
        f'if os.path.exists({str(flag)!r}):\n    os.remove({str(flag)!r})\n    print("locked by another process")\n'
        '    sys.exit(1)\nif os.environ.get("FAKE_BLENDER_FAIL"):'))
    plan["retry_waits"] = [0.2, 0.2]
    assert update_helper.run(plan)
    log = pathlib.Path(plan["log_file"]).read_text(encoding="utf-8")
    assert "exit code 1: trying again" in log and _status(plan)["installed"] == "0.2.15"
    assert (tmp_path / "fake.log").read_text().count("install-file") == 2


def test_helper_marks_itself_busy_while_installing(helper_env, tmp_path, monkeypatch):
    plan, _marker = helper_env
    seen = {}
    real = update_helper.run_install

    def spy(p):
        busy = os.path.join(os.path.dirname(p["status_file"]), update_helper.BUSY_FILE)
        seen["busy"] = json.loads(pathlib.Path(busy).read_text())
        return real(p)
    monkeypatch.setattr(update_helper, "run_install", spy)
    assert update_helper.run(plan)
    assert seen["busy"]["pid"] == os.getpid() and seen["busy"]["to"] == "0.2.15"
    assert abs(seen["busy"]["started"] - time.time()) < 60 and seen["busy"]["exe"] == sys.executable
    assert not os.path.exists(os.path.join(os.path.dirname(plan["status_file"]), update_helper.BUSY_FILE))


def test_check_and_download_over_http(tmp_path):
    """Web addresses (GitHub) go through urllib; a local web server stands in for GitHub."""
    import functools
    import http.server
    import threading
    data = b"zip over http"
    (tmp_path / "fresing_render-9.0.0.zip").write_bytes(data)
    item = _item("9.0.0")
    item.update(archive_size=len(data), archive_hash="sha256:" + hashlib.sha256(data).hexdigest())
    (tmp_path / "index.json").write_text(json.dumps({"data": [item]}), encoding="utf-8")
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(tmp_path))
    handler.log_message = lambda *a: None
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        old = {k: os.environ.pop(k, None) for k in ("http_proxy", "HTTP_PROXY")}
        url = f"http://127.0.0.1:{srv.server_address[1]}/index.json"
        res = U.check(url, "0.2.15", (5, 2, 3), platform_name="windows-x64")
        assert res["state"] == "available", res
        U.download(res["url"], str(tmp_path / "dl" / "x.zip"), size=res["size"], sha256=res["sha256"])
        assert (tmp_path / "dl" / "x.zip").read_bytes() == data
        assert "HTTP 404" in U.check(url.replace("index.json", "nope.json"), "0.2.15")["message"]
    finally:
        srv.shutdown()
        for k, v in old.items():
            if v is not None:
                os.environ[k] = v


# ---- task 0053: safe updates (bug hunt 0045 rows 12, 14, 19c) ------------------------------------

def _fake_blender_process(folder, seconds):
    """A running process whose program file is ``folder``/blender (a copy of ``sleep``): stands in for a second
    app window, a queued render or the PC check of the same install."""
    import shutil
    folder.mkdir(parents=True, exist_ok=True)
    exe = folder / "blender"
    shutil.copy2(shutil.which("sleep"), exe)
    proc = subprocess.Popen([str(exe), str(seconds)])
    end = time.time() + 5
    while time.time() < end and not update_helper.process_image(proc.pid).endswith("blender"):
        time.sleep(0.02)
    return proc


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="/proc")
def test_process_image_and_other_blenders(tmp_path):
    assert os.path.realpath(update_helper.process_image(os.getpid())) == os.path.realpath(sys.executable)
    assert update_helper.process_image(0) == ""
    app = _fake_blender_process(tmp_path / "Blender é" / "bin", 30)
    elsewhere = _fake_blender_process(tmp_path / "other install", 30)
    try:
        assert update_helper.other_blenders(str(tmp_path / "Blender é")) == [app.pid]
        assert update_helper.other_blenders(str(tmp_path / "Blender é"), exclude=(app.pid,)) == []
        assert update_helper.other_blenders(str(tmp_path / "Blender")) == []          # a prefix is not the folder
        assert update_helper.other_blenders("") == []
    finally:
        for p in (app, elsewhere):
            p.kill()
            p.wait()
    assert update_helper.other_blenders(str(tmp_path / "Blender é")) == []


def _write_busy(path, **info):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(info), encoding="utf-8")
    return path


def test_busy_file_of_a_killed_helper_is_removed(tmp_path):
    """Row 12: a helper killed mid-install left installing.json for good; the app said "being installed"
    at every start and never showed Update now again."""
    busy = tmp_path / "cfg" / update_helper.BUSY_FILE
    now = time.time()
    # a helper that really works: kept
    _write_busy(busy, pid=os.getpid(), to="0.3.0", started=now - 60, exe=sys.executable)
    assert update_helper.busy_helper(str(busy))["to"] == "0.3.0" and busy.exists()
    # older than any helper can take (power cut; the number now belongs to some process): removed
    _write_busy(busy, pid=os.getpid(), to="0.3.0", started=now - update_helper.BUSY_MAX_SECONDS - 5,
                exe=sys.executable)
    assert update_helper.busy_helper(str(busy)) is None and not busy.exists()
    # the helper's process has ended
    gone = subprocess.Popen([sys.executable, "-c", "pass"])
    gone.wait()
    _write_busy(busy, pid=gone.pid, to="0.3.0", started=now)
    assert update_helper.busy_helper(str(busy)) is None and not busy.exists()
    # an older helper wrote no start time: the file's own time counts
    _write_busy(busy, pid=os.getpid(), to="0.3.0")
    assert update_helper.busy_helper(str(busy)) is not None
    old = now - update_helper.BUSY_MAX_SECONDS - 60
    os.utime(busy, (old, old))
    assert update_helper.busy_helper(str(busy)) is None and not busy.exists()
    # no file, a broken file
    assert update_helper.busy_helper(str(busy)) is None
    busy.write_text("{broken", encoding="utf-8")
    assert update_helper.busy_helper(str(busy)) is None
    assert update_helper.BUSY_MAX_SECONDS >= update_helper.WAIT_SECONDS + 4 * update_helper.INSTALL_SECONDS


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="/proc")
def test_busy_file_whose_number_now_belongs_to_another_program(tmp_path):
    """Windows reuses process numbers: a fresh-looking file whose number is now another program is old."""
    busy = tmp_path / update_helper.BUSY_FILE
    other = subprocess.Popen(["sleep", "30"])
    try:
        _write_busy(busy, pid=other.pid, to="0.3.0", started=time.time(), exe=r"C:\Fresing\python\bin\python.exe")
        assert update_helper.busy_helper(str(busy)) is None and not busy.exists()
    finally:
        other.kill()
        other.wait()


def test_helper_backs_up_and_cleans_up_after_a_good_update(helper_env, tmp_path):
    plan, _marker = helper_env
    assert update_helper.run(plan)
    log = pathlib.Path(plan["log_file"]).read_text(encoding="utf-8")
    assert "backup of 0.2.14 made" in log
    assert not (tmp_path / "cfg" / update_helper.BACKUP_DIR / "fresing_render").exists()     # removed again


def test_failed_swap_puts_the_old_version_back(helper_env, tmp_path, monkeypatch):
    """Row 14: Blender's installer removes the old folder before it renames the new one in. When that rename
    fails every time, the app opened as plain Blender: no Fresing tab, no message, no Update now."""
    plan, marker = helper_env
    (pathlib.Path(plan["ext_dir"]) / "wheels").mkdir()
    (pathlib.Path(plan["ext_dir"]) / "wheels" / "x.whl").write_bytes(b"wheel")
    monkeypatch.setenv("FAKE_BLENDER_BREAK", "1")
    plan["retry_waits"] = [0.1]
    assert not update_helper.run(plan)
    assert update_helper.installed_version(plan["ext_dir"]) == "0.2.14"              # the old version is back
    assert (pathlib.Path(plan["ext_dir"]) / "wheels" / "x.whl").read_bytes() == b"wheel"
    st = _status(plan)
    assert not st["ok"] and st["installed"] == "0.2.14"
    assert "old version 0.2.14 was put back" in st["message"] and "rename" not in st["message"]
    assert "exit code 1" in st["message"]
    assert _wait_for(marker)                                                          # the app opens again
    assert not (tmp_path / "cfg" / update_helper.BUSY_FILE).exists()
    assert "old version 0.2.14 put back" in pathlib.Path(plan["log_file"]).read_text(encoding="utf-8")


def test_helper_error_after_the_old_folder_is_gone_puts_it_back(helper_env, tmp_path, monkeypatch):
    import shutil
    plan, marker = helper_env

    def broken(p):
        shutil.rmtree(p["ext_dir"])
        raise RuntimeError("the helper itself stopped")
    monkeypatch.setattr(update_helper, "run_install", broken)
    plan_file = tmp_path / "plan.json"
    plan_file.write_text(json.dumps(plan), encoding="utf-8")
    assert update_helper.main([str(plan_file)]) == 1
    assert update_helper.installed_version(plan["ext_dir"]) == "0.2.14"
    assert not _status(plan)["ok"] and _status(plan)["installed"] == "0.2.14"
    assert _wait_for(marker)


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="/proc")
def test_helper_waits_for_other_blenders_of_the_same_install(helper_env, tmp_path):
    """Row 19c: the helper waited only for the app itself, not for a queued render or the PC check started
    from the same Blender (they use the files the installer swaps)."""
    plan, _marker = helper_env
    other = _fake_blender_process(pathlib.Path(plan["blender"]).parent / "queue", 1.5)
    t0 = time.time()
    try:
        assert update_helper.run(plan)
    finally:
        other.kill()
        other.wait()
    assert time.time() - t0 >= 1.2
    assert "waiting for the other Blender(s)" in pathlib.Path(plan["log_file"]).read_text(encoding="utf-8")
    assert update_helper.installed_version(plan["ext_dir"]) == "0.2.15"


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="/proc")
def test_helper_gives_up_when_another_blender_stays_open(helper_env, tmp_path):
    plan, marker = helper_env
    other = _fake_blender_process(pathlib.Path(plan["blender"]).parent / "pc check", 30)
    try:
        plan["wait_seconds"] = 0.5
        assert not update_helper.run(plan)
    finally:
        other.kill()
        other.wait()
    st = _status(plan)
    assert not st["ok"] and "Another Fresing Render was still open" in st["message"]
    assert not (tmp_path / "fake.log").exists()                      # nothing installed
    assert update_helper.installed_version(plan["ext_dir"]) == "0.2.14"
    assert not (tmp_path / "cfg" / update_helper.BUSY_FILE).exists()
    assert _wait_for(marker)                                          # the app (closed by now) opens again


def test_put_back_over_what_is_left_of_a_half_done_swap(tmp_path, monkeypatch):
    """Review: a read-only file (or one a virus scanner holds) left in the extension folder made the put-back
    fail, the case it is there for."""
    ext = tmp_path / "extensions" / "fresing_render"
    ext.mkdir(parents=True)
    (ext / "blender_manifest.toml").write_text('version = "0.2.14"\n', encoding="utf-8")
    (ext / "wheels").mkdir()
    (ext / "wheels" / "a.whl").write_bytes(b"old")
    plan = {"ext_dir": str(ext), "backup_dir": str(tmp_path / "upd" / "backup" / "fresing_render"),
            "log_file": str(tmp_path / "log.txt"), "zip": _ext_zip(tmp_path / "dl.zip", "0.2.15", "# new\n")}
    old = pathlib.Path(plan["backup_dir"])
    old.mkdir(parents=True)
    (old / "stale.txt").write_text("an older backup", encoding="utf-8")
    backup = update_helper.make_backup(plan)
    assert backup and not (old / "stale.txt").exists()
    # half-done swap: the manifest is gone, a read-only file of the new version is left
    (ext / "blender_manifest.toml").unlink()
    (ext / "new.py").write_text("new", encoding="utf-8")
    (ext / "new.py").chmod(0o444)
    assert update_helper.restore_backup(plan, backup)
    assert update_helper.installed_version(str(ext)) == "0.2.14" and not (ext / "new.py").exists()
    # the folder cannot be deleted at all: the backup is copied over it
    backup = update_helper.make_backup(plan)
    (ext / "blender_manifest.toml").unlink()
    monkeypatch.setattr(update_helper, "_remove_tree", lambda path, tries=3: not os.path.exists(path))
    assert update_helper.restore_backup(plan, backup)
    assert update_helper.installed_version(str(ext)) == "0.2.14"
    assert (ext / "wheels" / "a.whl").read_bytes() == b"old"


def test_blender_folder_spellings_match_by_identity(tmp_path, monkeypatch):
    """Task 0060: another spelling of the same Blender folder (a link here, a subst drive or an 8.3 name on
    Windows) still counts as the same place, a different folder does not."""
    real = tmp_path / "Blender 5.2"
    real.mkdir()
    exe = real / "blender.exe"
    exe.write_bytes(b"x")
    other = tmp_path / "Other"
    other.mkdir()
    (other / "blender.exe").write_bytes(b"x")
    try:
        (tmp_path / "alias").symlink_to(real, target_is_directory=True)
    except OSError:
        pytest.skip("no symlinks")
    assert update_helper.same_place(str(tmp_path / "alias" / "blender.exe"), str(exe))
    assert not update_helper.same_place(str(other / "blender.exe"), str(exe))
    # inside a folder given under a spelling the names do not show (identity route: names differ on purpose)
    monkeypatch.setattr(update_helper, "_norm", lambda p: p)
    assert update_helper.is_inside(str(tmp_path / "alias" / "blender.exe"), str(real))
    assert not update_helper.is_inside(str(other / "blender.exe"), str(real))
    # other_blenders finds a Blender that runs from the alias
    monkeypatch.setattr(update_helper, "_all_pids", lambda: [4242])
    monkeypatch.setattr(update_helper, "process_image", lambda pid: str(tmp_path / "alias" / "blender.exe"))
    monkeypatch.setattr(update_helper, "pid_alive", lambda pid: True)
    assert update_helper.other_blenders(str(real)) == [4242]
    assert update_helper.other_blenders(str(other)) == []


# ---- task 0790: updates from any address ---------------------------------------------------------------

def _listing(folder: pathlib.Path, version: str, data: bytes = b"") -> bytes:
    """``build_release.py``'s update-repo of ``version`` with a stand-in zip. Returns the zip's bytes."""
    data = data or (f"extension {version} ".encode() * 5000)
    folder.mkdir(parents=True, exist_ok=True)
    name = f"fresing_render-{version}.zip"
    (folder / name).write_bytes(data)
    item = _item(version)
    item.update(archive_url=f"./{name}", archive_size=len(data),
                archive_hash="sha256:" + hashlib.sha256(data).hexdigest())
    (folder / "index.json").write_text(json.dumps({"version": "v1", "blocklist": [], "data": [item]}), encoding="utf-8")
    (folder / "changelog.json").write_text(json.dumps({"versions": [
        {"version": version, "date": "22 Dec 2026", "title": "", "text": "- new"}]}), encoding="utf-8")
    return data


def _no_network(monkeypatch):
    """Every web address and every connection fails, as on a PC without a network."""
    import socket

    def refuse(*a, **k):
        raise OSError("no network in this test")
    monkeypatch.setattr(socket, "getaddrinfo", refuse)
    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(U.urllib.request, "urlopen", refuse)


def test_real_release_files_in_a_folder_update_without_network(tmp_path, monkeypatch):
    """Step 1 of the task: the files as the release job publishes them, put in a folder, Install.bat -UpdateUrl
    pointed at it, no network. Failed before 0790: index.json named the zip on GitHub."""
    sys.path.insert(0, str(ROOT / "tools"))
    import release_tools
    data = _listing(tmp_path / "update-repo", __version__)
    folder = tmp_path / "approved version é"
    release_tools.prepare(str(tmp_path / "update-repo"), str(folder), f"v{__version__}")
    _no_network(monkeypatch)
    for address in (str(folder / "index.json"), (folder / "index.json").as_uri()):
        res = U.check(address, "0.2.16", (5, 2, 3), platform_name="windows-x64")
        assert res["state"] == "available" and res["version"] == __version__, res
        got = U.download(res["url"], str(tmp_path / "dl" / "x.zip"), size=res["size"], sha256=res["sha256"])
        assert pathlib.Path(got).read_bytes() == data


def test_where_the_zip_comes_from():
    """The place the app was told to look in, whatever that place is – also with the list of an earlier release."""
    z = "fresing_render-0.2.700.zip"
    full = f"https://github.com/{U.REPO}/releases/download/v0.2.700/{z}"

    def at(index, url=f"./{z}"):
        return U.package_url(index, url, "0.2.700")
    for url in (f"./{z}", full):
        assert at("\\\\SERVER\\our share\\index.json", url) == f"\\\\SERVER\\our share\\{z}"
        assert at("file://SERVER/share/index.json", url) == f"file://SERVER/share/{z}"
        assert at("/srv/approved version/index.json", url) == f"/srv/approved version/{z}"
        assert at("https://updates.example.com/fresing/index.json", url) == f"https://updates.example.com/fresing/{z}"
        # GitHub's "latest": that version's own release, so a newer release changes nothing
        assert at(U.DEFAULT_INDEX_URL, url) == full
    old = U.DEFAULT_INDEX_URL.replace(U.REPO, "smholte/CAD-render-animation")
    assert at(old) == full.replace(U.REPO, "smholte/CAD-render-animation")
    assert at(full.rsplit("/", 1)[0] + "/index.json") == full                       # one release's own address
    assert at("https://updates.example.com/index.json", f"https://cdn.example.com/{z}") == f"https://cdn.example.com/{z}"


class _LikeGitHub:
    """A small web server: releases by version, "latest" points at one of them (as GitHub redirects)."""

    def __init__(self):
        import http.server
        import threading
        self.files, self.latest = {}, ""
        me = self

        class H(http.server.BaseHTTPRequestHandler):
            def do_GET(self):  # noqa: N802
                p = self.path.replace("/releases/latest/download/", f"/releases/download/v{me.latest}/")
                data = me.files.get(p)
                if p != self.path:
                    self.send_response(302)
                    self.send_header("Location", p)
                    self.end_headers()
                    return
                self.send_response(200 if data is not None else 404)
                self.send_header("Content-Length", str(len(data or b"")))
                self.end_headers()
                self.wfile.write(data or b"")

            def log_message(self, *a):
                pass
        self.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.index = f"http://127.0.0.1:{self.srv.server_address[1]}/releases/latest/download/index.json"

    def publish(self, folder, version):
        for f in folder.iterdir():
            self.files[f"/releases/download/v{version}/{f.name}"] = f.read_bytes()
        self.latest = version


@pytest.fixture
def like_github(monkeypatch):
    monkeypatch.setenv("NO_PROXY", "127.0.0.1")
    monkeypatch.setenv("no_proxy", "127.0.0.1")
    s = _LikeGitHub()
    yield s
    s.srv.shutdown()


def _get(res, dest):
    return pathlib.Path(U.download(res["url"], str(dest), size=res["size"], sha256=res["sha256"])).read_bytes()


def test_latest_moves_between_the_list_and_the_zip(like_github, tmp_path):
    """An app installed before 0790 asks "latest" for the zip too: refused in plain words, nothing kept, and a new look
    works. (From 0790 on the app asks that version's own release: test_where_the_zip_comes_from.)"""
    _listing(tmp_path / "a", "9.0.1")
    new = _listing(tmp_path / "b", "9.0.2")
    like_github.publish(tmp_path / "a", "9.0.1")
    res = U.check(like_github.index, "0.2.16", (5, 2, 3), platform_name="windows-x64")
    assert res["version"] == "9.0.1"
    like_github.publish(tmp_path / "b", "9.0.2")
    with pytest.raises(Exception) as e:
        _get(res, tmp_path / "x.zip")
    fresh = U.check(like_github.index, "0.2.16", (5, 2, 3), platform_name="windows-x64")
    said = U.describe_download_error(e.value, res, fresh)
    assert said == "version 9.0.2 has taken the place of 9.0.1. Try again downloads 9.0.2"
    assert not (tmp_path / "x.zip").exists() and not (tmp_path / "x.zip.part").exists()
    res = U.check(like_github.index, "0.2.16", (5, 2, 3), platform_name="windows-x64")
    assert res["version"] == "9.0.2" and _get(res, tmp_path / "x.zip") == new


def test_a_wrong_file_in_the_folder_is_refused_in_plain_words(tmp_path):
    data = _listing(tmp_path / "f", "9.0.1")
    index, z = str(tmp_path / "f" / "index.json"), tmp_path / "f" / "fresing_render-9.0.1.zip"
    res = U.check(index, "0.2.16", (5, 2, 3), platform_name="windows-x64")
    for bad, words in ((data[:len(data) // 2], "incomplete"), (data + b"x", "not the one the update list names"),
                       (b"y" + data[1:], "checksum"), (None, "the file of version 9.0.1 is missing at the update address")):
        z.write_bytes(bad) if bad is not None else z.unlink()
        with pytest.raises(Exception) as e:
            _get(res, tmp_path / "x.zip")
        said = U.describe_download_error(e.value, res, U.check(index, "0.2.16", (5, 2, 3), platform_name="windows-x64"))
        assert words in said and "tell whoever looks after the update address" in said
        assert not (tmp_path / "x.zip").exists() and not (tmp_path / "x.zip.part").exists()
    z.write_bytes(data)
    assert _get(res, tmp_path / "x.zip") == data
    (tmp_path / "f" / "index.json").write_bytes((tmp_path / "f" / "index.json").read_bytes()[:60])
    assert "could not be read" in U.check(index, "0.2.16")["message"]
    os.rename(tmp_path / "f", tmp_path / "away")                      # the whole folder: the drive, not a newer version
    with pytest.raises(Exception) as e:
        _get(res, tmp_path / "x.zip")
    said = U.describe_download_error(e.value, res, U.check(index, "0.2.16"))
    assert "could not reach" in said and "check the folder or network drive" in said


# what the independent check of 0790 found
def test_addresses_with_a_query_capitals_or_without_index_json(tmp_path, monkeypatch):
    z = "fresing_render-9.0.1.zip"
    assert U.package_url("https://srv.example.com/fr/index.json?key=1", f"./{z}", "9.0.1") == \
        f"https://srv.example.com/fr/{z}?key=1"
    assert U.sibling_url("\\\\SERVER\\share\\Index.json", z) == f"\\\\SERVER\\share\\{z}"
    data = _listing(tmp_path / "what? 100%", "9.0.1")
    for address in (tmp_path / "what? 100%", f"{tmp_path / 'what? 100%'}/", (tmp_path / "what? 100%").as_uri()):
        res = U.check(str(address), "0.2.16", (5, 2, 3), platform_name="windows-x64")
        assert res["state"] == "available" and _get(res, tmp_path / "x.zip") == data


@pytest.mark.parametrize("raw", ["", "{", "null", "5", "[1]", '"x"', "{}", '{"data": 7}', '{"data": [null, 3, "x"]}'])
def test_an_odd_list_is_an_error_in_words(tmp_path, raw):
    (tmp_path / "index.json").write_text(raw)
    res = U.check(str(tmp_path / "index.json"), "0.2.16", (5, 2, 3))
    assert res["state"] == "error" and res["message"]


@pytest.mark.parametrize("odd", [{"archive_size": "abc"}, {"archive_size": [1]}, {"platforms": 5},
                                 {"archive_url": "http://[bad"}, {"archive_hash": None}, {"archive_hash": None, "archive_size": None}],
                         ids=str)
def test_an_odd_field_is_never_raised(tmp_path, odd):
    _listing(tmp_path, "9.0.1")
    index = json.loads((tmp_path / "index.json").read_text())
    index["data"][0].update(odd)
    (tmp_path / "index.json").write_text(json.dumps(index))
    res = U.check(str(tmp_path / "index.json"), "0.2.16", (5, 2, 3), platform_name="windows-x64")
    assert res["state"] == "error" and res["message"]


# ---- task 0790: the release tools against a GitHub that answers 404 without a key ----------------------

class _PrivateGitHub:
    """GitHub's API for ``urllib``: 404 for everyone without the key, and for every address outside the API."""
    KEY = "a-key"

    def __init__(self):
        self.releases, self.blobs, self.latest, self.asked = [], {}, "", []

    def publish(self, tag, folder, draft=False):
        assets = []
        for f in sorted(folder.iterdir()):
            url = f"https://api.github.com/repos/{U.REPO}/releases/assets/{len(self.blobs) + 1}"
            self.blobs[url] = f.read_bytes()
            assets.append({"name": f.name, "url": url, "size": f.stat().st_size,
                           "digest": "sha256:" + hashlib.sha256(f.read_bytes()).hexdigest()})
        self.releases.insert(0, {"tag_name": tag, "draft": draft, "assets": assets})
        if not draft:
            self.latest = tag

    def urlopen(self, req, timeout=0):
        import io
        import urllib.error
        url = req.full_url
        self.asked.append(url)
        base = f"https://api.github.com/repos/{U.REPO}/releases"
        data = None
        if req.unredirected_hdrs.get("Authorization") == f"Bearer {self.KEY}":
            public = {r["tag_name"]: r for r in self.releases if not r["draft"]}
            if url in self.blobs:
                assert req.get_header("Accept") == "application/octet-stream"
                data = self.blobs[url]
            elif url.startswith(base + "?"):
                data = json.dumps(self.releases).encode()
            elif url == base + "/latest":
                data = json.dumps(public[self.latest]).encode()
            elif url.startswith(base + "/tags/") and url.rsplit("/", 1)[1] in public:
                data = json.dumps(public[url.rsplit("/", 1)[1]]).encode()
        if data is None:
            raise urllib.error.HTTPError(url, 404, "Not Found", {}, None)
        return io.BytesIO(data)


@pytest.fixture
def private_github(monkeypatch):
    sys.path.insert(0, str(ROOT / "tools"))
    import release_folder
    gh = _PrivateGitHub()
    monkeypatch.setattr(release_folder.urllib.request, "urlopen", gh.urlopen)
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    monkeypatch.delenv("GITHUB_REPOSITORY", raising=False)
    monkeypatch.setenv("GH_TOKEN", gh.KEY)
    return gh


def _files_of(folder):
    return sorted(p.name for p in folder.iterdir())


def test_release_folder_is_ready_for_update_url(private_github, tmp_path, monkeypatch):
    """Also for a release published before 0790, whose index.json names the zip on GitHub."""
    import release_folder
    data = _listing(tmp_path / "rel", "9.0.1")
    index = json.loads((tmp_path / "rel" / "index.json").read_text())
    index["data"][0]["archive_url"] = f"https://github.com/{U.REPO}/releases/download/v9.0.1/fresing_render-9.0.1.zip"
    (tmp_path / "rel" / "index.json").write_text(json.dumps(index))
    private_github.publish("v9.0.1", tmp_path / "rel")
    folder = tmp_path / "approved version é"
    assert release_folder.main(["9.0.1", str(folder)]) == 0
    assert _files_of(folder) == ["changelog.json", "fresing_render-9.0.1.zip", "index.json"]
    item = json.loads((folder / "index.json").read_text())["data"][0]
    assert item["archive_url"] == "./fresing_render-9.0.1.zip"          # what apps from 0.2.16 on understand
    # the next approved version into the same folder; the first zip is not fetched twice
    before = len(private_github.asked)
    assert release_folder.main(["v9.0.1", str(folder)]) == 0
    assert len(private_github.asked) - before == 3                      # the release, index.json, changelog.json
    _listing(tmp_path / "rel2", "9.0.2")
    private_github.publish("v9.0.2", tmp_path / "rel2")
    assert release_folder.main(["9.0.2", str(folder)]) == 0
    with monkeypatch.context() as m:
        _no_network(m)
        res = U.check(str(folder / "index.json"), "0.2.16", (5, 2, 3), platform_name="windows-x64")
    assert res["version"] == "9.0.2" and (folder / "fresing_render-9.0.1.zip").read_bytes() == data
    assert not any("//github.com" in a for a in private_github.asked)


def test_release_folder_takes_the_pack_along(private_github, tmp_path):
    import release_folder
    from fresing_render.core import assets_install as ai
    pack = tmp_path / "pack"
    pack.mkdir()
    (pack / "FresingAssets-1.0.0.zip").write_bytes(b"the pack")
    pin = ai.pin_for(str(pack / "FresingAssets-1.0.0.zip"), "1.0.0")
    _listing(tmp_path / "rel", "9.0.1")
    (tmp_path / "rel" / "assets.json").write_text(json.dumps(ai.listing_from_pin(pin)))
    private_github.publish("assets-1.0.0", pack)
    private_github.publish("v9.0.1", tmp_path / "rel")
    release_folder.fill("9.0.1", str(tmp_path / "with"))
    release_folder.fill("9.0.1", str(tmp_path / "without"), pack=False)
    assert (tmp_path / "with" / "FresingAssets-1.0.0.zip").read_bytes() == b"the pack"
    assert "assets.json" in _files_of(tmp_path / "with") and "assets.json" not in _files_of(tmp_path / "without")


def test_release_folder_changes_nothing_when_a_download_is_wrong(private_github, tmp_path, capsys, monkeypatch):
    import release_folder
    _listing(tmp_path / "rel", "9.0.1")
    private_github.publish("v9.0.1", tmp_path / "rel")
    folder = tmp_path / "f"
    release_folder.fill("9.0.1", str(folder))
    before = {p.name: p.read_bytes() for p in folder.iterdir()}
    _listing(tmp_path / "rel2", "9.0.2")
    private_github.publish("v9.0.2", tmp_path / "rel2")
    url = next(a["url"] for a in private_github.releases[0]["assets"] if a["name"].endswith(".zip"))
    private_github.blobs[url] = private_github.blobs[url][:100]
    assert release_folder.main(["9.0.2", str(folder)]) == 1 and "incomplete" in capsys.readouterr().err
    assert {p.name: p.read_bytes() for p in folder.iterdir()} == before
    assert release_folder.main(["nonsense", str(folder)]) == 1
    monkeypatch.delenv("GH_TOKEN")
    assert release_folder.main(["9.0.1", str(folder)]) == 1 and "needs a key" in capsys.readouterr().err


def test_offered_asks_with_the_key_only(private_github, tmp_path):
    import release_tools
    _listing(tmp_path / "a", "9.0.1")
    _listing(tmp_path / "b", "9.0.2")
    private_github.publish("v9.0.1", tmp_path / "a")
    private_github.publish("v9.0.2-rehearsal.7", tmp_path / "b", draft=True)
    ok = dict(tries=1, wait=0)
    assert release_tools.offered("v9.0.1", **ok)[0]
    assert release_tools.offered("v9.0.2-rehearsal.7", True, **ok)[0]                 # a draft
    assert not release_tools.offered("v9.0.2-rehearsal.7", **ok)[0]
    private_github.publish("v9.0.2", tmp_path / "b")
    got, why = release_tools.offered("v9.0.1", **ok)
    assert not got and "newest release is v9.0.2" in why
    private_github.releases[0]["assets"][1]["digest"] = "sha256:" + "0" * 64          # the zip
    assert "not the file" in release_tools.offered("v9.0.2", **ok)[1]
    assert not any("//github.com" in a for a in private_github.asked)


def test_the_release_jobs_use_no_public_address():
    """Task 0790: the check and "latest" read through the job's key or a folder; github.com/…/releases/ is asked once,
    by a rehearsal, which wants the answer 404."""
    wf = (ROOT / ".github" / "workflows" / "tests.yml").read_text(encoding="utf-8")
    jobs = wf[wf.index("\n  release-check:"):wf.index("\n  release-rehearsal-cleanup:")]
    assert "https://github.com" not in jobs and "releases/latest/download" not in wf
    assert "-UpdateRepo" in jobs and "release_tools.py offered" in jobs
    assert wf.count("releases/download/$TAG/index.json") == 1 and 'test "$code" = 404' in wf
    # nothing that can fail comes after the release is made in its own job: running it again finds the release there,
    # publishes nothing, and nobody would be offered it
    job = wf[wf.index("\n  release:\n"):wf.index("\n  release-files:\n")]
    assert "\n      - " not in job[job.index("gh release create"):]
    assert "needs: [release, release-files]" in jobs


def test_release_folder_by_two_people_at_once(private_github, tmp_path, monkeypatch):
    """A second run starts while the first one's zip waits for its final name: neither spoils the other's."""
    import release_folder as rf
    data = _listing(tmp_path / "rel", "9.0.1")
    private_github.publish("v9.0.1", tmp_path / "rel")
    put, inner = rf._put, []

    def meanwhile(part, path):
        if not inner:
            inner.append(1)
            rf.fill("9.0.1", str(tmp_path / "share"))
        put(part, path)
    monkeypatch.setattr(rf, "_put", meanwhile)
    rf.fill("9.0.1", str(tmp_path / "share"))
    assert sorted(p.name for p in (tmp_path / "share").iterdir()) == \
        ["changelog.json", "fresing_render-9.0.1.zip", "index.json"]
    assert (tmp_path / "share" / "fresing_render-9.0.1.zip").read_bytes() == data
    assert rf._part("x") != rf._part("x")


def test_release_folder_when_the_connection_breaks(private_github, tmp_path, monkeypatch, capsys):
    import http.client
    import release_folder as rf

    def cut(rel, name):
        raise http.client.IncompleteRead(b"{", 4999)
    _listing(tmp_path / "rel", "9.0.1")
    private_github.publish("v9.0.1", tmp_path / "rel")
    monkeypatch.setattr(rf, "read_file", cut)
    assert rf.main(["9.0.1", str(tmp_path / "share")]) == 1 and "FAILED" in capsys.readouterr().err


def test_offered_without_a_digest_or_an_answer(private_github, tmp_path, monkeypatch):
    import release_folder as rf
    import release_tools
    _listing(tmp_path / "rel", "9.0.1")
    private_github.publish("v9.0.1", tmp_path / "rel")
    for a in private_github.releases[0]["assets"]:
        a["digest"] = None                                            # GitHub has not worked it out (yet)
    assert release_tools.offered("v9.0.1", tries=1, wait=0)[0]
    monkeypatch.setattr(rf, "ask", lambda path: (_ for _ in ()).throw(OSError("502")))
    ok, why = release_tools.offered("v9.0.1-rehearsal.7", True, tries=2, wait=0)
    assert not ok and "did not say which release is the newest" in why
