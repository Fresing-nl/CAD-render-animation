"""Test tour set "truck_crane": a truck's loader crane lifts something (task 0897b) – its build and its stops.

Invented: a small truck whose crane sets a pump set down beside it, and a large one that takes three pallets off its bed and over a wall.
``small``, ``large`` and the check are shared with the PC check, the tests and the owner's clip."""

from __future__ import annotations

import math

from ...core import places
from ..tour import Build, MOTION, _check, _look, _shot, _update, stop, tour_set
from .trailers import _animation, boxes, mesh
from .vehicle_ride import side_camera

SMALL, LARGE = "A pump set comes off a small truck", "Three pallets over a wall"
LARGE_AT = (0.0, 60.0)
WALL = 2.4                              # m high
ROWS = ((-1.6, 6.7), (-2.95, 6.7), (-4.3, 6.7))      # where the pallets go: ahead of and beside the crane's column


def truck(scene, at, **choices):
    from .. import loader_crane, vehicles
    from ...core import vehicles as V
    root = vehicles.add(scene, V.change(V.new("truck", design=choices.pop("design")), crane="loader", **choices), (*at, 0.0), 0.0, lights=False)
    loader_crane.make_ready(scene, root)
    _update()
    return root


def beside(root, x: float, y: float) -> tuple:
    """The place ``x`` ahead of and ``y`` to the left of the crane's column."""
    from .. import loader_crane as LC
    t = LC.of(root)
    m = root.matrix_world @ __import__("mathutils").Vector((float(t.at[0, 3]) + x, float(t.at[1, 3]) + y, 0.0))
    return m.x, m.y


def on_bed(scene, root, ob, x: float) -> None:
    """Stands the thing on the truck's bed, ``x`` ahead of the crane's column (- = behind it)."""
    from .. import loader_crane as LC
    px, py = beside(root, x, -LC.of(root).crane.y_mid)
    ob.location = px, py, 0.0
    ob.rotation_euler = 0.0, 0.0, 0.0
    _update()
    ob.location.z = LC.under(scene, ob, px, py, 3.0)
    _update()


def pump_set(scene):
    """An electric motor and a pump on one frame, 1.3 m long (invented)."""
    import bpy
    from .. import surroundings as SUR
    from ...core.surroundings import Box, Tube
    s = [Box("machine_dark", 0.0, y, 0.0, 1.30, 0.09, 0.12) for y in (-0.27, 0.27)] + [Box("machine_dark", x, 0.0, 0.03, 0.09, 0.60, 0.08) for x in (-0.55, 0.0, 0.55)]
    s += [Box("machine_dark", x, y, 0.12, 0.12, 0.07, 0.17) for x in (-0.44, -0.10) for y in (-0.17, 0.17)]
    s += [Tube("machine_blue", (-0.52, 0.0, 0.46), (-0.04, 0.0, 0.46), 0.205, 32), Tube("machine_dark", (-0.62, 0.0, 0.46), (-0.52, 0.0, 0.46), 0.18, 32), Tube("machine_blue", (-0.04, 0.0, 0.46), (0.0, 0.0, 0.46), 0.23, 32)]
    s += [Box("machine_blue", -0.28, 0.0, 0.46 + 0.20 * math.cos(q), 0.44, 0.008, 0.02) for q in (0.0,)] + [Box("cabinet_grey", -0.26, 0.0, 0.64, 0.24, 0.20, 0.12)]
    s += [Tube("galvanized", (0.0, 0.0, 0.46), (0.20, 0.0, 0.46), 0.035, 16), Tube("machine_dark", (0.07, 0.0, 0.46), (0.13, 0.0, 0.46), 0.085, 24)]
    s += [Tube("machine_blue", (0.20, 0.0, 0.46), (0.30, 0.0, 0.46), 0.10, 28), Tube("machine_blue", (0.30, 0.0, 0.46), (0.46, 0.0, 0.46), 0.22, 36), Box("machine_dark", 0.36, 0.0, 0.12, 0.22, 0.34, 0.14)]
    s += [Tube("machine_blue", (0.46, 0.0, 0.46), (0.60, 0.0, 0.46), 0.075, 28), Tube("galvanized", (0.60, 0.0, 0.46), (0.63, 0.0, 0.46), 0.125, 32)]
    s += [Tube("machine_blue", (0.38, 0.12, 0.46), (0.38, 0.12, 0.82), 0.06, 28), Tube("galvanized", (0.38, 0.12, 0.82), (0.38, 0.12, 0.85), 0.105, 32)]
    m, keys = SUR._Mesh(), sorted({q.mat for q in s})
    for q in s:
        m.shape(q, keys.index(q.mat))
    me = m.to_mesh("Pump set")
    for k in keys:
        me.materials.append(SUR.material(k))
    ob = bpy.data.objects.new("Pump set", me)
    scene.collection.objects.link(ob)
    ob["fr_prop"] = "pump_set"
    return ob


