"""Test tour set "maker": Your floor plan under the mill – its build and its stops.

Task 0619 (one file per set, task 0585d3): the Surroundings maker's Plan step; task 0620e: the Workshop tab – the hall
built from the plan's layers round the mill, seen from outside and inside; task 0621f: its looks close up at a corner;
task 0623d: a 10 t crane on a runway in the hall, Lift and move from the roller door to over the mill.
``order=`` puts the set and its stops at their place in the tour."""

from __future__ import annotations

import os

from ..tour import Build, LOOK, MOTION, _animation, _shot, stop, tour_set

CRANE_ANIM = "Crane in the workshop"     # task 0623d: the workshop crane's Lift and move as an animation


@tour_set("maker", "Your floor plan and workshop round the mill", "test_mill.step", added="0.2.458", changed="0.2.529",
          order=495)
def build_maker(b: Build):
    """Task 0619: the Surroundings maker's Plan step – a made-up hall of 40.3 x 22.3 m (a DXF) loaded under the test
    mill, scaled by two clicks on its long wall and a typed 40.3 m, put round the mill and shown in the picture
    (``maker_plan.set_up_test``, shared with the PC check's maker.plan)."""
    import numpy as np

    from .. import cameras, maker_plan
    folder = os.path.join(b.folder, "Floor plans")
    os.makedirs(folder, exist_ok=True)
    maker_plan.set_up_test(b.scene, folder, "DXF")
    pts = np.array([(x, y, 0.0) for x, y in maker_plan.corners(b.scene)])
    cameras.add_camera(b.scene, "HIGH", 50.0, "Tour floor plan", points=pts)
    _shot(b, "@maker_plan")
    # task 0620e: the workshop – walls from A-WALL, the roller door from A-DOOR, Full (lamps), the mill in the middle
    from .. import maker_workshop
    maker_workshop.set_up_test(b.scene, folder)
    outside, inside = maker_workshop.test_cameras(b.scene)
    b.scene.camera = outside
    _shot(b, "@maker_workshop")
    b.scene.camera = inside
    _shot(b, "@maker_workshop_inside")
    # task 0621f: the looks close up – the standard hall's sandwich panels, plinth, corner flashing, roof edge
    from .. import ui_maker_looks
    b.scene.camera = ui_maker_looks.corner_camera(b.scene)
    _shot(b, "@maker_workshop_looks")
    # task 0623d: the crane – Add crane in the hall's room (10 t, two girders), Lift and move from the roller door to
    # over the mill, an animation that plays it; the other stops show the hall without it
    from .. import lead_motions, maker_cranes
    lm = maker_cranes.set_up_test(b.scene, folder)["lead"]
    b.scene.camera = maker_cranes.test_camera(b.scene)
    shot = _shot(b, "@maker_crane")
    a = _animation(b, CRANE_ANIM, shot.name)
    lead_motions.add_step(b.scene, a, lm, 0.0, 100.0, start=0.0, seconds=10.0, label="Lift and move")
    _cranes_shown(b.scene, False)
    _workshop_shown(b.scene, False)              # the plan's stop (and the set's start) without the hall


def _workshop_shown(scene, on: bool) -> None:
    """The plan's stop shows the plan alone; the workshop's stops show the hall (its own collection, never a part)."""
    from .. import maker_workshop
    coll = maker_workshop.collection(scene, make=False)
    if coll is not None and (coll.hide_render == on or coll.hide_viewport == on):
        coll.hide_render = not on
        coll.hide_viewport = not on


def _cranes_shown(scene, on: bool) -> None:
    """Task 0623d: the workshop's crane shows only at its own stop (its own collection, never a part)."""
    from .. import maker_cranes
    for root in maker_cranes.roots(scene).values():
        maker_cranes._show(root, on)


def _plan_only(scene):
    _workshop_shown(scene, False)
    _cranes_shown(scene, False)


def _with_workshop(scene):
    _workshop_shown(scene, True)
    _cranes_shown(scene, False)


def _with_crane(scene):
    _workshop_shown(scene, True)
    _cranes_shown(scene, True)


def _check_crane(scene):
    from .. import maker_cranes, maker_workshop
    a = scene.fresing.animations.get(CRANE_ANIM)
    if a is None or not any(blk.kind == "LEAD" for blk in a.blocks):
        raise RuntimeError(f"no animation '{CRANE_ANIM}' with a Lead motion step")
    return maker_workshop.check_test(scene) + "; " + maker_cranes.check_test(scene)


