"""Tests of the 0549 prototype (findings only): an own mode from an existing one, its check, its file.

    THEME_JSON=<theme_probe.py's output> ~/venv/bin/python -m pytest -q tasks/0549/test_modes_proto.py
(skipped without THEME_JSON: the theme's values come from real Blender)."""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import modes_proto as M  # noqa: E402

PROBE = os.environ.get("THEME_JSON", os.path.join(os.path.dirname(os.path.abspath(__file__)), "theme_values.json"))
needs_probe = pytest.mark.skipif(not os.path.exists(PROBE), reason="THEME_JSON: theme_probe.py's output")


@pytest.fixture(scope="module")
def bases():
    return M.bases_from_probe(PROBE)


@needs_probe
def test_a_built_in_mode_is_its_base_exactly(bases):
    assert M.theme_of(M.Mode("Dark", "builtin", "Dark"), bases) == bases["Dark"]
    assert M.theme_of(M.Mode("Light", "builtin", "Light"), bases) == bases["Light"]


@needs_probe
def test_a_changed_colour_moves_only_its_group(bases):
    th = M.theme_of(M.Mode("Mine", "mine", "Light", {"panels": "#D6D3CC"}), bases)
    assert th["regions.sidebars.back"] == "#D6D3CC"
    changed = {p for p in th if th[p] != bases["Light"][p]}
    assert changed and all(M.group_of(p) == "panels" for p in changed)


@needs_probe
def test_the_app_colour_goes_into_the_accent_fields_as_today(bases):
    th = M.theme_of(M.Mode("Mine", "mine", "Dark", {"app": "#3D8BEB"}), bases)
    fill = M.C.shades("#3D8BEB").fill
    assert all(th[p] == fill for p in M.ACCENT_FIELDS if p in th)


@needs_probe
def test_the_check_catches_unreadable_text_and_passes_dark(bases):
    assert all(ok for *_x, ok in M.check(bases["Dark"]))
    grey = M.theme_of(M.Mode("Grey", "mine", "Light", {"panels": "#727272", "ground": "#727272"}), bases)
    bad = [w for w, _r, _n, ok in M.check(grey) if not ok]
    assert "Text in the side panel" in bad


def test_a_mode_file_round_trips_and_a_bad_one_never_raises():
    m = M.Mode("Workshop", "mine", "Light", {"panels": "#D6D3CC", "app": "#3D8BEB"})
    back, notes = M.from_dict(m.to_dict())
    assert notes == [] and back.to_dict() == m.to_dict()
    for bad in (None, [], {"kind": "x"}, {"kind": "fresing-mode", "changed": {"panels": "pink", "nope": "#000000"}},
                {"kind": "fresing-mode", "format": 99, "base": "Neon"}):
        mode, notes = M.from_dict(bad)
        assert mode is None or mode.base in ("Light", "Dark")
    assert M.from_dict({"kind": "fresing-mode", "changed": {"panels": "pink"}})[1]
