"""Task 0536d: settings shown in the user's units – ``core/units.field_unit`` (pure) and the shown twins of
``blender/units_fields.py`` (bpy module): a round trip per kind in Metric, Imperial and with a decimal comma, a stored
value never changed by a switch, the labels, the saved-fields list without the twins."""

from __future__ import annotations

import json
import os

import pytest

from fresing_render.core import units as U

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COMMA = U.Choice(U.METRIC, decimal=",")
COMMA_IMP = U.Choice(U.IMPERIAL, decimal=",")


# --- pure: which unit a field shows ------------------------------------------------------------------------------

@pytest.mark.parametrize("kind, stored, metric, imperial", [
    ("distance", None, "m", "ft"), ("distance", "m", "m", "ft"), ("size", "mm", "mm", "in"),
    ("mass", "t", "t", "lb"), ("force", "kN", "kN", "kip"), ("feed", "mm/min", "mm/min", "in/min"),
    ("feed", "mm/s", "mm/s", "in/min"), ("speed", "m/min", "m/min", "mph"), ("turning", "rpm", "rpm", "rpm"),
    ("acceleration", "mm/s²", "mm/s²", "in/s²"), ("sea_speed", "knots", "kn", "kn"), ("angle", "°", "°", "°")])
def test_the_unit_a_field_shows(kind, stored, metric, imperial):
    assert U.field_unit(kind, stored, U.METRIC_CHOICE)[1] == metric      # Metric: the field keeps its own unit
    f, word, imp = U.field_unit(kind, stored, U.IMPERIAL_CHOICE)
    assert word == imperial and imp == (word not in ("rpm", "kn", "°"))


@pytest.mark.parametrize("kind, stored", [("distance", None), ("size", "mm"), ("mass", "t"), ("force", "kN"),
                                          ("feed", "mm/min"), ("feed", "mm/s"), ("speed", "m/min"),
                                          ("turning", "rpm"), ("acceleration", "mm/s²"), ("sea_speed", "knots"),
                                          ("angle", "°")])
@pytest.mark.parametrize("choice", [U.METRIC_CHOICE, U.IMPERIAL_CHOICE, COMMA, COMMA_IMP])
def test_round_trip_per_kind(kind, stored, choice):
    f = U.field_unit(kind, stored, choice)[0]
    for v in (0.0, 0.25, 12.5, 30.48, 1234.5):
        shown = v * f
        assert shown / f == pytest.approx(v, rel=1e-12, abs=1e-12)
        # what the user reads, typed back through units.read in his unit, is the same stored value
        if choice.unit(kind).key != "ft_in" and not (stored and f == 1.0 and choice.unit(kind).word != stored):
            txt = U.show(v, kind, stored=stored, choice=choice, decimals=9, word=False)
            assert U.read(txt, kind, stored=stored, choice=choice) == pytest.approx(v, rel=1e-6, abs=1e-9)


def test_metric_factors_are_exactly_one():
    for kind, stored in (("distance", None), ("size", "mm"), ("mass", "t"), ("feed", "mm/min"), ("feed", "mm/s"),
                         ("speed", "m/min"), ("sea_speed", "knots"), ("turning", "rpm"), ("angle", "°")):
        assert U.field_unit(kind, stored, U.METRIC_CHOICE)[0] == 1.0, kind


def test_imperial_factors():
    assert U.field_unit("distance", None, U.IMPERIAL_CHOICE)[0] == pytest.approx(1 / 0.3048)
    assert U.field_unit("size", "mm", U.IMPERIAL_CHOICE)[0] == pytest.approx(1 / 25.4)
    assert U.field_unit("mass", "t", U.IMPERIAL_CHOICE)[0] == pytest.approx(1000 / 0.45359237)
    assert U.field_unit("feed", "mm/min", U.IMPERIAL_CHOICE)[0] == pytest.approx(1 / 25.4)
    ft_in = U.Choice(U.IMPERIAL.copy(units={**U.IMPERIAL_UNITS, "distance": "ft_in", "size": "ft_in"}))
    assert U.field_unit("distance", None, ft_in)[1] == "ft"       # a number field: decimal feet
    assert U.field_unit("size", "mm", ft_in)[1] == "in"           # … and inches for a size