def _check_workshop(scene):
    from .. import maker_workshop
    return maker_workshop.check_test(scene)


def _check_ws_looks(scene):
    from .. import maker_workshop, ui_maker_looks
    return maker_workshop.check_test(scene) + "; " + ui_maker_looks.check_test(scene)


def _check_maker(scene):
    from .. import maker_plan
    return maker_plan.check_test(scene)


stop("maker_plan", LOOK, "maker", "Your floor plan under the floor",
     "The test mill stands in a made-up machine hall of 40.3 x 22.3 m: its thin double walls, a column grid, a roller "
     "door with its swing arc, drawn as a faded picture on the floor, straight and to scale. Open Fresing > "
     "Surroundings maker…: the window shows the plan from above, the Workshop tab's Plan step lists the DXF's layers "
     "(untick one and its lines go), Fade makes it lighter, Move and Turn drag it; Set the scale – two clicks on a "
     "wall's ends, type 40.3 m – keeps it to scale.", where="Fresing > Surroundings maker… (Workshop, Plan)",
     since="0.2.458", check=_check_maker, setup=_plan_only, order=295)

stop("maker_workshop", LOOK, "maker", "A workshop from the plan",
     "The made-up hall stands round the test mill: four walls 300 mm thick drawn from the plan's layer A-WALL, a "
     "pitched roof with its eaves at 7 m, a roller door 5 m wide in the front wall where the plan's door layer A-DOOR "
     "has it, the mill placed in the room's middle. Open Fresing > Surroundings maker…, tab Workshop, More: step 2 "
     "Walls has Walls from layer…, step 3 Rooms the room's eaves and roof, step 4 Doors and windows the door, step 6 "
     "The machine Place the machine; the line under step 1 says No problems.",
     where="Fresing > Surroundings maker… (Workshop, More)", since="0.2.486", check=_check_workshop,
     setup=_with_workshop, order=296)

stop("maker_workshop_inside", LOOK, "maker", "Inside the workshop",
     "Inside the hall at eye height from a corner: the mill in the middle of the floor, the walls and the roof "
     "over it, rows of lamps under the roof (Detail Full) lighting the hall, the roller door's opening in the front "
     "wall. Step 7 Building switches Shell (walls, roofs, floor) and Full (also columns and lamps).",
     where="Fresing > Surroundings maker… (Workshop, More, 7 Building)", since="0.2.486", check=_check_workshop,
     setup=_with_workshop, order=297)

stop("maker_workshop_looks", LOOK, "maker", "The workshop's looks close up",
     "A corner of the hall from a few metres at eye height: grey-white sandwich panels (RAL 9002) laid flat with a "
     "joint every metre and a fine rib, an L-shaped flashing round the corner, a concrete plinth with a drip on top, "
     "a little dirt at the foot, the anthracite trapezoid roof's edge (RAL 7016) with its gutter. Pick a wall in "
     "Fresing > Surroundings maker…, Workshop, More, 2 Walls: Outside and Inside choose the look and its RAL colour, "
     "Same for every wall copies them; 3 Rooms has Roof and Floor, 4 Doors and windows the door's or glass's look, "
     "7 Building the Weather New · Used · Old. A look change rebuilds nothing: only the faces change.",
     where="Fresing > Surroundings maker… (Workshop, More, 2 Walls)", since="0.2.529", check=_check_ws_looks,
     setup=_with_workshop, order=298)

stop("maker_crane", MOTION, "maker", "A crane on a runway in the hall",
     "Inside the hall, looking along its length: a yellow 10 t double-girder overhead crane spans the hall on runway "
     "rails carried by the walls' columns, as wide as the room and as high as fits under the roof and its lamps. "
     "Playing: the hook goes up from just inside the roller door, the bridge and the trolley take it over the mill at "
     "its highest, and it comes down to half a metre over the mill. In Fresing > Surroundings maker…, Workshop, More, "
     "step 6 Cranes: Add crane makes it (its size follows the room), the picked crane's Capacity, Girders, Control and "
     "a colour per section are its rows, Lift and move makes the lead motion; a click in the runway's area in the view "
     "picks it, and moving a corner of the hall makes it follow.",
     where="Fresing > Surroundings maker… (Workshop, More, 6 Cranes)", since="next", animation=CRANE_ANIM, play=True,
     check=_check_crane, setup=_with_crane, auto="clip", order=1046.5)
