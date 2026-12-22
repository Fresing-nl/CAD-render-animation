"""Task 0621a: the workshop maker's looks – which look a face gets (``core/workshop_looks.py``), the workshop's weather
setting and the flashings of sheet cladding (``core/workshop.py``). Pure Python, no Blender.

Written from the prep's design (tasks/0621_prep/DESIGN.md §3) and the owner's answers (11 Dec 2026): every surface
kind of 0618's core has a look, a choice that does not read falls back to the standard with a note (never an error),
faces without a choice of their own follow their wall / roof / opening, one material per key; the standard new
workshop = sandwich RAL 9002 on a concrete plinth, trapezoid roof RAL 7016, concrete floor, silver roller doors (Q1);
weather New · Used · Old, standard Used (Q2); any RAL colour (Q3).

    ~/venv/bin/python -m pytest -q tests/test_workshop_looks.py
"""

from __future__ import annotations

import math

import pytest

from fresing_render.core import ral
from fresing_render.core import workshop as W
from fresing_render.core import workshop_looks as WL


def rgb(code):
    return tuple(ral.parse_colour(code)[1])


# ------------------------------------------------------------------------------------------------- the look table

def test_every_surface_kind_has_a_look():
    for kind in W.KIND_IDS:
        r = WL.resolve(kind, "")
        assert r.look.recipe and r.recipe, kind
        assert r.key and not r.note, kind


def test_every_look_names_a_field_and_its_numbers_are_metres():
    fields = set(WL.DEFAULTS) | {"marking"}
    for lk in WL.LOOKS:
        assert lk.fits and set(lk.fits) <= fields, lk.id
        assert all(0 < v < 10 for v in lk.numbers.values() if isinstance(v, float)), lk.id
        assert lk.tip.endswith("."), lk.id
    assert len({lk.id for lk in WL.LOOKS} | set(WL.FIXED)) == len(WL.LOOKS) + len(WL.FIXED)    # ids are unique


def test_the_owners_standard_workshop():
    """Q1: grey-white sandwich panels RAL 9002 on a concrete plinth, anthracite trapezoid roof RAL 7016, concrete
    floor, silver roller doors."""
    hall = dict(eaves=9.0)
    wall = WL.resolve("wall_out", "", **hall)
    assert wall.look.id == "sandwich" and wall.colour == rgb("RAL 9002")
    assert WL.resolve("plinth", "", **hall).look.id == "concrete_plinth"
    roof = WL.resolve("roof_out", "", roof="pitched", **hall)
    assert roof.look.id == "trapezoid" and roof.colour == rgb("RAL 7016")
    assert WL.resolve("floor", "", **hall).look.id == "concrete"
    roller = WL.resolve("leaf", "", opening="roller", **hall)
    assert roller.look.id == "roller_slats" and roller.colour == rgb("RAL 9006")


def test_weather_words_and_amounts():
    assert W.WEATHERS == ("new", "used", "old") and tuple(WL.AGE) == W.WEATHERS
    assert WL.AGE["new"] < WL.AGE["used"] < WL.AGE["old"] == 1.0
    assert W.Workshop().weather == "used"


@pytest.mark.parametrize("field", ["wall", "lining", "roof", "floor", "leaf", "glass"])
def test_the_standard_comes_first_in_a_drop_down(field):
    ch = WL.choices(field)
    assert ch, field
    std = WL.parse(WL.default_choice(field))[0]
    if std:
        assert ch[0][0] == std


def test_a_choice_with_a_colour():
    r = WL.resolve("wall_out", "trapezoid RAL 7016")
    assert r.look.id == "trapezoid" and r.key.startswith("trapezoid:") and not r.note
    assert WL.resolve("wall_out", "trapezoid  RAL 7016").key == r.key           # spaces do not matter
    assert WL.resolve("wall_out", "trapezoid #FF0000").colour == (1.0, 0.0, 0.0)
    assert WL.resolve("wall_out", "brick yellow").colour == WL.BRICK_TONES["yellow"]
    assert WL.resolve("wall_out", "sandwich RAL 5010").key != WL.resolve("wall_out", "sandwich RAL 9002").key


@pytest.mark.parametrize("choice, words", [("nonsense", "not known"), ("bitumen", "no wall look"),
                                          ("trapezoid RAL 99999", "does not read")])
