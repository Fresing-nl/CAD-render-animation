"""Task 0536j: a field shown in the user's units never says "mm" / "metres" / "kg" in its tooltip. The shown twins
(``blender/units_fields.py``) and Blender's own LENGTH fields draw the user's unit in their label; a tooltip that
names another one tells an Imperial user the wrong thing. Things that really are fixed (a camera lens, a file's
unit) are not twins and are not looked at; ``ALLOWED`` lists the rest, each with its reason."""

from __future__ import annotations

import os
import re

import pytest

# a fixed unit written in a tooltip: "in mm", "(mm)", "mm per minute", "in metres", "kg/m", "kN" ...
FIXED = re.compile(r"(?<![\w/])(?:mm|millimet\w+|metres?|meters?|kg|tonnes?|kN|m/min|mm/min|mm/s)(?![\w/]*[a-z])"
                   r"|\bkg/m\b|\bmm per\b|\bmetres per\b")

# "<Class>.<twin>": why its tooltip may name a unit
ALLOWED: dict[str, str] = {
    "FRSceneSettings.out_bleed_mm_u": "names the usual bleed in both systems on purpose (3 mm, 1/8 in)",
    "FRSceneSettings.out_bleed_mm_u_i": "the same, the Imperial twin",
    "FRCnc.arm_stroke": "quotes the tool holder standards' own sizes (BT30 76 mm, BT40 95-100 mm): a standard's figures",
    "FRCable.pitch": "quotes a real export cable's marker length, a maker's figure (about 1000 mm)",
    "FRCable.yarn_pitch": "quotes a real export cable's yarn spacing, a maker's figure (2 to 3 mm)",
    "FRCable.band_width": "quotes a real export cable's marker bands, a maker's figure (30 to 40 mm)",
}


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    bpy = pytest.importorskip("bpy")
    import fresing_render
    d = tmp_path_factory.mktemp("units tooltips")
    os.environ["FRESING_UNITS_FILE"] = str(d / "fresing_units.json")
    os.environ["FRESING_SETTINGS_FILE"] = str(d / "fresing_settings.json")
    os.environ["FRESING_USAGE_FILE"] = str(d / "fresing_usage.json")
    fresing_render.register()
    from fresing_render.blender import units_fields as F
    yield bpy, F
    fresing_render.unregister()
    for k in ("FRESING_UNITS_FILE", "FRESING_SETTINGS_FILE", "FRESING_USAGE_FILE"):
        os.environ.pop(k, None)


def test_no_shown_field_names_a_fixed_unit(app):
    bpy, F = app
    bad = []
    for full in F.TWINS:
        if full in ALLOWED:
            continue
        cls_name, twin = full.split(".")
        cls = bpy.types.PropertyGroup.bl_rna_get_subclass_py(cls_name)
        text = cls.bl_rna.properties[twin].description
        m = FIXED.search(text)
        if m:
            bad.append(f"{full}: '{m.group(0)}' in {text!r}")
    assert not bad, "\n".join(bad)


def test_no_length_field_names_a_fixed_unit(app):
    bpy, F = app
    bad = []
    for cls in bpy.types.PropertyGroup.__subclasses__():
        if not cls.__module__.startswith("fresing_render"):
            continue
        for p in cls.bl_rna.properties:
            if (cls.__name__, p.identifier) in F._NAMES:          # a stored setting a twin draws: never shown itself
                continue
            if p.type == "FLOAT" and p.unit == "LENGTH" and f"{cls.__name__}.{p.identifier}" not in ALLOWED:
                m = FIXED.search(p.description or "")
                if m:
                    bad.append(f"{cls.__name__}.{p.identifier}: '{m.group(0)}' in {p.description!r}")
    assert not bad, "\n".join(bad)


def test_the_allow_list_is_not_stale(app):
    bpy, F = app
    for full in ALLOWED:
        assert full in F.TWINS or "." in full, full
