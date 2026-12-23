"""Task 0536a (study 0536, route B): the app's own units helper ``core/units.py`` – no Blender for the helper itself;
the ``_mm()`` comparison imports the Blender modules that hold one (bpy as a module)."""

from __future__ import annotations

import json
import math
import random
import time

import numpy as np
import pytest

from fresing_render.core import units as U

M = U.METRIC_CHOICE
I = U.IMPERIAL_CHOICE
SP = U.NBSP


def _with(kind, key, base=M, **kw):
    """A choice whose unit for ``kind`` is ``key``."""
    return base.replace(preset=base.preset.copy(units={**base.preset.units, kind: key}), **kw)


# ---------------------------------------------------------------------------
# the prototype's checks (tasks/0536/test_units_proto.py), kind "length" now "size"
# ---------------------------------------------------------------------------

def test_show_metric_as_the_app_writes_today():
    assert U.show(12.5, "size", choice=M) == f"12{SP}500.0 mm"
    assert U.show(0.0135, "size", choice=M, decimals=1) == "13.5 mm"
    assert U.show(124.0, "distance", choice=M) == "124.00 m"
    assert U.show(12.5, "mass", stored="t", choice=M) == "12.50 t"
    assert U.show(5000.0, "feed", stored="mm/min", choice=M) == "5000 mm/min"


def test_show_imperial():
    assert U.show(0.0254, "size", choice=I) == "1.000 in"
    assert U.show(0.0135, "size", choice=I) == "0.531 in"                 # pick 5: decimal inches
    assert U.show(124.0, "distance", choice=I) == "406′ 9 7/8″"          # task 0705 (0663 pick 4): feet + inches
    assert U.show(124.0, "distance", unit="ft", choice=I) == "406.8 ft"
    assert U.show(12.5, "mass", stored="t", choice=I) == f"27{SP}558 lb"
    assert U.show(0.6858, "size", unit="ft_in", choice=I) == "2′ 3″"
    assert U.show(0.6921, "size", unit="ft_in", choice=I) == "2′ 3 1/4″"
    assert U.show(5000.0, "feed", stored="mm/min", choice=I) == "196.9 in/min"


@pytest.mark.parametrize("text,kind,choice,want", [
    ("300", "size", M, 0.3), ("300", "size", I, 300 * 0.0254), ("1.5 m", "size", I, 1.5),
    ("2 ft 3 in", "size", M, 0.6858), ("2' 3\"", "size", M, 0.6858), ("2′ 3″", "size", M, 0.6858),
    ("2ft3in", "size", M, 0.6858), ("2 ft 3", "size", M, 0.6858), ("3 1/2 in", "size", M, 3.5 * 0.0254),
    ("1/2 in", "size", I, 0.0127), ("1 m 20 cm", "size", M, 1.2), ("2,5", "distance", M, 2.5),
    ("1 500", "size", M, 1.5), ("1 500 mm", "size", M, 1.5), ("−12.5", "size", M, -0.0125),
    ("12.5 t", "mass", I, 12500.0), ("10 sh tn", "mass", M, 9071.847), ("27 558 lb", "mass", M, 12500.03),
    ("45°", "angle", M, math.pi / 4), ("0.5 rad", "angle", M, 0.5), ("10 kn", "speed", M, 5.1444),
    ("50 kips", "force", M, 222411.0), ("120 kPa", "pressure", I, 120000.0), ("17.4 psi", "pressure", M, 119969.0),
])
def test_read(text, kind, choice, want):
    assert U.read(text, kind, choice=choice) == pytest.approx(want, rel=1e-4)


def test_read_into_a_setting_that_stores_mm():
    assert U.read("2 in", "size", stored="mm", choice=M) == pytest.approx(50.8)


@pytest.mark.parametrize("text,why", [
    ("", "Type a number"), ("abc", "not a number"), ("12 kg", "not a unit of sizes"), ("2,5,3", "not one number"),
])
def test_read_refuses_with_a_plain_reason(text, why):
    with pytest.raises(U.ReadError, match=why):
        U.read(text, "size", choice=M)


