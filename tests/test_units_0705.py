"""Task 0705 – units round 2 (review 0668 area A, user tests 0663 S-b): no Blender. Each test failed on main before
the task (0.2.5xx): the rows are named in each test's first line."""

from __future__ import annotations

import json
import math
import os
import shutil
import subprocess

import pytest

from fresing_render.core import units as U
from fresing_render.core import units_store as S
from fresing_render.core import units_text as UT
from fresing_render.core import measure as core

M, I = U.METRIC_CHOICE, U.IMPERIAL_CHOICE
SP = U.NBSP
WEB = os.path.join(os.path.dirname(__file__), "..", "fresing_render", "web")
NODE = shutil.which("node")


# --- 0663 pick 4: Imperial = feet + inches for distances; a plain "in" in the list ----------------------------------

def test_imperial_distances_are_feet_and_inches_and_inch_is_in_the_list():
    assert U.IMPERIAL.units["distance"] == "ft_in" and "in" in U.KINDS["distance"]
    assert U.show(1.61, "distance", choice=I) == "5′ 3 3/8″"
    assert U.show(1.61, "distance", unit="in", choice=I) == "63.4 in"
    assert U.read("63.4 in", "distance", choice=I) == pytest.approx(1.61036)
    U.set_current(I)
    try:
        assert core.fmt(1.61, core.MINE) == "5′ 3 3/8″" and core.fmt(0.0135, core.MINE) == "0.531 in"
    finally:
        U.set_current(U.Choice(U.METRIC))


def test_a_units_file_with_the_old_imperial_takes_the_new_one(tmp_path):
    p = tmp_path / S.FILE_NAME
    old = dict(U.IMPERIAL.to_dict(), units=dict(U.IMPERIAL_UNITS, distance="ft"), level="mine")
    p.write_text(json.dumps({"format": S.FORMAT, "version": S.VERSION, "working": old, "from": "Imperial"}),
                 encoding="utf-8")
    st = S.read(str(p))
    assert st.label() == "Imperial" and st.working.units["distance"] == "ft_in"
    own = dict(old, decimals={"distance": 2})                         # a changed set is the user's own: kept
    p.write_text(json.dumps({"format": S.FORMAT, "version": S.VERSION, "working": own, "from": "Imperial"}),
                 encoding="utf-8")
    assert S.read(str(p)).working.units["distance"] == "ft"


# --- 0668 A 1 – 3, 10 --------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("text", ["5 ton", "5 tons", "5 tn", "5 Ton"])
def test_a_bare_ton_is_refused(text):
    for ch in (M, I):
        with pytest.raises(U.ReadError, match="tonne.* short ton"):
            U.read(text, "mass", choice=ch)
    assert U.read("5 t", "mass", choice=I) == 5000.0
    assert U.read("5 sh tn", "mass", choice=M) == pytest.approx(5 * 2000 * U.LB)
    assert U.read("5 short tons", "mass", choice=M) == pytest.approx(5 * 2000 * U.LB)


def test_a_value_of_another_kind_raises_in_every_choice():
    tf = U.Choice(U.METRIC.copy(units=dict(U.METRIC_UNITS, force="tf")))
    for ch in (M, I, tf):
        with pytest.raises(ValueError, match="not a force value"):
            U.show(12.5, "force", stored="t", choice=ch)
    assert U.show(12.5, "mass", stored="t", choice=M) == "12.50 t"


def test_small_values_are_never_written_as_zero():
    assert U.show(3.0, "mass", choice=M) == "0.0030 t"
    assert U.show(1 / 60, "speed", choice=I) == "0.037 mph"
    assert UT.old(1 / 60, "speed", "m_min", 0, choice=I) == "0.037 mph"
    assert UT.old(1 / 60, "speed", "m_min", 0, choice=M) == "1 m/min"      # Metric texts as before
    assert UT.speed(0.02, choice=I) == "0.045 mph" and UT.kn(0.02, choice=I) == "0.0045 kip"
    assert UT.t(0.0001, choice=I) == "0.22 lb"
    assert U.show(0.0, "speed", choice=I) == "0.0 mph"                    # nothing is nothing
    assert U.show(-1e-12, "size", choice=M) == "0.0 mm"                   # lengths keep their decimals: noise is 0


# --- 0668 A 6 – 8: tonnes-force, plan sheets written again -------------------------------------------------------------

def test_an_outriggers_load_is_a_force():
    assert UT.tf(27.9, 1, choice=M) == "27.9 t"                           # Metric reads as before
    assert UT.tf(27.9, 1, choice=I) == "61.51 kip"