# --- bpy: the shown twins ----------------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def app(tmp_path_factory):
    bpy = pytest.importorskip("bpy")
    import fresing_render
    d = tmp_path_factory.mktemp("units fields")
    os.environ["FRESING_UNITS_FILE"] = str(d / "fresing_units.json")
    os.environ["FRESING_SETTINGS_FILE"] = str(d / "fresing_settings.json")
    os.environ["FRESING_USAGE_FILE"] = str(d / "fresing_usage.json")
    fresing_render.register()
    from fresing_render.blender import units_fields as F
    yield bpy, F
    U.set_current(U.Choice(U.METRIC))
    fresing_render.unregister()
    for k in ("FRESING_UNITS_FILE", "FRESING_SETTINGS_FILE", "FRESING_USAGE_FILE"):
        os.environ.pop(k, None)


@pytest.fixture()
def metric(app):
    U.set_current(U.METRIC_CHOICE)
    yield app
    U.set_current(U.METRIC_CHOICE)


SAMPLES = [  # (path from the scene, stored key, value)
    ("fresing", "sea_depth", 31.5), ("fresing", "props_far", 42.0), ("fresing", "small_part_mm", 6.5),
    ("fresing.sea", "hs", 2.5), ("fresing.cnc", "rapid_x", 6000.0), ("fresing.cnc", "x_travel_to", 650.0),
    ("fresing.cnc", "accel_x", 800.0), ("fresing.lifting", "clearance_m", 3.05), ("fresing.toolpath", "rough_rpm", 9000.0),
    ("fresing.weather", "vessel_speed", 9.0),
]


def _owner(bpy, path):
    o = bpy.context.scene
    for part in path.split("."):
        o = getattr(o, part)
    return o


@pytest.mark.parametrize("path, key, value", SAMPLES)
def test_a_twin_reads_and_writes_the_stored_setting(metric, path, key, value):
    bpy, F = metric
    o = _owner(bpy, path)
    setattr(o, key, value)
    name = F.name_of(o, key)
    assert getattr(o, name) == pytest.approx(value, rel=1e-6)            # Metric: the number as stored
    U.set_current(U.IMPERIAL_CHOICE)
    name_i = F.name_of(o, key)
    kind, stored = F.TWINS[f"{type(o).__name__}.{name_i}"][1:]
    assert name_i.endswith("_i") == U.field_unit(kind, stored)[2]         # the imperial twin for an imperial unit
    assert getattr(o, key) == pytest.approx(value, rel=1e-6)             # a switch changes nothing stored
    f = U.field_unit(kind, stored)[0]
    assert getattr(o, name_i) == pytest.approx(value * f, rel=1e-5)
    setattr(o, name_i, getattr(o, name_i) * 2)                           # typed in the user's unit …
    assert getattr(o, key) == pytest.approx(value * 2, rel=1e-5)         # … stored in the setting's own


def test_imperial_water_depth_typed_100_ft(metric):
    bpy, F = metric
    s = bpy.context.scene.fresing
    U.set_current(U.IMPERIAL_CHOICE)
    assert F.label("Water depth", "distance") == "Water depth (ft)"
    s.sea_depth_m_i = 100.0
    assert s.sea_depth == pytest.approx(30.48, abs=1e-4)
    assert s.sea_depth_m == pytest.approx(100.0, abs=1e-3)                # the other twin reads the same number


def test_labels_follow_the_choice(metric):
    bpy, F = metric
    assert F.label("Max size", "size", "mm") == "Max size (mm)"
    assert F.label("X rapid", "feed", "mm/min") == "X rapid (mm/min)"
    assert F.label("Speed", "feed", "mm/s") == "Speed (mm/s)"
    assert F.label("Vessel", "sea_speed", "knots") == "Vessel (kn)"
    U.set_current(U.Choice(U.METRIC, knot="kt"))
    assert F.label("Vessel", "sea_speed", "knots") == "Vessel (kt)"
    U.set_current(U.IMPERIAL_CHOICE)
    assert F.label("Max size", "size", "mm") == "Max size (in)"
    assert F.label("Mass", "mass", "t") == "Mass (lb)"


