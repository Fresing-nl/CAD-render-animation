"""Task 0459 (AI user tests B4 rows 1, 23): a House Planner house keeps its looks when a machine comes in.

Row 1: the sample house (house-scene-format v1.0.2), then a STEP import (the test crane), then "Sort parts into
groups" and a paint scheme – every house part keeps the material House Planner gave it, and none is put in a group.
Row 23: with only a house in the project, What's next gives house advice, not "3 Looks > Sort parts into groups".

Blender as a Python module.
"""

import os
import shutil

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import build, house_import, logic, ui_top  # noqa: E402

HERE = os.path.dirname(__file__)
SAMPLE = os.path.join(HERE, "data", "house", "hsf-v1.0.2", "samples", "sample-house.hpscene")
CRANE_A = os.path.join(HERE, "data", "test_crane_a.step")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture
def house(tmp_path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path)
    src = os.path.join(str(tmp_path), "sample-house.hpscene")
    shutil.copyfile(SAMPLE, src)
    house_import.import_scene(sc, src, folder=os.path.join(str(tmp_path), "house"))
    return sc


def _looks(sc):
    return {ob.name: tuple(s.material.name if s.material else "" for s in ob.material_slots)
            for ob in house_import.parts(sc)}


def test_a_machine_import_and_sorting_keep_every_house_look(house):
    """Row 1: 52 of 52 house parts lost their look at the second import; now none does."""
    sc = house
    before = _looks(sc)
    assert len(before) >= 10 and all(any(v) for v in before.values())
    assert bpy.ops.fresing.import_step(filepath=CRANE_A, quality="draft") == {"FINISHED"}
    assert sc.fresing.model_count == 2
    assert bpy.ops.fresing.apply_rules() == {"FINISHED"}           # 3 Looks > Sort parts into groups
    logic.save_scheme(sc.fresing, "Test scheme")
    logic.apply_scheme(sc, "Test scheme")
    logic.refresh_group_materials(sc)
    after = _looks(sc)
    lost = [n for n in before if after.get(n) != before[n]]
    assert not lost, f"{len(lost)} of {len(before)} house parts lost their look, e.g. {lost[:3]}"
    assert not any(ob.get(build.PROP_GROUP) for ob in house_import.parts(sc))
    house_names = set(before)
    machine = [ob for ob in build.iter_parts(sc) if ob.name not in house_names]
    assert machine and all(ob.get(build.PROP_GROUP) for ob in machine)   # the crane is still sorted
    assert sum(g.count for g in sc.fresing.groups) == len(machine)
    assert not any(logic.parts_in_group(sc, g.name) and set(o.name for o in logic.parts_in_group(sc, g.name))
                   & house_names for g in sc.fresing.groups)


def test_whats_next_gives_house_advice(house):
    """Row 23: a house alone -> its own advice; a machine next to it -> the usual steps for the machine."""
    sc = house
    text, panel, button = ui_top.next_step(sc)
    assert "Sort parts" not in text and "House from House Planner" in text
    assert panel == "FRESING_PT_house" and button
    assert bpy.ops.fresing.import_step(filepath=CRANE_A, quality="draft") == {"FINISHED"}
    text, panel, _ = ui_top.next_step(sc)
    assert panel != "FRESING_PT_house"
