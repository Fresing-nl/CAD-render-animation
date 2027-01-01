"""The classic van (task 0887i): two faces, its glass where the real one's is, its own bed, colours and age, what Random makes of it."""
from __future__ import annotations

import os
import sys

import numpy as np
import pytest

pytest.importorskip("bpy")

from fresing_render.core import vehicles as V                                                          # noqa: E402
from fresing_render.core.vehicles import modular, paint, slots as SL, van_frame as F, van_kit as K     # noqa: E402

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
FACES = ("split", "curved")
KEEP = ("closed", "crew", "half", "glazed", "chassis", "chassis_crew")


def new(**kw):
    sp = V.new("van", design="van_classic")
    for k, v in kw.items():
        sp = V.change(sp, **{k: v})
    return sp


def whole(sp, level="near"):
    lay = F.FRAME.layout(sp)
    return modular.joined(lay.pieces(), lay.axle_list(), level, False, F.BUDGET)


@pytest.mark.parametrize("face", FACES)
def test_the_glass_sits_where_the_real_one_s_does(face):
    """Every pane within 30 mm of the real one's, every slope within 2 degrees, the maker's sizes within 40 mm."""
    import van_measure_classic as M
    rows = M.measure(face)
    assert len(rows) > 15
    bad = [r for r in rows if abs(r[3]) > (2 if r[4] == "°" else 40 if "maker's" in r[0] else 30)]
    assert not bad, bad


@pytest.mark.parametrize("face", FACES)
@pytest.mark.parametrize("form", KEEP)
def test_every_body_with_both_faces_keeps_the_limits(face, form):
    sp = new(form=form, van_face=face)
    seen = {level: whole(sp, level) for level in ("near", "light")[:1 if form in ("half", "crew") else 2]}
    for level, most in (("near", 60000), ("light", 12000)):
        if level not in seen:
            continue
        m = seen[level]
        assert K.triangles(m.parts) <= most, (level, K.triangles(m.parts))
        assert all(np.isfinite(p.V).all() for p in m.parts)
    names = {p.name for p in seen["near"].parts}
    assert "BADGE" in names and not {n for n in names if n.startswith("BONNET")}, "the engine is at the rear"
    assert "GRILLE" in " ".join(names) if face == "curved" else not any(n.startswith("GRILLE") for n in names)


@pytest.mark.parametrize("face", FACES)
def test_the_same_outline_from_far(face):
    """As the large van's: 99 % of the outline within 25 mm in Traffic (door hinges and handles are left out there), 60 mm further away; nothing below the road."""
    import van_measure as M
    import van_sheet as S
    near = S.made("classic", "glazed van_face=" + face, "near")
    for level, most, whole_ in (("light", 25, 12000), ("distant", 60, 1500)):
        m = S.made("classic", "glazed van_face=" + face, level)
        got = M.outline_off(near, m)
        assert max(got[s][1] for s in ("front", "front corner", "rear corner")) <= most, (level, got)
        assert K.triangles(m.parts) <= whole_
        a, b = (np.concatenate([p.V for p in q.parts if not p.name.startswith(("AERIAL", "WIPER"))]) for q in (near, m))
        assert np.abs(a.min(0) - b.min(0)).max() < .03 and np.abs(a.max(0) - b.max(0)).max() < .03, level


@pytest.mark.parametrize("face", FACES)
def test_two_colours_from_far(face):
    """Further away than Traffic the skin is coarse, yet the roof keeps the colour above the line and the sides the one below it, cut at the line itself."""
    import van_sheet as S
    m = S.made("classic", "glazed van_face=" + face, "distant")
    C = sys.modules[F.module("van", "classic").make.__module__]
    low, up = (np.concatenate([p.V[p.T].reshape(-1, 3) for p in m.parts if p.name == "BODY" and p.zone == z]) - [0, 0, C.RIDE] for z in (0, 1))
    assert up[:, 2].max() > 1.85 and len(low) > 100
    assert C.above(low, C.F.FACES[face]).max() < .03 and C.above(up, C.F.FACES[face]).min() > -.03


