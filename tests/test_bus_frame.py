"""Buses put together from parts (task 0888a): every type at every length and floor, what does not fit, what gives way, and – measured on the
drawn shapes – that a side is covered once, that doors and wheels never meet and that a longer bus costs no new shapes."""
from __future__ import annotations

import itertools
import json
import math
import random
import re
from functools import lru_cache

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

from fresing_render.core import drive_car as C, drive_trailer as T, lamps as L, vehicles as V                                  # noqa: E402
from fresing_render.core.vehicles import assembly, bake, bus_frame as F, bus_open as O, bus_space as B, far, kit, looks, modular, spec as S   # noqa: E402
from test_drive_car import circle                                   # noqa: E402

TYPES = sorted(t.id for t in F.modules("bus"))
LEVELS = ("close", "near", "light")


@pytest.fixture(scope="session")
def kept(tmp_path_factory) -> str:
    """Where the drawn shapes stay for all tests of this run: the same front is drawn once."""
    return str(tmp_path_factory.mktemp("shapes"))


def bus(t="city", **choices):
    sp = V.new("bus", design="bus_" + t)
    return V.change(sp, **choices) if choices else sp


def layout(sp) -> B.Layout:
    return F.FRAME.layout(sp)


def random_choice(rnd, f):
    if f.sort == "one":
        return rnd.choice(f.ids())
    if f.sort == "number":
        return f.on_step(rnd.uniform(f.lo, f.hi))
    if f.sort == "text":
        return rnd.choice(("", "7", "N12 Am Hafen", "Dienstfahrt", "1204"))
    out = []
    for o in rnd.sample(f.options, min(len(f.options), rnd.randint(0, 3))):
        own = {g.id: random_choice(rnd, g) for g in o.fields if rnd.random() < .5}
        out.append([o.id, own] if own else o.id)
    return out


def wild(seed, steps=5):
    """A bus changed at random as a user would: what is refused leaves it as it was."""
    rnd = random.Random(seed)
    sp, no = bus(rnd.choice(TYPES)), []
    for _ in range(steps):
        ch = {f.id: random_choice(rnd, f) for f in rnd.sample(V.fields(sp), rnd.choice((1, 1, 2, 3)))}
        if rnd.random() < .15:
            ch = {"design": "bus_" + rnd.choice(TYPES)}
        try:
            sp = V.change(sp, **ch)
        except ValueError as e:
            no.append(str(e))
    return sp, no


# --------------------------------------------------------------------------------------------- what is always so
def faults(sp) -> list:
    """What is wrong with a bus as it is worked out: a side not covered or covered twice, a door in a wheel arch, two things in one place."""
    lay, out = layout(sp), []
    levels = lay.level.bands
    for n, b in enumerate(lay.bodies):
        for side in (1, -1):
            mine = [c for c in lay.cells if c.body == n and c.side == side]
            area = sum((c.x0 - c.x1) * (c.z1 - c.z0) for c in mine)
            whole = (b.x0 - b.x1) * (lay.level.edge - lay.level.skirt)
            if abs(area - whole) > .012 * len(levels) * len(mine):
                out.append(f"side {side} of body {n}: {area:.3f} of {whole:.3f} m2")
            for c, d in itertools.combinations(mine, 2):
                if min(c.x0, d.x0) - max(c.x1, d.x1) > .003 and min(c.z1, d.z1) - max(c.z0, d.z0) > .003:
                    out.append(f"{c.what} and {d.what} on one place at {c.x0} / {d.x0}")
            for c in mine:
                if c.x0 - c.x1 <= 0 or c.x0 > b.x0 + .001 or c.x1 < b.x1 - .001:
                    out.append(f"{c.what} from {c.x0} to {c.x1} is not on body {n}")
    widths, fill = {b.id: b.widths for b in levels}, {b.id for b in levels if b.fill}
    for c in lay.cells:
        if c.band in fill:                                             # a city bus: usual bays between doors and wheels, the last one takes what is over (0888b)
            if c.what in ("window", "panel") and not .349 < c.x0 - c.x1 < 1.6 * widths[c.band][0]:
                out.append(f"a {c.what} of {c.x0 - c.x1:.3f} m where bays are about {widths[c.band][0]} m")
        elif c.what in ("window", "panel") and min(abs(c.x0 - c.x1 - w) for w in widths[c.band]) > .003:
            out.append(f"a {c.what} of {c.x0 - c.x1:.3f} m: no bay of this type")
    for g in lay.gaps:
        for x, _k in lay.xs:
            if g.x0 > x - lay.arch + .001 and g.x1 < x + lay.arch - .001:
                out.append(f"door {g.slot} in the wheel arch at {x}")
    ps = lay.places()
    for p, q in itertools.combinations(ps, 2):
        if {p[1], q[1]} == {"deck_0", "deck_1"}:
            continue
        deep = [min(p[2], q[2]) - max(p[3], q[3]), min(p[5], q[5]) - max(p[4], q[4]), min(p[7], q[7]) - max(p[6], q[6])]
        if min(deep) > .011:
            out.append(f"{p[0]} and {q[0]} in one place: {[round(d, 2) for d in deep]}")
    for i, name, x0, x1, *_ in ps:                                     # inside: nothing before a door
        for g in lay.gaps:
            if name in ("deck_0", "inside") and _[0] * lay.s >= -.01 and _[1] * lay.s > 0 and min(x0, g.x0) - max(x1, g.x1) > .101:
                out.append(f"{i} stands before door {g.slot}")
        if name == "on_roof" and not any(b.x0 + .001 >= x0 and x1 >= b.x1 - .001 for b in lay.bodies):
            out.append(f"{i} stands over the joint")
    return out


