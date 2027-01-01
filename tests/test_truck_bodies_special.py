"""The special truck bodies (task 0883i): every body in every size and state, on a truck that suits it – what it says of itself against what is drawn, the triangles
per level, nothing in a wheel, the loading floor's data."""
from __future__ import annotations

import sys
from pathlib import Path

import bpy  # noqa: F401  (brings mathutils)
import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import truck_special_sheet as sheet  # noqa: E402
from fresing_render.core.vehicles import kit, truck_frame as F  # noqa: E402
from fresing_render.core.vehicles.bodies import cable_drums, car_transporter, recovery, road_works, winch, workshop  # noqa: E402
from fresing_render.core.vehicles.modular import Values, values  # noqa: E402

BODIES = ("tank_fuel", "tank_milk", "tank_water", "silo", "mixer", "concrete_pump", "refuse", "vacuum", "sweeper", "road_works", "gritter", "slide_bed", "heavy_recovery", "tow_truck", "hot_box", "tar_sprayer", "road_marking",
          "car_transporter", "cherry_picker", "workshop", "cable_drums", "winch",
          "suction_dig", "glass_bank", "food_waste", "feed", "tank_gas", "refuse_side", "refuse_front", "refuse_crane", "refuse_drum",
          "fire_engine", "fire_ladder", "fire_rescue", "fire_tank", "fire_command")
THINGS = ("crash_cushion", "plough", "side_locker", "fuel_cabinet", "blower", "sweep_gear", "marking_guns", "sight_arm")
WORK = {"work", "down", "tipped", "lift", "loading", "sweeping", "left", "right", "up", "open", "legs", "over", "far", "back", "second", "tow", "side", "corners", "narrow", "grab", "dig", "suck", "tip"}        # states a truck does not drive in
BOOM = {"cherry_picker", "heavy_recovery"}                     # with a boom: up to 120,000 from a hand's distance (tasks/0894)
MOST = {"close": 80000, "near": 9000, "light": 900}
FACTS = {"cab_roof": 2.615, "frame_z": .825, "tyre_r": .4, "gap": .1}


def draw(m, own, L, level):
    said = F.SHELF.said                                                            # what a body's own file asks of the layout: its example
    facts = {a: said[a].example if a in said else 0 for a in m.asks} | {k: x for k, x in {**FACTS, "bed": L, "length": L}.items() if k in m.asks}
    got = dict(values(m, own, facts)._got)
    if m.role == "body":
        got["length"] = L
    v = Values(m, got, level)
    with kit.at_level(level):
        return v, m.make(v)


def span(mo):
    P = np.concatenate([p.V for p in mo.parts])
    return P.min(0), P.max(0)


def test_every_body_of_the_brief_is_there():
    ids = {m.id for m in F.modules("body")}
    assert set(BODIES) <= ids and set(THINGS) <= {t.id for t in F.modules("thing")}


@pytest.mark.parametrize("i", BODIES)
def test_its_size_is_what_it_says(i):
    m = F.module("body", i)
    lo, hi, step, usual = m.length
    for L in (lo, usual, hi):
        for own in [{}] + [{f.id: o.id} for f in m.fields if f.sort == "one" for o in f.options[1:] if o.id not in WORK]:
            v, mo = draw(m, own, L, "near")
            a, b = span(mo)
            say = f"{i} {own} {L}"
            rear = max(.32, m.reach(v)) if i == "gritter" else .32       # a step or lamp can stand out behind
            if i == "car_transporter":
                rear = max(rear, m.reach(v) + .03)
            if i.startswith("fire_"):
                rear += m.reach(v)
            assert L - .33 <= -a[0] <= L + rear, say
            front = {"car_transporter": 1.75, "cherry_picker": 1.75, "refuse_front": 3.6}.get(i, .06)
            assert b[0] <= max(front, m.ahead(v)), say
            assert max(b[1], -a[1]) <= m.width(v) / 2 + .06, say
            assert m.width(v) <= 2.55 + 1e-6, say
            assert m.high(v) - .30 <= b[2] <= m.high(v) + .02, f"{say}: says {m.high(v):.2f}, is {b[2]:.2f}"


@pytest.mark.parametrize("i", BODIES + THINGS)
def test_every_state_is_drawn_whole_and_within_its_triangles(i):
    m = F.module("body" if i in BODIES else "thing", i)
    L = m.length[3] if i in BODIES else 1.2
    grown = {"length": 1.2} if any(f.id == "length" for f in m.fields) else {}
    states = [{}] + [{f.id: o.id} for f in m.fields if f.sort == "one" for o in f.options[1:]]
    lamps = {}
    for own in states:
        for level in ("close", "near", "light") if not own else ("near",):
            v, mo = draw(m, {**grown, **own}, L, level)
            for p in mo.parts:
                assert np.isfinite(p.V).all() and np.isfinite(p.N).all() and len(p.T), (i, own, p.name)
                assert p.T.min() >= 0 and p.T.max() < len(p.V), (i, own, p.name)
            nodes = {p.node for p in mo.parts} - {"body"}
            assert nodes <= set(mo.doors), (i, own, nodes - set(mo.doors))
            dark = {p.lamp.split(":")[0] for p in mo.parts if p.lamp} - {q.name for q in mo.lamps}
            assert not dark and all(":" in p.lamp for p in mo.parts if p.lamp), (i, own, dark)      # every lens knows its lamp
            assert not {q.name for q in mo.lamps} - {p.lamp.split(":")[0] for p in mo.parts if p.lamp}, (i, own, level)
            most = 120000 if i in BOOM and level == "close" else MOST[level] if i in BODIES else {"close": 20000, "near": 1500, "light": 160}[level]
            n = kit.triangles(kit.within(kit.light_only(mo.parts) if level == "light" else mo.parts, most))
            # a load on it, or what opens, may cost a little more than the body itself
            assert n <= most * (1.0 if level == "close" else 1.35), (i, own, level, n)
            if not own:
                lamps[level] = {q.name for q in mo.lamps}
    assert lamps["close"] == lamps["near"] == lamps["light"]                       # the same lamps from far and near