@pytest.mark.parametrize("sign", [".", ","])
def test_round_trip_every_unit(sign):
    for kind, kind_units in U.KINDS.items():
        for key, u in kind_units.items():
            ch = _with(kind, key, decimal=sign)
            for v in (0.001, 0.75, 12.5, 980.0, -3.25):
                si = v * u.factor if key != "ft_in" else v
                text = U.show(si, kind, decimals=6, choice=ch)
                back = U.read(text, kind, choice=ch)
                tol = (U.IN / 32) if key == "ft_in" else abs(si) * 1e-5 + 1e-12
                assert abs(back - si) <= tol, (kind, key, v, text, back)


def test_system_reads_custom_after_one_change():
    p = U.IMPERIAL.copy()
    assert U.system_of(p) == "imperial"
    p.units["distance"] = "m"
    assert U.system_of(p) == "custom"
    assert U.system_of(U.METRIC) == "metric"
    assert U.system_of(U.METRIC.copy(decimals={"size": 2})) == "custom"
    assert I.system == "imperial" and M.system == "metric"


# ---------------------------------------------------------------------------
# kinds, presets
# ---------------------------------------------------------------------------

def test_thirteen_kinds_each_with_a_title_and_both_presets():
    assert len(U.KINDS) == 13
    for kind in U.KINDS:
        assert U.TITLES[kind] and U.EXAMPLES[kind]
        assert U.METRIC_UNITS[kind] in U.KINDS[kind] and U.IMPERIAL_UNITS[kind] in U.KINDS[kind]
    assert U.METRIC.units["volume"] == "l" and U.IMPERIAL.units["volume"] == "us_gal"
    assert U.METRIC.units["acceleration"] == "mm_s2" and U.IMPERIAL.units["acceleration"] == "in_s2"
    assert U.METRIC.units["sea_speed"] == U.IMPERIAL.units["sea_speed"] == "kn"      # pick 7
    assert U.METRIC.knot == U.IMPERIAL.knot == "kn"                                  # owner 23:03: kn standard


def test_every_stored_unit_names_a_kind():
    dims = set(U._DIMENSION.values())
    for name, (dim, factor) in U.STORED.items():
        assert dim in dims and factor > 0, name
    with pytest.raises(ValueError):
        U.show(1.0, "mass", stored="mm", choice=M)


def test_preset_round_trip_through_json():
    mine = U.Preset("Site US", "mine", {**U.IMPERIAL_UNITS, "distance": "m", "size": "ft_in"}, {"mass": 1},
                    decimal=",", knot="kt", fraction=64)
    for p in (U.METRIC, U.IMPERIAL, mine):
        back, notes = U.from_dict(json.loads(json.dumps(p.to_dict())))
        assert back == p and notes == []
    assert U.system_of(mine) == "custom"


def test_preset_unknown_kind_and_unit_are_left_out_with_a_note():
    d = U.IMPERIAL.to_dict()
    d["units"]["temperature"] = "F"
    d["units"]["distance"] = "furlong"
    p, notes = U.from_dict(d)
    assert p.units["distance"] == "m" and p.units["mass"] == "lb"
    assert any("temperature" in n and "left out" in n for n in notes)
    assert any("furlong" in n and "distances" in n for n in notes)


def test_preset_from_a_newer_format_is_read_as_far_as_known():
    d = U.IMPERIAL.to_dict()
    d.update(format=U.FORMAT + 1, colour="blue", level="team")
    p, notes = U.from_dict(d)
    assert p.units == U.IMPERIAL_UNITS and p.level == "mine"
    assert any("newer" in n for n in notes)


