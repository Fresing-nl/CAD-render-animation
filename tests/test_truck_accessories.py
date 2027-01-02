"""1017f. Look at the actual meshes, including mounts, on both hands of the cab."""
import numpy as np
import pytest

pytest.importorskip("bpy")

from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import modular, truck_frame as F


def sizes():
    for cab in F.modules("cab"):
        sp = V.new("truck", design="truck_" + cab.id)
        for size in V.field_of(sp, "cab").ids():
            yield V.change(sp, cab=size)


def drawing(piece):
    return modular.placed(modular.model_of(piece, "close", True, F.BUDGET), piece)


def test_lamp_rail_clears_the_opening():
    for sp in sizes():
        lay = F.FRAME.layout(V.change(sp, roof=["light_bar"]))
        x, length, width = lay.room.blocks[0].vent
        bar = next(p for p in lay.pieces() if p.module.id == "light_bar")
        model = drawing(bar)
        for part in model.parts:
            lo, hi = part.V.min(0), part.V.max(0)
            assert lo[0] > x + length/2 + .03 or lo[1] > width/2 + .03 or hi[1] < -width/2 - .03, (sp["design"], sp["cab"], part.name)
        assert {"ROOF SEAL", "SHOE BOLT", "CABLE GLAND", "LAMP LEAD"} <= {p.name for p in model.parts}


def test_new_choices_have_a_working_drawing():
    from fresing_render.core.vehicles.extras.accessories import MODULES
    from fresing_render.core import lamps
    assert len(MODULES) == 11
    sp = V.new("truck", design="truck_site")
    for item in MODULES:
        trial = V.change(sp, **{item.where: [item.id]})
        draw = drawing(next(p for p in F.FRAME.layout(trial).pieces() if p.module.id == item.id))
        assert not lamps.check(draw.lamps)
        assert draw.parts and all(np.isfinite(p.V).all() for p in draw.parts)
        assert {l.name for l in draw.lamps} == {p.lamp.split(":")[0] for p in draw.parts if p.lamp}
    guarded = V.change(sp, mirrors="mirror_guard")
    assert guarded["mirrors"] == "mirror_guard" and not V.problems(guarded)


def test_sets_are_one_page_edit_on_all_19_cabs():
    from fresing_render.core.vehicles import accessory_sets as a, page
    assert len(a.SETS) == 8
    trucks = list(sizes())
    assert len(trucks) == 19
    for sp in trucks:
        for key in a.SETS:
            p = page.Page(sp)
            assert p.accessories(key), (key, sp["design"], sp["cab"], p.said)
            assert not V.problems(p.sp)
            assert p.sp["cab"] == sp["cab"]
            assert p.back() and p.sp == sp and not p.back()


def test_page_keeps_locks_and_each_light_can_be_taken_off():
    from fresing_render.core.vehicles import page
    p = page.Page(V.new("truck", design="truck_site"))
    p.lock("mirrors")
    assert p.accessories("night")
    assert p.sp["mirrors"] == "standard"
    assert p.sp["roof"] == ["led_rail"] and p.sp["front"] == ["low_spots", "pin_lights"]
    assert p.take("front", 0) and [V.entry(e)[0] for e in p.sp["front"]] == ["pin_lights"]
    assert p.add("front", "low_spots") and [V.entry(e)[0] for e in p.sp["front"]] == ["pin_lights", "low_spots"]
    assert V.read(V.write(p.sp))["front"] == p.sp["front"]
    assert p.why_not("front", "bull_bar")
    assert p.why_not("roof", "round_spots")


def test_random_uses_work_and_locks():
    from fresing_render.core.vehicles import page, truck_uses as u, accessory_sets as a
    from test_truck_uses import ALL

    def ids(sp):
        return {V.entry(e)[0] for e in V.value(sp, "roof")}

    fleet = u.several(8, 934, {**ALL, "use": "parcels"}, fleet=True)
    fleet += u.several(2, 842, {"design": "truck_old_bonnet", "use": "veteran"}, fleet=True)
    assert all(t["cab_set"] != "show" for t in fleet)
    assert not any(ids(t) & (a.WARNING | {"light_bar", "horns", "show_sign"}) for t in fleet)
    shown = [V.random_spec(i, {**ALL, "use": "showman"}) for i in range(16)]
    assert sum(bool(ids(t) & {"horns", "round_spots", "show_sign"}) for t in shown) >= 8
    for t in shown + fleet:
        assert not ids(t) & a.WARNING
    for i in range(50):
        t = V.random_spec(i, ALL)
        assert not ids(t) & a.WARNING or a.warning(t)
    p = page.Page(V.new("truck", design="truck_long_round"))
    for i in range(6):
        p.random(i, "Things")
        assert not ids(p.sp) & a.WARNING