def small(scene):
    """A small truck, its crane sets the pump set down on a slab beside it. -> the animation."""
    from .. import ops_loader_crane as O
    a = _animation(scene, SMALL)
    root = truck(scene, (0.0, 0.0), design="truck_town", axles="4x2", body="drop_side", crane_at="behind_cab", crane_size="xs")
    x, y = beside(root, -1.0, 3.3)
    boxes(scene, "Test slab", [(x, y, 0.0, 2.2, 1.6, 0.15)], (0.50, 0.50, 0.48))["fr_prop"] = "slab"
    ob = pump_set(scene)
    on_bed(scene, root, ob, -2.3)
    a, b, why = O.lift(scene, root, ob, (x, y, 0.15), math.radians(20))
    _check(not why, why)
    b.crane_weight = 0.32
    return a


def large(scene):
    """A long truck, its crane takes three pallets off the bed and sets them down behind a wall. -> the animation."""
    from .. import ops_loader_crane as O, surroundings as SUR
    a = _animation(scene, LARGE)
    root = truck(scene, LARGE_AT, design="truck_site", axles="8x4", body="flat", crane_at="behind_cab", crane_size="l")
    x, y = beside(root, -4.6, 4.5)
    boxes(scene, "Test wall", [(x, y, 0.0, 10.0, 0.24, WALL)], (0.36, 0.17, 0.12))["fr_prop"] = "wall"
    boxes(scene, "Test wall top", [(x, y, WALL, 10.1, 0.32, 0.06)], (0.55, 0.54, 0.51))["fr_prop"] = "wall"
    things = []
    for i in range(3):
        ob = SUR.add_prop(scene, "PALLET")
        ob.name = f"Pallet {i + 1}"
        ob["fr_prop"] = "PALLET"
        on_bed(scene, root, ob, -2.7 - 1.35 * i)
        things.append(ob)
    for i in (2, 1, 0):
        px, py = beside(root, *ROWS[i])
        a, b, why = O.lift(scene, root, things[i], (px, py, 0.0))
        _check(not why, why)
        b.crane_weight, b.crane_gear = 0.6, "STRAPS"
    return a


@tour_set("truck_crane", "A truck crane at work", added="next", order=268.5)
def build_truck_crane(b: Build):
    sc = b.scene
    _look("PRODUCT")
    mesh(sc, "Test yard", [(x, y, 0.0) for x in (-60.0, 60.0) for y in (-40.0, 110.0)], [(0, 2, 3, 1)], (0.17, 0.17, 0.165))["fr_prop"] = "yard"
    made = {"small": small(sc), "large": large(sc)}
    _update()
    u, v = LARGE_AT
    for key, eye, at, lens in (("small", (3.4, 12.5, 3.2), (-1.6, 0.8, 1.6), 30.0), ("large", (6.5, v + 19.0, 7.2), (-3.2, v + 2.2, 2.0), 30.0)):
        side_camera(b, f"Truck crane {key}", eye, at, lens)
        made[key].start_shot = _shot(b, f"@truck_crane_{key}").name


