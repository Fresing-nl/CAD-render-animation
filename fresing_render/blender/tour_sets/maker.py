"""Test tour set "maker": Your floor plan under the mill – its build and its stops.

Task 0619 (one file per set, task 0585d3): the Surroundings maker's Plan step; task 0620e: the Workshop tab – the hall
built from the plan's layers round the mill, seen from outside and inside; task 0621f: its looks close up at a corner;
task 0623d: an overhead crane on a runway in the hall, its Lift and move played; task 0624d: the hall's saw-tooth
roof, roof steel, mezzanine with a stair and floor markings, each on a stop of its own.
``order=`` puts the set and its stops at their place in the tour."""

from __future__ import annotations

import os

from ..tour import ALL, Build, LOOK, MOTION, _animation, _check, _shot, _update, stop, tour_set

CRANE_ANIM = "Crane: lift and move"      # task 0623d: the animation that plays the workshop crane's lead motion


@tour_set("maker", "Your floor plan and workshop round the mill", "test_mill.step", added="0.2.458", changed="0.2.633",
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
    # task 0623d: a crane by the hall's size, Lift and move from the roller door to over the mill, an animation of it
    from .. import lead_motions, maker_cranes
    r = maker_cranes.set_up_test(b.scene, folder)
    b.scene.camera = maker_cranes.test_camera(b.scene, "Tour workshop crane")
    shot = _shot(b, "@maker_crane")
    a = _animation(b, CRANE_ANIM, shot.name)
    lm = r["lead_motion"]
    lead_motions.add_step(b.scene, a, lm, 0.0, 100.0, start=0.0, seconds=lm.seconds, label="Lift and move")
    maker_cranes.show_test(b.scene, False)
    # task 0624d: the views of the hall's other roof, its steel, a mezzanine and markings (each stop's setup makes them)
    b.scene.fresing.exposure = W4_EXPOSURE          # the white hall under its lamps: paint and steel read
    for stop_id, view in W4_STOPS.items():
        b.scene.camera = maker_workshop.w4_camera(b.scene, view[0], f"Tour {stop_id}")
        _shot(b, "@" + stop_id)
    b.scene.fresing.exposure = 0.0
    _workshop_shown(b.scene, False)              # the plan's stop (and the set's start) without the hall


W4_EXPOSURE = -1.2
# stop id -> (maker_workshop.w4_camera view, what maker_workshop.set_up_w4 puts in the hall)
W4_STOPS = {"maker_sawtooth": ("in", {"roof": "sawtooth", "steel": "rafters"}),
            "maker_steel": ("in", {"roof": "flat", "steel": "trusses"}),
            "maker_mezzanine": ("mezzanine", {"mezzanine": True}),
            "maker_markings": ("markings", {"markings": True})}


def _hall(scene, **w4):
    """The hall as a stop needs it: by default the plain pitched one the set was built with (every stop's setup asks,
    so a stop never shows what the one before put in)."""
    from .. import maker_workshop
    _plan_shown(scene, True)
    if maker_workshop.has_workshop(scene):
        maker_workshop.set_up_w4(scene, **w4)


def _plan_shown(scene, on: bool) -> None:
    """The floor plan's picture: the W4 stops show the hall's own floor without its drawing (the markings would read as
    part of it)."""
    from .. import maker_plan
    for name in (maker_plan.NAME, maker_plan.TWIN):
        ob = scene.objects.get(name)
        if ob is not None and ob.hide_viewport == on:
            ob.hide_viewport = not on
            ob.hide_set(not on)
    twin = scene.objects.get(maker_plan.TWIN)
    if twin is not None:
        twin.hide_render = not on


def _w4_setup(stop_id: str):
    def setup(scene):
        _hall(scene, **W4_STOPS[stop_id][1])
        _with_crane(scene, False)                 # after the change: a rebuilt crane shows again
        _workshop_shown(scene, True)
        _plan_shown(scene, False)
    return setup


def _w4_check(stop_id: str):
    def check(scene):
        from .. import maker_workshop
        return maker_workshop.check_w4(scene, **W4_STOPS[stop_id][1])
    return check


def _workshop_shown(scene, on: bool) -> None:
    """The plan's stop shows the plan alone; the workshop's stops show the hall (its own collection, never a part)."""
    from .. import maker_workshop
    coll = maker_workshop.collection(scene, make=False)
    if coll is not None and (coll.hide_render == on or coll.hide_viewport == on):
        coll.hide_render = not on
        coll.hide_viewport = not on


def _plan_only(scene):
    _hall(scene)
    _with_crane(scene, False)
    _workshop_shown(scene, False)


def _with_workshop(scene):
    _hall(scene)
    _with_crane(scene, False)
    _workshop_shown(scene, True)


def _with_crane(scene, on: bool = True):
    """The crane shows on its own stop only (the hall's other stops are about the building)."""
    from .. import maker_cranes
    maker_cranes.show_test(scene, on)
    if on:
        _workshop_shown(scene, True)


def _crane_stop(scene):
    _hall(scene)
    _with_crane(scene)


def _check_workshop(scene):
    from .. import maker_workshop
    return maker_workshop.check_test(scene)


def _check_ws_looks(scene):
    from .. import maker_workshop, ui_maker_looks
    return maker_workshop.check_test(scene) + "; " + ui_maker_looks.check_test(scene)


def _check_maker_crane(scene):
    from .. import maker_cranes, workshop_crane
    a = scene.fresing.animations.get(CRANE_ANIM)
    _check(a is not None and any(blk.kind == "LEAD" for blk in a.blocks),
           f"no animation '{CRANE_ANIM}' with a Lead motion step")
    root = next(iter(maker_cranes.roots(scene).values()), None)
    _check(root is not None, "there is no crane in the workshop")
    was, track = scene.frame_current, []
    for f in (scene.frame_start, (scene.frame_start + scene.frame_end) // 2, scene.frame_end):
        scene.frame_set(f)
        _update()
        track.append(workshop_crane.hook_point(scene, root))
    _pick, place, _words = maker_cranes.lift_points(scene, "k1")
    scene.frame_set(was)
    _update()
    _check((track[-1] - place).length < 0.02, f"at the last frame the hook is {(track[-1] - place).length:.2f} m from "
                                              "its place over the mill")
    _check(track[1].z > max(track[0].z, track[-1].z) + 1.0, "the hook does not travel high between door and mill")
    p = maker_cranes.placed(scene)[0]
    _check(p.made and not p.problems, "the crane does not fit in the hall")
    return (f"{p.crane.capacity_t:g} t, {p.crane.girders} girders, span {p.crane.span:.2f} m, rail {p.crane.rail_z:.2f} "
            f"m; the hook goes {(track[-1] - track[0]).length:.1f} m from the door to over the mill")


def _check_maker(scene):
    from .. import maker_plan
    return maker_plan.check_test(scene)


stop("maker_plan", LOOK, "maker", "Your floor plan under the floor",
     "The test mill stands in a made-up machine hall of 40.3 x 22.3 m: its thin double walls, a column grid, a roller "
     "door with its swing arc, drawn as a faded picture on the floor, straight and to scale. Open Fresing > "
     "Surroundings maker…: the window shows the plan from above, the Workshop tab's Plan step lists the DXF's layers "
     "(untick one and its lines go), Fade makes it lighter, Move and Turn drag it; Set the scale – two clicks on a "
     "wall's ends, type 40.3 m – keeps it to scale.", where="Fresing > Surroundings maker… (Workshop, Plan)",
     since="0.2.458", check=_check_maker, setup=_plan_only, models=ALL, order=295)

stop("maker_workshop", LOOK, "maker", "A workshop from the plan",
     "The made-up hall stands round the test mill: four walls 300 mm thick drawn from the plan's layer A-WALL, a "
     "pitched roof with its eaves at 7 m, a roller door 5 m wide in the front wall where the plan's door layer A-DOOR "
     "has it, the mill placed in the room's middle. Open Fresing > Surroundings maker…, tab Workshop, More: step 2 "
     "Walls has Walls from layer…, step 3 Rooms the room's eaves and roof, step 4 Doors and windows the door, step 9 "
     "The machine Place the machine; the line under step 1 says No problems.",
     where="Fresing > Surroundings maker… (Workshop, More)", since="0.2.486", check=_check_workshop,
     setup=_with_workshop, models=ALL, order=296)

stop("maker_workshop_inside", LOOK, "maker", "Inside the workshop",
     "Inside the hall at eye height from a corner: the mill in the middle of the floor, the walls and the roof "
     "over it, rows of lamps under the roof (Detail Full) lighting the hall, the roller door's opening in the front "
     "wall. Step 10 Building switches Shell (walls, roofs, floor) and Full (also columns and lamps).",
     where="Fresing > Surroundings maker… (Workshop, More, 10 Building)", since="0.2.486", check=_check_workshop,
     setup=_with_workshop, models=ALL, order=297)

stop("maker_workshop_looks", LOOK, "maker", "The workshop's looks close up",
     "A corner of the hall from a few metres at eye height: grey-white sandwich panels (RAL 9002) laid flat with a "
     "joint every metre and a fine rib, an L-shaped flashing round the corner, a concrete plinth with a drip on top, "
     "a little dirt at the foot, the anthracite trapezoid roof's edge (RAL 7016) with its gutter. Pick a wall in "
     "Fresing > Surroundings maker…, Workshop, More, 2 Walls: Outside and Inside choose the look and its RAL colour, "
     "Same for every wall copies them; 3 Rooms has Roof and Floor, 4 Doors and windows the door's or glass's look, "
     "10 Building the Weather New · Used · Old. A look change rebuilds nothing: only the faces change.",
     where="Fresing > Surroundings maker… (Workshop, More, 2 Walls)", since="0.2.529", check=_check_ws_looks,
     setup=_with_workshop, models=ALL, order=298)

stop("maker_crane", MOTION, "maker", "Overhead crane in your workshop",
     "A yellow 10 t overhead crane with two girders runs along the hall on rails that stand on steel brackets on the "
     "walls, as wide and as high as the hall lets it be; the lamps hang above it. Playing: the hook goes up at the "
     "roller door, the bridge and the trolley take it to the mill, it comes down half a metre over the mill's top. "
     "Open Fresing > Surroundings maker…, tab Workshop, More, step 6 Cranes: Add crane puts one in a room; pick it to "
     "change its capacity, girders, rail height or colours; Lift and move makes this motion. Change the hall (step 3, "
     "the eaves) and the crane follows, Lift and move too.",
     where="Fresing > Surroundings maker… (Workshop, More, 6 Cranes)", since="0.2.622", animation=CRANE_ANIM, at=1.0,
     play=True, check=_check_maker_crane, setup=_crane_stop, auto="clip", models=ALL, order=1045.5)


stop("maker_sawtooth", LOOK, "maker", "A saw-tooth roof",
     "Inside the hall, looking up: the roof is a row of teeth, each with a long sloped side of metal and a steep side "
     "of clear glass that faces the front, so daylight comes down into the hall; steel rafters carry it. Open Fresing "
     "> Surroundings maker…, tab Workshop, More, step 3 Rooms: Roof Saw-tooth, with Teeth, Glass angle and Glass faces "
     "the other way.", where="Fresing > Surroundings maker… (Workshop, More, 3 Rooms)", since="0.2.633",
     check=_w4_check("maker_sawtooth"), setup=_w4_setup("maker_sawtooth"), models=ALL, order=298.2)

stop("maker_steel", LOOK, "maker", "Steel under the roof",
     "The same hall with a flat roof: white trusses (lattice girders) span it from wall to wall, with purlins across "
     "them under the roof. Roof steel is None, Rafters (portal frames) or Trusses; a new workshop starts with rafters "
     "under a sloped roof and trusses under a wide flat one. It is drawn in Full detail only.",
     where="Fresing > Surroundings maker… (Workshop, More, 3 Rooms)", since="0.2.633",
     check=_w4_check("maker_steel"), setup=_w4_setup("maker_steel"), models=ALL, order=298.4)

stop("maker_mezzanine", LOOK, "maker", "A mezzanine with a stair",
     "A steel platform along the back wall on posts, its deck of galvanised chequer plate 3.2 m up, yellow guard "
     "rails on its open edges and a straight stair down with yellow handrails; the test mill stands in front of it. "
     "Step 7 Mezzanines: Draw mezzanine (two clicks on the floor), Add stair, or Add along a wall; pick it to change "
     "its size, deck height and rails.", where="Fresing > Surroundings maker… (Workshop, More, 7 Mezzanines)",
     since="0.2.633", check=_w4_check("maker_mezzanine"), setup=_w4_setup("maker_mezzanine"), models=ALL, order=298.6)

stop("maker_markings", LOOK, "maker", "Floor markings",
     "Yellow paint on the concrete floor: a walkway 1.2 m wide from the roller door towards the mill, a line round the "
     "mill's place and a hatched area inside the door (keep clear). Step 8 Floor markings lists them (Kind, widths, "
     "yellow or white, Remove); Draw marking in step 7's row of tools draws new ones by clicks on the floor.",
     where="Fresing > Surroundings maker… (Workshop, More, 8 Floor markings)", since="0.2.633",
     check=_w4_check("maker_markings"), setup=_w4_setup("maker_markings"), models=ALL, order=298.8)