def test_brackets_follow_the_cab_or_frame():
    for sp in sizes():
        for door in ("closed", "driver"):
            base = V.change(sp, doors=door, **({"drive": "right"} if door == "driver" else {}))
            for field, key in (("side", "ladder"), ("roof", "light_bar"), ("front", "pin_lights"),
                               ("front", "bull_bar"), ("roof", "beacons"), ("roof", "rear_floods")):
                why = V.why_not(base, field, key)
                if why:
                    assert len(why) > 10
                    continue
                lay = F.FRAME.layout(V.change(base, **{field: V.listed(base, field)+[key]}))
                pieces = [p for p in lay.pieces() if p.module.id == key]
                assert len(pieces) == (2 if key == "ladder" else 1)
                for piece in pieces:
                    expected = "body" if key == "bull_bar" or not lay.cab.moves else "hatch" if key == "pin_lights" else "cab"
                    assert piece.node == expected
                    if field == "roof":
                        for part in drawing(piece).parts:
                            if part.name == "ROOF SEAL":
                                points = part.V - [0, 0, lay.drop]
                                error = points[:, 2]-lay.room.body.roof_at(points[:, 0], points[:, 1])
                                assert error.min() < 0 < error.max() and np.abs(error).max() < .017


def test_sleeper_ladder_uses_the_metal_between_flap_and_glass():
    sp = V.change(V.new("truck", design="truck_long_round"), side=["ladder"])
    lay = F.FRAME.layout(sp)
    pane = min(z for x, z in lay.room.cut("QUARTER WINDOW")[0][2])
    flap = max(z for x, z in lay.room.cut("LOCKER FLAP")[0][2])
    for piece in [p for p in lay.pieces() if p.module.id == "ladder"]:
        pads = [q for q in drawing(piece).parts if q.name == "LADDER PAD"]
        assert len(pads) == 4
        for pad in pads:
            z = pad.V[:, 2]-lay.drop
            assert z.max() < pane-.025 and z.min() > flap+.025


def test_a_permit_leaves_the_warning_lamps_on():
    from fresing_render.core.vehicles import page, accessory_sets
    for cab in ("long_square", "site"):
        sp = V.change(V.new("truck", design="truck_"+cab), permit="yes")
        for key in ("heavy", "fleet", "night"):
            p = page.Page(sp)
            p.accessories(key)
            assert p.sp["permit"] == "yes" and not V.problems(p.sp)
            assert len([e for e in V.value(p.sp, "roof") if V.entry(e)[0] in accessory_sets.WARNING]) == 1


def test_deflectors_tilt_and_the_rack_stays_put():
    sp = V.change(V.new("truck", design="truck_site"), behind=["rack", "deflectors"])
    pieces = F.FRAME.layout(sp).pieces()
    assert next(p.node for p in pieces if p.module.id == "deflectors") == "cab"
    assert next(p.node for p in pieces if p.module.id == "rack") == "body"


def test_the_low_lights_leave_the_number_plate_visible():
    # Plate centres from the standard bumper drawings, relative to cab height.
    plates = {"town": .514, "site": .668, "long_round": .455, "long_square": .465}
    for sp in sizes():
        if V.why_not(sp, "front", "low_spots"):
            continue
        lay = F.FRAME.layout(V.change(sp, front=["low_spots"]))
        row = next(p for p in lay.pieces() if p.module.id == "low_spots")
        y = .39 if lay.cab.id == "site" else 0
        z = plates.get(lay.cab.id, .412 if lay.seam.mounts["bumper"].at[2] < .6 else .815)
        for part in drawing(row).parts:
            lo, hi = part.V.min(0), part.V.max(0)
            assert (lo[1] > y+.27 or hi[1] < y-.27 or
                    lo[2] > z+lay.drop+.065 or hi[2] < z+lay.drop-.065), (lay.cab.id, part.name)
