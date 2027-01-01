"""1017o. Measure the installed parts, including the two ends of the wiper rack."""

SECS = 229      # until a run has recorded it (task 1022)
import bpy  # noqa: F401
import numpy as np
import pytest

from fresing_render.core.vehicles import cab_kit, cab_room, kit, parts, spec, truck_frame


def front(kind, size, hand):
    r = cab_room.room(kind, size, hand)
    return {s.place.slot: (s, s.part.make(s.v.at("full", True))) for s in cab_room.filled(r)[0]
            if s.place.slot in ("behind_hatch", "behind_grille")}


@pytest.mark.parametrize("kind", list(cab_kit.cabs()))
def test_front(kind):
    for size in cab_kit.cabs()[kind].sizes:
        for hand in ("left", "right"):
            fitted = front(kind, size.id, hand)
            (s, model), (pack, fixed) = fitted["behind_hatch"], fitted["behind_grille"]
            assert pack.place.on == "frame"
            assert any(q.name == "STONE SCREEN WIRE" for q in fixed.parts)
            assert not any(q.name == "COOLER REAR DUCT" for q in fixed.parts)
            names = {q.name for q in fixed.parts}
            assert ("OIL FILL CAP" in names) == (kind != "electric")
            assert ("THERMAL PUMP" in names) == (kind == "electric")
            tank = next(q for q in model.parts if q.name == "WASHER BOTTLE")
            # Leave 3 mm walls, corner radii and head space.
            assert np.prod(np.ptp(tank.V, axis=0)-.006)*900 > (4 if kind == "old_bonnet" else 14)
            drive = [q for q in model.parts if q.name in ("LINK BALL PIN", "WIPER TIE ROD", "WIPER SPINDLE")]
            for f in np.linspace(0, 1, 25):
                ps = parts.opened(drive, model.doors, {"crank": f})
                rod = next(q for q in ps if q.name == "WIPER TIE ROD")
                pins = [q.V.mean(0) for q in ps if q.name == "LINK BALL PIN"]
                assert len(pins) == 3
                for pin in pins:
                    assert abs(pin[2] - rod.V[:, 2].mean()) < .0001
                for x, y, z in s.v.feet:
                    shaft = next(q for q in ps if q.name == "WIPER SPINDLE" and abs(q.V[:, 1].mean()-y) < .001)
                    assert abs(shaft.V[:, 2].mean()-z) < .001
                    assert abs(shaft.V[:, 0].max()-x) < .002


@pytest.mark.parametrize("kind,bonnet", [("old_bonnet", "short"), ("old_bonnet", "long"),
                                         ("electric", ""), ("site", "")])
def test_installed_front(kind, bonnet):
    from fresing_render.core.vehicles import modular
    sp = spec.new("truck", design="truck_"+kind, quality="full", seed=3)
    if bonnet:
        sp = spec.change(sp, bonnet=bonnet)
    lay = truck_frame.FRAME.layout(spec.change(sp, cab_set="show"))
    pieces = lay.full_pieces()

    def placed(p):
        return modular.placed(modular.model_of(p, "full", True, truck_frame.BUDGET), p)

    gr = next(p for p in pieces if p.prefix == "behind_grille.")
    front = placed(gr)
    assert "behind_grille.coolant_lid" in front.doors
    screen = next(p for p in front.parts if p.name == "STONE SCREEN RIM")
    assert screen.node == "behind_grille.screen"
    assert screen.V[:, 0].max() < gr.at[0]+gr.v.mouth[0]
    assert not front.doors[screen.node].on
    pack = placed(next(p for p in pieces if p.kind == "cooling"))
    names = {p.name for p in pack.parts}
    assert not names.intersection({"RADIATOR", "CHARGE AIR COOLER", "CONDENSER"})
    assert ("CHARGE AIR COOLER TUBE" in names) == (kind != "electric")
    assert "RADIATOR TUBE" in names
    tubes = [p for p in pack.parts if p.name.endswith(" TUBE")]
    assert max(p.V[:, 0].max() for p in tubes) < screen.V[:, 0].min()
    hatch = placed(next(p for p in pieces if p.prefix == "behind_hatch."))
    hinge, angle = lay.room.hatch[:2]
    door = kit.Door(tuple(np.add(hinge, next(p.at for p in pieces if p.kind == "cab"))), "y", angle)
    doors = dict(hatch.doors, hatch=door)
    key = "BONNET HINGE LEAF" if bonnet else "STRIKER PLATE"
    plate = next(p for p in hatch.parts if p.name == key)
    for f in (0., .5, 1.):
        moved = parts.opened([plate], doors, {"hatch": f})[0]
        assert np.allclose(moved.V, parts._swung(plate, door, f).V)
    if bonnet == "short":
        engine = placed(next(p for p in pieces if p.kind == "engine"))
        blades = [p for p in engine.parts if p.name == "FAN BLADE"]
        assert max(p.V[:, 0].max() for p in blades) < min(p.V[:, 0].min() for p in tubes)
        assert any(p.name == "CLEANER CAN" for p in front.parts)
        cab = placed(next(p for p in pieces if p.kind == "cab"))
        bars = [p for p in cab.parts if p.name in ("GRILLE BAR", "GRILLE BAND")]
        assert min(p.V[:, 0].min() for p in bars) > screen.V[:, 0].max()
        from test_cab_front import mesh
        grille = [p for p in cab.parts if p.name.startswith("GRILLE") and p.node == "cab"]
        fixed = [p for p in front.parts + pack.parts if p.name.startswith(
            ("STONE SCREEN", "RADIATOR", "CHARGE AIR COOLER", "COOLER FRAME", "AIR GUIDE", "DUCT SEAL"))]
        assert not mesh(grille, (0, 0, 0)).overlap(mesh(fixed, (0, 0, 0)))
    if kind == "site":
        cab = placed(next(p for p in pieces if p.kind == "cab"))
        blades = [p for p in cab.parts if p.name == "WIPER BLADE"]
        assert len(blades) == 2
        assert all(p.node == "hatch" for p in cab.parts if p.name == "BADGE")
        doors.update(cab.doors)
        for f in (.5, 1.):
            swept = parts.opened(blades, doors, {"behind_hatch.crank": f})
            for before, after in zip(blades, swept):
                assert after.V[:, 2].mean() > before.V[:, 2].mean()+.12
                assert after.V[:, 0].mean() < before.V[:, 0].mean()-.01


def test_wiper_followers_survive_full_piece_cache(tmp_path):
    from fresing_render.core.vehicles import assembly

    layout = truck_frame.FRAME.layout(spec.new("truck", design="truck_site", quality="full", seed=3))
    hatch = next(p for p in layout.full_pieces() if p.prefix == "behind_hatch.")
    for _ in range(2):
        truck = assembly.put_together([hatch], [], layout.size(), truck_frame.BUDGET, truck_frame.FAR,
                                      str(tmp_path), split=True, top="full")
        doors = truck.meta["doors"]
        for key in ("link", "left_spindle", "right_spindle"):
            assert doors["behind_hatch."+key]["driver"] == "crank"
        assert doors["behind_hatch.link"]["on"] == "behind_hatch.crank"