def test_a_choice_that_does_not_read_falls_back_with_a_note(choice, words):
    r = WL.resolve("wall_out", choice)
    assert words in r.note
    assert r.look.id in ("sandwich", "trapezoid")


def test_a_kind_that_is_not_known_is_refused():
    with pytest.raises(KeyError):
        WL.resolve("chimney", "")


def test_faces_follow_their_wall():
    clad = "trapezoid RAL 7016"
    assert WL.resolve("reveal", clad).look.id == "flashing"
    assert WL.resolve("reveal", clad).colour == WL.resolve("wall_out", clad).colour
    assert WL.resolve("plinth", clad).look.id == "concrete_plinth"
    assert WL.resolve("reveal", "brick red").look.id == "brick"
    assert WL.resolve("plinth", "brick red").look.id == "brick"
    assert WL.resolve("dado", "liner").look.id == "concrete_plinth"
    assert WL.resolve("dado", "block").look.id == "block"
    # a wall's coping and corner flashings: the cladding's colour, anthracite on brick
    assert WL.resolve("trim", clad, field_name="wall").colour == rgb("RAL 7016")
    assert WL.resolve("trim", "sandwich RAL 5010", field_name="wall").colour == rgb("RAL 5010")
    assert WL.resolve("trim", "brick red", field_name="wall").look.id == "flashing"


def test_faces_follow_their_roof():
    assert WL.resolve("roof_in", "trapezoid").look.id == "roof_liner"
    assert WL.resolve("roof_in", "bitumen").look.id == "deck_liner"
    assert WL.resolve("roof_light", "trapezoid").look.recipe == "rooflight"
    assert WL.resolve("gutter", "trapezoid RAL 7016").colour == WL.resolve("roof_out", "trapezoid RAL 7016").colour
    assert WL.resolve("gutter", "trapezoid RAL 7016").recipe == "gutter"


def test_a_sheet_on_a_roof_has_its_own_recipe_and_material():
    """One owner per family file: the roofs piece draws trapezoid / corrugated sheet on a roof (moss, streaks down the
    slope) apart from the same sheet on a wall – a material of its own, the look id kept."""
    wall, roof = WL.resolve("wall_out", "trapezoid RAL 7016"), WL.resolve("roof_out", "trapezoid RAL 7016")
    assert wall.look.id == roof.look.id == "trapezoid"
    assert (wall.recipe, roof.recipe) == ("trapezoid", "roof_trapezoid") and wall.key != roof.key
    assert WL.resolve("roof_out", "corrugated").recipe == "roof_corrugated"
    assert WL.resolve("roof_out", "bitumen").recipe == "bitumen"
    assert WL.resolve("roof_out", "roof_sandwich").recipe == "roof_trapezoid"


def test_standards_by_size_and_roof():
    assert WL.resolve("wall_out", "", eaves=2.5).look.id == "trapezoid"         # a shed
    assert WL.resolve("wall_out", "", eaves=9.0).look.id == "sandwich"          # a hall
    assert WL.resolve("roof_out", "", roof="flat").look.id == "bitumen"
    assert WL.resolve("leaf", "", opening="roller").look.id == "roller_slats"
    assert WL.resolve("leaf", "", opening="sectional").look.id == "sectional_panels"
    assert WL.resolve("leaf", "", opening="door").look.id == "door_steel"


def test_the_sheet_lists_agree():
    """The core decides on flashings by its own list of sheet looks (it does not import the looks)."""
    assert set(W.SHEET_LOOKS) == set(WL.SHEET_RECIPES)
    assert all(WL.LOOK[i].recipe == i for i in W.SHEET_LOOKS)
    assert W._sheet("") and W._sheet("trapezoid RAL 7016") and W._sheet("sandwich")
    assert not W._sheet("brick red") and not W._sheet("concrete_panel") and not W._sheet("blue panel")


# --------------------------------------------------------------------------------------- the looks of a workshop