def sentence(text) -> bool:
    return 12 < len(text) < 260 and "\n" not in text and (text[0].isupper() or text[0].isdigit()) and not re.search(r"\b(None|dict|Traceback|KeyError|nan|inf)\b|[a-z]_[a-z]|\d\.\d{4}", text)


@pytest.mark.parametrize("t", TYPES)
def test_every_type_at_every_length_and_floor(t):
    d = V.design("bus_" + t)
    assert d.frame is F.FRAME and not d.offered and d.version >= 1
    sp = bus(t)
    assert V.problems(sp) == [] and V.read(V.write(sp)) == sp and faults(sp) == []
    for f in V.fields(sp):
        for x in f.ids() if f.sort == "one" else ():
            why = V.why_not(sp, f.id, x)
            if why:
                assert sentence(why), (f.id, x, why)
                continue
            q = V.change(sp, **{f.id: x})
            assert V.problems(q) == [] and q[f.id] == x and faults(q) == [], (f.id, x)
    for s, n in itertools.product(F.module("bus", t).steps, F.module("bus", t).levels):
        if n != "tall":
            q = V.change(sp, floor=n, length=s.id, **({"permit": "own"} if s.length > 18.75 else {}))
            assert (q["length"], q["floor"]) == (s.id, n) and faults(q) == [] and abs(layout(q).step.length - s.length) < 1e-6


@pytest.mark.parametrize("part", range(4))
def test_random_buses(part):
    bad = []
    for seed in range(part, 600, 4):
        sp, no = wild(seed)
        got = V.problems(sp) + faults(sp)
        bad += [(seed, got[:2])] if got else []
        bad += [(seed, t) for t in no if not sentence(t)]
        t = V.write(sp)
        assert V.write(V.read(t)) == t and V.title(sp) and S.shape_key(sp)
    assert not bad, f"{len(bad)}: {bad[:5]}"


