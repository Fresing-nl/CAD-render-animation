"""Task 0533 (the user tests' picks L1–L5, T3) in plain Python: the clearance per kind of obstacle, the empty chart
CSV and its format, a boom length kept by choice, the crane form's new numbers, the sign-off boxes on the plan sheet."""

from __future__ import annotations

import os

import numpy as np
import pytest

from fresing_render.core import lifting, lifting_library as LL, lifting_zones as Z

from test_lifting_zones import _body, _obst, _slide

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.path.join(ROOT, "fresing_render", "data", "lifting")


# ---------------------------------------------------------------------------------------------------------------------
# L4: three clearance kinds

def _three():
    ob = _obst(("Power line 11 kV", (4, 0, 0), (5, 1, 1)), ("Crane B hook block", (0, 3.5, 0), (1, 4.5, 1)),
               ("Wall", (-4, 0, 0), (-3, 1, 1)))
    return ob, ["power", "machine", "structure"]


def test_each_kind_has_its_own_distance():
    ob, kinds = _three()
    c = Z.Clearances([_body("BOOM", (0, 0, 0), (1, 1, 1))], ob, _slide,
                     {"power": 6.10, "machine": 2.0, "structure": 1.0}, kinds)
    assert c.counts() == {"power": 1, "machine": 1, "structure": 1}
    # at J = 0: power line 3.0 m away (6.10 needed: red), the hook block 2.5 m (2.0: ok), the wall 3.0 m (1.0: ok)
    r = c.row({"J": 0.0})
    assert r.status == lifting.RED and "Power line" in r.words and "power line" in r.words
    assert "6.10 m needed from a power line" in r.words
    n = c.nearest({"J": 0.0})
    assert n.kind_of == "power" and n.distance == pytest.approx(3.0, abs=1e-6)
    # moved 3 m away from the line (J = -2.5): the wall is 0.5 m away (red against 1.0), the line 5.5 m (amber)
    r = c.row({"J": -2.5})
    assert r.status == lifting.RED and "Wall" in r.words and "(structure)" in r.words


def test_one_number_for_all_is_what_it_was():
    ob, kinds = _three()
    one = Z.Clearance([_body("BOOM", (0, 0, 0), (1, 1, 1))], ob, _slide, required=3.05)
    many = Z.Clearances([_body("BOOM", (0, 0, 0), (1, 1, 1))], ob, _slide,
                        {k: 3.05 for k in Z.KINDS}, kinds)
    for x in (-2.0, -0.5, 0.0, 0.7, 1.5):
        a, b = one.row({"J": x}), many.row({"J": x})
        assert a.status == b.status and a.value == b.value and a.use == pytest.approx(b.use)


def test_two_cranes_hook_blocks_are_machines_not_power_lines():
    ob = _obst(("Crane B hook block", (0, 2.5, 0), (1, 3.5, 1)))
    c = Z.Clearances([_body("HOOK BLOCK", (0, 0, 0), (1, 1, 1))], ob, _slide,
                     {"power": 3.05, "machine": 1.0, "structure": 1.0}, [Z.kind_of("Crane B hook block", machine=True)])
    r = c.row({"J": 0.0})
    assert "machine" in r.words and "OSHA" not in r.words and r.status == lifting.OK


def test_kind_of_and_the_voltage_table():
    assert Z.kind_of("Overhead power line 20 kV") == "power"
    assert Z.kind_of("Wall") == "structure"
    assert Z.kind_of("CARRIER", machine=True) == "machine"
    assert Z.kind_of("Wall", own="power") == "power"
    line = Z.voltage_line()
    for t in ("up to 50 kV 3.05 m", "50–200 kV 4.60 m", "750–1000 kV 13.72 m"):
        assert t in line
    w = Z.required_words_kinds({"power": 3.05, "machine": 2.0, "structure": 1.0},
                               {"power": 1, "machine": 1, "structure": 0})
    assert "OSHA" in w and "machines 2.00 m" in w and "structures" not in w


def test_one_kind_per_obstacle_is_needed():
    ob, _k = _three()
    with pytest.raises(ValueError):
        Z.Clearances([_body("BOOM", (0, 0, 0), (1, 1, 1))], ob, _slide, {}, ["power"])


# ---------------------------------------------------------------------------------------------------------------------
# L1: the empty chart (CSV for Excel)

