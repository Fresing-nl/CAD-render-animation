"""Task 0536c: company / department unit presets in the app (bpy module) – a set-up file added brings its presets
into Fresing > Units and Settings > Units with a badge, a user who never chose gets its standard, Copy to mine, the
set-up removed keeps the units ("(kept)"), a new project's Units for outputs start on the standard, and "Save as a
set-up file…" takes the Units row (save -> read the same presets)."""

from __future__ import annotations

import json
import os

import pytest

bpy = pytest.importorskip("bpy")
import fresing_render  # noqa: E402
from fresing_render.core import locations as L  # noqa: E402
from fresing_render.core import units as U  # noqa: E402
from fresing_render.core import units_store as S  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon(tmp_path_factory):
    d = tmp_path_factory.mktemp("units org")
    os.environ["FRESING_UNITS_FILE"] = str(d / "config é" / S.FILE_NAME)
    os.environ["FRESING_SETTINGS_FILE"] = str(d / "fresing_settings.json")
    os.environ["FRESING_USAGE_FILE"] = str(d / "fresing_usage.json")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    from fresing_render.blender import prefs
    if prefs.get() is None:
        entry = bpy.context.preferences.addons.new()
        entry.module = prefs.ADDON_ID
    yield
    fresing_render.unregister()
    for k in ("FRESING_UNITS_FILE", "FRESING_SETTINGS_FILE", "FRESING_USAGE_FILE"):
        os.environ.pop(k, None)


@pytest.fixture()
def org(tmp_path, monkeypatch):
    from fresing_render.blender import locations
    from fresing_render.blender import units_choice as UC
    monkeypatch.setenv(locations.ENV, str(tmp_path / "config é" / L.STATE_FILE))
    monkeypatch.setattr(locations, "documents", lambda: str(tmp_path / "Docs ü"))
    try:
        os.remove(UC.path())
    except FileNotFoundError:
        pass
    UC._S.update(store=None, org_lines=[])
    locations.forget()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    UC.refresh()
    yield UC
    locations.forget()
    UC._S.update(store=None, org_lines=[])
    U.set_current(U.Choice(U.METRIC))


def setup_file(tmp_path, standard="US site", decimal=",", sid="acme", level="company", name="Acme"):
    site = U.IMPERIAL.copy(name="US site", level="company", units=dict(U.IMPERIAL.units, force="kip"))
    path = str(tmp_path / f"{name}.frsetup")
    L.write_setup(path, L.Setup(id=sid, name=name, level=level,
                                units={"presets": [site], "standard": standard, "decimal": decimal}))
    return path


def draw_menu():
    from fresing_render.blender import ui_units
    from fresing_render.blender.ui_settings import _Any
    got = []

    class Rec(_Any):
        def operator(self, op, *a, **k):
            got.append((op, k.get("text", "")))
            return self

        def label(self, *a, **k):
            got.append(("label", k.get("text", "")))
            return self

    ui_units.TOPBAR_MT_fresing_units.draw(type("M", (), {"layout": Rec()})(), bpy.context)
    ui_units.draw_page(Rec(), bpy.context)
    return got


def test_a_set_up_brings_its_presets_and_standard(org, tmp_path):
    from fresing_render.blender import locations
    locations.install(setup_file(tmp_path))
    st = org.store()
    assert [o.preset.name for o in st.org] == ["US site"] and st.label() == "US site" and st.badge() == "Company"
    assert U.show(0.0135, "size") == "0,531 in"                         # the screen follows: inches, the comma
    assert bpy.context.scene.unit_settings.length_unit == "INCHES"
    assert org.organisation() == ","
    assert not os.path.exists(org.path())                               # nothing chosen: no file
    got = draw_menu()
    assert ("label", "Company (read-only)") in got and ("fresing.units_use", "US site") in got
    assert ("fresing.units_copy", "Copy to mine") in got


def test_the_users_own_choice_wins_and_survives_a_restart(org, tmp_path):
    from fresing_render.blender import locations
    locations.install(setup_file(tmp_path))
    assert bpy.ops.fresing.units_use(name="Metric") == {"FINISHED"}
    assert json.load(open(org.path(), encoding="utf-8"))["from"] == "Metric"
    org._S["store"] = None                                              # a new start
    assert org.store().label() == "Metric"


