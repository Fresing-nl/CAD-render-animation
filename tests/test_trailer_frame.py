"""Trailers put together from modules (task 0884a): every module within its limits, starts as they were in 0836d1, random ones, what fits behind what."""
from __future__ import annotations

import json
import os
import random

import bpy                                          # noqa: F401 – first: it brings mathutils
import numpy as np
import pytest
from mathutils.bvhtree import BVHTree

from fresing_render.core import drive_trailer as DT
from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import assembly, kit, modular, spec, trailer_frame as F, trailer_space as T

STARTS = [d for d in spec.designs_of("", False) if spec.get(d.kind).group == "trailer"]
OLD = json.load(open(os.path.join(os.path.dirname(__file__), "data", "trailers_0836d1.json"), encoding="utf-8"))
LEVELS = ("close", "near", "light")


def trailer(i, **choices):
    return V.new(spec.design(i).kind, design=i, **choices)


def layout(sp):
    return F.FRAME.layout(sp)


# --------------------------------------------------------------------------------------------- 0836d1's twenty
@pytest.mark.parametrize("name", sorted(OLD))
def test_a_trailer_of_0836d1_reads_and_stands_as_it_did(name):
    """Size, axles, king pin within 10 mm; its old text (with "length": "out") is understood."""
    old = OLD[name]
    sp = V.read(json.dumps(old["text"]))
    lay = layout(sp)
    assert V.problems(sp) == []
    size = V.design_of(sp).size(sp)
    assert [size.rear, size.front, size.width, size.height] == pytest.approx(old["size"], abs=.0101)
    assert [size.conditioned, size.special] == old["flags"]
    assert np.array([(a.x, a.y, a.r, a.w) for a in lay.axle_list()]) == pytest.approx(np.array(old["axles"]), abs=.0101)
    assert lay.hitch()[1] == pytest.approx(old["pin"], abs=.0101)


# --------------------------------------------------------------------------------------------- the modules
def choice(rnd, f):
    if f.sort == "one":
        return rnd.choice(f.ids())
    if f.sort == "number":
        return rnd.choice([None, *(round(f.lo + f.step * rnd.randint(0, int(round((f.hi - f.lo) / f.step))), 4) for _ in range(3))])
    return rnd.choice([None, *(rnd.sample([o.id for o in f.options], rnd.randint(0, min(3, len(f.options)))) for _ in range(3))])


def wild(seed, steps=5):
    """A trailer after some choices anybody could make; each refusal is a sentence."""
    rnd = random.Random(seed)
    sp = trailer(rnd.choice(STARTS).id)
    for _ in range(steps):
        f = rnd.choice([f for f in V.fields(sp) if f.id != "kind"])
        c = choice(rnd, f)
        try:
            sp, said = V.change_said(sp, **{f.id: c})
        except ValueError as e:
            said = [str(e)]
        for t in said:
            assert len(t) > 12 and " " in t and t[0].isupper() and "None" not in t and "{" not in t, (seed, f.id, c, t)
    return sp


def parts_of(sp, level):
    return [(p, q) for p in layout(sp).pieces() for q in modular.placed(modular.model_of(p, level, False, F.BUDGET), p).parts if len(q.T)]


@pytest.mark.parametrize("part", range(4))
def test_random_ones_keep_the_rules(part):
    """No fault left, the text comes back the same, nothing larger than the size it says or below the road, every level within its limit."""
    for seed in range(part * 1000, part * 1000 + 30):
        sp = wild(seed)
        assert V.problems(sp) == [] and spec.legal(sp) == [], seed
        assert V.read(V.write(sp)) == sp, seed
        size = layout(sp).size()
        for level, most in (("near", 60000), ("light", 6000)) if seed % 5 == 0 else (("light", 6000),):
            parts = parts_of(sp, level)
            assert sum(len(q.T) for _p, q in parts) <= most, (seed, level)
            lo, hi = np.min([q.V.min(0) for _p, q in parts], 0), np.max([q.V.max(0) for _p, q in parts], 0)
            assert lo[0] > size.rear - .12 and hi[0] < size.front + .12 and -.04 < lo[2] < .03 and hi[2] < size.height + .05, (seed, level, lo, hi, size)
            assert max(-lo[1], hi[1]) < size.width / 2 + .06, (seed, level, lo, hi, size)


