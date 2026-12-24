"""The example of a machine that drives from the beach into the sea and digs there (task 0874): the invented machine of
test_wading.step (tools/make_test_wading.py) on 0873a's beach, set up as a user would. Shared by the test tour, the PC check, the
tests, the guide's pictures and the clip."""

from __future__ import annotations

import math

import bpy

from . import build

MODEL = "test_wading.step"
ANIMATION = "Into the sea"
SPEED = 1.2                                  # m/s
DOWN = -1.35                                 # m the tool goes down: its share stands 0.85 m in the ground
SECONDS = 20.0
DIGS = 11.0                                  # s: the tool starts to go down
SEA = 3.0                                    # Beaufort
SETTINGS = {"along": 120.0, "sea": 90.0, "bars": 0, "slope": 15.0}


def named(scene, name: str):
    for ob in scene.objects:
        if ob.get(build.PROP_NAME) == name:
            return ob
    raise RuntimeError(f"The model has no part '{name}'.")


def set_up(scene, seconds: float = SECONDS, digs: bool = True, bft: float = SEA, water: bool = True, coast=None) -> dict:
    """Beach, sea, machine, its drive, the tool and the ticks. Nothing is built. -> {"animation", "drive", "step", …}."""
    from mathutils import Matrix, Vector

    from ..core import coast as C
    from . import drive, joints, maker_coast, moving_water, ops_soil, ops_track_ride
    root = build.model_roots(scene)[0]
    s = scene.fresing
    s.env_detail = "DETAILED"
    ops_track_ride.add_test_tracks(scene, root)
    maker_coast.make(scene, C.Coast(**{**SETTINGS, **(coast or {})}))
    s.sea.type = "NORTH_SEA"
    s.sea.beaufort = bft
    s.sea.swell_hs = 0.0
    c = maker_coast.current(scene)
    x, y = c.place("WATER_LINE")
    way = SPEED * seconds
    start = y - 0.42 * way
    from . import ground_drag, place, track_ride as TR
    place.move(scene, [root], Matrix.Rotation(0.5 * math.pi, 4, "Z"))              # its front to the sea
    ground_drag.drag_to(scene, [root], x, start, ground_drag.G.UPRIGHT)
    bpy.context.view_layer.update()
    deck = named(scene, "HIGH DECK")
    rig = TR.pick_frame(scene, [deck])
    rig.name = "Wader"
    rig = TR.set_up(scene, rig)
    share = named(scene, "SHARE")
    m = named(scene, "TOOL.ASM").matrix_world
    joints.create(scene, "SLIDE", [named(scene, "TOOL.ASM")], m @ Vector((-2.1, 0, 0.5)), (m.to_3x3() @ Vector((0, 0, 1))).normalized(),
                  name="Tool")
    item = drive.add(scene, rig.top, [(x, start), (x, start + way)])
    d = drive.read(item)
    d.preset = "Excavator"
    drive.write(scene, item, d)
    item.speed = SPEED
    a, b = drive.add_step(scene, item)
    a.name, a.tail, a.fps = ANIMATION, 0.0, "25"
    if digs:
        ops_soil.tick(scene, [share])
        k = a.blocks.add()
        k.kind, k.joint, k.start, k.duration = "JOINT", "Tool", DIGS * seconds / SECONDS, 2.5
        k.easing, k.use_from, k.to_dist = "SMOOTH", True, DOWN
    if water:
        moving_water.add(scene, [rig.top])
    s.wading.sand = 0.5
    return {"animation": a, "drive": item, "step": b, "rig": rig, "machine": rig.top}