def test_copy_to_mine_then_save(org, tmp_path):
    from fresing_render.blender import locations
    locations.install(setup_file(tmp_path))
    key = S.org_key("acme", "US site")
    assert not bpy.ops.fresing.units_save.poll()                        # an organisation preset is read-only
    assert bpy.ops.fresing.units_copy(name=key) == {"FINISHED"}
    st = org.store()
    assert st.label() == "US site (copy)" and st.mine[0].units["force"] == "kip"
    assert json.load(open(org.path(), encoding="utf-8"))["mine"][0]["name"] == "US site (copy)"


def test_removing_the_set_up_keeps_the_units(org, tmp_path):
    from fresing_render.blender import locations
    s = locations.install(setup_file(tmp_path))
    bpy.ops.fresing.units_use(name=S.org_key("acme", "US site"))
    assert locations.remove(s.id)
    st = org.store()
    assert st.label() == "US site (kept)" and st.working.units["force"] == "kip" and not st.org
    assert org._S["org_lines"] and "kept as your own preset" in org._S["org_lines"][-1]
    assert U.show(0.0135, "size").endswith(" in")
    org._S["store"] = None
    assert org.store().label() == "US site (kept)"


def test_a_new_project_starts_its_outputs_on_the_standard(org, tmp_path):
    from fresing_render.blender import locations
    locations.install(setup_file(tmp_path))
    bpy.ops.wm.read_factory_settings(use_empty=True)                    # a new project (load_factory_startup_post)
    sc = bpy.context.scene
    assert S.output_label(sc.get(S.OUTPUT_KEY)) == "US site"
    assert org.output_choice(sc).unit("force").key == "kip"
    org.ui().output = "MINE"                                            # As my units picked: kept
    assert S.OUTPUT_KEY not in sc


def test_without_a_standard_a_new_project_is_as_my_units(org, tmp_path):
    from fresing_render.blender import locations
    locations.install(setup_file(tmp_path, standard="", decimal=""))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    assert S.OUTPUT_KEY not in bpy.context.scene
    items = [i[1] for i in org._output_items(None, bpy.context)]
    assert "US site" in items                                           # still offered


def test_save_as_a_set_up_file_takes_the_units_row(org, tmp_path):
    from fresing_render.blender import locations, ops_locations
    bpy.ops.fresing.units_use(name="Imperial")
    bpy.ops.fresing.units_save_as(name="Yard")
    cands = ops_locations.unit_candidates("")
    assert [c[0] for c in cands] == ["Yard"]

    class Op:                                                           # the dialog's values
        sid, name, level, label = "", "Ours", "department", ""
        with_settings = with_folders = with_exports = with_libraries = assets_only = False
        pack = [False] * len(L.KINDS)
        unit_pick = [False] * ops_locations.UNITS_MAX
        unit_standard, unit_decimal = "Yard", "POINT"

    path = str(tmp_path / "Ours.frsetup")
    s = ops_locations.build_setup(Op, path)
    L.write_setup(path, s)
    back = L.read_setup(path)
    assert [p.name for p in back.units["presets"]] == ["Yard"]          # the standard goes in by itself
    assert back.units["standard"] == "Yard" and back.units["decimal"] == "."
    assert back.units["presets"][0].level == "department"
    # Edit this set-up file…: the row starts as the file has it
    locations.install(path)
    Op.sid, Op.unit_pick, Op.unit_standard, Op.unit_decimal = back.id, [False] * 32, "NONE", "NONE"
    ops_locations.units_defaults(Op, locations.setup_of(back.id))
    assert Op.unit_pick[0] and Op.unit_standard == "Yard" and Op.unit_decimal == "POINT"
    assert ops_locations.unit_candidates(back.id)[0][2] is True         # "(in this set-up)"


def test_the_pc_check_organisation_case(org):
    assert "company standard: 13.5 mm = 0,531 in" in org.org_check()