# --------------------------------------------------------------------------------------------- the shapes
FACT = {"length": 1.0, "z0": .30, "z1": 1.12, "glass": (1.16, 2.56), "pane": "glazed", "place": "middle", "half": 1.275, "skirt": .30, "belt": .685, "edge": 2.80, "roof_z": 2.95, "fairing": .25, "bands": ((.3, 1.12, 0.0, 0.0), (1.12, 2.8, 1.16, 2.56)), "leaves": 2, "riser": .37, "step": .32,
        "clear": 2.52, "open": False, "floor_z": .37, "ceiling": 2.3, "under": .3, "decks": 1, "upper_z": 0.0, "driver_z": .35, "power": "diesel", "energy_at": "", "side": 1, "tyre_r": .48, "tyre_w": .275, "rim_r": .2858, "rim": "steel", "tread": "road",
        "box": .40, "stand": .28, "twin": True, "driven": True, "steered": False, "track": .925, "axle_z": .47, "arch_r": .62, "outline": ((-1.0, -2.0, 1.1, 2.8, "glass"),), "wheels": ((-2.8, .48, .286),), "ends": (True, True),
        "bumper": "strips", "shell": "body", "sweep": 1.25, "vent": True, "last": False, "foot": (-.21, 1.115, 2.755), "room": (-.40, .40, -.96, .96, .70, 1.32), "nth": 1, "words": "12 Hafen", "plane": ((0.0, 0.0, 2.8), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0)),
        "wide": 1.5, "high": .09, "pitch": .0126, "sign_colour": "amber", "lamp": "sign_front", **{n: .5 for n in O.FACTS}}
KIND = {"front": "front", "rear": "rear", "panel": "side", "window": "side", "door": "door", "seat": "seat", "mirror": "thing"}
SHAPES = {"roof": "roof", "floor": "floor", "deck": "floor", "arch": "side", "post": "side", "driver_side": "side", "driver": "inside", "aisle": "inside", "stairs": "inside", "axle": "axle", "wheel": "wheel", "bellows": "joint", "turntable": "joint", "turntable_rear": "joint", "sign": "sign", "number": "sign", **{r + "_room": "room" for r in ("motor", "sill", "filler", "front", "pack", "cooler", "luggage", "bottle")}, "hull": "hull"}
PARTS = [(r, m.id) for r in (*KIND, "thing", "shape") for m in F.modules(r)]


def kind_of(m) -> str:
    return SHAPES[m.id] if m.role == "shape" else KIND.get(m.role) or ("inside" if m.where == "inside" else "thing")


def test_there_is_one_of_everything():
    assert set(FACT) == set(F.FACTS) and {m.id for m in F.modules("shape")} == set(SHAPES)
    assert len(TYPES) == 8 and all(F.modules(r) for r in (*KIND, "power", "thing"))


@pytest.mark.parametrize("role,i", PARTS, ids=lambda x: x)
def test_a_part_keeps_its_limits(role, i):
    m = F.module(role, i)
    if i == "hull":
        return
    own = {f.id: f.hi if f.sort == "number" else modular.first(f) for f in m.fields}
    facts = {**FACT, **({"upper_z": 2.25, "edge": 3.8, "roof_z": 4.0} if i in ("deck", "stairs") else {}), **({"z0": 1.12, "z1": 2.8, "length": 1.45} if role == "window" else {"z1": 2.8, "length": 1.4} if role == "door" else {})}
    if role == "thing":
        facts["length"] = max(.2, m.room(modular.values(m, own, facts)))
    for open_ in (False, True) if role == "door" else (False,):
        count = []
        for level, most in zip(LEVELS, F.BUDGET[kind_of(m)]):
            q = modular.model_of(modular.Piece(m, modular.values(m, own, {**facts, "open": open_}), (0.0, 0.0, 0.0), kind=kind_of(m)), level, False, F.BUDGET)
            count.append(kit.triangles(q.parts))
            assert count[-1] <= most + 60 * len(q.lamps), (i, level, count[-1])
            assert {p.mat for p in q.parts} <= set(looks.KEYS) and all(np.isfinite(p.V).all() for p in q.parts) and L.check(q.lamps) == []
        assert count[0] >= count[1] >= count[2]


@lru_cache(None)
def _span(key, level):
    m = modular.model_of(_PIECE[key], level, False, F.BUDGET)
    return np.array([np.min([p.V.min(0) for p in m.parts], 0), np.max([p.V.max(0) for p in m.parts], 0)]) if m.parts else None


_PIECE: dict = {}


def span(p, level="near"):
    _PIECE.setdefault(p.key, p)
    q = _span(p.key, level)
    if q is None:
        return None
    a = q * [*p.turn, 1] + p.at
    return a.min(0), a.max(0)


