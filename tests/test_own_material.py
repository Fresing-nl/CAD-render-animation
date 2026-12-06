"""Task 0526: Sort parts keeps your own material.

A material the user made himself in Blender (the app did not make it) stays on its part through Sort parts, a group's
new look and "Use the new Fresing looks"; the part box shows it and "Let Sort parts set it" gives it up.
"""

import os

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import build, logic, materials  # noqa: E402

STEP = os.path.join(os.path.dirname(__file__), "data", "test_machine.step")


class Fake(dict):
    """A material as far as ``is_own_material`` looks at it."""

    def __init__(self, name, **marks):
        super().__init__(marks)
        self.name = name


def test_what_counts_as_own_is_one_definition():
    assert materials.is_own_material(Fake("Red_cast"))
    assert materials.is_own_material(Fake("Material.001"))
    assert not materials.is_own_material(None)
    assert not materials.is_own_material(Fake("FR Frame", fr_material="paint_satin"))   # a group's look
    assert not materials.is_own_material(Fake("Frame", fr_material="paint_satin"))
    assert not materials.is_own_material(Fake("FRM Red", fr_material="blender_material", fr_own_key="own:red"))
    assert not materials.is_own_material(Fake("Red", fr_own_key="own:red"))              # the picker's source copy
    assert not materials.is_own_material(Fake("From file", fr_material="file"))
    assert not materials.is_own_material(Fake("FR sheet 3"))                             # the app's own name


@pytest.fixture(scope="module")
def scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    assert bpy.ops.fresing.import_step(filepath=STEP, quality="draft") == {"FINISHED"}
    yield bpy.context.scene
    fresing_render.unregister()


def _parts(sc):
    return [o for o in build.iter_parts(sc) if o.type == "MESH"]


def test_an_own_material_survives_sort_parts_and_a_new_look(scene):
    a, b = _parts(scene)[:2]
    mine = bpy.data.materials.new("Red_cast")
    mine.use_nodes = True
    materials.assign(a, mine, force=True)
    assert a.material_slots[0].material is mine
    res = logic.apply_rules(scene)
    assert res["kept_own"] == 1
    assert a.material_slots[0].material is mine
    assert b.material_slots[0].material is not mine and not materials.is_own_material(b.material_slots[0].material)
    g = scene.fresing.groups.get(a[build.PROP_GROUP])
    g.color = "RAL 5010"                                 # a group's look changes: the part with its own stays
    logic.refresh_group_materials(scene)
    assert a.material_slots[0].material is mine
    assert logic.apply_rules(scene)["kept_own"] == 1     # and again (no stored mark: the material itself says it)


def test_sort_parts_says_how_many_kept_theirs_and_the_button_gives_it_up(scene):
    a = _parts(scene)[0]
    mine = bpy.data.materials.get("Red_cast")
    assert a.material_slots[0].material is mine
    assert bpy.ops.fresing.apply_rules() == {"FINISHED"}
    bpy.ops.object.select_all(action="DESELECT")
    a.select_set(True)
    bpy.context.view_layer.objects.active = a
    assert bpy.ops.fresing.let_group_set() == {"FINISHED"}
    assert a.material_slots[0].material is not mine
    assert materials.own_material_of(a) is None
    assert logic.apply_rules(scene)["kept_own"] == 0
    assert bpy.ops.fresing.let_group_set() == {"CANCELLED"}      # nothing own left on the selection


def test_the_picker_lists_the_same_own_materials(scene):
    from fresing_render.blender import material_picker
    names = {m.name for m in material_picker.blender_materials()}
    assert "Red_cast" in names
    assert not any(n.startswith("FR ") for n in names)