@pytest.mark.parametrize("i", BODIES)
def test_on_a_truck_that_suits_it_nothing_stands_in_a_wheel(i):
    m = F.module("body", i)
    lo, hi, _step, _usual = m.length
    seen = 0
    for L in (None, lo, hi):
        try:
            sp, _level = sheet.spec(i + (f" length={L}" if L else ""))
        except ValueError:                                                         # not every length goes with this axle set
            continue
        la = F.FRAME.layout(sp)
        assert la.body.id == i, f"{i} of {L} m does not fit its truck"                 # never swapped for a flat bed
        assert not la.clashes, [c.text for c in la.clashes]
        assert la.size().height <= 4.0 + 1e-6 and la.size().width <= 2.55 + 1e-6
        v = la.body_values()
        with kit.at_level("near"):
            mo = m.make(Values(m, dict(v._got), "near"))
        r = la.tyre[0]
        for x, *_ in la.xs:
            for p in mo.parts:
                P = p.V + [la.body_front, 0, la.frame_z]
                P = np.concatenate([P, P[p.T].mean(1)])
                hit = (np.hypot(P[:, 0] - x, P[:, 2] - la.axle_z) < r + .01) & (np.abs(P[:, 1]) > 1.25 - la.kind[0])
                assert not hit.any(), f"{i} of {v.length} m: {p.name} in the wheel at {x}"
        seen += 1
    assert seen >= 2


@pytest.mark.parametrize("i,file", [(k, f) for f in (cable_drums, car_transporter, recovery, road_works, winch, workshop) for k in f.FLOORS])
def test_the_floor_that_carries_something(i, file):
    m = F.module("body", i)
    for L in m.length[:2]:
        v, mo = draw(m, {}, L, "near")
        a, b = span(mo)
        rows = file.FLOORS[i](v)
        assert rows
        for q in rows:
            d0, d1 = q["from"], q["to"]
            assert 0 <= d0 < d1 <= L and q["wide"] <= 2.55 and 0 < q["z"] < 1.2
            assert q["strong"], "where it is strongest"
            for d, y, t in q["strong"]:
                assert d0 - .5 <= d <= d1 + .5 and abs(y) <= 1.25 and t > 0


def test_what_belongs_together_is_asked_for():
    """A plough only with a gritter, a blower only with a silo, brushes only with a sweeper."""
    from fresing_render.core import vehicles as V
    sp, _ = sheet.spec("gritter")
    assert "plough" in [q.thing.id for q in F.FRAME.layout(sp).puts]
    sp, _ = sheet.spec("workshop")
    assert "gritter" in V.why_not(sp, "front", "plough")
    assert "silo" in V.why_not(sp, "left", "blower")


LIKED = {"mixer", "tank_fuel", "tank_milk", "tank_water", "silo", "vacuum", "sweeper", "gritter", "suction_dig", "glass_bank", "food_waste", "feed", "tank_gas",
         "refuse_side", "refuse_front", "refuse_crane", "refuse_drum",
         "cherry_picker", "slide_bed", "heavy_recovery", "tow_truck", "road_works", "hot_box", "tar_sprayer", "road_marking"}                       # made again and found good by the owner (0894b, 0894e, 0894f): Random draws them


def test_random_never_picks_them():
    """Until their looks are made again (task 0894) and found good they are there for who asks for them, and never drawn by Random."""
    from fresing_render.core import vehicles as V
    assert {i: F.module("body", i).weight for i in BODIES if i not in LIKED} == {i: 0 for i in BODIES if i not in LIKED}
    got = [V.random_spec(n, {"design": "truck_site"}) for n in range(300)]
    assert not {s["body"] for s in got} & (set(BODIES) - LIKED) and len({s["body"] for s in got}) >= 3
    assert V.random_spec(1, {"design": "truck_site", "body": "mixer"})["body"] == "mixer"            # asked for by name


def test_what_hangs_down_behind_keeps_the_wheels_away():
    from fresing_render.core import vehicles as V
    from fresing_render.core.vehicles.truck_space import ROUND
    m = F.module("body", "refuse")
    sp, _ = sheet.spec("refuse")
    la = F.FRAME.layout(sp)
    assert la.ov >= m.hangs + la.tyre[0] + ROUND - 1e-3 and all(b >= la.end + m.hangs - 1e-6 for _a, b in la.free)
    for ch in ({"overhang": 1.0}, {"wheelbase": 6.0}, {"body_length": 6.6}, {"wheelbase": 6.0, "overhang": 1.0}):           # whatever is changed: more room, another body, or a refusal
        try:
            la = F.FRAME.layout(V.change(sp, **ch))
        except ValueError:
            continue
        assert la.body.id != "refuse" or la.ov >= m.hangs + la.tyre[0] + ROUND - 1e-3, ch
