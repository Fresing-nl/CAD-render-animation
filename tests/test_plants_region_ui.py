"""Task 0818d: the Outdoor tab's Region row – the list, From a place…, the mix under More, the region's pictures.

    ~/venv/bin/python -m pytest -q tests/test_plants_region_ui.py
"""

from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.core import plant_regions as R  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def registered():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    yield
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


def _scene():
    from fresing_render.blender import maker_scatter as MS, maker_terrain as MT, ops_maker_scatter as P, panel_cache
    from fresing_render.blender import workspaces
    bpy.ops.wm.read_homefile(use_empty=True)
    workspaces.use_all(bpy.context.scene)
    MT.forget()
    MS.forget()
    P._PICKED.clear()
    P._DOTS.clear()
    panel_cache.drop()
    sc = bpy.context.scene
    MT.make(sc, 120.0, 120.0, 0.5)
    return sc, MS, P


def _painted():
    sc, MS, P = _scene()
    assert bpy.ops.fresing.plants_add(kind="broadleaf") == {"FINISHED"}
    lid = P.picked(sc)
    P.plants_stroke(sc, lid, [(-20.0, 20.0), (20.0, 20.0)], radius=15.0, strength=1.0)
    return sc, MS, P, lid


def test_every_region_but_none_has_its_picture():
    from fresing_render.blender import ops_maker_scatter as P
    got = {p.stem for p in Path(P.PICTURES).glob("*.jpg")}
    assert got == set(R.REGIONS)


def test_a_region_changes_the_plants_and_keeps_their_places():
    sc, MS, P, lid = _painted()
    before = MS.layer_points(sc, lid)["x"].copy()
    assert bpy.ops.fresing.plants_region(region="mediterranean") == {"FINISHED"}
    assert MS.region(sc) == "mediterranean" and len(before)
    assert np.array_equal(MS.layer_points(sc, lid)["x"], before)
    assert bpy.ops.fresing.plants_region(region="mediterranean") == {"CANCELLED"}      # nothing to change
    assert bpy.ops.fresing.plants_region(region="") == {"FINISHED"}
    assert MS.region(sc) == "" and np.array_equal(MS.layer_points(sc, lid)["x"], before)


def test_a_region_picked_before_the_first_layer_is_kept_for_it():
    sc, MS, P = _scene()
    assert bpy.ops.fresing.plants_region(region="savanna") == {"FINISHED"}
    assert bpy.ops.fresing.plants_add(kind="broadleaf") == {"FINISHED"}
    assert MS.region(sc) == "savanna" and P.mix_lines(sc)


@pytest.mark.parametrize("text, region", [("24.25 N 120.52 E", "tropic_coast"), ("52.09 N 5.12 E", "temperate")])
def test_from_a_place(text, region):
    sc, MS, P, _lid = _painted()
    assert bpy.ops.fresing.plants_region_place(place=text) == {"FINISHED"}
    assert MS.region(sc) == region


@pytest.mark.parametrize("text", ["", "hello", "40 S 130 W", "4.9 52.3"])
def test_a_place_that_is_none_changes_nothing(text):
    sc, MS, P, _lid = _painted()
    try:
        out = bpy.ops.fresing.plants_region_place(place=text)
    except RuntimeError:                        # a warning from an operator run from Python
        out = {"CANCELLED"}
    assert out == {"CANCELLED"} and MS.region(sc) == ""


def test_the_mix_lines_are_the_picked_layers_shares():
    sc, MS, P, _lid = _painted()
    assert P.mix_lines(sc) == []                # no region: nothing listed
    P.set_plants_region(bpy.context, "taiga")
    lines = P.mix_lines(sc)
    assert lines and abs(sum(s for _n, s in lines) - 100) <= len(lines) and lines[0][1] >= lines[-1][1]
    P.set_plants_region(bpy.context, "ice")
    assert P.mix_lines(sc) == []                # ice: nothing grows


def test_real_undo_and_redo_take_the_region_back(tmp_path):
    here = os.path.dirname(os.path.abspath(__file__))
    blender = os.environ.get("BLENDER") or os.path.expanduser("~/blender-5.2.3/blender-5.2.3-linux-x64/blender")
    if not os.path.isfile(blender):
        pytest.skip("no real Blender here")
    packages = [os.path.dirname(os.path.dirname(os.path.abspath(np.__file__)))]
    r = subprocess.run([blender, "-b", "--factory-startup", "--python", os.path.join(here, "region_undo_child.py"),
                        "--", os.path.dirname(here), *packages], capture_output=True, text=True, timeout=400)
    out = r.stdout + r.stderr
    done = re.search(r"^DONE (\d+) ?(.*)$", out, re.M)
    assert done is not None, out[-3000:]
    checks = re.findall(r"^CHECK (\S+) (ok|FAIL.*)$", out, re.M)
    assert len(checks) == 4 and done.group(1) == "0", (checks, out[-3000:])
