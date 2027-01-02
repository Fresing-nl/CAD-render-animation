"""1054m. Measurements, isolation and the uninstalled Windows kit."""
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pytest

from tools.trial53 import build, driver, results as r

SECS = 3


def test_same_baselines_and_all_levels():
    assert [*r.cases("5.2.3", "OPENGL")] == ["Plain", "Live"]
    for version in r.VERSIONS:
        assert [*r.cases(version, "VULKAN")] == ["Plain"]
    assert [*r.cases("5.3.1", "OPENGL")] == ["Plain", "Live", *r.LEVELS]
    assert len(set(r.LEVELS)) == 5
    import bpy
    if bpy.app.version == (5, 3, 1):
        p = bpy.context.scene.cycles.bl_rna.properties["preview_denoising_upscale_quality"]
        assert tuple(p.enum_items.keys()) == r.LEVELS


def test_pause_between_phases_counts():
    times = dict(turn=[.1, .2, .3], pan=[1.3, 1.4, 1.5])
    assert r.rates(times, 0) == dict(turn=10, pan=2.5, gap_ms=1000)


def test_no_false_clean_for_a_blank_or_stalled_view():
    blank = np.full((2, 2, 3), [15, 15, 60], dtype=float)
    assert r.clean_time([(i/5, blank) for i in range(10)]) is None
    good = blank.copy()
    good[0] += 60
    assert r.clean_time([(0, good), (2, good), (2.1, good)]) is None
    assert r.clean_time([(0, blank), *[(i/5, good) for i in range(1, 10)]]) == .2


def test_previous_run_and_incomplete_rows(tmp_path):
    (tmp_path/"5.2.3-OPENGL-Live.json").write_text('{"skip":')
    (tmp_path/"5.3.1-OPENGL-Live.json").write_text('{"skip":"<no GPU>"}')
    assert "Incomplete result" in r.page(tmp_path)
    assert "&lt;no GPU&gt;" in r.page(tmp_path)
    assert r.page(tmp_path).count("No result") == 9
    new = tmp_path/"next"
    new.mkdir()
    assert r.page(new).count("No result") == 11


def test_inherited_settings_are_ignored(tmp_path, monkeypatch):
    for k in ("FRESING_UPDATE_URL", "BLENDER_USER_CONFIG", "PYTHONPATH", "LOCALAPPDATA"):
        monkeypatch.setenv(k, "ordinary install")
    env = driver.environment(tmp_path)
    for k in ("FRESING_UPDATE_URL", "BLENDER_USER_CONFIG", "PYTHONPATH"):
        assert k not in env
    for k in ("LOCALAPPDATA", "USERPROFILE", "APPDATA", "BLENDER_USER_RESOURCES", "TEMP"):
        assert Path(env[k]).is_relative_to(tmp_path)
    assert env["FRESING_NO_TOOLBOX"] == env["FRESING_NO_APPICON"] == "1"


def test_extend_only_the_trial_copy(tmp_path):
    original = tmp_path/"original.zip"
    with ZipFile(original, "w") as out:
        out.writestr("blender_manifest.toml", 'blender_version_max = "5.3.0"')
        out.writestr("keep", b"before")
    trial = tmp_path/"trial.zip"
    build.extend(original, trial)
    with ZipFile(original) as a, ZipFile(trial) as b:
        assert b"5.3.0" in a.read("blender_manifest.toml")
        assert b"5.4.0" in b.read("blender_manifest.toml")
        assert b.read("keep") == a.read("keep")
    with pytest.raises(FileExistsError):
        build.extend(original, trial)


def test_windows_check_uses_a_real_matrix_part():
    # The Windows job named 'i' actually invokes -Part repair, 'j' runs the app.
    root = Path(__file__).resolve().parents[1]
    matrix = (root/"tools/ci_layout.py").read_text(encoding="utf-8")
    check = (root/"tools/ci_windows_install.ps1").read_text(encoding="utf-8")
    assert '"name": "j", "part": "j"' in matrix
    assert '$Part -eq "j" -and $env:GITHUB_REF_NAME -eq "task/1054m-blender-53-trial"' in check
    assert '--check-windows $BlenderZip' in check


def test_reports_real_dimensions_and_partial_results(tmp_path):
    import json
    for i, size in enumerate(("3000 × 1800", "1200 × 880")):
        name = r.key(r.VERSIONS[i], "OPENGL", "Live")
        data = dict(size=size, screen=[1920,1080], turn=28, pan=32, clean_s=0, gap_ms=103)
        (tmp_path/(name+".json")).write_text(json.dumps(data), encoding="utf-8")
        (tmp_path/(name+"-still.png")).touch()
    html = r.page(tmp_path)
    assert "Below 4K" in html and "View sizes differ" in html
    assert html.count('>still</a>') == 2 and 'moving.png' not in html
    assert "103" in html and "1920 × 1080" in html


def test_windows_check_starts_through_the_owner_button(tmp_path, monkeypatch):
    from types import SimpleNamespace
    archive = tmp_path/"app.zip"
    with ZipFile(archive, "w") as out:
        out.writestr("blender_manifest.toml", 'blender_version_max = "5.3.0"')
    cache = tmp_path/"Blender 5.2.zip"
    monkeypatch.setenv("PSModulePath", "incompatible runner modules")
    def launch(cmd, cwd, env, **kwargs):
        assert cmd == [cwd/"Start.bat", "--check"]
        assert env["FR53_CHECK_CACHE"] == str(cache)
        assert not any(key.upper() == "PSMODULEPATH" for key in env)
        assert b'-Check -Cache52 "%FR53_CHECK_CACHE%"' in cmd[0].read_bytes()
        assert (cwd/"trial.ps1").is_file()
        return SimpleNamespace(returncode=0, stdout=b"ok")
    monkeypatch.setattr(build.subprocess, "run", launch)
    build.build(archive, tmp_path/"FR53", cache)
    with ZipFile(tmp_path/"FR53.zip") as out:
        assert out.read("FR53/Start.bat") == (tmp_path/"FR53/Start.bat").read_bytes()
        assert "FR53/Village.blend" in out.namelist()


def test_first_start_cannot_create_or_read_the_normal_documents_library(tmp_path):
    from fresing_render.core import locations
    env = driver.environment(tmp_path)
    state, note = locations.read_state(env["FRESING_LOCATIONS_FILE"])
    assert not note and state["migrated"]
    assert locations.migrate(state, "", str(tmp_path.parent/"Documents"), False) == []
    assert locations.add_new_kinds(state, str(tmp_path.parent/"Documents")) == []
    assert not any(state["mine"].values()) and not state["setups"]
    assert Path(env["FRESING_SETUP_FOLDER"]).is_relative_to(tmp_path)
    assert Path(env["FRESING_LOCATIONS_FILE"]).is_relative_to(tmp_path)
