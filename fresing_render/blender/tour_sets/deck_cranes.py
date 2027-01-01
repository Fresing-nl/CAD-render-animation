"""Test tour set "deck_cranes" (task 0858b): cranes on a ship's deck. An A-frame over the stern and a small knuckle-boom crane at
the starboard side of the app's own work vessel, moving with her in the waves; the no-go area the app proposes; and the two
cranes of a small vessel's own model, set up with the buttons. What the stops check is shared with the PC check
(``deck_example.summary``). Every crane, load and number is invented."""

from __future__ import annotations

import math
import os

from ..tour import ALL, MOTION, Build, _animation, _camera, _check, _joint_step, _look, _shot, _update, stop, tour_set

ANIM = "Tour: cranes on a deck"


def _view(b: Build, name: str, at, look, lens=35.0):
    from mathutils import Matrix, Vector
    cam = _camera(b, "ISO", name, lens=lens)
    at, look = Vector(at), Vector(look)
    cam.matrix_world = Matrix.Translation(at) @ (look - at).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    cam.data.clip_end = 5000.0
    return cam


@tour_set("deck_cranes", "Cranes on a ship's deck", added="0.2.685", order=608)
def build_deck_cranes(b: Build):
    """The two test cranes on the app's own vessel, vessel motion on; the A-frame tilts out with its hook held level, the
    knuckle-boom crane slews from over the side to over the deck."""
    from .. import deck_example as DE, lifting, lifting_deck as LDK, vessel_motion as VM
    sc = b.scene
    _look("PRODUCT")
    a, p = DE.on_own_vessel(sc)
    DE.set_to(sc, a, Tilt=-20.0, Hoist=3000.0)
    DE.set_to(sc, p, **{"Main_boom": 40.0, "Knuckle": -45.0, "Extension": 1000.0, "Hoist": 1500.0, "Slew": 0.0})
    LDK.propose(sc, p)
    LDK.add_area(sc, p, *DE.NO_GO)
    VM.settings(sc).enabled = True
    VM.changed(sc)
    _update()
    _view(b, "Tour deck cranes", (33.0, 24.0, 12.0), (3.0, 1.0, 2.6))
    shot = _shot(b, "Tour: cranes on a deck")
    names = {c.name: lifting.prefix(c) for c in (a, p)}
    an = _animation(b, ANIM, shot.name)
    _joint_step(an, names[a.name] + "Tilt", 1.0, 5.0, math.radians(40.0), label="Tilt out over the stern")
    _joint_step(an, names[a.name] + "Hoist", 6.0, 2.0, 5.5, slide=True, label="Hook down")
    _joint_step(an, names[p.name] + "Slew", 1.5, 5.0, math.radians(35.0), label="Slew along the side")
    # the picture of the areas: the boom in the one the app proposed, seen from above
    c = next(x for x in lifting.plan(sc).cranes if x.name == p.name)
    area = next(x for x in c.areas if x.name == a.name)
    first = math.degrees(area.first)
    to = first + 0.9 * ((math.degrees(area.last) - first) % 360.0)
    # (just inside the area, folded in, the hook up: it stays 1.6 m clear of the A-frame and of the deck)
    DE.set_to(sc, c, Main_boom=60.0, Knuckle=-75.0, Extension=0.0, Hoist=0.0, Slew=(to - 90.0 + 180.0) % 360.0 - 180.0)
    lifting.plan(sc).crane_index = 1
    _view(b, "Tour deck cranes areas", (14.0, 28.0, 24.0), (0.0, 2.0, 1.0))
    _shot(b, "@deck_crane_areas")


def _summary(scene):
    from .. import deck_example as DE
    try:
        return DE.summary(scene)
    except ValueError as exc:
        _check(False, str(exc))


def _check_areas(scene):
    """The boom points into the A-frame's area, and the picture shows no crane standing in another thing."""
    from .. import lifting, lifting_zones as LZ
    words = _summary(scene)
    c = lifting.active_crane(scene)
    row = LZ.clearance_for(scene, c, None).row(lifting.values(scene, c))
    free = -row.measure if row.measure is not None else 0.0
    _check(free > 0.5, f"{c.name} stands in something: {row.words}")
    return f"{words}; nothing within {free:.1f} m of its parts"