def test_the_example_workshop_needs_few_materials():
    ws = W.example()
    parts = W.parts(ws, "full")
    res = WL.materials_of(parts, ws)
    keys = {r.key for r in res.values()}
    assert 15 <= len(keys) <= 32
    for name, part in parts.items():
        for k, m in zip(part.K, part.M):
            assert (name, k, m) in res
    # the two rooms' floors are their own choices; the hall's roof is sheet, the shop's flat roof bitumen
    # (task 0630b: the aprons outside are floors of their own, concrete slabs outdoors)
    assert {r.look.id for (name, k, m), r in res.items() if k == "floor" and not name.startswith("apron")} == {
        "concrete", "epoxy"}
    assert {r.look.id for (name, k, m), r in res.items() if name.startswith("apron")} <= {"yard_concrete"}
    roofs = {name: r.look.id for (name, k, m), r in res.items() if k == "roof_out"}
    assert roofs == {"roof hall": "trapezoid", "roof shop": "bitumen"}


def test_a_brick_wall_has_a_brick_plinth():
    """0618 puts no choice on plinth faces: the context looks the wall up (found by the prep's pictures)."""
    ws = W.example()
    for w in ws.walls:
        w.material = "brick red"
    res = WL.materials_of(W.parts(ws, "full"), ws)
    plinths = {r.look.id for (name, k, m), r in res.items() if k == "plinth"}
    assert plinths == {"brick"}


def test_the_faces_of_a_workshop_follow_their_place():
    ws = W.example()
    ws.room("hall").roof_material = "corrugated RAL 3009"
    ws.wall("wAB").material = "trapezoid RAL 5010"
    ctx = WL.Context(ws)
    # a gutter and a ridge cap in their roof's colour
    assert ctx.face("trim hall", "gutter", "").colour == rgb("RAL 3009")
    assert ctx.face("trim hall", "trim", "").colour == rgb("RAL 3009")
    # the plinth, the corner flashings and the drip of a wall follow its choice
    assert ctx.face("wall wAB", "plinth", "").look.id == "concrete_plinth"
    assert ctx.face("flashings wAB", "trim", "trapezoid RAL 5010").colour == rgb("RAL 5010")
    # a leaf by its opening's kind
    kinds = {o.id: o.kind for o in ws.openings}
    for oid, kind in kinds.items():
        if kind in WL.LEAF_FOR and WL.LEAF_FOR[kind]:
            assert ctx.face(f"opening {oid} leaf", "leaf", "").look.id == WL.LEAF_FOR[kind], oid


def test_a_low_lean_to_is_a_shed_beside_a_hall():
    """The standards go by the eaves of the room a wall bounds: a lean-to of 2.6 m gets the shed's sheet and blocks
    inside, the hall beside it its sandwich panels."""
    ws = W.rectangle(20.0, 12.0, eaves=8.0)
    shed = W.rectangle(6.0, 4.0, eaves=2.6, roof="flat")
    ctx_hall, ctx_shed = WL.Context(ws), WL.Context(shed)
    assert ctx_hall.face("wall wAB", "wall_out", "").look.id == "sandwich"
    assert ctx_shed.face("wall wAB", "wall_out", "").look.id == "trapezoid"
    assert ctx_shed.face("wall wAB", "wall_in", "").look.id == "block"
    assert ctx_shed.face("roof r1", "roof_out", "").look.id == "bitumen"


# ------------------------------------------------------------------------------------------- the weather setting

def test_the_weather_is_saved_and_read_back():
    ws = W.example()
    assert ws.weather == "used" and W.to_data(ws)["weather"] == "used"
    ws.weather = "old"
    back = W.from_data(W.to_data(ws))
    assert back.weather == "old" and "weather" not in back.more
    old = W.to_data(W.example())
    del old["weather"]                                                  # a workshop saved before 0621a
    assert W.from_data(old).weather == "used"
    with pytest.raises(W.WorkshopError, match="weather is one of new, used, old"):
        W.from_data(dict(old, weather="muddy"))


# ------------------------------------------------------------------------------------- flashings of sheet walls

def _flashing_rects(part):
    """The plates of a flashings part as (x0, y0, z0, x1, y1, z1), one per prism (6 faces each)."""
    out = []
    for i in range(0, len(part.N), 6):
        vs = part.V[sum(part.N[:i]):sum(part.N[:i + 6])]
        xs, ys, zs = zip(*vs)
        out.append((min(xs), min(ys), min(zs), max(xs), max(ys), max(zs)))
    return out