def test_the_later_face_is_longer_and_its_words_say_so():
    size = [F.FRAME.layout(new(form="glazed", van_face=f)).size() for f in FACES]
    long = [s.front - s.rear for s in size]
    assert .10 < long[1] - long[0] < .18
    assert "4.42 m" in next(f for f in V.fields(new()) if f.id == "length").options[0].label


def test_a_pick_up_has_its_own_bed_and_nobody_else_gets_it():
    for form in ("chassis", "chassis_crew"):
        sp = new(form=form)
        assert sp["body"] == "classic_bed"
        assert V.why_not(sp, "body", "none") and V.why_not(sp, "body", "box")
        assert V.why_not(sp, "van_awning", "out")
    for t in F.modules("van"):
        if t.id != "classic" and "chassis" in t.forms:
            sp = V.change(V.new("van", design="van_" + t.id), form="chassis")
            assert sp["body"] != "classic_bed" and V.why_not(sp, "body", "classic_bed")


def test_the_roof_windows_belong_to_the_early_bus():
    sp = new(form="glazed", van_face="split", van_sky="windows")
    assert any(p.name.startswith("ROOF WINDOW") for p in whole(sp).parts)
    for k, v in (("van_face", "curved"), ("form", "closed"), ("roof", "medium")):
        assert V.why_not(sp, k, v)


def test_two_colours_only_with_a_dividing_line_of_its_own():
    assert "two" in paint.schemes(new())
    for t in F.modules("van"):
        if t.id != "classic":
            assert "two" not in paint.schemes(V.new("van", design="van_" + t.id))
    ages = [paint.numbers(new(van_age=a))["e1"][2] for a in ("restored", "kept", "faded", "rusty")]
    assert ages == sorted(ages) and ages[0] == 0 and ages[-1] == 1


def test_every_slot_has_two_choices():
    for face in FACES:
        sp = new(form="glazed", van_face=face)
        for f in V.fields(sp):
            if f.id in SL.SLOTS:
                real = [o.id for o in f.options if not o.id.startswith("plain_") and not V.why_not(sp, f.id, o.id)]
                assert len(real) >= 2, f.id


def test_random_makes_an_old_one_never_a_van_at_work():
    got = [V.random_spec(i, {"design": "van_classic"}) for i in range(120)]
    schemes = {sp["paint"]["scheme"] for sp in got}
    assert "two" in schemes and not schemes & {"company", "contractor", "stripes"}
    assert {sp["van_face"] for sp in got} == set(FACES)
    assert all(not sp.get(f) for sp in got for f in ("on_roof", "outside", "at_front", "at_rear"))
    assert all(sp.get("body") in (None, "classic_bed") for sp in got)
    weights = {t.id: t.often for t in F.modules("van")}
    assert weights["classic"] < .1 * sum(weights.values()), "seldom"


@pytest.mark.parametrize("face", FACES)
def test_nothing_stands_in_a_wheel(face):
    """A box of the load space once cut through the rear wheels: no part of the body reaches into the space a tyre takes up."""
    from mathutils.bvhtree import BVHTree
    m = whole(new(form="closed", van_face=face))
    tyres = [p for p in m.parts if p.name == "TYRE"]
    assert len(tyres) == 4
    for w in tyres:
        a, b = w.V.min(0), w.V.max(0)
        mid, r = (a + b) / 2, (b[2] - a[2]) / 2 - .02
        for p in m.parts:
            if p.node.startswith("wheel") or p.name.startswith(("KNUCKLE", "SWING AXLE", "FRONT AXLE", "CONTROL ARM", "BRAKE", "HUB")):
                continue
            t = BVHTree.FromPolygons(p.V.tolist(), p.T.tolist())
            for y in (a[1] + .02, mid[1], b[1] - .02):
                for q in np.linspace(0, np.pi, 13):
                    d = np.array([np.cos(q), 0, np.sin(q)])
                    hit = t.ray_cast((mid[0], y, mid[2]), d, r)
                    assert hit[0] is None, (p.name, w.node, np.round(np.array(hit[0]), 3).tolist())
