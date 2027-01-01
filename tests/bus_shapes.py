"""Shapes of buses for the tests (task 0888d): each drawn once per test file, however many of its tests ask for it. The ends of a bus take most of the
time, and the same front stands on every length of a type.

    from bus_shapes import drawn_once, over                           # noqa: F401  (``drawn_once``: used by every test of the file by itself)"""
from __future__ import annotations

import copy
from dataclasses import replace

import numpy as np
import pytest

from fresing_render.core import lamps as L, vehicles as V
from fresing_render.core.vehicles import bus_frame as F, looks, modular


@pytest.fixture(scope="module", autouse=True)
def drawn_once():
    """``modular.model_of`` keeps what it made; everybody gets pieces of their own (a test or the baking may change them)."""
    make, got = modular.model_of, {}

    def model_of(p, level, split, budget):
        k = p.key, level, split, tuple(budget[p.kind])
        if k not in got:
            got[k] = make(p, level, split, budget)
        return replace(got[k], parts=[copy.copy(q) for q in got[k].parts])
    modular.model_of = model_of
    yield
    modular.model_of = make


def over(t) -> list:
    """The parts of this bus that break a rule of all parts, at every level: too many triangles, a look or a lamp nobody knows, a broken point, more triangles
    at a simpler level."""
    bad, seen = [], set()
    for p in F.FRAME.layout(V.new("bus", design="bus_" + t, length=F.module("bus", t).steps[0].id)).pieces():
        if p.kind == "hull" or p.key in seen:
            continue
        seen.add(p.key)
        count = []
        for level, most in zip(modular.LEVELS, F.BUDGET[p.kind]):
            q = modular.model_of(p, level, False, F.BUDGET)
            n = sum(len(x.T) for x in q.parts) - 60 * len(q.lamps)
            bad += [(level, n - most, p.module.id)] if n > most else []
            count.append(sum(len(x.T) for x in q.parts))
            if not ({x.mat for x in q.parts} <= set(looks.KEYS) and all(np.isfinite(x.V).all() for x in q.parts) and L.check(q.lamps) == []):
                bad.append((level, "look, point or lamp", p.module.id))
        if sorted(count, reverse=True) != count:
            bad.append(("levels", count, p.module.id))
    return bad