@pytest.mark.parametrize("bad,word", [
    (None, "Not a unit preset"), ("Metric", "Not a unit preset"), ({"units": {"size": "in"}}, "no unit for"),
    ({"decimals": {"size": 9}}, "decimals"), ({"decimal": ";"}, "decimal sign"), ({"knot": "kts"}, "knot"),
    ({"fraction": 8}, "fraction"),
])
def test_preset_never_crashes_on_bad_data(bad, word):
    p, notes = U.from_dict(bad)
    assert isinstance(p, U.Preset) and any(word in n for n in notes), notes
    assert p.knot in U.KNOTS and p.fraction in U.FRACTIONS and p.decimal in (None, ",", ".")


# ---------------------------------------------------------------------------
# decimal sign: user > organisation > PC > point
# ---------------------------------------------------------------------------

def test_resolve_decimal_order():
    assert U.resolve_decimal(",", ".", ".") == ","
    assert U.resolve_decimal(None, ",", ".") == ","
    assert U.resolve_decimal(None, None, ",") == ","
    assert U.resolve_decimal(None, None, None) == "."
    assert U.resolve_decimal("x", ";", "") == "."


def test_choice_sign_user_preset_organisation_pc():
    comma = U.METRIC.copy(decimal=",")
    assert U.Choice(U.METRIC, pc=",").sign == ","
    assert U.Choice(U.METRIC, organisation=".", pc=",").sign == "."
    assert U.Choice(comma, organisation=".", pc=".").sign == ","
    assert U.Choice(comma, decimal=".", organisation=",").sign == "."
    assert U.Choice(U.METRIC).sign == "."
    assert U.Choice(U.METRIC, decimal=",").sign == ","          # 0536b's tip: choice.sign == ","


def test_pc_decimal_is_windows_only_and_never_fails():
    assert U.pc_decimal("linux", read=lambda: ",") is None
    assert U.pc_decimal("win32", read=lambda: ",") == ","
    assert U.pc_decimal("win32", read=lambda: ".") == "."
    assert U.pc_decimal("win32", read=lambda: "·") is None
    assert U.pc_decimal("win32", read=lambda: 1 / 0) is None


def test_the_comma_shows_and_groups_with_a_space():
    c = U.Choice(U.METRIC, decimal=",")
    assert U.show(1234567.25, "size", stored="mm", decimals=2, choice=c) == f"1{SP}234{SP}567,25 mm"
    assert U.show(-12.5, "size", choice=c) == f"−12{SP}500,0 mm"
    assert U.show(-0.00001, "size", choice=c) == "0,0 mm"                  # never "−0,0"
    assert U.show(12000.0, "turning", stored="rpm", choice=c) == f"12{SP}000 rpm"
    assert U.show(float("nan"), "size", choice=c) == "–" and U.show(None, "size", choice=c) == "–"


def test_output_choice_project_units_win_and_keep_on_another_pc():
    user = U.Choice(U.IMPERIAL, decimal=",", knot="kt", pc=",")
    assert U.output_choice(None, user) is user and U.output_choice({}, user) is user      # "As my units"
    stored = U.Choice(U.METRIC.copy(name="Company metric", level="company"), organisation=".", knot="kt").as_units()
    assert stored["decimal"] == "." and stored["knot"] == "kt" and stored["units"]["size"] == "mm"
    out = U.output_choice(json.loads(json.dumps(stored)), user)       # a client's PC: comma, imperial, no preset
    assert U.show(12.5, "size", choice=out) == f"12{SP}500.0 mm"
    assert U.show(5.0, "sea_speed", stored="knots", choice=out) == "5.0 kt"
    follow = U.METRIC.to_dict()                                       # stored without a sign: organisation > PC
    assert U.output_choice(follow, U.Choice(U.IMPERIAL, decimal=".", organisation=",")).sign == ","
    assert U.output_choice(follow, U.Choice(U.IMPERIAL, decimal=".", pc=",")).sign == ","


def test_current_choice_takes_the_pc_sign(monkeypatch):
    monkeypatch.setattr(U, "_CURRENT", [])
    monkeypatch.setattr(U, "pc_decimal", lambda *a, **k: ",")
    assert U.current().sign == "," and U.show(0.0125, "size") == "12,5 mm"
    U.set_current(U.IMPERIAL_CHOICE)
    assert U.show(0.0254, "size") == "1.000 in" and U.read("2", "size") == pytest.approx(0.0508)


