"""Task 0903b: the parts of the two truck cabs – what the brief asks for is there, every choice of a part keeps its place, and what is hung on finds the bumper. (Place, limits and lamps of
every part as it comes: ``test_slots.py``.)"""
from __future__ import annotations

import re

import pytest

bpy = pytest.importorskip("bpy")

import numpy as np                                                   # noqa: E402

from fresing_render.core import vehicles as V                         # noqa: E402
from fresing_render.core.vehicles import kit, modular, slots as SL, truck_frame as TF   # noqa: E402

CABS = ("long_round", "site")


def new(i, **kw):
    sp = V.new("truck", design="truck_" + i)
    for k, v in kw.items():
        sp = V.change(sp, **{k: v})
    return sp


def ids(i, slot, **kw):
    f = V.field_of(new(i, **kw), slot)
    return set(f.ids()) if f else set()


def fit(sp, slot):
    a = TF.FRAME.layout(sp)
    return a, a.parts.fits[slot]


def drawn(f, level="near"):
    with kit.at_level(level):
        return modular.model_of(modular.Piece(f.part, f.v, (0.0, 0.0, 0.0), kind="part"), level, False, TF.BUDGET)


# ------------------------------------------------------------------------------------------------ what there is
def test_what_the_brief_asks_for_is_there():
    assert {"smooth", "deep_lip", "rough_road", "closed_front"} <= ids("long_round", "bumper") and {"steel_site", "steel_short", "tow_beam", "plough_plate", "front_step"} <= ids("site", "bumper")
    assert {"body", "half", "grey"} <= ids("long_round", "bumper_colour", bumper="smooth")
    for i in CABS:
        assert {"halogen", "xenon", "led_strip", "led_matrix"} <= ids(i, "headlamps")
        assert ids(i, "headlamps_surround", headlamps="xenon") == {"clear", "smoked"} and {"none", "bars", "mesh"} == ids(i, "headlamps_guard", headlamps="xenon")
        assert {"fog_round", "fog_square", "fog_row", "fog_corner", "fog_blank"} <= ids(i, "foglamps")
        assert len(ids(i, "grille") - {"standard", "none", "grille_closed", "grille_winter"}) >= 4 and {"grille_closed", "grille_winter"} <= ids(i, "grille")
        assert len(ids(i, "intake") - {"standard", "none", "low_closed", "low_winter"}) >= 3 and {"low_closed", "low_winter"} <= ids(i, "intake")
        assert ids(i, "grille_colour", grille="grille_comb") == {"black", "chrome", "body"}
        assert {"hatch_smooth", "hatch_folded", "hatch_shut"} <= ids(i, "hatch")
        assert {"mirror_two", "mirror_one", "mirror_long", "mirror_camera"} <= ids(i, "mirrors") and ids(i, "mirrors_caps", mirrors="mirror_one") == {"black", "body", "chrome"}
        assert {"none", "visor_flat", "visor_deep", "visor_tinted", "visor_lamps"} <= ids(i, "visor")
        assert {"step_plastic", "step_alu", "step_chequer"} <= ids(i, "steps") and "yes" in ids(i, "steps_lit", steps="step_alu")
        assert {"arch_narrow", "arch_wide", "arch_bolted"} <= ids(i, "arches") and "body" in ids(i, "arches_colour", arches="arch_wide")
        assert {"side_short", "roof_adjustable"} <= ids(i, "deflectors")
    assert {"side_long", "none"} <= ids("long_round", "deflectors")


def test_no_part_knows_a_cab_by_name_and_no_plain_one_is_offered():
    for p in TF.modules("part"):
        assert not {"long_round", "site", "town", "long_square", "electric", "old_bonnet"} & {*p.forms, *p.fits} - {"site"} and not p.id.startswith("plain_"), p.id
        assert re.match(r"^[A-Z]", p.label), p.id


def test_one_shelf_for_every_cab():
    """These parts were drawn for a cab of today: the town cab takes them too, a square or an old one has its own; and what was drawn for the other cabs fits these two."""
    assert {"grille_blades", "low_comb", "led_matrix", "mirror_two"} <= ids("town", "grille") | ids("town", "intake") | ids("town", "headlamps") | ids("town", "mirrors")
    for i in ("long_square", "old_bonnet", "electric"):
        assert not {"grille_blades", "led_matrix", "mirror_two", "visor_deep"} & (ids(i, "grille") | ids(i, "headlamps") | ids(i, "mirrors") | ids(i, "visor"))
    assert {"upright_bars", "frame_mirrors", "lamp_visor", "twin_rounds"} <= ids("site", "grille") | ids("site", "mirrors") | ids("site", "visor") | ids("site", "headlamps")
    for i, slot, part in (("long_round", "headlamps", "twin_rounds"), ("town", "foglamps", "fog_round")):
        assert re.match(r"^[A-Z].* m wide, its place is ", V.why_not(new(i), slot, part))
    assert "short_visor" not in ids("long_round", "visor")                                         # (too wide for it at every size)
    every = [p.id for p in TF.modules("part")]
    assert len(every) == len(set(every))


