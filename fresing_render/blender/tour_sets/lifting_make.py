"""Test tour set "lifting_make": Lifting plan, crane from numbers – its build and its stops.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

import os

from ..tour import (  # noqa: F401
    ALL, Build, LIFT_VIEW, MOTION, _camera, _lifting_points, _shot, _update, _yard, _yard_crane, stop, tour_set)


@tour_set("lifting_make", "Lifting plan, crane from numbers", "test_loads.step", added="0.2.159",
          changed="0.2.755", order=600)
def build_lifting_make(b: Build):
    """Task 0204 / 0231: Make a crane… – the AT-100's numbers with 5 sections and a 50 m boom, made into a library next
    to the tour, placed on mats beside the yard's container and set up; its boom stands out, slewed over the yard (pose 'Working' + slew 90°) and
    the panel shows its radius and chart. No Hook to here: that is the 'lifting' set's stop."""
    import bpy

    from .. import lifting, ops_lifting_make
    sc = b.scene
    _yard(b)
    lib = os.path.join(b.folder, "Lifting equipment")
    os.makedirs(lib, exist_ok=True)
    job = ops_lifting_make.make_now(ops_lifting_make.tour_spec(), lib, replace=True)
    c = _yard_crane(b, job.item_path, (9.0, 10.5))
    lifting.apply_pose(sc, c, "Working")
    v = lifting.values(sc, c)
    v["Slew"] = 90.0                           # the boom over the yard, not over the water
    v["Hoist"] = 9500.0                        # the hook clears the container (and the yard) with the boom pulled in
    lifting.set_values(sc, c, v)
    c.pose = ""
    _update()
    _camera(b, LIFT_VIEW, "Tour lifting make", lens=35.0, points=_lifting_points(sc, "20 FT CONTAINER.ASM"))
    _shot(b, "@lifting_make")
    from .. import condition                   # task 0807b: the crane looks its age (both stops show it)
    condition.set_machine(sc, c.root, "WORN")
    carrier = [o for o in condition.parts_of(sc, c.root) if o.matrix_world.translation.z < 2.6 and "OUTRIGGER" in o.name]
    _camera(b, "ISO", "Tour condition", lens=50.0, points=_carrier_points(carrier))
    _shot(b, "@condition")
    from .. import wear_areas
    from ...core import wear_areas as WA
    wear_areas.add(sc, c.root, "LEVEL")
    rows, i = wear_areas.read(c.root)
    WA.preset(rows[i], "UNDER")
    rows[i]["centre"][2] = wear_areas.bounds(c.root, carrier)[0][2] + .65
    wear_areas.save(sc, c.root, rows, i)
    _shot(b, "@wear_areas")


def _carrier_points(obs):
    """Box corners of these parts (world, m)."""
    import numpy as np
    from mathutils import Vector
    return np.array([tuple(o.matrix_world @ Vector(k)) for o in obs for k in o.bound_box])


def _check_condition(scene):
    from ...core import condition as CO
    from .. import condition, lifting
    c = lifting.plan(scene).cranes[0]
    if condition.level_of(c.root) != "WORN":
        raise ValueError(f"the crane is {condition.level_of(c.root)}, not worn out")
    obs = condition.parts_of(scene, c.root)
    if not all(condition.is_worn(o) for o in obs):
        raise ValueError("parts of the crane still look new")
    rust = {o.name.split(".")[0]: o[CO.RUST][0] for o in obs}
    most = max(rust.values())
    if not any("EXHAUST" in n and v == most for n, v in rust.items()):
        raise ValueError("the exhaust is not among the rustiest parts")
    return f"{len(obs)} parts worn out, rust 0 … {most:.2f}"


