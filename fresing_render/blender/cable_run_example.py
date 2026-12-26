"""The example of a whole cable run (task 0879b): the invented machine of test_cable_run.step (tools/make_test_cable_run.py) lays five cables over
300 m, from the sea over the beach and through a gap in the dunes to an open pit inland, with two bends and one turn on the spot – set up as a
user would. Shared by the test tour, the PC check, the tests, the guide's pictures and the clip."""

from __future__ import annotations

import bpy

from . import build

MODEL = "test_cable_run.step"
ANIMATION = "Cable run"
THICK = (0.10, 0.12, 0.06, 0.12, 0.10)
KIND = ("LAND", "LAND", "DATA", "LAND", "LAND")
SHAFT, SEAT = (3.4, 4.9), 2.0
TOP, FOOT = (-2.05, 6.5), (-5.2, 0.41)
WIDE = 0.8
DEPTH = {"WATER": 2.0, "BEACH": 3.0, "GAP": 3.0, "INLAND": 2.2}
COAST = {"along": 200.0, "sea": 110.0, "bars": 0, "slope": 25.0, "width": 70.0, "tide": "HIGH", "land": 140.0, "gap": True, "entrance": False}


def named(scene, name: str):
    for ob in scene.objects:
        if ob.get(build.PROP_NAME) == name:
            return ob
    raise RuntimeError(f"The model has no part '{name}'.")


def machine(scene) -> dict:
    """The machine on its four track sets, the tool on its slide, the five cables by their clicks."""
    from mathutils import Vector

    from . import joints, ops_track_ride, paths, paths_ground
    from . import track_ride as TR
    root = build.model_roots(scene)[0]
    ops_track_ride.add_test_tracks(scene, root)
    rig = TR.pick_frame(scene, [named(scene, "MAIN FRAME")])
    rig.name = "Cable layer"
    rig = TR.set_up(scene, rig)
    m = root.matrix_world
    j = joints.create(scene, "SLIDE", [named(scene, "TOOL.ASM")], m @ Vector((-1.2, 0.0, 3.0)), (m.to_3x3() @ Vector((0, 0, -1))).normalized(),
                      name="Tool depth")
    j.use_limits, slide = True, j.name
    joints.set_limits(j, 0.0, 4.85)
    bpy.context.view_layer.update()
    lanes = [1.04, 0.52, 0.0, -0.52, -1.04]
    names = ("CABLE WHEEL", *(f"CABLE QUADRANT {int(round(1000 * t))}" for t in set(THICK)))
    inv = m.inverted()
    wheels = [o for o in scene.objects if o.get(build.PROP_NAME) in names]
    out = []
    for k, (y, thick, kind) in enumerate(zip(lanes, THICK, KIND)):
        w = min(wheels, key=lambda o: abs((inv @ o.matrix_world.translation).y - y))
        pick = [(w, tuple(m @ Vector((SHAFT[0], y, SHAFT[1] + SEAT))))]
        if not k:
            side = 0.5 * WIDE + 0.01
            item, _n = paths_ground.add(scene, pick, named(scene, "CABLE GUIDE"), tuple(m @ Vector((TOP[0], side, TOP[1]))),
                                        tuple(m @ Vector((FOOT[0], side, FOOT[1]))), thick, kind, "Cable 1")
        else:
            item, _n = paths_ground.add_next(scene, paths_ground.lays(scene)[-1], pick, thick, kind, f"Cable {k + 1}")
        out.append(paths._cable(scene, paths.index_of(scene, item)).name)
    paths_ground.lays(scene)[-1].behind = 25.0
    return {"rig": rig, "joint": slide, "cables": out}


def line(scene) -> tuple:
    """(points, marks): out of the sea in a bend, up the beach, through the gap, a turn on the spot, a bend inland: about 300 m."""
    from . import maker_coast
    c = maker_coast.current(scene)
    x, water = c.place("WATER_LINE")
    foot = float(c.at[1]) - c.stand
    back = foot - c.belt
    P = [(x - 20.0, water + 60.0), (x - 13.0, water + 40.0), (x - 6.0, water + 18.0), (x - 1.0, water - 5.0), (x, water - 30.0), (x, foot - 10.0), (x, back + 20.0), (x, back - 24.0)]
    P += [(x + 24.0, back - 42.0), (x + 51.0, back - 53.0), (x + 82.0, back - 59.0), (x + 106.0, back - 60.0)]
    return P, (7,)


def coast(scene, **more):
    from ..core import coast as C
    from . import maker_coast
    s = scene.fresing
    s.env_detail = "DETAILED"
    maker_coast.make(scene, C.Coast(**{**COAST, **more}))
    s.sea.type = "NORTH_SEA"
    s.sea.beaufort = 2.0
    s.sea.swell_hs = 0.0
    return maker_coast.current(scene)


def set_up(scene, points=None, marks=None, depth=None, **more) -> dict:
    """Beach, sea, machine, cables, the run and its film. Nothing is built."""
    from . import cable_run as R
    root = build.model_roots(scene)[0]
    got = machine(scene)
    coast(scene, **more)
    P, M = line(scene) if points is None else (points, marks or ())
    top = got["rig"].top
    item = R.start(scene, top, P)
    s = scene.fresing
    s.soil.kind = "WET"
    R.digs(scene, named(scene, "DIGGING BOOM"))
    if M:
        q = R.read(scene)
        R.put(scene, q["points"], q["own"], M, q["back"], q["z"])
    R._BUSY[0] = True
    for r in s.cable_run.sections:
        r.depth = (depth or DEPTH)[r.kind] if not isinstance(depth, float) else depth
    R._BUSY[0] = False
    R.apply(scene)
    a, b = R.set_up_film(scene)
    a.name, a.fps = ANIMATION, "25"
    return {**got, "animation": a, "step": b, "drive": item, "machine": top, "root": root}
