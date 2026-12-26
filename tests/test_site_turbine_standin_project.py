"""The stand-in turbine's project in the app: built and clash-checked, cut from test_site_turbine_standin.py by
task 0877a (no test file over 5 minutes)."""

from __future__ import annotations

import pytest

pytest.importorskip("bpy")
pytest.importorskip("OCP")

from test_site_turbine_standin import (_one_third, _short_check, _standin_project, converted,  # noqa: E402,F401
                                       parts_module, standin)
SPLIT_FROM = "test_site_turbine_standin"  # task 0877a: a lane run that picks that file picks this one too


# Task 0583c: the project's two clash checks in two tests (one test took 4–5 min on GitHub), each with the project
# built from the sheet as before: "loop" without the sheet's check animation (``make`` builds and checks it before
# the loop, and puts the start pose back), "check" without the loop (``make`` then builds no animation after it).
@pytest.mark.parametrize("variant", ["offshore"])
def test_standin_project_builds_with_no_clash(converted, tmp_path, variant):
    """The converted stand-in imported with the app (Draft), joints, poses, decals, cameras, the loop built (cut to
    one third of a turn, ``_one_third``) and clash-checked: 0 clash rows, joints on the sheet's axes, the loop closes,
    the sea at sea level."""
    sheet = _short_check(_one_third(converted[variant][0]))
    loop = {k: v for k, v in sheet.items() if k != "check_animation"}
    r = _standin_project(converted, tmp_path, variant, loop)
    assert r["clash_rows"] == 0, r.get("clashes")
    assert r["loop_gap"] < 1e-5
    assert r["frames"] == 1 + round(sheet["animation"]["seconds"] * 25)
    assert r["animations_left"] == [sheet["animation"]["name"]]


@pytest.mark.parametrize("variant", ["offshore"])
def test_standin_check_animation_has_no_clash(converted, tmp_path, variant):
    """The same project with the sheet's check animation, clash-checked: 0 rows, and the check animation is taken
    away again."""
    sheet = _short_check(_one_third(converted[variant][0]))
    check = {k: v for k, v in sheet.items() if k != "animation"}
    r = _standin_project(converted, tmp_path, variant, check)
    # The check animation pitches the blades to feather, opens the door and slews the davit to both ends. The blades
    # are closed solids since this tester reported false "HUB × BLADE" rows of the open skin: every pair is clear.
    assert r["check_clash_rows"] == 0, r.get("check_clashes")
    # the check animation was taken away again: no animation is left (the sheet's own is not made here), nor its shot
    assert r["animations_left"] == []
    assert sheet["check_animation"]["name"] not in r["shots_left"]
