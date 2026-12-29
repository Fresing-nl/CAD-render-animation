"""The cargo ships (task 0890d): every one in her sizes, empty and at work: nothing in the same place twice, her ropes through the middle of their openings and clear of her, her cranes able to
leave their place and turn, her cargo standing on something."""
import dataclasses
import functools
import json

import bpy  # noqa: F401  (mathutils)
import numpy as np
import pytest

from fresing_render.core import boats as B
from fresing_render.core.boats import mooring as MO, ship_frame as F
from fresing_render.core.vehicles import kit
from test_ship_cranes import touched
from test_ship_ropes import _apart

# (design, choices, quay's height over the water)
SHIPS = [("inland_ship", {"length": n}, 1.6) for n in (38.5, 67, 85, 110, 135)] + [
    ("inland_ship", {"deck_cover": "off", "load": "river_heap"}, 1.6), ("inland_ship", {"length": 38.5, "deck_cover": "off", "load": "river_heap"}, 1.6),
    ("inland_ship", {"deck_cover": "off", "load": "river_boxes", "house_lift": 4}, 1.6), ("inland_ship", {"length": 135, "deck_cover": "off", "load": "river_boxes", "house_lift": 4}, 1.6),
    ("inland_ship", {"deck": "river_tanks"}, 1.6)] + [("container_ship", {"length": n}, 3.2) for n in (140, 172, 222, 294)] + [("container_ship", {"length": 172, "load": "none"}, 3.2)] + [
    ("container_ship_large", {"length": n}, 4.5) for n in (300, 366, 400)] + [("general_cargo", {"length": n}, 2.0) for n in (63, 87, 118, 145)] + [
    ("general_cargo", {"length": 87, "deck_cover": "open", "deck_inside": "grain"}, 2.0), ("general_cargo", {"length": 118, "load": "stowed"}, 2.0)] + [("tanker", {"length": n}, 3.2) for n in (85, 183, 249, 333)] + [
    ("bulk_carrier", {"length": n}, 3.2) for n in (120, 171, 200, 292)] + [("bulk_carrier", {"length": 200, "deck_cover": "open", "deck_inside": q}, 3.2) for q in ("empty", "grain", "ore")] + [
    ("gas_carrier", {"length": n, "deck_kind": q}, 3.2) for n in (95, 180, 290) for q in ("trunk", "balls")]
# what stands on a ship of this design whatever her size: a piece that finds no room is left out by ``new`` without a word
ALWAYS = {"inland_ship": (), "container_ship": ("cargo_foredeck", "cargo_house", "cargo_funnel", "lash_deck", "cargo_winches", "cargo_boat"), "container_ship_large": ("cargo_foredeck", "breakwater", "cargo_house", "cargo_funnel", "lash_deck", "stowed", "cargo_winches"),
          "general_cargo": ("cargo_foredeck", "cargo_house", "cargo_funnel", "cargo_hatches", "cargo_winches"), "tanker": ("cargo_foredeck", "cargo_house", "cargo_funnel", "ship_tanks", "hose_crane", "cargo_winches", "cargo_boat"),
          "bulk_carrier": ("cargo_foredeck", "cargo_house", "cargo_funnel", "cargo_hatches", "cargo_winches", "cargo_boat"), "gas_carrier": ("cargo_foredeck", "cargo_house", "cargo_funnel", "ship_gas", "hose_crane", "cargo_winches", "cargo_boat")}
NAMES = [f"{d}{''.join(f'-{v}' for v in c.values())}" for d, c, _q in SHIPS]
each = pytest.mark.parametrize("design, choices, quay", SHIPS, ids=NAMES)


def ship(design, choices, level="near"):
    return _ship(design, json.dumps(choices), level)


@functools.lru_cache(4)
def _ship(design, choices, level):
    choices = json.loads(choices)
    L = F.FRAME.layout(B.new(B.design(design).kind, design=design, **choices))
    with kit.at_level(level):
        return L, F.joined(L, level)


@each
def test_nothing_stands_where_something_else_stands(design, choices, quay):
    L, m = ship(design, choices)
    assert not L.clashes, L.clashes
    here = {p.module.id for p in L.puts}
    assert len(L.puts) >= 5 and not set(ALWAYS[design]) - here, (set(ALWAYS[design]) - here, [p.label for p in L.puts])
    assert sum(len(p.T) for p in m.parts) < 80_000
    for p in m.parts:
        assert np.isfinite(p.V).all(), p.name