def rna_properties(cls_name):
    """The registered properties of a class with twins: a group's, or a button's own form (task 1015a)."""
    import bpy
    cls = bpy.types.PropertyGroup.bl_rna_get_subclass_py(cls_name)
    if cls is not None:
        return cls.bl_rna.properties
    family, name = cls_name.split("_OT_")
    return getattr(getattr(bpy.ops, family.lower()), name).get_rna_type().properties


def test_every_twin_names_a_float_setting_and_has_a_tooltip(app):
    bpy, F = app
    assert len(F.TWINS) >= 120
    for full, (key, kind, stored) in F.TWINS.items():
        cls_name, twin = full.split(".")
        props = rna_properties(cls_name)
        assert props[key].type == "FLOAT", full
        assert props[twin].description, full
        assert "(mm)" not in props[twin].name and "(m)" not in props[twin].name, full
        assert kind in U.KINDS and (stored is None or stored in U.STORED), full


def test_twins_are_not_saved(app):
    bpy, F = app
    from fresing_render.blender import compat
    fields = compat.saved_fields()
    assert not [k for k in fields if k in F.TWINS]
    with open(os.path.join(ROOT, "tests", "data", "compat", "fields.json"), encoding="utf-8") as f:
        listed = json.load(f)["fields"]
    assert not [k for k in listed if k in F.TWINS]
    for full, (key, _kind, _stored) in F.TWINS.items():          # every stored setting still listed as before
        stored_name = full.split(".")[0] + "." + key
        if stored_name in fields:
            assert stored_name in listed, stored_name


def test_a_panel_draw_uses_the_twin(metric):
    bpy, F = metric

    class Lay:
        def __init__(self):
            self.calls = []

        def prop(self, owner, name, **kw):
            self.calls.append((name, kw.get("text")))

    s = bpy.context.scene.fresing
    lay = Lay()
    F.prop(lay, s, "sea_depth", text="Water depth")
    F.prop(lay, s, "sea_clarity")
    F.prop(lay, s, "exposure", text="Exposure")                        # not a shown setting: Blender's own field
    U.set_current(U.IMPERIAL_CHOICE)
    F.prop(lay, s, "sea_depth", text="Water depth")
    assert lay.calls == [("sea_depth_m", "Water depth (m)"), ("sea_clarity_u", "Water clarity (m)"),
                         ("exposure", "Exposure"), ("sea_depth_m_i", "Water depth (ft)")]


@pytest.mark.parametrize("choice, typed, want", [
    (U.METRIC_CHOICE, "2.5", 2.5), (U.METRIC_CHOICE, "2,5", 2.5), (U.METRIC_CHOICE, "2,", 2.0),
    (U.METRIC_CHOICE, "-", 0.0), (U.METRIC_CHOICE, "", 0.0), (U.METRIC_CHOICE, "2.5.", None),
    (U.IMPERIAL_CHOICE, "2.5", 63.5), (U.IMPERIAL_CHOICE, "-1,5", -38.1), (COMMA, "12,5", 12.5)])
def test_a_modal_reads_typed_keys_in_the_users_unit(metric, choice, typed, want):
    _bpy, F = metric
    U.set_current(choice)
    got = F.typed_number(typed, "size", "mm")                 # Place / Exploded views: stored in mm
    assert got == (None if want is None else pytest.approx(want, abs=1e-9))
    assert F.unit_word("size", "mm") == ("in" if choice.system == "imperial" else "mm")


def test_the_highlight_finds_a_setting_drawn_as_its_shown_field(metric):
    """A lesson / Show me / the function list point at the stored setting ("hs"); the panel draws its twin."""
    from fresing_render.blender import highlight, units_fields as UF
    assert UF.KEY_OF["hs_u"] == UF.KEY_OF["hs_u_i"] == "hs"
    assert UF.KEY_OF["sea_depth_m_i"] == "sea_depth"
    saved = dict(highlight._S)
    try:
        highlight._S.update(target={"panel": "", "button": "", "text": "", "prop": "hs", "fold": "", "chain": []},
                            marked=False, anywhere=False)
        lay = highlight._L(object(), False)
        assert lay._is_target(prop="hs_u_i") and lay._is_target(prop="hs")
        assert not lay._is_target(prop="tp")
    finally:
        highlight._S.clear()
        highlight._S.update(saved)