@pytest.mark.parametrize("t", TYPES)
def test_a_whole_bus_keeps_the_rules(t, kept):
    big = max(F.module("bus", t).steps, key=lambda s: (s.length <= 18.75, s.length))
    sp = bus(t, length=big.id)
    lay, size = layout(sp), V.design_of(sp).size(sp)
    large = lay.articulated or lay.level.upper
    ps = lay.pieces()
    assert sum(kit.triangles(modular.model_of(p, "close", False, F.BUDGET).parts) for p in {p.key: p for p in ps}.values()) < 160000
    w = assembly.put_together(ps, lay.axle_list(), lay.size(), F.BUDGET, F.FAR, kept)
    for level, most in (("near", 60000), ("light", 6000)):
        assert 0 < sum(len(w.shapes[r.shape].data[level]["T"]) for r in w.rows["body"] if level in w.shapes[r.shape].data) <= most
    assert len(w.far["V"]) // 3 + len(w.far["lamp_T"]) <= far.LIMIT and np.isfinite(w.far["V"]).all()
    lamps = w.lamps["body"]
    assert L.check(lamps) == [] and len({p.name for p in lamps}) == len(lamps)
    low = [p for p in lamps if not p.name.startswith(("stop_high", "turn_high"))]           # (R48 lets a bus have these a second time, high up)
    assert L.places(low, size.width / 2) == []
    assert {"front_position", "indicator", "tail", "stop", "reversing", "rear_fog", "plate", "dipped", "main", "side_marker", "outline_front", "outline_rear"} <= {p.kind for p in lamps}
    assert min(p.at[0] for p in lamps if p.kind == "tail") < size.rear + .1 and max(p.at[0] for p in lamps if p.kind == "dipped") > size.front - .20
    lo, hi = np.min([span(p)[0] for p in ps if span(p)], 0), np.max([span(p)[1] for p in ps if span(p)], 0)
    assert abs(lo[0] - size.rear) < .08 and size.front - .02 < hi[0] < size.front + .39 and hi[2] < size.height + .01 and -.02 < lo[2] < .02
    F_ = w.far["V"]
    assert F_[:, 0].min() > size.rear - .05 and F_[:, 0].max() < size.front + .05 and F_[:, 2].max() < size.height + .02
    assert size.length <= (18.75 if large and lay.articulated else 15.0)


def test_a_part_stays_in_the_place_it_was_given():
    """Every bay, door, seat and thing fills the room of the layout and no more, on every type – measured on the drawn shape."""
    for t in TYPES:
        lay = layout(bus(t))
        for p in lay.pieces():
            if p.kind not in ("side", "door", "seat", "roof", "floor", "thing", "inside") or p.module.role == "mirror" or p.module.id == "driver" or p.module.role == "thing" and p.module.where == "rear":
                continue
            a, b = span(p)
            long = getattr(p.v, "length", None) or (lay.said["pitch"] if p.kind == "seat" else 9)
            if p.turn[0] < 0:                                        # facing back: its room lies the other way
                a, b = [2 * p.at[0] - b[0], *a[1:]], [2 * p.at[0] - a[0], *b[1:]]
            assert b[0] <= p.at[0] + .012 and a[0] >= p.at[0] - long - .012, (t, p.module.id, p.at[0], a[0], b[0], long)
            assert max(-a[1], b[1]) <= lay.bus.width / 2 + .03


