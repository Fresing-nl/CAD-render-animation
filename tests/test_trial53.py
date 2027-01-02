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