# ---------------------------------------------------------------------------
# read: ambiguous numbers, signs, spaces
# ---------------------------------------------------------------------------

def test_an_ambiguous_number_is_refused_in_plain_words():
    with pytest.raises(U.ReadError) as e:
        U.read("1,500", "size", choice=M)
    assert str(e.value) == "1,500 – did you mean 1500 or 1.5? Type 1500 or 1.5"
    comma = U.Choice(U.METRIC, decimal=",")
    with pytest.raises(U.ReadError) as e:
        U.read("1.500", "size", choice=comma)
    assert str(e.value) == "1.500 – did you mean 1500 or 1,5? Type 1500 or 1,5"
    for text in ("12,500", "-1,500 mm", "1 500,250", "2 ft 1,500 in"):
        with pytest.raises(U.ReadError, match="did you mean"):
            U.read(text, "size", choice=M)


@pytest.mark.parametrize("text,choice,want", [
    ("1,500", U.Choice(U.METRIC, decimal=","), 0.0015), ("1.500", M, 0.0015), ("0,500", M, 0.0005),
    ("1,5000", M, 0.0015), ("1,50", M, 0.0015), (",5", M, 0.0005), (f"12{SP}500", M, 12.5),
    ("12 500 mm", M, 12.5), ("+3 mm", M, 0.003), ("2 ft + 3 in", M, 0.6858), ("  4  mm ", M, 0.004),
])
def test_unambiguous_numbers_read(text, choice, want):
    assert U.read(text, "size", choice=choice) == pytest.approx(want)


@pytest.mark.parametrize("text,why", [
    ("1,234.5", "not one number"), ("2 mph", "not a unit of sizes"), ("1 m 20", "say its unit"),
    ("3 1/0 in", "over 0"), ("2 ft - 3 in", "minus only at the start"), ("12 furlongs", "'furlongs' is not a unit"),
])
def test_more_refusals(text, why):
    with pytest.raises(U.ReadError, match=why):
        U.read(text, "size", choice=M)


def test_distances_read_feet_and_inches_and_size_units():
    assert U.read("2′ 3″", "distance", choice=I) == pytest.approx(0.6858)
    assert U.read("1.2 km", "distance", choice=I) == pytest.approx(1200.0)
    assert U.read("30", "distance", choice=_with("distance", "ft_in")) == pytest.approx(30 * U.FT)
    assert U.read("30", "size", choice=_with("size", "ft_in")) == pytest.approx(30 * U.IN)    # inches for sizes


# ---------------------------------------------------------------------------
# knot symbol, fractions, volume, acceleration, machine()
# ---------------------------------------------------------------------------

def test_knot_symbol_kn_or_kt():
    v = 10 * 1852 / 3600
    assert U.show(v, "sea_speed", choice=M) == "10.0 kn"
    assert U.show(v, "sea_speed", choice=M.replace(knot="kt")) == "10.0 kt"
    assert U.show(v, "sea_speed", choice=U.Choice(U.METRIC.copy(knot="kt"))) == "10.0 kt"
    assert U.show(v, "sea_speed", choice=U.Choice(U.METRIC.copy(knot="kt"), knot="kn")) == "10.0 kn"
    assert U.show(v, "speed", unit="kn", choice=M.replace(knot="kt")) == "10.0 kt"
    assert U.show(5.0, "sea_speed", stored="knots", choice=I) == "5.0 kn"
    assert U.show(12.0, "force", choice=M) == "0.012 kN"          # kN (force) is not kn (knots); never "0.0" (0705)
    for t in ("10 kn", "10 kt", "10 knots"):
        assert U.read(t, "sea_speed", choice=M) == pytest.approx(v)
    assert U.read("10 kN", "force", choice=M) == pytest.approx(10000.0)