def test_what_moves_has_its_own_node_and_the_rear_half_goes_along(kept):
    sp = bus("articulated", doors="four")
    lay = layout(sp)
    args = (lay.pieces(), lay.axle_list(), lay.size(), F.BUDGET, F.FAR, kept)
    w, whole = assembly.put_together(*args, split=True), assembly.put_together(*args)
    leaves = {f"leaf_{q}_{g.number}" for g in lay.gaps for q in "ab"}
    covers = {p.prefix + n + p.tag for p in lay.pieces(True) for o in getattr(p.module, "opens", ()) for n in o.nodes}      # (tests/test_bus_open.py)
    assert len(leaves) == 8 and set(w.rows) - covers == {"body", "body_2", "steer", *leaves, *(n for a in lay.axle_list() for n in a.wheels.values())}
    doors, on = w.meta["doors"], w.meta["on"]
    assert doors["body_2"]["how"] == "z" and doors["body_2"]["far"] == 54.0 and doors["body_2"]["on"] == "body" and abs(doors["body_2"]["pivot"][0] + 7.65) < 1e-6
    assert on == {"wheel_l3": "body_2", "wheel_r3": "body_2"} and {doors[n]["on"] for n in leaves} == {"", "body_2"} | ({"body"} & {doors[n]["on"] for n in leaves})
    assert all((doors[f"leaf_a_{g.number}"]["on"] == "body_2") == (g.body == 1) for g in lay.gaps)
    for g in lay.gaps:                                                 # both leaves swing into the bus, the front one at the front end
        a, b = doors[f"leaf_a_{g.number}"], doors[f"leaf_b_{g.number}"]
        assert g.x0 - .1 < a["pivot"][0] <= g.x0 and g.x1 <= b["pivot"][0] < g.x1 + .1 and a["pivot"][1] < -1.2
        for d, s in ((a, -1), (b, 1)):
            r = math.radians(d["far"])
            assert s * math.sin(r) > .9, "the free end of the closed leaf goes to +y, into the bus"
    for level in ("near", "light"):
        n = sum(len(whole.shapes[r.shape].data[level]["T"]) for r in whole.rows["body"] if level in whole.shapes[r.shape].data)
        k = sum(len(a["T"]) for rows in w.rows.values() for r in rows for a in [w.shapes[r.shape].data.get(f"{level}:{r.part}" if r.part else level)] if a)
        assert abs(k - n) < .06 * n
    # straight, every piece of the rear half stands where the whole bus has it
    P = np.concatenate([w.shapes[r.shape].data["near:body" if "near:body" in w.shapes[r.shape].data else "near"]["V"] * [*r.turn, 1] + r.at for r in w.rows["body_2"] if "near:body" in w.shapes[r.shape].data]) + doors["body_2"]["pivot"]
    assert abs(P[:, 0].min() - lay.x_rear) < .08 and P[:, 0].max() <= lay.bodies[1].x0 + B.BELLOWS / 2 + .01                 # (its half of the turntable reaches into the joint)


# --------------------------------------------------------------------------------------------- shared shapes
def test_a_longer_bus_has_more_bays_and_rows_not_other_ones():
    a, b = layout(bus("city", length="l1")), layout(bus("city", length="l4"))
    for kind in ("seat", "door", "wheel", "front", "rear"):
        assert {p.key for p in a.pieces() if p.kind == kind} == {p.key for p in b.pieces() if p.kind == kind}, kind
    ka, kb = {p.key for p in a.pieces()}, {p.key for p in b.pieces()}
    assert len(kb - ka) <= 12 and len(b.pieces()) > 1.25 * len(a.pieces()) and b.seats > a.seats + 10
    two = layout(bus("articulated", power="battery"))
    small = layout(bus("city", length="l3"))
    new = {p.key for p in two.pieces()} - {p.key for p in small.pieces()}
    assert len(two.pieces()) > 1.3 * len(small.pieces()) and len(new) <= 26
    assert len({p.key for p in two.pieces() if p.kind == "seat"}) == 2 and 1 == len({p.key for p in two.pieces() if p.kind == "door"})
    assert len([p for p in two.pieces() if p.kind == "seat"]) == (two.seats - 1 - two.bus.back_row) // 2


def test_what_went_is_said():
    q, said = V.change_said(bus("city"), on_roof=["hatch"])
    assert [e[0] for e in map(S.entry, q["on_roof"])] == ["batteries", "hatch"] and len(said) == 1 and sentence(said[0])
    q, said = V.change_said(bus("city", at_side=["advert", "advert", "advert"]), design="bus_coach")
    assert any("3 x advertising frame do not go" in t for t in said)
    q, said = V.change_said(bus("regional", length="l5", third="fixed"), length="l2")
    assert "third" not in q and any(t.startswith("Third axle") for t in said)
    with pytest.raises(ValueError, match="This bus does not have that choice"):
        V.change(bus("coach"), energy_at="rear")
    assert layout(V.change(bus("double_coach"), power="battery")).seats > 60


