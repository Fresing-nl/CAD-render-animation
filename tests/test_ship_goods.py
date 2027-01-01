"""What a ship carries counts in how she floats and rolls (task 0890d, review 0976d): each of the seven kinds of cargo ship, loaded and empty; and a thing on a turned crane where it hangs."""
import dataclasses
from types import SimpleNamespace

import bpy  # noqa: F401  (mathutils)
import numpy as np
import pytest

from fresing_render.core import boats as B
from fresing_render.core.boats import ship_frame as F, ship_goods as SG
from fresing_render.core.boats.ship_parts import cargo_tanks, inland_hold

SPLIT_FROM = "test_ship_cargo"  # a lane run that picks that file picks this one too

# (design, the same choices, what she carries one after the other: the heaviest cubic metre last, the first is nothing)
KINDS = [("bulk_carrier", {"length": 200, "deck_cover": "open"}, [{"deck_inside": q} for q in ("empty", "grain", "ore")]),
         ("general_cargo", {"length": 87}, [{"deck_inside": q} for q in ("empty", "grain", "ore")]), ("general_cargo", {"length": 118}, [{"load": q} for q in ("none", "stowed")]),
         ("tanker", {"length": 183}, [{"deck_inside": q} for q in ("empty", "petrol", "oil")]), ("gas_carrier", {"length": 180, "deck_kind": "trunk"}, [{"deck_inside": q} for q in ("empty", "lng", "lpg")]),
         ("gas_carrier", {"length": 290, "deck_kind": "balls"}, [{"deck_inside": q} for q in ("empty", "lng", "lpg")]), ("container_ship", {"length": 222}, [{"load": q} for q in ("none", "stowed")]),
         ("container_ship_large", {"length": 366}, [{"load": q} for q in ("none", "stowed")]), ("inland_ship", {"length": 110, "deck": "river_tanks"}, [{"deck_inside": q} for q in ("empty", "petrol", "oil")]),
         ("inland_ship", {"length": 110, "deck_cover": "off"}, [{"load": "none"}, {"load": "river_heap", "load_what": "coal"}, {"load": "river_heap", "load_what": "sand"}])]


def lay(design, **own):
    return F.FRAME.layout(B.new(B.design(design).kind, design=design, **own))


@pytest.mark.parametrize("design, same, loads", KINDS, ids=[f"{d}-{'-'.join(map(str, s.values()))}-{len(q)}" for d, s, q in KINDS])
def test_each_cargo_gives_its_own_numbers(design, same, loads):
    L = [lay(design, **same, **q) for q in loads]
    assert all(not q.clashes for q in L) and len({(q.length, q.beam, q.draught, q.depth) for q in L}) == 1                    # the same ship
    f = [q.figures() for q in L]
    assert f[0]["cargo"] == 0 and all(a["cargo"] < b["cargo"] for a, b in zip(f, f[1:])), [q["cargo"] for q in f]
    apart = lambda a, b: abs(a.kg - b.kg) > .01 and abs(a.gm - b.gm) > .01     # noqa: E731
    assert all(apart(a, b) for a, b in zip(L[1:], L[2:])), [q.kg for q in L]
    assert any(apart(L[0], q) for q in L[1:]), [q.kg for q in L]             # (sand in a river ship lies as high as the ballast water it takes the place of)
    for q, g in zip(L, f):
        assert g["own_weight"] + g["cargo"] + g["ballast"] == pytest.approx(g["weight"], abs=.3)                              # she floats where she did: less ballast, not more ship
        assert g["ballast"] > 0 and -q.draught < min((c.at[2] for c in q.goods), default=0)


def test_ore_lies_low_and_grain_high():
    """Ore makes her deep long before her holds are full: it lies low, so she is stiff and rolls quicker than with grain."""
    empty, grain, ore = (lay("bulk_carrier", length=200, deck_inside=q) for q in ("empty", "grain", "ore"))
    z = {n: sum(c.tonnes * c.at[2] for c in q.goods) / sum(c.tonnes for c in q.goods) for n, q in (("grain", grain), ("ore", ore))}
    assert z["ore"] < z["grain"] - 3
    roll = [q.figures()["roll_period"] for q in (ore, empty, grain)]
    assert roll == sorted(roll) and roll[1] - roll[0] > .5 < roll[2] - roll[1]
    shut, there = lay("bulk_carrier", length=200, deck_inside="ore", deck_cover="shut"), lay("bulk_carrier", length=200, deck_inside="ore", deck_cover="open")
    assert shut.kg == pytest.approx(there.kg)                                # a cover that is shut takes nothing out of her


def test_never_more_than_she_can_carry():
    for d, t in F._TYPES.items():
        if t.kind == "cargo":
            for n in t.length[:2]:
                L = lay(d, length=n)
                assert L.laden <= L.weight and L.gm > .15, (d, n)


