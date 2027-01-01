"""The examples of ``tasks/0887/VAN-API.md`` are real: each is read out of the note, put on the shelf and drawn at every level (task 0887a)."""
from __future__ import annotations

import importlib
import os
import re
import types

import pytest

bpy = pytest.importorskip("bpy")

from fresing_render.core import vehicles as V                       # noqa: E402
from fresing_render.core.vehicles import modular, van_frame as F     # noqa: E402

NOTE = os.path.join(os.path.dirname(__file__), "..", "tasks", "0887", "VAN-API.md")
TEXT = open(NOTE, encoding="utf-8").read()
EXAMPLES = re.findall(r"```python\n# (\w+)/(\w+)\.py\n(.*?)```", TEXT, re.S)


def test_one_example_of_each():
    assert [e[0] for e in EXAMPLES] == ["vans_new", "van_fit", "van_fit", "van_bodies"]


@pytest.mark.parametrize("n", range(len(EXAMPLES)))
def test_the_example_works(n):
    folder, name, code = EXAMPLES[n]
    mod = types.ModuleType(f"fresing_render.core.vehicles.{folder if folder != 'vans_new' else 'van_base'}.note_{name}")
    mod.__package__ = mod.__name__.rpartition(".")[0]
    importlib.import_module(mod.__package__)
    exec(compile(code, name, "exec"), mod.__dict__)
    m = mod.MODULE
    old = F.module(m.role, m.id)
    F.drop(m.role, m.id) if old else None
    F.add(m)
    try:
        def van(**kw):
            return V.new("van", design="van_large", **kw)
        some = {"vans_new": [{}, {"length": "l4", "form": "glazed"}, {"form": "chassis_crew"}, {"form": "platform"}, {"drive": "four"}], "van_bodies": [{"form": "platform", "body": m.id, "length": "l4"}],
                "van_fit": [{"left": [m.id]} if name == "bench" else {"on_roof": ["rack", m.id]}]}[folder]
        for kw in some:
            sp = van(**kw)
            assert V.problems(sp) == []
            mine = [p for p in F.FRAME.layout(sp).pieces() if p.module is m]
            assert len(mine) == 1
            count = [sum(len(q.T) for q in modular.model_of(mine[0], level, False, F.BUDGET).parts) for level in ("close", "near", "light")]
            assert count[0] >= count[1] >= count[2] > 0
    finally:
        F.drop(m.role, m.id)
        F.add(old) if old else None


def test_the_tables_are_the_code_s():
    for word, kind in (("| the van itself |", "cab"), ("| a wheel |", "wheel"), ("| body |", "body"), ("| a crane |", "crane"), ("| a thing |", "thing")):
        row = next(r for r in TEXT.splitlines() if r.startswith(word))
        assert [int(c.replace(",", "")) for c in row.split("|")[2:6]] == [*F.BUDGET[kind], F.FAR[kind]]
    for n in F.SHELL:
        assert f"`{n}`" in TEXT, n
    for n in F.FORMS:
        assert f"`{n[0]}`" in TEXT, n
