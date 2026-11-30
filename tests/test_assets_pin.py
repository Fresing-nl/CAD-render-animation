"""Task 0358: the pin of the Fresing assets pack (``installer/assets_pin.json``) – written by ``tools/assets_check.py
--write-pin``, refused by the precheck when it names no published pre-release, copied into the installer folder and
turned into ``assets.json`` beside every app release (``tools/build_release.py``, ``tools/release_tools.py``) – and the
installer's own pack step read as text (it cannot run here: GitHub's Windows job runs it).

No Blender, no network: a pin is made for a small zip with a pack.json.
"""

import hashlib
import json
import os
import re
import sys
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import assets_check as ac  # noqa: E402
import build_release  # noqa: E402
import ci_precheck  # noqa: E402
from fresing_render import __version__  # noqa: E402
from fresing_render.core import assets_install as ai  # noqa: E402


def small_zip(tmp_path, version="1.0.0"):
    z = tmp_path / f"FresingAssets-{version}.zip"
    with zipfile.ZipFile(z, "w") as zf:
        zf.writestr("Fresing Assets/pack.json", json.dumps({"format": "fresing-assets", "format_version": 1,
                                                             "version": version, "app_min": "0.2.200",
                                                             "licence_id": "fresing-assets-1.0"}))
    return z


def write_pin(tmp_path, version="1.0.0", changes="New paints"):
    root = tmp_path / "repo"
    (root / "installer").mkdir(parents=True, exist_ok=True)
    pin = root / ci_precheck.ASSETS_PIN
    assert ac.write_pin(ac.listing(str(small_zip(tmp_path, version)), changes), str(pin)) == []
    return root, pin


def test_write_pin_gives_a_pin_the_checker_reads(tmp_path):
    root, path = write_pin(tmp_path)
    pin, problems = ac.read_pin(str(path))
    assert problems == []
    data = (tmp_path / "FresingAssets-1.0.0.zip").read_bytes()
    assert pin["sha256"] == hashlib.sha256(data).hexdigest() and pin["bytes"] == len(data)
    assert pin["tag"] == "assets-1.0.0" and pin["app_min"] == "0.2.200" and pin["changes"] == "New paints"
    assert pin["url"].endswith("/releases/download/assets-1.0.0/FresingAssets-1.0.0.zip")
    assert ac.main(["--listing", str(tmp_path / "FresingAssets-1.0.0.zip"), "--write-pin", str(path)]) == 0


def test_the_precheck_wants_a_published_pre_release(tmp_path):
    assert ci_precheck.check_pin([], root=str(tmp_path)) == []                     # no pin: nothing to check
    root, _ = write_pin(tmp_path)
    good = [{"tag_name": "assets-1.0.0", "prerelease": True}]
    assert ci_precheck.check_pin(good, root=str(root)) == []
    latest = [{"tag_name": "assets-1.0.0", "prerelease": False}]
    assert "pre-release" in ci_precheck.check_pin(latest, root=str(root))[0]
    draft = [{"tag_name": "assets-1.0.0", "prerelease": True, "draft": True}]
    assert ci_precheck.check_pin(draft, root=str(root))
    asked = []

    def api(path):
        asked.append(path)
        raise RuntimeError("HTTP 404")
    gone = ci_precheck.check_pin([], root=str(root), api=api)
    assert "not on GitHub" in gone[0] and asked == [f"repos/{ci_precheck.REPO}/releases/tags/assets-1.0.0"]
    old = ci_precheck.check_pin([], root=str(root), api=lambda p: {"tag_name": "assets-1.0.0", "prerelease": True})
    assert old == []                                         # older than the newest 100 releases: found by its tag
    assert ci_precheck.check_pin(None, root=str(root)) == []  # the releases could not be listed: the file only


def test_the_precheck_refuses_a_broken_pin(tmp_path):
    root, path = write_pin(tmp_path)
    data = json.loads(path.read_text())
    data["url"] = "https://example.com/pack.zip"
    path.write_text(json.dumps(data))
    got = ci_precheck.check_pin([{"tag_name": "assets-1.0.0", "prerelease": True}], root=str(root))
    assert got and "url" in got[0]


