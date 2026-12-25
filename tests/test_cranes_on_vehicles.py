"""A crane goes through nothing of the vehicle it stands on (task 0897a): whole trucks and whole vans at random, folded, over the bed and at work, on the
drawn shapes – and what the app says about it."""
from __future__ import annotations

import random
import re

import pytest

bpy = pytest.importorskip("bpy")

from fresing_render.core import vehicles as V                                              # noqa: E402
from fresing_render.core.vehicles import truck_frame, van_frame                            # noqa: E402
import crane_through as X                                                                  # noqa: E402


def refused(e):
    t = str(e)
    assert 12 < len(t) < 260 and "\n" not in t and (t[0].isupper() or t[0].isdigit()) and not re.search(r"\b(None|dict|_[a-z]+_)\b", t), t


@pytest.mark.parametrize("seed", range(4))
def test_on_a_whole_truck(seed):
    F, rnd, n, seen, bad = truck_frame, random.Random(900 + seed), 0, set(), []
    while n < 45:
        M = F.module("crane", rnd.choice(X.KINDS["truck"]))
        ch = X.choices_at_random(rnd, M, skip=("turn", "reach", "lift"))
        try:
            sp = V.change(V.new("truck", design="truck_site"), body=rnd.choice(("flat", "flat", "tractor", "tipper")))
            sp = V.change(sp, axles=rnd.choice(("4x2", "6x2", "6x4", "8x4", "10x4")), **ch)
        except ValueError as e:
            refused(e)
            continue
        if sp.get("crane") != M.id:
            continue
        n += 1
        seen.add(M.id)
        got = X.through_vehicle(F.FRAME.layout(sp))
        if got:
            bad.append((M.id, sorted(got)[:4], {k: x for k, x in sp.items() if k.startswith("crane") or k in ("body", "axles")}))
    assert bad == [], (len(bad), bad[:3])
    assert len(seen) >= 4


def a_van(rnd, M):
    """A van the crane may stand on, or in, at random."""
    F = van_frame
    while True:
        t = rnd.choice(F.modules("van"))
        inside = M.id == "door"
        steps = [(q, f) for q in t.steps for f in q.forms if f in t.forms and (f == "closed" if inside else f in F.OPEN)]
        if steps:
            break
    q, form = rnd.choice(steps[:2] if inside else steps)                                    # (a closed body takes seconds to make: few of them)
    ch = {"form": form, "length": q.id}
    if inside:
        ch.update(roof=q.roofs[0], drive=t.drives[0])
    else:
        ch.update(drive=rnd.choice(t.drives), body="flat", body_length=rnd.choice((2.5, 3.0, 3.5, 4.0)))
    return V.new("van", design="van_" + t.id), ch


@pytest.mark.parametrize("kind", X.KINDS["van"])
def test_on_a_whole_van(kind):
    F, rnd, n, bad = van_frame, random.Random(7), 0, []
    M = F.module("crane", kind)
    while n < (10 if kind == "door" else 40):
        sp, ch = a_van(rnd, M)
        own = X.choices_at_random(rnd, M, skip=("turn", "reach", "lift", *(("pose",) if kind == "door" else ())))
        try:
            sp = V.change(sp, **ch, **own)
        except ValueError as e:
            refused(e)
            continue
        if sp.get("crane") != kind:
            continue
        n += 1
        lay = F.FRAME.layout(sp)
        assert not lay.clashes
        got = X.through_vehicle(lay)
        if got:
            bad.append((sorted(got)[:4], {k: x for k, x in sp.items() if k.startswith("crane") or k in ("form", "length")}))
    assert bad == [], (len(bad), bad[:3])
