"""The cargo ships (task 0890d): every one in her sizes, empty and at work: nothing in the same place twice, her ropes through the middle of their openings and clear of her, her cranes able to
leave their place and turn, her cargo standing on something."""
import functools
import json

import bpy  # noqa: F401  (mathutils)
import numpy as np
import pytest

from fresing_render.core import boats as B
from fresing_render.core.boats import ship_frame as F
from fresing_render.core.vehicles import kit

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


def some(which):
    """``each`` for the ships that a check says something new about: building one takes seconds."""
    return pytest.mark.parametrize("design, choices, quay", [q for q in SHIPS if which(q[0], q[1])], ids=[n for n, q in zip(NAMES, SHIPS) if which(q[0], q[1])])


def has_cranes(design, choices):
    if design == "inland_ship":
        return choices.get("length", 110) >= 85                            # (the one that lifts the car off her roof)
    return design in ("tanker", "gas_carrier") or design == "general_cargo" and choices["length"] >= 118 or design == "bulk_carrier" and choices["length"] in (171, 200)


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
    assert has_cranes(design, choices) == any(n.startswith("crane_slew") for n in m.moves), "the crane test goes past her"
    for p in m.parts:
        assert np.isfinite(p.V).all(), p.name
    low = min(p.V[:, 2].min() for p in m.parts if p.name.startswith("HULL"))
    assert min(p.V[:, 2].min() for p in m.parts) > low - .05, "something goes through her bottom"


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


def test_every_figure_is_whole():
    """A cutting box once took half the stem off the 1."""
    from fresing_render.core.boats.ship_parts import heavy_hull as H
    for c in "0123456789":
        shape, _w = H.lettering(c, 1.0)
        z = [shape ^ H._box2(-2, q, 2, q + .02) for q in np.linspace(.05, .9, 12)]
        assert min(q.area() / .02 for q in z) > .15, c                    # a full stroke at every height
    assert min(H.bulb_sign().area(), H.thruster_sign().area()) > .1            # (points the wrong way round are nothing at all)


@pytest.mark.parametrize("wide", (.8, 1.4, 3.0))
def test_a_narrow_house_has_walls_too(wide):
    """The rooms behind the panes stand 1.2 m back: in a narrow house there was nothing left, and a gas ship could not be made at all."""
    from fresing_render.core.boats import steel_house as S
    with kit.at_level("near"):
        W = S.Walls([(0, 0), (7, 0), (7, wide), (0, wide)], 0, 3)
        W.window(0, 3.5, 1.5, .6, .6)
        room = next(p for p in W.parts() if p.name == "ROOM")
    assert room.V[:, 1].min() > 0 and room.V[:, 1].max() < wide and np.ptp(room.V[:, 0]) > 4