def _charts(name):
    import json
    with open(os.path.join(LIB, name, f"{name}.json"), encoding="utf-8") as fh:
        d = json.load(fh)
    m, ln = LL.units_of(d)
    return [lifting.chart_from_dict(c, m, ln) for c in d["charts"]]


def _filled(text, charts, sep, dec):
    """The template with every capacity typed in from ``charts`` (as a user copies the data sheet)."""
    out, k, j = [], -1, 0
    for line in text.split("\r\n"):
        cells = line.split(sep)
        if line.startswith("boom") or (k < 0 and line and line[0].isdigit()):
            if line.startswith("boom"):
                k, j = k + 1, 0
                out.append(line)
                continue
            k, j = 0, 0
        if len(cells) == 2 and cells[1] == "" and cells[0][:1].isdigit():
            cap = charts[k].capacity[j]
            t = "" if cap is None else f"{lifting.tonnes(cap):g}"
            out.append(sep.join([cells[0], t.replace(".", ",") if dec == "," else t]))
            j += 1
            continue
        out.append(line)
    return "\r\n".join(out)


@pytest.mark.parametrize("sep,dec", [(";", ","), (",", "."), ("\t", ",")])
def test_the_empty_chart_comes_back_as_the_chart(sep, dec):
    charts = _charts("AT-40")
    text = LL.chart_template(charts, sep, dec, "My AT-40")
    assert text.startswith("// Load chart of My AT-40") and "\r\n" in text
    for ln in LL.FORMAT_LINES:
        assert "// " + ln in text
    empty = LL.chart_csv(text)
    assert empty.errors and "no capacity at all" in empty.errors[0]          # an unfilled template is refused
    got = LL.chart_csv(_filled(text, charts, sep, dec))
    assert not got.errors, got.errors[:3]
    assert len(got.charts) == len(charts)
    for a, b in zip(got.charts, charts):
        assert a.config == pytest.approx(b.config)
        assert a.radius == pytest.approx(b.radius)
        assert [x is None for x in a.capacity] == [x is None for x in b.capacity]
        assert [x for x in a.capacity if x is not None] == pytest.approx([x for x in b.capacity if x is not None],
                                                                          rel=1e-6)


def test_the_example_template_and_the_file(tmp_path):
    text = LL.chart_template()
    assert "boom 30 m;counterweight 40 t;outriggers 7,2 m" in text
    p = LL.write_chart_template(str(tmp_path / "chart.csv"), (), "Crane", ";", ",")
    raw = open(p, "rb").read()
    assert raw.startswith(b"\xef\xbb\xbf")                                   # Excel reads the accents right
    e = LL.chart_csv(raw.decode("utf-8-sig").replace("\r\n3;\r\n", "\r\n3;40\r\n"))
    assert not e.errors and len(e.charts) == 1 and e.charts[0].config["boom"] == pytest.approx(30.0)
    sep, dec = LL.list_separator()
    assert sep in (";", ",", "\t") and dec in (",", ".") and not (sep == "," and dec == ",")


# ---------------------------------------------------------------------------------------------------------------------
# L2: the boom length chosen per plan

def _rig(name):
    import json
    from fresing_render.core import lifting_reach as LR
    root = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fresing_render", "data",
                        "lifting", name)
    with open(os.path.join(root, f"{name}.json"), encoding="utf-8") as fh:
        return LR.Rig(json.load(fh)), LL.charts_of(LL.read_item(root))


def test_a_kept_boom_is_kept_and_reaches():
    from fresing_render.core import lifting_reach as LR
    rig, charts = _rig("AT-100")
    lo, hi = LR.boom_range(rig)
    assert 0 < lo < hi
    target = (10000.0, 0.0, 3000.0)
    free = LR.hook_to(rig, target, {}, charts, {"counterweight": 30000.0, "outriggers": 7.6}, 8000.0, 1000.0)
    assert free.ok
    want = round(min(hi, free.boom + 6.0), 1)
    kept = LR.hook_to(rig, target, {}, charts, {"counterweight": 30000.0, "outriggers": 7.6}, 8000.0, 1000.0,
                      boom_m=want)
    assert kept.ok, kept.reason
    assert abs(kept.boom - want) < 0.01
    e = LR.e_for_boom(rig, want)
    assert e is not None and abs(rig.plane(rig._base_values({})).boom_m(e) - want) < LR.BOOM_TOL + 1e-6