@each
def test_her_ropes_go_through_their_openings(design, choices, quay):
    L, m = ship(design, choices)
    h = L.hull_put
    X = [L.form.stern - 12 + 16 * i for i in range(int(L.length / 16) + 4)]
    got = MO.ropes(L.form, h.module.fairleads(h.v), m, (L.beam / 2 + 3.0, quay), X, 1)
    assert len(got) >= 3, "too few ropes"
    ends = [r.lead.at[0] for r in got]
    assert max(ends) > .2 * L.length and min(ends) < -.15 * L.length
    tri = np.concatenate([p.V[p.T] for p in m.parts])
    lo, hi = tri.min(1), tri.max(1)
    for r in got:
        o, d, n = (np.array(q, float) for q in (r.lead.at, r.lead.along, r.lead.out))
        assert np.linalg.norm(r.path - o, axis=1).min() < 1e-6, "not through the middle of its opening"
        Q = MO._along(r.path, .1)
        w = Q - o
        inside = (np.abs(w @ n) < .45) & (np.abs(w @ d) < max(r.lead.free, r.lead.wide / 2) + .25)
        fast = np.hypot(Q[:, 0] - r.post[0], Q[:, 1] - r.post[1]) < r.post[4] + MO.R + .30
        Q = Q[~inside & ~fast]
        near = ((lo < Q.max(0) + .3) & (hi > Q.min(0) - .3)).all(1)
        if len(Q) and near.any():
            assert _apart(Q, tri[near]) > MO.R - .005, f"a rope at x {o[0]:.1f} touches her"


@each
def test_her_cranes_turn(design, choices, quay):
    _L, m = ship(design, choices)
    m = dataclasses.replace(m, parts=[p for p in m.parts if not (p.name == "CRANE WIRE" and p.node.startswith("crane_slew"))])     # (what holds the boom is drawn for the lift that was chosen: next test)
    for root in [n for n, q in m.moves.items() if n.startswith("crane_slew")]:
        turn, boom = m.moves[root], [q for q in m.moves.values() if q.on == root][0]
        got = {}
        for lift in (45, 30, 60, 15, 70, 0, -15, -30, -45, -60, 75):         # one of these lifts lets it turn the whole way round
            if boom.lo <= lift <= boom.hi:
                got[lift] = touched(m, root, lift, np.linspace(turn.lo, turn.hi, 19))
                if not got[lift]:
                    break
        assert got and min(len(q) for q in got.values()) == 0, {k: list(q)[:3] for k, q in got.items()}


@pytest.mark.parametrize("design, length, turned", [("bulk_carrier", 200, 90), ("bulk_carrier", 171, -90), ("general_cargo", 145, 60), ("general_cargo", 118, 60)])
def test_a_crane_at_work_is_drawn_lifted_and_turned(design, length, turned):
    """Its ropes from its head to the boom's end, whatever was chosen."""
    first = B.new(B.design(design).kind, design=design, length=length)
    n = len([p for p in F.FRAME.layout(first).puts if p.module.id == "cargo_crane"])
    stand = {"stand": "port", "lift": 80} if design == "general_cargo" else {}
    L, m = ship(design, {"length": length, "cranes": [["cargo_crane", {**stand, "lifted": 48, "turned": turned, "hang": 9}]] * n})
    assert n >= 2 and not L.clashes and len([p for p in L.puts if p.module.id == "cargo_crane"]) == n
    for root in [q for q in m.moves if q.startswith("crane_slew")]:
        got = touched(m, root, 0, (0,))
        assert not got, got
        tip = np.concatenate([p.V for p in m.parts if p.name == "CRANE BOOM" and p.node == root.replace("slew", "boom")])
        rope = np.concatenate([p.V for p in m.parts if p.name == "CRANE WIRE" and p.node == root])
        assert np.linalg.norm(tip[:, None, ::1][tip[:, 2] > tip[:, 2].max() - 1.5] - rope[None], axis=2).min() < .8


@pytest.mark.parametrize("length", (38.5, 67, 85, 110, 111, 135))
def test_an_inland_ships_lamps_follow_the_rhine_rules(length):
    """Rheinschifffahrtspolizeiverordnung 3.08: the fore masthead lamp 5 m over the water (4 m up to 40 m), the side lamps level, 1 m lower and aft; a second masthead lamp over 110 m, higher than the first."""
    lay = F.FRAME.layout(B.new("cargo", design="inland_ship", length=float(length)))
    with kit.at_level("near"):
        L = {p.name: p.at for p in F.joined(lay, "near").lamps}
    fore, left, right = L["masthead.fore"], L["side.L"], L["side.R"]
    assert fore[0] > 0 and fore[2] >= (4 if length <= 40 else 5)
    assert left[2] == right[2] <= fore[2] - 1 and left[0] == right[0] < 0
    assert L["stern"][0] < -.4 * length
    assert ("masthead.aft" in L) == (length > 110) and "masthead" not in L
    assert length <= 110 or L["masthead.aft"][2] > fore[2]


@pytest.mark.parametrize("design,length", sorted({(d, c["length"]) for d, c, _q in SHIPS if d != "inland_ship" and "length" in c}))
def test_her_name_stands_on_both_bows_and_her_stern(design, length):
    """A name that finds no plating is left out without a word."""
    lay, m = ship(design, {"length": length}, "close")
    P = np.concatenate([np.asarray(p.V) for p in m.parts if p.name == "NAME"])
    assert all((P[:, 0] > .3 * length)[s * P[:, 1] > .1].any() for s in (1, -1))
    assert (P[:, 0] < -.49 * length).any()
