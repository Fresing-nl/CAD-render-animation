"""The example of "Lift a cable over" (task 0870d): three cables on an invented rack (test_cable_rack.step), the invented machine of
test_ground_cables.step beside it and one of the app's own cranes. The crane lays them over the machine's three quadrants one after
another; then the machine drives off and the cables go into the ground. Shared by the test tour, the PC check, the tests, the clip and
the guide's pictures: every step is one a user makes with a button."""

from __future__ import annotations

import os

import numpy as np

from . import build, cable_lift, joints, paths, paths_ground
from . import ground_cable_example as G

MODEL = G.MODEL
RACK = "test_cable_rack.step"
ANIMATION = "Three cables over the machine"
CRANE, CRANE_AT, HEADING = "AT-40", (3.0, -11.0, 0.0), 0.0        # (the KB-100 does it too; its clash check takes 4 x as long)
LANES = ((0.52, 0.12, "LAND", -4.1), (0.0, 0.06, "DATA", -4.6), (-0.52, 0.12, "LAND", -5.1))        # quadrant, Ø, kind, its place on the rack
WAY = [(6.0, 0.0), (12.0, 0.0), (22.0, 0.0)]                # m from where the machine stands
SPEED = 2.0
RACK_X, RACK_TOP = 3.5, 1.0
QUICK = (4.0, 3.5, 5.0)                                     # s: the first way to a cable, the others, each lift (``short``)
DOWN = 0.45                                                 # m the guide goes down as the machine sets off


def place(context, crane: str = CRANE) -> tuple:
    """The rack and the crane beside the machine that stands in the scene: (rack's root, crane)."""
    from ..pccheck.checks import DATA
    from . import lifting
    rack = lifting.import_model(context, os.path.join(DATA, RACK), bounds=False)
    return rack, lifting.place(context, os.path.join(DATA, "lifting", crane), CRANE_AT, HEADING)


def part(scene, root, name: str, y: float | None = None):
    got = [o for o in scene.objects if o.get(build.PROP_NAME) == name and build.model_root_of(o) == root]
    if not got:
        raise RuntimeError(f"The model has no part '{name}'.")
    return got[0] if y is None else min(got, key=lambda o: abs(float(np.mean([(o.matrix_world @ v.co).y for v in o.data.vertices])) - y))


def click(scene, rack, lane):
    """(CAD cable, where it is clicked) of a lane."""
    _q, thick, _k, y = lane
    return part(scene, rack, f"CABLE {thick * 1000:.0f}", y), (RACK_X, y, RACK_TOP + thick)


def lay_cables(scene, machine) -> list:
    """The three cables of the machine over its quadrants, by the clicks of 4 Motion > Cables and paths; [(quadrant, where)]."""
    from mathutils import Vector

    def at(x, y, z):
        return tuple(machine.matrix_world @ Vector((x, y, z)))
    quads = []
    for k, (y, thick, kind, _r) in enumerate(LANES):
        quads.append((G.wheel(scene, y), at(G.WHEEL[0], y, G.WHEEL[1] + G.WHEEL[2])))
        if not k:
            paths_ground.add(scene, [quads[0]], G.named(scene, "CABLE GUIDE"), at(*G.TOP), at(*G.FOOT), thick, kind, "Cable 1")
        else:
            paths_ground.add_next(scene, paths_ground.lays(scene)[-1], [quads[-1]], thick, kind, f"Cable {k + 1}")
    scene.fresing.cables_index = 0
    return quads


def set_up_test(scene, machine, rack, crane, short: bool = False) -> dict:
    """The cables over the quadrants, the lift and the drive after it. Nothing is built. ``short``: quicker than a real crane, half the
    pictures (the test tour and the PC check)."""
    import bpy
    from mathutils import Vector

    from . import drive, ground_drag
    m = machine.matrix_world
    joints.create(scene, "SLIDE", [G.named(scene, "GUIDE.ASM")], m @ Vector((-2.6, 0.0, 1.0)), m.to_3x3() @ Vector((0.0, 0.0, -1.0)),
                  name=G.GUIDE)
    bpy.context.view_layer.update()
    quads = lay_cables(scene, machine)
    cad, spot = click(scene, rack, LANES[0])
    item, _n = cable_lift.add(scene, (cad, spot), rack, crane, quads[0])
    name = item.name
    for lane in LANES[1:]:
        cable_lift.add_next(scene, cable_lift.get(scene, name), click(scene, rack, lane))
    if short:
        for i, r in enumerate(cable_lift.get(scene, name).rows):
            r.fetch, r.lift = QUICK[min(i, 1)], QUICK[2]
    x, y, _z = ground_drag.Thing(scene, [machine]).now()
    item = drive.add(scene, machine, [(x, y), *((x + dx, y + dy) for dx, dy in (WAY[:1] if short else WAY))])
    item.speed = SPEED
    a, _b = drive.add_step(scene, item)
    a.name, a.tail, a.fps = ANIMATION, 0.0, "25"
    b = a.blocks.add()
    b.kind, b.joint, b.start_rule, b.duration = "JOINT", G.GUIDE, "WITH", 5.0
    b.use_from, b.to_dist, b.easing = True, 0.6 * DOWN if short else DOWN, "SMOOTH"      # (6 m of way only)
    return {"lift": name, "animation": a}


def test_check(scene, frames: int = 24) -> dict:
    """The built film: off = how far the hook is from the middle of its slings' tops (m); seam = how far a cable jumps in the picture it
    is let go (m); high = the highest a cable was over its quadrant (m); lies = how far the drawn cables are from their numbers at the
    end; cables = how many were lifted."""
    from . import lifting
    out = {"off": 0.0, "seam": 0.0, "high": 0.0, "cables": 0}
    item = cable_lift.sets(scene)[0]
    crane = cable_lift.crane_of(scene, item)
    import bpy
    keep = scene.frame_current
    try:
        for f in np.unique(np.linspace(scene.frame_start, max(r.until for r in item.rows), frames).astype(int)):
            scene.frame_set(int(f))
            bpy.context.view_layer.update()
            hook = np.array(lifting.hook_world(scene, crane))
            legs = [o for o in cable_lift.gear_of(scene) if not o.hide_render and "grip " not in o.name.replace("grip rope", "") and "cable end" not in o.name]
            out["off"] = max([out["off"], *(float(np.linalg.norm(np.array(o.matrix_world.translation) - hook)) for o in legs)])
        for r in item.rows:
            it = paths.find(scene, r.name)
            pack = paths_ground.pack_of(scene, it)
            first = int(paths._shapes(scene, it).get(paths._FIRST, 1))
            u = int(r.until) - first
            (p0, s0), (p1, s1) = pack.at(u - 1), pack.at(u)
            m = np.linspace(max(s0[0], s1[0]), min(s0[-1], s1[-1]), 400)
            out["seam"] = max(out["seam"], float(np.abs(cable_lift.LO.at(p0, s0, m) - cable_lift.LO.at(p1, s1, m)).max()))
            out["high"] = max(out["high"], max(float(pack.at(k)[0][:, 2].max()) for k in range(0, u, 5)))
            out["cables"] += 1
    finally:
        scene.frame_set(keep)
    return out