# ------------------------------------------------------------------------------------------------ every choice of a part
@pytest.mark.parametrize("i,slot,part,choice", [(i, s, p, c) for i in CABS for s, p, c in (
    ("headlamps", "halogen", {"headlamps_guard": "mesh"}), ("headlamps", "led_matrix", {"headlamps_guard": "bars", "headlamps_surround": "clear"}), ("headlamps", "led_strip", {"headlamps_guard": "mesh"}),
    ("grille", "grille_blades", {"grille_colour": "chrome"}), ("intake", "low_blades", {"intake_colour": "chrome"}), ("grille", "grille_upright", {"grille_colour": "chrome"}),
    ("steps", "step_chequer", {"steps_lit": "yes"}), ("foglamps", "fog_square", {"foglamps_rim": "chrome"}))])
def test_a_parts_own_choices_keep_its_place(i, slot, part, choice):
    a, f = fit(new(i, **{slot: part, **choice}), slot)
    assert f.part.id == part and SL.check_part(f.part, f.slot, f.v, TF.BUDGET, a.cab.seam(a.cab_values())) == []


@pytest.mark.parametrize("i,size", [("long_round", "sleeper"), ("long_round", "extra_high"), ("site", "sleeper"), ("site", "short_day")])
def test_what_follows_the_cabs_size_fits_every_size(i, size):
    for slot in ("deflectors", "visor", "mirrors"):
        for part in sorted(ids(i, slot, cab=size) - {"standard", "none"}):
            sp = new(i, cab=size)
            if V.why_not(sp, slot, part):
                assert part == "roof_adjustable" and size == "extra_high"
                continue
            a, f = fit(V.change(sp, **{slot: part}), slot)
            assert SL.check_part(f.part, f.slot, f.v, TF.BUDGET, a.cab.seam(a.cab_values())) == [], (part, size)


def test_the_roof_deflector_is_refused_where_the_roof_is_high():
    why = V.why_not(new("long_round", cab="extra_high"), "deflectors", "roof_adjustable")
    assert why.startswith("Adjustable, on the roof: ") and "wide" in why
    assert V.why_not(new("long_round", cab="sleeper"), "deflectors", "roof_adjustable") == ""


# ------------------------------------------------------------------------------------------------ lamps
@pytest.mark.parametrize("i", CABS)
def test_lit_steps_visor_lamps_and_closed_fronts(i):
    lamps = lambda sp: [q.kind for q in modular.joined(TF.FRAME.layout(sp).pieces(), [], "light", False, TF.BUDGET).lamps]          # noqa: E731
    plain, lit = lamps(new(i, steps="step_alu")), lamps(new(i, steps="step_alu", steps_lit="yes"))
    assert lit.count("cab") == plain.count("cab") + 2
    assert lamps(new(i, visor="visor_lamps")).count("main") == plain.count("main") + 4
    assert lamps(new(i, foglamps="fog_blank")).count("front_fog") == 0 and lamps(new(i, foglamps="fog_corner")).count("front_fog") == 4
    shut = new(i, hatch="hatch_shut")
    assert V.why_not(shut, "grille", "grille_comb").startswith("Honeycomb: ") and not TF.FRAME.layout(shut).parts.fits["grille"].part


# ------------------------------------------------------------------------------------------------ what is hung on
@pytest.mark.parametrize("i", CABS)
def test_a_bull_bar_stands_clear_of_every_bumper(i):
    """It finds the bumper's own mount: its bars lie before the bumper, its feet reach it; the plate for the plough leaves no room and says so."""
    from mathutils.bvhtree import BVHTree
    seen = 0
    for part in sorted(ids(i, "bumper") - {"standard"}):
        sp = new(i, bumper=part)
        why = V.why_not(sp, "front", ["bull_bar"])
        if part == "plough_plate":
            assert why and re.match(r"^[A-Z].*[^.]$", why), why
            continue
        assert why == "", (part, why)
        a = TF.FRAME.layout(V.change(sp, front=["bull_bar"]))
        P, B = [], []
        for p in a.pieces():
            if p.kind == "part" and p.module.id == part:
                P += [(q.V * [*p.turn, 1] + p.at, q.T) for q in modular.model_of(p, "near", False, TF.BUDGET).parts]
            elif p.module.id == "bull_bar":
                B += [q.V * [*p.turn, 1] + p.at for q in modular.model_of(p, "near", False, TF.BUDGET).parts if q.name == "BULL BAR"]
        n = np.cumsum([0] + [len(v) for v, _t in P])
        tree = BVHTree.FromPolygons(np.concatenate([v for v, _t in P]).tolist(), np.concatenate([t + k for (_v, t), k in zip(P, n)]).tolist())
        bars = np.concatenate(B)
        bars = bars[np.abs(bars[:, 1]) < .80]
        hit = [tree.ray_cast(q, (-1, 0, 0))[0] for q in bars[::9].tolist()]
        ahead = [q[0] - h[0] for q, h in zip(bars[::9].tolist(), hit) if h is not None]
        inside = [q for q in bars[::9].tolist() if tree.ray_cast(q, (1, 0, 0))[0] is not None]
        assert ahead and not inside, (part, len(inside), min(ahead, default=None))
        seen += 1
    assert seen >= 4