# parts that are fixed to a beam or go through it on purpose
FIXED = ("AXLE HANGER", "HOLDER", "GUARD ARM", "LEG BRACE", "POST", "RAMP RAM", "LAMP ARM", "LAMP BAR", "UNDERRUN ARM", "TAIL LIFT ARM", "STAKE POCKET", "MARKER ARM", "HOOK")
SOFT = ("PAD", "KEEL PAD", "BUNK CARPET", "BUNK ROLLER", "BOAT STRAP")     # rubber and belts that a boat (0884h) lies in


def inside(sp, level="light", deep=.03):
    """Pairs of parts of two modules that cut each other, where one is a wheel, a thing, legs or a load."""
    parts = [(p, q) for p, q in parts_of(sp, level) if not any(w in q.name for w in FIXED) and q.name not in SOFT]
    lo, hi = np.array([q.V.min(0) for _p, q in parts]) + deep, np.array([q.V.max(0) for _p, q in parts]) - deep
    trees, out = {}, set()

    def tree(k):
        if k not in trees:
            trees[k] = BVHTree.FromPolygons(parts[k][1].V.tolist(), parts[k][1].T.tolist())
        return trees[k]
    for i, (p, a) in enumerate(parts):
        if p.kind not in ("wheel", "wheels", "thing", "legs", "load"):
            continue
        for j in np.nonzero((np.maximum(lo[i], lo) < np.minimum(hi[i], hi)).all(1))[0]:
            if a.name in ("LEG", "LEG INNER") and parts[j][1].name == "NECK ARM":         # (a ram goes up into the arm)
                continue
            if parts[j][0] is not p and tree(i).overlap(tree(j)):
                out.add(f"{p.kind}/{p.module.id}:{a.name} in {parts[j][0].kind}/{parts[j][0].module.id}:{parts[j][1].name}")
    return out


@pytest.mark.parametrize("d", STARTS, ids=lambda d: d.id)
def test_nothing_of_a_start_stands_inside_another_part(d):
    assert not inside(trailer(d.id), "near") and not inside(trailer(d.id, legs="up"))


@pytest.mark.parametrize("part", range(3))
def test_nothing_of_a_random_one_stands_inside_another_part(part):
    for seed in range(20000 + part * 1000, 20000 + part * 1000 + 40):
        assert not inside(wild(seed, 4)), seed


@pytest.mark.parametrize("role", ("coupling", "front", "frame", "axle", "stand", "body", "load", "thing", "lamps", "shape"))
def test_each_module_is_seen_and_keeps_its_limits(role):
    """Every module of the shelf stands on some trailer, at every level within its limit, and has a far shape when it should."""
    left = {m.id: m for m in F.modules(role) if m.make and not getattr(m, "unseen", False)}
    slow = sorted(STARTS, key=lambda d: "_cars_" in d.id)                     # (standing cars on decks takes a second: those last)
    ways = {"load": [("semi_container_long", {}), ("semi_flat_long", {}), ("semi_long_pole", {}), ("semi_boat_motor", {}), ("trailer_machine_five", {}), ("semi_trucks_open", {})], "frame": [(d.id, {}) for d in STARTS], "front": [(d.id, {}) for d in STARTS]}
    places = {"side": "left", "under": "under", "front": "front_things", "neck": "neck_things", "rear": "rear", "edge": "edge"}
    for i in list(left):
        m = left[i]
        for start, more in [*ways.get(role, []), *((d.id, {}) for d in slow)]:
            sp = trailer(start, **more)
            if role in ("shape",):
                sp = trailer(start, permit="yes", widen=.3) if i == "bracket" and "widen" in {f.id for f in V.fields(sp)} else trailer("semi_flat_long", load="steel_coils") if i == "lashing" else sp
            else:
                name = places[m.where] if role == "thing" else role
                try:
                    sp = V.change(sp, **{name: [i] if role == "thing" else i})
                except ValueError:
                    continue
            mine = [p for p in layout(sp).pieces() if p.module is m]
            if not mine:
                continue
            for p in mine:
                raw = [sum(len(q.T) for q in m.make(p.v.at(level, False)).parts) for level in LEVELS]
                got = [sum(len(q.T) for q in modular.model_of(p, level, False, F.BUDGET).parts) for level in LEVELS]
                assert all(n <= most for n, most in zip(got, F.BUDGET[p.kind])) and got[0] >= got[1] >= got[2], (i, got)
                if i not in ("wheel", "spare_wheel"):                         # (0884d draws the wheel itself)
                    assert raw[1] <= F.BUDGET[p.kind][1] * 1.6, (i, raw)      # (thinned a little at most: planned beats thinned)
            left.pop(i)
            break
    assert not left, sorted(left)


