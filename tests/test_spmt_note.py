"""The examples and the tables of ``tasks/0889/SPMT-API.md`` are the code's (task 0889a)."""
from __future__ import annotations

import os
import re

import pytest

bpy = pytest.importorskip("bpy")

from fresing_render.core.vehicles import spmt, spmt_frame as F      # noqa: E402

TEXT = open(os.path.join(os.path.dirname(__file__), "..", "tasks", "0889", "SPMT-API.md"), encoding="utf-8").read()


def test_the_examples_run_one_after_the_other():
    codes = re.findall(r"```python\n(.*?)```", TEXT, re.S)
    assert len(codes) == 4
    have = {}
    for c in codes:
        exec(compile(c, "note", "exec"), have)


def test_the_table_of_kinds():
    rows = {m.group(1): [float(x) for x in re.findall(r"[\d.]+", r.split("|", 2)[2])] for r in TEXT.splitlines() if (m := re.match(r"\| `(\w+)` \| \d\.\d\d \|", r))}
    assert set(rows) == set(F.USUAL)
    for i, r in rows.items():
        t = spmt.TYPES[i]
        assert r == [t.width, t.spacing, t.low, t.mid, t.high, t.edge, t.pair, t.tonnes, t.own, t.beside], i


def test_the_choices_are_all_named():
    from fresing_render.core import vehicles as V
    for more in ({}, {"trains": "two", "beside": "apart"}, {"wheels": "left"}, {"wheels": "crab"}):
        for f in F.fields(V.new("spmt", **more)):
            assert f"`{f.id}`" in TEXT, f.id
            for o in getattr(f, "options", ()):
                assert o.id in TEXT, (f.id, o.id)


def test_the_limits():
    n = 6
    line = [2 * a + b / n for a, b in zip(F.BUDGET["pair"], F.BUDGET["bed6"])]
    assert line[0] <= 25000 and line[1] <= 4000 and line[2] <= 300
    assert [int(x.replace(",", "")) for x in re.search(r"\| a pair \|(.*)", TEXT).group(1).strip(" |").split("|")] == [*F.BUDGET["pair"], F.FAR["pair"]]