@pytest.mark.parametrize("step,want", [(16, "9/16″"), (32, "17/32″"), (64, "35/64″")])
def test_feet_and_inches_fraction_precision(step, want):
    ch = U.Choice(U.IMPERIAL.copy(fraction=step))
    assert U.show(0.0137, "size", unit="ft_in", choice=ch) == want
    assert U.read(want, "size", choice=ch) == pytest.approx(eval(want[:-1]) * U.IN)


def test_feet_and_inches_texts():
    ch = U.Choice(U.IMPERIAL.copy(fraction=16))
    assert U.show(0.0135, "size", unit="ft_in", choice=ch) == "9/16″"          # 13.5 mm at 1/16″ (the brief)
    assert U.show(-0.6921, "size", unit="ft_in", choice=ch) == f"{U.MINUS}2′ 3 1/4″"
    assert U.show(0.0, "size", unit="ft_in", choice=ch) == "0″"
    assert U.show(0.3048 * 12, "distance", unit="ft_in", choice=ch) == "12′ 0″"
    assert U.show(0.3048, "distance", stored="m", unit="ft_in", choice=ch) == "1′ 0″"


def test_volume_and_acceleration():
    assert U.show(0.02, "volume", choice=M) == "20.00 l"
    assert U.show(0.02, "volume", choice=I) == "5.28 US gal"
    assert U.show(1500.0, "volume", stored="cm³", unit="cm3", choice=M) == f"1500.0 cm³"
    assert U.show(0.5, "acceleration", choice=M) == "500 mm/s²"
    assert U.show(0.5, "acceleration", choice=I) == "19.7 in/s²"
    assert U.show(250.0, "acceleration", stored="mm/s²", choice=M) == "250 mm/s²"
    assert U.read("5 US gal", "volume", choice=M) == pytest.approx(0.018927, rel=1e-5)
    assert U.read("1500 cm³", "volume", choice=I) == pytest.approx(0.0015)
    assert U.read("2 L", "volume", choice=I) == pytest.approx(0.002)
    assert U.read("2 m/s²", "acceleration", choice=M) == pytest.approx(2.0)
    assert U.read("100", "acceleration", stored="mm/s²", choice=M) == pytest.approx(100.0)


def test_machine_always_a_point_never_grouped():
    assert U.machine(12.5, 3) == "12.500"
    assert U.machine(1234567.25, 2) == "1234567.25"
    assert U.machine(-0.0001, 3) == "0.000" and U.machine(-1.5, 1) == "-1.5"
    assert U.machine(0.1, 6, trim=True) == "0.1" and U.machine(3.0, 4, trim=True) == "3"
    assert U.machine(np.float32(2.5), 2) == "2.50"
    for bad in (float("nan"), float("inf")):
        with pytest.raises(ValueError):
            U.machine(bad, 3)


def test_show_options():
    assert U.show(0.0125, "size", unit="mm", decimals=3, trim=True, choice=M) == "12.5 mm"
    assert U.show(123.4567891, "size", stored="mm", sig=6, word=False, choice=M) == "123.457"
    assert U.show(45.0, "angle", stored="deg", choice=M) == "45.0°"
    assert U.show(1234.5, "size", stored="mm", decimals=1, choice=U.PLAIN) == "1234.5 mm"
    assert U.show(-12345.0, "size", stored="mm", decimals=0, choice=U.PLAIN) == "-12345 mm"


# ---------------------------------------------------------------------------
# the private _mm() formatters: the same text, byte for byte, as before task 0536a
# ---------------------------------------------------------------------------

def _old_flex(metres):                       # blender/flex.py, blender/spool.py
    mm = metres * 1000.0
    return f"{mm:.1f}" if abs(mm) < 10.0 else f"{mm:.0f}"


def _old_tracks_blender(m):
    return f"{m * 1000.0:.0f}" if abs(m) >= 0.01 else f"{m * 1000.0:.1f}"