# --------------------------------------------------------------------------------------------- one wheel, one axle, one post
def test_a_trailer_twice_as_long_costs_hardly_more(tmp_path):
    def cost(**choices):
        lay = layout(trailer("semi_heavy_flat", **choices))
        w = assembly.put_together(lay.pieces(), lay.axle_list(), lay.size(), F.BUDGET, F.FAR, str(tmp_path))
        return len(w.shapes), sum(len(s.data["near"]["T"]) for s in w.shapes.values()), lay.size().length
    a, b = cost(axles=8), cost(axles=16)
    assert b[2] > a[2] + 11 and b[0] <= a[0] + 1 and b[1] < 1.35 * a[1]


def test_the_wheels_and_what_moves_keep_their_names():
    for n in (2, 5, 12, 20):
        lay = layout(trailer("semi_heavy_flat", axles=n))
        nodes = {p.node for p in lay.pieces() if p.kind in ("wheel", "wheels")}
        assert nodes == {f"wheel_{k + 1}{s}" for k in range(n) for s in "lr"}
        assert [a.x for a in lay.axle_list()] == sorted((a.x for a in lay.axle_list()), reverse=True)
    names = {q["node"]: q["name"] for i in ("semi_low_ramps", "semi_tipper_box", "semi_reefer_town", "semi_long_flat", "trailer_turning_flat") for q in layout(trailer(i)).moves()}
    assert {"ramps", "tip", "dolly", "legs"} <= set(names) and all(n[0].isupper() for n in names.values())


# --------------------------------------------------------------------------------------------- what fits
def test_what_was_chosen_now_stays_and_a_small_choice_never_makes_another_trailer():
    sp = trailer("semi_curtain_long")
    with pytest.raises(ValueError, match="tyre"):
        V.change(sp, tyre="195/70R14")
    new, said = V.change_said(sp, body="tank_fuel")
    assert new["body"] == "tank_fuel" and new["frame"] == "tank" and said and all(" " in t for t in said)
    longer = V.change(trailer("semi_flat_long"), length=11.0)
    assert layout(longer).size().length == pytest.approx(layout(trailer("semi_flat_long")).size().length - 2.6, abs=.02)


def test_the_axles_follow_the_length_and_the_load():
    n = lambda **c: layout(trailer("semi_flat_long", **c)).n                                       # noqa: E731
    assert n() == 3 and n(length=9.0) < 3
    heavy = trailer("semi_heavy_flat")
    assert layout(V.change(heavy, weight=250.0)).n > layout(V.change(heavy, weight=150.0)).n > layout(heavy).n
    with pytest.raises(ValueError, match="with a permit"):                      # (a permit is asked for, never ticked for a heavy load)
        V.change(trailer("semi_flat_long"), weight=40.0)
    with pytest.raises(ValueError, match="too much"):
        V.change(trailer("semi_curtain_long"), weight=90.0)


def test_a_trailer_can_be_made_short_and_a_refusal_is_about_what_was_chosen():
    for length in (5.5, 7.0, 8.5, 10.0, 12.0, 13.6):
        lay = layout(trailer("semi_curtain_long", length=length))
        assert lay.size().length == pytest.approx(length, abs=.15) and lay.n == (3 if length >= 11 else 2 if length >= 7.5 else 1)
    with pytest.raises(ValueError, match="[Kk]ing pin to"):
        V.change(trailer("semi_tank_silo"), length=13.5)


def test_larger_than_the_law_only_with_a_permit():
    sp = trailer("semi_flat_long", permit="no")
    with pytest.raises(ValueError):
        V.change(V.change(trailer("semi_box_long"), permit="no"), width=2.9)
    wide = V.change(trailer("semi_low_ramps"), widen=.4)
    lay = layout(wide)
    assert lay.permit and lay.size().special and {"board", "bracket"} <= {p.module.id for p in lay.pieces()}
    assert layout(sp).size().special is False and "board" not in {p.module.id for p in layout(sp).pieces()}


