"""What a ship carries counts in how she floats and rolls (task 0890d, review 0976d): each of the seven kinds of cargo ship, loaded and empty; and a thing on a turned crane where it hangs."""
import dataclasses

import bpy  # noqa: F401  (mathutils)
import pytest

from fresing_render.core import boats as B
from fresing_render.core.boats import ship_frame as F, ship_goods as SG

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