def test_a_sheet_clad_box_has_an_l_at_every_outer_corner_and_a_drip():
    ws = W.rectangle(20.0, 12.0, eaves=8.0, doors=False)
    parts = W.parts(ws, "full")
    names = sorted(n for n in parts if n.startswith("flashings "))
    assert names == ["flashings wAB", "flashings wBC", "flashings wCD", "flashings wDA"]
    assert "flashings wAB" not in W.parts(ws, "simple")
    leg, th = W.FLASHING
    out, dh = W.DRIP
    t = ws.wall("wAB").thickness
    for n in names:
        assert set(parts[n].K) == {"trim"} and set(parts[n].M) == {""}
    plates = _flashing_rects(parts["flashings wAB"])
    tall = [p for p in plates if p[5] - p[2] > 1.0]
    drips = [p for p in plates if p[5] - p[2] < 0.1]
    assert len(tall) == 2 and len(drips) == 1                  # an L leg at A and at B, one drip along the plinth
    a = min(tall, key=lambda p: p[0])
    # the leg at A: from the corner (over the other wall's leg) 0.15 m along, on the outside face, standing 6 mm out
    assert a[0] == pytest.approx(-t / 2 - th) and a[3] == pytest.approx(-t / 2 + leg)
    assert a[1] == pytest.approx(-t / 2 - th) and a[4] == pytest.approx(-t / 2)
    pl = W.sizes(8.0).plinth
    assert a[2] == pytest.approx(pl) and a[5] == pytest.approx(8.0)
    d = drips[0]                                                # past both outer corners, standing 30 mm out
    assert d[0] == pytest.approx(-t / 2 - out) and d[3] == pytest.approx(20.0 + t / 2 + out)
    assert d[1] == pytest.approx(-t / 2 - out) and d[5] == pytest.approx(pl + 0.005)


def test_no_flashings_on_brick_or_inside():
    ws = W.example()
    ws.wall("wAB").material = "brick red"
    parts = W.parts(ws, "full")
    assert "flashings wAB" not in parts and "flashings wBC" in parts
    assert "flashings wBE" not in parts                          # the wall between the hall and the shop: inside


def test_the_drip_is_broken_by_doors_down_to_the_floor():
    ws = W.rectangle(20.0, 12.0, eaves=8.0, doors=False)
    ws.add_opening("wAB", 8.0, "roller", width=4.0, height=4.0)
    ws.add_opening("wAB", 15.0, "window", width=2.0, height=1.0, sill=1.5)
    plates = _flashing_rects(W.parts(ws, "full")["flashings wAB"])
    drips = sorted((p for p in plates if p[5] - p[2] < 0.1), key=lambda p: p[0])
    assert len(drips) == 2                                       # broken by the roller door, not by the window
    assert drips[0][3] == pytest.approx(6.0) and drips[1][0] == pytest.approx(10.0)


def test_an_inner_corner_has_no_l():
    """An L-shaped building: the re-entrant corner's walls stop short of each other – no corner flashing there."""
    ws = W.Workshop()
    pts = {"A": (0, 0), "B": (20, 0), "C": (20, 10), "D": (10, 10), "E": (10, 20), "F": (0, 20)}
    for k, p in pts.items():
        ws.add_node(*p, nid=k)
    for a, b in ("AB", "BC", "CD", "DE", "EF", "FA"):
        ws.add_wall(a, b, 0.3)
    for r in ws.rooms:
        r.eaves = 7.0
    parts = W.parts(ws, "full")
    tall = {n: [p for p in _flashing_rects(parts[n]) if p[5] - p[2] > 1.0]
            for n in parts if n.startswith("flashings ")}
    assert sum(len(v) for v in tall.values()) == 2 * 5               # five outer corners, a leg on each wall
    near_d = [p for v in tall.values() for p in v if math.hypot((p[0] + p[3]) / 2 - 10, (p[1] + p[4]) / 2 - 10) < 1.0]
    assert near_d == []


def test_changes_name_the_flashings_with_their_wall():
    ws = W.example()
    assert {"wall wAB", "flashings wAB"} <= W.changes(ws, wall="wAB")
    assert "flashings wAB" in W.changes(ws, opening="o2")
    assert {"flashings wAB", "flashings wFA"} <= W.changes(ws, node="A")
