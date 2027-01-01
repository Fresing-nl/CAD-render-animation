"""Cut from test_van_frame.py by task 0915 (pieces of at most 7 minutes): every length, roof and build, whole vans and random ones."""
from __future__ import annotations

import itertools

import pytest

bpy = pytest.importorskip("bpy")

import numpy as np  # noqa: E402

from fresing_render.core import lamps as L, vehicles as V  # noqa: E402
from fresing_render.core.vehicles import assembly, bake, far, modular, van_frame as F  # noqa: E402
from test_van_frame import EXTREMES, TYPES, anything, boxes, hits, lay, van  # noqa: E402

SPLIT_FROM = "test_van_frame"


@pytest.mark.parametrize("i", TYPES)
def test_every_length_roof_and_build_fits_or_says_why(i):
    t = F.module("van", i)
    fits = 0
    for s, r, form in itertools.product(t.steps, t.roofs, t.forms):
        chassis = form in F.OPEN
        sp = V.read(V.write({**van(i), "form": form, "length": s.id, **({} if chassis else {"roof": r}), "drive": "front" if form == "platform" else t.drives[0], **({"body": "low"} if form == "platform" else {})}))
        if chassis:
            sp.pop("roof", None)
        got = V.problems(sp)
        ok = form in s.forms and (chassis or r in s.roofs)
        assert (got == []) == ok, (s.id, r, form, got)
        assert all(q[:1].isupper() and len(q) > 25 for q in got), got
        if ok and not chassis:
            z = lay(sp).size()
            assert abs(z.length - s.length) < .002 and abs(z.height - t.roofs[r].high) < .002
            assert lay(sp).inside_size()[0] > (1.5 if form == "closed" else .4)
        fits += ok
    assert fits >= len(t.steps)


@pytest.mark.parametrize("kw", EXTREMES, ids=lambda kw: " ".join(str(v) for v in kw.values() if isinstance(v, str)))
def test_a_whole_van(kw):
    """Triangles, size, lamps and hinges of a finished one at every level."""
    sp = V.new("van", **kw)
    assert V.problems(sp) == []
    l = lay(sp)
    w = assembly.put_together(l.pieces(), l.axle_list(), l.size(), *F.FRAME.limits)                       # as the scene shows it
    assert len(w.far["V"]) // 3 + len(w.far["lamp_T"]) <= far.LIMIT and sum(len(s.data["far"]["V"]) // 3 for s in w.shapes.values() if s.kind == "cab") <= F.FAR["cab"]
    g = bake.bake(sp)
    size = V.design_of(sp).size(sp)
    assert len(g["near"]["T"]) <= 60000 and len(g["light"]["T"]) <= 12000 and len(g["far"]["V"]) // 3 + len(g["far"]["lamp_T"]) <= far.LIMIT
    for level in ("near", "light"):
        a = g[level]
        assert np.isfinite(a["V"]).all() and np.allclose(np.linalg.norm(a["N"], axis=1), 1, atol=1e-3)
        assert abs(a["V"][:, 0].min() - size.rear) < .06 and abs(a["V"][:, 0].max() - size.front) < .06 and -.02 < a["V"][:, 2].min() and a["V"][:, 2].max() < size.height + .12
    F0 = g["far"]["V"]
    assert abs(F0[:, 0].max() - size.front) < .15 and F0[:, 2].max() < size.height + .12 and F0[:, 0].min() > size.rear - .12
    lamps = [L.Lamp(**{n: tuple(v) if isinstance(v, list) else v for n, v in d.items()}) for d in g["meta"]["lamps"]]
    assert L.check(lamps) == [] and len({q.name for q in lamps}) == len(lamps)
    assert {"dipped", "indicator", "tail", "stop", "reversing", "plate"} <= {q.kind for q in lamps}
    assert min(q.at[0] for q in lamps) < size.rear + .35                                 # the rear lamps are at its rear


@pytest.mark.parametrize("i", [i for i in TYPES if "glazed" in F.module("van", i).forms])
def test_glazed_all_round_has_two_windows_on_each_side(i):
    for length in (F.module("van", i).steps[0].id, F.module("van", i).steps[1].id):
        sp = van(i, form="glazed", length=length)
        p = lay(sp).pieces()[0]
        for level in ("near", "light"):
            got = [q for q in modular.model_of(p, level, False, F.BUDGET).parts if q.name == "SIDE GLASS"]
            assert len(got) == 4 and sorted(np.sign(q.V[:, 1].mean()) for q in got) == [-1, -1, 1, 1]
            for q in got:                                             # upright, on the side, clear of the rear
                assert np.ptp(q.V[:, 1]) < .20 and q.V[:, 0].min() > lay(sp).rear + .15, (i, level)


@pytest.mark.parametrize("part", range(4))
def test_random_vans_fit(part):
    for seed in range(part * 60, part * 60 + 60):
        sp = anything(seed)
        assert V.problems(sp) == [], seed
        q = boxes(sp)
        for a, b in itertools.combinations(q, 2):
            assert not hits(a[2], b[2]), (seed, a, b)
        assert V.read(V.write(sp)) == {**V.read(V.write(sp))} and lay(V.read(V.write(sp))).size() == lay(sp).size()
