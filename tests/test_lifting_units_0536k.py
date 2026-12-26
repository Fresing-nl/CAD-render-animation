"""Task 0536k: plan sheets, drawings and DXF files in the project's Units for outputs – no Blender.

A sheet in Metric writes exactly what it wrote before (the old "m" / "mm" and the Metric choice), in Imperial every
length in ft, every mass in lb, force in kip, pressure in psi; a decimal comma where the outputs say so; a DXF's
coordinates in the Sizes unit and its header ($INSUNITS / $MEASUREMENT) saying which; the check rows written in the
screen units are written again in the sheet's; the multi-crane sheets (0612) in Imperial."""

from __future__ import annotations

import os
import re
import sys
import zlib

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_lifting_drawing_independent as H  # noqa: E402
import test_lifting_multi_sheet as MSH  # noqa: E402

from fresing_render.core import dxf  # noqa: E402
from fresing_render.core import lifting_drawing as LD  # noqa: E402
from fresing_render.core import lifting_multi as MM  # noqa: E402
from fresing_render.core import lifting_multi_sheet as S  # noqa: E402
from fresing_render.core import lifting_sheet as LS  # noqa: E402
from fresing_render.core import lifting_zones as Z  # noqa: E402
from fresing_render.core import units as U  # noqa: E402
from fresing_render.core import units_text as UT  # noqa: E402

from units_feet import FEET as IMP  # noqa: E402  (task 0705: written for decimal feet)
COMMA = U.Choice(U.METRIC, decimal=",")


def _texts(data: bytes) -> list:
    out = []
    for m in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", data, re.S):
        try:
            s = zlib.decompress(m.group(1))
        except zlib.error:
            s = m.group(1)
        out += [t.decode("cp1252").replace("\\(", "(").replace("\\)", ")") for t in re.findall(rb"\((.*?)\) Tj", s)]
    return out


def _header(text: str, name: str) -> str:
    lines = text.splitlines()
    return lines[lines.index(name) + 2].strip()


def _steps():
    return [H.hand_step(heading=a, units_title=f"Step {i}")[0] for i, a in enumerate((10.0, 100.0))]


# ---------------------------------------------------------------------------------------------------------------------

def test_lengths_in_each_choice():
    for old in ("m", "mm"):                                         # the plan's unit before 0536k, as before
        assert LD.length_text(12.3456, old) == LD.length_text(12.3456, LD.sheet_units(old))
    assert LD.length_text(12.3456, U.METRIC_CHOICE) == "12.35 m"
    assert LD.length_text(-0.5, LD.MM_PLAN) == "-500 mm"
    assert LD.length_text(12.35, IMP) == "40.5 ft"
    assert LD.length_text(12.35, COMMA) == "12,35 m"
    ft_in = U.Choice(U.IMPERIAL.copy(units={**U.IMPERIAL.units, "distance": "ft_in"}), decimal=".")
    assert LD.length_text(0.3048 * 2 + 0.0254 * 3, ft_in) == "2′ 3″"
    assert LS.size_text((1.2, 1.2), IMP) == "3.9 x 3.9 ft"
    assert LS.size_text((1.2, 1.2), ft_in) == "3′ 11 1/4″ x 3′ 11 1/4″"
    assert LD.force_text(220.0, IMP) == "49.46 kip" and LD.force_text(220.0, "m") == "220 kN"
    assert LD.pressure_text(121.0, IMP) == "17.5 psi" and LD.pressure_text(121.0, "mm") == "121 kPa"
    assert LD.mass_text(8.4, IMP) == f"18{U.NBSP}519 lb" and LD.mass_text(8.4, "m") == "8.40 t"


def test_the_legend_names_every_kind():
    assert LD.legend("m") == "Lengths in m · masses in t · forces in kN · ground pressure in kPa"
    assert LD.legend("mm").startswith("Lengths in mm")
    assert LD.legend(IMP) == "Lengths in ft · masses in lb · forces in kip · ground pressure in psi"


def test_a_metric_sheet_writes_what_it_wrote_before_and_names_its_units():
    for old in ("m", "mm"):
        a = _texts(LS.sheet_pdf(H._info(units=old), _steps(), "A4"))
        b = _texts(LS.sheet_pdf(H._info(units=LD.sheet_units(old)), _steps(), "A4"))
        assert a == b
        assert LD.legend(old) in a
    text = " ".join(a)
    assert " ft" not in text and " lb" not in text


def test_an_imperial_sheet_and_the_comma():
    text = " ".join(_texts(LS.sheet_pdf(H._info(units=IMP), _steps(), "A4")))
    assert "Lengths in ft · masses in lb" in text
    assert re.search(r"\d ft", text) and re.search(r"\d(\.\d)? psi", text), text[:400]
    assert not re.search(r"\d m\b|\d mm\b|\d kPa\b|\d kN\b", text), re.findall(r".{20}\d (?:m|mm|kPa|kN)\b", text)
    comma = " ".join(_texts(LS.sheet_pdf(H._info(units=COMMA), _steps(), "A4")))
    assert re.search(r"\d,\d\d m\b", comma) and not re.search(r"\d\.\d\d m\b", comma)