def test_doors_stay_as_they_are():
    got = {round(g.x0 - g.x1, 4) for s in ("l3", "l4") for g in layout(bus("city", length=s, doors="three")).gaps}
    assert got == {1.40}


# --------------------------------------------------------------------------------------------- the law, in sentences
def test_the_law_s_lengths():
    F.add(F.Bus("too_long", "Too long", kin=("city", "service"), steps=(F.Step("a", 14.2, (7.6,)), F.Step("b", 15.6, (7.6, 8.95)), F.Step("c", 12.0, (5.9,))), levels=F.module("bus", "city").levels, usual={"length": "c"}))
    d = next(d for d in F.designs() if d.id == "bus_too_long")
    S.register_design(d)
    try:
        sp = V.new("bus", design="bus_too_long")
        assert "needs a third axle" in V.why_not(sp, "length", "a") and "must be articulated" in V.why_not(sp, "length", "b")
    finally:
        S.unregister_design("bus_too_long")
        F.drop("bus", "too_long")
    assert "with a permit" in V.why_not({**bus("articulated"), "permit": "any"}, "length", "l3") or V.change(bus("articulated"), length="l3")["permit"] == "own"
    with pytest.raises(ValueError, match="with a permit"):
        V.change(bus("articulated"), length="l3", permit="any")
    with pytest.raises(ValueError, match="third axle"):
        V.change(bus("regional"), length="l4", at_rear=["bike_rack"])               # what hangs at the rear counts
    assert V.problems(V.change(bus("coach"), length="l5", at_rear=["ski_box"])) == []


def test_the_law_s_height():
    with pytest.raises(ValueError, match=r"4\.30 m high.*right"):
        V.change(bus("double_city"), floor="tall", traffic="right")
    sp = V.change(bus("double_city"), traffic="left")
    assert V.problems(V.change(sp, floor="tall")) == []
    with pytest.raises(ValueError, match="on it 0.00 m are free"):
        V.change(bus("double_coach"), on_roof=["aircon"])
    assert layout(V.change(bus("double_city"), power="battery")).energy == "rear"          # no room on the roof: they go to the rear


def test_traffic_on_the_left_has_its_doors_on_the_left():
    for t in TYPES:
        a, b = layout(bus(t)), layout(bus(t, traffic="left"))
        assert a.s == -1 and b.s == 1 and [(g.x0, g.x1) for g in a.gaps] == [(g.x0, g.x1) for g in b.gaps]
        assert {p.turn[1] for p in a.pieces() if p.kind == "door"} == {-1} and {p.turn[1] for p in b.pieces() if p.kind == "door"} == {1}
        steer = [next(m.steer for p in q.pieces() if p.module.id == "driver" for m in [modular.placed(modular.model_of(p, "near", False, F.BUDGET), p)]) for q in (a, b)]
        assert steer[0][0][1] > .4 and steer[1][0][1] < -.4                                  # the driver sits on the other side
        assert {p.key for p in a.pieces() if p.kind != "hull"} == {p.key for p in b.pieces() if p.kind != "hull"}


def test_the_drive_brings_what_belongs_to_it():
    for power, thing in (("gas", "gas_bottles"), ("hydrogen", "hydrogen_bottles"), ("battery", "batteries"), ("hybrid", "battery_small")):
        lay = layout(bus("city", power=power))
        assert thing in [p.thing.id for p in lay.puts]
    lay = layout(bus("city", power="diesel"))
    assert not {"rails", "batteries"} & {p.thing.id for p in lay.puts}                    # the usual rails of an electric one stay away
    e = layout(bus("city", power="battery"))
    pack = next(p for p in e.puts if p.thing.id == "batteries")
    assert 2 <= pack.own["packs"] <= 9 and e.empty > lay.empty + 1.5
    with pytest.raises(ValueError, match="needs? .* m of the roof"):
        V.change(bus("city", length="l1"), on_roof=[["batteries", {"packs": 9}], ["aircon", {}], ["hatch", {}], ["hatch", {}], ["hatch", {}], ["rails", {}]])