def test_retext_converts_every_number_of_a_size_and_a_point():
    assert UT.retext("its 1.2 × 2.4 m mat", M, I) == "its 3′ 11 1/4″ × 7′ 10 1/2″ mat"
    feet = U.Choice(U.Preset("Imperial", "builtin", dict(U.IMPERIAL_UNITS, distance="ft")), decimal=".")
    assert UT.retext("its 1.2 × 2.4 m mat", M, feet) == "its 3.9 × 7.9 ft mat"
    assert UT.retext("at (12.30, 4.50) m", M, feet) == "at (40.4, 14.8) ft"
    assert UT.retext("at (12.30, 4.50) m", M, I) == "at (40′ 4 1/4″, 14′ 9 3/16″)"
    comma = U.Choice(U.METRIC, decimal=",")
    assert UT.retext("at (12,30; 4,50) m", comma, M) == "at (12.30, 4.50) m"


def test_retext_tells_a_tonne_force_from_a_tonne():
    tf = U.Choice(U.METRIC.copy(units=dict(U.METRIC_UNITS, force="tf")), decimal=".")
    assert UT.retext("Rope pull 12.5 t", tf, I) == "Rope pull 27.56 kip"
    assert UT.retext("Load 12.5 t", tf, I) == f"Load 27{SP}558 lb"
    assert UT.retext("Outrigger A carries 27.9 t: 121 kPa", M, I) == "Outrigger A carries 61.51 kip: 17.5 psi"
    assert UT.retext("27.9 t", M, I, "Outriggers and mats") == "61.51 kip"      # a row's value: its title says so
    assert UT.retext("The chart carries 12.5 t", M, I) == f"The chart carries 27{SP}558 lb"


# --- 0668 A 11, 12, 14 -----------------------------------------------------------------------------------------------

def test_areas_follow_the_sizes_unit():
    assert UT.area(1234.0, choice=M) == "1234 mm²" and UT.area(1234.0, choice=I) == "1.91 in²"


def test_the_twin_tooltips_name_both_units():
    src = open(os.path.join(os.path.dirname(__file__), "..", "fresing_render", "blender", "props.py"),
               encoding="utf-8").read()
    assert "(85 to 130 ft) is usual in 20 to 50 m (65 to 165 ft) of water" in src
    assert "5 to 10 m (16 to 33 ft) is a usual North Sea" in src


def test_company_units_name_their_pc_check_line():
    from fresing_render.core import functions as F
    entry = F.FUNCTIONS["help.units_org"]
    assert "app.units" in entry.pccheck


# --- the 3D page (0663 S-b 11): its unit buttons say what they show ----------------------------------------------------

def _node(code: str):
    out = subprocess.run([NODE, "-e", code], capture_output=True, text=True, timeout=60, check=True)
    return json.loads(out.stdout)


@pytest.mark.skipif(NODE is None, reason="no node")
def test_the_pages_unit_buttons_are_m_ft_and_ft_in():
    js = json.dumps(os.path.join(WEB, "fr_units.js"))
    feet = U.Choice(U.Preset("Feet", "mine", dict(U.IMPERIAL_UNITS, distance="ft")), decimal=".")
    got = _node(f"const U = require({js}); const e = {json.dumps(I.as_units())}, f = {json.dumps(feet.as_units())},"
                f" m = {json.dumps(M.as_units())};"
                "console.log(JSON.stringify([U.MODES, U.mode(U.choice(e)), U.mode(U.choice(f)), U.mode(U.choice(m)),"
                " U.show(1.61, 'distance', U.builtin('feet', e)), U.show(1.61, 'distance', U.builtin('imperial', e)),"
                " U.show(1 / 60, 'speed', U.choice(e))]));")
    assert got == [[["metric", "m"], ["feet", "ft"], ["imperial", "ft+in"]], "imperial", "feet", "metric", "5.3 ft",
                   "5′ 3 3/8″", "0.037 mph"]
    tools = open(os.path.join(WEB, "fr_tools.js"), encoding="utf-8").read()
    assert "['metric', 'Metric']" not in tools and "FRUnits.MODES" in tools


def test_pdf_and_dxf_keep_feet_and_inches_marks():
    from fresing_render.core import dxf, pdf
    assert pdf.encode("5′ 3 3/8″ −2") == b"5' 3 3/8\" -2"
    assert dxf.ascii_text("5′ 3 3/8″ −2") == "5' 3 3/8\" -2"
    assert math.isclose(pdf.text_width("5′", 10), pdf.text_width("5'", 10))