def _old_ui_flex(metres):
    return f"{metres * 1000.0:.0f} mm"


def _old_import_options(v):
    return f"{v:g}"


def _old_tools(v):
    return f"{v * 1000:.2f}".rstrip("0").rstrip(".")


def _old_tracks_core(m):
    return f"{m * 1000.0:.1f}"


def _old_weld_cad(x):
    v = round(x * 2000.0) / 2.0
    return f"{v:.0f}" if abs(v - round(v)) < 1e-9 else f"{v:.1f}"


def _old_weld_symbols(x):
    v = float(x) * 1000.0
    if not math.isfinite(v):
        return "?"
    whole = math.floor(v + 0.5)
    if abs(v - whole) < 0.05 or v >= 20.0:
        return str(int(whole))
    return f"{math.floor(v * 10.0 + 0.5) / 10.0:.1f}"


def _old_lifting(a, b):
    return "not found" if a is None else f"{np.linalg.norm(np.asarray(a) - np.asarray(b)) * 1000:.1f} mm off"


def _values(seed=536):
    """Metres: zero, signs, ties, the brief's list, random over 1 µm … 100 km, as float64, float32 and NumPy."""
    rnd = random.Random(seed)
    vals = [0.0, -0.0, 0.0005, 0.00049, 0.00005, 0.0125, 12.5, 1.2345, -0.0003, -0.012, 0.00999, 0.01, 0.00995,
            0.009999, 0.00025, 0.00075, 0.0045, 0.01995, 0.02, 1.2345, 1234.5, 0.0015, 0.0025, 0.0105, 0.1, 2.0]
    for _ in range(3000):
        v = 10 ** rnd.uniform(-6, 5) * rnd.choice((1, -1))
        vals += [v, round(v, 4), round(v * 2000) / 2000]
    vals += [rnd.randrange(-200000, 200000) / 20000 for _ in range(2000)]        # ties at the decimals
    out = []
    for v in vals:
        out += [v, -v, float(np.float32(v)), np.float64(v), np.float32(v)]
    return out


def _same(old, new, *args):
    try:
        want = old(*args)
    except Exception as e:  # noqa: BLE001 - the new body must fail the same way
        with pytest.raises(type(e)):
            new(*args)
        return
    got = new(*args)
    assert got == want, (args, want, got)


@pytest.mark.parametrize("module,attr,old", [
    ("fresing_render.blender.flex", "_mmu", _old_flex), ("fresing_render.blender.spool", "_mmu", _old_flex),
    ("fresing_render.blender.tracks", "_mmu", _old_tracks_blender), ("fresing_render.core.tracks", "_mmu", _old_tracks_core),
    ("fresing_render.blender.ui_flex", "_mm", _old_ui_flex),
])
def test_cable_mm_texts_read_as_before_in_metric(module, attr, old):
    """Task 0536f: these formatters now say the user's Sizes unit; on Metric with the point choice they read as the
    old number + " mm" (below 10 000 mm and not negative – there the grouping space and the minus sign come in)."""
    import importlib
    new = getattr(importlib.import_module(module), attr)
    U.set_current(U.METRIC_CHOICE)
    try:
        for v in (0.0, 0.0004, 0.0045, 0.00995, 0.0123, 0.25, 1.5, 9.9):
            want = old(v)
            assert new(v) == (want if want.endswith(" mm") else want + " mm"), (module, v)
    finally:
        U._CURRENT[:] = []


@pytest.mark.parametrize("module,old", [
    ("fresing_render.core.tools", _old_tools),
    ("fresing_render.core.weld_cad", _old_weld_cad), ("fresing_render.core.weld_symbols", _old_weld_symbols),
])
def test_mm_formatters_are_byte_identical(module, old):
    import importlib
    new = importlib.import_module(module)._mm
    vals = _values() + [float("nan"), float("inf"), -float("inf")]
    for v in vals:
        _same(old, new, v)


