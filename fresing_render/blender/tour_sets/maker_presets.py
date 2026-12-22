"""Test tour set "maker_presets": A ready-made hall round the mill – its build and its stop.

Task 0625d (one file per set, task 0585d3): Start from ▾ A preset of the Surroundings maker, the Assembly hall made
round the test mill as Make the workshop does it (``maker_presets.use``: replace, round the machine).
``order=`` puts the set and its stop at their place in the tour."""

from __future__ import annotations

from ..tour import ALL, Build, LOOK, _check, _shot, stop, tour_set

PRESET = "builtin:ASSEMBLY"


@tour_set("maker_presets", "A ready-made hall round the mill", "test_mill.step", added="0.2.625", order=496.5)
def build_maker_presets(b: Build):
    """The mill's import, the ready-made Assembly hall round it, seen from a corner at eye height."""
    from .. import maker_presets, maker_workshop, ui_maker_mezz
    entry = next(e for e in maker_presets.presets() if e.key == PRESET)
    saved = maker_presets.load(entry, b.scene)
    ui_maker_mezz.new_steel(saved.workshop)
    maker_presets.use(b.scene, saved, how="replace", where="model")
    _outside, inside = maker_workshop.test_cameras(b.scene)
    b.scene.camera = inside
    _shot(b, "@maker_hall")


def _check_hall(scene):
    from ...core import workshop_presets as P
    from .. import maker_presets, maker_workshop
    ws = maker_workshop.get(scene)
    _check(ws is not None, "there is no workshop in the project")
    _check(len(ws.rooms) == 1, f"{len(ws.rooms)} rooms, not 1")
    room = ws.rooms[0]
    info = P.summary(ws)
    _check(abs(room.eaves - 11.0) < 1e-6, f"the eaves are at {room.eaves:g} m, not 11 m")
    _check("concrete" in str(room.more).lower() + str(room.floor).lower(), "the floor is not concrete")
    mid = maker_presets.models_middle(scene)
    _check(mid is not None, "there is no model in the hall")
    cx, cy = P.main_room_middle(ws)[:2]
    _check(abs(cx - mid[0]) < 0.05 and abs(cy - mid[1]) < 0.05,
           f"the hall's middle is {cx - mid[0]:.2f} / {cy - mid[1]:.2f} m beside the mill's")
    return (f"Assembly hall {info['width']:.0f} x {info['depth']:.0f} m, eaves {info['eaves']:g} m, the mill in its "
            "middle")


stop("maker_hall", LOOK, "maker_presets", "A ready-made hall",
     "The test mill stands in the middle of a large assembly hall: a flat roof 11 m up, a concrete floor, columns "
     "along the walls, rows of lamps, a roller door and a personnel door in the far end wall, high windows in the long "
     "walls. Open Fresing > Surroundings maker…, tab Workshop, Simple: Start from A preset lists the four ready-made "
     "halls and every saved workshop; Make the workshop builds the picked one round the machine. On More, step 10 "
     "Building: Save as my workshop… keeps it for other projects, Save as environment… puts it in the Environments "
     "library.", where="Fresing > Surroundings maker… (Workshop, Simple, Start from A preset)", since="0.2.625",
     check=_check_hall, models=ALL, order=298.5)
