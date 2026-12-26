"""Task 0350b: the load-time upgrades of Import and Looks are gone (before the baseline, CLAUDE.md section 6).

A project of 0.2.195 (``tests/data/old_project_0_2_195.blend``) still opens without an error and holds what a new
import would hold: every part its CAD place and its part ID, every group a built material showing the group's look,
its sorting rules as saved. Nothing is upgraded at the open and no load-time message is added."""

import contextlib
import io
import os
import shutil

import pytest

bpy = pytest.importorskip("bpy")

HERE = os.path.dirname(__file__)
OLD = os.path.join(HERE, "data", "old_project_0_2_195.blend")


@pytest.fixture(scope="module")
def app():
    import addon_utils

    import fresing_render
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    from fresing_render.blender import prefs
    if prefs.get() is None:
        entry = bpy.context.preferences.addons.new()
        entry.module = prefs.ADDON_ID
    yield
    fresing_render.unregister()


@pytest.fixture()
def old(app, tmp_path):
    path = str(tmp_path / "old é.blend")
    shutil.copy(OLD, path)
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        bpy.ops.wm.open_mainfile(filepath=path)
    return bpy.context.scene, out.getvalue()


def test_the_removed_upgrades_are_gone(app):
    from fresing_render.blender import build, gcode, handlers, logic, materials, rule_sets
    for mod, name in ((build, "repair_uids"), (logic, "upgrade_looks"), (rule_sets, "on_load"),
                      (gcode, "upgrade_runup"), (gcode, "stamp_runup"), (gcode, "RUNUP_MARK")):
        assert not hasattr(mod, name), f"{mod.__name__}.{name}"
    assert [s for s, _fn in handlers._upgrade_steps()] == ["paint faces", "film camera"]
    # ("film camera", task 0852b: only notes the active camera, so that a built film stays as it was)
    assert hasattr(build, "ensure_bases")             # kept: joints, cylinders, copies and model updates use it
    assert materials.LOOK_VERSION >= 4                # the stamp stays on every material built


def test_the_old_project_opens_without_an_error_or_a_message(old):
    sc, printed = old
    s = sc.fresing
    assert s.model_count > 0
    assert "failed" not in printed and "Traceback" not in printed, printed
    assert "new defaults" not in s.last_message and "run-up" not in s.last_message


def test_it_holds_what_a_new_import_would(old):
    from fresing_render.blender import build, logic, look_adjust, materials
    sc, _ = old
    s = sc.fresing
    parts = list(build.iter_parts(sc))
    assert parts
    models = [ob for ob in sc.objects if ob.get(build.PROP_KIND) in build.MODEL_KINDS]
    assert all(build.PROP_CAD_BASIS in ob for ob in models)               # every CAD place stored
    uids = [ob.get(build.PROP_UID, "") for ob in models]
    assert all(uids) and len(set(uids)) == len(uids)                      # every part ID its own
    for g in s.groups:
        mat = bpy.data.materials.get(materials.material_name(g.name))
        assert mat is not None and mat.node_tree is not None and mat.node_tree.nodes, g.name
        assert materials.is_current(mat, g.material, g.color, g.wear, materials.group_finish(g), g.rust,
                                    look_adjust.group_key(g)), g.name
    assert all(ob.material_slots and ob.material_slots[0].material is not None for ob in parts)
    rules = logic.rules_from_scene(s)
    assert rules                                                          # its rules as saved
    logic.apply_rules(sc)                                                 # and it sorts as a new project does
    assert s.rule_set
    assert logic.rules_from_scene(s) == rules


def test_spindle_run_up_reads_its_default(old):
    sc, _ = old
    assert sc.fresing.cnc.spindle_runup == pytest.approx(3.0)            # no upgrade: the setting's default
    assert "fr_runup_v" not in sc.fresing.cnc
