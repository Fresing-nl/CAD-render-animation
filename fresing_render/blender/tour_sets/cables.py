"""Test tour set "cables": Cable over sheaves – its build and its stops.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

import math

from ..tour import Build, LOOK, MOTION, _camera, _check, _look, _shot, _surround, _update, stop, tour_set

CABLE_ANIM = "Cable over sheaves"


@tour_set("cables", "Cable over sheaves", "test_paths_a.step", added="0.2.80", changed="0.2.469", order=180)
def build_cables(b: Build):
    from .. import paths
    sc = b.scene
    _look("PRODUCT")
    made = paths.set_up_test_model(sc, winch=True)
    # task 0263: the rope starts on the winch drum's wire (a drum of Drums and carousels), then 5 things it touches
    _check(len(made["contacts"]) == 5, f"only {len(made['contacts'])} of the 5 things the rope touches were found")
    _check(made["animation"] == CABLE_ANIM, f"the animation is called '{made['animation']}'")
    _update()
    _surround(b, "WAREHOUSE")
    _camera(b, "LOW", "Tour view")                # task 0521 (B8 F1 row 7): low, under the hall's beams (the drum shows)
    shot = _shot(b, "Tour: cable")
    a = sc.fresing.animations[made["animation"]]
    a.start_shot = shot.name
    a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"


def _check_cables(scene):
    """Along the built animation: the rope lies on every wheel it bends round, the sheaves and rollers have turned
    exactly as far as the rope ran, the winch drum as far as that on its layer (task 0263: it winds the wire off
    layer by layer), and the rope follows the luffing A-frame."""
    import numpy as np

    from .. import joints, paths, spool
    its = list(paths.items(scene))
    _check(len(its) == 1, "the cable is missing")
    it = its[0]
    _check(paths.status(scene, it)[1] == "OK", f"the cable says: {paths.status(scene, it)[0]}")
    cab = joints.find(scene, it.joint)
    _check(cab is not None, "the cable's speed joint is missing")
    sp = spool.of_cable(scene, it)
    _check(sp is not None and not sp.problem, "the rope does not start on the winch drum"
           if sp is None else f"the winch drum says: {sp.problem}")
    drum = joints.find(scene, sp.joint)
    drum0 = None
    off = slip = moved = pay = 0.0
    first = None
    for f in sorted(set(range(scene.frame_start, scene.frame_end + 1, 15)) | {scene.frame_end}):
        scene.frame_set(f)
        _update()
        pts = np.array(paths.shape_now(scene, it), dtype=float)
        for w in paths.wheels_now(scene, it):
            d = pts - np.asarray(w.centre, float)
            ax = np.asarray(w.axis, float)
            rad = np.linalg.norm(d - np.outer(d @ ax, ax), axis=1)
            off = max(off, abs(float(rad.min()) - float(w.radius)))
        pay = joints.get_value(cab)
        drum0 = joints.get_value(drum) if drum0 is None else drum0
        for c in it.contacts:
            if c.kind in paths.TURNING and c.turns and c.joint:
                j = joints.find(scene, c.joint)
                _check(j is not None, f"'{c.name}' has lost its joint")
                want = math.radians(c.ratio) * pay * 1000.0
                slip = max(slip, abs(joints.get_value(j) - want) * paths.radius_of(it, c))
        if first is None:
            first = pts
        elif pts.shape == first.shape:
            moved = max(moved, float(np.abs(pts - first).max()))
    turning = sum(1 for c in it.contacts if c.kind in paths.TURNING and c.turns and c.joint)
    turned = abs(joints.get_value(drum) - drum0)
    _check(pay > 0.9, f"only {pay:.2f} m of rope ran: the cable speed does not move it")
    _check(off < 5e-4, f"the rope is {off * 1000:.2f} mm off a sheave")
    _check(slip < 1e-3, f"a sheave or roller is {slip * 1000:.2f} mm behind the rope")
    _check(moved > 0.05, f"the rope moved only {moved * 1000:.0f} mm: it does not follow the A-frame")
    _check(turning == 4, f"{turning} of the 4 turning sheaves and rollers turn")
    # the drum: the rope comes off its 3rd layer (rope middle r 0.2536 m in the valleys, up to 0.2600 m riding over the
    # turns of the two layers below, task 0409; on the 2nd 0.2328): pay / r radians
    _check(pay / 0.2600 - 0.05 < turned < pay / 0.2328 + 0.05,
           f"the winch drum turned {math.degrees(turned):.0f}° for {pay:.2f} m of rope")
    return (f"{len(it.contacts)} contacts, {pay:.2f} m of rope ran, the rope on its sheaves to {off * 1000:.2f} mm, "
            f"{turning} parts turning with it to {slip * 1000:.3f} mm, the winch drum {math.degrees(turned):.0f}°")


stop("cables", MOTION, "cables", "Cable over sheaves and rollers",
     "The winch drum is full of wire rope, layer on layer. The rope comes off it, goes over the two sheaves of the "
     "A-frame, through the V rollers and over the chute at 10 m/min: its strands run along, the drum turns and its "
     "top layer gets shorter wrap by wrap, and both sheaves and both rollers turn with it. Meanwhile the A-frame "
     "leans forward and back and the rope stays in its grooves.",
     where="4 Motion > Cables and paths", animation=CABLE_ANIM, play=True, since="0.2.80", check=_check_cables,
     auto="clip", changed="0.2.230", order=550)


def _check_hall_floor(scene):
    """Task 0637: the set's warehouse has a floor that is worked on (its own materials, reading the hall from the
    floor object) and racks that are copies of a few bay meshes; Floor: Clean gives the floor of before."""
    from ...core import floor_wear
    from .. import floor_looks, surroundings
    s = scene.fresing

    def floor_names():
        obs = [ob for ob in surroundings._objects(scene) if ob[surroundings.TAG] == "floor"]
        _check(len(obs) == 1, f"the hall has {len(obs)} floors")
        return obs[0], {m.name for m in obs[0].data.materials if m is not None}

    _check(s.background == "WAREHOUSE", f"the set stands in '{s.background}', not in the warehouse")
    _check(s.env_floor == "USED", "Floor is not on Used")
    floor, names = floor_names()
    worn = surroundings.MAT_PREFIX + floor_wear.USED["floor_concrete"]
    _check(worn in names, f"the used floor's material is not on the floor: {sorted(names)}")
    _check(floor.get(floor_looks.ATTR_A) is not None, "the floor does not know its hall: the wear cannot follow it")
    racks = [ob for ob in surroundings._objects(scene) if ": rack " in ob.name]
    meshes = {ob.data.name for ob in racks}
    _check(len(racks) >= 4, f"only {len(racks)} rack bays stand in the warehouse")
    _check(len(meshes) < len(racks), f"{len(racks)} rack bays have {len(meshes)} meshes: they are not copies")
    s.env_floor = "CLEAN"
    _, names = floor_names()
    _check(surroundings.MAT_PREFIX + "floor_concrete" in names and worn not in names,
           f"Floor: Clean does not give the clean floor: {sorted(names)}")
    s.env_floor = "USED"
    _, names = floor_names()
    _check(worn in names, "back on Used the floor stays clean")
    return f"floor Used; {len(racks)} rack pieces from {len(meshes)} meshes"


stop("hall_floor", LOOK, "cables", "A used hall floor, racks differ",
     "The warehouse round the cable test model, rendered (Live preview): a concrete floor that is worked on – darker, "
     "smoother lanes, faint forklift tracks, oil stains, lighter repaired patches, the slab's saw-cut joints, dust along the "
     "walls – and scuffed yellow lines. Behind it the racks: no two bays next to each other hold the same goods (boxes, "
     "wrapped loads, crates, bins, drums, empty pallets). Set Floor to Clean to see the spotless floor of before.",
     where="5 Scene & Render > Background & surroundings > Floor", shot="Tour: cable", check=_check_hall_floor,
     since="0.2.469", order=375)
