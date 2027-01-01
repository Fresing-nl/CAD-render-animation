"""Test tour set "big_ships": what big ships do (task 0890f) – its build and its stops.

Three ships side by side, made in code with the panel's own moves (``ship_example.py``, shared with the PC check and the tests): one sinks and takes
a pontoon that floats in, one lowers her ramp for three vans, one stands up on her legs."""

from __future__ import annotations

from ...core import places
from ..tour import Build, MOTION, _camera, _check, _shot, stop, tour_set

FILMS = {"float": ("ship_float_on", "A load floats on", 0.0, (-20.0, 0.0, 2.0), (-150.0, -190.0, 62.0)), "roll": ("ship_roll_on", "Vans drive aboard", -500.0, (-96.0, -14.0, 6.0), (-150.0, -62.0, 22.0)),
         "legs": ("ship_legs", "Up on her legs", 500.0, (0.0, 0.0, 6.0), (-120.0, -170.0, 45.0))}


@tour_set("big_ships", "What big ships do", added="0.2.756", order=272)
def build_big_ships(b: Build):
    import bpy
    from mathutils import Vector

    from .. import ship_example as X, ship_ways as W
    X.open_sea(b.scene, 2.0)
    for what, (sid, name, y, look, at) in FILMS.items():
        a = X.film(b.scene, name)
        if what == "float":
            X.float_on(bpy.context, at=(0.0, y, 0.0))
        elif what == "roll":
            it = W.put(bpy.context, "car_carrier", at=(0.0, y, 0.0))
            X.vans(bpy.context, it)
            W.roll_on(bpy.context, it)
        else:
            W.legs_down(b.scene, W.put(bpy.context, "wind_installer", at=(0.0, y, 0.0)), air=8.0)
        a = b.scene.fresing.animations[name]
        cam = _camera(b, "ISO", f"{name} view", lens=36.0)
        look, at = Vector(look) + Vector((0, y, 0)), Vector(at) + Vector((0, y, 0))
        m = (look - at).to_track_quat("-Z", "Y").to_matrix().to_4x4()
        m.translation = at
        cam.matrix_world = m
        cam.data.clip_end = 5000.0
        a.start_shot = _shot(b, f"@{sid}").name
        a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"


def _at(scene, frame: int, *obs):
    import bpy
    scene.frame_set(int(frame))
    bpy.context.view_layer.update()
    return [o.matrix_world.translation.copy() for o in obs]


def check_float(scene):
    """She goes under, the load comes in and stands on her when she is up again."""
    from .. import ship_moves as S
    it = next(it for it in S.items(scene) if it.load is not None)
    keep, lim, got = scene.frame_current, S.limits(it.top), S.STATS[it.name]
    deep = min(_at(scene, f, it.top)[0].z for f in range(1, scene.frame_end, 25))
    a = _at(scene, 1, it.load)[0]
    b, top = _at(scene, scene.frame_end, it.load, it.top)
    scene.frame_set(keep)
    _check(-deep > lim.deck + 5, f"she only went {-deep:.1f} m deeper, her deck lies {lim.deck:.1f} m up")
    _check((a - b).xy.length > 60 and b.z - a.z > lim.deck, f"the load came {(a - b).xy.length:.0f} m and rose {b.z - a.z:.1f} m")
    _check(abs(top.z) < .02 and bool(got["rides"][-1]), "she is not up again with the load on her")
    return f"she went {-deep:.1f} m deeper, the load came {(a - b).xy.length:.0f} m in and stands {b.z - a.z:.1f} m higher"


def check_roll(scene):
    """Every van is on board in the end."""
    from .. import ship_moves as S
    it = next(it for it in S.items(scene) if any(w.kind == "ramp" for w in S.works(it.top)))
    keep, vans = scene.frame_current, [d.thing for d in scene.fresing.drives]
    at = _at(scene, scene.frame_end, *vans)
    stern = it.top.matrix_world.translation.x + S.layout(it.top).size().stern
    scene.frame_set(keep)
    _check(len(at) == 3 and all(p.x > stern + 15 for p in at), "a van is not on board at the end")
    _check(max(p.z for p in at) - min(p.z for p in at) < .05, "the vans do not stand on one deck")
    return f"{len(at)} vans on board, the last one {min(p.x for p in at) - stern:.0f} m from her stern"


def check_legs(scene):
    """Her hull is out of the water, her feet stand on the seabed."""
    from .. import ship_moves as S
    it = next(it for it in S.items(scene) if any(w.kind == "legs" for w in S.works(it.top)))
    keep, z = scene.frame_current, _at(scene, scene.frame_end, it.top)[0].z
    scene.frame_set(keep)
    _check(abs(z - 8.0) < .02, f"her hull is {z:.2f} m up instead of 8 m")
    return f"her hull stands {z:.1f} m higher on her legs"


WHERE = places.where("FRESING_PT_big_ships")
stop("ship_float_on", MOTION, "big_ships", "A ship takes a floating load",
     "Press Build & play. The ship sinks until water runs over her deck. Four tugs tow the pontoon in from the side. She rises, the pontoon lands on its "
     "timber, the water runs off her sides, and the tugs leave.",
     where=WHERE, animation=FILMS["float"][1], play=True, since="0.2.756", check=check_float, auto="clip", order=689)
stop("ship_roll_on", MOTION, "big_ships", "Vans drive into a car carrier",
     "Press Build & play. The ramp unfolds onto the quay in three pieces, then three vans drive over it into her car deck, one behind the other. The ramp's end "
     "stays on the quay while she sinks a little under their weight.",
     where=WHERE, animation=FILMS["roll"][1], play=True, since="0.2.756", check=check_roll, auto="clip", order=691)
stop("ship_legs", MOTION, "big_ships", "A ship stands up on her legs",
     "Press Build & play. The four legs go down to the seabed, then the hull climbs 8 m out of the water. The feet stay where they stand.",
     where=WHERE, animation=FILMS["legs"][1], play=True, since="0.2.756", check=check_legs, auto="clip", order=692)