def test_a_boom_outside_the_range_or_too_short_says_why():
    from fresing_render.core import lifting_reach as LR
    rig, charts = _rig("AT-100")
    lo, hi = LR.boom_range(rig)
    a = LR.hook_to(rig, (10000.0, 0.0, 3000.0), {}, charts, boom_m=hi + 20.0)
    assert not a.ok and "cannot be" in a.reason and "telescopes" in a.reason
    b = LR.hook_to(rig, (lo * 1000.0 + 5000.0, 0.0, 1000.0), {}, charts, boom_m=lo)
    assert not b.ok and b.reason.startswith(f"With the boom kept at {lo:g} m") and "Shortest that reaches" in b.reason


def test_a_crawler_model_boom_has_no_choice():
    from fresing_render.core import lifting_reach as LR
    rig, _ = _rig("CC-100")
    assert LR.boom_range(rig) is None and LR.e_for_boom(rig, 30.0) is None


# ---------------------------------------------------------------------------------------------------------------------
# L3: the crane form

def test_pad_size_round_trips_and_built_in_classes_stay_as_they_were():
    from fresing_render.lifting_model import classes as C, params as P
    for name, c in C.CLASSES.items():
        v = P.of_class(name)
        assert P.to_class(c.kind, v, name) == c, name
        if c.kind in ("AT", "KB"):
            assert v["pad"] == (C.mobile_pad(c) if c.kind == "AT" else C.knuckle_pad(c))
    v = P.of_class("AT-40")
    v["pad"] = 1200.0
    c = P.to_class("AT", v, "Big pads")
    assert C.mobile_pad(c) == 1200.0 and C.mobile_pad_r(c) == 600.0
    old = {k: x for k, x in P.of_class("AT-40").items() if k != "pad"}
    assert P.with_defaults("AT", old)["pad"] == 600.0
    assert P.with_defaults("KB", {k: x for k, x in P.of_class("KB-20").items() if k != "pad"})["pad"] == 400.0


def test_tail_swing_and_the_mass_line():
    from fresing_render.lifting_model import params as P
    at = P.of_class("AT-40")
    t = P.tail_swing("AT", at)
    assert 2.0 < t < 8.0
    farther = dict(at, cw_x=at["cw_x"] + 1000.0)
    assert P.tail_swing("AT", farther) > t + 1.0
    assert P.tail_swing("KB", P.of_class("KB-20")) is None
    assert 3.0 < P.tail_swing("CC", P.of_class("CC-100")) < 12.0
    w = P.mass_words("AT", at)
    assert "without the counterweight" in w and f"{max(at['cw_1'], at['cw_2'], at['cw_3']):g} t" in w
    assert P.mass_words("KB", P.of_class("KB-20")).startswith("No counterweight")


def test_the_outrigger_picture_is_there():
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fresing_render", "data",
                        "lifting_pictures", "outrigger_words.png")
    with open(path, "rb") as fh:
        head = fh.read(32)
    assert head[:8] == b"\x89PNG\r\n\x1a\n"
    assert int.from_bytes(head[16:20], "big") == 480 and int.from_bytes(head[20:24], "big") == 300


# ---------------------------------------------------------------------------------------------------------------------
# L5: sign-off boxes on the sheet

def test_three_sign_off_boxes_on_page_one():
    import zlib
    import re
    from fresing_render.core import lifting_sheet as LS
    info = LS.Info(title="Lift plan – Skid", project="Yard", lift="Lift Skid", crane="AT-40", load="Skid, 6.00 t",
                   lines=[("Crane", "AT-40")], rows=[], notes=[lifting.SAMPLE_MARK],
                   signoff=[("Prepared by", "A. Planner", "2026-12-04"), ("Checked by", "B. Checker", ""),
                            ("Approved by", "C. Boss", "2026-12-05")])
    data = LS.sheet_pdf(info, [], "A4")
    s = "".join(zlib.decompress(m).decode("latin-1") for m in
                re.findall(rb"stream\r?\n(.*?)\r?\nendstream", data, re.S) if m[:1] == b"x")
    for w in ("Sign-off", "Prepared by", "Checked by", "Approved by", "A. Planner", "B. Checker", "C. Boss",
              "2026-12-04", "2026-12-05"):
        assert w in s, w
    for w in lifting.FORBIDDEN_WORDS:
        assert w.lower() not in lifting.without_signoff(s).lower()