def test_a_trailer_behind_a_bus():
    F1 = S.Field("doors", "Doors", (S.Option("closed", "Closed"),))
    S.register(S.Kind("bus_test_trailer", "Ski trailer", "trailer", (F1,), hitch=lambda sp: ("ball", (1.6, 0.0, .40))))
    S.register_design(S.Design("bus_test_trailer_a", "Ski trailer", "bus_test_trailer", lambda sp: S.Size(-3.6, 1.7, 2.0, 1.9), lambda sp, level="near", split=False: None))
    try:
        car = V.new("bus_test_trailer")
        assert any("tow ball" in t for t in V.problems({**bus("coach"), "trailer": car}))
        assert V.problems({**bus("coach", at_rear=["tow_bar"], length="l1"), "trailer": car}) == []
        long = V.problems({**bus("coach", at_rear=["tow_bar"], length="l5"), "trailer": car})
        assert any("18.75" in t for t in long) and all(sentence(t) for t in long)
    finally:
        S.unregister("bus_test_trailer")


# --------------------------------------------------------------------------------------------- what gives way
def test_the_newest_choice_stays_and_what_goes_is_said():
    sp, said = V.change_said(bus("city", doors="three"), floor="entry")
    assert sp["floor"] == "entry" and sp["doors"] != "three" and said and all(sentence(t) for t in said)
    sp = bus("city", length="l4")
    assert abs(layout(V.change(sp, design="bus_regional")).step.length - 13.5) < .01        # the nearest length stays
    assert layout(V.change(bus("articulated"), design="bus_coach")).step.id == F.module("bus", "coach").usual["length"]
    sp = V.change(bus("city"), door_2_at=3.0)
    assert abs(layout(sp).gaps[1].x0 + 3.0) < 1e-6 and abs(layout(V.change(sp, length="l4")).gaps[1].x0 + 3.0) < 1e-6
    sp, said = V.change_said(sp, length="l1")                           # there it would stand in a wheel arch
    assert sp["door_2_at"] is None and any("second door" in t.lower() for t in said)


def test_a_text_of_a_newer_app_is_kept():
    d = json.loads(V.write(bus("coach")))
    d["from_later"], d["on_roof"] = 3, ["thing_of_tomorrow", "aircon"]
    got = V.read(json.dumps(d))
    assert got["from_later"] == 3 and json.loads(V.write(got))["on_roof"] == d["on_roof"]
    layout(got).pieces()
    assert all(sentence(t) for t in V.problems(got))


# --------------------------------------------------------------------------------------------- how it drives
def test_the_halves_go_to_the_drive():
    """The two halves are handed over as a front vehicle and a trailer: 0884b's solver bends it round a corner."""
    for t, n in (("city", 0), ("articulated", 1)):
        model, bodies = F.for_drive(bus(t))
        assert len(bodies) == n and isinstance(model, C.Wheeled)
        ch = model.spec.chassis                                                              # its front corner goes round 10.6 to 12 m: REF-buses.md, part 1
        assert 10.0 < math.hypot(ch.tightest + 1.275, model.spec.front - ch.line) < 12.5
    sp = bus("articulated", length="l3", permit="own")
    model, two = F.for_drive(sp)
    got = T.behind(model, circle(model, .97 * model.spec.chassis.bends()[1], seconds=60.0, u=2.0, fps=10.0), two)
    assert len(two) == 2 and not got.folds and np.abs(np.degrees(got.angles)).max() < 54
    model, (rear,) = F.for_drive(bus("articulated"))
    lay = layout(bus("articulated"))
    assert abs(model.spec.fifth + 7.65) < 1e-6 and abs(rear.front + B.BELLOWS / 2) < 1e-6 and abs(rear.axles[0].x + 11.9 - 7.65) < 1e-6
    assert abs(rear.rear - (15.35 - 11.9)) < 1e-6 and abs(math.degrees(rear.fold) - 54) < 1e-6
    bend = .97 * model.spec.chassis.bends()[1]
    got = T.behind(model, circle(model, bend, seconds=60.0, u=2.0, fps=10.0), (rear,))
    a = abs(math.degrees(got.angles[-1, 0]))
    assert 40 < a < 54 and not got.folds                       # it bends well inside its joint on the tightest circle