def check(scene, name: str, step: int = 12) -> str:
    """The built film: every thing ends where its step says, hangs in the hook on its way, and neither it nor the crane touches what stands round."""
    import numpy as np
    from .. import animation, loader_crane as LC, loader_crane_gear as G
    a = scene.fresing.animations[name]
    lifts = [b for b in LC.steps_of(a) if b.crane_job == "LIFT"]
    root = scene.objects[lifts[0].crane_truck]
    t, have = LC.of(root), LC.pieces_of(root)
    c = t.crane
    st = LC.L.ready_row(c)
    st.a[:], st.b[:], st.ext[:] = 1.0, -0.2, 0.3
    seat = np.linalg.inv(LC.M.poses(c, st)["hook"][0]) @ np.r_[LC.M.seats(c, st)[0], 1.0]
    keep, off, held, wall = scene.frame_current, 0.0, 0, 9.0
    walls = [o for o in scene.objects if o.get("fr_prop") == "wall"] if name == LARGE else []
    top = max((float((o.matrix_world @ v.co).z) for o in walls for v in o.data.vertices), default=0.0)
    y0, y1 = (f(float((o.matrix_world @ v.co).y) for o in walls for v in o.data.vertices) for f in (min, max)) if walls else (0, 0)
    try:
        for n, b in enumerate(lifts):
            ob = scene.objects[b.crane_thing]
            ring = next(o for o in ob.children if G.MARK in o and o.name.endswith("ring"))
            f0 = animation.frame_of(a, b.start)
            for f in range(f0, f0 + int(b.duration * animation.fps_of(a)), step):
                scene.frame_set(f)
                z = float(ob.matrix_world.translation.z)
                if f > f0 and abs(z - before) > 0.02:
                    hook = (np.array(have["hook"].matrix_world) @ seat)[:3]
                    R = np.array(ring.matrix_world) @ [0.0, 0.0, G.G.link_for(c.k)[1], 1.0]
                    off, held = max(off, float(np.linalg.norm(R[:3] - hook))), held + 1
                before = z
                y = float(ob.matrix_world.translation.y)
                if walls and y0 - 0.4 < y < y1 + 0.4:
                    wall = min(wall, z - top)
        scene.frame_set(scene.frame_end)
        miss = max(float(np.linalg.norm(np.array(scene.objects[b.crane_thing].matrix_world.translation) - np.array(b.crane_to))) for b in lifts)
    finally:
        scene.frame_set(keep)
    _check(held > 3 and off < 0.02, f"the ring comes {off * 100:.1f} cm off the hook")
    _check(miss < 0.02, f"a thing stands {miss * 100:.1f} cm beside its place")
    _check(not walls or wall > 0.1, f"a pallet passes {wall * 100:.0f} cm over the wall")
    return f"{len(lifts)} set down within {miss * 1000:.0f} mm, always in the hook" + (f", {wall * 100:.0f} cm over the wall at the least" if walls else "")


_WHERE = places.where("FRESING_PT_truck_crane")

stop("truck_crane_small", MOTION, "truck_crane", "A small truck sets a machine down",
     "Press Build & play. The legs come out, the crane unfolds, fetches the ring of the chains, lifts the pump set off the bed and sets it down on the slab; then it folds "
     "again. Only the pump set and its place were clicked (Lift something…).",
     where=_WHERE, animation=SMALL, play=True, since="next", check=lambda scene: check(scene, SMALL), auto="clip", order=688.3)

stop("truck_crane_large", MOTION, "truck_crane", "Three pallets over a wall",
     "Press Build & play. The large crane takes the pallets off the bed one after another, over the wall, and sets them down in a row behind it. Every pallet is one step in "
     "6 Animation: change its height, its speed or the order there and build again.",
     where=_WHERE, animation=LARGE, play=True, since="next", check=lambda scene: check(scene, LARGE), auto="clip", order=688.6)