def test_build_release_turns_the_pin_into_assets_json(tmp_path):
    root, path = write_pin(tmp_path)
    pin = build_release.read_pin(str(path))
    repo = tmp_path / "update-repo"
    repo.mkdir()
    target = build_release.write_assets_listing(str(repo), pin)
    got, why = ai.read_listing(json.loads(Path(target).read_text()))
    assert why == "" and got["version"] == "1.0.0" and got["sha256"] == pin["sha256"] and got["changes"] == "New paints"
    assert build_release.write_assets_listing(str(repo), None) == "" and not (repo / "assets.json").exists()
    assert build_release.read_pin(str(tmp_path / "none.json")) is None
    path.write_text("{}")
    with pytest.raises(SystemExit):
        build_release.read_pin(str(path))


def test_the_release_carries_assets_json(tmp_path):
    import release_tools
    repo = tmp_path / "listing"
    repo.mkdir()
    (repo / f"fresing_render-{__version__}.zip").write_bytes(b"zip")
    (repo / "index.json").write_text(json.dumps({"version": "v1", "data": [
        {"id": "fresing_render", "version": __version__, "archive_url": f"./fresing_render-{__version__}.zip"}]}))
    (repo / "changelog.json").write_text(json.dumps({"versions": []}))
    (repo / "assets.json").write_text("{}")
    files = release_tools.prepare(str(repo), str(tmp_path / "out"), f"v{__version__}-rehearsal.3", "o/r")
    assert files[-1] == "assets.json" and (tmp_path / "out" / "assets.json").exists()


def test_the_publish_step_uploads_assets_json_when_there_is_one():
    wf = (ROOT / ".github" / "workflows" / "tests.yml").read_text(encoding="utf-8")
    step = wf[wf.index("gh release create \"$TAG\""):]
    step = step[:step.index("url=")]
    assert "assets.json" in step


# ---------------------------------------------------------------------------------------------- the scripts

INSTALL = (ROOT / "installer" / "Install-FresingRender.ps1").read_text(encoding="utf-8")
UNINSTALL = (ROOT / "installer" / "Uninstall-FresingRender.ps1").read_text(encoding="utf-8")


def test_the_installer_has_no_option_to_leave_the_pack_out():
    """Owner's pick 8 (25 Nov 23:12): no "without assets" option anywhere – not as a parameter, not in its help."""
    params = INSTALL[INSTALL.index("param("):INSTALL.index(")", INSTALL.index("param("))]
    assert "asset" not in params.lower()
    assert not re.search(r"-NoAssets|without (the )?assets", INSTALL, re.I)
    help_text = INSTALL[:INSTALL.index("#>")]
    assert "FRESING_INSTALL_ASSETS_URL" not in help_text          # the test address is in no help text


def test_the_installer_pack_step_never_stops_the_install():
    """The pack step is one try/catch: whatever goes wrong there, the install goes on (the app runs without it)."""
    start = INSTALL.index("# ---- 3b. The Fresing assets pack")
    end = INSTALL.index("# ---- 4.", start)
    step = INSTALL[start:end]
    assert "try {" in step and "} catch {" in step and "throw" in step
    assert "Fresing Settings > Updates" in step
    assert step.count("Get-FileHash") >= 1 and "assets_pin.json" in step
    assert "FresingAssets-$pv.zip" in step                           # the offline zip next to Install.bat


def test_the_uninstaller_keeps_own_files_unless_told():
    assert "Own files from Fresing Assets" in UNINSTALL and ai.OWN_DIR == "Own files from Fresing Assets"
    assert "-OwnFiles" in UNINSTALL and "keep" in UNINSTALL


def test_the_pin_names_in_the_scripts_match_the_app():
    assert ai.PIN in INSTALL and ai.READY in INSTALL                 # the installer skips the app's own mark too
    assert ai.NEW in INSTALL and ai.OLD in INSTALL