def test_a_load_counts_where_it_hangs():
    """The way for cranes (0890c, 0890e1): 40 t on the hook, high up and to one side: where the crane is drawn, turned as she turns it."""
    was = F.module("thing", "hose_crane")
    heavy = dataclasses.replace(was, cargo=lambda v: (SG.Cargo(40.0, (0.0, v.reach, v.high + 6)),))
    stand = lambda q: {"length": 183, "deck_inside": "empty", "cranes": [["hose_crane", {"stand": q}]]}                         # noqa: E731
    plain = {q: lay("tanker", **stand(q)) for q in ("port", "starboard")}
    F.SHELF.all["thing"]["hose_crane"] = heavy
    F.SHELF.clear()
    try:
        got = {q: lay("tanker", **stand(q)) for q in ("port", "starboard")}
    finally:
        F.SHELF.all["thing"]["hose_crane"] = was
        F.SHELF.clear()
    for q in ("port", "starboard"):
        (c,), p = got[q].goods, next(p for p in got[q].puts if p.module.id == "hose_crane")
        there = F.turned((0.0, p.v.reach, p.v.high + 6), p)              # where a lamp at that place would be drawn
        assert c.at == pytest.approx(there)
        assert got[q].kg > plain[q].kg and got[q].figures()["cargo"] == 40


def test_part_filled_balls_can_put_the_ship_below_the_stability_limit():
    choices = dict(length=290, beam=51.8, depth=30, draught=11.4, deck_kind="balls", deck_tanks=4, deck_across=46.8, deck_inside="lpg")
    # Read the exact choices before the maker has a chance to change anything to make them fit.
    start = B.new("cargo", design="gas_carrier")
    sp = {**start, **choices}
    ship = F.FRAME.layout(sp)
    assert ship.gm == pytest.approx(-.26106, abs=.0001)
    assert any("stability (GM)" in reason and "0.15 m" in reason for reason in B.problems(sp))
    assert len(ship.goods) == 4
    for c in ship.goods:
        assert c.tonnes == pytest.approx(21608.93, abs=.01)
        assert c.at[2] - c.floor == pytest.approx(19.0171, abs=.0001)
    changed, reasons = B.change_said(start, **choices)
    assert any("stability (GM)" in reason for reason in reasons)
    assert not B.problems(changed) and F.FRAME.layout(changed).gm >= .15


def check_slices(cargo, density, floor, top, area):
    """Weigh 200,000 horizontal slices independently, taking only the filled part of the last one."""
    dz = (top - floor) / 200_000
    z = floor + (np.arange(200_000) + .5) * dz
    dv = area(z) * dz
    volume = np.r_[0., dv.cumsum()]
    moment = np.r_[0., (dv * z).cumsum()]
    assert cargo.tonnes == pytest.approx(density * volume[-1], rel=1e-5)
    assert cargo.floor == pytest.approx(floor)
    for q in (0., .0001, .001, .01, .05, .1, .2, .3, .4, .5, .6, .7, .7980523, .8, .9, .95, .98, .99, .9999, 1.):
        part = cargo.share(q)
        v = q * volume[-1]
        middle = np.interp(v, volume, moment) / v if v else floor
        assert part.tonnes == pytest.approx(q * cargo.tonnes)
        assert part.at[:2] == cargo.at[:2]
        assert part.at[2] == pytest.approx(middle, abs=.001), q
    assert cargo.share(.8).share(.5).at == pytest.approx(cargo.share(.4).at)


def test_ball_against_slices():
    tank, = SG.ball("lpg", -8., 7., 22.6)
    check_slices(tank, .56, -15.6, 29.6, lambda z: np.pi * (22.6 ** 2 - (z - 7) ** 2))


@pytest.mark.parametrize("across", [24., 37.])
def test_gas_trunk_against_slices(across):
    v = SimpleNamespace(inside="lng", kind="trunk", bed=160.6, wide=42., depth=24., across=across)
    tank, = cargo_tanks._gas_cargo(v)
    height = .125 * across + .9

    def area(z):
        # The straight box below deck, limited above deck by both sides and both ends of the cover.
        up = np.maximum(0., (z - .28 * height) / .72)
        width = np.where(z < 0, 35.28, np.minimum(35.28, across - 1.9 * up))
        return (160 - 1.6 * up) * width

    check_slices(tank, .45, -21.2, height - 1., area)


def test_river_tanker_against_slices():
    v = SimpleNamespace(inside="oil", bed=70.7, wide=10., beam=11.4, depth=4., high=1.)
    tank, = inland_hold._liquid(v)
    check_slices(tank, .86, -3.2, .8, lambda z: (70 - .8 * np.maximum(z, 0.)) * 8.4)