def _check_lifting_make(scene):
    from .. import lifting, ops_lifting_make
    L = lifting.plan(scene)
    if not L.cranes:
        raise ValueError("no crane in the lifting plan")
    c = L.cranes[0]
    if c.item_name != ops_lifting_make.TOUR_CRANE:
        raise ValueError(f"the crane is {c.item_name}, not the one made from numbers")
    tele = [j.name for j in lifting.own_joints(scene, c) if "Telescope" in j.name]
    if len(tele) != 4:
        raise ValueError(f"{len(tele)} telescope joints, not 4 (5 sections)")
    if not lifting.item_at(lifting.path_of(c)).sample:
        raise ValueError("the made crane is not marked SAMPLE")
    v = lifting.values(scene, c)
    if abs(v.get("Slew", 0.0) - 90.0) > 0.5 or v.get("Telescope", 0.0) <= 0.0:
        raise ValueError(f"the boom is not slewed over the yard and out (slew {v.get('Slew')}, telescope "
                         f"{v.get('Telescope')})")
    ro = lifting.readout(scene, c)
    if isinstance(ro, str):
        raise ValueError(f"no reach readout: {ro}")
    if ro.radius < 8.0:
        raise ValueError(f"the boom reaches only {ro.radius:.1f} m (the pose 'Working' puts it out)")
    return (lifting.check_rig(scene) + f"; boom out: radius {ro.radius:.1f} m, chart '{ro.chart.name}'")


stop("lifting_make", MOTION, "lifting_make", "Lifting: a crane from numbers",
     "On the yard stands 'AT-100 with 5 sections': made with 8 Lifting plan > Equipment > Make a crane… from the "
     "AT-100's numbers with 5 boom sections instead of 7 (boom 50 m fully out). It is set up on its outriggers and "
     "mats, its boom raised, slewed over the yard and telescoped out; the panel shows its radius and chart. Its boom "
     "has 5 sections (joints Telescope … Telescope 5) and the panel shows the SAMPLE line: its chart is invented. "
     "Make a crane… opens its form in a window of its own: it stays open while you click in the main window, can be "
     "dragged onto another screen and opens again where it was. Its Outriggers fold has Pad size and a small drawing "
     "of the words, Counterweight the tail swing radius, Masses the line 'without the counterweight'. Under the crane "
     "Equipment offers Save an empty chart (CSV for Excel)….",
     where="8 Lifting plan > Equipment > Make a crane…", since="0.2.159", changed="0.2.369",
     check=_check_lifting_make, models=ALL, order=860)

stop("condition", MOTION, "lifting_make", "Looks: a machine old and rusty",
     "The same crane from closer: old and rusty. Its paint is faded, the wheels and low parts are dirty, bright slide marks "
     "run along the boom and outrigger beams, there is rust on the exhaust, the outrigger feet, the frame and the racks, and the hoist rope is greasy. On the deck and along the "
     "side it carries its gear: slings and shackles, mats, chests, cones, jerrycans. Open How worn, how dirty in "
     "3 Looks and click the crane: click Used, then drag Rust and Dirt and mud; only this crane changes. Untick Show wear and "
     "dirt: all is brand new until you tick it again. Under Scene the same sliders are for everything that has no choice of its own.",
     where="3 Looks > How worn, how dirty (the crane's: 8 Lifting plan > Equipment > Condition)", since="0.2.656", changed="0.2.755",
     check=_check_condition, models=ALL, order=865)


def _check_area(scene):
    from .. import condition, lifting, wear_areas
    from ...core import wear_areas as WA
    root = lifting.plan(scene).cranes[0].root
    a = wear_areas.active(root)
    if not a or a["kind"] != "LEVEL" or a["delta"][4] >= 0:
        raise ValueError("the low area has not lost its dust")
    if not any(WA.ACTIVE in ob for ob in condition.parts_of(scene, root)):
        raise ValueError("the crane has no wear area")
    return "Below a height on the crane, less dust under the line"


stop("wear_areas", MOTION, "lifting_make", "Looks: wear below a height",
     "Pick a wheel of the crane and open Wear in one area. The Under water setting takes dust off the lower parts. "
     "Click Place in view and drag the line higher on the crane. In Material preview, look for the change on the legs. "
     "Move Rust to the left to take rust off below the line.",
     where="3 Looks > How worn, how dirty > Wear in one area", since="next", check=_check_area, models=ALL, order=866)