def test_import_options_mm_is_byte_identical_over_its_setting():
    """``min_mm`` is a setting in mm (float32, ≥ 0); ``:g`` writes an exponent only below 0.0001 mm and from
    1 000 000 mm – outside what anyone types there."""
    from fresing_render.core import import_options
    rnd = random.Random(5)
    vals = [0.0, 0.5, 1.0, 2.5, 10.0, 12.3, 123.4, 0.001, 0.3, 99999.0]
    vals += [rnd.uniform(0.001, 100000.0) for _ in range(3000)] + [rnd.randrange(0, 100000) / 100 for _ in range(2000)]
    for v in vals + [float(np.float32(v)) for v in vals]:
        _same(_old_import_options, import_options._mm, v)


def test_lifting_mm_is_byte_identical():
    from fresing_render.blender import lifting
    rnd = np.random.default_rng(536)
    assert lifting._mm(None, (0, 0, 0)) == "not found"
    for _ in range(3000):
        a = rnd.normal(size=3) * 10 ** rnd.uniform(-5, 1)
        b = rnd.normal(size=3) * 0.001
        _same(_old_lifting, lifting._mm, a, b)
        _same(_old_lifting, lifting._mm, a, a)


# ---------------------------------------------------------------------------
# speed: far below a redraw (web machine: show ≤ 2 µs, read ≤ 20 µs; looser here for busy runners)
# ---------------------------------------------------------------------------

def test_speed_is_far_below_a_redraw():
    n = 20000
    best_show = best_read = 1e9
    for _ in range(3):
        t = time.perf_counter()
        for i in range(n):
            U.show(i * 0.001, "size", choice=M)
        best_show = min(best_show, (time.perf_counter() - t) / n * 1e6)
        t = time.perf_counter()
        for _ in range(n // 10):
            U.read("2 ft 3 1/4 in", "size", choice=M)
        best_read = min(best_read, (time.perf_counter() - t) / (n // 10) * 1e6)
    print(f"\nshow: {best_show:.2f} µs a value, read: {best_read:.1f} µs a text")
    assert best_show < 10 and best_read < 100


def test_a_vessels_fixed_units():
    """Task 0839c: kW, seconds, degrees a minute, ship lengths – the same in every system."""
    for c in (U.METRIC_CHOICE, U.IMPERIAL_CHOICE):
        assert U.show_fixed(2300, "power", stored="kW", choice=c) == "2300 kW"
        assert U.show_fixed(12000e3, "power", choice=c) == f"12{SP}000 kW"
        assert U.show_fixed(6.72, "period", choice=c) == "6.7 s"
        assert U.show_fixed(720, "turn_rate", stored="deg_min", choice=c) == "720 °/min"
        assert U.show_fixed(2.5, "ship_lengths", choice=c) == "2.5 ship lengths"
        assert U.show_fixed(1, "ship_lengths", choice=c, trim=True) == "1 ship length"
    assert U.show_fixed(None, "power") == "–" == U.show_fixed(float("nan"), "power")
    c = U.METRIC_CHOICE
    assert U.read_fixed("3000 hp", "power", stored="kW", choice=c) == pytest.approx(2237.1, abs=0.01)
    assert U.read_fixed("2,3 MW", "power", stored="kW", choice=c) == pytest.approx(2300)
    assert U.read_fixed("12", "period", choice=c) == 12 and U.read_fixed("0.2 min", "period", choice=c) == pytest.approx(12)
    assert U.read_fixed("4 °/s", "turn_rate", stored="deg_min", choice=c) == pytest.approx(240)
    assert U.read_fixed("3.5 L", "ship_lengths", choice=c) == 3.5 == U.read_fixed("3,5 ship lengths", "ship_lengths", choice=c)
    for bad, words in (("", "Type a number"), ("fast", "not a number"), ("5 m", "not a unit"), ("1 2 3.4.5", "not one number")):
        with pytest.raises(U.ReadError, match=words):
            U.read_fixed(bad, "power", choice=c)
    assert not set(U.FIXED) & set(U.KINDS)