def _check_deck_cranes(scene):
    """She moves, and both cranes with her."""
    import numpy as np

    from .. import deck_example as DE, lifting
    import bpy
    deck = bpy.data.objects[DE.FLOOR]
    roots = [c.root for c in lifting.plan(scene).cranes]
    got = []
    for f in (scene.frame_start, (scene.frame_start + scene.frame_end) // 2, scene.frame_end):
        scene.frame_set(f)
        _update()
        D = np.array(deck.matrix_world)
        got.append((D, [np.linalg.inv(D) @ np.array(r.matrix_world) for r in roots]))
    moved = max(float(np.abs(g[0] - got[0][0]).max()) for g in got)
    _check(moved > 0.005, "the vessel does not move in the waves")
    off = max(float(np.abs(m - n).max()) for g in got for m, n in zip(g[1], got[0][1]))
    _check(off < 5e-4, f"a crane slid {off * 1000:.1f} mm over the deck")
    return f"the vessel moves, both cranes with her (within {off * 1000:.2f} mm)"


stop("deck_cranes", MOTION, "deck_cranes", "Cranes on a ship's deck",
     "The app's own work vessel in the waves with two cranes that belong to her: an A-frame at the stern and a small "
     "knuckle-boom crane at the starboard side. Both move with her. The A-frame tilts out over the stern; its winch pays out "
     "meanwhile, so the hook goes out level and does not swing up (8 Lifting plan > Equipment > Hold the hook's height). Then "
     "the hook goes down. The other crane slews along the ship's side.",
     where="8 Lifting plan > Equipment", animation=ANIM, play=True, since="0.2.685", check=_check_deck_cranes, auto="clip",
     setup=None, models=ALL, order=815)

stop("deck_crane_areas", MOTION, "deck_cranes", "A crane's no-go areas",
     "The same two cranes from above. Pick the pedestal crane in 8 Lifting plan > Equipment: Stands on: the vessel, and its boom's "
     "line is red – it points into the no-go area of the A-frame. Open Slew and no-go areas: the A-frame's area came "
     "from Propose from the ship, the life raft's was typed. Tick Clearance & zones > On the ground: the free part of the "
     "slew is drawn round the crane's foot, the no-go areas red, 0° to the stern. Turn the slew: the red goes away.",
     where="8 Lifting plan > Equipment > Slew and no-go areas", since="0.2.685", check=_check_areas, setup=None, models=ALL,
     order=816)


@tour_set("ship_own_cranes", "A vessel's own cranes set up", "deck_cranes/test_workboat.step", added="0.2.685", changed="0.2.701", order=609)
def build_ship_own_cranes(b: Build):
    """The two cranes drawn in the small workboat's model, set up with the buttons and taken into the plan."""
    from .. import deck_example as DE, states
    sc = b.scene
    _look("PRODUCT")
    lib = os.path.dirname(b.file("library.txt"))
    DE.set_up_aframe(sc, DE.IN_SHIP["A"])
    DE.adopt(sc, lib)
    DE.set_up_pedestal(sc, DE.IN_SHIP["P"])
    DE.adopt(sc, lib)
    for n in sc.fresing.poses.keys():
        if n.endswith(("Over the stern", "Working")):
            states.apply_pose(sc, n)
    _update()
    _camera(b, "ISO", "Tour own cranes", lens=35.0)
    _shot(b, "@ship_own_cranes")


def _check_own(scene):
    from .. import lifting, lifting_deck as LDK
    cs = list(lifting.plan(scene).cranes)
    _check(len(cs) == 2 and all(c.in_ship for c in cs), "the plan does not have the vessel's two cranes")
    for c in cs:
        _check(LDK.on(scene, c).name == "TEST WORKBOAT", f"{c.name} stands on {LDK.on(scene, c).name}")
        ro = lifting.readout(scene, c, None)
        _check(not isinstance(ro, str) and bool(ro.capacity), f"{c.name}: no capacity at its pose")
    return "2 cranes of the vessel's own model, each with a capacity at its pose"


stop("ship_own_cranes", MOTION, "ship_own_cranes", "A vessel's own cranes",
     "A small invented workboat whose model already has two cranes: an A-frame at the stern and a knuckle-boom crane at the "
     "side. Both were set up with 8 Lifting plan > Equipment > Set up a crane… (A-frame, Knuckle-boom crane; Stands on: A "
     "vessel) and taken into the plan with its last button, This is a crane of this vessel. The list shows both, 'part of "
     "its model'. Move Test A-frame · Tilt in 4 Motion > Joints: its two cylinders push it and the hook stays level.",
     where="8 Lifting plan > Equipment > Set up a crane…", since="0.2.685", check=_check_own, order=851)
