"""Task 0500: the plan sheet's words without Blender – the clearance's words by kind of obstacle, the clearance text of
a step, the PDF info strings, labels that do not sit on each other."""

from __future__ import annotations

import re

from fresing_render.core import lifting_drawing as LD
from fresing_render.core import lifting_sheet as LS
from fresing_render.core import lifting_zones as Z
from fresing_render.core import pdf


def test_required_words_by_obstacle_kind():
    machine = Z.required_words(3.05, ["Crane B hook block", "Pump skid"])
    assert "set for this plan" in machine and "OSHA" not in machine
    both = Z.required_words(3.05, ["Crane B", "Overhead power line"])
    assert "set for this plan" in both and "OSHA 29 CFR 1926.1408" in both
    only_line = Z.required_words(3.05, ["Power line 11 kV"])
    assert only_line == Z.REQUIRED_SOURCE
    mine = Z.required_words(5.0, ["Crane B"])
    assert mine.startswith("5.00 m, set for this plan") and "OSHA" not in mine


def test_clearance_text_is_never_a_bare_dash():
    assert LS.clearance_text({"clearance": 1.234, "nearest": "WALL"}, "m") == "1.23 m (WALL)"
    assert LS.clearance_text({"clearance": 1.234, "nearest": "WALL"}, "m", long=True) == "1.23 m to WALL"
    assert LS.clearance_text({"clearance": None, "searched": 3.74}, "m").startswith("more than 3.74 m")
    assert LS.clearance_text({"clearance": None}, "m") == "not measured"
    assert LS.boom_text({"boom": 10.8, "row": 12.0}, "m") == "10.80 m, row 12.00 m"


def test_pdf_info_strings_are_unicode():
    data = pdf.Document(title="Lift plan – Pump skid", subject="Lift – “x”").to_bytes()
    m = re.search(rb"/Title <([0-9A-F]+)>", data)
    assert bytes.fromhex(m.group(1).decode()).decode("utf-16-be") == "﻿Lift plan – Pump skid"
    assert b"\x96" not in data.split(b"/Producer")[0].split(b"/Title")[1]


def test_labels_do_not_overlap():
    ents = [LD.Ent("text", "PATH", ((0.0, 0.0),), text="reach 12.0 m", h=0.2, name="a"),
            LD.Ent("text", "PATH", ((0.1, 0.05),), text="pick", h=0.2, name="b"),
            LD.Ent("text", "PATH", ((0.0, 0.0),), text="Exclusion zone", h=0.2, align="center", name="c")]
    LD.declutter(ents)
    boxes = [LD._box(e) for e in ents]
    for i in range(3):
        for j in range(i + 1, 3):
            a, b = boxes[i], boxes[j]
            assert not (a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]), (i, j)
    assert ents[0].pts == ((0.0, 0.0),)                      # the first keeps its place


def test_the_guide_says_the_new_sheet_words():
    import os
    from fresing_render.core import guide_source
    text = guide_source.text(os.path.join(os.path.dirname(__file__), ".."))     # task 0537b
    text = " ".join(text.split())
    assert "chart row the worst moment used" in text and "set for this plan" in text
    assert "counted from 1" in text and "how far the app looked" in text