def test_the_dxf_unit_and_its_header():
    st = _steps()[0]
    for make in (LD.plan_view, LD.side_view):
        old = LD.to_dxf(make(st, (180.0, 150.0), "m"))
        assert LD.to_dxf(make(st, (180.0, 150.0), U.METRIC_CHOICE)) == old       # a metric DXF is the same file
        assert _header(old, "$INSUNITS") == "4" and _header(old, "$MEASUREMENT") == "1"
        assert "lengths in mm" in old
        imp = LD.to_dxf(make(st, (180.0, 150.0), IMP))
        assert _header(imp, "$INSUNITS") == "1" and _header(imp, "$MEASUREMENT") == "0"
        assert "lengths in in" in imp
        a = [e for e in dxf.read(old) if e["type"] == "LINE"]
        b = [e for e in dxf.read(imp) if e["type"] == "LINE"]
        assert len(a) == len(b) > 10
        for ea, eb in zip(a, b):                                    # the same drawing, in inches
            for code in (10, 20, 11, 21):
                assert float(eb[code]) == pytest.approx(float(ea[code]) / 25.4, abs=1e-4)
    cm = U.Choice(U.METRIC.copy(units={**U.METRIC.units, "size": "cm"}), decimal=".")
    assert _header(LD.to_dxf(LD.plan_view(st, (180.0, 150.0), cm)), "$INSUNITS") == "5"


def test_the_drawings_words_in_imperial():
    st = _steps()[0]
    words = " ".join(e.text for e in LD.plan_view(st, (180.0, 150.0), IMP).entities() if e.kind == "text")
    assert re.search(r"radius \d+(\.\d)? ft", words) and " kip" in words and " m " not in words, words


def test_rows_written_again_in_the_sheets_units():
    s = "Worst 27.9 t at 12.35 m (limit 24.0 t), 121 kPa entered; 1 234 kN; frame 12, 50 %"
    assert UT.retext(s, U.METRIC_CHOICE, U.Choice(U.METRIC, decimal=".")) == s          # the same units: untouched
    out = UT.retext(s, U.METRIC_CHOICE, IMP).replace(U.NBSP, " ")
    assert out == ("Worst 61 509 lb at 40.5 ft (limit 52 911 lb), 17.5 psi entered; 277.41 kip; frame 12, 50 %"), out
    assert UT.retext("12,35 m", COMMA, U.METRIC_CHOICE) == "12.35 m"
    assert UT.retext("Rating 6.0 t", IMP, U.METRIC_CHOICE) == "Rating 6.0 t"           # no lb in it: nothing to do


def test_using_puts_the_users_choice_back():
    was = U.current()
    with pytest.raises(RuntimeError):
        with U.using(IMP):
            assert U.show(1.0, "distance") == "3.3 ft"
            raise RuntimeError("stop")
    assert U.current() is was


def test_the_html_sheets_pictures_in_imperial():
    view = {"slew": (0.0, 0.0), "rings": [(20.0, "ok")], "zone": [(-5, -5), (5, -5), (5, 5), (-5, 5)]}
    assert "20 m" in Z.plan_svg(view) and Z.plan_svg(view, units="m") == Z.plan_svg(view)
    svg = Z.plan_svg(view, units=IMP)
    assert "65.6 ft" in svg and " m<" not in svg
    rng = Z.range_svg([(5.0, 30.0), (20.0, 10.0)], [(10.0, 20000.0)], 18.0, 15.0, units=IMP)
    assert "radius (ft)" in rng and "chart capacity (lb)" in rng and f"44{U.NBSP}092" in rng
    assert Z.range_svg([(5.0, 30.0), (20.0, 10.0)], [(10.0, 20000.0)], 18.0, 15.0) == \
        Z.range_svg([(5.0, 30.0), (20.0, 10.0)], [(10.0, 20000.0)], 18.0, 15.0, units="m")


def test_the_multi_crane_sheets_in_imperial():
    lift = MSH.T.column(plumb_limit=2.0, plumb_by="J. Smit", apart_m=3.05, apart_by="J. Smit")
    MM.propose(lift, MSH.T.upend(lift))
    info = LS.Info(project="demo", lift="", date="2026-12-13", version="0.2.x", units=IMP)
    with U.using(IMP):                                              # the app gathers in the outputs' units
        d = S.gather(lift, info)
    d.views = S.event_views(lift, d.events)
    text = " ".join(S.texts(S.combined_pdf(d))) + " " + " ".join(S.texts(S.crane_pdf(d, d.cranes[0].key)))
    assert "Lengths in ft · masses in lb" in text
    assert "share of the load (lb)" in text and "Distance between the cranes (booms, ropes, hook blocks) (ft)" in text
    assert re.search(r"\d lb", text) and re.search(r"\d ft", text)
    assert not re.search(r"\d\.\d\d t\b|\d\.\d\d m\b", text), re.findall(r".{15}\d\.\d\d [tm]\b", text)
    dr = LD.multi_plan_view(d.views[0], (180.0, 140.0), IMP)
    assert _header(LD.to_dxf(dr), "$INSUNITS") == "1"


def test_the_rigging_words_follow_the_outputs():
    """The gear's labels are written in t (Rigging panel); on an Imperial sheet they read in lb, on Metric as they were."""
    from fresing_render.core import units as U
    from fresing_render.core import units_text as UT
    words = "Sling: Chain 4-leg, 5.3 t per leg; Shackle 4.75 t; 4 legs (4 taut)"
    assert UT.retext(words, U.METRIC_CHOICE, U.METRIC_CHOICE) == words
    got = UT.retext(words, U.METRIC_CHOICE, U.Choice(U.IMPERIAL, decimal="."))
    assert got == f"Sling: Chain 4-leg, 11{U.NBSP}684 lb per leg; Shackle 10{U.NBSP}472 lb; 4 legs (4 taut)", got