def test_a_long_semi_trailer_turns_only_with_axles_that_steer():
    """12.50 m outside, 5.30 m inside (Directive 96/53/EC, 1.5): from the king pin to the middle of the stiff axles at most 8.13 m."""
    assert T.SWEPT(2.55) == pytest.approx(8.13, abs=.02)
    with pytest.raises(ValueError, match="get round a corner"):
        V.change(trailer("semi_flat_step"), permit="no", steering="stiff")
    assert layout(V.change(trailer("semi_flat_step"), permit="no", steering="led")).turned
    for seed in range(60):
        lay = layout(V.random_spec(seed, {"group": "trailer"}))
        if lay.semi and not lay.permit and not lay.turned:
            assert np.mean(lay.at.axles) <= T.SWEPT(lay.width) + .011


def test_a_trailer_behind_a_trailer():
    """A truck, a link trailer and a semi-trailer: only as a long combination, at most 25.25 m; without its coupling not at all."""
    link, last = trailer("trailer_link_box"), trailer("semi_curtain_long")
    both = V.change(link, trailer=V.change(last, length=9.0, long_set="yes"))
    assert both["trailer"] and layout(both).couplings()["fifth_wheel"]
    with pytest.raises(ValueError, match="coupling"):
        V.change(trailer("semi_box_long"), trailer=last)
    truck = V.change(V.new("truck", design="truck_long_round"), trailer=both)
    row = spec.train(truck)
    assert len(row) == 3 and spec.legal(truck) == []
    total = spec.design_of(truck).size(truck).front - min(x + spec.design_of(v).size(v).rear for v, x in row)
    assert 18.75 < total <= 25.25
    plain = json.loads(json.dumps(truck))
    plain["trailer"]["long_set"] = plain["trailer"]["trailer"]["long_set"] = "no"
    assert any("long combination" in t for t in spec.legal(plain))


def test_the_truck_s_rear_end_clears_the_legs():
    truck = V.new("truck", design="truck_long_round")
    lay = V.design_of(truck).frame.layout(truck)
    good = layout(trailer("semi_curtain_long"))
    assert T.together(lay, good) == []
    said = T.together(lay, layout(trailer("semi_curtain_long", legs_at=1.55)))
    assert said and "In a bend" in said[0][0]


# --------------------------------------------------------------------------------------------- handed on
@pytest.mark.parametrize("d", STARTS, ids=lambda d: d.id)
def test_the_numbers_for_driving_are_the_solver_s(d):
    got = layout(trailer(d.id)).drive()
    assert got["steering"] is None or got["steering"]["kind"] in DT.KINDS if hasattr(DT, "KINDS") else True
    assert got["kind"] in ("semi", "drawbar", "centre") and got["axles"] and all(a["x"] < 0 for a in got["axles"]) and got["width"] == layout(trailer(d.id)).size().width
    json.dumps(got)


def test_random_ones_for_a_line_up():
    a = [V.random_spec(n, {"group": "trailer"}) for n in range(24)]
    assert a == [V.random_spec(n, {"group": "trailer"}) for n in range(24)] and all(V.problems(sp) == [] for sp in a) and len({sp["body"] for sp in a}) >= 5


def test_what_gives_way_is_said_and_a_car_pulls_one_trailer():
    sp = V.change(trailer("semi_box_long"), body_walls="panels")
    new, said = V.change_said(sp, body="bare")
    assert "body_walls" not in new or new["body_walls"] is None
    assert said and all(" " in t and t[0].isupper() for t in said)
    with pytest.raises(ValueError, match="Behind a car goes one trailer"):
        V.change(trailer("trailer_car_flat"), rear=["hook"])


def test_a_second_trailer_rides_on_a_link_trailer_and_on_a_dolly():
    for first in ("trailer_link_box", "trailer_dolly"):
        both = V.change(trailer(first), trailer=trailer("semi_curtain_long"))
        assert both["trailer"]["design"] == "semi_curtain_long" and V.problems(both) == []
    with pytest.raises(ValueError, match="needs a coupling at the rear"):
        V.change(trailer("trailer_link_box"), trailer=trailer("trailer_centre_box"))


@pytest.mark.parametrize("design, choices, thing", [("semi_container_long", {"under": ["spare_wheel"]}, "SPARE TYRE"), ("semi_reefer_long", {"width": 2.41}, "COOLER TANK"),
                                                    ("semi_reefer_town", {"left": ["fuel_tank"], "width": 2.41}, "COOLER TANK")])
def test_what_hangs_beside_the_beams_stays_clear_of_them(design, choices, thing):
    import test_trailer_tester as T
    sp = V.change(trailer(design), **choices)
    a, b = T.shapes(sp, thing, level="near"), T.shapes(sp, "GIRDER FLANGE", level="near")
    assert T.depth(a, b) < .002 and T.depth(b, a) < .002
