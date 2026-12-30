"""The example of a machine that drives from the beach into the sea and digs there (task 0874): the plain box on two
long tracks of test_sea_box.step (tools/make_test_sea_box.py) on 0873a's beach, set up as a user would. Shared by the test tour, the
PC check, the tests and the guide's picture."""

from __future__ import annotations

import math

import bpy
import numpy as np

from . import build

MODEL = "test_sea_box.step"
ANIMATION = "Into the sea"
SPEED = 1.2                                  # m/s
SHARE_X = -5.2                               # m, as in the model's maker: the share behind the box
DOWN = -1.35                                 # m the share goes down: it stands 0.85 m in the ground
SECONDS = 20.0
DIGS = 11.0                                  # s: the share starts to go down
SEA = 3.0                                    # Beaufort
SETTINGS = {"along": 120.0, "sea": 90.0, "bars": 0, "slope": 12.0}


def named(scene, name: str):
    for ob in scene.objects:
        if ob.get(build.PROP_NAME) == name:
            return ob
    raise RuntimeError(f"The model has no part '{name}'.")


def set_up(scene, seconds: float = SECONDS, digs: bool = True, bft: float = SEA, water: bool = True, coast=None,
           before: float = 0.36, frame: str = "BOX LID", share: bool = True) -> dict:
    """Beach, sea, machine, its drive (``before``: the share of its way on the dry side), the share and the ticks (``frame``, ``share``:
    for a test's model with another frame and no share). Nothing is built. -> {"animation", "drive", "step", …}."""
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
    start = y - before * way
    from . import ground_drag, place, track_ride as TR
    place.move(scene, [root], Matrix.Rotation(0.5 * math.pi, 4, "Z"))              # its front to the sea
    ground_drag.drag_to(scene, [root], x, start, ground_drag.G.UPRIGHT)
    bpy.context.view_layer.update()
    rig = TR.pick_frame(scene, [named(scene, frame)])
    rig.name = "Sea box"
    rig = TR.set_up(scene, rig)
    if share:
        m = named(scene, "SHARE.ASM").matrix_world
        joints.create(scene, "SLIDE", [named(scene, "SHARE.ASM")], m @ Vector((SHARE_X, 0, 0.5)),
                      (m.to_3x3() @ Vector((0, 0, 1))).normalized(), name="Share")
    item = drive.add(scene, rig.top, [(x, start), (x, start + way)])
    d = drive.read(item)
    d.preset = "Excavator"
    drive.write(scene, item, d)
    item.speed = SPEED
    a, b = drive.add_step(scene, item)
    a.name, a.tail, a.fps = ANIMATION, 0.0, "25"
    if digs and share:
        s.soil.kind, s.soil.falls, s.soil.falls_time = "WET", 25.0, 30.0       # (the sea works at the trench)
        ops_soil.tick(scene, [named(scene, "SHARE")])
        ops_soil.tick(scene, [o for o in scene.objects if o.get(build.PROP_NAME) == "TRACK.ASM"], press=True)
        k = a.blocks.add()
        k.kind, k.joint, k.start, k.duration = "JOINT", "Share", DIGS * seconds / SECONDS, 2.5
        k.easing, k.use_from, k.to_dist = "SMOOTH", True, DOWN
    if water:
        moving_water.add(scene, [rig.top])
    s.wading.sand = 0.5
    return {"animation": a, "drive": item, "step": b, "rig": rig, "machine": rig.top}



def camera(scene, got, cam) -> None:
    """Beside the end of the way, a little above the water: beach, machine, waves and trench in one picture."""
    from mathutils import Matrix, Vector

    from . import drive, surroundings
    x, y = (float(v) for v in np.asarray(drive.read(got["drive"]).pieces[-1].points, float)[-1][:2])
    level = surroundings.waterline(scene)
    look, eye = Vector((x, y - 4.0, level + 0.8)), Vector((x - 15.0, y + 6.0, level + 4.5))
    cam.matrix_world = Matrix.LocRotScale(eye, (look - eye).to_track_quat("-Z", "Y"), None)


def result(scene) -> dict:
    """What the built film gives at its last picture (tour, PC check): deep, gap, trench, moved, wet, words."""
    from . import drive, maker_terrain, moving_water, ops_track_ride, soil, surroundings, track_ride, wading, wading_machine
    first, last = scene.frame_start, scene.frame_end
    rig = track_ride.active(scene)
    out = {}
    feet = ops_track_ride.test_check(scene, rig, [first, (first + last) // 2, last])
    out["gap"] = max(feet["sinks"], feet["hangs"])
    scene.frame_set(last)
    soil.sync_for_render(scene)
    moving_water.prepare(scene)
    scene.frame_set(last)
    at = rig.top.matrix_world.translation
    level, t = surroundings.waterline(scene), maker_terrain.current(scene)
    out["deep"] = level - float(t.height(at.x, at.y))
    p = named(scene, "SHARE").matrix_world.translation
    y = np.arange(p.y - 6.0, p.y, 0.1)
    x = np.full(len(y), p.x)
    under = np.asarray(t.height(x, y)) < level
    out["trench"] = max(0.0, -float(np.min(np.where(under, soil.dug(scene, x, y, last), 0.0))))
    pics = [a.pic for a in moving_water.runtime(scene).areas if a.win.body == wading.SEA and a.pic is not None]
    out["moved"] = max((float(np.abs(q["z"]).max()) for q in pics), default=0.0)
    out["wet"] = sum(1 for o in scene.objects if o.get(wading_machine.FILM, 0.0) > 0.0)
    out["words"] = wading_machine.words(scene, drive.active(scene) or drive.items(scene)[0])
    return out
